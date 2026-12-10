[English](../../en/04_Sensor_Noise/09_Dark_Frame_Calibration.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/09_Dark_Frame_Calibration.md)

# 04.9 暗场校准

暗帧包含黑电平、时间暗噪声、暗信号非均匀性、暗电流和热像素的信息。它们也是每个 PTC 点和每幅平场都需要的匹配参考。本节把规程 A 落实为操作步骤，说明暗场工具 `calibrate_dark` 报告什么、有意不报告什么，说明如何把由 `noise-capture-record/0.2` 记录描述的 RAW 文件输入该工具，并列出采集质量诊断项及其局限。

> **学习目标**
>
> - 区分四个暗场量：声明的黑电平、零曝光基底（pedestal）、曝光时间 $t$ 下的暗均值，以及 $t$ 下的时间暗方差与 $t\to0$ 时的读出噪声。
> - 规划暗帧采集（曝光时间、帧数、顺序、固定掩膜），并用方差法和均值法拟合暗电流。
> - 用 `noise-capture-record/0.2` 记录描述未打包的 RAW 采集，并了解读取器会拒绝哪些数据。
> - 把质量警告理解为工程提示，了解其阈值和误报特性。

## 1. 暗场校准给出什么

| 输出 | 含义 | 获取方式 |
|---|---|---|
| `declared_bl_dn` | 来自元数据或寄存器的黑电平 | 读取所得，不是测量值 |
| `pedestal_t0_dn` | 零曝光下的暗均值，$\mu_{y.\text{dark}}(0)$ | 对各 $t$ 下的暗均值做线性外推 |
| `dark_mean_dn_at_t` | 亮帧曝光时间下的暗均值 | 实测暗帧 |
| `var_dark_dn2_at_t` | $t$ 下的时间暗方差 | 一对帧用 (4.32)，一叠帧用 (4.34) |
| `var_dark_dn2_t0`、`read_noise_e_t0` | 外推到 $t\to0$ 的暗方差，以及由它按 (4.13) 得到的读出噪声 | 至少三个曝光时间 |
| DSNU 总量 / 行 / 列 / 像素 | 空间分量，见 04.5 的 (4.18)–(4.20) | 平均后的帧叠 |
| 暗电流 | 用方差法和均值法得到的 $\mu_I$，单位 e⁻/s | 对 $t$ 的斜率（04.4） |
| 热像素候选 | 平均暗图像中的稳健离群点 | §6 |

最短曝光不等于零曝光。当 $\mu_I=60$ e⁻/s、$t_\text{min}=0.1$ s、$K=0.5$ DN/e⁻ 时，$t_\text{min}$ 下的暗均值比基底高 3 DN，暗方差高 1.5 DN²；时间暗噪声在 0.1 s 时为 4.655 e⁻，而外推到 $t=0$ 时为 3.958 e⁻（理论）。固定曝光下的值包含暗电流散粒噪声，**不是**读出噪声。

用于逐像素扣除的主暗帧（master dark）是 $L_D$ 幅匹配帧的逐像素均值：

$$
\bar D[m][n]=\frac{1}{L_D}\sum_{l=0}^{L_D-1}D_l[m][n],\qquad
\operatorname{Var}\big(\bar D[m][n]\big)=\frac{\sigma_D^2}{L_D}
\tag{4.42}
$$

它的残余时间噪声 $\sigma_D^2/L_D$ 在每一幅用它校正的帧中都相同，之后不会被平均掉（04.10）。`calibrate_dark` 只报告统计量；它不返回主暗帧图像，后者在 NumPy 中就是 `stack.mean(axis=0)`。

## 2. 规程 A：采集

![图 4-7. 暗场与平场流程](../../../assets/04_Sensor_Noise/fig4-7_dark_flat_workflow.svg)

*图 4-7. 概念：暗场和平场的采集与处理流程（规程 A、B、C → F）。由 `examples/python/sensor_noise_figures.py` 生成。*

