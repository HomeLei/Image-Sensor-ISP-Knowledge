**English** | [简体中文](../../zh-CN/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md) | [한국어](../../ko-KR/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md)

# 04.4 Dark Signal and Dark Current

A covered pixel still collects charge: thermally generated electrons accumulate during the exposure. This page models the dark signal and its noise as a function of exposure time, shows two independent ways to measure the dark current and how they check the system gain, explains why the shortest exposure is not zero exposure, and treats hot pixels and temperature. The page title avoids "thermal noise", which usually means the Johnson noise of the readout circuits (04.3).

> **Learning goals**
>
> - Write the dark mean and the dark variance as linear functions of exposure time, in e⁻ and in DN.
> - Estimate the dark current from the mean slope and from the variance slope, and use their ratio to check $K$.
> - Keep the "dark" quantities apart: declared black level, pedestal at $t=0$, dark mean at $t$, dark variance at $t$ and read noise.
> - Use a fixed pixel set and an independent defect mask, and avoid temperature extrapolation with an outdated model.

## 1. Dark signal and dark-current shot noise

Dark current $\mu_I$ (e⁻/(pixel·s)) is charge generated without light, mainly by thermal generation and leakage. Like photoelectrons, dark electrons are counted, so their number is Poisson and their variance equals their mean. In the electron domain ([R1] §3.1, Eq. (29), (30)):

$$
\mu_d=\mu_{d.0}+\mu_It,\qquad \sigma_d^2=\sigma_{d.0}^2+\mu_It
\tag{4.15, 4.16}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $t$ | exposure time | s |
| $\mu_{d.0}$, $\sigma_{d.0}^2$ | dark mean and dark variance at $t=0$ | e⁻, e⁻² |
| $\mu_I$ | dark current | e⁻/(pixel·s) |

In DN: $\mu_{y.\text{dark}}(t)=\mu_{y.\text{dark}}(0)+K\mu_It$ and $\sigma^2_{y.\text{dark}}(t)=\sigma^2_{y.\text{dark}}(0)+K^2\mu_It$. The second term of (4.16) is the **dark-current shot noise**. It is why the temporal dark noise measured at an exposure $t$ is larger than the read noise (04.3).

**Example (theory).** $K=0.5$ DN/e⁻, $\mu_I=60$ e⁻/s, dark variance at $t=0$ of 4 DN² (read noise $\sigma_{d.0}^2=(4-1/12)/0.25=15.67$ e⁻²). The dark mean rises by 30 DN/s and the dark variance by 15 DN²/s. Dark-current shot noise equals the read noise at $t=15.67/60=0.26$ s.

## 2. Two estimates of the dark current

Fit the dark means and the dark temporal variances measured at several exposure times with straight lines. The mean slope is $S_\mu=K\mu_I$ (DN/s), the variance slope $S_\sigma=K^2\mu_I$ (DN²/s). Hence

- mean method: $\mu_I=S_\mu/K$;
- variance method: $\mu_I=S_\sigma/K^2$;
- consistency check: $S_\sigma/S_\mu=K$, an independent check of the PTC gain using dark frames only.

The ratio is defined only when $S_\mu\ne0$. With dark-current mean compensation or an optical-black clamp the mean slope can be close to 0 even though dark current exists; a zero mean slope is **not** evidence of zero dark current. EMVA 1288 then allows only the variance method ([R1] §3.1, §7.1), and that method still assumes that the compensation does not change the temporal variance. The tool returns `null` for the mean method and the ratio, with `E_MEAN_SLOPE_UNRESOLVED`, when $|S_\mu|$ is below three standard errors.

```python
from sensor_noise.dark_calibration import fit_dark_current

ts = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
plain = [dict(t_s=t, mean_dn=64 + 30 * t, var_dn2=4 + 15 * t) for t in ts]
clamped = [dict(t_s=t, mean_dn=64.0, var_dn2=4 + 15 * t) for t in ts]   # mean held by a clamp
for name, series in (("no clamp", plain), ("clamped mean", clamped)):
    r = fit_dark_current(series, 0.5)
    v = r["v"]
    print(name)
    for key in ("pedestal_t0_dn", "var_dark_dn2_t0", "read_noise_e_t0", "dark_current_e_per_s_var",
                "dark_current_e_per_s_mean", "slope_ratio"):
        print(f"  {key:26s} {v[key]}")
    print("  notes", r["notes"])
```

