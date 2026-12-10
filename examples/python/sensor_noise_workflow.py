"""Complete synthetic calibration loop for chapter 04 (simulation diagnostic).

    synthetic RAW -> dark statistics -> flat statistics (PRNU flow B)
    -> ptc-points/1.0 hand-off (protocol C) -> PTC fit (protocol F)
    -> noise model -> RAW synthesis with the fitted parameters
    -> theory versus synthetic statistics

All frames are generated here with fixed PCG64 seeds, so every run prints the
same numbers. The "true" values are the parameters used to generate the frames.
The comparison shows how well the tools recover them from one synthetic data
set of this size. It is a simulation diagnostic, not a statement about the
calibration accuracy for a real sensor, and not an EMVA 1288 measurement.

Usage (from examples/python):
    python sensor_noise_workflow.py
"""
import numpy as np

from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.flat_calibration import prnu_flow_b, ptc_points_from_stacks
from sensor_noise.noise_model import noise_model
from sensor_noise.ptc_fitting import fit_ptc
from sensor_noise.raw_synthesis import synthesize

# ---- "true" parameters of the synthetic sensor (example values) ----
K_TRUE = 0.5          # system gain [DN/e-]
B_PRE = 4.0           # pre-quantization dark variance [DN^2] (sigma 2 DN = 4 e-)
BL, W = 64, 4095      # black level and white level [DN_raw]
PRNU_TRUE = 0.01      # 1 % gain non-uniformity
DSNU_DN = 1.0         # offset non-uniformity [DN]
SIZE, L = 96, 16      # 96 x 96 pixels, 16 frames per stack
FLAT_LEVEL = 1000.0   # flat level for PRNU [DN above BL]

rng = np.random.Generator(np.random.PCG64(20261209))
dsnu = np.round(DSNU_DN * rng.standard_normal((SIZE, SIZE))).astype(np.int64)  # fixed offset map [DN]
gain = 1 + PRNU_TRUE * rng.standard_normal((SIZE, SIZE))                     # fixed gain map
RAW = dict(output_mode="raw_quantized", K=K_TRUE, b_pre_quantization_dn2=B_PRE, bl_dn=BL, white_level=W)


def stack(clean, first_seed, n):
    """n RAW frames of the same clean image plus the fixed offset map.

    The offset (DSNU) is added to the integer codes after synthesis, so it carries
    no shot noise; codes stay inside [0, W].
    """
    frames = [synthesize(clean, seed=first_seed + i, **RAW)["v"]["raw"].astype(np.int64) for i in range(n)]
    return np.clip(np.stack(frames) + dsnu, 0, W).astype(np.uint16)


def flat_clean(level):
    return level * gain


def show(title):
    print(f"\n== {title} ==")


# 1. dark statistics -----------------------------------------------------------
dark = stack(np.zeros((SIZE, SIZE)), 1000, L)
d = calibrate_dark(dark, white_level=W, K_dn_per_e=K_TRUE)
dv = d["v"]
show("1. Dark statistics (calibrate_dark, 16 frames)")
print(f"dark mean            {dv['dark_mean_dn_at_t']:.3f} DN_raw   (BL {BL} + offset-map mean {dsnu.mean():.3f})")
print(f"temporal variance    {dv['var_dark_dn2_at_t']:.4f} DN^2   (pre-quant. {B_PRE} + 1/12 = {B_PRE + 1 / 12:.4f})")
print(f"DSNU                 {dv['dsnu_e'] * K_TRUE:.4f} DN     (offset map std {dsnu.std():.4f})")
print(f"notes                {d['notes']}")

# 2. flat statistics, PRNU flow B ----------------------------------------------
flat = stack(flat_clean(FLAT_LEVEL), 2000, L)
f = prnu_flow_b(flat, dark.mean(axis=0), L, dv["var_dark_dn2_at_t"], white_level=W,
                light_noise_white=True, dark_noise_white=True, stacks_independent=True)
fv = f["v"]
show("2. Flat statistics (prnu_flow_b, 16 flat + 16 dark frames)")
print(f"PRNU full band       {fv['prnu_template_flow_b_fullband']:.5f}   (gain map std {gain.std():.5f})")
print(f"PRNU high-pass       {fv['prnu_template_flow_b_highpass']:.5f}")
print(f"notes                {f['notes']}")

