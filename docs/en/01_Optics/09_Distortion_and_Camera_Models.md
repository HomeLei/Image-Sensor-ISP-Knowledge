**English** | [简体中文](../../zh-CN/01_Optics/09_Distortion_and_Camera_Models.md) | [한국어](../../ko-KR/01_Optics/09_Distortion_and_Camera_Models.md)

# 01.9 Distortion and Camera Models

Computer vision and ISP geometry work with a camera model: a pinhole projection described by an intrinsic matrix, plus a distortion model that describes how the real lens departs from it. This page defines the intrinsics and how they change under crop and resize, the Brown–Conrady and Kannala–Brandt forward models, percentage distortion and its monotonic limit, and the difference between lens distortion and perspective.

> **Learning goals**
>
> - Use the intrinsic matrix $K$, and keep the camera-model principal point apart from the lens's optical or mechanical centre.
> - Transform intrinsics under crop and scale with an explicit pixel-centre convention, in the right order.
> - Evaluate the Brown–Conrady and Kannala–Brandt forward models and percentage distortion.
> - Explain why radial monotonicity does not prove that a 2-D distortion map is invertible.
> - Separate lens distortion from perspective.

## 1. Pinhole model and intrinsics

$$s\begin{bmatrix}u\\v\\1\end{bmatrix}=\underbrace{\begin{bmatrix}f_x&0&c_x\\0&f_y&c_y\\0&0&1\end{bmatrix}}_{K}\begin{bmatrix}X_c\\Y_c\\Z_c\end{bmatrix},\qquad f_x=\frac{s_i}{p_x^\text{out}},\ f_y=\frac{s_i}{p_y^\text{out}}\tag{1.25}$$

| Symbol | Meaning | Unit |
|---|---|---|
| $(X_c,Y_c,Z_c)$ | point in camera coordinates, $Z_c>0$ in front of the camera | any length |
| $x'=X_c/Z_c$, $y'=Y_c/Z_c$ | normalised image coordinates | 1 |
| $f_x$, $f_y$ | image distance divided by the output sample pitch | pixels |
| $(c_x,c_y)$ | principal point | pixels |
| $(u,v)$ | continuous pixel coordinates; integer values are pixel centres | pixels |

- **Pixel coordinates (Project rule).** Pixel $i$ covers $[i-\tfrac12,\,i+\tfrac12]$; integer coordinates are pixel centres, as in OpenCV [S2-01].
- **$f_x$ uses the actual image distance.** At infinity focus $s_i=f$ and $f_x=f/p$. When focused closer, $s_i>f$; Tool A outputs both `fx_px` (with $s_i$) and `fx_px_at_infinity`. For $f=4$ mm focused at 1 m with 1 µm pitch, $f_x=4016.064$ px and the FOV from the intrinsics is 52.9466°, consistent with (1.3).
- **Principal point versus optical centre.** $(c_x,c_y)$ is the pixel where the optical axis meets the image. Decentre during assembly and cropping move it away from the image centre. It is not the lens's mechanical centre, nor the centre of the image circle, nor the "principal planes" of 01.1.
- **FOV from intrinsics** (zero skew, width $N$)

$$\mathrm{HFOV}=\arctan\frac{c_x+1/2}{f_x}+\arctan\frac{N-1/2-c_x}{f_x}$$

For $f_x=800$, $N=640$: 43.6028° centred ($c_x=319.5$), 43.5836° with $c_x=300.5$.
- Zoom and focus change $f$ and $c$; a calibration is valid only for the focus and zoom state in which it was made.

## 2. Intrinsics under crop and scale

Every pixel-coordinate change is a homogeneous transform $K'=A\,K$; the distortion coefficients do not change [S2-01]. With crop origin $(x_0,y_0)$ in input pixels and scale $s_x,s_y$ (output/input), two conventions exist:

| Convention | Mapping | $A$ | Use when |
|---|---|---|---|
| Half-pixel centre preserving | $u'=s_x(u-x_0+\tfrac12)-\tfrac12$ | $\begin{bmatrix}s_x&0&s_x(\tfrac12-x_0)-\tfrac12\\0&s_y&s_y(\tfrac12-y_0)-\tfrac12\\0&0&1\end{bmatrix}$ | each output pixel is the area average of a block of input pixels (2 × 2 averaging binning, area resize) |
| Origin (point) | $u'=s_x(u-x_0)$ | $\begin{bmatrix}s_x&0&-s_xx_0\\0&s_y&-s_yy_0\\0&0&1\end{bmatrix}$ | output sample 0 is the centre of input pixel $x_0$ (every $k$-th sample, skipping) |

