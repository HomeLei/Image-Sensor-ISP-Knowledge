[English](../../en/03_Sensor_Timing/README.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/README.md)

# 03 传感器时序（Sensor Timing）

做 Sensor 驱动和帧率配置时，最常打交道的就是 HTS、VTS、曝光行数这些时序参数。

## 1. 卷帘快门与全局快门

- **卷帘快门（Rolling Shutter）**：逐行开始曝光、逐行读出，结构简单、噪声低，但运动物体会出现"果冻效应"（倾斜、变形）。
- **全局快门（Global Shutter）**：所有像素同时曝光，适合高速运动、机器视觉，但像素结构更复杂、噪声和成本更高。

## 2. 帧结构

```text
|<--------------- HTS（行总长）--------------->|
+---------------------------+------------------+  ---
|        有效像素区          |   水平消隐 HBlank  |   ^
|     (Active Width)        |                  |   |
+---------------------------+------------------+  VTS（帧总行数）
|               垂直消隐 VBlank                  |   |
+----------------------------------------------+  ---
```

- **HTS / Line Length**：一行的总像素时钟数（有效像素 + 水平消隐）。
- **VTS / Frame Length**：一帧的总行数（有效行 + 垂直消隐）。
- **行时间**：$T_{\text{line}} = \dfrac{\mathrm{HTS}}{f_{\text{pclk}}}$

## 3. 帧率计算

$$
\mathrm{FPS} = \frac{f_{\text{pclk}}}{\mathrm{HTS} \times \mathrm{VTS}}
$$

例如：$f_{\text{pclk}} = 74.25\,\text{MHz}$，HTS = 2200，VTS = 1125，则帧率为 30 fps。

**降帧常用做法**：保持 HTS 不变，增大 VTS（加长垂直消隐）。这样不影响行时间，也就不影响曝光精度。

## 4. 曝光控制

- 曝光时间通常以"行"为单位配置：$T_{\text{exp}} = N_{\text{lines}} \times T_{\text{line}}$。
- 最大曝光行数一般为 VTS 减去一个固定余量（具体值看 datasheet）。
- 需要更长曝光时，必须同时增大 VTS，帧率随之下降。
- 寄存器通常有 **Group Hold / 双缓冲** 机制，保证曝光与增益在同一帧生效，避免画面闪烁。

## 5. 抗工频闪烁

- 50 Hz 交流电下灯光以 100 Hz 闪烁，曝光时间取 10 ms 的整数倍可避免横纹。
- 60 Hz 交流电对应 8.33 ms 的整数倍。
- 这一约束由 AE 算法处理（见 [08 3A 算法](../08_3A_Algorithms/README.md)）。

## 6. 多传感器同步

- **Master / Slave 模式**：由主传感器或外部 FSIN / XVS 信号触发，保证多摄同时曝光，常用于立体视觉、全景拼接。
- 车载多路相机还需要考虑 SerDes 链路上的同步信号。

## 延伸阅读

- 各传感器厂商 datasheet 中的 "Frame Timing" / "Exposure Control" 章节

---

[← 上一章: 02 图像传感器（Image Sensor）](../02_Image_Sensor/README.md) | [目录](../README.md) | [下一章: 04 传感器噪声（Sensor Noise） →](../04_Sensor_Noise/README.md)
