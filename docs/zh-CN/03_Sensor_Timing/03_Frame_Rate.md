[English](../../en/03_Sensor_Timing/03_Frame_Rate.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/03_Frame_Rate.md)

# 03.3 帧率与计算示例

## 1. 公式

HTS 以像素速率 $f_\text{pix}$ 的周期计数时（03.2）：

$$
T_\text{line} = \frac{\mathrm{HTS}}{f_\text{pix}}
\tag{3.5}
$$

$$
T_\text{frame} = \mathrm{VTS} \times T_\text{line}
\tag{3.6}
$$

$$
\mathrm{FPS} = \frac{1}{T_\text{frame}} = \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{VTS}}
\tag{3.7}
$$

在行长固定的情况下要达到目标帧率，应选取使帧率不超过目标值的最小 VTS：

$$
\mathrm{VTS} = \left\lceil \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{FPS}_\text{target}} \right\rceil,
\qquad H + \mathrm{VBLANK}_\text{min} \le \mathrm{VTS} \le \mathrm{VTS}_\text{max}
\tag{3.8}
$$

| 符号 | 单位 | 说明 |
|---|---|---|
| $f_\text{pix}$ | pixel/s | 像素阵列速率（Linux `V4L2_CID_PIXEL_RATE`） |
| HTS | 像素周期 | 必须与 $f_\text{pix}$ 使用同一时钟计数 |
| VTS | 行 | 整数；由于 (3.8) 向上取整，实际 FPS 等于或略低于目标值。它还必须落在驱动的 VBLANK 步进网格上（例如 imx219 binning 模式中步进为 2 [2]） |
| $\mathrm{VBLANK}_\text{min}$, $\mathrm{VTS}_\text{max}$ | 行 | 因传感器而异；例如 imx219 驱动使用 VBLANK ≥ 32、帧长 ≤ 0xfffe [2] |
| $T_\text{line}$, $T_\text{frame}$ | s | |

**条件与限制。** (3.5)–(3.8) 假设传感器在固定模式下自由运行。当传感器由外部触发（帧时间由触发信号决定）、为长曝光自动延长 VTS，或 HTS 以其他时钟计数时，这些公式不成立。目标帧率按上限处理。如果由 (3.8) 得到的 VTS 小于 $H + \mathrm{VBLANK}_\text{min}$，说明目标高于最大帧率：允许的最小 VTS 给出不超过目标的最高帧率。如果它大于 $\mathrm{VTS}_\text{max}$，说明在当前 HTS 和像素速率下无法达到目标。若有 VBLANK 步进，则把 VTS 向上取整到 $H + \mathrm{VBLANK}_\text{min} + k \cdot \text{step}$ 的下一个取值。VTS 还必须不小于曝光 + 余量（3.12），否则曝光会受限。这些公式也不能说明 MIPI 链路是否承载得了这些数据，这一点要用 (3.9)–(3.10) 来检查。

## 2. MIPI 链路够快吗？

一帧的有效载荷可以用三种单 Lane 比特率来描述。它们要与物理 Lane 速率 $R_\text{lane} = 2 f_\text{link}$（3.1，D-PHY）比较。链路必须达到其中哪一种，取决于发送端在像素阵列与各 Lane 之间如何缓存数据：

$$
R_\text{avg} = \frac{W \times H_\text{tx} \times \mathrm{FPS} \times \text{bpp}}{N_\text{lane}},
\qquad H_\text{tx} = H + N_\text{emb}
\tag{3.9}
$$

$$
\begin{aligned}
R_\text{pix} &= \frac{f_\text{pix} \times \text{bpp}}{N_\text{lane}} \\[6pt]
R_\text{line} &= \frac{W \times \text{bpp}}{N_\text{lane} \times T_\text{line}} = R_\text{pix} \times \frac{W}{\mathrm{HTS}}
\end{aligned}
\tag{3.10}
$$

