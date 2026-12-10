"""Fit gain from native RAW bright/dark pairs and report conditional uncertainty."""
from math import fsum, sqrt
from typing import Any
from .common import InputError, boolean, checked, choice, integer, number, result, white_level
from .noise_metrics import sigma_d_from_dark

FLAGS=("frame_correlation","row_noise","column_noise","spatial_correlation","illumination_drift","saturated")
FLOWS=("A_fixed_exposure","B_fixed_irradiance")
POINT_KEYS=("point_id","exposure_s","n_pixels","mean_light","light_temporal_variance",
            "frac_at_white","frac_at_zero")
OPTIONAL=("n_pixels_dark","dark_mean","dark_temporal_variance","dark_pair_id","black_level","flags")

def linear_fit(x: list[float], y: list[float], w: list[float] | None=None) -> tuple:
    """Weighted two-parameter fit and both coefficient influence vectors."""
    w = w if w is not None else [1.]*len(x)
    total=fsum(w)
    xm=fsum(a*b for a,b in zip(w,x))/total
    ym=fsum(a*b for a,b in zip(w,y))/total
    den=fsum(a*(b-xm)**2 for a,b in zip(w,x))
    if den<=0:
        raise InputError("E_FIT_DEGENERATE","points")
    slopes=[a*(b-xm)/den for a,b in zip(w,x)]
    intercepts=[a/total-xm*c for a,c in zip(w,slopes)]
    k=fsum(a*(b-ym) for a,b in zip(slopes,y))
    return k,ym-k*xm,slopes,intercepts

def validate_ptc(doc: Any, allow_no_dark: bool=False) -> tuple:
    """Validate schema structure plus contextual RAW, exposure and group rules."""
    top=("schema","domain","adc_lsb_dn","white_level","ptc_flow","points")
    if not isinstance(doc,dict) or set(doc)-set((*top,"saturation_reference")):
        raise InputError("E_SHAPE","ptc_points")
    for key in top:
        if key not in doc:
            raise InputError("E_REQUIRED",key)
    choice(doc["schema"],"schema",("ptc-points/1.0",))
    choice(doc["domain"],"domain",("raw",))
    if number(doc["adc_lsb_dn"],"adc_lsb_dn")!=1:
        raise InputError("E_ADC_STEP_UNSUPPORTED","adc_lsb_dn")
    w=white_level(doc["white_level"])
    flow=choice(doc["ptc_flow"],"ptc_flow",FLOWS)
    points=doc["points"]
    if not isinstance(points,list):
        raise InputError("E_SHAPE","points")
    if not points:
        raise InputError("E_EMPTY","points")
    clean,groups,ids=[],{},set()
    for i,p in enumerate(points):
        prefix=f"points[{i}]."
        if not isinstance(p,dict) or set(p)-set((*POINT_KEYS,*OPTIONAL)):
            raise InputError("E_SHAPE",f"points[{i}]")
        for key in POINT_KEYS:
            if key not in p:
                raise InputError("E_REQUIRED",prefix+key)
        point=dict(p)
        pid=p["point_id"]
        if not isinstance(pid,str) or not pid or pid in ids:
            raise InputError("E_RANGE",prefix+"point_id")
        ids.add(pid)
        point["exposure_s"]=number(p["exposure_s"],prefix+"exposure_s",positive=True)
        point["n_pixels"]=integer(p["n_pixels"],prefix+"n_pixels",lo=2)
        number(p["mean_light"],prefix+"mean_light",lo=0,hi=w)
        for k in ("frac_at_white","frac_at_zero"):
            number(p[k],prefix+k,lo=0,hi=1)
        for key in ("light_temporal_variance","dark_temporal_variance"):
            if p.get(key) is not None or key=="light_temporal_variance":
                if number(p.get(key),prefix+key)<0:
                    raise InputError("E_NEGATIVE_VARIANCE",prefix+key)
        fields=[p.get(key) for key in ("dark_mean","dark_temporal_variance","dark_pair_id")]
        if any(v is None for v in fields):
            if not allow_no_dark or any(v is not None for v in fields):
                raise InputError("E_NO_MATCHED_DARK",prefix+"dark_temporal_variance")
            if p.get("n_pixels_dark") is not None:
                raise InputError("E_NO_MATCHED_DARK",prefix+"n_pixels_dark")
        else:
            md,vd,g=fields
            number(md,prefix+"dark_mean",lo=0,hi=w)
            if not isinstance(g,str) or not g:
                raise InputError("E_RANGE",prefix+"dark_pair_id")
            nd=p.get("n_pixels_dark")
            point["n_pixels_dark"]=point["n_pixels"] if nd is None else integer(nd,prefix+"n_pixels_dark",lo=2)
            group=(md,vd,point["n_pixels_dark"],point["exposure_s"])
            if g in groups and groups[g]!=group:
                raise InputError("E_DARK_GROUP_INCONSISTENT",prefix+"dark_pair_id")
            groups[g]=group
        if p.get("black_level") is not None and number(p["black_level"],prefix+"black_level",lo=0)>=w:
            raise InputError("E_BL_GE_WHITE",prefix+"black_level")
        flags=p.get("flags",[])
        if not isinstance(flags,list) or any(flag not in FLAGS for flag in flags):
            raise InputError("E_RANGE",prefix+"flags")
        clean.append(point)
    if flow==FLOWS[0] and len({p["exposure_s"] for p in clean})>1:
        raise InputError("E_CONVENTION_REQUIRES_FIXED_T","points")
    ref=doc.get("saturation_reference")
    if "saturation_reference" in doc:
        if not isinstance(ref,dict) or set(ref)!={"mean_light","dark_mean","frac_at_white"}:
            raise InputError("E_SHAPE","saturation_reference")
        ml=number(ref["mean_light"],"saturation_reference.mean_light",lo=0,hi=w)
        md=number(ref["dark_mean"],"saturation_reference.dark_mean",lo=0,hi=w)
        number(ref["frac_at_white"],"saturation_reference.frac_at_white",lo=.001,hi=.002)
        number(ml-md,"saturation_reference",positive=True)
    return flow,clean,groups,ref

