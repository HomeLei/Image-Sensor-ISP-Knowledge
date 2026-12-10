[English](../../en/04_Sensor_Noise/08_System_Gain_and_Conversion_Gain.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/08_System_Gain_and_Conversion_Gain.md)

# 04.8 系统增益与转换增益

在传感器工作中，“增益”一词至少指四种不同的东西：浮动扩散节点的转换增益（单位 µV/e⁻），PTC 测得的系统增益（总增益）$K$（单位 DN/e⁻），很多工具称为“增益”的其倒数 $1/K$（单位 e⁻/DN），以及模拟增益和数字增益设置。ISO 感光度又是另一回事。本节把它们区分开，说明增益链中哪些环节会改变 $K$、模拟增益和数字增益如何以不同方式作用于噪声参数，并说明如何比较高转换增益模式和低转换增益模式（HCG/LCG），而不做出超出 RAW 数据所能证明的结论。

> **学习目标**
>
> - 区分 CG [µV/e⁻]、$K$ [DN/e⁻] 和 $1/K$ [e⁻/DN]，并在每个增益值后写明单位。
> - 知道 RAW 数据只能给出 $K$，永远不能单独给出浮动扩散节点的转换增益。
> - 预测模拟增益、数字增益和转换增益切换如何改变 $a$ 和 $b$。
> - 用两个相互独立的比值估计来比较 HCG 和 LCG，并把组合动态范围理解为一个带门控条件的理论上界。

## 1. 三个量，三种单位

$$
K\ [\text{DN/e}^-],\qquad \frac1K\ [\text{e}^-/\text{DN}],\qquad
\sigma_{e}=\frac{\sigma_{\text{DN}}}{K},\ \ \sigma^2_e=\frac{\sigma^2_\text{DN}}{K^2}
\tag{4.39}
$$

| 量 | 符号 | 单位 | 定义出处 | 能否仅由 RAW 测得 |
|---|---|---|---|---|
| 浮动扩散节点的转换增益 | $\mathrm{CG}_\text{FD}=q/C_\text{FD}$ | V/e⁻（通常用 µV/e⁻） | 像素电路（第 02 章） | 否 |
| 系统增益（总增益） | $K$ | DN/e⁻ | EMVA §2.1，Eq. (5) [R1]；PTC 斜率（04.7） | **能** |
| 系统增益的倒数 | $1/K$ | e⁻/DN | 把 DN 换算为电子数 | 能，以 $1/K$ 的形式 |
| 模拟增益 / 数字增益设置 | $G_\text{a}$、$G_\text{d}$ | × | 传感器寄存器（第 03 章，(3.15)） | 只能得到相对值 |
| ISO 设置 | – | – | 相机输出的曝光指数（ISO 12232，本章未阅读 [R12]） | 否；它是厂商定义的到 $G_\text{a}$、$G_\text{d}$ 和 CG 模式的映射 |

本章始终使用 EMVA 的 $K$。部分文献和工具把 $1/K$ 称为“增益”或“转换增益”，因此不带单位的数值是有歧义的。在 $K=0.5$ DN/e⁻ 时，4 DN rms 的噪声相当于 8 e⁻ rms；$1/K=2$ e⁻/DN。

## 2. 增益链

![图 4-1. 信号链](../../../assets/04_Sensor_Noise/fig4-1_signal_chain.svg)

*图 4-1. 概念：光子 → e⁻（η，散粒噪声）→ 浮动扩散节点电压（CG，读出噪声）→ 模拟增益 → ADC（量化，饱和截断）→ 数字增益 → 黑电平 → RAW，并标出光子、e⁻、V 和 DN 各域中的噪声注入点。由 `examples/python/sensor_noise_figures.py` 生成。*

对于理想的线性链：

$$
K=\underbrace{\frac{q}{C_\text{FD}}}_{\mathrm{CG}_\text{FD}}\cdot A_\text{SF}\cdot G_\text{a}\cdot G_\text{ADC}\cdot G_\text{d}
\tag{4.38}
$$

