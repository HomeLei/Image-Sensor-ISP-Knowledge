**English** | [简体中文](../../zh-CN/04_Sensor_Noise/14_Engineering_Guide.md) | [한국어](../../ko-KR/04_Sensor_Noise/14_Engineering_Guide.md)

# 04.14 Engineering Guide

This page collects the practical side of the chapter in one place: a checklist for capturing and analysing noise data, the mistakes that recur most often, a troubleshooting table that goes from symptom to check, a summary of the tools' quality warnings, advice for large arrays, the environment needed to reproduce the examples and tests, and the limits of this first version of the tools.

> **Learning goals**
>
> - Plan a dark, flat and PTC capture that the tools can analyse without hidden mismatches.
> - Recognize the common errors by their symptoms and locate the cause.
> - Read the quality warnings as engineering hints with known limits.
> - Reproduce the examples and tests in a pinned environment, and know what the first version does not do.

## 1. Measurement checklist

Rules marked EMVA come from EMVA 1288 Release 4.0 Linear [R1]; the others are project rules or practical advice. Meeting single items does not make a measurement EMVA-compliant.

**Before capture**

- [ ] All ISP processing off: no demosaicing, denoising, sharpening, lens-shading or defect correction; the data are linear RAW [R1, §1.2, p.6]. Record the black-level clamp mode; row/column optical-black correction or frame-adaptive clamping can change noise statistics.
- [ ] RAW format known: container bits, ADC bits, alignment, endianness, unpacked, `adc_lsb_dn` (the tools need 1), white level $W$ (not necessarily $2^n-1$), declared black level, CFA at the sensor origin, flips, rotation and crop (04.9).
- [ ] Settings locked and read back per frame: exposure, analog and digital gain, conversion-gain mode. AE and AWB off.
- [ ] Thermal equilibrium before the first frame [R1, §6.5, p.21]; housing temperature stable within 0.5 °C over 10 min (project rule), logged per frame.
- [ ] Offset so that fewer than about 0.5 % of pixels read 0 [R1, §6.5, p.21].
- [ ] Light source: integrating sphere or diffuse disk; irradiance uniformity checked with a calibrated photodetector in the sensor plane, $\Delta E\le3\,\%$ recommended [R1, §6.1, Eq. (47), p.18–19]; monitor photodiode logged per frame.

**Capture**

- [ ] Dark: a matched dark pair at **every** exposure used; $L_D\ge16$ frames for a master template; at least 6 equally spaced exposure times for dark current, captured in interleaved order [R1, §7.1].
- [ ] Flat: $L_B\ge100$ frames at about 50 % saturation, same exposure as its dark stack; no pixel at $W$ (04.10).
- [ ] PTC: two frames per step from dark to beyond saturation, at least 50 steps for EMVA (9 for production), each light pair with its matched dark pair [R1, §6.5]; three representative steps with $L\ge32$ frames for the frame-correlation screen.
- [ ] Bayer: each of R, Gr, Gb, B analysed separately [R1, §6.6, p.24]; ROI of at least 256×256 per channel and an even origin (project rules).
- [ ] Defect mask from an **independent** training stack, fixed for all exposures and steps.

**Analysis and reporting**

- [ ] Every number carries its domain (DN_raw, DN, e⁻, normalized) and its label (Theory, Simulated, or analysis of your data).
- [ ] Temporal dark noise at a fixed exposure and read noise at $t\to0$ reported separately (04.3, 04.11).
- [ ] Measured digital $b$ and pre-quantization $b$ kept apart (04.13).
- [ ] Results with and without the defect mask; excluded points listed with reasons, and the unexcluded fit kept.
- [ ] Standard errors only where the stated conditions were confirmed; otherwise N/A.

## 2. Common mistakes

