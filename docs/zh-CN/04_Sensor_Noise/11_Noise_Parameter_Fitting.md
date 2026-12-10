[English](../../en/04_Sensor_Noise/11_Noise_Parameter_Fitting.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/11_Noise_Parameter_Fitting.md)

# 04.11 噪声参数拟合

光子转移曲线（04.7）的质量取决于输入它的数据点和由它得出的回归。本节讨论规程 C（把亮帧对和暗帧对转换为 PTC 点）、把这些点交给规程 F 的 `ptc-points/1.0` 文档，以及拟合本身：EMVA 拟合范围、OLS 与两遍 WLS、本项目的 x 误差门限、线性检查、不确定度、两种 PTC 流程的暗噪声输出，以及四个 Bayer 通道。

> **学习目标**
>
> - 由匹配的亮帧对和暗帧对构造 PTC 点，并以 `ptc-points/1.0` 文档的形式不经转换地交给拟合。
> - 应用 EMVA 的 0–70 % 拟合范围、饱和与采集质量排除规则，以及 1 % 的 x 误差门限（项目规则）。
> - 在 OLS 和两遍 WLS 之间做出选择，并了解工具何时回退、何时标准误差为 N/A。
> - 区分固定曝光下的时间暗噪声（流程 A）和外推到 $t\to0$ 的读出噪声（流程 B），并且永远不从截距得出读出噪声。
> - 用正确的 CFA 相位分别拟合 R、Gr、Gb 和 B。

## 1. 从采集到 PTC 点（规程 C）

EMVA 的光子转移关系 [R1, §2.4, Eq. (15), p.10] 把时间方差与均值联系起来：

$$
\sigma_y^2=\underbrace{K^2\sigma_d^2+\sigma_q^2}_{\text{offset}}+\underbrace{K}_{\text{slope}}\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.35}
$$

每个点 $i$ 由一对亮帧加一对暗帧组成，两者具有**相同的曝光时间和设置**。均值用 EMVA Eq. (16)，时间方差用 Eq. (18) 的两帧差分 [R1, §2.5, p.10]（04.7）。由此，该点记录 RAW 亮场均值 $\mu_{L,i}$、RAW 暗场均值 $\mu_{D,i}$、亮场和暗场时间方差 $v_{L,i}$ 与 $v_{D,i}$，并导出

$$
x_i=\mu_{L,i}-\mu_{D,i},\qquad u_i=v_{L,i}-v_{D,i},\qquad E[u_i]=K\,x_i,\quad E[\text{intercept}]=0
\tag{4.35a}
$$

扣除暗场**均值**可去除黑电平和平均暗信号；扣除暗场**方差**可去除读出噪声、量化噪声和暗电流散粒噪声。两者都需要匹配的暗帧对。

| 流程 | 变化的量 | 暗帧对 |
|---|---|---|
| A，`A_fixed_exposure` | 辐照度，曝光时间固定 | 至少一对；建议每隔几步重复采集一次，以监视漂移 |
| B，`B_fixed_irradiance` | 曝光时间，辐照度固定（EMVA §6.5，方法 I） | **每个曝光时间**一对匹配的暗帧 [R1, §6.5, p.21]；不得用最短曝光的暗帧对代替其他暗帧对 |

EMVA 要求至少 50 个曝光步（生产测试可用 9 个），每步两帧 [R1, §6.5, p.21]。本项目的回归测试至少使用 12 个步，不作任何规范性声明；三个具有代表性、$L\ge32$ 帧的步用于帧相关性筛查（04.9）。

## 2. 交接文档 `ptc-points/1.0`

`ptc_points_from_stacks`（规程 C）**输出**、`fit_ptc`（规程 F）**输入**的是同一个文档，中间没有任何适配器。它的 JSON Schema（draft 2020-12）是 [`ptc-points.schema.json`](../../../examples/python/sensor_noise/ptc-points.schema.json)。

