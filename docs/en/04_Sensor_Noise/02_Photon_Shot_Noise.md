**English** | [简体中文](../../zh-CN/04_Sensor_Noise/02_Photon_Shot_Noise.md) | [한국어](../../ko-KR/04_Sensor_Noise/02_Photon_Shot_Noise.md)

# 04.2 Photon Shot Noise

Even a perfect sensor under perfectly stable light gives a different number of electrons in every frame, because photons arrive at random. This page derives the Poisson statistics of that process, shows that quantum efficiency keeps the statistics Poisson, explains why the shot-noise variance grows linearly with the signal (the origin of the PTC slope), and shows what a fluctuating light source adds.

> **Learning goals**
>
> - Derive mean = variance for a Poisson count and state the assumptions behind it.
> - Explain why quantum efficiency (binomial thinning) keeps the electron count Poisson.
> - Convert shot noise between the electron and the DN domain, and explain why the variance in DN grows with slope $K$.
> - Compute the extra variance of a fluctuating source and its effect on the local PTC slope.

## 1. Poisson statistics

If photons arrive independently at a constant (or slowly varying) rate, the number $N$ counted during an exposure is Poisson distributed with parameter $\lambda$, the expected count:

$$
P(N=n)=\frac{e^{-\lambda}\lambda^n}{n!},\qquad E[N]=\operatorname{Var}(N)=\lambda
\tag{4.5, 4.6}
$$

**Derivation.** The mean is

$$
\begin{aligned}E[N]&=\sum_{n\ge1}n\,e^{-\lambda}\lambda^n/n!\\&=\lambda\sum_{n\ge1}e^{-\lambda}\lambda^{n-1}/(n-1)!=\lambda\end{aligned}
$$

In the same way $E[N(N-1)]=\lambda^2$, so

$$
\begin{aligned}\operatorname{Var}(N)&=E[N(N-1)]+E[N]\\&\quad-E[N]^2=\lambda\end{aligned}
$$

A time-varying rate still gives a Poisson count, with $\lambda$ equal to the integral of the rate over the exposure. EMVA 1288 takes the Poisson distribution of the collected charge as a model premise ([R1] §2.4); this chapter does the same and does not discuss the statistics of special light sources (thermal-light bunching, lasers).

## 2. Quantum efficiency keeps the count Poisson

Each photon produces an electron with probability $\eta$, independently of the others (binomial thinning). With the probability generating function $G_{N_p}(z)=\exp(\mu_p(z-1))$ of the photon count:

$$
G_{N_e}(z)=G_{N_p}(1-\eta+\eta z)=\exp\big(\mu_p\eta(z-1)\big)
\ \Rightarrow\ \mu_e=\eta\mu_p,\ \ \sigma_e^2=\mu_e
\tag{4.7}
$$

The electron count is again Poisson, with mean $\eta\mu_p$. The right-hand result is [R1] Eq. (13) (§2.4). A simulation with 1000 photons per pixel and $\eta=0.6$:

```python
import numpy as np

rng = np.random.Generator(np.random.PCG64(2))
n = 1_000_000
photons = rng.poisson(1000.0, n)
electrons = rng.binomial(photons, 0.6)           # each photon gives one electron with probability 0.6
print(f"photons   mean {photons.mean():8.1f}  variance {photons.var():8.1f}")
print(f"electrons mean {electrons.mean():8.1f}  variance {electrons.var():8.1f}")

lam = 10_000.0 * (1.0 + 0.01 * rng.standard_normal(n))   # 1 % frame-to-frame source fluctuation
mixed = rng.poisson(lam)
print(f"mixed     mean {mixed.mean():8.0f}  variance {mixed.var():8.0f}")
```

```text
photons   mean   1000.0  variance   1002.9
electrons mean    600.0  variance    600.8
mixed     mean    10000  variance    20015
```

(Simulated.) Mean and variance of the electrons are both about 600. The last line belongs to section 4.

**Conditions.** EMVA 1288 Linear assumes that the temporal noise consists only of dark noise and shot noise, which excludes electron-multiplying CCDs and image intensifiers ([R1] §1.2, assumption 4), and that one photon creates at most one electron, which fails in the deep ultraviolet ([R1] §1.2, assumption 6).

## 3. Shot noise versus signal

From (4.7) and the linear signal model $\mu_y-\mu_{y.\text{dark}}=K\mu_e$:

$$
\sigma_e=\sqrt{\mu_e},\qquad \mathrm{SNR}_\text{shot}=\sqrt{\mu_e},\qquad
\sigma^2_{y,\text{shot}}=K^2\mu_e=K\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.8}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $\mu_e$ | mean photoelectrons | e⁻ |
| $K$ | overall system gain | DN/e⁻ |
| $\mu_y-\mu_{y.\text{dark}}$ | net mean signal | DN |
| $\sigma^2_{y,\text{shot}}$ | shot-noise variance in DN | DN² |

- **Electron domain.** The standard deviation grows with the square root of the signal: slope 1/2 on a log–log plot.
- **DN domain.** The **variance** grows linearly with the net signal, with slope $K$. This is where the slope of the photon transfer curve comes from (04.7).
- **Exposure.** Doubling the exposure multiplies $\mathrm{SNR}_\text{shot}$ by $\sqrt2$, that is +3.01 dB.

**Example (theory).**

| $\mu_e$ [e⁻] | 1 | 10 | 100 | 1 000 | 10 000 |
|---|---|---|---|---|---|
| $\sigma_e$ [e⁻] | 1 | 3.16 | 10 | 31.6 | 100 |
| $\mathrm{SNR}_\text{shot}$ [dB] | 0 | 10 | 20 | 30 | 40 |

