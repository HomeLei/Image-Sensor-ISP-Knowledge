"""Compare separately calibrated high and low conversion gain modes."""
from math import log10, sqrt
from .common import InputError, checked, number, raw_levels, result
from .noise_metrics import floor_threshold, snr_e

def mode(data: dict, label: str) -> dict:
    """Evaluate one conversion gain mode without inferring an FD gain."""
    k = number(data["K"],f"{label}.K",positive=True)
    sd = number(data["sigma_d_e"],f"{label}.sigma_d_e",lo=0)
    black,w = raw_levels(data["bl_dn"],data["white_level"])
    for field in ("analog_gain","digital_gain","exposure_s_effective"):
        if field not in data:
            raise InputError("E_REQUIRED",f"{label}.{field}")
        number(data[field],f"{label}.{field}",positive=True)
    step = number(data.get("adc_lsb_dn",1),f"{label}.adc_lsb_dn",positive=True)
    q = number(data.get("quant_var_dn2",step**2/12),f"{label}.quant_var_dn2",lo=0)
    sat = number(data.get("mu_e_sat",(w-black)/k),f"{label}.mu_e_sat",positive=True)
    floor = sd**2+q/k**2
    m = floor_threshold(floor)
    return dict(K=k,b_dn2=floor*k*k,floor_e=sqrt(floor),mu_e_min=m,mu_e_sat=sat,
                dr_db=20*log10(sat/m),capacity_source=data.get("capacity_source",
                "provided" if "mu_e_sat" in data else "assumed_adc_limited"))

@checked("theory","H L r_K dr_combined_ideal_db combined_status")
def compare_conversion_gain(H: dict, L: dict, *, linear_range_e_H: list | None = None,
                            linear_range_e_L: list | None = None, switch_e: float | None = None,
                            snr_target: float | None = None, same_light_domain: bool | None = None,
                            r_R: float | None = None, u_rK: float | None = None,
                            u_rR: float | None = None, ratio_cov: float | None = None,
                            signal_H: float | None = None, signal_L: float | None = None,
                            var_H: float | None = None, var_L: float | None = None,
                            cov_HL: float | None = None) -> dict:
    """Return independent branch results and an optional gated theoretical upper bound."""
    h,l = mode(H,"H"),mode(L,"L")
    notes = []
    ratio = h["K"]/l["K"]
    if ratio<1:
        notes.append(["warn","W_GAIN_ORDER"])
    if any(x["capacity_source"]=="assumed_adc_limited" for x in (h,l)):
        notes.append(["info","I_ASSUMED_ADC_LIMITED"])
    switch = None if switch_e is None else number(switch_e,"switch_e",lo=0)
    hs,ls = (None,None) if switch is None else (snr_e(switch,h["floor_e"]**2),snr_e(switch,l["floor_e"]**2))
    status, comb = "missing_inputs",None
    have_endpoints = all("mu_e_sat" in data or data.get("capacity_source") == "adc_top_theory"
                         for data in (H,L))
    if have_endpoints and all(v is not None for v in (linear_range_e_H,linear_range_e_L,switch,snr_target,same_light_domain)):
        status = "light_domain_unconfirmed"
        if same_light_domain is True:
            try:
                ranges = []
                for name,r,m in (("H",linear_range_e_H,h),("L",linear_range_e_L,l)):
                    if not isinstance(r,(list,tuple)) or len(r)!=2:
                        raise InputError("E_RANGE",f"linear_range_e_{name}")
                    lo = number(r[0],f"linear_range_e_{name}",lo=0)
                    hi = number(r[1],f"linear_range_e_{name}",lo=lo,hi=m["mu_e_sat"])
                    ranges.append((lo,hi))
                target = number(snr_target,"snr_target",positive=True)
                lo,hi = max(r[0] for r in ranges),min(r[1] for r in ranges)
                if lo>hi: status = "no_overlap"
                elif switch>=min(h["mu_e_sat"],l["mu_e_sat"]): status = "switch_at_or_above_saturation"
                elif not lo<=switch<=hi: status = "switch_outside_overlap"
                elif ls<target: status = "lcg_snr_below_target"
                else:
                    status = "ideal_upper_bound"
                    comb = 20*log10(l["mu_e_sat"]/h["mu_e_min"])
            except InputError:
                status = "invalid_endpoints_or_ranges"
    if r_R is None and any(v is not None for v in (signal_H,signal_L,var_H,var_L,cov_HL)):
        x,y = number(signal_H,"signal_H",positive=True),number(signal_L,"signal_L",positive=True)
        vx,vy = number(var_H,"var_H",lo=0),number(var_L,"var_L",lo=0)
        cov = number(cov_HL if cov_HL is not None else 0,"cov_HL")
        if abs(cov)>sqrt(vx*vy):
            raise InputError("E_RANGE","cov_HL")
        r_R = x/y
        u_rR = r_R*sqrt(max(0.,vx/x**2+vy/y**2-2*cov/(x*y)))
    if r_R is not None:
        r_R = number(r_R,"r_R",positive=True)
    r_status = independent = None
    if all(x is not None for x in (r_R,u_rK,u_rR)):
        sx,sy = number(u_rK,"u_rK",lo=0),number(u_rR,"u_rR",lo=0)
        cov = number(ratio_cov,"ratio_cov") if ratio_cov is not None else 0.
        if abs(cov)>sx*sy:
            raise InputError("E_RANGE","ratio_cov")
        independent = ratio_cov is None
        r_status = "compatible_with_equal_ratio" if abs(ratio-r_R)<=3*sqrt(max(0.,sx*sx+sy*sy-2*cov)) else "not_compatible"
    return result(dict(H=h,L=l,r_K=ratio,lcg_norm_a_dn=ratio*l["K"],lcg_norm_b_dn2=ratio**2*l["b_dn2"],
                 dr_combined_ideal_db=comb,combined_status=status,linear_range_e_H=linear_range_e_H,
                 linear_range_e_L=linear_range_e_L,snr_switch_hcg=hs,snr_switch_lcg=ls,
                 snr_step_db=20*log10(hs/ls) if hs and ls else None,
                 mu_e_ratio_H_over_L=r_R/ratio if r_R else None,r_R=r_R,r_R_se=u_rR,ratio_status=r_status,
                 ratio_estimates_assumed_independent=independent),notes)
