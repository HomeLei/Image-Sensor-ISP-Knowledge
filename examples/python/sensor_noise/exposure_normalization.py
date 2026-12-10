"""Propagate affine noise parameters under deterministic exposure operations."""
from math import sqrt
from .common import InputError, boolean, checked, choice, integer, number, raw_levels, result, series

@checked("theory","a_prime_dn b_prime_dn2 var_at_x_dn2 a_prime_norm b_prime_norm2 var_at_x_norm2")
def normalize_exposure(a_dn: float, b_dn2: float, *, operation: str = "digital_scale", k: float = 1,
                       x_eval_dn: float | None = None, x_eval_norm: float | None = None,
                       bl_dn: float = 0, white_level: int = 4095, N: int | None = None,
                       frames_independent: bool = False, delta_dn: float | None = None,
                       weights: list[float] | None = None, covariance: list | None = None,
                       independent: bool = False, variances: list | None = None,
                       b_short_dn2: float | None = None, requantize: bool = False,
                       requant_independent: bool = False, scale_is_estimated: bool = False) -> dict:
    """Return scaled coefficients or the variance of a specified linear combination."""
    if boolean(scale_is_estimated,"scale_is_estimated"):
        raise InputError("E_RANDOM_SCALE_UNSUPPORTED","scale_is_estimated")
    a = number(a_dn,"a_dn",lo=0)
    b = number(b_dn2,"b_dn2")
    op = choice(operation,"operation",("digital_scale","average_N","sum_N","bl_error","normalize_unit",
                                        "linear_combination","exposure_rescale"))
    black, white = raw_levels(bl_dn,white_level)
    top = white-black
    notes = []
    if op == "linear_combination":
        w = series(weights,"weights")
        if covariance is None:
            if not boolean(independent,"independent"):
                raise InputError("E_REQUIRED","covariance")
            v = series(variances,"variances",lo=0)
            if len(v)!=len(w):
                raise InputError("E_SHAPE","variances")
            val = sum(c*c*s for c,s in zip(w,v))
        else:
            if not isinstance(covariance,(list,tuple)) or len(covariance)!=len(w):
                raise InputError("E_SHAPE","covariance")
            cov = [series(r,f"covariance[{i}]") for i,r in enumerate(covariance)]
            if any(len(r)!=len(w) for r in cov):
                raise InputError("E_SHAPE","covariance")
            if any(cov[i][i]<0 or any(cov[i][j]!=cov[j][i] for j in range(i)) for i in range(len(w))):
                raise InputError("E_RANGE","covariance")
            val = sum(w[i]*cov[i][j]*w[j] for i in range(len(w)) for j in range(len(w)))
            if val < 0:
                raise InputError("E_NEGATIVE_VARIANCE","covariance")
        return result(dict(var_at_x_dn2=val,domain="processed",requantized_after=False))
    if op in ("average_N","sum_N"):
        n = integer(N,"N",lo=1)
        if not boolean(frames_independent,"frames_independent"):
            raise InputError("E_RANGE","frames_independent")
        if op == "average_N":
            a,b = a/n,b/n
        else:
            b,top = n*b,n*top
    elif op == "bl_error":
        delta = number(delta_dn,"delta_dn")
        b,top = b+a*delta,top-delta
    else:
        scale = 1/top if op == "normalize_unit" else number(k,"k",positive=True)
        if op == "exposure_rescale":
            b = number(b_short_dn2,"b_short_dn2",lo=0)
        a,b,top = a*scale,b*scale**2,top*scale
    norm = op == "normalize_unit"
    rq = boolean(requantize,"requantize")
    rq_ok = not rq or boolean(requant_independent,"requant_independent")
    if rq and rq_ok:
        b += ((1/(white-black))**2 if norm else 1)/12
    if not rq_ok:
        notes.append(["warn","W_REQUANT_UNVERIFIED"])
    if b < 0:
        notes.append(["warn","W_NEGATIVE_B"])
        if a == 0:
            notes.append(["err","E_ZERO_SLOPE","zero_var_x_norm" if norm else "zero_var_x_dn"])
    root = -b/a if b<0 and a>0 and rq_ok else None
    x = x_eval_norm if norm else x_eval_dn
    val, snr = None,None
    if x is not None:
        xx = number(x,"x_eval_norm" if norm else "x_eval_dn")
        vv = a*xx+b
        if vv>=0 and rq_ok:
            val,snr = vv, xx/sqrt(vv) if vv>0 else None
    names = ("a_prime_norm","b_prime_norm2","clip_level_norm","zero_var_x_norm","var_at_x_norm2") if norm else (
             "a_prime_dn","b_prime_dn2","clip_level_dn","zero_var_x_dn","var_at_x_dn2")
    out = dict(zip(names,[a,b if rq_ok else None,1 if norm else top,root,val]))
    out.update(snr_at_x=snr,domain="processed",requantized_after=rq,
               requant_var_norm2=((1/(white-black))**2/12 if rq else 0) if rq_ok and norm else None,
               requant_var_dn2=(1/12 if rq else 0) if rq_ok and not norm else None)
    return result(out,notes)