- **General rule:** $u'=(u-u_0)/k$, where $u_0$ is the actual sampling centroid of output sample 0 in input coordinates. Half-pixel corresponds to $u_0=x_0+(k-1)/2$, origin to $u_0=x_0$. The centroid of Bayer same-colour binning is decided by the sensor (**vendor parameter**).
- **Do not infer the convention from a library function name.** Names such as nearest, align-corners and half-pixel mean different things in different libraries. Determine the actual coordinate mapping first.
- **Order matters.** Crop then scale: the crop offset is in input pixels. Scale then crop: the offset is in output pixels. In general they do not commute.
- The calculator requires the convention to be chosen explicitly (`E_REQUIRED` otherwise).

For example, align-corners can use the scale below.

$$s=(N_\text{out}-1)/(N_\text{in}-1)$$

```python
# Run from examples/python
from optics import calculate

K = {"fx": 800, "fy": 1000, "cx": 319.5, "cy": 239.5}
cases = [("crop (10, 20)", dict(crop_x0=10, crop_y0=20, scale_x=1, scale_y=1, convention="half_pixel")),
         ("half-pixel scale", dict(scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + half-pixel", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + origin", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="origin"))]
for name, op in cases:
    v = calculate("intrinsics_transform", dict(K, **op))["v"]
    print(f"{name:18s} fx={v['fx']} fy={v['fy']} cx={v['cx']} cy={v['cy']}")
print(calculate("intrinsics_transform", dict(K, scale_x=0.5, scale_y=0.5))["notes"][-1])
```

Output:

```text
crop (10, 20)      fx=800.0 fy=1000.0 cx=309.5 cy=219.5
half-pixel scale   fx=400.0 fy=250.0 cx=159.5 cy=59.5
crop + half-pixel  fx=400.0 fy=250.0 cx=154.5 cy=54.5
crop + origin      fx=400.0 fy=250.0 cx=154.75 cy=54.875
['err', 'E_REQUIRED', 'convention']
```

The two conventions differ by a quarter of an output pixel here; with a calibrated camera such an offset is a systematic reprojection error.

## 3. Brown–Conrady distortion

For normalised coordinates $(x',y')$ with $r^2=x'^2+y'^2$:

$$\begin{aligned}x''&=x'(1+k_1r^2+k_2r^4+k_3r^6)+2p_1x'y'+p_2(r^2+2x'^2)\\ y''&=y'(1+k_1r^2+k_2r^4+k_3r^6)+p_1(r^2+2y'^2)+2p_2x'y'\end{aligned}\tag{1.26}$$

- $k_1,k_2,k_3$ are radial, $p_1,p_2$ tangential (decentring) coefficients, all dimensionless because the coordinates are normalised. OpenCV orders them $(k_1,k_2,p_1,p_2,k_3)$ and also has rational terms $k_4..k_6$, thin-prism terms $s_1..s_4$ and tilt terms $\tau_x,\tau_y$ [S2-01]; the calculators do not implement those (`E_UNSUPPORTED_FIELD`).
- **Forward only.** (1.26) maps undistorted to distorted coordinates. The calculators implement this direction only.
- **Calibrated radius.** An optional `r_max` declares the radius over which the coefficients are valid; points beyond it are null (`W_POINT_OUTSIDE_RMAX`). Curves and grids require `r_max`.
- (1.26) is an empirical calibration model: its coefficients have no direct lens-design meaning. A moustache shape needs higher-order terms [S3-06], and distortion changes with focus distance [S3-06]. Original reference: Brown 1966 [S2-05] (bibliographic only).

**Percentage distortion.** $D\%=100\,(r_d-r_u)/r_u$; negative is barrel [S3-06]. At $r_u=0$ it is 0/0: the calculators output N/A with `I_PCT_UNDEFINED_AT_CENTER`, not 0. TV distortion and other measurement definitions belong to chapter 10.

![Figure 1-15. Distortion grids](../../../assets/01_Optics/fig1-15_distortion_grids.svg)

*Figure 1-15. Theory. Forward Brown model on a grid clipped to $r_\text{max}=1$ (dotted): barrel $k_1=-0.1$, pincushion $k_1=+0.1$, moustache $k_1=-0.3$, $k_2=+0.3$. Generated by `examples/python/optics_figures.py`.*

### Monotonic limit

The radial map must be monotonic on $[0,r_\text{max}]$.

$$r_d(r_u)=r_u(1+k_1r_u^2+k_2r_u^4+k_3r_u^6),\qquad 1+3k_1r^2+5k_2r^4+7k_3r^6>0$$

