[English](../../en/04_Sensor_Noise/README.md) | **简体中文** | [한국어](../../ko-KR/04_Sensor_Noise/README.md)

# 04 传感器噪声（Sensor Noise）

每一个 RAW 值都是一个随机数。本章说明它的随机性从何而来（光子、读出链路、ADC、暗电流、像素间差异），如何在线性 RAW 域中把它写成一个模型，如何用暗帧、平场和光子转移曲线测量模型参数，以及如何合成服从同一模型的 RAW 噪声。测量定义遵循 EMVA 1288 Release 4.0 Linear [R1]。像素结构（4T 像素、CDS、浮动扩散）见 [02 图像传感器](../02_Image_Sensor/README.md)；降噪算法属于第 07、11 和 12 章。

> **本章数值的标注方式**
>
> - **理论**：本章公式的计算结果。
> - **EMVA 1288**：EMVA 1288 Release 4.0 Linear [R1] 中的规范性陈述，引用时注明章节号和公式编号。
> - **仿真**：Python 示例的输出（合成数据）。它从不被称为测量结果。
> - **项目规则 / 工程建议**：本项目所做的选择，而不是任何标准的要求（例如 1 % 的 x 误差门限、9 单元边缘裁剪、0.10 的图案相关性经验阈值、lag = 2 个块）。
> - **概念**：示意图。
> - 本版本没有任何实测传感器数据。所有参数值都是示例参数，不描述任何真实传感器。任何工具结果都不是对 EMVA 1288 符合性或硬件验证的声明；满足该标准的单项要求并不等于符合该标准。

## 主题

| 编号 | 主题 | 回答的问题 |
|---|---|---|
| 04.1 | [噪声基础](01_Noise_Fundamentals.md) | 随机变量、时间噪声与空间噪声、数据域（DN_raw / DN / e⁻ / 归一化）、符号约定 |
| 04.2 | [光子散粒噪声](02_Photon_Shot_Noise.md) | 泊松统计、QE 稀疏化、散粒噪声的缩放规律、光源波动导致的混合泊松分布 |
| 04.3 | [读出噪声与量化噪声](03_Read_and_Quantization_Noise.md) | 读出噪声、$\Delta^2/12$ 及其成立条件、EMVA 低信号极限、固定曝光下的时间暗噪声与读出噪声的区别 |
| 04.4 | [暗信号与暗电流](04_Dark_Signal_and_Dark_Current.md) | 暗信号随曝光时间和温度的变化、暗电流散粒噪声、热像素 |
| 04.5 | [FPN、DSNU 与 PRNU](05_FPN_DSNU_PRNU.md) | DSNU、PRNU、行/列/像素分解（EMVA Eq. (44) 与 ANOVA 的对比）、多帧校正、缺陷、RTS |
| 04.6 | [泊松-高斯模型](06_Poisson_Gaussian_Model.md) | $\operatorname{Var}(y\mid x)=ax+b$、黑电平约定与误差、归一化、缩放、截断 |
| 04.7 | [光子转移曲线](07_Photon_Transfer_Curve.md) | 双帧差分、多帧方差、PTC、拟合范围、不确定度、漂移 |
| 04.8 | [系统增益与转换增益](08_System_Gain_and_Conversion_Gain.md) | CG（µV/e⁻）与 $K$（DN/e⁻）与 $1/K$（e⁻/DN）、增益链、模拟增益与数字增益、HCG/LCG |
| 04.9 | [暗场校准](09_Dark_Frame_Calibration.md) | 暗帧采集规程、暗帧工具、RAW 文件读取（`noise-capture-record/0.2`）、质量诊断 |
| 04.10 | [平场校准](10_Flat_Field_Calibration.md) | 平场规程、PRNU 流程 A 与 B、高通滤波、增益图与响应图、照明均匀性 |
| 04.11 | [噪声参数拟合](11_Noise_Parameter_Fitting.md) | PTC 与拟合规程、`ptc-points/1.0` 交接、OLS/WLS、x 误差门限、线性度、Bayer 通道 |
| 04.12 | [信噪比与动态范围](12_SNR_and_Dynamic_Range.md) | EMVA SNR、$\mu_{p.\min}$、DR、总 SNR、输出与边界 |
| 04.13 | [RAW 噪声合成](13_RAW_Noise_Synthesis.md) | 曝光归一化、合成算法、两种输出模式、噪声预算、统计验证、训练数据注意事项 |
| 04.14 | [工程指南](14_Engineering_Guide.md) | 检查清单、常见错误、问题排查、质量警告、大数组、可复现环境 |

