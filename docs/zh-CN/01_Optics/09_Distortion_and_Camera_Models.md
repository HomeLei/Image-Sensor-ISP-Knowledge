[English](../../en/01_Optics/09_Distortion_and_Camera_Models.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/09_Distortion_and_Camera_Models.md)

# 01.9 畸变与相机模型

计算机视觉和 ISP 几何处理都基于相机模型：由内参矩阵描述的针孔投影，再加上描述真实镜头如何偏离针孔投影的畸变模型。本页定义内参及其在裁剪和缩放（resize）下的变化、Brown–Conrady 和 Kannala–Brandt 正向模型、百分比畸变及其单调性极限，以及镜头畸变与透视的区别。

> **学习目标**
>
> - 使用内参矩阵 $K$，并把相机模型中的主点与镜头的光学中心或机械中心区分开。
> - 在明确的像素中心约定下，按正确的顺序变换裁剪和缩放后的内参。
> - 计算 Brown–Conrady 和 Kannala–Brandt 正向模型以及百分比畸变。
> - 解释为什么径向单调性不能证明二维畸变映射是可逆的。
> - 区分镜头畸变与透视。

## 1. 针孔模型与内参

$$s\begin{bmatrix}u\\v\\1\end{bmatrix}=\underbrace{\begin{bmatrix}f_x&0&c_x\\0&f_y&c_y\\0&0&1\end{bmatrix}}_{K}\begin{bmatrix}X_c\\Y_c\\Z_c\end{bmatrix},\qquad f_x=\frac{s_i}{p_x^\text{out}},\ f_y=\frac{s_i}{p_y^\text{out}}\tag{1.25}$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $(X_c,Y_c,Z_c)$ | 相机坐标系中的点，相机前方 $Z_c>0$ | 任意长度单位 |
| $x'=X_c/Z_c$, $y'=Y_c/Z_c$ | 归一化像坐标 | 1 |
| $f_x$, $f_y$ | 像距除以输出采样间距 | 像素 |
| $(c_x,c_y)$ | 主点（相机模型） | 像素 |
| $(u,v)$ | 连续像素坐标；整数值为像素中心 | 像素 |

- **像素坐标（项目约定）。** 像素 $i$ 覆盖 $[i-\tfrac12,\,i+\tfrac12]$；整数坐标为像素中心，与 OpenCV 相同 [S2-01]。
- **$f_x$ 使用实际像距。** 对焦于无穷远时 $s_i=f$，$f_x=f/p$。对焦更近时 $s_i>f$；Tool A 同时输出 `fx_px`（使用 $s_i$）和 `fx_px_at_infinity`。对于 $f=4$ mm、对焦于 1 m、像素间距 1 µm，$f_x=4016.064$ px，由内参得到的视场角为 52.9466°，与 (1.3) 一致。
- **主点与光学中心。** $(c_x,c_y)$ 是光轴与图像相交处的像素。装配时的偏心以及裁剪都会使它偏离图像中心。它既不是镜头的机械中心，也不是像圈的中心，也不是 01.1 中的“主平面”。
- **由内参求视场角**（零倾斜，宽度 $N$）

$$\mathrm{HFOV}=\arctan\frac{c_x+1/2}{f_x}+\arctan\frac{N-1/2-c_x}{f_x}$$

对于 $f_x=800$、$N=640$：居中（$c_x=319.5$）时为 43.6028°，$c_x=300.5$ 时为 43.5836°。
- 变焦和对焦会改变 $f$ 和 $c$；标定结果只在标定时的对焦和变焦状态下有效。

## 2. 裁剪与缩放下的内参

每一种像素坐标变化都是一个齐次变换 $K'=A\,K$；畸变系数不变 [S2-01]。设裁剪原点 $(x_0,y_0)$ 以输入像素为单位，缩放比例为 $s_x,s_y$（输出/输入），存在两种约定：

| 约定 | 映射 | $A$ | 适用情形 |
|---|---|---|---|
| 半像素中心保持 | $u'=s_x(u-x_0+\tfrac12)-\tfrac12$ | $\begin{bmatrix}s_x&0&s_x(\tfrac12-x_0)-\tfrac12\\0&s_y&s_y(\tfrac12-y_0)-\tfrac12\\0&0&1\end{bmatrix}$ | 每个输出像素是一块输入像素的面积平均（2 × 2 平均合并、面积缩放） |
| 原点（点） | $u'=s_x(u-x_0)$ | $\begin{bmatrix}s_x&0&-s_xx_0\\0&s_y&-s_yy_0\\0&0&1\end{bmatrix}$ | 输出采样 0 位于输入像素 $x_0$ 的中心（每隔 $k$ 个取一个采样，即跳采） |

