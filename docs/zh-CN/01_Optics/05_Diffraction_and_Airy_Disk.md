[English](../../en/01_Optics/05_Diffraction_and_Airy_Disk.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/05_Diffraction_and_Airy_Disk.md)

# 01.5 衍射与艾里斑

即使是完美的镜头，也无法把一个点聚焦成一个点：有限大小的光瞳会把光衍射成艾里图样。它的大小与波长和工作 F 数成正比，并决定光学分辨率的上限。本页用三种归一化写出该图样，给出第一暗环、FWHM 和环围能量，并解释为什么“艾里斑大于一个像素”不是分辨率判据。

> **学习目标**
>
> - 写出艾里振幅、峰值归一化强度和单位积分 PSF（点扩散函数），以及它们的单位。
> - 正确使用常数 1.21967（半径）、2.43934（直径）、1.02899（FWHM）和 0.83778（第一暗环内的能量）。
> - 解释为什么艾里直径与像素间距之比不能决定更小的像素是否有用。

## 1. 艾里图样

令 $\alpha=\pi/(\lambda N_w)$，$v=\alpha r$，其中 $r$ 是像面内的半径。同一个图样由四个必须区分开的量来描述：

| 量 | 表达式 | 中心值 | 单位 |
|---|---|---|---|
| 归一化振幅 | $A(r)=\dfrac{2J_1(\alpha r)}{\alpha r}$ | 1 | 1 |
| 峰值归一化强度 | $I(r)/I_0=\left[\dfrac{2J_1(\alpha r)}{\alpha r}\right]^2$ (1.16) | 1 | 1 |
| 单位积分二维 PSF | $h(r)=\dfrac{\alpha^2}{4\pi}\left[\dfrac{2J_1(\alpha r)}{\alpha r}\right]^2$ (1.16a) | $\alpha^2/(4\pi)$ | µm⁻² |
| 环围能量 | $\mathrm{EE}(v)=1-J_0^2(v)-J_1^2(v)$ | 0 → 1 | 1 |

$$\frac{I(r)}{I_0}=\left[\frac{2J_1(\alpha r)}{\alpha r}\right]^2\tag{1.16}$$

$$h(r)=\frac{\alpha^2}{4\pi}\left[\frac{2J_1(\alpha r)}{\alpha r}\right]^2,\qquad \iint h\,dA=1\tag{1.16a}$$

- $J_0$、$J_1$ 是第一类贝塞尔函数。在中心处 $2J_1(v)/v\to1$，$J_0(0)=1$；计算器使用这些极限值，而不是计算 0/0。
- **归一化。** $\int_0^\infty[2J_1(v)/v]^2\,2\pi r\,dr=4\pi/\alpha^2$，因此 (1.16a) 在整个平面上的积分为 1。只有单位积分 PSF 才能与图像卷积而不改变其均值；也只有它的傅里叶变换才是零频处值为 1 的 OTF（01.6）。
- 示例：550 nm，$N_w=2$：$\alpha=2.85599$ µm⁻¹，$h(0)=0.649089$ µm⁻²。

**假设。** 无像差；圆形、无遮挡、均匀照明的光瞳；单色非相干光；像面位于近轴焦点；远场（夫琅禾费）；近轴（$N_w$ 不是非常小）。

## 2. 第一暗环、FWHM 与环围能量

$$r_1=\frac{j_{1,1}}{\pi}\lambda N_w=1.21967\,\lambda N_w,\qquad D_\text{Airy}=2r_1=2.43934\,\lambda N_w\tag{1.17}$$

$$\mathrm{FWHM}=1.02899\,\lambda N_w,\qquad \mathrm{EE}(r_1)=1-J_0^2(j_{1,1})=0.83778\tag{1.18}$$

- $j_{1,1}=3.8317059702$ 是 $J_1$ 的第一个正零点。振幅和强度在 $r_1$ 处都为零。
- **半径与直径。** “1.22 λN”是第一暗环的半径 [S3-15]；“2.44 λN”是它的直径 [S3-03]。把两者混淆，会使后面的每一次比较都减半或加倍。
- 约 83.8 % 的能量位于第一暗环之内；其余在各个环中。

![图 1-8. 艾里图样](../../../assets/01_Optics/fig1-8_airy_pattern.svg)

*图 1-8. 理论，550 nm，$N_w=2$。(a) 振幅和峰值归一化强度随半径的变化，标出 $r_1$ 和 FWHM。(b) 以 $\log_{10}(I/I_0)$ 表示的二维强度，并带 1 µm 网格作为尺度，以便看清各环；贝塞尔函数是计算得到的，不是手绘的。由 `examples/python/optics_figures.py` 生成。*

