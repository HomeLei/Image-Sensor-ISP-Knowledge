"""Calibrate spatial nonuniformity from native flat and dark RAW stacks."""
from math import sqrt
import numpy as np
from numpy.typing import ArrayLike
from .common import InputError, checked, choice, number, result, white_level as check_white
from .ptc_fitting import validate_ptc
from .quality import drift_pair, frame_correlation, raw_code_quality
from .temporal_statistics import (channel_slices, keep_mask, pair_statistics,
                                  raw_stack, roi_slices)

_KERNEL_1D=np.convolve(np.convolve(np.ones(7)/7,np.ones(11)/11),[.25,.5,.25])
_H=-np.outer(_KERNEL_1D,_KERNEL_1D)
_H[9,9]+=1

def _separable_valid(image: np.ndarray) -> np.ndarray:
    """Apply the separable smoothing kernel and return the high-pass interior."""
    smooth=np.apply_along_axis(np.convolve,1,image,_KERNEL_1D,"valid")
    smooth=np.apply_along_axis(np.convolve,0,smooth,_KERNEL_1D,"valid")
    return image[9:-9,9:-9]-smooth

def centered_white_factor(keep: np.ndarray, highpass: bool) -> tuple[float,float]:
    """Return pointwise and finite-ROI centered variance factors for white noise."""
    n=int(keep.sum())
    if not n:
        raise InputError("E_EMPTY","defect_mask")
    if not highpass:
        return 1.,1-1/n
    mask=keep.astype(float)
    adj=np.apply_along_axis(np.convolve,1,mask,_KERNEL_1D,"full")
    adj=-np.apply_along_axis(np.convolve,0,adj,_KERNEL_1D,"full")
    adj[9:-9,9:-9]+=mask
    h=float(np.sum(_H*_H))
    return h,max(0.,h-float(np.sum(adj*adj))/n**2)

def _measure(image, keep, high):
    if high:
        if min(image.shape)<82:
            raise InputError("E_ROI_TOO_SMALL","roi")
        image,keep=_separable_valid(image),keep[9:-9,9:-9]
        if keep.sum()<4096:
            raise InputError("E_ROI_TOO_SMALL","defect_mask")
    h,c=centered_white_factor(keep,high)
    return float(image[keep].var()),h,c

@checked("analysis","tile_uniformity_proxy_pct")
def tile_uniformity(tile_means: ArrayLike) -> dict:
    """Report a relative spread proxy for tile means, not an irradiance measurement."""
    from .temporal_statistics import numeric_array
    means=numeric_array(tile_means,"tile_means")
    scale=number(float(means.mean()),"mean_tile_dn",positive=True)
    return result(dict(tile_uniformity_proxy_pct=100*float(np.ptp(means))/scale),
                  [["info","I_UNIFORMITY_PROXY"]],"analysis")

def _flat_inputs(flat_stack,dark_stack,w,roi,cfa,defect_mask):
    flat=raw_stack(flat_stack,"flat_stack",w)
    dark=raw_stack(dark_stack,"dark_stack",w)
    if flat.shape[1:]!=dark.shape[1:] or min(len(flat),len(dark))<2:
        raise InputError("E_SHAPE","dark_stack")
    ys,xs=roi_slices(flat.shape,roi,bayer=cfa is not None)
    keep=keep_mask(defect_mask,flat.shape[1:])[ys,xs]
    flat,dark=flat[:,ys,xs],dark[:,ys,xs]
    for name,sl in (channel_slices(cfa).items() if cfa else [(None,(slice(None),slice(None)))]):
        k=keep[sl]
        if not k.any():
            raise InputError("E_EMPTY","defect_mask")
        yield name,flat[:,sl[0],sl[1]].astype(float),dark[:,sl[0],sl[1]].astype(float),k

