[English](../../en/04_Sensor_Noise/13_RAW_Noise_Synthesis.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/13_RAW_Noise_Synthesis.md)

# 04.13 RAW 噪声合成

校准得到的参数有两个方向的用途。曝光归一化回答的是：一帧被缩放、平均或求和时，$a$ 和 $b$ 如何变化。噪声合成则用校准得到的统计特性，由干净图像生成新的 RAW 数据，例如用于测试或训练降噪器。本节讨论这两方面：缩放规则及其适用边界，合成算法及其两种输出模式和噪声预算，如何验证随机输出，以及把结果用作训练数据时需要注意什么。

> **学习目标**
>
> - 只在确定性缩放系数 $k$ 下应用 $a'=ka$、$b'=k^2b$，并在对齐不同曝光时使用每个曝光自己的 $b(t)$。
> - 在 `linear_float`（实测数字域 $b$）和 `raw_quantized`（显式给出的量化前 $b$）之间做出选择，并知道为什么没有默认的 $b-1/12$。
> - 描述 RAW 约定：先加黑电平、half-up 舍入，再截断，最后转换为无符号整数。
> - 处理本身是 $N$ 帧平均的干净参考图像。
> - 解释如何用预先登记的随机种子和固定阈值验证随机输出。

## 1. 曝光归一化

**定理（理论）。** 设 $y$ 位于扣除黑电平后的 DN 域，且 $\operatorname{Var}(y\mid x)=ax+b$；又设 $y'=ky$，其中 $k>0$ 为确定性常数。则 $x'=kx$，且

$$
\operatorname{Var}(y'\mid x')=k^2(ax+b)=(ka)\,x'+k^2b
\ \Rightarrow\ a'=ka,\ \ b'=k^2b
\tag{4.29}
$$

条件：

1. $k$ 固定且与信号无关。由 AE 根据当前帧计算的增益，或由同一份含噪数据估计的增益，都是随机变量。
2. 在扣除黑电平之后再相乘。对 $y_\text{raw}$ 缩放会把黑电平缩放为 $k\,\mathrm{BL}$，之后必须将其去除。
3. 没有截断，也没有重新量化。对缩放后的值取整约增加 1/12 输出 DN²，而且仅在 04.3 的条件下成立。
4. 截断点也随之缩放：按 $k$ 归一化的短曝光在 $k(W-\mathrm{BL})$ 处饱和。

| 操作 | $a'$ | $b'$ |
|---|---|---|
| HDR 短曝光 × 曝光比 $r$（相同增益） | $ra$ | $r^2b$ |
| $N$ 幅独立帧的平均 | $a/N$ | $b/N$ |
| $N$ 帧求和，或数字域 2×2 同色求和 | $a$ | $Nb$ |
| LCG × $r=K_H/K_L$ 换算到 HCG 尺度 | $K_H$ | $r^2b_L$ |
| 空间变化的增益 $g(i)$（镜头阴影校正） | $g(i)a$ | $g(i)^2b$，噪声随位置变化 |

改变曝光时间改变的是 $x$，而不是 $a$ 和 $b$（只是在约定 A 中 $b$ 会随暗电流增长）；改变模拟增益或转换增益模式则根本不是缩放（04.8）。

**(4.29) 不适用的情况。**

| 情况 | 正确处理 |
|---|---|
| 一般线性运算（插值、去马赛克的线性部分、重采样） | $\Sigma'=A\Sigma A^\top$；输出之间变得相关。对两个方差为 504 的独立像素取平均，得到 252，而不是按“每个像素 × 1/2”得到的 126 |
| 被平均的帧并不独立（重复帧、时域降噪器的输出） | $\operatorname{Var}(\bar y)=\mathbf 1^\top\Sigma_t\mathbf 1/N^2$；两幅相同的帧平均后仍为 504，而不是 252 |
| 随机的 $k$ | $\operatorname{Var}(kY)\ne E[k]^2\operatorname{Var}(Y)$；当 $Y=k\in\{1,2\}$ 等概率时，真实方差为 2.25，而确定性公式给出 0.5625。工具**拒绝**这种情况（`E_RANDOM_SCALE_UNSUPPORTED`），不输出方差 |
| 把不同曝光的帧对齐到同一尺度 | 使用每个曝光自己的 $b(t)$（包括其暗电流散粒噪声），再乘以 $k^2$ |
| $K$ 不同的帧，或被截断的帧 | 不适用；分别做归一化并检查截断 |

