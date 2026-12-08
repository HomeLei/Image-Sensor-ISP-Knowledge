**English** | [简体中文](../../zh-CN/02_Image_Sensor/README.md) | [한국어](../../ko-KR/02_Image_Sensor/README.md)

# 02 Image Sensor

An image sensor turns photons into electrons and then into digital values. This chapter covers the structure and key figures of a CMOS sensor.

## 1. CCD vs CMOS

| Item | CCD | CMOS |
|---|---|---|
| Readout | Charge shifted out through the array | Amplified in each pixel, read row by row |
| Integration | Low; needs external circuits | High; ADC and timing on chip |
| Power and speed | Higher power, slower | Lower power, faster |
| Today | Some scientific and industrial uses | Dominant in phones, automotive, security |

## 2. Pixel structure

- **Photodiode (PD)**: absorbs photons and produces electrons.
- **4T pixel**: transfer gate (TX), reset (RST), source follower (SF) and row select (SEL), used with **CDS (correlated double sampling)** to remove reset noise.
- **FD (floating diffusion)**: turns charge into voltage. Conversion gain is in µV/e⁻.

## 3. Process structures

- **FSI (front-side illumination)**: metal wiring sits above the photodiode, which hurts small pixels.
- **BSI (back-side illumination)**: the wafer is flipped so light enters from the back; much higher quantum efficiency.
- **Stacked**: the pixel layer and logic layer are made separately and bonded, allowing on-chip DRAM and faster ADCs.

## 4. Color filter arrays (CFA)

- **Bayer (RGGB / GRBG / GBRG / BGGR)**: the most common; 50% green, matching the eye's higher green sensitivity.
- **Quad Bayer / Tetracell**: 2×2 same-color pixels. Binning in low light for better SNR, remosaic in bright light for full resolution.
- **RGBW / RCCB / RCCC**: higher sensitivity; common in automotive and security.
- **Microlens**: focuses light onto the photosensitive area to raise effective fill factor.

## 5. Key figures

| Figure | Notes |
|---|---|
| Pixel pitch | Usually 0.6 µm to 3 µm; larger pixels collect more light |
| Quantum efficiency (QE) | Fraction of photons converted to electrons, wavelength dependent |
| Full well capacity (FWC) | Maximum electrons a pixel holds |
| Read noise | Temporal noise in the dark, in e⁻ |
| Dynamic range | $\mathrm{DR} = 20\log_{10}\left(\dfrac{\mathrm{FWC}}{\sigma_{\text{read}}}\right)$ dB |
| ADC bit depth | Usually 10, 12 or 14 bit |
| Dark current | Electrons generated without light; roughly doubles every 6-8 °C |

## 6. Summary

Choosing a sensor is a trade-off between resolution, pixel size, sensitivity, dynamic range, frame rate, power and cost. The optical format (for example 1/2.8") drives the lens choice; pixel size drives low-light performance.

## Further reading

- Junichi Nakamura (Ed.), *Image Sensors and Signal Processing for Digital Still Cameras*
- EMVA 1288 standard (sensor characterization)

---

[← Previous: 01 Optics](../01_Optics/README.md) | [Contents](../README.md) | [Next: 03 Sensor Timing →](../03_Sensor_Timing/README.md)
