[English](../../en/01_Optics/03_Aperture_F_Number_T_Stop.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/03_Aperture_F_Number_T_Stop.md)

# 01.3 光圈、F 数、T 值与像面照度

F 数控制两件不同的事：光锥的几何形状（景深、衍射），以及与镜头透过率一起决定的传感器上的照度。本页区分三种经常被混淆的 F 数，由出瞳推导工作 F 数，给出相机方程及其条件，并解释两支 T 值相同的镜头在什么情况下给出相同的曝光。

> **学习目标**
>
> - 区分名义 F 数、几何工作 F 数和 NA 等效 F 数，并知道每个公式需要哪一个。
> - 推导有限放大率下的出瞳距离和工作 F 数。
> - 使用相机方程的严格形式和近轴形式。
> - 说出“T 值相同”意味着“轴上照度相同”所需的五个条件。

## 1. 三种 F 数

| 名称 | 定义 | 用途 | 条件 |
|---|---|---|---|
| 名义 $N$ | $N=f/D_\text{EP}$ (1.6) | 规格；无穷远对焦 | 入瞳由孔径光阑决定 |
| 几何工作 $N_w$ | $N_w=z_\text{XP}/D_\text{XP}$ (1.7) | 有限共轭下的景深和焦深；近轴照度；近轴衍射截止频率 | 正切定义 $\tan\theta'_m=1/(2N_w)$，平面出瞳 |
| NA 等效 $N_\text{NA}$ | $N_\text{NA}=1/(2\,\mathrm{NA}')$, $\mathrm{NA}'=n'\sin\theta'_m$ (1.8) | 严格照度；高 NA 下的衍射截止频率 | 正弦定义 |

$$N=\frac{f}{D_\text{EP}}\tag{1.6}$$

$D_\text{EP}$ 是入瞳的直径，即从前方看到的光阑的像（01.1），而不是前镜片的直径。

## 2. 出瞳与工作 F 数

![图 1-5. F 数与 T 值](../../../assets/01_Optics/fig1-5_f_number_vs_t_stop.svg)

*图 1-5. 概念，示意，不按比例。F 数是长度之比（决定锥角）；T 值还包含透过率 $\tau$（决定到达的光量）。由 `examples/python/optics_figures.py` 生成。*

把镜头视为空气中的等效薄透镜，光瞳放大率为 $m_p=D_\text{XP}/D_\text{EP}$，像的放大率为 $m$（实像为负）：

$$D_\text{XP}=m_p D_\text{EP},\qquad z_\text{XP}=f\,(m_p+\lvert m\rvert),\qquad N_w=\frac{z_\text{XP}}{D_\text{XP}}=N\left(1+\frac{\lvert m\rvert}{m_p}\right)\tag{1.7}$$

**推导。** 两个光瞳互为共轭，横向放大率为 $m_p$。对共轭平面，从后主平面起算的像方距离为 $f(1-m)$；因此出瞳位于后主平面之后 $f(1-m_p)$ 处（负值表示在其前方）。像位于其后 $s_i=f(1+\lvert m\rvert)$ 处。两者之差为 $z_\text{XP}=f(m_p+\lvert m\rvert)$；除以 $D_\text{XP}=m_pf/N$ 即得 (1.7)。

- $\lvert m\rvert\to0$（无穷远对焦）：$N_w\to N$。
- 微距 $\lvert m\rvert=1$ 且 $m_p=1$：$N_w=2N$，图像暗两档。
- 长焦或反远距镜头（$m_p\ne1$）在近距离对焦时不遵循 $N(1+\lvert m\rvert)$。
- 真实镜头的光瞳放大率和光瞳位置来自其设计数据（**厂商参数**）。

## 3. 数值孔径与档位

$$N_\text{NA}=\frac1{2\,\mathrm{NA}'}\tag{1.8}$$

$$\Delta\text{stops}=2\log_2\frac{N_2}{N_1}\tag{1.9}$$

- 对于满足正弦条件的齐明镜头，在无穷远对焦时 $\sin\theta'_m=D_\text{EP}/(2f)$，因此 $N_\text{NA}=N$ [S3-02]。
- 对于平面光瞳几何，$N_\text{NA}=\sqrt{1+4N_w^2}/2$；$N_w=3$ 时为 3.04138。
- 名义 F 数是经过取整的：f/2 → f/2.8 是 $2\log_2 1.4=0.971$ 档，并不正好是一档。

## 4. 相机方程

在轴上，对辐亮度为 $L$ 的朗伯物体，无渐晕，两侧均为空气：

$$E'=\pi L\,\tau\sin^2\theta'_m=\frac{\pi L\tau}{4N_\text{NA}^2}\ \ \text{(strict, uniform cone)};\qquad E'\approx\frac{\pi L\tau}{4N_w^2}\ \ \text{(paraxial)}\tag{1.10}$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $L$ | 物体辐亮度 | W/(m²·sr)（或对应的光度量） |
| $\tau$ | 镜头轴上透过率 | 1 |
| $E'$ | 轴上像面照度 | W/m² |
| $\theta'_m$ | 像方边缘光线角 | rad |

- **推导。** 在无损系统中，辐亮度沿光线守恒（有损耗时乘以 $\tau$）。在半角为 $\theta'_m$ 的光锥上对 $L\cos\theta$ 积分，得到 $\pi L\sin^2\theta'_m$ [S3-12]。
- 近轴形式用 $\tan\theta'_m$ 代替 $\sin\theta'_m$。对平面光瞳几何，它比严格值高出相对量 $1/(4N_w^2)$：$N_w=2$ 时为 6.25 %，$N_w=6$ 时为 0.69 %。
- 比较镜头时，两者要使用同一种定义：要么都用 $N_\text{NA}$（正弦），要么都用 $N_w$（正切）。
- 轴外照度会进一步下降；见 01.10 的相对照度。

由 $E'$ 得到的每像素光子通量，决定了第 04 章中的散粒噪声。

## 5. T 值

$$T=\frac{N}{\sqrt{\tau}},\qquad \text{transmission loss}=-\log_2\tau\ \text{stop}\tag{1.11}$$

$\tau$ 是轴上总透过率（包括所有镜片、镀膜和滤光片；不含渐晕）。由 (1.10) 得 $E'\propto\tau/N^2=1/T^2$。

“T 值相同，轴上照度就相同”只有在以下条件**全部**成立时才成立：

1. 景物辐亮度 $L$ 相同，且物体为朗伯体；
2. 共轭关系相同；近距离对焦时应使用工作值 $T_w=N_w/\sqrt\tau$，而不是无穷远的 $T$；
3. $\tau$ 以相同的光源光谱和相同的传感器光谱响应加权（厂商的 T 值是用其自己的光谱测得的，属于**厂商参数**）；
4. F 数定义相同（$N$ 或 $N_\text{NA}$），且孔径足够小，可以使用近轴形式；
5. 仅限轴上；轴外照度还包含相对照度（01.10）。

Schneider-Kreuznach 技术说明 [S3-13] 中的表述，是在这些隐含条件下的工程表述。

**F 数与 T 值：** F 数是几何量，决定景深和衍射；T 值包含透过率，决定曝光。两者不能互相替代。

## 6. 与真实镜头的差异

- 手机摄像模组通常使用固定光圈；名义 F 数是设计值。
- 透过率随波长变化；单一的 $\tau$ 是加权值。应说明是否包含红外截止滤光片和保护玻璃。
- 真实镜头在近距离对焦时的工作 F 数需要其光瞳放大率，而这只有厂商知道。

## 7. 工程示例

**理论。** $f=4$ mm，$N=2$，$m_p=2$，物体在 8 mm 处（因此 $\lvert m\rvert=1$），$\tau=0.8$：

```python
# Run from examples/python
import math
from optics import calculate

r = calculate("matching", {"width_mm": 4, "height_mm": 3, "f_mm": 4, "N": 2, "pupil_mag": 2,
                           "s_mm": 8, "lambda_nm": 550, "tau": 0.8})
d = r["v"]["derived"]
print("|m| =", d["m_abs"], " N_w =", d["N_w"], " z_XP =", d["z_XP_mm"], "mm  D_XP =", d["D_XP_mm"], "mm")
row = next(x for x in r["v"]["checklist"] if x["item"] == "axial_irradiance")
print(row["status"], row["value"])
print("f/2 -> f/2.8:", round(2 * math.log2(2.8 / 2), 3), "stop;  T for N = 2, tau = 0.8:", round(2 / math.sqrt(0.8), 3))
```

输出：

```text
|m| = 1.0  N_w = 3.0  z_XP = 12.0 mm  D_XP = 4.0 mm
info {'relative': 0.08888888888888889}
f/2 -> f/2.8: 0.971 stop;  T for N = 2, tau = 0.8: 2.236
```

$N_w=2(1+1/2)=3$，而不是 $2\times2=4$：光瞳放大率起了作用。相对轴上照度 $\tau/N_w^2=0.8/9$ 是近轴理想值（**理想模型**）。$N=2$、$\tau=0.8$ 时的 T 值为 $\sqrt5\approx2.236$，损失 0.32 档。

## 8. 常见错误

| 错误 | 纠正 |
|---|---|
| 在微距距离使用名义 $N$ | 使用 (1.7) 中含光瞳放大率的 $N_w$ |
| 对所有镜头都用 $N_w=N(1+\lvert m\rvert)$ | 仅适用于 $m_p=1$ |
| 一支镜头用 $N$、另一支用 $N_\text{NA}$ 来比较照度 | 两者使用同一种定义 |
| 用 T 值计算景深 | 景深和衍射使用 F 数 |
| 在轴外也认为“T 值相同，图像亮度就相同” | 仅限轴上，且仅在五个条件下成立 |

## 参考资料

- [S3-02] Edmund Optics, *System Throughput, f/#, and Numerical Aperture*（f/# 与 NA）。
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer*（相机方程；partial）。
- [S3-13] Schneider-Kreuznach, *Lenses, lights, camera and action*（T 值的定义与示例）。

---

[← 上一节：01.2 传感器尺寸、焦距与视场角](02_Sensor_Format_Focal_Length_FOV.md) | [目录](README.md) | [下一节：01.4 对焦与景深 →](04_Focus_and_Depth_of_Field.md)
