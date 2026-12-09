[English](../../en/03_Sensor_Timing/04_Exposure_and_Readout.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/04_Exposure_and_Readout.md)

# 03.4 曝光与读出

## 1. 卷帘快门传感器如何曝光

卷帘快门传感器没有机械快门。某一行的曝光在该行**复位**时开始，在该行被**读出**时结束。时序发生器运行着两个由同一行计数器（03.2）驱动的行指针：复位指针，以及滞后 $N_\text{exp}$ 行的读指针。因此每一行的积分时间都相同，但相邻行的起始时刻相差一个行时间（图 3-3）。

![图 3-3. 曝光与读出时序](../../../assets/03_Sensor_Timing/fig3-3_exposure_readout.svg)

*图 3-3. 线性模式下卷帘快门传感器连续两帧的曝光（阴影部分）与读出。*

## 2. 曝光时间

$$
T_\text{exp} = N_\text{coarse} \times T_\text{line} + \frac{N_\text{fine}}{f_\text{pix}}
\tag{3.11}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $N_\text{coarse}$ | 粗积分时间（粗曝光） | 行 |
| $N_\text{fine}$ | 精细积分时间（若支持） | HTS 所计数时钟的像素周期（03.2） |
| $T_\text{line}$ | 行时间 (3.5) | s |

MIPI CCS 定义了粗积分时间和精细积分时间参数（Linux CCS 寄存器列表中的 `coarse_integration_time` 0x0202、`fine_integration_time` 0x0200）[1][5]。许多传感器只开放粗曝光部分，或精细部分是固定的。确切的公式、偏移量和单位因传感器而异。

**上限。** 一行的曝光在该行被读出时结束，该行的下一次曝光从它的下一次复位开始。在自由运行的传感器中，每行每帧只读出一次，因此某一帧的复位不能早于同一行上一帧的读出。于是曝光必须容纳在一个帧周期之内，并再减去一个因传感器而异的余量：

$$
N_\text{coarse,max} = \mathrm{VTS} - N_\text{margin}
\tag{3.12}
$$

CCS 将该余量定义为传感器限制（`coarse_integration_time_max_margin`，0x1006），Linux CCS 驱动把曝光最大值设为模拟裁剪高度 + VBLANK − 该余量 [5][6]。公开驱动源码表明，各传感器的细节差异很大：

| 驱动 | 曝光寄存器 | 单位 | 驱动使用的限制 |
|---|---|---|---|
| imx219 [2] | `EXPOSURE` (0x015a) | 行 | 最小 4；最大 = 帧长 − 4（`IMX219_EXPOSURE_OFFSET`）。2×2 模拟 binning 时该控制以输出行为单位：最大 = 帧长 − 8，步进 2，驱动写入的是该值除以 2 |
| imx290 [3] | `SHS1` (0x3020–0x3022, 24 bit, `CCI_REG24_LE`) | 行，**从帧起始处计数** | 驱动写入 `VMAX − exposure − 1`；最大 = VMAX − 2（`IMX290_EXPOSURE_OFFSET`） |
| ov5640 [4] | `AEC_PK_EXPOSURE` (0x3500–0x3502) | 行，写入时左移 4 位（`exposure <<= 4`） | 驱动中有三条不同的规则：V4L2 控制的范围上限为 height + VBLANK − 4；手动曝光只有在小于 `AEC_PK_VTS`（0x350c）+ 当前 VTS 时才会写入，否则跳过写入（`ov5640_set_ctrl_exposure()`）；模式切换时的拍摄曝光换算中，若曝光超过 VTS − 4，则把 VTS 延长到曝光 + 4 |

所以“曝光 = 1000”既可能表示积分 1000 行，也可能表示一个对应 VMAX − 1001 行曝光的快门位置，取决于具体传感器。务必通过驱动或数据手册进行换算。

**超过一帧的曝光。** 如果 $N_\text{coarse}$ 超过 (3.12)，传感器或驱动会将其钳位、拒绝或跳过写入，或者延长 VTS 从而使帧率下降（上表中的 ov5640 一行在同一个驱动的不同路径上展示了这三种行为）。具体是哪一种因传感器和驱动而异。Linux 驱动通常让曝光范围随 VBLANK 变化，因此用户空间应先增大 VBLANK（03.8）。

**短曝光下的量化。** 粗曝光以 $T_\text{line}$ 为步进。在 4K30 示例（03.3）中 $T_\text{line} = 14.81$ µs。目标 125 µs（1/8000 s）相当于 8.44 行，所以传感器只能给出 8 行（118.5 µs，−5.2%）或 9 行（133.3 µs，+6.7%），相邻两档的亮度相差 12.5%。在明亮场景下，AE 必须借助精细积分时间（若可用）或增益来掩盖这些台阶。

## 3. 读出偏斜与卷帘快门畸变

各行的读出相隔一个行时间，因此第一行和最后一行有效行是在不同时刻采集的：

$$
T_\text{readout} \approx H \times T_\text{line}
\tag{3.13}
$$

(3.13) 计的是 $H$ 个行时隙，即读出所占用的时间。第一条与最后一条有效行的读出之间相隔 $(H-1)\,T_\text{line}$，当 $H = 1$ 时为零；两者相差一个行时间，只有在 $H$ 很小时才有影响。对于以 $v_x$ 像素/秒水平运动的物体，跨越 $h$ 行的竖直边缘会产生如下剪切：