The calculators find the first zero exactly (not by sampling); if it lies in the range they return `E_DISTORTION_NONMONOTONIC` and give the limit in `diag`. For $k_1=-0.4$ the limit is $r_u=0.912871$; beyond it the map folds back, and $r_u=1$ and $r_u=0.822876$ both map to 0.6.

![Figure 1-16. Distortion curve](../../../assets/01_Optics/fig1-16_distortion_curve.svg)

*Figure 1-16. Theory, $k_1=-0.4$. (a) The radial map folds back beyond the monotonic limit. (b) Percentage distortion on $[0,0.9]$; undefined at $r_u=0$. Generated by `examples/python/optics_figures.py`.*

**Radial monotonicity is not 2-D invertibility.** With all $k=0$, $p_1=0$, $p_2=1$, on $y=0$ the map is $x''=x+3x^2$: $x=-1/2$ and $x=1/6$ both map to $1/4$, although the radial check passes. The calculators therefore report only "radially monotonic", never "invertible".

## 4. Inverse mapping and undistortion (concept)

Undistortion needs the inverse of (1.26), which has no closed form. Iterative solutions (fixed-point or Newton) can converge to a small residual without proving that the root is unique or inside the calibrated domain (the example above has two roots). A safe inverse needs a declared coefficient domain, a uniqueness argument (for example a positive Jacobian determinant over the whole domain), a check that the root lies in the domain and a convergence budget. **The calculators provide no inverse and no undistortion**; `undistort` returns `E_UNSUPPORTED_ENTRY`. The flow below shows where the inverse sits in an ISP or vision pipeline:

```mermaid
flowchart LR
  A["Calibration<br/>K, distortion coefficients,<br/>valid radius"] --> B["For each output pixel:<br/>ideal ray (pinhole)"]
  B --> C["Forward model (1.26)<br/>gives the source position"]
  C --> D["Resample the input image<br/>(interpolation)"]
  D --> E["Undistorted image"]
  F["Inverse model<br/>(needs domain and uniqueness)"] -.-> G["Point coordinates only"]
```

*Figure M-2. Concept. A remap-style undistortion evaluates the **forward** model for each output pixel and resamples; only point-coordinate correction needs the inverse. The calculators on this page implement the forward model only.*

## 5. Kannala–Brandt fisheye model

The OpenCV fisheye model is a subset of the Kannala–Brandt model [S2-02], [S2-04]:

$$\theta=\arctan r,\quad r=\sqrt{x'^2+y'^2},\qquad \theta_d=\theta(1+k_1\theta^2+k_2\theta^4+k_3\theta^6+k_4\theta^8),\qquad (x_d,y_d)=\frac{\theta_d}{r}(x',y')$$

- Input is a direction $(X,Y,Z)$ with $Z>0$ (`E_POINT_BEHIND_CAMERA` otherwise). Through $x'=X/Z$ the angle $\theta=\arctan r$ is below 90°; this is the domain of the OpenCV normalised forward model. The general angle model $\theta=\operatorname{atan2}(\sqrt{X^2+Y^2},Z)$ can describe more than 180°, but it is not this forward path.
- With all $k=0$ the model is the equidistant projection $r=f\theta$ (01.2). Kannala–Brandt's original model has five free odd-power coefficients; OpenCV fixes the first to 1.
- On the axis the output is $(0,0)$; very close to it the ratio $\theta/r$ uses $1-r^2/3$.
Monotonicity uses the full derivative below.

$$1+3k_1\theta^2+5k_2\theta^4+7k_3\theta^6+9k_4\theta^8$$

With only $k_4=-0.01$ the limit is 77.418°. Curves and grids need `theta_max_deg` in (0°, 90°); points beyond it are null with `W_POINT_OUTSIDE_THETA_MAX`.

## 6. Distortion versus perspective

![Figure 1-17. Perspective](../../../assets/01_Optics/fig1-17_perspective_vs_distortion.svg)

*Figure 1-17. Theory. Equal small spheres imaged by an ideal rectilinear projection (no lens distortion) are stretched radially by $1/\cos\theta$ towards the edge. Generated by `examples/python/optics_figures.py`.*

- **Lens distortion:** at a fixed object distance, the magnification changes with field position because the lens departs from its projection model. It is described by (1.26) or the fisheye model and can be corrected by a geometric remap.
- **Perspective:** set by the camera position and the object distances: near objects look larger, and a wide-angle rectilinear image stretches objects near the edges (Figure 1-17). An ideal distortion-free lens shows it too; "correcting distortion" does not remove it. Edmund calls the change of magnification with working distance parallax and separates it from distortion [S3-06].

