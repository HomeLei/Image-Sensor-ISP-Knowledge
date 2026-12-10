"""Measure dark frame structure and exposure-dependent dark current."""
from math import sqrt
from pathlib import Path
import numpy as np
from numpy.typing import ArrayLike
from .common import InputError, checked, number, result, white_level as check_white
from .capture_io import load_capture
from .quality import drift_pair, frame_correlation, raw_code_quality
from .noise_metrics import sigma_d_from_dark
from .ptc_fitting import linear_fit
from .temporal_statistics import (channel_slices, keep_mask, pair_statistics,
                                  raw_stack, roi_slices)

def spatial_components(image: np.ndarray) -> tuple:
    """Return the signed population moments split by EMVA 1288 Linear Eq. (44)."""
    m,n=image.shape
    total=float(image.var())
    if min(m,n)<2 or m*n==m+n:
        return total,None,None,None
    rav,cav=float(image.mean(axis=1).var()),float(image.mean(axis=0).var())
    pixel=(total-rav-cav)*(m*n)/(m*n-m-n)
    return total,rav-pixel/n,cav-pixel/m,pixel

@checked("analysis","dark_mean_dn_at_t var_dark_dn2_at_t dsnu_e channels")
def calibrate_dark(dark_stack: ArrayLike | str, *, white_level: int, cfa: str | None=None,
                   roi: tuple | None=None, defect_mask: ArrayLike | None=None,
                   K_dn_per_e: float | None=None, declared_bl_dn: float | None=None,
                   adc_lsb_dn: float=1, container_dtype: str | None=None, hot_k: float=5,
                   exposure_series: list[dict] | None=None, capture_record: dict | None=None,
                   array_output: bool=False, correlation_lag: int=2,
                   capture_conditions_confirmed: bool=False) -> dict:
    """Measure dark statistics per CFA channel or on a single-channel stack."""
    w=check_white(white_level)
    if isinstance(dark_stack,(str,Path)):
        if not isinstance(capture_record,dict):
            raise InputError("E_REQUIRED","capture_record")
        dark_stack,fmt=load_capture(Path(dark_stack),capture_record,w,container_dtype,adc_lsb_dn)
        if declared_bl_dn is None:
            declared_bl_dn=fmt.get("bl_declared")
    stack=raw_stack(dark_stack,"dark_stack",w,container_dtype=container_dtype)
    if len(stack)<2:
        raise InputError("E_SHAPE","dark_stack")
    qstep=number(adc_lsb_dn,"adc_lsb_dn",positive=True)
    k=None if K_dn_per_e is None else number(K_dn_per_e,"K_dn_per_e",positive=True)
    hk=number(hot_k,"hot_k",positive=True)
    if declared_bl_dn is not None:
        declared_bl_dn=number(declared_bl_dn,"declared_bl_dn",lo=0)
        if declared_bl_dn>=w:
            raise InputError("E_BL_GE_WHITE","declared_bl_dn")
    ys,xs=roi_slices(stack.shape,roi,bayer=cfa is not None)
    mask=keep_mask(defect_mask,stack.shape[-2:])[ys,xs]
    notes=[]
    def one(a,keep,channel):
        if keep.sum()<2:
            raise InputError("E_EMPTY","defect_mask")
        quality,flags=raw_code_quality(a.reshape(len(a),-1),w,declared_bl_dn,channel)
        notes.extend(flags)
        a=a.astype(np.float64)
        z=a.reshape(len(a),-1) if keep.all() else a[:,keep]
        image=a.mean(axis=0)
        if len(a)==2:
            vt,ss=pair_statistics(*z)
            quality["drift"]=drift_pair(*z,vt)
            if quality["drift"]["status"]=="drift":
                notes.append(["warn","W_DRIFT",channel])
            centered=a-a.mean(axis=(1,2),keepdims=True)
            components=spatial_components(centered.mean(axis=0))
            difference=(centered[0]-centered[1])/2
            dc=spatial_components(difference)
            spatial=[x-y if x is not None else None for x,y in zip(components,dc)]
            spatial[0]=ss
        else:
            vt=float(z.var(axis=0,ddof=1).mean())
            centered=z-z.mean(axis=1,keepdims=True)
            residual=float(centered.var(axis=0,ddof=1).mean())/len(a)
            spatial=[float(image[keep].var())-residual,None,None,None]
            raw_components=spatial_components(image)
            if keep.all() and raw_components[1] is not None:
                temporal=np.array([spatial_components(frame-image) for frame in a])
                spatial=list(np.asarray(raw_components)-temporal.mean(axis=0)/(len(a)-1))
        if not keep.all():
            spatial[1:]=[None]*3
        if any(v is not None and v<0 for v in spatial):
            notes.append(["warn","W_NEGATIVE_COMPONENT"])
        median=np.median(image[keep])
        spread=max(1.4826*np.median(np.abs(image[keep]-median)),qstep/sqrt(12))
        hot=(image>median+hk*spread)&keep
        rr={name:sqrt(v)/k if k and v is not None and v>=0 else None
            for name,v in zip(("dsnu_e","dsnu_row_e","dsnu_col_e","dsnu_pixel_e"),spatial)}
        corr=frame_correlation(z,lag=correlation_lag,capture_conditions_confirmed=capture_conditions_confirmed)
        if corr["invalid"]:
            raise InputError(corr["notes"][-1][1],corr["invalid"][0])
        quality["frame_correlation"]=corr["v"]
        notes.extend([*note,channel] for note in corr["notes"])
        rr.update(declared_bl_dn=declared_bl_dn,pedestal_t0_dn=None,dark_mean_dn_at_t=float(z.mean()),
                  var_dark_dn2_at_t=vt,var_dark_dn2_t0=None,read_noise_e_t0=None,spatial_variance_dn2=spatial[0],
                  spatial_components_dn2=dict(zip(("row","column","pixel"),spatial[1:])),
                  hot_pixel_count=int(hot.sum()),hot_mask=hot if array_output else hot.tolist(),
                  hot_threshold_dn=float(median+hk*spread),quality=quality)
        return rr
    a=stack[:,ys,xs]
    if cfa is None:
        values=one(a,mask,"dark_stack")
    else:
        values={"channels":{name:one(a[:,sl[0],sl[1]],mask[sl],name) for name,sl in channel_slices(cfa).items()}}
    if exposure_series is not None:
        channels=values.get("channels", {None:values})
        slices=channel_slices(cfa) if cfa is not None else {None:(slice(None),slice(None))}
        for name, output in channels.items():
            entries=[]
            sl=slices[name]
            for entry in exposure_series:
                if "frames" not in entry:
                    if cfa is not None:
                        raise InputError("E_SHAPE","exposure_series")
                    entries.append(entry)
                    continue
                group=raw_stack(entry["frames"],"exposure_series.frames",w,container_dtype=container_dtype)
                if group.shape[1:]!=stack.shape[1:] or len(group)<2:
                    raise InputError("E_SHAPE","exposure_series.frames")
                group=group[:,ys,xs][:,sl[0],sl[1]][:,mask[sl]].astype(float)
                variance=pair_statistics(*group)[0] if len(group)==2 else float(group.var(axis=0,ddof=1).mean())
                entries.append(dict(t_s=entry["t_s"],mean_dn=float(group.mean()),var_dn2=variance,
                                    clipped=bool(entry.get("clipped",False) or np.any(group==w))))
            fit=fit_dark_current(entries,k,adc_lsb_dn=qstep)
            if fit["invalid"]:
                return fit
            output.update(fit["v"]);notes.extend(fit["notes"])
    return result(values,notes,"analysis")