$$
\Delta x \approx v_x \times h \times T_\text{line}
\tag{3.14}
$$

对于跨越整个图像高度（$h \approx H$）的边缘，这等于 $v_x \times T_\text{readout}$。

**示例（理论）。** 4K30 示例：$T_\text{readout} = 2160 \times 14.81\ \mu\text{s} = 32.0$ ms。一条跨越整个高度、以 1000 pixel/s 运动的竖直边缘，从顶部到底部约剪切 32 像素；跨越 540 行的边缘约剪切 8 像素。在 imx219 1080p 示例中读出时间为 20.4 ms，同样速度下跨越整个高度的边缘约产生 20 像素的剪切。

读出时间由行时间决定，而不是由曝光决定。短曝光能减小运动模糊，但不能减小卷帘快门剪切。降低 $T_\text{line}$（减小 HTS 或提高像素速率）或减少行数，可以减小这种偏斜/剪切。

## 4. 全局快门

![图 3-4. 卷帘快门与全局快门](../../../assets/03_Sensor_Timing/fig3-4_rolling_global_shutter.svg)

*图 3-4. 卷帘快门：每一行比上一行晚一个行时间开始。全局快门：所有行同时积分，随后电荷被转移到像素内存储节点，再逐行读出。*

| 项目 | 卷帘快门 | 全局快门 |
|---|---|---|
| 曝光开始 | 逐行开始，相隔 $T_\text{line}$ | 所有行同一时刻开始 |
| 运动畸变 | 剪切和果冻效应 (3.14) | 读出不引入畸变（运动模糊仍然存在） |
| 像素 | 较简单（例如 4T） | 需要像素内存储；晶体管更多 |
| 特有问题 | 闪烁条纹（03.7） | 存储节点的寄生光敏感度（PLS）；同等像素尺寸下通常噪声更高或满阱容量更低 |
| 读出 | 逐行 | 全局转移之后仍是逐行读出 |

下一次曝光能否与已存储帧的读出重叠，进而决定长曝光时的最大帧率，取决于全局快门的设计。**[待核实：以数据手册为准]**

## 5. 可复现实验：曝光线性度与偏移

目的：确认传感器的曝光单位、步进和偏移。

1. 固定模拟增益，使用均匀目标（漫射板或积分球），调整镜头或光照强度，使最长曝光仍低于饱和值的约 70%。
2. 在 $N_\text{coarse}$ 的范围内扫描（例如取 16 个值），每个点采集若干帧。
3. 对每个点，逐通道计算中心 ROI 的均值并减去黑电平。
4. 拟合 均值 = $a \cdot N_\text{coarse} + b$。直线只说明响应与控制值成正比，并不能说明单位，因为以微秒计数的控制同样是线性的。非零截距 $b$ 可能是固定的曝光偏移（精细积分时间、隐藏余量），但也可能是黑电平残差或暗电流，因此仅凭它无法确定偏移。斜率随模式变化可能来自不同的控制刻度（如 imx219 binning 模式），也可能来自 binning 中的电荷合并或不同的灵敏度。
5. 单独确定单位：在控制值不变的情况下改变 HTS（从而改变 $T_\text{line}$），检查信号是随 $T_\text{line}$ 缩放（单位：行）还是保持不变（单位：时间）；或者用已知周期的脉冲光源作为时间标尺；或者从寄存器或嵌入数据中读取实际生效的曝光。
6. 换一个 VTS 重复。如果曲线在更低的值处截止，说明最大曝光随 VTS 变化（3.12）。

## 6. 调试

| 现象 | 可能原因 |
|---|---|
| 调节曝光控制时图像亮度不变 | 数值超出范围被钳位，或写入被跳过（因驱动而异）；曝光写入的单位不对；寄存器未锁存（未释放分组保持） |
| 曝光值减小时图像反而变亮 | 快门寄存器是反向的（SHS 类：表示起始位置而非时长） |
| binning 模式下亮度翻倍 | 曝光寄存器未计入 binning 系数 |
| 增大曝光时帧率下降 | 3A 环路（libcamera、HAL）为允许更长曝光而增大了 VBLANK（03.9）；或传感器自动延长了 VTS（因传感器而异）。在许多 Linux 驱动中，曝光控制的范围上限反而是 VTS − 余量，因此数值被限制，而不是延长 VTS [2][3]；ov5640 的手动路径则是跳过写入 [4] |
| 室内灯光下短曝光出现条纹 | 曝光时间不是光源周期的整数倍（03.7） |

## 参考文献

1. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
2. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
4. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
5. Linux kernel source, CCS register list `drivers/media/i2c/ccs/ccs-regs.asc` (`fine_integration_time`, `coarse_integration_time`, `coarse_integration_time_max_margin`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-regs.asc>
6. Linux CCS driver `ccs-core.c` (`__ccs_update_exposure_limits()`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-core.c>

---

[← 上一节：03.3 帧率与计算示例](03_Frame_Rate.md) | [03 传感器时序](README.md) | [下一节：03.5 增益、分组保持与帧延迟 →](05_Gain_and_Control_Latency.md)
