**English** | [简体中文](../../zh-CN/04_Sensor_Noise/05_FPN_DSNU_PRNU.md) | [한국어](../../ko-KR/04_Sensor_Noise/05_FPN_DSNU_PRNU.md)

# 04.5 FPN, DSNU and PRNU

Temporal noise changes from frame to frame; fixed pattern noise (FPN) does not. Every pixel has its own dark offset and its own sensitivity, and rows and columns can share offsets through their readout circuits. This page defines the dark signal non-uniformity (DSNU) and the photo response non-uniformity (PRNU) as EMVA 1288 measures them, shows how temporal noise left in an averaged image biases them, and explains the row/column/pixel split of EMVA Eq. (44), including why it is not the two-way ANOVA estimator and why its components can be negative.

> **Learning goals**
>
> - Separate spatial variance $s^2$ (fixed pattern) from temporal variance $\sigma^2$, and correct an $L$-frame average for its temporal residual.
> - Compute the row, column and pixel components with the exact EMVA solution and know when it is singular.
> - Read a negative component correctly: a signed finite-sample estimate, not a negative physical variance.
> - Tell PRNU flow A (spatial variance subtraction) from flow B (pixel-wise dark template) and avoid subtracting DSNU twice.

## 1. Where fixed patterns come from

| Pattern | Typical origin (Concept) | Domain where it appears | Scales with |
|---|---|---|---|
| Pixel DSNU | per-pixel dark current and offset differences | dark frames | exposure time and temperature for the dark-current part |
| Row / column offsets | shared row drivers, column amplifiers and column ADCs | dark and bright frames | mostly constant; can change with gain and mode |
| PRNU | differences in quantum efficiency, microlens and fill factor, conversion gain | bright frames, after dark subtraction | proportional to the net signal |
| Defect pixels | hot, dead or stuck pixels | both | device dependent |
| RTS pixels | a trap that switches a pixel between discrete levels | temporal, but pixel-specific | not modelled in this chapter |

The origins in the table are generic mechanisms, not statements about any particular sensor. EMVA 1288 Release 4.0 Linear [R1] does not include the non-uniformity of the dark current (DCNU) or of the full well in its scope (§4, p.13); this chapter reports the growth of DSNU with exposure only as an engineering indicator (04.4).

Fixed pattern noise is spatial: it is measured across the image, with symbol $s^2$. Temporal noise is measured along time, with symbol $\sigma^2$ (04.1). The two add in a single frame (EMVA Eq. (17)), which is why a single-frame variance is not a PTC quantity (04.7).

## 2. Spatial variance of an averaged image

Average $L$ frames to $\langle y\rangle[m][n]$ ($M$ rows, $N$ columns, mean $\mu_y$). The spatial variance is a population moment, divided by $MN$ (EMVA §4.2, Eqs. (33)–(35)):

$$
s^2_{y.\text{measured}}=\frac{1}{MN}\sum_{m=0}^{M-1}\sum_{n=0}^{N-1}\big(\langle y\rangle[m][n]-\mu_y\big)^2
\tag{4.18}
$$

The average still contains temporal noise with variance $\sigma_y^2/L$. EMVA Eq. (36) removes it:

$$
s^2_{y.\text{stack}}=s^2_{y.\text{measured}}-\sigma_y^2/L
\tag{4.19}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $\langle y\rangle$ | per-pixel mean of $L$ frames | DN |
| $\sigma_y^2$ | temporal variance of one frame (04.7) | DN² |
| $L$ | number of averaged frames | 1 |

Conditions: the frames are independent, the temporal noise is white in space, and the correction is made **in the same filter domain** as the variance. After the EMVA high-pass filter the white-noise residual is multiplied by a factor below one (04.10); applying the full-band $\sigma_y^2/L$ there over-corrects. EMVA computes the non-uniformity quantities other than the variance of §4.2 on averaged images with typically $L=100$–500 (§8, p.29). With two frames only, use the signed two-frame covariance (4.33) instead (04.7).

