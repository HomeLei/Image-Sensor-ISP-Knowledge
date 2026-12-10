"""Compute temporal and total SNR and saturation-based dynamic range."""
from math import log10, log2, sqrt
from .common import InputError, checked, choice, number, result, series

def snr_e(signal: float, floor: float, dsnu: float = 0., prnu: float = 0.) -> float:
    """Return SNR for signal and variance expressed in electrons."""
    return signal / sqrt(signal + floor + dsnu**2 + (prnu*signal)**2) if signal else 0.

def floor_threshold(floor: float) -> float:
    """Solve the temporal SNR=1 equation for mean photoelectrons."""
    return .5 + sqrt(.25+floor)

def sigma_d_from_dark(v: float, k: float, step: float = 1., q: float | None = None) -> tuple:
    """Apply the native quantization floor and low-dark-noise reporting rule."""
    q0 = step**2/12
    q = q0 if q is None else q
    if q == q0 and v < .24*step**2:
        return .40*step/k, "upper_bound"
    return (sqrt(v-q)/k, "measured") if v >= q else (None, "not_available")

@checked("theory", "snr snr_db snr_total dr dr_db dr_stops mu_e_min mu_p_min noise_floor_e2")
def noise_metrics(K: float, mu_e_sat: float, eta: float, mu_e_eval: list[float], *,
                  sigma_d_e: float | None = None, var_dark_dn2: float | None = None,
                  adc_lsb_dn: float = 1, quant_var_dn2: float | None = None,
                  mu_e_sat_kind: str = "adc_top_theory", dsnu_e: float = 0, prnu: float = 0) -> dict:
    """Compare temporal/total SNR and label the provenance of the capacity."""
    k = number(K, "K", positive=True)
    sat = number(mu_e_sat,"mu_e_sat",positive=True)
    eta = number(eta, "eta", positive=True, hi=1)
    step = number(adc_lsb_dn,"adc_lsb_dn",positive=True)
    q = step**2/12 if quant_var_dn2 is None else number(quant_var_dn2,"quant_var_dn2",lo=0)
    dsnu = number(dsnu_e,"dsnu_e",lo=0)
    prnu = number(prnu,"prnu",lo=0)
    xs = series(mu_e_eval,"mu_e_eval",lo=0)
    choice(mu_e_sat_kind,"mu_e_sat_kind",("measured_saturation_capacity","adc_top_theory","fwc_theory"))
    if (sigma_d_e is None) == (var_dark_dn2 is None):
        raise InputError("E_RANGE","sigma_d_e")
    notes = []
    status = "measured"
    if sigma_d_e is None:
        dark = number(var_dark_dn2,"var_dark_dn2",lo=0)
        sd, kind = sigma_d_from_dark(dark,k,step,q)
        if kind == "upper_bound":
            floor = (.49*step/k)**2
            status = "dr_lower_bound"
            notes.append(["warn","W_LOW_DARK_NOISE"])
        elif sd is None:
            raise InputError("E_NEGATIVE_VARIANCE","var_dark_dn2")
        else:
            floor = dark/k**2
    else:
        sd = number(sigma_d_e,"sigma_d_e",lo=0)
        floor = sd**2+q/k**2
    threshold = floor_threshold(floor)
    dr = sat/threshold
    if dr < 1:
        notes.append(["warn","W_BELOW_THRESHOLD"])
    if sd == 0:
        notes.append(["err","E_ZERO_READ_NOISE","dr_simplified_db"])
    vals = [snr_e(x,floor) for x in xs]
    at_sat = snr_e(sat,floor)
    out = dict(noise_floor_e2=floor, mu_e_min=threshold, mu_p_min=threshold/eta,
               dr=dr, dr_db=20*log10(dr), dr_stops=log2(dr), snr=vals,
               snr_db=[20*log10(v) if v else None for v in vals],
               snr_total=[snr_e(x,floor,dsnu,prnu) for x in xs],
               snr_max_shot=sqrt(sat),snr_max_shot_db=10*log10(sat),
               snr_at_sat=at_sat,snr_at_sat_db=20*log10(at_sat),
               dr_simplified_db=20*log10(sat/sd) if sd and status == "measured" else None,
               mu_e_sat_kind=mu_e_sat_kind,status=status)
    return result(out,notes)
