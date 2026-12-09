[English](../../en/03_Sensor_Timing/09_Troubleshooting.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/09_Troubleshooting.md)

# 03.9 问题排查

传感器时序 bring-up 中的大多数问题可归为四类。每一节列出现象、按可能性排序的原因，以及确认步骤。公式编号均指本章公式。

## 1. 帧率不对

**现象。** 实测 FPS 与计算值不符；FPS 偏差一个固定比例（×2、×0.5、1.001……）；增大曝光时 FPS 下降；FPS 随模式变化，但与预期不一致；帧间隔在两个值之间跳变。

| 原因 | 确认方法 |
|---|---|
| 像素速率取自错误的时钟域（用了 OP 而非 VT），或 HTS 以另一个时钟计数（03.1、03.2） | 实测 FPS 与计算 FPS 之比是一个简单的整比值（例如 2 或 1.25）；按数据手册所述 HTS 计数的时钟重新计算 |
| 传感器把 HTS/VTS 钳位到最小值，或按步进取整 | 开始出流后回读行长/帧长寄存器 |
| 3A 环路（libcamera、HAL）为允许更长曝光而增大 VBLANK；这是预期行为 | 场景变暗时，控制日志或帧元数据中的 VBLANK 发生变化；如需固定帧率，应设置帧时长限制 |
| 曝光超过 VTS − 余量，且传感器自动延长帧（03.4）。因传感器和驱动而异：在许多 Linux 驱动中，曝光控制的范围上限为 VTS − 余量，因此数值会被限制 [1] | 减小曝光后 FPS 恢复 |
| Binning 模式：帧长或像素速率未缩放，或帧间隔是按模拟裁剪尺寸而不是驱动所用的输出尺寸计算的（03.2、03.6） | 错误只出现在 binning 模式，比例常接近 2 或 2.5 |
| 用户空间归还缓冲区太晚，驱动没有可用缓冲区而丢帧 | `v4l2_buffer.sequence` 出现跳号，而接收端没有报错 [2]；增加入队的缓冲区数量或加快处理 |
| 接收端丢帧（CRC/ECC 错误、FIFO 溢出） | 将传感器帧计数器或嵌入数据与接收到的序号对比；检查接收端错误计数器 |
| 外部时钟与假定值不同 | 用示波器或频率计测量 MCLK |

**测量。**

1. 在接收端为至少 300 帧打时间戳（缓冲区时间戳），求平均帧间隔，并与 (3.7) 和 (3.23) 比较。
2. 不仅要看均值，还要看分布。双峰分布（例如 33 ms 和 66 ms）提示在传感器与缓冲区之间有帧丢失，但 AE 让 VTS 在两个值之间切换、触发信号或软件计时也可能造成这种分布。要区分原因：把传感器帧计数器（如有嵌入数据）与 `sequence` 跳号（缓冲区不足）以及接收端的帧计数和错误计数进行比较，并检查时间戳来自哪个时钟。
3. 如果条件允许，用示波器测量帧同步输出（XVS 类引脚，03.7），进行直接测量。仅凭 CSI-2 时钟 Lane 的活动无法标出帧边界：在连续时钟模式下，时钟 Lane 在帧与帧之间也在运行。

## 2. 曝光不对

**现象。** 亮度不随曝光控制变化；曝光减小时图像反而变亮；某些模式下亮度翻倍；短曝光时亮度出现台阶；AE 调整时出现一帧闪烁。