@checked("analysis","pedestal_t0_dn var_dark_dn2_t0 read_noise_e_t0 dark_current_e_per_s_var dark_current_e_per_s_mean slope_ratio")
def fit_dark_current(exposure_series: list[dict], K_dn_per_e: float | None,
                     *, adc_lsb_dn: float=1) -> dict:
    """Fit dark means and temporal variances over unsaturated matched exposures."""
    if not exposure_series:
        raise InputError("E_EMPTY","exposure_series")
    valid=[p for p in exposure_series if not p.get("clipped",False)]
    ts=[number(p["t_s"],"t_s",lo=0) for p in valid]
    if len(set(ts))<3:
        raise InputError("E_FIT_TOO_FEW_POINTS","exposure_series")
    means=[number(p["mean_dn"],"mean_dn") for p in valid]
    vs=[number(p["var_dn2"],"var_dn2",lo=0) for p in valid]
    k=None if K_dn_per_e is None else number(K_dn_per_e,"K_dn_per_e",positive=True)
    step=number(adc_lsb_dn,"adc_lsb_dn",positive=True)
    m,b,sm,_=linear_fit(ts,means)
    v,d,*_=linear_fit(ts,vs)
    notes=[["warn","W_FEWER_THAN_EMVA"]] if len(set(ts))<6 else []
    ses=[p.get("se_mean_dn") for p in valid]
    if all(x is not None for x in ses):
        se=sqrt(sum((a*number(x,"se_mean_dn",lo=0))**2 for a,x in zip(sm,ses)))
    else:
        se=sqrt(sum((y-b-m*t)**2 for y,t in zip(means,ts))/(len(ts)-2)*sum(a*a for a in sm))
    resolved=m>0 and m>=3*se
    if not resolved:
        notes.append(["err","E_MEAN_SLOPE_UNRESOLVED","slope_ratio"])
    if resolved and v==0:
        notes.append(["warn","W_DARK_METHOD_DISAGREEMENT"])
    if v<0 or d<0:
        d=None
        notes.append(["err","E_DARK_EXTRAPOLATION_FAILED","var_dark_dn2_t0"])
    read,status=sigma_d_from_dark(d,k,step) if d is not None and k else (None,"not_available")
    if status=="upper_bound": notes.append(["warn","W_LOW_DARK_NOISE"])
    return result(dict(pedestal_t0_dn=b if b>=0 else None,var_dark_dn2_t0=d,read_noise_e_t0=read,
                       read_noise_status=status,dark_current_e_per_s_mean=m/k if k and resolved else None,
                       dark_current_e_per_s_var=v/k**2 if k and v>=0 else None,slope_ratio=v/m if resolved and v>0 else None,
                       valid_exposure_range_s=[min(ts),max(ts)]),notes,"analysis")
