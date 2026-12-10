[English](../../en/04_Sensor_Noise/03_Read_and_Quantization_Noise.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/03_Read_and_Quantization_Noise.md)

# 04.3 读出噪声与量化噪声

即使完全没有光，传感器输出的码值仍然带有噪声：读出链路会叠加噪声，ADC 会把连续值舍入为整数。本页说明读出噪声源折算到输入端后如何合成，推导量化方差 $\Delta^2/12$ 及其所需条件，给出 EMVA 1288 对时间暗噪声的定义及其低信号极限，并区分两个经常被混淆的量：固定曝光下的时间暗噪声，以及外推到零曝光的读出噪声。

> **学习目标**
>
> - 把读出噪声源折算到输入端，并解释为什么模拟增益或 HCG 会降低折算到输入端的噪声。
> - 说明 $\Delta^2/12$ 何时成立，并使用以数据自身单位表示的 ADC 原生步长 $\Delta$。
> - 由测得的暗方差计算 $\sigma_d$，并应用 EMVA 的低暗噪声上界。
> - 区分固定曝光下的时间暗噪声、读出噪声（$t\to0$）和 PTC 截距。

## 1. 读出噪声

“读出噪声”汇总了从浮动扩散上的电荷到数字码值之间叠加的时间噪声：相关双采样之后残留的复位噪声、源跟随器的热噪声和 1/f 噪声、列放大器和 ADC 的噪声，以及随机电报信号（RTS）噪声。相关电路见 [02 图像传感器](../02_Image_Sensor/README.md)。折算到输入端（电子）后，各独立噪声源按下式相加：

$$
\sigma_{d}^2=\sum_j\frac{\sigma_{v,j}^2}{A_j^2}
\tag{4.10}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $\sigma_{v,j}$ | 噪声源 $j$ 在其注入点处的标准差 | V 或 DN |
| $A_j$ | 从浮动扩散电荷到该点的总增益 | V/e⁻ 或 DN/e⁻ |
| $\sigma_d$ | 折算到输入端的时间暗噪声 | e⁻ |

越靠后进入的噪声源，被其前面的全部增益除得越多。这就是为什么更高的模拟增益或高转换增益模式会降低折算到输入端的噪声（见 [03.5](../03_Sensor_Timing/05_Gain_and_Control_Latency.md)），也是为什么以 DN 表示的暗方差 $b$ 不随模拟增益的平方增长（04.8）。

**示例（理论，使用示例参数的设计模型）。** 模拟增益之前的噪声为 1.5 e⁻，之后的噪声为 1.0 DN，模拟增益为 1 时 $K=0.5$ DN/e⁻。不考虑量化时，$\sigma_d^2=1.5^2+1.0^2/0.5^2=6.25$ e⁻²，因此 $\sigma_d=2.5$ e⁻。模拟增益为 4（$K=2$ DN/e⁻）时：$1.5^2+1.0^2/2^2=2.5$ e⁻²，$\sigma_d=1.58$ e⁻。以 DN 表示的暗方差 $K^2\sigma_\text{pre}^2+\sigma_\text{post}^2$ 从 1.5625 升到 10 DN²，增大 6.4 倍而不是 16 倍。这种两级划分是本项目的设计模型，不是 EMVA 的定义。

**模型假设。** EMVA 1288 把与读出相关的噪声视为与信号无关的正态分布（[R1] §2.4）。实际的读出噪声可能有长尾：[R5] 用 Tukey-lambda 分布对其拟合（arXiv v2 §3.1，Eq. (4)；只读了 arXiv 版本）。RTS、帧间的 1/f 相关以及非高斯长尾都不包含在 (4.10) 中。

## 2. 量化噪声及其成立条件

如果舍入误差在 $[-\Delta/2,\Delta/2)$ 上均匀分布：

$$
\sigma_q^2=\frac{1}{\Delta}\int_{-\Delta/2}^{\Delta/2}e^2\,de=\frac{\Delta^2}{12},\qquad
\Delta=1\text{ DN (native ADC codes)}\ \Rightarrow\ \sigma_q^2=\tfrac1{12}\ \text{DN}^2
\tag{4.11}
$$

该公式需要同时满足以下全部条件：

