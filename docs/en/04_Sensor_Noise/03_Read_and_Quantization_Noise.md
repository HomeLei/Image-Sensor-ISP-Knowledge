**English** | [简体中文](../../zh-CN/04_Sensor_Noise/03_Read_and_Quantization_Noise.md) | [한국어](../../ko-KR/04_Sensor_Noise/03_Read_and_Quantization_Noise.md)

# 04.3 Read and Quantization Noise

Without any light a sensor still produces noisy codes: the readout chain adds noise, and the ADC rounds a continuous value to an integer. This page shows how readout noise sources combine when referred to the input, derives the quantization variance $\Delta^2/12$ together with the conditions it needs, gives the EMVA 1288 definition of the temporal dark noise and its low-signal limit, and separates two quantities that are often confused: the temporal dark noise at a fixed exposure and the read noise extrapolated to zero exposure.

> **Learning goals**
>
> - Refer readout noise sources to the input and explain why analog gain or HCG lowers the input-referred noise.
> - State when $\Delta^2/12$ is valid, and use the native ADC step $\Delta$ in the data's own units.
> - Compute $\sigma_d$ from a measured dark variance, and apply the EMVA low-dark-noise upper bound.
> - Distinguish temporal dark noise at a fixed exposure, read noise ($t\to0$) and the PTC intercept.

## 1. Read noise

"Read noise" collects the temporal noise added between the charge on the floating diffusion and the digital code: the residue of reset noise after correlated double sampling, thermal and 1/f noise of the source follower, noise of the column amplifier and the ADC, and random telegraph signal (RTS) noise. The circuits are described in [02 Image Sensor](../02_Image_Sensor/README.md). Referred to the input (electrons), independent sources add as

$$
\sigma_{d}^2=\sum_j\frac{\sigma_{v,j}^2}{A_j^2}
\tag{4.10}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $\sigma_{v,j}$ | standard deviation of source $j$ at its injection point | V or DN |
| $A_j$ | total gain from the floating-diffusion charge to that point | V/e⁻ or DN/e⁻ |
| $\sigma_d$ | input-referred temporal dark noise | e⁻ |

A source that enters late is divided by all the gain in front of it. This is why a higher analog gain or a high-conversion-gain mode lowers the input-referred noise, as described in [03.5](../03_Sensor_Timing/05_Gain_and_Control_Latency.md), and why the dark variance $b$ in DN does not grow with the square of the analog gain (04.8).

**Example (theory, design model with example parameters).** Noise before the analog gain 1.5 e⁻, noise after it 1.0 DN, $K=0.5$ DN/e⁻ at unity analog gain. Without quantization, $\sigma_d^2=1.5^2+1.0^2/0.5^2=6.25$ e⁻², so $\sigma_d=2.5$ e⁻. With analog gain 4 ($K=2$ DN/e⁻): $1.5^2+1.0^2/2^2=2.5$ e⁻², $\sigma_d=1.58$ e⁻. In DN the dark variance $K^2\sigma_\text{pre}^2+\sigma_\text{post}^2$ rises from 1.5625 to 10 DN², a factor 6.4 rather than 16. This two-stage split is a design model of this project, not an EMVA definition.

**Model assumption.** EMVA 1288 treats the readout-related noise as a signal-independent normal distribution ([R1] §2.4). Real read noise can have long tails: [R5] fits it with a Tukey-lambda distribution (arXiv v2 §3.1, Eq. (4); only the arXiv version was read). RTS, 1/f correlation between frames and non-Gaussian tails are not part of (4.10).

## 2. Quantization noise and its conditions

If the rounding error is uniform on $[-\Delta/2,\Delta/2)$:

$$
\sigma_q^2=\frac{1}{\Delta}\int_{-\Delta/2}^{\Delta/2}e^2\,de=\frac{\Delta^2}{12},\qquad
\Delta=1\text{ DN (native ADC codes)}\ \Rightarrow\ \sigma_q^2=\tfrac1{12}\ \text{DN}^2
\tag{4.11}
$$

The formula needs all of the following:

