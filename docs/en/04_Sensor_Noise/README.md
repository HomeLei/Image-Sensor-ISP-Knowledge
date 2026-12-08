**English** | [简体中文](../../zh-CN/04_Sensor_Noise/README.md) | [한국어](../../ko-KR/04_Sensor_Noise/README.md)

# 04 Sensor Noise

Noise sets the ceiling for low-light image quality. Knowing where it comes from, and how to model it, is the basis for denoising and tuning.

## 1. Noise types

| Type | Source | Behavior |
|---|---|---|
| Shot noise | Quantum randomness of photon arrival | Poisson; variance equals the signal in electrons |
| Read noise | Source follower, ADC and readout chain | Independent of signal; dominates in the dark |
| Dark current noise | Thermally generated electrons | Grows with temperature and exposure time |
| Quantization noise | ADC discretization | Variance about $\Delta^2/12$ |
| DSNU | Dark signal non-uniformity (fixed pattern) | Different dark level per pixel |
| PRNU | Photo response non-uniformity (fixed pattern) | Different gain per pixel, scales with signal |
| Row / column noise | Column ADCs, supply interference | Horizontal or vertical stripes; very visible |
| RTS noise | Traps in transistors | Individual pixels flicker between levels |

## 2. Noise model

In linear RAW, the usual Poisson-Gaussian model is:

$$
\sigma^2(\mu) = K \cdot \mu + \sigma_r^2
$$

- $\mu$: pixel mean in DN, black level removed
- $K$: system gain (DN/e⁻), proportional to analog gain
- $\sigma_r^2$: signal-independent variance (read noise and similar)

Many denoisers (VST / Anscombe transform, BM3D, AI denoisers) take this model as input. **Noise profiling** measures $K$ and $\sigma_r$ at each ISO.

## 3. Signal-to-noise ratio

$$
\mathrm{SNR} = \frac{\mu_e}{\sqrt{\mu_e + \sigma_{r,e}^2 + \sigma_{\text{dark},e}^2}}
$$

- In bright areas shot noise dominates and SNR is about $\sqrt{\mu_e}$: 4× the signal only doubles the SNR.
- In dark areas read noise dominates, which is why binning and high conversion gain help in low light.

## 4. Photon transfer curve (PTC)

Capture flat fields at several exposures and plot variance against mean:

- The slope gives the system gain $K$.
- The intercept gives the read noise.
- The knee marks full well.

This is the core of the EMVA 1288 method.

## 5. Denoising overview

- **RAW domain**: temporal (multi-frame) and spatial; the noise model is most accurate here.
- **YUV domain**: luma and chroma handled separately; chroma usually gets stronger denoising.
- Strength is usually interpolated by gain (ISO). Too much removes texture and gives a smeared look.

## Further reading

- EMVA 1288 Standard for Characterization of Image Sensors and Cameras
- Foi et al., *Practical Poissonian-Gaussian noise modeling and fitting for single-image raw-data*

---

[← Previous: 03 Sensor Timing](../03_Sensor_Timing/README.md) | [Contents](../README.md) | [Next: 05 Sensor Interface →](../05_Sensor_Interface/README.md)