1. **平滑的输入。** 只有当连续输入分布在若干个码值上，即其噪声标准差与 $\Delta$ 同量级或更大时，误差才接近均匀分布且与信号不相关（第 3 节）。
2. **EMVA 界限。** 采用校正 $\sigma_y^2-1/12$ 时，当 $\sigma_y\ge0.4$ DN，标准差估计的误差小于 0.04 DN（蒙特卡罗，[R1] App. C.4）。由此要求 $\sigma^2_{y.\text{dark}}\ge0.24$ DN²；低于此值时只报告上界（第 4 节）。
3. **理想 ADC。** 各码宽相等。不对实际 ADC 的微分非线性建模。
4. **以数据单位表示的步长。**
   - 左移 $s$ 位：$\Delta=2^s$ 个存储 DN（04.1）。
   - 数字增益 $G_\text{d}$ 之后不再舍入：码值间隔为 $G_\text{d}$，量化方差为 $G_\text{d}^2/12$。
   - 数字增益之后再舍入：**只有**在已验证第二次舍入误差与第一次相互独立且均匀分布时，才再加上 $1/12$ 输出 DN²。反例：整数 $G_\text{d}$ 使输出保持在整数网格上，因此第二次误差恒为 0。$G_\text{d}=3/2$ 且输入为整数时，误差只取 0 和 1/2 两个值，均值 1/4、方差 1/16，而不是 0 和 1/12。再量化项的默认值是“未知，需由数据确定”，而不是 1/12。

## 3. 极低噪声下的量化

当连续噪声小于约一个码值时，舍入后数值的方差取决于信号中心相对于码值网格的位置（码值相位，例如黑电平为整数或半整数）。对于高斯分布的 $Z$，$\lfloor Z+\tfrac12\rfloor$ 的精确方差可由正态分布函数计算：

```python
from math import erf, sqrt, floor

def quantized_variance(sigma, phase):
    """Exact variance of floor(Z + 1/2) for Z ~ N(phase, sigma^2)."""
    cdf = lambda z: 0.5 * (1.0 + erf((z - phase) / (sigma * sqrt(2.0))))
    ks = range(floor(phase - 12 * sigma) - 1, floor(phase + 12 * sigma) + 2)
    p = {k: cdf(k + 0.5) - cdf(k - 0.5) for k in ks}
    m = sum(k * w for k, w in p.items())
    return sum((k - m) ** 2 * w for k, w in p.items())

for sigma in (0.3, 0.5, 0.7, 1.0):
    phases = [i / 20 for i in range(11)]                  # 0, 0.05, ..., 0.5 code
    errors = [quantized_variance(sigma, c) - sigma**2 - 1 / 12 for c in phases]
    worst = max(errors, key=abs)
    print(f"sigma {sigma:.1f}: phase 0 -> {quantized_variance(sigma, 0.0):.6f}, "
          f"phase 0.5 -> {quantized_variance(sigma, 0.5):.6f}, "
          f"sigma^2 + 1/12 = {sigma**2 + 1/12:.6f}, worst error {worst:+.1e}")
```

```text
sigma 0.3: phase 0 -> 0.095582, phase 0.5 -> 0.251716, sigma^2 + 1/12 = 0.173333, worst error +7.8e-02
sigma 0.5: phase 0 -> 0.325413, phase 0.5 -> 0.341254, sigma^2 + 1/12 = 0.333333, worst error +7.9e-03
sigma 0.7: phase 0 -> 0.573203, phase 0.5 -> 0.573463, sigma^2 + 1/12 = 0.573333, worst error +1.3e-04
sigma 1.0: phase 0 -> 1.083333, phase 0.5 -> 1.083333, sigma^2 + 1/12 = 1.083333, worst error +1.1e-08
```

（理论，精确计算。）当 $\sigma=0.3$ 个码值时，舍入后的方差随相位不同为 0.096 或 0.252，而 $\sigma^2+1/12=0.173$。从 $\sigma\approx1$ 个码值起，“加上 1/12”这条规则的精度约为 $10^{-8}$ DN²。若连续方差更小，为 1/60 DN²，则输出方差在整数相位时为 0.000108 DN²，在半整数相位时为 0.25 DN²；因此一个合法的数字方差可以远小于 1/12。

![图 4-11. 量化与截断](../../../assets/04_Sensor_Noise/fig4-11_quantization_clipping.svg)

*图 4-11. 理论。(a) 对于 $\sigma$ = 0.1、0.3、0.5 和 1 DN 的高斯噪声，舍入码值的精确方差随均值码值相位的变化（虚线：$\sigma^2+\Delta^2/12$）。(b) $\sigma$ = 2 DN、均值为 0 时，减去黑电平后在 0 处截断：一半的概率质量堆积在 0 处，均值变为 0.80 DN，方差变为 1.36 DN² 而不是 4 DN² (4.31)。由 `examples/python/sensor_noise_figures.py` 生成。*

