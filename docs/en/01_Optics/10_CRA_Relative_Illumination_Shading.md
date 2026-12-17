**English** | [简体中文](../../zh-CN/01_Optics/10_CRA_Relative_Illumination_Shading.md) | [한국어](../../ko-KR/01_Optics/10_CRA_Relative_Illumination_Shading.md)

# 01.10 CRA, Relative Illumination, Vignetting and Color Shading

## 1. Overview

Images are darker towards the corners, and the darkening often differs by colour. Several mechanisms contribute: the geometry of oblique light (the cos⁴ reference), clipping of the light bundle inside and in front of the lens (vignetting), and the loss inside the pixel stack when light arrives at a steep angle (pixel vignetting, set by the chief ray angle, CRA). This page defines the chief ray and the CRA, separates the shading mechanisms, builds the mathematical model that connects them to a per-pixel RAW response, and shows how lens and sensor CRA tables are compared. Lens shading correction (LSC) in the ISP, and its effect on noise, are introduced here and detailed in chapters 04, 07 and 11.

> **Learning goals**
>
> - Distinguish the chief ray from the rim ray and the marginal ray, and the image-side CRA from the object-side field angle.
> - Derive the cos⁴ law from its four geometric factors and state the conditions under which it applies.
> - Separate optical vignetting, mechanical vignetting, the cos⁴ roll-off and pixel angular response (pixel vignetting).
> - Distinguish the lens's relative illumination (RI) from a camera module's measured RAW relative response.
> - Compare a lens CRA table with a sensor CRA table at common image heights, with coverage and status.
> - State the known limitations of CRA matching and read vendor CRA-matching guidance (STMicroelectronics AN6472) for what it is: product-specific, not a universal tolerance.
> - Write the lens shading correction (LSC) gain model and predict its effect on noise and SNR using the Poisson-Gaussian model of 04.6.

## 2. Chief Ray Angle

**Chief ray and rim ray.** For an off-axis object point, the *chief ray* passes through the centre of the aperture stop; on the image side it appears to come from the centre of the exit pupil (01.1, 01.3) and defines where the image point and the local cone of light are centred. The *rim rays* from the same object point graze the edge of the aperture stop on either side of the chief ray; the cone between them is the full light bundle that forms that image point. (This project reserves **marginal ray** for the edge ray of the *axial* object point, the ray that sets the working F-number $N_w$ in 01.3 — see §4; the off-axis equivalent is the rim ray, following the usage already established in Figure 1-2 of 01.3.) Even under the assumption that the exit pupil's size and shape do not change with field — the same assumption §4 uses for the cos⁴ law — the rim-ray half-angle is not in general exactly equal to the axial marginal-ray half-angle: the off-axis bundle is itself foreshortened and its distance to the pupil grows as $1/\cos\theta'$ (the same geometry behind eq. 1.32), so the real off-axis cone is asymmetric rather than a simple copy of the axial one. To the same leading order used throughout this derivation, its half-angle is comparable in magnitude to the axial one, and $N_w$ is used in Figure 1-22(a) only as that order-of-magnitude estimate of the bundle width, not as an exact value; a real lens with field-dependent vignetting (§5) narrows the off-axis bundle further. Figure 1-22(a) shows the chief ray and the two rim rays, and the bundle they bound.

The chief ray's angle with the axis at the sensor is the **CRA** $\theta'$. From similar triangles with the exit pupil at axial distance $z_\text{XP}$ from the sensor (01.3):

$$\tan\theta'(h)\approx\frac{h}{z_\text{XP}}\tag{1.28}$$

with image height $h$ (mm, measured from the axis). Figure 1-22(b) plots (1.28) for two exit-pupil distances: a smaller $z_\text{XP}$ (common in compact lenses, where the stop sits close to the sensor) gives a steeper CRA growth with height than a larger one.

- **CRA versus field angle.** The object-side field angle $\theta$ decides the FOV (01.2); the image-side CRA $\theta'$ decides the angle at which the chief ray — and, approximately, the centre of the whole bundle — reaches the pixels. They are equal only for a thin lens with the stop at the lens. Compact phone lenses typically place the exit pupil close to the sensor, so the CRA at the corners is large.
- An image-side telecentric lens has its exit pupil at infinity and CRA = 0 for every image height [S3-09].
- (1.28) ignores pupil aberrations. Real CRA curves are often non-linear and may fall again near the edge, so the calculators accept tables rather than a single $z_\text{XP}$.
- The rim-ray half-angle (comparable in magnitude, to leading order, to the axial marginal-ray half-angle set by $N_w$, not by $h$ — see the caveat above) determines how wide the bundle around the chief ray is; it reappears in §4 as the condition for the cos⁴ reference, and in §3 as the angular range the pixel stack must accept.

![Figure 1-22. Chief ray, rim ray and CRA vs exit-pupil distance](../../../assets/01_Optics/fig1-22_chief_marginal_ray.svg)

*Figure 1-22. (a) Concept, not to scale: the chief ray (through the centre of the stop) and the two rim rays (through its edge) from an off-axis object point, converging on one image point at height $h$; dashed lines extend the chief ray back through the rear lens group to the exit pupil, the virtual image of the stop through which the bundle appears to pass (01.3). (b) Theory: CRA from (1.28) for two example exit-pupil distances, $z_\text{XP}=3$ and $6$ mm; smaller $z_\text{XP}$ gives larger CRA at the same height. Both panels use illustrative numbers, not a real lens. Generated by `examples/python/optics_figures.py`.*

## 3. Sensor Angular Response

