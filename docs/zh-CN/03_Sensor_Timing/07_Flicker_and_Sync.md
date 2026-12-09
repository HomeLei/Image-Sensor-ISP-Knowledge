[English](../../en/03_Sensor_Timing/07_Flicker_and_Sync.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/07_Flicker_and_Sync.md)

# 03.7 闪烁与多传感器同步

## 1. 灯光为什么会闪烁

接在交流市电上的灯（白炽灯、荧光灯、许多 LED 驱动电源）的亮度以市电频率的**两倍**变化：50 Hz 市电下为 100 Hz，60 Hz 市电下为 120 Hz。光强的一个简单模型为：

$$
I(t) = I_0 \left[1 + m \cos(2\pi f_\text{l} t)\right]
\tag{3.19}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $I_0$ | 平均光强 | – |
| $m$ | 调制深度，0（恒定）到 1（完全调制） | – |
| $f_\text{l}$ | 光源频率 $= 2 f_\text{mains}$ | Hz |

真实的灯并非纯正弦，$m$ 取决于灯具及其驱动电源。100/120 Hz 模型适用于输出随整流后的市电功率变化的光源；电子镇流器和 LED 驱动器的纹波可能很小，也可能出现其他频率（例如 PWM，§4），或者波形随调光而变化，因此必须针对实际光源检查其频率及其稳定性。这个模型足以解释条纹现象并据此选择曝光时间；用 $m = 1$ 计算出的量是最坏情况下的仿真，而不是实测。

## 2. 卷帘快门条纹

第 $r$ 行在 $t_r = r \cdot T_\text{line}$ 时开始积分，积分时长为 $T_\text{exp}$。将 (3.19) 在该时间窗内积分，得到归一化的行信号：

$$
\frac{E_r}{I_0 T_\text{exp}} = 1 + m\,\mathrm{sinc}(f_\text{l} T_\text{exp}) \cos\!\left(2\pi f_\text{l}\left(t_r + \tfrac{T_\text{exp}}{2}\right)\right),
\qquad \mathrm{sinc}(x) = \frac{\sin \pi x}{\pi x}
\tag{3.20}
$$

由于 $t_r$ 随行号增大，亮度沿图像纵向变化，表现为水平条纹。以行数计的条纹周期为：

$$
N_\text{band} = \frac{1}{f_\text{l}\,T_\text{line}}
\tag{3.21}
$$

**抗闪烁曝光。** 条纹幅度为 $m\,|\mathrm{sinc}(f_\text{l}T_\text{exp})|$，当曝光时间为光源周期的整数倍时其值为零：

$$
T_\text{exp} = \frac{k}{f_\text{l}} = \frac{k}{2 f_\text{mains}}, \qquad k = 1, 2, 3, \dots
\tag{3.22}
$$

即 50 Hz 市电下为 10、20、30 ms……，60 Hz 市电下为 8.33、16.67、25 ms……。曝光短于一个光源周期（$k < 1$）时，无法靠曝光消除条纹。AE 应保持 $T_\text{exp} \ge 1/f_\text{l}$：在暗场景中，用增加增益代替缩短曝光。在亮场景中，增益往往已经处于最小值，只有收小光圈或加 ND 滤镜才能让曝光保持无闪烁；否则只能接受条纹。

![图 3-7. 闪烁条纹](../../../assets/03_Sensor_Timing/fig3-7_flicker_banding.svg)

*图 3-7. 用 (3.20) 仿真，m = 1（最坏情况）。(a) 100 Hz 光源下不同曝光时间的行亮度，行时间取 1080p30 示例值。(b) 条纹幅度随曝光时间的变化：在 10 ms（100 Hz）和 8.33 ms（120 Hz）的整数倍处为零。由 `examples/python/flicker_banding.py` 生成。*

**计算示例（1080p30，$T_\text{line} = 29.63$ µs，理论）。**

| 量 | 50 Hz 市电（100 Hz 光源） | 60 Hz 市电（120 Hz 光源） |
|---|---|---|
| 条纹周期 (3.21) | 337.5 行 | 281.25 行 |
| 每帧的光照周期数（1125 个行周期，含 VBLANK） | 3.33 | 4.00 |
| 1080 个有效行中可见的条纹周期数 | 3.20 | 3.84 |
| 10 ms / 8.33 ms 折合行数 | 337.5 | 281.25 |
| 最接近的整数曝光 | 338 行 = 10.015 ms | 281 行 = 8.326 ms |
| 该值下的残余幅度，$m = 1$ | ≈ 0.15% | ≈ 0.09% |

