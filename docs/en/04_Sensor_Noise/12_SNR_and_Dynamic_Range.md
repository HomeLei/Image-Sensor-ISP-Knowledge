**English** | [简体中文](../../zh-CN/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md) | [한국어](../../ko-KR/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md)

# 04.12 SNR and Dynamic Range

Signal-to-noise ratio and dynamic range summarize the noise model in two numbers that people compare across sensors. They are only comparable when everyone uses the same definitions. This page gives the EMVA 1288 definitions of SNR, of the absolute sensitivity threshold $\mu_{p.\min}$ and of DR, the total SNR with fixed-pattern noise, the output classes of the SNR/DR tool and its boundary cases, and the size of the difference to the simplified DR formula used in other chapters.

> **Learning goals**
>
> - Compute the temporal SNR and the total SNR from the EMVA parameters, in electrons and in photons.
> - Derive $\mu_{e.\min}$ from SNR = 1 with the exact EMVA solution, including the quantization term and the $+1/2$.
> - Compute DR from the saturation capacity, and keep saturation capacity, full-well capacity and the ADC code top apart.
> - Explain why the simplified ratio "full well / read noise" gives a higher DR, and by how much in the example.
> - Recognize the output classes `measured`, `dr_lower_bound` and the boundary cases that return `null` or a warning.

## 1. Temporal SNR

EMVA defines the SNR as the net mean divided by the temporal standard deviation and writes it as a function of the photons per pixel [R1, §2.6, Eq. (20)(21), p.11]:

$$
\mathrm{SNR}=\frac{\mu_y-\mu_{y.\text{dark}}}{\sigma_y},\qquad
\mathrm{SNR}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\sigma_q^2/K^2+\eta\mu_p}}
\tag{4.49}
$$

| Symbol | Unit | Meaning |
|---|---|---|
| $\mu_p$ | photons | mean photons per pixel area during the exposure |
| $\eta$ | 1 | total quantum efficiency; $\mu_e=\eta\mu_p$ |
| $\sigma_d$ | e⁻ | temporal dark noise (04.3) |
| $\sigma_q^2/K^2$ | e⁻² | quantization variance referred to the input ($\sigma_q^2=1/12$ DN² at the native ADC step) |
| $K$ | DN/e⁻ | overall system gain (04.8) |

At low signal the floor $\sigma_d^2+\sigma_q^2/K^2$ dominates and SNR grows linearly with $\mu_e$; at high signal shot noise dominates and SNR approaches $\sqrt{\mu_e}$. For $\eta=1$ and no dark noise the ideal sensor has $\mathrm{SNR}=\sqrt{\mu_p}$ [R1, Eq. (23), p.11].

## 2. Absolute sensitivity threshold

The threshold is the signal at which SNR = 1. Setting (4.49) to 1 gives the quadratic $\mu_e^2=\sigma_d^2+\sigma_q^2/K^2+\mu_e$ and its positive root [R1, Eq. (26)(27), p.11–12]:

$$
\mu_{e.\min}=\sqrt{\sigma_d^2+\sigma_q^2/K^2+\tfrac14}+\tfrac12,\qquad
\mu_{p.\min}=\mu_{e.\min}/\eta
\tag{4.50}
$$

Release 4.0 uses this exact solution instead of the earlier approximation $\sigma_{y.\text{dark}}/K+1/2$ of Release 3.1 [R1, App. E.1 item 6, p.48]. The threshold is always above the noise floor in electrons: even an ideal sensor with $\sigma_d=\sigma_q=0$ has $\mu_{e.\min}=1$ e⁻, because its own shot noise at one electron is one electron.

## 3. Dynamic range

$$
\mathrm{DR}=\frac{\mu_{p.\text{sat}}}{\mu_{p.\min}}=\frac{\mu_{e.\text{sat}}}{\mu_{e.\min}},\qquad
\mathrm{DR}_\text{dB}=20\log_{10}\mathrm{DR}
\tag{4.51}
$$

DR is EMVA Eq. (28) [R1, p.12], with the dB convention of §6.6 [R1, p.24]; the tool also gives $\log_2\mathrm{DR}$ in stops. $\mu_{e.\text{sat}}$ is the **saturation capacity**: the mean signal at which 0.1–0.2 % of the pixels reach the maximum value [R1, §6.6, p.23]. It is usually smaller than the full-well capacity [R1, §2.7, p.11]. Three capacities must not be mixed:

| Capacity | What it is | Tool label `mu_e_sat_kind` |
|---|---|---|
| EMVA saturation capacity | measured by the 0.1–0.2 % rule | `measured_saturation_capacity` |
| ADC code top $(W-\mathrm{BL})/K$ | theoretical, from the code range | `adc_top_theory` (default) |
| Full-well capacity (FWC) | physical charge capacity of the pixel; not directly measurable from RAW | `fwc_theory` |

The label is carried into the output unchanged. A theoretical capacity does not become a measured one by passing through the tool.