**Example (Theory, the C-1 fixture of this chapter).** A 50 % bright stack of $L=100$ frames with $\sigma^2_{y.50}=504$ DN² gives $s^2_{y.\text{measured}}=109.04$ DN². (4.19) removes 5.04 DN² and returns 104 DN².

## 3. Row, column and pixel components

### 3.1 The EMVA moment equations

Let $\mu_y[n]$ be the column means (average over the $M$ rows) and $\mu_y[m]$ the row means (average over the $N$ columns). EMVA Eqs. (38)–(41) define their spatial variances $s^2_{y.\text{cav}}$ and $s^2_{y.\text{rav}}$ with the divisors $N$ and $M$, both centred on the same global mean $\mu_y$. A column mean still contains $1/M$ of the pixel variance and a row mean $1/N$ of it, so with total $S=s^2_y$, column-mean moment $C=s^2_{y.\text{cav}}$ and row-mean moment $R=s^2_{y.\text{rav}}$ (temporal residuals already removed), Eqs. (37) and (42) form a linear system:

$$
S=s^2_\text{row}+s^2_\text{col}+s^2_\text{pixel},\qquad
C=s^2_\text{col}+\frac{s^2_\text{pixel}}{M},\qquad
R=s^2_\text{row}+\frac{s^2_\text{pixel}}{N}
$$

Its exact solution is EMVA Eq. (44) (p.15):

$$
s^2_\text{pixel}=\frac{MN}{MN-M-N}\,\big(S-C-R\big),\qquad
s^2_\text{col}=C-\frac{s^2_\text{pixel}}{M},\qquad
s^2_\text{row}=R-\frac{s^2_\text{pixel}}{N}
\tag{4.20}
$$

EMVA requires this exact solution; Eq. (45) is only its large-array approximation. The tools use (4.20).

| Case | Result |
|---|---|
| $M=N=2$ | $MN-M-N=0$: the system is singular; components are N/A, the total is kept |
| one row or one column | the three components cannot be identified separately; N/A |
| defect mask breaks the balanced rectangle | only the total $S$ is reported; row, column and pixel are N/A |
| any component $<0$ | kept with its sign, warning `W_NEGATIVE_COMPONENT`; its square root (a DSNU in e⁻) is N/A |

### 3.2 Exact solution is not the ANOVA estimator

The interaction sum of squares of the two-way layout is

$$
\begin{aligned}\mathrm{SS}_\text{int}&=\sum_{m,n}(y-\mu_y[m]-\mu_y[n]+\mu_y)^2\\&=MN\,(S-C-R)\end{aligned}
$$

The two estimators divide it differently:

| Estimator | Pixel component | Property |
|---|---|---|
| EMVA Eq. (44) | $\mathrm{SS}_\text{int}/(MN-M-N)$ | exact linear solution of the population-moment equations |
| balanced two-way ANOVA, residual mean square | $\mathrm{SS}_\text{int}/\big((M-1)(N-1)\big)$ | unbiased for white noise |

The denominators differ by exactly one, $(M-1)(N-1)=MN-M-N+1$. For a white-noise image of unit variance the expectations are therefore (Theory)

$$
E\big[s^2_\text{pixel}\big]=\frac{(M-1)(N-1)}{MN-M-N},\qquad E[\text{ANOVA}]=1 .
$$

For 2×3 data that is 2, for 4×4 it is 1.125, for 64×64 about 1.00025. "Exact solution" and "unbiased in finite samples" are different properties. This chapter follows EMVA, because the standard prescribes Eq. (44); the difference only matters for small arrays.

### 3.3 Worked example and negative components

For the 2×3 image $\begin{bmatrix}2&1&3\\2&5&5\end{bmatrix}$ (fixture D-5): mean 3, squared deviations 14, $S=7/3$; row means 2 and 4, $R=1$; column means 2, 3 and 4, $C=2/3$. Then $S-C-R=2/3$, $MN-M-N=1$, and (4.20) gives

| Total | Row | Column | Pixel |
|---|---|---|---|
| 7/3 | −1/3 | −4/3 | 4 |

