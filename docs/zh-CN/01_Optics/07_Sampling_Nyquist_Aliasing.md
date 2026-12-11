[English](../../en/01_Optics/07_Sampling_Nyquist_Aliasing.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/07_Sampling_Nyquist_Aliasing.md)

# 01.7 空间采样、奈奎斯特频率与混叠

像素阵列在规则网格上对光学像进行采样。高于奈奎斯特频率的成分并不会丢失；它们会折回，表现为虚假的较低频率（混叠）。光学系统是否会传递这样的频率，取决于光学截止频率与奈奎斯特频率之比，这个比值由一个数 $Q=\lambda N_w/p$ 表示。本页准确说明在理想模型中 $Q$ 告诉了我们什么，以及该模型的适用范围到哪里为止。

> **学习目标**
>
> - 计算奈奎斯特频率和混叠频率，包括合并（binning）之后的情形。
> - 使用 $Q=\lambda N_w/p$ 及其与艾里斑直径、奈奎斯特频率/截止频率的关系。
> - 说明在理想单色正方形点阵模型中 $Q\ge2$ 意味着什么，以及为什么这一结论不能推广到 Bayer 传感器、去马赛克或 ISP 输出。
> - 区分严格的混叠条件与显示的 $Q$ 标签。

## 1. 采样、奈奎斯特频率与混叠频率

$$\nu_s=\frac1p,\qquad \nu_N=\frac1{2p}\tag{1.22}$$

$$\nu_\text{alias}=\left\lvert\nu-k\nu_s\right\rvert,\quad k=\operatorname{round}(\nu/\nu_s)\quad\text{(1-D, principal axis)}\tag{1.23}$$

- $p$ 是采样间距：即原生像素间距，或 $k\times k$ 合并（binning）后的 $kp$；对于跳采（skipping），采样间距增大而孔径不变，因此混叠更严重（第 03.6 节）。
- 点采样会在 $\nu_s$ 的整数倍处复制频谱。$\nu>\nu_N$ 处的分量与 $\nu_\text{alias}$ 处的分量无法区分（图 1-11）。
- 像素孔径模糊（01.6）作用于采样**之前**，它会衰减但不会消除高于奈奎斯特频率的频率成分。

![图 1-11. 混叠](../../../assets/01_Optics/fig1-11_aliasing.svg)

*图 1-11. 理论。在 1 µm 像素间距（奈奎斯特频率 500 cy/mm）下，700 cy/mm 图案的采样值与 300 cy/mm 图案的采样值完全相同。由 `examples/python/optics_figures.py` 生成。*

## 2. Q 参数

$$Q=\frac{\lambda N_w}{p}=\frac{2\nu_N}{\nu_c},\qquad \frac{D_\text{Airy}}{p}=\frac{2j_{1,1}}{\pi}Q=2.4393397825\,Q\tag{1.24}$$

- $\nu_N/\nu_c=Q/2$：奈奎斯特频率与截止频率之比。
- 当 $Q=\pi/(2j_{1,1})\approx0.409947$ 时，艾里斑直径等于一个像素；当 $Q=2$ 时，它约跨 4.88 个像素。
- 以 $\lambda FN/p$ 作为设计参数的做法见于例如遥感领域的工作 [S2-07]（仅摘要）。“$Q=2$ 意味着奈奎斯特频率等于截止频率”可直接由 (1.19) 和 (1.22) 得出。

**F 数、波长和像素间距的作用各不相同。** 三者都进入 $Q$，但：

| 变化 | 截止频率 $1/(\lambda N_w)$ | 奈奎斯特频率 $1/(2p)$ | 其他影响 |
|---|---|---|---|
| 增大 $N_w$ | 降低 | 不变 | 光量减少（$1/N_w^2$，01.3），景深增大 |
| 增长 $\lambda$ | 降低 | 不变 | 取决于场景和滤光片光谱，不能自由选择 |
| 减小 $p$ | 不变 | 升高 | 在给定频率下像素 MTF 更高；每个物理像素的信号更少，单像素 SNR 更低（第 04 章）；相同输出面积下的结果取决于像素的合并方式（第 3 节） |

