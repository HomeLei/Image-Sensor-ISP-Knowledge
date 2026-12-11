[English](../../en/01_Optics/06_PSF_LSF_MTF.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/06_PSF_LSF_MTF.md)

# 01.6 PSF、LSF 与 MTF

清晰度最有用的表达方式是把它看作空间频率的函数：一个精细正弦图案的对比度在经过光学系统和像素之后还能保留多少。本页定义 PSF → OTF → MTF 这条链路、线响应与边缘响应、衍射极限 MTF、像素孔径 MTF，以及 MTF 可以相乘的条件。MTF 的测量（斜边法）在第 10 章讨论。

> **学习目标**
>
> - 由单位积分的 PSF 推导 OTF，并说明 LSF 和 ESF 是什么。
> - 计算衍射极限 MTF 和像素孔径 MTF。
> - 知道何时可以通过相乘来级联 MTF，以及为什么这并不需要统计独立性。
> - 以正确的顺序对多色传递进行平均（先平均复数 OTF）。

## 1. 从 PSF 到 MTF

- **PSF**（点扩散函数）$h(x,y)$ 是一个点的像；在单位积分归一化下（01.5，(1.16a)），它是一个保持平均亮度的模糊核。
- **OTF**（光学传递函数）是它的二维傅里叶变换：

$$\mathrm{OTF}(\nu_x,\nu_y)=\iint h(x,y)\,e^{-i2\pi(\nu_xx+\nu_yy)}\,dx\,dy$$

由于 $\iint h=1$，无需再做归一化即有 $\mathrm{OTF}(0,0)=1$。
- **MTF**（调制传递函数）是它的模，$\mathrm{MTF}=\lvert\mathrm{OTF}\rvert$；相位部分是 PTF（相位传递函数）。负的实数 OTF（对比度反转，例如在离焦时）对应正的 MTF 和 180° 的相位。
- **LSF**（线扩散函数）是一条线的像，即 PSF 的投影：$\ell(x)=\int h(x,y)\,dy$。PSF 为单位积分时，LSF 也为单位积分，$\int\ell\,dx=1$（单位为 1/长度）。它的一维傅里叶变换就是沿 $\nu_y=0$ 的 OTF。
- **ESF**（边缘扩散函数）是单位阶跃理想直边的像，$e(x)=\int_{-\infty}^{x}\ell(t)\,dt$，从 0 上升到 1。它的导数就是这个保持单位积分且未按显示峰值缩放的 LSF，$de/dx=\ell(x)$，而不是缩放到峰值为 1 的 LSF。第 10 章的斜边法正是建立在这一关系之上。
- 对于旋转对称的 PSF，OTF 是 Hankel 变换 $2\pi\int_0^\infty h(r)\,J_0(2\pi\nu r)\,r\,dr$。

频率的单位是每毫米周期数（cy/mm）。一个线对就是一个周期，因此 lp/mm 与 cy/mm 数值相同。MTF 是偶函数：$\mathrm{MTF}(-\nu)=\mathrm{MTF}(\nu)$；计算器只接受 $\nu\ge0$。

![图 1-9. PSF、LSF 与 ESF](../../../assets/01_Optics/fig1-9_psf_lsf_esf.svg)

*图 1-9. 理论，550 nm，$N_w=2$，理想镜头。LSF 和 ESF 由衍射 MTF（截止频率以上为零）通过数值积分得到（梯形法，$[0,\nu_c]$ 上 2001 个频率节点），而不是由截断的 PSF 窗口计算；结果是数值近似，不是精确值。单位积分归一化来自 $\mathrm{OTF}(0)=1$，而不是来自绘图窗口：在 $\lvert x\rvert\le4$ µm 内 LSF 的积分约为 0.964，因为尾部延伸到窗口之外。(a) PSF 截线和 LSF，各自除以自身峰值，仅用于比较形状。(b) ESF（左轴，从 0 到 1 的阶跃）和保持单位积分且未按显示峰值缩放的 LSF，单位 1/µm（右轴，峰值 $\ell(0)=8/(3\pi\lambda N_w)\approx0.772$ µm⁻¹）；圆点是 ESF 的数值导数，落在保持单位积分且未按显示峰值缩放的 LSF 上。由 `examples/python/optics_figures.py` 生成。*

## 2. 衍射极限 MTF

圆形光瞳、非相干、单色、无像差：

$$\mathrm{MTF}_\text{diff}(\nu)=\frac2\pi\left[\arccos s - s\sqrt{1-s^2}\right]=\frac{2\phi-\sin2\phi}{\pi},\quad \phi=\arccos s,\quad s=\frac{|\nu|}{\nu_c}\le1\tag{1.19}$$

