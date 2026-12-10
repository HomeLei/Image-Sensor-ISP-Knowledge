"""Capture quality flags based on original RAW codes and pair statistics."""
from math import gcd, sqrt
import numpy as np
from numpy.typing import ArrayLike

from .common import InputError, checked, integer, number, result
from .temporal_statistics import numeric_array, pair_statistics

def raw_code_quality(codes: np.ndarray, white: int, black: float | None,
                     path: str) -> tuple[dict,list]:
    """Measure per-frame RAW end points and hint at a shared code divisor."""
    zeros=np.mean(codes==0,axis=1)
    tops=np.mean(codes==white,axis=1)
    pedestal=None if black is None else np.mean(codes==black,axis=1)
    notes=[]
    for i,(z,w) in enumerate(zip(zeros,tops)):
        pos=f"{path}[{i}]"
        if z>.005:
            notes.append(["warn","W_UNDERFLOW",pos])
        if w>.002:
            notes.append(["warn","W_SATURATED",pos])
        if pedestal is not None and pedestal[i]>.005:
            notes.append(["warn","W_ZERO_PILEUP",pos])
    lo,hi=int(codes.min()),int(codes.max())
    divisor=0
    if hi!=lo:
        divisor=gcd(lo,hi)
        if divisor>1:
            divisor=int(np.gcd.reduce(codes.ravel()))
    if divisor>1:
        notes.append(["info","I_ADC_CODE_FACTOR",path])
    return dict(frac_at_zero_by_frame=zeros.tolist(),frac_at_white_by_frame=tops.tolist(),
                zero_pileup_by_frame=pedestal.tolist() if pedestal is not None else None,
                adc_code_common_factor=divisor if divisor>1 else None,
                adc_code_factor_status="undetermined" if lo==hi else "hint" if divisor>1 else "no_hint"),notes

def drift_pair(a: np.ndarray,b: np.ndarray,variance: float) -> dict:
    """Flag drift only above both the five-SE and relative amplitude thresholds."""
    m0,m1=float(a.mean()),float(b.mean())
    center=(abs(m0)+abs(m1))/2
    amplitude=abs(m0-m1)
    if a.size<2 or center==0:
        status="not_applicable"
    else:
        status="drift" if amplitude>5*sqrt(2*variance/a.size) and amplitude>.002*center else "within_threshold"
    return dict(status=status,delta_mean_dn=m1-m0,projects_relative_threshold_dn=.002*center)

@checked("analysis","status lag ratio se V1_dn2 Vk_dn2")
def frame_correlation(frames: ArrayLike, *, lag: int=2,
                      capture_conditions_confirmed: bool=False) -> dict:
    """Screen for lag-dependent temporal variance using disjoint frame blocks."""
    a=numeric_array(frames,"frames")
    lag=integer(lag,"lag",lo=2)
    base=dict(status="not_applicable",lag=lag,ratio=None,se=None,V1_dn2=None,Vk_dn2=None,n_blocks=0)
    if a.ndim<2:
        raise InputError("E_SHAPE","frames")
    a=a.reshape(a.shape[0],-1)
    if len(a)<32 or a.shape[1]<2 or capture_conditions_confirmed is not True:
        return result(base,label="analysis")
    rows=[]
    for start in range(0,len(a)-(lag+2),lag+3):
        near,_=pair_statistics(a[start],a[start+1])
        far,_=pair_statistics(a[start+2],a[start+2+lag])
        rows.append((near,far))
    base["n_blocks"]=len(rows)
    if len(rows)<3:
        return result(base,label="analysis")
    values=np.asarray(rows)
    near,far=map(float,values.mean(axis=0))
    base.update(V1_dn2=near,Vk_dn2=far)
    if near<=0 or far<=0:
        return result(base,label="analysis")
    ratio=near/far
    influence=(values[:,0]-ratio*values[:,1])/far
    se=float(influence.std(ddof=1)/sqrt(len(rows)))
    if se<=0:
        return result(base,label="analysis")
    flagged=abs(ratio-1)>3*se
    base.update(status="lag_dependence" if flagged else "within_threshold",ratio=ratio,se=se)
    return result(base,[["warn","W_FRAME_CORRELATION"]] if flagged else [],"analysis")