建议阅读顺序：04.1 → 04.2 → 04.3 → 04.4 → 04.5 → 04.6 → 04.7 → 04.8。模型（04.6）放在测量（04.7）之前，因为 PTC 是测量该模型参数的一种方法。04.9–04.11 是标定流程，04.12–04.13 使用标定结果，04.14 汇总实践规则。

## 公式

三种语言版本的公式编号相同。编号中的空缺是有意保留的。

| 公式 | 含义 | 主题 |
|---|---|---|
| (4.1)–(4.3) | 样本均值、无偏样本方差、独立变量之和与缩放变量的方差 | 04.1 |
| (4.5)–(4.7) | 泊松分布、均值 = 方差、QE 稀疏化 | 04.2 |
| (4.8) | 以 e⁻ 和 DN 表示的散粒噪声与信号的关系 | 04.2 |
| (4.9) | 混合泊松方差（波动光源） | 04.2 |
| (4.10) | 折算到输入端的读出噪声源之和 | 04.3 |
| (4.11) | 量化方差 $\Delta^2/12$ | 04.3 |
| (4.12)–(4.14) | 时间暗方差、由暗方差得到 $\sigma_d$、低暗噪声时的上界 | 04.3 |
| (4.15)–(4.16) | 暗信号和暗方差随曝光时间的变化 | 04.4 |
| (4.17) | EMVA 早期版本中的倍增温度模型（仅作历史参考） | 04.4 |
| (4.18) | 平均图像的空间方差（总体矩） | 04.5 |
| (4.19) | 对 $L$ 帧取平均后的空间方差 | 04.5 |
| (4.20) | 行、列与像素分量（EMVA Eq. (44)） | 04.5 |
| (4.21)–(4.22) | $\mathrm{DSNU}_{1288}$、$\mathrm{PRNU}_{1288}$ | 04.5 |
| (4.23) | 空间方差随信号的变化（PRNU 项） | 04.5 |
| (4.23a) | EMVA 高通滤波的白噪声增益 | 04.5, 04.10 |
| (4.24)–(4.25) | 生成式噪声模型与 $\operatorname{Var}(y\mid x)=ax+b$ | 04.6 |
| (4.26) | 由 $K$、暗噪声与量化得到的 $a$ 和 $b$ | 04.6 |
| (4.27) | 黑电平误差 $b'=b+a\delta$ | 04.6 |
| (4.28) | 归一化到 $[0,1]$ | 04.6 |
| (4.29) | 确定性缩放 $a'=ka$、$b'=k^2b$ | 04.6, 04.13 |
| (4.30) | $N$ 幅独立帧的平均与求和 | 04.6 |
| (4.31) | 在 0 处截断的正态变量的矩 | 04.6 |
| (4.32), (4.32a) | 双帧差分方差及其一般期望 | 04.7 |
| (4.33) | 双帧空间协方差 | 04.5, 04.7 |
| (4.34) | 多帧时间方差 | 04.7 |
| (4.35), (4.35a) | 光子转移关系；减去暗信号后的期望 | 04.7, 04.11 |
| (4.36), (4.36a) | 方差估计的不确定度 | 04.7 |
| (4.37) | 两帧间亮度变化引起的方差偏差 | 04.7 |
| (4.38)–(4.39) | 增益链；$K$ 与 $1/K$ | 04.8 |
| (4.40) | 两个相互独立的 HCG/LCG 比值估计 | 04.8 |
| (4.49)–(4.51) | SNR、绝对灵敏度阈值、动态范围 | 04.12 |
| (4.52)–(4.53) | 总 SNR、最大 SNR | 04.12 |
| (4.55) | 异方差高斯近似 | 04.13 |
| (4.56) | 统计验证所用的矩 | 04.13 |

## 图

所有图都是 `assets/04_Sensor_Noise/` 中的 SVG 文件，由 [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py) 生成。