1. **Smooth input.** The error is close to uniform and uncorrelated with the signal only if the continuous input is spread over several codes, that is, its noise standard deviation is of the order of $\Delta$ or larger (section 3).
2. **EMVA bound.** With the correction $\sigma_y^2-1/12$, the standard deviation estimate is wrong by less than 0.04 DN when $\sigma_y\ge0.4$ DN (Monte Carlo, [R1] App. C.4). Hence the requirement $\sigma^2_{y.\text{dark}}\ge0.24$ DN²; below it only an upper bound is reported (section 4).
3. **Ideal ADC.** Equal code widths. Differential non-linearity of a real ADC is not modelled.
4. **The step in the data's units.**
   - Left shift by $s$ bits: $\Delta=2^s$ stored DN (04.1).
   - Digital gain $G_\text{d}$ without re-rounding: codes are $G_\text{d}$ apart, the quantization variance is $G_\text{d}^2/12$.
   - Digital gain followed by rounding: add another $1/12$ output DN² **only** if the second rounding error is verified to be independent of the first and uniform. Counter-examples: an integer $G_\text{d}$ keeps the output on the integer grid, so the second error is always 0. With $G_\text{d}=3/2$ and integer input the error takes only the values 0 and 1/2, mean 1/4 and variance 1/16, not 0 and 1/12. The default for a re-quantization term is "unknown, to be determined from the data", not 1/12.

## 3. Quantization at very low noise

When the continuous noise is smaller than about one code, the variance of the rounded value depends on where the signal centre lies relative to the code grid (the code phase, for example an integer or a half-integer black level). The exact variance of $\lfloor Z+\tfrac12\rfloor$ for Gaussian $Z$ can be computed from the normal distribution function:

```python
from math import erf, sqrt, floor

def quantized_variance(sigma, phase):
    """Exact variance of floor(Z + 1/2) for Z ~ N(phase, sigma^2)."""
    cdf = lambda z: 0.5 * (1.0 + erf((z - phase) / (sigma * sqrt(2.0))))
    ks = range(floor(phase - 12 * sigma) - 1, floor(phase + 12 * sigma) + 2)
    p = {k: cdf(k + 0.5) - cdf(k - 0.5) for k in ks}
    m = sum(k * w for k, w in p.items())
    return sum((k - m) ** 2 * w for k, w in p.items())

for sigma in (0.3, 0.5, 0.7, 1.0):
    phases = [i / 20 for i in range(11)]                  # 0, 0.05, ..., 0.5 code
    errors = [quantized_variance(sigma, c) - sigma**2 - 1 / 12 for c in phases]
    worst = max(errors, key=abs)
    print(f"sigma {sigma:.1f}: phase 0 -> {quantized_variance(sigma, 0.0):.6f}, "
          f"phase 0.5 -> {quantized_variance(sigma, 0.5):.6f}, "
          f"sigma^2 + 1/12 = {sigma**2 + 1/12:.6f}, worst error {worst:+.1e}")
```

```text
sigma 0.3: phase 0 -> 0.095582, phase 0.5 -> 0.251716, sigma^2 + 1/12 = 0.173333, worst error +7.8e-02
sigma 0.5: phase 0 -> 0.325413, phase 0.5 -> 0.341254, sigma^2 + 1/12 = 0.333333, worst error +7.9e-03
sigma 0.7: phase 0 -> 0.573203, phase 0.5 -> 0.573463, sigma^2 + 1/12 = 0.573333, worst error +1.3e-04
sigma 1.0: phase 0 -> 1.083333, phase 0.5 -> 1.083333, sigma^2 + 1/12 = 1.083333, worst error +1.1e-08
```

(Theory, exact computation.) At $\sigma=0.3$ code the rounded variance is 0.096 or 0.252 depending on the phase, while $\sigma^2+1/12=0.173$. From $\sigma\approx1$ code on, the rule "add 1/12" is accurate to about $10^{-8}$ DN². With an even smaller continuous variance of 1/60 DN² the output variance is 0.000108 DN² at integer phase and 0.25 DN² at half-integer phase; a legal digital variance can therefore be far below 1/12.

![Figure 4-11. Quantization and clipping](../../../assets/04_Sensor_Noise/fig4-11_quantization_clipping.svg)

*Figure 4-11. Theory. (a) Exact variance of the rounded code versus the code phase of the mean for Gaussian noise with $\sigma$ = 0.1, 0.3, 0.5 and 1 DN (dotted: $\sigma^2+\Delta^2/12$). (b) Clipping at 0 after black-level subtraction for $\sigma$ = 2 DN and mean 0: half of the mass piles up at 0, the mean becomes 0.80 DN and the variance 1.36 DN² instead of 4 DN² (4.31). Generated by `examples/python/sensor_noise_figures.py`.*

