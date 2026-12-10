[English](../../en/04_Sensor_Noise/07_Photon_Transfer_Curve.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/07_Photon_Transfer_Curve.md)

# 04.7 光子转移曲线

光子转移曲线（PTC）描绘时间方差随平均信号的变化。它的斜率是以 DN/e⁻ 表示的系统增益 $K$，它也是测量 04.6 中泊松-高斯模型参数的标准方法。本页推导双帧和多帧时间方差估计量，列出“差分除以二”成立的条件，并说明如何由匹配的亮帧对和暗帧对构建 PTC、为什么回归截距不是读出噪声，以及哪些点应参与拟合。

> **学习目标**
>
> - 由一个帧对（EMVA Eq. (18)）和一个图像栈（Eq. (65)）估计时间方差，并知道各自去除了什么。
> - 列出双帧估计量的条件，以及各条件不满足时偏差的方向。
> - 由匹配的亮帧对和暗帧对构建 PTC 点，并在 EMVA 规定的饱和值 0–70 % 范围内拟合 $K$。
> - 解释为什么减去暗信号后拟合的截距只是诊断量，以及为什么固定曝光下的暗噪声不是读出噪声。

## 1. 双帧差分

对在相同条件下拍摄的两帧建模：

$$
y_k[i]=\mu+f[i]+c_k+n_k[i],\qquad k\in\{0,1\}
$$

其中 $f$ 为固定图案（DSNU 和 PRNU，两帧相同），$c_k$ 为帧共模项，$n_k$ 为时间噪声（零均值，像素之间和帧之间相互独立，方差为 $\sigma_i^2$）。差值 $d=y_0-y_1$ 消去了 $f$。EMVA Eq. (18) [R1] 把时间方差估计为

$$
\hat\sigma_y^2=\frac{1}{2NM}\sum_i d[i]^2-\frac12\big(\hat\mu_{[0]}-\hat\mu_{[1]}\big)^2
=\frac12\cdot\frac{1}{NM}\sum_i\big(d[i]-\bar d\big)^2
\tag{4.32}
$$

第二项，即对两帧均值之差的校正，是 Release 4.0 新增的（App. E.1，第 4 项）。差值的方差是时间方差的两倍，因此有系数 1/2（图 4-3）。

![图 4-3. 帧差分](../../../assets/04_Sensor_Noise/fig4-3_frame_difference.svg)

*图 4-3. 仿真：两幅 48 × 48 的合成帧，固定图案相同，时间噪声相互独立（$\sigma$ = 4 DN，方差 16 DN²）。在 A − B 中固定图案相互抵消，时间方差加倍，因此差值方差的一半就是时间方差的估计。由 `examples/python/sensor_noise_figures.py` 生成。*

| # | 条件 | 若不满足 |
|---|---|---|
| C1 | 固定图案相同：曝光、增益、CG 模式、温度、黑电平钳位均相同；没有逐帧交替的图案 | 图案之差会增加方差 |
| C2 | 时间噪声相互独立：没有时域滤波、帧平均、拖影或有损压缩；使用数据流中的连续帧，避开启动瞬态（EMVA §6.5） | 正相关使估计偏低 |
| C3 | 期望信号相同（光源稳定） | 漂移残余，§4 |
| C4 | 在 0 或 $W$ 处没有截断 | 方差偏低 |
| C5 | 没有非线性处理（EMVA §1.2） | 模型不适用 |
| C6 | 像素之间噪声相互独立 | 行噪声是时间噪声，会被正确计入，但不确定度增大 |
| C7 | 两帧方差相等，帧间不相关 | 一般表达式 (4.32a) |

### 1.1 一般期望

记 $P=I-\tfrac1n\mathbf 1\mathbf 1^\top$（去除帧均值），$\Sigma_k=\operatorname{Cov}(\mathbf n_k)$，$\Sigma_{01}=\operatorname{Cov}(\mathbf n_0,\mathbf n_1)$，固定部分之差 $\delta\mathbf f=\mathbf f_0-\mathbf f_1$（由本章推导）：

