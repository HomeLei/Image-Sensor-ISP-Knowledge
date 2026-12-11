**English** | [简体中文](../../zh-CN/01_Optics/README.md) | [한국어](../../ko-KR/01_Optics/README.md)

# 01 Optics

The lens decides how much light reaches each pixel, how sharp the image is before sampling, which scene angle lands on which pixel, and at what angle the light arrives. Every later chapter builds on these quantities: the sensor converts the light (02), the timing sets the exposure (03), the noise depends on the photon count (04), and the ISP corrects shading and distortion (07, 11). This chapter derives the optical quantities a sensor or ISP engineer needs, states the conditions under which each formula holds, and provides five calculators and Python code that follow the same equations.

> **Learning goals**
>
> - Compute focal length, field of view, image distance and intrinsics from the sensor geometry, including finite object distances, crops, binning and resizing.
> - Tell apart the nominal, working and NA-equivalent F-numbers, the F-number and the T-stop, and object-side depth of field and image-side depth of focus.
> - Describe the Airy pattern, PSF, LSF, OTF and MTF exactly, and combine optical and pixel-aperture MTF.
> - Use $Q=\lambda N_w/p$ to reason about sampling and aliasing without the common over-generalisations.
> - Apply the forward distortion models, the camera intrinsics and their coordinate conventions correctly.
> - Compare lens and sensor CRA tables, judge relative illumination against an ideal reference, and integrate a spectral chain in the right units.