| 原因 | 确认方法 |
|---|---|
| 单位不匹配：行、µs 还是 100 µs（03.4、03.8） | 扫描该控制；拟合亮度与数值的关系（03.4 中的实验） |
| 反向快门寄存器（SHS 类）被当作时长写入 | 数值增大时亮度降低 |
| VBLANK 改变后数值被最大值 (3.12) 限制（视驱动而定，被控制框架钳位、被拒绝或未被写入；03.8） | 回读控制值；先设置 VBLANK 再设置 EXPOSURE |
| 未计入 binning 系数 | 错误只出现在 binning 模式；线性度拟合的斜率变化 2 倍 |
| 短曝光下粗曝光的量化（03.4） | 1 行的步进造成较大的相对变化；使用精细积分时间或增益 |
| 曝光和增益延迟不同且未补偿（03.5） | 阶跃测试：新旧亮度之间出现一个中间帧 |
| 寄存器未锁存（分组保持未释放） | 直到下一次写入之前，数值一直不生效 |

## 3. 闪烁与条纹

**现象。** 室内出现水平条纹；条纹向上或向下滚动；视频中亮度忽明忽暗；LED 或显示屏闪烁。

| 原因 | 确认方法 |
|---|---|
| 曝光不是 $1/f_\text{l}$ 的整数倍 (3.22) | 条纹周期等于 100 Hz 或 120 Hz 对应的 (3.21) |
| 市电频率设置错误（50 与 60 Hz） | 以行为单位测量条纹周期；计算 $f_\text{l} = 1/(N_\text{band} T_\text{line})$ |
| 明亮场景迫使曝光低于一个光源周期 | 条纹只在亮度超过某一阈值时出现 |
| 交错式 HDR 中的短曝光 | 条纹只出现在合成图像中采用短曝光的区域 |
| 帧周期不是光源周期的整数倍 | 条纹滚动。当 $f_\text{l}/\mathrm{FPS}$ 为整数时（100 Hz 光源下：50、33.3 或 25 fps；120 Hz 下：60、40 或 30 fps）条纹静止，只有缓慢漂移（03.7） |
| 曝光时间短于 LED PWM 周期 | 短曝光时 LED 变暗或闪烁（03.7） |

**快速检查。** 在可疑灯具下把相机对准一面白墙，将曝光固定为 1 ms，采集一帧并绘制每行的均值。峰与峰之间的行数通过 (3.21) 即可得到 $f_\text{l}$。

## 4. MIPI 带宽不足

**现象。** 接收端报告 CRC/ECC 或 FIFO 溢出错误；帧底部的行数据损坏；低 FPS 或低分辨率下正常，高时不正常；4 Lane 正常而 2 Lane 不正常；链路时钟在运行却完全没有图像。并非所有链路错误都是带宽问题：配置不匹配也会产生同样的现象，应首先检查。

| 类型 | 原因 | 确认方法 |
|---|---|---|
| 配置 | `link-frequencies` 写成了比特率（高了 2 倍），或写成了驱动不支持的值 | 将 DT 与自身频率表比对的驱动（imx219：`v4l2_link_freq_to_bitmap()`）会在 probe 时失败 [1]。否则接收端会通过 `v4l2_get_link_freq()` 拿到错误的值，并算出错误的 D-PHY settle 时间 [4]。对比 DT 中的值、`LINK_FREQ` 控制和传感器 PLL 表 |
| 配置 | 接收端 D-PHY 时序（settle 时间）是由错误的链路频率推导出来的 | 换一个链路频率后错误消失；检查接收端驱动中 `v4l2_get_link_freq()` 的使用 [4] |
| 配置 | 连续时钟与非连续时钟模式不匹配 | 将传感器端点和接收端端点中的 `clock-noncontinuous` 与传感器设置对比 [5] |
| 配置 | 传感器离开 LP-11 时接收端尚未就绪（开流顺序） | 只在开始出流时出现错误或没有数据；检查接收端是否需要通过 `.pre_streamon()` 保持 LP-11 [4] |
| 配置 | DT 中的 Lane 数、Lane 顺序或极性与电路板及传感器配置不一致 | 数据错乱、ECC/CRC 错误，或完全没有帧；检查 `data-lanes` 和 `lane-polarities` [5] |
| 配置 | 传感器、接收端和 ISP 之间的 media-bus 码、CSI-2 数据类型或虚拟通道不一致 | 接收端能看到数据包但没有帧，或位深不对；用 `media-ctl -p` 对比各处格式 |
| 带宽 | Lane 比特率低于有效载荷速率：首先是帧平均速率 $R_\text{avg}$ (3.9)，它在任何情况下都是必要条件；其次视发送端的缓存方式而定，是 $R_\text{line}$ 或 $R_\text{pix}$ (3.10)，再加上包开销和 LP↔HS 开销 | 用 03.3 中的计算器估算，并与 $2 f_\text{link}$ (3.1, D-PHY) 比较。该估算不包括包时序和接收端；请对照传感器和接收端的文档确认 |
| 带宽 | 行数据速率过高或行间隔过短，接收端或 ISP 输入跟不上（HBLANK 小）；HBLANK 不改变 Lane 上的比特率 | 在相同 FPS 下增大 HBLANK 后错误消失 |
| 信号完整性 | 线缆、连接器、Lane 间偏斜 | 错误与温度或线缆长度有关；如有条件，检查眼图 |

