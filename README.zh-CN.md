# Image Sensor & ISP 知识库

[English](README.md) | **简体中文** | [한국어](README.ko-KR.md)

📖 **在线文档：** [https://homelei.github.io/Image-Sensor-ISP-Knowledge/zh-CN/](https://homelei.github.io/Image-Sensor-ISP-Knowledge/zh-CN/)

这是一个系统整理 **图像传感器（Image Sensor）** 与 **图像信号处理（ISP）** 知识的开源文档库，从镜头光学一直讲到传感器时序、噪声、接口、ISP 流水线、3A、HDR、画质评测、调校、AI ISP 和嵌入式部署，最后用一个传感器 Bring-up 案例把前面的知识串起来。

## 适合谁阅读

- 刚接触 Camera / ISP 的嵌入式、驱动、算法工程师
- 需要做 Sensor Bring-up、画质调校（Tuning）的工程师
- 想系统了解成像链路的学生和爱好者

## 章节目录

1. [01 光学基础（Optics）](docs/zh-CN/01_Optics/README.md)
2. [02 图像传感器（Image Sensor）](docs/zh-CN/02_Image_Sensor/README.md)
3. [03 传感器时序（Sensor Timing）](docs/zh-CN/03_Sensor_Timing/README.md)
4. [04 传感器噪声（Sensor Noise）](docs/zh-CN/04_Sensor_Noise/README.md)
5. [05 传感器接口（Sensor Interface）](docs/zh-CN/05_Sensor_Interface/README.md)
6. [06 图像格式（Image Format）](docs/zh-CN/06_Image_Format/README.md)
7. [07 ISP 流水线（ISP Pipeline）](docs/zh-CN/07_ISP_Pipeline/README.md)
8. [08 3A 算法（3A Algorithms）](docs/zh-CN/08_3A_Algorithms/README.md)
9. [09 高动态范围（HDR）](docs/zh-CN/09_HDR/README.md)
10. [10 画质评测（Image Quality）](docs/zh-CN/10_Image_Quality/README.md)
11. [11 ISP 调校（ISP Tuning）](docs/zh-CN/11_ISP_Tuning/README.md)
12. [12 AI ISP](docs/zh-CN/12_AI_ISP/README.md)
13. [13 嵌入式部署（Embedded Deployment）](docs/zh-CN/13_Embedded_Deployment/README.md)
14. [14 传感器案例实践（Sensor Case Study）](docs/zh-CN/14_Sensor_Case_Study/README.md)

## 仓库结构

```text
Image-Sensor-ISP-Knowledge/
├── README.md              英文主页
├── README.zh-CN.md        中文主页
├── README.ko-KR.md        韩文主页
├── docs/
│   ├── zh-CN/             简体中文文档（01 ~ 14 章）
│   ├── en/                英文文档
│   └── ko-KR/             韩文文档
├── assets/                三种语言共用的图片
├── examples/              三种语言共用的示例代码
└── references/            公开参考资料
```

## 推荐学习路线

1. **基础**：01 光学 → 02 图像传感器 → 06 图像格式
2. **传感器驱动**：03 时序 → 05 接口 → 14 案例
3. **ISP 算法**：04 噪声 → 07 ISP 流水线 → 08 3A → 09 HDR
4. **画质与工程化**：10 画质评测 → 11 ISP 调校 → 12 AI ISP → 13 嵌入式部署

## 快速体验

```bash
pip install numpy
python examples/python/simple_isp_pipeline.py
```

这个脚本会用合成的 Bayer RAW 数据跑一遍最简 ISP 流程：BLC → AWB → Demosaic → CCM → Gamma。

## 参与贡献

欢迎提交 Issue 和 Pull Request：

- 文件夹名统一使用英文，文档内容使用各自语言。
- 新增章节时，请同时在 `zh-CN`、`en`、`ko-KR` 三个目录下创建同名文件夹，暂时没有翻译的可以先放一个占位说明。
- 图片放到 `assets/<章节名>/`，代码放到 `examples/`，三种语言共用。