$\mathrm{SS}_\text{int}=4$: ANOVA would report a residual mean square of 2, Eq. (44) reports 4. The negative row and column components do not mean that a variance is negative. They are finite-sample moment estimates: with few rows or columns the pixel term is large and uncertain, and subtracting $s^2_\text{pixel}/M$ and $s^2_\text{pixel}/N$ can overshoot. Even for pure white noise the row and column components of a 2×3 array have negative expectations (−1/2 and −2/3). The tools keep the sign, never clip to zero, and report the square root as N/A.

```python
import numpy as np
from sensor_noise.dark_calibration import spatial_components

d5 = np.array([[2, 1, 3], [2, 5, 5]], dtype=float)
print("Eq. (44) total, row, column, pixel:", [round(c, 6) for c in spatial_components(d5)])
inter = d5 - d5.mean(axis=1, keepdims=True) - d5.mean(axis=0) + d5.mean()
print("interaction sum of squares:", (inter**2).sum(), "-> ANOVA residual mean square:", (inter**2).sum() / 2)
print("2x2 components:", spatial_components(np.array([[1.0, 2.0], [3.0, 5.0]]))[1:])

rng = np.random.Generator(np.random.PCG64(912))
for m, n in [(2, 3), (4, 4)]:
    est = np.array([spatial_components(rng.standard_normal((m, n))) for _ in range(20000)])
    ss = est[:, 3] * (m * n - m - n)                  # interaction sum of squares
    print(f"{m}x{n} white noise: mean Eq. (44) pixel {est[:, 3].mean():.2f} "
          f"(theory {(m-1)*(n-1)/(m*n-m-n):.3f}), mean ANOVA {(ss / ((m-1)*(n-1))).mean():.2f}")
```

Output:

```text
Eq. (44) total, row, column, pixel: [2.333333, -0.333333, -1.333333, 4.0]
interaction sum of squares: 4.0 -> ANOVA residual mean square: 2.0
2x2 components: (None, None, None)
2x3 white noise: mean Eq. (44) pixel 1.99 (theory 2.000), mean ANOVA 1.00
4x4 white noise: mean Eq. (44) pixel 1.13 (theory 1.125), mean ANOVA 1.00
```

The Monte Carlo lines are Simulated (20 000 draws per size); they check the implementation against the analytic expectation and are not hardware evidence.

### 3.4 Temporal residual in the components

EMVA removes the temporal residual from the three moments as $\sigma^2/L$, $\sigma^2/(LM)$ and $\sigma^2/(LN)$. The dark tool estimates these residuals in the same domain from the data instead: from the half-difference image for a pair, and from the per-frame deviations divided by $L-1$ for a stack. Because (4.20) is linear, both have the same expectation under white noise. This is an engineering substitute and not a claim of full EMVA compliance.

![Figure 4-8. Row, column and pixel components](../../../assets/04_Sensor_Noise/fig4-8_row_column_pixel.svg)

*Figure 4-8. Simulated: a synthetic 64 × 64 dark pattern built from row (σ = 1.0 DN), column (σ = 0.7 DN) and pixel (σ = 1.5 DN) components, the three maps, and their Eq. (44) estimates next to the variances actually drawn. Generated by `examples/python/sensor_noise_figures.py`.*

**Example (Simulated).** A 16-frame dark stack, 64×64, with row offsets of variance 0.25 DN², column offsets 1 DN², pixel offsets 2.25 DN² and temporal noise 2 DN, rounded to integer codes:

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(4))
L, M, N = 16, 64, 64
row = rng.normal(0, 0.5, (M, 1))            # row offsets, variance 0.25 DN^2
col = rng.normal(0, 1.0, (1, N))            # column offsets, variance 1 DN^2
pix = rng.normal(0, 1.5, (M, N))            # pixel offsets, variance 2.25 DN^2
frames = np.rint(64 + row + col + pix + rng.normal(0, 2.0, (L, M, N))).astype(np.uint16)