A CMOS pixel is not a bare photodiode: light first crosses a microlens, then a colour-filter-array (CFA) element (or no filter, for a monochrome sensor), then a light-guide/metal stack, before reaching the photodiode (02; 01.11 covers the CFA's spectral role). Figure 1-23(a) shows this stack schematically. Many image sensors — particularly those intended for compact modules or steep-CRA lenses — build in a microlens shift as a design response to CRA: near the array edges, the microlens (and on many such sensors the CFA element too) is shifted towards the array centre relative to the photodiode beneath it, by an amount that grows with image height. Where a sensor does this, the shift defines that sensor's **design CRA curve** (**vendor parameter**): the angle at which the stack is built to accept the chief ray at each height. This is a design choice tied to the expected CRA range and stack geometry, not a feature every sensor must have — a sensor intended mainly for low-CRA or telecentric optics may use little or no shift.

Because of this geometry, the pixel's **angular response** — the fraction of incident light that reaches the photodiode as a function of the angle of incidence at that pixel — is not uniform: it peaks near the design CRA for that pixel and falls off as the incidence angle departs from it, in either direction. Figure 1-23(b) shows this schematically with a single illustrative functional form,

$$A(\Delta\theta)\approx\exp\!\left[-\left(\frac{\Delta\theta}{\Delta\theta_c}\right)^{2}\right]\tag{1.33}$$

where $\Delta\theta$ is the angle measured from the pixel's design CRA and $\Delta\theta_c$ is an illustrative acceptance half-width. **(1.33) is a schematic shape chosen for this page, not a vendor-measured curve or a closed-form physical law** — real pixel angular response depends on the stack's optical design (microlens shape and offset, stack height, metal-grid aperture, photodiode geometry) and is normally supplied by the sensor vendor as a measured table **[To verify]**.

- If the actual chief ray at a pixel (set by the lens) equals that pixel's design CRA, $\Delta\theta=0$ and the pixel is at its angular-response peak: this is the **CRA-matched** condition used throughout §6.
- If it differs — because the lens CRA curve does not equal the sensor's design CRA curve — $\Delta\theta\ne0$ at that height and the pixel operates off its peak: part of the chief ray's light misses the photodiode or crosses into a neighbouring pixel (optical crosstalk). This loss is **pixel vignetting**, already named in the vignetting table of §5, and it is the mechanism that §6 (CRA matching) and §8 (mathematical model) quantify.
- The angular response in general depends on wavelength and on which CFA colour sits under the microlens (§7): the same $\Delta\theta$ can give a different loss in the red, green and blue channels, which is the origin of **colour shading**, not just luminance shading.
- The angular *range* the stack must accept is bounded by the marginal-ray half-angle of §4 (set by $N_w$): a faster lens (smaller $N$) spreads the bundle around the chief ray over a wider angular range at the pixel, so the acceptance curve is effectively convolved with that range. This page does not model that convolution; it is a refinement of (1.33), stated here only as a boundary condition **[To verify]**.

![Figure 1-23. CMOS pixel optical stack and angular response](../../../assets/01_Optics/fig1-23_pixel_stack_angular_response.svg)

*Figure 1-23. (a) Concept, not to scale: a simplified, generic pixel-stack schematic (microlens, CFA element, light guide, photodiode) at the array centre (no shift) and near the edge (microlens and CFA shifted towards the centre to accept the chief ray at the sensor's design CRA for that height); the layer order and spacing are illustrative only and do not represent the actual cross-section of any specific front-side-illuminated (FSI) or back-side-illuminated (BSI) sensor, whose stack heights and metal/light-guide placement differ by generation and process. (b) Theory: the illustrative acceptance model (1.33) with $\Delta\theta_c=15$°, centred on $\Delta\theta=0$ (the pixel's own design CRA); this shape is chosen for illustration and is not a measurement. Generated by `examples/python/optics_figures.py`.*

## 4. Relative Illumination

$$\frac{E'(\theta')}{E'(0)}=\cos^4\theta'\tag{1.27}$$

**Derivation.** With the lens's exit pupil treated as a small, flat area element at axial distance $z_\text{XP}$ from the sensor (Figure 1-24(b)), four factors multiply as the image point moves off axis to CRA $\theta'$:

$$
\frac{E'(\theta')}{E'(0)}=
\underbrace{\cos\theta'}_{\substack{\text{pupil foreshortened}\\\text{as seen from the image point}}}\;\cdot\;
\underbrace{\cos^2\theta'}_{\substack{\text{distance to the pupil grows}\\\text{as }1/\cos\theta',\text{ inverse-square law}}}\;\cdot\;
\underbrace{\cos\theta'}_{\substack{\text{Lambert's cosine law}\\\text{at the sensor surface}}}
=\cos^4\theta'
\tag{1.32}
$$

Assumptions, all visible in Figure 1-24(b): no vignetting (the full pupil is unobstructed at every field point); a small aperture, so the exit pupil can be treated as a point-like area element rather than integrated over its extent (quantified below); a Lambertian object; no pupil aberrations; exit pupil shape and size independent of field [S3-07], [S3-12].