因此，$Q$ 相同的两个系统具有相同的奈奎斯特频率与截止频率之比，但以 cy/mm 计的分辨率、曝光和噪声并不相同。

## 3. Q 告诉我们什么（理想单色正方形点阵）

以下结论仅在如下条件下成立：理想单色、无像差、非相干成像（光学通带是半径为 $\nu_c$ 的圆），由像素间距为 $p$ 的均匀正方形单色点阵采样。

- **$Q<2$：** $\nu_c>\nu_N$。光学通带的一部分位于第一奈奎斯特区之外，$(\nu_N,\nu_c)$ 内的场景内容可能产生混叠（`W_ALIASING_POSSIBLE`）。更小的像素会提高奈奎斯特频率、改变像素 MTF，并减少区外的能量。
- **$Q\ge2$：** $\nu_c\le\nu_N$。整个圆形通带都位于第一奈奎斯特区之内，因此在这一理想模型中**没有光学能量位于区外，光学通带也不会产生混叠**。更细的像素不会记录到新的空间频率（光学系统不传递任何高于 $\nu_c$ 的频率），并且在这一理想模型中，它们无法进一步减少光学混叠，因为本来就没有光学混叠可减少：$Q=3$ 和 $Q=4$ 的光学混叠都为零。
- 在 $Q=2$ 以上，更细的像素仍会在通带内使像素 MTF 略有提高。它们在信号和噪声上的代价取决于比较的对象（见下文）。这种取舍是否值得是一个工程决策；**$Q=2$ 并不是真实相机的最优点**。它是关于一个理想化系统的定理的边界。

**像素尺寸与 SNR：先说明比较条件。** 假设曝光、量子效率、填充因子和景物照度相同，并且只有光子散粒噪声（相互独立的泊松计数，第 04 章）。用四个像素间距减半、覆盖相同面积的小像素代替一个大像素：

| 量 | 一个大像素 | 四个小像素 |
|---|---|---|
| 平均信号 | 100 e⁻ | 各 25 e⁻ |
| 单个物理像素的 SNR | $\sqrt{100}=10$ | $\sqrt{25}=5$ |
| 四个像素求和后的 SNR（相同传感器面积和输出面积） | — | $100/\sqrt{100}=10$ |

- **按单个物理像素**比较，小像素的 SNR 更低。
- **按相同传感器面积或相同输出面积**比较，在这一理想情况下，四个受散粒噪声限制的信号求和后，SNR 与大像素相同。
- **读出噪声取决于合并方式。** 若四个像素的平均信号均为 $S$，独立读出且每次的读出噪声方差均为 $\sigma_d^2$，数字求和的信号与方差分别为 $4S$ 和 $4\sigma_d^2$，数字平均则分别为 $S$ 和 $\sigma_d^2/4$。把平均值乘以四，换回总电子数尺度时，方差才恢复为 $4\sigma_d^2$。信号与噪声同步缩放时，SNR 不变。简化的电荷域模型先合并电荷再读出一次，只计入一次读出噪声；实际硬件合并不一定如此。暗信号、PRNU、转换增益、填充因子和串扰也会影响结果。
- **满阱容量**属于具体的像素设计，按单个像素比较。较小的像素往往满阱也较小，但像素间距不是唯一因素；合并后信号的饱和电平同样取决于上述比较条件。

本页关于采样的结论与这些噪声条件无关；噪声模型见第 04 章。

由于本模型之外的原因，真实系统在 $Q\ge2$ 时仍可能产生混叠：

- 多色光：较短波长的截止频率更高；只有按波段内最短波长计算的 $Q$ 才能保证带限；
- 稀疏的 Bayer 子点阵（见下文）；
- 去马赛克、缩放（resize）及其他处理；
- 噪声。

### 严格条件与显示标签

计算器对计算得到的 binary64 $Q$ 进行严格比较：`aliasing_possible = (Q < 2)`，只要其为真就发出 `W_ALIASING_POSSIBLE`。**显示标签**则经过舍入：$\lvert Q-2\rvert\le2\times10^{-12}$ 显示为 “Q=2”。因此，略低于 2 的 $Q$ 会被标为 “Q=2”，**同时**保持 `aliasing_possible = true` 并带有警告；标签永远不会抑制它。

