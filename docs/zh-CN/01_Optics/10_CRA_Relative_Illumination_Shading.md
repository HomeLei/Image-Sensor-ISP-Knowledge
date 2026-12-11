[English](../../en/01_Optics/10_CRA_Relative_Illumination_Shading.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/10_CRA_Relative_Illumination_Shading.md)

# 01.10 主光线角、相对照度、渐晕与色彩阴影

图像越靠近四角越暗，而且变暗的程度常常因颜色而异。造成这一现象的机制有好几种：斜射光的几何关系（cos⁴ 参考）、光束在镜头内部和镜头前方被截挡（渐晕），以及光以陡峭角度到达时在像素堆叠内部的损失（像素渐晕，由主光线角决定）。本页把这些机制区分开，定义主光线角（CRA），并说明如何比较镜头和传感器的 CRA 表。ISP 中的镜头阴影校正在第 07 章和第 11 章中讨论。

> **学习目标**
>
> - 区分像方 CRA 与物方视场角。
> - 把 cos⁴ 定律作为带有明确假设的理想参考来使用，而不是作为极限。
> - 区分光学渐晕、机械渐晕、cos⁴ 衰减和像素角度响应。
> - 在公共像高上比较镜头 CRA 表与传感器 CRA 表，并给出覆盖范围和状态。

## 1. 主光线角

来自离轴物点的主光线通过孔径光阑的中心，在像方看起来来自出瞳的中心（01.1）。它在传感器处与光轴的夹角就是 **CRA** $\theta'$：

$$\tan\theta'(h)\approx\frac{h}{z_\text{XP}}\tag{1.28}$$

其中像高 $h$（mm，从光轴量起），出瞳距离 $z_\text{XP}$（01.3）。

- **CRA 与视场角。** 物方视场角 $\theta$ 决定视场角范围（FOV，01.2）；像方 CRA $\theta'$ 决定光到达像素的角度。只有对于光阑位于透镜处的薄透镜，二者才相等。紧凑的手机镜头通常把出瞳放在靠近传感器的位置，因此四角处的 CRA 很大。
- 像方远心镜头的出瞳位于无穷远，CRA = 0 [S3-09]。
- (1.28) 忽略了光瞳像差。真实的 CRA 曲线常常是非线性的，并且可能在边缘附近再次下降，因此计算器接受表格，而不是单一的 $z_\text{XP}$。

## 2. cos⁴ 参考

