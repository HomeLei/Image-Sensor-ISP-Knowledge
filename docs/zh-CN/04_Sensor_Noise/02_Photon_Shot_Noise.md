[English](../../en/04_Sensor_Noise/02_Photon_Shot_Noise.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/02_Photon_Shot_Noise.md)

# 04.2 光子散粒噪声

即使是一个完美的传感器、处在完全稳定的光照下，每一帧得到的电子数也各不相同，因为光子是随机到达的。本页推导这一过程的泊松统计，说明量子效率使统计仍保持泊松分布，解释散粒噪声方差为什么随信号线性增长（这正是 PTC 斜率的来源），并说明波动光源会额外带来什么。

> **学习目标**
>
> - 推导泊松计数的均值 = 方差，并说明其背后的假设。
> - 解释为什么量子效率（二项稀疏化）使电子计数仍服从泊松分布。
> - 在电子域与 DN 域之间换算散粒噪声，并解释为什么 DN 域中的方差以斜率 $K$ 增长。
> - 计算波动光源带来的额外方差及其对局部 PTC 斜率的影响。

## 1. 泊松统计

如果光子以恒定（或缓慢变化）的速率相互独立地到达，那么一次曝光期间计数到的光子数 $N$ 服从参数为 $\lambda$（期望计数）的泊松分布：

$$
P(N=n)=\frac{e^{-\lambda}\lambda^n}{n!},\qquad E[N]=\operatorname{Var}(N)=\lambda
\tag{4.5, 4.6}
$$

**推导。** 均值为

$$
\begin{aligned}E[N]&=\sum_{n\ge1}n\,e^{-\lambda}\lambda^n/n!\\&=\lambda\sum_{n\ge1}e^{-\lambda}\lambda^{n-1}/(n-1)!=\lambda\end{aligned}
$$

同理 $E[N(N-1)]=\lambda^2$，因此

$$
\begin{aligned}\operatorname{Var}(N)&=E[N(N-1)]+E[N]\\&\quad-E[N]^2=\lambda\end{aligned}
$$

随时间变化的速率仍然给出泊松计数，此时 $\lambda$ 等于速率在曝光时间内的积分。EMVA 1288 把收集电荷服从泊松分布作为模型前提（[R1] §2.4）；本章同样如此，不讨论特殊光源的统计特性（热光的聚束效应、激光）。

## 2. 量子效率使计数保持泊松分布

每个光子以概率 $\eta$ 产生一个电子，且与其他光子相互独立（二项稀疏化）。利用光子计数的概率生成函数 $G_{N_p}(z)=\exp(\mu_p(z-1))$：

$$
G_{N_e}(z)=G_{N_p}(1-\eta+\eta z)=\exp\big(\mu_p\eta(z-1)\big)
\ \Rightarrow\ \mu_e=\eta\mu_p,\ \ \sigma_e^2=\mu_e
\tag{4.7}
$$

电子计数仍服从泊松分布，均值为 $\eta\mu_p$。右侧结果即 [R1] Eq. (13)（§2.4）。每个像素 1000 个光子、$\eta=0.6$ 时的仿真：

```python
import numpy as np

rng = np.random.Generator(np.random.PCG64(2))
n = 1_000_000
photons = rng.poisson(1000.0, n)
electrons = rng.binomial(photons, 0.6)           # each photon gives one electron with probability 0.6
print(f"photons   mean {photons.mean():8.1f}  variance {photons.var():8.1f}")
print(f"electrons mean {electrons.mean():8.1f}  variance {electrons.var():8.1f}")

lam = 10_000.0 * (1.0 + 0.01 * rng.standard_normal(n))   # 1 % frame-to-frame source fluctuation
mixed = rng.poisson(lam)
print(f"mixed     mean {mixed.mean():8.0f}  variance {mixed.var():8.0f}")
```

```text
photons   mean   1000.0  variance   1002.9
electrons mean    600.0  variance    600.8
mixed     mean    10000  variance    20015
```

（仿真。）电子的均值和方差都约为 600。最后一行属于第 4 节。