| Mistake | Why it is wrong | Page |
|---|---|---|
| Reading read noise from the PTC intercept | After dark subtraction the intercept is expected to be 0; it is a diagnostic | 04.11 |
| Calling the fixed-exposure dark noise "read noise" | It includes dark-current shot noise | 04.3, 04.11 |
| Using the shortest-exposure dark for all exposures | Dark mean and variance grow with $t$ | 04.4, 04.11 |
| Subtracting DSNU again after a pixel-wise dark template | DSNU already cancelled; PRNU too low | 04.10 |
| Applying $\sigma^2/L$ instead of $c_R(H)\sigma^2/L$ after high-pass filtering | Wrong temporal residual | 04.10 |
| Clipping dark-subtracted data at 0 | Mean biased high, variance about 34 % of the true value for zero-mean Gaussian noise | 04.6 |
| Assuming quantization adds $\Delta^2/12$ at very low noise | The added variance depends on the code phase | 04.3, 04.13 |
| Using $b-1/12$ as the pre-quantization budget | Not identifiable from digital data | 04.13 |
| Adding row noise on top of a measured $b$ | Row noise is already inside $b$ | 04.13 |
| Scaling $a$, $b$ with a gain estimated from the same frame | Random scale; (4.29) does not hold | 04.13 |
| Mixing $K$ [DN/e⁻], $1/K$ [e⁻/DN] and conversion gain [µV/e⁻] | Different quantities, different units | 04.8 |
| Using FWC instead of the saturation capacity for DR | Gives a higher DR than the EMVA definition | 04.12 |
| Fitting all four Bayer channels together | Mixes gains, black levels and patterns | 04.11 |

## 3. Troubleshooting

| Symptom | Likely causes | Check |
|---|---|---|
| PTC slope differs between runs | Light-source drift, settings not latched, frame correlation | Monitor photodiode and `W_DRIFT`; read back settings; `frame_correlation` on a representative step |
| PTC bends at high signal | Nonlinearity, approaching saturation, PRNU in a single-frame variance | `W_NONLINEAR`; use pair differences; check the 70 % range |
| Large negative intercept | Black-level or dark mismatch, nonlinearity, wrong fit range | Compare dark means at each exposure; look at residuals; `W_NEGATIVE_INTERCEPT` gives no physical bound |
| Dark variance below 0.24 DN² | Gain too low for the ADC step | Only an upper bound $0.40/K$ (`W_LOW_DARK_NOISE`); raise the gain if allowed |
| Variance too low compared with the shot-noise expectation | Repeated frames, temporal denoising, ISP active | Difference of identical frames is 0; check ISP and frame counters |
| Many codes at 0 or at the black level | Offset too small, upstream clipping, or legal quantization near a small black level | `W_UNDERFLOW`, `W_ZERO_PILEUP`; look at the optical-black histogram |
| All codes share a factor such as 16 | MSB-aligned data, or coincidence | `I_ADC_CODE_FACTOR` is a hint only; confirm `adc_lsb_dn` from the format |
| Row stripes in difference images | Row noise, flicker with a rolling shutter | Row means of the difference image and their spectrum; set `row_noise` flag |
| Corrected PRNU is N/A | White-noise flags missing or false, negative corrected variance | `E_CORRELATED_NOISE_UNSUPPORTED`, `W_NEGATIVE_COMPONENT`; check each stack |
| Gain map shows a smooth vignette | Illumination and lens shading, not PRNU | Photodetector $\Delta E$; compare with the high-pass PRNU |
| Standard errors are `null` | Conditions not confirmed or flags present | By design; confirm whiteness and independence or report N/A |
| Synthetic RAW variance off by about 1/12 | Measured $b$ used as pre-quantization $b$, or quantization counted twice | Use `linear_float` with measured $b$, or give an explicit pre-quantization $b$ |

## 4. Quality warnings

The tools attach warnings to their results; the capture-quality diagnostics are described with the dark tool and the capture record in [04.9](09_Dark_Frame_Calibration.md). All of them are **engineering hints**: they point to a likely problem, but they neither prove one nor certify its absence.