这里粗曝光无法精确达到 10 ms，但取最接近的行数时残余很小。03.3 中的计算器可以给出任意模式下以行为单位的抗闪烁曝光步进。

**条纹漂移。** 条纹是否静止，取决于帧时间与光源周期之比：

- 100 Hz 光源下 30 fps：$T_\text{frame} = 33.3$ ms = 3.33 个光源周期。条纹每帧移动 1/3 个周期，在画面中滚动。
- 120 Hz 光源下 30 fps：每帧 4 个周期。条纹静止（若 $T_\text{exp}$ 不满足抗闪烁条件，条纹仍然可见）。
- 100 Hz 光源下 25 fps：每帧 4 个周期；条纹同样静止。

规律是：当帧周期是光源周期的整数倍（$f_\text{l}/\mathrm{FPS}$ 为整数）时，条纹静止。“静止”假设两个频率都是精确的。实际市电频率会略微偏离标称值，传感器时钟也有 ppm 级误差，因此在没有锁定市电相位的情况下，条纹仍会缓慢漂移。滚动的条纹更容易被 AE 闪烁检测器发现（帧间差分）；静止的条纹则更难与场景内容区分开。

## 3. 实际中的抗闪烁

- **手动设置。** Linux 提供 `V4L2_CID_POWER_LINE_FREQUENCY`（禁用 / 50 Hz / 60 Hz / 自动）[1]。设定后，在场景允许时 AE 会把曝光限制在 (3.22) 的取值上。
- **自动检测。** 分析多帧的行均值曲线，看在条纹周期 (3.21) 处是否有能量。有些传感器内置闪烁检测模块；否则在 ISP 或 3A 中完成。**[是否支持因传感器/ISP 而异]**
- **帧率。** 选择周期为光源周期整数倍的帧率（50 Hz 下用 25 或 50 fps；60 Hz 下用 30 或 60 fps），可使残余条纹静止而不是滚动。
- **HDR。** 交错式 HDR 帧（03.6）的短曝光往往 < 1 ms，无法做到抗闪烁；在闪烁区域合成时必须优先采用长曝光。

## 4. LED 与 PWM 光源

LED 灯、显示屏、交通信号灯和车灯常以约 100 Hz 到数 kHz 的脉宽调制（PWM）驱动。曝光很短时，传感器可能恰好在 LED 熄灭阶段采样：灯看起来是暗的，或在帧间表现为闪烁（LED 闪烁）。(3.20) 的积分论证同样适用，只需取 $f_\text{l} = f_\text{PWM}$ 并把余弦换成方波：覆盖至少一个 PWM 周期的曝光总能收集到一些光。车载传感器通过 LED 闪烁抑制（LFM）技术解决这一问题，例如分离像素，或配合大容量像素的长曝光；见 [09 HDR](../09_HDR/README.md)。**[具体的 LFM 实现因厂商而异]**

## 5. 多传感器同步

立体视觉、环视和多摄像头系统需要各帧同时开始（或以已知偏移开始）。

| 方法 | 工作原理 | 说明 |
|---|---|---|
| 自由运行，相同配置 | 所有传感器使用相同的模式和 HTS/VTS | 若使用各自独立的晶振，各帧会缓慢错开。若共用一个时钟则不会漂移，但起始偏移是固定且未知的。并未同步 |
| 硬件帧同步，主从 | 一个传感器（或 SoC）输出帧同步脉冲；其他传感器把帧起始对齐到该脉冲 | Sony 传感器使用 **XVS / XHS**（垂直/水平同步）。主线驱动将其配置为输出（imx290 `XSOUTSEL`；imx415 "output VSYNC on XVS"，即在 XVS 上输出 VSYNC）[3][4]，imx296 驱动中有主模式和触发相关的位（`XMSTA`、`TRIGEN`、`SYNCSEL`）[5]。Raspberry Pi 内核为 imx477 增加了 `trigger_mode` 参数（1 = 源，2 = 接收端），并在两台相机之间连接 XVS 进行了测试 [6]。OmniVision 传感器使用名为 **FSIN** 的引脚；公开的 OV2744 产品简介在框图中给出了该引脚 [7]，但没有给出方向、极性或时序。行为、极性和时序容差因传感器而异。**[以数据手册为准]** |
| 外部触发 | 每帧（或每次曝光）由外部脉冲启动 | 常见于全局快门和机器视觉传感器；帧率跟随触发信号 |
| 软件时间戳对齐 | 事后按时间戳匹配各帧 | 无需硬件支持。只有当两路流帧率相同、没有丢帧、且时间戳来自同一个（或已同步的）时钟时，把每帧匹配到最近的时间戳后残余偏差才最多为 ±½ 帧；否则偏差可能更大 |