@checked("analysis","prnu_emva_flow_a dsnu_e")
def prnu_flow_a(flat_stack: ArrayLike,dark_stack: ArrayLike,*,white_level: int,
                light_noise_white: bool | None=None,dark_noise_white: bool | None=None,
                sigma2_light_dn2: float | None=None,sigma2_dark_dn2: float | None=None,
                roi: tuple | None=None,defect_mask: ArrayLike | None=None,cfa: str | None=None,
                K_dn_per_e: float | None=None) -> dict:
    """Subtract corrected spatial variances from separately filtered flat and dark means."""
    channels,notes={},[]
    k=None if K_dn_per_e is None else number(K_dn_per_e,"K_dn_per_e",positive=True)
    for name,f,d,keep in _flat_inputs(flat_stack,dark_stack,white_level,roi,cfa,defect_mask):
        fm,dm=f.mean(axis=0),d.mean(axis=0)
        a,h,c=_measure(fm,keep,True)
        b,_,_=_measure(dm,keep,True)
        signal=number(float((fm-dm)[9:-9,9:-9][keep[9:-9,9:-9]].mean()),"mean_net_dn",positive=True)
        out=dict(prnu_emva_flow_a=None,dsnu_e=None,row=None,column=None,pixel=None,h_white=h,centered_white_factor=c,
                 corr_light_dn2=None,corr_dark_dn2=None,s2_uncorrected_dn2={"light":a,"dark":b})
        if light_noise_white is True and dark_noise_white is True:
            vf=float(f.var(axis=0,ddof=1)[keep].mean()) if sigma2_light_dn2 is None else number(sigma2_light_dn2,"sigma2_light_dn2",lo=0)
            vd=float(d.var(axis=0,ddof=1)[keep].mean()) if sigma2_dark_dn2 is None else number(sigma2_dark_dn2,"sigma2_dark_dn2",lo=0)
            cf,cd=c*vf/len(f),c*vd/len(d)
            diff=(a-cf)-(b-cd)
            out.update(corr_light_dn2=cf,corr_dark_dn2=cd,s2_corrected_dn2={"light":a-cf,"dark":b-cd},
                       prnu_emva_flow_a=sqrt(diff)/signal if diff>=0 else None,
                       dsnu_e=sqrt(b-cd)/k if b>=cd and k else None)
            if diff<0 or b<cd: notes.append(["warn","W_NEGATIVE_COMPONENT"])
        else:
            notes.append(["err","E_CORRELATED_NOISE_UNSUPPORTED","prnu_emva_flow_a"])
        channels[name]=out
    return result(channels[None] if None in channels else {"channels":channels},notes,"analysis")

