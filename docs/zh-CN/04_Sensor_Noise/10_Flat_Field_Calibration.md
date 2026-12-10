[English](../../en/04_Sensor_Noise/10_Flat_Field_Calibration.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/10_Flat_Field_Calibration.md)

# 04.10 平场校准

平场是一叠对均匀照明、离焦目标拍摄的帧。其平均图像显示了各像素对同样的光响应有多强：即光响应非均匀性（PRNU）。本节说明如何把平场帧叠和暗场帧叠转换为 PRNU 值和逐像素增益图（规程 B），两种公开流程各自扣除什么，哪些校正需要确认噪声为白噪声，以及为什么增益图并不自动就是传感器的属性。

> **学习目标**
>
> - 区分 PRNU 流程 A（分别求空间方差，EMVA 路径）和流程 B（逐像素暗模板，工程方法），避免把 DSNU 扣除两次。
> - 在与实测方差相同的域中应用 EMVA 高通滤波、9 格边缘裁剪和有限区域中心化系数 $c_R(H)$。
> - 说明时间残差校正何时为 N/A，并把亮场和暗场的白噪声检查分开。
> - 区分增益图（校正乘数）和响应图，并随增益图一起报告模板噪声。
> - 把图案相关性诊断和分块均匀性代理指标理解为描述性的工程提示。

## 1. 平场帧叠包含什么

把像素 $i$ 的平均平场图像和平均暗图像写作

$$
\begin{aligned}F_i&=\mu_\text{net}(1+p_i)+d_i\\&\quad+\text{temporal residual}\\D_i&=d_i+\text{temporal residual}\end{aligned}
$$

其中 temporal residual 即时间残差，$p$ 是 PRNU 图案（相对值），$d$ 是包含黑电平的暗图案（DSNU），$\mu_\text{net}$ 是平均净信号。EMVA 1288 在经过高通滤波的平均图像上定义这两种非均匀性 [R1, §8.3, Eq. (66)(67), p.30]：

$$
\mathrm{DSNU}_{1288}=\frac{s_{y.\text{dark}}}{K}\ [\text{e}^-],\qquad
\mathrm{PRNU}_{1288}=\frac{\sqrt{s^2_{y.50}-s^2_{y.\text{dark}}}}{\mu_{y.50}-\mu_{y.\text{dark}}}\ [\%]
\tag{4.21, 4.22}
$$

$$
s_y^2=s^2_{y.\text{dark}}+\mathrm{PRNU}_{1288}^2\,(\mu_y-\mu_{y.\text{dark}})^2
\tag{4.23}
$$

(4.23) 即 EMVA Eq. (68) [R1, §8.5, p.30]：空间方差随信号的**平方**增长，而时间散粒方差只随信号线性增长（04.5，04.7）。它忽略了暗图案与光响应图案之间的任何协方差。

平均图像中仍含有时间噪声。对于 $L$ 幅独立帧，实测空间方差会偏高 $\sigma_y^2/L$ [R1, Eq. (36), p.14]：

$$
s^2_{y.\text{stack}}=s^2_{y.\text{measured}}-\sigma_y^2/L
\tag{4.19}
$$

**数据（规程 B）。** 一个约为饱和 50 % 的平场帧叠，$L_B\ge100$ 帧（EMVA 称 $L=100$–500 为典型值 [R1, §8, p.29]；最少 100 帧是项目规则），以及一个曝光时间、温度和设置均相同的暗场帧叠，$L_D\ge16$ 帧（项目规则）。平场帧叠中不应有任何像素达到白电平 $W$。另外两个分别约为饱和 25 % 和 75 % 的平场帧叠，各 $L\ge32$ 帧，用于检查 PRNU 是否随信号变化（项目规则）。

![图 4-7. 暗场与平场的采集和处理流程](../../../assets/04_Sensor_Noise/fig4-7_dark_flat_workflow.svg)