| Key | Trigger | Remark |
|---|---|---|
| `W_UNDERFLOW` | more than 0.5 % of the RAW codes in a frame and channel equal 0 | EMVA offset rule |
| `W_ZERO_PILEUP` | more than 0.5 % of the codes equal the declared black level | legal quantization and a small black level also cause it; not proof of clipping |
| `W_SATURATED` | more than 0.2 % of the codes equal $W$ | point excluded from the gain fit |
| `I_ADC_CODE_FACTOR` | all codes share a factor greater than 1 | does not determine the ADC bit depth and changes no parameter |
| `W_DRIFT` | pair mean difference above $5\sqrt{2\hat\sigma_y^2/n}$ **and** above 0.2 % | project rule |
| `W_FRAME_CORRELATION` | lag-2 screen of 32 frames (six blocks): ratio deviates from 1 by more than 3 SE | does not prove independence; with only six blocks it raises false alarms. In one simulation, 200 white-noise seeds gave about a 2 % alarm rate. This is not a general guarantee |
| `W_X_ERROR` | $x\le0$ or $\mathrm{SE}(x)/x>1\,\%$ | project rule; point kept, not fitted |
| `W_NONLINEAR` | simplified local-slope deviation above 3 % | not the EMVA B-spline check |
| `W_NEGATIVE_INTERCEPT`, `W_NEGATIVE_B` | negative intercept or affine $b$ | diagnostic only |
| `W_LOW_DARK_NOISE` | dark variance below $0.24\Delta^2$ | upper bound only |
| `W_NEGATIVE_COMPONENT` | a variance component or corrected difference below 0 | kept signed; its square root is N/A |
| `W_PATTERN_CORRELATION` | absolute effect ratio above 0.10 with an independent $D_2$ | heuristic; significance N/A |
| `W_WLS_FALLBACK` | WLS conditions not met | OLS reported with the reason |
| `W_NOISY_REFERENCE`, `W_REQUANT_UNVERIFIED` | averaged clean reference; requantization without declared independence | no automatic correction |
| `I_UNIFORMITY_PROXY` | tile spread reported | not an irradiance measurement |

## 5. Large arrays

- Pass `array_output=True` to `calibrate_dark` (boolean NumPy hot mask) and to `prnu_flow_b` (NumPy masked maps). The default nested-list interface stays for compatibility, but it is much slower and uses more memory on large frames; 04.10 quotes one single observation and its conditions.
- Convert to lists with `tolist()` only at a JSON boundary (masked samples become `null`); keep arrays for computation and NPY export.
- Analyse one CFA channel or ROI at a time when memory is tight. The capture reader refuses captures above an engineering limit of 512 MiB.
- A 256×256 ROI per channel (the project minimum, $n=65\,536$) already gives a relative standard error of about 0.55 % for each variance estimate under white, near-Gaussian noise ($\sqrt{2/n}$, EMVA Eq. (19)); a larger ROI lowers it further at a cost in memory.

## 6. Reproducible environment

- Python with the packages pinned in [`requirements-examples.txt`](../../../requirements-examples.txt): NumPy (all array tools and the synthesis), SciPy (exact binomial and χ² thresholds of the statistical tests) and jsonschema (schema contract tests). SciPy and jsonschema are needed only for the tests. Install with `python -m pip install -r requirements-examples.txt` in a virtual environment.
- Node.js 18 or newer for the JavaScript calculator tests and the Python/JavaScript parity checks. Put `node` on PATH or set the environment variable `SENSOR_NOISE_NODE` to the executable.
- Run the tests from the repository root:

```bash
python -m unittest discover -s tests -p "test_sensor_noise*.py" -v
node tests/sensor_noise_calculator.test.js
```

- A **skipped** test is not a pass. If NumPy, SciPy, jsonschema or Node.js is missing, the corresponding tests report `skipped` with the reason, and the cross-language or statistical checks were simply not executed.
- Random results depend on the seed, the generator (PCG64) and the NumPy version. Record the version with any simulated number you publish.

## 7. Limits of the first version

- **No MIPI packed decoding.** Files must be unpacked little-endian 16-bit containers with LSB alignment and `adc_lsb_dn` = 1, or integer NPY arrays (04.9).
- **No general correlated-noise correction.** Row, column, spatially correlated or frame-correlated noise is detected or flagged, and the affected corrections become N/A; there is no estimator that removes it.
- **No ADC inverse estimation.** The tools do not infer bit depth, alignment, nonlinearity or the pre-quantization variance from digital codes.
- **No hardware validation.** All tool tests use theory vectors and simulated data; no real sensor was measured for this chapter.
- **No EMVA compliance claim.** The tools follow EMVA 1288 formulas where stated, but they do not implement the full EMVA procedure (for example the B-spline linearity check, the spectral measurements or the full reporting sheet), and their outputs are engineering analyses.

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>

---

[← Previous: 04.13 RAW Noise Synthesis](13_RAW_Noise_Synthesis.md) | [Contents](README.md) | [Next: 05 Sensor Interface →](../05_Sensor_Interface/README.md)
