[English](../../en/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md)

# 04.12 信噪比与动态范围

信噪比和动态范围用两个数字概括噪声模型，人们常用它们来比较不同的传感器。只有大家使用相同的定义时，这些数字才具有可比性。本节给出 EMVA 1288 对 SNR、绝对灵敏度阈值 $\mu_{p.\min}$ 和 DR 的定义，含固定模式噪声的总 SNR，SNR/DR 工具的输出类别及其边界情况，以及与其他章节所用简化 DR 公式之间差异的大小。

> **学习目标**
>
> - 由 EMVA 参数计算以电子和以光子表示的时间 SNR 和总 SNR。
> - 用 EMVA 的精确解由 SNR = 1 推导 $\mu_{e.\min}$，包括量化项和 $+1/2$。
> - 由饱和容量计算 DR，并区分饱和容量、满阱容量和 ADC 码值上限。
> - 解释为什么简化比值“满阱 / 读出噪声”给出的 DR 更高，以及在示例中高出多少。
> - 识别输出类别 `measured`、`dr_lower_bound`，以及返回 `null` 或警告的边界情况。

## 1. 时间 SNR

EMVA 把 SNR 定义为净均值除以时间标准差，并把它写成每像素光子数的函数 [R1, §2.6, Eq. (20)(21), p.11]：

$$
\mathrm{SNR}=\frac{\mu_y-\mu_{y.\text{dark}}}{\sigma_y},\qquad
\mathrm{SNR}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\sigma_q^2/K^2+\eta\mu_p}}
\tag{4.49}
$$

| 符号 | 单位 | 含义 |
|---|---|---|
| $\mu_p$ | photons（光子） | 曝光期间每个像素面积上的平均光子数 |
| $\eta$ | 1 | 总量子效率；$\mu_e=\eta\mu_p$ |
| $\sigma_d$ | e⁻ | 时间暗噪声（04.3） |
| $\sigma_q^2/K^2$ | e⁻² | 折算到输入端的量化方差（在原生 ADC 步长下 $\sigma_q^2=1/12$ DN²） |
| $K$ | DN/e⁻ | 系统增益（总增益）（04.8） |

在低信号时，噪声底 $\sigma_d^2+\sigma_q^2/K^2$ 占主导，SNR 随 $\mu_e$ 线性增长；在高信号时，散粒噪声占主导，SNR 趋近于 $\sqrt{\mu_e}$。当 $\eta=1$ 且没有暗噪声时，理想传感器的 $\mathrm{SNR}=\sqrt{\mu_p}$ [R1, Eq. (23), p.11]。

## 2. 绝对灵敏度阈值

阈值是 SNR = 1 时的信号。令 (4.49) 等于 1，得到二次方程 $\mu_e^2=\sigma_d^2+\sigma_q^2/K^2+\mu_e$ 及其正根 [R1, Eq. (26)(27), p.11–12]：

$$
\mu_{e.\min}=\sqrt{\sigma_d^2+\sigma_q^2/K^2+\tfrac14}+\tfrac12,\qquad
\mu_{p.\min}=\mu_{e.\min}/\eta
\tag{4.50}
$$

Release 4.0 使用这一精确解，取代了 Release 3.1 中较早的近似 $\sigma_{y.\text{dark}}/K+1/2$ [R1, App. E.1 item 6, p.48]。以电子计时，阈值总是高于噪声底：即使是 $\sigma_d=\sigma_q=0$ 的理想传感器，也有 $\mu_{e.\min}=1$ e⁻，因为在一个电子时其自身的散粒噪声就是一个电子。

## 3. 动态范围

$$
\mathrm{DR}=\frac{\mu_{p.\text{sat}}}{\mu_{p.\min}}=\frac{\mu_{e.\text{sat}}}{\mu_{e.\min}},\qquad
\mathrm{DR}_\text{dB}=20\log_{10}\mathrm{DR}
\tag{4.51}
$$

DR 即 EMVA Eq. (28) [R1, p.12]，dB 约定见 §6.6 [R1, p.24]；工具还以档（stop）为单位给出 $\log_2\mathrm{DR}$。$\mu_{e.\text{sat}}$ 是**饱和容量**：0.1–0.2 % 的像素达到最大值时的平均信号 [R1, §6.6, p.23]。它通常小于满阱容量 [R1, §2.7, p.11]。三种容量不得混用：

| 容量 | 含义 | 工具标签 `mu_e_sat_kind` |
|---|---|---|
| EMVA 饱和容量 | 按 0.1–0.2 % 规则测得 | `measured_saturation_capacity` |
| ADC 码值上限 $(W-\mathrm{BL})/K$ | 由码值范围得到的理论值 | `adc_top_theory`（默认） |
| 满阱容量（FWC） | 像素的物理电荷容量；无法直接由 RAW 测得 | `fwc_theory` |

该标签原样传递到输出中。理论容量不会因为经过工具处理就变成实测容量。

