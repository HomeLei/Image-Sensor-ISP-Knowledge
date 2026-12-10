[English](../../en/04_Sensor_Noise/05_FPN_DSNU_PRNU.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/05_FPN_DSNU_PRNU.md)

# 04.5 FPN、DSNU 与 PRNU

时间噪声逐帧变化；固定模式噪声（FPN）则不会。每个像素都有自己的暗偏移和自己的灵敏度，而行和列还可能通过各自的读出电路共享偏移。本页按 EMVA 1288 的测量方式定义暗信号非均匀性（DSNU）和光响应非均匀性（PRNU），说明平均图像中残留的时间噪声如何使它们产生偏差，并解释 EMVA Eq. (44) 的行/列/像素分解，包括它为什么不是双因素 ANOVA 估计量，以及其分量为什么可能为负。

> **学习目标**
>
> - 区分空间方差 $s^2$（固定图案）与时间方差 $\sigma^2$，并对 $L$ 帧平均图像中的时间残余进行校正。
> - 用 EMVA 的精确解计算行、列和像素分量，并知道它何时奇异。
> - 正确解读负的分量：它是带符号的有限样本估计，而不是负的物理方差。
> - 区分 PRNU 流程 A（减去空间方差）与流程 B（逐像素暗模板），避免把 DSNU 减两次。

## 1. 固定图案从何而来

| 图案 | 典型来源（概念） | 出现在哪种数据中 | 随什么缩放 |
|---|---|---|---|
| 像素 DSNU | 逐像素的暗电流和偏移差异 | 暗帧 | 暗电流部分随曝光时间和温度变化 |
| 行 / 列偏移 | 共享的行驱动器、列放大器和列 ADC | 暗帧和亮帧 | 大体恒定；可能随增益和模式变化 |
| PRNU | 量子效率、微透镜和填充因子、转换增益的差异 | 亮帧，减去暗信号之后 | 与净信号成正比 |
| 缺陷像素 | 热像素、死像素或卡死像素 | 两者都有 | 因器件而异 |
| RTS 像素 | 使像素在离散电平之间切换的陷阱 | 时间性的，但针对特定像素 | 本章不建模 |

表中的来源是通用机理，而不是对任何特定传感器的陈述。EMVA 1288 Release 4.0 Linear [R1] 的范围不包括暗电流非均匀性（DCNU）或满阱的非均匀性（§4，p.13）；本章只把 DSNU 随曝光的增长作为工程指标报告（04.4）。

固定模式噪声是空间性的：它在整幅图像上测量，记作 $s^2$。时间噪声沿时间方向测量，记作 $\sigma^2$（04.1）。两者在单帧中相加（EMVA Eq. (17)），因此单帧方差不是 PTC 所用的量（04.7）。

## 2. 平均图像的空间方差

把 $L$ 帧平均为 $\langle y\rangle[m][n]$（$M$ 行、$N$ 列，均值 $\mu_y$）。空间方差是总体矩，除以 $MN$（EMVA §4.2，Eqs. (33)–(35)）：

$$
s^2_{y.\text{measured}}=\frac{1}{MN}\sum_{m=0}^{M-1}\sum_{n=0}^{N-1}\big(\langle y\rangle[m][n]-\mu_y\big)^2
\tag{4.18}
$$

平均图像中仍含有方差为 $\sigma_y^2/L$ 的时间噪声。EMVA Eq. (36) 将其去除：

$$
s^2_{y.\text{stack}}=s^2_{y.\text{measured}}-\sigma_y^2/L
\tag{4.19}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $\langle y\rangle$ | $L$ 帧的逐像素均值 | DN |
| $\sigma_y^2$ | 单帧的时间方差（04.7） | DN² |
| $L$ | 参与平均的帧数 | 1 |

条件：各帧相互独立，时间噪声在空间上是白噪声，并且校正与方差在**同一个滤波域**中进行。经过 EMVA 高通滤波后，白噪声残余会乘以一个小于 1 的系数（04.10）；在该域中使用全频带的 $\sigma_y^2/L$ 会造成过度校正。EMVA 在平均图像上计算 §4.2 方差以外的非均匀性量，通常 $L=100$–500（§8，p.29）。若只有两帧，应改用带符号的双帧协方差 (4.33)（04.7）。