> **How numbers are labelled in this chapter**
>
> - **Theory**: a result of this chapter's equations with example parameters.
> - **Ideal model**: the result rests on an idealisation (thin lens, no aberrations, small aperture, uniform pixel response, monochromatic light). A real lens differs systematically.
> - **Vendor parameter**: a value that must come from the lens or sensor supplier (CRA tables, IR-cut edge, $n_\text{eff}$, transmittance). The chapter gives no default.
> - **Project rule**: a convention of this project (the circle of confusion must be entered, sensor size is never derived from the optical format, the optical/mechanical vignetting terms, the calculators' status rules).
> - **Concept**: a schematic drawing.
> - There is no measured data in this chapter. All parameters are example values and describe no real lens or sensor.

## Technical route

The topics follow the path of the light:

```mermaid
flowchart LR
  A["Object space<br/>01.1 imaging"] --> B["Lens geometry<br/>01.2 FOV, 01.3 aperture"]
  B --> C["Focus<br/>01.4 DoF"]
  B --> D["Image quality<br/>01.5 Airy, 01.6 MTF, 01.8 aberrations"]
  D --> E["Sampling<br/>01.7 Nyquist, Q"]
  B --> F["Geometry of the image<br/>01.9 distortion, intrinsics"]
  B --> G["Light at the pixel<br/>01.10 CRA, RI, 01.11 spectrum"]
  E --> H["01.12 Lens and sensor matching"]
  F --> H
  G --> H
  C --> H
```

Suggested order: 01.1 → 01.2 → 01.3 → 01.4 for geometry and exposure; 01.5 → 01.6 → 01.7 for resolution and sampling; 01.8 → 01.9 → 01.10 → 01.11 for image defects, geometry models and light at the pixel; 01.12 puts everything together.

## Topics

| No. | Topic | What it answers |
|---|---|---|
| 01.1 | [Imaging Optics Fundamentals](01_Imaging_Optics_Fundamentals.md) | Thin and thick lens, principal planes, stop and pupils, chief and marginal rays, focus extension |
| 01.2 | [Sensor Format, Focal Length and Field of View](02_Sensor_Format_Focal_Length_FOV.md) | Active area, optical format, crop → binning → resize, rectilinear and fisheye FOV, finite conjugates, off-centre ROI |
| 01.3 | [Aperture, F-number, T-stop and Image Irradiance](03_Aperture_F_Number_T_Stop.md) | Three F-numbers, exit pupil, camera equation, T-stop and its comparison conditions |
| 01.4 | [Focus and Depth of Field](04_Focus_and_Depth_of_Field.md) | Circle of confusion, exact near/far limits, hyperfocal distance, image-side depth of focus |
| 01.5 | [Diffraction and the Airy Disk](05_Diffraction_and_Airy_Disk.md) | Amplitude, intensity and unit-integral PSF, first dark ring, FWHM, encircled energy |
| 01.6 | [PSF, LSF and MTF](06_PSF_LSF_MTF.md) | PSF → OTF → MTF, LSF and ESF, diffraction MTF, pixel-aperture MTF, cascading |
| 01.7 | [Spatial Sampling, Nyquist and Aliasing](07_Sampling_Nyquist_Aliasing.md) | Nyquist, alias frequency, 2-D Nyquist zones, Bayer lattices, $Q$ and what $Q\ge2$ means |
| 01.8 | [Aberrations and Stray Light](08_Aberrations_and_Stray_Light.md) | The five monochromatic aberrations, axial and lateral colour, field curvature, stray light |
| 01.9 | [Distortion and Camera Models](09_Distortion_and_Camera_Models.md) | Pinhole model, intrinsics under crop and resize, Brown–Conrady and Kannala–Brandt forward models |
| 01.10 | [CRA, Relative Illumination, Vignetting and Color Shading](10_CRA_Relative_Illumination_Shading.md) | Chief ray angle, cos⁴ reference, vignetting, CRA table comparison |
| 01.11 | [Spectral Response and Filters](11_Spectral_Response_and_Filters.md) | Energy versus photon spectra, spectral chain, QE double counting, IR-cut angle shift |
| 01.12 | [Lens and Sensor Matching](12_Lens_Sensor_Matching.md) | The matching checklist and its statuses, a complete example |

## Equations

Equation numbers are the same in all three languages.

| Equation | Meaning | Topic |
|---|---|---|
| (1.1)–(1.2) | Thin-lens equation and magnification; Newton form | 01.1 |
| (1.3)–(1.4) | Rectilinear FOV; focal length for a target FOV (infinite and finite object distance) | 01.2 |
| (1.5) | Active area from pixels and pitch; diagonal | 01.2 |
| (1.6)–(1.9) | F-number; working F-number with pupil magnification; NA-equivalent F-number; stops | 01.3 |
| (1.10) | Camera equation (aplanatic and planar-pupil forms) | 01.3 |
| (1.11) | T-stop | 01.3 |
| (1.12)–(1.15) | Hyperfocal distance and $h$; exact near/far limits and depth of field; the approximation; image-side depth of focus | 01.4 |
| (1.16)–(1.18) | Airy intensity and unit-integral PSF; first dark ring and diameter; FWHM and first-ring energy | 01.5 |
| (1.19)–(1.21) | Diffraction MTF; pixel-aperture MTF; cascaded MTF | 01.6 |
| (1.22)–(1.24) | Sampling and Nyquist frequency; alias frequency; $Q$ | 01.7 |
| (1.25) | Pinhole camera model and intrinsics | 01.9 |
| (1.26) | Brown–Conrady distortion | 01.9 |
| (1.27) | cos⁴ reference (image side) | 01.10 |
| (1.28)–(1.29) | CRA geometry; CRA mismatch | 01.10 |
| (1.30) | Interference-filter angle shift | 01.11 |
| (1.31) | Spectral chain integral | 01.11 |

01.8 has no numbered equations (concept page).

## Figures

All figures are SVG files in `assets/01_Optics/`, generated by [optics_figures.py](../../../examples/python/optics_figures.py). Quantitative curves come from the `optics` package or from the numbered equations; labels inside the figures are in English for all three languages.

| Figure | Label | Content | Topic |
|---|---|---|---|
| 1-1 | Concept | Principal planes, focal points, focal length measured from H' | 01.1 |
| 1-2 | Concept | Aperture stop, entrance and exit pupils, chief and marginal rays | 01.1 |
| 1-3 | Theory | Focus extension $s_i-f$ versus object distance, $f=4$ mm | 01.1, 01.4 |
| 1-4 | Theory | Rectilinear FOV versus focal length; five projection functions | 01.2, 01.9 |
| 1-5 | Concept | F-number (geometry) versus T-stop (radiometry) | 01.3 |
| 1-6 | Concept | Blur circles of nearer and farther objects on the sensor | 01.4 |
| 1-7 | Theory | Exact near/far limits, hyperfocal distance, approximation ratio | 01.4 |
| 1-8 | Theory | Airy profile (amplitude and intensity) and 2-D pattern with a 1 µm grid | 01.5 |
| 1-9 | Theory | PSF, LSF and ESF of the ideal diffraction-limited lens | 01.6 |
| 1-10 | Theory | Diffraction MTF for three working F-numbers, pixel MTF, product | 01.6 |
| 1-11 | Theory | 700 cy/mm sampled at 1 µm is indistinguishable from 300 cy/mm | 01.7 |
| 1-12 | Theory | MTF at Nyquist versus pitch; 2-D Nyquist zones and the optical passband | 01.7 |
| 1-13 | Concept | Axial versus lateral colour | 01.8 |
| 1-14 | Concept | Field curvature and astigmatism | 01.8 |
| 1-15 | Theory | Barrel, pincushion and moustache grids (forward Brown model) | 01.9 |
| 1-16 | Theory | Radial map, monotonic limit and percentage distortion | 01.9 |
| 1-17 | Theory | Perspective stretch in an ideal rectilinear image | 01.9 |
| 1-18 | Theory | cos⁴ reference; illustrative two-circle mechanical vignetting | 01.10 |
| 1-19 | Theory + Concept | CRA tables at a common image height; microlens shift | 01.10 |
| 1-20 | Theory | Spectral chain with example curves | 01.11 |
| 1-21 | Theory | Interference filter feature shift for 0–15° | 01.11 |
| 1-22 | Concept | Matching checklist flow (diagram in 01.12) | 01.12 |

## Calculators and Python examples

The five calculators on the pages and the Python package compute the same equations. The JavaScript core and the Python package are compared on the same test vectors; the page calculators only read inputs, call the core and draw its results.

| Calculator | Page | What it computes |
|---|---|---|
| A Geometry, FOV and intrinsics | [01.2](02_Sensor_Format_Focal_Length_FOV.md#calculator) | Active area, crop/binning/resize, FOV, focal length for a target FOV, $f_x$, intrinsics under crop and scale |
| B Depth of field | [01.4](04_Focus_and_Depth_of_Field.md#calculator) | Exact near/far limits, hyperfocal distance, $N_w$, depth of focus |
| C Diffraction, MTF and sampling | [01.7](07_Sampling_Nyquist_Aliasing.md#calculator) | Airy quantities, cutoff, Nyquist, $Q$, optical/pixel/product MTF, alias frequencies |
| E Distortion (forward only) | [01.9](09_Distortion_and_Camera_Models.md#calculator) | Brown–Conrady and Kannala–Brandt forward mapping, curve, grid, monotonic check |
| F Matching checklist | [01.12](12_Lens_Sensor_Matching.md#calculator) | Image circle, FOV, sampling, MTF at Nyquist, CRA, cos⁴ reference, focus, axial irradiance |

Python:

- Package: [optics](../../../examples/python/optics/__init__.py) (standard library only). Every function returns `{"v": …, "notes": […], "invalid": […], "label": "theory"}`; a value that cannot be computed is `null`/`None`, never NaN.
- Examples by topic: FOV forward and inverse, finite conjugates and off-centre ROI (01.2); thin lens and focus extension (01.1); working F-number (01.3); depth of field and hyperfocal distance (01.4); Airy quantities (01.5); optical and pixel MTF (01.6); $Q$ and aliasing (01.7); intrinsics scaling, Brown–Conrady and Kannala–Brandt (01.9); CRA comparison (01.10); spectral integration (01.11); the full checklist (01.12).
- Every Python block that starts with `# Run from examples/python` runs as shown from the `examples/python` folder, and the text block after it is its real output. Blocks without that line are formula snippets or pseudocode and are not meant to be run.

```bash
cd examples/python
python -c "from optics import calculate; print(calculate('geometry', {'f_mm': 4, 'width_mm': 4, 'height_mm': 3})['v']['hfov_deg'])"
```

To regenerate the figures, install the separate figure requirements (`requirements-figures.txt`: NumPy and Matplotlib with pinned versions) and run `python optics_figures.py` from `examples/python`. The calculators and the site build do not need them.

## Concepts that are often mixed up

| Pair | Difference | Page |
|---|---|---|
| Focal length / principal plane / working distance | $f$ is measured from the rear principal plane; object distance from the front principal plane; the mechanical working distance from the lens front is a third number | 01.1, 01.2 |
| Principal plane / principal point | Optics: the plane H, H'. Camera model: the pixel $(c_x,c_y)$ where the optical axis meets the image | 01.1, 01.9 |
| Entrance / exit pupil | Images of the same stop seen from object space and from image space | 01.1, 01.3 |
| Nominal / working / NA-equivalent F-number | $f/D_\text{EP}$; $N(1+\lvert m\rvert/m_p)$; $1/(2\,\mathrm{NA}')$ | 01.3 |
| F-number / T-stop | Geometry (depth of field, diffraction) versus transmitted light (exposure) | 01.3 |
| Depth of field / depth of focus | Object-side distance range versus image-side focus tolerance | 01.4 |
| Airy radius / diameter | First dark ring radius $1.22\lambda N_w$; diameter $2.44\lambda N_w$ | 01.5 |
| PSF amplitude / peak-normalised / unit-integral | Three normalisations of the same pattern, with different units | 01.5 |
| LSF / OTF / MTF | Line response; Fourier transform of the PSF; its modulus | 01.6 |
| Optical MTF / pixel-aperture MTF | Lens blur versus the pixel's integration over its aperture | 01.6 |
| Pre-sampling transfer / discrete sampling | Linear shift-invariant blur versus spectrum replication (aliasing) | 01.6, 01.7 |
| Nyquist / cutoff | Sampling limit $1/(2p)$ versus optical limit $1/(\lambda N_w)$ | 01.7 |
| Physical size / optical format | Pixels × pitch versus a nominal tube-era name | 01.2 |
| Pitch / pixel aperture / output sample pitch | Native spacing; light-collecting width; spacing after binning and resizing | 01.2, 01.6 |
| Crop / binning / resize | Changes the area; changes the pitch and aperture; changes only the output sampling | 01.2 |
| Distortion / perspective | Lens departure from its projection versus the geometry of viewpoint | 01.9 |
| Forward / inverse distortion | Implemented mapping versus a solution that needs extra conditions | 01.9 |
| Principal point / optical centre | Image of the axis versus the lens's mechanical centre or image-circle centre | 01.9 |
| CRA / object field angle | Image-side chief ray angle versus the object-side angle that sets the FOV | 01.2, 01.10 |
| Optical / mechanical vignetting / pixel angular response | Clipping inside the lens; clipping by barrels and hoods; loss inside the pixel stack | 01.10 |
| Energy / photon spectrum; power / irradiance | W/nm versus photons/(s·nm); per detector versus per m² | 01.11 |
| QE / CFA double counting | Per-channel QE already contains the CFA | 01.11 |

## Relation to other chapters

- [02 Image Sensor](../02_Image_Sensor/README.md): pixel structure, microlenses, the meaning of QE. This chapter uses pitch, fill and QE as inputs.
- [03 Sensor Timing](../03_Sensor_Timing/README.md): exposure time and binning/skipping modes (03.6). This chapter covers their optical consequences (sampling pitch and phase).
- [04 Sensor Noise](../04_Sensor_Noise/README.md): the photon count that sets shot noise starts with the image irradiance of 01.3; lens shading correction multiplies noise (04.6).
- [07 ISP Pipeline](../07_ISP_Pipeline/README.md): lens shading correction and, if the platform has one, geometric correction.
- [10 Image Quality](../10_Image_Quality/README.md): measuring MTF (slanted edge), distortion and shading. This chapter gives the models, not the measurement procedures.
- [11 ISP Tuning](../11_ISP_Tuning/README.md): calibration of lens shading.

## Verification limits

- **No measurement.** Every number is an example parameter or a result of the ideal models. No lens or sensor of any vendor was measured.
- **Textbooks are cited bibliographically only.** Hecht, Born & Wolf, Goodman, Boreman, Smith, Ray and Kingslake were not read for this version; no equation or page number is taken from them. The depth-of-field formulas are derived in 01.4; a textbook source for them is still **[To verify: textbook DoF derivation]**.
- **Partly read:** the University of Arizona radiometry and image-quality lecture notes [S3-12], [S3-16] (text layer only), the SPIE excerpt on the diffraction MTF [S3-24], the Montana State lecture [S3-25].
- **Not used:** a claim that real lenses can exceed or fall below cos⁴ is only known from an abstract and is marked **[To verify]** in 01.10. No public sensor CRA specification was found, so no CRA value of any device is given.
- **Korean text:** the Korean pages have not been reviewed by a native-speaking optics or image-sensor engineer.

## References for the whole chapter

Each page lists only the sources it uses. The level says what was actually read: **text** (the relevant text was read), **partial** (only part, e.g. the text layer of a PDF), **bibliographic** (only the bibliographic record; no statement of the work is cited), **secondary** (encyclopaedia or review site, background only). Web pages were accessed on 2026-12-10.

Textbooks (bibliographic):

- [S1-01] E. Hecht, *Optics*, 5th ed., Pearson. ISBN 978-0-13-397722-6.
- [S1-02] M. Born, E. Wolf, *Principles of Optics*, 7th ed. (60th anniversary edition), Cambridge University Press, 2019. DOI [10.1017/9781108769914](https://doi.org/10.1017/9781108769914).
- [S1-03] J. W. Goodman, *Introduction to Fourier Optics*, 4th ed., Macmillan Learning, 2017. ISBN 978-1-319-11916-4.
- [S1-04] G. D. Boreman, *Modulation Transfer Function in Optical and Electro-Optical Systems*, SPIE Press, 2001. DOI [10.1117/3.419857](https://doi.org/10.1117/3.419857).
- [S1-05] W. J. Smith, *Modern Optical Engineering*, 4th ed., McGraw-Hill, 2008. ISBN 978-0-07-147687-4.
- [S1-06] S. F. Ray, *Applied Photographic Optics*, 3rd ed., Focal Press, 2002. DOI [10.4324/9780080499253](https://doi.org/10.4324/9780080499253).
- [S1-07] R. Kingslake, *Optics in Photography*, SPIE Press, 1992. DOI [10.1117/3.43160](https://doi.org/10.1117/3.43160).

Papers and software documentation:

- [S2-01] OpenCV 4.x, *Camera Calibration and 3D Reconstruction*. <https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html>. Checked against the source comments of `modules/calib3d/include/opencv2/calib3d.hpp` (4.x branch) because the documentation site refused automated access. Text.
- [S2-02] OpenCV 4.x, *Fisheye camera model*. <https://docs.opencv.org/4.x/db/d58/group__calib3d__fisheye.html>. Checked against the same source. Text.
- [S2-03] Z. Zhang, "A flexible new technique for camera calibration," *IEEE TPAMI* 22(11):1330–1334, 2000. DOI [10.1109/34.888718](https://doi.org/10.1109/34.888718). Bibliographic.
- [S2-04] J. Kannala, S. S. Brandt, "A generic camera model and calibration method for conventional, wide-angle, and fish-eye lenses," *IEEE TPAMI* 28(8):1335–1340, 2006. DOI [10.1109/TPAMI.2006.153](https://doi.org/10.1109/TPAMI.2006.153). Author's version §II read.
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses," *Photogrammetric Engineering* 32(3):444–462, 1966. Bibliographic (library record only).
- [S2-07] R. D. Fiete, "Image quality and λFN/p for remote sensing systems," *Optical Engineering* 38(7):1229–1240, 1999. DOI [10.1117/1.602169](https://doi.org/10.1117/1.602169). Bibliographic record and abstract.
- [S2-08] OpenCV 4.x Python tutorial *Camera Calibration* (source `py_calibration.markdown`). Text.

Vendor and university material:

- [S3-01] Edmund Optics, *Understanding Focal Length and Field of View*. <https://www.edmundoptics.com/knowledge-center/application-notes/imaging/understanding-focal-length-and-field-of-view/>. Text (read on the edmundoptics.eu regional copy).
- [S3-02] Edmund Optics, *System Throughput, f/#, and Numerical Aperture*. Text (regional copy).
- [S3-03] Edmund Optics, *The Airy Disk and Diffraction Limit*. Text (regional copy).
- [S3-04] Edmund Optics, *Depth of Field and Depth of Focus*. Text (regional copy).
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*. Text (regional copy).
- [S3-06] Edmund Optics, *Distortion*. Text (regional copy).
- [S3-07] Edmund Optics, *Sensor Relative Illumination, Roll-Off, and Vignetting*. Text (read on the edmundoptics.co.uk regional copy).
- [S3-08] Edmund Optics, *Imaging Electronics 101: Understanding Camera Sensors for Machine Vision Applications*. Text (regional copy); one outdated statement on microlenses is not used.
- [S3-09] Edmund Optics, *Telecentric Design Topics*. Text (regional copy).
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer* lecture notes, University of Arizona, 2019. Partial.
- [S3-13] Schneider-Kreuznach, *Lenses, lights, camera and action: Applying cinematography lessons to machine vision*. Text.
- [S3-14] University of Tennessee Phys222 *Resolving power*; KTH *Modulation transfer function* lecture notes. Text.
- [S3-15] Imatest, *Diffraction and optimum aperture*. <https://www.imatest.com/docs/diffraction-and-optimum-aperture/>. Text (one parenthetical definition of N on that page is inverted and is not used).
- [S3-16] R. Juergens, OPTI 517 *Image Quality* lecture notes, University of Arizona. Partial.
- [S3-17] Opticks documentation, *Static Contributors to the MTF: Detector*. <https://opticks.readthedocs.io/en/latest/models/sharpness/sharpness_pt2_det.html>. Text.
- [S3-18] Andover Corporation, *Optical Bandpass Filters Fundamentals*. <https://andovercorp.com/optical-bandpass-filters-fundamentals/>. Text.
- [S3-19] Thorlabs FDS100 silicon photodiode specification sheet (copy hosted by a university laboratory). Text; one device, a vendor parameter.
- [S3-20] Shimadzu UV-Vis FAQ on the silicon detector range; PVEducation, *General properties of silicon*. Text.
- [S3-21] IDEX Health & Science (Semrock), *Filter Spectra at Non-normal Angles of Incidence*. Text (qualitative).
- [S3-22] Alluxa, *Specifying hard coated filters*. Text (qualitative).
- [S3-24] SPIE excerpt of [S1-04], *Diffraction MTF*. Partial.
- [S3-25] J. A. Shaw, EELE582 *Optical System Design – MTF*, Montana State University. Partial.
- [S3-26] Alluxa, *Angle of Incidence (AOI) and Polarization*. <https://alluxa.com/optical-filter-specs/angle-of-incidence-aoi-and-polarization/>. Text.

Background only:

- [S4-01] R. Butler, "Making sensor sizes less misleading," DPReview, 2022-07-28. Secondary.
- [S4-02] Wikipedia, *Anti-aliasing filter*. Secondary.
- [S4-04] P. Bourke, *Fisheye types*. Secondary.

Standards:

- [S5-01] ISO 12233:2024, *Digital cameras — Resolution and spatial frequency responses*, edition 5. Catalogue entry only.

---

[← Previous: Contents](../README.md) | [Contents](../README.md) | [Next: 01.1 Imaging Optics Fundamentals →](01_Imaging_Optics_Fundamentals.md)
