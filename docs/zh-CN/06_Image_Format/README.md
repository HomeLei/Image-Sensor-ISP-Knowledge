[English](../../en/06_Image_Format/README.md) | **简体中文** | [한국어](../../ko-KR/06_Image_Format/README.md)

# 06 图像格式（Image Format）

从传感器输出的 RAW，到 ISP 输出的 YUV / RGB，再到最终编码的 JPEG / HEIF，理解数据在内存中的排布是调试的基础。

## 1. RAW 格式

- **Bayer 排列**：RGGB、GRBG、GBRG、BGGR，由左上角 2×2 的像素决定。镜像 / 翻转后排列会改变，必须同步修改 ISP 配置。
- **位深**：RAW8 / RAW10 / RAW12 / RAW14 / RAW16。
- **MIPI 打包（Packed）**：RAW10 每 4 个像素占 5 字节，前 4 字节为每个像素的高 8 位，第 5 字节为 4 个像素的低 2 位。
- **非打包（Unpacked）**：每个像素占 16 bit，处理方便，但浪费带宽。

```text
RAW10 Packed:  [P0 高8位][P1 高8位][P2 高8位][P3 高8位][P3低2|P2低2|P1低2|P0低2]
```

## 2. YUV 格式

| 格式 | 采样 | 内存排布 |
|---|---|---|
| YUV444 | 每个像素都有 Y、U、V | 平面或交织 |
| YUYV / UYVY | 4:2:2 | 打包交织：Y0 U0 Y1 V0 |
| NV16 | 4:2:2 | Y 平面 + UV 交织平面 |
| I420 / YV12 | 4:2:0 | Y、U、V 三个平面 |
| NV12 / NV21 | 4:2:0 | Y 平面 + UV（或 VU）交织平面，最常用 |

NV12 一帧大小 = $W \times H \times 1.5$ 字节。注意硬件常要求 **Stride（行跨度）** 对齐到 16 / 64 / 128 字节。

## 3. 色彩空间与范围

- **BT.601**：标清；**BT.709**：高清；**BT.2020**：超高清 / HDR。
- RGB 转 YUV 的系数在不同标准下不同，编解码两端必须一致，否则会偏色。
- **Full Range（0~255）与 Limited Range（Y: 16~235，UV: 16~240）**：搞错会导致画面发灰或过饱和。
- **sRGB 伽马**：显示设备的传递函数，ISP 的 Gamma 模块要输出符合该曲线的数据。

## 4. 存储与交换格式

- **JPEG**：8 bit，最通用。
- **HEIF / HEIC**：压缩效率更高，支持 10 bit。
- **DNG**：开放的 RAW 容器，保存黑电平、白电平、CCM 等元数据，便于后期处理。
- **PNG / TIFF**：无损，适合算法调试和中间结果保存。

## 5. 调试小技巧

- 保存 RAW 时同时记录宽、高、位深、Bayer 排列、黑电平，否则后续难以解析。
- 用 Python + NumPy 可以快速读取和可视化 RAW（见 [examples](../../../examples/README.md)）。

---

[← 上一章: 05 传感器接口（Sensor Interface）](../05_Sensor_Interface/README.md) | [目录](../README.md) | [下一章: 07 ISP 流水线（ISP Pipeline） →](../07_ISP_Pipeline/README.md)