$$
E[\hat\sigma_y^2]=\frac{\operatorname{tr}\big[P(\Sigma_0+\Sigma_1-\Sigma_{01}-\Sigma_{10})\big]}{2n}+\frac{\lVert P\,\delta\mathbf f\rVert^2}{2n}
\tag{4.32a}
$$

- 均匀的帧间相关 $\rho$ 使估计值乘以 $(1-\rho)$。斜率和暗方差同时缩小，因此 $K$ 被低估：$\rho=0.05$、$K=0.5$ 时斜率变为 0.475（理论）。
- 全局共模项 $c_k$ 被 $P$ 去除；行噪声被保留。两帧完全相同时 $\hat\sigma^2=0$，这可用于检测重复帧（同时也要检查帧序号）。
- 在卷帘快门下，光源闪烁会在差值图像中形成行条纹；它们进入 $\lVert P\delta\mathbf f\rVert^2$。应检查差值图像行均值的频谱。

### 1.2 统计不确定度

对于相互独立、近似高斯、同方差的像素（EMVA Eq. (19)）：

$$
\frac{\operatorname{sd}(\hat\sigma_y^2)}{\sigma_y^2}\approx\sqrt{\frac{2}{NM}}
\tag{4.36}
$$

每个 Bayer 通道 256×256 像素时约为 0.55 %。一般地，对于协方差为 $\Sigma_d$ 的零均值高斯差值：

$$
E[\hat\sigma^2]=\frac{\operatorname{tr}(P\Sigma_d)}{2n},\qquad
\operatorname{Var}(\hat\sigma^2)=\frac{\operatorname{tr}(P\Sigma_dP\Sigma_d)}{2n^2}
\tag{4.36a}
$$

方差分别为 1 和 9 的两个像素给出均值 2.5、SE 为 $\sqrt{12.5}=3.536$；白噪声为 1 加行噪声为 1 的 2×2 阵列给出的 SE 为 1.173，而不是白噪声情况下的 1.414（理论）。因此只有在调用者确认信号均匀且噪声为白噪声时，工具才报告简单 SE $\sqrt{2/n}\,\hat\sigma^2$；否则 SE 为 N/A。

## 2. 双帧空间协方差

帧对的空间部分是两幅去均值帧的互协方差（EMVA Eq. (32)，§4.2）：

$$
s_y^2=\frac{1}{NM}\sum_i\big(y_0[i]-\hat\mu_{[0]}\big)\big(y_1[i]-\hat\mu_{[1]}\big)
\tag{4.33}
$$

它的期望是非负的图案方差，但有限样本可能为负：帧 [1, 3] 和 [3, 1] 给出 −1。工具保留符号，给出警告 `W_NEGATIVE_ESTIMATE`，并且不取平方根（04.5）。

## 3. 多帧时间方差

对于 $L$ 帧图像栈，EMVA Eq. (65)（§8.2）对逐像素样本方差取平均：

$$
s^2[m][n]=\frac{1}{L-1}\sum_{l=0}^{L-1}\Big(y[l][m][n]-\frac1L\sum_{l'}y[l'][m][n]\Big)^2,\qquad
\sigma^2_{y.\text{stack}}=\frac{1}{MN}\sum_{m,n}s^2[m][n]
\tag{4.34}
$$

(4.34) 没有帧均值校正：逐帧的共模波动和光源漂移都**被计入**。(4.32) 则把它们去除。从图像栈中去除共模可以使两者一致，但也会去除真实的全局时间噪声。只有在做出相同选择时才比较帧对结果与图像栈结果，并记录该选择（`common_mode: removed | included`）。(4.34) 的相对不确定度约为 $\sqrt{2/(MN(L-1))}$。

![图 4-2. 时间统计与空间统计](../../../assets/04_Sensor_Noise/fig4-2_temporal_spatial.svg)

*图 4-2. 概念：L 帧图像栈；每个像素沿时间的时间统计与跨平均图像的空间统计。由 `examples/python/sensor_noise_figures.py` 生成。*

## 4. 光源漂移

