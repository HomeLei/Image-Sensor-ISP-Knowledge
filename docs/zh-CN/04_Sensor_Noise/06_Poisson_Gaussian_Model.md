[English](../../en/04_Sensor_Noise/06_Poisson_Gaussian_Model.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/06_Poisson_Gaussian_Model.md)

# 04.6 泊松-高斯模型

散粒噪声（04.2）服从泊松分布并随信号增长；读出噪声和量化噪声（04.3）则与信号无关。两者合起来给出双参数模型 $\operatorname{Var}(y\mid x)=ax+b$，PTC 拟合（04.7、04.11）测量的正是它，RAW 噪声合成（04.13）使用的也是它。本页给出该模型，说明 $a$ 和 $b$ 包含什么、$x$ 由哪种黑电平约定定义，以及黑电平误差、归一化、缩放、平均和截断如何改变这些参数。

> **学习目标**
>
> - 写出 DN 域中的生成式模型，确认 $a=K$ 以及 $b$ 的组成。
> - 选择并记录一种黑电平约定（A：匹配暗帧；B：零曝光基底）。
> - 预测黑电平误差、归一化、确定性增益、平均或求和之后的 $a$ 和 $b$。
> - 识别仿射规律何时不适用：随机缩放、相关帧、线性滤波、截断。

## 1. 生成式模型

对于一个 Bayer 通道和一组设置（增益、转换增益模式、位深），去除黑电平后（$y$ 以 DN 表示，保留负值）：

$$
y=K\,(n_e+n_\text{th})+r+\epsilon_q,\qquad
n_e\sim\mathrm{Poisson}(\mu_e),\ n_\text{th}\sim\mathrm{Poisson}(\mu_It),\ r\sim\mathcal N(0,K^2\sigma_{d.0}^2)
\tag{4.24}
$$

所有项相互独立。它们的方差相加，而泊松方差等于其均值，因此取 $x=E[y]$（下文的约定 A）：

$$
\operatorname{Var}(y\mid x)=a\,x+b
\tag{4.25}
$$

$$
a=K\ [\text{DN}],\qquad
b=K^2\big(\sigma_{d.0}^2+\mu_It\big)+\sigma_q^2\ [\text{DN}^2]
\tag{4.26}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $K$ | 系统增益（总增益）（04.8） | DN/e⁻ |
| $\mu_e$ | 光电子的平均数 | e⁻ |
| $\mu_It$ | 曝光 $t$ 下暗电流电子的平均数（04.4） | e⁻ |
| $\sigma_{d.0}$ | 读出噪声，折算到输入端，$t\to0$ | e⁻ |
| $\sigma_q^2$ | 量化方差，原生步长为 $\Delta$ 时为 $\Delta^2/12$（04.3） | DN² |

斜率的单位为 DN²/DN = DN。它等于 $K$，因为平均 $\mu_e$ 个电子表现为 $K\mu_e$ DN，其泊松方差表现为 $K^2\mu_e=K\cdot(K\mu_e)$ DN²。以 EMVA 记法，(4.25) 即 Eq. (15) [R1]。Foi 等人把同样的结构写为 $z=y+\sigma(y)\xi$，其中 $\sigma^2(y)=ay+b$（§II，Eqs. (1)–(3)）[R4]。

条件：线性响应；单一设置；无截断；无空间处理（去马赛克、降噪、锐化）；每个 Bayer 位置分别拟合（EMVA §6.6，p.24）。该模型是时间性的：不包含 PRNU、行噪声相关、RTS 和非高斯长尾。

## 2. 两种黑电平约定

$x$ 始终是“RAW 减 RAW”（或净值减净值）。工具必须说明它使用了哪种约定。

| 约定 | $x$ | $a$ | $b$ | 用途 |
|---|---|---|---|---|
| A：减去暗帧 | $E[y_\text{raw}]-E[y_\text{raw,dark}](t)$，暗帧取**相同**曝光 | $K$ | $K^2(\sigma_{d.0}^2+\mu_It)+\sigma_q^2$，随 $t$ 变化 | 固定曝光（PTC 流程 A） |
| B：减去基底 | $E[y_\text{raw}]-\mathrm{BL}_0$，$\mathrm{BL}_0$ = 零曝光暗均值（`pedestal_t0_dn`） | $K$ | $K^2\sigma_{d.0}^2+\sigma_q^2$，与 $t$ 无关 | 暗电流电子计入 $x$ |

约定 B 要求暗电流服从泊松分布，并且所减去的电平确实是零曝光暗均值。存在暗电流补偿或光学黑钳位时，它不成立（EMVA §3.1，p.12）。绝不要从已经做过黑电平校正的 $y$ 中再减去 RAW 暗均值：那样会把黑电平减两次。

## 3. 噪声区域与交叉点