| 层级 | 字段 |
|---|---|
| 顶层 | `schema` = `"ptc-points/1.0"`，`domain` = `"raw"`，`adc_lsb_dn` = 1，`white_level`，`ptc_flow`，`points`，可选的 `saturation_reference` {`mean_light`、`dark_mean`、取值在 0.001–0.002 的 `frac_at_white`} |
| 点 | `point_id`，`exposure_s`（有效值），`n_pixels`，可选的 `n_pixels_dark`，`mean_light`，`light_temporal_variance`（已除以 2），`dark_mean`，`dark_temporal_variance`，`dark_pair_id`，`black_level`（仅用于工程约定 B），`frac_at_white`，`frac_at_zero`，`flags` |

所有均值都是**包含黑电平的 RAW 码值**。已经扣除黑电平的数据会被拒绝，因此黑电平不会被扣除两次。Schema 规定结构和类型。有些规则依赖于其他字段，由工具在运行时检查：

- 均值位于所声明白电平的 $[0,W]$ 内；方差不为负（`E_NEGATIVE_VARIANCE`）；
- 暗场均值、暗场方差和 `dark_pair_id` 要么同时存在，要么同时缺失（只有工程约定 B 允许缺失，否则为 `E_NO_MATCHED_DARK`）；
- 共享同一 `dark_pair_id` 的点必须具有相同的暗场字段（`E_DARK_GROUP_INCONSISTENT`）；在流程 B 中，一个暗帧组不能在不同曝光时间之间复用；
- 流程 A 要求所有点使用同一个曝光时间（`E_CONVENTION_REQUIRES_FIXED_T`）；
- 未知的标记会被拒绝；没有标记并不能证明噪声是白噪声。

## 3. 拟合范围、排除与线性

![图 4-5. PTC 拟合范围](../../../assets/04_Sensor_Noise/fig4-5_ptc_fit_range.svg)

*图 4-5. PTC 拟合范围。仿真。合成 RAW 帧对（64 × 64 像素，每点两帧，K = 0.5 DN/e⁻，量化前 b = 4 DN²，黑电平 64，W = 4095）扣除暗场后的时间方差随净均值（DN）的变化：参与拟合的点、超出净饱和 70 % 而被排除的点、OLS 拟合直线，以及按 0.1–0.2 % 规则找到的饱和电平。由 `examples/python/sensor_noise_figures.py` 生成。*

**EMVA 拟合范围。** 增益回归使用从最小值到饱和 70 % 的点，$0\le x_i\le0.7(\mu_{y.\text{sat}}-\mu_{y.\text{dark}})$，偏置和斜率均为未知量 [R1, §6.6, Eq. (50), p.23]。饱和是指 0.1–0.2 % 的像素达到最大值时的均值 [R1, §6.6, p.23]。工具从 `mu_sat_dn` 取净饱和值，否则从 `saturation_reference` 取，再否则取第一个 `frac_at_white` 位于 0.001–0.002 的点；三者都没有时拒绝拟合。Eq. (50) 写的是净均值，但其后的正文说的是原始亮场均值；只有在暗场均值恒定时两者才给出相同的斜率。本项目始终使用净均值 $x_i$。

**排除（项目规则）。** 在以下情况下，点保留在输出中，但不参与拟合：

- $x_i$ 位于拟合范围之外（`fit_range`）；
- 亮帧中超过 0.2 % 的像素等于 $W$，或带有 `illumination_drift` 或 `saturated` 标记（`capture_quality`）；
- 未通过 x 误差门限（`x_error`，见下文）。

不做质量排除的结果以 `unexcluded` 报告，以便看出排除的影响。

**x 误差门限（项目规则）。** 在亮帧对与暗帧对相互独立、各帧相互独立、像素为白噪声且方差相等的条件下，$\mathrm{SE}(x_i)^2\approx v_{L,i}/(2n_{L,i})+v_{D,i}/(2n_{D,i})$。$x_i\le0$ 或 $\mathrm{SE}(x_i)/x_i>1\,\%$ 的点以 `W_X_ERROR` 排除；恰好为 1 % 的点保留。条件未经确认时，SE 为 N/A，正值点标记为 `unverified`；它仍参与工程点估计，但并不声称通过了门限。1 % 的限值是本项目的工程选择，不是 EMVA 的要求。