| 因子 | 含义 | 单位 |
|---|---|---|
| $q/C_\text{FD}$ | 浮动扩散节点上每个电子产生的电压步长（理想电容） | V/e⁻ |
| $A_\text{SF}$ | 源跟随器电压增益（< 1） | V/V |
| $G_\text{a}$ | 模拟增益（列放大器或 ADC 斜坡斜率） | V/V |
| $G_\text{ADC}$ | ADC 转换系数 | DN/V |
| $G_\text{d}$ | 数字增益 | DN/DN |

采用元电荷的 SI 值 [R13]，$C_\text{FD}=1$ fF 给出 $q/C_\text{FD}=160.2$ µV/e⁻（理论，算术示例，不对应任何器件）。(4.38) 只说明**哪些**因子会改变 $K$。在某些架构中，模拟增益由 ADC 斜坡实现，因此 $G_\text{a}$ 和 $G_\text{ADC}$ 无法分开。要说“转换增益测得为 xx µV/e⁻”，除 RAW 数据外还需要 ADC 和模拟链的电压传递关系；否则测到的只是 $K$。

## 3. 模拟增益与数字增益对噪声的作用不同

设 $\sigma_\text{pre}$（e⁻）为模拟增益之前加入的噪声，$\sigma_\text{post}$（ADC DN）为模拟增益之后、数字增益之前加入的噪声，且 $K=K_0G_\text{a}G_\text{d}$。这个两级模型是本章的设计模型，不是 EMVA 的规定：

$$
a=K_0G_\text{a}G_\text{d},\qquad
b=(K_0G_\text{a}G_\text{d})^2\sigma_\text{pre}^2+G_\text{d}^2\big(\sigma_\text{post}^2+\tfrac1{12}\big)
$$

- **数字增益**把 $a$ 放大 $G_\text{d}$ 倍、把 $b$ 放大 $G_\text{d}^2$ 倍，即 04.6 的缩放规律 (4.29)。折算到输入端的噪声不变，因此数字增益不能提升 SNR。
- **模拟增益**把 $a$ 放大 $G_\text{a}$ 倍，但 $b$ 的增长慢于 $G_\text{a}^2$：增益之后的噪声在折算到输入端时要除以更大的增益：

    $$
    \begin{aligned}\sigma_d^2&=\sigma_\text{pre}^2\\&\quad+(\sigma_\text{post}^2+1/12)/(K_0G_\text{a})^2\end{aligned}
    $$

    这就是更高的模拟增益或 HCG 能降低输入端等效噪声的原因（03.5）。
- **转换增益切换**会改变 $C_\text{FD}$，从而改变 $K$；它对 $b$ 的改变必须按每个模式分别校准（§4）。

Brooks 等人使用同样的结构，$\lambda_\text{shot}=g_dg_a$ 和 $\lambda_\text{read}=g_d^2\sigma_r^2$（arXiv 版本，§3.1，Eq. (2)）[R7]。Wei 等人不作此假设，而是对 $\log\sigma$ 与 $\log K$ 做经验回归（arXiv v2，§3.2，Eq. (7)）[R5]。