**对合成的影响。** 在数字码值上测得的暗方差 $b$ 已经包含了量化（以及行噪声）。舍入到码值的 RAW 合成需要的是**量化前**的连续方差（`b_pre_quantization_dn2`）。它不能通过默认的减法 $b-1/12$ 得到：在低噪声下，结果是错的，甚至为负。因此合成工具要求显式给出它（04.13）。行噪声是 $b$ 的一部分，而不是额外叠加在其上。

## 4. EMVA 时间暗噪声及其下限

无光时，EMVA 1288 把码值的时间方差和折算到输入端的暗噪声写为

$$
\sigma^2_{y.\text{dark}}=K^2\sigma_d^2+\sigma_q^2,\qquad
\sigma_d=\frac{\sqrt{\sigma^2_{y.\text{dark}}-\sigma_q^2}}{K}
\tag{4.12, 4.13}
$$

$$
\sigma^2_{y.\text{dark}}<0.24\ \text{DN}^2\ \Rightarrow\ \sigma_d<\frac{0.40}{K}
\tag{4.14}
$$

(4.12) 是无光时的 [R1] Eq. (14)，(4.13) 是 [R1] Eq. (53)，(4.14) 是 [R1] Eq. (54)（§6.6）。在低噪声情形下，EMVA 1288 在后续 SNR 计算中把 $\sigma_{y.\text{dark}}$ 设为 0.49 DN（04.12）。它还要求使用尽可能小的增益，并指出如果在该增益下 $\sigma_{y.\text{dark}}<0.5$ DN，则暗噪声无法可靠测量（[R1] §6.5）。

- **单位。** 0.24 DN²、0.49 DN 和 $0.40/K$ 都以 **ADC 原生码值**表示。对于由原生码值纯缩放得到的数据 $y_s=\Delta y$（例如左移），判据为 $\sigma^2_{y.\text{dark}}<0.24\Delta^2$，上界为 $0.40\Delta/K_s$，其中 $K_s=\Delta K$。以电子表示则没有任何变化。对于有偏移或非整数再量化的情况，应回到原生码值。
- **$\sigma^2_{y.\text{dark}}$ 的来源。** 它必须是在相同设置和曝光下**实测暗帧对**的时间方差（04.7、04.9）。
- **输出类别。** `measured`（$\sigma^2_{y.\text{dark}}\ge0.24\Delta^2$；恰好等于阈值也算作 measured）、`upper_bound`（低于阈值，(4.14)），以及当方差低于实际采用的量化方差时的 N/A（`not_available`）。

```python
from sensor_noise.temporal_statistics import dark_from_variance, stack_correct

cases = [(4.0, 0.5, 1, None),          # measured dark variance, native codes
         (4.0 * 256, 8.0, 16, None),   # the same data shifted left by 4 bits
         (0.2, 0.5, 1, None),          # below 0.24 LSB^2: upper bound only
         (0.2 * 256, 8.0, 16, None),   # the same, shifted
         (0.05, 0.5, 1, 0.1)]          # explicit quantization variance larger than the dark variance
for v, K, step, q in cases:
    r = dark_from_variance(v, K, adc_lsb_dn=step, quant_var_dn2=q)["v"]
    sd = "null" if r["sigma_d_e"] is None else f"{r['sigma_d_e']:.4f}"
    print(f"var {v:7.2f} DN^2  K {K:4.1f}  step {step:2d}  ->  sigma_d {sd:>7s} e-  {r['status']}")
print("stack correction:", stack_correct(109.04, 504.0, 100)["v"]["corrected"], "DN^2")
```

```text
var    4.00 DN^2  K  0.5  step  1  ->  sigma_d  3.9581 e-  measured
var 1024.00 DN^2  K  8.0  step 16  ->  sigma_d  3.9581 e-  measured
var    0.20 DN^2  K  0.5  step  1  ->  sigma_d  0.8000 e-  upper_bound
var   51.20 DN^2  K  8.0  step 16  ->  sigma_d  0.8000 e-  upper_bound
var    0.05 DN^2  K  0.5  step  1  ->  sigma_d    null e-  not_available
stack correction: 104.0 DN^2
```

（理论。）在原生码值下和左移 4 位后都得到 $\sqrt{4-1/12}/0.5=3.9581$ e⁻；低噪声情形在两种表示下都给出上界 $0.40/0.5=0.8$ e⁻。最后一行是第 6 节的图像栈校正。