@checked("analysis","prnu_template_flow_b_highpass prnu_template_flow_b_fullband gain_map")
def prnu_flow_b(flat_stack: ArrayLike,master_dark: ArrayLike,L_D: int,sigma2_dark_dn2: float,*,
                white_level: int, light_noise_white: bool | None=None, dark_noise_white: bool | None=None,
                stacks_independent: bool=False, highpass: str="both", roi: tuple | None=None,
                defect_mask: ArrayLike | None=None,cfa: str | None=None,array_output: bool=False) -> dict:
    """Subtract the matched master dark per pixel and keep multiplicative gain maps separate."""
    from .common import integer
    ld=integer(L_D,"L_D",lo=1)
    vd=number(sigma2_dark_dn2,"sigma2_dark_dn2",lo=0)
    choice(highpass,"highpass",("both","highpass","fullband"))
    f=raw_stack(flat_stack,"flat_stack",white_level)
    d=np.asarray(master_dark)
    if len(f)<2 or d.shape!=f.shape[1:] or d.dtype.kind not in "iuf" or not np.isfinite(d).all() or d.min()<0 or d.max()>white_level:
        raise InputError("E_SHAPE","master_dark")
    ys,xs=roi_slices(f.shape,roi,bayer=cfa is not None)
    keep=keep_mask(defect_mask,f.shape[1:])[ys,xs]
    f,d=f[:,ys,xs].astype(float),d[ys,xs]
    outputs,notes={},[]
    white=light_noise_white is True and dark_noise_white is True and stacks_independent is True
    for name,sl in (channel_slices(cfa).items() if cfa else [(None,(slice(None),slice(None)))]):
        block=f[:,sl[0],sl[1]]
        g=block.mean(axis=0)-d[sl]
        m=keep[sl]
        if not m.any(): raise InputError("E_EMPTY","defect_mask")
        signal=number(float(g[m].mean()),"mean_net_dn",positive=True)
        var=float(block.var(axis=0,ddof=1)[m].mean())
        correction=var/len(block)+vd/ld
        valid=m&(g>0)
        def grid(values):
            if array_output:
                return np.ma.array(values,mask=~valid,copy=False)
            obj=values.astype(object)
            obj[~valid]=None
            return obj.tolist()
        gain=np.divide(signal,g,out=np.zeros_like(g),where=valid)
        rel=np.divide(sqrt(correction),g,out=np.zeros_like(g),where=valid)
        out=dict(gain_map=grid(gain),response_map=grid(g/signal),gain_map_rel_se=grid(rel) if white else None,
                 gain_map_se_kind="approx" if white else None,nonpositive_count=int((m&(g<=0)).sum()),
                 prnu_template_flow_b_highpass=None,prnu_template_flow_b_fullband=None,
                 s2_uncorrected_dn2={},s2_corrected_dn2={})
        for op in ("highpass","fullband"):
            if highpass not in ("both",op): continue
            v,_,c=_measure(g,m,op=="highpass")
            out["s2_uncorrected_dn2"][op]=v
            if white:
                adj=v-c*correction
                out["s2_corrected_dn2"][op]=adj
                out["prnu_template_flow_b_"+op]=sqrt(adj)/signal if adj>=0 else None
                if adj<0: notes.append(["warn","W_NEGATIVE_COMPONENT"])
        outputs[name]=out
    if not white: notes.append(["err","E_CORRELATED_NOISE_UNSUPPORTED","prnu_template_flow_b"])
    return result(outputs[None] if None in outputs else {"channels":outputs},notes,"analysis")

@checked("analysis","cov_dn2 significance cov_se_dn2")
def pattern_correlation(flat_minus_dark_d1: ArrayLike,dark_stack_d2: ArrayLike | None,*,
                        independent: bool=False, frame_ids_light_dark1: list | None=None,
                        frame_ids_dark2: list | None=None, corrected_b_variance: float | None=None,
                        defect_mask: ArrayLike | None=None, highpass: bool=True) -> dict:
    """Report descriptive covariance and an optional effect-size warning, never significance."""
    out=dict(cov_dn2=None,cov_se_dn2=None,significance=None,status="undetermined",effect_ratio=None)
    if dark_stack_d2 is None or not independent or not frame_ids_light_dark1 or not frame_ids_dark2 or set(frame_ids_light_dark1)&set(frame_ids_dark2):
        return result(out,label="analysis")
    from .temporal_statistics import numeric_array
    a=numeric_array(flat_minus_dark_d1,"flat_minus_dark_d1")
    b=numeric_array(dark_stack_d2,"dark_stack_d2")
    if a.ndim!=2 or b.ndim!=3 or a.shape!=b.shape[1:] or len(b)!=len(frame_ids_dark2):
        raise InputError("E_SHAPE","dark_stack_d2")
    m=keep_mask(defect_mask,a.shape)
    _measure(a,m,highpass)
    bb=b.mean(axis=0)
    if highpass:
        a,bb,m=_separable_valid(a),_separable_valid(bb),m[9:-9,9:-9]
    x,y=a[m],bb[m]
    cov=float(np.mean((x-x.mean())*(y-y.mean())))
    ratio=2*cov/corrected_b_variance if corrected_b_variance is not None and number(corrected_b_variance,"corrected_b_variance")>0 else None
    warn=ratio is not None and abs(ratio)>.10
    out.update(cov_dn2=cov,effect_ratio=ratio,status="W_PATTERN_CORRELATION" if warn else "descriptive")
    return result(out,[["warn","W_PATTERN_CORRELATION"]] if warn else [],"analysis")

