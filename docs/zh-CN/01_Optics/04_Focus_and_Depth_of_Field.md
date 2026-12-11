[English](../../en/01_Optics/04_Focus_and_Depth_of_Field.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/04_Focus_and_Depth_of_Field.md)

# 01.4 对焦与景深

镜头只能精确对焦在一个物距上。更近或更远的物体会在传感器上形成小的模糊圆；只要它们小于约定的直径，就被视为清晰。本页推导精确的近界限和远界限、超焦距以及像方焦深，并说明常用近似式在什么情况下是准确的。

> **学习目标**
>
> - 解释弥散圆（CoC）是一种约定，而不是光学常数。
> - 计算精确的近/远界限和超焦距，并识别远界限何时为无穷远。
> - 了解近似式 $2Ncs^2/f^2$ 准确所需的两个条件。
> - 区分物方景深与像方焦深，区分半宽与全宽。

## 1. 模糊圆与弥散圆

![图 1-6. 弥散圆](../../../assets/01_Optics/fig1-6_circle_of_confusion.svg)

*图 1-6. 概念，示意，不按比例。镜头对焦在 $s$ 时，较近的点聚焦在传感器之后，较远的点聚焦在传感器之前；每个点都在传感器上形成一个模糊圆。模糊保持在 CoC 以下的距离范围就是景深。由 `examples/python/optics_figures.py` 生成。*

距离为 $x$ 的物体成像于 $s_i(x)$。传感器位于 $s_i(s)$（对焦在 $s$）时，来自直径为 $f/N$ 的入瞳的光锥在传感器上截出一个模糊圆，其直径为

$$b(x)=\frac fN\,\frac{\lvert s_i(x)-s_i(s)\rvert}{s_i(x)}.$$

令 $b=c$ 并对 $x$ 求解，即得两个界限。

**CoC $c$ 是一种约定（项目约定）。** 它取决于输出尺寸和观看距离。常见的取法是“有效感光区对角线除以一个常数”或“一到两个像素间距”。计算器**没有默认 CoC**；必须输入（否则返回 `E_REQUIRED`），并会在结果中回显。计算器中预填的值标注为示例。

## 2. 精确界限

薄透镜，光瞳位于透镜处（$m_p=1$），距离从透镜起算，传感器上的 CoC 直径为 $c$：

$$H=\frac{f^2}{Nc}+f,\qquad h=\frac{Nc\,(s-f)}{f^2}=\frac{s-f}{H-f}\tag{1.12}$$

$$D_n=\frac{s(H-f)}{H+s-2f}=\frac{s}{1+h},\qquad D_f=\begin{cases}\dfrac{s(H-f)}{H-s}=\dfrac{s}{1-h}, & h<1\ (s<H)\\ \infty, & h\ge1\ (s\ge H)\end{cases}\tag{1.13}$$

$$\text{DoF}=D_f-D_n=\frac{2sh}{1-h^2}\quad(h<1)\tag{1.13a}$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $H$ | 超焦距 | mm |
| $h$ | 无量纲对焦参数；$s=H$ 时 $h=1$ | 1 |
| $s$ | 对焦距离 | mm |
| $D_n$, $D_f$ | 近界限与远界限 | mm |
| $c$ | 传感器上的 CoC 直径 | mm（以 µm 输入） |

- **远界限在无穷远。** 当 $s\ge H$ 时，远界限为无穷远。这是一个有效结果：计算器显示“∞”并附 `W_FAR_INFINITE`，远界限和景深为 null（不是数值），且 `far_infinite = true`。
- 对焦在 $H$ 时，从 $H/2$（近似）到无穷远的一切都可以接受。
- $s\le f$ 时没有实像（`E_OBJECT_INSIDE_FOCUS`）。
- 工具 B 要求有限的对焦距离；对焦在无穷远（近界限为 $H-f$）是另一种问题设定，不提供。
- **数值计算（项目约定）。** 计算器对 binary64 输入用精确有理数运算求 (1.12)–(1.13) 的值，每个输出只舍入一次。因此判断远界限是否为无穷远的符号检验是精确的，非常大但有限的远界限绝不会被误判为无穷远。无法用 binary64 表示的输出是错误（`E_NUMERIC_OVERFLOW`），而不是 ∞。

![图 1-7. 景深](../../../assets/01_Optics/fig1-7_depth_of_field.svg)

*图 1-7. 理论。(a) $f=4$ mm、$N=2$、$c=3$ µm 时的精确近界限和远界限；远界限在 $H$ 处变为无穷远。(b) 近似式 (1.14) 与精确景深之比。由 `examples/python/optics_figures.py` 生成。*

## 3. 近似式及其条件

$$\text{DoF}\approx\frac{2Ncs^2}{f^2},\qquad \frac{\text{approximation}}{\text{exact}}=\frac{s}{s-f}\,(1-h^2)\tag{1.14}$$

这个比值表明需要**两个**条件：$f/s$ 小，**并且** $h$ 小。当 $f/s\le0.01$ 且 $h\le0.1$ 时，比值落在 $[0.99,\,1.0101]$ 内，误差约 1 %。只检查 $s<0.1H$（即 $h$ 小）是不够的：在刚超过焦距的地方，近似式会错上许多个数量级。

等价形式：用 $H$ 和用 $h$ 表示的 (1.13) 在代数上完全相同；(1.14) 是 $h\to0$、$f/s\to0$ 时的首项。

在相同取景（相同放大率）下，景深与焦距大致无关。

## 4. 焦深（像方）