**示例（理论，本章的 C-1 测试数据）。** 50 % 亮度的 $L=100$ 帧图像栈，$\sigma^2_{y.50}=504$ DN²，得到 $s^2_{y.\text{measured}}=109.04$ DN²。(4.19) 去除 5.04 DN²，得到 104 DN²。

## 3. 行、列和像素分量

### 3.1 EMVA 的矩方程

设 $\mu_y[n]$ 为列均值（对 $M$ 行取平均），$\mu_y[m]$ 为行均值（对 $N$ 列取平均）。EMVA Eqs. (38)–(41) 以除数 $N$ 和 $M$ 定义它们的空间方差 $s^2_{y.\text{cav}}$ 和 $s^2_{y.\text{rav}}$，两者都以同一个全局均值 $\mu_y$ 为中心。列均值中仍含有像素方差的 $1/M$，行均值中含有其 $1/N$，因此记总方差 $S=s^2_y$、列均值矩 $C=s^2_{y.\text{cav}}$、行均值矩 $R=s^2_{y.\text{rav}}$（时间残余均已去除），Eqs. (37) 和 (42) 构成一个线性方程组：

$$
S=s^2_\text{row}+s^2_\text{col}+s^2_\text{pixel},\qquad
C=s^2_\text{col}+\frac{s^2_\text{pixel}}{M},\qquad
R=s^2_\text{row}+\frac{s^2_\text{pixel}}{N}
$$

其精确解即 EMVA Eq. (44)（p.15）：

$$
s^2_\text{pixel}=\frac{MN}{MN-M-N}\,\big(S-C-R\big),\qquad
s^2_\text{col}=C-\frac{s^2_\text{pixel}}{M},\qquad
s^2_\text{row}=R-\frac{s^2_\text{pixel}}{N}
\tag{4.20}
$$

EMVA 要求使用这一精确解；Eq. (45) 只是它在大阵列下的近似。工具使用 (4.20)。

| 情形 | 结果 |
|---|---|
| $M=N=2$ | $MN-M-N=0$：方程组奇异；各分量为 N/A，保留总方差 |
| 只有一行或一列 | 三个分量无法分别辨识；N/A |
| 缺陷掩模破坏了平衡的矩形 | 只报告总方差 $S$；行、列和像素分量为 N/A |
| 任一分量 $<0$ | 保留其符号，并给出警告 `W_NEGATIVE_COMPONENT`；其平方根（以 e⁻ 表示的 DSNU）为 N/A |

### 3.2 精确解不是 ANOVA 估计量

双因素布局的交互平方和为

$$
\begin{aligned}\mathrm{SS}_\text{int}&=\sum_{m,n}(y-\mu_y[m]-\mu_y[n]+\mu_y)^2\\&=MN\,(S-C-R)\end{aligned}
$$

两种估计量对它的除法不同：

| 估计量 | 像素分量 | 性质 |
|---|---|---|
| EMVA Eq. (44) | $\mathrm{SS}_\text{int}/(MN-M-N)$ | 总体矩方程的精确线性解 |
| 平衡双因素 ANOVA，残差均方 | $\mathrm{SS}_\text{int}/\big((M-1)(N-1)\big)$ | 对白噪声无偏 |

两个分母恰好相差 1，$(M-1)(N-1)=MN-M-N+1$。因此对于单位方差的白噪声图像，期望值为（理论）

$$
E\big[s^2_\text{pixel}\big]=\frac{(M-1)(N-1)}{MN-M-N},\qquad E[\text{ANOVA}]=1 .
$$

对 2×3 数据该值为 2，对 4×4 为 1.125，对 64×64 约为 1.00025。“精确解”与“有限样本无偏”是不同的性质。本章遵循 EMVA，因为该标准规定使用 Eq. (44)；这一差异只对小阵列有影响。

### 3.3 计算示例与负分量

对于 2×3 图像 $\begin{bmatrix}2&1&3\\2&5&5\end{bmatrix}$（测试数据 D-5）：均值 3，偏差平方和 14，$S=7/3$；行均值 2 和 4，$R=1$；列均值 2、3 和 4，$C=2/3$。于是 $S-C-R=2/3$，$MN-M-N=1$，由 (4.20) 得

| 总方差 | 行 | 列 | 像素 |
|---|---|---|---|
| 7/3 | −1/3 | −4/3 | 4 |