| 项目 | 要求 | 级别 |
|---|---|---|
| 遮光 | 暗箱加镜头盖；在最长曝光下比较有遮盖与无遮盖时的均值；重复做漏光检查 | 项目规则 |
| 温度 | 采集第一帧前达到热平衡（EMVA §6.5）；逐帧记录温度 | EMVA shall / 项目规则 |
| 每个曝光的帧数 | 时间方差用一对暗帧 [EMVA shall]；均值和主暗帧用 $L_D\ge16$ 帧 [项目规则]；非均匀性用 $L=100$–500 帧 [EMVA should，典型值] | 混合 |
| 曝光时间 | 至少六个，等间隔，直至推荐的最大值（EMVA §7.1） | EMVA shall |
| 顺序 | 交错采集（$t_1,t_6,t_2,t_5,\dots$），使自发热与 $t$ 不共线 | 项目规则 |
| 像素集合 | 所有 $t$ 使用同一个 ROI 和同一个来自独立训练帧叠的缺陷掩膜；切勿在每个曝光下单独剔除被截断的热像素（04.5 §6） | 项目规则 |
| 偏置 | 码值为 0 的像素少于约 0.5 %（EMVA §6.5） | EMVA shall |
| 补偿 | 记录暗电流均值补偿或光学黑钳位是否启用；启用时均值法失效（§4） | EMVA §3.1、§7.1 |

满足这些条目并不等于符合 EMVA。本章的输出是工程分析。

## 3. 暗场工具处理数组

`calibrate_dark` 接受原生 RAW 码值的整数帧叠（帧、行、列），或一个文件加上其采集记录（§7）。给出 `cfa` 时，它拆分四个 Bayer 平面并分别报告每个通道。给出 `K_dn_per_e` 时，它会附加以电子计的数值。

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.temporal_statistics import dark_from_variance

rng = np.random.Generator(np.random.PCG64(11))
pattern = 64 + rng.normal(0, 1.0, (64, 64))                  # pixel DSNU, 1 DN rms
frames = np.rint(pattern + rng.normal(0, 2.0, (16, 64, 64))).astype(np.uint16)   # Simulated, t = 0.1 s
r = calibrate_dark(frames, white_level=4095, cfa="RGGB", K_dn_per_e=0.5)
for name, ch in r["v"]["channels"].items():
    print(name, "mean", round(ch["dark_mean_dn_at_t"], 2), "var", round(ch["var_dark_dn2_at_t"], 3),
          "DSNU", round(ch["dsnu_e"], 2), "e-  hot", ch["hot_pixel_count"], " read_noise_e_t0", ch["read_noise_e_t0"])
print(sorted({n[1] for n in r["notes"]}))
print("sigma_d at t:", dark_from_variance(5.5, 0.5)["v"], " at t->0:", dark_from_variance(4.0, 0.5)["v"])
print("low dark variance:", dark_from_variance(0.2, 0.5)["v"])
```

```text
R mean 63.98 var 4.082 DSNU 2.06 e-  hot 0  read_noise_e_t0 None
Gr mean 63.95 var 4.082 DSNU 1.96 e-  hot 0  read_noise_e_t0 None
Gb mean 64.03 var 4.11 DSNU 2.02 e-  hot 0  read_noise_e_t0 None
B mean 64.03 var 4.099 DSNU 1.91 e-  hot 0  read_noise_e_t0 None
['W_NEGATIVE_COMPONENT']
sigma_d at t: {'sigma_d_e': 4.654746681256314, 'status': 'measured'}  at t->0: {'sigma_d_e': 3.958114029012639, 'status': 'measured'}
low dark variance: {'sigma_d_e': 0.8, 'status': 'upper_bound'}
```

该帧叠是仿真数据（没有行或列图案，因此带符号的行/列分量在零附近散布，其中一个为负，于是出现 `W_NEGATIVE_COMPONENT`，见 04.5）。只有一个曝光时间无法外推，因此 `read_noise_e_t0` 为 null。暗方差 5.5 和 4.0 DN² 就是 §1 中 $t_\text{min}$ 的例子。暗方差低于 $0.24\Delta^2$（这里为 0.2 DN²）时，只能给出 EMVA 的上界 $0.40\Delta/K$（Eq. (54)），状态为 `upper_bound`（04.3）。本工具的 DSNU 是全频带的；$\mathrm{DSNU}_{1288}$ 需要 EMVA 高通滤波（04.5 §4，04.10）。

## 4. 暗电流随曝光时间的变化

`fit_dark_current` 在未截断的曝光时间上拟合暗均值和暗方差（04.4 的模型 (4.15)、(4.16)）。方差斜率 $S_\sigma=K^2\mu_I$ 给出**方差法** $\mu_I=S_\sigma/K^2$；均值斜率 $S_\mu=K\mu_I$ 给出**均值法** $S_\mu/K$；而 $S_\sigma/S_\mu=K$ 可以交叉核对 PTC 增益。只有当均值斜率可分辨，即 $S_\mu\ge3\,\mathrm{SE}$ 时，该比值才有定义；否则工具对该字段报告 `E_MEAN_SLOPE_UNRESOLVED`。均值斜率为零**不能**证明暗电流为零：启用均值补偿或钳位时只有方差法可用，而且前提是补偿不改变时间方差（EMVA §3.1、§7.1）。

```python
from sensor_noise.dark_calibration import fit_dark_current