| 图 | 标注 | 内容 | 主题 |
|---|---|---|---|
| 4-1 | 概念 | 从光子到 RAW 的信号链及噪声注入点（光子 / e⁻ / V / DN） | 04.1, 04.8 |
| 4-2 | 概念 | 每个像素沿时间的时间统计与跨平均图像的空间统计 | 04.1, 04.7 |
| 4-3 | 概念 | 帧差分：固定图案相互抵消，时间方差加倍 | 04.7 |
| 4-4 | 理论 | 噪声随信号的变化（双对数）：读出/暗噪声底、散粒噪声、PRNU、总噪声、饱和 | 04.2, 04.3, 04.6 |
| 4-5 | 仿真 | 合成帧的 PTC，含拟合范围、被排除的点和拟合直线 | 04.7, 04.11 |
| 4-6 | 仿真 + 理论 | $\operatorname{Var}(y\mid x)=ax+b$ 与分箱样本方差及 95 % 区间带 | 04.6, 04.13 |
| 4-7 | 概念 | 暗帧与平场的采集和处理流程 | 04.9, 04.10 |
| 4-8 | 仿真 | 合成暗图案分解为行、列和像素分量 | 04.5 |
| 4-9 | 概念 | PRNU 流程 A 与流程 B | 04.5, 04.10 |
| 4-10 | 理论 | HCG 与 LCG 模型参数的 SNR、线性范围、切换点 | 04.8 |
| 4-11 | 理论 | (a) 量化方差随码值相位的变化；(b) 0 和 $W$ 附近的截断分布 | 04.3, 04.6 |
| 4-12 | 理论 | 长曝光与短曝光的归一化方差和 SNR | 04.13 |
| 4-13 | 概念 | RAW 合成：干净信号 → 噪声 → 浮点或 RAW 输出 → 验证 | 04.13 |
| 4-14 | 概念 | RGGB 马赛克拆分为 R / Gr / Gb / B 平面 | 04.11 |
| 4-15 | 理论 | EMVA SNR 随光子数的变化、阈值、饱和、DR | 04.12 |

## 术语

三种语言版本中都使用同一张表。韩语一栏尚未经过以韩语为母语的图像传感器工程师审阅。

| English | 简体中文 | 한국어 | Symbol | Unit |
|---|---|---|---|---|
| Photon shot noise | 光子散粒噪声 | 광자 샷 노이즈 | $\sigma_e$ | e⁻ |
| Read noise ($t\to0$) | 读出噪声（$t\to0$） | 리드 노이즈(읽기 노이즈, $t\to0$) | $\sigma_{d.0}$ | e⁻ |
| Temporal dark noise at fixed exposure | 固定曝光下的时间暗噪声 | 고정 노출에서의 시간 암노이즈 | $\sigma_d(t)$ | e⁻ |
| Quantization noise | 量化噪声 | 양자화 노이즈 | $\sigma_q$ | DN |
| Pre-quantization (continuous) variance | 量化前（连续）方差 | 양자화 전(연속) 분산 | $b_\text{pre}$ | DN² |
| Native ADC step | ADC 原生步长 | ADC 고유 스텝(원래 LSB 간격) | $\Delta$ (`adc_lsb_dn`) | DN |
| Container (storage word) | 存储容器（存储字长） | 컨테이너(저장 워드) | – | bit |
| Dark signal | 暗信号 | 암신호 | $\mu_d$ | e⁻ |
| Dark current | 暗电流 | 암전류 | $\mu_I$ | e⁻/(pixel·s) |
| Hot pixel | 热像素 | 핫 픽셀 | – | – |
| Dark signal non-uniformity | 暗信号非均匀性（DSNU） | 암신호 불균일성(DSNU) | $\mathrm{DSNU}_{1288}$ | e⁻ |
| Photo response non-uniformity | 光响应非均匀性（PRNU） | 광응답 불균일성(PRNU) | $\mathrm{PRNU}_{1288}$ | % |
| Fixed pattern noise | 固定模式噪声（FPN） | 고정 패턴 노이즈(FPN) | – | – |
| Temporal noise / spatial non-uniformity | 时间噪声 / 空间非均匀性 | 시간 노이즈 / 공간 불균일성 | $\sigma^2$ / $s^2$ | DN² |
| Photon transfer curve | 光子转移曲线（PTC） | 광자 전달 곡선(PTC) | – | – |
| PTC point hand-off (`ptc-points/1.0`) | PTC 点交接格式（`ptc-points/1.0`） | PTC 포인트 전달 형식(`ptc-points/1.0`) | – | – |
| Capture record (`noise-capture-record/0.2`) | 采集记录（`noise-capture-record/0.2`） | 캡처 기록(`noise-capture-record/0.2`) | – | – |
| Overall system gain | 系统增益（总增益） | 시스템 게인(전체 게인) | $K$ | DN/e⁻ |
| Inverse system gain | 系统增益的倒数 | 시스템 게인의 역수 | $1/K$ | e⁻/DN |
| Conversion gain | 转换增益 | 변환 게인 | $\mathrm{CG}$ | µV/e⁻ |
| High / low conversion gain | 高/低转换增益（HCG/LCG） | 고/저 변환 게인(HCG/LCG) | – | – |
| Analog gain / digital gain | 模拟增益 / 数字增益 | 아날로그 게인 / 디지털 게인 | $G_\text{a}$ / $G_\text{d}$ | × |
| Black level / white level | 黑电平 / 白电平 | 블랙 레벨 / 화이트 레벨 | $\mathrm{BL}$ / $W$ | DN_raw |
| Black-level pileup | 黑电平码值堆积 | 블랙 레벨 코드 누적(파일업) | – | fraction |
| Underflow (zero codes) | 下溢（0 码） | 언더플로(0 코드) | – | fraction |
| Saturation capacity | 饱和容量 | 포화 용량 | $\mu_{e.\text{sat}}$ | e⁻ |
| Full-well capacity | 满阱容量 | 풀 웰 용량 | $\mathrm{FWC}$ | e⁻ |
| Absolute sensitivity threshold | 绝对灵敏度阈值 | 절대 감도 임계값 | $\mu_{p.\min}$ | photons |
| Signal-to-noise ratio | 信噪比 | 신호 대 잡음비 | SNR | 1, dB |
| Dynamic range | 动态范围 | 다이내믹 레인지 | DR | 1, dB |
| Dark frame / flat field | 暗帧 / 平场 | 다크 프레임 / 플랫 필드 | – | – |
| Response map / gain map (correction multiplier) | 响应图 / 增益图（校正乘数） | 응답 맵 / 게인 맵(보정 승수) | $r_i$ / $c_i$ | 1 |
| High-pass filter (EMVA) | 高通滤波（EMVA） | 하이패스 필터(EMVA) | $H$ | – |
| Finite-ROI centering factor | 有限区域中心化系数 | 유한 ROI 중심화 계수 | $c_R(H)$ | 1 |
| Poisson-Gaussian model | 泊松-高斯模型 | 포아송-가우시안 모델 | $a$, $b$ | DN, DN² |
| Exposure normalization | 曝光归一化 | 노출 정규화 | $k$ | × |