DR here is the range of one exposure at one gain. The combined DR of HCG/LCG modes (04.8) is a theoretical upper bound, valid only inside the overlap of both linear ranges, strictly below both saturation ends and with the LCG SNR target met. Multi-exposure HDR is the subject of chapter 09.

## 4. Total SNR with fixed-pattern noise

Within one frame the spatial non-uniformities add to the temporal noise [R1, §8.5, Eq. (69), p.30]. The shot-noise limit at saturation is EMVA Eq. (55) [R1, p.24]:

$$
\mathrm{SNR}_\text{total}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\mathrm{DSNU}_{1288}^2+\sigma_q^2/K^2+\eta\mu_p+\mathrm{PRNU}_{1288}^2(\eta\mu_p)^2}},\qquad
\mathrm{SNR}_\max=\sqrt{\mu_{e.\text{sat}}}
\tag{4.52, 4.53}
$$

The PRNU term grows like $\mu_e^2$, so the total SNR can never exceed $1/\mathrm{PRNU}$, while the temporal SNR keeps growing as $\sqrt{\mu_e}$. There are two "maximum SNR" values and the tool reports both: `snr_max_shot` $=\sqrt{\mu_{e.\text{sat}}}$ (shot noise only) and `snr_at_sat` $=\mu_{e.\text{sat}}/\sqrt{\sigma_d^2+\sigma_q^2/K^2+\mu_{e.\text{sat}}}$ (with the floor).

![Figure 4-15. EMVA SNR and dynamic range](../../../assets/04_Sensor_Noise/fig4-15_snr_dr.svg)

*Figure 4-15. EMVA SNR and dynamic range. Theory. SNR against photons per pixel with the ideal SNR, μp.min, saturation and DR; K = 0.5 DN/e⁻, σd = 2 e⁻, μe.sat = 10 000 e⁻, η = 0.6, no PRNU or DSNU. Model parameters, not a real sensor. Generated by `examples/python/sensor_noise_figures.py`.*

## 5. Worked example

Model parameters (Theory, not a real sensor): $K=0.5$ DN/e⁻, $\sigma_d=2$ e⁻, $\sigma_q^2=1/12$ DN², $\mu_{e.\text{sat}}=10\,000$ e⁻, $\eta=0.6$; for the total SNR also DSNU = 1 e⁻ and PRNU = 1 %.

```python
from sensor_noise.noise_metrics import noise_metrics

r = noise_metrics(0.5, 10000, 0.6, [1, 10, 100, 1000, 10000], sigma_d_e=2.0,
                  dsnu_e=1.0, prnu=0.01)["v"]          # model parameters, not a sensor
print("noise floor   %.6f e-^2" % r["noise_floor_e2"])
print("mu_e.min      %.6f e-,  mu_p.min %.6f photons" % (r["mu_e_min"], r["mu_p_min"]))
print("DR            %.2f = %.2f dB = %.2f stops" % (r["dr"], r["dr_db"], r["dr_stops"]))
print("simplified    %.2f dB  (mu_e.sat / sigma_d, not EMVA)" % r["dr_simplified_db"])
print("SNR           ", [round(v, 4) for v in r["snr"]])
print("SNR total     ", [round(v, 4) for v in r["snr_total"]])
print("SNR_max shot  %.1f (%.1f dB), SNR at saturation %.4f"
      % (r["snr_max_shot"], r["snr_max_shot_db"], r["snr_at_sat"]))
```

Output:

```text
noise floor   4.333333 e-^2
mu_e.min      2.640872 e-,  mu_p.min 4.401453 photons
DR            3786.63 = 71.57 dB = 11.89 stops
simplified    73.98 dB  (mu_e.sat / sigma_d, not EMVA)
SNR            [0.433, 2.6414, 9.7901, 31.5545, 99.9783]
SNR total      [0.3974, 2.5529, 9.6976, 30.0783, 70.7013]
SNR_max shot  100.0 (40.0 dB), SNR at saturation 99.9783
```

The floor is $4+\tfrac{1/12}{0.25}=13/3$ e⁻². At $\mu_e=10\,000$ the temporal SNR is 99.98, but PRNU limits the total SNR to 70.70.

## 6. The simplified DR formula

[Chapter 02](../02_Image_Sensor/README.md) and other quick estimates use $\mathrm{DR}=20\log_{10}(\mathrm{FWC}/\sigma_\text{read})$. With the parameters of §5 this gives $20\log_{10}(10\,000/2)=73.98$ dB, against 71.57 dB for the EMVA definition: 2.41 dB, or 0.4 stops, higher. Three things differ:

| Item | Simplified | EMVA (4.50)–(4.51) |
|---|---|---|
| Upper end | FWC | saturation capacity, usually smaller |
| Lower end | $\sigma_\text{read}$ | $\mu_{e.\min}$: SNR = 1, with quantization and the $+1/2$ shot term |
| Noise | read noise only | temporal dark noise at the measurement exposure plus quantization |