设第二帧亮度高 $(1+\varepsilon)$ 倍，像素响应为 $\mu(1+p[i])$，PRNU 等于 $p$ 的空间标准差（由本章推导）：

$$
\Delta\hat\sigma_y^2\approx\frac{(\varepsilon\mu\,\mathrm{PRNU})^2}{2}\ \text{with the mean correction of (4.32)},\qquad
\Delta\hat\sigma_y^2\approx\frac{(\varepsilon\mu)^2}{2}\ \text{without it}
\tag{4.37}
$$

**示例（理论）。** $\varepsilon=1\,\%$，$\mu=1000$ DN，PRNU 1 %：有校正时残余为 0.005 DN²，无校正时为 50 DN²（约为真实方差 504 DN² 的 +9.9 %）。

```python
import numpy as np
from sensor_noise.temporal_statistics import (temporal_var_two_frame, spatial_cov_two_frame,
                                              temporal_var_stack)

f0, f1 = [10, 12, 14, 16], [11, 11, 15, 15]
print("pair variance:", temporal_var_two_frame(f0, f1)["v"]["sigma2"],
      " spatial covariance:", spatial_cov_two_frame(f0, f1)["v"]["s2"])
print("frame B + 2 DN offset:", temporal_var_two_frame(f0, [13, 13, 17, 17])["v"]["sigma2"])
r = spatial_cov_two_frame([1, 3], [3, 1])
print("signed covariance:", r["v"]["s2"], r["notes"])
print("identical frames:", temporal_var_two_frame([5, 7, 9], [5, 7, 9])["v"]["sigma2"])
print("opposite row offsets:", temporal_var_two_frame([1, 1, 3, 3], [3, 3, 1, 1])["v"]["sigma2"])
print("stack, 2 pixels x 4 frames:", temporal_var_stack([[1, 10], [2, 10], [3, 10], [4, 10]])["v"]["sigma2"])
g0 = np.array([1010.0, 990.0, 1010.0, 990.0])      # PRNU exactly 1 %, no temporal noise
g1 = 1.01 * g0                                      # light 1 % brighter in frame B
print("drift, Eq. (18):", round(temporal_var_two_frame(g0, g1)["v"]["sigma2"], 6),
      " without mean correction:", round(float(np.mean((g0 - g1) ** 2) / 2), 6))
```

```text
pair variance: 0.5  spatial covariance: 4.0
frame B + 2 DN offset: 0.5
signed covariance: -1.0 [['warn', 'W_NEGATIVE_ESTIMATE']]
identical frames: 0.0
opposite row offsets: 2.0
stack, 2 pixels x 4 frames: 0.8333333333333334
drift, Eq. (18): 0.005  without mean correction: 50.005
```

恒定偏移不改变帧对方差；行噪声（两帧中相反的行偏移）被保留；图像栈对每个像素使用 $L-1$（5/3 和 0，再取平均）。

## 5. PTC 与系统增益

把暗方差与散粒噪声方差相加（EMVA Eq. (15)）：

$$
\sigma_y^2=\underbrace{K^2\sigma_d^2+\sigma_q^2}_{\text{offset}}+\underbrace{K}_{\text{slope}}\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.35}
$$

### 5.1 每个点的七个量

每个点 $i$ 由一个亮帧对和一个在**相同曝光和设置**下的暗帧对组成。分别记录：亮均值 $\mu_{L,i}$ 和暗均值 $\mu_{D,i}$（两者都是含黑电平的 RAW 值）、净均值 $x_i=\mu_{L,i}-\mu_{D,i}$、亮时间方差和暗时间方差 $v_{L,i}$、$v_{D,i}$ (4.32)、暗空间协方差 $s^2_{D,i}$ (4.33)，以及 $u_i=v_{L,i}-v_{D,i}$。减去暗**均值**去除了黑电平和平均暗电流；减去暗**方差**去除了读出噪声、量化噪声和暗电流散粒噪声。于是

$$
E[u_i]=K\,x_i,\qquad E[\text{intercept}]=0
\tag{4.35a}
$$

