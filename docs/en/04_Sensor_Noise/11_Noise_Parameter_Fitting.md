**English** | [简体中文](../../zh-CN/04_Sensor_Noise/11_Noise_Parameter_Fitting.md) | [한국어](../../ko-KR/04_Sensor_Noise/11_Noise_Parameter_Fitting.md)

# 04.11 Noise Parameter Fitting

The photon transfer curve (04.7) is only as good as the points that go into it and the regression that comes out of it. This page covers protocol C (turning light and dark pairs into PTC points), the `ptc-points/1.0` document that hands those points to protocol F, and the fit itself: the EMVA fit range, OLS versus two-pass WLS, the project's x-error gate, the linearity check, uncertainty, the dark-noise outputs of the two PTC flows, and the four Bayer channels.

> **Learning goals**
>
> - Build PTC points from matched light and dark pairs and pass them to the fit as a `ptc-points/1.0` document without conversion.
> - Apply the EMVA 0–70 % fit range, the saturation and capture-quality exclusions and the 1 % x-error gate (project rule).
> - Choose between OLS and two-pass WLS, and know when the tool falls back and when standard errors are N/A.
> - Tell temporal dark noise at a fixed exposure (flow A) from read noise extrapolated to $t\to0$ (flow B), and never read noise from the intercept.
> - Fit R, Gr, Gb and B separately with the correct CFA phase.

## 1. From captures to PTC points (protocol C)

The EMVA photon transfer relation [R1, §2.4, Eq. (15), p.10] links temporal variance and mean:

$$
\sigma_y^2=\underbrace{K^2\sigma_d^2+\sigma_q^2}_{\text{offset}}+\underbrace{K}_{\text{slope}}\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.35}
$$

Each point $i$ is a light pair plus a dark pair with **the same exposure time and settings**. Means use EMVA Eq. (16), temporal variances the two-frame difference of Eq. (18) [R1, §2.5, p.10] (04.7). From them the point records the RAW light mean $\mu_{L,i}$, the RAW dark mean $\mu_{D,i}$, the light and dark temporal variances $v_{L,i}$ and $v_{D,i}$, and derives

$$
x_i=\mu_{L,i}-\mu_{D,i},\qquad u_i=v_{L,i}-v_{D,i},\qquad E[u_i]=K\,x_i,\quad E[\text{intercept}]=0
\tag{4.35a}
$$

Subtracting the dark **mean** removes black level and mean dark signal; subtracting the dark **variance** removes read, quantization and dark-current shot noise. Both need the matched dark pair.

| Flow | What varies | Dark pairs |
|---|---|---|
| A, `A_fixed_exposure` | irradiance, at one exposure | at least one pair; a repeat every few steps is recommended to watch drift |
| B, `B_fixed_irradiance` | exposure time, at fixed irradiance (EMVA §6.5, method I) | one matched pair **per exposure** [R1, §6.5, p.21]; the dark pair of the shortest exposure must not replace the others |

EMVA asks for at least 50 exposure steps (production tests may use 9) and two frames per step [R1, §6.5, p.21]. The project's regression tests use at least 12 steps without any normative claim; three representative steps with $L\ge32$ frames feed the frame-correlation screen (04.9).

## 2. The hand-off document `ptc-points/1.0`

`ptc_points_from_stacks` (protocol C) **outputs** and `fit_ptc` (protocol F) **inputs** the same document, with no adapter in between. Its JSON Schema (draft 2020-12) is [`ptc-points.schema.json`](../../../examples/python/sensor_noise/ptc-points.schema.json).

| Level | Fields |
|---|---|
| Top | `schema` = `"ptc-points/1.0"`, `domain` = `"raw"`, `adc_lsb_dn` = 1, `white_level`, `ptc_flow`, `points`, optional `saturation_reference` {`mean_light`, `dark_mean`, `frac_at_white` in 0.001–0.002} |
| Point | `point_id`, `exposure_s` (effective), `n_pixels`, optional `n_pixels_dark`, `mean_light`, `light_temporal_variance` (already divided by 2), `dark_mean`, `dark_temporal_variance`, `dark_pair_id`, `black_level` (only for the engineering convention B), `frac_at_white`, `frac_at_zero`, `flags` |

All means are **RAW codes including the black level**. Data whose black level was already subtracted are rejected, so the black level cannot be subtracted twice. The schema fixes structure and types. Some rules depend on other fields and are checked at run time by the tools:

- means lie in $[0,W]$ of the declared white level; variances are not negative (`E_NEGATIVE_VARIANCE`);
- dark mean, dark variance and `dark_pair_id` are present together or absent together (absent only for the engineering convention B, `E_NO_MATCHED_DARK` otherwise);
- points sharing a `dark_pair_id` carry identical dark fields (`E_DARK_GROUP_INCONSISTENT`); in flow B a dark group cannot be reused across exposures;
- flow A requires one exposure for all points (`E_CONVENTION_REQUIRES_FIXED_T`);
- unknown flags are rejected; the absence of a flag does not prove white noise.

## 3. Fit range, exclusions and linearity

![Figure 4-5. PTC fit range](../../../assets/04_Sensor_Noise/fig4-5_ptc_fit_range.svg)

*Figure 4-5. PTC fit range. Simulated. Dark-subtracted temporal variance against net mean (DN) of synthetic RAW pairs (64 × 64 pixels, two frames per point, K = 0.5 DN/e⁻, pre-quantization b = 4 DN², black level 64, W = 4095): points used, points excluded beyond 70 % of the net saturation, the OLS fit line and the saturation level found by the 0.1–0.2 % rule. Generated by `examples/python/sensor_noise_figures.py`.*

**EMVA fit range.** The gain regression uses points from the minimum up to 70 % of saturation, $0\le x_i\le0.7(\mu_{y.\text{sat}}-\mu_{y.\text{dark}})$, with offset and slope both unknown [R1, §6.6, Eq. (50), p.23]. Saturation is the mean at which 0.1–0.2 % of the pixels reach the maximum value [R1, §6.6, p.23]. The tool takes the net saturation from `mu_sat_dn`, otherwise from `saturation_reference`, otherwise from the first point whose `frac_at_white` lies in 0.001–0.002; without any of them the fit is refused. Eq. (50) writes the net mean but the following text speaks of the raw light mean; the two give the same slope only with a constant dark mean. This project always uses the net mean $x_i$.

**Exclusions (project rules).** A point is kept in the output but left out of the fit when

- $x_i$ lies outside the fit range (`fit_range`);
- more than 0.2 % of its light pixels equal $W$, or it carries the flags `illumination_drift` or `saturated` (`capture_quality`);
- it fails the x-error gate (`x_error`, below).

The result without the quality exclusions is reported as `unexcluded`, so the effect of excluding is visible.

**x-error gate (project rule).** With independent light and dark pairs, independent frames and white, equal-variance pixels, $\mathrm{SE}(x_i)^2\approx v_{L,i}/(2n_{L,i})+v_{D,i}/(2n_{D,i})$. A point with $x_i\le0$ or $\mathrm{SE}(x_i)/x_i>1\,\%$ is excluded with `W_X_ERROR`; exactly 1 % is kept. When the conditions are not confirmed, the SE is N/A and a positive point is marked `unverified`; it still enters the engineering point estimate, but it does not claim to pass the gate. The 1 % limit is an engineering choice of this project, not an EMVA requirement.

**Linearity check.** EMVA requires the mean relative deviation of the local slopes in the 0–70 % range to stay below 3 % and computes the local slopes with cubic B-splines [R1, Eq. (51), p.23–24]; the text says "mean", while the printed formula shows no $1/n$, and this project reads it with $1/n$. The tool uses differences of neighbouring points instead (`linearity_dev_simplified`, `W_NONLINEAR` above 3 %). This simplified check is not the EMVA check, and it is a different test from the 5–95 % response linearity of EMVA §6.9. With two-frame variances of small ROIs the local slopes are noisy, so the simplified check can raise `W_NONLINEAR` even for data from an exactly linear model; the synthetic workflow `examples/python/sensor_noise_workflow.py` (96×96 pixels per point) shows such a case. The 3 % threshold is not changed for this.

A curved PTC also shows in the intercept. With $x=[100,400,900,1600]$ and $u=0.5x+4+10^{-4}x^2$, `fit_ptc` returns the slope 0.6733, the intercept −37.44 DN², a simplified deviation of 12.04 %, `W_NONLINEAR` and `W_NEGATIVE_INTERCEPT` (Theory). The negative intercept is a symptom of the wrong model, not a negative noise.

## 4. OLS and two-pass WLS

**OLS** is the baseline. The variance of each $u_i$ grows roughly with $v_{L,i}^2$, so `method="wls_model"` offers a plug-in WLS point estimate:

1. Pool the dark variance over the **unique** dark groups used in the gain fit:

    $$
    \bar v_D=\frac{\sum_g(n_{D,g}-1)v_{D,g}}{\sum_g(n_{D,g}-1)}
    $$

    A dark pair reused by several points counts once.
2. Starting from OLS, predict $\hat v_{L,i}=\hat Kx_i+\hat c+\bar v_D$ and set $w_i^{-1}=2\hat v_{L,i}^2/n_{L,i}+2\bar v_D^2/n_{D,i}$.
3. Refit and repeat once (two passes).

The tool falls back to OLS with `W_WLS_FALLBACK` and a reason when dark groups are incomplete or white noise is not confirmed (`dark_or_white_noise_unconfirmed`), for the engineering affine fit (`engineering_affine`), or when a predicted variance is not positive (`nonpositive_prediction`). The pooled dark variance is an approximate working weight, especially when the dark variance differs between exposures. GLS and bootstrap are not implemented.

## 5. Uncertainty, only under stated conditions

For independent light and dark pairs, independent pixels and near-Gaussian noise, $\operatorname{Var}(u_i)\approx2v_{L,i}^2/n_{L,i}+2v_{D,i}^2/n_{D,i}$ (variance form of EMVA Eq. (19)). Shared dark pairs correlate the $u_i$. The coefficient covariance is therefore a sandwich,

$$
\begin{aligned}&(X^\top WX)^{-1}X^\top W\operatorname{Cov}(\mathbf u)\\&\quad WX(X^\top WX)^{-1}\end{aligned}
$$

where

$$
\begin{aligned}\operatorname{Cov}(\mathbf u)&=\operatorname{diag}(\operatorname{Var}v_{L,i})\\&\quad+\sum_g\operatorname{Var}(v_{D,g})\mathbf 1_g\mathbf 1_g^\top\end{aligned}
$$

A single dark group adds only to the intercept variance; several groups also affect the slope.

`K_se`, `K_ci95` (±1.96 SE), `resid_intercept_se` and the per-point SEs are given only when `noise_whiteness_confirmed=True`, every point has its pixel counts, dark fields and `dark_pair_id`, and no point carries `frame_correlation`, `row_noise`, `column_noise` or `spatial_correlation`. Otherwise they are `null` (N/A) and `ci_kind` is `null`. The flag means that the light and dark pairs are independent, the frames within each pair are independent, and the pixels are spatially white with equal variance; the tool cannot test this for you.

## 6. Dark noise: flow A and flow B

The two flows produce different dark quantities, and neither comes from the intercept.

| Output | Flow A (fixed exposure) | Flow B (fixed irradiance) |
|---|---|---|
| `var_dark_dn2` | pooled measured dark variance at that exposure | one value per point |
| `temporal_dark_noise_e_at_t` | $\sqrt{v_D-\sigma_q^2}/K$ at this exposure; includes dark-current shot noise | `null` |
| `var_dark_dn2_t0` | `null` | linear extrapolation of the dark variance to $t\to0$; needs **at least 3** distinct exposures and a non-negative slope and intercept, otherwise `null` with `E_DARK_EXTRAPOLATION_FAILED` |
| `read_noise_e` | `null` (`not_available`) | $\sqrt{v_D(0)-\sigma_q^2}/K$ |

Both use EMVA Eq. (53) with the actual `quant_var_dn2` (default 1/12). With the native ADC step and the default quantization variance, $0\le v_D<0.24$ DN² gives only the upper bound $0.40/K$ (EMVA Eq. (54); status `upper_bound`, `W_LOW_DARK_NOISE`); with another quantization variance, a $v_D$ below that variance gives N/A. `input_referred_total_floor_e` $=\sqrt{v_D}/K$ includes quantization and is not $\sigma_d$.

**The intercept is not read noise.** After dark subtraction the expected intercept is 0. Inserting it into $\sqrt{(\text{intercept}-\sigma_q^2)}/K$ would take the square root of −1/12. The tool reports it as `resid_intercept_dn2`, a diagnostic of black-level or dark mismatch and nonlinearity. A negative intercept gives `W_NEGATIVE_INTERCEPT` (when its SE is available, only below −1.96 SE; when the SE is N/A, any negative value) and no physical bound of any kind.

**Engineering affine fit.** `fit_rule="engineering_affine"` fits $v_L$ against $x$ (convention A, fixed exposure only) or against $x^B=\text{mean\_light}-\text{black\_level}$ (convention B, zero-exposure pedestal) and returns `a_dn` and `b_affine_dn2`. It is not an EMVA result; its `b_affine_dn2` is the measured digital $b$ for the `linear_float` synthesis of 04.13.