ts = [0.1, 0.5, 0.9, 1.3, 1.7, 2.1]                     # six equally spaced exposures [s]
series = [dict(t_s=t, mean_dn=64 + 30 * t, var_dn2=4 + 15 * t, se_mean_dn=0.01) for t in ts]
v = fit_dark_current(series, 0.5)["v"]
print("pedestal_t0_dn", round(v["pedestal_t0_dn"], 6), " var_dark_dn2_t0", round(v["var_dark_dn2_t0"], 6),
      " read_noise_e_t0", round(v["read_noise_e_t0"], 6), v["read_noise_status"])
print("dark current [e-/s]: mean method", round(v["dark_current_e_per_s_mean"], 6),
      " variance method", round(v["dark_current_e_per_s_var"], 6), " slope ratio", round(v["slope_ratio"], 6))
clamped = [dict(p, mean_dn=64.0) for p in series]       # mean compensated, variance still grows
r = fit_dark_current(clamped, 0.5)
print("compensated:", round(r["v"]["dark_current_e_per_s_var"], 6), r["v"]["dark_current_e_per_s_mean"],
      r["v"]["slope_ratio"], r["notes"])
print("four exposures:", fit_dark_current(series[:4], 0.5)["notes"])
print("two exposures:", fit_dark_current(series[:2], 0.5)["notes"][1])
```

```text
pedestal_t0_dn 64.0  var_dark_dn2_t0 4.0  read_noise_e_t0 3.958114 measured
dark current [e-/s]: mean method 60.0  variance method 60.0  slope ratio 0.5
compensated: 60.0 None None [['err', 'E_MEAN_SLOPE_UNRESOLVED', 'slope_ratio']]
four exposures: [['warn', 'W_FEWER_THAN_EMVA']]
two exposures: ['err', 'E_FIT_TOO_FEW_POINTS', 'exposure_series']
```

理论输入：均值 $64+30t$ DN，方差 $4+15t$ DN²，$K=0.5$ DN/e⁻。两种方法都给出 60 e⁻/s，比值还原出 $K$。均值被补偿时只剩方差法可用。少于六个曝光时间时仍会计算，但带有 `W_FEWER_THAN_EMVA`；只有两个曝光时间时完全不做暗场拟合。如果两种方法不一致（均值斜率可分辨而方差斜率为零），工具会发出 `W_DARK_METHOD_DISAGREEMENT` 警告，并且不对该比值作物理解释。同一组序列也可以作为 `exposure_series` 传给 `calibrate_dark`，既可以是汇总值，也可以是按曝光时间分组的帧。即使暗电流不显著，EMVA 也要求给出暗电流及其一倍标准差不确定度（§7.1）。

## 5. 质量诊断

所有诊断都作用于**原始 RAW 码值**，逐帧统计，给出 `cfa` 时还逐通道统计；警告会注明其位置（`B[0]` 表示 B 平面的第 0 帧）。它们是工程提示。它们都不会改变任何参数，也都不能证明硬件合规。

| 键 | 统计内容 | 阈值 | 说明 |
|---|---|---|---|
| `W_UNDERFLOW` | 等于 **0** 的原始码值所占比例 | 每帧每通道严格 > 0.5 % | EMVA §6.5 要求码值为零的像素少于约 0.5 %；偏置过低 |
| `W_ZERO_PILEUP` | 等于**声明黑电平**的原始码值所占比例 | 每帧每通道 > 0.5 %；没有 `declared_bl_dn` / `bl_declared` 时为 N/A | 仅是码值堆积的提示：量化和较小的黑电平会正常地产生这种现象，而在噪声只有几个 DN 的暗帧中，本来就有很大比例的码值落在黑电平上；在断定数据被截断之前，应与光学黑区域进行比较 |
| `W_SATURATED` | 等于 $W$ 的原始码值所占比例 | 每帧每通道 > 0.2 % | 项目规则；EMVA 把饱和定义在 0.1–0.2 %（§6.6） |
| `W_DRIFT` | 一对帧的两个帧均值之差 | 同时满足 $>5\sqrt{2\hat\sigma^2/n}$ **且** $>0.2\,\%$（相对于两个帧均值绝对值的平均） | 项目规则；只满足一个阈值不会告警 |
| `W_FRAME_CORRELATION` | 由互不相交的帧块得到的 lag-1 与 lag-$k$ 差分方差之比 $V_1/V_k$，$k=2$ | $\lvert V_1/V_k-1\rvert>3\,\mathrm{SE}$ | 需要 ≥ 32 帧、至少三个块以及 `capture_conditions_confirmed=True`；否则为 N/A |
| `I_ADC_CODE_FACTOR` | 所有码值的最大公约数（若 > 1） | 信息 | 提示确认 `adc_lsb_dn`；它不能确定 ADC 位深，也不改变任何参数 |
| `W_NOISY_REFERENCE` | 作为“干净”合成目标的是有限帧数的平均 | 警告 | 属于 RAW 噪声合成；见 [04.13](13_RAW_Noise_Synthesis.md) |

帧相关性的更多细节：每个由五帧组成的块给出一对 lag-1 帧和一对 lag-2 帧，两对之间不共享帧。SE 由各块数值的离散程度得到。32 帧时只有六个块，因此 3-SE 规则的表现类似于自由度为五的检验，在白噪声上也会误报：在一次用 200 个白噪声随机种子、每个 32 帧的仿真中，告警率约为 2 %。该数字不是一般性的保证。“在阈值内”不能证明各帧相互独立；PTC 拟合仍然需要显式给出 `noise_whiteness_confirmed`。当具有代表性的帧叠显示出滞后相关时，`ptc_points_from_stacks` 会给受影响的点加上 `frame_correlation` 标记，拟合也不再给出标准误差（04.11）。

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.quality import frame_correlation

rng = np.random.Generator(np.random.PCG64(21))
def codes(mean, sigma, shape):                    # Simulated integer RAW codes
    return np.clip(np.rint(mean + rng.normal(0, sigma, shape)), 0, 4095).astype(np.uint16)
def flagged(r, prefix):
    return [n[1:] for n in r["notes"] if n[1].startswith(prefix)]

d = codes(64, 2.0, (2, 64, 64))
d[0, 1::2, 1::2][0, :16] = 0                     # 16 of 1024 B samples of frame 0 at code 0
r = calibrate_dark(d, white_level=4095, cfa="RGGB")
print("underflow per channel:", flagged(r, "W_UNDERFLOW"), " B:", 16 / 1024, " whole frame:", 16 / 4096)
print("underflow, no CFA split:", flagged(calibrate_dark(d, white_level=4095), "W_UNDERFLOW"))
r = calibrate_dark(codes(4093, 3.0, (2, 64, 64)), white_level=4095)
print("saturated:", flagged(r, "W_SATURATED"))
r = calibrate_dark(codes(64, 2.0, (2, 64, 64)), white_level=4095, declared_bl_dn=64)
print("pile-up at BL:", flagged(r, "W_ZERO_PILEUP"),
      [round(x, 3) for x in r["v"]["quality"]["zero_pileup_by_frame"]])
r = calibrate_dark(codes(64, 2.0, (2, 64, 64)) * 16, white_level=65535)
print("code factor:", flagged(r, "I_ADC_CODE_FACTOR"), r["v"]["quality"]["adc_code_common_factor"],
      " variance still in stored DN:", round(r["v"]["var_dark_dn2_at_t"], 1))
p = codes(1000, 2.0, (2, 64, 64)); p[1] += 3      # +3 DN step: > 5 SE and > 0.2 % of 1000 DN
r = calibrate_dark(p, white_level=4095)
print("drift:", flagged(r, "W_DRIFT"), r["v"]["quality"]["drift"]["status"])
s = codes(64, 2.0, (32, 64, 64))
print("frame correlation, not confirmed:", frame_correlation(s)["v"]["status"])
c = frame_correlation(s, capture_conditions_confirmed=True)["v"]
print("frame correlation, confirmed:", c["status"], "blocks", c["n_blocks"], "ratio", round(c["ratio"], 3))
```