| 速率 | 名称 | 含义 |
|---|---|---|
| $R_\text{avg}$ | 帧平均有效载荷 | 一帧的有效载荷分摊到整个帧时间。Lane 速率低于它时，无论怎样缓存都**无法**承载该模式。它是其他所有情况的必要条件 |
| $R_\text{line}$ | 行平均有效载荷 | 一行的有效载荷分摊到包括 HBLANK 在内的一个行周期。需要物理行周期 |
| $R_\text{pix}$ | 有效流速率 | 读出一行期间像素阵列产生有效载荷的速率。不能平滑任何速率差的发送端必须达到它。例如，Linux CCS PLL 代码会拒绝阵列像素速率高于 CSI-2 像素速率的配置，除非传感器支持 "FIFO derating"（FIFO 降额）[3] |
| $R_\text{lane}$ | 物理 Lane 速率 | 每条 Lane 上的比特率，D-PHY 为 $2 f_\text{link}$ |

$N_\text{emb}$ 表示每帧额外发送的行数（嵌入数据、光学黑行）。(3.9) 把它们当作与图像同宽度、同位深的行：这是一个**假设**。嵌入数据通常有自己的数据类型和长度，而多曝光或多虚拟通道模式每帧会发送不止一幅图像；对于这些情况，应使用每帧的实际有效载荷和包调度。当 $\mathrm{VTS} \ge H_\text{tx}$ 时 $R_\text{line}/R_\text{avg} = \mathrm{VTS}/H_\text{tx}$，再加上 $W \le \mathrm{HTS}$，有：

$$
R_\text{avg} \le R_\text{line} \le R_\text{pix}
$$

$R_\text{avg}$ 与 $R_\text{line}$ 之差只来自垂直消隐；$R_\text{line}$ 与 $R_\text{pix}$ 之差只来自水平消隐。如果 $H_\text{tx} > \mathrm{VTS}$，该大小关系不成立，行模型也不适用。

**Lane 速率落在各速率之间意味着什么（仅考虑有效载荷）。**

| Lane 速率 | 估算 |
|---|---|
| $R_\text{lane} < R_\text{avg}$ | 无法承载该模式 |
| $R_\text{avg} \le R_\text{lane} < R_\text{line}$ | 只有当数据跨行缓存、并有一部分在垂直消隐期间发出时才可能。所需缓存深度不仅取决于各速率，还取决于发送端如何调度数据包（累计到达量与累计发送量的关系）；它不一定是一整行，本章不对其进行估算 |
| $R_\text{line} \le R_\text{lane} < R_\text{pix}$ | 只有当发送端在一行之内平滑速率（在 HBLANK 期间发送一行的一部分）时才可能 |
| $R_\text{lane} \ge R_\text{pix}$ | 有效载荷可以按像素阵列产生的速度发出 |

这些是有效载荷的带宽**估算**，不是对链路的验证：包头和包尾、LP↔HS 切换、发送端可用的 HS 窗口以及接收端的限制都要另外计入，而实际发送端的缓存方式因传感器而异 **[待核实：以数据手册为准]**。行级速率 $R_\text{line}$ 和 $R_\text{pix}$ 还需要物理阵列时序下的 $f_\text{pix}$ 和 HTS。驱动为其控制而缩放的像素速率（例如 imx219 binning 模式中加倍的 `PIXEL_RATE`，见 03.2）能给出正确的帧时间和 $R_\text{avg}$，但给不出物理行周期；使用这类数值时只能检查 $R_\text{avg}$。 传输行数超过 VTS 时，行模型的速率及设计目标显示 N/A。即使未填写链路频率，仍显示整帧平均有效载荷下限。

**协议开销。** 每个 CSI-2 长包都会附加包头和包尾，并且许多链路每行都有一次 LP↔HS 切换 [4][5]。如果把开销建模为每行一段固定时间 $T_\text{ovh}$，行级要求就变为 $R \ge W\,\text{bpp} / (N_\text{lane}(T_\text{line} - T_\text{ovh}))$，这要求 $T_\text{line} > T_\text{ovh}$。若把固定字节数和切换时间分开计算，则每行有 $R \ge 8\,(B_\text{payload} + B_\text{packet}) / (N_\text{lane}(T_\text{window} - T_\text{switch}))$，其中 $T_\text{window}$ 是该行可用的时间，$T_\text{switch}$ 是 LP↔HS 切换时间；短包（FS/FE，以及可选的 LS/LE）需要各自的时隙。$T_\text{ovh}$、$T_\text{switch}$ 和 $T_\text{window}$ 取决于发送端和接收端的 D-PHY 时序，本章不给出具体数值。本章采用 **$R_\text{line} \times 1.2$ 的设计目标（这是工程假设，不是规范值）**。对于纯固定时间开销，1.2 倍可以覆盖 $T_\text{ovh} \le T_\text{line}/6$，因为 $1.2\,(T_\text{line} - T_\text{ovh}) \ge T_\text{line}$。达到设计目标并不能证明链路可以工作。某一速率对应的链路频率由 (3.1) 得到：对 D-PHY 有 $f_\text{link} = R/2$。