$(x_i,u_i)$ 回归的截距（`resid_intercept_dn2`）期望为零。它是残差诊断量（黑电平或暗帧不匹配、非线性），**不是**暗噪声。暗噪声来自实测暗方差 $v_D$ 减去量化方差（04.3 中的 4.13）。把截距代入 (4.13) 会得到 $-1/12$ 的平方根。

### 5.2 两种流程

| 流程 | 信号如何变化 | 暗帧 | 暗数据给出什么 |
|---|---|---|---|
| A，固定曝光 | 照度变化，$t$ 不变 | 一个或多个匹配帧对 | **该曝光下**的时间暗噪声 `temporal_dark_noise_e_at_t`；包含暗电流散粒噪声；`read_noise_e` 为 null |
| B，固定辐照度 | 曝光变化（EMVA §6.5，方法 I） | **每个** $t$ 都有一个匹配帧对 [EMVA 规定] | 外推到 $t\to0$ 的暗方差，由此得到读出噪声 `read_noise_e` |

在流程 B 中，暗电流使 $\mu_D$ 和 $v_D$ 都随 $t$ 增长。减去匹配暗帧后 (4.35a) 仍然成立。本章的反例（$K=0.5$，1000 光电子/s，暗电流 60 e⁻/s，$v_D(t)=4+15t$）给出（理论）：

| 回归 | 斜率 | 截距 |
|---|---|---|
| $(x_i,u_i)$，减去匹配的暗均值和暗方差 | 0.5 | 0 |
| $(x_i,v_{L,i})$，只减去暗均值 | 0.53 | 4 |
| 约定 B，$x=\mu_L-\mathrm{BL}_{t=0}$ | 0.5 | 4（$t=0$ 时的暗方差） |
| $u_i$ 对原始亮均值（含暗信号）作 x 轴 | 25/53 | – |

如果不减去暗方差，暗电流散粒方差会随 $t$ 与 $x$ 同步增长，并被计入增益：$K(1+\mu_I/I_p)=0.53$。绝不要把最短曝光的暗帧用于所有 $t$。

### 5.3 拟合范围与检查

- EMVA 从最小值拟合到饱和值的 70 %，即 $x_i\le0.7(\mu_{y.\text{sat}}-\mu_{y.\text{dark}})$，偏移和斜率都作为未知量（§6.6，Eq. (50)）[EMVA 规定]。x 轴为净均值；EMVA 的文字和公式在此处有歧义，使用净均值是项目规则。
- 饱和是指 0.1–0.2 % 的像素达到最大值时的均值（§6.6，p.23），而不是 PTC 的方差最大值（App. E.1，第 5 项）。
- 超过 0.2 % 的像素达到 $W$、存在漂移或带有采集标记的点被排除 [项目规则]；$\mathrm{SE}(x)/x>1\,\%$ 的低信号点保留在输出中但不参与拟合 [项目规则]。
- EMVA 的线性度检查使用 B 样条局部斜率（Eq. (51)，平均相对偏差 < 3 %）。工具使用相邻点差分，这是一种**简化**检查，不得称为 EMVA 检查；它也不同于 §6.9 中 5–95 % 范围的响应线性度。

![图 4-5. PTC 与拟合范围](../../../assets/04_Sensor_Noise/fig4-5_ptc_fit_range.svg)

*图 4-5. 仿真：合成帧的 PTC：时间方差随均值（DN）的变化、参与拟合的点、因饱和或采集质量而被排除的点、拟合直线和饱和。由 `examples/python/sensor_noise_figures.py` 生成。*

## 6. 示例：仿真 PTC，流程 A

八个亮度等级的亮帧对和一个匹配暗帧对，128×128 像素，$K=0.5$ DN/e⁻，黑电平 64，高斯读出噪声 2 DN，舍入为整数码值。`ptc_points_from_stacks` 写出一份 `ptc-points/1.0` 文档，`fit_ptc` 可原样读取（04.11）：