```python
from math import sqrt
from sensor_noise.exposure_normalization import normalize_exposure

q = 1.602176634e-19                          # elementary charge [C], SI defined value
print("q / 1 fF =", round(q / 1e-15 * 1e6, 7), "uV/e-")

K = 0.5                                      # DN/e-, from a PTC slope
print("1/K =", 1 / K, "e-/DN;  4 DN rms =", 4 / K, "e- rms")

K0, s_pre, s_post = 0.5, 1.5, 2.0            # two-stage model parameters (Theory)
def two_stage(Ga, Gd):
    a = K0 * Ga * Gd
    return a, a**2 * s_pre**2 + Gd**2 * (s_post**2 + 1 / 12)
for Ga, Gd in [(1, 1), (2, 1), (4, 1), (1, 2)]:
    a, b = two_stage(Ga, Gd)
    print(f"Ga={Ga} Gd={Gd}: a={a:.2f} DN, b={b:.4f} DN^2, input-referred {sqrt(b) / a:.4f} e-")

a1, b1 = two_stage(1, 1)
v = normalize_exposure(a1, b1, operation="digital_scale", k=2)["v"]
print("digital gain 2 via (4.29): a' =", v["a_prime_dn"], " b' =", round(v["b_prime_dn2"], 4))
```

```text
q / 1 fF = 160.2176634 uV/e-
1/K = 2.0 e-/DN;  4 DN rms = 8.0 e- rms
Ga=1 Gd=1: a=0.50 DN, b=4.6458 DN^2, input-referred 4.3108 e-
Ga=2 Gd=1: a=1.00 DN, b=6.3333 DN^2, input-referred 2.5166 e-
Ga=4 Gd=1: a=2.00 DN, b=13.0833 DN^2, input-referred 1.8085 e-
Ga=1 Gd=2: a=1.00 DN, b=18.5833 DN^2, input-referred 4.3108 e-
digital gain 2 via (4.29): a' = 1.0  b' = 18.5833
```

模拟增益 2 和数字增益 2 给出相同的 $K=1$ DN/e⁻，但 $b$ 分别为 6.33 DN² 和 18.58 DN²，输入端等效噪声分别为 2.52 e⁻ 和保持不变的 4.31 e⁻（理论，示意参数）。因此，$K$ 相同的两种设置需要分别做噪声校准。

## 4. HCG 与 LCG

双转换增益像素用小电容（HCG：$K$ 大，输入端等效噪声低，以电子计的饱和容量小）或大电容（LCG：$K$ 小，饱和容量更大）读出浮动扩散节点。至少有一个公开的厂商网页介绍了一种产品方案：对一次长曝光分别以 HCG 和 LCG 读出，再把两者合成 [R14]；该网页没有给出器件参数，也没有说明两次读出使用的是同一电荷包。融合策略属于第 09 章；本页讨论每个模式的**噪声校准**。

### 4.1 两个相互独立的比值估计

$$
r_K=\frac{K_H}{K_L}\ \ (\text{ratio of the two PTC slopes}),\qquad
r_R=\frac{\mu_{y,H}-\mu_{y.\text{dark},H}}{\mu_{y,L}-\mu_{y.\text{dark},L}}\ \ (\text{response ratio at one exposure})
\tag{4.40}
$$

一般有 $r_R=r_K\,\mu_{e,H}/\mu_{e,L}$。因此 $r_R=r_K$ 成立只说明两次读出的**期望**光电子数相等；两次独立曝光只要期望电子数相等，也会给出相同的比值。“同一电荷包”需要另外的证据（公开的时序，或同帧相关性测量）。$r_K$ 是系统增益之比，其中包含模拟增益和数字增益；仅凭 RAW 数据无法把它换算为浮动扩散节点转换增益之比。应记录每个模式的全部增益设置和有效曝光时间（规程 D）。

$r_R$ 的标准误差必须计入成对信号的协方差：

$$
\begin{aligned}\operatorname{Var}(\hat r)&\approx r^2\,[v_X/X^2+v_Y/Y^2\\&\qquad-2c_{XY}/(XY)]\end{aligned}
$$

比值检验 $|r_K-r_R|\le3\sqrt{u_{rK}^2+u_{rR}^2-2\,\mathrm{cov}}$（系数 3 是项目规则）只能给出“与比值相等相容”或“不相容”；它永远不能证明两者相等。如果没有给出协方差，工具会说明它假设两个估计相互独立。