**线性检查。** EMVA 要求 0–70 % 范围内局部斜率的平均相对偏差低于 3 %，并用三次 B 样条计算局部斜率 [R1, Eq. (51), p.23–24]；正文说的是“平均”，而印出的公式中没有 $1/n$，本项目按含 $1/n$ 来理解。本工具改用相邻点之差（`linearity_dev_simplified`，超过 3 % 时给出 `W_NONLINEAR`）。这一简化检查不是 EMVA 的检查，也与 EMVA §6.9 中 5–95 % 的响应线性检验不同。小 ROI 的两帧方差使局部斜率波动较大，因此即使数据来自严格线性的模型，这一简化检查也可能给出 `W_NONLINEAR`；合成工作流 `examples/python/sensor_noise_workflow.py`（每点 96×96 像素）就出现了这种情况。3 % 阈值不因此改变。

弯曲的 PTC 也会体现在截距上。当 $x=[100,400,900,1600]$、$u=0.5x+4+10^{-4}x^2$ 时，`fit_ptc` 返回斜率 0.6733、截距 −37.44 DN²、简化偏差 12.04 %，以及 `W_NONLINEAR` 和 `W_NEGATIVE_INTERCEPT`（理论）。负截距是模型错误的征兆，而不是负的噪声。

## 4. OLS 与两遍 WLS

**OLS** 是基准方法。每个 $u_i$ 的方差大致随 $v_{L,i}^2$ 增长，因此 `method="wls_model"` 提供一种代入式（plug-in）WLS 点估计：

1. 在增益拟合所用的**互不相同**的暗帧组上合并暗场方差：

    $$
    \bar v_D=\frac{\sum_g(n_{D,g}-1)v_{D,g}}{\sum_g(n_{D,g}-1)}
    $$

    被多个点复用的暗帧对只计一次。
2. 从 OLS 出发，预测 $\hat v_{L,i}=\hat Kx_i+\hat c+\bar v_D$，并令 $w_i^{-1}=2\hat v_{L,i}^2/n_{L,i}+2\bar v_D^2/n_{D,i}$。
3. 重新拟合，再重复一次（共两遍）。

在以下情况下，工具会回退到 OLS，给出 `W_WLS_FALLBACK` 及原因：暗帧组不完整或白噪声未经确认（`dark_or_white_noise_unconfirmed`），工程仿射拟合（`engineering_affine`），或预测方差不为正（`nonpositive_prediction`）。合并的暗场方差只是近似的工作权重，尤其是在暗场方差随曝光时间变化时。未实现 GLS 和 bootstrap。

## 5. 不确定度：仅在声明的条件下给出

在亮帧对与暗帧对相互独立、像素相互独立且噪声接近高斯分布的条件下，$\operatorname{Var}(u_i)\approx2v_{L,i}^2/n_{L,i}+2v_{D,i}^2/n_{D,i}$（EMVA Eq. (19) 的方差形式）。共享的暗帧对会使各 $u_i$ 相关。因此系数协方差采用三明治形式：

$$
\begin{aligned}&(X^\top WX)^{-1}X^\top W\operatorname{Cov}(\mathbf u)\\&\quad WX(X^\top WX)^{-1}\end{aligned}
$$

其中

$$
\begin{aligned}\operatorname{Cov}(\mathbf u)&=\operatorname{diag}(\operatorname{Var}v_{L,i})\\&\quad+\sum_g\operatorname{Var}(v_{D,g})\mathbf 1_g\mathbf 1_g^\top\end{aligned}
$$

只有一个暗帧组时，它只增加截距的方差；有多个暗帧组时，斜率也会受影响。

只有当 `noise_whiteness_confirmed=True`、每个点都有像素计数、暗场字段和 `dark_pair_id`，并且没有任何点带有 `frame_correlation`、`row_noise`、`column_noise` 或 `spatial_correlation` 时，才给出 `K_se`、`K_ci95`（±1.96 SE）、`resid_intercept_se` 和每个点的 SE。否则它们为 `null`（N/A），`ci_kind` 也为 `null`。该标志表示亮帧对与暗帧对相互独立、每对中的两帧相互独立，且像素在空间上是方差相等的白噪声；工具无法替你检验这一点。

