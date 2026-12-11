[English](../../en/01_Optics/02_Sensor_Format_Focal_Length_FOV.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/02_Sensor_Format_Focal_Length_FOV.md)

# 01.2 传感器尺寸、焦距与视场角

视场角（FOV）由两个长度决定：实际读出的感光区域的尺寸，以及像距。本页定义有效感光区，解释为什么“光学格式”名称不是尺寸，规定裁剪、合并和缩放的顺序，并给出无限远和有限物距下直线投影与鱼眼投影的视场角方程，包括偏心的感兴趣区域（ROI）。

> **学习目标**
>
> - 由像素数和像素间距计算有效感光区，并区分像素间距、像素孔径和输出采样间距。
> - 按固定顺序执行裁剪 → 合并 → 缩放，并说明每一步改变哪些量。
> - 在无限远和有限物距下计算直线投影视场角，以及目标视场角对应的焦距。
> - 了解各鱼眼投影的角度定义域，以及为什么偏心 ROI 没有唯一的对角视场角。

## 1. 有效感光区

$$W=N_x p_x,\quad H=N_y p_y,\quad D=\sqrt{W^2+H^2}\tag{1.5}$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $N_x$, $N_y$ | 当前读出模式使用的有效像素数 | 1 |
| $p_x$, $p_y$ | 原生像素间距 | µm（在 (1.5) 中换算为 mm） |
| $W$, $H$, $D$ | 有效感光区的宽度、高度、对角线 | mm |

“有效感光区”指构成当前模式输出图像的像素，不含光学黑行和光学黑列。数据手册会列出总区域、有效区域、工作区域和推荐区域；应使用与输出图像相符的那一个。第 03 章（03.2、03.6）解释了模拟裁剪和输出尺寸；这里适用相同的规则。

**尺寸的两种来源（项目约定）。** 尺寸可以用像素数和像素间距给出，也可以用数据手册中的宽度和高度给出。如果两者都给出，它们必须在相对 $10^{-9}$ 以内一致；否则计算器报告 `E_INPUT_CONFLICT`。只给出宽度和高度时，所有依赖像素间距的结果（像素焦距、奈奎斯特频率、$Q$、输出间距）都为 N/A，并附 `I_NO_PITCH`。

### 光学格式不是尺寸

1/2.3" 或 2/3" 之类的名称来自 Vidicon 摄像管的外径。它们无法通过任何公式换算成传感器尺寸 [S3-08]。一个二手来源给出了粗略规则“格式 ≈ 对角线 × 3/2”以及表格数值（Type 1 ≈ 15.9 mm 对角线，Type 1/2.3 ≈ 7.8 mm）[S4-01]，而且各厂商对这些名称的使用并不一致。例如，Edmund Optics 列出 1/2" 的水平尺寸为 6.4 mm，2/3" 为 8.8 mm [S3-01]；这些只是实例，不是公式。**项目约定：** 计算器绝不从格式字符串推导尺寸（`E_FORMAT_NOT_DIMENSION`）。请使用像素数和像素间距，或数据手册中的有效感光区尺寸。

## 2. 裁剪、合并与缩放

顺序是固定的，且各步骤不可交换（**项目约定**）：

1. **裁剪（ROI）** 从 `crop_x0, crop_y0` 开始选取 `crop_n_x × crop_n_y` 个原生像素。它改变物理有效感光区、视场角和物方覆盖范围。没有显式起点时，裁剪必须居中，这要求差值 $N-N_\text{crop}$ 为偶数。
2. **整除检查。** 裁剪后的像素数必须能被合并因子 $k$ 整除。计算器不会丢弃最后一行或一列，因为各传感器的处理方式不同（**厂商参数**）。
3. **$k\times k$ 合并**得到 $N/k$ 个输出像素，采样间距为 $kp$。物理有效感光区保持不变。
4. **缩放**（纯数字处理）只改变输出采样数和输出采样间距 $W/N_\text{out}$，两个轴上可以不同。它**不**改变物理尺寸、视场角、物方覆盖范围或物理像素孔径。

由此得到三种不同的“像素尺寸”：

