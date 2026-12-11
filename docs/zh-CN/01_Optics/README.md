[English](../../en/01_Optics/README.md) | **简体中文** | [한국어](../../ko-KR/01_Optics/README.md)

# 01 光学基础（Optics）

镜头决定了每个像素接收到多少光、图像在采样之前有多清晰、景物中的哪个角度落到哪个像素上，以及光以什么角度到达。后续各章都建立在这些量之上：传感器把光转换为信号（02），时序设定曝光（03），噪声取决于光子数（04），ISP 校正阴影和畸变（07、11）。本章推导传感器或 ISP 工程师需要的光学量，说明每个公式成立的条件，并提供五个计算器以及遵循同一组方程的 Python 代码。

> **学习目标**
>
> - 根据传感器几何计算焦距、视场角、像距和内参，包括有限物距、裁剪、合并（binning）与缩放（resize）的情况。
> - 区分名义 F 数、工作 F 数与 NA 等效 F 数，区分 F 数与 T 值，区分物方景深与像方焦深。
> - 准确描述艾里图样、PSF（点扩散函数）、LSF（线扩散函数）、OTF（光学传递函数）和 MTF（调制传递函数），并把光学 MTF 与像素孔径 MTF 组合起来。
> - 用 $Q=\lambda N_w/p$ 分析采样与混叠，避免常见的过度推广。
> - 正确使用正向畸变模型、相机内参及其坐标约定。
> - 比较镜头与传感器的 CRA 表，以理想参考评判相对照度，并以正确的单位对光谱链进行积分。

> **本章数值的标注方式**
>
> - **理论**：用示例参数代入本章方程得到的结果。
> - **理想模型**：结果依赖于某种理想化假设（薄透镜、无像差、小孔径、像素响应均匀、单色光）。真实镜头与之存在系统性差异。
> - **厂商参数**：必须由镜头或传感器供应商提供的值（CRA 表、红外截止边沿、$n_\text{eff}$、透过率）。本章不给出默认值。
> - **项目约定**：本项目的约定（弥散圆必须输入；传感器尺寸绝不从光学格式推导；光学/机械渐晕的术语；计算器的状态规则）。
> - **概念**：示意图。
> - 本章没有实测数据。所有参数都是示例值，不描述任何真实的镜头或传感器。

## 技术路线

各主题沿光的传播路径展开：

```mermaid
flowchart LR
  A["Object space<br/>01.1 imaging"] --> B["Lens geometry<br/>01.2 FOV, 01.3 aperture"]
  B --> C["Focus<br/>01.4 DoF"]
  B --> D["Image quality<br/>01.5 Airy, 01.6 MTF, 01.8 aberrations"]
  D --> E["Sampling<br/>01.7 Nyquist, Q"]
  B --> F["Geometry of the image<br/>01.9 distortion, intrinsics"]
  B --> G["Light at the pixel<br/>01.10 CRA, RI, 01.11 spectrum"]
  E --> H["01.12 Lens and sensor matching"]
  F --> H
  G --> H
  C --> H
```

建议阅读顺序：几何与曝光部分按 01.1 → 01.2 → 01.3 → 01.4；分辨率与采样部分按 01.5 → 01.6 → 01.7；像质缺陷、几何模型和到达像素的光按 01.8 → 01.9 → 01.10 → 01.11；01.12 把所有内容综合起来。

## 主题