# 3. protocol C: two-frame pairs -> ptc-points/1.0 ----------------------------------
levels = [10, 40, 100, 200, 400, 700, 1000, 1500, 2000, 2500, 3000, 3400]
light, darks, pairing = {}, {}, []
for i, x in enumerate(levels):
    light[f"L{i}"] = stack(flat_clean(x), 3000 + 10 * i, 2)
    darks[f"D{i}"] = stack(np.zeros((SIZE, SIZE)), 3005 + 10 * i, 2)
    pairing.append(dict(light=f"L{i}", dark=f"D{i}"))
# saturation point: first level (1 DN steps) with 0.1-0.2 % of light pixels at W
for x in range(3700, 4100):
    pair = stack(flat_clean(x), 3900, 2)
    if .001 <= (pair == W).mean() <= .002:
        light["SAT"], darks["DSAT"] = pair, stack(np.zeros((SIZE, SIZE)), 3950, 2)
        pairing.append(dict(light="SAT", dark="DSAT"))
        break
doc = ptc_points_from_stacks(light, darks, pairing, exposure_s=0.01, white_level=W)
show("3. Protocol C hand-off (ptc-points/1.0)")
print(f"schema {doc['schema']}, flow {doc['ptc_flow']}, {len(doc['points'])} points")

# 4. protocol F: PTC fit ----------------------------------------------------------
fit = fit_ptc(doc)
pv = fit["v"]
show("4. PTC fit (fit_ptc, EMVA 0-70 % range, OLS)")
print(f"K                    {pv['K_dn_per_e']:.4f} DN/e-   (true {K_TRUE})")
print(f"1/K                  {pv['inv_K_e_per_dn']:.4f} e-/DN")
print(f"temporal dark noise  {pv['temporal_dark_noise_e_at_t']:.3f} e- at this exposure, from the measured "
      f"dark pair with 1/12 DN^2 quantization removed")
print(f"                     (model in the same domain: {np.sqrt(B_PRE) / K_TRUE:.3f} e-; "
      f"total floor incl. quantization {np.sqrt(B_PRE + 1 / 12) / K_TRUE:.3f} e-)")
print(f"read noise           {pv['read_noise_e']}   (flow A: fixed exposure, not t -> 0)")
print(f"points used          {pv['n_used']}, net saturation {pv['mu_sat_dn']:.1f} DN")
print(f"notes                {fit['notes']}")
print("W_NONLINEAR comes from the simplified local-slope check (mean |slope - K| / K > 3 %).")
print("With two-frame variances of 96 x 96 pixels each local slope is noisy, so the")
print("warning can appear for this ideal linear model; it is a hint, not a verdict.")

# 5. noise model from the fitted values ------------------------------------------
a_fit = pv["K_dn_per_e"]
b_measured = dv["var_dark_dn2_at_t"]
# Raw synthesis needs the pre-quantization variance. It is not taken as b - 1/12 by
# default: here the dark noise (about 2 DN) is well above 0.5 DN, so the 1/12 rule
# holds and the subtraction is an explicit, stated choice.
b_pre_fit = b_measured - 1 / 12
xs = [0, 100, 1000, 3000]
nm = noise_model(a_fit, np.sqrt(b_pre_fit) / a_fit, W / a_fit, xs)["v"]
show("5. Noise model Var(y|x) = a x + b from the fitted values")
print(f"a = {a_fit:.4f} DN, b measured = {b_measured:.4f} DN^2, b pre-quant. (explicit) = {b_pre_fit:.4f} DN^2")

# 6. synthesis with the fitted parameters and comparison ---------------------------
show("6. Theory versus synthetic statistics (RAW synthesis with fitted a, b)")
se = np.sqrt(2 / (128 * 128 - 1))
print(f"two-frame variance of 128 x 128 pixels: relative standard error about {se:.1%}")
print(f"{'x [DN]':>8} {'theory var':>11} {'synthetic var':>14} {'ratio':>7}")
for i, x in enumerate(xs):
    clean = np.full((128, 128), float(x))
    frames = np.stack([synthesize(clean, output_mode="raw_quantized", K=a_fit, b_pre_quantization_dn2=b_pre_fit,
                                  bl_dn=BL, white_level=W, seed=5000 + 2 * i + j)["v"]["raw"] for j in (0, 1)])
    var = float(np.var(frames[0].astype(float) - frames[1], ddof=1) / 2)
    th = nm["var_temporal_dn2"][i]
    print(f"{x:8d} {th:11.3f} {var:14.3f} {var / th:7.3f}")
print("\nSimulation diagnostic only: synthetic frames, fixed seeds, no hardware measurement.")