| 量 | 含义 | 被谁改变 |
|---|---|---|
| 原生间距 $p$ | 物理像素之间的间距 | 无（由传感器固定） |
| 像素孔径 $a\le p$ | 集光区域的宽度；决定采样前的像素 MTF（01.6） | 在本模型中无；合并像素的有效孔径取决于电荷或数值的合并方式（**厂商参数**） |
| 输出采样间距 | 传感器上输出采样点之间的间距 | 合并、缩放 |

输出采样间距决定输出图像的奈奎斯特频率（01.7）。缩放还会施加其自身的重采样滤波器，其传递函数在此不作建模。

## 3. 直线投影视场角

![图 1-4. 视场角与投影](../../../assets/01_Optics/fig1-4_fov_and_projections.svg)

*图 1-4. 理论。(a) 4 × 3 mm 有效感光区在无穷远对焦时的水平、垂直和对角直线投影视场角。(b) $f=1$ mm 时五种投影的像高。虚线标出等立体角投影（$r=2f$）和正交投影（$r=f$）的终点。由 `examples/python/optics_figures.py` 生成。*

视场角用射向前节点的光线确定：它从后节点射出时与光轴的夹角不变（在空气中节点位于主平面上），因此像高为 $r=s_i\tan\theta$。这条节点光线是近轴作图辅助，一般不是主光线（01.1）。物体在无穷远时，同一视场点的所有光线相互平行，因此无论在哪里测量，角度都相同；物距有限时，(1.3) 使用这个以节点为顶点的角度：

$$\mathrm{FOV}_d = 2\arctan\frac{d}{2\,s_i},\qquad s_i=\frac{f\,s_o}{s_o-f}\ \ (s_o\ \text{finite}),\qquad s_i=f\ \ (s_o=\infty)\tag{1.3}$$

$$g=\frac{d}{2\tan(\mathrm{FOV}_d/2)},\qquad f=\begin{cases}\dfrac{s_o\,g}{s_o+g}, & s_o\ \text{finite}\\[4pt] g, & s_o=\infty\end{cases}\tag{1.4}$$

- $d$ 是有效感光区沿所选方向（H、V 或 D）的尺寸，FOV 是全角。
- $g$ 是达到目标视场角所需的像距；(1.4) 随后对 $f$ 求解薄透镜方程 (1.1)。在有限物距下使用 $f=g$，等于把无穷远分支用错了地方。
- 有限距离下的物方覆盖范围（薄透镜）为 $W_o=d\,s_o/s_i$。
- 对同一 $f$，对焦更近会使 $s_i$ 变长、视场角变窄（01.1，“呼吸效应”）。

**参考平面。** $s_o$ 从前主平面起算，$s_i$ 从后主平面起算。对薄透镜，两者都是透镜平面，入瞳也在那里，因此视场角的顶点与物距的原点重合。对厚透镜，顶点是入瞳，它通常与前主平面不重合 [S3-01]。计算器使用薄透镜模型，并附 `W_MODEL_IDEAL`。机械工作距离必须先用厂商给出的“前主平面到镜头前端”的距离换算成 $s_o$。

**假设。** 无畸变的直线投影（真实镜头标称的视场角通常包含畸变 [S3-01]，因此无法用 (1.3) 从中反推出 $f$）；有效感光区以光轴为中心（偏心 ROI 见下文）；薄透镜。

## 4. 鱼眼投影

鱼眼镜头并不是“畸变很强的直线投影镜头”；它遵循另一种投影函数 $r(\theta)$，其中 $r$ 是像高，$\theta$ 是物方半角 [S2-04]：

| 投影 | $r(\theta)$ | $\theta(r)$ | 允许的半角 | 允许的像高 |
|---|---|---|---|---|
| 直线投影 | $f\tan\theta$ | $\arctan(r/f)$ | $[0°,90°)$ | 任意有限值 |
| 等距投影 | $f\theta$ | $r/f$ | $[0°,180°)$ | $r<\pi f$ |
| 等立体角投影 | $2f\sin(\theta/2)$ | $2\arcsin(r/2f)$ | $[0°,180°)$ | $r<2f$ |
| 体视投影 | $2f\tan(\theta/2)$ | $2\arctan(r/2f)$ | $[0°,180°)$ | 任意有限值 |
| 正交投影 | $f\sin\theta$ | $\arcsin(r/f)$ | $[0°,90°]$ | $r\le f$ |