## 7. Engineering example

**EX-8, Theory.** Brown $k_1=-0.1$, KB4 $k_4=-0.01$:

```python
# Run from examples/python
from optics import calculate

r = calculate("distort", {"model": "brown5", "k1": -0.1, "points": [[0.5, 0.0], [0.3, 0.4]], "r_max": 1.0})
print("Brown k1=-0.1:", r["v"]["points_distorted"], r["v"]["radial_monotonic"])
c = calculate("distortion_curve", {"model": "brown5", "k1": -0.1, "r_max": 1.0, "r_u": [0, 0.5, 1.0]})
print("D% at r_u = 0, 0.5, 1.0:", c["v"]["distortion_pct"], [n[1] for n in c["notes"] if n[0] == "info"])
bad = calculate("distortion_curve", {"model": "brown5", "k1": -0.4, "r_max": 1.0})
print("k1=-0.4 on [0, 1]:", bad["invalid"], bad["notes"][-1], bad["diag"])
kb = calculate("distort", {"model": "kb4", "k4": -0.01, "points": [[1, 0, 1], [0, 0, 1]], "theta_max_deg": 60})
print("KB4:", kb["v"]["points_distorted"], kb["v"]["radial_monotonic"])
print(calculate("undistort", {})["notes"][-1])
```

Output:

```text
Brown k1=-0.1: [[0.4875, 0], [0.2925, 0.39]] True
D% at r_u = 0, 0.5, 1.0: [None, -2.5, -10.0] ['W_MODEL_IDEAL', 'I_DISTORTION_DEF_RADIAL', 'I_PCT_UNDEFINED_AT_CENTER']
k1=-0.4 on [0, 1]: ['r_max'] ['err', 'E_DISTORTION_NONMONOTONIC', 'r_max'] {'r_u_monotonic_limit': 0.9128709291752768}
KB4: [[0.7842610365002678, 0], [0, 0]] True
['err', 'E_UNSUPPORTED_ENTRY', 'entry']
```

$-2.5$ % at $r_u=0.5$ (barrel); N/A at the centre. The $k_1=-0.4$ case is rejected on $[0,1]$ and reports the limit 0.9129 as a diagnostic. The direction $(1,0,1)$ is at 45° ($\pi/4=0.7854$ rad); $k_4=-0.01$ shortens it slightly to 0.78426. There is no undistort entry.

## Calculator

Tool E evaluates the Brown–Conrady (k1, k2, k3, p1, p2) and Kannala–Brandt (k1..k4) **forward** models for points, a radial curve and a grid. Points outside the declared domain are not plotted, and curves break at null values. The monotonic check is a diagnostic of the radial map, not a proof of invertibility. There is no inverse.

<div class="timing-calc optics-calc" data-optics-calculator="distortion" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 8. Common mistakes

| Mistake | Correction |
|---|---|
| Treating $(c_x,c_y)$ as the image centre or lens centre | It is where the axis meets the image; measure it by calibration |
| Scaling $c_x$ by $s$ without a convention | Choose half-pixel or origin (or $u_0$) from the actual resampling |
| Swapping crop and resize order | Offsets are in different coordinates; the results differ |
| Reporting 0 % distortion at the centre | It is undefined (0/0) |
| "Radially monotonic, so invertible" | Tangential terms can fold the 2-D map |
| Fitting (1.26) to a wide fisheye | Use a fisheye model |
| Calling wide-angle stretching "distortion" | It is perspective; a distortion-free lens shows it too |

## References

- [S2-01] OpenCV, *Camera Calibration and 3D Reconstruction* (pixel convention, coefficient order, intrinsics).
- [S2-02] OpenCV, *Fisheye camera model*.
- [S2-03] Z. Zhang, IEEE TPAMI 2000 (bibliographic only).
- [S2-04] J. Kannala, S. S. Brandt, IEEE TPAMI 2006 (§II).
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses", 1966 (bibliographic only).
- [S2-08] OpenCV Python tutorial *Camera Calibration*.
- [S3-06] Edmund Optics, *Distortion* (percentage definition; moustache; focus dependence; parallax).
- [S4-04] P. Bourke, *Fisheye types* (secondary).

---

[← Previous: 01.8 Aberrations and Stray Light](08_Aberrations_and_Stray_Light.md) | [Contents](README.md) | [Next: 01.10 CRA, Relative Illumination, Vignetting and Color Shading →](10_CRA_Relative_Illumination_Shading.md)
