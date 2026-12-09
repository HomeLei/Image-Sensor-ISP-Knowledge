[English](../../en/03_Sensor_Timing/README.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/README.md)

# 03 传感器时序（Sensor Timing）

传感器时序把相机工程师必须同时调对的四件事联系在一起：传感器内部的**时钟**、决定帧率的**行长和帧长**、决定亮度的**曝光和增益**，以及必须承载数据的 **MIPI 链路**。本章逐一解释它们、它们之间如何相互约束，以及它们在 Linux 传感器驱动中如何体现。

> **本章数值的标注方式**
>
> - **理论**：本章公式的计算结果。
> - **标准时序**：公开发布的视频时序（CTA-861），仅作为方便且可核实的数值使用。
> - **公开驱动源码**：引自 Linux 主线驱动的常量，并附链接。驱动不等于数据手册。
> - **仿真**：Python 示例的输出。
> - 本章没有任何实测结果；除非附有公开来源链接，否则不给出任何真实传感器的寄存器值。
> - **来源能说明什么**：公开的规范概览页只说明一项标准涵盖哪些内容，而不是其全文；驱动代码只说明某一个驱动怎么做，而不是传感器或标准的要求；产品简介只给出名称和功能，不给出时序。
> - **来源版本**：驱动链接指向 Linux `master` 分支。关于 `imx219.c`、`ov5640.c` 和 `v4l2-ctrls-core.c` 的陈述已在提交 `b83b037f934e`（2026-12-08）上重新核对；其他驱动陈述于 2026 年 12 月对照 `master` 核对。由于行号会变化，文中以函数名、宏名和寄存器名作为定位锚点。

## 主题

| 编号 | 主题 | 回答的问题 |
|---|---|---|
| 03.1 | [时钟树](01_Clock_Tree.md) | 外部时钟、PLL、像素时钟、MIPI 链路频率、Lane 比特率：分别是什么 |
| 03.2 | [行时序与帧时序](02_Line_and_Frame_Timing.md) | HTS / VTS / HMAX / VMAX / 行长 / 帧长、消隐、厂商差异 |
| 03.3 | [帧率与计算示例](03_Frame_Rate.md) | 帧率公式、1080p30 / 1440p60 / 4K30 示例、MIPI 带宽、计算器、Python |
| 03.4 | [曝光与读出](04_Exposure_and_Readout.md) | 粗曝光与精细曝光、曝光上限、卷帘快门与全局快门、读出偏斜 |
| 03.5 | [增益、分组保持与帧延迟](05_Gain_and_Control_Latency.md) | 模拟 / 数字增益、原子更新、为什么曝光和增益在不同帧生效 |
| 03.6 | [工作模式](06_Operating_Modes.md) | 线性与交错式（DOL 类）HDR 时序、binning、skipping 与裁剪 |
| 03.7 | [闪烁与多传感器同步](07_Flicker_and_Sync.md) | 工频闪烁条纹模型、抗闪烁曝光、主从同步 |
| 03.8 | [Linux V4L2 传感器驱动](08_Linux_V4L2.md) | `PIXEL_RATE`、`LINK_FREQ`、`HBLANK`、`VBLANK`、`EXPOSURE`、增益控制及其相互关系 |
| 03.9 | [问题排查](09_Troubleshooting.md) | 帧率不对、曝光不对、闪烁、MIPI 带宽不足 |

建议阅读顺序：03.1 → 03.2 → 03.3 → 03.4 → 03.5，其余按需阅读。驱动开发者可以从 03.3 直接跳到 03.8。

## 公式与图

| 公式 | 含义 | 主题 |
|---|---|---|
| (3.1)–(3.2) | Lane 比特率与链路频率；总线像素速率 | 03.1 |
| (3.3)–(3.4) | 由有效尺寸和消隐得到 HTS 和 VTS | 03.2 |
| (3.5)–(3.10) | 行时间、帧时间、FPS、目标 FPS 对应的 VTS；MIPI 帧平均速率、像素速率与行平均速率 | 03.3 |
| (3.11)–(3.14) | 曝光时间、最大曝光、读出偏斜、卷帘快门剪切 | 03.4 |
| (3.15)–(3.16) | 总增益与以 dB 表示的增益 | 03.5 |
| (3.17)–(3.18) | 交错式 HDR 曝光上限与曝光比 | 03.6 |
| (3.19)–(3.22) | 光照模型、条纹、条纹周期、抗闪烁曝光 | 03.7 |
| (3.23) | Linux 帧间隔 | 03.8 |

