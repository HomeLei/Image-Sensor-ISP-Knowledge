[English](../../en/01_Optics/12_Lens_Sensor_Matching.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/12_Lens_Sensor_Matching.md)

# 01.12 镜头与传感器匹配

为传感器选择镜头（或为镜头选择传感器）意味着检查一组条件，这些条件在前面各页中已逐一推导：像圈是否覆盖有效感光区，视场角是否合适，光学与采样之间是什么关系，CRA 曲线是否一致，焦深是否大于装配公差，以及有多少光到达光轴。本页把它们汇总成一张检查表。本页不引入新的物理内容，并且有意**不给出总体的通过/不通过结论**：各项阈值来自镜头和传感器厂商以及产品需求。

> **学习目标**
>
> - 使用每项匹配检查所需的公式和输入来完成检查。
> - 正确解读五种状态 `ok`、`warn`、`info`、`partial` 和 `n/a`。
> - 解释为什么检查表没有单一的总体结论。

## 1. 检查表

| 检查项 | 公式 | 必需输入（否则为 `n/a`） | 状态 |
|---|---|---|---|
| 像圈 | $\varnothing_\text{req}=D+2(\lvert\vec e\rvert+\delta_\text{dec})$ | 有效感光区（01.2）、`image_circle_mm`、`sensor_offset_mm`、`decenter_tol_mm` | 若 $\varnothing_\text{IC}\ge\varnothing_\text{req}$ 则为 `ok`，否则为 `warn` |
| 视场角 | (1.3)/(1.4) | `f_mm`、有效感光区、可选目标值 | 与目标值比较，否则为 `info` |
| 采样 | $Q$ (1.24) | `lambda_nm`、`pitch_um`、$N_w$ | `info`；标签、风险标志和警告与 Tool C 相同 |
| 奈奎斯特频率处的 MTF | (1.19) × (1.20) 在 $\nu_N$ 处 | 与采样相同 | `info`，理想参考 |
| CRA | (1.29) 及 01.10 中的规则 | 两张 CRA 表及其 x 轴 | `ok` / `warn` / `info` / `partial` / `n/a` |
| cos⁴ 参考 | (1.27) 在镜头 CRA 处 | 镜头 CRA 表 | `info`，“理想参考” |
| 对焦 | 半宽 $N_wc$ (1.15) | `coc_um`、$N_w$（或 $N$、`s_mm`、`pupil_mag`）、`focus_tolerance_halfwidth_um` | 若公差 ≤ $N_wc$ 则为 `ok`，否则为 `warn` |
| 轴上像面照度 | $\tau/N_w^2$ (1.10)/(1.11) | `tau`、$N_w$ | `info`；只能在相同的 F 数定义下比较 |

**像圈。** $D$ 是有效感光区对角线，$\lvert\vec e\rvert$ 是有效感光区中心相对光轴的偏移，$\delta_\text{dec}$ 是径向装配偏心公差。该公式是一个充分的几何条件：适用于以光轴为中心的圆形像圈，并叠加了最坏情况下的径向偏移。厂商如何定义像圈（按 RI 阈值、MTF 阈值或机械方式）各不相同（**厂商参数**）。有意不覆盖传感器的圆形鱼眼镜头会给出 `warn`，用户可以接受这一结果。

**采样**在设置了合并（binning）时使用合并后的采样间距。其标签和 `aliasing_possible` 完全遵循 01.7；适用范围（理想单色、单色正方形点阵、主轴）在这里同样适用。

**对焦**把**半宽**公差与半焦深 $N_wc$ 进行比较；相等视为满足。

## 2. 状态

| 状态 | 含义 | 是否算通过？ |
|---|---|---|
| `ok` | 该项有判据，并且在整个所需范围内满足 | 仅对本行而言 |
| `warn` | 该项有判据，但不满足 | 否 |
| `info` | 有数值但没有判据（无公差，或是理想参考） | 不做判断 |
| `partial` | 在公差之内，但只比较了所需范围的一部分 | **否** |
| `n/a` | 缺少必需输入，或数据不可比较 | 不做判断 |

- `overall_pass` 始终为 `null`。计算器从不把各行合并为单一结论、评分或通过率，因为每个阈值都来自厂商或产品需求，也因为缺失或部分覆盖的行不能显示为通过。
- 没有公差、没有公共覆盖范围、只有中心数据或缺少输入时，任何一行都不可能是 `ok`，也不存在任何能表示“整个视场都通过”的结果。
- 状态为 `n/a` 的行会连同原因和 `I_MISSING_INPUT`（或方位说明）一起列出，使缺失的数据清晰可见。

```mermaid
flowchart TD
  S["Lens and sensor data"] --> I{"Required inputs<br/>for this row?"}
  I -- "no" --> NA["n/a<br/>(reason shown)"]
  I -- "yes" --> C{"Comparable?<br/>(azimuth, common range)"}
  C -- "no" --> NA
  C -- "yes" --> T{"Criterion or<br/>tolerance given?"}
  T -- "no" --> INFO["info<br/>(value only)"]
  T -- "yes" --> M{"Met over the<br/>compared range?"}
  M -- "no" --> W["warn"]
  M -- "yes" --> F{"Whole required<br/>range covered?"}
  F -- "yes" --> OK["ok"]
  F -- "no" --> P["partial<br/>(not a pass)"]
  OK --> R["Rows listed separately;<br/>no overall verdict"]
  W --> R
  P --> R
  INFO --> R
  NA --> R
```