```python
from sensor_noise.conversion_gain import compare_conversion_gain

common = dict(bl_dn=256, white_level=4095, analog_gain=1.0, digital_gain=1.0, exposure_s_effective=0.01)
H, L = dict(K=2.0, sigma_d_e=1.5, **common), dict(K=0.5, sigma_d_e=4.0, **common)
for r_R in (4.0, 5.0, 2000 / 520):
    v = compare_conversion_gain(H, L, r_R=r_R, u_rK=0.02, u_rR=0.03)["v"]
    print(f"r_R={r_R:.6f}: {v['ratio_status']}, mu_e_H/mu_e_L={v['mu_e_ratio_H_over_L']:.4f},",
          "assumed independent:", v["ratio_estimates_assumed_independent"])
for cov in (0.8, 0.0):
    v = compare_conversion_gain(H, L, signal_H=2000, signal_L=500, var_H=4, var_L=0.25, cov_HL=cov)["v"]
    print(f"cov_HL={cov}: r_R={v['r_R']}, SE={v['r_R_se']:.10f}")
```

```text
r_R=4.000000: compatible_with_equal_ratio, mu_e_H/mu_e_L=1.0000, assumed independent: True
r_R=5.000000: not_compatible, mu_e_H/mu_e_L=1.2500, assumed independent: True
r_R=3.846154: not_compatible, mu_e_H/mu_e_L=0.9615, assumed independent: True
cov_HL=0.8: r_R=4.0, SE=0.0025298221
cov_HL=0.0: r_R=4.0, SE=0.0056568542
```

在这个例子中，如果忽略同一帧读出的信号之间的正协方差，SE 会增大到两倍以上。

### 4.2 把 LCG 换算到 HCG 的尺度

把 LCG 数据乘以 $r_K$ 是一次确定性缩放 (4.29)：

$$
a'=r_K\,K_L=K_H,\qquad b'=r_K^2\,b_L
\tag{4.41}
$$

缩放之后，两个模式的散粒噪声项相同（电子数相同），但 LCG 的噪声底 $b'$ 更大。共享光电子的两个支路中的噪声是正相关的，因此融合时不能把它们当作相互独立来加权（第 09 章）。

### 4.3 示例与组合动态范围

模型参数，不是真实传感器：12 位，$\mathrm{BL}=256$，$W=4095$；HCG $K_H=2$ DN/e⁻，$\sigma_{d,H}=1.5$ e⁻；LCG $K_L=0.5$ DN/e⁻，$\sigma_{d,L}=4$ e⁻；假设两个模式的饱和都由 ADC 决定，即 $(W-\mathrm{BL})/K$。

![图 4-10. HCG 与 LCG](../../../assets/04_Sensor_Noise/fig4-10_hcg_lcg.svg)

*图 4-10. 理论：HCG（K = 2，σ_d = 1.5 e⁻，饱和 1919.5 e⁻）和 LCG（K = 0.5，σ_d = 4 e⁻，饱和 7678 e⁻）的 SNR 随电子数的变化，线性范围，切换点 1800 e⁻，SNR 目标 40。模型参数，不是真实传感器。由 `examples/python/sensor_noise_figures.py` 生成。*

理想的组合 DR 使用 HCG 的噪声底和 LCG 的饱和，即 $20\log_{10}(\mu_{e.\text{sat},L}/\mu_{e.\min,H})$（DR 的定义见 04.12）。它是一个**理论上界**。只有下列条件全部满足时，工具才报告该值；否则返回 N/A，并按以下顺序给出**第一个**未通过的状态：