```text
no clamp
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  60.0
  slope_ratio                0.5
  notes []
clamped mean
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  None
  slope_ratio                None
  notes [['err', 'E_MEAN_SLOPE_UNRESOLVED', 'slope_ratio']]
```

(Theory, exact input series.) Both methods give 60 e⁻/s and the ratio $15/30=0.5$ equals $K$. With the clamped mean only the variance method survives. If both slopes are resolved but disagree, possible causes are self-heating during long exposures, a compensation that rewrites the variance, or dark signal that is not Poisson; the tool warns and gives no physical interpretation of the ratio.

## 3. Four "dark" quantities

| Field | Meaning | How it is obtained |
|---|---|---|
| `declared_bl_dn` | black level from metadata or a register | read, not measured |
| `pedestal_t0_dn` | $\mu_{y.\text{dark}}(0)$, dark mean at zero exposure | linear extrapolation of the dark means to $t=0$ |
| `dark_mean_dn_at_t` | dark mean at the same exposure as the light frames | measured dark pairs |
| `var_dark_dn2_at_t` / `read_noise_e_t0` | temporal dark variance at each $t$; read noise from the extrapolation to $t=0$ and (4.13) | measured, then extrapolated |

They must not replace each other. **The shortest exposure is not zero exposure.** With the example of section 1 and $t_\text{min}=0.1$ s, the dark mean at $t_\text{min}$ is 3 DN above the pedestal and the dark variance 1.5 DN² above its $t=0$ value:

```python
from sensor_noise.temporal_statistics import dark_from_variance

K, mu_I, t_min = 0.5, 60.0, 0.1               # DN/e-, e-/s, s
v_t0 = 4.0                                     # dark variance at t = 0, DN^2
v_tmin = v_t0 + K**2 * mu_I * t_min            # adds dark-current shot noise, 1.5 DN^2
for name, v in (("at t_min = 0.1 s", v_tmin), ("extrapolated to t = 0", v_t0)):
    r = dark_from_variance(v, K)["v"]
    print(f"{name:22s} var {v:4.2f} DN^2 -> {r['sigma_d_e']:.4f} e- ({r['status']})")
```

```text
at t_min = 0.1 s       var 5.50 DN^2 -> 4.6547 e- (measured)
extrapolated to t = 0  var 4.00 DN^2 -> 3.9581 e- (measured)
```

(Theory.) 4.6547 e⁻ is the temporal dark noise at 0.1 s; only 3.9581 e⁻ is the read noise. For the same reason a PTC with varying exposure needs its own matched dark pair at every exposure time; the dark frames of the shortest exposure must not be reused for all of them (04.7).

## 4. Fixed pixel set and hot pixels

Some pixels have a much higher dark current (hot pixels). EMVA 1288 gives no universal threshold; it describes defects with logarithmic and cumulative histograms and leaves the threshold to the application ([R1] §4.4).

**Use one fixed pixel set for all exposure times.** Removing, at each $t$, the hot pixels that have reached the white level changes the population and biases the slope. **Example (theory):** two equal pixel groups with dark slopes 30 and 300 DN/s, the second clipped at $W=800$ at the longest exposure of $t=0,0.5,\dots,2.5$ s. Removing the clipped pixels only at that exposure gives a mean slope of $480/7\approx68.6$ DN/s; a fixed mask that excludes the second group everywhere gives the correct 30 DN/s. When long exposures clip, report the valid exposure range instead of dropping pixels.

**Project rule.** The defect mask comes from an **independent training stack**, not from the frames being analysed. The dark tool marks a pixel hot when its stack mean exceeds the median by more than `hot_k` times $s=\max(1.4826\,\mathrm{MAD},\Delta/\sqrt{12})$, with `hot_k = 5` by default. A simulated example with three hot pixels:

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

def dark_stack(seed, frames=16, size=64):
    rng = np.random.Generator(np.random.PCG64(seed))
    offset = np.full((size, size), 64.0)
    offset[[5, 20, 40], [7, 33, 50]] += 40.0             # three hot pixels (same sites in every capture)
    noisy = offset + rng.normal(0.0, 2.0, (frames, size, size))
    return np.floor(noisy + 0.5).astype(np.uint16)       # integer RAW codes

