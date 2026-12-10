[English](../../en/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md)

# 04.4 暗信号与暗电流

被遮挡的像素仍然会收集电荷：热激发产生的电子在曝光期间不断积累。本页把暗信号及其噪声建模为曝光时间的函数，给出测量暗电流的两种相互独立的方法以及它们如何检验系统增益，解释为什么最短曝光不等于零曝光，并讨论热像素和温度。本页标题避免使用“热噪声”一词，因为它通常指读出电路的约翰逊噪声（04.3）。

> **学习目标**
>
> - 以 e⁻ 和 DN 为单位，把暗均值和暗方差写成曝光时间的线性函数。
> - 由均值斜率和方差斜率分别估计暗电流，并用二者之比检验 $K$。
> - 区分各个“暗”量：声明的黑电平、$t=0$ 时的基底（pedestal）、$t$ 时的暗均值、$t$ 时的暗方差以及读出噪声。
> - 使用固定的像素集合和独立的缺陷掩模，避免用过时的模型做温度外推。

## 1. 暗信号与暗电流散粒噪声

暗电流 $\mu_I$（e⁻/(pixel·s)）是无光条件下产生的电荷，主要来自热激发和漏电。与光电子一样，暗电子也是被计数的，因此其数目服从泊松分布，方差等于均值。在电子域中（[R1] §3.1，Eq. (29)、(30)）：

$$
\mu_d=\mu_{d.0}+\mu_It,\qquad \sigma_d^2=\sigma_{d.0}^2+\mu_It
\tag{4.15, 4.16}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $t$ | 曝光时间 | s |
| $\mu_{d.0}$, $\sigma_{d.0}^2$ | $t=0$ 时的暗均值和暗方差 | e⁻, e⁻² |
| $\mu_I$ | 暗电流 | e⁻/(pixel·s) |

以 DN 表示：$\mu_{y.\text{dark}}(t)=\mu_{y.\text{dark}}(0)+K\mu_It$，$\sigma^2_{y.\text{dark}}(t)=\sigma^2_{y.\text{dark}}(0)+K^2\mu_It$。(4.16) 的第二项是**暗电流散粒噪声**。正因如此，在曝光 $t$ 下测得的时间暗噪声大于读出噪声（04.3）。

**示例（理论）。** $K=0.5$ DN/e⁻，$\mu_I=60$ e⁻/s，$t=0$ 时的暗方差为 4 DN²（读出噪声 $\sigma_{d.0}^2=(4-1/12)/0.25=15.67$ e⁻²）。暗均值以 30 DN/s 的速率上升，暗方差以 15 DN²/s 的速率上升。暗电流散粒噪声在 $t=15.67/60=0.26$ s 时与读出噪声相等。

## 2. 暗电流的两种估计

用直线分别拟合在多个曝光时间下测得的暗均值和暗时间方差。均值斜率为 $S_\mu=K\mu_I$（DN/s），方差斜率为 $S_\sigma=K^2\mu_I$（DN²/s）。因此

- 均值法：$\mu_I=S_\mu/K$；
- 方差法：$\mu_I=S_\sigma/K^2$；
- 一致性检验：$S_\sigma/S_\mu=K$，这是只用暗帧对 PTC 增益进行的独立检验。

该比值只在 $S_\mu\ne0$ 时有定义。如果有暗电流均值补偿或光学黑钳位，即使存在暗电流，均值斜率也可能接近 0；均值斜率为零**并不能**证明暗电流为零。此时 EMVA 1288 只允许使用方差法（[R1] §3.1、§7.1），而且该方法仍假设补偿不改变时间方差。当 $|S_\mu|$ 小于三倍标准误差时，工具对均值法和比值返回 `null`，并给出 `E_MEAN_SLOPE_UNRESOLVED`。

```python
from sensor_noise.dark_calibration import fit_dark_current

ts = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
plain = [dict(t_s=t, mean_dn=64 + 30 * t, var_dn2=4 + 15 * t) for t in ts]
clamped = [dict(t_s=t, mean_dn=64.0, var_dn2=4 + 15 * t) for t in ts]   # mean held by a clamp
for name, series in (("no clamp", plain), ("clamped mean", clamped)):
    r = fit_dark_current(series, 0.5)
    v = r["v"]
    print(name)
    for key in ("pedestal_t0_dn", "var_dark_dn2_t0", "read_noise_e_t0", "dark_current_e_per_s_var",
                "dark_current_e_per_s_mean", "slope_ratio"):
        print(f"  {key:26s} {v[key]}")
    print("  notes", r["notes"])
```