**How small is "small aperture"?** The approximation requires the marginal-ray half-angle (the axial edge ray set by the working F-number $N_w$, 01.3 eq. 1.7; §2 shows the off-axis rim-ray half-angle is only comparable in magnitude to it, not exactly equal, even under the field-independent-pupil assumption used above) to stay well under the CRA itself, so that every ray in the bundle sees nearly the same obliquity $\theta'$. Figure 1-24(a) plots this half-angle against $N_w$ using the **paraxial** relation $\tan u\approx 1/(2N_w)$ — the same approximation behind the paraxial branch of the irradiance formula in 01.3 (eq. 1.10) — not the exact, sine-based $N_\text{NA}=1/(2\,\mathrm{NA}')$ of 01.3 eq. 1.8. $N_w$ is itself a first-order (paraxial) quantity, so $\tan u\approx 1/(2N_w)$ is exact *given* that definition of $N_w$; what is approximate is $N_w$'s own description of the real ray cone, which degrades as the cone widens (fast lens, low $N_w$) or as aberrations grow — exactly the regime where 01.3 introduces the exact $N_\text{NA}$ instead. Within that paraxial regime, a slow lens ($N_w\gtrsim 4$) keeps the half-angle under a few degrees, comfortably satisfying the small-aperture assumption at moderate CRA; a fast lens at a large CRA stresses both that assumption and the paraxial description of $N_w$ itself. This page does not give a numeric breakdown threshold; that would need integrating (1.27) over the actual pupil, which is outside its scope **[To verify]**.

- (1.27) is a **theoretical reference curve** under these assumptions, **not a general upper or lower bound** for real lenses. Pupil aberrations can enlarge or tilt the effective exit pupil off axis, so a real lens may lie above or below it; a quantitative source for that statement is still **[To verify]**.
- An image-side telecentric lens does not have this fall-off [S3-09].
- 30° gives $\cos^430°=9/16=56.25$ %, consistent with the corner-illumination comparison in [S3-07].

**Relative illumination (RI)** is the measured or designed result of all effects together [S3-07]. Two normalisations exist: $\mathrm{RI}_0(h)=E'(h)/E'(0)$ (relative to the axis) and $\mathrm{RI}_\text{max}(h)=E'(h)/\max E'$. They differ when the maximum is not on the axis; the matching checklist uses $\mathrm{RI}_0$ only.

**Lens RI versus camera-module RAW relative response.** (1.27) and the RI above describe only the *lens*: the irradiance that would land on a flat, uniformly-responsive sensor plane. What a camera module actually outputs is a different, downstream quantity — the **RAW relative response** $\mathrm{RAW}_c(h)$ of §8 — which also includes the pixel's angular response of §3 (hence pixel vignetting and any CRA mismatch) and, for a colour sensor, is channel-dependent. A lens datasheet's RI curve and a module's measured RAW corner-to-centre ratio are therefore **not the same number**, even for the same lens: the module value is the lens RI multiplied by an additional, sensor-side factor that differs by colour channel (§8, eq. 1.34). In the idealized models of this page, that sensor-side factor is normalized to its own peak value of 1 at zero CRA mismatch ($A_c(0)=1$ in eq. 1.33), so within those models the module value cannot exceed the lens RI. That is a property of the model's normalization, not a general physical law: a real, centre-referenced measurement can in principle show a RAW relative response greater than 1 at some off-centre point, for example if the centre pixels themselves are not exactly at their own angular-response peak (module tilt, lens decentring, or a sensor whose true peak sits at a small nonzero angle) while some off-centre pixels are better matched. §12 lists treating this as an absolute floor as a misconception.

![Figure 1-18. Relative illumination](../../../assets/01_Optics/fig1-18_relative_illumination.svg)

*Figure 1-18. Theory. (a) The ideal cos⁴ reference as a function of CRA, with 56.25 % at 30°; a reference with stated assumptions, not a limit. (b) Illustrative mechanical vignetting: the transmitted fraction of a pupil of radius 1 clipped by a circular aperture of radius 0.8, as a function of beam offset; no real lens. Generated by `examples/python/optics_figures.py`.*

![Figure 1-24. F-number, beam angle and the cos⁴ derivation](../../../assets/01_Optics/fig1-24_fnumber_cos4_derivation.svg)

