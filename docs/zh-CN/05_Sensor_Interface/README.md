[English](../../en/05_Sensor_Interface/README.md) | **简体中文** | [한국어](../../ko-KR/05_Sensor_Interface/README.md)

# 05 传感器接口（Sensor Interface）

传感器通过数据接口把图像送到 SoC，通过控制接口接收寄存器配置。

## 1. 控制接口

- **I²C / SCCB / CCI**：配置寄存器（分辨率、帧率、曝光、增益等），地址通常为 7 位，寄存器地址多为 16 位。
- **控制信号**：XCLR / RESET（复位）、PWDN（掉电）、MCLK / INCK（输入时钟，常见 24 MHz、27 MHz、37.125 MHz）。
- **上电时序**：各路电源（AVDD、DVDD、DOVDD）、时钟、复位的先后顺序必须严格按 datasheet，否则可能无法启动甚至损坏器件。

## 2. 数据接口

| 接口 | 特点 | 典型场景 |
|---|---|---|
| DVP（并口） | 8~12 bit 数据 + PCLK/HSYNC/VSYNC | 低分辨率、低成本 |
| MIPI CSI-2 over D-PHY | 差分串行，1/2/4 Lane，每 Lane 最高约 2.5~4.5 Gbps | 手机、安防、绝大多数嵌入式平台 |
| MIPI CSI-2 over C-PHY | 3 线 Trio 编码，带宽效率更高 | 高端手机 |
| LVDS / SLVS / SLVS-EC | 高速差分 | 工业、广播 |
| GMSL / FPD-Link（SerDes） | 单根同轴长距离传输 | 车载 |

## 3. MIPI CSI-2 基础

- **HS / LP 模式**：高速模式传数据，低功耗模式传控制状态。
- **包结构**：短包（帧开始 / 结束、行开始 / 结束）和长包（图像数据）。
- **数据类型（Data Type）**：RAW8 = 0x2A、RAW10 = 0x2B、RAW12 = 0x2C、YUV422 8-bit = 0x1E 等。
- **虚拟通道（VC）**：同一物理链路上区分多路数据流，常用于 HDR 多曝光或多传感器汇聚。

## 4. 带宽计算

$$
\text{每 Lane 速率} = \frac{W \times H \times \mathrm{FPS} \times \text{bpp}}{N_{\text{lane}}} \times (1 + \text{开销})
$$

例如：3840×2160、30 fps、RAW10、4 Lane，有效数据约 $3840 \times 2160 \times 30 \times 10 \approx 2.49\,\text{Gbps}$，每 Lane 约 622 Mbps。考虑消隐和协议开销，一般配置到约 800 Mbps/Lane 以上。

实际配置时，用 HTS × VTS 计算更准确，因为消隐期间链路也要占用时间。

## 5. 常见调试问题

- **无数据**：检查电源、MCLK、复位、I²C 是否能读到 Chip ID、Sensor 是否 Streaming。
- **CRC / ECC 错误**：链路速率超出能力、走线或连接器信号完整性问题。
- **图像错位、花屏**：Lane 数、数据类型、分辨率或 Lane 顺序在 Sensor 与 SoC 两端配置不一致。

## 延伸阅读

- MIPI Alliance CSI-2 / D-PHY 规范（成员可获取，网上有大量公开介绍）
- Linux 内核文档：`Documentation/driver-api/media/camera-sensor.rst`

---

[← 上一章: 04 传感器噪声（Sensor Noise）](../04_Sensor_Noise/README.md) | [目录](../README.md) | [下一章: 06 图像格式（Image Format） →](../06_Image_Format/README.md)