**步骤。**

1. 打开传感器测试图案（`V4L2_CID_TEST_PATTERN` [3]），并绕过 ISP，直接从 CSI-2 接收端采集 RAW。如果此处测试图案已经损坏，应怀疑链路、接收端配置或格式/打包不匹配；像素阵列和 ISP 可以排除。若经过 ISP 查看，错误的 ISP 设置（Bayer 顺序、黑电平、位深）也会使图案损坏。图案正常并不能完全排除处于临界状态的信号完整性问题。
2. 通过增大 VBLANK 降低 FPS。如果错误仍然存在，问题不在平均带宽；应关注行速率 (3.10) 和接收端时序。
3. 在 FPS 不变的情况下增大 HBLANK（相应减小 VBLANK）。如果错误消失，说明行数据速率过高，或行间隔对接收端来说太短。
4. 在支持的情况下尝试更低的位深（用 RAW10 代替 RAW12），以确认问题是否由带宽受限引起。许多驱动会随位深改变 PLL 或链路频率（ov5640 由位深推导链路频率 [6]），因此要在测试前后读取 `LINK_FREQ`：这个测试改变的不止一个变量。

CSI-2 数据包结构和 D-PHY 细节见 [05 传感器接口](../05_Sensor_Interface/README.md)。

## 5. Bring-up 顺序

| 步骤 | 检查项 | 通过标准 |
|---|---|---|
| 1 | 电源、复位、MCLK | I²C ID 寄存器读取正确 |
| 2 | PLL 和模式寄存器 | 传感器进入出流状态；在各 Lane 上观察到 LP-11 → HS 切换 |
| 3 | 测试图案 | 图案正确，接收端无错误 |
| 4 | 帧率 | 实测 FPS 与 (3.23) 在时钟容差范围内一致 |
| 5 | 曝光和增益 | 响应线性；单位正确；帧延迟已知 |
| 6 | 闪烁、HDR、同步 | 按产品需求 |

## 参考文献

1. Linux driver `imx219.c` (exposure range follows VBLANK; `v4l2_link_freq_to_bitmap()`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
2. Linux kernel documentation, *Buffers* (`struct v4l2_buffer`, `sequence`): <https://docs.kernel.org/userspace-api/media/v4l/buffer.html>
3. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_LINK_FREQ`, `V4L2_CID_TEST_PATTERN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers* (`v4l2_get_link_freq()`, LP-11, `.pre_streamon()`): <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. Linux device-tree binding `video-interfaces.yaml` (`data-lanes`, `lane-polarities`, `clock-noncontinuous`): <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
6. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>

---

[← 上一节：03.8 Linux V4L2 传感器驱动](08_Linux_V4L2.md) | [03 传感器时序](README.md) | [下一章：04 传感器噪声 →](../04_Sensor_Noise/README.md)