**单位归一化。** `normalize_unit` 除以 $s=W-\mathrm{BL}$（04.6）：$a_n=a/s$，$b_n=b/s^2$。改为除以 $W$，或在扣除黑电平之前归一化，都会得到不同的数值；必须记录所用的顺序。

**重新量化。** 设置 `requantize=True` 时，只有当 `requant_independent=True` 声明取整误差独立且均匀分布时，工具才加上 $1/12$ 输出 DN²；否则方差为 `null` 并给出 `W_REQUANT_UNVERIFIED`。

```python
from sensor_noise.exposure_normalization import normalize_exposure as ne

r = ne(0.5, 4.0, k=4, x_eval_dn=1000, bl_dn=256, white_level=4095)["v"]   # short frame x 4
print("a' = %g, b' = %g, Var(1000) = %g, SNR = %.4f, clip at %g DN"
      % (r["a_prime_dn"], r["b_prime_dn2"], r["var_at_x_dn2"], r["snr_at_x"], r["clip_level_dn"]))
print("long frame: Var(1000) = %g, SNR = %.4f" % (0.5 * 1000 + 4, 1000 / (0.5 * 1000 + 4) ** 0.5))
e = ne(0.5, 10.0, operation="exposure_rescale", k=4, b_short_dn2=4 + 15 * 0.1)["v"]
print("own b(t_short) = 5.5 -> b' =", e["b_prime_dn2"], "(long-exposure b = 10 would give 160)")
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True)
print("requantized, independence not declared:", q["v"]["var_at_x_dn2"], q["notes"])
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True, requant_independent=True)
print("requantized, independence declared: %.4f" % q["v"]["var_at_x_dn2"])
u = ne(0.5, 4.0, operation="normalize_unit", bl_dn=256, white_level=4095)["v"]
print("unit scale: a_n = %.10e, b_n = %.10e" % (u["a_prime_norm"], u["b_prime_norm2"]))
z = ne(0.5, 4.0, k=4, scale_is_estimated=True)
print(z["v"]["b_prime_dn2"], z["notes"])
```

输出（理论）：

```text
a' = 2, b' = 64, Var(1000) = 2064, SNR = 22.0113, clip at 15356 DN
long frame: Var(1000) = 504, SNR = 44.5435
own b(t_short) = 5.5 -> b' = 88.0 (long-exposure b = 10 would give 160)
requantized, independence not declared: None [['warn', 'W_REQUANT_UNVERIFIED']]
requantized, independence declared: 2064.0833
unit scale: a_n = 1.3024225059e-04, b_n = 2.7140870140e-07
None [['err', 'invalid'], ['err', 'E_RANDOM_SCALE_UNSUPPORTED', 'scale_is_estimated']]
```

在归一化亮度相同时，缩放后的短曝光在散粒噪声项上的方差是长曝光的 4 倍，在噪声底上是 16 倍。在散粒噪声占主导处 SNR 之比为 $\sqrt r$，在噪声底占主导处为 $r$。

![图 4-12. 曝光归一化](../../../assets/04_Sensor_Noise/fig4-12_exposure_normalization.svg)

*图 4-12. 曝光归一化。理论。长曝光（a = 0.5 DN，b = 4 DN²）和按 k = 4 缩放的短曝光（a′ = 2 DN，b′ = 64 DN²）的 (a) 方差和 (b) SNR 随归一化信号的变化。由 `examples/python/sensor_noise_figures.py` 生成。*

