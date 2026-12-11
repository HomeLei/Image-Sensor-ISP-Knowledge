[English](../../en/01_Optics/11_Spectral_Response_and_Filters.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/11_Spectral_Response_and_Filters.md)

# 01.11 光谱响应与滤光片

一个颜色通道记录的是若干光谱的乘积在波长上的积分：光源、镜头透过率、红外截止滤光片、彩色滤光片（CFA）以及光电二极管的量子效率（QE）。本页说明每个光谱量的单位，说明为什么在乘以 QE 之前必须把能量光谱换算为光子光谱，提醒不要重复计入 CFA，并描述干涉滤光片的截止边如何随角度移动，以及常用公式在什么条件下适用。

> **学习目标**
>
> - 把能量光谱、光子光谱和相对光子权重区分开，并把光谱功率与光谱辐照度区分开。
> - 在非均匀波长网格上以正确的单位计算光谱链积分。
> - 当厂商 QE 已经包含 CFA 或红外截止滤光片的透过率时，避免重复计入。
> - 只在其来源条件内使用干涉滤光片角度偏移公式，并区分滤光片的入射角与 CRA。

## 1. 光谱量与单位

| 量 | 符号 | 单位 | 关系 |
|---|---|---|---|
| 能量（辐射度）光谱 | $S_E(\lambda)$ | W/nm（功率）或 W/(m²·nm)（辐照度） | 由数据手册和光谱仪给出 |
| 光子光谱 | $S_p(\lambda)$ | photons/(s·nm) 或 photons/(s·m²·nm) | $S_p=S_E\,\dfrac{\lambda}{hc}$ |
| 相对光子权重 | $w_p(\lambda)$ | 1 | 与 $S_p$ 成正比；仅用于相对比较 |

- **QE** $\eta$ 是每个**入射光子**产生的电子数（外量子效率，在第 02 章中定义）。
- **能量与光子。** 700 nm 光子携带的能量是 400 nm 光子的 4/7。因此，功率相同时，700 nm 处的光子数是 400 nm 处的 1.75 倍。直接用能量光谱乘以 QE 会得到错误的比例。
- **功率与辐照度。** W/nm 积分得到每秒电子数；W/(m²·nm) 积分得到每秒每平方米电子数。对于均匀辐照度，需乘以有效收集面积。不要用几何像素面积代替未定义的有效收集面积。

## 2. 光谱链

$$\dot N_e=\int S_E(\lambda)\frac{\lambda}{hc}\,\tau_\text{lens}(\lambda)\,\tau_\text{IR}(\lambda)\,T_c(\lambda)\,\eta(\lambda)\,d\lambda\tag{1.31}$$

- 使用光子光谱 $S_p$ 时，去掉 $\lambda/(hc)$。
- 使用相对光子权重时，结果是一个**以 nm 为单位的相对通道响应**（无量纲权重在 nm 上积分）。它只能与相同定义下的结果比较。在同一网格上除以 $\int w_p\,d\lambda$ 可得到一个无量纲比值。
- $h=6.62607015\times10^{-34}$ J·s，$c=299792458$ m/s（精确的 SI 值）；在 $\lambda/(hc)$ 中 $\lambda$ 以米为单位，而对于每 nm 的光谱，积分步长仍以 nm 为单位。

**数值积分。** 在任意严格递增的网格上使用梯形法则，权重 $w_i=\tfrac12(\lambda_{i+1}-\lambda_{i-1})$，端点权重为 $\tfrac12(\lambda_1-\lambda_0)$ 和 $\tfrac12(\lambda_n-\lambda_{n-1})$。在 400/410/500 nm 网格上，权重为 5/50/45 nm。积分只覆盖网格范围；不做外推，也不补零。

**重复计入。** 厂商的**分通道 QE** 已经包含 CFA（以及微透镜）；再乘以 $T_c$ 就会把 CFA 计入两次。**单色（无 CFA）QE** 则必须乘以 $T_c$。要说明使用的是哪一种，以及模组 QE 是否已经包含红外截止滤光片。

![图 1-20. 光谱链](../../../assets/01_Optics/fig1-20_spectral_chain.svg)

