[English](../../en/03_Sensor_Timing/05_Gain_and_Control_Latency.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/05_Gain_and_Control_Latency.md)

# 03.5 增益、分组保持与帧延迟

曝光、增益和帧长是在传感器出流期间通过 I²C 写入的。本节说明各种增益的作用、如何让一组寄存器写入成为原子操作，以及为什么新值会在不同的帧上体现到图像中。

## 1. 模拟增益与数字增益

| | 模拟增益 $G_\text{a}$ | 数字增益 $G_\text{d}$ |
|---|---|---|
| 位置 | ADC 之前（列放大器或 ADC 斜坡） | ADC 之后，做数字乘法 |
| Linux 控制 | `V4L2_CID_ANALOGUE_GAIN`："performed in the analogue domain before A/D conversion"（在 A/D 转换前于模拟域完成）[1] | `V4L2_CID_DIGITAL_GAIN`：通常为 "the control value divided by e.g. 0x100"（控制值除以例如 0x100），因此 0x100 表示无增益 [2] |
| 对 SNR 的影响 | 当放大器之后的读出噪声（ADC、量化）不可忽略时可提升 SNR，因为这部分噪声折算到输入端时要除以 $G_\text{a}$ | 不提升 SNR：信号和噪声被同时放大；输出码值变得稀疏；高光更早饱和（clip） |
| 典型用途 | 弱光下的主要增益 | 精细步进，或在模拟增益达到最大后提供额外范围 |

$$
G_\text{total} = G_\text{a} \times G_\text{d}
\tag{3.15}
$$

$$
G_\text{dB} = 20 \log_{10} G
\tag{3.16}
$$

例如 $G = 16$ 即 24.08 dB。在传感器的线性范围内，图像亮度与 $T_\text{exp} \times G_\text{total}$ 成正比，因此 AE 通常先提高曝光（SNR 最好），再提高模拟增益，最后才用数字增益（[08 3A 算法](../08_3A_Algorithms/README.md)）。

**增益码值到增益值。** 寄存器码值到增益的映射因传感器而异：有的传感器与码值成线性，有的按 dB 步进，有的遵循倒数关系。MIPI CCS 用四个器件常数来描述它。libcamera 把该模型实现为 `gain = (m0 * x + c0) / (m1 * x + c1)`，并说明 "either m0 or m1 shall be zero"（m0 或 m1 必有一个为零）[12]。当 $m_1 = 0$ 时分母为常数 $c_1$，增益与码值 $x$ 成线性：$(m_0 x + c_0)/c_1$；当 $m_0 = 0$ 时增益为 $c_0 / (m_1 x + c_1)$。Linux CCS 文档给出的是同一表达式，但分子没有加括号，并给出条件 "either m0 or c0 will be zero"（m0 或 c0 必有一个为零）[3]。若按通常的运算符优先级字面理解，该表达式是另一个函数（取 $m_0 = 2$、$c_0 = 0$、$m_1 = 0$、$c_1 = 4$、$x = 8$ 时得到 16 而不是 4），而且两个取零条件也不一致。本章未能获得 CCS 规范原文。**[待核实：以 CCS 规范为准]**同一页面还描述了另一种模拟增益模型 `gain = linear * 2 ^ exponent`，由独立的线性部分和指数部分组成 [3]。请使用数据手册中的表格或公式；切勿假定其为线性。

转换增益切换（HCG/LCG、DCG）是第三种增益，作用于像素级。相关内容见 [02 图像传感器](../02_Image_Sensor/README.md) 和 [09 HDR](../09_HDR/README.md)。

## 2. 分组保持：寄存器的原子更新

**问题。** 以 16 位寄存器地址、8 位数据为例，一次 I²C 寄存器写在总线上为 4 字节（器件地址、两个地址字节、数据），约 $4 \times 9 = 36$ 个比特周期。在 400 kHz（Fast-mode）下为 90 µs，计入 START、STOP 以及传输之间的总线空闲时间后约为 93–95 µs（理论值，不考虑时钟延展）。若把曝光（2 字节）、增益（2 字节）和帧长（2 字节）作为六次单独写入来更新，总线上约需 0.54–0.57 ms：在 03.3 的 1080p30 示例中约相当于 18–19 行，在 1440p60 示例中约相当于 49–51 行。利用寄存器地址自动递增写入每个 16 位值（每个值 5 字节）可以稍微缩短这一时间；下面的分组保持写入则会再增加两次传输。在 Linux 中，每次传输还要加上软件开销（驱动、I²C 控制器、调度），而且这部分往往比总线时间更长；应在目标平台上实测。如果恰好有一个帧边界落在这串写入的中间，就会有一帧用上新曝光和旧增益，图像随之闪一下。