*图 4-7. 暗场与平场的采集和处理流程。概念。规程 A（暗场）提供匹配的暗场数据和主模板，规程 B（平场）提供 PRNU 流程和增益图，规程 C 把 PTC 点交给规程 F。由 `examples/python/sensor_noise_figures.py` 生成。*

## 2. 两种 PRNU 流程

![图 4-9. PRNU 流程 A 与流程 B](../../../assets/04_Sensor_Noise/fig4-9_prnu_paths.svg)

*图 4-9. PRNU 流程 A 与流程 B。概念。流程 A 分别对平场均值和暗场均值滤波，从各自中心化后的空间方差中扣除各自的时间残余 $c_R(H)\,\sigma^2/L$，再只扣除一次暗场空间方差；流程 B 逐像素扣除匹配的暗模板 $G=\bar F-\bar D$，扣除残余 $c_R(H)(\sigma_B^2/L_B+\sigma_D^2/L_D)$，之后不再扣除 DSNU。$c_R(H)$ 是 §3 的有限 ROI 系数，不是单点系数 $h$。由 `examples/python/sensor_noise_figures.py` 生成。*

**流程 A：空间方差相减（EMVA Eq. (67) 路径）。** 分别对平场帧叠和暗场帧叠求平均；不要逐像素相减。用同一个高通滤波器 $H$（§3）对两幅均值图像滤波，各自用自己的时间残差 $c_R(H)\,\sigma^2/L$ 校正，然后取

$$
s^2_F=\operatorname{var}_R(H\bar F)-c_R(H)\frac{\sigma_B^2}{L_B},\qquad
s^2_D=\operatorname{var}_R(H\bar D)-c_R(H)\frac{\sigma_D^2}{L_D},\qquad
\mathrm{PRNU}_A=\frac{\sqrt{s^2_F-s^2_D}}{\mu_F-\mu_D}.
$$

$\operatorname{var}_R$ 是保留区域 $R$ 上中心化后的空间方差，$c_R(H)$ 是 §3 的有限 ROI 系数，不是 (4.23a) 的单点系数 $h$。暗场空间方差在这里只扣除**一次**。输出：`prnu_emva_flow_a`，给出 $K$ 时还有由校正后暗场方差得到的 `dsnu_e`。

**流程 B：逐像素暗模板（工程方法，不是 EMVA）。** 用来自规程 A 的主暗帧 $\bar D$（曝光时间、温度和设置均相同）构造 $G_i=\bar F_i-\bar D_i=\mu_\text{net}(1+p_i)+e_i$。暗图案 $d_i$ 逐像素抵消，$e_i$ 中只剩两个帧叠的时间残差。对于相互独立的帧叠，校正后的总方差为

$$
s^2_{G,\text{corr}}=s^2_G-c_R(H)\left(\frac{\sigma_B^2}{L_B}+\frac{\sigma_D^2}{L_D}\right),\qquad
\mathrm{PRNU}_B=\frac{\sqrt{s^2_{G,\text{corr}}}}{\bar G},
$$

全频带结果取 $H=I$。输出：`prnu_template_flow_b_highpass` 和 `prnu_template_flow_b_fullband`。**DSNU 不再重复扣除**：它已经从差值图像中消除了。工具 `prnu_flow_b` 没有 DSNU 参数。

扣除顺序可以用模型的理想化数值来检验（理论；$\mu_\text{net}=1000$ DN，光响应方差 100 DN²，DSNU 方差 4 DN²，残差 5.04 和 0.25 DN² 直接给定；`stack_correct` 可复现每一步）：

| 流程 | 实测空间方差 (DN²) | 扣除量 (DN²) | PRNU |
|---|---|---|---|
| A，平场 / 暗场 | 109.04 / 4.25 | 5.04 / 0.25，然后取差 | 1 % |
| B，差值图像 | 105.29 | 5.04 + 0.25 | 1 % |
| B，再次扣除 DSNU 4（错误） | 105.29 | 5.04 + 0.25 + 4 | 0.97980 % |