| 编号 | 主题 | 回答的问题 |
|---|---|---|
| 01.1 | [成像光学基础](01_Imaging_Optics_Fundamentals.md) | 薄透镜与厚透镜、主平面、光阑与光瞳、主光线与边缘光线、对焦伸长量 |
| 01.2 | [传感器尺寸、焦距与视场角](02_Sensor_Format_Focal_Length_FOV.md) | 有效感光区、光学格式、裁剪 → 合并 → 缩放、直线投影与鱼眼视场角、有限共轭、偏心 ROI |
| 01.3 | [光圈、F 数、T 值与像面照度](03_Aperture_F_Number_T_Stop.md) | 三种 F 数、出瞳、相机方程、T 值及其可比条件 |
| 01.4 | [对焦与景深](04_Focus_and_Depth_of_Field.md) | 弥散圆、精确近/远界限、超焦距、像方焦深 |
| 01.5 | [衍射与艾里斑](05_Diffraction_and_Airy_Disk.md) | 振幅、强度与单位积分 PSF，第一暗环，FWHM，环围能量 |
| 01.6 | [PSF、LSF 与 MTF](06_PSF_LSF_MTF.md) | PSF → OTF → MTF、LSF 与 ESF、衍射 MTF、像素孔径 MTF、级联 |
| 01.7 | [空间采样、奈奎斯特频率与混叠](07_Sampling_Nyquist_Aliasing.md) | 奈奎斯特频率、混叠频率、二维奈奎斯特区、Bayer 栅格、$Q$ 以及 $Q\ge2$ 的含义 |
| 01.8 | [像差与杂散光](08_Aberrations_and_Stray_Light.md) | 五种单色像差、轴向色差与倍率色差、场曲、杂散光 |
| 01.9 | [畸变与相机模型](09_Distortion_and_Camera_Models.md) | 针孔模型、裁剪与缩放下的内参、Brown–Conrady 与 Kannala–Brandt 正向模型 |
| 01.10 | [主光线角、相对照度、渐晕与色彩阴影](10_CRA_Relative_Illumination_Shading.md) | 主光线角、cos⁴ 参考、渐晕、CRA 表比较 |
| 01.11 | [光谱响应与滤光片](11_Spectral_Response_and_Filters.md) | 能量光谱与光子光谱、光谱链、QE 重复计入、红外截止滤光片的角度漂移 |
| 01.12 | [镜头与传感器匹配](12_Lens_Sensor_Matching.md) | 匹配检查表及其状态、一个完整示例 |

## 方程

三种语言中的方程编号完全相同。

| 方程 | 含义 | 主题 |
|---|---|---|
| (1.1)–(1.2) | 薄透镜方程与放大率；牛顿形式 | 01.1 |
| (1.3)–(1.4) | 直线投影视场角；目标视场角对应的焦距（无限远与有限物距） | 01.2 |
| (1.5) | 由像素数与间距计算有效感光区；对角线 | 01.2 |
| (1.6)–(1.9) | F 数；含光瞳放大率的工作 F 数；NA 等效 F 数；档位 | 01.3 |
| (1.10) | 相机方程（齐明形式与平面光瞳形式） | 01.3 |
| (1.11) | T 值 | 01.3 |
| (1.12)–(1.15) | 超焦距与 $h$；精确近/远界限与景深；近似式；像方焦深 | 01.4 |
| (1.16)–(1.18) | 艾里强度与单位积分 PSF；第一暗环及直径；FWHM 与第一暗环内能量 | 01.5 |
| (1.19)–(1.21) | 衍射 MTF；像素孔径 MTF；级联 MTF | 01.6 |
| (1.22)–(1.24) | 采样与奈奎斯特频率；混叠频率；$Q$ | 01.7 |
| (1.25) | 针孔相机模型与内参 | 01.9 |
| (1.26) | Brown–Conrady 畸变 | 01.9 |
| (1.27) | cos⁴ 参考（像方） | 01.10 |
| (1.28)–(1.29) | CRA 几何；CRA 失配 | 01.10 |
| (1.30) | 干涉滤光片的角度漂移 | 01.11 |
| (1.31) | 光谱链积分 | 01.11 |

01.8 没有编号方程（概念页）。

## 图

所有图均为 `assets/01_Optics/` 中的 SVG 文件，由 [optics_figures.py](../../../examples/python/optics_figures.py) 生成。定量曲线来自 `optics` 包或编号方程；图内标注在三种语言中都使用英文。