The summary-point form shows the outputs and the gate on exact model numbers ($v_L=0.5x+v_D$, Theory):

```python
from sensor_noise.ptc_fitting import fit_ptc

def doc(rows, nd=65536, vd=4.0):               # rows: (net x, n_pixels), v_L = 0.5 x + v_D
    pts = [dict(point_id=f"P{i}", exposure_s=0.01, n_pixels=n, n_pixels_dark=nd,
                mean_light=64.0 + x, light_temporal_variance=0.5 * x + vd, dark_mean=64.0,
                dark_temporal_variance=vd, dark_pair_id="D0", frac_at_white=0.0,
                frac_at_zero=0.0) for i, (x, n) in enumerate(rows)]
    return dict(schema="ptc-points/1.0", domain="raw", adc_lsb_dn=1, white_level=4095,
                ptc_flow="A_fixed_exposure", points=pts)

f = fit_ptc(doc([(100, 65536), (400, 65536), (900, 65536), (1600, 65536)]),
            mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]
print("K = %.4f, intercept = %.4f DN^2, SE(u) at x = 1600: %.4f DN^2"
      % (f["K_dn_per_e"], f["resid_intercept_dn2"], f["u_se_dn2"][3]))
print("temporal dark noise at t: %.4f e- (%s), read_noise_e: %s, floor incl. quantization: %.4f e-"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"],
         f["input_referred_total_floor_e"]))

g = fit_ptc(doc([(99, 44), (100, 44), (101, 44), (0, 44), (-1, 44), (500, 65536), (1000, 65536)],
                nd=32, vd=16.0), mu_sat_dn=3000.0, noise_whiteness_confirmed=True)
print("x gate:", g["v"]["x_gate"])
print("x/SE(x) at 100: %.4f" % (100 / g["v"]["x_se_dn"][1]), " notes:", g["notes"])
```

Output:

```text
K = 0.5000, intercept = 0.0000 DN^2, SE(u) at x = 1600: 4.4416 DN^2
temporal dark noise at t: 3.9581 e- (measured), read_noise_e: None, floor incl. quantization: 4.0000 e-
x gate: ['excluded_x_error', 'used', 'used', 'excluded_x_error', 'excluded_x_error', 'used', 'used']
x/SE(x) at 100: 100.0000  notes: [['warn', 'W_X_ERROR', 'points[0]'], ['warn', 'W_X_ERROR', 'points[3]'], ['warn', 'W_X_ERROR', 'points[4]']]
```

At $x=100$ the relative error is exactly 1 % and the point is kept; at $x=99$ it is 1.007 % and excluded; $x\le0$ is always excluded. The dark variance of 4 DN² gives 3.9581 e⁻ of temporal dark noise at this exposure, and `read_noise_e` stays `None` because this is flow A.

## 7. Bayer channels (protocol E)

![Figure 4-14. Bayer channel split](../../../assets/04_Sensor_Noise/fig4-14_bayer_channels.svg)

*Figure 4-14. Bayer channel split. Concept. An RGGB mosaic split into R, Gr, Gb and B planes; a crop or a flip changes the CFA phase. Generated by `examples/python/sensor_noise_figures.py`.*

EMVA asks for each pixel position of the repeated colour pattern to be analysed separately [R1, §6.6, p.24; §6.7, p.25]. Each of R, Gr, Gb and B gets its own protocol C and F, its own saturation decision and its own $K$, $b$, DSNU and PRNU. Derive the CFA phase from the sensor coordinates, not from one header field: cropping an odd number of columns swaps the column phase, cropping an odd number of rows swaps the row phase, and flips or a 180° rotation of an even-sized image swap one or both (from RGGB: crop $x$ by 1 → GRBG, crop $y$ by 1 → GBRG, rotation 180° → BGGR). An odd width or height changes these rules. The ROI origin is kept on even coordinates (project convention), otherwise the tool returns `E_SHAPE`.

Consistency checks between the channels are project rules: equal $K$ within uncertainty is an engineering expectation, not a guarantee (device dependent); look also at the Gr/Gb mean difference, the black level per channel, and whether row or column DSNU appears in some channels only.

## 8. Python examples