## 6. 暗噪声：流程 A 与流程 B

两种流程给出不同的暗场量，而且都不来自截距。

| 输出 | 流程 A（固定曝光） | 流程 B（固定辐照度） |
|---|---|---|
| `var_dark_dn2` | 该曝光时间下合并的实测暗场方差 | 每个点一个值 |
| `temporal_dark_noise_e_at_t` | 该曝光时间下的 $\sqrt{v_D-\sigma_q^2}/K$；包含暗电流散粒噪声 | `null` |
| `var_dark_dn2_t0` | `null` | 暗场方差线性外推到 $t\to0$ 的值；需要**至少 3 个**不同的曝光时间，且斜率和截距均非负，否则为 `null` 并给出 `E_DARK_EXTRAPOLATION_FAILED` |
| `read_noise_e` | `null`（`not_available`） | $\sqrt{v_D(0)-\sigma_q^2}/K$ |

两者都使用 EMVA Eq. (53) 及实际的 `quant_var_dn2`（默认 1/12）。在原生 ADC 步长和默认量化方差下，$0\le v_D<0.24$ DN² 只能给出上界 $0.40/K$（EMVA Eq. (54)；状态 `upper_bound`，`W_LOW_DARK_NOISE`）；采用其他量化方差时，若 $v_D$ 低于该量化方差，该值为 N/A。`input_referred_total_floor_e` $=\sqrt{v_D}/K$ 包含量化噪声，不是 $\sigma_d$。

**截距不是读出噪声。** 扣除暗场后，截距的期望为 0。把它代入 $\sqrt{(\text{intercept}-\sigma_q^2)}/K$ 就要对 −1/12 开平方。工具把它报告为 `resid_intercept_dn2`，作为黑电平或暗场不匹配以及非线性的诊断量。负截距给出 `W_NEGATIVE_INTERCEPT`（有 SE 时仅在低于 −1.96 SE 时给出；SE 为 N/A 时任何负值都给出），而不给出任何物理界限。

**工程仿射拟合。** `fit_rule="engineering_affine"` 把 $v_L$ 对 $x$（约定 A，仅限固定曝光）或对 $x^B=\text{mean\_light}-\text{black\_level}$（约定 B，零曝光基底）进行拟合，返回 `a_dn` 和 `b_affine_dn2`。它不是 EMVA 结果；其 `b_affine_dn2` 是供 04.13 中 `linear_float` 合成使用的实测数字域 $b$。

用汇总点形式可以在精确的模型数值上展示这些输出和门限（$v_L=0.5x+v_D$，理论）：

```python
from sensor_noise.ptc_fitting import fit_ptc

def doc(rows, nd=65536, vd=4.0):               # rows: (net x, n_pixels), v_L = 0.5 x + v_D
    pts = [dict(point_id=f"P{i}", exposure_s=0.01, n_pixels=n, n_pixels_dark=nd,
                mean_light=64.0 + x, light_temporal_variance=0.5 * x + vd, dark_mean=64.0,
                dark_temporal_variance=vd, dark_pair_id="D0", frac_at_white=0.0,
                frac_at_zero=0.0) for i, (x, n) in enumerate(rows)]
    return dict(schema="ptc-points/1.0", domain="raw", adc_lsb_dn=1, white_level=4095,
                ptc_flow="A_fixed_exposure", points=pts)

f = fit_ptc(doc([(100, 65536), (400, 65536), (900, 65536), (1600, 65536)]),
            mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]
print("K = %.4f, intercept = %.4f DN^2, SE(u) at x = 1600: %.4f DN^2"
      % (f["K_dn_per_e"], f["resid_intercept_dn2"], f["u_se_dn2"][3]))
print("temporal dark noise at t: %.4f e- (%s), read_noise_e: %s, floor incl. quantization: %.4f e-"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"],
         f["input_referred_total_floor_e"]))

g = fit_ptc(doc([(99, 44), (100, 44), (101, 44), (0, 44), (-1, 44), (500, 65536), (1000, 65536)],
                nd=32, vd=16.0), mu_sat_dn=3000.0, noise_whiteness_confirmed=True)
print("x gate:", g["v"]["x_gate"])
print("x/SE(x) at 100: %.4f" % (100 / g["v"]["x_se_dn"][1]), " notes:", g["notes"])
```