该计算器在浏览器中提供上述运算的一部分：数字缩放、使用短曝光自己的 $b$ 进行重新缩放、$N$ 幅独立帧的平均与求和、黑电平误差以及单位归一化。给定协方差的线性组合和拒绝随机缩放属于 Python 与 JavaScript 工具（`normalize_exposure`），不在本页控件中。它只是理论计算。在未声明独立性时对重新量化返回 N/A，并报告运算后的截断电平（单位为 DN，单位归一化时为 1）；图中每条曲线只画到自己的截断电平。它不检查真实帧是否独立、是否未被截断。

<div class="timing-calc noise-calc" data-noise-calculator="normalize_exposure" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 2. 合成算法

对于 DN 域中的一个 Bayer 通道（理论；生成模型为 04.6 的 (4.24)）：

```text
input : clean x >= 0 [DN, black level removed], K [DN/e-], sigma_r [DN],
        BL [DN_raw], W [DN_raw], optional sigma_row [DN], seed
1. lam   = x / K                         # expected electrons
2. n     ~ Poisson(lam)                  # exact sampler, independent per pixel
3. y     = K * n + Normal(0, sigma_r^2)  # + row offset Normal(0, sigma_row^2) shared by one row
4. y_raw = clip(round(y + BL), 0, W)
5. output y_raw and metadata {seed, generator, parameters, label: "Simulated"}
```

用于验证的 S1 矩为

$$
E[y]=x,\qquad \operatorname{Var}(y)=Kx+\sigma_r^2\ (+\sigma_\text{row}^2),\qquad
\mu_3(y)=K^3\lambda=K^2x
\tag{4.56}
$$

三阶中心矩来自泊松部分，它把泊松-高斯模型与异方差高斯近似区分开来：

$$
y=x+\sqrt{\max(ax+b,0)}\,\xi,\quad \xi\sim\mathcal N(0,1)
\tag{4.55}
$$

后者的均值和方差与之相同，但偏度为零 [R7, §3.1, Eq. (1)]。在 $\lambda$ 较小时（例如低于 10），两者差别明显。工具两者都提供（`noise_model="poisson_gaussian"` 或 `"hetero_gaussian"`），并记录所用的是哪一个。

![图 4-13. RAW 噪声合成](../../../assets/04_Sensor_Noise/fig4-13_raw_synthesis.svg)

*图 4-13. RAW 噪声合成。概念。干净的线性信号 → 泊松和高斯像素噪声 → 包含在 b 内的行噪声 → S1 浮点输出或 S3 RAW 输出（黑电平、half-up 舍入、截断、类型转换）→ 统计验证。由 `examples/python/sensor_noise_figures.py` 生成。*

![图 4-6. 泊松-高斯方差](../../../assets/04_Sensor_Noise/fig4-6_poisson_gaussian.svg)

*图 4-6. 泊松-高斯方差。仿真 + 理论。合成 `linear_float` 数据（在 0 到 600 DN 的 31 个电平上各 2000 个像素）的样本方差，与模型直线 Var(y|x) = ax + b（a = 0.5 DN，b = 4 DN²）以及样本方差的 95 % 范围的对比。由 `examples/python/sensor_noise_figures.py` 生成。*

## 3. 两种输出模式与噪声预算

| 项目 | `linear_float` | `raw_quantized` |
|---|---|---|
| 输出状态 | S1：含噪浮点数，无黑电平，未量化，未截断 | S3：带黑电平的原生 ADC 码值 |
| dtype | float64 | $W\le65535$ 时为 uint16，最大到 $2^{32}-1$ 时为 uint32 |
| 噪声参数 | $K$ 和**实测数字域** $b$（`b_measured_dn2`） | $K$ 和**量化前** $b$（`b_pre_quantization_dn2`），必须给出 |
| 量化 | 无 | 在 float64 上做 half-up 舍入 $\lfloor v+\tfrac12\rfloor$，再截断到 $[0,W]$，然后转换类型 |
| 验证 | S1 矩 (4.56) | 码值的精确离散分布；永远不用 S1 矩 |

必须区分三种方差：