## 3. 计算示例

所有结果均为**理论值**。1080p30 和 4K30 时序采用 CTA-861 视频时序（VIC 34 和 VIC 95，取自 Linux DRM EDID 代码中的列表 [1]），选用它们是因为它们公开发布且易于核实。它们是显示时序，不是传感器配置：其消隐（前沿、同步、后沿）对传感器没有意义，且 HBLANK 只占 HTS 的 12.7%。传感器通常需要大得多的消隐；按 imx219 的最小行长，在 1920 像素宽度下 HBLANK 占 44% [2]。1440p60 这组参数仅为举例而选。imx219 一列使用 Linux 驱动源码中的常量 [2]。

| 量 | 1080p30 | 2560×1440p60 | 4K30 | imx219 1920×1080（驱动常量） |
|---|---|---|---|---|
| 来源 | CTA-861 VIC 34 | 举例 | CTA-861 VIC 95 | Linux `imx219.c` |
| $f_\text{pix}$ | 74.25 Mpixel/s | 252 Mpixel/s | 297 Mpixel/s | 182.4 Mpixel/s |
| $W \times H$ | 1920 × 1080 | 2560 × 1440 | 3840 × 2160 | 1920 × 1080 |
| HTS × VTS | 2200 × 1125 | 2800 × 1500 | 4400 × 2250 | 3448 × 1763 |
| HBLANK / VBLANK | 280 / 45 | 240 / 60 | 560 / 90 | 1528 / 683 |
| $T_\text{line}$ (3.5) | 29.6296 µs | 11.1111 µs | 14.8148 µs | 18.9035 µs |
| $T_\text{frame}$ (3.6) | 33.3333 ms | 16.6667 ms | 33.3333 ms | 33.3269 ms |
| FPS (3.7) | 30.000 | 60.000 | 30.000 | 30.006 |
| 读出时间 $H \times T_\text{line}$ (3.13) | 32.00 ms | 16.00 ms | 32.00 ms | 20.42 ms |
| Lane 数、格式 | 2, RAW10 | 4, RAW10 | 4, RAW10 | 2, RAW10 |
| 单 Lane $R_\text{avg}$ (3.9)，$N_\text{emb} = 0$ | 311.04 Mbit/s | 552.96 Mbit/s | 622.08 Mbit/s | 311.10 Mbit/s |
| 单 Lane $R_\text{line}$ (3.10) | 324.00 Mbit/s | 576.00 Mbit/s | 648.00 Mbit/s | 507.84 Mbit/s |
| $R_\text{line} \times 1.2$（假设余量） | 388.80 Mbit/s | 691.20 Mbit/s | 777.60 Mbit/s | 609.41 Mbit/s |
| 设计目标 $R_\text{line} \times 1.2$ 对应的 $f_\text{link}$ (3.1) | 194.40 MHz | 345.60 MHz | 388.80 MHz | 304.71 MHz |
| 单 Lane $R_\text{pix}$ (3.10) | 371.25 Mbit/s | 630.00 Mbit/s | 742.50 Mbit/s | 912.00 Mbit/s |
| $R_\text{pix}$ 对应的 $f_\text{link}$ (3.1) | 185.63 MHz | 315.00 MHz | 371.25 MHz | 456.00 MHz |

示例说明：

