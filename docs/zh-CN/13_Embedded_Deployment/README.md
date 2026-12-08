[English](../../en/13_Embedded_Deployment/README.md) | **简体中文** | [한국어](../../ko-KR/13_Embedded_Deployment/README.md)

# 13 嵌入式部署（Embedded Deployment）

本章关注 Camera 系统在嵌入式 SoC 上的软硬件架构，以及把算法部署到设备上时要考虑的工程问题。

## 1. 典型系统架构

```text
Sensor ──MIPI──> CSI 接收器 ──> ISP 硬件 ──> 内存(DDR) ──> 编码器 / 显示 / NPU
   ^                               ^
   └── I²C 控制 <── 驱动 / 3A 软件 ──┘（读取统计、回写参数）
```

## 2. 软件栈

| 平台 | 框架 | 说明 |
|---|---|---|
| Linux | V4L2 + Media Controller | 内核驱动标准接口，sensor 驱动实现为 V4L2 subdev |
| Linux | libcamera | 用户态相机栈，统一管理 ISP 与 3A（IPA 模块） |
| Android | Camera HAL3 / AIDL | 由厂商实现 HAL，上层通过 Camera2 / CameraX 调用 |
| RTOS / 裸机 | 厂商 SDK | 资源受限场景，例如部分车载和 IoT 设备 |

## 3. Sensor 驱动的基本内容

- 上电 / 下电时序（regulator、clock、GPIO）
- I²C 读写与 Chip ID 检测
- 分辨率模式表（寄存器列表）与 MIPI 链路频率
- 曝光、增益、翻转、测试图等控制项（V4L2 controls）
- 设备树（Device Tree）中描述端口、Lane 数和链路频率

## 4. 算法部署要点

- **定点化**：硬件 ISP 和 DSP 多用定点运算，需要评估位宽和精度损失。
- **内存带宽**：每多一次读写全分辨率图像都会消耗大量 DDR 带宽。尽量在片上流水完成，减少落盘。
- **延迟**：3A 控制一般有 2~3 帧的生效延迟，算法需要考虑参数生效的帧号。
- **NPU 部署**：模型转换（ONNX → 厂商工具链），INT8 量化，算子支持度检查，分块（Tiling）处理大图。
- **功耗与温度**：长时间运行要关注发热导致的降频，以及温度升高带来的暗电流和噪声增加。

## 5. 调试工具

- `v4l2-ctl`、`media-ctl`：查看和配置 V4L2 设备与链路
- `i2cdetect`、`i2ctransfer`：检查 I²C 通信和寄存器
- 抓取 RAW 后在 PC 端用 Python 分析

---

[← 上一章: 12 AI ISP](../12_AI_ISP/README.md) | [目录](../README.md) | [下一章: 14 传感器案例实践（Sensor Case Study） →](../14_Sensor_Case_Study/README.md)
