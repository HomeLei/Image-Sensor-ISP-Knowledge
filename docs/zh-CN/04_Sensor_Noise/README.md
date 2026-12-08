[English](../../en/04_Sensor_Noise/README.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/README.md)

# 04 传感器噪声（Sensor Noise）

噪声决定了暗光画质的上限。理解噪声来源和模型，是做降噪算法和画质调校的基础。

## 1. 噪声分类

| 类型 | 来源 | 特点 |
|---|---|---|
| 散粒噪声 Shot Noise | 光子到达的量子随机性 | 服从泊松分布，方差 = 信号电子数 |
| 读出噪声 Read Noise | 源跟随器、ADC 等读出电路 | 与信号无关，暗场主要噪声 |
| 暗电流噪声 | 热激发电子 | 随温度和曝光时间增加 |
| 量化噪声 | ADC 离散化 | 方差约为 $\Delta^2/12$ |
| DSNU | 暗信号非均匀性（固定图形噪声） | 每个像素暗电平不同 |
| PRNU | 光响应非均匀性（固定图形噪声） | 每个像素增益不同，与信号成正比 |
| 行 / 列噪声 | 列 ADC、电源干扰 | 表现为横纹、竖纹，人眼非常敏感 |
| RTS 噪声 | 晶体管中的陷阱 | 个别像素随机跳变，"闪烁像素" |

## 2. 噪声模型

在线性 RAW 域中，常用的"泊松 + 高斯"噪声模型为：

$$
\sigma^2(\mu) = K \cdot \mu + \sigma_r^2
$$

- $\mu$：像素均值（DN，已减去黑电平）
- $K$：系统增益（DN/e⁻），与模拟增益成正比
- $\sigma_r^2$：与信号无关的噪声方差（读出噪声等）

这个模型是很多降噪算法（例如 VST / Anscombe 变换、BM3D、AI 降噪）的输入，通过 **噪声标定（Noise Profiling）** 在不同 ISO 下测得 $K$ 和 $\sigma_r$。

## 3. 信噪比

$$
\mathrm{SNR} = \frac{\mu_e}{\sqrt{\mu_e + \sigma_{r,e}^2 + \sigma_{\text{dark},e}^2}}
$$

- 亮处以散粒噪声为主，SNR 约为 $\sqrt{\mu_e}$，信号翻 4 倍 SNR 才翻 2 倍。
- 暗处以读出噪声为主，这也是"像素合并（Binning）"和"高转换增益"在暗光有效的原因。

## 4. 光子转移曲线（PTC）

在不同曝光量下采集均匀平场，画出"方差 vs 均值"曲线：

- 斜率得到系统增益 $K$
- 截距得到读出噪声
- 曲线转折点对应满阱容量

这是 EMVA 1288 标准的核心测试方法。

## 5. 降噪思路概览

- **RAW 域**：时域降噪（多帧）、空域降噪，噪声模型最准确。
- **YUV 域**：亮度 / 色度分开处理，色度降噪力度通常更大。
- 降噪力度通常随增益（ISO）插值，过强会丢失纹理，产生"涂抹感"。

## 延伸阅读

- EMVA 1288 Standard for Characterization of Image Sensors and Cameras
- Foi et al., *Practical Poissonian-Gaussian noise modeling and fitting for single-image raw-data*

---

[← 上一章: 03 传感器时序（Sensor Timing）](../03_Sensor_Timing/README.md) | [目录](../README.md) | [下一章: 05 传感器接口（Sensor Interface） →](../05_Sensor_Interface/README.md)
