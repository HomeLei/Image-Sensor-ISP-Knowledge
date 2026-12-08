[English](../../en/02_Image_Sensor/README.md) | **简体中文** | [한국어](../../ko-KR/02_Image_Sensor/README.md)

# 02 图像传感器（Image Sensor）

图像传感器把光子转换为电子，再转换为数字值。本章介绍 CMOS 传感器的结构与关键性能参数。

## 1. CCD 与 CMOS

| 对比项 | CCD | CMOS |
|---|---|---|
| 读出方式 | 电荷逐级转移，统一读出 | 每个像素内放大，按行读出 |
| 集成度 | 低，需外部电路 | 高，ADC、时序可集成在片上 |
| 功耗与速度 | 功耗高、速度较慢 | 功耗低、速度快 |
| 现状 | 少量科研、工业场景 | 手机、车载、安防的绝对主流 |

## 2. 像素结构

- **光电二极管（PD）**：吸收光子产生电子。
- **4T 像素**：由传输管（TX）、复位管（RST）、源跟随器（SF）、行选管（SEL）组成，配合 **CDS（相关双采样）** 去除复位噪声。
- **FD（浮动扩散节点）**：把电荷转换为电压，转换增益（Conversion Gain）单位为 µV/e⁻。

## 3. 工艺结构

- **FSI（前照式）**：金属走线位于光路上方，小像素时进光效率低。
- **BSI（背照式）**：把硅片翻转，光从背面进入，量子效率显著提升。
- **Stacked（堆栈式）**：像素层与逻辑电路层分开制造再键合，可集成 DRAM、更快的 ADC。

## 4. 彩色滤光阵列（CFA）

- **Bayer（RGGB / GRBG / GBRG / BGGR）**：最常见，绿色像素占 50%，对应人眼对绿色更敏感。
- **Quad Bayer / Tetracell**：2×2 同色像素，暗光下合并（Binning）提升信噪比，亮光下 Remosaic 输出全分辨率。
- **RGBW / RCCB / RCCC**：提高灵敏度，常见于车载与安防。
- **微透镜（Microlens）**：把光汇聚到感光区域，提升填充率。

## 5. 关键性能参数

| 参数 | 说明 |
|---|---|
| 像素尺寸（Pixel Pitch） | 常见 0.6 µm ~ 3 µm，越大单像素感光越多 |
| 量子效率 QE | 入射光子转换为电子的比例，与波长相关 |
| 满阱容量 FWC | 像素能容纳的最大电子数 |
| 读出噪声 | 暗场下的时间噪声，单位 e⁻ |
| 动态范围 DR | $\mathrm{DR} = 20\log_{10}\left(\dfrac{\mathrm{FWC}}{\sigma_{\text{read}}}\right)$ dB |
| ADC 位深 | 常见 10 / 12 / 14 bit |
| 暗电流 | 无光时产生的电子，随温度约每升高 6~8 °C 翻倍 |

## 6. 小结

传感器选型时，通常需要在分辨率、像素尺寸、灵敏度、动态范围、帧率、功耗和成本之间折中。光学尺寸（如 1/2.8"）决定了镜头规格，像素尺寸决定了暗光表现。

## 延伸阅读

- Junichi Nakamura (Ed.), *Image Sensors and Signal Processing for Digital Still Cameras*
- EMVA 1288 标准（传感器性能测试方法）

---

[← 上一章: 01 光学基础（Optics）](../01_Optics/README.md) | [目录](../README.md) | [下一章: 03 传感器时序（Sensor Timing） →](../03_Sensor_Timing/README.md)