$\mathrm{SS}_\text{int}=4$：ANOVA 会报告残差均方 2，而 Eq. (44) 报告 4。负的行分量和列分量并不意味着某个方差为负。它们是有限样本的矩估计：行或列很少时，像素项大而不确定，减去 $s^2_\text{pixel}/M$ 和 $s^2_\text{pixel}/N$ 可能减过头。即使对纯白噪声，2×3 阵列的行分量和列分量的期望也为负（−1/2 和 −2/3）。工具保留符号，从不截断为零，并把平方根报告为 N/A。

```python
import numpy as np
from sensor_noise.dark_calibration import spatial_components

d5 = np.array([[2, 1, 3], [2, 5, 5]], dtype=float)
print("Eq. (44) total, row, column, pixel:", [round(c, 6) for c in spatial_components(d5)])
inter = d5 - d5.mean(axis=1, keepdims=True) - d5.mean(axis=0) + d5.mean()
print("interaction sum of squares:", (inter**2).sum(), "-> ANOVA residual mean square:", (inter**2).sum() / 2)
print("2x2 components:", spatial_components(np.array([[1.0, 2.0], [3.0, 5.0]]))[1:])

rng = np.random.Generator(np.random.PCG64(912))
for m, n in [(2, 3), (4, 4)]:
    est = np.array([spatial_components(rng.standard_normal((m, n))) for _ in range(20000)])
    ss = est[:, 3] * (m * n - m - n)                  # interaction sum of squares
    print(f"{m}x{n} white noise: mean Eq. (44) pixel {est[:, 3].mean():.2f} "
          f"(theory {(m-1)*(n-1)/(m*n-m-n):.3f}), mean ANOVA {(ss / ((m-1)*(n-1))).mean():.2f}")
```

输出：

```text
Eq. (44) total, row, column, pixel: [2.333333, -0.333333, -1.333333, 4.0]
interaction sum of squares: 4.0 -> ANOVA residual mean square: 2.0
2x2 components: (None, None, None)
2x3 white noise: mean Eq. (44) pixel 1.99 (theory 2.000), mean ANOVA 1.00
4x4 white noise: mean Eq. (44) pixel 1.13 (theory 1.125), mean ANOVA 1.00
```

蒙特卡罗输出行属于仿真（每种尺寸 20 000 次抽样）；它们用解析期望检验实现，并不是硬件证据。

### 3.4 分量中的时间残余

EMVA 以 $\sigma^2/L$、$\sigma^2/(LM)$ 和 $\sigma^2/(LN)$ 从三个矩中去除时间残余。暗帧工具则改为在同一个域中由数据估计这些残余：对帧对使用半差图像，对图像栈使用逐帧偏差并除以 $L-1$。由于 (4.20) 是线性的，在白噪声下两者的期望相同。这是一种工程替代做法，并不声称完全符合 EMVA。

![图 4-8. 行、列和像素分量](../../../assets/04_Sensor_Noise/fig4-8_row_column_pixel.svg)

*图 4-8. 仿真：由行（σ = 1.0 DN）、列（σ = 0.7 DN）和像素（σ = 1.5 DN）分量构成的 64 × 64 合成暗图案、三幅分量图，以及它们的 Eq. (44) 估计值与实际抽取的方差的对照。由 `examples/python/sensor_noise_figures.py` 生成。*

**示例（仿真）。** 一个 16 帧、64×64 的暗帧图像栈，行偏移方差 0.25 DN²，列偏移 1 DN²，像素偏移 2.25 DN²，时间噪声 2 DN，舍入为整数码值：

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(4))
L, M, N = 16, 64, 64
row = rng.normal(0, 0.5, (M, 1))            # row offsets, variance 0.25 DN^2
col = rng.normal(0, 1.0, (1, N))            # column offsets, variance 1 DN^2
pix = rng.normal(0, 1.5, (M, N))            # pixel offsets, variance 2.25 DN^2
frames = np.rint(64 + row + col + pix + rng.normal(0, 2.0, (L, M, N))).astype(np.uint16)