**从机传感器的时序规则。** 把帧起始对齐到外部脉冲的从机仍有自己的 VTS；没有脉冲时，其帧时间遵循 (3.6) [2]。如果脉冲周期短于从机的最小帧时间，就会丢帧或从机失去同步；如果更长，则视传感器而定，从机会等待或继续自由运行。对于在帧末尾等待下一个同步脉冲的传感器，应把从机的帧时间（$\mathrm{VTS} \times T_\text{line}$）设得略短于主机帧周期；其他传感器的行为不同，应按数据手册的同步模式流程操作。**[以数据手册为准]**在帧起始处同步的卷帘快门传感器，如果行时间不同，读出偏斜仍然不同。逐行对应需要相同的物理行时间 $\mathrm{HTS}/f_\text{pix}$，而不是相同的 HTS 寄存器值：同样是 HTS 2200，74.25 和 148.5 Mpixel/s 分别给出 29.63 µs 和 14.81 µs。此外还需要相同的首个有效行、相同的读出方向、已知的触发延迟，对于运动场景还需要对齐曝光中心。

## 6. 调试

| 现象 | 可能原因 | 检查方法 |
|---|---|---|
| 室内灯光下出现水平条纹 | $T_\text{exp}$ 不是 $1/f_\text{l}$ 的整数倍 | 将条纹间距与 (3.21) 比较：是 100 Hz 还是 120 Hz？ |
| 条纹向上/向下移动 | 帧周期不是光源周期的整数倍（$f_\text{l}/\mathrm{FPS}$ 不是整数） | 属正常现象；按 (3.22) 设置曝光 |
| 只在明亮场景中出现条纹 | AE 把曝光降到了一个光源周期以下 | 允许降低增益 / 加 ND 滤镜 / 收小光圈，或接受条纹 |
| 抗闪烁频率不对 | 地区设置错误（50 Hz 与 60 Hz） | 测量条纹周期；检查 power-line 控制 |
| 交通灯在某些帧中是暗的 | LED PWM，且曝光短于 PWM 周期 | 延长曝光；使用 LFM 模式 |
| 双目图像随时间逐渐错开 | 没有硬件同步，或从机失去同步 | 用示波器测同步信号线；比较帧时间戳 |

## 参考文献

1. Linux kernel documentation, *User Controls* (`V4L2_CID_POWER_LINE_FREQUENCY`): <https://docs.kernel.org/userspace-api/media/v4l/control.html>
2. Linux kernel documentation, *Using camera sensor drivers* (frame interval and blanking): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>
3. Linux driver `imx290.c` (`IMX290_XSOUTSEL`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
4. Linux driver `imx415.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx415.c>
5. Linux driver `imx296.c` (`IMX296_CTRL0A_XMSTA`, `IMX296_CTRL0B_TRIGEN`, `IMX296_SYNCSEL`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx296.c>
6. Raspberry Pi Linux, pull request #4656 "media: i2c: imx477: Add vsync trigger_mode parameter": <https://github.com/raspberrypi/linux/pull/4656>
7. OMNIVISION, *OV2744 product brief*, version 1.5, July 2023, functional block diagram (pin FSIN): <https://www.ovt.com/wp-content/uploads/2023/07/OV2744-PB-v1.5-WEB.pdf>

---

[← 上一节：03.6 工作模式](06_Operating_Modes.md) | [03 传感器时序](README.md) | [下一节：03.8 Linux V4L2 传感器驱动 →](08_Linux_V4L2.md)