当 $p$ 与 $d$ 不相关时，流程 A 和流程 B 的期望相同。当两者相关时，流程 A 会多出交叉项 $2\operatorname{Cov}(\mu_\text{net}p,d)$，而 EMVA 的方差模型中没有这一项。用一个相关系数为 +1 / −1 的四像素构造，流程 A 给出 1.1832 % / 0.7746 %，流程 B 给出 1 %（理论；真值 1 %）。因此这两个输出使用不同的名称，不得混用。如果流程 A 中的 $\bar D$ 和流程 B 中的模板来自同一个暗场帧叠，它们的误差是相关的，两者一致并不构成独立的交叉验证。

## 3. 高通滤波、边缘裁剪与有限区域中心化

EMVA 用高通滤波去除照明不均匀性：依次应用 7×7 盒式滤波、11×11 盒式滤波和 3×3 二项式滤波，得到平滑图像，再从原图中减去它 [R1, §8.1, p.29]。可分离核 $k$ 每个轴有 19 个抽头，2D 中心系数为 $1/121$。对于独立白噪声，$H=\delta-k$ 的一个输出点的方差系数为

$$
h=1-2k_0+\sum k_j^2=\frac{555\,977\,745}{562\,448\,656}\approx0.988495
\tag{4.23a}
$$

$h$ 是逐点系数。对**总空间方差**的校正还必须考虑在有限个保留输出点上做的中心化。对于固定掩膜、有效区域选择 $R$、$n$ 个输出点以及中心化矩阵 $P=I-\mathbf 1\mathbf 1^\top/n$：

$$
c_R(H)=\operatorname{tr}(PRHH^\top R^\top)/n=h-\|H^\top R^\top\mathbf 1\|^2/n^2,\qquad c_R(I)=1-1/n .
$$

亮场和暗场各用自己的 $\sigma^2/L$ 校正。常数和线性斜坡经过 $H$ 后在有效区域内为零，因此平滑的照明梯度会消失，真实的低频 PRNU 和镜头阴影也一并消失。

**关于区域的项目规则。** EMVA 没有规定滤波器的边界处理。本项目只保留有效卷积区域：**每个 CFA 通道图像的每一侧裁掉 9 格**（在 RAW 坐标中为 18 个像素）。裁剪后矩形至少应为 **64×64**，并且在应用固定缺陷掩膜后至少应剩下 **4096** 个点；否则工具返回 `E_ROI_TOO_SMALL`。被掩膜的像素在卷积窗口内保留其原始码值。滤波后只去掉被掩膜的中心输出点；不做插值，被掩膜像素对邻域的影响仍然存在。流程 A 和流程 B 使用相同的域、ROI 和掩膜，并且只比较它们的高通结果。

对于无掩膜的 78×78 有效区域，两个系数几乎没有差别，但工具始终使用 $c_R$：

```python
import numpy as np
from sensor_noise.flat_calibration import centered_white_factor

h, c = centered_white_factor(np.ones((78, 78), bool), True)
print("h = %.6f, c_R(H) = %.6f, c_R(I) = %.6f"
      % (h, c, centered_white_factor(np.ones((78, 78), bool), False)[1]))
```

输出：`h = 0.988495, c_R(H) = 0.988487, c_R(I) = 0.999836`。

## 4. 白噪声条件

残差 $c_R(H)\sigma^2/L$ 只对白噪声严格成立：各像素方差相等，没有行、列或其他空间相关，各帧相互独立。这些条件要**对亮场帧叠和暗场帧叠分别**检查。暗场帧叠的检查不能代替平场帧叠的检查，后者可能有自己的问题（照明闪烁在卷帘快门下表现为行条纹、漂移）。流程 B 还要求亮场帧叠与暗场帧叠相互独立。