在 (4.25) 上加上 04.5 的固定图案，得到单帧方差 $V(x)=b+ax+s^2_{y.\text{dark}}+\mathrm{PRNU}^2x^2$：

| 区域 | 主导项 | 标准差的双对数斜率 |
|---|---|---|
| 暗部 | $b$（读出 + 量化） | 0 |
| 中间调 | $ax$（散粒噪声） | 1/2 |
| 高光 | $\mathrm{PRNU}^2x^2$ | 1 |
| 截断 | 截断分布 | 方差下降 |

读出噪声在 $x=b/a$ 处等于散粒噪声；散粒噪声在 $x=a/\mathrm{PRNU}^2$ 处等于 PRNU，即 $\mu_e=1/\mathrm{PRNU}^2$ 个电子。

![图 4-4. 噪声随信号的变化](../../../assets/04_Sensor_Noise/fig4-4_noise_vs_signal.svg)

*图 4-4. 理论：以电子表示的双对数噪声-信号曲线：读出/暗噪声底、散粒噪声 $\propto\sqrt{\mu}$、PRNU $\propto\mu$、总噪声和饱和；K = 0.5 DN/e⁻，σ_d = 2 e⁻，PRNU 1 %，μe.sat = 10 000 e⁻。由 `examples/python/sensor_noise_figures.py` 生成。*

**示例（理论）。** $K=0.5$ DN/e⁻，$\sigma_d=2$ e⁻，DSNU 1 e⁻，PRNU 1 %，饱和 10 000 e⁻，在 $x=0$、50、1000 和 6000 DN 处求值：

```python
from sensor_noise.noise_model import noise_model

r = noise_model(0.5, 2.0, 10000, [0, 50, 1000, 6000], dsnu_e=1.0, prnu=0.01)
v = r["v"]
print("a [DN] =", v["a_dn"], " b [DN^2] =", round(v["b_dn2"], 6))
print("temporal [DN^2]:", [None if t is None else round(t, 4) for t in v["var_temporal_dn2"]])
print("spatial  [DN^2]:", v["var_spatial_dn2"])
print("log-log slope :", [None if s is None else round(s, 4) for s in v["slope_loglog"]])
print("read = shot at x =", round(v["x_read_eq_shot_dn"], 4), "DN; shot = PRNU at x =", v["x_shot_eq_prnu_dn"], "DN")
print(r["notes"])
```

```text
a [DN] = 0.5  b [DN^2] = 1.083333
temporal [DN^2]: [1.0833, 26.0833, 501.0833, None]
spatial  [DN^2]: [0.25, 0.5, 100.25, None]
log-log slope : [0.0, 0.4792, 0.4989, None]
read = shot at x = 2.1667 DN; shot = PRNU at x = 5000.0 DN
[['warn', 'W_SATURATED', 'x_dn[3]']]
```

$b=K^2\sigma_d^2+1/12=1+1/12$ DN²。在 6000 DN 处信号为 12 000 e⁻，超过饱和，因此该点的所有输出都为 `null`，并附 `W_SATURATED`。5000 DN 处的交叉点相当于 10 000 e⁻。

![图 4-6. 泊松-高斯方差规律](../../../assets/04_Sensor_Noise/fig4-6_poisson_gaussian.svg)

*图 4-6. 仿真 + 理论：直线 Var(y|x) = ax + b、合成数据的分箱样本方差以及 95 % 区间带。由 `examples/python/sensor_noise_figures.py` 生成。*

## 4. 黑电平误差

如果减去的黑电平为 $\widehat{\mathrm{BL}}=\mathrm{BL}+\delta$，则 $x'=x-\delta$，且