*图 1-20. 理论，使用示例曲线，并非真实镜头或传感器。相对光子权重、镜头透过率、红外截止、绿色 CFA 和 QE（无 CFA）的乘积积分为 64.575 nm；除以权重在 300 nm 网格上的积分后，无量纲响应为 0.21525。由 `examples/python/optics_figures.py` 生成。*

**硅。** 硅的吸收可延伸到约 1100 nm（禁带宽度约 1.12 eV）[S3-20]；一份公开的光电二极管规格显示其响应范围为 350 到 1100 nm，峰值在 980 nm 附近 [S3-19]（单一器件，厂商参数）。因此，没有红外截止滤光片时，传感器会响应人眼看不见的近红外光，从而使颜色偏移；这就是可见光相机使用红外截止滤光片的原因。

## 3. 红外截止滤光片与角度偏移

反射式（干涉）红外截止滤光片是薄膜堆叠。随着入射角（AOI）增大，它们的光谱特征会向较短波长移动：

$$\lambda(\theta)=\lambda_0\sqrt{1-\left(\frac{n_0\sin\theta}{n_\text{eff}}\right)^2}\tag{1.30}$$

| 符号 | 含义 |
|---|---|
| $\theta$ | 滤光片处的局部入射角，从滤光片表面法线量起 |
| $n_0$ | 入射介质的折射率（空气：1） |
| $\lambda_0$ | 正入射时某个**指定光谱特征**的波长（带通中心、截止边的 50 % 点等） |
| $n_\text{eff}$ | 膜层对该特征和偏振的有效折射率（**厂商参数**） |

**适用条件。**

- Andover 针对**全介质 Fabry–Perot 带通滤光片的中心波长**，在**准直光、入射角不超过 15°** 的条件下给出这一形式 [S3-18]。它针对会聚光的规则（计算偏移量后减半，适用于不超过 20° 的锥角）假定光锥的中心光线是正入射的，因此不适用于中心光线倾斜的离轴光束。
- Alluxa 针对**较小角度的准直光**给出相同形式，未给出数值限制，并指出 $n_\text{eff}$ 取决于设计、波长和偏振，必须针对每种设计、偏振和光谱特征分别确定 [S3-26]。在较大角度下，s 偏振和 p 偏振会分离：截止边对二者的移动量不同，平均偏振曲线在 50 % 附近出现台阶，通带变形，透过率下降。
- 因此，本章只把 (1.30) 作为一个有限的近似使用，条件为：空气、准直光、给定 $n_\text{eff}$ 的指定特征，以及 $\theta\le15°$。带通中心的 $n_\text{eff}$ 不能移用到红外截止边。真实红外截止滤光片的角度特性必须来自厂商的角度分辨透过率数据（**厂商参数**）。

**滤光片 AOI 不等于 CRA。** AOI 从滤光片的表面法线量起。它取决于滤光片的位置（在镜头内部、在传感器保护玻璃上，或镀在弯曲的镜片上）。只有当滤光片是垂直于光轴的平面滤光片，并且位于像方主光线仍保持该角度的位置时，主光线的 AOI 才等于 CRA。此外，每个像点接收的是一个会聚光锥，而不是一条准直光线。

![图 1-21. 滤光片角度偏移](../../../assets/01_Optics/fig1-21_filter_angle_shift.svg)

*图 1-21. 理论，示例值 $\lambda_0=650$ nm，$n_\text{eff}=1.8$（无来源；按带通中心理解），只在 0–15° 准直范围内绘制：0°、10° 和 15° 时分别为 650、646.968 和 643.246 nm。由 `examples/python/optics_figures.py` 生成。*

同一表达式在 30° 处的计算结果为 624.42 nm。该数值位于**公式的定义域之外**，不是对任何真实红外截止滤光片的预测。

**后果。** 反射式红外截止边在图像四角处向较短波长移动，会在那里滤除更多红光，这是色彩阴影的光学来源之一（01.10）；其大小取决于实际的 AOI 分布和膜层。吸收式（蓝玻璃）滤光片的工作机制不同，角度依赖性较弱；其定量来源仍为 **[To verify]**，因此这里只作定性比较。

## 4. 与真实元件的差异