- **一般规则：** $u'=(u-u_0)/k$，其中 $u_0$ 是输出采样 0 在输入坐标中的实际采样质心。半像素约定对应 $u_0=x_0+(k-1)/2$，原点约定对应 $u_0=x_0$。Bayer 同色合并的质心由传感器决定（**厂商参数**）。
- **不要根据库函数的名称推断约定。** nearest、align-corners、half-pixel 等名称在不同的库中含义不同。应先确定实际的坐标映射。
- **顺序很重要。** 先裁剪后缩放：裁剪偏移以输入像素为单位。先缩放后裁剪：偏移以输出像素为单位。一般情况下二者不可交换。
- 计算器要求明确选择约定（否则返回 `E_REQUIRED`）。

例如，align-corners 可使用下式所示的缩放比例。

$$s=(N_\text{out}-1)/(N_\text{in}-1)$$

```python
# Run from examples/python
from optics import calculate

K = {"fx": 800, "fy": 1000, "cx": 319.5, "cy": 239.5}
cases = [("crop (10, 20)", dict(crop_x0=10, crop_y0=20, scale_x=1, scale_y=1, convention="half_pixel")),
         ("half-pixel scale", dict(scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + half-pixel", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + origin", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="origin"))]
for name, op in cases:
    v = calculate("intrinsics_transform", dict(K, **op))["v"]
    print(f"{name:18s} fx={v['fx']} fy={v['fy']} cx={v['cx']} cy={v['cy']}")
print(calculate("intrinsics_transform", dict(K, scale_x=0.5, scale_y=0.5))["notes"][-1])
```

输出：

```text
crop (10, 20)      fx=800.0 fy=1000.0 cx=309.5 cy=219.5
half-pixel scale   fx=400.0 fy=250.0 cx=159.5 cy=59.5
crop + half-pixel  fx=400.0 fy=250.0 cx=154.5 cy=54.5
crop + origin      fx=400.0 fy=250.0 cx=154.75 cy=54.875
['err', 'E_REQUIRED', 'convention']
```

这里两种约定相差四分之一个输出像素；对于已标定的相机，这样的偏移就是一个系统性的重投影误差。

## 3. Brown–Conrady 畸变

对于归一化坐标 $(x',y')$，$r^2=x'^2+y'^2$：

$$\begin{aligned}x''&=x'(1+k_1r^2+k_2r^4+k_3r^6)+2p_1x'y'+p_2(r^2+2x'^2)\\ y''&=y'(1+k_1r^2+k_2r^4+k_3r^6)+p_1(r^2+2y'^2)+2p_2x'y'\end{aligned}\tag{1.26}$$

- $k_1,k_2,k_3$ 是径向系数，$p_1,p_2$ 是切向（偏心）系数；由于坐标已归一化，它们都是无量纲的。OpenCV 的排列顺序为 $(k_1,k_2,p_1,p_2,k_3)$，并且还有有理项 $k_4..k_6$、薄棱镜项 $s_1..s_4$ 和倾斜项 $\tau_x,\tau_y$ [S2-01]；计算器不实现这些项（`E_UNSUPPORTED_FIELD`）。
- **仅正向。** (1.26) 把无畸变坐标映射为有畸变坐标。计算器只实现这一方向。
- **标定半径。** 可选的 `r_max` 声明系数有效的半径范围；超出该半径的点为 null（`W_POINT_OUTSIDE_RMAX`）。曲线和网格需要 `r_max`。
- (1.26) 是一个经验标定模型：其系数没有直接的镜头设计含义。胡子形畸变需要更高阶的项 [S3-06]，并且畸变随对焦距离变化 [S3-06]。原始文献：Brown 1966 [S2-05]（仅书目信息）。

**百分比畸变。** $D\%=100\,(r_d-r_u)/r_u$；负值为桶形 [S3-06]。在 $r_u=0$ 处为 0/0：计算器输出 N/A 并给出 `I_PCT_UNDEFINED_AT_CENTER`，而不是 0。TV 畸变及其他测量定义属于第 10 章。

![图 1-15. 畸变网格](../../../assets/01_Optics/fig1-15_distortion_grids.svg)

*图 1-15. 理论。在裁剪到 $r_\text{max}=1$（虚线）的网格上应用正向 Brown 模型：桶形 $k_1=-0.1$，枕形 $k_1=+0.1$，胡子形 $k_1=-0.3$、$k_2=+0.3$。由 `examples/python/optics_figures.py` 生成。*

### 单调性极限

径向映射在 $[0,r_\text{max}]$ 上必须单调。

$$r_d(r_u)=r_u(1+k_1r_u^2+k_2r_u^4+k_3r_u^6),\qquad 1+3k_1r^2+5k_2r^4+7k_3r^6>0$$