v = calibrate_dark(frames, white_level=4095, K_dn_per_e=0.5)["v"]
print("temporal dark variance [DN^2]:", round(v["var_dark_dn2_at_t"], 3))
print("spatial total [DN^2]:", round(v["spatial_variance_dn2"], 3))
print("components [DN^2]:", {k: round(float(x), 3) for k, x in v["spatial_components_dn2"].items()})
print("pattern actually drawn:", round(row.var(), 3), round(col.var(), 3), round(pix.var(), 3))
print("DSNU total/row/col/pixel [e-]:", [round(v[k], 3) for k in ("dsnu_e", "dsnu_row_e", "dsnu_col_e", "dsnu_pixel_e")])
```

```text
temporal dark variance [DN^2]: 4.084
spatial total [DN^2]: 3.491
components [DN^2]: {'row': 0.229, 'column': 1.039, 'pixel': 2.223}
pattern actually drawn: 0.236 1.072 2.221
DSNU total/row/col/pixel [e-]: [3.737, 0.958, 2.038, 2.982]
```

估计值跟随的是实际抽取的图案，而不是名义方差，因为有限的图案只是一次抽样。时间方差接近 $4+1/12$ DN²（高斯噪声加舍入）。`calibrate_dark` 给出的 DSNU 值是全频带的：该工具不应用 EMVA 高通滤波，因此它们是工程值，而不是 $\mathrm{DSNU}_{1288}$。

## 4. EMVA 定义的 DSNU 和 PRNU

EMVA §8.3（Eqs. (66)、(67)，p.30）在经过高通滤波的平均图像上定义这两个量（先 7×7 均值滤波，再 11×11 均值滤波，再 3×3 二项式滤波，然后从图像中减去，§8.1）：

$$
\mathrm{DSNU}_{1288}=\frac{s_{y.\text{dark}}}{K}\ [\text{e}^-]
\tag{4.21}
$$

$$
\mathrm{PRNU}_{1288}=\frac{\sqrt{s^2_{y.50}-s^2_{y.\text{dark}}}}{\mu_{y.50}-\mu_{y.\text{dark}}}\ [\%]
\tag{4.22}
$$

并且，对于 PRNU 不随信号变化的线性传感器，空间方差随净信号的平方增长（EMVA §8.5，Eq. (68)）：

$$
s_y^2=s^2_{y.\text{dark}}+\mathrm{PRNU}_{1288}^2\,(\mu_y-\mu_{y.\text{dark}})^2
\tag{4.23}
$$

散粒噪声随信号线性增长，PRNU 则按平方增长，因此在高信号下 PRNU 主导单帧噪声。PRNU = 1 % 时，两者在 $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻ 处相等（理论，04.6）。

**示例（理论，C-1）。** 校正后的空间方差 $s^2_{y.50}=104$ DN²，$s^2_{y.\text{dark}}=4$ DN²，净信号 1000 DN，$K=0.5$ DN/e⁻：

```python
from math import sqrt
from sensor_noise.temporal_statistics import stack_correct

