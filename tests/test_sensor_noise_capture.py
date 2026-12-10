"""Native file, quality diagnostic, array and schema regression tests."""
import copy
import json
from pathlib import Path
import tempfile

import test_sensor_noise as base

load=base.load

import unittest
import numpy as np
from jsonschema import Draft202012Validator

from sensor_noise.dark_calibration import calibrate_dark, fit_dark_current, spatial_components
from sensor_noise.flat_calibration import (prnu_flow_a, prnu_flow_b, ptc_points_from_stacks,
    tile_uniformity, pattern_correlation, _separable_valid)
from sensor_noise.noise_model import rectified_normal_moments
from sensor_noise.ptc_fitting import linear_fit, fit_ptc
from sensor_noise.quality import frame_correlation
from sensor_noise.raw_synthesis import quantize_raw, synthesize
from sensor_noise.temporal_statistics import (
    cfa_pattern, spatial_cov_two_frame, temporal_var_stack, temporal_var_two_frame,
)

def dark_image(image,shape,frames,**options):
    """Construct identical RAW frames from a compact image fixture."""
    a=np.asarray(image,dtype=np.uint16).reshape(shape)
    return calibrate_dark(np.repeat(a[None],frames,axis=0),white_level=4095,**options)

class CaptureTests(unittest.TestCase):
    """Exercise production file and array entry points against independent vectors."""

    def test_array_vectors(self):
        dispatch={tool.__name__:tool for tool in (dark_image,prnu_flow_b,fit_dark_current,
            tile_uniformity,calibrate_dark,synthesize,temporal_var_two_frame,
            temporal_var_stack,spatial_cov_two_frame)}
        plain={"spatial_components":lambda image:list(spatial_components(np.array(image,float))),
               "linear_fit":lambda **opts:list(linear_fit(**opts)[:2]),
               "quantize_raw":lambda **opts:quantize_raw(**opts).tolist(),
               "cfa_pattern":cfa_pattern}
        for case in load("sensor_noise_array_vectors.json"):
            with self.subTest(id=case["id"]):
                name=case["tool"]
                if name in plain:
                    value=plain[name](**case["input"])
                else:
                    out=dispatch[name](**case["input"])
                    codes=[n[1] for n in out["notes"]]
                    if "invalid" in case:
                        code,field=case["invalid"]
                        self.assertEqual(out["invalid"],[field])
                        self.assertEqual(out["notes"][-1],["err",code,field])
                        continue
                    self.assertEqual(out["invalid"],[])
                    if "note" in case:
                        self.assertIn(case["note"],codes)
                    if "forbidden_note" in case:
                        self.assertNotIn(case["forbidden_note"],codes)
                    value={k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in out["v"].items()}
                base.TestSensorNoise.compare(self,value,case["expected"],subset=True)

    def compare(self,*a,**k):
        """Use the shared structured numerical assertion."""
        return base.TestSensorNoise.compare(self,*a,**k)

    def test_signed_spatial_components(self):
        a=np.array([[2,1,3],[2,5,5]],np.uint16)
        v=calibrate_dark([a,a],white_level=4095,K_dn_per_e=.5)
        self.assertIn("W_NEGATIVE_COMPONENT",[n[1] for n in v["notes"]])
        self.assertIsNone(v["v"]["dsnu_row_e"])
        self.assertIsNone(v["v"]["dsnu_col_e"])
        self.assertAlmostEqual(v["v"]["dsnu_pixel_e"],4)
        self.assertEqual(spatial_components(np.ones((2,2))),(0,None,None,None))
        v=calibrate_dark(np.ones((3,2,2),np.uint16),white_level=4095)
        self.assertEqual(v["v"]["spatial_components_dn2"],dict(row=None,column=None,pixel=None))

    def test_capture_formats(self):
        raw=np.arange(2*8*10,dtype=np.uint16).reshape(2,8,10)+64
        baseline=calibrate_dark(raw,white_level=4095)
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            path=directory/"capture.raw"
            pad=np.full((2,8,13),65535,dtype="<u2")
            pad[:,:,:10]=raw
            pad.tofile(path)
            record={"schema":"noise-capture-record/0.2","format":{
                "width":10,"height":8,"raw_stride_bytes":26,"container_bits":16,"adc_bits":12,
                "packing":"unpacked","endianness":"little","adc_lsb_dn":1,"alignment":"lsb","white_level":4095},
                "frames":[dict(file=path.name,frame_index=i,timestamp_ns=i*10,kind="dark",
                               exposure_s_effective=.01) for i in range(2)]}
            def load_record(p=path,rec=record):
                return calibrate_dark(p,white_level=4095,capture_record=rec)
            self.assertEqual(load_record(),baseline)                 # padded frame rows
            for field,value,code in (
                ("packing","packed","E_CAPTURE_FORMAT"),("endianness","big","E_CAPTURE_FORMAT"),
                ("alignment","msb","E_CAPTURE_FORMAT"),("raw_stride_bytes",24,"E_CAPTURE_SIZE"),
                ("raw_stride_bytes",21,"E_CAPTURE_FORMAT"),("width",2**40,"E_RANGE"),
                ("height",2**31,"E_CAPTURE_SIZE"),("container_bits",32,"E_CAPTURE_FORMAT"),
                ("adc_lsb_dn",16,"E_ADC_STEP_UNSUPPORTED"),
            ):
                changed=copy.deepcopy(record)
                changed["format"][field]=value
                with self.subTest(field=field,value=value):
                    self.assertEqual(load_record(rec=changed)["notes"][-1][1],code)
            for kind,key in (("format","packing"),("frames","exposure_s_effective")):
                changed=copy.deepcopy(record)
                del (changed[kind] if kind=="format" else changed[kind][0])[key]
                self.assertEqual(load_record(rec=changed)["notes"][-1][1],"E_REQUIRED")
            changed=copy.deepcopy(record)
            changed["frames"].append(dict(changed["frames"][1],frame_index=2))
            self.assertEqual(load_record(rec=changed)["notes"][-1][1],"E_CAPTURE_SIZE")
            contiguous=copy.deepcopy(record)
            contiguous["format"]["raw_stride_bytes"]=20
            raw.tofile(path)
            self.assertEqual(load_record(rec=contiguous),baseline)
            with path.open("ab") as f: f.write(b"\0")
            self.assertEqual(load_record(rec=contiguous)["notes"][-1][1],"E_CAPTURE_SIZE")
            bad=raw.copy()
            bad[0,0,0]=4096
            bad.tofile(path)
            self.assertEqual(load_record(rec=contiguous)["notes"][-1][1],"E_SHAPE")
            changed=copy.deepcopy(contiguous)
            for i,img in enumerate(raw):
                fn=directory/f"frame-{i}.raw"
                img.tofile(fn)
                changed["frames"][i]["file"]=fn.name
            self.assertEqual(load_record(directory/"frame-0.raw",changed),baseline)
            npy=directory/"frames.npy"
            for f in contiguous["frames"]: f["file"]=npy.name
            np.save(npy,raw)
            self.assertEqual(load_record(npy,contiguous),baseline)
            np.save(npy,raw.astype("<i2"))
            self.assertEqual(load_record(npy,contiguous),baseline)
            for dt in (">u2","<u4","<f8"):
                np.save(npy,raw.astype(dt))
                self.assertEqual(load_record(npy,contiguous)["invalid"],["dtype"])

    def test_frame_correlation(self):
        rng=np.random.Generator(np.random.PCG64(98312))
        frames=rng.standard_normal((40,40000))
        rho=.05
        related=frames.copy()
        for i in range(1,len(related)):
            related[i]+=rho*related[i-1]
        flag=frame_correlation(related,capture_conditions_confirmed=True)
        self.assertIn(["warn","W_FRAME_CORRELATION"],flag["notes"])
        self.assertAlmostEqual(flag["v"]["ratio"],.95/(1-.05**2),delta=.01)
        self.assertNotIn(["warn","W_FRAME_CORRELATION"],frame_correlation(frames,capture_conditions_confirmed=True)["notes"])
        for a,ok,lag in ((frames[:31],True,2),(frames,False,2),(np.ones((32,3)),True,2),(frames,True,20)):
            self.assertEqual(frame_correlation(a,lag=lag,capture_conditions_confirmed=ok)["v"]["status"],"not_applicable")
        def around(delta):
            # Six disjoint blocks. The far variance is 1, and the near
            # variance alternates by .1 about 1+3*.1/sqrt(5)+delta.
            a=np.zeros((32,2))
            for i,start in enumerate(range(0,30,5)):
                p=1+3*.1/np.sqrt(5)+delta+(-1)**i*.1
                a[start+1]=np.sqrt(2*p)*np.array([1,-1])
                a[start+4]=np.sqrt(2)*np.array([1,-1])
            return frame_correlation(a,capture_conditions_confirmed=True)["v"]["status"]
        self.assertEqual(around(-1e-8),"within_threshold")
        self.assertEqual(around(1e-8),"lag_dependence")
        capture=np.rint(512+32*related).astype(np.uint16).reshape(40,100,400)
        pair=np.full((2,100,400),64,np.uint16)
        diagnostics={}
        doc=ptc_points_from_stacks({"L":pair},{"D":pair},[dict(light="L",dark="D")],
            exposure_s=.01,white_level=4095,quality_report=diagnostics,
            representative_stacks={"L":capture},capture_conditions_confirmed=True)
        self.assertEqual(doc["points"][0]["flags"],["frame_correlation"])
        self.assertIn(["warn","W_FRAME_CORRELATION"],diagnostics["L"]["notes"])

    def test_per_channel_and_compatibility(self):
        a=np.full((2,20,20),64,np.uint16)
        a[0,0,0]=0
        c=calibrate_dark(a,white_level=4095,cfa="RGGB",declared_bl_dn=64)
        self.assertIn(["warn","W_UNDERFLOW","R[0]"],c["notes"])
        self.assertNotIn(["warn","W_UNDERFLOW","R[1]"],c["notes"])
        for name in ("Gr","Gb","B"):
            self.assertEqual(c["v"]["channels"][name]["quality"]["frac_at_zero_by_frame"],[0,0])
        b=calibrate_dark(a,white_level=4095,array_output=True)
        ref=calibrate_dark(a,white_level=4095)
        self.assertEqual(b["v"]["hot_mask"].tolist(),ref["v"]["hot_mask"])
        dark=np.full(a.shape[1:],64)
        kw=dict(highpass="fullband",white_level=4095,light_noise_white=True,dark_noise_white=True,
                stacks_independent=True)
        x=prnu_flow_b(a,dark,4,0,**kw)  # zero net is rejected
        self.assertTrue(x["invalid"])
        flat=np.full(a.shape,100,np.uint16)
        flat[:,0,0]=0
        x=prnu_flow_b(flat,dark,4,0,**kw,array_output=True)
        y=prnu_flow_b(flat,dark,4,0,**kw)
        for field in ("gain_map","response_map","gain_map_rel_se"):
            self.assertEqual(x["v"][field].tolist(),y["v"][field])
            self.assertIsNone(y["v"][field][0][0])
        quality={}
        doc=ptc_points_from_stacks({"L":flat},{"D":a},[dict(light="L",dark="D",flags=[])],cfa="RGGB",channel="R",
              exposure_s=.01,white_level=4095,quality_report=quality)
        self.assertEqual(doc["points"][0]["flags"],[])
        self.assertIn(["warn","W_UNDERFLOW","D[0]"],quality["D"]["notes"])

    def test_tool_schema(self):
        path=Path(__file__).resolve().parents[1]/"examples/python/sensor_noise"
        schemas={name:json.loads((path/name).read_text()) for name in
                 ("tool-inputs.schema.json","ptc-points.schema.json")}
        for schema in schemas.values(): Draft202012Validator.check_schema(schema)
        pair=schemas["tool-inputs.schema.json"]["$defs"]["ptc_points_from_stacks"]
        valid={"light_pairs":{"L":[[[64]]]},"dark_pairs":{"D":[[[32]]]},
               "pairing":[{"light":"L","dark":"D","flags":[]}],"exposure_s":.01,"white_level":4095}
        Draft202012Validator(pair).validate(valid)
        valid["pairing"][0]["flags"]=5
        self.assertFalse(Draft202012Validator(pair).is_valid(valid))
        doc=load("sensor_noise_ptc_fixture.json")["expected_c_output"]
        validator=Draft202012Validator(schemas["ptc-points.schema.json"])
        doc["points"][0]["n"]=2
        self.assertFalse(validator.is_valid(doc))

    def test_fixed_spatial_and_calibration_vectors(self):
        y,x=np.indices((84,84))
        pattern=(-1)**(x+y)
        for sign,expected in ((0,.01),(1,.011832159566),( -1,.007745966692)):
            d=np.asarray(64+sign*2*pattern,dtype=np.uint16)
            f=np.asarray(1064+(10+sign*2)*pattern,dtype=np.uint16)
            opt=dict(white_level=4095,light_noise_white=True,dark_noise_white=True)
            a=prnu_flow_a([f,f],[d,d],**opt)["v"]
            b=prnu_flow_b([f,f],d,2,0,stacks_independent=True,**opt)["v"]
            self.assertAlmostEqual(a["prnu_emva_flow_a"],expected)
            self.assertAlmostEqual(b["prnu_template_flow_b_highpass"],.01)
        d=np.asarray(64+2*pattern,dtype=np.uint16)
        f=np.full_like(d,1064)
        a=prnu_flow_a([f,f],[d,d],**opt)
        self.assertIsNone(a["v"]["prnu_emva_flow_a"])
        self.assertIn(["warn","W_NEGATIVE_COMPONENT"],a["notes"])
        self.assertEqual(prnu_flow_a([d,d],[d,d],**opt)["invalid"],["mean_net_dn"])
        self.assertEqual(prnu_flow_a(np.full((2,84,84),np.nan),[d,d],**opt)["notes"][-1][1],"E_NONFINITE")
        self.assertEqual(prnu_flow_a([f,f],[d,d],roi=(1,0,83,84),cfa="RGGB",**opt)["invalid"],["roi"])
        impulse=np.zeros((23,23))
        impulse[11,11]=1
        self.assertAlmostEqual(_separable_valid(impulse)[2,2],120/121)
        np.testing.assert_allclose(_separable_valid(np.ones((23,23))),0,atol=1e-12)
        ramp=np.indices((23,23)).sum(axis=0)
        np.testing.assert_allclose(_separable_valid(ramp),0,atol=1e-12)
        neg=pattern_correlation(f,[d,d],independent=True,frame_ids_light_dark1=[1,2],
                                frame_ids_dark2=[1,3])
        self.assertEqual(neg["v"]["status"],"undetermined")
        self.assertIsNone(neg["v"]["significance"])
        fail=prnu_flow_b([f,f],d,2,0,white_level=4095,highpass="fullband",dark_noise_white=True)
        self.assertIn("E_CORRELATED_NOISE_UNSUPPORTED",[n[1] for n in fail["notes"]])
        self.assertIsNone(fail["v"]["prnu_template_flow_b_fullband"])
        a=prnu_flow_a([f[:19,:19]]*2,[d[:19,:19]]*2,**opt)
        self.assertEqual(a["notes"][-1][1],"E_ROI_TOO_SMALL")
        rect=rectified_normal_moments(1)["v"]
        self.assertAlmostEqual(rect["mean_dn"],.3989422804)
        self.assertAlmostEqual(rect["variance_dn2"],.3408450569)

    def test_fixed_mask_exposure_series(self):
        ts=(0,.5,1,1.5,2,2.5)
        raw=np.full((2,2,2),64,np.uint16)
        entries=[]
        for t in ts:
            frame=np.array([[64+30*t,64+30*t],[min(800,64+300*t),min(800,64+300*t)]],np.uint16)
            entries.append(dict(t_s=t,frames=[frame,frame]))
        fit=calibrate_dark(raw,white_level=800,K_dn_per_e=.5,exposure_series=entries,
                           defect_mask=[[False,False],[True,True]])
        self.assertEqual(fit["v"]["dark_current_e_per_s_mean"],60)
        self.assertEqual(fit["v"]["valid_exposure_range_s"],[0,2.5])
        self.assertEqual(fit_dark_current([dict(t_s=t,mean_dn=64,var_dn2=4) for t in (0,1)],.5)
                         ["notes"][-1][1],"E_FIT_TOO_FEW_POINTS")

    def test_ptc_unique_dark_group_pooling(self):
        doc=load("sensor_noise_ptc_fixture.json")["expected_c_output"]
        x=np.array([100.,400.,900.,1600.])
        u=np.array([50.3,199.6,450.9,799.4])
        # Increase both sample counts proportionally to keep this fixture's four
        # points inside the relative horizontal error gate.
        nd=np.array([801.,801.,801.,2401.])
        n=65536
        for i,p in enumerate(doc["points"]):
            vd=4 if i<3 else 8
            p.update(dark_pair_id="A" if i<3 else "B",n_pixels_dark=int(nd[i]),
                     n_pixels=n,dark_temporal_variance=vd,light_temporal_variance=vd+u[i])
        X=np.column_stack((np.ones(4),x))
        beta=np.linalg.lstsq(X,u,rcond=None)[0]
        for _ in range(2):
            weights=1/(2*(X@beta+7)**2/n+2*49/nd)
            beta=np.linalg.solve(X.T@(weights[:,None]*X),X.T@(weights*u))
        actual=fit_ptc(doc,method="wls_model",noise_whiteness_confirmed=True)["v"]
        self.assertEqual(actual["n_used"],4)
        self.assertAlmostEqual(actual["K_dn_per_e"],beta[1],places=12)
        self.assertAlmostEqual(actual["resid_intercept_dn2"],beta[0],places=10)

    def test_remaining_raw_boundaries(self):
        for value in (float("nan"),float("inf"),float("-inf")):
            ret=temporal_var_two_frame([1,value],[1,2])
            self.assertEqual(ret["notes"][-1],["err","E_NONFINITE","f0[1]"])
            ret=synthesize([0,value],K=.5,output_mode="linear_float",b_measured_dn2=0)
            self.assertEqual(ret["notes"][-1],["err","E_NONFINITE","clean_dn[1]"])
        kw=dict(K=.5,output_mode="raw_quantized",b_pre_quantization_dn2=4)
        a=synthesize([1000]*32,seed=1,**kw)["v"]["raw"]
        b=synthesize([1000]*32,seed=2,**kw)["v"]["raw"]
        self.assertFalse(np.array_equal(a,b))
        opts=dict(K=.5,output_mode="raw_quantized",b_pre_quantization_dn2=1/60,seed=77110)
        # This diagnostic is separate from the frozen statistical gate.
        for pedestal,target,threshold in [(256,.0001075112,.00007),(256.5,.25,.001)]:
            r=synthesize(np.zeros(1000000),bl_dn=pedestal,**opts)["v"]["raw"]
            self.assertAlmostEqual(float(r.var()),target,delta=threshold)

    def test_flat_template_uncertainty_and_mask(self):
        # Independent moment fixture: 100 raw frames, per-pixel temporal
        # sample variance 504 and matched dark template variance 4/16.
        # 157² + 17² + 3² + 1² = 24948.
        ds=np.array([157,17,3,1]+[0]*46)
        self.assertEqual(int(ds@ds),24948)
        frames=np.broadcast_to(np.r_[1064+ds,1064-ds][:,None,None],(100,2,2)).astype(np.uint16)
        out=prnu_flow_b(frames,np.full((2,2),64),16,4,white_level=4095,
                       light_noise_white=True,dark_noise_white=True,stacks_independent=True,
                       highpass="fullband")["v"]
        self.assertAlmostEqual(out["gain_map_rel_se"][0][0],.0023)
        # The masked impulse is excluded at its center, retained in the
        # neighboring outputs' linear filter support.
        im=np.full((84,84),1064,np.uint16)
        im[40,40]=3064
        stack=np.stack([im,im])
        d=np.full_like(stack,64)
        mask=np.zeros_like(im,bool)
        mask[40,40]=True
        opts=dict(white_level=4095,light_noise_white=True,dark_noise_white=True)
        masked=prnu_flow_a(stack,d,defect_mask=mask,**opts)["v"]
        self.assertGreater(masked["s2_uncorrected_dn2"]["light"],0)
        self.assertIsNone(masked["row"])

    def test_synthesis_to_fit_diagnostic(self):
        for flow in ("A_fixed_exposure","B_fixed_irradiance"):
            exposure={}
            light,dark,pairing={},{},[]
            for i,x in enumerate((100,200,300,400,500)):
                l,d=f"L{i}",f"D{i}"
                exposure[l]=.01 if flow=="A_fixed_exposure" else .01*(i+1)
                target=np.full((64,64),x,dtype=np.float64)
                opts=dict(output_mode="raw_quantized",K=.5,b_pre_quantization_dn2=4,bl_dn=64)
                light[l]=np.stack([synthesize(target,seed=16000+4*i+j,**opts)["v"]["raw"]
                                   for j in (0,1)])
                dark[d]=np.stack([synthesize(np.zeros_like(target),seed=16000+4*i+j,**opts)["v"]["raw"]
                                  for j in (2,3)])
                pairing.append(dict(light=l,dark=d))
            doc=ptc_points_from_stacks(light,dark,pairing,exposure_s=exposure,white_level=4095,ptc_flow=flow)
            out=fit_ptc(doc,mu_sat_dn=1000)
            self.assertEqual(out["invalid"],[])
            self.assertEqual(out["v"]["n_used"],5)
            # Record the fit residual for inspection. This is not a statistical gate.
            print("PTC-DIAGNOSTIC",flow,out["v"]["K_dn_per_e"]-.5)
