[English](../../en/04_Sensor_Noise/01_Noise_Fundamentals.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/01_Noise_Fundamentals.md)

# 04.1 噪声基础

RAW 像素值不是一个固定的数，而是一个随机变量的一次采样。本页建立本章其余部分所用的语言：均值与方差、独立噪声源如何相加、逐帧变化的噪声（时间噪声）与像素之间固定不变的差异（空间噪声）的区别、一个数值可能所处的数据域（光子、电子、RAW 码值、黑电平校正后的码值、归一化值），以及符号约定。

> **学习目标**
>
> - 正确计算均值和方差，并按方差把独立噪声源相加。
> - 区分时间噪声与空间非均匀性，并解释为什么单帧会把两者混在一起。
> - 说出每个数值所在的域和单位：光子、e⁻、DN_raw、DN 或归一化值。
> - 解释 ADC 原生步长 `adc_lsb_dn`、存储容器，以及量化方差为什么取决于它们。
> - 区分 RAW 合成中使用的四种数据状态 S0–S3。

## 1. 作为随机变量的噪声

取一个像素，在固定场景和固定设置下采集多帧。各帧的值互不相同。它们的均值是信号，它们的离散程度是噪声。对 $n$ 个样本 $y_i$：

$$
\hat\mu=\frac1n\sum_{i=1}^{n}y_i,\qquad
\hat\sigma^2_\text{unbiased}=\frac{1}{n-1}\sum_{i=1}^{n}(y_i-\hat\mu)^2
\tag{4.1, 4.2}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $y_i$ | 样本（一帧中的一个像素，或一幅图像中的一个像素） | DN_raw 或 DN |
| $\hat\mu$ | 样本均值 | 与 $y$ 相同 |
| $\hat\sigma^2$ | 样本方差 | DN² |

- **分母。** EMVA 1288 计算空间方差和帧差分方差时除以 $NM$ 而不是 $NM-1$，因为对约一百万像素的图像，二者的相对差异约为 $10^{-6}$（[R1] §2.5，脚注 6）。本章的工具默认遵循 EMVA，并提供无偏选项。对 $L$ 帧图像栈逐像素计算的时间方差使用 $L-1$（[R1] Eq. (65)）。
- **数值计算。** 用两遍法（先求均值）或 Welford 递推更新计算方差，绝不要用 $E[y^2]-E[y]^2$。均值大而方差小时，两个大数相减会丢失大部分有效数字。

噪声以标准差 $\sigma$（与信号同单位）或方差 $\sigma^2$（单位的平方）表示。公式用方差书写，因为独立噪声源的方差相加：

$$
\operatorname{Var}\Big(\sum_j X_j\Big)=\sum_j\operatorname{Var}(X_j)\ \ (\text{independent}),\qquad
\operatorname{Var}(cX)=c^2\operatorname{Var}(X)
\tag{4.3}
$$

**示例（理论）。** 10 e⁻ 的散粒噪声与 2 e⁻ 的读出噪声相互独立：$\sqrt{100+4}=10.198$ e⁻，而不是 $12$ e⁻。增益 $c=0.5$ DN/e⁻ 把 104 e⁻² 变为 $0.25\times104=26$ DN²。

(4.3) 的左半部分要求独立。一行中所有像素共有的行噪声，或整帧范围的偏移，会使像素之间相关；此时必须加上协方差（04.7 和 04.13 说明了这在何处重要）。

## 2. 时间噪声与空间非均匀性

| | 时间噪声 | 空间非均匀性（固定图案） |
|---|---|---|
| 变化方式 | 逐帧变化 | 逐像素变化，每一帧都相同 |
| 统计量 | 单个像素随时间的方差 $\sigma^2$ | 平均图像各像素之间的方差 $s^2$ |
| 示例 | 光子散粒噪声、读出噪声、暗电流散粒噪声、量化、时间行噪声、RTS | DSNU（偏移）、PRNU（增益差异）、行/列偏移、缺陷 |
| 对 $L$ 帧取平均能否降低 | 能，降为 $1/L$ | 不能 |
| 页面 | 04.2–04.4 | 04.5, 04.10 |

EMVA 1288 把时间方差记作 $\sigma^2$，把空间方差记作 $s^2$（[R1] §4.2）；本章采用相同记法。**单**帧各像素之间的方差同时包含两者：固定图案加上时间噪声的一次实现（[R1] Eq. (17)）。对 $L$ 帧取平均会把时间部分降到 $\sigma^2/L$，但图案保留不变，因此在平均图像上测得的空间方差必须扣除 $\sigma^2/L$（04.5）。

![图 4-2. 时间统计与空间统计](../../../assets/04_Sensor_Noise/fig4-2_temporal_spatial.svg)

*图 4-2. 概念。由 $L$ 帧组成的图像栈：时间统计沿时间方向对每个像素进行；空间统计跨平均图像的各像素进行。由 `examples/python/sensor_noise_figures.py` 生成。*

**示例（仿真）。** 一个 $L=64$ 帧、128 × 128 像素的合成图像栈，固定图案约 4 DN²，白色时间噪声 9 DN²：

