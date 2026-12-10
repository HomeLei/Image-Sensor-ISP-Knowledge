"""Bayer geometry and frame-difference statistics in the RAW domain."""
import numpy as np
from numpy.typing import ArrayLike
from .common import InputError, boolean, checked, choice, integer, number, result, white_level

PATTERNS = ("RGGB","GRBG","GBRG","BGGR")

def cfa_pattern(pattern: str, width: int, height: int, *, flip_h: bool = False,
                flip_v: bool = False, rotate_180: bool = False, x: int = 0, y: int = 0) -> str:
    """Map the camera pattern through flips, an optional 180-degree rotation and crop."""
    choice(pattern,"cfa",PATTERNS)
    w,h = integer(width,"width",lo=1),integer(height,"height",lo=1)
    a = (w-1 if bool(flip_h)^bool(rotate_180) else 0)+integer(x,"x")
    b = (h-1 if bool(flip_v)^bool(rotate_180) else 0)+integer(y,"y")
    return "".join(pattern[2*((i+b)%2)+(j+a)%2] for i in range(2) for j in range(2))

def channel_slices(cfa: str) -> dict:
    """Return R, Gr, Gb and B sublattices anchored to the given pattern."""
    choice(cfa,"cfa",PATTERNS)
    out = {}
    for i,c in enumerate(cfa):
        r,j = divmod(i,2)
        name = ("Gr" if "R" in cfa[2*r:2*r+2] else "Gb") if c=="G" else c
        out[name] = (slice(r,None,2),slice(j,None,2))
    return out

def numeric_array(values: ArrayLike, field: str) -> np.ndarray:
    """Convert to float64 after checking shape, emptiness and finiteness."""
    try:
        arr = np.asarray(values)
        if arr.dtype.kind not in "iuf":
            raise ValueError
        arr = arr.astype(np.float64,copy=False)
    except (TypeError,ValueError):
        raise InputError("E_SHAPE",field) from None
    if not arr.size:
        raise InputError("E_EMPTY",field)
    bad = ~np.isfinite(arr)
    if bad.any():
        path = "".join(f"[{i}]" for i in np.argwhere(bad)[0])
        raise InputError("E_NONFINITE",field+path)
    return arr

def raw_stack(values: ArrayLike, field: str, w: int, *, container_dtype: str | None = None) -> np.ndarray:
    """Require a native integer RAW stack of shape (frames, rows, columns)."""
    try:
        arr = np.asarray(values)
        if container_dtype is not None and arr.dtype!=np.dtype(container_dtype):
            raise InputError("E_SHAPE","dtype")
    except (TypeError, ValueError) as exc:
        if isinstance(exc, InputError):
            raise
        raise InputError("E_SHAPE",field) from None
    if arr.ndim!=3 or arr.dtype.kind not in "ui":
        if arr.dtype.kind=="f" and not np.isfinite(arr).all():
            numeric_array(arr,field)
        raise InputError("E_SHAPE",field)
    if not arr.size:
        raise InputError("E_EMPTY",field)
    if arr.min()<0 or arr.max()>white_level(w):
        raise InputError("E_SHAPE","dtype")
    return arr

def roi_slices(shape: tuple, roi: tuple | None, *, bayer: bool = True) -> tuple:
    """Validate a rectangle (x, y, width, height) in sensor coordinates."""
    h,w = shape[-2:]
    if roi is None:
        return slice(0,h),slice(0,w)
    if not isinstance(roi,(tuple,list)) or len(roi)!=4:
        raise InputError("E_SHAPE","roi")
    x,y,rw,rh = (integer(v,f"roi[{i}]",lo=int(i>=2)) for i,v in enumerate(roi))
    if x+rw>w or y+rh>h or (bayer and (x%2 or y%2)):
        raise InputError("E_SHAPE","roi")
    return slice(y,y+rh),slice(x,x+rw)

def keep_mask(mask: ArrayLike | None, shape: tuple) -> np.ndarray:
    """Return a mask of usable samples from a boolean defect mask."""
    if mask is None:
        return np.ones(shape,dtype=bool)
    bad=np.asarray(mask)
    if bad.shape!=shape or bad.dtype!=np.bool_:
        raise InputError("E_SHAPE","defect_mask")
    return ~bad