- 全视场角为 $2\theta$，可以超过 180°（等距投影，$f=0.75$ mm、4 × 3 mm 时水平视场角为 305.58°）。
- 像高超出定义域的轴为 N/A，并附 `W_PROJECTION_AXIS_DOMAIN`；所有轴都超出时为 `E_PROJECTION_DOMAIN`。
- 无穷远处的反算：等距 $f=R/\theta$，等立体角 $f=R/(2\sin\tfrac\theta2)$，体视 $f=R/(2\tan\tfrac\theta2)$，正交 $f=R/\sin\theta$，其中 $R=d/2$，$\theta$ 为目标半角。
- **项目约定：** 只有直线投影接受有限物距；有限 $s_o$ 的鱼眼返回 `E_FINITE_CONJUGATE_UNSUPPORTED`。本章不提供有限共轭的鱼眼模型。

## 5. 偏心 ROI

计算器假设原生有效阵列的中心位于光轴上。对于一个有 $N$ 个原生像素、间距为 $p$（mm）的轴，从 $x_0$ 开始、包含 $n$ 个像素的裁剪区域，其物理边界为

$$L=(x_0-N/2)\,p,\qquad R=(x_0+n-N/2)\,p$$

该轴上的直线投影角跨度为 $\operatorname{atan2}(R,s_i)-\operatorname{atan2}(L,s_i)$，在有限物距下使用实际的 $s_i$。合并和缩放不会移动这些边界。当某个轴偏心时：

- 计算直线投影的 H 和 V 跨度，但**对角视场角为 N/A**，因为对角线的两半不同，没有单个数值可以描述它们；
- **所有鱼眼视场角均为 N/A**；
- **任何反算（目标视场角对应的焦距）都被拒绝**，返回 `E_FOV_DOMAIN`：单个目标角度无法定义一个不对称的跨度；
- 附 `I_FOV_ASYMMETRIC`。N/A 绝不显示为 0。

裁剪后的输出主点是像素坐标；它由 01.9 的内参变换计算，而不是在这里推断。

## 6. 与真实镜头的差异

- 真实镜头是某种投影加上畸变；标称视场角通常包含畸变，并取决于像圈。
- 视场角的顶点是入瞳，而不是镜头前端 [S3-01]。
- 内对焦镜头在对焦时会改变 $f$，从而改变呼吸效应。

## 7. 工程示例

**EX-1，理论。** 一个 4000 × 3000、像素间距 1 µm 的传感器需要 90° 的水平视场角。

```python
# Run from examples/python
from optics import calculate

sensor = {"n_x": 4000, "n_y": 3000, "pitch_um": 1.0}
inf = calculate("geometry", dict(sensor, target_fov_deg=90, fov_axis="h"))["v"]
print("infinity focus: f =", inf["f_mm_for_target"], "mm")
near = calculate("geometry", dict(sensor, target_fov_deg=90, fov_axis="h", s_o_mm=10))["v"]
print("object at 10 mm: f =", near["f_mm_for_target"], "mm, s_i =", near["s_i_mm"], "mm")
wrong = calculate("geometry", dict(sensor, f_mm=2, s_o_mm=10))["v"]
print("f = 2 mm used at 10 mm: HFOV =", round(wrong["hfov_deg"], 2), "deg")
```

输出：

```text
infinity focus: f = 2.0000000000000004 mm
object at 10 mm: f = 1.6666666666666672 mm, s_i = 2.000000000000001 mm
f = 2 mm used at 10 mm: HFOV = 77.32 deg
```

精确值为 2 mm 和 5/3 mm；最后几位数字是 binary64 舍入造成的。在 10 mm 处使用无穷远的结果会损失将近 13° 的视场。

**裁剪、合并与缩放，理论。**

```python
# Run from examples/python
from optics import calculate

r = calculate("geometry", {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "f_mm": 4,
                           "crop_n_x": 3998, "crop_n_y": 2998, "binning": 2,
                           "resize_out_n_x": 1000, "resize_out_n_y": 750})
v = r["v"]
print("active area:", v["width_mm"], "x", v["height_mm"], "mm")
print("native pitch:", v["native_pitch_um"], "um; binned:", v["binned_n_x"], "x", v["binned_n_y"],
      "at", v["binned_pitch_um"], "um")
print("output:", v["out_n_x"], "x", v["out_n_y"], "samples, pitch",
      v["out_sample_pitch_x_um"], "x", v["out_sample_pitch_y_um"], "um")
print("HFOV:", round(v["hfov_deg"], 4), "deg; fx =", v["fx_px"], "px")
```