计算器精确地求出第一个零点（而不是通过采样）；如果它位于范围之内，就返回 `E_DISTORTION_NONMONOTONIC` 并在 `diag` 中给出极限。对于 $k_1=-0.4$，极限为 $r_u=0.912871$；超出后映射会折回，$r_u=1$ 和 $r_u=0.822876$ 都映射到 0.6。

![图 1-16. 畸变曲线](../../../assets/01_Optics/fig1-16_distortion_curve.svg)

*图 1-16. 理论，$k_1=-0.4$。(a) 径向映射在单调性极限之外折回。(b) $[0,0.9]$ 上的百分比畸变；在 $r_u=0$ 处无定义。由 `examples/python/optics_figures.py` 生成。*

**径向单调不等于二维可逆。** 当所有 $k=0$、$p_1=0$、$p_2=1$ 时，在 $y=0$ 上映射为 $x''=x+3x^2$：$x=-1/2$ 和 $x=1/6$ 都映射到 $1/4$，尽管径向检查是通过的。因此计算器只报告“径向单调”，从不报告“可逆”。

## 4. 逆映射与去畸变（概念）

去畸变需要 (1.26) 的逆，而它没有闭式解。迭代解法（不动点迭代或牛顿法）可以收敛到很小的残差，但并不能证明根是唯一的或位于标定域之内（上面的例子就有两个根）。安全的逆映射需要声明系数域、唯一性论证（例如在整个域上雅可比行列式为正）、检查根位于域内，以及收敛预算。**计算器不提供逆映射，也不提供去畸变**；`undistort` 返回 `E_UNSUPPORTED_ENTRY`。下面的流程图展示了逆映射在 ISP 或视觉流水线中的位置：

```mermaid
flowchart LR
  A["Calibration<br/>K, distortion coefficients,<br/>valid radius"] --> B["For each output pixel:<br/>ideal ray (pinhole)"]
  B --> C["Forward model (1.26)<br/>gives the source position"]
  C --> D["Resample the input image<br/>(interpolation)"]
  D --> E["Undistorted image"]
  F["Inverse model<br/>(needs domain and uniqueness)"] -.-> G["Point coordinates only"]
```

*图 M-2. 概念。remap 式去畸变对每个输出像素计算**正向**模型并重采样；只有点坐标校正才需要逆映射。本页的计算器只实现正向模型。*

## 5. Kannala–Brandt 鱼眼模型

OpenCV 鱼眼模型是 Kannala–Brandt 模型的一个子集 [S2-02]，[S2-04]：

$$\theta=\arctan r,\quad r=\sqrt{x'^2+y'^2},\qquad \theta_d=\theta(1+k_1\theta^2+k_2\theta^4+k_3\theta^6+k_4\theta^8),\qquad (x_d,y_d)=\frac{\theta_d}{r}(x',y')$$

- 输入是方向 $(X,Y,Z)$，要求 $Z>0$（否则返回 `E_POINT_BEHIND_CAMERA`）。通过 $x'=X/Z$，角度 $\theta=\arctan r$ 小于 90°；这正是 OpenCV 归一化正向模型的定义域。一般的角度模型 $\theta=\operatorname{atan2}(\sqrt{X^2+Y^2},Z)$ 可以描述超过 180° 的范围，但它不是这条正向路径。
- 当所有 $k=0$ 时，模型就是等距投影 $r=f\theta$（01.2）。Kannala–Brandt 的原始模型有五个自由的奇次幂系数；OpenCV 把第一个固定为 1。
- 在光轴上输出为 $(0,0)$；非常接近光轴时，比值 $\theta/r$ 使用 $1-r^2/3$。
单调性检查使用下式给出的完整导数。

$$1+3k_1\theta^2+5k_2\theta^4+7k_3\theta^6+9k_4\theta^8$$

仅有 $k_4=-0.01$ 时极限为 77.418°。曲线和网格需要 (0°, 90°) 范围内的 `theta_max_deg`；超出它的点为 null，并给出 `W_POINT_OUTSIDE_THETA_MAX`。

## 6. 畸变与透视

![图 1-17. 透视](../../../assets/01_Optics/fig1-17_perspective_vs_distortion.svg)

*图 1-17. 理论。用理想直线投影（无镜头畸变）成像的相同小球，越靠近边缘沿径向被拉伸得越多，拉伸因子为 $1/\cos\theta$。由 `examples/python/optics_figures.py` 生成。*

- **镜头畸变：** 在固定物距下，由于镜头偏离其投影模型，放大率随视场位置变化。它由 (1.26) 或鱼眼模型描述，可以通过几何重映射（remap）校正。
- **透视：** 由相机位置和物距决定：近处的物体显得更大，广角直线投影图像会拉伸靠近边缘的物体（图 1-17）。理想的无畸变镜头同样会表现出透视；“校正畸变”并不能消除它。Edmund 把放大率随工作距离的变化称为视差（parallax），并将其与畸变区分开 [S3-06]。