train = calibrate_dark(dark_stack(10), white_level=4095, K_dn_per_e=0.5, array_output=True)
mask = train["v"]["hot_mask"]
print("training stack: hot pixels", train["v"]["hot_pixel_count"],
      " threshold", round(train["v"]["hot_threshold_dn"], 2), "DN")

r = calibrate_dark(dark_stack(11), white_level=4095, K_dn_per_e=0.5, defect_mask=mask)["v"]
print(f"analysis stack: mean {r['dark_mean_dn_at_t']:.3f} DN, "
      f"temporal variance {r['var_dark_dn2_at_t']:.3f} DN^2, read_noise_e_t0 {r['read_noise_e_t0']}")
```

```text
training stack: hot pixels 3  threshold 66.32 DN
analysis stack: mean 63.997 DN, temporal variance 4.095 DN^2, read_noise_e_t0 None
```

(Simulated.) The mask from the training stack is applied to a second, independent stack. Its temporal variance is close to $4+1/12=4.083$ DN² (continuous noise plus rounding). `read_noise_e_t0` is `None`: one exposure time cannot give a $t\to0$ value; the dark tool needs an exposure series for that (04.9). Every statistic should be reported with and without the mask, so nothing is removed silently.

Dark-current non-uniformity (DCNU) is outside the scope of EMVA 1288 ([R1] §4). This project reports the growth of DSNU with exposure time only as an engineering indicator, labelled non-EMVA (04.5).

## 5. Temperature

Earlier releases of EMVA 1288 modelled the dark current as doubling every $T_d$ kelvin:

$$
\mu_I=\mu_{I.\text{ref}}\,2^{(T-T_\text{ref})/T_d}
\tag{4.17}
$$

[R1] §3.2 (Eq. (31)) states that many modern CMOS sensors no longer show such a simple exponential increase, and Release 4.0 only reports the measured data ([R1] App. E.1, item 2). (4.17) is shown here as a historical model only; do not use it to extrapolate dark current to another temperature. Rules of thumb such as "doubles every 6–8 °C" are sensor dependent and must be measured.

## 6. Measurement in brief

The full dark protocol is in 04.9; the points that matter here:

1. Light-tight setup; check for light leaks at the longest exposure.
2. Thermal equilibrium before the first frame ([R1] §6.5); record the temperature with every frame.
3. At least six equally spaced exposure times, the longest at the maximum recommended by the manufacturer ([R1] §7.1). For temperature dependence, at least six equally spaced temperatures ([R1] §7.2).
4. **Project rule:** capture the exposure times in an interleaved order (for example $t_1,t_6,t_2,t_5,\dots$) so that self-heating does not grow together with $t$.
5. At every $t$, a dark pair for the temporal variance and a longer stack for the mean and the master dark; fixed ROI and fixed mask.
6. Fit means and variances against $t$; report both dark-current estimates and their applicability, the pedestal, the $t=0$ variance and read noise, the valid exposure range, and, even when the dark current is not significant, its value with one standard deviation ([R1] §7.1).

## 7. Common mistakes

| Mistake | Correct approach |
|---|---|
| Taking the shortest-exposure dark frame as zero exposure | Extrapolate to $t=0$ |
| Concluding "no dark current" from a flat dark mean | Check for clamping or compensation; use the variance method |
| Dropping saturated hot pixels separately at each $t$ | One fixed mask from an independent training stack |
| Extrapolating with a doubling-temperature rule | Measure at the operating temperatures |
| Calling dark-current noise "thermal noise" | Dark-current shot noise is Poisson; thermal (Johnson) noise belongs to the readout chain |

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. Cited: §3.1 Eq. (29), (30); §3.2 Eq. (31); §4; §4.4; §6.5; §7.1; §7.2; App. E.1.

---

[← Previous: 04.3 Read and Quantization Noise](03_Read_and_Quantization_Noise.md) | [Contents](README.md) | [Next: 04.5 FPN, DSNU and PRNU →](05_FPN_DSNU_PRNU.md)