| 图 | 内容 | 主题 |
|---|---|---|
| 3-1 | 传感器时钟树 | 03.1 |
| 3-2 | 水平 / 垂直时序 | 03.2 |
| 3-3 | 曝光 / 读出时序 | 03.4 |
| 3-4 | 卷帘快门与全局快门 | 03.4 |
| 3-5 | 曝光 / 增益生效延迟 | 03.5 |
| 3-6 | 交错式 HDR 时序 | 03.6 |
| 3-7 | 闪烁条纹（仿真） | 03.7 |

## 术语

三种语言版本中都使用同一张表，它也是全站术语表的基础。

| English | 简体中文 | 한국어 | Symbol | Unit |
|---|---|---|---|---|
| External (input) clock | 外部时钟（输入时钟） | 외부 클록(입력 클록) | $f_\text{ext}$ | Hz |
| PLL output clock | PLL 输出时钟 | PLL 출력 클록 | $f_\text{pll}$ | Hz |
| Pixel rate (pixel-array rate) | 像素速率（像素阵列速率） | 픽셀 레이트(픽셀 어레이 레이트) | $f_\text{pix}$ | pixel/s |
| Link frequency | 链路频率 | 링크 주파수 | $f_\text{link}$ | Hz |
| Lane bit rate | Lane 比特率 | 레인 비트레이트 | $R_\text{lane}$ | bit/s |
| Line length (HTS, HMAX) | 行长（HTS、HMAX） | 라인 길이(HTS, HMAX) | $\mathrm{HTS}$ | pixel periods |
| Frame length (VTS, VMAX) | 帧长（VTS、VMAX） | 프레임 길이(VTS, VMAX) | $\mathrm{VTS}$ | lines |
| Horizontal blanking | 水平消隐（行消隐） | 수평 블랭킹 | $\mathrm{HBLANK}$ | pixel periods |
| Vertical blanking | 垂直消隐（场消隐） | 수직 블랭킹 | $\mathrm{VBLANK}$ | lines |
| Line time | 行时间 | 라인 타임 | $T_\text{line}$ | s |
| Frame time | 帧时间 | 프레임 타임 | $T_\text{frame}$ | s |
| Exposure (integration) time | 曝光（积分）时间 | 노출(적분) 시간 | $T_\text{exp}$ | s or lines |
| Readout time / skew | 读出时间 / 读出偏斜（skew） | 리드아웃 시간 / 스큐 | $T_\text{readout}$ | s |
| Analog gain | 模拟增益 | 아날로그 게인 | $G_\text{a}$ | ×, dB |
| Digital gain | 数字增益 | 디지털 게인 | $G_\text{d}$ | ×, dB |
| Group hold | 分组保持（Group Hold） | 그룹 홀드 | – | – |
| Control (frame) delay | 生效延迟（帧延迟） | 적용 지연(프레임 지연) | – | frames |
| Rolling shutter | 卷帘快门（滚动快门） | 롤링 셔터 | – | – |
| Global shutter | 全局快门 | 글로벌 셔터 | – | – |
| Staggered (DOL-type) HDR | 交错式（DOL 类）HDR | 스태거드(DOL 방식) HDR | – | – |
| Flicker banding | 闪烁条纹 | 플리커 밴딩 | – | – |

## 全章参考文献

每个主题都列出了其依据的来源。主要来源如下：

1. MIPI Alliance, *Camera Command Set (CCS)*, v1.1.1 (2023)。非会员可获取公开版本：<https://www.mipi.org/specifications/camera-command-set>
2. MIPI Alliance, *CSI-2*, *D-PHY*, *C-PHY* specification pages: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>, <https://www.mipi.org/specifications/c-phy>
3. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers* (link frequency, CSI-2 pixel rate, LP-11): <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. Linux kernel documentation, *Image Source* and *Image Process* control references: <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>, <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
6. Linux kernel documentation, *MIPI CCS camera sensor driver*: <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
7. libcamera, `camera_sensor_properties.cpp` (per-sensor control delays): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
8. Linux mainline sensor drivers used as public examples: [imx219.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c), [imx290.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c), [ov5640.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c)
9. CTA-861 video timings as tabulated in the Linux DRM EDID code: [drm_edid.c](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c)
10. Sony Semiconductor Solutions, *Security camera image sensor technology* (DOL HDR description): <https://www.sony-semicon.com/en/technology/security/index.html>

本章代码：[sensor_timing.py](../../../examples/python/sensor_timing.py)、[flicker_banding.py](../../../examples/python/flicker_banding.py)。

---

[← 上一章：02 图像传感器](../02_Image_Sensor/README.md) | [目录](../README.md) | [下一章：04 传感器噪声 →](../04_Sensor_Noise/README.md)
