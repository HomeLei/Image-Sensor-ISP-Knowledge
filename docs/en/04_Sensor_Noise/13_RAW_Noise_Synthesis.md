**English** | [简体中文](../../zh-CN/04_Sensor_Noise/13_RAW_Noise_Synthesis.md) | [한국어](../../ko-KR/04_Sensor_Noise/13_RAW_Noise_Synthesis.md)

# 04.13 RAW Noise Synthesis

Calibrated parameters are used in two directions. Exposure normalization asks how $a$ and $b$ change when a frame is scaled, averaged or summed. Noise synthesis generates new RAW data from a clean image with the calibrated statistics, for example for testing or for training a denoiser. This page covers both: the scaling rules and where they stop, the synthesis algorithm with its two output modes and noise budgets, how the random output is validated, and what to watch when the result becomes training data.

> **Learning goals**
>
> - Apply $a'=ka$, $b'=k^2b$ only for a deterministic scale $k$, and use each exposure's own $b(t)$ when aligning exposures.
> - Choose between `linear_float` (measured digital $b$) and `raw_quantized` (explicit pre-quantization $b$), and know why there is no default $b-1/12$.
> - Describe the RAW contract: black level, half-up rounding, then clipping, then the unsigned cast.
> - Handle a clean reference that is itself an average of $N$ frames.
> - Explain how the random output is validated with pre-registered seeds and fixed thresholds.

## 1. Exposure normalization

**Theorem (Theory).** Let $y$ be in the DN domain after black-level subtraction with $\operatorname{Var}(y\mid x)=ax+b$, and $y'=ky$ with a deterministic constant $k>0$. Then $x'=kx$ and

$$
\operatorname{Var}(y'\mid x')=k^2(ax+b)=(ka)\,x'+k^2b
\ \Rightarrow\ a'=ka,\ \ b'=k^2b
\tag{4.29}
$$

Conditions:

1. $k$ is fixed and independent of the signal. A gain computed by AE from the current frame, or estimated from the same noisy data, is a random variable.
2. Multiply after black-level subtraction. Scaling $y_\text{raw}$ scales the black level to $k\,\mathrm{BL}$, which must then be removed.
3. No clipping and no requantization. Rounding the scaled values adds about 1/12 output DN², and only under the conditions of 04.3.
4. The clipping point scales too: a short exposure normalized by $k$ saturates at $k(W-\mathrm{BL})$.

| Operation | $a'$ | $b'$ |
|---|---|---|
| HDR short exposure × exposure ratio $r$ (same gain) | $ra$ | $r^2b$ |
| Average of $N$ independent frames | $a/N$ | $b/N$ |
| Sum of $N$ frames, or digital 2×2 same-colour sum | $a$ | $Nb$ |
| LCG × $r=K_H/K_L$ to the HCG scale | $K_H$ | $r^2b_L$ |
| Spatially varying gain $g(i)$ (lens-shading correction) | $g(i)a$ | $g(i)^2b$, noise varies with position |

Changing the exposure time changes $x$, not $a$ and $b$ (except that $b$ grows with dark current in convention A); changing the analog gain or the conversion-gain mode is not a scaling at all (04.8).

**Where (4.29) does not apply.**

| Case | Correct treatment |
|---|---|
| General linear operation (interpolation, linear part of demosaicing, resampling) | $\Sigma'=A\Sigma A^\top$; outputs become correlated. Averaging two independent pixels of variance 504 gives 252, not the 126 of "each pixel × 1/2" |
| Averaged frames that are not independent (repeated frames, temporal-denoiser output) | $\operatorname{Var}(\bar y)=\mathbf 1^\top\Sigma_t\mathbf 1/N^2$; two identical frames average to 504, not 252 |
| Random $k$ | $\operatorname{Var}(kY)\ne E[k]^2\operatorname{Var}(Y)$; with $Y=k\in\{1,2\}$ equally likely the true variance is 2.25, the deterministic formula gives 0.5625. The tool **rejects** this case (`E_RANDOM_SCALE_UNSUPPORTED`) and outputs no variance |
| Frames of different exposure aligned to one scale | use each exposure's own $b(t)$, including its dark-current shot noise, then multiply by $k^2$ |
| Frames with different $K$, or clipped frames | not applicable; normalize and check clipping separately |

**Unit normalization.** `normalize_unit` divides by $s=W-\mathrm{BL}$ (04.6): $a_n=a/s$, $b_n=b/s^2$. Dividing by $W$ instead, or normalizing before subtracting the black level, gives different numbers; the order must be recorded.

