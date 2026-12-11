"""Verify the optics contract and cross-runtime agreement."""

import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import unittest
from fractions import Fraction

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "examples/python"))
from optics import calculate
from optics.spectrum import integrate_spectrum


def load_vectors():
    return [
        v
        for name in (
            "optics_vectors.json",
            "optics_additional_vectors.json",
            "optics_p2_vectors.json",
        )
        for v in json.loads((HERE / name).read_bytes())["vectors"]
    ]


def adapt(x):
    if isinstance(x, list):
        return [adapt(v) for v in x]
    if isinstance(x, dict):
        kind = x.get("$adapter")
        if kind == "linspace":
            a, b, n = x["start"], x["stop"], x["count"]
            return [a] + [a + i * (b - a) / (n - 1) for i in range(1, n - 1)] + [b]
        if kind:
            return float(kind)
        return {k: adapt(v) for k, v in x.items()}
    return x


def field(result, path):
    names = re.findall(r"[^.\[\]]+", path)
    if names[0] == "checklist":
        row = next(r for r in result["checklist"] if r["item"] == names[1])
        result = row if names[2] in ("status", "reason") else row["value"]
        names = names[2:]
    for name in names:
        result = result[int(name)] if isinstance(result, list) else result[name]
    return result


class OpticsTest(unittest.TestCase):
    def compare(self, got, want, tol):
        if (
            isinstance(want, str)
            and isinstance(got, (int, float))
            and not isinstance(got, bool)
        ):
            want = float(want)
        if type(want) in (int, float):
            self.assertIn(type(got), (int, float))
            a, r = float(tol["abs"]), float(tol["rel"])
            if a == r == 0:
                self.assertEqual(struct.pack(">d", got), struct.pack(">d", want))
            else:
                self.assertLessEqual(
                    abs(got - want), max(a, r * abs(want)), (got, want)
                )
        elif isinstance(want, list):
            self.assertIsInstance(got, list)
            self.assertEqual(len(got), len(want))
            for a, b in zip(got, want):
                self.compare(a, b, tol)
        elif isinstance(want, dict):
            self.assertEqual(set(got), set(want))
            for key in want:
                self.compare(got[key], want[key], tol)
        else:
            self.assertIs(type(got), type(want))
            self.assertEqual(got, want)

    def check_vector(self, v):
        result = calculate(v["entry"], adapt(v["inputs"]))
        json.dumps(result, allow_nan=False)
        expect = v["expect"]
        self.assertEqual(result["label"], "theory")
        self.assertIn(["info", "W_MODEL_IDEAL"], result["notes"])
        if expect["error"]:
            error = expect["error"]
            self.assertEqual(result["invalid"], [error["field"]])
            self.assertIn(["err", "invalid"], result["notes"])
            self.assertIn(["err", error["code"], error["field"]], result["notes"])
            self.assertTrue(all(x is None for x in result["v"].values()))
        else:
            self.assertEqual(result["invalid"], [])
        for k, y in expect["fields"].items():
            self.compare(field(result["v"], k), y, v["tolerance"])
        for k, y in expect["diag"].items():
            self.compare(result["diag"][k], y, v["tolerance"])
        for n in expect["notes_include"]:
            self.assertIn(
                n,
                (
                    [x[1] for x in result["notes"]]
                    if isinstance(n, str)
                    else result["notes"]
                ),
            )
        for n in expect.get("notes_exclude", []):
            self.assertNotIn(n, [x[1] for x in result["notes"]])
        return result

    def test_vectors(self):
        for v in load_vectors():
            with self.subTest(v=v["id"]):
                self.check_vector(v)

    def test_dual_runtime(self):
        node = os.environ.get("OPTICS_NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node is required for dual-runtime acceptance")
        remote = json.loads(
            subprocess.check_output(
                [node, str(HERE / "optics_calculator.test.js"), "--results"]
            )
        )
        vectors = load_vectors()
        self.assertEqual(list(remote), [v["id"] for v in vectors])
        for v in vectors:
            with self.subTest(v=v["id"]):
                result = calculate(v["entry"], adapt(v["inputs"]))
                tolerance = v["tolerance"]
                self.compare(result, remote[v["id"]], tolerance)

    def test_depth_against_ray_bisection(self):
        for f, n, c, s in [(4, 2, 0.003, 1000), (8, 4, 0.002, 120), (1, 2, 0.001, 20)]:
            f, n, c, s = map(Fraction, (f, n, c, s))
            focus = 1 / (1 / f - 1 / s)

            def blur(x):
                image = 1 / (1 / f - 1 / x)
                return (f / n) * abs(1 - focus / image)

            def solve(lo, hi, near):
                for _ in range(100):
                    mid = (lo + hi) / 2
                    if (blur(mid) > c) == near:
                        lo = mid
                    else:
                        hi = mid
                return float((lo + hi) / 2)

            v = calculate(
                "depth_of_field",
                dict(f_mm=float(f), N=float(n), coc_um=float(c * 1000), s_mm=float(s)),
            )["v"]
            self.assertTrue(math.isclose(v["near_mm"], solve(f, s, True), rel_tol=1e-9))
            self.assertTrue(
                math.isclose(v["far_mm"], solve(s, 100 * s, False), rel_tol=1e-9)
            )

    def test_spectral_units_and_relative_reference(self):
        grid = [400, 410, 500]
        kwargs = dict(wavelength_nm=grid, spectrum=[1e-9] * 3, qe=[1] * 3)
        power = integrate_spectrum(**kwargs, kind="power")
        density = integrate_spectrum(**kwargs, kind="irradiance")
        area = integrate_spectrum(**kwargs, kind="irradiance", area_m2=0.002)
        self.assertEqual(
            (power["unit"], density["unit"], area["unit"]),
            ("e-/s", "e-/(s*m^2)", "e-/s"),
        )
        self.assertTrue(math.isclose(power["value"], 226535245539.4219, rel_tol=1e-14))
        self.assertEqual(power["value"], density["value"])
        self.assertTrue(math.isclose(area["value"], 453070491.07884383, rel_tol=1e-14))
        relative = dict(
            wavelength_nm=list(range(400, 701, 50)),
            spectrum=[1] * 7,
            qe=[0.5, 0.6, 0.7, 0.7, 0.6, 0.5, 0.4],
            lens_transmission=[0.9] * 7,
            ir_cut=[1, 1, 1, 1, 1, 0.5, 0],
            cfa=[0, 0.1, 0.6, 0.9, 0.5, 0.1, 0],
            kind="relative",
        )
        self.assertAlmostEqual(integrate_spectrum(**relative)["value"], 64.575)
        normalized = integrate_spectrum(**relative, normalize=True)
        self.assertEqual(normalized["unit"], "1")
        self.assertAlmostEqual(normalized["value"], 0.21525)
        for option in ("qe_includes_cfa", "qe_includes_ir_cut"):
            with self.assertRaises(ValueError):
                integrate_spectrum(**relative, **{option: True})

    def test_mtf_grid_and_sampling_bounds(self):
        for grid in (None, [i / 4 for i in range(4096)]):
            args = dict(lambda_nm=500, N_w=2, pitch_um=1)
            if grid is not None:
                args["nu_cy_mm"] = grid
            out = calculate("diffraction_mtf", args)
            v = out["v"]
            self.assertEqual(out["invalid"], [])
            self.assertEqual(len(v["nu_cy_mm"]), 121 if grid is None else 4096)
            for key in ("mtf_diff", "mtf_pix", "mtf_product"):
                self.assertTrue(all(0 <= x <= 1 for x in v[key]))
            self.assertTrue(all(0 <= x <= v["nyquist_cy_mm"] for x in v["alias_cy_mm"]))


if __name__ == "__main__":
    unittest.main()