def _pair(f0: ArrayLike,f1: ArrayLike) -> tuple:
    a,b=numeric_array(f0,"f0"),numeric_array(f1,"f1")
    if a.shape!=b.shape:
        raise InputError("E_SHAPE","f1")
    if a.size<2:
        raise InputError("E_EMPTY","f0")
    return a,b

def pair_statistics(a: np.ndarray,b: np.ndarray) -> tuple[float,float]:
    """Return pair temporal variance and signed spatial covariance."""
    da,db=a-a.mean(),b-b.mean()
    return float(np.mean((da-db)**2)/2),float(np.mean(da*db))

def _meta(n: int, ddof: int = 0, mode: str = "removed") -> dict:
    return dict(n_pixels=n,ddof=ddof,common_mode=mode,centering="per_frame_mean")

@checked("analysis","sigma2 se se_kind")
def temporal_var_two_frame(f0: ArrayLike,f1: ArrayLike,*, uniform_signal: bool=False,
                           noise_whiteness_confirmed: bool=False) -> dict:
    """Estimate temporal variance from a pair after removing each frame mean."""
    a,b=_pair(f0,f1)
    v,_=pair_statistics(a,b)
    gate=boolean(uniform_signal,"uniform_signal") and boolean(noise_whiteness_confirmed,"noise_whiteness_confirmed")
    return result(dict(sigma2=v,se=(2/a.size)**.5*v if gate else None,
                       se_kind="gaussian_iid_homoscedastic" if gate else None,meta=_meta(a.size)),label="analysis")

@checked("analysis","s2")
def spatial_cov_two_frame(f0: ArrayLike,f1: ArrayLike) -> dict:
    """Compute a signed covariance of two independently captured frames."""
    a,b=_pair(f0,f1)
    _,v=pair_statistics(a,b)
    return result(dict(s2=v,meta=_meta(a.size)),[["warn","W_NEGATIVE_ESTIMATE"]] if v<0 else [],"analysis")

@checked("analysis","sigma2 pixel_var")
def temporal_var_stack(frames: ArrayLike,ddof: int=1,common_mode: str="included") -> dict:
    """Average per-pixel temporal sample variance over a stack."""
    a=numeric_array(frames,"frames")
    if a.ndim<2 or a.shape[0]<2:
        raise InputError("E_SHAPE","frames")
    ddof=integer(ddof,"ddof",hi=a.shape[0]-1)
    choice(common_mode,"common_mode",("included","removed"))
    if common_mode=="removed":
        a=a-a.mean(axis=tuple(range(1,a.ndim)),keepdims=True)
    v=a.var(axis=0,ddof=ddof)
    return result(dict(sigma2=float(v.mean()),pixel_var=v.tolist(),meta=_meta(v.size,ddof,common_mode)),label="analysis")

@checked("analysis","corrected")
def stack_correct(s2_measured: float,sigma2: float,L: int,h: float=1.) -> dict:
    """Apply a supplied white-noise correction coefficient in the measurement domain."""
    val=number(s2_measured,"s2_measured")-number(h,"h",lo=0)*number(sigma2,"sigma2",lo=0)/integer(L,"L",lo=1)
    return result(dict(corrected=val),[["warn","W_NEGATIVE_COMPONENT"]] if val<0 else [],"analysis")

@checked("analysis","sigma_d_e")
def dark_from_variance(var_dark_dn2: float,K: float,adc_lsb_dn: float=1,
                       quant_var_dn2: float | None=None) -> dict:
    """Convert measured dark variance or report its quantization-limited upper bound."""
    from .noise_metrics import sigma_d_from_dark
    v=number(var_dark_dn2,"var_dark_dn2",lo=0)
    k=number(K,"K",positive=True)
    step=number(adc_lsb_dn,"adc_lsb_dn",positive=True)
    q=None if quant_var_dn2 is None else number(quant_var_dn2,"quant_var_dn2",lo=0)
    sd,status=sigma_d_from_dark(v,k,step,q)
    return result(dict(sigma_d_e=sd,status=status),[["warn","W_LOW_DARK_NOISE"]] if status=="upper_bound" else [],"analysis")