| 量 | 字段 | 含义 |
|---|---|---|
| 实测数字域方差 | `b_measured_dn2` | 由量化后的 RAW 测得的零信号时间方差；包含量化、行噪声以及所有其他数字域效应（04.11，`b_affine_dn2`） |
| 量化前方差 | `b_pre_quantization_dn2` | ADC 取整之前连续噪声的方差；必须由用户提供（独立的连续域校准、电路仿真或设计假设） |
| 输出方差 | – | 量化和截断之后输出码值的方差；由上述两者以及黑电平相位决定 |

**没有默认的 $b-1/12$。** 记 $e=Q(Z)-Z$，则

$$
\begin{aligned}\operatorname{Var}(Q(Z))&=\operatorname{Var}(Z)+\operatorname{Var}(e)\\&\quad+2\operatorname{Cov}(Z,e)\end{aligned}
$$

只有当 $e$ 接近均匀分布且与 $Z$ 不相关时，量化才增加 1/12。对于 $\sigma\ge1$ DN 的高斯噪声、固定的信号中心、单位码值网格且无截断，“+1/12”的误差低于 $1.1\times10^{-8}$ DN²（理论）。在低噪声时它不成立，输出方差取决于黑电平在码值网格上的位置：

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

for bl in (256, 256.5):                        # integer and half-integer black-level phase
    raw = synthesize(np.zeros((1000, 1000)), output_mode="raw_quantized", K=0.5,
                     b_pre_quantization_dn2=1 / 60, bl_dn=bl, white_level=4095, seed=3)["v"]["raw"]
    print("BL %.1f: output variance %.6f DN^2" % (bl, raw.astype(np.float64).var(ddof=1)))
```

输出（仿真）：`BL 256.0: output variance 0.000107 DN^2` 和 `BL 256.5: output variance 0.250000 DN^2`。量化前方差 $1/60$ 正是“实测 0.1 减去 1/12”会得到的值，但两种相位都没有还原出 0.1（精确值为 0.0001075 和 0.25000）。因此，只给出 `b_measured_dn2` 的 `raw_quantized` 返回 `E_NOISE_BUDGET_UNIDENTIFIABLE`；工具既不扣除默认值，也不尝试推断量化前的值。

**行噪声包含在 $b$ 内。** `sigma_row_dn` 是每个传感器行一个的高斯偏移，由该行的两种颜色共享，它是给定 $b$ 的**一部分**：独立像素部分的方差为 $b-\sigma_\text{row}^2$。$\sigma_\text{row}^2>b$ 会被拒绝（`E_ROW_EXCEEDS_B`）。在实测 $b$ 之上再加行噪声会把它计算两次，因为实测 $b$ 已经包含了它。

**界限。** 精确泊松模式拒绝 $K\le0$（`E_K_NONPOSITIVE`）、$b<0$（`E_B_NEGATIVE`）和 $\lambda>10^9$（`E_LAMBDA_RANGE`，项目规则）。负的干净值默认被拒绝（`E_NEGATIVE_CLEAN`，并给出像素索引）；`negative_policy="clamp"` 把它们置为 0 并计数，验证目标随之变为钳位后的值。`adc_lsb_dn` 必须为 1：以移位方式存储的数据必须先转换回原生码值。

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize, quantize_raw

clean = np.full((1000, 1000), 1000.0)          # S0: 1000 DN above black level
s1 = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7)
y = s1["v"]["y"]
print("S1: mean %.3f, var %.2f (theory 1000 / 504), dtype %s"
      % (y.mean(), y.var(ddof=1), y.dtype), s1["v"]["meta"]["noise_budget"])
s3 = synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=4.0,
                bl_dn=256, white_level=4095, seed=7)
r = s3["v"]["raw"].astype(np.float64)
print("S3: mean %.3f, var %.2f (discrete theory 1256.000 / 504.0833), dtype %s"
      % (r.mean(), r.var(ddof=1), s3["v"]["raw"].dtype), s3["v"]["meta"]["noise_budget"])
bad = synthesize(clean, output_mode="raw_quantized", K=0.5, b_measured_dn2=4.0,
                 bl_dn=256, white_level=4095, seed=7)
print(bad["notes"])
print(quantize_raw([0.0, 0.5, -0.5, 4000.0], 256.5, 4095))   # half-up, clip, cast
ref = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7,
                 reference_frame_count=8)
print(ref["notes"], ref["v"]["meta"]["reference_residual_variance_fraction"])
row = synthesize(np.zeros((4096, 1000)), output_mode="linear_float", K=0.5, b_measured_dn2=4.5,
                 sigma_row_dn=0.5 ** 0.5, seed=7)["v"]["y"]
print("row noise inside b: pixel var %.3f (b = 4.5), var of row means %.3f (theory 0.504)"
      % (row.var(ddof=1), row.mean(axis=1).var(ddof=1)))
print(synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=0.5,
                 sigma_row_dn=1.0, bl_dn=256, white_level=4095, seed=7)["notes"])
```