```python
import numpy as np
from sensor_noise.temporal_statistics import temporal_var_stack, stack_correct

rng = np.random.Generator(np.random.PCG64(1))
L, H, W = 64, 128, 128
pattern = rng.normal(0.0, 2.0, (H, W))                        # fixed pattern, about 4 DN^2
frames = 100.0 + pattern + rng.normal(0.0, 3.0, (L, H, W))    # temporal noise, 9 DN^2

temporal = temporal_var_stack(frames)["v"]["sigma2"]
single = frames[0].var()
averaged = frames.mean(axis=0).var()
spatial = stack_correct(averaged, temporal, L)["v"]["corrected"]
print(f"pattern variance      {pattern.var():.3f} DN^2")
print(f"temporal (stack)      {temporal:.3f} DN^2")
print(f"single frame          {single:.3f} DN^2")
print(f"averaged image        {averaged:.3f} DN^2")
print(f"spatial, corrected    {spatial:.3f} DN^2")
```

```text
pattern variance      3.959 DN^2
temporal (stack)      8.974 DN^2
single frame          12.741 DN^2
averaged image        4.095 DN^2
spatial, corrected    3.954 DN^2
```

单帧方差接近图案方差与时间方差之和。平均图像中仍含有 $\sigma^2/L=0.140$ DN² 的时间噪声；扣除后，空间估计值（3.954 DN²）与输入的图案（3.959 DN²）相符。`stack_correct` 只做白噪声校正；噪声是否为白噪声必须另行检查（04.5、04.10）。

## 3. 信号链及其数据域

![图 4-1. 信号链与噪声注入点](../../../assets/04_Sensor_Noise/fig4-1_signal_chain.svg)

*图 4-1. 概念。光子 → 电子（量子效率 $\eta$，散粒噪声）→ 浮动扩散电压（转换增益 CG，读出噪声）→ 模拟增益 → ADC（量化、截断）→ 数字增益 → 黑电平 → RAW。沿信号链的单位：光子、e⁻、V、DN。由 `examples/python/sensor_noise_figures.py` 生成。*

每个噪声源在信号链的某一点进入，并被其后的每一级增益缩放。因此同一噪声在不同的域中有不同的数值，本章中的每个数值都标明其所在的域：

| 域 | 记号 | 定义 | 单位 |
|---|---|---|---|
| RAW 码值 | $y_\text{raw}$ | 传感器输出码值，包含黑电平 | DN_raw |
| 线性 DN | $y=y_\text{raw}-\mathrm{BL}$ | 已减去黑电平，**保留负值** | DN |
| 折算到输入端 | $y/K$ | 电子当量；只有期望净信号 $(\mu_y-\mu_{y.\text{dark}})/K$ 才是光电子的平均数 $\mu_e$ | e⁻（当量） |
| 光子 | $\mu_p$ | 曝光期间落在像素面积上的平均光子数 | photons |
| 归一化 | $y_n=y/(W-\mathrm{BL})$ | 黑电平处为 0，白电平处为 1；在量化或截断之前可能小于 0 或大于 1 | 1 |

- $K$（DN/e⁻）是 EMVA 1288 的系统增益（总增益）（[R1] §2.1，Eq. (5)）。它的倒数 $1/K$（e⁻/DN）在某些工具中也被称为“增益”；不带单位的增益值是有歧义的。转换增益 CG（µV/e⁻）是另一个量（04.8）。
- 折算到输入端的噪声 $\sigma/K$ 便于比较不同设置，但单个值 $y/K$ 并不是电子计数：它还包含读出噪声和量化。
- 只要之后没有在 0 处截断，减去黑电平不会改变方差。截断会使均值和方差都产生偏差（04.6）。

## 4. 码值、步长与容器

“DN”始终指**被分析数据本身**的码值步长。当 ADC 输出以不同的对齐方式存储时，ADC 原生步长就不再等于一个存储码值：

| 量 | 字段 | 含义 |
|---|---|---|
| ADC 原生步长 | `adc_lsb_dn`（$\Delta$） | 一个 ADC 原生码值在存储数据中的大小；LSB 对齐的数据为 1，左移 $s$ 位后为 $2^s$ |
| 存储步长 | `storage_dn` | 所存储整数的步长，始终为 1 |
| 再量化步长 | `requant_step_dn` | 后续再量化（如有）的步长 |
| 存储容器 | `container_bits` | 存储字的宽度，例如 16 位 |

示例：以 MSB 对齐方式存放在 16 位容器中的 12 位数据，`adc_lsb_dn = 16`；左移 6 位的 10 位数据，`adc_lsb_dn = 64`。第二种情况下，以存储单位表示的量化方差为 $64^2/12=341.33$ DN²，而不是 $1/12$ DN²（04.3）。折算到输入端的噪声不变，因为 $K$ 也乘以了同样的 64：

