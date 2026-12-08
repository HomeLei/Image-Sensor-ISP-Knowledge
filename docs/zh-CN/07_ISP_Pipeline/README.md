[English](../../en/07_ISP_Pipeline/README.md) | **简体中文** | [한국어](../../ko-KR/07_ISP_Pipeline/README.md)

# 07 ISP 流水线（ISP Pipeline）

ISP（Image Signal Processor）把传感器输出的 RAW 数据转换为人眼看起来自然的图像。不同厂商的模块名称和顺序略有差异，但主体流程基本一致。

## 1. 典型流程

```mermaid
---
config:
  flowchart:
    nodeSpacing: 20
    rankSpacing: 25
    padding: 8
---
flowchart TB
    subgraph raw["RAW 域"]
        direction LR
        A["Sensor<br/>RAW"] --> B["BLC<br/>黑电平校正"] --> C["DPC<br/>坏点校正"] --> D["LSC<br/>镜头阴影校正"] --> E["RAW<br/>降噪"] --> F["AWB<br/>增益"] --> G["Demosaic<br/>去马赛克"]
    end
    subgraph rgb["RGB / YUV 域"]
        direction LR
        H["CCM<br/>颜色校正"] --> I["Gamma /<br/>Tone Mapping"] --> J["RGB<br/>to YUV"] --> K["YUV<br/>降噪"] --> L["锐化 /<br/>边缘增强"] --> M["色彩增强 /<br/>缩放"] --> N["输出<br/>YUV"]
    end
    raw --> rgb
```

## 2. 各模块说明

| 模块 | 作用 | 要点 |
|---|---|---|
| BLC | 减去黑电平（如 10 bit 下 64） | 必须最先做，否则后续乘法类操作都会出错 |
| DPC | 检测并替换坏点 | 静态坏点表 + 动态检测 |
| LSC | 补偿暗角和颜色阴影 | 按色温标定多张网格增益表 |
| RAW NR | RAW 域降噪 | 噪声模型最准确，效果最好 |
| AWB Gain | R、B 通道乘以增益 | 增益来自 AWB 算法 |
| Demosaic | 由单通道 Bayer 插值出 RGB | 边缘方向自适应插值，避免拉链效应和伪彩 |
| CCM | 3×3 矩阵把传感器 RGB 转到 sRGB | 按色温插值 |
| Gamma / TM | 非线性映射，适配显示与人眼 | 全局曲线 + 局部色调映射 |
| CSC | RGB 转 YUV | 系数遵循 BT.601 / 709 |
| YUV NR | 亮度、色度分开降噪 | 色度降噪可以更强 |
| Sharpen | 增强边缘与细节 | 过强会产生白边（Halo）和噪声放大 |
| CE / Scaler | 饱和度、色调调整，缩放输出 | 面向不同输出流 |

## 3. 统计模块

ISP 硬件在流水线中还会输出 **3A 统计信息**：

- **AE 统计**：分块亮度均值、直方图
- **AWB 统计**：分块 R/G、B/G 均值
- **AF 统计**：分块高频能量（对比度）

这些统计由 3A 软件读取，计算后回写曝光、增益、白平衡增益、对焦马达位置，形成闭环。

## 4. 设计考虑

- **位宽**：前端 RAW 域通常 12~16 bit，Gamma 之后可降为 8~10 bit。
- **线缓存（Line Buffer）**：硬件 ISP 按行流水，模块窗口越大，所需行缓存越多，面积和成本越高。
- **顺序取舍**：例如降噪放在 Demosaic 前还是后，会影响效果与成本。

## 5. 动手试试

参考 [examples/python/simple_isp_pipeline.py](../../../examples/python/simple_isp_pipeline.py)，用几十行 NumPy 代码跑通 BLC → AWB → Demosaic → CCM → Gamma。

---

[← 上一章: 06 图像格式（Image Format）](../06_Image_Format/README.md) | [目录](../README.md) | [下一章: 08 3A 算法（3A Algorithms） →](../08_3A_Algorithms/README.md)