输出（仿真）：

```text
S1: mean 1000.005, var 503.33 (theory 1000 / 504), dtype float64 measured_digital
S3: mean 1256.005, var 503.40 (discrete theory 1256.000 / 504.0833), dtype uint16 pre_quantization
[['err', 'invalid'], ['err', 'E_NOISE_BUDGET_UNIDENTIFIABLE', 'b_pre_quantization_dn2']]
[ 257  257  256 4095]
[['info', 'I_SIMULATED'], ['warn', 'W_NOISY_REFERENCE']] 0.125
row noise inside b: pixel var 4.496 (b = 4.5), var of row means 0.500 (theory 0.504)
[['err', 'invalid'], ['err', 'E_ROW_EXCEEDS_B', 'sigma_row_dn']]
```

两次运行使用相同的随机种子，因此随机抽样相同；S3 与 S1 的差别在于黑电平和取整。这里 $10^6$ 个像素的样本方差的标准误差约为 0.71 DN²，因此 503.33 与 504 相符。half-up 舍入把 $256.5$ 变为 257（half-even 舍入会给出 256），$-0.5+256.5=256$ 保持为 256，而 $4256.5$ 在类型转换前被截断为 $W=4095$。

## 4. 含噪的干净参考

如果干净图像本身是 $N$ 帧的平均，它的条件方差为 $(ax+b)/N$，在其上合成 $(a,b)$ 噪声后总方差为 $(ax+b)(1+1/N)$。从 $b$ 中减去 $b/N$ 并不能解决问题：所需的校正 $(ax+b)(1-1/N)$ 取决于未知的 $x$，$b$ 和 $N$ 较小时预算会变为负值，而且结果不再是泊松分布。因此工具不做任何改动。设置 `reference_frame_count=N` 时，它给出 `W_NOISY_REFERENCE`，并在元数据中记录一次残差比例 $1/N$（上例中 $N=8$ 时为 0.125）。参数 $a$ 和 $b$ 保持给定值，因此残差既不被校正，也不被重复计算。

## 5. 统计验证

合成器是随机的，因此对它的测试是统计性的。验证方案事先固定，不会迁就被测的实现：

- **生成器与随机种子。** NumPy `Generator(PCG64)`；一个根种子用 `SeedSequence.spawn` 拆分为 20 个子流，每个断言一个，并在运行测试之前登记。记录 NumPy 版本。随机测试仅用 Python；不做跨语言的随机比较。
- **断言。** 20 个断言，各有固定的输入、输出状态（S1 或 S3）、统计量（均值、方差、三阶中心矩、某一码值的概率、行均值统计量）、来自理论或精确离散分布的期望值、独立抽样单位（像素；存在行噪声时为行）以及样本量（$10^6$ 个像素，三阶矩用 $4\times10^6$ 个，行统计量用 4096 行、每行 1000 个像素）。
- **阈值。** 事件概率使用精确的等尾二项检验；零信号方差和行统计量使用精确的 χ² 或正态枢轴量；其他矩使用理论 SE 并依据中心极限定理。每个断言的双侧名义水平为 $\alpha=5\times10^{-5}$，因此整个族的名义风险为 0.001（Bonferroni）。只有精确分支在所述模型下具有有限样本保证；CLT 分支只是名义上的，单独报告。
- **故障注入。** 人为注入的故障（量化计算两次、绕过截断）必须在相同且不变的统计阈值下失败；half-even 舍入（银行家舍入）由一个确定性向量检出（256.5 必须给出 257）。
- **失败时。** 报告统计量、期望值、SE、样本量和随机种子。不更换随机种子，不重复运行，也不重新调整任何阈值。直方图和下面的闭环只是诊断，不是通过/失败测试。