@checked("analysis","K_dn_per_e inv_K_e_per_dn resid_intercept_dn2 K_se K_ci95 temporal_dark_noise_e_at_t read_noise_e")
def fit_ptc(ptc_points: dict, *, mu_sat_dn: float | None=None, fit_rule: str="emva_0_70_free_offset",
            fit_fraction: float=.7, method: str="ols", quant_var_dn2: float=1/12,
            convention: str="A", noise_whiteness_confirmed: bool=False) -> dict:
    """Fit bright/dark summary points without altering signed dark subtraction."""
    affine=choice(fit_rule,"fit_rule",("emva_0_70_free_offset","engineering_affine"))=="engineering_affine"
    choice(convention,"convention",("A","B"))
    choice(method,"method",("ols","wls_model"))
    fraction=number(fit_fraction,"fit_fraction",positive=True,hi=1)
    q=number(quant_var_dn2,"quant_var_dn2",lo=0)
    white=boolean(noise_whiteness_confirmed,"noise_whiteness_confirmed")
    flow,points,groups,ref=validate_ptc(ptc_points,affine and convention=="B")
    if affine and convention=="A" and len({p["exposure_s"] for p in points})>1:
        raise InputError("E_CONVENTION_REQUIRES_FIXED_T","points")
    if mu_sat_dn is None:
        ref=ref or next((p for p in points if .001<=p["frac_at_white"]<=.002 and p.get("dark_mean") is not None),None)
        if ref is None:
            raise InputError("E_REQUIRED","mu_sat_dn")
        mu_sat_dn=ref["mean_light"]-ref["dark_mean"]
    sat=number(mu_sat_dn,"mu_sat_dn",positive=True)
    notes=[]
    x,y,u,xse,use,gates,eligible,used,excluded=[],[],[],[],[],[],[],[],[]
    white=white and all(not set(p.get("flags",[])).intersection(FLAGS[:4]) for p in points)
    for i,p in enumerate(points):
        md,vd=p.get("dark_mean"),p.get("dark_temporal_variance")
        vl=p["light_temporal_variance"]
        base=p.get("black_level") if affine and convention=="B" else md
        if base is None:
            raise InputError("E_REQUIRED",f"points[{i}].black_level")
        xn=p["mean_light"]-base
        uv=vl-vd if vd is not None else None
        x.append(xn); u.append(uv); y.append(vl if affine else uv)
        sx2=vl/(2*p["n_pixels"])+vd/(2*p["n_pixels_dark"]) if white and vd is not None else None
        vu=2*vl**2/p["n_pixels"]+2*vd**2/p["n_pixels_dark"] if sx2 is not None else None
        xse.append(sqrt(sx2) if sx2 is not None and not affine else None)
        use.append(sqrt(vu) if vu is not None and not affine else None)
        badx=not affine and (xn<=0 or (sx2 is not None and sx2>xn*xn/10000))
        gates.append("excluded_x_error" if badx else "unverified" if sx2 is None or affine else "used")
        if "frame_correlation" in p.get("flags",[]):
            notes.append(["warn","W_FRAME_CORRELATION",f"points[{i}]"])
        if badx:
            notes.append(["warn","W_X_ERROR",f"points[{i}]"])
        reason="x_error" if badx else "fit_range" if not 0<=xn<=fraction*sat else None
        if reason is None:
            eligible.append(i)
            if p["frac_at_white"]>.002 or {"illumination_drift","saturated"} & set(p.get("flags",[])):
                reason="capture_quality"
        if reason is None:
            used.append(i)
        else:
            excluded.append({"point_id":p["point_id"],"reason":reason})
    xx,yy=[x[i] for i in used],[y[i] for i in used]
    if len(set(xx))<3:
        raise InputError("E_FIT_TOO_FEW_POINTS" if len(used)<3 or len(set(xx))>1 else "E_FIT_DEGENERATE","points")
    base=linear_fit(xx,yy)
    k,c,sk,sc=base
    actual="ols"
    ci_ok=white and not affine
    if method=="wls_model":
        fallback="engineering_affine" if affine else "dark_or_white_noise_unconfirmed" if not ci_ok else None
        if fallback is None:
            active={points[i]["dark_pair_id"] for i in used}
            pooled=fsum((groups[g][2]-1)*groups[g][1] for g in sorted(active))/sum(groups[g][2]-1 for g in active)
            for _ in range(2):
                pred=[k*v+c+pooled for v in xx]
                if any(v<=0 for v in pred):
                    fallback="nonpositive_prediction"
                    k,c,sk,sc=base
                    break
                weights=[1/(2*v*v/points[i]["n_pixels"]+2*pooled**2/points[i]["n_pixels_dark"]) for i,v in zip(used,pred)]
                k,c,sk,sc=linear_fit(xx,yy,weights)
        if fallback:
            notes.append(["warn","W_WLS_FALLBACK",fallback])
        else:
            actual="wls_model"
    if k<=0:
        raise InputError("E_FIT_NONPOSITIVE_SLOPE","points")
    def se(coeff):
        by_group={}
        for i,a in zip(used,coeff):
            g=points[i]["dark_pair_id"]; by_group[g]=by_group.get(g,0)+a
        return sqrt(fsum(a*a*2*points[i]["light_temporal_variance"]**2/points[i]["n_pixels"]
                         for i,a in zip(used,coeff)) +
                    fsum(a*a*2*groups[g][1]**2/groups[g][2] for g,a in by_group.items()))
    ks,cs=(se(sk),se(sc)) if ci_ok else (None,None)
    if c<0 and (affine or cs is None or c < -1.96*cs):
        notes.append(["warn","W_NEGATIVE_B" if affine else "W_NEGATIVE_INTERCEPT"])
    ordered=sorted(zip(xx,yy))
    slopes=[(y2-y1)/(x2-x1) for (x1,y1),(x2,y2) in zip(ordered,ordered[1:]) if x2!=x1]
    deviation=fsum(abs(v-k)/k for v in slopes)/len(slopes)
    if deviation>.03: notes.append(["warn","W_NONLINEAR"])
    v_at_t=v0=floor=dark_t=read=None
    status_t=status_r="not_available"
    avail={p["dark_pair_id"] for p in points if p.get("dark_pair_id") is not None}
    if flow==FLOWS[0] and avail:
        gs=[groups[g] for g in sorted(avail)]
        v_at_t=fsum(v*(n-1) for _,v,n,_ in gs)/sum(n-1 for _,_,n,_ in gs)
        floor=sqrt(v_at_t)/k
        dark_t,status_t=sigma_d_from_dark(v_at_t,k,q=q)
    if flow==FLOWS[1]:
        ts=[groups[g][3] for g in sorted(avail)]
        vs=[groups[g][1] for g in sorted(avail)]
        if len(set(ts))>=3:
            slope,intercept,*_=linear_fit(ts,vs)
            if slope>=0 and intercept>=0:
                v0=intercept
                read,status_r=sigma_d_from_dark(v0,k,q=q)
                floor=sqrt(v0)/k
        if v0 is None and avail:
            notes.append(["err","E_DARK_EXTRAPOLATION_FAILED","var_dark_dn2_t0"])
    if "upper_bound" in (status_t,status_r): notes.append(["warn","W_LOW_DARK_NOISE"])
    alt=linear_fit([x[i] for i in eligible],[y[i] for i in eligible]) if len({x[i] for i in eligible})>=3 else None
    return result(dict(K_dn_per_e=k if not affine else None,inv_K_e_per_dn=1/k,
              a_dn=k if affine else None,b_affine_dn2=c if affine else None,convention=convention if affine else None,
              resid_intercept_dn2=c if not affine else None,K_se=ks,resid_intercept_se=cs,
              K_ci95=[k-1.96*ks,k+1.96*ks] if ks is not None else None,
              ci_kind="gaussian_iid_pixel_sandwich" if ci_ok else None,u_dn2=u,u_se_dn2=use,
              x_se_dn=xse,x_gate=gates,var_dark_dn2=v_at_t if flow==FLOWS[0] else [p.get("dark_temporal_variance") for p in points],
              var_dark_dn2_t0=v0,temporal_dark_noise_e_at_t=dark_t,temporal_dark_noise_status=status_t,
              read_noise_e=read,read_noise_status=status_r,input_referred_total_floor_e=floor,
              n_used=len(used),x_max_used_dn=max(xx),mu_sat_dn=sat,method=actual,excluded=excluded,
              fit_rule=fit_rule+("_custom" if fraction!=.7 else ""),residuals_dn2=[b-k*a-c for a,b in zip(xx,yy)],
              linearity_dev_simplified=deviation,unexcluded={"slope":alt[0],"intercept":alt[1]} if alt else None),notes,"analysis")