```text
no clamp
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  60.0
  slope_ratio                0.5
  notes []
clamped mean
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  None
  slope_ratio                None
  notes [['err', 'E_MEAN_SLOPE_UNRESOLVED', 'slope_ratio']]
```

（理论，精确的输入序列。）两种方法都得到 60 e⁻/s，比值 $15/30=0.5$ 等于 $K$。均值被钳位时只剩方差法可用。如果两个斜率都可分辨但互不一致，可能的原因有长曝光期间的自发热、改写了方差的补偿，或暗信号不服从泊松分布；工具会发出警告，但不对该比值做物理解释。

## 3. 四个“暗”量

| 字段 | 含义 | 获取方式 |
|---|---|---|
| `declared_bl_dn` | 来自元数据或寄存器的黑电平 | 读取，而非测量 |
| `pedestal_t0_dn` | $\mu_{y.\text{dark}}(0)$，零曝光时的暗均值 | 把暗均值线性外推到 $t=0$ |
| `dark_mean_dn_at_t` | 与亮帧相同曝光下的暗均值 | 实测暗帧对 |
| `var_dark_dn2_at_t` / `read_noise_e_t0` | 各 $t$ 下的时间暗方差；由外推到 $t=0$ 并应用 (4.13) 得到的读出噪声 | 先测量，再外推 |

它们不能相互替代。**最短曝光不等于零曝光。** 取第 1 节的示例，$t_\text{min}=0.1$ s 时，$t_\text{min}$ 下的暗均值比基底高 3 DN，暗方差比其 $t=0$ 值高 1.5 DN²：

```python
from sensor_noise.temporal_statistics import dark_from_variance

K, mu_I, t_min = 0.5, 60.0, 0.1               # DN/e-, e-/s, s
v_t0 = 4.0                                     # dark variance at t = 0, DN^2
v_tmin = v_t0 + K**2 * mu_I * t_min            # adds dark-current shot noise, 1.5 DN^2
for name, v in (("at t_min = 0.1 s", v_tmin), ("extrapolated to t = 0", v_t0)):
    r = dark_from_variance(v, K)["v"]
    print(f"{name:22s} var {v:4.2f} DN^2 -> {r['sigma_d_e']:.4f} e- ({r['status']})")
```

```text
at t_min = 0.1 s       var 5.50 DN^2 -> 4.6547 e- (measured)
extrapolated to t = 0  var 4.00 DN^2 -> 3.9581 e- (measured)
```

（理论。）4.6547 e⁻ 是 0.1 s 时的时间暗噪声；只有 3.9581 e⁻ 才是读出噪声。出于同样的原因，变化曝光的 PTC 在每个曝光时间都需要各自匹配的暗帧对；不能把最短曝光的暗帧重复用于所有曝光（04.7）。

## 4. 固定像素集合与热像素

有些像素的暗电流高得多（热像素）。EMVA 1288 没有给出通用阈值；它用对数直方图和累积直方图描述缺陷，并把阈值留给具体应用来确定（[R1] §4.4）。

**所有曝光时间使用同一个固定的像素集合。** 如果在每个 $t$ 下分别剔除已达到白电平的热像素，像素总体就会改变，斜率也会产生偏差。**示例（理论）：** 两个数量相等的像素组，暗斜率分别为 30 和 300 DN/s，在 $t=0,0.5,\dots,2.5$ s 中最长曝光处，第二组在 $W=800$ 处被截断。只在该曝光下剔除被截断的像素，得到的均值斜率为 $480/7\approx68.6$ DN/s；在所有曝光下都排除第二组的固定掩模则给出正确的 30 DN/s。当长曝光出现截断时，应报告有效曝光范围，而不是剔除像素。

**项目规则。** 缺陷掩模来自一个**独立的训练图像栈**，而不是被分析的帧。当像素的图像栈均值超过中位数 `hot_k` 倍 $s=\max(1.4826\,\mathrm{MAD},\Delta/\sqrt{12})$ 以上时，暗帧工具将其标记为热像素，默认 `hot_k = 5`。一个含三个热像素的仿真示例：

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

def dark_stack(seed, frames=16, size=64):
    rng = np.random.Generator(np.random.PCG64(seed))
    offset = np.full((size, size), 64.0)
    offset[[5, 20, 40], [7, 33, 50]] += 40.0             # three hot pixels (same sites in every capture)
    noisy = offset + rng.normal(0.0, 2.0, (frames, size, size))
    return np.floor(noisy + 0.5).astype(np.uint16)       # integer RAW codes