```python
import numpy as np
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

rng = np.random.Generator(np.random.PCG64(2024))
K, BL, SIGMA_READ_DN, SHAPE = 0.5, 64, 2.0, (2, 128, 128)
def pair(mu_e):                          # Simulated: Poisson electrons, Gaussian read noise, rounding
    e = rng.poisson(mu_e, SHAPE) if mu_e > 0 else np.zeros(SHAPE)
    y = BL + K * e + rng.normal(0, SIGMA_READ_DN, SHAPE)
    return np.clip(np.rint(y), 0, 4095).astype(np.uint16)

levels_e = [200, 600, 1200, 2000, 3000, 4000, 5000, 6500]
light = {f"L{i}": pair(m) for i, m in enumerate(levels_e)}
dark = {"D0": pair(0)}                  # one matched dark pair, same exposure (flow A)
doc = ptc_points_from_stacks(light, dark, [{"light": k, "dark": "D0"} for k in light],
                             exposure_s=0.01, white_level=4095)
fit = fit_ptc(doc, mu_sat_dn=4000.0)["v"]
print("K_dn_per_e", round(fit["K_dn_per_e"], 4), " 1/K", round(fit["inv_K_e_per_dn"], 3))
print("resid_intercept_dn2", round(fit["resid_intercept_dn2"], 3), " used", fit["n_used"], fit["excluded"])
print("temporal_dark_noise_e_at_t", round(fit["temporal_dark_noise_e_at_t"], 3), fit["temporal_dark_noise_status"])
print("read_noise_e", fit["read_noise_e"], fit["read_noise_status"])
```

```text
K_dn_per_e 0.4972  1/K 2.011
resid_intercept_dn2 0.703  used 7 [{'point_id': 'L7', 'reason': 'fit_range'}]
temporal_dark_noise_e_at_t 4.043 measured
read_noise_e None not_available
```

所有数值均为仿真值。最高的点（净值 3250 DN）高于声明的净饱和值 4000 DN 的 70 %，因此被排除。$K$ 与仿真设定的 0.5 相差约 0.6 % 以内；截距是一个小的残差，而不是噪声底。暗数据的结果是这一个曝光下的时间暗噪声（此处真值为 4 e⁻，因为仿真中没有暗电流）；在流程 A 中读出噪声仍为 N/A。置信区间同样为 N/A，因为噪声的白噪声性质未经确认（默认 `noise_whiteness_confirmed=False`）。

## 7. 常见错误

| 错误 | 后果 |
|---|---|
| y 轴使用单帧方差 | 包含 $s^2$（DSNU、PRNU）；曲线向上弯曲 |
| 流程 B 中不减去暗方差 | 斜率偏高，为 $K(1+\mu_I/I_p)$ |
| 对每个 $t$ 都使用最短曝光的暗帧 | 其他所有点的 $x$ 和 $u$ 都错误 |
| 把截距当作暗噪声或读出噪声 | 期望为 0；甚至可能为负 |
| 把固定曝光下的暗噪声报告为读出噪声 | 包含暗电流散粒噪声；读出噪声需要 $t\to0$（流程 B） |
| 一直拟合到方差最大值 | 非线性点和截断点被纳入；应使用 EMVA 饱和值的 0–70 % |
| 使用经过时域滤波或压缩的帧 | 帧间相关，$K$ 偏低 $(1-\rho)$ 倍 |
| 比较共模处理选择不同的帧对结果与图像栈结果 | 表面上的不一致只是定义不同 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 使用：§2.4–§2.5（Eqs. (15)–(19)），§4.2（Eq. (32)），§6.5–§6.6（Eqs. (50)、(51)），§8.2（Eq. (65)），App. E.1。
- [R3] J. R. Janesick, *Photon Transfer: DN → λ*, SPIE Press, 2007. DOI 10.1117/3.725073. 仅有书目信息；未读该书，本页没有任何内容归属到该书的具体章节或页码 **[待核实]**。

(4.32a)、(4.36a)、(4.37) 和流程 B 的反例均由本章推导。未进行任何硬件测量。

---

[← 上一节：04.6 泊松-高斯模型](06_Poisson_Gaussian_Model.md) | [04 传感器噪声](README.md) | [下一节：04.8 系统增益与转换增益 →](08_System_Gain_and_Conversion_Gain.md)
