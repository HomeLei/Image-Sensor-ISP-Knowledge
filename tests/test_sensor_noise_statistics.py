"""Run the preregistered statistical acceptance cases and fault controls."""
import json
from pathlib import Path
import sys
import unittest

try:
    import numpy as np
    from scipy.stats import binom, chi2
except ImportError as exc:
    raise unittest.SkipTest("Statistical acceptance requires NumPy and SciPy") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples/python"))
from sensor_noise.raw_synthesis import quantize_raw, synthesize

PLAN = json.loads(Path(__file__).with_name("sensor_noise_statistics.json").read_text(encoding="utf-8"))

def generate(case, rng, **changes):
    """Materialize one frozen experiment with its assigned generator."""
    inputs = case["input"] | changes
    clean = np.full(case["shape"], inputs.pop("clean_dn"), dtype=np.float64)
    out = synthesize(clean, rng=rng, **inputs)
    if out["invalid"]:
        raise AssertionError(out)
    return out["v"]["y" if case["domain"] == "S1" else "raw"]

def evaluate(case, samples):
    """Measure one statistic and evaluate its frozen limits."""
    statistic = case["statistic"]
    expected, n = case["expected"], case["sample_count"]
    limits, alpha = case["threshold"], case["alpha"]
    if statistic == "event_count":
        v = int(np.count_nonzero(samples == case["event_code"]))
        tails = binom.cdf(v, n, expected), binom.sf(v-1, n, expected)
        return v, bool(min(tails) >= alpha/2), {"tails": tuple(map(float, tails)), "p": expected}
    v = samples.astype(np.float64, copy=False)
    if "postprocess" in case:
        params = case["postprocess"]
        v = (v + params["offset"]) * params["multiply"]
    if statistic.endswith("of_row_means"):
        v = v.mean(axis=1)
    if statistic.startswith("sample_variance"):
        value = float(v.var(ddof=1))
    elif statistic == "third_central_moment":
        value = float(np.mean((v - v.mean())**3))
    else:
        value = float(v.mean())
    if limits["kind"] == "exact_chi_square":
        df = limits["df"]
        lo, hi = chi2.ppf([alpha/2, 1-alpha/2], df)*expected/df
    else:
        lo, hi = limits["lower"], limits["upper"]
    return value, bool(lo <= value <= hi), {"lower": float(lo), "upper": float(hi)}

def child(case):
    root = np.random.SeedSequence(PLAN["random"]["root_seed"])
    return np.random.Generator(np.random.PCG64(root.spawn(20)[case["seed_index"]]))

class StatisticalAcceptance(unittest.TestCase):
    """Statistical acceptance uses frozen inputs, estimators and child streams."""
    def test_twenty_frozen_assertions(self):
        self.assertEqual([c["id"] for c in PLAN["assertions"]], list(range(1, 21)))
        self.assertEqual([c["seed_index"] for c in PLAN["assertions"]], list(range(20)))
        self.assertAlmostEqual(sum(c["alpha"] for c in PLAN["assertions"]), .001)
        self.assertEqual(PLAN["random"]["bit_generator"], "PCG64")
        for case in PLAN["assertions"]:
            with self.subTest(case=case["id"]):
                value, passed, bounds = evaluate(case, generate(case, child(case)))
                print("STAT",json.dumps(dict(id=case["id"],value=value,passed=passed,
                                               kind=case["threshold"]["kind"],bounds=bounds)))
                self.assertTrue(passed)

    def test_frozen_fault_injection(self):
        cases = {a["id"]: a for a in PLAN["assertions"]}
        case = cases[11]
        value, passed, limits = evaluate(case, generate(case, child(case), b_pre_quantization_dn2=4+1/12))
        print("FAULT",json.dumps(dict(id="duplicate-quantization",value=value,limits=limits,detected=not passed)))
        self.assertFalse(passed)
        case = cases[15]
        value, passed, limits = evaluate(case, generate(case, child(case), white_level=2**32-1))
        self.assertGreater(value - case["expected"], 17)
        print("FAULT",json.dumps(dict(id="bypass-clip",value=value,limits=limits,detected=not passed)))
        self.assertFalse(passed)
        correct = int(quantize_raw([256.5], 0, 4095)[0])
        faulty = int(np.rint(256.5))
        self.assertEqual(correct,257)
        self.assertNotEqual(faulty,257)
        print("FAULT",json.dumps(dict(id="half-even",value=faulty,expected=257,detected=True)))

if __name__ == "__main__":
    unittest.main()