- **链路相关各行的条件。** 所有各行都是针对 D-PHY、无嵌入数据行的有效载荷估算，不是经过验证的链路设置。设计目标一行把假设的 20% 余量以乘法施加于 $R_\text{line}$；采用其他约定会得到不同的数值（以 4K30 为例：$R_\text{avg} \times 1.2$ = 746.50，$R_\text{line} / 0.8$ = 810.00 Mbit/s）。CTA 各列中 $R_\text{pix} < R_\text{line} \times 1.2$，是因为它们的 HBLANK 很小；在这类模式下，恰好工作在 $R_\text{pix}$ 的链路没有留给包开销的时间。请对照传感器和接收端的文档检查。810.00 Mbit/s)?在有效流速率下能否传输数据取决于可用发送窗口和包开销。
- **“2K”有歧义。** 它可能指 2048 × 1080（DCI 2K），也可能指 2560 × 1440（消费类产品中常见）。本例使用 2560 × 1440；在规格书中应写明分辨率，而不是写“2K”。
- **将 1080p30 降到 25 fps**，由 (3.8)：$\mathrm{VTS} = \lceil 74.25\times10^6 / (2200 \times 25) \rceil = 1350$ 行。行时间、读出时间以及行速率 $R_\text{pix}$ 和 $R_\text{line}$ 保持不变，只有 $R_\text{avg}$ 下降。
- **imx219 交叉验证。** 该驱动的 2-Lane 链路频率为 456 MHz，由 (3.1) 得 $R_\text{lane} = 912$ Mbit/s。这恰好等于 $R_\text{pix} = 182.4\,\text{M} \times 10 / 2$：由 (3.2)，RAW10 下总线承载 182.4 Mpixel/s，与阵列像素速率相等。该驱动按 $R_\text{pix}$ 而不是 $R_\text{line}$（507.84 Mbit/s）来配置链路。这是驱动的选择，并不能说明传感器能否缓存。该驱动中的 1080p 模式是对像素阵列的裁剪，因此 20.4 ms 的读出时间只覆盖 1080 行。

## 4. 传感器时序计算器

输入数据手册或驱动中的数值。所有计算都在浏览器中按上述公式完成。结果为理论值；曝光余量、最小消隐、VBLANK 步进、VTS 最大值以及 HTS 所计数的时钟都因传感器而异。可选字段可以留空。无效输入会被标出，并且不显示结果。链路部分给出的是**有效载荷的带宽估算，而不是验证**：其中不包括包开销、可用的 HS 窗口、发送端的缓存以及接收端，计算器也从不报告链路“通过”。

几何参数无效（例如 HTS < W）时，整帧平均速率及其等效链路频率显示 N/A。网页计算器的曝光输入 0 表示零行，曝光时间为零。Python CLI 中，`--exp-lines 0` 或省略 `--exp-lines` 会显示当前输入模式的估算最大曝光。数值输入采用双精度浮点数，极接近阈值的十进制值可能被舍入到该阈值。