$$
\operatorname{Var}(y\mid x')=a\,x'+(b+a\delta)\quad\Rightarrow\quad b'=b+a\delta
\tag{4.27}
$$

黑电平估计偏低（$\delta<0$）会降低 $b'$，甚至使其为负；偏高则会使其升高。负的 $b$ 是一个**诊断信号**（指向黑电平、偏移或拟合范围），而不是负的读出噪声方差；此时模型只在 $x'\ge-b'/a$ 时有意义。Foi 等人通过基底 $p_0$ 得出同样的结论：模拟增益为 $\theta$ 时，模型用于 $y\ge\theta p_0$（§II.A）[R4]。合成工具拒绝 $b<0$。

## 5. 归一化、确定性缩放、平均

以 $s=W-\mathrm{BL}$ 归一化到 $[0,1]$：

$$
y_n=\frac{y}{s}\ \Rightarrow\ a_n=\frac{a}{s},\qquad b_n=\frac{b}{s^2}
\tag{4.28}
$$

用 $W$ 而不是 $W-\mathrm{BL}$ 归一化，或在减去黑电平之前归一化，得到的数值不同；应记录 $s$ 和处理顺序。

对于在减去黑电平之后施加、且没有截断或再量化的**确定性**系数 $k>0$：

$$
y'=ky:\qquad a'=k\,a,\qquad b'=k^2\,b
\tag{4.29}
$$

对于 $K$ 相同的 $N$ 个独立帧：

$$
\text{mean: } a'=\frac aN,\ b'=\frac bN;\qquad
\text{sum: } a'=a,\ b'=N\,b
\tag{4.30}
$$

| 操作 | 对 $a$、$b$ 的影响 |
|---|---|
| 数字增益 $G_\text{d}$、HDR 短曝光比 $r$（增益相同） | 按 (4.29)，取 $k=G_\text{d}$ 或 $r$；折算到输入端的噪声不变 |
| 曝光时间 | 改变 $x$，不改变 $a$；在约定 A 下 $b$ 随暗电流变化 |
| 模拟增益 | $a\propto G_\text{a}$，但 $b$ 的增长慢于 $G_\text{a}^2$（04.8） |
| 转换增益模式 | 新的 $K$；$b$ 必须单独标定（04.8） |
| 插值、线性滤波 $\mathbf y'=A\mathbf y$ | 协方差为 $A\Sigma A^\top$；相邻输出变得相关 |
| 随机或估计得到的缩放 | 不适用 (4.29)；工具会拒绝（04.13） |
| 相关帧（重复帧、时域降噪） | $\operatorname{Var}(\bar y)=\mathbf 1^\top\Sigma_t\mathbf 1/N^2$，而不是 $b/N$ |

如果缩放后的结果再次舍入，只有在能证明第二次舍入误差独立且均匀时，才加上 $1/12$ 输出 DN²；整数增益使数值保持在整数网格上，不增加任何量（04.3）。截断点也随之缩放：乘以 $k$ 后为 $k(W-\mathrm{BL})$。

**示例（理论）。** $a=0.5$，$b=4$；12 位 RAW，$\mathrm{BL}=256$，$W=4095$：

```python
from sensor_noise.exposure_normalization import normalize_exposure

v = normalize_exposure(0.5, 4.0, operation="bl_error", delta_dn=-10)
print("BL 10 DN too low: b' =", v["v"]["b_prime_dn2"], " zero variance at x' =", v["v"]["zero_var_x_dn"], v["notes"])
v = normalize_exposure(0.5, 4.0, operation="normalize_unit", bl_dn=256, white_level=4095)["v"]
print("normalized: a_n =", f"{v['a_prime_norm']:.6e}", " b_n =", f"{v['b_prime_norm2']:.6e}")
for k in (1, 4):
    v = normalize_exposure(0.5, 4.0, operation="digital_scale", k=k, x_eval_dn=1000)["v"]
    print(f"k={k}: a'={v['a_prime_dn']}, b'={v['b_prime_dn2']}, Var at x'=1000: {v['var_at_x_dn2']}, SNR {v['snr_at_x']:.4f}")
v = normalize_exposure(0.5, 4.0, operation="average_N", N=4, frames_independent=True)["v"]
print("average of 4 independent frames: a' =", v["a_prime_dn"], " b' =", v["b_prime_dn2"])
print("average without independence:", normalize_exposure(0.5, 4.0, operation="average_N", N=4)["notes"][1])
v = normalize_exposure(0.5, 4.0, operation="linear_combination", weights=[0.5, 0.5],
                       covariance=[[504, 504], [504, 504]])["v"]
print("mean of two identical frames at x=1000:", v["var_at_x_dn2"], "DN^2 (not 252)")
```

```text
BL 10 DN too low: b' = -1.0  zero variance at x' = 2.0 [['warn', 'W_NEGATIVE_B']]
normalized: a_n = 1.302423e-04  b_n = 2.714087e-07
k=1: a'=0.5, b'=4.0, Var at x'=1000: 504.0, SNR 44.5435
k=4: a'=2.0, b'=64.0, Var at x'=1000: 2064.0, SNR 22.0113
average of 4 independent frames: a' = 0.125  b' = 1.0
average without independence: ['err', 'E_RANGE', 'frames_independent']
mean of two identical frames at x=1000: 504.0 DN^2 (not 252)
```

把短曝光乘以 4 缩放到长曝光的亮度后，在相同输出电平下其 SNR 只有一半（22.0 对 44.5）：散粒噪声主导时 SNR 之比为 $\sqrt r$，读出噪声主导时为 $r$。除非调用者声明各帧相互独立，平均工具拒绝把 $b$ 除以 $N$；对两个完全相同的帧取平均，其方差保持不变。曝光归一化及其陷阱在 04.13 中继续讨论。

## 6. 减去黑电平后在零处截断

把暗信号 $y\sim\mathcal N(0,\sigma^2)$ 截断为 $\max(y,0)$，得到一个**整流**正态分布：所有负值变为 0，因此一半的概率质量位于 0 处。其矩（理论）为

$$
E[\max(y,0)]=\frac{\sigma}{\sqrt{2\pi}}\approx0.398942\,\sigma,\qquad
\operatorname{Var}[\max(y,0)]=\sigma^2\Big(\frac12-\frac1{2\pi}\Big)\approx0.340845\,\sigma^2
\tag{4.31}
$$

这些不是截尾正态分布（只保留 $y>0$）的矩。Foi 等人在归一化域中用 $\tilde z=\max(0,\min(z,1))$ 处理截断（§IV，Eqs. (29)–(30)），并给出了整流分布的密度（Eq. (31)）[R4]。

```python
import numpy as np
from sensor_noise.noise_model import rectified_normal_moments

print(rectified_normal_moments(1.0)["v"])
y = np.random.Generator(np.random.PCG64(7)).normal(0.0, 1.0, 1_000_000)   # dark, BL already removed
clipped = np.maximum(y, 0.0)
print(round(clipped.mean(), 3), round(clipped.var(), 3), round(float(np.mean(clipped == 0)), 3))
```

```text
{'mean_dn': 0.3989422804014327, 'variance_dn2': 0.3408450569081046}
0.399 0.341 0.5
```

暗均值升高，方差降到真实值的约 34 %，因此由截断数据得到的 PTC 或暗噪声估计在两个坐标上都是错的。本章的工具在减去黑电平后始终保留负值。码值在黑电平处堆积只会触发警告 `W_ZERO_PILEUP`：合理的量化和较小的黑电平同样会造成堆积，因此它本身不能证明发生了截断（04.9 §5）。

![图 4-11. 量化与截断](../../../assets/04_Sensor_Noise/fig4-11_quantization_clipping.svg)

*图 4-11. 理论。(a) 对于 $\sigma$ = 0.1、0.3、0.5 和 1 DN 的高斯噪声，舍入码值的精确方差随均值码值相位的变化（虚线：$\sigma^2+\Delta^2/12$）。(b) $\sigma$ = 2 DN、均值为 0 时，减去黑电平后在 0 处截断：一半的概率质量堆积在 0 处，均值变为 0.80 DN，方差变为 1.36 DN² 而不是 4 DN² (4.31)。由 `examples/python/sensor_noise_figures.py` 生成。*

## 7. 交互式计算器

下面的计算器针对给定的 $K$、$\sigma_d$、DSNU、PRNU 和饱和值，计算本页的理论模型：在输入的信号值处给出时间方差 $ax+b$、空间方差、单帧方差、SNR 和双对数斜率，以及两个交叉点。它只做理论计算：不拟合数据，假设约定 A 以及线性、无截断的传感器，并且只有在启用量化时才加上 $\Delta^2/12$。超过饱和的点返回 N/A，并附 `W_SATURATED`；PRNU 为零时，PRNU 交叉点为 N/A。

<div class="timing-calc noise-calc" data-noise-calculator="noise_model" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 8. 常见错误

| 错误 | 后果 |
|---|---|
| 把 $b$ 称为“读出噪声” | $b$ 以 DN² 为单位，包含量化，并且在约定 A 下还包含暗电流散粒噪声 |
| 拟合与合成之间混用约定 A 和 B | $b$ 相差 $K^2\mu_It$ |
| 减去黑电平后截断到 0 | 暗均值偏高，方差约为真实值的 34 % |
| 把拟合得到的负 $b$ 当作物理量 | 它表明黑电平或拟合范围有问题 (4.27) |
| 对随机或估计得到的 $k$、或对相关帧应用 $a'=ka$、$b'=k^2b$ | 方差错误；见 §5 中的表 |
| 在镜头阴影或白平衡增益之后加噪声而不变换 $a$、$b$ | 产生与位置或通道相关的误差；应在这些增益之前加噪声，或变换参数 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 使用：§2.4 Eqs. (14)–(15)，§3.1，§6.6。
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Trans. Image Process.*, 17(10):1737–1754, Oct. 2008. DOI 10.1109/TIP.2008.2001399. 只读了作者最终版（§II，Eqs. (1)–(6) 和 §II.A；§IV，Eqs. (29)–(31)）；不引用期刊页码。

约定 B 的结果、黑电平误差 (4.27)、缩放规则 (4.29)–(4.30) 以及整流正态分布的矩 (4.31) 均由本章推导。未进行任何硬件测量。

---

[← 上一节：04.5 FPN、DSNU 与 PRNU](05_FPN_DSNU_PRNU.md) | [04 传感器噪声](README.md) | [下一节：04.7 光子转移曲线 →](07_Photon_Transfer_Curve.md)