## 6. 训练数据的注意事项

1. 在**线性 RAW 域**、任何非线性 ISP 步骤之前加噪声。应在镜头阴影校正和白平衡等空间增益或通道增益之前加噪声，或者按 §1 变换参数。
2. 使用**每个传感器模式自己的** $(a,b)$；HCG 与 LCG，或不同的增益，不能共用参数。
3. 如果干净目标是平均图像，**它本身带有残余噪声**（§4）。
4. **弱光仿真。** 把明亮图像除以 $r$、合成噪声、再乘以 $r$，等同于 $a'=ra$、$b'=r^2b$。Wei 等人使用 100–300 的比值 [R5, arXiv v2 §3.2]。
5. **参数分布不能迁移。** Brooks 等人的抽样分布来自一个数据集 [R7, §3.1, Eq. (3)]；Wei 等人的联合分布来自他们的相机 [R5, arXiv v2 §3.2, Eq. (7)]。换用其他传感器时应重新校准。
6. **模型之外的分量。** Wei 等人还对 Tukey-lambda 读出噪声分布、行噪声和均匀量化噪声建模 [R5, arXiv v2 §3.1, Eq. (4)–(6)]。此版本只实现了高斯读出噪声和可选的行噪声。
7. **被截断的数据。** 0 和 $W$ 附近的统计量服从截断分布 [R4, §IV, Eq. (29)(30)]，而不是 S1 矩。

## 7. 完整的合成闭环

脚本 [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py) 在仿真数据上运行本章的整条链路。它用已知参数生成 RAW 帧，由暗场帧叠计算暗场统计量（04.9），由平场帧叠计算平场统计量（04.10），由规程 C 构造 `ptc-points/1.0` 文档并原样交给规程 F 进行 PTC 拟合（04.11），用拟合值组装噪声模型，用该模型合成新的 RAW 数据，最后把合成输出的统计量与模型的理论矩进行比较。它会打印每一步的报告。

该闭环表明，这些工具彼此一致，并能在所选尺寸的抽样噪声范围内还原给定的参数。它是一个**仿真诊断**：它不能说明真实传感器能被校准得多准确，因为真实数据会带来仿真中没有的非线性、相关噪声、漂移和缺陷。

## 8. 条件与局限

- 一次处理一个 Bayer 通道，线性 RAW，原生 ADC 步长为 1，除可选的行偏移外像素相互独立。
- 此版本的合成器中没有 Tukey-lambda 拖尾、RTS、列噪声、帧间相关或 PRNU。
- 所有输出都标记为仿真（Simulated）。本页没有任何内容是测量结果，也不是对某一特定传感器的陈述。

## 参考文献

- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Trans. Image Process.*, 17(10):1737–1754, Oct. 2008. DOI 10.1109/TIP.2008.2001399. 阅读的是作者最终版；只引用 §II 和 §IV 的公式编号。
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI 10.1109/CVPR42600.2020.00283; arXiv:2003.12751v2. 阅读了 arXiv v2 §1–3.2；未阅读会议版本。
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI 10.1109/CVPR.2019.01129; arXiv:1811.11127. 阅读了 arXiv 版 §3.1。

---

[← 上一节：04.12 信噪比与动态范围](12_SNR_and_Dynamic_Range.md) | [04 传感器噪声](README.md) | [下一节：04.14 工程指南 →](14_Engineering_Guide.md)