$$\frac{E'(\theta')}{E'(0)}=\cos^4\theta'\tag{1.27}$$

假设：无渐晕；小孔径（出瞳可视为一个小面元）；朗伯物体；无光瞳像差；出瞳的形状和大小与视场无关 [S3-07]，[S3-12]。四个因子分别来自斜程距离（两个）、光瞳的透视缩短（一个）以及光在传感器上的斜入射（一个）。

- (1.27) 是在这些假设下的**理论参考曲线**，**并不是真实镜头普遍适用的上限或下限**。光瞳像差可能在离轴处使有效出瞳变大或倾斜，因此真实镜头可能位于该曲线之上或之下；这一说法的定量来源仍为 **[To verify]**。
- 像方远心镜头没有这种衰减 [S3-09]。
- 30° 时 $\cos^430°=9/16=56.25$ %，与 [S3-07] 中关于角落照度的比较一致。

**相对照度（RI）**是所有效应共同作用的测量结果或设计结果 [S3-07]。存在两种归一化方式：$\mathrm{RI}_0(h)=E'(h)/E'(0)$（相对于光轴）和 $\mathrm{RI}_\text{max}(h)=E'(h)/\max E'$。当最大值不在光轴上时二者不同；匹配检查表只使用 $\mathrm{RI}_0$。

![图 1-18. 相对照度](../../../assets/01_Optics/fig1-18_relative_illumination.svg)

*图 1-18. 理论。(a) 理想 cos⁴ 参考随 CRA 的变化，30° 时为 56.25 %；这是带有明确假设的参考，而不是极限。(b) 机械渐晕示例：半径为 1 的光瞳被半径为 0.8 的圆形孔径截挡后，透过比例随光束偏移量的变化；不对应任何真实镜头。由 `examples/python/optics_figures.py` 生成。*

## 3. 渐晕

本章使用以下术语（**项目约定**；Edmund 只区分 “vignetting” 和 “roll-off” [S3-07]）：

| 机制 | 原因 | 表现 |
|---|---|---|
| cos⁴ 衰减 | 斜射几何关系，(1.27) | 即使在没有截挡的完美镜头中也存在 |
| **光学渐晕** | 离轴光束被镜头内部的镜片边缘或孔径光阑截挡；离轴的有效光瞳变小 | 收小光圈时减弱 [S3-07] |
| **机械渐晕** | 光束被镜头前方或后方的机械部件（镜筒、遮光罩、滤镜环、模组外壳）截挡 | 可能使四角突然被切掉 |
| **像素渐晕（像素角度响应）** | 在大 CRA 下，光斑偏离微透镜和光电二极管；像素堆叠损失光 | 属于 CRA 匹配的一部分（第 4 节） |

圆形光束被圆形孔径截挡后的透过量就是两个圆的重叠面积。在图 1-18(b) 中，偏移 0.6 时透过 0.46238 的光；这些数字仅作示例。

收小光圈会减弱光学渐晕，但不会消除 cos⁴ 衰减 [S3-07]。

## 4. CRA 匹配

![图 1-19. CRA 失配](../../../assets/01_Optics/fig1-19_cra_mismatch.svg)

*图 1-19. (a) 理论：示例镜头 CRA 表和传感器 CRA 表在公共像高上的比较；最大差值为 2°，位于 $h=0.5$ mm。(b) 概念，示意，不按比例：微透镜向阵列中心偏移，使边缘附近的像素能够接收倾斜的主光线。由 `examples/python/optics_figures.py` 生成。*

面向大角度镜头的图像传感器会把每个微透镜（有时还包括彩色滤光片）向阵列中心偏移，偏移量随像高增大。这种偏移对应传感器的一条**设计 CRA 曲线**（**厂商参数**）。如果镜头的 CRA 与之不同，光就会错过光电二极管的一部分或进入相邻像素：四角会比仅由镜头 RI 预测的更暗，并且由于损失因颜色通道而异，会出现色彩阴影。

$$\Delta\theta(h)=\theta'_\text{lens}(h)-\theta'_\text{sensor}(h),\qquad \max_{h\in[h_a,h_b]}\lvert\Delta\theta\rvert\le\delta_\text{tol}\tag{1.29}$$

比较两张表的规则（**项目约定**）：

1. **公共像高。** 每张表都要说明其 x 单位。“field” 需要该表自己的 `field_norm_radius_mm`（视场 1 对应的像高）；比较前二者都换算为 mm。
2. **方位。** 如果两张表都是轴对称的，或者一张是轴对称的而另一张有已知方位，或者两张表方位相同，则可以比较。方位不同的表不可比较（状态 n/a，`I_AZIMUTH_DIFFERS`）。
3. **插值**为分段线性，不做外推。
4. **区间。** 比较在两张表与所需半径（半对角线加偏移）的重叠范围内进行。在该区间内两张表的所有节点上搜索最大绝对差值；相同时取较小的像高。
5. **状态。** 缺少表、方位不可比较、没有正长度的重叠（包括仅有一个点或仅有中心）：`n/a`。无公差：`info`。在已覆盖区间内超出公差：`warn`。在整个半径上都在公差内：`ok`；在公差内但只部分覆盖：`partial`。**`partial` 不等于通过**：视场的一部分没有被比较。
6. 覆盖范围单独报告：`full`、`partial`、`single_point` 或 `none`。

公差是厂商或产品的要求；计算器没有默认值。由于没有找到公开的传感器 CRA 规格，本章不给出任何器件的 CRA 数值。注意，[S3-07] 中提到的 5–7° CRA 指的是机器视觉镜头，不适用于手机镜头。

## 5. 色彩阴影及其校正

色彩阴影（整个视场内颜色的不均匀）有几种光学来源：因颜色通道而异的 CRA 失配、红外截止滤光片截止边随角度的移动（01.11），以及与波长相关的渐晕。ISP 用增益图校正亮度阴影和色彩阴影（镜头阴影校正，第 07 章和第 11 章）。增益在放大信号的同时也放大噪声，因此校正后图像的四角噪声更大（第 04 章，04.6）。

## 6. 工程示例

**EX-9 和 EX-10，理论。** 示例表（视场 1 = 2.5 mm，两者均为轴对称）：

```python
# Run from examples/python
from optics import calculate

lens = [[0.0, 0.0], [0.2, 10.0], [0.4, 18.0], [0.6, 25.0], [0.8, 30.0], [1.0, 33.0]]
sensor = [[0.0, 0.0], [0.2, 8.0], [0.4, 16.0], [0.6, 24.0], [0.8, 30.0], [1.0, 34.0]]
base = {"width_mm": 4, "height_mm": 3, "f_mm": 4, "N": 2, "lambda_nm": 550,
        "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5, "lens_cra_table": lens,
        "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5,
        "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True}
for extra in ({"sensor_cra_table": sensor, "cra_tol_deg": 2.0},
              {"sensor_cra_table": sensor},
              {"sensor_cra_table": sensor[:5], "cra_tol_deg": 2.0},
              {"sensor_cra_table": sensor, "cra_tol_deg": 2.0, "sensor_cra_axisymmetric": False,
               "sensor_cra_azimuth_deg": 0.0, "lens_cra_axisymmetric": False, "lens_cra_azimuth_deg": 90.0}):
    rows = {x["item"]: x for x in calculate("matching", dict(base, **extra))["v"]["checklist"]}
    c = rows["cra"]
    print(c["status"], "|", c["reason"], "|", {k: c["value"][k] for k in ("max_abs_diff_deg", "at_mm", "coverage")})
cos4 = rows["cos4_reference"]
print(cos4["status"], cos4["reason"], [(h, round(ri, 4)) for h, ri in cos4["value"]["samples"]])
```

输出：

```text
ok | within tolerance | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full'}
info | no tolerance | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full'}
partial | partial coverage | {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'partial'}
n/a | different azimuth | {'max_abs_diff_deg': None, 'at_mm': None, 'coverage': 'full'}
info ideal reference [(0, 1.0), (0.5, 0.9406), (1.0, 0.8181), (1.5, 0.6747), (2.0, 0.5625), (2.5, 0.4947)]
```

- 在 2° 公差下，恰好为 2° 的最大差值（位于视场 0.2 = 0.5 mm，与视场 0.4 相同，按规则取较小像高）满足公差：`ok`。
- 没有公差时不做判断：`info`。
- 如果传感器表只到视场 0.8，比较只覆盖半径的一部分：`partial`，即使已覆盖部分在公差之内。
- 0° 和 90° 方位的表不做比较：`n/a`，不报告差值。
- 在镜头 CRA 为 30°（2.0 mm）处，cos⁴ 参考为 56.25 %。它被标为 “ideal reference”（理想参考），并不是对真实角落照度的预测。

## 计算器 {#calculator}

CRA 比较和 cos⁴ 参考是匹配检查表（Tool F）的一部分，见 [01.12](12_Lens_Sensor_Matching.md#calculator) 页面。

## 7. 常见错误

| 错误 | 纠正 |
|---|---|
| 把视场角（半 FOV）当作 CRA | CRA 是像方的量；它取决于出瞳位置 |
| 把 cos⁴ 称为真实 RI 的上限 | 它是在明确假设下的理想参考 |
| 在归一化半径不同的情况下按视场值比较 CRA 表 | 先把二者都换算为 mm |
| 比较在不同方位测得的表 | 不可比较；状态为 n/a |
| 把 `partial` 当作通过 | 视场的一部分没有被比较 |
| 把四角变暗全部归因于镜头 | CRA 失配造成的像素渐晕会叠加在镜头 RI 之上 |

## 参考资料

- [S3-07] Edmund Optics, *Sensor Relative Illumination, Roll-Off, and Vignetting*（RI、衰减、渐晕、CRA、30° 角落示例）。
- [S3-09] Edmund Optics, *Telecentric Design Topics*（远心镜头）。
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer*（cos⁴ 推导；部分）。
- 光学/机械渐晕的术语以及表格比较规则是本项目的约定。

---

[← 上一节：01.9 畸变与相机模型](09_Distortion_and_Camera_Models.md) | [目录](README.md) | [下一节：01.11 光谱响应与滤光片 →](11_Spectral_Response_and_Filters.md)
