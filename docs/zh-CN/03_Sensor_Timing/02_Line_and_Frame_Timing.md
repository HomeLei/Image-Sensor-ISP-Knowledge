[English](../../en/03_Sensor_Timing/02_Line_and_Frame_Timing.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/02_Line_and_Frame_Timing.md)

# 03.2 行时序与帧时序

每个卷帘快门传感器内部都有一个**时序发生器**：水平计数器按像素周期计数到行长，垂直计数器按行计数到帧长。读出、复位（曝光开始）和输出数据包都由这两个计数器调度。HTS、VTS、HMAX、VMAX、行长和帧长，都是这两个计数器终值的不同叫法。

## 1. 定义

$$
\mathrm{HTS} = W + \mathrm{HBLANK}
\tag{3.3}
$$

$$
\mathrm{VTS} = H + \mathrm{VBLANK}
\tag{3.4}
$$

| 符号 | 含义 | 单位 | 条件 |
|---|---|---|---|
| $W$ | 消隐所参照的有效宽度 | 像素 | 内核指南中为模拟裁剪（analogue crop）尺寸；部分驱动中为输出尺寸（见下方说明） |
| $H$ | 消隐所参照的有效高度 | 行 | 同 $W$ |
| $\mathrm{HTS}$ | 行长：每行总像素周期数 | $f_\text{pix}$ 的像素周期 | 只有和它所计数的时钟一起才有意义 |
| $\mathrm{HBLANK}$ | 水平消隐 | $f_\text{pix}$ 的像素周期 | 有因传感器而异的最小值 |
| $\mathrm{VTS}$ | 帧长：每帧总行数 | 行 | 最小值由 $H$ 加上额外开销决定 |
| $\mathrm{VBLANK}$ | 垂直消隐 | 行 | 调节帧率的常用手段 |

Linux 正是这样划分的：`V4L2_CID_HBLANK` 以像素为单位，`V4L2_CID_VBLANK` 以行为单位，并且 `V4L2_CID_VBLANK` 的说明中写道 "every line has length of the image width plus horizontal blanking at the pixel rate defined by `V4L2_CID_PIXEL_RATE` control in the same sub-device"（每行的长度为图像宽度加水平消隐，按 `V4L2_CID_PIXEL_RATE` 定义的像素速率计），该控制位于同一子设备中 [1]。

> **用哪个宽度和高度？** Linux 相机传感器指南用**模拟裁剪（analogue crop）**尺寸加消隐来定义帧间隔 [6]。部分主线驱动则把消隐控制参照到**输出格式尺寸**，并相应缩放上报的像素速率。在 2×2 模拟 binning 模式下，imx219 驱动写入 `LINE_LENGTH = format width + HBLANK` 和 `FRM_LENGTH = (format height + VBLANK) / 2`，并把 `PIXEL_RATE` 加倍 [3]；ov5640 驱动同样按输出宽度计算 HBLANK [5]。示例（imx219 1640×1232 binning 模式，驱动默认值，理论）：HBLANK 1920，VBLANK 474，`PIXEL_RATE` 364.8 Mpixel/s。用输出尺寸计算，$(1640+1920)(1232+474)/364.8\,\text{M} = 16.65$ ms，与寄存器一致（行长 3560，182.4 MHz，853 行）。若用模拟裁剪尺寸 3280×2464，同一公式得到 41.88 ms，长了 2.52 倍；该比值不等于 binning 系数，因为消隐没有被缩放。应使用驱动消隐所参照的尺寸，并用实测帧率确认（03.9）。

> **控制域与物理时序。** 在这类模式下，`PIXEL_RATE` 与 HTS 这一对数值是控制域的描述：它让 V4L2 控制的计数正确，并给出正确的帧时间，但 $\mathrm{HTS}/f_\text{pix}$（此处为 3560 / 364.8 MHz = 9.76 µs）并不是物理行周期。寄存器给出的行周期为 3560 / 182.4 MHz = 19.52 µs，驱动注释说明 ADC "operates on two lines together" [3]。帧时间和帧平均数据速率可以用控制域数值计算；逐行时序和链路速率则需要该模式的物理时序（03.3，计算器中的时钟基准）。

![图 3-2. 水平与垂直时序](../../../assets/03_Sensor_Timing/fig3-2_hv_timing.svg)

*图 3-2. 一帧按 HTS × VTS 展开。LV 和 FV 表示并行接口上行数据和帧数据何时有效；在 CSI-2 上，帧和行的边界由短包（FS/FE，可选 LS/LE）标记，有效数据由长包承载。*

## 2. 不同厂商的命名

概念是相同的，但寄存器名称及其计数所用的时钟并不相同。下表只使用公开的 Linux 驱动源码；寄存器地址引自驱动，仅用于说明命名，不作为配置参考。

