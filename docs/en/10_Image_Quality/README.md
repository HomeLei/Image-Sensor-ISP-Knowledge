**English** | [简体中文](../../zh-CN/10_Image_Quality/README.md) | [한국어](../../ko-KR/10_Image_Quality/README.md)

# 10 Image Quality

Image quality evaluation has two halves: **objective** (instruments, charts, software) and **subjective** (people comparing and scoring). You need both.

## 1. Main objective metrics

| Aspect | Metric | Chart / method |
|---|---|---|
| Sharpness | MTF50, MTF30 | Slanted edge (ISO 12233 eSFR) |
| Noise | SNR, visual noise | Gray patches, ISO 15739 |
| Color | ΔE00, saturation | 24-patch ColorChecker |
| White balance | Gray patch ΔC, R/G, B/G | Gray card under several illuminants |
| Dynamic range | Usable gray range (dB, EV) | Transmissive step chart |
| Texture | Texture MTF | Dead leaves chart |
| Distortion | TV distortion, SMIA distortion | Dot grid or checkerboard |
| Shading | Luma and color uniformity | Uniform light / integrating sphere |
| Flare | Ghost and veiling glare | Point light scan |

## 2. Key concepts

- **MTF50**: spatial frequency where contrast drops to 50%, in cy/px or LW/PH.
- **Oversharpening**: MTF peaks clearly above 1 in the mid frequencies; seen as halos.
- **ΔE00**: CIEDE2000 color difference. Below about 3 is hard to see.
- **Texture vs noise**: heavy denoising makes noise numbers look good while texture MTF falls and the image looks painted.

## 3. Standards

- **ISO 12233**: resolution and SFR
- **ISO 15739**: noise
- **ISO 14524**: OECF
- **IEEE P1858 (CPIQ)**: phone camera image quality
- **IEEE P2020**: automotive camera image quality
- **EMVA 1288**: sensor and camera performance

## 4. Lab setup

- Light booth with adjustable CCT and illuminance (D65, TL84, A, CWF...)
- Illuminance from bright (over 1000 lux) to dark (under 1 lux)
- Tools: Imatest, DxO Analyzer and similar; slanted-edge MTF is also easy to write in Python

## 5. Subjective evaluation

- Real scenes: portraits, night, backlight, high contrast, motion.
- Score against competitors or the previous product: skin tone, noise texture, detail, sharpness, color style.
- Trace subjective findings back to objective metrics, then tune (see [11 ISP Tuning](../11_ISP_Tuning/README.md)).

---

[← Previous: 09 HDR (High Dynamic Range)](../09_HDR/README.md) | [Contents](../README.md) | [Next: 11 ISP Tuning →](../11_ISP_Tuning/README.md)