输出：

```text
K = 0.5000, intercept = 0.0000 DN^2, SE(u) at x = 1600: 4.4416 DN^2
temporal dark noise at t: 3.9581 e- (measured), read_noise_e: None, floor incl. quantization: 4.0000 e-
x gate: ['excluded_x_error', 'used', 'used', 'excluded_x_error', 'excluded_x_error', 'used', 'used']
x/SE(x) at 100: 100.0000  notes: [['warn', 'W_X_ERROR', 'points[0]'], ['warn', 'W_X_ERROR', 'points[3]'], ['warn', 'W_X_ERROR', 'points[4]']]
```

在 $x=100$ 处相对误差恰好为 1 %，该点保留；在 $x=99$ 处为 1.007 %，被排除；$x\le0$ 总是被排除。4 DN² 的暗场方差在该曝光时间下给出 3.9581 e⁻ 的时间暗噪声，而 `read_noise_e` 仍为 `None`，因为这是流程 A。

## 7. Bayer 通道（规程 E）

![图 4-14. Bayer 通道拆分](../../../assets/04_Sensor_Noise/fig4-14_bayer_channels.svg)

*图 4-14. Bayer 通道拆分。概念。RGGB 马赛克拆分为 R、Gr、Gb 和 B 平面；裁剪或翻转会改变 CFA 相位。由 `examples/python/sensor_noise_figures.py` 生成。*

EMVA 要求对重复颜色图案中的每个像素位置分别进行分析 [R1, §6.6, p.24; §6.7, p.25]。R、Gr、Gb 和 B 各自有自己的规程 C 和 F、自己的饱和判定，以及自己的 $K$、$b$、DSNU 和 PRNU。应根据传感器坐标推导 CFA 相位，而不是依据某一个文件头字段：裁掉奇数列会交换列相位，裁掉奇数行会交换行相位，对偶数尺寸的图像做翻转或 180° 旋转会交换其中一个或两个相位（从 RGGB 出发：$x$ 方向裁掉 1 → GRBG，$y$ 方向裁掉 1 → GBRG，旋转 180° → BGGR）。宽度或高度为奇数时，这些规则会改变。ROI 原点保持在偶数坐标上（项目约定），否则工具返回 `E_SHAPE`。

通道之间的一致性检查属于项目规则：在不确定度范围内 $K$ 相等是工程上的预期，而不是保证（取决于器件）；还应查看 Gr/Gb 均值差、各通道的黑电平，以及行或列 DSNU 是否只出现在部分通道中。

## 8. Python 示例

**流程 A，四个通道。** 各帧用 04.13 的 RAW 噪声合成仿真得到（$K=0.5$ DN/e⁻，量化前 $b=4$ DN²，黑电平 64，$W=4095$），256×256 RGGB，五个光照等级，共用一对暗帧。该合成设置的净饱和直接给定为 3000 DN，因此 2500 DN 的点位于 70 % 范围之外。

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

rng = np.random.Generator(np.random.PCG64(11))
def pair(x_dn):                                # two simulated RAW frames, 256 x 256, RGGB
    clean = np.full((256, 256), float(x_dn))
    return np.stack([synthesize(clean, output_mode="raw_quantized", K=0.5,
                                b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                rng=rng)["v"]["raw"] for _ in range(2)])
levels = [100, 400, 900, 1600, 2500]           # net signal in DN; flow A, fixed exposure
light = {f"L{i}": pair(x) for i, x in enumerate(levels)}
dark = {"D0": pair(0)}                         # one matched dark pair, shared by all points
pairing = [{"light": key, "dark": "D0"} for key in light]

