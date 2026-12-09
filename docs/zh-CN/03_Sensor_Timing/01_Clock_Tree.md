[English](../../en/03_Sensor_Timing/01_Clock_Tree.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/01_Clock_Tree.md)

# 03.1 时钟树

大多数 CSI-2 传感器有两个时钟域。一个驱动**像素阵列和 ADC 时序**，决定行时间和帧率；另一个驱动 **MIPI 发送端**，决定数据离开芯片的速度。两者通常由同一个 PLL 派生，二者之间的输出 FIFO 限制了它们的速率最多能相差多少。有些传感器根本没有单独的输出时钟：Linux CCS PLL 代码中有一个标志位，用于表示传感器 "doesn't have OP clocks at all"（完全没有 OP 时钟）[1]。大多数帧率问题和链路 bring-up 问题，都源于把这两个时钟域里的时钟混为一谈。

## 1. 定义

| 时钟 | 别名 | 含义 | 单位 |
|---|---|---|---|
| 外部时钟 $f_\text{ext}$ | INCK, EXTCLK, MCLK, XCLK | 由 SoC 或晶振提供的参考时钟，作为 PLL 的输入 | Hz |
| PLL 输出时钟 $f_\text{pll}$ | VCO 时钟 | $f_\text{ext}$ 经预分频器分频后，再乘以 PLL 倍频系数 | Hz |
| 像素速率 $f_\text{pix}$ | 像素阵列速率；Linux `V4L2_CID_PIXEL_RATE` | 读出像素阵列的速率，单位为像素/秒。本章中 HTS 以 $f_\text{pix}$ 的周期计数。在 CCS 模型中 $f_\text{pix} = \text{vt\_pix\_clk} \times N_\text{VT lanes}$，因此仅当只有一条像素通路时它才等于 VT 像素时钟 [1] | pixel/s |
| VT 像素时钟 | PCLK, `vt_pix_clk` | VT 支路末端的视频时序时钟 | Hz |
| OP 时钟 | `op_sys_clk`, `op_pix_clk` | 供给 MIPI 发送端和输出 FIFO 的输出时序时钟 | Hz |
| 链路频率 $f_\text{link}$ | `link_freq`, `link-frequencies` | CSI-2 总线时钟的频率。对 D-PHY 有 $f_\text{link} = 1/(2\,\mathrm{UI})$ | Hz |
| Lane 比特率 $R_\text{lane}$ | 单 Lane 数据速率，Mbps/lane | 一条数据 Lane 每秒传输的比特数 | bit/s |

图 3-1 给出了通用结构。命名沿用 Linux CCS 驱动所用的 PLL 模型，该模型 "corresponds to MIPI CCS 1.1"（对应 MIPI CCS 1.1）[2][3]：一个前端（`pre_pll_clk_div`、`pll_multiplier`；双 PLL 传感器还有第二个前端）和两个后端（`sys_clk_div`、`pix_clk_div`），分别对应视频时序（VT）支路和输出（OP）支路。

![图 3-1. 传感器时钟树](../../../assets/03_Sensor_Timing/fig3-1_clock_tree.svg)

*图 3-1. 通用传感器时钟树。VT 支路决定 HTS 所计数的像素速率；OP 支路决定 MIPI 链路速率。*

> **厂商差异。** 寄存器名称、分频器数量，以及 VT 和 OP 是否共用一个 PLL，在不同传感器系列之间都不相同。CCS 模型只是帮助理解的参考，并不描述任何特定传感器。时钟树务必以数据手册为准逐项对应。

## 2. 关系

**PLL。** 在最简单的单 PLL 情况下：

$$
f_\text{pll} = \frac{f_\text{ext}}{\text{pre\_pll\_clk\_div}} \times \text{pll\_multiplier}
$$

随后各支路再对 $f_\text{pll}$ 分频。预分频后的 PLL 输入和 VCO 输出都必须处于数据手册规定的范围内，这些限制因传感器而异。

**链路频率与 Lane 比特率（D-PHY）。** Linux 控制参考将 CSI-2 的 `V4L2_CID_LINK_FREQ` 定义为 $1/(2\,\mathrm{UI})$，其中 UI 是一条 Lane 上一个比特的周期 [4]。D-PHY Lane 在时钟的上升沿和下降沿都传输数据，因此：

$$
R_\text{lane} = 2\,f_\text{link} \qquad \text{(D-PHY)}
\tag{3.1}
$$

设备树 binding 换了一种说法表达同一件事：`link-frequencies` 是 "the actual frequency of the bus, not bits per clock per lane value"（总线的实际频率，而不是每 Lane 每时钟的比特数）[5]。

**总线上的像素速率。** Linux 发送端/接收端指南给出的 CSI-2 总线像素速率为 [6]：

$$
f_\text{pix,bus} = \frac{f_\text{link} \times 2 \times N_\text{lane} \times 16}{k \times \text{bpp}},
\qquad k = 16\ \text{(D-PHY)},\ k = 7\ \text{(C-PHY, 16b/7s)}
\tag{3.2}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $f_\text{link}$ | `V4L2_CID_LINK_FREQ` 的值 | Hz |
| $N_\text{lane}$ | 数据 Lane 数（D-PHY）或 trio 数（C-PHY） | – |
| bpp | 总线上每像素的比特数（RAW10 → 10） | bit |
| $k$ | D-PHY 为 16；C-PHY 为 7（取自 Linux 指南），对应 6-wirestate 16b/7s 编码（在一组三线 trio 上每 7 个符号承载 16 比特）。C-PHY v3.0 新增了 18-wirestate 32b/9s 编码 [10]，(3.2) 不涵盖该编码 | – |