**Consequence for synthesis.** A dark variance $b$ measured on digital codes already contains quantization (and row noise). RAW synthesis that rounds to codes needs the **pre-quantization** continuous variance (`b_pre_quantization_dn2`). It cannot be obtained by a default subtraction $b-1/12$: at low noise the result is wrong or even negative. The synthesis tool therefore requires it explicitly (04.13). Row noise is part of $b$, not added on top of it.

## 4. EMVA temporal dark noise and its lower limit

Without light, EMVA 1288 writes the temporal variance of the codes and the input-referred dark noise as

$$
\sigma^2_{y.\text{dark}}=K^2\sigma_d^2+\sigma_q^2,\qquad
\sigma_d=\frac{\sqrt{\sigma^2_{y.\text{dark}}-\sigma_q^2}}{K}
\tag{4.12, 4.13}
$$

$$
\sigma^2_{y.\text{dark}}<0.24\ \text{DN}^2\ \Rightarrow\ \sigma_d<\frac{0.40}{K}
\tag{4.14}
$$

(4.12) is [R1] Eq. (14) without light, (4.13) is [R1] Eq. (53) and (4.14) is [R1] Eq. (54) (§6.6). In the low case EMVA 1288 sets $\sigma_{y.\text{dark}}$ to 0.49 DN for the later SNR calculation (04.12). It also requires the smallest possible gain and states that the dark noise cannot be measured reliably if $\sigma_{y.\text{dark}}<0.5$ DN at that gain ([R1] §6.5).

- **Units.** 0.24 DN², 0.49 DN and $0.40/K$ are in **native ADC codes**. For data that are a pure scaling $y_s=\Delta y$ of native codes (for example a left shift), the test is $\sigma^2_{y.\text{dark}}<0.24\Delta^2$ and the bound is $0.40\Delta/K_s$ with $K_s=\Delta K$. In electrons nothing changes. For offsets or non-integer re-quantization, go back to native codes.
- **Source of $\sigma^2_{y.\text{dark}}$.** It must be the temporal variance of **measured dark frame pairs** at the same settings and exposure (04.7, 04.9).
- **Output classes.** `measured` ($\sigma^2_{y.\text{dark}}\ge0.24\Delta^2$; the threshold itself counts as measured), `upper_bound` (below it, (4.14)), and N/A (`not_available`) when the variance is below the quantization variance actually used.

```python
from sensor_noise.temporal_statistics import dark_from_variance, stack_correct

cases = [(4.0, 0.5, 1, None),          # measured dark variance, native codes
         (4.0 * 256, 8.0, 16, None),   # the same data shifted left by 4 bits
         (0.2, 0.5, 1, None),          # below 0.24 LSB^2: upper bound only
         (0.2 * 256, 8.0, 16, None),   # the same, shifted
         (0.05, 0.5, 1, 0.1)]          # explicit quantization variance larger than the dark variance
for v, K, step, q in cases:
    r = dark_from_variance(v, K, adc_lsb_dn=step, quant_var_dn2=q)["v"]
    sd = "null" if r["sigma_d_e"] is None else f"{r['sigma_d_e']:.4f}"
    print(f"var {v:7.2f} DN^2  K {K:4.1f}  step {step:2d}  ->  sigma_d {sd:>7s} e-  {r['status']}")
print("stack correction:", stack_correct(109.04, 504.0, 100)["v"]["corrected"], "DN^2")
```

```text
var    4.00 DN^2  K  0.5  step  1  ->  sigma_d  3.9581 e-  measured
var 1024.00 DN^2  K  8.0  step 16  ->  sigma_d  3.9581 e-  measured
var    0.20 DN^2  K  0.5  step  1  ->  sigma_d  0.8000 e-  upper_bound
var   51.20 DN^2  K  8.0  step 16  ->  sigma_d  0.8000 e-  upper_bound
var    0.05 DN^2  K  0.5  step  1  ->  sigma_d    null e-  not_available
stack correction: 104.0 DN^2
```