| 图 | 标注 | 内容 | 主题 |
|---|---|---|---|
| 1-1 | 概念 | 主平面、焦点、从 H' 起算的焦距 | 01.1 |
| 1-2 | 概念 | 孔径光阑、入瞳与出瞳、主光线与边缘光线 | 01.1 |
| 1-3 | 理论 | 对焦伸长量 $s_i-f$ 随物距的变化，$f=4$ mm | 01.1, 01.4 |
| 1-4 | 理论 | 直线投影视场角随焦距的变化；五种投影函数 | 01.2, 01.9 |
| 1-5 | 概念 | F 数（几何）与 T 值（辐射度） | 01.3 |
| 1-6 | 概念 | 较近与较远物体在传感器上的模糊圆 | 01.4 |
| 1-7 | 理论 | 精确近/远界限、超焦距、近似比 | 01.4 |
| 1-8 | 理论 | 艾里剖面（振幅与强度）及带 1 µm 网格的二维图样 | 01.5 |
| 1-9 | 理论 | 理想衍射受限镜头的 PSF、LSF 和 ESF | 01.6 |
| 1-10 | 理论 | 三个工作 F 数下的衍射 MTF、像素 MTF、乘积 | 01.6 |
| 1-11 | 理论 | 以 1 µm 采样的 700 cy/mm 与 300 cy/mm 无法区分 | 01.7 |
| 1-12 | 理论 | 奈奎斯特频率处 MTF 随间距的变化；二维奈奎斯特区与光学通带 | 01.7 |
| 1-13 | 概念 | 轴向色差与倍率色差 | 01.8 |
| 1-14 | 概念 | 场曲与像散 | 01.8 |
| 1-15 | 理论 | 桶形、枕形与波浪形网格（正向 Brown 模型） | 01.9 |
| 1-16 | 理论 | 径向映射、单调性界限与百分比畸变 | 01.9 |
| 1-17 | 理论 | 理想直线投影图像中的透视拉伸 | 01.9 |
| 1-18 | 理论 | cos⁴ 参考；示意性的双圆机械渐晕 | 01.10 |
| 1-19 | 理论 + 概念 | 同一像高处的 CRA 表；微透镜偏移 | 01.10 |
| 1-20 | 理论 | 带示例曲线的光谱链 | 01.11 |
| 1-21 | 理论 | 0–15° 下干涉滤光片特征的漂移 | 01.11 |
| 1-22 | 概念 | 匹配检查表流程（图示见 01.12） | 01.12 |

## 计算器与 Python 示例

各页上的五个计算器与 Python 包计算的是同一组方程。JavaScript 核心与 Python 包在相同的测试向量上进行比对；页面计算器只读取输入、调用核心并绘制其结果。