输出：

```text
active area: 3.998 x 2.998 mm
native pitch: 1.0 um; binned: 1999.0 x 1499.0 at 2.0 um
output: 1000.0 x 750.0 samples, pitch 3.998 x 3.997333333333333 um
HFOV: 53.1072 deg; fx = 1000.5002501250626 px
```

裁剪决定面积（以及视场角）；合并得到 2 µm 的采样；缩放使两个轴上的输出间距略有不同。视场角与仅做裁剪时相同。$f_x$ 以输出像素为单位。

**偏心 ROI，理论。** 在 4000 像素宽的一行中，从第 1000 列开始裁剪 3000 像素，偏心 500 像素。

```python
# Run from examples/python
from optics import calculate

roi = {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "f_mm": 4, "crop_x0": 1000, "crop_n_x": 3000}
r = calculate("geometry", roi)
print("H:", round(r["v"]["hfov_deg"], 4), "V:", round(r["v"]["vfov_deg"], 4), "D:", r["v"]["dfov_deg"])
print([n for n in r["notes"] if n[1] != "W_MODEL_IDEAL"])
fish = calculate("geometry", dict(roi, projection="equidistant"))["v"]
print("equidistant, off-centre:", fish["hfov_deg"], fish["vfov_deg"], fish["dfov_deg"])
inv = calculate("geometry", {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "crop_x0": 1000,
                             "crop_n_x": 3000, "target_fov_deg": 60, "fov_axis": "h"})
print("inverse on an off-centre ROI:", inv["invalid"], inv["notes"][-1])
```

输出：

```text
H: 40.6013 V: 41.1121 D: None
[['info', 'I_FOV_ASYMMETRIC']]
equidistant, off-centre: None None None
inverse on an off-centre ROI: ['target_fov_deg'] ['err', 'E_FOV_DOMAIN', 'target_fov_deg']
```

偏心跨度（40.60°）小于同宽度的居中跨度（41.11°，这里以 V 显示，因为垂直轴未裁剪且高 3000 像素）。`None` 即 N/A。

## 计算器 {#calculator}

工具 A 计算有效感光区、裁剪/合并/缩放的影响、视场角以及目标视场角对应的焦距。第二个面板计算裁剪和缩放下的内参变换（01.9）。结果来自理想薄透镜模型。

<div class="timing-calc optics-calc" data-optics-calculator="geometry" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 8. 常见错误

| 错误 | 纠正 |
|---|---|
| 从“1/2.3 英寸”推导传感器尺寸 | 这个名称不是尺寸；请使用像素数 × 像素间距或数据手册中的有效感光区 |
| 在近距离使用 $f=d/(2\tan(\mathrm{FOV}/2))$ | 那是无穷远分支；有限距离下请使用 (1.4) |
| 以为缩放会改变视场角 | 缩放只改变输出采样间距 |
| 把合并后的间距当作像素孔径 | 合并像素的孔径取决于合并方式 |
| 为偏心裁剪计算对角视场角 | 它为 N/A；H 和 V 跨度是不对称的和 |
| 把物方视场角当作光到达传感器的角度 | 到达传感器的角度是 CRA（01.10） |

## 参考资料

- [S3-01] Edmund Optics, *Understanding Focal Length and Field of View*（(1.3) 的条件；顶点位于入瞳；格式示例）。
- [S3-08] Edmund Optics, *Imaging Electronics 101*（光学格式的命名）。
- [S4-01] R. Butler, DPReview, "Making sensor sizes less misleading"（二手来源；格式表格数值）。
- [S2-04] Kannala and Brandt, 2006（投影函数）。

---

[← 上一节：01.1 成像光学基础](01_Imaging_Optics_Fundamentals.md) | [目录](README.md) | [下一节：01.3 光圈、F 数、T 值与像面照度 →](03_Aperture_F_Number_T_Stop.md)
