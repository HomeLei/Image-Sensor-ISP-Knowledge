[English](../../en/12_AI_ISP/README.md) | **简体中文** | [한국어](../../ko-KR/12_AI_ISP/README.md)

# 12 AI ISP

深度学习正在逐步替代或增强传统 ISP 的部分模块。本章介绍主要方向和落地时需要考虑的问题。

## 1. 主要应用方向

| 方向 | 说明 | 代表工作 / 数据集 |
|---|---|---|
| AI 降噪 | 在 RAW 或 YUV 域用 CNN 去噪 | DnCNN、SIDD 数据集 |
| 暗光增强 | 从极暗 RAW 直接恢复图像 | Learning to See in the Dark（SID） |
| AI 去马赛克 | 联合去马赛克与降噪 | Deep Joint Demosaicking and Denoising |
| 端到端 ISP | 网络直接完成 RAW → RGB | PyNET、Zurich RAW to RGB 数据集 |
| 超分辨率 | 单帧或多帧提升分辨率 | ESRGAN、多帧手持超分 |
| AI 3A | 网络估计光源、曝光、对焦 | 颜色恒常性网络 |
| 风格与增强 | 学习修图师风格 | MIT-Adobe FiveK 数据集 |

## 2. 两种落地架构

- **混合式（主流）**：保留传统 ISP，只把降噪、HDR 融合、超分等最能受益的模块交给 NPU。可控、可调，功耗相对低。
- **端到端**：整条流水线由一个网络完成。效果上限高，但可解释性差、可调性差、算力需求大。

## 3. 数据与训练

- **成对数据**：低质量 / 高质量配对，例如短曝光 + 长曝光、高 ISO + 低 ISO 多帧平均。
- **合成数据**：用噪声模型（见 [04 传感器噪声](../04_Sensor_Noise/README.md)）在干净 RAW 上加噪，能减少采集成本，但必须与真实传感器噪声一致。
- **传感器相关性**：模型通常与具体传感器和模组绑定，换传感器需要重新标定噪声或微调。

## 4. 落地挑战

- **算力与功耗**：4K 30fps 实时处理需要高效网络结构（轻量化卷积、分块处理）。
- **量化**：从 FP32 转为 INT8 / INT16 时画质可能下降，需要量化感知训练。
- **幻觉（Hallucination）**：生成式网络可能"编造"不存在的细节，在车载、医疗、安防场景必须谨慎。
- **时域稳定性**：视频中逐帧处理容易闪烁，需要引入时域信息。

## 延伸阅读

- Chen et al., *Learning to See in the Dark*, CVPR 2018
- Ignatov et al., *Replacing Mobile Camera ISP with a Single Deep Learning Model*, 2020

---

[← 上一章: 11 ISP 调校（ISP Tuning）](../11_ISP_Tuning/README.md) | [目录](../README.md) | [下一章: 13 嵌入式部署（Embedded Deployment） →](../13_Embedded_Deployment/README.md)