**Requantization.** With `requantize=True` the tool adds $1/12$ output DN² only when `requant_independent=True` declares that the rounding error is independent and uniform; otherwise the variance is `null` with `W_REQUANT_UNVERIFIED`.

```python
from sensor_noise.exposure_normalization import normalize_exposure as ne

r = ne(0.5, 4.0, k=4, x_eval_dn=1000, bl_dn=256, white_level=4095)["v"]   # short frame x 4
print("a' = %g, b' = %g, Var(1000) = %g, SNR = %.4f, clip at %g DN"
      % (r["a_prime_dn"], r["b_prime_dn2"], r["var_at_x_dn2"], r["snr_at_x"], r["clip_level_dn"]))
print("long frame: Var(1000) = %g, SNR = %.4f" % (0.5 * 1000 + 4, 1000 / (0.5 * 1000 + 4) ** 0.5))
e = ne(0.5, 10.0, operation="exposure_rescale", k=4, b_short_dn2=4 + 15 * 0.1)["v"]
print("own b(t_short) = 5.5 -> b' =", e["b_prime_dn2"], "(long-exposure b = 10 would give 160)")
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True)
print("requantized, independence not declared:", q["v"]["var_at_x_dn2"], q["notes"])
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True, requant_independent=True)
print("requantized, independence declared: %.4f" % q["v"]["var_at_x_dn2"])
u = ne(0.5, 4.0, operation="normalize_unit", bl_dn=256, white_level=4095)["v"]
print("unit scale: a_n = %.10e, b_n = %.10e" % (u["a_prime_norm"], u["b_prime_norm2"]))
z = ne(0.5, 4.0, k=4, scale_is_estimated=True)
print(z["v"]["b_prime_dn2"], z["notes"])
```

Output (Theory):

```text
a' = 2, b' = 64, Var(1000) = 2064, SNR = 22.0113, clip at 15356 DN
long frame: Var(1000) = 504, SNR = 44.5435
own b(t_short) = 5.5 -> b' = 88.0 (long-exposure b = 10 would give 160)
requantized, independence not declared: None [['warn', 'W_REQUANT_UNVERIFIED']]
requantized, independence declared: 2064.0833
unit scale: a_n = 1.3024225059e-04, b_n = 2.7140870140e-07
None [['err', 'invalid'], ['err', 'E_RANDOM_SCALE_UNSUPPORTED', 'scale_is_estimated']]
```

At equal normalized brightness the scaled short exposure has 4 times the variance of the long one in the shot-noise term and 16 times in the floor. The SNR ratio is $\sqrt r$ where shot noise dominates and $r$ where the floor dominates.

![Figure 4-12. Exposure normalization](../../../assets/04_Sensor_Noise/fig4-12_exposure_normalization.svg)

*Figure 4-12. Exposure normalization. Theory. (a) Variance and (b) SNR against normalized signal for a long exposure (a = 0.5 DN, b = 4 DN²) and a short exposure scaled by k = 4 (a′ = 2 DN, b′ = 64 DN²). Generated by `examples/python/sensor_noise_figures.py`.*

The calculator offers a subset of these operations in the browser: digital scaling, rescaling with the short exposure's own $b$, average and sum of $N$ independent frames, black-level error and unit normalization. A linear combination with a given covariance and the refusal of a random scale are part of the Python and JavaScript tools (`normalize_exposure`), not of this page control. It is theory only. It returns N/A for requantization without declared independence and reports the clipping level after the operation (in DN, or 1 for unit normalization); the chart draws each curve only up to its own clipping level. It does not check whether real frames were independent or unclipped.

<div class="timing-calc noise-calc" data-noise-calculator="normalize_exposure" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 2. The synthesis algorithm

For one Bayer channel in the DN domain (Theory; the generative model is (4.24) of 04.6):

```text
input : clean x >= 0 [DN, black level removed], K [DN/e-], sigma_r [DN],
        BL [DN_raw], W [DN_raw], optional sigma_row [DN], seed
1. lam   = x / K                         # expected electrons
2. n     ~ Poisson(lam)                  # exact sampler, independent per pixel
3. y     = K * n + Normal(0, sigma_r^2)  # + row offset Normal(0, sigma_row^2) shared by one row
4. y_raw = clip(round(y + BL), 0, W)
5. output y_raw and metadata {seed, generator, parameters, label: "Simulated"}
```

The S1 moments used for validation are

$$
E[y]=x,\qquad \operatorname{Var}(y)=Kx+\sigma_r^2\ (+\sigma_\text{row}^2),\qquad
\mu_3(y)=K^3\lambda=K^2x
\tag{4.56}
$$