<div class="timing-calc" data-timing-calculator>
  <div class="tc-presets">
    <button type="button" data-preset="1080p30">1080p30 (CTA-861)</button>
    <button type="button" data-preset="1440p60">2560×1440p60（举例）</button>
    <button type="button" data-preset="2160p30">4K30 (CTA-861)</button>
    <button type="button" data-preset="imx219">imx219 1080p（驱动常量）</button>
    <button type="button" data-preset="imx219_bin">imx219 1640×1232 binning（驱动，控制域）</button>
  </div>
  <p class="tc-group">传感器时序</p>
  <div class="tc-grid">
    <label>像素速率 f_pix [Mpixel/s]<input data-k="pix" type="text" inputmode="decimal" step="any" min="0" value="74.25"></label>
    <label>HTS（行长）[像素周期]<input data-k="hts" type="text" inputmode="decimal" step="1" min="1" value="2200"></label>
    <label>VTS（帧长）[行]<input data-k="vts" type="text" inputmode="decimal" step="1" min="1" value="1125"></label>
    <label>有效宽度 W [像素]<input data-k="w" type="text" inputmode="decimal" step="1" min="1" value="1920"></label>
    <label>有效高度 H [行]<input data-k="h" type="text" inputmode="decimal" step="1" min="1" value="1080"></label>
    <label>f_pix 与 HTS 的时钟基准<select data-k="basis"><option value="array" selected>物理阵列时序</option><option value="control">控制域（归一化，例如 V4L2 binning）</option></select></label>
    <label>曝光 [行]<input data-k="exp" type="text" inputmode="decimal" step="any" min="0" value="1000"></label>
    <label>曝光余量 [行]<input data-k="margin" type="text" inputmode="decimal" step="any" min="0" value="4"></label>
    <label>最小 VBLANK [行]（可选）<input data-k="minvb" type="text" inputmode="decimal" step="1" min="0" value=""></label>
    <label>VBLANK 步进 [行]（可选）<input data-k="vtsstep" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>最大 VTS [行]（可选）<input data-k="vtsmax" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>目标 FPS，上限（可选）<input data-k="fps" type="text" inputmode="decimal" step="any" min="0" value=""></label>
  </div>
  <p class="tc-group">CSI-2 传输（D-PHY）</p>
  <div class="tc-grid">
    <label>每像素比特数<input data-k="bpp" type="text" inputmode="decimal" step="1" min="1" value="10"></label>
    <label>数据 Lane 数（1–4）<input data-k="lanes" type="text" inputmode="decimal" step="1" min="1" max="4" value="2"></label>
    <label>额外行数 N_emb，假设同宽度（可选）<input data-k="emb" type="text" inputmode="decimal" step="1" min="0" value="0"></label>
    <label>链路频率 [MHz]（可选）<input data-k="link" type="text" inputmode="decimal" step="any" min="0" value=""></label>
    <label>R_line 的设计余量 [%]<input data-k="ovh" type="text" inputmode="decimal" step="any" min="0" value="20"></label>
  </div>
  <table>
    <tr><td data-line-time-label>物理行时间 (3.5)</td><td><span data-o="tline"></span> µs</td></tr>
    <tr><td>帧时间 T_frame (3.6)</td><td><span data-o="tframe"></span> ms</td></tr>
    <tr><td>帧率 (3.7)</td><td><span data-o="fps"></span> fps</td></tr>
    <tr><td>HBLANK / VBLANK</td><td><span data-o="hblank"></span> 像素周期 / <span data-o="vblank"></span> 行</td></tr>
    <tr><td>物理读出跨度 (3.13)，占帧时间比例</td><td><span data-o="readout" data-na></span> ms, <span data-o="duty" data-na></span> %</td></tr>
    <tr><td>首末行偏斜</td><td><span data-o="skew" data-na></span> ms</td></tr>
    <tr><td>曝光时间 (3.11)</td><td><span data-o="exptime"></span> ms</td></tr>
    <tr><td>最大曝光 VTS − 余量 (3.12)</td><td><span data-o="maxexp"></span> 行 = <span data-o="maxexptime"></span> ms</td></tr>
    <tr><td>当前 HTS 下的最大 FPS（VTS = H + 最小 VBLANK）</td><td><span data-o="fps_max"></span> fps</td></tr>
    <tr><td>目标 FPS 对应的 VTS (3.8)，实际 FPS</td><td><span data-o="vts_target"></span> 行, <span data-o="fps_target"></span> fps</td></tr>
    <tr><td>抗闪烁曝光步进：10 ms（50 Hz 市电）/ 8.33 ms（60 Hz 市电）(3.22)</td><td><span data-o="flk50"></span> / <span data-o="flk60"></span> 行</td></tr>
    <tr><td>单 Lane 帧平均有效载荷 R_avg (3.9)，D-PHY 链路频率 (3.1)</td><td><span data-o="mipi_avg" data-na></span> Mbit/s, <span data-o="link_avg" data-na></span> MHz</td></tr>
    <tr><td>单 Lane 行平均有效载荷 R_line (3.10)</td><td><span data-o="mipi_line" data-na></span> Mbit/s</td></tr>
    <tr><td>设计目标 R_line × (1 + 余量)，D-PHY 链路频率 (3.1)</td><td><span data-o="mipi_req" data-na></span> Mbit/s, <span data-o="link_req" data-na></span> MHz</td></tr>
    <tr><td>单 Lane 有效流速率 R_pix (3.10)，D-PHY 链路频率 (3.1)</td><td><span data-o="mipi_pix" data-na></span> Mbit/s, <span data-o="link_pix" data-na></span> MHz</td></tr>
    <tr><td>给定链路频率 → 物理 Lane 速率 (3.1)，总线像素速率 (3.2)</td><td><span data-o="lane_rate"></span> Mbit/s, <span data-o="bus_pix"></span> Mpixel/s</td></tr>
  </table>
  <div data-o="notes"></div>
  <span data-msg="invalid" hidden>输入无效。HTS、VTS、W、H、每像素比特数和 VBLANK 步进请输入不超过 2^53 − 1 的正整数；数据 Lane 数为 1 到 4；像素速率请输入有限的正数；曝光、余量、设计余量、N_emb 和最小 VBLANK 请输入零或正数；可选字段请输入正数。请检查：</span>
  <span data-msg="out_of_range" hidden>某个导出值不是有限数：输入超出范围。</span>
  <span data-msg="blank_negative" hidden>HTS 必须不小于 W，VTS 必须不小于 H：消隐不能为负。不给出目标 VTS 和链路估算。</span>
  <span data-msg="vblank_min" hidden>VBLANK 低于所输入的最小 VBLANK。</span>
  <span data-msg="vts_step" hidden>VTS 不在 H + 最小 VBLANK + k × VBLANK 步进 的网格上。</span>
  <span data-msg="vts_over_max" hidden>VTS 高于所输入的最大 VTS。不给出目标 VTS 和链路估算。</span>
  <span data-msg="margin_ge_vts" hidden>曝光余量不小于 VTS：无法进行任何曝光。</span>
  <span data-msg="exp_over" hidden>曝光超过了 VTS − 余量。视传感器和驱动而定，曝光会被钳位、被拒绝或不被写入，或者 VTS 被延长、帧率下降。</span>
  <span data-msg="packing" hidden>W × 每像素比特数 不是每行整数个字节：请检查该格式的 CSI-2 打包方式。</span>
  <span data-msg="line_time_array" hidden>物理行时间 (3.5)</span>
  <span data-msg="line_time_control" hidden>等效行时间（Equivalent Line Time，3.5）</span>
  <span data-msg="basis_control" hidden>等效行时间是控件计数单位。物理读出跨度及首末行偏斜显示 N/A，帧时间和整帧平均有效载荷仍可计算。</span>
  <span data-msg="fps_capped" hidden>目标高于最大 FPS：使用允许的最小 VTS，帧率保持在目标之下。</span>
  <span data-msg="fps_too_low" hidden>无法达到目标 FPS：需要 VTS 大于最大 VTS。请增大 HTS 或降低像素速率。</span>
  <span data-msg="fps_out_of_range" hidden>目标 FPS 超出范围：所需的 VTS 无法表示。</span>
  <span data-msg="exp_limits_target" hidden>在目标 VTS 下，所输入的曝光已放不下（曝光 + 余量 > VTS）：曝光将受限。</span>
  <span data-msg="link_missing" hidden>信息不足，无法进行链路估算：请输入链路频率。</span>
  <span data-msg="link_mode_invalid" hidden>信息不足，无法进行链路估算：传感器时序有错误。</span>
  <span data-msg="link_below_avg" hidden>Lane 速率低于帧平均有效载荷 R_avg：在此链路频率下无法承载该模式。</span>
  <span data-msg="link_control_basis" hidden>Lane 速率达到 R_avg。信息不足，无法进行行级估算：R_line 和 R_pix 需要物理阵列时序。</span>
  <span data-msg="link_model_na" hidden>H + N_emb 大于 VTS，行模型及其设计目标显示 N/A。请使用实际有效载荷和包调度。</span>
  <span data-msg="link_ge_avg" hidden>估算：R_avg ≤ Lane 速率 < R_line。只有当数据跨行缓存并在垂直消隐期间发出时才可能；缓存深度取决于包调度，此处不作估算。</span>
  <span data-msg="link_ge_line" hidden>估算：R_line ≤ Lane 速率 < R_pix。只有当发送端在一行之内平滑速率时才可能（请查阅数据手册）。</span>
  <span data-msg="link_ge_pix" hidden>估算：Lane 速率 ≥ R_pix。有效载荷可以按像素阵列产生的速度发出；未检查包开销、HS 窗口和接收端。</span>
  <span data-msg="link_margin_short" hidden>Lane 速率低于设计目标 R_line × (1 + 余量)（这是假设，见 §2）。</span>