## 4. 二维采样与 Bayer 点阵

二维点阵的第一奈奎斯特区是其倒易点阵的 Voronoi 胞（布里渊区）。

| 点阵 | 采样点 | 第一奈奎斯特区 | 主轴极限 | 内切圆半径 |
|---|---|---|---|---|
| 单色正方形 | $(ip,jp)$ | $\lvert\nu_x\rvert,\lvert\nu_y\rvert\le\frac1{2p}$ | $1/(2p)$ | $1/(2p)$ |
| RGGB 绿色（梅花形） | $(i,j)p$，$i+j$ 为偶数 | $\lvert\nu_x\pm\nu_y\rvert\le\frac1{2p}$（菱形） | $1/(2p)$ | $\sqrt2/(4p)$ |
| RGGB 红色或蓝色 | 正方形，间距 $2p$ | $\lvert\nu_x\rvert,\lvert\nu_y\rvert\le\frac1{4p}$ | $1/(4p)$ | $1/(4p)$ |

只有当圆形光学通带的半径 $\nu_c$ 不大于某个区的内切圆半径时，通带才位于该区之内。因此，“$Q\ge2$ 意味着没有光学混叠”**仅对单色正方形点阵**成立；绿色梅花形点阵需要 $Q\ge2\sqrt2$，红/蓝点阵需要 $Q\ge4$（这是理想单色通带下的几何推论，在本页推导）。

示例，$p=1$ µm，频率 $(400,400)$ cy/mm：位于单色区之内；位于绿色菱形之外（$\lvert\nu_x+\nu_y\rvert=800>500$），折叠到 $(-100,-100)$；在红/蓝点阵上同样折叠到 $(-100,-100)$。在主轴上，$(400,0)$ 位于单色区和绿色区之内，对红/蓝点阵则折叠到 $(-100,0)$。

**适用范围。** 这些只是关于子点阵的结论。去马赛克之后伪色如何出现取决于算法（第 07 章）。Tool C 只计算单色、主轴、一维的量，不对 Bayer CFA 或去马赛克建模。

![图 1-12. Q 与奈奎斯特区](../../../assets/01_Optics/fig1-12_q_and_nyquist_zones.svg)

*图 1-12. 理论。(a) 550 nm、$N_w=2.8$、全宽正方形孔径下，奈奎斯特频率处的 MTF 随像素间距的变化；$p=0.77$ µm 时 $Q=2$。(b) $p=1$ µm 时的第一奈奎斯特区以及 $Q=2$ 时的圆形通带：它能放入单色正方形区，但放不进绿色菱形区或红/蓝正方形区。由 `examples/python/optics_figures.py` 生成。*

## 5. 光学低通滤波器

有些相机在传感器前放置双折射光学低通滤波器（OLPF），以抑制高于奈奎斯特频率的能量。关于其结构只找到了二手资料 [S4-02]，因此这里仅作为概念介绍：它是 (1.21) 中的又一个 LSI 级，作用于采样之前。

## 6. 工程示例

**Q 分类，理论。** 500 nm，$N_w=2$；像素间距在 $Q=2$ 附近变化：

```python
# Run from examples/python
from optics import calculate

for pitch in (0.5, 0.55, 0.45, 0.5 + 1e-13):
    r = calculate("diffraction_mtf", {"lambda_nm": 500, "N_w": 2, "pitch_um": pitch, "nu_cy_mm": [700]})
    v = r["v"]
    risk = [n[1] for n in r["notes"] if n[1] == "W_ALIASING_POSSIBLE"]
    print(f"p={pitch!r:<20} Q={v['Q']!r:<20} label={v['regime']} aliasing_possible={v['aliasing_possible']} {risk}")
```

输出：

```text
p=0.5                  Q=2.0                  label=Q=2 aliasing_possible=False []
p=0.55                 Q=1.8181818181818181   label=Q<2 aliasing_possible=True ['W_ALIASING_POSSIBLE']
p=0.45                 Q=2.2222222222222223   label=Q>2 aliasing_possible=False []
p=0.5000000000001      Q=1.9999999999995999   label=Q=2 aliasing_possible=True ['W_ALIASING_POSSIBLE']
```