- 截止频率为 $\nu_c=1/(\lambda N_w)$（近轴；严格地为 $2\mathrm{NA}'/\lambda$，见 01.3）。在截止频率以上衍射 MTF 恰好为 0，计算器会用 `W_ABOVE_CUTOFF` 标记这样的查询频率。
- (1.19) 是两个相对平移的光瞳副本的归一化重叠面积（光瞳自相关）。近轴模型中，出瞳平面内的物理位移为 $\Delta r=\lambda z_\text{XP}\nu$，其中 $z_\text{XP}$ 是出瞳至像面的距离。除以出瞳直径得 $\Delta r/D_\text{XP}=\lambda N_w\nu=\nu/\nu_c=s$。无穷远对焦时，$z_\text{XP}=fm_p$（01.3）；只有 $z_\text{XP}=f$ 时，位移才可简写为 $\lambda f\nu$。无量纲的 $\lambda\nu$ 表示方向余弦坐标中的位移。
- **数值计算（项目约定）。** 在截止频率附近，$1-s$ 会损失有效数字。计算器直接计算 $\varepsilon=(\nu_c-\nu)/\nu_c$（由 Sterbenz 引理可知是精确的），令 $\phi=2\arcsin\sqrt{\varepsilon/2}$，并以 $x=2\phi$ 用级数求和 $x-\sin x$。返回的 binary64 截止频率就是边界；等于或高于它的频率给出精确的 0。

## 3. 像素孔径 MTF

在采样之前，每个像素在其感光区域上对光进行积分。对于宽度为 $a_x\times a_y$ 的均匀矩形孔径：

$$\mathrm{MTF}_\text{pix}(\nu_x,\nu_y)=\left\lvert\operatorname{sinc}(a_x\nu_x)\operatorname{sinc}(a_y\nu_y)\right\rvert,\qquad \operatorname{sinc}x=\frac{\sin\pi x}{\pi x}\tag{1.20}$$

- 一维：$\nu_y=0$。在全宽孔径 $a=p$ 下，奈奎斯特频率 $1/(2p)$ 处的值为 $\operatorname{sinc}(1/2)=2/\pi\approx0.637$。
- $\nu=k/a$ 处的零点是精确的。实现中使用精确约简的 $\sin(\pi x)$，因此在整数 $x$ 处结果为 0，而不是 $1.2\times10^{-16}$。
- **像素孔径不等于像素间距。** $a\le p$ 是收集光的宽度；$a>p$ 会被拒绝（`E_RANGE`）。真实像素的有效孔径包含扩散和串扰，并不是完美的矩形（第 02 章）。
- **像素 MTF 不是采样。** 孔径积分是一个平移不变的低通滤波器；其后的采样会使频谱周期复制，不属于 MTF 的一部分（01.7）。

## 4. 级联

$$\mathrm{OTF}_\text{sys}=\mathrm{OTF}_\text{opt}\cdot\mathrm{OTF}_\text{pix}\cdot\prod_k\mathrm{OTF}_k,\qquad \mathrm{MTF}_\text{sys}=\prod\lvert\mathrm{OTF}\rvert\tag{1.21}$$

条件：每一级都是**确定性的线性平移不变（LSI）**算子，所有各级都在同一坐标下表示（像面，或通过放大率换算到同一频率单位），并且它们串联作用。这由卷积定理得出；**不需要统计独立性，统计独立性也不是其原因**。采样不是平移不变的，因此 (1.21) 只描述采样之前的模糊。

**光学 MTF 与系统 MTF。** 光学 MTF 只包含镜头，并随视场位置、方位（子午/弧矢）、离焦和波长而变化。系统 MTF 是所有 LSI 级的乘积：镜头、像素孔径、光学低通滤波器（如有）以及线性处理。锐化可以使系统 MTF 超过 1（第 10 章）。

![图 1-10. MTF](../../../assets/01_Optics/fig1-10_mtf.svg)

*图 1-10. 理论，单色 550 nm，轴上，最佳焦点。三个工作 F 数下的衍射 MTF、$a=1$ µm 的像素孔径 MTF，以及 $N_w=2$ 时二者的乘积。竖线是 1 µm 像素间距对应的奈奎斯特频率。由 `examples/python/optics_figures.py` 生成。*

## 5. 多色传递

$$\mathrm{OTF}_\text{poly}(\nu)=\frac{\sum_i w_i\,\mathrm{OTF}_{\lambda_i}(\nu)}{\sum_i w_i},\qquad \mathrm{MTF}_\text{poly}=\lvert\mathrm{OTF}_\text{poly}\rvert$$