s2_light = stack_correct(109.04, 504, 100)["v"]["corrected"]   # Eq. (4.19): 109.04 - 504/100
s2_dark = 4.0
print("corrected light spatial variance [DN^2]:", round(s2_light, 6))
print("PRNU1288 [%]:", round(100 * sqrt(s2_light - s2_dark) / 1000, 6))
print("DSNU1288 [e-]:", sqrt(s2_dark) / 0.5)
```

```text
corrected light spatial variance [DN^2]: 104.0
PRNU1288 [%]: 1.0
DSNU1288 [e-]: 4.0
```

高通滤波去除了照明非均匀性，但也去除了真实的低频 PRNU 和镜头阴影。用于校正的平场增益图保留所有频率（04.10）。两者应分别报告。

## 5. 两种 PRNU 流程与重复扣除陷阱

![图 4-9. PRNU 流程 A 与 B](../../../assets/04_Sensor_Noise/fig4-9_prnu_paths.svg)

*图 4-9. 概念：PRNU 流程 A（对平场均值和暗帧均值分别做高通滤波，各自扣除时间残余 $c_R(H)\,\sigma^2/L$，暗空间方差只扣除一次）与流程 B（逐像素计算 $G=\bar F-\bar D$，扣除残余 $c_R(H)(\sigma_B^2/L_B+\sigma_D^2/L_D)$，不再扣除 DSNU）。$c_R(H)$ 是有限 ROI 系数（04.10 §3），不是单点系数 $h$。由 `examples/python/sensor_noise_figures.py` 生成。*

- **流程 A**（EMVA Eq. (67) 的路径）：分别对平场图像栈和暗帧图像栈取平均，对两者都滤波，各自校正其时间残余，然后**只扣除一次**暗空间方差。它的物理解读假设 PRNU 图案与 DSNU 图案不相关。
- **流程 B**（本项目的工程方法，不是 EMVA）：逐像素减去匹配的主暗帧，$G=\bar F-\bar D$。$G$ 中的 DSNU 已经消除；只剩下两个图像栈的时间残余 $\sigma_B^2/L_B+\sigma_D^2/L_D$。再次扣除 DSNU 方差是错误的。

| 路径（理想化的代数测试数据，理论） | 测得的空间方差 [DN²] | 扣除量 [DN²] | PRNU |
|---|---|---|---|
| A：平场 / 暗帧 | 109.04 / 4.25 | 5.04 / 0.25，然后平场 − 暗帧 | 1 % |
| B：差值图像 | 105.29 | 5.04 + 0.25 | 1 % |
| B，再次扣除 DSNU（错误） | 105.29 | 5.04 + 0.25 + 4 | 0.9798 % |

该测试数据直接给出了时间残余；对于实际的有限 ROI，它们带有中心化系数 $c_R(H)$，并且除非分别对亮帧图像栈和暗帧图像栈确认了白噪声条件，否则校正值为 N/A（04.10）。只有当两种图案不相关时，两种流程的期望才相同；它们的输出采用不同的名称（`prnu_emva_flow_a`、`prnu_template_flow_b_*`），不得混用。

## 6. 缺陷像素与 RTS

EMVA 没有规定通用的缺陷阈值。它用平均暗图像和平均亮图像的对数直方图和累积直方图描述缺陷，并把阈值留给具体应用来确定（§4.4，p.15；§8.8）[R1]。

本章采用的项目规则：

1. 用一个**独立的训练图像栈**建立缺陷掩模，而不是用被分析的帧。
2. 在每个曝光时间应用**同一个掩模**。因像素饱和而逐曝光剔除像素会改变像素总体：在测试数据 D-10 中（斜率 30 和 300 DN/s，第二类在长曝光时截断），逐曝光剔除得到 $480/7\approx68.6$ DN/s，固定掩模得到 30 DN/s。
3. 同时报告使用和不使用掩模的统计量；绝不悄然剔除像素。

暗帧工具用稳健阈值标记热像素候选（默认为中位数 + 5 个稳健离散度）；见 04.9 §6。随机电报信号（RTS）像素随时间在离散电平之间切换。它们不属于 04.3 的高斯读出噪声模型，本章的工具既不对其建模，也不检测它们。

## 7. 常见错误

| 错误 | 后果 | 修正 |
|---|---|---|
| 对 $L$ 帧平均图像计算空间方差而不应用 (4.19) | DSNU 和 PRNU 偏高 $\sigma^2/L$ | 在同一滤波域中扣除时间残余 |
| 分解时使用 Eq. (45) 或 ANOVA 的除数 | 不是 EMVA 的解；小阵列差异很大 | 使用 (4.20) |
| 把负分量截断为零 | 总量有偏，不确定性被掩盖 | 保留带符号的值，平方根报告为 N/A |
| 对加了掩模（不平衡）的图像做分解 | 分量没有依据 | 只报告总方差 |
| 逐像素减去暗帧（流程 B）后再扣除 DSNU | PRNU 偏低 | 只扣除时间残余 |
| 把全频带 DSNU 与 $\mathrm{DSNU}_{1288}$ 比较 | 是不同的量 | 每个数值都注明其滤波域 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 使用：§4.2–§4.4（Eqs. (33)–(45)），§8.1–§8.5 和 §8.8（Eqs. (66)–(68)）。在已读的文本中，高通滤波的边界处理没有规定；此处使用的边缘裁剪是项目规则。

本页未进行任何硬件测量。所有数值都是理论值或仿真值。

---

[← 上一节：04.4 暗信号与暗电流](04_Dark_Signal_and_Dark_Current.md) | [04 传感器噪声](README.md) | [下一节：04.6 泊松-高斯模型 →](06_Poisson_Gaussian_Model.md)