v = calibrate_dark(frames, white_level=4095, K_dn_per_e=0.5)["v"]
print("temporal dark variance [DN^2]:", round(v["var_dark_dn2_at_t"], 3))
print("spatial total [DN^2]:", round(v["spatial_variance_dn2"], 3))
print("components [DN^2]:", {k: round(float(x), 3) for k, x in v["spatial_components_dn2"].items()})
print("pattern actually drawn:", round(row.var(), 3), round(col.var(), 3), round(pix.var(), 3))
print("DSNU total/row/col/pixel [e-]:", [round(v[k], 3) for k in ("dsnu_e", "dsnu_row_e", "dsnu_col_e", "dsnu_pixel_e")])
```

```text
temporal dark variance [DN^2]: 4.084
spatial total [DN^2]: 3.491
components [DN^2]: {'row': 0.229, 'column': 1.039, 'pixel': 2.223}
pattern actually drawn: 0.236 1.072 2.221
DSNU total/row/col/pixel [e-]: [3.737, 0.958, 2.038, 2.982]
```

The estimates follow the pattern that was actually drawn, not the nominal variances, because a finite pattern is one sample. The temporal variance is close to $4+1/12$ DN² (Gaussian noise plus rounding). The DSNU values of `calibrate_dark` are full-band: this tool does not apply the EMVA high-pass filter, so they are engineering values and not $\mathrm{DSNU}_{1288}$.

## 4. DSNU and PRNU as EMVA defines them

EMVA §8.3 (Eqs. (66), (67), p.30) defines both on high-pass-filtered averaged images (7×7 box, then 11×11 box, then 3×3 binomial, subtracted from the image, §8.1):

$$
\mathrm{DSNU}_{1288}=\frac{s_{y.\text{dark}}}{K}\ [\text{e}^-]
\tag{4.21}
$$

$$
\mathrm{PRNU}_{1288}=\frac{\sqrt{s^2_{y.50}-s^2_{y.\text{dark}}}}{\mu_{y.50}-\mu_{y.\text{dark}}}\ [\%]
\tag{4.22}
$$

and, for a linear sensor whose PRNU does not depend on signal, the spatial variance grows with the square of the net signal (EMVA §8.5, Eq. (68)):

$$
s_y^2=s^2_{y.\text{dark}}+\mathrm{PRNU}_{1288}^2\,(\mu_y-\mu_{y.\text{dark}})^2
\tag{4.23}
$$

Shot noise grows linearly with the signal and PRNU quadratically, so PRNU dominates the single-frame noise at high signal. With PRNU = 1 % the two are equal at $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻ (Theory, 04.6).

**Example (Theory, C-1).** Corrected spatial variances $s^2_{y.50}=104$ DN², $s^2_{y.\text{dark}}=4$ DN², net signal 1000 DN, $K=0.5$ DN/e⁻:

```python
from math import sqrt
from sensor_noise.temporal_statistics import stack_correct