## 代码与可复现环境

- 软件包：[sensor_noise](../../../examples/python/sensor_noise/README.md)（噪声模型、SNR/DR、曝光归一化、HCG/LCG 比较、PTC 拟合、暗帧与平场标定、RAW 合成）。每个工具都返回 `{"v": …, "notes": […], "invalid": […], "label": …}`；无法计算的量为 `null`，从不为 NaN。
- [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py)：一个完整的合成标定闭环（生成 RAW → 暗帧统计 → 平场统计 → PTC 点 → PTC 拟合 → 噪声模型 → RAW 合成 → 理论统计与合成统计对比）。
- [sensor_noise_capture_example.py](../../../examples/python/sensor_noise_capture_example.py)：将一份未打包的小端 uint16 采集数据及其 `noise-capture-record/0.2` 记录写入临时文件夹，并用 `calibrate_dark` 读取。
- [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py)：本章所有图。

各页中的 Python 代码块可在 `examples/python` 下直接运行。在仓库根目录下搭建环境：

```bash
python -m pip install -r requirements-examples.txt
cd examples/python
python sensor_noise_workflow.py
```

!!! note "可复现环境"
    `requirements-examples.txt` 列出了 NumPy、SciPy 和 jsonschema。示例和测试需要它们（SciPy 和 jsonschema 仅测试需要）。网站构建使用其自己的 `requirements.txt`。JavaScript 计算器测试需要 Node.js 18 或更新版本：将 `node` 放入 `PATH`，或把环境变量 `SENSOR_NOISE_NODE` 设为该可执行文件。在仓库根目录下运行 `python -m unittest discover -s tests -p "test_sensor_noise*.py" -v` 和 `node tests/sensor_noise_calculator.test.js`。跨语言测试被跳过意味着这些检查没有运行；它不算通过。

## 验证范围的限制

- **没有硬件测量。** 本章中的每个数值都是示例参数、理论结果或仿真结果。任何器件的暗信号路径、DCG 时序或黑电平钳位行为都未经验证。
- **未阅读或仅部分阅读的来源：** Janesick 的 *Photon Transfer* [R3]、Foi 2009 [R11] 的正文（仅读了标题页和摘要）、TPAMI 扩展版 [R6]、ISO 15739 和 ISO 12232 [R12]（连范围页都未读）、CVPR 2020 的最终版 PDF [R5]（只读了 arXiv v2）、Hasinoff 2010 [R9] 以及 Mäkitalo & Foi 2013 [R8]。Foi 2008 [R4] 只读了作者最终版，因此不引用期刊页码。对这些来源，本章只引用书目信息，或实际读过的章节和公式。
- EMVA 1288 没有规定其高通滤波的边界处理方式，其附录 E.3 的推导也未被详细研究。[R1] 的 Eq. (50) 和 Eq. (51) 措辞有歧义；本章所做的选择在 04.7 和 04.11 中说明。
- 关于双转换增益的唯一厂商来源 [R14] 是一个不含器件参数的网页。本章没有从中推导任何浮动扩散、转换增益或满阱容量数值，也没有从中得出任何“同一电荷包”的陈述。
- 韩语术语尚未经过以韩语为母语的审阅者审阅。