**Flow A, four channels.** The frames are simulated with the RAW synthesis of 04.13 ($K=0.5$ DN/e⁻, pre-quantization $b=4$ DN², black level 64, $W=4095$), 256×256 RGGB, five light levels and one shared dark pair. The net saturation of this synthetic setup is given directly as 3000 DN, so the point at 2500 DN lies outside the 70 % range.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

rng = np.random.Generator(np.random.PCG64(11))
def pair(x_dn):                                # two simulated RAW frames, 256 x 256, RGGB
    clean = np.full((256, 256), float(x_dn))
    return np.stack([synthesize(clean, output_mode="raw_quantized", K=0.5,
                                b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                rng=rng)["v"]["raw"] for _ in range(2)])
levels = [100, 400, 900, 1600, 2500]           # net signal in DN; flow A, fixed exposure
light = {f"L{i}": pair(x) for i, x in enumerate(levels)}
dark = {"D0": pair(0)}                         # one matched dark pair, shared by all points
pairing = [{"light": key, "dark": "D0"} for key in light]

for ch in ("R", "Gr", "Gb", "B"):
    doc = ptc_points_from_stacks(light, dark, pairing, exposure_s=0.01, white_level=4095,
                                 cfa="RGGB", channel=ch)          # ptc-points/1.0
    f = fit_ptc(doc, mu_sat_dn=3000.0)["v"]                       # OLS, whiteness unconfirmed
    print(ch, "K = %.4f DN/e-" % f["K_dn_per_e"],
          "intercept = %+.2f DN^2" % f["resid_intercept_dn2"],
          "used", f["n_used"], "excluded", [e["reason"] for e in f["excluded"]])