</div>

## 5. Python

[`examples/python/sensor_timing.py`](../../../examples/python/sensor_timing.py) 实现了 (3.1)–(3.13)，规则与计算器相同（输入检查、时钟基准、VTS 范围与步进、有效载荷估算），并打印上面的表格。不带参数时打印示例；带参数时检查一个模式。它默认使用 2 条 Lane，与计算器相同。

```bash
python examples/python/sensor_timing.py
python examples/python/sensor_timing.py --pix 74.25e6 --hts 2200 --vts 1125 \
    --width 1920 --height 1080 --bpp 10 --lanes 2 --fps 25
```

(3.7) 和 (3.8) 的最小独立实现（脚本本身基于 `Mode` 对象，并且还会检查 VTS 范围）：

```python
import math

def fps(pixel_rate, hts, vts):
    """Eq. (3.7): frame rate in frames/s. hts in pixel periods, vts in lines."""
    return pixel_rate / (hts * vts)

def vts_for_fps(pixel_rate, hts, target_fps):
    """Eq. (3.8): smallest VTS whose frame rate does not exceed the target.
    The caller must still check H + VBLANK_min <= VTS <= VTS_max and the step."""
    if not (math.isfinite(target_fps) and target_fps > 0):
        raise ValueError("target_fps must be finite and > 0")
    x = pixel_rate / (hts * target_fps)
    if not math.isfinite(x):
        raise ValueError("target_fps too small: VTS not representable")
    vts = max(1, math.ceil(x))
    # correct floating-point rounding with the same expression as fps()
    while vts > 1 and fps(pixel_rate, hts, vts - 1) <= target_fps:
        vts -= 1
    while fps(pixel_rate, hts, vts) > target_fps:
        vts += 1
    return vts

print(fps(74.25e6, 2200, 1125))          # 30.0  (CTA-861 VIC 34, theory)
print(vts_for_fps(74.25e6, 2200, 25))    # 1350
```

