**English** | [简体中文](../../zh-CN/08_3A_Algorithms/README.md) | [한국어](../../ko-KR/08_3A_Algorithms/README.md)

# 08 3A Algorithms

3A is **auto exposure (AE)**, **auto white balance (AWB)** and **auto focus (AF)**. Together they decide whether the image is bright enough, has the right colors, and is in focus.

## 1. Auto exposure (AE)

**Goal**: reach a target brightness while balancing noise and motion blur.

- **Metering**: average, center-weighted, spot, face priority.
- **Target**: often based on 18% gray, adjusted per scene (backlight, night).
- **Exposure split**: total exposure = exposure time × analog gain × digital gain. Raise exposure time first (least noise), then analog gain once frame rate or motion blur limits it, and digital gain last.
- **Convergence**: damping or stepping prevents oscillation; converge fast on scene changes and hold still when stable (dead zone).
- **Anti-flicker**: under 50 / 60 Hz lighting, use multiples of 10 ms / 8.33 ms.

## 2. Auto white balance (AWB)

**Goal**: make white objects look white under any light.

- **Gray world**: assumes the scene averages to gray. Simple, but fails on large single-color scenes.
- **White patch**: assumes the brightest region is white.
- **Color temperature curve**: calibrate gray card positions for illuminants (A, TL84, D50, D65...) in the R/G-B/G plane to form a Planckian locus, then estimate the light from gray points near the curve.
- **Improvements**: skin tone, scene detection, mixed-light weighting, AI illuminant estimation.
- **Output**: R and B gains plus correlated color temperature (CCT). CCT also drives CCM and LSC interpolation.

## 3. Auto focus (AF)

| Method | Principle | Notes |
|---|---|---|
| CDAF (contrast detect) | Move the lens to the contrast peak | Accurate, but hunts back and forth; slower |
| PDAF (phase detect) | Phase difference from masked or dual pixels | Estimates direction and distance in one shot; fast |
| Laser / ToF assist | Measures distance directly | Helps in low light and low texture |
| Hybrid | PDAF coarse + CDAF fine | Mainstream in phones |

- **Contrast metrics**: Sobel, Laplacian, Tenengrad and other high-frequency energy measures.
- **Actuator**: VCM (voice coil motor) is most common; mind hysteresis and settling time.

## 4. How the three interact

- AE affects how much the AWB statistics can be trusted (drop over- and under-exposed blocks).
- The color temperature from AWB drives CCM and LSC interpolation.
- AF statistics are only reliable after AE settles.

## Further reading

- G. D. Finlayson et al., papers on color constancy
- The 3A state machine in the Android Camera2 API documentation

---

[← Previous: 07 ISP Pipeline](../07_ISP_Pipeline/README.md) | [Contents](../README.md) | [Next: 09 HDR (High Dynamic Range) →](../09_HDR/README.md)
