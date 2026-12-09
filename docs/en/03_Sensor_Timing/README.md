**English** | [简体中文](../../zh-CN/03_Sensor_Timing/README.md) | [한국어](../../ko-KR/03_Sensor_Timing/README.md)

# 03 Sensor Timing

Sensor timing links four things a camera engineer has to get right at the same time: the **clocks** inside the sensor, the **line and frame lengths** that set the frame rate, the **exposure and gain** that set brightness, and the **MIPI link** that must carry the data. This chapter explains each of them, how they constrain each other, and how they appear in a Linux sensor driver.

> **How numbers are labelled in this chapter**
>
> - **Theory**: the result of a formula in this chapter.
> - **Standard timing**: published video timings (CTA-861), used only as convenient, verifiable numbers.
> - **Public driver source**: constants quoted from mainline Linux drivers, with a link. A driver is not a datasheet.
> - **Simulated**: output of the Python examples.
> - Nothing in this chapter is a measured result, and no register value of a real sensor is given unless a public source is linked.
> - **What a source can show**: a public specification overview page shows what a standard covers, not its full text; driver code shows what one driver does, not what the sensor or the standard requires; a product brief shows names and features, not timing.
> - **Source versions**: driver links point to the Linux `master` branch. The statements about `imx219.c`, `ov5640.c` and `v4l2-ctrls-core.c` were re-checked at commit `b83b037f934e` (2026-12-08); other driver statements were checked against `master` in December 2026. Function, macro and register names are given as anchors because line numbers change.

## Topics

| No. | Topic | What it answers |
|---|---|---|
| 03.1 | [Clock Tree](01_Clock_Tree.md) | External clock, PLL, pixel clock, MIPI link frequency, lane bit rate: which is which |
| 03.2 | [Line and Frame Timing](02_Line_and_Frame_Timing.md) | HTS / VTS / HMAX / VMAX / line length / frame length, blanking, vendor differences |
| 03.3 | [Frame Rate and Worked Examples](03_Frame_Rate.md) | Frame rate formulas, 1080p30 / 1440p60 / 4K30 examples, MIPI bandwidth, calculator, Python |
| 03.4 | [Exposure and Readout](04_Exposure_and_Readout.md) | Coarse and fine exposure, exposure limits, rolling vs global shutter, readout skew |
| 03.5 | [Gain, Group Hold and Frame Delay](05_Gain_and_Control_Latency.md) | Analog / digital gain, atomic updates, why exposure and gain land on different frames |
| 03.6 | [Operating Modes](06_Operating_Modes.md) | Linear vs staggered (DOL-type) HDR timing, binning, skipping and cropping |
| 03.7 | [Flicker and Multi-Sensor Sync](07_Flicker_and_Sync.md) | Mains flicker banding model, flicker-free exposure, master/slave synchronization |
| 03.8 | [Linux V4L2 Sensor Driver](08_Linux_V4L2.md) | `PIXEL_RATE`, `LINK_FREQ`, `HBLANK`, `VBLANK`, `EXPOSURE`, gain controls and their relations |
| 03.9 | [Troubleshooting](09_Troubleshooting.md) | Wrong FPS, wrong exposure, flicker, insufficient MIPI bandwidth |

Suggested order: 03.1 → 03.2 → 03.3 → 03.4 → 03.5, then the rest as needed. Driver developers can go from 03.3 directly to 03.8.

## Equations and figures

| Equation | Meaning | Topic |
|---|---|---|
| (3.1)–(3.2) | Lane bit rate and link frequency; bus pixel rate | 03.1 |
| (3.3)–(3.4) | HTS and VTS from active size and blanking | 03.2 |
| (3.5)–(3.10) | Line time, frame time, FPS, VTS for a target FPS; MIPI frame-average, pixel and line-average rates | 03.3 |
| (3.11)–(3.14) | Exposure time, maximum exposure, readout skew, rolling-shutter shear | 03.4 |
| (3.15)–(3.16) | Total gain and gain in dB | 03.5 |
| (3.17)–(3.18) | Staggered HDR exposure limit and exposure ratio | 03.6 |
| (3.19)–(3.22) | Light model, banding, band period, flicker-free exposure | 03.7 |
| (3.23) | Linux frame interval | 03.8 |

| Figure | Content | Topic |
|---|---|---|
| 3-1 | Sensor clock tree | 03.1 |
| 3-2 | Horizontal / vertical timing | 03.2 |
| 3-3 | Exposure / readout timing | 03.4 |
| 3-4 | Rolling vs global shutter | 03.4 |
| 3-5 | Exposure / gain control latency | 03.5 |
| 3-6 | Staggered HDR timing | 03.6 |
| 3-7 | Flicker banding (simulated) | 03.7 |

## Terms

The same table appears in all three languages and is the seed of the site-wide glossary.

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

## References for the whole chapter

Each topic lists the sources it relies on. The main ones:

1. MIPI Alliance, *Camera Command Set (CCS)*, v1.1.1 (2023). A public version is available for non-members: <https://www.mipi.org/specifications/camera-command-set>
2. MIPI Alliance, *CSI-2*, *D-PHY*, *C-PHY* specification pages: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>, <https://www.mipi.org/specifications/c-phy>
3. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers* (link frequency, CSI-2 pixel rate, LP-11): <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. Linux kernel documentation, *Image Source* and *Image Process* control references: <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>, <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
6. Linux kernel documentation, *MIPI CCS camera sensor driver*: <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
7. libcamera, `camera_sensor_properties.cpp` (per-sensor control delays): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
8. Linux mainline sensor drivers used as public examples: [imx219.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c), [imx290.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c), [ov5640.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c)
9. CTA-861 video timings as tabulated in the Linux DRM EDID code: [drm_edid.c](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c)
10. Sony Semiconductor Solutions, *Security camera image sensor technology* (DOL HDR description): <https://www.sony-semicon.com/en/technology/security/index.html>

Code for this chapter: [sensor_timing.py](../../../examples/python/sensor_timing.py), [flicker_banding.py](../../../examples/python/flicker_banding.py).

---

[← Previous: 02 Image Sensor](../02_Image_Sensor/README.md) | [Contents](../README.md) | [Next: 04 Sensor Noise →](../04_Sensor_Noise/README.md)
