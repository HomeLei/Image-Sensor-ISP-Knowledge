"""End-to-end and shared-vector tests of the engineering noise examples."""
import json
from pathlib import Path
import subprocess
import os
import shutil
import sys
import unittest

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("Sensor noise array tests require NumPy") from exc

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"examples/python"))
from sensor_noise.noise_model import noise_model
from sensor_noise.noise_metrics import noise_metrics
from sensor_noise.exposure_normalization import normalize_exposure
from sensor_noise.conversion_gain import compare_conversion_gain
from sensor_noise.ptc_fitting import fit_ptc
from sensor_noise.raw_synthesis import quantize_raw, synthesize
from sensor_noise.temporal_statistics import (
    cfa_pattern, dark_from_variance, spatial_cov_two_frame, stack_correct,
    temporal_var_stack, temporal_var_two_frame,
)
from sensor_noise.flat_calibration import (
    centered_white_factor, pattern_correlation, prnu_flow_a, prnu_flow_b, ptc_points_from_stacks, tile_uniformity,
)
from sensor_noise.dark_calibration import calibrate_dark, fit_dark_current, spatial_components

def load(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))

TOOLS={f.__name__:f for f in (noise_model,noise_metrics,normalize_exposure,
        compare_conversion_gain,stack_correct,dark_from_variance,fit_ptc)}