```text
underflow per channel: [['W_UNDERFLOW', 'B[0]']]  B: 0.015625  whole frame: 0.00390625
underflow, no CFA split: []
saturated: [['W_SATURATED', 'dark_stack[0]'], ['W_SATURATED', 'dark_stack[1]']]
pile-up at BL: [['W_ZERO_PILEUP', 'dark_stack[0]'], ['W_ZERO_PILEUP', 'dark_stack[1]']] [0.193, 0.195]
code factor: [['I_ADC_CODE_FACTOR', 'dark_stack']] 16  variance still in stored DN: 1029.6
drift: [['W_DRIFT', 'dark_stack']] drift
frame correlation, not confirmed: not_applicable
frame correlation, confirmed: within_threshold blocks 6 ratio 1.008
```

解读：B 平面中 1.6 % 的零码值在 `B[0]` 上触发警告，而同样的零码值只占整帧的 0.39 %，如果不拆分通道就会被漏掉。噪声为 2 DN 的暗帧中约有 19 % 的码值等于黑电平，因此 `W_ZERO_PILEUP` 在干净的数据上也会触发。所有码值都是 16 的倍数时会给出公因子 16 的提示，但方差仍以存储 DN 计；只有在确认 `adc_lsb_dn = 16` 时，它才约为 1030/256 ≈ 4 个原生 DN²，而且 §7 的文件读取器无论如何都会拒绝这样的数据。没有确认采集条件时，帧相关性筛查返回 N/A。

