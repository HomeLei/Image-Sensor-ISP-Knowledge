**English** | [简体中文](../../zh-CN/11_ISP_Tuning/README.md) | [한국어](../../ko-KR/11_ISP_Tuning/README.md)

# 11 ISP Tuning

ISP tuning is the engineering work of making the algorithm parameters look good in every scene. It has two stages: **calibration** and **tuning**.

## 1. Workflow

```mermaid
flowchart TD
    A[Set up: light booth / charts / sphere] --> B[Basic calibration]
    B --> C[Tune by ISO and color temperature]
    C --> D[Objective tests]
    D --> E[Real-scene subjective review]
    E -->|Issues found| C
    E --> F[Freeze version and regression test]
```

## 2. Basic calibration

| Item | Method | Output |
|---|---|---|
| Black level | Cover the lens; capture dark frames across gains and temperatures | Per-channel BLC |
| Defect pixels | Find outliers in dark and bright fields | Static defect table |
| Lens shading | Integrating sphere or flat light, per color temperature | LSC grid gain tables |
| AWB | Gray card under several illuminants | CCT curve, gray zone |
| CCM | 24-patch chart under several illuminants, minimize ΔE | 3×3 matrix per CCT |
| Noise | Gray chart at each ISO | Noise model $K$, $\sigma_r$ |
| Gamma | From the style and display target | Tone curve |

## 3. Tuning by condition

- **By gain (ISO)**: denoising, sharpening and chroma NR change with gain; set nodes at 1x, 2x, 4x, 8x, 16x... and interpolate.
- **By color temperature**: CCM, LSC and saturation interpolate by CCT.
- **By scene**: night, backlight, portrait and so on can have their own parameter sets.

## 4. Symptoms and where to look

| Symptom | Likely cause | Adjust |
|---|---|---|
| Washed out, shadows not black | Black level too low, gamma too bright in shadows | BLC, gamma |
| Dark or tinted corners | LSC table does not match CCT | LSC |
| Color cast | Wrong AWB or inaccurate CCM | AWB, CCM |
| Too noisy | Weak denoising | RAW NR, YUV NR |
| Smeared, lost detail | Denoising too strong | Less NR, balance with sharpening |
| Halos, harsh grain | Too much sharpening | Sharpen |
| Clipped highlights, black shadows | Wrong AE target, not enough DR | AE, tone mapping, HDR |

## 5. Practical advice

- Change one kind of parameter at a time and keep before/after images.
- Keep a fixed scene library and a regression process, so fixing one scene does not break another.
- Record the version, module batch and test conditions with every tuning result.

---

[← Previous: 10 Image Quality](../10_Image_Quality/README.md) | [Contents](../README.md) | [Next: 12 AI ISP →](../12_AI_ISP/README.md)