## 7. 工程示例

**EX-8，理论。** Brown $k_1=-0.1$，KB4 $k_4=-0.01$：

```python
# Run from examples/python
from optics import calculate

r = calculate("distort", {"model": "brown5", "k1": -0.1, "points": [[0.5, 0.0], [0.3, 0.4]], "r_max": 1.0})
print("Brown k1=-0.1:", r["v"]["points_distorted"], r["v"]["radial_monotonic"])
c = calculate("distortion_curve", {"model": "brown5", "k1": -0.1, "r_max": 1.0, "r_u": [0, 0.5, 1.0]})
print("D% at r_u = 0, 0.5, 1.0:", c["v"]["distortion_pct"], [n[1] for n in c["notes"] if n[0] == "info"])
bad = calculate("distortion_curve", {"model": "brown5", "k1": -0.4, "r_max": 1.0})
print("k1=-0.4 on [0, 1]:", bad["invalid"], bad["notes"][-1], bad["diag"])
kb = calculate("distort", {"model": "kb4", "k4": -0.01, "points": [[1, 0, 1], [0, 0, 1]], "theta_max_deg": 60})
print("KB4:", kb["v"]["points_distorted"], kb["v"]["radial_monotonic"])
print(calculate("undistort", {})["notes"][-1])
```

输出：

```text
Brown k1=-0.1: [[0.4875, 0], [0.2925, 0.39]] True
D% at r_u = 0, 0.5, 1.0: [None, -2.5, -10.0] ['W_MODEL_IDEAL', 'I_DISTORTION_DEF_RADIAL', 'I_PCT_UNDEFINED_AT_CENTER']
k1=-0.4 on [0, 1]: ['r_max'] ['err', 'E_DISTORTION_NONMONOTONIC', 'r_max'] {'r_u_monotonic_limit': 0.9128709291752768}
KB4: [[0.7842610365002678, 0], [0, 0]] True
['err', 'E_UNSUPPORTED_ENTRY', 'entry']
```

在 $r_u=0.5$ 处为 $-2.5$ %（桶形）；中心处为 N/A。$k_1=-0.4$ 的情形在 $[0,1]$ 上被拒绝，并以诊断信息报告极限 0.9129。方向 $(1,0,1)$ 位于 45°（$\pi/4=0.7854$ rad）；$k_4=-0.01$ 使其略微缩短为 0.78426。没有 undistort 入口。

## 计算器 {#calculator}

Tool E 对点、径向曲线和网格计算 Brown–Conrady（k1, k2, k3, p1, p2）和 Kannala–Brandt（k1..k4）**正向**模型。位于声明定义域之外的点不绘制，曲线在 null 值处断开。单调性检查是对径向映射的诊断，而不是可逆性的证明。不提供逆映射。

<div class="timing-calc optics-calc" data-optics-calculator="distortion" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 8. 常见错误

| 错误 | 纠正 |
|---|---|
| 把 $(c_x,c_y)$ 当作图像中心或镜头中心 | 它是光轴与图像相交的位置；应通过标定测量 |
| 不加约定地把 $c_x$ 乘以 $s$ | 根据实际的重采样方式选择半像素或原点约定（或 $u_0$） |
| 调换裁剪和缩放的顺序 | 偏移位于不同的坐标系中；结果不同 |
| 在中心报告 0 % 畸变 | 中心处无定义（0/0） |
| “径向单调，所以可逆” | 切向项可能使二维映射折叠 |
| 用 (1.26) 拟合大视场鱼眼镜头 | 使用鱼眼模型 |
| 把广角拉伸称为“畸变” | 这是透视；无畸变镜头同样会出现 |

## 参考资料

- [S2-01] OpenCV, *Camera Calibration and 3D Reconstruction*（像素约定、系数顺序、内参）。
- [S2-02] OpenCV, *Fisheye camera model*。
- [S2-03] Z. Zhang, IEEE TPAMI 2000（仅书目信息）。
- [S2-04] J. Kannala, S. S. Brandt, IEEE TPAMI 2006（§II）。
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses", 1966（仅书目信息）。
- [S2-08] OpenCV Python tutorial *Camera Calibration*。
- [S3-06] Edmund Optics, *Distortion*（百分比定义；胡子形畸变；对焦依赖性；视差）。
- [S4-04] P. Bourke, *Fisheye types*（二手资料）。

---

[← 上一节：01.8 像差与杂散光](08_Aberrations_and_Stray_Light.md) | [目录](README.md) | [下一节：01.10 主光线角、相对照度、渐晕与色彩阴影 →](10_CRA_Relative_Illumination_Shading.md)