train = calibrate_dark(dark_stack(10), white_level=4095, K_dn_per_e=0.5, array_output=True)
mask = train["v"]["hot_mask"]
print("training stack: hot pixels", train["v"]["hot_pixel_count"],
      " threshold", round(train["v"]["hot_threshold_dn"], 2), "DN")

r = calibrate_dark(dark_stack(11), white_level=4095, K_dn_per_e=0.5, defect_mask=mask)["v"]
print(f"analysis stack: mean {r['dark_mean_dn_at_t']:.3f} DN, "
      f"temporal variance {r['var_dark_dn2_at_t']:.3f} DN^2, read_noise_e_t0 {r['read_noise_e_t0']}")
```

```text
training stack: hot pixels 3  threshold 66.32 DN
analysis stack: mean 63.997 DN, temporal variance 4.095 DN^2, read_noise_e_t0 None
```

（仿真。）由训练图像栈得到的掩模被应用到第二个相互独立的图像栈上。其时间方差接近 $4+1/12=4.083$ DN²（连续噪声加舍入）。`read_noise_e_t0` 为 `None`：单一曝光时间无法给出 $t\to0$ 的值；为此暗帧工具需要一组曝光序列（04.9）。每个统计量都应同时报告使用和不使用掩模的结果，以免任何数据被悄然剔除。

暗电流非均匀性（DCNU）不在 EMVA 1288 的范围之内（[R1] §4）。本项目只把 DSNU 随曝光时间的增长作为工程指标报告，并标注为非 EMVA（04.5）。

## 5. 温度

EMVA 1288 的早期版本把暗电流建模为每升高 $T_d$ 开尔文就翻一倍：

$$
\mu_I=\mu_{I.\text{ref}}\,2^{(T-T_\text{ref})/T_d}
\tag{4.17}
$$

[R1] §3.2（Eq. (31)）指出，许多现代 CMOS 传感器已不再表现出这种简单的指数增长，Release 4.0 只报告测量数据（[R1] App. E.1，第 2 项）。此处给出 (4.17) 仅作为历史模型；不要用它把暗电流外推到另一个温度。“每 6–8 °C 翻一倍”之类的经验法则因传感器而异，必须实测。

## 6. 测量要点

完整的暗帧规程见 04.9；这里重要的几点：

1. 不透光的装置；在最长曝光下检查漏光。
2. 在第一帧之前达到热平衡（[R1] §6.5）；每一帧都记录温度。
3. 至少六个等间隔的曝光时间，最长的取制造商推荐的最大值（[R1] §7.1）。若研究温度依赖性，至少取六个等间隔的温度（[R1] §7.2）。
4. **项目规则：** 以交错顺序采集各曝光时间（例如 $t_1,t_6,t_2,t_5,\dots$），使自发热不会随 $t$ 一起增长。
5. 在每个 $t$ 下，用一个暗帧对得到时间方差，用一个更长的图像栈得到均值和主暗帧；ROI 和掩模固定。
6. 对 $t$ 拟合均值和方差；报告两种暗电流估计及其适用性、基底、$t=0$ 方差和读出噪声、有效曝光范围；即使暗电流不显著，也要报告其数值及一个标准差（[R1] §7.1）。

## 7. 常见错误

| 错误 | 正确做法 |
|---|---|
| 把最短曝光的暗帧当作零曝光 | 外推到 $t=0$ |
| 由平坦的暗均值得出“没有暗电流” | 检查是否存在钳位或补偿；使用方差法 |
| 在每个 $t$ 下分别剔除饱和的热像素 | 使用来自独立训练图像栈的同一个固定掩模 |
| 用温度倍增规则外推 | 在工作温度下实测 |
| 把暗电流噪声称为“热噪声” | 暗电流散粒噪声服从泊松分布；热（约翰逊）噪声属于读出链路 |

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 引用：§3.1 Eq. (29)、(30)；§3.2 Eq. (31)；§4；§4.4；§6.5；§7.1；§7.2；App. E.1。

---

[← 上一节：04.3 读出噪声与量化噪声](03_Read_and_Quantization_Noise.md) | [04 传感器噪声](README.md) | [下一节：04.5 FPN、DSNU 与 PRNU →](05_FPN_DSNU_PRNU.md)