## 6. 热像素

如果平均暗图像中某个像素的均值超过中位数 + `hot_k`·$s$，其中 $s=\max(1.4826\,\mathrm{MAD},\ \Delta/\sqrt{12})$，`hot_k` 默认为 5 [项目规则]，工具就把该像素标记为热像素候选。下限 $\Delta/\sqrt{12}$ 使得大多数像素码值相同（MAD = 0）时阈值仍为有限值。EMVA 没有规定阈值；它用对数直方图和累积直方图描述缺陷（§4.4、§8.8）。应由独立的训练帧叠建立缺陷掩膜，并在所有曝光时间下保持不变（04.5 §6）。

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

stack = np.full((2, 10, 10), 64, dtype=np.uint16)
stack[:, 3, 7] = 200                                    # one hot pixel, otherwise flat
listed = calibrate_dark(stack, white_level=4095)["v"]
arrays = calibrate_dark(stack, white_level=4095, array_output=True)["v"]
print("hot pixels:", listed["hot_pixel_count"], " threshold [DN]:", round(listed["hot_threshold_dn"], 10))
print("default hot_mask:", type(listed["hot_mask"]).__name__,
      " array_output:", type(arrays["hot_mask"]).__name__, arrays["hot_mask"].dtype,
      np.argwhere(arrays["hot_mask"]).tolist())