- 先对**复数** OTF 求平均，再取模。两个等权重分量的 OTF 分别为 +0.5 和 −0.5（离焦下的对比度反转）时，多色 MTF 为 0；而对模求平均会得到 0.5。
- 对于无像差的衍射 OTF（实数且非负），两种顺序结果一致；有像差或离焦时则不一致。
- 权重 $w_i$ 基于光子数：光源光子光谱 × 各透过率 × QE（01.11）。
- 计算器**仅支持单色**；`weights` 输入会被拒绝（`E_UNSUPPORTED_FIELD`）。

## 6. 与真实镜头的差异

- 真实光学 MTF 至多达到衍射极限 [S3-15]，并随视场和方位变化。
- 真实像素存在扩散和串扰；其响应不是完美的矩形。
- 测得的 MTF（第 10 章）是系统响应，还取决于采样相位。

## 7. 工程示例

**EX-6，理论。** 550 nm，$N_w=2$，1 µm 像素间距，全宽孔径：

```python
# Run from examples/python
from optics import calculate

r = calculate("diffraction_mtf", {"lambda_nm": 550, "N_w": 2, "pitch_um": 1.0,
                                  "nu_cy_mm": [0, 250, 500, 909.09, 1000, 2000]})
v = r["v"]
print("cutoff =", round(v["cutoff_cy_mm"], 3), "cy/mm")
print("MTF at Nyquist:", {k: round(x, 4) for k, x in v["mtf_at_nyquist"].items()})
print("diffraction:", [round(x, 4) for x in v["mtf_diff"]])
print("pixel      :", [round(x, 4) for x in v["mtf_pix"]])
print([n for n in r["notes"] if n[1] == "W_ABOVE_CUTOFF"])
```

输出：

```text
cutoff = 909.091 cy/mm
MTF at Nyquist: {'diff': 0.3368, 'pix': 0.6366, 'product': 0.2144}
diffraction: [1.0, 0.6543, 0.3368, 0.0, 0, 0]
pixel      : [1.0, 0.9003, 0.6366, 0.0986, 0, 0]
[['warn', 'W_ABOVE_CUTOFF', 'nu_cy_mm[4]'], ['warn', 'W_ABOVE_CUTOFF', 'nu_cy_mm[5]']]
```

在奈奎斯特频率（500 cy/mm）处，理想乘积为 $0.337\times0.637=0.214$。在 909.09 cy/mm（略低于截止频率）处，衍射 MTF 很小但不为零（四舍五入为 0.0）。在 1000 和 2000 cy/mm 处它恰好为 0 并被标记；像素 MTF 在这两处也为 0，因为对于 $a=1$ µm，1000 和 2000 cy/mm 正是 sinc 的零点。

## 计算器 {#calculator}

衍射、MTF 与采样计算器（Tool C）位于 [01.7](07_Sampling_Nyquist_Aliasing.md#calculator) 页面；它计算的是相同的曲线。

## 8. 常见错误

| 错误 | 纠正 |
|---|---|
| 使用峰值归一化的 PSF 之后，再用零频处的值对 OTF 归一化 | 使用单位积分的 PSF；此时 OTF(0) = 1 |
| “因为各级相互独立”而把 MTF 相乘 | 相乘源于 LSI 级联，而不是独立性 |
| 把混叠计入 MTF 乘积 | 采样不是平移不变的；混叠在 01.7 中处理 |
| 对 MTF 按波长求平均 | 对复数 OTF 求平均，再取模 |
| 在截止频率以上画出非零的光学 MTF | 对于 $\nu\ge\nu_c$，衍射 MTF 恰好为 0 |
| 不加说明地把像素间距当作像素孔径 | $a=p$ 是全宽假设；需明确说明 |

## 参考资料

- [S1-03] J. W. Goodman, *Introduction to Fourier Optics*；[S1-04] G. D. Boreman, *Modulation Transfer Function in Optical and Electro-Optical Systems*（仅书目信息）。
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*（式 (4)–(6)）。
- [S3-15] Imatest, *Diffraction and optimum aperture*。
- [S3-16] R. Juergens, OPTI 517 *Image Quality*（部分）。
- [S3-17] Opticks documentation, *Static Contributors to the MTF: Detector*。
- [S3-24] SPIE excerpt, *Diffraction MTF*（部分）；[S3-25] J. A. Shaw, EELE582（部分）。

---

[← 上一节：01.5 衍射与艾里斑](05_Diffraction_and_Airy_Disk.md) | [目录](README.md) | [下一节：01.7 空间采样、奈奎斯特频率与混叠 →](07_Sampling_Nyquist_Aliasing.md)