**机制。** 许多传感器对曝光、增益和帧长寄存器做双缓冲：写入先进入影子寄存器，生效寄存器在规定的时刻（通常在帧边界附近）更新。哪些寄存器有双缓冲、各自在何处锁存，可能因寄存器和传感器而不同。**分组保持（Group Hold）**（CCS：`grouped_parameter_hold`，寄存器 0x0104 [4][7]；Sony 的例子：imx296 驱动中的 `IMX296_CTRL08_REGHOLD` [8]）通知传感器把所有写入保留在影子寄存器中，直到释放保持，然后在下一个更新点一起生效。应在帧的早期释放保持：如果释放发生在该帧的锁存点之后，整组设置会晚一帧生效。有些传感器还为保持中的分组提供其他启动方式 **[待核实：以数据手册为准]**。

典型序列（名称为通用名称；寄存器请查阅数据手册）：

```text
write GROUP_HOLD = 1
write EXPOSURE (high, low)
write ANALOG_GAIN (high, low)
write FRAME_LENGTH (high, low)
write GROUP_HOLD = 0      -> all values move to the active set at the next update point
```

分组保持让写入成为**原子操作**，但它**并不能**让所有控制在同一帧生效。

## 3. 帧延迟：为什么曝光和增益在不同帧生效

![图 3-5. 生效延迟](../../../assets/03_Sensor_Timing/fig3-5_control_latency.svg)

*图 3-5. 在第 N 帧一起写入的值。曝光延迟为 2、增益延迟为 1 时，第 N+1 帧使用旧曝光和新增益。*

**为什么曝光生效较晚。** 在卷帘快门传感器中，第 N+1 帧的积分在第 N 帧仍在读出时就已开始（图 3-3）。等到新的曝光值在第 N 帧结束时被锁存，第 N+1 帧的前几行已经用旧值开始积分了。第一个能完整使用新值的帧是第 N+2 帧。增益是在读出时施加的，所以可以早一帧生效。上述帧号假设写入（或分组保持的释放）发生在第 N 帧的早期、锁存点之前；写入更晚则一切都推迟一帧。超过一帧的曝光（VTS 被延长）可能会增加延迟。有些传感器会在内部有意延迟增益，使其与曝光同时生效，从而两者延迟相等（见下表中 2/2 的行）。对于延迟为 2 的情况，libcamera 的约定表述为 "parameters set during frame N will take effect for frame N+2"（在第 N 帧设置的参数将在第 N+2 帧生效）[5]。

**公开的数值。** libcamera 为每个传感器记录了从施加控制到在输出中看到效果之间的延迟（"expressed in number of frames"，即以帧数表示）[5]。该来源中的例子：

| 传感器（libcamera 数据库） | 曝光延迟 | 增益延迟 | VBLANK 延迟 |
|---|---|---|---|
| imx219 | 2 | 1 | 2 |
| imx290, imx462 | 2 | 2 | 2 |
| imx477, imx708 | 2 | 2 | 3 |
| ov5647 | 2 | 2 | 2（注释：该传感器运行在增益延迟被 "bumped up to 2"（提高到 2）的模式下；这些延迟被标注为待核实） |
| imx327, ov5640 | 已列出但延迟为空；此时 libcamera 回退到默认值 2 / 1 / 2，并记录 "Assuming unverified defaults"（假定未经验证的默认值）[9] | | |

这些是 libcamera 使用的数值，由其开发者测量或设定，并非数据手册保证。它们可能取决于模式以及驱动如何配置传感器。

**补偿。** 3A 环路必须知道每个设置作用于哪一帧：