因此这些工具接受显式标志：`light_noise_white`、`dark_noise_white`，流程 B 还有 `stacks_independent`。只要有任何一个标志为 false 或未知，校正后的 PRNU 就为 `null`（N/A），并附带 `E_CORRELATED_NOISE_UNSUPPORTED`，只报告未校正的方差。行、列和像素分量没有相应的校正，为 N/A。校正后的差值为负时不做截断：PRNU 为 N/A，并发出 `W_NEGATIVE_COMPONENT`。

## 5. 增益图与响应图

流程 B 还为每个通道给出逐像素的图。两者互为倒数：

| 图 | 定义 | 用途 |
|---|---|---|
| 响应图 $r_i$（`response_map`） | $G_i/\bar G$ | 像素 $i$ 相对于均值的响应强度 |
| 增益图 $c_i$（`gain_map`），即校正乘数 | $\bar G/G_i=1/r_i$ | 把扣除暗场后的帧乘以 $c_i$ 使其平坦 |

示例（理论）：$G=[90,110,100,100]$ 给出 $c=[10/9,\,10/11,\,1,\,1]$ 和 $r=[0.9,\,1.1,\,1,\,1]$。$G_i\le0$ 的像素为 `null` 并被计数。

**模板噪声。** 有限帧叠的时间残差被固化到图中。它在每个像素上的相对方差约为 $(\sigma_B^2/L_B+\sigma_D^2/L_D)/G_i^2$，对 §2 的模型数值而言为 $5.29\times10^{-6}$（相对 SE 0.23 %）。该近似假设 $G_i$ 接近均值，并忽略了 $\bar G$ 的误差。在之后用同一张图校正的帧中，这一误差**不会被平均掉**，因此工具随图一起报告 `gain_map_rel_se`（仅当白噪声标志成立时）。

**增益图包含什么。** 全频带的图包含照明不均匀性和镜头阴影，而不仅仅是传感器 PRNU。EMVA PRNU（高通）和全频带校正图回答的是不同的问题，应分别报告。

## 6. 图案相关性诊断

流程 A 假设 PRNU 图案与 DSNU 图案不相关。用同一个模板来检验这一点是有偏的：

$$
\begin{aligned}&E[\operatorname{Cov}(F-D,D)]\\&\quad=\operatorname{Cov}(\text{PRNU pattern},\\&\qquad\quad\text{DSNU pattern})-\sigma_D^2/L_D\end{aligned}
$$

因此即使图案不相关，也会出现虚假的负协方差（$\sigma_D^2=4$、$L_D=16$ 时为 −0.25 DN²；理论）。

因此 `pattern_correlation` 要求一个独立的暗场帧叠 $D_2$，它既不与平场帧叠共享帧，也不与模板 $D_1$ 共享帧，并且没有可见的漂移。没有这一证据时，状态为 `undetermined`。有这一证据时，工具在相同的滤波、掩膜和 ROI 下报告 $\widehat{\operatorname{Cov}}(\bar F-\bar D_1,\bar D_2)$，以及带符号的效应比 $2\widehat{\operatorname{Cov}}/V_B$，其中 $V_B>0$ 是同一域中校正后的流程 B 方差。该结果是**描述性的**：没有对滤波后空间图案的有效样本量建模，因此标准误差和显著性为 N/A（`null`）。效应比的绝对值超过 0.10 时给出启发式警告 `W_PATTERN_CORRELATION`（项目规则）。比值低于 0.10 并不能证明相关性为零。

## 7. 照明均匀性

对于其无镜头测量装置，EMVA 建议传感器上的辐照度不均匀性 $\Delta E\le3\,\%$ [R1, §6.1, Eq. (47), p.18–19]。应使用经过校准的光电探测器在传感器平面内扫描来测量 $\Delta E$。图像本身无法把照明与镜头和传感器区分开：`tile_uniformity` 报告各分块均值的相对离散度 $(\max-\min)/\text{mean}\times100$，仅作为代理指标（`I_UNIFORMITY_PROXY`）。分块均值 [98, 100, 102, 100] 给出 4.0 %。当光电探测器显示 $\Delta E>3\,\%$ 时，流程 B 的增益图不得用作传感器 PRNU 校正图。

