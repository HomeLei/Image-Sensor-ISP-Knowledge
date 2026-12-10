"""Theoretical sensor noise curves evaluated in net DN."""
from math import log10, pi, sqrt
from .common import boolean, checked, number, result, series
from .noise_metrics import snr_e

@checked("theory","mean_dn variance_dn2")
def rectified_normal_moments(sigma: float) -> dict:
    """Return mean and variance of max(0, X) for centered Gaussian X."""
    s=number(sigma,"sigma",lo=0)
    return result(dict(mean_dn=s/sqrt(2*pi),variance_dn2=s*s*(.5-1/(2*pi))))

@checked("theory", "var_temporal_dn2 var_spatial_dn2 var_single_frame_dn2 snr snr_db snr_total slope_loglog")
def noise_model(K: float, sigma_d_e: float, mu_e_sat: float, x_dn: list[float], *,
                dsnu_e: float = 0, prnu: float = 0, include_quantization: bool = True,
                adc_lsb_dn: float = 1) -> dict:
    """Evaluate linear temporal and fixed spatial noise contributions."""
    k = number(K,"K",positive=True)
    r = number(sigma_d_e,"sigma_d_e",lo=0)
    sat = number(mu_e_sat,"mu_e_sat",positive=True)
    dsnu = number(dsnu_e,"dsnu_e",lo=0)
    prnu = number(prnu,"prnu",lo=0)
    step = number(adc_lsb_dn,"adc_lsb_dn",positive=True)
    xs = series(x_dn,"x_dn",lo=0)
    q = step**2/12 if boolean(include_quantization,"include_quantization") else 0
    b = (k*r)**2 + q
    keys = "var_temporal_dn2 var_spatial_dn2 var_single_frame_dn2 snr snr_db snr_total slope_loglog".split()
    out = {key: [] for key in keys}
    out.update(a_dn=k,b_dn2=b,x_read_eq_shot_dn=b/k,
               x_shot_eq_prnu_dn=k/prnu**2 if prnu else None,beyond_sat=[])
    notes = []
    for i,x in enumerate(xs):
        beyond = x/k > sat
        out["beyond_sat"].append(beyond)
        if beyond:
            notes.append(["warn","W_SATURATED",f"x_dn[{i}]"])
            values = [None]*len(keys)
        else:
            t, s = k*x+b, (k*dsnu)**2+(prnu*x)**2
            snr = snr_e(x/k,b/k**2)
            values = [t,s,t+s,snr,20*log10(snr) if snr else None,
                      snr_e(x/k,b/k**2,dsnu,prnu),.5*k*x/t if t else None]
        for key,value in zip(keys,values):
            out[key].append(value)
    return result(out,notes)