该指南同时提醒，这个总线像素速率 "is not the same thing as"（不等同于）`V4L2_CID_PIXEL_RATE` 报告的像素阵列速率 [6]。阵列速率（VT 域）决定帧时序；总线速率（OP 域）必须足够高才能把数据送出去（03.3）。有些传感器让两者相等，另一些则让链路跑得更快并对行数据做缓存。

## 3. 基于公开驱动源码的计算示例

以下常量来自 Linux 主线驱动，而非数据手册，用于说明上述公式如何对应到实际代码。

| 驱动 | 外部时钟 | 链路频率 | Lane 数、格式 | Lane 比特率 (3.1) | 总线像素速率 (3.2) | 驱动中的 `PIXEL_RATE` |
|---|---|---|---|---|---|---|
| imx219 [7] | 24 MHz（唯一接受的值） | 456 MHz | 2, RAW10 | 912 Mbit/s | 182.4 Mpixel/s | 182.4 Mpixel/s |
| imx290 [8] | 37.125 或 74.25 MHz | 445.5 MHz (1080p) | 2, RAW12 | 891 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |
| imx290 [8] | 37.125 或 74.25 MHz | 222.75 MHz (1080p) | 4, RAW12 | 445.5 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |

imx290 驱动的注释直接写出了这些对应关系，例如 "222.75MHz or 445.5Mbit/s per lane"（222.75MHz，即每 Lane 445.5Mbit/s）[8]，这正是公式 (3.1)。三行中的 Lane 比特率都等于 $f_\text{pix} \times \text{bpp} / N_\text{lane}$：这些驱动按阵列产生像素的速度来设定链路容量（03.3，公式 3.10）。若同一 imx290 链路改用 RAW10，总线像素速率将为 178.2 Mpixel/s，高于阵列速率，即链路尚有余量。ov5640 驱动则反过来，用 `link_freq = pixel_rate * bpp / (2 * num_lanes)` 由像素速率推导链路频率 [9]。

## 4. 驱动中的实现

- 外部时钟频率通常在设备树中给出，并在 `probe()` 中检查。imx219 驱动拒绝 24 MHz 以外的任何值 [7]；imx290 驱动接受 37.125 或 74.25 MHz，并据此配置 `INCKSEL` 寄存器 [8]。
- PLL 配置通常是模式表或链路频率表的一部分，而不是在运行时计算。驱动以只读控制（`V4L2_CID_PIXEL_RATE`）暴露阵列像素速率 [4]。可由用户选择的链路频率以整数菜单控制（`V4L2_CID_LINK_FREQ`）暴露；链路频率不可由用户配置的驱动则 "should report it through the `.get_mbus_config()` subdev pad operation"（应通过 `.get_mbus_config()` 子设备 pad 操作报告）[6]。
- CSI-2 接收端从传感器子设备读取链路频率（"Receiver drivers should use `v4l2_get_link_freq()`"，即接收端驱动应使用 `v4l2_get_link_freq()`），用以配置其 D-PHY 时序 [6]。这个值一旦错误，即使传感器本身工作正常，接收端也可能无法正确接收数据。

## 5. 常见错误与调试

| 现象 | 可能原因 | 检查方法 |
|---|---|---|
| 传感器驱动 probe 失败（"link frequency not supported"），或接收端报错、收不到数据 | `link-frequencies` 写成了比特率（高了 2 倍）。将 DT 与自身频率表比对的驱动（imx219 使用 `v4l2_link_freq_to_bitmap()` [7]）会在 probe 时失败；否则接收端会拿到错误的值 | 将 DT 中的值与 (3.1) 对照；该值是时钟频率 |
| 帧率偏差一个固定倍数 | 像素速率取自错误的时钟域（用了 OP 而非 VT）、忽略了 CCS 模型中的 VT Lane 因子，或传感器用另一个时钟计数 HTS | 用 HTS 实际计数的时钟重新计算（03.2） |
| I²C 无 ACK 或传感器不出流 | 外部时钟缺失或超出范围；PLL 未锁定 | 用示波器测 MCLK 引脚；检查 DT 中的 `clock-frequency`；核对数据手册的上电时序 |
| 只有一种模式能工作 | PLL 表绑定在某一个链路频率上 | 逐个模式检查 PLL 与链路频率的配对 |

## 参考文献

1. Linux kernel source, `drivers/media/i2c/ccs-pll.h` and `ccs-pll.c` (`CCS_PLL_FLAG_NO_OP_CLOCKS`, `CCS_PLL_FLAG_FIFO_DERATING`, `pixel_rate_pixel_array = pix_clk_freq_hz * vt_lanes`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
2. Linux kernel documentation, *MIPI CCS camera sensor driver* (PLL calculator, `struct ccs_pll`): <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
3. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
4. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_LINK_FREQ`, `V4L2_CID_PIXEL_RATE`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
5. Linux device-tree binding `video-interfaces.yaml` (`link-frequencies`, `data-lanes`): <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
6. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
7. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
8. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
9. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
10. MIPI Alliance, *C-PHY* specification overview (6-wirestate 16b7s, 18-wirestate 32b9s since v3.0): <https://www.mipi.org/specifications/c-phy>

---

[03 传感器时序](README.md) | [下一节：03.2 行时序与帧时序 →](02_Line_and_Frame_Timing.md)