## 8. Python 示例：在合成数据上运行流程 B

该示例构造一个 CFA 通道（96×96 像素，裁剪后为 78×78），带有 1 % 的 PRNU 图案、在黑电平 64 之上方差为 4 DN² 的 DSNU 图案、$\mu_\text{net}=1000$ DN 以及白色时间噪声（$\sigma_B^2=504$，$\sigma_D^2=4$ DN²）。所有数值均为**仿真**值；白噪声标志为 true，因为数据按构造就是白噪声。

```python
import numpy as np
from sensor_noise.flat_calibration import prnu_flow_a, prnu_flow_b, pattern_correlation

rng = np.random.Generator(np.random.PCG64(4))
H = W = 96                                     # one CFA channel; 78 x 78 after the 9-cell crop
p = rng.normal(0, 0.01, (H, W))                # PRNU pattern, 1 %
d = 64 + rng.normal(0, 2, (H, W))              # DSNU pattern (variance 4 DN^2) on BL 64
def stack(mean, var, L):                       # white, independent temporal noise
    return np.rint(mean + rng.normal(0, var**0.5, (L, H, W))).astype(np.uint16)
flat = stack(1000 * (1 + p) + d, 504, 100)     # mu_net = 1000 DN, L_B = 100
dark1 = stack(d, 4, 16)                        # master dark D1, L_D = 16
dark2 = stack(d, 4, 16)                        # independent dark D2, diagnostics only
ok = dict(white_level=4095, light_noise_white=True, dark_noise_white=True)

b = prnu_flow_b(flat, dark1.mean(axis=0), 16, 4.0, stacks_independent=True, **ok)["v"]
s2 = b["s2_corrected_dn2"]["fullband"]
print("flow B full-band  %.4f %%" % (100 * b["prnu_template_flow_b_fullband"]))
print("flow B high-pass  %.4f %%" % (100 * b["prnu_template_flow_b_highpass"]))
print("wrong: DSNU 4 subtracted again  %.4f %%"
      % (100 * b["prnu_template_flow_b_fullband"] * (1 - 4 / s2) ** 0.5))
a = prnu_flow_a(flat, dark1, K_dn_per_e=0.5, **ok)["v"]
print("flow A high-pass  %.4f %%,  DSNU %.3f e-" % (100 * a["prnu_emva_flow_a"], a["dsnu_e"]))
print("gain map x response map = %.6f, rel. SE of gain map %.4f"
      % (b["gain_map"][5][7] * b["response_map"][5][7], b["gain_map_rel_se"][5][7]))

u = prnu_flow_b(flat, dark1.mean(axis=0), 16, 4.0, white_level=4095)   # whiteness unknown
print(u["v"]["prnu_template_flow_b_fullband"], u["notes"])

pc = pattern_correlation(flat.mean(axis=0) - dark1.mean(axis=0), dark2, independent=True,
                         frame_ids_light_dark1=list(range(116)),
                         frame_ids_dark2=list(range(116, 132)),
                         corrected_b_variance=b["s2_corrected_dn2"]["highpass"])["v"]
print(pc["status"], "effect ratio %.4f," % pc["effect_ratio"], "significance:", pc["significance"])
```

输出：

```text
flow B full-band  0.9905 %
flow B high-pass  0.9761 %
wrong: DSNU 4 subtracted again  0.9701 %
flow A high-pass  0.9779 %,  DSNU 3.998 e-
gain map x response map = 1.000000, rel. SE of gain map 0.0023
None [['err', 'E_CORRELATED_NOISE_UNSUPPORTED', 'prnu_template_flow_b']]
descriptive effect ratio 0.0051, significance: None
```