s2_light = stack_correct(109.04, 504, 100)["v"]["corrected"]   # Eq. (4.19): 109.04 - 504/100
s2_dark = 4.0
print("corrected light spatial variance [DN^2]:", round(s2_light, 6))
print("PRNU1288 [%]:", round(100 * sqrt(s2_light - s2_dark) / 1000, 6))
print("DSNU1288 [e-]:", sqrt(s2_dark) / 0.5)
```

```text
corrected light spatial variance [DN^2]: 104.0
PRNU1288 [%]: 1.0
DSNU1288 [e-]: 4.0
```

The high-pass filter removes illumination non-uniformity, but it also removes real low-frequency PRNU and lens shading. A flat-field gain map for correction keeps all frequencies (04.10). Report the two separately.

## 5. Two PRNU flows and the double-subtraction trap

![Figure 4-9. PRNU flows A and B](../../../assets/04_Sensor_Noise/fig4-9_prnu_paths.svg)

*Figure 4-9. Concept: PRNU flow A (separate high-pass of the flat and dark means, each corrected for its own temporal residual $c_R(H)\,\sigma^2/L$, dark spatial variance subtracted once) versus flow B ($G=\bar F-\bar D$ pixel by pixel, residual $c_R(H)(\sigma_B^2/L_B+\sigma_D^2/L_D)$ removed, no further DSNU subtraction). $c_R(H)$ is the finite-ROI factor (04.10 §3), not the per-point factor $h$. Generated by `examples/python/sensor_noise_figures.py`.*

- **Flow A** (EMVA Eq. (67) path): average the flat and the dark stacks separately, filter both, correct each for its own temporal residual, then subtract the dark spatial variance **once**. Its physical reading assumes that the PRNU and DSNU patterns are uncorrelated.
- **Flow B** (engineering method of this project, not EMVA): subtract a matched master dark pixel by pixel, $G=\bar F-\bar D$. The DSNU is already gone from $G$; only the temporal residuals of both stacks remain, $\sigma_B^2/L_B+\sigma_D^2/L_D$. Subtracting the DSNU variance again is wrong.

| Path (idealised algebraic fixture, Theory) | Measured spatial variance [DN²] | Subtracted [DN²] | PRNU |
|---|---|---|---|
| A: flat / dark | 109.04 / 4.25 | 5.04 / 0.25, then flat − dark | 1 % |
| B: difference image | 105.29 | 5.04 + 0.25 | 1 % |
| B, DSNU subtracted again (wrong) | 105.29 | 5.04 + 0.25 + 4 | 0.9798 % |

The fixture gives the temporal residuals directly; for a real finite ROI they carry the centring factor $c_R(H)$, and the corrected value is N/A unless white-noise conditions are confirmed for the light and the dark stack separately (04.10). The two flows have the same expectation only when the patterns are uncorrelated; their outputs are named differently (`prnu_emva_flow_a`, `prnu_template_flow_b_*`) and must not be mixed.

## 6. Defect pixels and RTS

EMVA does not set a universal defect threshold. It describes defects with logarithmic and accumulated histograms of the averaged dark and bright images and leaves the threshold to the application (§4.4, p.15; §8.8) [R1].

Project rules used in this chapter:

1. Build the defect mask from an **independent training stack**, not from the frames that are analysed.
2. Apply the **same mask** at every exposure time. Removing pixels per exposure because they saturate changes the pixel population: in fixture D-10 (slopes 30 and 300 DN/s, the second class clipping at long exposure) per-exposure removal gives $480/7\approx68.6$ DN/s, the fixed mask 30 DN/s.
3. Report statistics with and without the mask; never drop pixels silently.

The dark tool flags hot-pixel candidates with a robust threshold (median + 5 robust spreads by default); see 04.9 §6. Random telegraph signal (RTS) pixels switch between discrete levels over time. They are not part of the Gaussian read-noise model of 04.3, and the tools of this chapter neither model nor detect them.

## 7. Common mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Spatial variance of an $L$-frame average without (4.19) | DSNU and PRNU too high, by $\sigma^2/L$ | subtract the temporal residual in the same filter domain |
| Using Eq. (45) or ANOVA divisors for the split | not the EMVA solution; small arrays differ strongly | use (4.20) |
| Clipping a negative component to zero | biased total, hidden uncertainty | keep the signed value, report the square root as N/A |
| Splitting a masked (unbalanced) image | components have no basis | report the total only |
| Subtracting DSNU after a pixel-wise dark subtraction (flow B) | PRNU too low | subtract only the temporal residuals |
| Comparing a full-band DSNU with $\mathrm{DSNU}_{1288}$ | different quantities | state the filter domain with every value |

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. Used: §4.2–§4.4 (Eqs. (33)–(45)), §8.1–§8.5 and §8.8 (Eqs. (66)–(68)). The border handling of the high-pass filter is not specified in the text that was read; the edge crop used here is a project rule.

No hardware was measured for this page. All numbers are Theory or Simulated.

---

[← Previous: 04.4 Dark Signal and Dark Current](04_Dark_Signal_and_Dark_Current.md) | [Contents](README.md) | [Next: 04.6 Poisson-Gaussian Model →](06_Poisson_Gaussian_Model.md)