- 按各自的延迟提前写入每个控制，使所有值落在同一帧上。libcamera 通过其 `DelayedControls` 辅助类实现这一点 [6]。
- 为每个输出帧标记实际使用的曝光和增益。有些传感器能在嵌入数据行中输出实际生效的值；如果可用，这是最可靠的来源。例如，Raspberry Pi 针对 imx477 的相机辅助代码从嵌入数据中读取曝光（0x0202）和增益（0x0204）[10]；Linux 定义了通用的 CSI-2 基于行的元数据格式来承载这类行 [11]。**[是否支持及格式因传感器而异]**
- 在 AE 环路中，等待延迟过去之后再评估一次调整的效果，否则环路会过冲并振荡。

## 4. 可复现实验：测量延迟

1. 均匀目标，线性模式，固定帧率，关闭 AE。
2. 出流过程中，在分组保持内写入一个大的曝光阶跃（例如 ×2），并用与帧时间戳相同的时钟记录写入时刻，以相对于帧起始的时间表示（接收端的帧起始时间戳，或示波器上的帧同步输出）。仅靠缓冲区序号是不够的：缓冲区出队时距其帧起始已过去很久，因此序号无法说明写入落在传感器帧中的哪个位置。
3. 记录后续各帧 ROI 的平均亮度。第一个呈现完整阶跃的帧给出曝光延迟。出现部分阶跃的帧（顶部行比底部行亮，或相反）则显示了帧内的锁存点。
4. 在帧内的多个写入时刻（早、中、晚）重复该阶跃。在锁存点之后的写入会使结果推迟一帧；两个写入时刻之间结果的变化即可定位锁存点。
5. 若传感器输出嵌入数据，或管线逐帧报告实际生效的数值，检查图像变化是否与这些生效值一致。
6. 用模拟增益阶跃重复，然后两者同时阶跃再做一次。如果组合阶跃出现了一个中间帧，说明两者延迟不同（图 3-5）。

## 5. 调试

| 现象 | 可能原因 |
|---|---|
| AE 调整时出现一帧亮度闪烁 | 曝光和增益延迟不同且未补偿；或未使用分组保持 |
| AE 在目标值附近振荡 | 环路没有考虑帧延迟 |
| 调整后同一帧的顶部和底部亮度不同 | 数值在帧中间被锁存（该寄存器没有双缓冲，或写入跨过了更新点） |
| 增益步进不均匀 | 把非线性的增益码值（§1）当作线性处理 |

## 参考文献

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_ANALOGUE_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_DIGITAL_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
3. Linux kernel documentation, *MIPI CCS camera sensor driver* (user space, analogue gain model): <https://docs.kernel.org/userspace-api/media/drivers/ccs.html>
4. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
5. libcamera, `camera_sensor_properties.cpp` (`SensorDelays`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
6. libcamera, `delayed_controls.cpp`: <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/delayed_controls.cpp>
7. Linux kernel source, CCS register list `drivers/media/i2c/ccs/ccs-regs.asc` (`grouped_parameter_hold`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-regs.asc>
8. Linux driver `imx296.c` (`IMX296_CTRL08_REGHOLD`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx296.c>
9. libcamera, `camera_sensor_legacy.cpp` (`CameraSensorLegacy::sensorDelays()`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_legacy.cpp>
10. Raspberry Pi libcamera, `cam_helper_imx477.cpp` (`expHiReg = 0x0202`, `gainHiReg = 0x0204`): <https://github.com/raspberrypi/libcamera/blob/main/src/ipa/rpi/cam_helper/cam_helper_imx477.cpp>
11. Linux kernel documentation, *Generic line-based metadata formats*: <https://docs.kernel.org/userspace-api/media/v4l/metafmt-generic.html>
12. libcamera, `CameraSensorHelper::AnalogueGainLinear` (internal API documentation, analogue gain model of MIPI CCS): <https://docs.libcamera.org/master/internal-api/structlibcamera_1_1ipa_1_1CameraSensorHelper_1_1AnalogueGainLinear.html>

---

[← 上一节：03.4 曝光与读出](04_Exposure_and_Readout.md) | [03 传感器时序](README.md) | [下一节：03.6 工作模式 →](06_Operating_Modes.md)