$$\delta_{1/2}=N_w\,c,\qquad \delta_\text{total}=2N_w\,c\tag{1.15}$$

在出瞳直径为 $D_\text{XP}$、距离为 $z_\text{XP}$ 的几何光锥中，传感器沿光轴移动 $\delta$ 会产生直径为 $D_\text{XP}\delta/z_\text{XP}=\delta/N_w$ 的模糊。令其等于 $c$，得到半宽 $N_wc$，在像的前后对称，全宽为 $2N_wc$。

- **景深**是物方距离范围（mm 到 m）；**焦深**是像方容差（µm）。它们是用途不同的两个量：前者描述景物，后者描述装配和对焦容差。
- 要说明容差是**半宽**（±）还是**全宽**。匹配检查表（01.12）把半宽容差与 $N_wc$ 比较。
- (1.15) 是一阶几何关系；它忽略了衍射、像差以及正弦/正切的差别。$c$ 是直径。

## 5. 与真实镜头的差异

- 分离的主平面以及不在透镜处的入瞳会改变距离的参考点。
- 像差使“清晰”成为渐变的性质，而不是几何上的阈值。
- 像素采样和衍射也会限制可察觉的离焦程度（Edmund 把焦深定性地处理为“模糊保持在一个像素以内”[S3-04]）。
- 公式 (1.12)–(1.15) 是在本页推导的；Edmund 的页面没有给出公式或 CoC 定义。教科书出处仍为 **[To verify: textbook DoF derivation]**。

## 6. 工程示例

**EX-4，理论。** $f=4$ mm，$N=2$，$c=3$ µm，对焦在 1 m：

```python
# Run from examples/python
from optics import calculate

r = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": 3, "s_mm": 1000})
v = r["v"]
print("H =", round(v["H_mm"], 3), "mm, h =", round(v["h"], 4))
print("near =", round(v["near_mm"], 1), "far =", round(v["far_mm"], 1), "DoF =", round(v["dof_mm"], 1), "mm")
print("depth of focus: +/-", round(v["depth_of_focus_half_um"], 3), "um (total", round(v["depth_of_focus_total_um"], 3), "um)")
for s in (2670, 2671):
    w = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": 3, "s_mm": s})
    print("s =", s, "-> far_infinite:", w["v"]["far_infinite"], "far_mm:", w["v"]["far_mm"],
          [n[1] for n in w["notes"] if n[1] == "W_FAR_INFINITE"])
print(calculate("depth_of_field", {"f_mm": 4, "N": 2, "s_mm": 1000})["notes"][-1])
```

输出：

```text
H = 2670.667 mm, h = 0.3735
near = 728.1 far = 1596.2 DoF = 868.1 mm
depth of focus: +/- 6.024 um (total 12.048 um)
s = 2670 -> far_infinite: False far_mm: 10680000.0 []
s = 2671 -> far_infinite: True far_mm: None ['W_FAR_INFINITE']
['err', 'E_REQUIRED', 'coc_um']
```

刚好低于 $H$ 时，远界限有限但非常大（10.68 km）；刚好高于它时则为无穷远。没有 CoC 就没有结果。焦深使用 $N_w=N(1+\lvert m\rvert)=2\times1000/996$。

**近似式的精度，理论。**

```python
# Run from examples/python
from optics import calculate

for c_um, s in ((3, 1000), (1, 500)):
    v = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": c_um, "s_mm": s})["v"]
    approx = 2 * 2 * (c_um / 1000) * s ** 2 / 4 ** 2        # teaching form (1.14)
    print(f"c={c_um} um, s={s} mm: f/s={4 / s:.4f}, h={v['h']:.4f}, "
          f"exact={v['dof_mm']:.2f} mm, approx={approx:.2f} mm, ratio={approx / v['dof_mm']:.5f}")
```

输出：

```text
c=3 um, s=1000 mm: f/s=0.0040, h=0.3735, exact=868.10 mm, approx=750.00 mm, ratio=0.86395
c=1 um, s=500 mm: f/s=0.0080, h=0.0620, exact=62.24 mm, approx=62.50 mm, ratio=1.00419
```

在 $h=0.37$ 时，近似式偏低 14 %；在 $h=0.062$、$f/s=0.008$ 时，误差在 0.5 % 以内。

## 计算器 {#calculator}

工具 B 计算精确界限、超焦距、工作 F 数和焦深。CoC 必须输入；预填的值是示例。“∞”表示物理上为无穷远的远界限；“N/A”表示对该输入没有定义的值。

<div class="timing-calc optics-calc" data-optics-calculator="dof" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 7. 常见错误

| 错误 | 纠正 |
|---|---|
| 把 CoC 当作镜头的属性 | 它是观看约定；应显式输入 |
| 只要 $s<0.1H$ 就使用 $2Ncs^2/f^2$ | $f/s$ 和 $h$ 都必须小 |
| 把非常大的远界限显示为 ∞ | 只有 $s\ge H$ 时才是无穷远；否则是有限值 |
| 把 ± 容差与焦深全宽比较 | 半宽与半宽比较 |
| 把焦深称为“景深” | 像方（µm）与物方（mm） |

## 参考资料

- [S3-04] Edmund Optics, *Depth of Field and Depth of Focus*（定性；未给出公式）。
- 景深方程在本页推导；教科书出处 **[To verify: textbook DoF derivation]**。

---

[← 上一节：01.3 光圈、F 数、T 值与像面照度](03_Aperture_F_Number_T_Stop.md) | [目录](README.md) | [下一节：01.5 衍射与艾里斑 →](05_Diffraction_and_Airy_Disk.md)