**条件。** EMVA 1288 Linear 假设时间噪声只由暗噪声和散粒噪声组成，这排除了电子倍增 CCD 和像增强器（[R1] §1.2，假设 4）；并假设一个光子最多产生一个电子，这在深紫外波段不成立（[R1] §1.2，假设 6）。

## 3. 散粒噪声与信号的关系

由 (4.7) 和线性信号模型 $\mu_y-\mu_{y.\text{dark}}=K\mu_e$：

$$
\sigma_e=\sqrt{\mu_e},\qquad \mathrm{SNR}_\text{shot}=\sqrt{\mu_e},\qquad
\sigma^2_{y,\text{shot}}=K^2\mu_e=K\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.8}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $\mu_e$ | 光电子的平均数 | e⁻ |
| $K$ | 系统增益（总增益） | DN/e⁻ |
| $\mu_y-\mu_{y.\text{dark}}$ | 净平均信号 | DN |
| $\sigma^2_{y,\text{shot}}$ | 以 DN 表示的散粒噪声方差 | DN² |

- **电子域。** 标准差随信号的平方根增长：在双对数图上斜率为 1/2。
- **DN 域。** **方差**随净信号线性增长，斜率为 $K$。这就是光子转移曲线斜率的来源（04.7）。
- **曝光。** 曝光加倍使 $\mathrm{SNR}_\text{shot}$ 乘以 $\sqrt2$，即 +3.01 dB。

**示例（理论）。**

| $\mu_e$ [e⁻] | 1 | 10 | 100 | 1 000 | 10 000 |
|---|---|---|---|---|---|
| $\sigma_e$ [e⁻] | 1 | 3.16 | 10 | 31.6 | 100 |
| $\mathrm{SNR}_\text{shot}$ [dB] | 0 | 10 | 20 | 30 | 40 |

当 $K=0.5$ DN/e⁻ 时，1000 DN 的净信号对应 2000 e⁻，其散粒噪声方差为 $0.5\times1000=500$ DN²（标准差 22.4 DN，而不是 $\sqrt{1000}=31.6$ DN）。关闭高斯部分后，RAW 合成工具可以复现这一结果：

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

out = synthesize(np.full(1_000_000, 1000.0), output_mode="linear_float",
                 K=0.5, b_measured_dn2=0.0, seed=3)