- 真实的光谱曲线是厂商数据；本章中的曲线是合成示例。
- QE 随温度变化（**厂商参数**）。
- (1.31) 假设系统是线性的且为正入射；角度效应在第 3 节中描述。

## 5. 工程示例

**理论，示例曲线。**

```python
# Run from examples/python
from optics.spectrum import integrate_spectrum

lam = [400, 450, 500, 550, 600, 650, 700]
curves = dict(lens_transmission=[0.9] * 7, ir_cut=[1, 1, 1, 1, 1, 0.5, 0], cfa=[0, .1, .6, .9, .5, .1, 0])
qe = [.5, .6, .7, .7, .6, .5, .4]
print(integrate_spectrum(lam, [1] * 7, qe, kind="relative", **curves))
print(integrate_spectrum(lam, [1] * 7, qe, kind="relative", normalize=True, **curves))
# 1 nW in a 1 nm band centred at 400 nm and at 700 nm, QE = 1: electrons scale with wavelength
rates = {}
for l0 in (400, 700):
    rates[l0] = integrate_spectrum([l0 - 0.5, l0 + 0.5], [1e-9, 1e-9], [1, 1], kind="power")
    print(l0, "nm:", rates[l0])
print("ratio:", rates[700]["value"] / rates[400]["value"])
try:
    integrate_spectrum(lam, [1] * 7, qe, kind="relative", cfa=curves["cfa"], qe_includes_cfa=True)
except ValueError as error:
    print("rejected:", error)
```

输出：

```text
{'value': 64.575, 'unit': 'nm'}
{'value': 0.21525, 'unit': '1'}
400 nm: {'value': 2013646627.0170841, 'unit': 'e-/s'}
700 nm: {'value': 3523881597.2798967, 'unit': 'e-/s'}
ratio: 1.7499999999999998
rejected: transmission already included in the quantum-efficiency curve
```

- 64.575 的单位是 **nm**：它是由无量纲权重得到的相对通道响应。除以权重在 300 nm 上的积分后，得到无量纲的 0.21525。二者都不是能量，也不是电子数。
- 同样的 1 nW 在 700 nm 处产生的电子数是 400 nm 处的 1.75 倍（在 binary64 舍入误差范围内比值为 1.75）。
- 把 CFA 曲线与已经包含 CFA 的 QE 一起传入会被拒绝。

## 6. 常见错误

| 错误 | 纠正 |
|---|---|
| 用 W/nm 光谱直接乘以 QE | 先换算为光子（$\times\lambda/hc$） |
| 报告 64.575 时不带单位，或把它当作电子数 | 它是以 nm 为单位的相对响应 |
| 把分通道 QE 再乘以 CFA | 分通道 QE 已经包含 CFA |
| 在 30° 处使用 15° 的滤光片公式 | 超出来源条件；应使用厂商的角度数据 |
| 把带通的 $n_\text{eff}$ 用于红外截止边 | $n_\text{eff}$ 取决于光谱特征和偏振 |
| 把滤光片 AOI 设为等于 CRA | 仅适用于位于合适位置、垂直于光轴的平面滤光片 |

## 参考资料

- [S3-18] Andover Corporation, *Optical Bandpass Filters Fundamentals*（准直光，≤15°，带通中心；会聚光规则及其前提）。
- [S3-26] Alluxa, *Angle of Incidence (AOI) and Polarization*（相同形式；$n_\text{eff}$ 按设计、偏振和特征确定；s/p 分离）。
- [S3-21] IDEX Health & Science (Semrock), *Filter Spectra at Non-normal Angles of Incidence*（定性）。
- [S3-22] Alluxa, *Specifying hard coated filters*（定性）。
- [S3-19] Thorlabs FDS100 specification sheet（单一器件；厂商参数）。
- [S3-20] Shimadzu UV-Vis FAQ; PVEducation, *General properties of silicon*（硅的响应范围和禁带宽度）。

---

[← 上一节：01.10 主光线角、相对照度、渐晕与色彩阴影](10_CRA_Relative_Illumination_Shading.md) | [目录](README.md) | [下一节：01.12 镜头与传感器匹配 →](12_Lens_Sensor_Matching.md)