print("same mask:", np.array_equal(np.array(listed["hot_mask"]), arrays["hot_mask"]))
```

```text
hot pixels: 1  threshold [DN]: 65.443375673
default hot_mask: list  array_output: ndarray bool [[3, 7]]
same mask: True
```

这里 MAD 为 0，因此 $s=1/\sqrt{12}$，阈值为 $64+5/\sqrt{12}=65.4434$ DN。（码值 64 和 200 还有公因子 8，因此这个玩具帧叠还会额外触发 `I_ADC_CODE_FACTOR`。）

### 大数组

`array_output=True` 使 `calibrate_dark` 的热像素掩膜以 NumPy 布尔数组返回，使 `prnu_flow_b`（平场流程 B，04.10）的各图以 NumPy 掩码数组（masked array）返回。默认的嵌套列表接口为兼容而保留；不保证其性能与数组相同。导出 JSON 时在边界处调用 `tolist()`（被掩码的样本变为 null）；数值计算和 NPY 导出时保持数组形式。

!!! note "一次计时观察，不是基准测试"
    在一台机器上，使用两幅 2048×2048 的常数帧、只改变 `array_output`，全频带的 `prnu_flow_b` 用数组约需 0.26 s，用嵌套列表约需 57 s；`calibrate_dark` 分别约为 0.37 s 和约 17 s。这只是在上述条件下的一次观察。它不能预测真实的 90 帧采集或高通处理的运行时间。

## 7. 读取 RAW 文件：`noise-capture-record/0.2`

除数组外，`calibrate_dark(path, white_level=..., capture_record=record)` 也接受磁盘上的采集数据。记录明确描述字节布局；不会根据文件长度做任何猜测。读取器支持**未打包、小端、LSB 对齐**、原生 ADC 步长为一的样本。它不解包 MIPI RAW10/RAW12 或任何其他打包格式；请先用你信任的工具解包，再把结果声明为未打包。

| 字段 | 含义 | 读取器中的规则 |
|---|---|---|
| `schema` | 记录版本 | 必须为 `"noise-capture-record/0.2"` |
| `format.width`、`format.height` | 每行有效样本数、每帧行数 | 整数 ≥ 1 |
| `format.container_bits` | 每个存储样本的位数 | `.raw` 文件：只能为 16；NPY：8、16、32 或 64，且与数组的整数大小一致 |
| `format.adc_bits` | 原生 ADC 位深 | ≤ `container_bits`；`white_level` 必须小于 2 的 `adc_bits` 次方；仅作记录，从不用于重新缩放 |
| `format.endianness` | 字节序 | 只能为 `"little"` |
| `format.alignment` | ADC 位在存储容器中的位置 | 只能为 `"lsb"`；MSB 对齐的数据（例如 12 位数据放在 16 位的高位）原生步长为 16 个存储 DN，会被拒绝 |
| `format.packing` | 样本打包方式 | 必须声明，且必须为 `"unpacked"` |
| `format.raw_stride_bytes` | 每个存储行的字节数，**包括行填充** | ≥ 宽度 × 每样本字节数，且为样本大小的整数倍；填充会被跳过。NPY 输入不得含填充（stride = 宽度 × itemsize） |
| `format.adc_lsb_dn` | 以存储 DN 计的原生 ADC 步长 | 必须为 1（`adc_lsb_dn` 参数也一样） |
| `format.requant_step_dn` | 后续重新量化的步长 | 必须为 `null` |
| `format.white_level` | 最大有效码值 | 必须等于 `white_level` 参数 |
| `format.bl_declared` | 声明的黑电平 | 若未给出 `declared_bl_dn` 参数则用作该参数（供 `W_ZERO_PILEUP` 使用）；从不扣除 |
| `frames[]` | 至少两项，按采集顺序 | 见下文 |
| `frames[].file` | 位于 `path` 所在目录中的纯文件名（不含子路径）；`.raw` 或 `.npy` | `path` 必须是第一帧的文件 |
| `frames[].frame_index` | 传感器帧计数器 | 整数，唯一，严格递增 |
| `frames[].timestamp_ns` | 采集时间 | 0 到 $2^{63}-1$ 之间的整数，非递减 |
| `frames[].kind` | 本工具要求为 `"dark"` | 其他值一律拒绝 |
| `frames[].exposure_s_effective` | 来自帧元数据或寄存器回读的实际生效曝光时间 | 正数 |
| `frames[].analog_gain_effective`、`digital_gain_effective` | 实际生效的增益（可选） | 若给出则须为正 |
| `frames[].sha256` | 文件摘要（可选） | 64 位十六进制数字，与文件核对 |

记录中的其他字段（器件、请求的设置、CFA 相位、翻转、有效区域、ROI、掩膜、温度）用于记录采集情况，但读取器不会应用它们：请把 `cfa`、`roi` 和 `defect_mask` 显式传给 `calibrate_dark`。记录中的 JSON 不得包含 NaN 或 Infinity；未知值用 `null`。

**文件。** 要么所有帧都指向**同一个**文件（一个连续文件，各帧首尾相接存储），要么每帧指向**各自的**文件（每个文件一帧）；两者混用会被拒绝。`.raw` 文件的长度必须恰好为 帧数 × 高度 × stride 字节。整数 NPY 文件必须与声明的容器宽度、形状和帧数一致，为小端格式且不含行填充。大于 512 MiB 的采集（stride × 高度 × 帧数，或任一单个文件）会以 `E_CAPTURE_SIZE` 拒绝；这是读取器的工程限制。

**示例（仿真）。** 四幅 32×48 的暗帧，每行有 8 个填充样本，写成一个连续的小端 uint16 文件。文件输入的结果与数组输入的结果相同：

```python
import json, tempfile
from pathlib import Path
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(9))
L, H, W, PAD = 4, 32, 48, 8                       # 8 padding pixels at the end of every row
frames = np.rint(64 + rng.normal(0, 2.0, (L, H, W))).astype("<u2")    # Simulated codes
stored = np.full((L, H, W + PAD), 4000, dtype="<u2")                  # padding must be ignored
stored[:, :, :W] = frames