The simplified number is useful for a quick comparison under the same convention. It is not the EMVA value, and the tool marks it "simplified, not EMVA" (`dr_simplified_db`).

## 7. Output classes and boundaries

| Case | Tool behaviour |
|---|---|
| Dark noise `measured` | $\mu_{e.\min}$ and DR as computed |
| Dark variance below $0.24\Delta^2$ (EMVA Eq. (54)) | $\sigma_{y.\text{dark}}=0.49\Delta$ DN is inserted; $\mu_{e.\min}$ is an **upper** bound, DR a **lower** bound; `status = "dr_lower_bound"`, `W_LOW_DARK_NOISE` |
| Dark input invalid | no output |
| $\sigma_d=0$ and $\sigma_q=0$ (theory) | $\mu_{e.\min}=1$ e⁻; simplified DR `null` with `E_ZERO_READ_NOISE` |
| $\mu_e=0$ | SNR = 0, SNR in dB `null` |
| DR < 1 (saturation below the threshold) | value returned with `W_BELOW_THRESHOLD`; it is not called a dynamic range |

```python
from sensor_noise.noise_metrics import noise_metrics

low = noise_metrics(0.5, 10000, 0.6, [0], var_dark_dn2=0.2)      # below 0.24 DN^2
print(low["v"]["status"], "mu_e.min <= %.4f e-, DR >= %.2f dB" % (low["v"]["mu_e_min"], low["v"]["dr_db"]),
      low["notes"], "SNR(0) =", low["v"]["snr"], low["v"]["snr_db"])
below = noise_metrics(0.5, 2, 0.6, [1], sigma_d_e=2.0)            # saturation below threshold
print("DR = %.4f" % below["v"]["dr"], below["notes"])
ideal = noise_metrics(0.5, 10000, 1.0, [100], sigma_d_e=0.0, quant_var_dn2=0.0)
print("mu_e.min = %.1f e-, SNR(100) = %.1f, simplified:" % (ideal["v"]["mu_e_min"], ideal["v"]["snr"][0]),
      ideal["v"]["dr_simplified_db"], ideal["notes"])
```

Output:

```text
dr_lower_bound mu_e.min <= 1.6002 e-, DR >= 75.92 dB [['warn', 'W_LOW_DARK_NOISE']] SNR(0) = [0.0] [None]
DR = 0.7573 [['warn', 'W_BELOW_THRESHOLD']]
mu_e.min = 1.0 e-, SNR(100) = 10.0, simplified: None [['err', 'E_ZERO_READ_NOISE', 'dr_simplified_db']]
```

**EMVA App. C.4 is not Eq. (26).** The appendix quotes $255/0.49=520.408$ as an engineering illustration [R1, App. C.4, p.45–46]. Applying Eq. (26)–(28) to the same numbers ($\sigma_{y.\text{dark}}=0.49$ DN, $K=1$, net saturation 255, no separate quantization term) gives $\mu_{e.\min}=1.20007$ e⁻ and DR = 212.487 (46.547 dB). The tool uses only Eq. (26)–(28).

## 8. SNR/DR calculator

The calculator evaluates (4.49)–(4.53) in the browser for the parameters entered: noise floor, $\mu_{e.\min}$, $\mu_{p.\min}$, DR in ratio, dB and stops, SNR and total SNR at chosen signals, both maximum-SNR values and the simplified DR for comparison. It is a theory calculator: the result is only as good as the parameters, and the capacity keeps the label it was entered with. It applies the rules of §7: a dark variance below $0.24\Delta^2$ yields bounds instead of values, a zero noise floor leaves the simplified DR at N/A, and DR < 1 is flagged rather than reported as a dynamic range.

<div class="timing-calc noise-calc" data-noise-calculator="noise_metrics" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 9. Common mistakes and limits

- **Using FWC as the upper end.** The EMVA DR uses the saturation capacity. A FWC from a datasheet or from $(W-\mathrm{BL})/K$ is a different, theoretical quantity.
- **Using read noise at $t\to0$ for a long exposure.** At the measurement exposure the dark noise includes dark-current shot noise (04.4).
- **Leaving out quantization.** At small $K$ the term $\sigma_q^2/K^2$ is not negligible: at $K=0.5$ DN/e⁻ it adds 1/3 e⁻² in §5.
- **Comparing SNR in dB with different conventions.** SNR in dB is $20\log_{10}$ of an amplitude ratio here; check the convention of any number you compare with.
- **Limits.** Linear camera, one setting, one exposure. All numbers on this page are theory with model parameters; none is a measurement, and nothing here is an EMVA 1288 result.

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>

---

[← Previous: 04.11 Noise Parameter Fitting](11_Noise_Parameter_Fitting.md) | [Contents](README.md) | [Next: 04.13 RAW Noise Synthesis →](13_RAW_Noise_Synthesis.md)
