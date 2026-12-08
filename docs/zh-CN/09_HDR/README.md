[English](../../en/09_HDR/README.md) | **简体中文** | [한국어](../../ko-KR/09_HDR/README.md)

# 09 高动态范围（HDR）

真实场景的动态范围可达 120 dB 以上（例如逆光人像、隧道出口），而单次曝光的传感器通常只有 60~75 dB。HDR 技术就是为了解决"亮处不过曝、暗处不死黑"。

## 1. 动态范围

$$
\mathrm{DR} = 20\log_{10}\left(\frac{\text{最大可测信号}}{\text{噪声底}}\right)\ \text{dB}
$$

每 6.02 dB 约等于 1 档（EV）。

## 2. 传感器级 HDR 方案

| 方案 | 原理 | 优点 | 缺点 |
|---|---|---|---|
| 多帧合成 | 连续拍多帧不同曝光 | 简单 | 运动物体有鬼影 |
| DOL / Staggered | 行交错输出长短曝光 | 时间差小，鬼影少 | 仍有少量运动伪影 |
| DCG 双转换增益 | 同一次曝光用高 / 低转换增益读两次 | 无时间差、无鬼影 | 扩展范围有限 |
| Split Pixel 大小像素 | 大像素管暗部，小像素管亮部 | 同时曝光，适合车载 | 工艺复杂 |
| LOFIC | 像素内溢出电容收集多余电荷 | 单次曝光扩展满阱 | 工艺复杂 |

## 3. 压扩（Companding）

车载传感器常把 20~24 bit 的线性 HDR 数据通过 **PWL（分段线性）** 曲线压缩到 12~16 bit 输出，ISP 端再解压缩（Decompanding）恢复线性。

## 4. 融合（Fusion）

1. 把各曝光帧按曝光比归一化到同一线性尺度。
2. 根据亮度选择权重：亮区用短曝光，暗区用长曝光，过渡区平滑混合。
3. 运动检测：长短帧差异过大的区域只用单帧，避免鬼影。

## 5. 色调映射（Tone Mapping）

融合后的线性 HDR 数据需要压缩到 8~10 bit 显示：

- **全局色调映射**：一条曲线作用于全图（如 Reinhard 曲线、对数曲线），简单但局部对比度差。
- **局部色调映射**：根据局部区域亮度自适应调整（如基于双边滤波、引导滤波的方法），能保留细节，但要注意避免光晕（Halo）和不自然的"HDR 感"。

## 6. 车载特有问题：LED 闪烁

LED 信号灯和车灯以 PWM 驱动，短曝光可能恰好错过亮的时刻，导致信号灯"熄灭"。解决方法包括 Split Pixel、LOFIC 等能保证足够长曝光窗口的方案，即 **LFM（LED Flicker Mitigation）**。

## 延伸阅读

- Reinhard et al., *High Dynamic Range Imaging*
- Debevec & Malik, *Recovering High Dynamic Range Radiance Maps from Photographs*

---

[← 上一章: 08 3A 算法（3A Algorithms）](../08_3A_Algorithms/README.md) | [目录](../README.md) | [下一章: 10 画质评测（Image Quality） →](../10_Image_Quality/README.md)