*Figure 1-24. (a) Theory: the axial marginal-ray half-angle versus working F-number $N_w$, from the paraxial relation $\tan u\approx 1/(2N_w)$ (consistent with 01.3 eq. 1.10's paraxial branch, not the exact $N_\text{NA}$ of eq. 1.8); shown only to the degree needed to judge the "small aperture" assumption of (1.27), not as a new result. (b) Concept, not to scale: the geometric construction behind (1.32) — the exit pupil foreshortened by $\cos\theta'$ as seen from the off-axis image point, at a distance that has grown by $1/\cos\theta'$, with Lambert's cosine law applied again at the sensor. Generated by `examples/python/optics_figures.py`.*

## 5. Lens Shading Mechanisms

This chapter uses the following terms (**Project rule**; Edmund distinguishes only "vignetting" from "roll-off" [S3-07]):

| Mechanism | Cause | Behaviour |
|---|---|---|
| cos⁴ roll-off | oblique geometry, (1.27) | present even in a perfect lens without clipping |
| **Optical vignetting** | the off-axis bundle is clipped by lens element rims or the aperture stop inside the lens; the effective off-axis pupil becomes smaller and asymmetric ("cat's-eye") | decreases when stopping down [S3-07] |
| **Mechanical vignetting** | the bundle is clipped by mechanical parts in front of or behind the lens (barrel, hood, filter ring, module housing) | can cut corners abruptly; does not improve on stopping down once clipping is purely mechanical |
| **Pixel vignetting (pixel angular response)** | at a large CRA, or at any CRA mismatch, the light spot moves off the microlens and photodiode (§3) | part of CRA matching (§6) |

The clipped transmission of a circular bundle by a circular aperture is the overlap area of two circles. In Figure 1-18(b), an offset of 0.6 transmits 0.46238 of the light; the numbers are illustrative only. That model treats the clipping aperture as circular and the pupil as undistorted, which is a reasonable approximation for mechanical vignetting (a hard stop far from the aperture stop) but not for optical vignetting, where the two clipping elements are at different axial positions and the effective aperture seen off-axis becomes an asymmetric, lens-shaped ("cat's-eye") opening rather than a circle, as Figure 1-25(a) shows.

![Figure 1-25. Optical vignetting versus mechanical vignetting](../../../assets/01_Optics/fig1-25_optical_mechanical_vignetting.svg)

*Figure 1-25. Concept, not to scale. (a) Optical vignetting: as seen from an off-axis image point, two internal apertures at different axial positions overlap into an asymmetric "cat's-eye" opening, smaller than the on-axis aperture; stopping down shrinks the rim clipping and reduces the effect. (b) Mechanical vignetting: a fixed external edge (barrel, hood, filter ring) clips the bundle the same way regardless of the internal aperture stop, so it does not improve on stopping down once clipping is purely mechanical. Generated by `examples/python/optics_figures.py`.*

Stopping down reduces optical vignetting but does not remove the cos⁴ roll-off [S3-07].

## 6. CRA Matching

![Figure 1-19. CRA mismatch](../../../assets/01_Optics/fig1-19_cra_mismatch.svg)

*Figure 1-19. (a) Theory: example lens and sensor CRA tables compared at common image heights; the maximum difference is 2° at $h=0.5$ mm. (b) Concept, not to scale: microlenses are shifted towards the array centre so that pixels near the edge accept the oblique chief ray. Generated by `examples/python/optics_figures.py`.*

Image sensors for steep-angle lenses shift each microlens (and sometimes the colour filter) towards the array centre by an amount that grows with image height, building in the design CRA curve of §3 (**vendor parameter**). If the lens CRA differs from it, light misses part of the photodiode or reaches the neighbour pixel (pixel vignetting, §3): the corners get darker than the lens RI alone predicts, and because the loss differs by colour channel, colour shading appears (§7).

$$\Delta\theta(h)=\theta'_\text{lens}(h)-\theta'_\text{sensor}(h),\qquad \max_{h\in[h_a,h_b]}\lvert\Delta\theta\rvert\le\delta_\text{tol}\tag{1.29}$$

Rules for comparing two tables (**Project rule**):

1. **Common image height.** Each table states its x unit. "field" needs the table's own `field_norm_radius_mm` (the image height of field 1); both are converted to mm before comparison.
2. **Azimuth.** Tables are comparable if both are axisymmetric, or one is axisymmetric and the other has a known azimuth, or both have the same azimuth. Tables at different azimuths are not comparable (status n/a, `I_AZIMUTH_DIFFERS`).
3. **Interpolation** is piecewise linear, without extrapolation.
4. **Interval.** The comparison runs over the overlap of both tables and the required radius (half diagonal plus offset). The maximum absolute difference is searched at all nodes of both tables in that interval; ties go to the smaller image height.
5. **Status.** Missing table, non-comparable azimuth, no overlap of positive length (including a single point or the centre only): `n/a`. No tolerance: `info`. Tolerance exceeded in the covered interval: `warn`. Within tolerance over the full radius: `ok`; within tolerance but only partly covered: `partial`. **`partial` is not a pass**: part of the field was not compared.
6. Coverage is reported separately: `full`, `partial`, `single_point` or `none`.

The tolerance $\delta_\text{tol}$ in (1.29) is a vendor or product requirement; the calculators have no default. Public sensor CRA specifications are rare; this chapter gives no CRA value of any device except where a specific, named vendor document is quoted below. Note that the 5–7° CRA mentioned in [S3-07] refers to machine-vision lenses and does not apply to phone lenses.

**Engineering selection reference (vendor-specific, not a general rule).** STMicroelectronics application note AN6472, *"Lens CRA matching recommendations for optimal colorization"* (Rev. 1, March 2026) [S3-13], documents the matching behaviour of four of its own sensors by part number — VB66GY, VD66GY, VB16GZ and VD16GZ — which are built with a microlens shift optimised for a **lens CRA of 30° at the corners**. For those specific sensors, when the lens CRA cannot be made to match the sensor curve exactly, AN6472 recommends choosing a lens whose CRA stays within a **±5°** tolerance of the sensor's design CRA curve, to avoid the colorization (colour-shading) artefacts it illustrates. **This ±5° figure is that vendor's stated tolerance for those four named sensors; it is not stated by [S3-13], and is not assumed by this project, to be a general CRA-matching tolerance for image sensors in general.** Different sensors, pixel pitches, stack heights and target applications (the ±2–3° tolerances sometimes seen in other contexts, and the 5–7° machine-vision figure above, are likewise specific to their own source) can imply tighter or looser tolerances; a design must use the tolerance stated by its own sensor vendor for its own part, not a number copied from elsewhere. AN6472 also notes that RGB and RGB-NIR sensors are particularly sensitive to CRA mismatch, because the optical crosstalk it causes depends on wavelength (§7) [S3-13].

![Figure 1-26. CRA curve matching with an example tolerance band](../../../assets/01_Optics/fig1-26_cra_curve_matching.svg)

*Figure 1-26. Theory, illustrative numbers, not a real device: example lens and sensor CRA curves plotted together with an example ±5° tolerance band of the kind AN6472 [S3-13] states for its own four named sensors — shown here only as an illustration of how such a band is read against a curve, not as a value this project assigns to any other sensor. Generated by `examples/python/optics_figures.py`.*

**Limitations of CRA matching.** Even an exact match of the lens's and sensor's CRA curves at every sampled image height does not, by itself, guarantee shading-free images:

- The sensor's design CRA curve and its angular-response peak (§3) are normally specified and measured at one reference wavelength or a narrow band; a lens CRA that matches at that wavelength can still mismatch at others, since lens CRA is not strictly wavelength-independent (chromatic variation of the exit-pupil position) and pixel angular response is itself wavelength-dependent (§7) — a point in both tables can match in angle while the colour shading it was meant to prevent is only partly removed.
- CRA tables are usually specified only along one or a few azimuths (axisymmetric, or at 0°/90°); a lens with non-rotationally-symmetric aberrations can mismatch at other azimuths even when the specified ones match, and rule 2 of the comparison above reports such cases as `n/a`, not as a pass.
- Manufacturing tolerances — lens decentring and tilt, module assembly tilt (01.9), sensor-to-lens tilt — add an effective, sample-dependent CRA error on top of the nominal design curves being compared; (1.29) compares two *nominal* curves and does not include this term **[To verify]**.
- Matching removes the geometric cause of pixel vignetting but does not remove the cos⁴ roll-off (§4) or optical/mechanical vignetting (§5): a perfectly CRA-matched module can still show luminance shading from those other mechanisms, which LSC (§9) must still correct.
- A single scalar tolerance $\delta_\text{tol}$ in (1.29) summarises the match as one worst-case number over the covered interval; it does not describe the *shape* of the residual mismatch curve, which can matter for how visible the resulting shading is.

## 7. Luminance Shading & Color Shading

**Luminance shading** is the overall, channel-independent darkening of the image towards the corners: it is what remains if every colour channel loses the same fraction of light at every point. **Colour shading** is the additional, channel-*dependent* part: the relative loss of R, G and B (or of the colour channels of any CFA) differs across the field, so the corners are not just darker but also a different colour from the centre after white balance. Colour shading has several optical sources:

- CRA mismatch that differs by colour channel (§3, §6): the pixel angular response $A_c(\Delta\theta)$ depends on which CFA colour sits under a given microlens, and on wavelength, so the same geometric $\Delta\theta(h)$ produces a different loss in each channel.
- The angle-dependent shift of the IR-cut filter's cut-on/cut-off edge (01.11), which changes the effective spectral weighting per channel away from the axis.
- Wavelength-dependent vignetting (§5), since the clipped aperture shape and size can vary slightly with wavelength through the lens's chromatic aberrations.

AN6472 [S3-13] reports that, for its named sensors under CRA mismatch, the resulting colour shading has "a characteristic pinkish tint in the image corners" — a vendor's qualitative, product-specific observation, not a universal description of colour shading on every sensor.

**RGB versus monochrome sensors.** A monochrome sensor (no CFA) has only one channel: it is subject to the cos⁴ roll-off, optical and mechanical vignetting, and pixel vignetting from CRA mismatch exactly as described above, so it still shows **luminance shading**, and its LSC gain map (§9) is still needed. It cannot show **colour shading** in the sense defined here, because there is no second channel for the loss to differ against. A Bayer RGB (or RGB-NIR) sensor is, per [S3-13], "particularly sensitive to CRA mismatch" precisely because it has multiple channels with different spectral weighting under the same microlens geometry: the same angular mismatch that only dims a monochrome sensor's single channel also *desaturates or tints* a colour sensor's output, which is usually more visible and more objectionable than an equivalent luminance-only loss.

![Figure 1-27. RGB colour shading](../../../assets/01_Optics/fig1-27_rgb_color_shading.svg)

*Figure 1-27. Theory, illustrative parameters (not a measurement). (a) Per-channel relative response $\mathrm{RAW}_c(h)$ from the same lens RI but three slightly different, illustrative channel acceptance widths $\Delta\theta_{c,c}$ in (1.33); the channels diverge away from the centre even though they start identical on-axis. (b) Concept: the resulting R/G/B ratio relative to the centre, shown as a swatch at three heights, illustrating how a purely radial luminance loss becomes a visible colour cast once the channels diverge. Generated by `examples/python/optics_figures.py`.*

ISP lens shading correction (§9) applies a separate gain per colour channel (or per CFA phase) precisely to correct this channel-dependent part, not only the shared luminance part; the gain multiplies noise as well as signal in every channel (§10).

## 8. Mathematical Model

This section states, as explicit equations, the relationships used qualitatively in §2–§7: how the lens's optical relative illumination, the pixel's angular and spectral response, and the resulting camera-module RAW response relate to one another, and how a lens-shading-correction gain is defined from them.

**Simplified multiplicative (separable) model.** The least detailed useful model treats the camera-module RAW relative response for channel $c$ at image height $h$ as the *product* of the lens's relative illumination and the pixel's angular-response loss evaluated at the local CRA mismatch:

$$
\mathrm{RAW}_c(h)\;\approx\;\mathrm{RI}_0(h)\cdot A_c\big(\Delta\theta(h)\big)
\tag{1.34}
$$

using $\mathrm{RI}_0(h)$ from §4, $\Delta\theta(h)$ from (1.29), and a per-channel angular-acceptance function $A_c$ of the illustrative form (1.33). This separates "what the lens delivers" from "what the pixel accepts" and is the model implicit in §3–§6. It is only an approximation: it assumes $A_c$ depends on $h$ only through $\Delta\theta(h)$ (not on wavelength directly, nor on the lens's own spectral transmission at that field point), so it can reproduce luminance shading but under-predicts colour shading, which needs the spectral dependence made explicit next.

**Spectral response model.** The radiometric chain of 01.11 (eq. 1.31) gives the on-axis photoelectron rate as a wavelength integral over the source spectrum, lens transmittance, IR-cut transmittance, per-channel CFA transmittance and quantum efficiency, with $\lambda/(hc)$ converting spectral irradiance to a photon rate before $\eta(\lambda)$ (quantum efficiency, defined per absorbed photon) is applied. Extending that same integral with the field-height-dependent factors of this chapter gives the full, channel- and height-dependent relative response:

$$
\mathrm{RAW}_c(h)=
\frac{\displaystyle\int S_E(\lambda)\,\frac{\lambda}{hc}\,\cos^4\theta'(h)\,\tau_\text{lens}(\lambda)\,\tau_\text{IR}(\lambda,h)\,T_c(\lambda)\,\eta(\lambda)\,A\big(\Delta\theta(h),\lambda,c\big)\,d\lambda}
{\displaystyle\int S_E(\lambda)\,\frac{\lambda}{hc}\,\tau_\text{lens}(\lambda)\,\tau_\text{IR}(\lambda,0)\,T_c(\lambda)\,\eta(\lambda)\,A(0,\lambda,c)\,d\lambda}
\tag{1.35}
$$

reusing the symbols of 01.11 ($S_E$, $\tau_\text{lens}$, $\tau_\text{IR}$, $T_c$, $\eta$, and the photon-conversion factor $\lambda/(hc)$ of eq. 1.31) and writing $\tau_\text{IR}(\lambda,h)$ and $A(\Delta\theta,\lambda,c)$ to show that both the IR-cut edge (01.11) and the pixel angular response (§3) depend on field height and wavelength, not only on $h$ through a single scalar. The $\lambda/(hc)$ factor is carried in both the numerator and denominator rather than cancelled, because it is a wavelength-dependent weight inside the integral, not a constant that factors out of it. As 01.11 notes for eq. (1.31), $\lambda/(hc)$ belongs only with an **energy** spectrum $S_E$ (W or W/m² per nm); if the available spectrum is already a **photon** spectrum $S_p=S_E\,\lambda/(hc)$, (1.35) must drop the explicit $\lambda/(hc)$ factor shown above — keeping both would convert to photons twice. (1.34) is recovered from (1.35) when $A$ and $\tau_\text{IR}$ are treated as wavelength-independent at each $h$ and pulled out of the integral. Evaluating (1.35) needs the same per-wavelength curves as 01.11's eq. (1.31), plus a wavelength- and channel-resolved pixel angular-response table; this page does not evaluate it numerically, since no such public table was found **[To verify]**.

**LSC gain model.** A lens-shading-correction gain map is, by construction, the inverse of the normalised RAW relative response, clipped so that it never reduces the signal:

$$
G_c(h)=\operatorname{clip}\!\left(\frac{1}{\mathrm{RAW}_c(h)},\,1,\,G_\text{max}\right)
\tag{1.36}
$$

so that $G_c(0)=1$ (no correction needed on axis, by the normalisation of §4 and (1.35)) and $G_c(h)\ge1$ elsewhere; $G_\text{max}$ is an implementation limit (gain clipping), needed because $\mathrm{RAW}_c(h)\to0$ would otherwise require unbounded gain. In a mesh-based implementation (§9), (1.36) is evaluated only at a coarse grid of nodes and the gain elsewhere is found by interpolation — the two-dimensional analogue of the piecewise-linear interpolation already used for CRA tables in rule 3 of §6, most commonly bilinear across each mesh cell.

## 9. Lens Shading Correction

The ISP corrects luminance and colour shading with a gain map — lens shading correction (LSC), using the model of (1.36). The full algorithm (mesh or radial gain-map formats, grid sizing, per-channel or per-CFA-phase gains, interaction with auto white balance, and calibration from a flat-field capture) is detailed in chapters 07 and 11 and is not repeated here; this page only gives the gain model itself and its consequence for noise (§10).

A common implementation stores $G_c$ at a sparse rectangular mesh covering the image (Figure 1-28), each node holding one gain value per colour channel from a flat-field calibration or a design curve; gains at points between nodes are obtained by bilinear interpolation across the enclosing cell, consistent with (1.36). Mesh resolution trades memory and calibration effort against how well the mesh can follow a sharply-curved residual shading profile (for example, a steep cos⁴ roll-off combined with a CRA mismatch that changes quickly near the edge).

**Ordering: black level before gain.** (1.36) defines $G_c$ as a gain on an already black-level-corrected signal, matching the convention 04.6 uses for $y$. The LSC gain must be applied after black-level correction, not before: multiplying a signal that still carries the black-level pedestal would scale that pedestal by the same spatially-varying $G_c(h)$, turning a (nominally uniform) black level into a radial or mesh-shaped pattern in the dark regions of the image. This ordering requirement, and per-channel or per-CFA-phase gain maps generally, are part of the full LSC algorithm in chapters 07 and 11.

![Figure 1-28. Mesh-based LSC gain map](../../../assets/01_Optics/fig1-28_mesh_lsc.svg)

*Figure 1-28. Concept, not to scale. (a) A sparse gain mesh over the image area; node colour/size indicates gain magnitude, increasing towards the corners. (b) Bilinear interpolation of the gain at an arbitrary pixel location from the four surrounding mesh nodes. Generated by `examples/python/optics_figures.py`.*

## 10. Impact of LSC on Noise and SNR

The Poisson-Gaussian noise model of 04.6 gives, for one Bayer channel at one setting, $\operatorname{Var}(y\mid x)=a\,x+b$ (eq. 4.25), with $x=E[y]$ in DN and $a=K$ the system gain. 04.6 already states the general rule for any deterministic factor $k>0$ applied after black-level subtraction, without clipping or re-quantization: $y'=ky\Rightarrow a'=k\,a,\ b'=k^2\,b$ (04.6, eq. 4.29) — the row of its common-mistakes table on applying noise after a lens-shading gain without transforming $a,b$ is the same point this section works through for the specific case of a spatially-varying LSC gain. Applying the LSC gain $G_c(h)$ of (1.36) as a post-ADC, per-pixel multiplication $y'_c(h)=G_c(h)\,y_c(h)$ gives, with $k=G_c(h)$ at each field point:

$$
E\big[y'_c(h)\big]=G_c(h)\,x_c(h),\qquad
\operatorname{Var}\big(y'_c(h)\mid x_c(h)\big)=G_c(h)^2\big(a\,x_c(h)+b\big)
\tag{1.37}
$$

By (1.36), $G_c(h)=1/\mathrm{RAW}_c(h)$ (ignoring clipping), so $E[y'_c(h)]=x_c(0)$: the mean signal is restored to the on-axis level across the field — that is LSC's purpose. The signal-to-noise ratio after correction is:

$$
\mathrm{SNR}'_c(h)=\frac{E[y'_c(h)]}{\sqrt{\operatorname{Var}(y'_c(h)\mid x_c(h))}}=\frac{x_c(h)}{\sqrt{a\,x_c(h)+b}}=\mathrm{SNR}_{\text{raw},c}(h)
\tag{1.38}
$$

**A pure, post-ADC linear gain does not change the SNR ratio**: it multiplies the mean and the standard deviation by the same factor $G_c(h)$, which cancels in (1.38). This has two consequences that are easy to state backwards if read carelessly:

- Because $x_c(h)<x_c(0)$ away from the centre (that is what shading means), and $\mathrm{SNR}_{\text{raw},c}(x)=x/\sqrt{ax+b}$ is increasing in $x$, the corners have **lower SNR than the centre both before and after LSC** — the gain restores brightness uniformity, not SNR uniformity. LSC does not "fix" the SNR loss caused by the corners receiving fewer photons; it cannot, because that loss happened optically, before the gain is applied.
- The **absolute** noise standard deviation in DN, $G_c(h)\sqrt{a\,x_c(h)+b}$, does increase towards the corners, because $G_c(h)>1$ there: the image looks visibly noisier in the shaded regions after correction, even though (1.38) shows the signal-to-noise *ratio* at that pixel is unchanged by the gain step itself.

Figure 1-29 plots signal, noise and SNR before and after LSC gain against image height for one illustrative channel, making both points visible together. (1.37)–(1.38) assume the gain is applied as a single linear multiplication after all noise sources of 04.6 have already combined and before any further clipping or quantization; a gain applied before quantization, or combined with other non-linear ISP stages, changes these conclusions in detail **[To verify]**, though the qualitative result — brightness is restored, SNR is not — is the standard statement in the sensor-noise literature cross-referenced at 04.6.

![Figure 1-29. Signal, noise and SNR before and after LSC gain](../../../assets/01_Optics/fig1-29_lsc_noise_snr.svg)

*Figure 1-29. Theory, illustrative parameters (not a measurement): one channel, $a=0.5$ DN/e⁻, $b=4$ DN² (04.6 notation), $\mathrm{RI}_0(h)$ an example cos⁴-like roll-off. (a) Mean signal before (falling) and after (flat, restored) gain. (b) Absolute noise standard deviation before and after gain — after is larger at the edge. (c) SNR before and after gain — the two curves coincide exactly, by (1.38); SNR still falls towards the edge. Generated by `examples/python/optics_figures.py`.*

## 11. Engineering Evaluation

**EX-9 and EX-10, Theory.** Example tables (field 1 = 2.5 mm, both axisymmetric):

```python
# Run from examples/python
from optics import calculate

lens = [[0.0, 0.0], [0.2, 10.0], [0.4, 18.0], [0.6, 25.0], [0.8, 30.0], [1.0, 33.0]]
sensor = [[0.0, 0.0], [0.2, 8.0], [0.4, 16.0], [0.6, 24.0], [0.8, 30.0], [1.0, 34.0]]
base = {"width_mm": 4, "height_mm": 3, "f_mm": 4, "N": 2, "lambda_nm": 550,
        "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5, "lens_cra_table": lens,
        "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5,
        "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True}
for extra in ({"sensor_cra_table": sensor, "cra_tol_deg": 2.0},
              {"sensor_cra_table": sensor},
              {"sensor_cra_table": sensor[:5], "cra_tol_deg": 2.0},
              {"sensor_cra_table": sensor, "cra_tol_deg": 2.0, "sensor_cra_axisymmetric": False,
               "sensor_cra_azimuth_deg": 0.0, "lens_cra_axisymmetric": False, "lens_cra_azimuth_deg": 90.0}):
    rows = {x["item"]: x for x in calculate("matching", dict(base, **extra))["v"]["checklist"]}
    c = rows["cra"]
    print(c["status"], "|", c["reason"], "|", {k: c["value"][k] for k in ("max_abs_diff_deg", "at_mm", "coverage")})
cos4 = rows["cos4_reference"]
print(cos4["status"], cos4["reason"], [(h, round(ri, 4)) for h, ri in cos4["value"]["samples"]])
```

Output:

```text
ok | within tolerance | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full'}
info | no tolerance | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full'}
partial | partial coverage | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'partial'}
n/a | different azimuth | {'max_abs_diff_deg': None, 'at_mm': None, 'coverage': 'full'}
info ideal reference [(0, 1.0), (0.5, 0.9406), (1.0, 0.8181), (1.5, 0.6747), (2.0, 0.5625), (2.5, 0.4947)]
```

- With a 2° tolerance the maximum difference of exactly 2° (at field 0.2 = 0.5 mm, tied with field 0.4 and resolved to the smaller height) meets it: `ok`.
- Without a tolerance there is no judgement: `info`.
- If the sensor table stops at field 0.8, the comparison covers only part of the radius: `partial`, even though the covered part is within tolerance.
- Tables at 0° and 90° azimuth are not compared: `n/a`, no difference reported.
- The cos⁴ reference at the lens CRA of 30° (2.0 mm) is 56.25 %. It is labelled "ideal reference" and is not a prediction of the real corner illumination, nor of the module's RAW relative response (1.34)-(1.35), which also includes the pixel's angular-response loss.

### Calculator {#calculator}

The CRA comparison and the cos⁴ reference are part of the matching checklist (Tool F) on page [01.12](12_Lens_Sensor_Matching.md#calculator).

**Validating LSC in the lab.** Independent of the calculators above, a module's actual shading is normally characterised, not just predicted: capture a spatially- and spectrally-uniform target (an integrating sphere or a well-diffused flat-field panel) at a fixed exposure, read the RAW corner-to-centre ratio per colour channel (this is a measurement of $\mathrm{RAW}_c(h)$ in (1.34), not of the lens RI alone), and compare it against the module's shading specification before deciding whether the LSC gain map (§9) needs recalibration. Confusing a lens-only RI prediction with a module-level RAW measurement, or a `partial`-coverage CRA comparison with a pass, are the errors §12 lists explicitly.

## 12. Common Misconceptions

| Mistake | Correction |
|---|---|
| Using the field angle (half FOV) as the CRA | CRA is image-side; it depends on the exit pupil position (§2) |
| Calling cos⁴ an upper bound of real RI | It is an ideal reference under stated assumptions (§4) |
| Comparing CRA tables at field values with different normalisation radii | Convert both to mm first (§6, rule 1) |
| Comparing tables measured at different azimuths | Not comparable; status n/a (§6, rule 2) |
| Treating `partial` as a pass | Part of the field was not compared (§6, rule 5) |
| Attributing all corner darkening to the lens | Pixel vignetting from CRA mismatch adds to the lens RI (§3, §4, §8) |
| Treating a lens RI curve and a module's measured RAW corner-to-centre ratio as the same number | The module value also includes the pixel's angular response and is channel-dependent (§4, §8) |
| Assuming an exact CRA match removes all shading | It removes pixel vignetting only, not the cos⁴ roll-off or optical/mechanical vignetting, and can still leave a wavelength- or azimuth-dependent residual (§6) |
| Treating AN6472's ±5° (or any single vendor's CRA tolerance) as a universal industry standard for every sensor | It is stated for four specific ST part numbers; other sensors, pitches and applications can have tighter or looser tolerances (§6) |
| Assuming a monochrome sensor cannot show shading | It still shows luminance shading from cos⁴ roll-off, vignetting and CRA mismatch; only colour shading requires multiple channels (§7) |
| Believing LSC gain restores the SNR lost at the corners | A post-ADC linear gain leaves the SNR ratio unchanged; it restores brightness, not SNR, and increases the absolute noise in DN (§10) |
| Assuming a centre-referenced RAW relative response can never exceed 1 | That is a property of the idealized models' own normalization ($A_c(0)=1$); a real measurement can exceed 1 off-centre if the centre itself is not exactly at the angular-response peak (§4) |

## 13. Summary

Corner darkening and colour shift are not one effect but several, each with its own cause and its own fix. The cos⁴ roll-off (§4) is a geometric property of any lens obeying the stated assumptions and cannot be removed by aperture or sensor choices. Optical and mechanical vignetting (§5) clip the bundle itself and respond differently to stopping down. Pixel vignetting (§3, §6) is set by how well the lens's CRA curve matches the sensor's built-in design CRA curve, is channel- and wavelength-dependent (§7), and is the one mechanism that genuinely improves with better matching — though never completely (§6). §8 ties these into one model: a simplified separable product for luminance work, and a spectral integral when colour accuracy matters. The ISP corrects the net result with a gain map (§9), which restores brightness uniformity but, by the Poisson-Gaussian model, leaves the underlying SNR loss at the corners untouched while amplifying the visible noise there (§10). Engineering practice (§11) therefore treats CRA matching, lens RI and LSC calibration as separate things to specify and measure, each against its own vendor data, rather than folding them into a single assumed tolerance.

## 14. References

- [S3-07] Edmund Optics, *Sensor Relative Illumination, Roll-Off, and Vignetting* (RI, roll-off, vignetting, CRA, 30° corner example).
- [S3-09] Edmund Optics, *Telecentric Design Topics* (telecentric lenses).
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer* (cos⁴ derivation; partial).
- [S3-13] STMicroelectronics, AN6472 *Lens CRA matching recommendations for optimal colorization*, Rev. 1, March 2026 (CRA mismatch, ±5° tolerance for VB66GY/VD66GY/VB16GZ/VD16GZ, colour-shading observation; specific to those parts, quoted here as a worked vendor example, not a general rule).
- Optical/mechanical vignetting terms, the table-comparison rules, the illustrative pixel angular-response model (1.33), the separable and spectral RAW-response models (1.34)-(1.35) and the LSC gain model (1.36) are conventions of this project, not quotations from [S3-07], [S3-09], [S3-12] or [S3-13].
- The Poisson-Gaussian noise model used in §10 is defined and sourced in 04.6; the radiometric chain reused in (1.35) is defined and sourced in 01.11.

---

[← Previous: 01.9 Distortion and Camera Models](09_Distortion_and_Camera_Models.md) | [Contents](README.md) | [Next: 01.11 Spectral Response and Filters →](11_Spectral_Response_and_Filters.md)
