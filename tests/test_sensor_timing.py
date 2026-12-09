"""Tests for examples/python/sensor_timing.py (chapter 03).

Runs the shared vectors in tests/sensor_timing_vectors.json, which the
browser calculator test (tests/sensor_timing_calculator.test.js) also uses,
plus CLI checks. Standard library only:

    python -m unittest discover -s tests -v
"""
import contextlib
import io
import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "examples", "python"))

import sensor_timing as st  # noqa: E402

with open(os.path.join(HERE, "sensor_timing_vectors.json"), encoding="utf-8") as f:
    VEC = json.load(f)


def case_input(c):
    p = dict(VEC["base"][c["base"]])
    p.update(c.get("set", {}))
    return p


class SharedVectors(unittest.TestCase):
    def test_vectors(self):
        units = VEC["units"]
        for c in VEC["cases"]:
            with self.subTest(c["name"]):
                r = st.compute(case_input(c))
                self.assertEqual(r["invalid"], c.get("invalid", []))
                if c.get("invalid"):
                    self.assertEqual(r["notes"], [["err", "invalid"]])
                    continue
                self.assertNotIn("ok", [n[0] for n in r["notes"]])
                self.assertEqual([n[1] for n in r["notes"]], c.get("notes", []))
                tol = c.get("tol", 1e-6)
                for k, exp in c.get("v", {}).items():
                    got = r["v"][k]
                    if exp is None:
                        self.assertIsNone(got, k)
                        continue
                    self.assertTrue(math.isfinite(got), k)
                    self.assertLessEqual(abs(got / units[k] - exp), tol * max(1, abs(exp)),
                                         f"{k}: {got / units[k]} != {exp}")


class Formulas(unittest.TestCase):
    def test_rate_order(self):
        # R_avg <= R_line <= R_pix when VTS >= H (03.3), physical clock basis
        for m in st.EXAMPLES:
            if m.basis != "array":
                continue
            v = st.compute(st.mode_params(m))["v"]
            self.assertLessEqual(v["mipi_avg"], v["mipi_line"] * (1 + 1e-12))
            self.assertLessEqual(v["mipi_line"], v["mipi_pix"] * (1 + 1e-12))
            self.assertAlmostEqual(v["mipi_line"] / v["mipi_avg"], m.vts / m.height, places=9)

    def test_control_basis_has_no_line_rates(self):
        m = st.EXAMPLES[-1]
        self.assertEqual(m.basis, "control")
        v = st.compute(st.mode_params(m))["v"]
        for k in ("mipi_line", "mipi_pix", "mipi_req"):
            self.assertIsNone(v[k])
        self.assertAlmostEqual(v["tframe"], 3560 * 853 / 182.4e6, places=15)

    def test_imx219_bus_rate(self):
        self.assertAlmostEqual(st.bus_pixel_rate(456e6, 2, 10), 182.4e6, places=3)

    def test_vts_for_target_out_of_range(self):
        self.assertIsNone(st.vts_for_target(74.25e6, 2200, 5e-324, 1080))
        self.assertEqual(st.vts_for_target(74.25e6, 2200, 25, 1080), (1350, False))
        self.assertEqual(st.vts_for_target(74.25e6, 2200, 40, 1080), (1080, True))

    def test_validate_fields(self):
        p = st.mode_params(st.Mode("x", 74.25e6, 0, 1125, 1920, 1080, lanes=0))
        self.assertEqual(st.validate_fields(p), ["hts", "lanes"])
        p = st.mode_params(st.Mode("x", 74.25e6, 2200, 1125, 1920, 1080, lanes=5))
        self.assertEqual(st.validate_fields(p), ["lanes"])


class CLI(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                st.main(list(args))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    MODE = ["--pix", "74.25e6", "--hts", "2200", "--vts", "1125",
            "--width", "1920", "--height", "1080"]

    def test_inapplicable_line_model_keeps_frame_floor(self):
        code, out, _ = self.run_cli(*self.MODE, "--emb-lines", "300")
        self.assertEqual(code, 0)
        self.assertIn("R_avg 397.44, R_line N/A, R_pix N/A", out)
        self.assertIn("R_avg 198.72, R_pix N/A, design target N/A", out)
        self.assertIn("no link frequency given", out)
        self.assertIn("line model not applicable", out)
        self.assertNotIn("194.40", out)

    def test_control_domain_readout_is_not_applicable(self):
        code, out, _ = self.run_cli(
            "--pix", "364.8e6", "--hts", "3560", "--vts", "1706",
            "--width", "1640", "--height", "1232", "--basis", "control",
        )
        self.assertEqual(code, 0)
        self.assertIn("Equivalent Line Time = 9.7588 us", out)
        self.assertIn("16.6485 ms", out)
        self.assertIn("Physical Readout Span [ms] = N/A", out)
        self.assertIn("First-to-last Row Skew [ms] = N/A", out)

    def test_examples(self):
        code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("777.60", out)
        self.assertIn("182.4 Mpixel/s", out)

    def test_custom_default_two_lanes(self):
        code, out, _ = self.run_cli(*self.MODE, "--fps", "25")
        self.assertEqual(code, 0)
        self.assertIn("2 lanes", out)
        self.assertIn("R_avg 311.04", out)
        self.assertIn("= 1350 lines", out)

    def test_target_above_max_fps(self):
        code, out, _ = self.run_cli(*self.MODE, "--fps", "1000")
        self.assertEqual(code, 0)
        self.assertIn("= 1080 lines", out)
        self.assertIn("target above the maximum FPS", out)

    def test_link_below_avg(self):
        code, out, _ = self.run_cli(*self.MODE, "--emb-lines", "300", "--link", "190e6")
        self.assertEqual(code, 0)
        self.assertIn("[err] lane rate < R_avg", out)

    def test_errors(self):
        for extra in (["--lanes", "0"], ["--fps", "0"], ["--fps", "-5"],
                      ["--bpp", "0"], ["--link", "0"], ["--margin", "-1"],
                      ["--lanes", "5"], ["--pix", "inf"], ["--vts-step", "0"]):
            with self.subTest(extra):
                code, _, err = self.run_cli(*self.MODE, *extra)
                self.assertEqual(code, 2)
                self.assertIn("invalid value", err)
        code, _, err = self.run_cli("--pix", "74.25e6", "--hts", "2200")
        self.assertEqual(code, 2)
        code, _, err = self.run_cli("--fps", "25")
        self.assertEqual(code, 2)
        code, _, err = self.run_cli(*[a if a != "1920" else "0" for a in self.MODE])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