*图 1-22. 概念。检查表中单行的状态逻辑。各行从不合并为一个总体的通过结论。*

## 3. 工程示例

**EX-11，理论。** 4000 × 3000、1 µm，$f=2$ mm，$N_w=2$，550 nm，目标水平视场角 90°，像圈 6 mm、偏心公差 0.5 mm，$\tau=0.9$，弥散圆 2 µm、对焦公差 ±5 µm，以及 01.10 中的 CRA 表、公差 2°：

```python
# Run from examples/python
from optics import calculate

lens = [[0.0, 0.0], [0.2, 10.0], [0.4, 18.0], [0.6, 25.0], [0.8, 30.0], [1.0, 33.0]]
sensor = [[0.0, 0.0], [0.2, 8.0], [0.4, 16.0], [0.6, 24.0], [0.8, 30.0], [1.0, 34.0]]
r = calculate("matching", {
    "n_x": 4000, "n_y": 3000, "pitch_um": 1.0, "f_mm": 2.0, "N_w": 2, "lambda_nm": 550,
    "target_hfov_deg": 90, "image_circle_mm": 6.0, "decenter_tol_mm": 0.5, "tau": 0.9,
    "coc_um": 2, "focus_tolerance_halfwidth_um": 5,
    "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5, "lens_cra_table": lens,
    "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5, "sensor_cra_table": sensor,
    "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True, "cra_tol_deg": 2.0})
for row in r["v"]["checklist"]:
    print(f"{row['item']:16s} {row['status']:8s} {row['reason']:16s} {row['value']}")
print("overall_pass:", r["v"]["overall_pass"])
print(sorted({n[1] for n in r["notes"]}))
```

输出：

```text
image_circle     ok       ok               {'required_mm': 6.0, 'supplied_mm': 6.0}
fov              ok       ok               {'hfov_deg': 90.0}
sampling         info     info             {'Q': 1.1, 'nyquist_over_cutoff': 0.55, 'aliasing_possible': True, 'regime': 'Q<2'}
mtf_at_nyquist   info     info             {'diff': 0.3368301287489333, 'pix': 0.6366197723675815, 'product': 0.2144327198906891}
cra              ok       within tolerance {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full', 'within_tolerance': True, 'covered_from_mm': 0, 'covered_to_mm': 2.5}
cos4_reference   info     ideal reference  {'samples': [[0, 1.0], [0.5, 0.9406018657828263], [1.0, 0.818135621484342], [1.5, 0.6746877826349033], [2.0, 0.5625000000000001], [2.5, 0.49472699574304285]]}
focus            warn     warn             {'half_width_um': 4.0, 'total_width_um': 8.0}
axial_irradiance info     info             {'relative': 0.225}
overall_pass: None
['I_MISSING_INPUT', 'W_ALIASING_POSSIBLE', 'W_MODEL_IDEAL']
```

结果解读：

- 像圈需要 $5+2(0+0.5)=6$ mm，而提供的恰好是 6 mm：相等时为 `ok`。`I_MISSING_INPUT` 提示 `sensor_offset_mm` 未给出，按 0 处理。
- 水平视场角满足 90° 的目标。
- $Q=1.1$：在理想模型中光学通带延伸到奈奎斯特频率之外，因此附加了 `W_ALIASING_POSSIBLE`。这是提示信息，而不是失败；它对产品意味着什么取决于场景、CFA 和处理流程（01.7）。
- CRA 差值在整个半径上恰好达到 2° 公差：`ok`。
- 半焦深 $N_wc=4$ µm 小于 ±5 µm 的装配公差：`warn`。
- cos⁴ 行是理想参考（在 30° 镜头 CRA 处为 56.25 %），而不是预测的 RI。
- `overall_pass` 为 `None`：一个 `warn`、若干 `info` 行，没有总体结论。

## 计算器 {#calculator}

Tool F 计算检查表。每一行显示其数值、判据、状态和原因；CRA 行还显示公共像高、方位处理方式、覆盖范围、最大差值和公差判定结果。`partial` 和 `n/a` 按原样显示，从不显示为通过，也没有总体评分。

<div class="timing-calc optics-calc" data-optics-calculator="matching" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 4. 常见错误

| 错误 | 纠正 |
|---|---|
| 把检查表概括为“通过” | 每一行各自独立；阈值来自厂商和需求 |
| 把 `partial` 算作通过 | 该范围的一部分没有被比较 |
| 省略缺少数据的行 | 以 `n/a` 显示并给出原因 |
| 把 cos⁴ 行当作预期的角落亮度 | 它是理想参考；应使用厂商的 RI |
| 在像圈检查中忽略传感器偏移 | 偏移和偏心都会增大所需直径 |
| 用总对焦公差与半宽比较 | 半宽与半宽比较 |

## 参考资料

所有检查都是 01.2–01.11 各页中模型的应用；参见那些页面的参考资料。状态规则以及不给出总体结论的做法是本项目的约定。

---

[← 上一节：01.11 光谱响应与滤光片](11_Spectral_Response_and_Filters.md) | [目录](README.md) | [下一节：02 图像传感器 →](../02_Image_Sensor/README.md)