record = {
    "schema": "noise-capture-record/0.2",
    "label": "simulated",
    "format": {"width": W, "height": H, "container_bits": 16, "adc_bits": 12,
               "endianness": "little", "alignment": "lsb", "packing": "unpacked",
               "raw_stride_bytes": 2 * (W + PAD), "adc_lsb_dn": 1, "requant_step_dn": None,
               "white_level": 4095, "bl_declared": 64},
    "frames": [{"file": "dark_t010.raw", "frame_index": 100 + i, "timestamp_ns": 33_333_333 * i,
                "kind": "dark", "exposure_s_effective": 0.01} for i in range(L)],
}
with tempfile.TemporaryDirectory() as tmp:
    raw = Path(tmp) / "dark_t010.raw"
    stored.tofile(raw)                            # one contiguous file, frames back to back
    (Path(tmp) / "record.json").write_text(json.dumps(record))
    rec = json.loads((Path(tmp) / "record.json").read_text())
    from_file = calibrate_dark(raw, white_level=4095, capture_record=rec)
    from_array = calibrate_dark(frames, white_level=4095, declared_bl_dn=64)
    print("file bytes:", raw.stat().st_size, "= frames x height x stride =", L * H * 2 * (W + PAD))
    print("file result equals array result:", from_file["v"] == from_array["v"])
    print("temporal dark variance [DN^2]:", round(from_file["v"]["var_dark_dn2_at_t"], 4))