The third central moment comes from the Poisson part and separates the Poisson-Gaussian model from the heteroscedastic Gaussian approximation

$$
y=x+\sqrt{\max(ax+b,0)}\,\xi,\quad \xi\sim\mathcal N(0,1)
\tag{4.55}
$$

which matches mean and variance but has zero skewness [R7, §3.1, Eq. (1)]. At small $\lambda$ (say below 10) the two differ visibly. The tool offers both (`noise_model="poisson_gaussian"` or `"hetero_gaussian"`) and records which was used.

![Figure 4-13. RAW noise synthesis](../../../assets/04_Sensor_Noise/fig4-13_raw_synthesis.svg)

*Figure 4-13. RAW noise synthesis. Concept. Clean linear signal → Poisson and Gaussian pixel noise → row noise inside b → S1 float output or S3 RAW output (black level, half-up rounding, clip, cast) → statistical validation. Generated by `examples/python/sensor_noise_figures.py`.*

![Figure 4-6. Poisson-Gaussian variance](../../../assets/04_Sensor_Noise/fig4-6_poisson_gaussian.svg)

*Figure 4-6. Poisson-Gaussian variance. Simulated + Theory. Sample variances of synthetic `linear_float` data (2000 pixels at each of 31 levels from 0 to 600 DN) against the model line Var(y|x) = ax + b with a = 0.5 DN, b = 4 DN², and the 95 % range of the sample variance. Generated by `examples/python/sensor_noise_figures.py`.*

## 3. Two output modes and the noise budget

| Item | `linear_float` | `raw_quantized` |
|---|---|---|
| Output state | S1: noisy float, no black level, not quantized, not clipped | S3: native ADC codes with black level |
| dtype | float64 | uint16 for $W\le65535$, uint32 up to $2^{32}-1$ |
| Noise parameters | $K$ and the **measured digital** $b$ (`b_measured_dn2`) | $K$ and the **pre-quantization** $b$ (`b_pre_quantization_dn2`), required |
| Quantization | none | half-up $\lfloor v+\tfrac12\rfloor$ on float64, then clip to $[0,W]$, then cast |
| Validation | S1 moments (4.56) | exact discrete distribution of the codes; never S1 moments |

Three variances must be kept apart:

| Quantity | Field | Meaning |
|---|---|---|
| Measured digital variance | `b_measured_dn2` | zero-signal temporal variance measured from quantized RAW; includes quantization, row noise and every other digital effect (04.11, `b_affine_dn2`) |
| Pre-quantization variance | `b_pre_quantization_dn2` | variance of the continuous noise before the ADC rounds; must come from the user (independent continuous calibration, circuit simulation or a design assumption) |
| Output variance | – | variance of the output codes after quantization and clipping; follows from the two above and the black-level phase |

**No default $b-1/12$.** Writing $e=Q(Z)-Z$,

$$
\begin{aligned}\operatorname{Var}(Q(Z))&=\operatorname{Var}(Z)+\operatorname{Var}(e)\\&\quad+2\operatorname{Cov}(Z,e)\end{aligned}
$$

Only when $e$ is close to uniform and uncorrelated with $Z$ does quantization add 1/12. For a Gaussian noise with $\sigma\ge1$ DN, a fixed signal centre, the unit code grid and no clipping, the error of "+1/12" is below $1.1\times10^{-8}$ DN² (Theory). At low noise it fails, and the output variance depends on where the black level sits on the code grid:

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

for bl in (256, 256.5):                        # integer and half-integer black-level phase
    raw = synthesize(np.zeros((1000, 1000)), output_mode="raw_quantized", K=0.5,
                     b_pre_quantization_dn2=1 / 60, bl_dn=bl, white_level=4095, seed=3)["v"]["raw"]
    print("BL %.1f: output variance %.6f DN^2" % (bl, raw.astype(np.float64).var(ddof=1)))