| 命名风格 | 出处 | 行长 | 帧长 | 驱动如何将其与消隐关联 |
|---|---|---|---|---|
| CCS / SMIA 风格 | MIPI CCS [2]；imx219 驱动 [3] | `line_length_pck`；imx219 `LINE_LENGTH_A` (0x0162) | `frame_length_lines`；imx219 `FRM_LENGTH_A` (0x0160) | `LINE_LENGTH = width + HBLANK`, `FRM_LENGTH = height + VBLANK` |
| HMAX / VMAX | Sony 传感器；imx290 驱动 [4] | `HMAX` (0x301c, 16 bit) | `VMAX` (0x3018, 24 bit, 最大 0x3ffff) | `HMAX = width + HBLANK`, `VMAX = height + VBLANK`，像素速率固定为 148.5 Mpixel/s |
| HTS / VTS | OmniVision 传感器；ov5640 驱动 [5] | `TIMING_HTS` (0x380c) | `TIMING_VTS` (0x380e) | `hblank = htot - width`; `VTS = height + vblank` |

以下各项在厂商之间存在差异，必须对照数据手册确认：

- **行长计数的是哪个时钟。** 本章公式假设 HTS 以 $f_\text{pix}$ 的周期计数。驱动总是可以按这种方式呈现这对参数（imx290 就是这样做的，像素速率为常数）。至于数据手册中行长寄存器是以该时钟定义，还是以其他时钟定义（例如输入时钟，或随读出模式变化的时钟），因传感器而异。**[待核实：以数据手册为准]**
- **最小值与步进。** imx219 驱动中最小行长为 3448（2×2 模拟 binning 时为 3560），步进为 8，最小垂直消隐为 32 行 [3]。ov5640 驱动使用的最小垂直消隐为 24、最大 VTS 为 3375，两者都标注了 "FIXME: not documented"（FIXME：无文档依据）[5]。
- **Binning 系数。** 在 2×2 模拟 binning 模式下，imx219 驱动将帧长和曝光寄存器值除以 2，并把上报的像素速率加倍 [3]。只有经过这一换算，并采用 §1 所述的尺寸约定，HTS/VTS 公式才成立。

## 3. 计数器做了什么（硬件视角）

1. 水平计数器以 $f_\text{pix}$ 从 0 计到 HTS−1。每行的前一部分时间里，列 ADC 对选中的行进行转换并把数据移出；其余时间是水平消隐（ADC 建立、行切换、额外开销）。
2. 水平计数器回绕时，垂直计数器加 1。第 0 行到第 $H-1$ 行被读出；第 $H$ 行到 VTS−1 行是垂直消隐。有些传感器会在这段时间内或其前后读出光学黑（OB）行或发送嵌入数据行；它们是否出现在输出中，取决于传感器和模式。
3. **读指针**跟随垂直计数器。**复位指针**（曝光开始）执行相同的序列，但提前 $N_\text{exp}$ 行（03.4）。这就是曝光天然以行为单位计数的原因。
4. 垂直计数器到达 VTS 时，新的一帧开始。写入更大的 VTS 会拉长垂直消隐，而不影响行时间。

## 4. HBLANK 与 VBLANK 的选择

| 改动 | 效果 | 适用场景 |
|---|---|---|
| 增大 VBLANK（VTS） | FPS 降低。行时间、读出偏斜和曝光步进不变。最大曝光变长 | 降低帧率或允许更长曝光的常规做法 |
| 增大 HBLANK（HTS） | FPS 降低。行时间变长，卷帘快门偏斜增大，曝光步进变粗。行数据包之间的间隔变长，行平均数据速率（3.10）降低；Lane 上的比特率不变 | 接收端、ISP 输入或输出 FIFO 跟不上行数据，或要求最小行长时 |
| 减小任一项 | FPS 提高，直到达到最小消隐或链路带宽上限 | 高帧率模式 |

## 5. 调试

- **回读传感器实际使用的值。** 许多传感器会把 HTS/VTS 钳位到最小值，或在曝光过长时自动延长 VTS（具体行为因传感器而异）。开始出流后回读寄存器。
- **检查 width + HBLANK。** 如果驱动写入的是 `width + HBLANK`，而数据手册以另一个时钟计数行长，帧率就会偏差一个固定比例。
- **检查 (3.3) 中所用的有效尺寸。** 应使用驱动消隐控制所参照的尺寸：内核指南中为模拟裁剪尺寸 [6]，imx219 等驱动在 binning 模式下则为输出格式尺寸（§1）。在没有 binning 或缩放的模式下，两者相等。

## 参考文献

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
3. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
4. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
5. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
6. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>

---

[← 上一节：03.1 时钟树](01_Clock_Tree.md) | [03 传感器时序](README.md) | [下一节：03.3 帧率与计算示例 →](03_Frame_Rate.md)