With $K=0.5$ DN/e⁻, a net signal of 1000 DN is 2000 e⁻ and its shot-noise variance is $0.5\times1000=500$ DN² (standard deviation 22.4 DN, not $\sqrt{1000}=31.6$ DN). The RAW synthesis tool reproduces it with the Gaussian part switched off:

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

out = synthesize(np.full(1_000_000, 1000.0), output_mode="linear_float",
                 K=0.5, b_measured_dn2=0.0, seed=3)
y = out["v"]["y"]
print(f"mean {y.mean():.2f} DN  variance {y.var():.2f} DN^2  third moment {np.mean((y - y.mean())**3):.1f} DN^3")
print(out["label"], out["notes"])
```

```text
mean 999.98 DN  variance 500.80 DN^2  third moment 248.9 DN^3
simulated [['info', 'I_SIMULATED']]
```

(Simulated.) The variance is within its standard error (about 0.7 DN²) of 500 DN². The third central moment of the scaled Poisson count is $K^2x=250$ DN³; a Gaussian with the same variance would have 0. This skew is what separates a Poisson-Gaussian model from a heteroscedastic Gaussian one at low signal (04.13).

![Figure 4-4. Noise versus signal](../../../assets/04_Sensor_Noise/fig4-4_noise_vs_signal.svg)

*Figure 4-4. Theory. Noise (e⁻) versus signal (e⁻) on log–log axes: read/dark floor (slope 0), shot noise $\sqrt{\mu_e}$ (slope 1/2), PRNU proportional to $\mu_e$ (slope 1), their total, and saturation. Parameters: $K=0.5$ DN/e⁻, $\sigma_d=2$ e⁻, PRNU 1 %, $\mu_{e.\text{sat}}=10\,000$ e⁻. Generated by `examples/python/sensor_noise_figures.py`.*

**Crossovers (theory, parameters of Figure 4-4).** The temporal floor is $\sigma_d^2+\sigma_q^2/K^2=4+\tfrac{1}{12}/0.25=13/3$ e⁻², so shot noise equals the floor at $\mu_e=13/3\approx4.33$ e⁻ ($x=b/a=13/6$ DN). Shot noise equals the PRNU term at $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻ ($x=a/\mathrm{PRNU}^2=5000$ DN). With these parameters the PRNU term reaches the shot noise only at the saturation capacity.

## 4. A fluctuating source: mixed Poisson

If the expected count $\lambda$ itself changes from frame to frame (source drift, flicker, an unstable supply), the law of total variance gives

$$
\operatorname{Var}(N)=E[\lambda]+\operatorname{Var}(\lambda)
\tag{4.9}
$$

**Example (theory, matches the last line of the simulation above).** $\lambda=10\,000$ e⁻ with a 1 % frame-to-frame standard deviation adds $(0.01\times10\,000)^2=10\,000$ e⁻², as much as the shot noise itself: the variance is twice the pure shot variance (also twice the slope of the secant through the origin). The **local** slope of the variance curve $v(\mu)=\mu+c^2\mu^2$ is $1+2c^2\mu=3$ at this point, so a PTC fitted near this signal would give a slope three times $K$. This is why a PTC measurement must monitor the light source (04.7). Note the difference to PRNU: (4.9) is a temporal effect that changes between frames, while PRNU (04.5) is fixed between pixels.

## 5. Position in the imaging chain and conditions

Shot noise is created at the photodiode and passes through every gain of Figure 4-1. In DN its standard deviation is multiplied by $K$ and its variance by $K^2$: $\sigma^2_{y,\text{shot}}=K^2\mu_e=Kx$ with the net signal $x=K\mu_e$ (4.8). It is part of the signal, not something added afterwards. Absolute and relative shot noise move in opposite directions: the standard deviation $\sigma_\text{shot}=\sqrt{N_e}$ e⁻ **grows** as more electrons $N_e$ are collected, while the relative noise $\sigma_\text{shot}/N_e=1/\sqrt{N_e}$ falls, so the shot-noise-limited SNR $\sqrt{N_e}$ rises. From 100 to 400 e⁻ the shot noise grows from 10 to 20 e⁻ and the relative noise falls from 10 % to 5 % (Theory). More light, a longer exposure, larger pixels or a higher $\eta$ therefore improve the SNR, and averaging $n$ independent frames lowers the relative noise to $1/\sqrt{nN_e}$; none of these makes the absolute shot noise of a larger signal smaller.

(4.8) holds when:

- the response is linear and $K$ does not depend on the signal;
- nothing is clipped (at 0 or at $W$);
- the data were not processed non-linearly. Piecewise-linear companded RAW must be decompressed first, and after decompression each segment has a different quantization step (chapter 09).

It describes temporal noise only; the fixed PRNU term is added in 04.5.

## 6. Common mistakes

| Mistake | Why it is wrong |
|---|---|
| "Shot noise in DN is $\sqrt{\text{DN}}$" | Only for $K=1$ DN/e⁻. In DN the **variance** is $K$ times the net signal |
| Using the RAW mean including the black level | The black level and the dark signal carry no photon shot noise; use $\mu_y-\mu_{y.\text{dark}}$ |
| Sampling Poisson noise directly on DN values | Divide by $K$ first, sample electrons, multiply back (04.13) |
| Reading a PTC slope while the light drifts | Source fluctuation adds $c^2\mu^2$ and raises the local slope (4.9) |
| Measuring shot noise on demosaiced, denoised or sharpened images | Spatial processing breaks the white-noise model ([R1] §1.2, assumption 3) |

## References

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. Cited: §1.2 assumptions 3, 4 and 6; §2.4 Eq. (13).

---

[← Previous: 04.1 Noise Fundamentals](01_Noise_Fundamentals.md) | [Contents](README.md) | [Next: 04.3 Read and Quantization Noise →](03_Read_and_Quantization_Noise.md)