## 3. 艾里斑与像素

艾里直径与像素间距之比常被当作“分辨率判据”。它并不是（**项目约定**）：

- 设 $Q=\lambda N_w/p$（01.7），则 $D_\text{Airy}/p=2.4393397825\,Q$。艾里直径在 $Q\approx0.409947$ 时等于一个像素，在 $Q=2$ 时约跨 4.88 个像素。
- 更细的像素是否还能记录新的细节，取决于光学通带（直到截止频率 $1/(\lambda N_w)$）是否超出奈奎斯特频率 $1/(2p)$，这正是 01.7 用 $Q$ 回答的问题。在 $Q=1$ 时，一个“大于一个像素”的艾里斑仍然会留下高于奈奎斯特频率的光学频率。
- 更小的像素还会改变像素 MTF 和噪声（第 04 章），因此工程上的权衡需要的不仅仅是这个比值。

## 4. 与真实镜头的差异

- **多色光：** 每个波长都有自己的图样；系统 PSF 是它们的加权和（01.6）。短波长得到更小的艾里斑。
- **中心遮挡**（反射式镜头）和**多边形光圈**会改变环的图样。
- **像差**会把能量从核心移出；真实镜头最好也只能达到衍射受限。
- 常见说法“2.44 λN，在 550 nm 和 f/2 时约 2.7 µm”是正确的（精确值为 2.683 µm）。

## 5. 工程示例

**EX-5，理论。** 550 nm，$N_w=2.8$，像素间距 0.7 µm：

```python
# Run from examples/python
from optics import calculate

v = calculate("diffraction_mtf", {"lambda_nm": 550, "N_w": 2.8, "pitch_um": 0.7, "nu_cy_mm": [0]})["v"]
print("Airy r1 =", round(v["airy_r1_um"], 4), "um, diameter =", round(v["airy_diameter_um"], 4), "um")
print("FWHM =", round(v["fwhm_um"], 4), "um, first-ring energy =", v["ee_first_ring"])
print("unit-integral PSF peak =", round(v["psf_peak_per_um2"], 5), "per um^2")
print("diameter / pitch =", round(v["airy_diameter_over_pitch"], 3), " Q =", round(v["Q"], 4), v["regime"])
print("cutoff =", round(v["cutoff_cy_mm"], 2), "Nyquist =", round(v["nyquist_cy_mm"], 2), "cy/mm")
```

输出：

```text
Airy r1 = 1.8783 um, diameter = 3.7566 um
FWHM = 1.5847 um, first-ring energy = 0.8377848691733144
unit-integral PSF peak = 0.33117 per um^2
diameter / pitch = 5.367  Q = 2.2 Q>2
cutoff = 649.35 Nyquist = 714.29 cy/mm
```

艾里直径约覆盖 5.4 个像素。在理想单色模型中，光学截止频率（649 cy/mm）低于奈奎斯特频率（714 cy/mm），因此通带位于第一奈奎斯特区之内；01.7 解释了这意味着什么、不意味着什么。

## 6. 常见错误

| 错误 | 纠正 |
|---|---|
| 把 1.22 λN 称为艾里“直径” | 1.22 λN 是半径；直径是 2.44 λN |
| 把峰值归一化强度当作卷积用的 PSF | 使用单位积分 PSF (1.16a)，单位为 µm⁻² |
| 把截断的数值窗口显示为“已归一化” | (1.16a) 在整个平面上积分为 1；有限窗口捕获的能量更少 |
| “艾里斑大于一个像素，所以更小的像素没用” | 通过 $Q$ 比较截止频率与奈奎斯特频率（01.7） |
| 在近距离对焦时使用名义 $N$ | 使用工作 $N_w$（01.3） |

## 参考资料

- [S1-02] M. Born, E. Wolf, *Principles of Optics*（仅书目；标量衍射背景）。
- [S3-03] Edmund Optics, *The Airy Disk and Diffraction Limit*（直径 $\approx2.44\lambda(f/\#)$）。
- [S3-14] 田纳西大学 Phys222 与 KTH 讲义（艾里图样）。
- [S3-15] Imatest, *Diffraction and optimum aperture*（半径 $1.22\lambda N$）。
- 常数 1.21967 和 $\alpha^2/(4\pi)$ 分别由 $j_{1,1}/\pi$ 和归一化积分得到（在此推导并经数值核对）。

---

[← 上一节：01.4 对焦与景深](04_Focus_and_Depth_of_Field.md) | [目录](README.md) | [下一节：01.6 PSF、LSF 与 MTF →](06_PSF_LSF_MTF.md)