最后一行是关键：标签显示 “Q=2”，但严格地 $Q<2$，因此混叠风险和警告仍然保留。

**EX-7，合并（binning），理论。** 550 nm，$N_w=2$，原生像素间距 1 µm，然后进行 2 × 2 合并：

```python
# Run from examples/python
from optics import calculate

for pitch in (1.0, 2.0):                   # 1.0 um native, 2 x 2 binning -> 2.0 um sample pitch
    v = calculate("diffraction_mtf", {"lambda_nm": 550, "N_w": 2, "pitch_um": pitch, "nu_cy_mm": [300, 700]})["v"]
    print(f"pitch {pitch} um: Nyquist {v['nyquist_cy_mm']} cy/mm, 300 and 700 cy/mm fold to",
          [round(a, 6) for a in v["alias_cy_mm"]], "cy/mm, Q =", round(v["Q"], 3))
g = calculate("geometry", {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "f_mm": 4, "binning": 2})["v"]
print("binning 2: HFOV", round(g["hfov_deg"], 4), "deg, binned pitch", g["binned_pitch_um"], "um")
```

输出：

```text
pitch 1.0 um: Nyquist 500.0 cy/mm, 300 and 700 cy/mm fold to [300.0, 300.0] cy/mm, Q = 1.1
pitch 2.0 um: Nyquist 250.0 cy/mm, 300 and 700 cy/mm fold to [200.0, 200.0] cy/mm, Q = 0.55
binning 2: HFOV 53.1301 deg, binned pitch 2.0 um
```

合并使奈奎斯特频率减半（500 → 250 cy/mm），而视场角不变；原本可以表示的 300 cy/mm 现在折叠到 200 cy/mm。该结果把合并后的采样视为间距 2 µm 的点采样；合并像素的有效孔径取决于合并方式（**厂商参数**）。

## 计算器 {#calculator}

Tool C 计算艾里斑相关量、截止频率、奈奎斯特频率、$Q$ 及其标签和严格风险标志，以及频率网格上的光学 MTF、像素 MTF 和乘积 MTF。适用范围：理想单色光、轴上、单色正方形点阵的主轴。不对 Bayer CFA 和去马赛克建模。截止频率以上的光学 MTF 绘制为精确的 0。

<div class="timing-calc optics-calc" data-optics-calculator="diffraction_mtf" data-lang="zh"><p>此计算器需要 JavaScript。</p></div>

## 7. 常见错误

| 错误 | 纠正 |
|---|---|
| “一旦艾里斑大于一个像素，更细的像素就没有用了” | 艾里斑直径在 $Q\approx0.41$ 时等于一个像素；应通过 $Q$ 比较截止频率和奈奎斯特频率 |
| “$Q=2$ 是最优设计点” | 它是理想无混叠定理的边界，而不是真实相机的最优点 |
| 把 $Q\ge2$ 套用到 Bayer 传感器 | 绿色需要 $Q\ge2\sqrt2$，红/蓝需要 $Q\ge4$，且去马赛克不在模型之内 |
| 对宽波段按 550 nm 计算 $Q$ | 短波长的截止频率更高 |
| 因为标签显示 “Q=2” 而隐藏警告 | 严格判据是 $Q<2$；标签是经过舍入的 |
| 把混叠计入 MTF 乘积 | 采样不是 LSI 级 |

## 参考资料

- [S3-17] Opticks documentation（奈奎斯特频率 $1/(2p)$）。
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*（“two pixels per line pair”）。
- [S2-07] R. D. Fiete, *Optical Engineering* 38(7), 1999（λFN/p；书目记录和摘要）。
- [S4-02] Wikipedia, *Anti-aliasing filter*（二手资料；仅用于 OLPF 概念）。
- Bayer 点阵的二维区阈值在本页推导。

---

[← 上一节：01.6 PSF、LSF 与 MTF](06_PSF_LSF_MTF.md) | [目录](README.md) | [下一节：01.8 像差与杂散光 →](08_Aberrations_and_Stray_Light.md)