for ch in ("R", "Gr", "Gb", "B"):
    doc = ptc_points_from_stacks(light, dark, pairing, exposure_s=0.01, white_level=4095,
                                 cfa="RGGB", channel=ch)          # ptc-points/1.0
    f = fit_ptc(doc, mu_sat_dn=3000.0)["v"]                       # OLS, whiteness unconfirmed
    print(ch, "K = %.4f DN/e-" % f["K_dn_per_e"],
          "intercept = %+.2f DN^2" % f["resid_intercept_dn2"],
          "used", f["n_used"], "excluded", [e["reason"] for e in f["excluded"]])
print("temporal dark noise at t: %.3f e- (%s), read_noise_e: %s"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"]))
print("x gate:", f["x_gate"], " K_se:", f["K_se"])

w = fit_ptc(doc, mu_sat_dn=3000.0, method="wls_model", noise_whiteness_confirmed=True)["v"]
print("B, WLS: K = %.4f, 95 %% interval [%.4f, %.4f], gate %s"
      % (w["K_dn_per_e"], *w["K_ci95"], w["x_gate"][0]))
```

输出（仿真）：

```text
R K = 0.5035 DN/e- intercept = -0.44 DN^2 used 4 excluded ['fit_range']
Gr K = 0.5001 DN/e- intercept = -1.35 DN^2 used 4 excluded ['fit_range']
Gb K = 0.5016 DN/e- intercept = -0.10 DN^2 used 4 excluded ['fit_range']
B K = 0.5021 DN/e- intercept = +0.24 DN^2 used 4 excluded ['fit_range']
temporal dark noise at t: 3.976 e- (measured), read_noise_e: None
x gate: ['unverified', 'unverified', 'unverified', 'unverified', 'unverified']  K_se: None
B, WLS: K = 0.5031, 95 % interval [0.4955, 0.5106], gate used
```

在白噪声性未经确认时，门限状态为 `unverified`，也没有 SE。最后一次拟合声明了白噪声性，这在此处由仿真的构造保证；对于真实采集，它必须来自 04.9 的检查。截距在零附近散布，与 (4.35a) 的预测一致。

**流程 B，通过外推得到读出噪声。** 固定辐照度（3000 e⁻/s），暗电流 60 e⁻/s，五个曝光时间，每个曝光时间一对匹配的暗帧，单个通道：

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

K, I_p, I_d = 0.5, 3000.0, 60.0                # DN/e-, photo and dark e-/s (model values)
times = [0.2, 0.4, 0.6, 0.8, 1.0]              # flow B: fixed irradiance, varying exposure

def flow_b(seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    def pair(x_dn):
        clean = np.full((256, 256), x_dn)
        return np.stack([synthesize(clean, output_mode="raw_quantized", K=K,
                                    b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                    rng=rng)["v"]["raw"] for _ in range(2)])
    light = {f"L{t}": pair(K * (I_p + I_d) * t) for t in times}
    dark = {f"D{t}": pair(K * I_d * t) for t in times}   # one matched dark pair per exposure
    doc = ptc_points_from_stacks(light, dark, [{"light": f"L{t}", "dark": f"D{t}"} for t in times],
                                 exposure_s={f"L{t}": t for t in times}, white_level=4095,
                                 ptc_flow="B_fixed_irradiance")
    return fit_ptc(doc, mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]   # white by construction

for seed in (12, 13):                          # both seeds are shown, see the text below
    f = flow_b(seed)
    print("seed %d: K = %.4f DN/e-, 95 %% interval [%.4f, %.4f]" % (seed, f["K_dn_per_e"], *f["K_ci95"]))
    print("  dark variance per exposure:", [round(v, 2) for v in f["var_dark_dn2"]])
    print("  dark variance extrapolated to t = 0: %.3f DN^2" % f["var_dark_dn2_t0"])
    print("  read noise extrapolated from the dark pairs: %.3f e- (status %s)"
          % (f["read_noise_e"], f["read_noise_status"]))
    print("  temporal_dark_noise_e_at_t:", f["temporal_dark_noise_e_at_t"])
```

输出（仿真）：

```text
seed 12: K = 0.5083 DN/e-, 95 % interval [0.5021, 0.5146]
  dark variance per exposure: [7.12, 10.11, 13.06, 16.09, 19.06]
  dark variance extrapolated to t = 0: 4.129 DN^2
  read noise extrapolated from the dark pairs: 3.957 e- (status measured)
  temporal_dark_noise_e_at_t: None
seed 13: K = 0.5006 DN/e-, 95 % interval [0.4944, 0.5068]
  dark variance per exposure: [7.1, 10.06, 13.1, 16.12, 19.2]
  dark variance extrapolated to t = 0: 4.036 DN^2
  read noise extrapolated from the dark pairs: 3.972 e- (status measured)
  temporal_dark_noise_e_at_t: None
```

示例特意打印两个种子的结果。本例最初只用种子 12 编写；它的 95 % 区间 [0.5021, 0.5146] 没有包含真值 $K=0.5$，之后页面改用区间包含真值的种子 13。只展示种子 13 会掩盖这一选择，因此两组结果都保留。在其成立条件下（白噪声、帧间独立、大样本近似）构造的 95 % 区间，预期在约 5 % 的重复中不包含真值；两个种子无法估计这一覆盖率。模型暗场方差为 $4+1/12+15t$ DN²（实测的数字域方差包含仿真 RAW 的量化噪声），因此 $t=1$ s 时的暗噪声明显大于读出噪声（模型值 4 e⁻）。读出噪声不是 0 s 曝光的直接测量：它由匹配的暗帧对外推到 $t=0$ 得到，状态 `measured` 表示它来自实测暗帧。匹配的暗场扣除使暗电流散粒噪声不进入斜率。

## 9. PTC 拟合计算器

该计算器在浏览器中用与 `fit_ptc` 相同的规则拟合汇总点：EMVA 0–70 % 范围、排除规则、x 误差门限、带回退的 OLS 或两遍 WLS，以及流程 A 和流程 B 的暗噪声输出。它处理的是已经测得或仿真得到的点。它使用点中保存的质量字段（`frac_at_white`、标记），但看不到帧本身，因此无法自行检查采集质量。只有在声明了白噪声且所有分组字段齐全时，才显示标准误差和区间；否则为 N/A。结果是对所输入数值的分析，不是对传感器的测量。

<div class="timing-calc noise-calc" data-noise-calculator="fit_ptc" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 10. 常见错误

| 错误 | 后果 |
|---|---|
| 在流程 B 中拟合 $v_L$ 而不是 $u=v_L-v_D$ | 暗电流散粒噪声进入斜率（$K(1+\mu_I/I_p)$，04.7） |
| 所有曝光时间都使用最短曝光的暗帧对 | 长曝光处的 $x$ 和 $u$ 错误 |
| 从截距读取读出噪声 | 对负数开平方，或得到无意义的值 |
| 把 `temporal_dark_noise_e_at_t` 报告为读出噪声 | 暗电流散粒噪声被算作读出噪声 |
| 输入已扣除黑电平的均值 | 被 schema 拒绝（`domain` 必须为 `raw`） |
| 在 WLS 合并中把复用的暗帧对按每个点各计一次 | 该暗场测量的权重过大 |
| 不检查条件就引用 `K_ci95` | 帧或像素相关时给出虚假的精度 |

## 11. 条件与局限

- 线性相机，单一增益、转换增益模式和位深，$K$ 与信号无关；仅限原生 ADC 步长（`adc_lsb_dn` = 1）。
- 拟合范围是 EMVA 的要求；x 误差门限、0.2 % 的采集质量限值、简化的线性检查以及在 x 轴上使用净均值都是项目规则。
- 标准误差是在所述条件下的代入式近似。此版本没有 GLS、bootstrap 或变量含误差（errors-in-variables）回归。
- 本页所有数值均为理论值或仿真值；没有任何数值来自真实传感器，工具输出也不是 EMVA 1288 结果。

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 对 Eq. (50) 的 x 轴以及 Eq. (51) 中 $1/n$ 的理解，是本项目对一段有歧义文本的解释。

---

[← 上一节：04.10 平场校准](10_Flat_Field_Calibration.md) | [04 传感器噪声](README.md) | [下一节：04.12 信噪比与动态范围 →](12_SNR_and_Dynamic_Range.md)
