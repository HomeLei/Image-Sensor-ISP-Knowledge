"""Regression tests for sensor timing, CSI-2 payload limits, and documentation.

The expected values do not come from the code under test:
  * tests/sensor_timing_regression.json holds literal values derived by hand
    (exact rational arithmetic, the derivation is stored with each case);
  * the property tests below use an independent oracle written with
    fractions.Fraction directly from equations (3.7)-(3.10) of chapter 03.3;
  * the document tests read the Markdown sources of all three languages.

Standard library only:  python -m unittest discover -s tests -v
"""
import glob
import json
import math
import os
import re
import sys
import unittest
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "examples", "python"))

import sensor_timing as st  # noqa: E402

with open(os.path.join(HERE, "sensor_timing_regression.json"), encoding="utf-8") as f:
    REG = json.load(f)

LANGS = ("en", "zh-CN", "ko-KR")


def case_input(c):
    p = dict(REG["base"][c["base"]])
    p.update(c.get("set", {}))
    return p


def keys(r):
    return [n[1] for n in r["notes"]]


class RegressionCases(unittest.TestCase):
    """Run each regression vector as a named subtest."""

    def test_cases(self):
        units = REG["units"]
        for c in REG["cases"]:
            with self.subTest(c["id"] + " " + c["name"]):
                r = st.compute(case_input(c))
                e = c["expect"]
                self.assertEqual(r["invalid"], e.get("invalid", []))
                # global rule: the tool never reports a link "pass"
                self.assertNotIn("ok", [n[0] for n in r["notes"]], r["notes"])
                for k in e.get("notes_include", []):
                    self.assertIn(k, keys(r))
                for k in e.get("notes_exclude", []):
                    self.assertNotIn(k, keys(r))
                for k, exp in e.get("v", {}).items():
                    got = r["v"].get(k)
                    self.assertIsNotNone(got, k)
                    self.assertTrue(math.isfinite(got), k)
                    self.assertLessEqual(abs(got / units[k] - exp), 1e-9 * max(1, abs(exp)),
                                         f"{k}: {got / units[k]!r} != {exp!r}")
                for k in e.get("v_none", []):
                    self.assertIsNone(r["v"].get(k), k)
                for k, x in r["v"].items():   # no Infinity / NaN may leak out
                    if x is not None:
                        self.assertTrue(math.isfinite(x), f"{k} = {x}")


def oracle_rates(pix_mhz, hts, vts, w, h, emb, bpp, lanes):
    """Independent exact model of (3.7), (3.9), (3.10) in bit/s per lane."""
    pix = Fraction(pix_mhz) * 10**6
    fps = pix / (hts * vts)
    r_avg = Fraction(w * (h + emb) * bpp, lanes) * fps
    r_line = Fraction(w * bpp, lanes) * pix / hts
    r_pix = pix * bpp / lanes
    return r_avg, r_line, r_pix


class LinkProperties(unittest.TestCase):
    """Every link estimate must account for the frame-average payload lower bound."""

    LINK_KEYS = {"link_below_avg", "link_ge_avg", "link_ge_line", "link_ge_pix",
                 "link_model_na", "link_control_basis"}

    def test_below_avg_iff_lane_below_r_avg(self):
        base = dict(REG["base"]["1080p30"])
        for emb in (0, 2, 45, 300, 1080):
            for link in (150, 155.5199, 155.52, 160, 162, 170, 185.625, 190, 198.72, 200, 311.04, 400):
                p = dict(base, emb=emb, link=link)
                r = st.compute(p)
                r_avg, r_line, r_pix = oracle_rates(Fraction("74.25"), 2200, 1125, 1920, 1080, emb, 10, 2)
                lane = Fraction(str(link)) * 2 * 10**6
                ks = [k for k in keys(r) if k in self.LINK_KEYS]
                with self.subTest(emb=emb, link=link):
                    self.assertEqual(len(ks), 1, keys(r))
                    if lane < r_avg:
                        self.assertEqual(ks, ["link_below_avg"])
                    elif 1080 + emb > 1125:
                        self.assertEqual(ks, ["link_model_na"])
                    elif lane >= r_pix:
                        self.assertEqual(ks, ["link_ge_pix"])
                    elif lane >= r_line:
                        self.assertEqual(ks, ["link_ge_line"])
                    else:
                        self.assertEqual(ks, ["link_ge_avg"])

    def test_rate_values_match_oracle(self):
        for name in ("1080p30",):
            p = dict(REG["base"][name], emb=7)
            r = st.compute(p)
            r_avg, r_line, r_pix = oracle_rates(Fraction("74.25"), 2200, 1125, 1920, 1080, 7, 10, 2)
            self.assertAlmostEqual(r["v"]["mipi_avg"] / float(r_avg), 1, places=12)
            self.assertAlmostEqual(r["v"]["mipi_line"] / float(r_line), 1, places=12)
            self.assertAlmostEqual(r["v"]["mipi_pix"] / float(r_pix), 1, places=12)