| 顺序 | 状态 | 未满足的条件 |
|---|---|---|
| 1 | `missing_inputs` | 缺少线性范围、带来源说明的饱和端点、切换点、SNR 目标或光照域声明 |
| 2 | `light_domain_unconfirmed` | 未确认两个模式接收的是同一输入光 |
| 3 | `invalid_endpoints_or_ranges` | 某个范围为负、非有限值、顺序颠倒，或超过所在支路的饱和 |
| 4 | `no_overlap` | 两个线性范围没有重叠 |
| 5 | `switch_at_or_above_saturation` | 切换点并非严格低于两个饱和端点 |
| 6 | `switch_outside_overlap` | 切换点位于两个线性范围的重叠区之外 |
| 7 | `lcg_snr_below_target` | LCG 在切换点达不到 SNR 目标 |
| – | `ideal_upper_bound` | 所有条件均满足；报告该值及其端点来源 |

无论组合状态如何，各模式独立的结果总会报告。

```python
from sensor_noise.conversion_gain import compare_conversion_gain

common = dict(bl_dn=256, white_level=4095, analog_gain=1.0, digital_gain=1.0, exposure_s_effective=0.01)
H = dict(K=2.0, sigma_d_e=1.5, **common)     # model parameters, not a real sensor
L = dict(K=0.5, sigma_d_e=4.0, **common)
r = compare_conversion_gain(H, L, switch_e=1919.5)
v = r["v"]
for m in ("H", "L"):
    x = v[m]
    print(m, "b", round(x["b_dn2"], 6), "floor", round(x["floor_e"], 6), "sat", x["mu_e_sat"],
          "mu_e_min", round(x["mu_e_min"], 6), "DR", round(x["dr_db"], 4), x["capacity_source"])
print("r_K", v["r_K"], " LCG on HCG scale: a'", v["lcg_norm_a_dn"], " b'", round(v["lcg_norm_b_dn2"], 6))
print("SNR at 1919.5 e-:", round(v["snr_switch_hcg"], 4), round(v["snr_switch_lcg"], 4), "step", round(v["snr_step_db"], 4), "dB")
print(v["combined_status"], v["dr_combined_ideal_db"], r["notes"])

Ht = dict(H, mu_e_sat=1919.5, capacity_source="adc_top_theory")   # declared theoretical end points
Lt = dict(L, mu_e_sat=7678.0, capacity_source="adc_top_theory")
gate = dict(linear_range_e_H=[3, 1900], linear_range_e_L=[20, 7600], same_light_domain=True)
cases = [("switch 1800, target 40", dict(switch_e=1800, snr_target=40)),
         ("switch 1800, target 50", dict(switch_e=1800, snr_target=50)),
         ("switch 1910 (above HCG linear end)", dict(switch_e=1910, snr_target=40)),
         ("light domain not confirmed", dict(switch_e=1800, snr_target=40, same_light_domain=False)),
         ("LCG range [2000, 7600]", dict(switch_e=1800, snr_target=40, linear_range_e_L=[2000, 7600]))]
for name, extra in cases:
    v = compare_conversion_gain(Ht, Lt, **{**gate, **extra})["v"]
    db = v["dr_combined_ideal_db"]
    print(f"{name}: {v['combined_status']}, {None if db is None else round(db, 4)}")
```

```text
H b 9.083333 floor 1.506928 sat 1919.5 mu_e_min 2.087713 DR 59.2703 assumed_adc_limited
L b 4.083333 floor 4.041452 sat 7678.0 mu_e_min 4.572264 DR 64.5023 assumed_adc_limited
r_K 4.0  LCG on HCG scale: a' 2.0  b' 65.333333
SNR at 1919.5 e-: 43.7862 43.6269 step 0.0317 dB
missing_inputs None [['info', 'I_ASSUMED_ADC_LIMITED']]
switch 1800, target 40: ideal_upper_bound, 71.3115
switch 1800, target 50: lcg_snr_below_target, None
switch 1910 (above HCG linear end): switch_outside_overlap, None
light domain not confirmed: light_domain_unconfirmed, None
LCG range [2000, 7600]: no_overlap, None
```