## 全章参考文献

每个主题只列出其使用的来源。核实程度说明实际读过哪些内容。

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf> (download page: <https://www.emva.org/standards-technology/emva-1288/emva-standard-1288-downloads-2/>). License © EMVA, CC 4.0 BY-ND. 已读全文；章节号、公式编号和页码均已核对。
- [R2] EMVA, *EMVA Standard 1288, Release 4.0 General*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf>. 只读了前言和范围。
- [R3] J. R. Janesick, *Photon Transfer: DN → λ*, SPIE Press, 2007. DOI [10.1117/3.725073](https://doi.org/10.1117/3.725073). 仅有书目信息；未读正文。
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Transactions on Image Processing*, 17(10):1737–1754, Oct. 2008. DOI [10.1109/TIP.2008.2001399](https://doi.org/10.1109/TIP.2008.2001399). 读了作者最终版（§II 和 §IV）；只引用章节号和公式编号。
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. 读了 arXiv v2 的 §1–§3.2；未读会议版 PDF。
- [R6] K. Wei, Y. Fu, Y. Zheng, J. Yang, "Physics-based Noise Modeling for Extreme Low-light Photography," *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 2021. DOI [10.1109/TPAMI.2021.3103114](https://doi.org/10.1109/TPAMI.2021.3103114). 仅有书目信息。
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037（IEEE Xplore 页码；CVF 开放获取版 PDF 的页码不同）. DOI [10.1109/CVPR.2019.01129](https://doi.org/10.1109/CVPR.2019.01129); arXiv:1811.11127. 读了 arXiv 的 §3.1。
- [R8] M. Mäkitalo, A. Foi, "Optimal Inversion of the Generalized Anscombe Transformation for Poisson-Gaussian Noise," *IEEE Transactions on Image Processing*, 22(1):91–103, 2013. DOI [10.1109/TIP.2012.2202675](https://doi.org/10.1109/TIP.2012.2202675). 仅有书目信息。
- [R9] S. W. Hasinoff, F. Durand, W. T. Freeman, "Noise-optimal capture for high dynamic range photography," CVPR 2010, pp. 553–560. DOI [10.1109/CVPR.2010.5540167](https://doi.org/10.1109/CVPR.2010.5540167). 仅有书目信息。
- [R10] A. Abdelhamed, S. Lin, M. S. Brown, "A High-Quality Denoising Dataset for Smartphone Cameras," CVPR 2018, pp. 1692–1700. DOI [10.1109/CVPR.2018.00182](https://doi.org/10.1109/CVPR.2018.00182). 仅有书目信息。
- [R11] A. Foi, "Clipped noisy images: Heteroskedastic modeling and practical denoising," *Signal Processing*, 89(12):2609–2629, Dec. 2009. DOI [10.1016/j.sigpro.2009.04.035](https://doi.org/10.1016/j.sigpro.2009.04.035). 只读了作者预印本的标题页和摘要。
- [R12] ISO 15739 (digital camera noise measurement) and ISO 12232 (exposure index and ISO speed). 未获取；不引用任何条款。
- [R13] BIPM, 26th CGPM (2018), Resolution 1, "On the revision of the International System of Units (SI)." <https://www.bipm.org/en/-/resolution-cgpm-26-1>. 已读：自 2019 年 5 月 20 日起，元电荷精确等于 $1.602\,176\,634\times10^{-19}$ C。
- [R14] Sony Semiconductor Solutions, "Hybrid Frame-HDR (HF-HDR)" technology page. <https://www.sony-semicon.com/en/technology/mobile/hf-hdr.html>. 于 2026-12-09 阅读。它描述了以高转换增益和低转换增益读出同一长曝光并将两者合成（DCG-HDR）。它没有给出器件参数，也没有说明两次读出来自同一电荷包。

---

[← 上一章：03 传感器时序](../03_Sensor_Timing/README.md) | [目录](../README.md) | [下一节：04.1 噪声基础 →](01_Noise_Fundamentals.md)