这里的 DR 是一次曝光、一种增益下的范围。HCG/LCG 模式的组合 DR（04.8）是一个理论上界，只在两个线性范围的重叠区内、严格低于两个饱和端点且 LCG 达到 SNR 目标时才有效。多曝光 HDR 是第 09 章的主题。

## 4. 含固定模式噪声的总 SNR

在一帧之内，空间非均匀性叠加到时间噪声上 [R1, §8.5, Eq. (69), p.30]。饱和时的散粒噪声极限是 EMVA Eq. (55) [R1, p.24]：

$$
\mathrm{SNR}_\text{total}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\mathrm{DSNU}_{1288}^2+\sigma_q^2/K^2+\eta\mu_p+\mathrm{PRNU}_{1288}^2(\eta\mu_p)^2}},\qquad
\mathrm{SNR}_\max=\sqrt{\mu_{e.\text{sat}}}
\tag{4.52, 4.53}
$$

PRNU 项按 $\mu_e^2$ 增长，因此总 SNR 永远不会超过 $1/\mathrm{PRNU}$，而时间 SNR 则按 $\sqrt{\mu_e}$ 持续增长。存在两个“最大 SNR”值，工具都会报告：`snr_max_shot` $=\sqrt{\mu_{e.\text{sat}}}$（仅散粒噪声）和 `snr_at_sat` $=\mu_{e.\text{sat}}/\sqrt{\sigma_d^2+\sigma_q^2/K^2+\mu_{e.\text{sat}}}$（含噪声底）。

![图 4-15. EMVA SNR 与动态范围](../../../assets/04_Sensor_Noise/fig4-15_snr_dr.svg)

*图 4-15. EMVA SNR 与动态范围。理论。SNR 随每像素光子数的变化，并标出理想 SNR、μp.min、饱和和 DR；K = 0.5 DN/e⁻，σd = 2 e⁻，μe.sat = 10 000 e⁻，η = 0.6，无 PRNU 和 DSNU。模型参数，不是真实传感器。由 `examples/python/sensor_noise_figures.py` 生成。*

## 5. 计算示例

模型参数（理论，不是真实传感器）：$K=0.5$ DN/e⁻，$\sigma_d=2$ e⁻，$\sigma_q^2=1/12$ DN²，$\mu_{e.\text{sat}}=10\,000$ e⁻，$\eta=0.6$；计算总 SNR 时另取 DSNU = 1 e⁻、PRNU = 1 %。

```python
from sensor_noise.noise_metrics import noise_metrics

r = noise_metrics(0.5, 10000, 0.6, [1, 10, 100, 1000, 10000], sigma_d_e=2.0,
                  dsnu_e=1.0, prnu=0.01)["v"]          # model parameters, not a sensor
print("noise floor   %.6f e-^2" % r["noise_floor_e2"])
print("mu_e.min      %.6f e-,  mu_p.min %.6f photons" % (r["mu_e_min"], r["mu_p_min"]))
print("DR            %.2f = %.2f dB = %.2f stops" % (r["dr"], r["dr_db"], r["dr_stops"]))
print("simplified    %.2f dB  (mu_e.sat / sigma_d, not EMVA)" % r["dr_simplified_db"])
print("SNR           ", [round(v, 4) for v in r["snr"]])
print("SNR total     ", [round(v, 4) for v in r["snr_total"]])
print("SNR_max shot  %.1f (%.1f dB), SNR at saturation %.4f"
      % (r["snr_max_shot"], r["snr_max_shot_db"], r["snr_at_sat"]))
```

输出：

```text
noise floor   4.333333 e-^2
mu_e.min      2.640872 e-,  mu_p.min 4.401453 photons
DR            3786.63 = 71.57 dB = 11.89 stops
simplified    73.98 dB  (mu_e.sat / sigma_d, not EMVA)
SNR            [0.433, 2.6414, 9.7901, 31.5545, 99.9783]
SNR total      [0.3974, 2.5529, 9.6976, 30.0783, 70.7013]
SNR_max shot  100.0 (40.0 dB), SNR at saturation 99.9783
```

噪声底为 $4+\tfrac{1/12}{0.25}=13/3$ e⁻²。在 $\mu_e=10\,000$ 时，时间 SNR 为 99.98，但 PRNU 把总 SNR 限制在 70.70。

## 6. 简化 DR 公式

[第 02 章](../02_Image_Sensor/README.md)和其他快速估算使用 $\mathrm{DR}=20\log_{10}(\mathrm{FWC}/\sigma_\text{read})$。用 §5 的参数，它给出 $20\log_{10}(10\,000/2)=73.98$ dB，而 EMVA 定义给出 71.57 dB：高出 2.41 dB，即 0.4 档。有三处不同：

| 项目 | 简化公式 | EMVA (4.50)–(4.51) |
|---|---|---|
| 上端 | FWC | 饱和容量，通常更小 |
| 下端 | $\sigma_\text{read}$ | $\mu_{e.\min}$：SNR = 1，含量化项和 $+1/2$ 散粒项 |
| 噪声 | 仅读出噪声 | 测量曝光时间下的时间暗噪声加量化噪声 |