```

Output (Simulated): `BL 256.0: output variance 0.000107 DN^2` and `BL 256.5: output variance 0.250000 DN^2`. A pre-quantization variance of $1/60$ is what "measured 0.1 minus 1/12" would give, yet neither phase returns 0.1 (exact values 0.0001075 and 0.25000). Hence `raw_quantized` with only `b_measured_dn2` returns `E_NOISE_BUDGET_UNIDENTIFIABLE`; the tool neither subtracts a default nor tries to infer the pre-quantization value.

**Row noise is inside $b$.** `sigma_row_dn` is one Gaussian offset per sensor row, shared by both colours of that row, and it is a **part** of the given $b$: the independent pixel part has variance $b-\sigma_\text{row}^2$. $\sigma_\text{row}^2>b$ is refused (`E_ROW_EXCEEDS_B`). Adding row noise on top of a measured $b$ would count it twice, because a measured $b$ already contains it.

**Bounds.** The exact Poisson mode refuses $K\le0$ (`E_K_NONPOSITIVE`), $b<0$ (`E_B_NEGATIVE`) and $\lambda>10^9$ (`E_LAMBDA_RANGE`, project rule). Negative clean values are refused by default (`E_NEGATIVE_CLEAN`, with the pixel index); `negative_policy="clamp"` sets them to 0, counts them, and the validation target becomes the clamped value. `adc_lsb_dn` must be 1: data stored with a shift must be converted back to native codes first.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize, quantize_raw

clean = np.full((1000, 1000), 1000.0)          # S0: 1000 DN above black level
s1 = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7)
y = s1["v"]["y"]
print("S1: mean %.3f, var %.2f (theory 1000 / 504), dtype %s"
      % (y.mean(), y.var(ddof=1), y.dtype), s1["v"]["meta"]["noise_budget"])
s3 = synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=4.0,
                bl_dn=256, white_level=4095, seed=7)
r = s3["v"]["raw"].astype(np.float64)
print("S3: mean %.3f, var %.2f (discrete theory 1256.000 / 504.0833), dtype %s"
      % (r.mean(), r.var(ddof=1), s3["v"]["raw"].dtype), s3["v"]["meta"]["noise_budget"])
bad = synthesize(clean, output_mode="raw_quantized", K=0.5, b_measured_dn2=4.0,
                 bl_dn=256, white_level=4095, seed=7)
print(bad["notes"])
print(quantize_raw([0.0, 0.5, -0.5, 4000.0], 256.5, 4095))   # half-up, clip, cast
ref = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7,
                 reference_frame_count=8)
print(ref["notes"], ref["v"]["meta"]["reference_residual_variance_fraction"])
row = synthesize(np.zeros((4096, 1000)), output_mode="linear_float", K=0.5, b_measured_dn2=4.5,
                 sigma_row_dn=0.5 ** 0.5, seed=7)["v"]["y"]
print("row noise inside b: pixel var %.3f (b = 4.5), var of row means %.3f (theory 0.504)"
      % (row.var(ddof=1), row.mean(axis=1).var(ddof=1)))
print(synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=0.5,
                 sigma_row_dn=1.0, bl_dn=256, white_level=4095, seed=7)["notes"])
```

Output (Simulated):

```text
S1: mean 1000.005, var 503.33 (theory 1000 / 504), dtype float64 measured_digital
S3: mean 1256.005, var 503.40 (discrete theory 1256.000 / 504.0833), dtype uint16 pre_quantization
[['err', 'invalid'], ['err', 'E_NOISE_BUDGET_UNIDENTIFIABLE', 'b_pre_quantization_dn2']]
[ 257  257  256 4095]
[['info', 'I_SIMULATED'], ['warn', 'W_NOISY_REFERENCE']] 0.125
row noise inside b: pixel var 4.496 (b = 4.5), var of row means 0.500 (theory 0.504)
[['err', 'invalid'], ['err', 'E_ROW_EXCEEDS_B', 'sigma_row_dn']]
```

Both runs use the same seed and therefore the same random draws; S3 differs from S1 by the black level and the rounding. The sample variance of $10^6$ pixels has a standard error of about 0.71 DN² here, so 503.33 is consistent with 504. Half-up rounding sends $256.5$ to 257 (half-even would give 256), $-0.5+256.5=256$ stays 256, and $4256.5$ is clipped to $W=4095$ before the cast.

## 4. A noisy clean reference

If the clean image is itself an average of $N$ frames, its conditional variance is $(ax+b)/N$, and synthesizing $(a,b)$ noise on top gives a total of $(ax+b)(1+1/N)$. Subtracting $b/N$ from $b$ is not a fix: the needed correction $(ax+b)(1-1/N)$ depends on the unknown $x$, small $b$ and $N$ give a negative budget, and the result is no longer Poisson. The tool therefore changes nothing. With `reference_frame_count=N` it raises `W_NOISY_REFERENCE` and records the residual fraction $1/N$ once in the metadata (0.125 for $N=8$ above). The parameters $a$ and $b$ stay as given, so the residual is neither corrected nor counted a second time.

## 5. Statistical validation

The synthesizer is random, so its tests are statistical. The validation is fixed in advance and does not adapt to the implementation under test:

- **Generator and seeds.** NumPy `Generator(PCG64)`; one root seed is split with `SeedSequence.spawn` into 20 child streams, one per assertion, registered before the tests were run. The NumPy version is recorded. The random tests are Python only; there is no cross-language random comparison.
- **Assertions.** 20 assertions with fixed inputs, output state (S1 or S3), statistic (mean, variance, third central moment, probability of one code, row-mean statistics), expected value from theory or from the exact discrete distribution, independent sampling unit (pixel, or row when row noise is present) and sample size ($10^6$ pixels, $4\times10^6$ for the third moment, 4096 rows of 1000 pixels for row statistics).
- **Thresholds.** Event probabilities use an exact equal-tailed binomial test; the zero-signal variance and the row statistics use exact χ² or normal pivots; the other moments use the theoretical SE with the central limit theorem. Each assertion has a two-sided nominal $\alpha=5\times10^{-5}$, so the family has a nominal risk of 0.001 (Bonferroni). Only the exact branches carry a finite-sample guarantee under the stated model; the CLT branches are nominal, and they are reported separately.
- **Fault injection.** Deliberate faults (quantization counted twice, clipping bypassed) must fail the same, unchanged statistical thresholds; half-even rounding is caught by a deterministic vector (256.5 must give 257).
- **On failure.** The statistic, expected value, SE, sample size and seed are reported. The seed is not changed, the run is not repeated and no threshold is retuned. Histograms and the closed loop below are diagnostics, not pass/fail tests.

## 6. Training-data caveats

1. Add noise in the **linear RAW domain**, before any nonlinear ISP step. Add it before spatial or channel gains such as lens-shading correction and white balance, or transform the parameters with §1.
2. Use **each sensor mode's own** $(a,b)$; HCG and LCG, or different gains, do not share parameters.
3. **The clean target has residual noise** if it is an average (§4).
4. **Low-light simulation.** Dividing a bright image by $r$, synthesizing, and multiplying by $r$ is the same as $a'=ra$, $b'=r^2b$. Wei et al. use ratios of 100–300 [R5, arXiv v2 §3.2].
5. **Parameter distributions do not transfer.** The sampling distribution of Brooks et al. comes from one dataset [R7, §3.1, Eq. (3)]; the joint distribution of Wei et al. comes from their cameras [R5, arXiv v2 §3.2, Eq. (7)]. Recalibrate for another sensor.
6. **Components outside the model.** Wei et al. also model a Tukey-lambda read-noise distribution, row noise and uniform quantization noise [R5, arXiv v2 §3.1, Eq. (4)–(6)]. This version implements Gaussian read noise and optional row noise only.
7. **Clipped data.** Statistics near 0 and $W$ follow the clipped distribution [R4, §IV, Eq. (29)(30)], not the S1 moments.

## 7. A complete synthetic loop

The script [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py) runs the whole chain of this chapter on simulated data. It generates RAW frames with known parameters, computes dark statistics from dark stacks (04.9) and flat statistics from flat stacks (04.10), lets protocol C build a `ptc-points/1.0` document and hands it unchanged to protocol F for the PTC fit (04.11), assembles the noise model from the fitted values, synthesizes new RAW data with that model, and finally compares the statistics of the synthetic output with the theoretical moments of the model. It prints a report of every step.

The loop shows that the tools are consistent with each other and recover the parameters they were given, within the sampling noise of the chosen sizes. It is a **simulation diagnostic**: it says nothing about how accurately a real sensor would be calibrated, because real data bring nonlinearity, correlated noise, drift and defects that the simulation does not contain.

## 8. Conditions and limits

- One Bayer channel at a time, linear RAW, native ADC step 1, independent pixels apart from the optional row offset.
- No Tukey-lambda tails, RTS, column noise, frame-to-frame correlation or PRNU in the synthesizer of this version.
- All outputs are labelled Simulated. Nothing on this page is a measurement or a statement about a particular sensor.

## References

- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Trans. Image Process.*, 17(10):1737–1754, Oct. 2008. DOI 10.1109/TIP.2008.2001399. Read in the author's final version; only §II and §IV equation numbers are cited.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764 (IEEE Xplore pagination; the CVF open-access PDF is paginated differently). DOI 10.1109/CVPR42600.2020.00283; arXiv:2003.12751v2. Read in arXiv v2 §1–3.2; the conference version was not read.
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037 (IEEE Xplore pagination; the CVF open-access PDF is paginated differently). DOI 10.1109/CVPR.2019.01129; arXiv:1811.11127. Read in arXiv §3.1.

---

[← Previous: 04.12 SNR and Dynamic Range](12_SNR_and_Dynamic_Range.md) | [Contents](README.md) | [Next: 04.14 Engineering Guide →](14_Engineering_Guide.md)