(Theory.) $\sqrt{4-1/12}/0.5=3.9581$ e⁻ in native codes and after a 4-bit shift; the low case gives the bound $0.40/0.5=0.8$ e⁻ in both representations. The last line is the stack correction of section 6.

## 5. Temporal dark noise at a fixed exposure versus read noise

A dark frame taken with exposure $t$ contains the dark-current shot noise $K^2\mu_It$ (04.4). The noise computed from it with (4.13) is therefore the **temporal dark noise at that exposure**, not the read noise. Read noise is a $t\to0$ quantity:

| Quantity | How it is obtained | Contains dark-current shot noise | Tool field |
|---|---|---|---|
| Temporal dark noise at $t$ | (4.13) on the dark variance of matched dark pairs at exposure $t$ (PTC flow A, fixed exposure) | yes | `temporal_dark_noise_e_at_t` |
| Read noise ($t\to0$) | dark variances at several exposures, extrapolated to $t=0$, then (4.13) (flow B, varying exposure) | no | `read_noise_e`, `read_noise_e_t0` |
| Total input-referred floor | $\sqrt{\sigma^2_{y.\text{dark}}}/K$, quantization included | yes | `input_referred_total_floor_e` |
| PTC intercept after dark subtraction | regression of $v_L-v_D$ on $x$ | – | `resid_intercept_dn2` (diagnostic only) |

In a fixed-exposure (flow A) fit `read_noise_e` is null: one exposure time cannot separate read noise from dark current. **Example (theory):** $K=0.5$ DN/e⁻, dark variance $4+15t$ DN². At $t=0.1$ s the temporal dark noise is $\sqrt{5.5-1/12}/0.5=4.6547$ e⁻ and the total floor $\sqrt{5.5}/0.5=4.6904$ e⁻; the read noise extrapolated to $t=0$ is 3.9581 e⁻ (computed with the tool in 04.4).

**The PTC intercept is not read noise.** After the matched dark variance is subtracted, the expected intercept of the PTC regression is 0 (04.7). Putting that intercept into (4.13) would give the square root of $-1/12$. The intercept is a diagnostic of black-level or dark-frame mismatch and non-linearity; the dark noise always comes from the measured dark variance minus the quantization variance.

## 6. Calculator

The calculator below implements (4.13) and (4.14) for a measured dark temporal variance $\sigma^2_{y.\text{dark}}$ [DN²], a system gain $K$ [DN/e⁻], the native ADC step and an optional quantization variance. It reports `measured`, `upper_bound` (with the bound $0.40\Delta/K$) or N/A when the variance is below the quantization variance. It also applies the stack correction $s^2-h\,\sigma^2/L$ for a spatial variance measured on the average of $L$ frames, with the white-noise factor $h$ of the filter domain (04.5). Both are theory: the calculator does not check that the input came from matched dark pairs, that the noise is white, or that the frames are independent; when those conditions are not confirmed the corrected value must be treated as N/A. A negative corrected value is flagged, not clipped.

<div class="timing-calc noise-calc" data-noise-calculator="dark_noise" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 7. Common mistakes

| Mistake | Correct approach |
|---|---|
| Reporting the dark noise at 30 ms exposure as "read noise" | Call it temporal dark noise at $t$; extrapolate to $t\to0$ for read noise (04.4) |
| Using the PTC intercept as the dark variance | Use measured dark pairs; the intercept is a diagnostic |
| Subtracting $1/12$ DN² from shifted 16-bit data | Subtract $\Delta^2/12$ with the native step, or work in native codes |
| Adding $1/12$ after every digital gain | Only if the second rounding error is verified uniform and independent |
| Reporting $\sigma_d$ from $\sigma^2_{y.\text{dark}}<0.24$ DN² | Report only the upper bound $0.40/K$ |
| Deriving the RAW synthesis budget as $b-1/12$ | Give the pre-quantization variance explicitly (04.13) |

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. Cited: §2.4 Eq. (14); §6.5; §6.6 Eq. (53), (54); App. C.4.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764 (IEEE Xplore pagination; the CVF open-access PDF is paginated differently). DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. Only arXiv v2 §1–§3.2 was read; cited: §3.1, Eq. (4).

---

[← Previous: 04.2 Photon Shot Noise](02_Photon_Shot_Noise.md) | [Contents](README.md) | [Next: 04.4 Dark Signal and Dark Current →](04_Dark_Signal_and_Dark_Current.md)