```

```text
file bytes: 14336 = frames x height x stride = 14336
file result equals array result: True
temporal dark variance [DN^2]: 4.2414
```

填充值 4000 从未进入统计量，`bl_declared` 成为结果中的声明黑电平。下面用每帧一个整数 NPY 文件保存同样的帧，然后给出读取器会拒绝的记录：

```python
import copy, tempfile
from pathlib import Path
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(9))
frames = np.rint(64 + rng.normal(0, 2.0, (4, 32, 48))).astype("<u2")
record = {
    "schema": "noise-capture-record/0.2",
    "format": {"width": 48, "height": 32, "container_bits": 16, "adc_bits": 12,
               "endianness": "little", "alignment": "lsb", "packing": "unpacked",
               "raw_stride_bytes": 96, "adc_lsb_dn": 1, "requant_step_dn": None,
               "white_level": 4095, "bl_declared": 64},
    "frames": [{"file": f"dark_{i}.npy", "frame_index": i, "timestamp_ns": 33_333_333 * i,
                "kind": "dark", "exposure_s_effective": 0.01} for i in range(4)],
}
with tempfile.TemporaryDirectory() as tmp:
    for i in range(4):
        np.save(Path(tmp) / f"dark_{i}.npy", frames[i])       # one integer NPY file per frame
    first = Path(tmp) / "dark_0.npy"
    ok = calibrate_dark(first, white_level=4095, capture_record=record)
    print("per-frame NPY equals array call:",
          ok["v"] == calibrate_dark(frames, white_level=4095, declared_bl_dn=64)["v"])
    for key, value in [("packing", "mipi_raw10"), ("alignment", "msb"), ("endianness", "big"),
                       ("packing", None), ("adc_lsb_dn", 16), ("raw_stride_bytes", 112)]:
        bad = copy.deepcopy(record)
        if value is None:
            del bad["format"][key]                         # packing not declared
        else:
            bad["format"][key] = value
        print(f"{key}={value}:", calibrate_dark(first, white_level=4095, capture_record=bad)["notes"][1])
    bad = copy.deepcopy(record)
    for f in bad["frames"]:
        f["file"] = f["file"].replace(".npy", ".dng")      # a container the reader does not know
    print("DNG file:", calibrate_dark(Path(tmp) / "dark_0.dng", white_level=4095, capture_record=bad)["notes"][1])
```

```text
per-frame NPY equals array call: True
packing=mipi_raw10: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.packing']
alignment=msb: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.alignment']
endianness=big: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.endianness']
packing=None: ['err', 'E_REQUIRED', 'capture_record.format.packing']
adc_lsb_dn=16: ['err', 'E_ADC_STEP_UNSUPPORTED', 'capture_record.format.adc_lsb_dn']
raw_stride_bytes=112: ['err', 'E_SHAPE', 'dark_stack']
DNG file: ['err', 'E_CAPTURE_FORMAT', 'capture_record.frames.file']
```

会被拒绝的情况（错误中给出字段路径）：MIPI 打包或其他任何打包的 RAW、MSB 对齐、大端数据、缺少打包方式声明、原生步长不为一、声明了重新量化、NPY 输入中有行填充、未知的容器或文件类型（这里是 DNG；还包括容器不是 16 位的 `.raw` 文件、浮点或大端 NPY）、文件长度错误、码值超过 `white_level`、缺少必需的记录字段或帧字段、帧序号重复或递减，以及 SHA-256 不匹配。

## 8. 常见错误

| 错误 | 后果 |
|---|---|
| 把声明的黑电平当作实测暗均值 | 忽略了暗电流和钳位偏移；应在亮帧的曝光时间下测量 `dark_mean_dn_at_t` |
| 把固定曝光下的暗噪声报告为读出噪声 | 其中包含 $K^2\mu_It$；读出噪声需要外推到 $t\to0$ |
| 流程 B 的 PTC 中所有曝光时间共用一对暗帧 | 其他各点都会得到错误的 $x$ 和 $u$（04.7） |
| 扣除黑电平后截断到 0 | 均值和方差有偏（04.6 §6） |
| 在每个曝光时间下分别剔除饱和的热像素 | 暗电流斜率出现选择偏差（04.5 §6） |
| 把 `W_ZERO_PILEUP` 当作截断的证据，或把“在阈值内”当作各帧独立的证据 | 两者都只是提示 |
| 把打包的或 MSB 对齐的 RAW 输入读取器 | 会被拒绝；应先解包并如实声明结果 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 使用：§3.1、§4.4、§6.5–§6.6（Eq. (54)）、§7.1、§8、§8.8。

本页的工具、阈值和记录格式都是本项目的工程约定。未测量任何硬件；所有数值均为理论值或仿真值。

---

[← 上一节：04.8 系统增益与转换增益](08_System_Gain_and_Conversion_Gain.md) | [04 传感器噪声](README.md) | [下一节：04.10 平场校准 →](10_Flat_Field_Calibration.md)