class TestSensorNoise(unittest.TestCase):
    def compare(self, actual, expected, subset=False):
        if isinstance(expected,dict):
            if not subset: self.assertEqual(set(expected),set(actual))
            for k,v in expected.items():
                with self.subTest(field=k): self.compare(actual[k],v,subset)
        elif isinstance(expected,list):
            self.assertEqual(len(actual),len(expected))
            for a,e in zip(actual,expected): self.compare(a,e,subset)
        elif isinstance(expected,(int,float)) and not isinstance(expected,bool) and (
                isinstance(actual,float) or isinstance(expected,float)):
            self.assertTrue(np.isclose(actual,expected,rtol=2e-9,atol=2e-9),(actual,expected))
        else:
            self.assertEqual(actual,expected)

    def test_shared_vectors(self):
        for i,v in enumerate(load("sensor_noise_vectors.json")):
            with self.subTest(vector=i,tool=v["tool"]):
                self.assertTrue(all(k in v for k in
                    ("id","source","model","protocol","issue","tolerance","applicable_runtime")))
                out=TOOLS[v["tool"]](**v["input"])
                if "invalid" in v:
                    code,field=v["invalid"]
                    self.assertEqual(out["invalid"],[field])
                    self.assertEqual(out["notes"][-1],["err",code,field])
                    self.assertTrue(all(x is None for x in out["v"].values()))
                else:
                    self.assertEqual(out["invalid"],[])
                    self.compare(out["v"],v["expected"],subset=True)
                if "note" in v:
                    self.assertIn(v["note"],[n[1] for n in out["notes"]])
                for field in v.get("absent",[]):
                    self.assertNotIn(field,out["v"])

    def test_f13_end_to_end(self):
        fix=load("sensor_noise_ptc_fixture.json")
        frames={}
        for pair in fix["pairs"]:
            offsets=np.tile([sign*v for v in pair["amplitudes"] for sign in (1,-1)],512).reshape(64,64)
            frames[pair["id"]]=np.stack((pair["mean"]+offsets,pair["mean"]-offsets)).astype(np.uint16)
        dark={p["dark"]:frames[p["dark"]] for p in fix["pairing"]}
        light={p["light"]:frames[p["light"]] for p in fix["pairing"]}
        ref=fix["saturation_reference"]
        doc=ptc_points_from_stacks(light,dark,fix["pairing"],exposure_s=fix["exposure_s"],
                                  white_level=fix["white_level"],saturation_reference={k:ref[k] for k in
                                    ("mean_light","dark_mean","frac_at_white")})
        self.assertEqual(doc,fix["expected_c_output"])
        from jsonschema import Draft202012Validator
        schema=(HERE.parent/"examples/python/sensor_noise/ptc-points.schema.json")
        Draft202012Validator(json.loads(schema.read_text(encoding="utf-8"))).validate(doc)
        fitted=fit_ptc(doc,**fix["f_options"])
        self.assertEqual(fitted["invalid"],[])
        self.compare(fitted["v"],fix["expected_f"],subset=True)
        self.assertTrue(all(s is not None for s in fitted["v"]["u_se_dn2"]))
        self.assertIsNone(fit_ptc(doc)["v"]["K_se"])
        self.assertEqual(fit_ptc(doc,method="wls_model")["v"]["method"],"ols")

    def test_ptc_gate_and_wls(self):
        doc=load("sensor_noise_ptc_fixture.json")["expected_c_output"]
        for i,x in enumerate([99,100,101,200]):
            p=doc["points"][i]
            p.update(mean_light=64+x,n_pixels=8,n_pixels_dark=32,
                     light_temporal_variance=12,dark_temporal_variance=16)
        # A fifth high signal point supplies a positive fitted slope.
        doc["points"].append(dict(doc["points"][-1],point_id="high",mean_light=664,light_temporal_variance=300))
        doc["points"].extend(dict(doc["points"][0],point_id=f"border-{x}",mean_light=64+x)
                             for x in (0,-1))
        out=fit_ptc(doc,noise_whiteness_confirmed=True)["v"]
        self.assertEqual(out["x_gate"][:3],["excluded_x_error","used","used"])
        self.assertEqual(out["x_gate"][-2:],["excluded_x_error","excluded_x_error"])
        self.assertEqual(out["u_dn2"][:4],[-4]*4)
        doc=load("sensor_noise_ptc_fixture.json")["expected_c_output"]
        for p,v in zip(doc["points"],[54.3,203.6,454.9,803.4]):
            p["light_temporal_variance"]=v
        out=fit_ptc(doc,noise_whiteness_confirmed=True,method="wls_model")["v"]
        self.assertEqual(out["method"],"wls_model")
        self.assertAlmostEqual(out["K_dn_per_e"],.4994865115,places=9)
        doc["points"][1]["dark_temporal_variance"]=5
        self.assertEqual(fit_ptc(doc)["notes"][-1][1],"E_DARK_GROUP_INCONSISTENT")

    def test_ptc_variable_exposure(self):
        doc=load("sensor_noise_ptc_fixture.json")["expected_c_output"]
        doc["ptc_flow"]="B_fixed_irradiance"
        for i,p in enumerate(doc["points"]):
            t=(i+1)*.2
            p.update(exposure_s=t,dark_pair_id=str(i),dark_mean=64+30*t,mean_light=64+530*t,
                     dark_temporal_variance=4+15*t,light_temporal_variance=4+265*t)
        v=fit_ptc(doc)["v"]
        self.assertAlmostEqual(v["K_dn_per_e"],.5)
        self.assertAlmostEqual(v["var_dark_dn2_t0"],4)
        self.assertAlmostEqual(v["read_noise_e"],(47/12)**.5/.5)
        self.assertIsNone(v["temporal_dark_noise_e_at_t"])
        self.assertEqual(fit_ptc(doc,fit_rule="engineering_affine")["notes"][-1][1],"E_CONVENTION_REQUIRES_FIXED_T")

    def test_temporal_and_cfa(self):
        a,b=[10,12,14,16],[11,11,15,15]
        self.assertEqual(temporal_var_two_frame(a,b)["v"]["sigma2"],.5)
        self.assertEqual(spatial_cov_two_frame(a,b)["v"]["s2"],4)
        self.assertEqual(spatial_cov_two_frame([1,3],[3,1])["v"]["s2"],-1)
        self.assertAlmostEqual(temporal_var_stack([[1,10],[2,10],[3,10],[4,10]])["v"]["sigma2"],5/6)
        self.assertIsNone(temporal_var_two_frame(a,b,uniform_signal=False,noise_whiteness_confirmed=True)["v"]["se"])
        self.assertEqual(temporal_var_two_frame([float("nan"),1],[0,1])["invalid"],["f0[0]"])
        for w,h,expected in [(4,4,"BGGR"),(5,4,"GBRG"),(4,5,"GRBG"),(5,5,"RGGB")]:
            self.assertEqual(cfa_pattern("RGGB",w,h,rotate_180=True),expected)
        self.assertEqual(cfa_pattern("RGGB",4,4,x=1),"GRBG")

    def test_spatial_calibration(self):
        row,col=np.indices((84,84))
        light=(1064+10*(-1)**(row+col)).astype(np.uint16)
        flat=np.stack([light,light])
        d=np.full((2,84,84),64,dtype=np.uint16)
        opt=dict(white_level=4095,light_noise_white=True,dark_noise_white=True)
        aa=prnu_flow_a(flat,d,**opt)["v"]
        bb=prnu_flow_b(flat,d.mean(axis=0),2,0,stacks_independent=True,**opt)["v"]
        self.assertAlmostEqual(aa["prnu_emva_flow_a"],.01)
        self.assertAlmostEqual(bb["prnu_template_flow_b_highpass"],.01)
        self.assertAlmostEqual(bb["gain_map"][0][0],100/101)
        self.assertAlmostEqual(bb["response_map"][0][0],1.01)
        self.assertIsNone(prnu_flow_a(flat,d,white_level=4095,dark_noise_white=True)["v"]["prnu_emva_flow_a"])
        self.assertIsNone(prnu_flow_b(flat,d.mean(axis=0),2,0,**opt)["v"]["prnu_template_flow_b_highpass"])
        bad=np.zeros_like(light,dtype=bool)
        bad[9,9]=True
        rr=prnu_flow_a(flat,d,defect_mask=bad,**opt)
        self.assertLess(rr["v"]["centered_white_factor"],rr["v"]["h_white"])
        self.assertEqual(prnu_flow_a(flat[:,:81],d[:,:81],**opt)["notes"][-1][1],"E_ROI_TOO_SMALL")
        self.assertEqual(centered_white_factor(np.ones((2,2),bool),False), (1,.75))
        self.assertEqual(tile_uniformity([98,100,102,100])["v"]["tile_uniformity_proxy_pct"],4)
        desc=pattern_correlation(light.astype(float)-64,d,independent=True,
                                 frame_ids_light_dark1=[1,2],frame_ids_dark2=[3,4])["v"]
        self.assertEqual(desc["status"],"descriptive")
        self.assertIsNone(desc["significance"])
        self.assertEqual(pattern_correlation(light,d,independent=True,
                                 frame_ids_light_dark1=[1,2],frame_ids_dark2=[2,3])["v"]["status"],"undetermined")

    def test_highpass_finite_roi_reference(self):
        # Direct construction of each output row of the white-noise operator.
        # Three selected positions include adjacent and partially overlapping support.
        keep=np.zeros((2,4),bool)
        keep[0,0]=keep[0,1]=keep[1,3]=True
        rows=[]
        for y,x in np.argwhere(keep):
            response=np.zeros((20,22))
            for j,wj in enumerate((1,2,1)):
                for i,wi in enumerate((1,2,1)):
                    response[y+j:y+j+17,x+i:x+i+17] -= np.outer(
                        [min(7,11,a+1,17-a) for a in range(17)],
                        [min(7,11,a+1,17-a) for a in range(17)])*(wj*wi/(16*77**2))
            response[y+9,x+9]+=1
            rows.append(response.flatten())
        H=np.asarray(rows)
        center=np.eye(3)-np.ones((3,3))/3
        cov=H@H.T
        h,factor=centered_white_factor(keep,True)
        self.assertAlmostEqual(h,555977745/562448656)
        self.assertAlmostEqual(factor,np.trace(center@cov@center)/3)

    def test_dark_calibration(self):
        aa=spatial_components(np.array([[1,2,3],[3,4,5]]))
        for a,b in zip(aa,[5/3,1,2/3,0]): self.assertAlmostEqual(a,b)
        data=[dict(t_s=t,mean_dn=64+30*t,var_dn2=4+15*t) for t in (0,.5,1,1.5,2,2.5)]
        v=fit_dark_current(data,.5)["v"]
        self.assertEqual(v["pedestal_t0_dn"],64)
        self.assertEqual(v["var_dark_dn2_t0"],4)
        self.assertEqual(v["dark_current_e_per_s_mean"],60)
        self.assertEqual(v["dark_current_e_per_s_var"],60)
        self.assertEqual(v["slope_ratio"],.5)
        dark=np.full((4,8,8),64,np.uint16)
        self.assertEqual(set(calibrate_dark(dark,white_level=4095,cfa="RGGB")["v"]["channels"]),{"R","Gr","Gb","B"})

    def test_raw_rounding_and_contract(self):
        x=[np.nextafter(.5,0),.5,np.nextafter(.5,1),256.5]
        self.assertEqual(quantize_raw(x,0,4095).tolist(),[0,1,1,257])
        for w,d in [(65535,np.uint16),(65536,np.uint32),(2**32-1,np.uint32)]:
            a=quantize_raw([-1.5,np.nextafter(w-.5,0),w-.5,w,w+1],0,w)
            self.assertEqual(a.dtype,d)
            self.assertEqual(a.tolist(),[0,w-1,w,w,w])
        raw=dict(output_mode="raw_quantized",K=.5,seed=1)
        for w in [0,4095.5,2**32]:
            self.assertEqual(synthesize([0],**raw,b_pre_quantization_dn2=0,white_level=w)["notes"][-1][1],"E_WHITE_LEVEL_RANGE")
        for step in [2,16,.5]:
            self.assertEqual(synthesize([0],**raw,b_pre_quantization_dn2=0,adc_lsb_dn=step)["notes"][-1][1],"E_ADC_STEP_UNSUPPORTED")
        self.assertEqual(synthesize([0],**raw,b_measured_dn2=4)["notes"][-1][1],"E_NOISE_BUDGET_UNIDENTIFIABLE")
        self.assertEqual(synthesize([0],**raw,b_pre_quantization_dn2=0,bl_dn=4095)["notes"][-1][1],"E_BL_GE_WHITE")
        self.assertEqual(synthesize([0],**raw,b_pre_quantization_dn2=0,bl_dn=256.5)["v"]["raw"].tolist(),[257])
        self.assertEqual(synthesize([-1],**raw,b_pre_quantization_dn2=0)["invalid"],["clean_dn[0]"])
        self.assertEqual(synthesize([np.inf],**raw,b_pre_quantization_dn2=0)["notes"][-1][1],"E_NONFINITE")
        self.assertEqual(synthesize([0],**raw,b_pre_quantization_dn2=.5,sigma_row_dn=1)["notes"][-1][1],"E_ROW_EXCEEDS_B")
        a=synthesize([1000]*32,**raw,b_pre_quantization_dn2=4)["v"]["raw"]
        b=synthesize([1000]*32,**raw,b_pre_quantization_dn2=4)["v"]["raw"]
        np.testing.assert_array_equal(a,b)

    def test_python_js_parity(self):
        node=os.environ.get("SENSOR_NOISE_NODE") or shutil.which("node")
        if not node: self.skipTest("Node.js unavailable")
        vectors=load("sensor_noise_vectors.json")
        f=load("sensor_noise_ptc_fixture.json")
        doc=f["expected_c_output"]
        vectors.extend([{"tool":"fit_ptc","input":{"ptc_points":doc,**f["f_options"]}},
                        {"tool":"fit_ptc","input":{"ptc_points":doc,"method":"wls_model"}},
                        {"tool":"fit_ptc","input":{"ptc_points":doc,**f["f_options"],"method":"wls_model"}}])
        out=subprocess.run([node,str(HERE/"sensor_noise_calculator.test.js"),"--bridge"],
                           input=json.dumps(vectors),text=True,capture_output=True,check=True)
        results=json.loads(out.stdout)
        self.assertEqual(len(results),len(vectors))
        for i,(v,js) in enumerate(zip(vectors,results)):
            with self.subTest(vector=i):
                self.compare(TOOLS[v["tool"]](**v["input"]),js)

if __name__=="__main__":
    unittest.main()