print("temporal dark noise at t: %.3f e- (%s), read_noise_e: %s"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"]))
print("x gate:", f["x_gate"], " K_se:", f["K_se"])

w = fit_ptc(doc, mu_sat_dn=3000.0, method="wls_model", noise_whiteness_confirmed=True)["v"]
print("B, WLS: K = %.4f, 95 %% interval [%.4f, %.4f], gate %s"
      % (w["K_dn_per_e"], *w["K_ci95"], w["x_gate"][0]))
```

Output (Simulated):

```text
R K = 0.5035 DN/e- intercept = -0.44 DN^2 used 4 excluded ['fit_range']
Gr K = 0.5001 DN/e- intercept = -1.35 DN^2 used 4 excluded ['fit_range']
Gb K = 0.5016 DN/e- intercept = -0.10 DN^2 used 4 excluded ['fit_range']
B K = 0.5021 DN/e- intercept = +0.24 DN^2 used 4 excluded ['fit_range']
temporal dark noise at t: 3.976 e- (measured), read_noise_e: None
x gate: ['unverified', 'unverified', 'unverified', 'unverified', 'unverified']  K_se: None
B, WLS: K = 0.5031, 95 % interval [0.4955, 0.5106], gate used
```

Without confirmed whiteness the gate is `unverified` and there is no SE. The final fit declares whiteness, which is true here by construction of the simulation; on real captures it must come from the checks of 04.9. The intercepts scatter around zero, as (4.35a) predicts.

**Flow B, read noise by extrapolation.** Fixed irradiance (3000 e⁻/s), dark current 60 e⁻/s, five exposures with one matched dark pair each, one channel:

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

K, I_p, I_d = 0.5, 3000.0, 60.0                # DN/e-, photo and dark e-/s (model values)
times = [0.2, 0.4, 0.6, 0.8, 1.0]              # flow B: fixed irradiance, varying exposure

def flow_b(seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    def pair(x_dn):
        clean = np.full((256, 256), x_dn)
        return np.stack([synthesize(clean, output_mode="raw_quantized", K=K,
                                    b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                    rng=rng)["v"]["raw"] for _ in range(2)])
    light = {f"L{t}": pair(K * (I_p + I_d) * t) for t in times}
    dark = {f"D{t}": pair(K * I_d * t) for t in times}   # one matched dark pair per exposure
    doc = ptc_points_from_stacks(light, dark, [{"light": f"L{t}", "dark": f"D{t}"} for t in times],
                                 exposure_s={f"L{t}": t for t in times}, white_level=4095,
                                 ptc_flow="B_fixed_irradiance")
    return fit_ptc(doc, mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]   # white by construction

for seed in (12, 13):                          # both seeds are shown, see the text below
    f = flow_b(seed)
    print("seed %d: K = %.4f DN/e-, 95 %% interval [%.4f, %.4f]" % (seed, f["K_dn_per_e"], *f["K_ci95"]))
    print("  dark variance per exposure:", [round(v, 2) for v in f["var_dark_dn2"]])
    print("  dark variance extrapolated to t = 0: %.3f DN^2" % f["var_dark_dn2_t0"])
    print("  read noise extrapolated from the dark pairs: %.3f e- (status %s)"
          % (f["read_noise_e"], f["read_noise_status"]))
    print("  temporal_dark_noise_e_at_t:", f["temporal_dark_noise_e_at_t"])
```

Output (Simulated):

```text
seed 12: K = 0.5083 DN/e-, 95 % interval [0.5021, 0.5146]
  dark variance per exposure: [7.12, 10.11, 13.06, 16.09, 19.06]
  dark variance extrapolated to t = 0: 4.129 DN^2
  read noise extrapolated from the dark pairs: 3.957 e- (status measured)
  temporal_dark_noise_e_at_t: None
seed 13: K = 0.5006 DN/e-, 95 % interval [0.4944, 0.5068]
  dark variance per exposure: [7.1, 10.06, 13.1, 16.12, 19.2]
  dark variance extrapolated to t = 0: 4.036 DN^2
  read noise extrapolated from the dark pairs: 3.972 e- (status measured)
  temporal_dark_noise_e_at_t: None
```

Both seeds are printed on purpose. The example was first written with seed 12 alone; its 95 % interval [0.5021, 0.5146] does not contain the true $K=0.5$, and the page was then switched to seed 13, whose interval does. Showing only seed 13 would hide that choice, so both are kept. A 95 % interval built under its conditions (white noise, independent frames, the large-sample approximation) is expected to miss the true value in about 5 % of repetitions; two seeds cannot estimate this coverage. The model dark variance is $4+1/12+15t$ DN² (the measured digital variance includes the quantization of the simulated RAW), so the dark noise at $t=1$ s is clearly larger than the read noise (model value 4 e⁻). The read noise is not a 0 s capture: it is extrapolated to $t=0$ from the matched dark pairs, and the status `measured` means that it comes from measured dark frames. Matched dark subtraction keeps the dark-current shot noise out of the slope.

## 9. PTC fit calculator

The calculator fits summary points in the browser with the same rules as `fit_ptc`: EMVA 0–70 % range, exclusions, x-error gate, OLS or two-pass WLS with fallback, and the dark-noise outputs of flows A and B. It works on points that have already been measured or simulated. It uses the quality fields stored in the points (`frac_at_white`, flags) but never sees the frames, so it cannot check capture quality itself. Standard errors and intervals appear only when white noise is declared and all group fields are present; otherwise they are N/A. Results are analyses of the entered numbers, not measurements of a sensor.

<div class="timing-calc noise-calc" data-noise-calculator="fit_ptc" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 10. Common mistakes

| Mistake | Consequence |
|---|---|
| Fitting $v_L$ instead of $u=v_L-v_D$ in flow B | Dark-current shot noise enters the slope ($K(1+\mu_I/I_p)$, 04.7) |
| Using the dark pair of the shortest exposure for all exposures | Wrong $x$ and $u$ at long exposures |
| Reading read noise from the intercept | Square root of a negative number, or a meaningless value |
| Reporting `temporal_dark_noise_e_at_t` as read noise | Dark-current shot noise counted as read noise |
| Passing black-level-subtracted means | Rejected by the schema (`domain` must be `raw`) |
| Counting a reused dark pair once per point in the WLS pooling | Overweights that dark measurement |
| Quoting `K_ci95` without checking the conditions | False precision when frames or pixels are correlated |

## 11. Conditions and limits

- Linear camera, one gain, conversion-gain mode and bit depth, $K$ independent of signal; native ADC step only (`adc_lsb_dn` = 1).
- The fit range is an EMVA requirement; the x-error gate, the 0.2 % capture-quality limit, the simplified linearity check and the use of the net mean on the x axis are project rules.
- The standard errors are plug-in approximations under the stated conditions. There is no GLS, bootstrap or errors-in-variables regression in this version.
- All numbers on this page are theory or simulation; none comes from a real sensor, and the tool output is not an EMVA 1288 result.

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. The reading of the x axis of Eq. (50) and of the $1/n$ in Eq. (51) are this project's interpretations of an ambiguous text.

---

[← Previous: 04.10 Flat-Field Calibration](10_Flat_Field_Calibration.md) | [Contents](README.md) | [Next: 04.12 SNR and Dynamic Range →](12_SNR_and_Dynamic_Range.md)