class TargetVtsProperties(unittest.TestCase):
    """Check that VTS is the smallest valid value that keeps FPS at or below the target."""

    def check(self, base, targets):
        b = REG["base"][base]
        pix = Fraction(str(b["pix"])) * 10**6
        vmin = b["h"] + (b["minvb"] or 0)
        step = b["vtsstep"] or 1
        for t in targets:
            r = st.compute(dict(b, fps=t))
            with self.subTest(base=base, target=t):
                vts = r["v"]["vts_target"]
                self.assertIsNotNone(vts)
                self.assertEqual(vts, int(vts))
                vts = int(vts)
                self.assertGreaterEqual(vts, vmin)
                self.assertEqual((vts - vmin) % step, 0)
                tt = Fraction(t)
                fps_at = pix / (b["hts"] * vts)
                if vts > vmin:
                    self.assertLessEqual(fps_at, tt)                       # upper bound
                    self.assertGreater(pix / (b["hts"] * (vts - step)), tt)  # minimal
                else:
                    self.assertTrue(fps_at <= tt or "fps_capped" in keys(r))

    def test_1080p30_targets(self):
        targets = [25, 30, 29.97, 24, 23.976, 15, 40, 33750 / 1350.0000000005,
                   33750 / 1349.9999999995, 33750 / 1124.9999999, 33750 / 1125.0000001]
        self.check("1080p30", targets)

    def test_imx219_binned_targets(self):
        self.check("imx219_bin", [30, 60, 60.0656, 75, 80, 81.0695, 90, 10.5])


class ClockBasis(unittest.TestCase):
    """Control-domain (normalised) and register-domain timings give the same
    frame time; only the frame time may be used from a normalised pixel rate."""

    def test_imx219_binned_two_representations(self):
        control = Fraction(3560 * 1706) / Fraction("364.8e6")
        register = Fraction(3560 * 853) / Fraction("182.4e6")
        self.assertEqual(control, register)
        crop = Fraction(5200 * 2938) / Fraction("364.8e6")   # wrong convention, 03.2
        self.assertAlmostEqual(float(crop / control), 2.5155, places=4)
        r = st.compute(dict(REG["base"]["imx219_bin"]))
        self.assertAlmostEqual(r["v"]["tframe"] / float(control), 1, places=12)


def read_doc(lang, name):
    path = os.path.join(ROOT, "docs", lang, "03_Sensor_Timing", name)
    with open(path, encoding="utf-8") as f:
        return f.read()


class Documents(unittest.TestCase):
    def test_a10_aligned_row_separator(self):
        for lang in LANGS:
            t = read_doc(lang, "03_Frame_Rate.md")
            with self.subTest(lang):
                self.assertTrue(r"\\[6pt]" in t, r"missing \\[6pt] row separator")
                self.assertIsNone(re.search(r"(?<!\\)\\\[6pt\]", t), "single backslash before [6pt]")

    def test_a5_ccs_gain_parenthesised(self):
        for lang in LANGS:
            t = read_doc(lang, "05_Gain_and_Control_Latency.md")
            with self.subTest(lang):
                self.assertTrue("(m0 * x + c0) / (m1 * x + c1)" in t, "gain formula not parenthesised")
                self.assertFalse("= m0 * x + c0 / (m1 * x + c1)`" in t, "unparenthesised formula left")

    def test_a4_ov5640_not_vts_minus_4_for_manual(self):
        for lang in LANGS:
            t = read_doc(lang, "04_Exposure_and_Readout.md")
            with self.subTest(lang):
                self.assertTrue("AEC_PK_VTS" in t, "manual-exposure path of ov5640 not described")

    def test_b1_cphy_qualified(self):
        for lang in LANGS:
            t = read_doc(lang, "01_Clock_Tree.md")
            with self.subTest(lang):
                self.assertTrue("32b/9s" in t, "C-PHY encoding not qualified")

    def test_markers_kept(self):
        # unverifiable statements keep their marker (at least the 15 of round 1)
        for lang in LANGS:
            n = sum(len(re.findall(r"\*\*\[[^\]]+\]\*\*", read_doc(lang, os.path.basename(p))))
                    for p in glob.glob(os.path.join(ROOT, "docs", lang, "03_Sensor_Timing", "*.md")))
            with self.subTest(lang):
                self.assertGreaterEqual(n, 15)


if __name__ == "__main__":
    unittest.main()