所有数值均为理论值。两个模式单独的 DR 分别为 59.3 dB 和 64.5 dB；经过门控的组合 DR 至多为 71.3 dB。在 1800 e⁻ 的切换点，LCG 的 SNR 为 42.24，因此目标 40 通过，目标 50 不通过。在 HCG 饱和点，两个模式之间的 SNR 跳变只有 0.03 dB，因为那里散粒噪声占主导；换用其他参数时跳变可能很大。该上界假设同一电荷包、相同的 QE、由 ADC 限制的饱和（如果浮动扩散节点先饱和，$\mu_{e.\text{sat}}$ 会更小）且没有 PRNU，并且不适用于经验证的线性范围以外的信号。

## 5. 交互式计算器

下面的计算器根据两个分别校准的模式的 $K$、$\sigma_d$、黑电平、白电平和可选的饱和值进行比较：给出每个模式的 $b$、输入端等效噪声底、$\mu_{e.\min}$ 和 DR，比值 $r_K$，换算到 HCG 尺度的 LCG 参数，以及切换点处的 SNR。它只是理论计算。饱和默认取 ADC 上限（标记为假设）。只有在所有门控输入都已给出且有效时，组合 DR 才以理论上界的形式显示；否则显示 N/A 以及 §4.3 表中第一个未通过的状态。比值检验只报告是否相容，从不报告相等或共享电荷包。

<div class="timing-calc noise-calc" data-noise-calculator="compare_conversion_gain" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 6. 常见错误

| 错误 | 正确理解 |
|---|---|
| 把 PTC 斜率报告为“以 µV/e⁻ 计的转换增益” | 该斜率是以 DN/e⁻ 计的 $K$；要得到 µV/e⁻ 需要 ADC 的电压传递关系 |
| 只说“增益 = 2”而不带单位 | 可能是 $K$、$1/K$ 或某个设置；务必注明 DN/e⁻、e⁻/DN 或 × |
| 由 ISO 数值计算 $K$ | ISO 映射到厂商选定的设置；应对每种设置分别校准 |
| 期望数字增益降低输入端等效噪声 | 它把 $a$ 和 $b$ 分别放大 $k$ 和 $k^2$ 倍；同一光照下的 SNR 不变 |
| 对 $K$ 相同的两种设置沿用同一份噪声校准 | 模拟增益和数字增益给出的 $b$ 不同 |
| 把 $r_R=r_K$ 当作共享电荷包的证明 | 它只说明期望电子数相等 |
| 不带门控条件地引用 HCG/LCG 组合 DR | 它是一个上界，只在重叠区内、低于两个饱和端点且 LCG 达到 SNR 目标时才有效 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 使用：§2.1，Eq. (5)。
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI 10.1109/CVPR42600.2020.00283; arXiv:2003.12751v2. 只阅读了 arXiv v2 的正文（§3）。
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI 10.1109/CVPR.2019.01129; arXiv:1811.11127. 只阅读了 arXiv 版 §3.1 的正文。
- [R12] ISO 15739 and ISO 12232. 未获取；不引用任何条款 **[待核实：ISO 12232]**。
- [R13] BIPM, 26th CGPM (2018), Resolution 1, "On the revision of the International System of Units (SI)". <https://www.bipm.org/en/-/resolution-cgpm-26-1>. 元电荷 $e=1.602\,176\,634\times10^{-19}$ C（定义值）。
- [R14] Sony Semiconductor Solutions, "Hybrid Frame-HDR (HF-HDR)". <https://www.sony-semicon.com/en/technology/mobile/hf-hdr.html>. 仅能支持“存在这样的产品方案”；它没有给出器件参数，也没有说明共享电荷包。

增益链 (4.38)、两级模型、比值关系和组合 DR 的门控条件均由本章推导。未测量任何硬件。

---

[← 上一节：04.7 光子转移曲线](07_Photon_Transfer_Curve.md) | [04 传感器噪声](README.md) | [下一节：04.9 暗场校准 →](09_Dark_Frame_Calibration.md)