@checked("analysis","ptc_points")
def ptc_points_from_stacks(light_pairs: dict,dark_pairs: dict,pairing: list[dict],*,exposure_s: float | dict,
                           white_level: int,ptc_flow: str="A_fixed_exposure",saturation_reference: dict | None=None,
                           roi: tuple | None=None,defect_mask: ArrayLike | None=None,cfa: str | None=None,
                           channel: str | None=None,black_level: float | None=None,
                           quality_report: dict | None=None, representative_stacks: dict | None=None,
                           correlation_lag: int=2, capture_conditions_confirmed: bool=False) -> dict:
    """Create a native ptc-points/1.0 document from captured pairs."""
    w=check_white(white_level)
    summaries={}
    points=[]
    diagnostics={}
    def select(frames,label):
        a=raw_stack(frames,label,w)
        ys,xs=roi_slices(a.shape,roi,bayer=cfa is not None)
        keep=keep_mask(defect_mask,a.shape[1:])[ys,xs]
        a=a[:,ys,xs]
        if cfa is not None:
            sl=channel_slices(cfa).get(channel)
            if sl is None:
                raise InputError("E_RANGE","channel")
            a,keep=a[:,sl[0],sl[1]],keep[sl]
        return a,keep
    def summarize(label,frames):
        a,keep=select(frames,label)
        if len(a)!=2: raise InputError("E_SHAPE",label)
        quality,notes=raw_code_quality(a.reshape(2,-1),w,black_level,label)
        a=a[:,keep].astype(float)
        if a.shape[1]<2: raise InputError("E_EMPTY",label)
        v,_=pair_statistics(*a)
        quality["drift"]=drift_pair(*a,v)
        if quality["drift"]["status"]=="drift":
            notes.append(["warn","W_DRIFT",label])
        diagnostics[label]={"v":quality,"notes":notes}
        return float(a.mean()),v,a.shape[1],float((a==w).mean()),float((a==0).mean())
    for pair in pairing:
        lid,did=pair["light"],pair["dark"]
        ml,vl,n,fw,fz=summarize(lid,light_pairs[lid])
        if did not in summaries: summaries[did]=summarize(did,dark_pairs[did])
        md,vd,nd,*_=summaries[did]
        flags=set(pair.get("flags",[]))
        if diagnostics[lid]["v"]["drift"]["status"]=="drift":
            flags.add("illumination_drift")
        for key in (lid,did):
            if representative_stacks is not None and key in representative_stacks:
                stack,keep=select(representative_stacks[key],key)
                diag=frame_correlation(stack[:,keep],lag=correlation_lag,
                                       capture_conditions_confirmed=capture_conditions_confirmed)
                if diag["invalid"]:
                    raise InputError(diag["notes"][-1][1],diag["invalid"][0])
                diagnostics[key]["v"]["frame_correlation"]=diag["v"]
                diagnostics[key]["notes"].extend(diag["notes"])
            diag_status=diagnostics[key]["v"].get("frame_correlation",{}).get("status")
            if diag_status=="lag_dependence":
                flags.add("frame_correlation")
        points.append(dict(point_id=lid,exposure_s=exposure_s[lid] if isinstance(exposure_s,dict) else exposure_s,
                           n_pixels=n,n_pixels_dark=nd,mean_light=ml,light_temporal_variance=vl,
                           dark_mean=md,dark_temporal_variance=vd,dark_pair_id=did,black_level=black_level,
                           frac_at_white=fw,frac_at_zero=fz,flags=sorted(flags)))
    doc=dict(schema="ptc-points/1.0",domain="raw",adc_lsb_dn=1,white_level=w,ptc_flow=ptc_flow,points=points)
    if saturation_reference is not None: doc["saturation_reference"]=saturation_reference
    validate_ptc(doc)
    if quality_report is not None:
        quality_report.update(diagnostics)
    return doc