- 图案本身是对 9216 个像素的一次随机抽样，因此不同随机种子下的估计值在 1 % 附近散布。高通值低于全频带值，部分原因是 $H$ 也会衰减白色的 PRNU 图案（平均衰减为 $\sqrt h$ 倍）。
- 再次扣除 DSNU 会使结果偏低，与 §2 的表格一致。
- 白噪声性未知时，校正值为 N/A，而不是悄悄给出一个未校正的数。

## 9. 大数组

默认情况下，`prnu_flow_b` 以嵌套 Python 列表返回各图，无效像素为 `None`；该接口为兼容而保留。`array_output=True` 返回数值相同的 NumPy 掩码数组：

```python
import numpy as np
from sensor_noise.flat_calibration import prnu_flow_b

flat = np.full((2, 128, 128), 1064, np.uint16)  # constant frames: structure only
dark = np.full((128, 128), 64.0)
kw = dict(white_level=4095, light_noise_white=True, dark_noise_white=True,
          stacks_independent=True, highpass="fullband")
arr = prnu_flow_b(flat, dark, 2, 0.0, array_output=True, **kw)["v"]
lst = prnu_flow_b(flat, dark, 2, 0.0, **kw)["v"]
print(type(arr["gain_map"]).__name__, arr["gain_map"].shape, type(lst["gain_map"]).__name__)
print("same values:", np.array_equal(arr["gain_map"].filled(np.nan), np.array(lst["gain_map"], float)))
```

输出：`MaskedArray (128, 128) list` 和 `same values: True`。只在 JSON 边界处调用 `tolist()`（被掩码的样本变为 `null`），数值计算和 NPY 导出时保持数组形式。两种接口的速度并不相同。在一台机器上的一次单独观察中，对两幅 2048×2048 的常数帧做全频带处理，`array_output=True` 用时 0.26 s，默认列表约用 57 s。这只是理想化输入下的一次测量，不能推广到其他尺寸、数据或机器。

## 10. 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 从流程 B 的差值图像中扣除 DSNU 方差 | PRNU 偏低（§2 中为 0.97980 % 而不是 1 %） | 流程 B 只扣除时间残差 |
| 高通滤波后仍用全频带的 $\sigma^2/L$ 校正 | 残差错误 | 对相同的滤波器、ROI 和掩膜使用 $c_R(H)$ |
| 把暗场帧叠的白噪声检查用于平场帧叠 | 平场帧叠中的闪烁或漂移未被发现 | 分别检查每个帧叠；否则报告 N/A |
| 模板和相关性检查使用同一个暗场帧叠 | 虚假协方差 $-\sigma_D^2/L_D$ | 使用独立的 $D_2$，不共享帧 |
| 把全频带增益图称为“传感器 PRNU” | 其中包含照明和镜头阴影 | 分别报告高通 PRNU 和全频带图；检查 $\Delta E$ |
| 把分块均匀性当作 $\Delta E$ | 传感器和镜头的图案被算作照明 | 在传感器平面内用光电探测器扫描 |

## 11. 条件与局限

- 线性相机，PRNU 与信号电平无关，单一增益和模式，无 ISP 处理；每个 CFA 通道分别处理。
- EMVA 没有规定滤波器的边界处理；9 格裁剪、64×64 和 4096 点的最小值以及掩膜规则都是项目规则。
- 工具的结果是工程分析。它们不是 EMVA 1288 测量，也不声称合规。本页没有使用任何硬件数据。
- DCNU 和满阱容量非均匀性不在 EMVA 的范围内 [R1, §4, p.13]，也不在本页范围内。

下一步：匹配的暗场数据来自 04.9，行/列/像素分解来自 04.5，用于以电子计 DSNU 的增益 $K$ 来自 04.11。

## 参考文献

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 章节和公式均引自该 PDF 正文；其附录 E.3 中的理论推导未详细阅读。

---

[← 上一节：04.9 暗场校准](09_Dark_Frame_Calibration.md) | [04 传感器噪声](README.md) | [下一节：04.11 噪声参数拟合 →](11_Noise_Parameter_Fitting.md)