y = out["v"]["y"]
print(f"mean {y.mean():.2f} DN  variance {y.var():.2f} DN^2  third moment {np.mean((y - y.mean())**3):.1f} DN^3")
print(out["label"], out["notes"])
```

```text
mean 999.98 DN  variance 500.80 DN^2  third moment 248.9 DN^3
simulated [['info', 'I_SIMULATED']]
```

（仿真。）方差与 500 DN² 之差在其标准误差（约 0.7 DN²）之内。缩放后泊松计数的三阶中心矩为 $K^2x=250$ DN³；同方差的高斯分布则为 0。正是这种偏斜在低信号下区分了泊松-高斯模型与异方差高斯模型（04.13）。

![图 4-4. 噪声随信号的变化](../../../assets/04_Sensor_Noise/fig4-4_noise_vs_signal.svg)

*图 4-4. 理论。双对数坐标下噪声（e⁻）随信号（e⁻）的变化：读出/暗噪声底（斜率 0）、散粒噪声 $\sqrt{\mu_e}$（斜率 1/2）、与 $\mu_e$ 成正比的 PRNU（斜率 1）、它们的总和以及饱和。参数：$K=0.5$ DN/e⁻，$\sigma_d=2$ e⁻，PRNU 1 %，$\mu_{e.\text{sat}}=10\,000$ e⁻。由 `examples/python/sensor_noise_figures.py` 生成。*

**交叉点（理论，图 4-4 的参数）。** 时间噪声底为 $\sigma_d^2+\sigma_q^2/K^2=4+\tfrac{1}{12}/0.25=13/3$ e⁻²，因此散粒噪声在 $\mu_e=13/3\approx4.33$ e⁻（$x=b/a=13/6$ DN）处等于噪声底。散粒噪声在 $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻（$x=a/\mathrm{PRNU}^2=5000$ DN）处等于 PRNU 项。在这组参数下，PRNU 项直到饱和容量处才达到散粒噪声的水平。

## 4. 波动光源：混合泊松分布

如果期望计数 $\lambda$ 本身逐帧变化（光源漂移、闪烁、电源不稳），由全方差定律得

$$
\operatorname{Var}(N)=E[\lambda]+\operatorname{Var}(\lambda)
\tag{4.9}
$$

**示例（理论，与上面仿真的最后一行一致）。** $\lambda=10\,000$ e⁻、逐帧标准差为 1 % 时，额外增加 $(0.01\times10\,000)^2=10\,000$ e⁻²，与散粒噪声本身一样大：方差是纯散粒方差的两倍（也是过原点割线斜率的两倍）。方差曲线 $v(\mu)=\mu+c^2\mu^2$ 在该点的**局部**斜率为 $1+2c^2\mu=3$，因此在该信号附近拟合的 PTC 会得到 $K$ 的三倍斜率。这就是 PTC 测量必须监测光源的原因（04.7）。注意它与 PRNU 的区别：(4.9) 是逐帧变化的时间效应，而 PRNU（04.5）在像素之间是固定的。

## 5. 在成像链中的位置及成立条件

散粒噪声产生于光电二极管，并经过图 4-1 中的每一级增益。在 DN 域中，它的标准差乘以 $K$，方差乘以 $K^2$：$\sigma^2_{y,\text{shot}}=K^2\mu_e=Kx$，其中净信号 $x=K\mu_e$（4.8）。它是信号的一部分，而不是事后叠加的东西。绝对散粒噪声与相对散粒噪声的变化方向相反：收集的电子数 $N_e$ 越多，标准差 $\sigma_\text{shot}=\sqrt{N_e}$ e⁻ 越**大**，而相对噪声 $\sigma_\text{shot}/N_e=1/\sqrt{N_e}$ 越小，因此散粒噪声受限的 SNR $\sqrt{N_e}$ 提高。从 100 e⁻ 增加到 400 e⁻ 时，散粒噪声从 10 e⁻ 增大到 20 e⁻，相对噪声从 10 % 降到 5 %（理论）。因此，更多的光、更长的曝光、更大的像素或更高的 $\eta$ 都会提高 SNR；对 $n$ 幅独立帧取平均可把相对噪声降到 $1/\sqrt{nN_e}$。这些做法都不会让更大信号的绝对散粒噪声变小。

(4.8) 在以下条件下成立：

- 响应是线性的，且 $K$ 不随信号变化；
- 没有发生截断（在 0 或 $W$ 处）；
- 数据未经非线性处理。分段线性压扩的 RAW 必须先解压，而且解压后每一段的量化步长都不同（第 09 章）。

它只描述时间噪声；固定的 PRNU 项在 04.5 中加入。

## 6. 常见错误

| 错误 | 为什么错 |
|---|---|
| “DN 域中的散粒噪声是 $\sqrt{\text{DN}}$” | 仅当 $K=1$ DN/e⁻ 时成立。在 DN 域中，**方差**是净信号的 $K$ 倍 |
| 使用包含黑电平的 RAW 均值 | 黑电平和暗信号不含光子散粒噪声；应使用 $\mu_y-\mu_{y.\text{dark}}$ |
| 直接在 DN 值上采样泊松噪声 | 先除以 $K$，采样电子，再乘回去（04.13） |
| 在光源漂移时读取 PTC 斜率 | 光源波动增加 $c^2\mu^2$，并抬高局部斜率 (4.9) |
| 在去马赛克、降噪或锐化后的图像上测量散粒噪声 | 空间处理破坏了白噪声模型（[R1] §1.2，假设 3） |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 引用：§1.2 假设 3、4 和 6；§2.4 Eq. (13)。

---

[← 上一节：04.1 噪声基础](01_Noise_Fundamentals.md) | [04 传感器噪声](README.md) | [下一节：04.3 读出噪声与量化噪声 →](03_Read_and_Quantization_Noise.md)