简化数值适合在相同约定下做快速比较。它不是 EMVA 值，工具把它标记为“简化，非 EMVA”（`dr_simplified_db`）。

## 7. 输出类别与边界情况

| 情况 | 工具行为 |
|---|---|
| 暗噪声为 `measured` | 按计算给出 $\mu_{e.\min}$ 和 DR |
| 暗场方差低于 $0.24\Delta^2$（EMVA Eq. (54)） | 代入 $\sigma_{y.\text{dark}}=0.49\Delta$ DN；$\mu_{e.\min}$ 为**上**界，DR 为**下**界；`status = "dr_lower_bound"`，`W_LOW_DARK_NOISE` |
| 暗场输入无效 | 无输出 |
| $\sigma_d=0$ 且 $\sigma_q=0$（理论） | $\mu_{e.\min}=1$ e⁻；简化 DR 为 `null`，并给出 `E_ZERO_READ_NOISE` |
| $\mu_e=0$ | SNR = 0，以 dB 表示的 SNR 为 `null` |
| DR < 1（饱和低于阈值） | 返回该值并给出 `W_BELOW_THRESHOLD`；它不被称为动态范围 |

```python
from sensor_noise.noise_metrics import noise_metrics

low = noise_metrics(0.5, 10000, 0.6, [0], var_dark_dn2=0.2)      # below 0.24 DN^2
print(low["v"]["status"], "mu_e.min <= %.4f e-, DR >= %.2f dB" % (low["v"]["mu_e_min"], low["v"]["dr_db"]),
      low["notes"], "SNR(0) =", low["v"]["snr"], low["v"]["snr_db"])
below = noise_metrics(0.5, 2, 0.6, [1], sigma_d_e=2.0)            # saturation below threshold
print("DR = %.4f" % below["v"]["dr"], below["notes"])
ideal = noise_metrics(0.5, 10000, 1.0, [100], sigma_d_e=0.0, quant_var_dn2=0.0)
print("mu_e.min = %.1f e-, SNR(100) = %.1f, simplified:" % (ideal["v"]["mu_e_min"], ideal["v"]["snr"][0]),
      ideal["v"]["dr_simplified_db"], ideal["notes"])
```

输出：

```text
dr_lower_bound mu_e.min <= 1.6002 e-, DR >= 75.92 dB [['warn', 'W_LOW_DARK_NOISE']] SNR(0) = [0.0] [None]
DR = 0.7573 [['warn', 'W_BELOW_THRESHOLD']]
mu_e.min = 1.0 e-, SNR(100) = 10.0, simplified: None [['err', 'E_ZERO_READ_NOISE', 'dr_simplified_db']]
```

**EMVA App. C.4 不是 Eq. (26)。** 该附录引用 $255/0.49=520.408$ 作为工程示例 [R1, App. C.4, p.45–46]。把 Eq. (26)–(28) 应用于同样的数值（$\sigma_{y.\text{dark}}=0.49$ DN，$K=1$，净饱和 255，不单独计入量化项）得到 $\mu_{e.\min}=1.20007$ e⁻ 和 DR = 212.487（46.547 dB）。工具只使用 Eq. (26)–(28)。

## 8. SNR/DR 计算器

该计算器在浏览器中针对输入的参数计算 (4.49)–(4.53)：噪声底、$\mu_{e.\min}$、$\mu_{p.\min}$、以比值、dB 和档表示的 DR、选定信号处的 SNR 和总 SNR、两个最大 SNR 值，以及供比较的简化 DR。它是一个理论计算器：结果的好坏取决于参数，容量保留输入时的标签。它应用 §7 的规则：暗场方差低于 $0.24\Delta^2$ 时给出界限而不是数值，噪声底为零时简化 DR 为 N/A，DR < 1 时给出标记，而不是作为动态范围报告。

<div class="timing-calc noise-calc" data-noise-calculator="noise_metrics" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 9. 常见错误与局限

- **用 FWC 作为上端。** EMVA DR 使用饱和容量。来自数据手册或由 $(W-\mathrm{BL})/K$ 得到的 FWC 是另一个理论量。
- **对长曝光使用 $t\to0$ 时的读出噪声。** 在测量曝光时间下，暗噪声包含暗电流散粒噪声（04.4）。
- **忽略量化。** $K$ 较小时，$\sigma_q^2/K^2$ 项不可忽略：在 §5 中，$K=0.5$ DN/e⁻ 时它增加了 1/3 e⁻²。
- **在不同约定下比较以 dB 表示的 SNR。** 这里以 dB 表示的 SNR 是幅度比的 $20\log_{10}$；与其他数值比较时，请核对其约定。
- **局限。** 线性相机，单一设置，单次曝光。本页所有数值都是基于模型参数的理论值；没有任何数值是测量值，这里也没有任何内容是 EMVA 1288 结果。

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>

---

[← 上一节：04.11 噪声参数拟合](11_Noise_Parameter_Fitting.md) | [04 传感器噪声](README.md) | [下一节：04.13 RAW 噪声合成 →](13_RAW_Noise_Synthesis.md)