```python
from sensor_noise.noise_model import noise_model

native = noise_model(0.25, 3.0, 4000, [0.0])["v"]                    # 10-bit codes, step 1
stored = noise_model(0.25 * 64, 3.0, 4000, [0.0], adc_lsb_dn=64)["v"]  # same data shifted left by 6
for name, v in (("native", native), ("stored", stored)):
    a, b = v["a_dn"], v["b_dn2"]
    print(f"{name:6s}  a = {a:6.2f} DN/e-   b = {b:9.4f} DN^2   floor = {b**0.5 / a:.4f} e-")
print(f"ratio of b: {stored['b_dn2'] / native['b_dn2']:.1f}")
```

```text
native  a =   0.25 DN/e-   b =    0.6458 DN^2   floor = 3.2146 e-
stored  a =  16.00 DN/e-   b = 2645.3333 DN^2   floor = 3.2146 e-
ratio of b: 4096.0
```

（理论，示例参数：$K=0.25$ DN/e⁻，$\sigma_d=3$ e⁻。）方差按 $64^2=4096$ 缩放，以电子表示的噪声底保持 3.2146 e⁻。码值具有公因子只是移位的一个迹象，并不能证明对齐方式，因此必须随采集数据记录对齐方式（04.9）。

**工具适用范围。** 本章的文件读取器和 RAW 合成只接受 `adc_lsb_dn = 1` 的 ADC 原生码值。移位后的数据必须先除回原生码值。数组级函数和计算器函数在注明之处接受其他步长。

## 5. 用于合成的四种数据状态

分析和合成都必须说明一个数值属于哪种状态：

| 状态 | 记号 | 定义 | 黑电平 | 已量化 / 已截断 |
|---|---|---|---|---|
| S0 干净信号 | $x$ | 减去黑电平后的期望净信号 | 否 | 否 |
| S1 含噪浮点 | $y$ | $x$ 加上时间噪声，实数，未截断 | 否 | 否 |
| S2 含黑电平 | $y+\mathrm{BL}$ | 实数 | 是 | 否 |
| S3 RAW | $r=\operatorname{clip}(\lfloor y+\mathrm{BL}+\tfrac12\rfloor,0,W)$ | 整数码值 | 是 | 是 |

S1 的矩不能用来检验 S3：S3 的均值包含黑电平，而且在 0 和 $W$ 附近，截断会使均值和方差都偏离 S1（04.13）。

## 6. 符号

| 符号 | 含义 | 单位 |
|---|---|---|
| $\mu_p$ | 每个像素的平均光子数 | photons |
| $\eta$ | 总量子效率（包括填充因子和微透镜） | 1 |
| $\mu_e$ | 光电子的平均数 | e⁻ |
| $K$ | 系统增益（总增益） | DN/e⁻ |
| $\mu_y$, $\sigma_y^2$ | 均值、时间方差 | DN, DN² |
| $\mu_{y.\text{dark}}$, $\sigma^2_{y.\text{dark}}$ | 无光时的均值和时间方差 | DN, DN² |
| $\sigma_d$ | 时间暗噪声，折算到输入端 | e⁻ |
| $\sigma_q^2$ | 量化方差 | DN² |
| $s_y^2$ | 空间方差 | DN² |
| $\mu_I$ | 暗电流 | e⁻/(pixel·s) |
| $\mathrm{BL}$, $W$ | 黑电平、白电平（最大有效码值） | DN_raw |
| $a$, $b$ | 泊松-高斯模型参数（[R4] 的记法） | DN, DN² |
| $\mathrm{CG}$ | 转换增益 | µV/e⁻ |
| $G_\text{a}$, $G_\text{d}$ | 模拟增益、数字增益（与 [03.5](../03_Sensor_Timing/05_Gain_and_Control_Latency.md) 相同） | × |

## 7. 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 把标准差相加 | 总噪声偏高 | 把独立噪声源的方差相加 (4.3) |
| 把单帧的方差当作“噪声” | 混入了固定图案和时间噪声 | 使用帧差分或图像栈（04.7） |
| 减去黑电平后在 0 处截断 | 暗处均值偏高、方差偏低 | 保留负值 |
| 对移位或缩放后的数据使用 $1/12$ DN² | 量化项相差 $\Delta^2$ 倍 | 使用以数据自身单位表示的原生步长 $\Delta$ |
| 增益数值不带单位 | 混淆 $K$ 与 $1/K$ | 始终写明 DN/e⁻ 或 e⁻/DN |
| 计算 $E[y^2]-E[y]^2$ | 均值较大时产生相消误差 | 使用两遍法或 Welford 方差 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 引用：§2.1 Eq. (5)，§2.5 Eq. (17) 及脚注 6，§4.2，§8.2 Eq. (65)。
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Transactions on Image Processing*, 17(10):1737–1754, 2008. DOI [10.1109/TIP.2008.2001399](https://doi.org/10.1109/TIP.2008.2001399). 此处只使用记号 $a$、$b$（作者最终版，§II）。

---

[← 上一节：04 传感器噪声](README.md) | [04 传感器噪声](README.md) | [下一节：04.2 光子散粒噪声 →](02_Photon_Shot_Noise.md)
