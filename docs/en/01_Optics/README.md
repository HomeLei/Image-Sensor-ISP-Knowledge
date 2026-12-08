**English** | [简体中文](../../zh-CN/01_Optics/README.md) | [한국어](../../ko-KR/01_Optics/README.md)

# 01 Optics

The lens decides how much light reaches the sensor, how sharp it is, and where it lands. Optics comes before everything the sensor and ISP do.

## 1. Basic parameters

| Parameter | Meaning | Formula / note |
|---|---|---|
| Focal length $f$ | Distance from the principal point to the focal point | Longer focal length, narrower view |
| F-number $N$ | Focal length over entrance pupil diameter | $N = f / D$; each $\sqrt{2}\times$ step halves the light |
| Field of view | Angle the camera sees | $\mathrm{FOV} = 2\arctan\left(\dfrac{d}{2f}\right)$, $d$ is the sensor size in that direction |
| Depth of field | Range of distances that look sharp | Grows with smaller aperture, shorter focal length, longer subject distance |
| Image circle | Area the lens can cover | Must be larger than the sensor diagonal |

## 2. Diffraction and resolution

- The diffraction-limited Airy disk diameter is about $2.44\,\lambda N$. At $\lambda = 550\,\text{nm}$ and $N = 2.0$ it is about $2.7\,\mu\text{m}$.
- Once the Airy disk is close to or larger than the pixel, smaller pixels no longer add resolution.
- Lens resolving power is described by the **MTF (Modulation Transfer Function)**: contrast kept versus spatial frequency (lp/mm).

## 3. Aberrations

- **Spherical aberration**: rays through different zones focus at different points; the image looks soft.
- **Coma, astigmatism, field curvature**: main causes of soft corners.
- **Distortion**: barrel or pincushion; the ISP can correct it with geometric correction (LDC).
- **Chromatic aberration**: different wavelengths focus differently, giving purple or green fringes on high-contrast edges.

## 4. Matching the lens to the sensor

- **CRA (chief ray angle) matching**: the lens CRA curve must match the sensor microlens design, or the corners lose brightness and shift color (color shading).
- **Relative illumination / vignetting**: edges are naturally darker than the center (roughly $\cos^4\theta$). The ISP LSC block compensates.
- **IR-cut filter**: silicon responds to near infrared, so light above about 650 nm is blocked; otherwise colors turn red. Day/night cameras switch the filter.
- **Flare and ghosts**: strong light reflecting between lens elements; depends on coatings and mechanical design.

## 5. Summary

- The F-number sets how much light gets in, MTF and aberrations set sharpness, and focal length with sensor size sets coverage.
- Vignetting, color shading and distortion are mostly corrected in the ISP, using calibration data (see [11 ISP Tuning](../11_ISP_Tuning/README.md)).

## Further reading

- Eugene Hecht, *Optics*
- Warren J. Smith, *Modern Optical Engineering*

---

[Contents](../README.md) | [Next: 02 Image Sensor →](../02_Image_Sensor/README.md)