这两个循环使结果严格按照 `fps()` 的计算方式满足约定：像 1350.0000000000002 这样的浮点噪声不会多加一行，而略低于 25 fps 的目标（例如 33750 / 1350.0000000005）给出 1351，而不是 1350。

## 6. 在硬件上复现帧率

1. 至少连续出流几百帧，读取缓冲区时间戳（V4L2 `struct v4l2_buffer` 的 timestamp，或 ISP 的帧起始时间戳）。
2. 由时间戳计算平均帧周期，并与 (3.6) 比较。应使用平均值，而不是最初几帧：AE 和整条管线可能仍在收敛。
3. 出流过程中回读传感器寄存器中的 HTS/VTS。如果测得的周期与 (3.6) 相差一个固定比例，说明像素速率、HTS 所计数的时钟或消隐所用的有效尺寸有误（03.1、03.2）。如果周期随曝光变化，说明传感器或 3A 环路在延长 VTS（03.9）。

## 参考文献

1. Linux DRM EDID code, CTA-861 mode table (VIC 34: 74.25 MHz, 2200 × 1125; VIC 95: 297 MHz, 4400 × 2250): <https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c>
2. Linux driver `imx219.c` (pixel rate 182.4 Mpixel/s, minimum line length 3448, 1080p default frame length 1763, minimum VBLANK 32, maximum frame length 0xfffe, link frequency 456 MHz): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux kernel source, `drivers/media/i2c/ccs-pll.c` (check "device does not support derating" when `pixel_rate_pixel_array > pixel_rate_csi`; flags `CCS_PLL_FLAG_FIFO_DERATING`, `CCS_PLL_FLAG_FIFO_OVERRATING`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. MIPI Alliance, *CSI-2* and *D-PHY*: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>

---

[← 上一节：03.2 行时序与帧时序](02_Line_and_Frame_Timing.md) | [03 传感器时序](README.md) | [下一节：03.4 曝光与读出 →](04_Exposure_and_Readout.md)