| 计算器 | 页面 | 计算内容 |
|---|---|---|
| A 几何、视场角与内参 | [01.2](02_Sensor_Format_Focal_Length_FOV.md#calculator) | 有效感光区、裁剪/合并/缩放、视场角、目标视场角对应的焦距、$f_x$、裁剪与缩放下的内参 |
| B 景深 | [01.4](04_Focus_and_Depth_of_Field.md#calculator) | 精确近/远界限、超焦距、$N_w$、焦深 |
| C 衍射、MTF 与采样 | [01.7](07_Sampling_Nyquist_Aliasing.md#calculator) | 艾里相关量、截止频率、奈奎斯特频率、$Q$、光学/像素/乘积 MTF、混叠频率 |
| E 畸变（仅正向） | [01.9](09_Distortion_and_Camera_Models.md#calculator) | Brown–Conrady 与 Kannala–Brandt 正向映射、曲线、网格、单调性检查 |
| F 匹配检查表 | [01.12](12_Lens_Sensor_Matching.md#calculator) | 像圈、视场角、采样、奈奎斯特频率处的 MTF、CRA、cos⁴ 参考、对焦、轴上照度 |

Python：

- 包：[optics](../../../examples/python/optics/__init__.py)（仅使用标准库）。每个函数都返回 `{"v": …, "notes": […], "invalid": […], "label": "theory"}`；无法计算的值为 `null`/`None`，绝不是 NaN。
- 按主题划分的示例：视场角正算与反算、有限共轭与偏心 ROI（01.2）；薄透镜与对焦伸长量（01.1）；工作 F 数（01.3）；景深与超焦距（01.4）；艾里相关量（01.5）；光学 MTF 与像素 MTF（01.6）；$Q$ 与混叠（01.7）；内参缩放、Brown–Conrady 与 Kannala–Brandt（01.9）；CRA 比较（01.10）；光谱积分（01.11）；完整检查表（01.12）。
- 每个以 `# Run from examples/python` 开头的 Python 代码块，都可以在 `examples/python` 文件夹中按所示方式直接运行，其后的文本块就是它的真实输出。没有这一行的代码块是公式片段或伪代码，不用于运行。

```bash
cd examples/python
python -c "from optics import calculate; print(calculate('geometry', {'f_mm': 4, 'width_mm': 4, 'height_mm': 3})['v']['hfov_deg'])"
```

如需重新生成图，请安装单独的绘图依赖（`requirements-figures.txt`：固定版本的 NumPy 和 Matplotlib），并在 `examples/python` 中运行 `python optics_figures.py`。计算器和网站构建不需要这些依赖。

## 常被混淆的概念

| 概念对 | 区别 | 页面 |
|---|---|---|
| 焦距 / 主平面 / 工作距离 | $f$ 从后主平面起算；物距从前主平面起算；从镜头前端起算的机械工作距离是第三个数 | 01.1, 01.2 |
| 主平面 / 主点 | 光学中：平面 H、H'。相机模型中：光轴与图像相交处的像素 $(c_x,c_y)$ | 01.1, 01.9 |
| 入瞳 / 出瞳 | 同一个光阑分别从物方和像方看到的像 | 01.1, 01.3 |
| 名义 / 工作 / NA 等效 F 数 | $f/D_\text{EP}$；$N(1+\lvert m\rvert/m_p)$；$1/(2\,\mathrm{NA}')$ | 01.3 |
| F 数 / T 值 | 几何（景深、衍射）与透过的光（曝光） | 01.3 |
| 景深 / 焦深 | 物方距离范围与像方对焦容差 | 01.4 |
| 艾里半径 / 直径 | 第一暗环半径 $1.22\lambda N_w$；直径 $2.44\lambda N_w$ | 01.5 |
| PSF 振幅 / 峰值归一化 / 单位积分 | 同一图样的三种归一化，单位各不相同 | 01.5 |
| LSF / OTF / MTF | 线响应；PSF 的傅里叶变换；其模 | 01.6 |
| 光学 MTF / 像素孔径 MTF | 镜头模糊与像素在其孔径上的积分 | 01.6 |
| 采样前传递 / 离散采样 | 线性平移不变的模糊与频谱复制（混叠） | 01.6, 01.7 |
| 奈奎斯特频率 / 截止频率 | 采样极限 $1/(2p)$ 与光学极限 $1/(\lambda N_w)$ | 01.7 |
| 物理尺寸 / 光学格式 | 像素数 × 间距与源自摄像管时代的名义名称 | 01.2 |
| 像素间距 / 像素孔径 / 输出采样间距 | 原生间距；集光宽度；合并与缩放后的间距 | 01.2, 01.6 |
| 裁剪 / 合并 / 缩放 | 改变面积；改变间距和孔径；只改变输出采样 | 01.2 |
| 畸变 / 透视 | 镜头偏离其投影的程度与视点的几何关系 | 01.9 |
| 正向 / 反向畸变 | 已实现的映射与需要额外条件才能求解的问题 | 01.9 |
| 主点 / 光学中心 | 光轴的像与镜头的机械中心或像圈中心 | 01.9 |
| CRA / 物方视场角 | 像方主光线角与决定视场角的物方角度 | 01.2, 01.10 |
| 光学 / 机械渐晕 / 像素角度响应 | 镜头内部的遮挡；镜筒和遮光罩的遮挡；像素叠层内部的损失 | 01.10 |
| 能量 / 光子光谱；功率 / 辐照度 | W/nm 与 photons/(s·nm)；按探测器计与按 m² 计 | 01.11 |
| QE / CFA 重复计入 | 各通道 QE 已经包含 CFA | 01.11 |

## 与其他章节的关系

- [02 图像传感器](../02_Image_Sensor/README.md)：像素结构、微透镜、QE 的含义。本章把像素间距、填充率和 QE 作为输入。
- [03 传感器时序](../03_Sensor_Timing/README.md)：曝光时间以及合并/跳读模式（03.6）。本章讨论它们在光学上的后果（采样间距与相位）。
- [04 传感器噪声](../04_Sensor_Noise/README.md)：决定散粒噪声的光子数始于 01.3 的像面照度；镜头阴影校正会放大噪声（04.6）。
- [07 ISP 流水线](../07_ISP_Pipeline/README.md)：镜头阴影校正，以及平台具备时的几何校正。
- [10 画质评测](../10_Image_Quality/README.md)：MTF（斜边法）、畸变和阴影的测量。本章给出模型，不给出测量流程。
- [11 ISP 调校](../11_ISP_Tuning/README.md)：镜头阴影的标定。

## 验证范围

- **没有实测。** 所有数值都是示例参数或理想模型的结果。没有测量任何厂商的镜头或传感器。
- **教科书仅作书目引用。** 本版本没有阅读 Hecht、Born & Wolf、Goodman、Boreman、Smith、Ray 和 Kingslake 的著作；没有从中引用任何方程或页码。景深公式在 01.4 中推导；其教科书出处仍为 **[To verify: textbook DoF derivation]**。
- **部分阅读：** 亚利桑那大学的辐射度与像质讲义 [S3-12]、[S3-16]（仅文本层）、SPIE 关于衍射 MTF 的节选 [S3-24]、蒙大拿州立大学的讲义 [S3-25]。
- **未采用：** “真实镜头可以高于或低于 cos⁴”这一说法仅见于一篇摘要，在 01.10 中标为 **[To verify]**。没有找到公开的传感器 CRA 规格，因此不给出任何器件的 CRA 值。
- **韩文文本：** 韩文页面尚未经过以韩语为母语的光学或图像传感器工程师审阅。

## 全章参考资料

每页只列出该页使用的来源。级别说明实际阅读了什么：**text**（阅读了相关正文）、**partial**（只读了一部分，例如 PDF 的文本层）、**bibliographic**（只有书目记录；不引用该著作的任何论述）、**secondary**（百科或综述网站，仅作背景）。网页访问日期为 2026-12-10。

教科书（仅书目）：

- [S1-01] E. Hecht, *Optics*, 5th ed., Pearson. ISBN 978-0-13-397722-6.
- [S1-02] M. Born, E. Wolf, *Principles of Optics*, 7th ed. (60th anniversary edition), Cambridge University Press, 2019. DOI [10.1017/9781108769914](https://doi.org/10.1017/9781108769914).
- [S1-03] J. W. Goodman, *Introduction to Fourier Optics*, 4th ed., Macmillan Learning, 2017. ISBN 978-1-319-11916-4.
- [S1-04] G. D. Boreman, *Modulation Transfer Function in Optical and Electro-Optical Systems*, SPIE Press, 2001. DOI [10.1117/3.419857](https://doi.org/10.1117/3.419857).
- [S1-05] W. J. Smith, *Modern Optical Engineering*, 4th ed., McGraw-Hill, 2008. ISBN 978-0-07-147687-4.
- [S1-06] S. F. Ray, *Applied Photographic Optics*, 3rd ed., Focal Press, 2002. DOI [10.4324/9780080499253](https://doi.org/10.4324/9780080499253).
- [S1-07] R. Kingslake, *Optics in Photography*, SPIE Press, 1992. DOI [10.1117/3.43160](https://doi.org/10.1117/3.43160).

论文与软件文档：

- [S2-01] OpenCV 4.x, *Camera Calibration and 3D Reconstruction*. <https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html>。由于文档网站拒绝自动访问，已对照 `modules/calib3d/include/opencv2/calib3d.hpp`（4.x 分支）的源代码注释进行核对。Text。
- [S2-02] OpenCV 4.x, *Fisheye camera model*. <https://docs.opencv.org/4.x/db/d58/group__calib3d__fisheye.html>。对照同一源代码核对。Text。
- [S2-03] Z. Zhang, "A flexible new technique for camera calibration," *IEEE TPAMI* 22(11):1330–1334, 2000. DOI [10.1109/34.888718](https://doi.org/10.1109/34.888718)。Bibliographic。
- [S2-04] J. Kannala, S. S. Brandt, "A generic camera model and calibration method for conventional, wide-angle, and fish-eye lenses," *IEEE TPAMI* 28(8):1335–1340, 2006. DOI [10.1109/TPAMI.2006.153](https://doi.org/10.1109/TPAMI.2006.153)。阅读了作者版本的 §II。
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses," *Photogrammetric Engineering* 32(3):444–462, 1966。Bibliographic（仅图书馆记录）。
- [S2-07] R. D. Fiete, "Image quality and λFN/p for remote sensing systems," *Optical Engineering* 38(7):1229–1240, 1999. DOI [10.1117/1.602169](https://doi.org/10.1117/1.602169)。书目记录与摘要。
- [S2-08] OpenCV 4.x Python 教程 *Camera Calibration*（源文件 `py_calibration.markdown`）。Text。

厂商与大学资料：

- [S3-01] Edmund Optics, *Understanding Focal Length and Field of View*. <https://www.edmundoptics.com/knowledge-center/application-notes/imaging/understanding-focal-length-and-field-of-view/>。Text（在 edmundoptics.eu 地区站点的副本上阅读）。
- [S3-02] Edmund Optics, *System Throughput, f/#, and Numerical Aperture*。Text（地区站点副本）。
- [S3-03] Edmund Optics, *The Airy Disk and Diffraction Limit*。Text（地区站点副本）。
- [S3-04] Edmund Optics, *Depth of Field and Depth of Focus*。Text（地区站点副本）。
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*。Text（地区站点副本）。
- [S3-06] Edmund Optics, *Distortion*。Text（地区站点副本）。
- [S3-07] Edmund Optics, *Sensor Relative Illumination, Roll-Off, and Vignetting*。Text（在 edmundoptics.co.uk 地区站点的副本上阅读）。
- [S3-08] Edmund Optics, *Imaging Electronics 101: Understanding Camera Sensors for Machine Vision Applications*。Text（地区站点副本）；其中一处关于微透镜的过时说法未被采用。
- [S3-09] Edmund Optics, *Telecentric Design Topics*。Text（地区站点副本）。
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer* 讲义，亚利桑那大学，2019。Partial。
- [S3-13] Schneider-Kreuznach, *Lenses, lights, camera and action: Applying cinematography lessons to machine vision*。Text。
- [S3-14] 田纳西大学 Phys222 *Resolving power*；KTH *Modulation transfer function* 讲义。Text。
- [S3-15] Imatest, *Diffraction and optimum aperture*. <https://www.imatest.com/docs/diffraction-and-optimum-aperture/>。Text（该页面中一处括号内对 N 的定义是颠倒的，未被采用）。
- [S3-16] R. Juergens, OPTI 517 *Image Quality* 讲义，亚利桑那大学。Partial。
- [S3-17] Opticks 文档，*Static Contributors to the MTF: Detector*. <https://opticks.readthedocs.io/en/latest/models/sharpness/sharpness_pt2_det.html>。Text。
- [S3-18] Andover Corporation, *Optical Bandpass Filters Fundamentals*. <https://andovercorp.com/optical-bandpass-filters-fundamentals/>。Text。
- [S3-19] Thorlabs FDS100 硅光电二极管规格书（由某大学实验室托管的副本）。Text；单一器件，属于厂商参数。
- [S3-20] Shimadzu 关于硅探测器波长范围的 UV-Vis FAQ；PVEducation, *General properties of silicon*。Text。
- [S3-21] IDEX Health & Science (Semrock), *Filter Spectra at Non-normal Angles of Incidence*。Text（定性）。
- [S3-22] Alluxa, *Specifying hard coated filters*。Text（定性）。
- [S3-24] [S1-04] 的 SPIE 节选，*Diffraction MTF*。Partial。
- [S3-25] J. A. Shaw, EELE582 *Optical System Design – MTF*，蒙大拿州立大学。Partial。
- [S3-26] Alluxa, *Angle of Incidence (AOI) and Polarization*. <https://alluxa.com/optical-filter-specs/angle-of-incidence-aoi-and-polarization/>。Text。

仅作背景：

- [S4-01] R. Butler, "Making sensor sizes less misleading," DPReview, 2022-07-28。Secondary。
- [S4-02] Wikipedia, *Anti-aliasing filter*。Secondary。
- [S4-04] P. Bourke, *Fisheye types*。Secondary。

标准：

- [S5-01] ISO 12233:2024, *Digital cameras — Resolution and spatial frequency responses*, edition 5。仅目录条目。

---

[← 上一节：目录](../README.md) | [目录](../README.md) | [下一节：01.1 成像光学基础 →](01_Imaging_Optics_Fundamentals.md)
