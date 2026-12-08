**English** | [简体中文](../../zh-CN/13_Embedded_Deployment/README.md) | [한국어](../../ko-KR/13_Embedded_Deployment/README.md)

# 13 Embedded Deployment

This chapter covers the hardware and software architecture of a camera system on an embedded SoC, and the engineering issues of running algorithms on the device.

## 1. Typical architecture

```text
Sensor ──MIPI──> CSI receiver ──> ISP hardware ──> DDR ──> Encoder / display / NPU
   ^                                   ^
   └── I²C control <── driver / 3A ────┘ (read stats, write parameters)
```

## 2. Software stacks

| Platform | Framework | Notes |
|---|---|---|
| Linux | V4L2 + Media Controller | Standard kernel interface; sensor drivers are V4L2 subdevs |
| Linux | libcamera | User-space camera stack managing ISP and 3A (IPA modules) |
| Android | Camera HAL3 / AIDL | Vendor HAL; apps use Camera2 / CameraX |
| RTOS / bare metal | Vendor SDK | Constrained devices, some automotive and IoT |

## 3. What a sensor driver contains

- Power on/off sequence (regulators, clocks, GPIOs)
- I²C access and chip ID check
- Mode tables (register lists) and MIPI link frequencies
- Controls for exposure, gain, flip and test pattern (V4L2 controls)
- Device tree description of ports, lane count and link frequency

## 4. Deploying algorithms

- **Fixed point**: ISP hardware and DSPs mostly use fixed point; check bit widths and precision loss.
- **Memory bandwidth**: every extra full-resolution read/write costs DDR bandwidth. Keep processing on chip where possible.
- **Latency**: 3A settings usually take 2-3 frames to apply; algorithms must track which frame a setting lands on.
- **NPU**: model conversion (ONNX → vendor toolchain), INT8 quantization, operator support checks, tiling for large images.
- **Power and heat**: long runs can throttle; higher temperature also raises dark current and noise.

## 5. Debugging tools

- `v4l2-ctl`, `media-ctl`: inspect and configure V4L2 devices and links
- `i2cdetect`, `i2ctransfer`: check I²C and registers
- Capture RAW and analyze it on a PC with Python

---

[← Previous: 12 AI ISP](../12_AI_ISP/README.md) | [Contents](../README.md) | [Next: 14 Sensor Case Study →](../14_Sensor_Case_Study/README.md)
