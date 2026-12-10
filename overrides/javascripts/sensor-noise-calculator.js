/* Sensor Noise: deterministic calculator core, shared across page languages. */
(function (root) {
  "use strict";
  function fail(code, field) {
    throw Object.assign(new Error(code), {code, field});
  }
  function num(v, field, lo = -Infinity, hi = Infinity, positive = false) {
    if (v === undefined) fail("E_REQUIRED", field);
    if (!Number.isFinite(v)) fail("E_NONFINITE", field);
    if (v < lo || v > hi || (positive && v <= 0)) fail(positive ? "E_NONPOSITIVE" : "E_RANGE", field);
    return v;
  }
  function pick(v, field, choices) {
    if (!choices.includes(v)) fail("E_RANGE", field);
    return v;
  }
  function bool(v, field) {
    if (typeof v !== "boolean") fail("E_RANGE", field);
    return v;
  }
  function seq(v, field, lo = -Infinity) {
    if (!Array.isArray(v)) fail("E_SHAPE", field);
    if (!v.length) fail("E_EMPTY", field);
    return v.map((x, i) => num(x, field+"["+i+"]", lo));
  }
  function levels(bl, w) {
    if (!Number.isInteger(w) || w < 1 || w > 2**32-1) fail("E_WHITE_LEVEL_RANGE", "white_level");
    if (num(bl, "bl_dn", 0) >= w) fail("E_BL_GE_WHITE", "bl_dn");
    return w-bl;
  }
  function run(fn, label = "theory", fields = "") {
    function finiteTree(v, path) {
      if (typeof v === "number" && !Number.isFinite(v)) fail("E_NONFINITE", path);
      if (Array.isArray(v)) v.forEach((item, index) => finiteTree(item,path+"["+index+"]"));
      else if(v !== null && typeof v === "object")
        Object.entries(v).forEach(([key,item]) => finiteTree(item,path+"."+key));
    }
    return input => {
      const notes = [];
      try {
        const v = fn(input, notes);
        Object.entries(v).forEach(([key,item]) => finiteTree(item,key));
        return {v, notes, invalid: [], label};
      } catch (err) {
        if (!err.code) throw err;
        return {v: Object.fromEntries(fields.split(" ").filter(Boolean).map(k => [k,null])),
                notes: [["err","invalid"],["err",err.code,err.field]], invalid: [err.field], label};
      }
    };
  }
  const snr = (x, f, ds = 0, p = 0) => x ? x/Math.sqrt(x+f+ds*ds+(p*x)**2) : 0;
  const threshold = f => .5 + Math.sqrt(.25+f);
  const db = v => v > 0 ? 20*Math.log10(v) : null;
  function darkNoise(v, k, step, q) {
    if (q===step**2/12 && v<.24*step**2) return [.4*step/k,"upper_bound"];
    return v>=q ? [Math.sqrt(v-q)/k,"measured"] : [null,"not_available"];
  }
  const noiseModel = run((p,notes) => {
    const k=num(p.K,"K",0,Infinity,true), r=num(p.sigma_d_e,"sigma_d_e",0);
    const sat=num(p.mu_e_sat,"mu_e_sat",0,Infinity,true), ds=num(p.dsnu_e??0,"dsnu_e",0);
    const prnu=num(p.prnu??0,"prnu",0), step=num(p.adc_lsb_dn??1,"adc_lsb_dn",0,Infinity,true);
    const q=bool(p.include_quantization??true,"include_quantization") ? step**2/12 : 0;
    const b=(k*r)**2+q, xs=seq(p.x_dn,"x_dn",0);
    const names=["var_temporal_dn2","var_spatial_dn2","var_single_frame_dn2","snr","snr_db","snr_total","slope_loglog"];
    const v=Object.fromEntries(names.map(s=>[s,[]]));
    Object.assign(v,{a_dn:k,b_dn2:b,x_read_eq_shot_dn:b/k,x_shot_eq_prnu_dn:prnu?k/prnu**2:null,beyond_sat:[]});
    xs.forEach((x,i)=>{
      const over=x/k>sat;
      v.beyond_sat.push(over);
      if(over) { notes.push(["warn","W_SATURATED","x_dn["+i+"]"]); names.forEach(n=>v[n].push(null)); return; }
      const t=k*x+b, s=(k*ds)**2+(prnu*x)**2, sr=snr(x/k,b/k**2);
      const a=[t,s,t+s,sr,db(sr),snr(x/k,b/k**2,ds,prnu),t?.5*k*x/t:null];
      names.forEach((n,j)=>v[n].push(a[j]));
    });
    return v;
  },"theory","var_temporal_dn2 var_spatial_dn2 var_single_frame_dn2 snr snr_db snr_total slope_loglog");

  const noiseMetrics = run((p,notes) => {
    const k=num(p.K,"K",0,Infinity,true), sat=num(p.mu_e_sat,"mu_e_sat",0,Infinity,true);
    const eta=num(p.eta,"eta",0,1,true), step=num(p.adc_lsb_dn??1,"adc_lsb_dn",0,Infinity,true);
    const q=num(p.quant_var_dn2??step**2/12,"quant_var_dn2",0);
    const ds=num(p.dsnu_e??0,"dsnu_e",0), prnu=num(p.prnu??0,"prnu",0);
    const xs=seq(p.mu_e_eval,"mu_e_eval",0);
    const kind=pick(p.mu_e_sat_kind??"adc_top_theory","mu_e_sat_kind",
      ["measured_saturation_capacity","adc_top_theory","fwc_theory"]);
    if ((p.sigma_d_e==null)===(p.var_dark_dn2==null)) fail("E_RANGE","sigma_d_e");
    let status="measured", floor, sd;
    if (p.sigma_d_e==null) {
      const v=num(p.var_dark_dn2,"var_dark_dn2",0);
      [sd,status]=darkNoise(v,k,step,q);
      if (status==="upper_bound") { status="dr_lower_bound"; floor=(.49*step/k)**2; notes.push(["warn","W_LOW_DARK_NOISE"]); }
      else if(sd===null) fail("E_NEGATIVE_VARIANCE","var_dark_dn2");
      else floor=v/k**2;
    } else { sd=num(p.sigma_d_e,"sigma_d_e",0); floor=sd**2+q/k**2; }
    const m=threshold(floor), dr=sat/m, vals=xs.map(x=>snr(x,floor)), ss=snr(sat,floor);
    if(dr<1) notes.push(["warn","W_BELOW_THRESHOLD"]);
    if(sd===0) notes.push(["err","E_ZERO_READ_NOISE","dr_simplified_db"]);
    return {noise_floor_e2:floor,mu_e_min:m,mu_p_min:m/eta,dr,dr_db:db(dr),dr_stops:Math.log2(dr),
            snr:vals,snr_db:vals.map(db),snr_total:xs.map(x=>snr(x,floor,ds,prnu)),
            snr_max_shot:Math.sqrt(sat),snr_max_shot_db:10*Math.log10(sat),snr_at_sat:ss,snr_at_sat_db:db(ss),
            dr_simplified_db:sd&&status==="measured"?db(sat/sd):null,mu_e_sat_kind:kind,status};
  },"theory","snr snr_db snr_total dr dr_db dr_stops mu_e_min mu_p_min noise_floor_e2");

  const normalizeExposure = run((p,notes) => {
    if(bool(p.scale_is_estimated??false,"scale_is_estimated")) fail("E_RANDOM_SCALE_UNSUPPORTED","scale_is_estimated");
    let a=num(p.a_dn,"a_dn",0), b=num(p.b_dn2,"b_dn2"), top=levels(p.bl_dn??0,p.white_level??4095);
    const op=pick(p.operation??"digital_scale","operation",
      ["digital_scale","average_N","sum_N","bl_error","normalize_unit","linear_combination","exposure_rescale"]);
    if(op==="linear_combination") {
      const w=seq(p.weights,"weights");
      let val;
      if(p.covariance==null) {
        if(!bool(p.independent??false,"independent")) fail("E_REQUIRED","covariance");
        const v=seq(p.variances,"variances",0);
        if(v.length!==w.length) fail("E_SHAPE","variances");
        val=w.reduce((sum,x,i)=>sum+x*x*v[i],0);
      } else {
        if(!Array.isArray(p.covariance)||p.covariance.length!==w.length) fail("E_SHAPE","covariance");
        const cov=p.covariance.map((r,i)=>seq(r,"covariance["+i+"]"));
        if(cov.some(r=>r.length!==w.length)) fail("E_SHAPE","covariance");
        if(cov.some((r,i)=>r[i]<0||r.some((v,j)=>j<i&&v!==cov[j][i]))) fail("E_RANGE","covariance");
        val=w.reduce((s,x,i)=>s+w.reduce((t,y,j)=>t+x*cov[i][j]*y,0),0);
        if(val<0) fail("E_NEGATIVE_VARIANCE","covariance");
      }
      return {var_at_x_dn2:val,domain:"processed",requantized_after:false};
    }
    const norm=op==="normalize_unit", full=top;
    if(op==="average_N"||op==="sum_N") {
      const n=num(p.N,"N",1);
      if(!Number.isInteger(n)) fail("E_RANGE","N");
      if(!bool(p.frames_independent??false,"frames_independent")) fail("E_RANGE","frames_independent");
      if(op==="average_N") {a/=n;b/=n;} else {b*=n;top*=n;}
    } else if(op==="bl_error") {
      const d=num(p.delta_dn,"delta_dn"); b+=a*d;top-=d;
    } else {
      const k=norm?1/top:num(p.k??1,"k",0,Infinity,true);
      if(op==="exposure_rescale") b=num(p.b_short_dn2,"b_short_dn2",0);
      a*=k;b*=k*k;top*=k;
    }
    const rq=bool(p.requantize??false,"requantize"), ok=!rq||bool(p.requant_independent??false,"requant_independent");
    const q=rq?(norm?(1/full)**2:1)/12:0;
    if(rq&&ok) b+=q;
    if(!ok) notes.push(["warn","W_REQUANT_UNVERIFIED"]);
    const rootKey=norm?"zero_var_x_norm":"zero_var_x_dn";
    if(b<0) {notes.push(["warn","W_NEGATIVE_B"]);if(a===0)notes.push(["err","E_ZERO_SLOPE",rootKey]);}
    const x=norm?p.x_eval_norm:p.x_eval_dn;
    let val=null,sr=null;
    if(x!=null) {const xx=num(x,norm?"x_eval_norm":"x_eval_dn"),vv=a*xx+b;
      if(ok&&vv>=0){val=vv;sr=vv?xx/Math.sqrt(vv):null;}}
    return {[norm?"a_prime_norm":"a_prime_dn"]:a,[norm?"b_prime_norm2":"b_prime_dn2"]:ok?b:null,
            [norm?"clip_level_norm":"clip_level_dn"]:norm?1:top,[rootKey]:b<0&&a>0&&ok?-b/a:null,
            [norm?"var_at_x_norm2":"var_at_x_dn2"]:val,snr_at_x:sr,domain:"processed",requantized_after:rq,
            requant_var_norm2:ok&&norm?q:null,requant_var_dn2:ok&&!norm?q:null};
  },"theory","a_prime_dn b_prime_dn2 var_at_x_dn2 a_prime_norm b_prime_norm2 var_at_x_norm2");

  function mode(p,name) {
    const k=num(p.K,name+".K",0,Infinity,true), sd=num(p.sigma_d_e,name+".sigma_d_e",0);
    const top=levels(p.bl_dn,p.white_level);
    for(const f of ["analog_gain","digital_gain","exposure_s_effective"]) num(p[f],name+"."+f,0,Infinity,true);
    const step=num(p.adc_lsb_dn??1,name+".adc_lsb_dn",0,Infinity,true);
    const q=num(p.quant_var_dn2??step**2/12,name+".quant_var_dn2",0);
    const sat=num(p.mu_e_sat??top/k,name+".mu_e_sat",0,Infinity,true), f=sd**2+q/k**2,m=threshold(f);
    return {K:k,b_dn2:f*k*k,floor_e:Math.sqrt(f),mu_e_min:m,mu_e_sat:sat,dr_db:db(sat/m),
            capacity_source:p.capacity_source??(p.mu_e_sat==null?"assumed_adc_limited":"provided")};
  }
  const compareConversionGain=run((p,notes)=>{
    if(!p.H||!p.L)fail("E_REQUIRED",!p.H?"H":"L");
    const h=mode(p.H,"H"),l=mode(p.L,"L"),ratio=h.K/l.K;
    if(ratio<1)notes.push(["warn","W_GAIN_ORDER"]);
    if([h,l].some(m=>m.capacity_source==="assumed_adc_limited"))notes.push(["info","I_ASSUMED_ADC_LIMITED"]);
    const sw=p.switch_e==null?null:num(p.switch_e,"switch_e",0);
    const hs=sw==null?null:snr(sw,h.floor_e**2),ls=sw==null?null:snr(sw,l.floor_e**2);
    let status="missing_inputs",comb=null;
    const haveEndpoints=[p.H,p.L].every(m=>m.mu_e_sat!=null||m.capacity_source==="adc_top_theory");
    if(haveEndpoints&&[p.linear_range_e_H,p.linear_range_e_L,sw,p.snr_target,p.same_light_domain].every(x=>x!=null)){
      status="light_domain_unconfirmed";
      if(p.same_light_domain===true){
        try {
          const ranges=[[p.linear_range_e_H,h],[p.linear_range_e_L,l]].map(([r,m])=>{
            if(!Array.isArray(r)||r.length!==2)fail("E_RANGE","linear_range");
            const lo=num(r[0],"linear_range",0);return [lo,num(r[1],"linear_range",lo,m.mu_e_sat)];
          });
          const target=num(p.snr_target,"snr_target",0,Infinity,true);
          const lo=Math.max(ranges[0][0],ranges[1][0]),hi=Math.min(ranges[0][1],ranges[1][1]);
          if(lo>hi)status="no_overlap";
          else if(sw>=Math.min(h.mu_e_sat,l.mu_e_sat))status="switch_at_or_above_saturation";
          else if(sw<lo||sw>hi)status="switch_outside_overlap";
          else if(ls<target)status="lcg_snr_below_target";
          else{status="ideal_upper_bound";comb=db(l.mu_e_sat/h.mu_e_min);}
        }catch(err){if(!err.code)throw err;status="invalid_endpoints_or_ranges";}
      }
    }
    let r=p.r_R??null, u=p.u_rR??null;
    if(r==null&&[p.signal_H,p.signal_L,p.var_H,p.var_L,p.cov_HL].some(v=>v!=null)){
      const x=num(p.signal_H,"signal_H",0,Infinity,true),y=num(p.signal_L,"signal_L",0,Infinity,true);
      const vx=num(p.var_H,"var_H",0),vy=num(p.var_L,"var_L",0),c=num(p.cov_HL??0,"cov_HL");
      if(Math.abs(c)>Math.sqrt(vx*vy))fail("E_RANGE","cov_HL");
      r=x/y;u=r*Math.sqrt(Math.max(0,vx/x**2+vy/y**2-2*c/(x*y)));
    }
    let rs=null,ind=null;
    if(r!=null)r=num(r,"r_R",0,Infinity,true);
    if(r!=null&&p.u_rK!=null&&u!=null){
      const sx=num(p.u_rK,"u_rK",0),sy=num(u,"u_rR",0),c=num(p.ratio_cov??0,"ratio_cov");
      if(Math.abs(c)>sx*sy)fail("E_RANGE","ratio_cov");
      ind=p.ratio_cov==null;
      rs=Math.abs(ratio-r)<=3*Math.sqrt(Math.max(0,sx*sx+sy*sy-2*c))?"compatible_with_equal_ratio":"not_compatible";
    }
    return {H:h,L:l,r_K:ratio,lcg_norm_a_dn:ratio*l.K,lcg_norm_b_dn2:ratio**2*l.b_dn2,dr_combined_ideal_db:comb,
            combined_status:status,linear_range_e_H:p.linear_range_e_H??null,linear_range_e_L:p.linear_range_e_L??null,
            snr_switch_hcg:hs,snr_switch_lcg:ls,snr_step_db:hs&&ls?db(hs/ls):null,
            mu_e_ratio_H_over_L:r?r/ratio:null,r_R:r,r_R_se:u,ratio_status:rs,ratio_estimates_assumed_independent:ind};
  },"theory","H L r_K dr_combined_ideal_db combined_status");

  function fit(x,y,w=x.map(()=>1)) {
    const sum=w.reduce((a,b)=>a+b,0);
    const xm=x.reduce((a,b,i)=>a+b*w[i],0)/sum,ym=y.reduce((a,b,i)=>a+b*w[i],0)/sum;
    const den=x.reduce((a,b,i)=>a+w[i]*(b-xm)**2,0);
    if(den<=0)fail("E_FIT_DEGENERATE","points");
    const ks=x.map((v,i)=>w[i]*(v-xm)/den),cs=ks.map((v,i)=>w[i]/sum-xm*v);
    const k=ks.reduce((a,v,i)=>a+v*(y[i]-ym),0);
    return [k,ym-k*xm,ks,cs];
  }
  const fitPtc=run((p,notes)=>{
    const d=p.ptc_points;
    const flowA="A_fixed_exposure",flowB="B_fixed_irradiance";
    if(!d||typeof d!=="object"||Object.keys(d).some(k=>![
      "schema","domain","adc_lsb_dn","white_level","ptc_flow","points","saturation_reference"
    ].includes(k)))fail("E_SHAPE","ptc_points");
    for(const field of ["schema","domain","adc_lsb_dn","white_level","ptc_flow","points"])
      if(!Object.hasOwn(d,field))fail("E_REQUIRED",field);
    pick(d.schema,"schema",["ptc-points/1.0"]);pick(d.domain,"domain",["raw"]);
    if(num(d.adc_lsb_dn,"adc_lsb_dn")!==1)fail("E_ADC_STEP_UNSUPPORTED","adc_lsb_dn");
    const w=levels(0,d.white_level),flow=pick(d.ptc_flow,"ptc_flow",[flowA,flowB]);
    const rule=pick(p.fit_rule??"emva_0_70_free_offset","fit_rule",["emva_0_70_free_offset","engineering_affine"]);
    const aff=rule==="engineering_affine",con=pick(p.convention??"A","convention",["A","B"]);
    const method=pick(p.method??"ols","method",["ols","wls_model"]);
    const fraction=num(p.fit_fraction??.7,"fit_fraction",0,1,true),q=num(p.quant_var_dn2??1/12,"quant_var_dn2",0);
    if(!Array.isArray(d.points))fail("E_SHAPE","points");
    if(!d.points.length)fail("E_EMPTY","points");
    const groups=new Map(),ids=new Set();
    const legal=["frame_correlation","row_noise","column_noise","spatial_correlation","illumination_drift","saturated"];
    const allowed=["point_id","exposure_s","n_pixels","mean_light","light_temporal_variance","frac_at_white","frac_at_zero",
                   "n_pixels_dark","dark_mean","dark_temporal_variance","dark_pair_id","black_level","flags"];
    const a=d.points.map((o,i)=>{
      const prefix="points["+i+"].";
      if(!o||typeof o!=="object"||Object.keys(o).some(f=>!allowed.includes(f)))fail("E_SHAPE","points["+i+"]");
      for(const field of allowed.slice(0,7))
        if(!Object.hasOwn(o,field))fail("E_REQUIRED",prefix+field);
      const id=o.point_id;
      if(typeof id!=="string"||!id||ids.has(id))fail("E_RANGE",prefix+"point_id");ids.add(id);
      const t=num(o.exposure_s,prefix+"exposure_s",0,Infinity,true);
      const n=num(o.n_pixels,prefix+"n_pixels",2),ml=num(o.mean_light,prefix+"mean_light",0,w);
      if(!Number.isInteger(n))fail("E_RANGE",prefix+"n_pixels");
      const far=num(o.frac_at_white,prefix+"frac_at_white",0,1);
      num(o.frac_at_zero,prefix+"frac_at_zero",0,1);
      const vl=num(o.light_temporal_variance,prefix+"light_temporal_variance");
      if(vl<0)fail("E_NEGATIVE_VARIANCE",prefix+"light_temporal_variance");
      const f=o.flags??[];
      if(!Array.isArray(f)||f.some(z=>!legal.includes(z)))fail("E_RANGE",prefix+"flags");
      let md=o.dark_mean??null,vd=o.dark_temporal_variance??null,g=o.dark_pair_id??null,nd=o.n_pixels_dark??n;
      if([md,vd,g].some(v=>v==null)){
        if(!(aff&&con==="B")||[md,vd,g].some(v=>v!=null))fail("E_NO_MATCHED_DARK",prefix+"dark_temporal_variance");
        if(o.n_pixels_dark!=null)fail("E_NO_MATCHED_DARK",prefix+"n_pixels_dark");
      }else{
        num(md,prefix+"dark_mean",0,w);num(vd,prefix+"dark_temporal_variance");
        if(vd<0)fail("E_NEGATIVE_VARIANCE",prefix+"dark_temporal_variance");
        if(typeof g!=="string"||!g)fail("E_RANGE",prefix+"dark_pair_id");
        if(!Number.isInteger(nd)||nd<2)fail("E_RANGE",prefix+"n_pixels_dark");
        const prev=groups.get(g);
        if(prev&&(prev.md!==md||prev.vd!==vd||prev.nd!==nd||prev.t!==t))fail("E_DARK_GROUP_INCONSISTENT",prefix+"dark_pair_id");
        groups.set(g,{md,vd,nd,t});
      }
      const bl=o.black_level??null;
      if(bl!=null&&num(bl,prefix+"black_level",0)>=w)fail("E_BL_GE_WHITE",prefix+"black_level");
      const xbase=aff&&con==="B"?bl:md;
      if(xbase==null)fail("E_REQUIRED",prefix+"black_level");
      const u=vd==null?null:vl-vd;
      return {id,t,n,ml,far,vl,md,vd,g,nd,f,u,x:ml-xbase,y:aff?vl:u};
    });
    if((flow===flowA||(aff&&con==="A"))&&new Set(a.map(v=>v.t)).size>1)fail("E_CONVENTION_REQUIRES_FIXED_T","points");
    const ref=d.saturation_reference;
    if(ref!==undefined){
      if(ref===null||Object.keys(ref).sort().join()!=="dark_mean,frac_at_white,mean_light")fail("E_SHAPE","saturation_reference");
      num(ref.frac_at_white,"saturation_reference.frac_at_white",.001,.002);
      num(num(ref.mean_light,"saturation_reference.mean_light",0,w)-num(ref.dark_mean,"saturation_reference.dark_mean",0,w),"saturation_reference",0,Infinity,true);
    }
    const satPoint=ref??a.find(v=>v.far>=.001&&v.far<=.002&&v.md!=null);
    if(p.mu_sat_dn==null&&!satPoint)fail("E_REQUIRED","mu_sat_dn");
    const sat=num(p.mu_sat_dn??(ref?ref.mean_light-ref.dark_mean:satPoint.ml-satPoint.md),"mu_sat_dn",0,Infinity,true);
    const white=bool(p.noise_whiteness_confirmed??false,"noise_whiteness_confirmed")&&a.every(v=>!v.f.some(x=>legal.slice(0,4).includes(x)));
    const selected=[],excluded=[],eligible=[],x_gate=[],x_se_dn=[],u_se_dn2=[];
    a.forEach((v,i)=>{
      const sx=white&&v.vd!=null?v.vl/(2*v.n)+v.vd/(2*v.nd):null;
      x_se_dn.push(sx!=null&&!aff?Math.sqrt(sx):null);
      u_se_dn2.push(sx!=null&&!aff?Math.sqrt(2*v.vl**2/v.n+2*v.vd**2/v.nd):null);
      const bad=!aff&&(v.x<=0||(sx!=null&&sx>v.x*v.x/10000));
      x_gate.push(bad?"excluded_x_error":sx==null||aff?"unverified":"used");
      if(v.f.includes("frame_correlation"))notes.push(["warn","W_FRAME_CORRELATION","points["+i+"]"]);
      if(bad)notes.push(["warn","W_X_ERROR","points["+i+"]"]);
      let why=bad?"x_error":v.x<0||v.x>fraction*sat?"fit_range":null;
      if(!why){eligible.push(v);if(v.far>.002||v.f.includes("illumination_drift")||v.f.includes("saturated"))why="capture_quality";}
      if(why)excluded.push({point_id:v.id,reason:why});else selected.push(v);
    });
    const xs=selected.map(v=>v.x),ys=selected.map(v=>v.y),cnt=new Set(xs).size;
    if(cnt<3)fail(selected.length<3||cnt>1?"E_FIT_TOO_FEW_POINTS":"E_FIT_DEGENERATE","points");
    const base=fit(xs,ys);
    let [k,c,ks,cs]=base, actual="ols";
    const ci=white&&!aff;
    if(method==="wls_model"){
      let fallback=aff?"engineering_affine":ci?null:"dark_or_white_noise_unconfirmed";
      if(!fallback){
        const groupsUsed=[...new Set(selected.map(v=>v.g))].sort().map(id=>groups.get(id));
        const pooled=groupsUsed.reduce((s,v)=>s+(v.nd-1)*v.vd,0)/groupsUsed.reduce((s,v)=>s+v.nd-1,0);
        for(let iter=0;iter<2;iter++){
          const pred=xs.map(x=>k*x+c+pooled);
          if(pred.some(v=>v<=0)){fallback="nonpositive_prediction";[k,c,ks,cs]=base;break;}
          [k,c,ks,cs]=fit(xs,ys,pred.map((v,i)=>1/(2*v*v/selected[i].n+2*pooled**2/selected[i].nd)));
        }
      }
      if(fallback)notes.push(["warn","W_WLS_FALLBACK",fallback]);else actual="wls_model";
    }
    if(k<=0)fail("E_FIT_NONPOSITIVE_SLOPE","points");
    function se(coeff){
      const grouped=new Map(); let v=0;
      selected.forEach((p,i)=>{const c=coeff[i];v+=c*c*2*p.vl**2/p.n;grouped.set(p.g,(grouped.get(p.g)??0)+c);});
      grouped.forEach((c,g)=>{const a=groups.get(g);v+=c*c*2*a.vd**2/a.nd;});
      return Math.sqrt(v);
    }
    const sk=ci?se(ks):null,sc=ci?se(cs):null;
    if(c<0&&(aff||sc==null||c< -1.96*sc))notes.push(["warn",aff?"W_NEGATIVE_B":"W_NEGATIVE_INTERCEPT"]);
    let vd=null,v0=null,floor=null,dt=null,rn=null,st="not_available",sr="not_available";
    const g=[...groups.keys()].sort().map(id=>groups.get(id));
    if(flow===flowA&&g.length){
      vd=g.reduce((s,v)=>s+v.vd*(v.nd-1),0)/g.reduce((s,v)=>s+v.nd-1,0);
      [dt,st]=darkNoise(vd,k,1,q);floor=Math.sqrt(vd)/k;
    }else if(flow===flowB){
      vd=a.map(v=>v.vd);
      if(new Set(g.map(v=>v.t)).size>=3){const [s,b]=fit(g.map(v=>v.t),g.map(v=>v.vd));
        if(s>=0&&b>=0){v0=b;[rn,sr]=darkNoise(b,k,1,q);floor=Math.sqrt(b)/k;}}
      if(v0==null&&g.length)notes.push(["err","E_DARK_EXTRAPOLATION_FAILED","var_dark_dn2_t0"]);
    }
    const order=selected.map(v=>[v.x,v.y]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    const dif=[];
    for(let i=1;i<order.length;i++){
      const [x1,y1]=order[i-1],[x2,y2]=order[i];
      if(x1!==x2)dif.push(Math.abs((y2-y1)/(x2-x1)-k)/k);
    }
    const dev=dif.reduce((a,b)=>a+b,0)/dif.length;
    if(dev>.03)notes.splice(notes.length-(v0==null&&flow===flowB&&g.length?1:0),0,["warn","W_NONLINEAR"]);
    if(st==="upper_bound"||sr==="upper_bound")notes.push(["warn","W_LOW_DARK_NOISE"]);
    const alt=new Set(eligible.map(v=>v.x)).size>=3?fit(eligible.map(v=>v.x),eligible.map(v=>v.y)):null;
    return {K_dn_per_e:aff?null:k,inv_K_e_per_dn:1/k,a_dn:aff?k:null,b_affine_dn2:aff?c:null,convention:aff?con:null,
      resid_intercept_dn2:aff?null:c,K_se:sk,resid_intercept_se:sc,K_ci95:sk==null?null:[k-1.96*sk,k+1.96*sk],
      ci_kind:ci?"gaussian_iid_pixel_sandwich":null,u_dn2:a.map(v=>v.u),u_se_dn2,x_se_dn,x_gate,
      var_dark_dn2:vd,var_dark_dn2_t0:v0,temporal_dark_noise_e_at_t:dt,temporal_dark_noise_status:st,
      read_noise_e:rn,read_noise_status:sr,input_referred_total_floor_e:floor,n_used:xs.length,x_max_used_dn:Math.max(...xs),
      mu_sat_dn:sat,method:actual,excluded,fit_rule:rule+(fraction!==.7?"_custom":""),
      residuals_dn2:ys.map((y,i)=>y-k*xs[i]-c),linearity_dev_simplified:dev,
      unexcluded:alt?{slope:alt[0],intercept:alt[1]}:null};
  },"analysis","K_dn_per_e inv_K_e_per_dn resid_intercept_dn2 K_se K_ci95 temporal_dark_noise_e_at_t read_noise_e");
  const stackCorrect=run((p,notes)=>{
    const L=num(p.L,"L",1);
    if(!Number.isSafeInteger(L))fail("E_RANGE","L");
    const corrected=num(p.s2_measured,"s2_measured")-num(p.sigma2,"sigma2",0)*num(p.h??1,"h",0)/L;
    if(corrected<0)notes.push(["warn","W_NEGATIVE_COMPONENT"]);
    return {corrected};
  },"analysis","corrected");
  const darkFromVariance=run((p,notes)=>{
    const v=num(p.var_dark_dn2,"var_dark_dn2",0),k=num(p.K,"K",0,Infinity,true);
    const step=num(p.adc_lsb_dn??1,"adc_lsb_dn",0,Infinity,true);
    const [sigma_d_e,status]=darkNoise(v,k,step,num(p.quant_var_dn2??step**2/12,"quant_var_dn2",0));
    if(status==="upper_bound")notes.push(["warn","W_LOW_DARK_NOISE"]);
    return {sigma_d_e,status};
  },"analysis","sigma_d_e");
  const api={noiseModel,noiseMetrics,normalizeExposure,compareConversionGain,fitPtc,stackCorrect,darkFromVariance};
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.SensorNoiseCalculator=api;
})(globalThis);