## 5. 固定曝光下的时间暗噪声与读出噪声

以曝光时间 $t$ 拍摄的暗帧包含暗电流散粒噪声 $K^2\mu_It$（04.4）。因此用 (4.13) 由其算出的噪声是**该曝光下的时间暗噪声**，而不是读出噪声。读出噪声是 $t\to0$ 时的量：

| 量 | 获取方式 | 是否包含暗电流散粒噪声 | 工具字段 |
|---|---|---|---|
| $t$ 时的时间暗噪声 | 对曝光 $t$ 下匹配暗帧对的暗方差应用 (4.13)（PTC 流程 A，固定曝光） | 是 | `temporal_dark_noise_e_at_t` |
| 读出噪声（$t\to0$） | 多个曝光下的暗方差外推到 $t=0$，再应用 (4.13)（流程 B，变化曝光） | 否 | `read_noise_e`, `read_noise_e_t0` |
| 折算到输入端的总噪声底 | $\sqrt{\sigma^2_{y.\text{dark}}}/K$，包含量化 | 是 | `input_referred_total_floor_e` |
| 减去暗信号后的 PTC 截距 | $v_L-v_D$ 对 $x$ 的回归 | – | `resid_intercept_dn2`（仅用于诊断） |

在固定曝光（流程 A）拟合中，`read_noise_e` 为 null：单一曝光时间无法把读出噪声与暗电流分开。**示例（理论）：** $K=0.5$ DN/e⁻，暗方差为 $4+15t$ DN²。在 $t=0.1$ s 时，时间暗噪声为 $\sqrt{5.5-1/12}/0.5=4.6547$ e⁻，总噪声底为 $\sqrt{5.5}/0.5=4.6904$ e⁻；外推到 $t=0$ 的读出噪声为 3.9581 e⁻（用 04.4 中的工具计算）。

**PTC 截距不是读出噪声。** 减去匹配的暗方差后，PTC 回归截距的期望为 0（04.7）。把该截距代入 (4.13) 会得到 $-1/12$ 的平方根。截距是黑电平或暗帧不匹配以及非线性的诊断量；暗噪声始终来自实测暗方差减去量化方差。

## 6. 计算器

下面的计算器针对测得的暗时间方差 $\sigma^2_{y.\text{dark}}$ [DN²]、系统增益 $K$ [DN/e⁻]、ADC 原生步长和可选的量化方差，实现 (4.13) 和 (4.14)。它报告 `measured`、`upper_bound`（附上界 $0.40\Delta/K$），或在方差低于量化方差时报告 N/A。对于在 $L$ 帧平均图像上测得的空间方差，它还使用滤波域的白噪声系数 $h$（04.5）进行图像栈校正 $s^2-h\,\sigma^2/L$。两者都是理论计算：计算器不检查输入是否来自匹配的暗帧对、噪声是否为白噪声、各帧是否相互独立；这些条件未经确认时，校正值必须视为 N/A。负的校正值会被标记，而不会被截断。

<div class="timing-calc noise-calc" data-noise-calculator="dark_noise" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 7. 常见错误

| 错误 | 正确做法 |
|---|---|
| 把 30 ms 曝光下的暗噪声报告为“读出噪声” | 称之为 $t$ 时的时间暗噪声；读出噪声需外推到 $t\to0$（04.4） |
| 把 PTC 截距当作暗方差 | 使用实测暗帧对；截距只是诊断量 |
| 从移位后的 16 位数据中减去 $1/12$ DN² | 用原生步长减去 $\Delta^2/12$，或在原生码值下计算 |
| 每次数字增益之后都加上 $1/12$ | 只有在已验证第二次舍入误差均匀且独立时才加 |
| 由 $\sigma^2_{y.\text{dark}}<0.24$ DN² 报告 $\sigma_d$ | 只报告上界 $0.40/K$ |
| 把 RAW 合成的噪声预算取为 $b-1/12$ | 显式给出量化前方差（04.13） |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 引用：§2.4 Eq. (14)；§6.5；§6.6 Eq. (53)、(54)；App. C.4。
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. 只读了 arXiv v2 的 §1–§3.2；引用：§3.1，Eq. (4)。

---

[← 上一节：04.2 光子散粒噪声](02_Photon_Shot_Noise.md) | [04 传感器噪声](README.md) | [下一节：04.4 暗信号与暗电流 →](04_Dark_Signal_and_Dark_Current.md)
