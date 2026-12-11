/* Monochromatic, ideal-model optics calculators for browsers and Node. */
(function (root, factory) {
    "use strict";
    if (typeof module === "object" && module.exports) module.exports = factory();
    else root.OpticsCalculator = factory();
})(typeof globalThis === "object" ? globalThis : this, function () {
    "use strict";

    class Invalid extends Error {
        constructor(code, field, diag) {
            super(code);
            Object.assign(this, {code, field, diag});
        }
    }

    const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
    const isRecord = x => x !== null && typeof x === "object" && !Array.isArray(x);
    const number = x => typeof x === "number" && Number.isFinite(x);
    const rad = deg => deg*(Math.PI/180);
    const deg = radians => radians*(180/Math.PI);

    function codepointOrder(a,b) {
        const left=Array.from(a), right=Array.from(b);
        for (let i=0; i<Math.min(left.length,right.length); i++) {
            const diff=left[i].codePointAt(0)-right[i].codePointAt(0);
            if (diff) return diff;
        }
        return left.length-right.length;
    }

    function validate(p, schema, required=[]) {
        if (!isRecord(p)) throw new Invalid("E_SHAPE","params");
        const unknown=Object.keys(p).filter(k=>!own(schema,k)).sort(codepointOrder);
        if (unknown.length) throw new Invalid("E_UNSUPPORTED_FIELD",unknown[0]);
        for (const k of Object.keys(schema)) {
            if (required.includes(k) && (!own(p,k) || p[k]===null)) throw new Invalid("E_REQUIRED",k);
        }
        const leaves=[];
        for (const [k,rule] of Object.entries(schema)) {
            if (!own(p,k)) continue;
            const value=p[k];
            if (!rule.startsWith("array")) {
                leaves.push([k,value,rule]);
                continue;
            }
            const [,limit,width]=rule.split(":").map(Number);
            if (!Array.isArray(value)||value.length>limit) throw new Invalid("E_SHAPE",k);
            if (!value.length) throw new Invalid("E_EMPTY",k);
            for (let i=0;i<value.length;i++) {
                const row=value[i], path=k+"["+i+"]";
                if (!width) leaves.push([path,row,"nonneg"]);
                else {
                    if (!Array.isArray(row)||row.length!==width) throw new Invalid("E_SHAPE",path);
                    for (let j=0;j<width;j++) leaves.push([path+"["+j+"]",row[j],"num"]);
                }
            }
        }
        for (const [path,value,rule] of leaves) {
            if (rule==="nullable" && value===null) continue;
            if (rule.startsWith("@") || rule==="str" || rule==="bool") {
                if (typeof value!==(rule==="bool"?"boolean":"string")) throw new Invalid("E_RANGE",path);
            } else if (!number(value)) throw new Invalid("E_NONFINITE",path);
        }
        const bounds={wavelength:[200,2000,true],angle:[0,90,false],azimuth:[0,360,false],fraction:[0,1,true]};
        for (const [path,value,rule] of leaves) {
            if (rule.startsWith("@") && !rule.slice(1).split("|").includes(value)) throw new Invalid("E_RANGE",path);
            if (rule==="pos" && value<=0) throw new Invalid("E_NONPOSITIVE",path);
            if (["int","count","index"].includes(rule) &&
                (!Number.isInteger(value) || rule==="count" && value<1 || rule==="index" && value<0)) {
                throw new Invalid("E_RANGE",path);
            }
            if (rule==="nonneg" && value<0) throw new Invalid("E_RANGE",path);
            if (own(bounds,rule)) {
                const [lo,hi,closed]=bounds[rule];
                if (value<lo || value>hi || !closed && value===hi || rule==="angle" && value===0) {
                    throw new Invalid("E_RANGE",path);
                }
            }
        }
        return Object.assign(Object.create(null),p);
    }

    function finiteOutput(value,path) {
        if (typeof value==="number") {
            if (!Number.isFinite(value)) throw new Invalid("E_NUMERIC_OVERFLOW",path);
            return value===0?0:value;
        }
        if (Array.isArray(value)) return value.map((v,i)=>finiteOutput(v,path+"["+i+"]"));
        if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,finiteOutput(v,path+"."+k)]));
        return value===undefined?null:value;
    }

    function response(fields,compute) {
        const keys=fields?fields.split(" "):[];
        const result={v:Object.fromEntries(keys.map(k=>[k,null])),notes:[["info","W_MODEL_IDEAL"]],invalid:[],label:"theory"};
        const notes=[];
        try {
            if (!compute) throw new Invalid("E_UNSUPPORTED_ENTRY","entry");
            const v=compute(notes);
            result.v=Object.fromEntries(keys.map(k=>[k,finiteOutput(v[k],k)]));
            result.notes.push(...notes);
        } catch (error) {
            if (!(error instanceof Invalid)) throw error;
            result.notes.push(["err","invalid"],["err",error.code,error.field]);
            result.invalid=[error.field];
            if (error.diag) result.diag=error.diag;
        }
        return result;
    }

    function positiveDerived(value,field) {
        if (!number(value) || value<=0) throw new Invalid("E_NUMERIC_OVERFLOW",field);
        return value;
    }
    function hypot2(x,y) {
        const high=Math.max(Math.abs(x),Math.abs(y)),low=Math.min(Math.abs(x),Math.abs(y));
        if (!high||!number(high)) return high;
        const ratio=low/high;
        return high*Math.sqrt(1+ratio*ratio);
    }
    function atan2Forward(y,x) {
        const a=Math.abs(y);
        const angle=a<=x?(x?atanUnit(a/x):0):Math.PI/2-atanUnit(x/a);
        return y<0?-angle:angle;
    }

    function note(notes,code,field) {
        const item=[code.startsWith("W_")?"warn":"info",code];
        if (field!==undefined) item.push(field);
        notes.push(item);
    }

    // BigInt rationals also support certified angle and polynomial predicates.
    const bits=new DataView(new ArrayBuffer(8));
    const fractionMask=(1n<<52n)-1n;
    const ONE=[1n,1n], ZERO=[0n,1n];
    const absBig=n=>n<0n?-n:n;
    function gcd(a,b) {
        a=absBig(a); b=absBig(b);
        while (b) [a,b]=[b,a%b];
        return a;
    }
    function rational(n,d=1n) {
        if (!n) return ZERO;
        const g=gcd(n,d)*(d<0n?-1n:1n);
        return [n/g,d/g];
    }
    const add=([a,b],[c,d])=>rational(a*d+b*c,b*d);
    const sub=([a,b],[c,d])=>rational(a*d-b*c,b*d);
    const mul=([a,b],[c,d])=>rational(a*c,b*d);
    const div=([a,b],[c,d])=>rational(a*d,b*c);
    const cmp=([a,b],[c,d])=>a*d-b*c;
    const negate=([a,b])=>[-a,b];
    const sq=q=>mul(q,q);
    const size=n=>absBig(n).toString(2).length;
    const raw=n=>{bits.setFloat64(0,n);return bits.getBigUint64(0);};
    const fromRaw=n=>{bits.setBigUint64(0,n);return bits.getFloat64(0);};
    function exact(value) {
        const word=raw(value), exp=Number((word>>52n)&2047n);
        const mantissa=((word&fractionMask)+(exp?1n<<52n:0n))*((word>>63n)?-1n:1n);
        const shift=(exp||1)-1075;
        return shift>=0?rational(mantissa<<BigInt(shift)):rational(mantissa,1n<<BigInt(-shift));
    }

    function rounded([num,den]) {
        if (!num) return 0;
        const sign=num<0n?1n<<63n:0n;
        num=absBig(num);
        let e=size(num)-size(den);
        if (e>=0 ? num<(den<<BigInt(e)) : (num<<BigInt(-e))<den) e--;
        if (e>1023) return fromRaw(sign|(2047n<<52n));
        const shift=52-Math.max(e,-1022);
        const n=shift>=0?num<<BigInt(shift):num;
        const d=shift>=0?den:den<<BigInt(-shift);
        let q=n/d;
        const twice=2n*(n%d);
        if (twice>d || twice===d && (q&1n)) q++;
        if (e< -1022) return fromRaw(sign|q);
        if (q===1n<<53n) { q>>=1n; e++; }
        if (e>1023) return fromRaw(sign|(2047n<<52n));
        return fromRaw(sign|(BigInt(e+1023)<<52n)|(q&fractionMask));
    }

    const PROJECTIONS="@rectilinear|equidistant|equisolid|stereographic|orthographic";
    const DIMENSIONS={n_x:"count",n_y:"count",pitch_um:"pos",width_mm:"pos",height_mm:"pos"};
    const CROP={crop_n_x:"count",crop_n_y:"count",crop_x0:"index",crop_y0:"index",binning:"count"};
    const RESIZE={resize_out_n_x:"count",resize_out_n_y:"count"};
    const SIZE_OUTPUT="width_mm height_mm diag_mm native_pitch_um binned_n_x binned_n_y binned_pitch_um "+
        "out_n_x out_n_y out_sample_pitch_x_um out_sample_pitch_y_um";
    const GEOMETRY_OUTPUT="optical_format "+SIZE_OUTPUT+" s_i_mm m focus_extension_mm hfov_deg vfov_deg "+
        "dfov_deg f_mm_for_target fx_px fy_px fx_px_at_infinity fy_px_at_infinity object_field_w_mm object_field_h_mm";
    function requiredDimensions(p,schema) {
        if (Object.keys(p).some(k=>!own(schema,k))) return [];
        const pixel=["n_x","n_y","pitch_um",...Object.keys(CROP),...Object.keys(RESIZE)].some(k=>own(p,k));
        const direct=own(p,"width_mm")||own(p,"height_mm");
        if (pixel) return ["n_x","n_y","pitch_um",...(direct?["width_mm","height_mm"]:[])];
        return !direct&&own(p,"optical_format")?[]:["width_mm","height_mm"];
    }

    function sensor(p) {
        if (!own(p,"n_x")) {
            if (!own(p,"width_mm")) throw new Invalid("E_FORMAT_NOT_DIMENSION","optical_format");
            const {width_mm,height_mm}=p;
            return [{width_mm,height_mm,diag_mm:hypot2(width_mm,height_mm)},null];
        }
        const pitch=p.pitch_um, scale=pitch/1000;
        const nx=p.n_x, ny=p.n_y;
        for (const [key,n] of [["width_mm",nx],["height_mm",ny]]) {
            const native=n*scale;
            if (own(p,key)&&Math.abs(p[key]-native)>1e-9*Math.max(p[key],native)) throw new Invalid("E_INPUT_CONFLICT",key);
        }
        const axes=[];
        for (const [axis,n] of [["x",nx],["y",ny]]) {
            const count=p["crop_n_"+axis]??n;
            if (count>n) throw new Invalid("E_RANGE","crop_n_"+axis);
            const gap=n-count, key="crop_"+axis+"0";
            if (!own(p,key)&&gap%2) throw new Invalid("E_REQUIRED",key);
            const start=p[key]??gap/2;
            if (start>gap) throw new Invalid("E_RANGE",key);
            axes.push([n,count,start]);
        }
        const binning=p.binning??1;
        if (axes.some(([,count])=>count%binning)) throw new Invalid("E_RANGE","binning");
        const [[,cx],[,cy]]=axes, bx=cx/binning, by=cy/binning;
        const ox=p.resize_out_n_x??bx, oy=p.resize_out_n_y??by;
        const w=cx*scale,h=cy*scale,bp=pitch*binning;
        return [{width_mm:w,height_mm:h,diag_mm:hypot2(w,h),native_pitch_um:pitch,
                 binned_n_x:bx,binned_n_y:by,binned_pitch_um:bp,out_n_x:ox,out_n_y:oy,
                 out_sample_pitch_x_um:ox===bx?bp:pitch*(cx/ox),
                 out_sample_pitch_y_um:oy===by?bp:pitch*(cy/oy)},[axes,scale]];
    }

    function conjugate(f,s,field) {
        if (s==null) return [f,0,0];
        if (s<=f) throw new Invalid("E_OBJECT_INSIDE_FOCUS",field);
        const m=f/(s-f), extension=f*m;
        return [f+extension,-m,extension];
    }
    const workingNumber=(n,m,pupil)=>n*(1+m/pupil);
    const offCenter=roi=>roi!==null && roi[0].some(([n,count,start])=>start!==(n-count)/2);

    function fovs(size,roi,projection,scale,notes) {
        const keys=["hfov_deg","vfov_deg","dfov_deg"];
        if (offCenter(roi)) {
            note(notes,"I_FOV_ASYMMETRIC");
            if (projection!=="rectilinear") return {hfov_deg:null,vfov_deg:null,dfov_deg:null};
            const [axes,pitch]=roi;
            const [h,v]=axes.map(([n,count,start])=>deg(atan2Forward((start+count-n/2)*pitch,scale)-
                                                        atan2Forward((start-n/2)*pitch,scale)));
            return {hfov_deg:h,vfov_deg:v,dfov_deg:null};
        }
        const output={};
        ["width_mm","height_mm","diag_mm"].forEach((key,i)=>{
            const radius=size[key]/2, r=radius/scale;
            let angle=null;
            if (projection==="rectilinear") angle=atan2Forward(radius,scale);
            else if (projection==="stereographic") angle=2*atan2Forward(radius/2,scale);
            else if (projection==="equidistant"&&r<Math.PI) angle=r;
            else if (projection==="equisolid"&&r<2) angle=2*atan2Forward(r/2,Math.sqrt((1-r/2)*(1+r/2)));
            else if (projection==="orthographic"&&r<=1) angle=atan2Forward(r,Math.sqrt((1-r)*(1+r)));
            if (angle===null) note(notes,"W_PROJECTION_AXIS_DOMAIN",keys[i]);
            output[keys[i]]=angle===null?null:deg(2*angle);
        });
        if (Object.values(output).every(x=>x===null)) throw new Invalid("E_PROJECTION_DOMAIN","projection");
        return output;
    }

    function focalForTarget(size,projection,axis,target,s,roi) {
        const upper=["rectilinear","orthographic"].includes(projection)?180:360;
        if (offCenter(roi)||target<=0||target>upper||target===upper&&projection!=="orthographic") {
            throw new Invalid("E_FOV_DOMAIN","target_fov_deg");
        }
        const t=rad(target/2), radius=size[{h:"width_mm",v:"height_mm",d:"diag_mm"}[axis]]/2;
        const denominator={rectilinear:()=>Math.tan(t),equidistant:()=>t,equisolid:()=>2*Math.sin(t/2),
                           stereographic:()=>2*Math.tan(t/2),orthographic:()=>Math.sin(t)}[projection]();
        const g=radius/denominator;
        return s==null?g:g<=s?g/(1+g/s):s/(1+s/g);
    }

    function geometry(params) {
        const schema={f_mm:"pos",target_fov_deg:"num",fov_axis:"@h|v|d",...DIMENSIONS,optical_format:"str",
                      ...CROP,...RESIZE,s_o_mm:"nullable",projection:PROJECTIONS};
        return response(GEOMETRY_OUTPUT,notes=>{
            const required=isRecord(params)?requiredDimensions(params,schema):[];
            if (isRecord(params)) {
                if (params.target_fov_deg!=null) required.push("target_fov_deg","fov_axis");
                else if (!(own(params,"optical_format")&&Object.keys(params).length===1)) required.push("f_mm");
            }
            const p=validate(params,schema,required);
            const [size,roi]=sensor(p), target=p.target_fov_deg;
            let f=p.f_mm;
            if (target!==undefined&&f!==undefined) throw new Invalid("E_INPUT_CONFLICT","target_fov_deg");
            const projection=p.projection??"rectilinear", s=p.s_o_mm;
            if (s!=null&&projection!=="rectilinear") throw new Invalid("E_FINITE_CONJUGATE_UNSUPPORTED","s_o_mm");
            if (target!==undefined) f=focalForTarget(size,projection,p.fov_axis,target,s,roi);
            const [si,m,extension]=conjugate(f,s,"s_o_mm");
            if (Math.abs(m)>0.1) note(notes,"W_PARAXIAL_LIMIT","m");
            const v={...size,optical_format:p.optical_format,s_i_mm:si,m,focus_extension_mm:extension,
                     f_mm_for_target:target===undefined?null:f,...fovs(size,roi,projection,si,notes)};
            if (target!==undefined) v[{h:"hfov_deg",v:"vfov_deg",d:"dfov_deg"}[p.fov_axis]]=target;
            if (roi===null) note(notes,"I_NO_PITCH","native_pitch_um");
            else for (const axis of ["x","y"]) {
                const pitch=v["out_sample_pitch_"+axis+"_um"]/1000;
                v["f"+axis+"_px"]=si/pitch;
                v["f"+axis+"_px_at_infinity"]=f/pitch;
            }
            if (s!=null) {
                v.object_field_w_mm=size.width_mm*(s/si);
                v.object_field_h_mm=size.height_mm*(s/si);
            }
            return v;
        });
    }

    function intrinsics_transform(params) {
        const schema={fx:"pos",fy:"pos",cx:"num",cy:"num",crop_x0:"int",crop_y0:"int",
                      scale_x:"pos",scale_y:"pos",convention:"@half_pixel|origin",
                      sample_origin_u0:"num",sample_origin_v0:"num"};
        return response("fx fy cx cy A",notes=>{
            const required=["fx","fy","cx","cy","scale_x","scale_y","convention"];
            const origins=["sample_origin_u0","sample_origin_v0"];
            const custom=isRecord(params)&&origins.some(k=>own(params,k));
            if (custom) required.push(...origins);
            const p=validate(params,schema,required);
            const {scale_x:sx,scale_y:sy}=p;
            const half=!custom&&p.convention==="half_pixel"?0.5:0;
            const x0=p.sample_origin_u0??p.crop_x0??0, y0=p.sample_origin_v0??p.crop_y0??0;
            return {fx:p.fx*sx,fy:p.fy*sy,cx:(p.cx-x0+half)*sx-half,cy:(p.cy-y0+half)*sy-half,
                    A:[[sx,0,(half-x0)*sx-half],[0,sy,(half-y0)*sy-half],[0,0,1]]};
        });
    }

    const DOF_OUTPUT="H_mm h near_mm far_mm far_infinite dof_mm N_w depth_of_focus_half_um "+
        "depth_of_focus_total_um coc_um_used";
    function depth_of_field(params) {
        const schema={f_mm:"pos",N:"pos",coc_um:"pos",s_mm:"num",pupil_mag:"pos"};
        return response(DOF_OUTPUT,notes=>{
            const p=validate(params,schema,["f_mm","N","coc_um","s_mm"]);
            const [f,n,cum,s,pupil]=Object.keys(schema).map(k=>exact(p[k]??1));
            if (cmp(s,f)<=0n) throw new Invalid("E_OBJECT_INSIDE_FOCUS","s_mm");
            const c=div(cum,[1000n,1n]), a=sq(f), distance=sub(s,f);
            const nc=mul(n,c), b=mul(nc,distance), r=sub(a,b);
            const inf=r[0]<=0n, sa=mul(s,a), near=div(sa,add(a,b)), far=inf?null:div(sa,r);
            const nw=mul(n,add(ONE,div(f,mul(distance,pupil)))), focus=mul(nw,cum);
            if (inf) note(notes,"W_FAR_INFINITE","far_mm");
            return {H_mm:rounded(add(f,div(a,nc))),h:rounded(div(b,a)),near_mm:rounded(near),
                    far_mm:inf?null:rounded(far),far_infinite:inf,dof_mm:inf?null:rounded(sub(far,near)),
                    N_w:rounded(nw),depth_of_focus_half_um:rounded(focus),
                    depth_of_focus_total_um:rounded(mul(focus,[2n,1n])),coc_um_used:p.coc_um};
        });
    }

    const DIFFRACTION_OUTPUT="airy_r1_um airy_diameter_um fwhm_um ee_first_ring psf_peak_per_um2 "+
        "airy_diameter_over_pitch cutoff_cy_mm nyquist_cy_mm Q nyquist_over_cutoff mtf_diff mtf_pix "+
        "mtf_product mtf_at_nyquist nu_cy_mm alias_cy_mm aliasing_possible regime";
    function sampling(wave,nw,pitch,notes) {
        const Q=(wave*nw)/(pitch*1000), risk=Q<2;
        if (risk) note(notes,"W_ALIASING_POSSIBLE","Q");
        return {Q,nyquist_over_cutoff:Q/2,aliasing_possible:risk,
                regime:Math.abs(Q-2)<=2e-12?"Q=2":risk?"Q<2":"Q>2"};
    }
    // Cutoff is checked first (M08 step 1); Nyquist is checked in output order.
    function frequencies(wave,nw,pitch) {
        return [positiveDerived(1e6/(wave*nw),"cutoff_cy_mm"),500/pitch];
    }
    function atanUnit(x) {
        const reduced=x>0.41421356237309503, t=reduced?(x-1)/(x+1):x, square=-t*t;
        let series=0;
        for (let i=23;i>=0;i--) series=1/(2*i+1)+square*series;
        const angle=t*series;
        return reduced?Math.PI/4+angle:angle;
    }
    function sinReduced(x) {
        const square=-x*x;
        let term=x, total=x;
        for (let i=1;i<14;i++) {
            term*=square/((2*i)*(2*i+1));
            total+=term;
        }
        return total;
    }
    function opticalMtf(nu,cutoff) {
        if (nu>=cutoff) return 0;
        const s=nu/cutoff;
        if (s<=0.9) {
            const chord=Math.sqrt((1-s)*(1+s));
            const angle=s<chord?Math.PI/2-atanUnit(s/chord):atanUnit(chord/s);
            return (2/Math.PI)*(angle-s*chord);
        }
        const eps=(cutoff-nu)/cutoff, x=4*atanUnit(Math.sqrt((eps/2)/(1-eps/2)));
        let term=x*x*x/6, total=term, order=3;
        while (term) {
            term*= -x*x/((order+1)*(order+2));
            total+=term;
            order+=2;
            if (Math.abs(term)<1e-17*Math.abs(total)) break;
        }
        return total/Math.PI;
    }
    function pixelMtf(nu,aperture) {
        const x=(aperture/1000)*nu;
        // Both factors are finite binary64 values, so the exact product is
        // M*2^E with M<2^106. Rounding overflows only when the product is at
        // least 2^1023, so E>=918 and the product is an even integer: sinpi is
        // exactly 0 and so is the transfer value.
        if (!number(x)) return 0;
        if (x<1e-8) return 1-(Math.PI*x)**2/6;
        const f=x%1;
        return f?Math.min(1,(sinReduced(Math.PI*Math.min(f,1-f))/Math.PI)/x):0;
    }
    function transfer(nu,cutoff,aperture) {
        const diff=opticalMtf(nu,cutoff),pix=pixelMtf(nu,aperture);
        return {diff,pix,product:diff*pix};
    }
    function diffraction_mtf(params) {
        const schema={lambda_nm:"wavelength",N_w:"pos",pitch_um:"pos",aperture_um:"pos",nu_cy_mm:"array:4096:0"};
        return response(DIFFRACTION_OUTPUT,notes=>{
            const p=validate(params,schema,["lambda_nm","N_w","pitch_um"]);
            const {lambda_nm:wave,N_w:nw,pitch_um:pitch}=p, aperture=p.aperture_um??pitch;
            if (aperture>pitch) throw new Invalid("E_RANGE","aperture_um");
            const [cutoff,nyquist]=frequencies(wave,nw,pitch);
            const length=(wave*nw)/1000, radius=1.2196698912665044549*length;
            const v={airy_r1_um:radius,airy_diameter_um:2*radius,fwhm_um:1.0289939699621880515*length,
                     ee_first_ring:0.83778486917331435451,psf_peak_per_um2:((Math.PI/4)/length)/length,
                     airy_diameter_over_pitch:2*radius/pitch,cutoff_cy_mm:cutoff,nyquist_cy_mm:nyquist,
                     ...sampling(wave,nw,pitch,notes)};
            // Scalar outputs precede the frequency arrays in the output table:
            // report the first unrepresentable one before building the grid.
            DIFFRACTION_OUTPUT.split(" ").forEach(k=>{ if (k in v) finiteOutput(v[k],k); });
            let grid=p.nu_cy_mm;
            if (!grid) {
                const top=positiveDerived(1.2*Math.max(cutoff,nyquist),"nu_cy_mm[120]");
                grid=Array.from({length:121},(_,i)=>top<=1e306?i*top/120:(i/120)*top);
                grid[120]=top;
            }
            const diff=[],pix=[],product=[],alias=[];
            grid.forEach((nu,i)=>{
                const t=transfer(nu,cutoff,aperture);
                diff.push(t.diff); pix.push(t.pix); product.push(t.product);
                if (nu>=cutoff) note(notes,"W_ABOVE_CUTOFF","nu_cy_mm["+i+"]");
                const rate=2*nyquist;
                const r=nu%rate;
                alias.push(number(rate)?Math.min(r,rate-r):nu<=nyquist?nu:nyquist-(nu-nyquist));
            });
            return {...v,mtf_diff:diff,mtf_pix:pix,mtf_product:product,nu_cy_mm:grid,alias_cy_mm:alias,
                    mtf_at_nyquist:transfer(nyquist,cutoff,aperture)};
        });
    }

    function evaluate(coeff,x) {
        return coeff.reduceRight((acc,c)=>acc*x+c,0);
    }
    function evaluateExact(coeff,x) {
        return coeff.reduceRight((acc,c)=>add(mul(acc,x),c),ZERO);
    }
    function trimExact(p) {
        while (p.length && p[p.length-1][0]===0n) p.pop();
        return p;
    }
    function sturm(poly) {
        const sequence=[trimExact(poly)];
        const derivative=trimExact(poly.slice(1).map((c,i)=>mul(c,[BigInt(i+1),1n])));
        if (derivative.length) sequence.push(derivative);
        while (sequence.length>1) {
            const [a,b]=sequence.slice(-2), rem=a.slice();
            while (rem.length>=b.length) {
                const offset=rem.length-b.length, lead=div(rem[rem.length-1],b[b.length-1]);
                for (let i=0;i<b.length;i++) rem[i+offset]=sub(rem[i+offset],mul(lead,b[i]));
                trimExact(rem);
            }
            if (!rem.length) break;
            sequence.push(rem.map(negate));
        }
        return sequence;
    }
    function variations(seq,x) {
        let last=0,count=0;
        for (const p of seq) {
            const q=x===null?p[p.length-1]:evaluateExact(p,x);
            const sign=q[0]>0n?1:q[0]<0n?-1:0;
            if (sign) {
                if (last && last!==sign) count++;
                last=sign;
            }
        }
        return count;
    }
    function firstRoot(coeff,upper) {
        if (!coeff.some(Boolean)) return null;
        const seq=sturm([ONE,...coeff.map((c,i)=>mul(exact(c),[BigInt(2*i+3),1n]))]);
        const start=variations(seq,ZERO), limit=upper===null?null:sq(exact(upper));
        if (start===variations(seq,limit)) return null;
        const two=[2n,1n];
        let hi=limit!==null && cmp(limit,ONE)<0n?limit:ONE, lo=ZERO;
        if (variations(seq,hi)===start) {
            while (variations(seq,hi)===start) {
                lo=hi; hi=mul(hi,two);
                if (limit!==null && cmp(hi,limit)>0n) hi=limit;
            }
        } else {
            while (variations(seq,div(hi,two))!==start) hi=div(hi,two);
            lo=div(hi,two);
        }
        for (let i=0;i<64;i++) {
            const mid=div(add(lo,hi),two);
            if (variations(seq,mid)===start) lo=mid;
            else hi=mid;
        }
        const root=div(add(lo,hi),two);
        const exp=Math.floor((size(root[0])-size(root[1]))/2);
        const scale=exp>=0?[1n<<BigInt(2*exp),1n]:[1n,1n<<BigInt(-2*exp)];
        return Math.sqrt(rounded(div(root,scale)))*2**exp;
    }

    function seriesInterval(x,precision,kind) {
        const threshold=[1n,1n<<BigInt(precision)], negativeSquare=negate(sq(x));
        let term=kind==="cos"?ONE:x, total=term;
        for (let i=0;;i++) {
            const order=2*i+(kind==="sin"?1:0);
            const ratio=kind==="atan"?[BigInt(2*i+1),BigInt(2*i+3)]:
                [1n,BigInt(order+1)*BigInt(order+2)];
            term=mul(term,mul(negativeSquare,ratio));
            const other=add(total,term);
            if (cmp([absBig(term[0]),term[1]],threshold)<=0n) {
                return cmp(total,other)<0n?[total,other]:[other,total];
            }
            total=other;
        }
    }

    const piCache=new Map(), angleCache=new Map();
    function memoize(cache,key,limit,create) {
        if (cache.has(key)) return cache.get(key);
        const value=create();
        if (cache.size===limit) cache.delete(cache.keys().next().value);
        cache.set(key,value);
        return value;
    }
    function piInterval(precision) {
        return memoize(piCache,precision,8,()=>{
            const [a,b]=seriesInterval([1n,5n],precision+6,"atan");
            const [c,d]=seriesInterval([1n,239n],precision+6,"atan");
            const unit=1n<<BigInt(precision);
            const lo=sub(mul([16n,1n],a),mul([4n,1n],d));
            const hi=sub(mul([16n,1n],b),mul([4n,1n],c));
            return [rational(lo[0]*unit/lo[1],unit),
                    rational((hi[0]*unit+hi[1]-1n)/hi[1],unit)];
        });
    }
    function angleBoundary(limit,precision) {
        return memoize(angleCache,limit+":"+precision,64,()=>{
            const mid=div(add(exact(limit),exact(fromRaw(raw(limit)+1n))),[360n,1n]);
            const [pl,ph]=piInterval(precision);
            const lo=mul(mid,pl),hi=mul(mid,ph);
            const [sl]=seriesInterval(lo,precision,"sin"),[,sh]=seriesInterval(hi,precision,"sin");
            const [cl]=seriesInterval(hi,precision,"cos"),[,ch]=seriesInterval(lo,precision,"cos");
            return [sq(div(sl[0]<0n?ZERO:sl,ch)),cl[0]<=0n?null:sq(div(sh,cl))];
        });
    }
    function insideAngle([x,y,z],limit) {
        if (limit===undefined || (!x && !y)) return true;
        // Compare the exact squared ray ratio with a certified tangent interval
        // at the binary64 rounding midpoint. No rounded norm or angle is needed.
        const r=add(sq(exact(x)),sq(exact(y))), zz=sq(exact(z));
        if (cmp(r,zz)===0n) return limit>=45;
        const ratio=div(r,zz);
        for (let precision=72;;precision*=2) {
            const [lo,hi]=angleBoundary(limit,precision);
            if (cmp(ratio,lo)<0n) return true;
            if (hi!==null && cmp(ratio,hi)>0n) return false;
        }
    }

    const DISTORTION_OUTPUT="points_distorted theta_deg r_u distortion_pct radial_monotonic grid";
    function distortion(entry,params) {
        return response(DISTORTION_OUTPUT,notes=>{
            const kb=isRecord(params)&&params.model==="kb4";
            const coefficientKeys=kb?["k1","k2","k3","k4"]:["k1","k2","k3"];
            const schema={model:"@brown5|kb4",...Object.fromEntries(coefficientKeys.map(k=>[k,"num"]))};
            if (!kb) Object.assign(schema,{p1:"num",p2:"num"});
            const radius=kb?"theta_max_deg":"r_max", axis=kb?"theta_deg":"r_u", required=["model"];
            if (entry==="distort") {
                schema.points=kb?"array:10000:3":"array:10000:2";
                required.push("points");
            }
            schema[radius]=kb?"angle":"pos";
            if (entry!=="distort") required.push(radius);
            if (entry==="distortion_curve") schema[axis]="array:4096:0";
            else {
                Object.assign(schema,{fx:"pos",fy:"pos",cx:"num",cy:"num"});
                const intrinsics=["fx","fy","cx","cy"];
                if (isRecord(params)&&intrinsics.some(k=>own(params,k))) required.push(...intrinsics);
            }
            const p=validate(params,schema,required);
            if (kb) (p.points??[]).forEach((point,i)=>{
                if (point[2]<=0) throw new Invalid("E_POINT_BEHIND_CAMERA","points["+i+"]");
            });
            const limit=p[radius], coeff=coefficientKeys.map(k=>p[k]??0);
            const root=firstRoot(coeff,kb?(limit===undefined?Math.PI/2:rad(limit)):limit??null);
            if (root!==null) {
                const diag=kb?{theta_monotonic_limit_deg:deg(root)}:{r_u_monotonic_limit:root};
                throw new Invalid("E_DISTORTION_NONMONOTONIC",radius,diag);
            }
            const radial=[0,...coeff];
            while (radial.length>1&&!radial[radial.length-1]) radial.pop();
            const warning=kb?"W_POINT_OUTSIDE_THETA_MAX":"W_POINT_OUTSIDE_RMAX";
            function mapping(point) {
                let [x,y,z]=point;
                if (kb) {
                    const trans=Math.max(Math.abs(x),Math.abs(y));
                    if (trans) {
                        const ux=x/trans, uy=y/trans, unit=Math.hypot(ux,uy), scale=Math.max(trans,z);
                        const theta=Math.atan2((trans/scale)*unit,z/scale);
                        const factor=1+evaluate(radial,theta*theta);
                        const r=trans<z?(trans/z)*unit:1;
                        if (r<1e-8) {
                            const small=factor*(1-r*r/3);
                            x=(x/z)*small;
                            y=(y/z)*small;
                        } else {
                            const d=theta*factor;
                            x=ux/unit*d;
                            y=uy/unit*d;
                        }
                    }
                } else if (x||y) {
                    const r2=x*x+y*y, p1=p.p1??0, p2=p.p2??0;
                    const scale=radial.length>1?1+evaluate(radial,r2):1;
                    let xd=x*scale,yd=y*scale;
                    if (p1) {xd+=(2*p1*x)*y;yd+=p1*(r2+2*y*y);}
                    if (p2) {xd+=p2*(r2+2*x*x);yd+=(2*p2*x)*y;}
                    x=xd;y=yd;
                }
                return own(p,"fx")?[p.fx*x+p.cx,p.fy*y+p.cy]:[x,y];
            }
            if (entry==="distort") {
                const bound2=!kb&&limit!==undefined?sq(exact(limit)):null;
                const values=p.points.map((point,i)=>{
                    const valid=kb?insideAngle(point,limit):bound2===null||
                        cmp(add(sq(exact(point[0])),sq(exact(point[1]))),bound2)<=0n;
                    if (!valid) note(notes,warning,"points["+i+"]");
                    return valid?mapping(point):null;
                });
                return {points_distorted:values,radial_monotonic:true};
            }
            if (entry==="distortion_curve") {
                const samples=p[axis]??Array.from({length:101},(_,i)=>(i/100)*limit);
                note(notes,"I_DISTORTION_DEF_RADIAL");
                const values=samples.map((s,i)=>{
                    if (s>limit) {note(notes,warning,axis+"["+i+"]");return null;}
                    if (!s) {note(notes,"I_PCT_UNDEFINED_AT_CENTER","distortion_pct["+i+"]");return null;}
                    const t=kb?rad(s):s;
                    return radial.length>1?100*evaluate(radial,t*t):0;
                });
                return {[axis]:samples,distortion_pct:values,radial_monotonic:true};
            }
            const r=positiveDerived(kb?Math.tan(rad(limit)):limit,"grid"), grid=[];
            for (const vertical of [true,false]) {
                for (let i=1;i<20;i++) {
                    const unit=(i-10)/10, fixed=r*unit, end=r*Math.sqrt((1-unit)*(1+unit));
                    let previous;
                    for (let j=0;j<=20;j++) {
                        const free=end*((j-10)/10), xy=vertical?[fixed,free]:[free,fixed];
                        const current=mapping(kb?[...xy,1]:xy);
                        if (j) grid.push([previous,current]);
                        previous=current;
                    }
                }
            }
            return {grid,radial_monotonic:true};
        });
    }

    function distort(p) {return distortion("distort",p);}
    function distortion_curve(p) {return distortion("distortion_curve",p);}
    function distortion_grid(p) {return distortion("distortion_grid",p);}

    function craSchema(side) {
        const rules={cra_table:"array:9007199254740991:2",cra_x_unit:"@mm|field",
                     field_norm_radius_mm:"pos",cra_azimuth_deg:"azimuth",cra_axisymmetric:"bool"};
        return Object.fromEntries(Object.entries(rules).map(([k,v])=>[side+"_"+k,v]));
    }
    const MATCH_SCHEMA={...DIMENSIONS,...CROP,sensor_offset_mm:"nonneg",...craSchema("sensor"),
        f_mm:"pos",N:"pos",pupil_mag:"pos",N_w:"pos",tau:"fraction",image_circle_mm:"pos",
        image_circle_criterion:"str",projection:PROJECTIONS,...craSchema("lens"),
        lambda_nm:"wavelength",target_hfov_deg:"pos",s_mm:"num",decenter_tol_mm:"nonneg",
        cra_tol_deg:"nonneg",coc_um:"pos",focus_tolerance_halfwidth_um:"nonneg"};

    function tableFor(p,side) {
        const key=side+"_cra_table",table=p[key];
        if (!table) return null;
        table.forEach(([h],i)=>{
            if (i&&h<=table[i-1][0]) throw new Invalid("E_SHAPE",key+"["+i+"][0]");
        });
        table.forEach(([h,a],i)=>{
            if (h<0||a<0||a>=90) throw new Invalid("E_RANGE",key+"["+i+"]["+(h<0?0:1)+"]");
        });
        const norm=p[side+"_cra_x_unit"]==="field"?p[side+"_field_norm_radius_mm"]:1;
        const heights=table.map(([x],i)=>{
            const h=x*norm;
            if (!number(h)) throw new Invalid("E_NUMERIC_OVERFLOW",key+"["+i+"][0]");
            return h;
        });
        return [heights,table.map(([,a])=>a)];
    }
    function interpolate([h,a],x) {
        let lo=0,hi=h.length-1;
        while (lo<hi) {
            const mid=Math.floor((lo+hi)/2);
            if (h[mid]<x) lo=mid+1;
            else hi=mid;
        }
        return h[lo]===x?a[lo]:a[lo-1]+(a[lo]-a[lo-1])*((x-h[lo-1])/(h[lo]-h[lo-1]));
    }
    function craCompare(p,st,lt,required,notes) {
        const value={max_abs_diff_deg:null,at_mm:null,coverage:null,within_tolerance:null,
                     covered_from_mm:null,covered_to_mm:null};
        if (!st||!lt) {
            note(notes,"I_MISSING_INPUT",st?"lens_cra_table":"sensor_cra_table");
            return [value,"n/a","missing input"];
        }
        const sb=st[0],lb=lt[0],lo=Math.max(0,sb[0],lb[0]),hi=Math.min(required,sb[sb.length-1],lb[lb.length-1]);
        const coverage=hi<lo?"none":hi===lo?"single_point":lo===0&&hi===required?"full":"partial";
        Object.assign(value,{coverage,covered_from_mm:hi>=lo?lo:null,covered_to_mm:hi>=lo?hi:null});
        const a=p.sensor_cra_azimuth_deg,b=p.lens_cra_azimuth_deg;
        if (a!==undefined&&b!==undefined&&a!==b) {
            note(notes,"I_AZIMUTH_DIFFERS");
            return [value,"n/a","different azimuth"];
        }
        if (!((p.sensor_cra_axisymmetric||a!==undefined)&&(p.lens_cra_axisymmetric||b!==undefined))) {
            note(notes,"I_AZIMUTH_UNKNOWN");
            return [value,"n/a","unknown azimuth"];
        }
        if (hi<=lo) return [value,"n/a",hi<lo?"no common coverage":lo===0?"centre only":"single point"];
        const nodes=[...new Set([lo,hi,...sb.filter(x=>lo<x&&x<hi),...lb.filter(x=>lo<x&&x<hi)])].sort((a,b)=>a-b);
        let max=-1, at=lo;
        for (const x of nodes) {
            const diff=Math.abs(interpolate(st,x)-interpolate(lt,x));
            if (diff>max) {max=diff;at=x;}
        }
        Object.assign(value,{max_abs_diff_deg:max,at_mm:at});
        const tol=p.cra_tol_deg;
        if (tol===undefined) return [value,"info","no tolerance"];
        value.within_tolerance=max<=tol;
        if (max>tol) {
            note(notes,"W_CRA_MISMATCH","cra");
            return [value,"warn","tolerance exceeded"];
        }
        return coverage==="full"?[value,"ok","within tolerance"]:[value,"partial","partial coverage"];
    }
    function matching(params) {
        return response("checklist derived overall_pass",notes=>{
            const required=["lambda_nm"];
            if (isRecord(params)) {
                required.push(...requiredDimensions(params,MATCH_SCHEMA));
                for (const side of ["sensor","lens"]) {
                    const unit=side+"_cra_x_unit";
                    if (own(params,side+"_cra_table")) {
                        required.push(unit);
                        if (params[unit]==="field") required.push(side+"_field_norm_radius_mm");
                    }
                }
            }
            const p=validate(params,MATCH_SCHEMA,required);
            const st=tableFor(p,"sensor"),lt=tableFor(p,"lens");
            for (const side of ["sensor","lens"]) {
                const az=side+"_cra_azimuth_deg";
                if (p[side+"_cra_axisymmetric"]&&own(p,az)) throw new Invalid("E_INPUT_CONFLICT",az);
            }
            const [size,roi]=sensor(p);
            const {f_mm:f,N:n,s_mm:s}=p,pupil=p.pupil_mag??1,projection=p.projection??"rectilinear";
            let nw=p.N_w;
            if (n!==undefined&&s!==undefined&&nw!==undefined) throw new Invalid("E_INPUT_CONFLICT","N_w");
            if (s!==undefined&&projection!=="rectilinear") throw new Invalid("E_FINITE_CONJUGATE_UNSUPPORTED","s_mm");
            const [si,m]=f===undefined?[null,null]:conjugate(f,s,"s_mm");
            if (nw===undefined&&n!==undefined&&m!==null&&s!==undefined) nw=workingNumber(n,Math.abs(m),pupil);
            const derived={m_abs:m===null?null:Math.abs(m),s_i_mm:si,N_w:nw,
                           z_XP_mm:f===undefined||m===null||s===undefined?null:f*(pupil+Math.abs(m)),
                           D_XP_mm:f===undefined||n===undefined?null:pupil*(f/n)};
            const checklist=[];
            function missing(key) {
                if (!notes.some(n=>n[1]==="I_MISSING_INPUT"&&n[2]===key)) note(notes,"I_MISSING_INPUT",key);
            }
            function row(item,value=null,status="n/a",criterion=null,reason=null,used=[]) {
                checklist.push({item,value,criterion,status,reason:reason??(status==="n/a"?"missing input":status),
                                inputs_used:used.filter(k=>own(p,k))});
            }
            const d=size.diag_mm,offset=p.sensor_offset_mm??0;
            if (!own(p,"sensor_offset_mm")) missing("sensor_offset_mm");
            const circle=p.image_circle_mm, decenter=p.decenter_tol_mm;
            if (circle===undefined||decenter===undefined) {
                missing(circle===undefined?"image_circle_mm":"decenter_tol_mm");
                row("image_circle");
            }
            else {
                const need=d+2*(offset+decenter);
                if (circle<need) note(notes,"W_IMAGE_CIRCLE_SHORT","image_circle_mm");
                row("image_circle",{required_mm:need,supplied_mm:circle},circle>=need?"ok":"warn",
                    {required_mm:need,definition:p.image_circle_criterion},null,
                    ["image_circle_mm","sensor_offset_mm","decenter_tol_mm","image_circle_criterion"]);
            }
            const hfov=si===null?null:fovs(size,roi,projection,si,notes).hfov_deg,target=p.target_hfov_deg;
            if (hfov===null) {
                if (si===null) missing("f_mm");
                row("fov");
            }
            else row("fov",{hfov_deg:hfov},target===undefined?"info":hfov>=target?"ok":"warn",
                     target===undefined?null:{target_hfov_deg:target},null,["f_mm","s_mm","projection","target_hfov_deg"]);
            const pitch=size.binned_pitch_um;
            if (nw===undefined||pitch===undefined) {
                missing(nw===undefined?"N_w":"pitch_um");
                row("sampling");
                row("mtf_at_nyquist");
            }
            else {
                const wave=p.lambda_nm, used=["lambda_nm","N_w","pitch_um","binning"];
                row("sampling",sampling(wave,nw,pitch,notes),"info",null,null,used);
                const [cut,ny]=frequencies(wave,nw,pitch);
                row("mtf_at_nyquist",transfer(ny,cut,pitch),"info",null,null,used);
            }
            const [cra,status,reason]=craCompare(p,st,lt,d/2+offset,notes);
            row("cra",cra,status,p.cra_tol_deg===undefined?null:{cra_tol_deg:p.cra_tol_deg},reason,
                [...Object.keys(craSchema("sensor")),...Object.keys(craSchema("lens")),"sensor_offset_mm","cra_tol_deg"]);
            if (!lt) {
                missing("lens_cra_table");
                row("cos4_reference");
            }
            else row("cos4_reference",{samples:lt[0].map((x,i)=>[x,Math.cos(rad(lt[1][i]))**4])},
                     "info",null,"ideal reference",Object.keys(craSchema("lens")));
            const c=p.coc_um,tol=p.focus_tolerance_halfwidth_um;
            if (c===undefined||nw===undefined||tol===undefined) {
                missing(c===undefined?"coc_um":nw===undefined?"N_w":"focus_tolerance_halfwidth_um");
                row("focus");
            } else {
                const half=nw*c;
                row("focus",{half_width_um:half,total_width_um:2*half},tol<=half?"ok":"warn",
                    {focus_tolerance_halfwidth_um:tol},null,["coc_um","N_w","N","s_mm","pupil_mag","focus_tolerance_halfwidth_um"]);
            }
            if (nw===undefined||!own(p,"tau")) {
                missing(!own(p,"tau")?"tau":"N_w");
                row("axial_irradiance");
            }
            else row("axial_irradiance",{relative:(p.tau/nw)/nw},"info",null,null,["tau","N_w","N","s_mm","pupil_mag"]);
            return {checklist,derived,overall_pass:null};
        });
    }
    const entries={geometry,intrinsics_transform,depth_of_field,diffraction_mtf,
                   distort,distortion_curve,distortion_grid,matching};
    function calculate(entry,params) {
        return typeof entry==="string"&&own(entries,entry)?entries[entry](params):
            response(entry==="undistort"?DISTORTION_OUTPUT:"");
    }
    return Object.freeze({...entries,calculate});
});
