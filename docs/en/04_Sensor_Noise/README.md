**English** | [简体中文](../../zh-CN/04_Sensor_Noise/README.md) | [한국어](../../ko-KR/04_Sensor_Noise/README.md)

# 04 Sensor Noise

Every RAW value is a random number. This chapter describes where its randomness comes from (photons, the readout chain, the ADC, dark current, pixel-to-pixel differences), how to write it as a model in the linear RAW domain, how to measure the model parameters with dark frames, flat fields and the photon transfer curve, and how to synthesize RAW noise that follows the same model. The measurement definitions follow EMVA 1288 Release 4.0 Linear [R1]. Pixel structure (4T pixel, CDS, floating diffusion) is explained in [02 Image Sensor](../02_Image_Sensor/README.md); denoising algorithms belong to chapters 07, 11 and 12.

> **How numbers are labelled in this chapter**
>
> - **Theory**: a result of this chapter's equations.
> - **EMVA 1288**: a normative statement of EMVA 1288 Release 4.0 Linear [R1], cited with section and equation number.
> - **Simulated**: output of the Python examples (synthetic data). It is never called a measurement.
> - **Project rule / engineering recommendation**: a choice made in this project, not a requirement of any standard (for example the 1 % x-error gate, the 9-cell edge crop, the 0.10 pattern-correlation heuristic, lag = 2 blocks).
> - **Concept**: a schematic drawing.
> - There is no measured sensor data in this version. All parameter values are example parameters and do not describe a real sensor. No tool result is a claim of EMVA 1288 compliance or of hardware validation; meeting single requirements of the standard is not conformance.

## Topics

| No. | Topic | What it answers |
|---|---|---|
| 04.1 | [Noise Fundamentals](01_Noise_Fundamentals.md) | Random variables, temporal vs spatial noise, data domains (DN_raw / DN / e⁻ / normalized), notation |
| 04.2 | [Photon Shot Noise](02_Photon_Shot_Noise.md) | Poisson statistics, QE thinning, shot-noise scaling, mixed Poisson from source fluctuation |
| 04.3 | [Read and Quantization Noise](03_Read_and_Quantization_Noise.md) | Read noise, $\Delta^2/12$ and its conditions, EMVA low-signal limit, temporal dark noise at a fixed exposure versus read noise |
| 04.4 | [Dark Signal and Dark Current](04_Dark_Signal_and_Dark_Current.md) | Dark signal versus exposure and temperature, dark-current shot noise, hot pixels |
| 04.5 | [FPN, DSNU and PRNU](05_FPN_DSNU_PRNU.md) | DSNU, PRNU, row/column/pixel split (EMVA Eq. (44) versus ANOVA), multi-frame correction, defects, RTS |
| 04.6 | [Poisson-Gaussian Model](06_Poisson_Gaussian_Model.md) | $\operatorname{Var}(y\mid x)=ax+b$, black-level conventions and errors, normalization, scaling, clipping |
| 04.7 | [Photon Transfer Curve](07_Photon_Transfer_Curve.md) | Two-frame difference, multi-frame variance, PTC, fit range, uncertainty, drift |
| 04.8 | [System Gain and Conversion Gain](08_System_Gain_and_Conversion_Gain.md) | CG (µV/e⁻) vs $K$ (DN/e⁻) vs $1/K$ (e⁻/DN), gain chain, analog vs digital gain, HCG/LCG |
| 04.9 | [Dark Frame Calibration](09_Dark_Frame_Calibration.md) | Dark capture protocol, dark tool, RAW file reading (`noise-capture-record/0.2`), quality diagnostics |
| 04.10 | [Flat-Field Calibration](10_Flat_Field_Calibration.md) | Flat-field protocol, PRNU flows A and B, high-pass filter, gain map vs response map, illumination uniformity |
| 04.11 | [Noise Parameter Fitting](11_Noise_Parameter_Fitting.md) | PTC and fitting protocols, `ptc-points/1.0` hand-off, OLS/WLS, x-error gate, linearity, Bayer channels |
| 04.12 | [SNR and Dynamic Range](12_SNR_and_Dynamic_Range.md) | EMVA SNR, $\mu_{p.\min}$, DR, total SNR, outputs and boundaries |
| 04.13 | [RAW Noise Synthesis](13_RAW_Noise_Synthesis.md) | Exposure normalization, synthesis algorithm, two output modes, noise budgets, statistical validation, training-data caveats |
| 04.14 | [Engineering Guide](14_Engineering_Guide.md) | Checklists, common mistakes, troubleshooting, quality warnings, large arrays, reproducible environment |

Suggested order: 04.1 → 04.2 → 04.3 → 04.4 → 04.5 → 04.6 → 04.7 → 04.8. The model (04.6) comes before the measurement (04.7), because the PTC is a way to measure the parameters of that model. Pages 04.9–04.11 are the calibration workflow, 04.12–04.13 use its results, and 04.14 collects the practical rules.

## Equations

Equation numbers are the same in all three languages. Gaps in the sequence are intentional.

| Equation | Meaning | Topic |
|---|---|---|
| (4.1)–(4.3) | Sample mean, unbiased sample variance, variance of independent sums and of scaled variables | 04.1 |
| (4.5)–(4.7) | Poisson distribution, mean = variance, QE thinning | 04.2 |
| (4.8) | Shot noise versus signal in e⁻ and in DN | 04.2 |
| (4.9) | Mixed Poisson variance (fluctuating source) | 04.2 |
| (4.10) | Input-referred sum of readout noise sources | 04.3 |
| (4.11) | Quantization variance $\Delta^2/12$ | 04.3 |
| (4.12)–(4.14) | Temporal dark variance, $\sigma_d$ from the dark variance, low-dark-noise upper bound | 04.3 |
| (4.15)–(4.16) | Dark signal and dark variance versus exposure time | 04.4 |
| (4.17) | Doubling-temperature model of earlier EMVA releases (historical only) | 04.4 |
| (4.18) | Spatial variance of the mean image as a population moment | 04.5 |
| (4.19) | Spatial variance after averaging $L$ frames | 04.5 |
| (4.20) | Row, column and pixel components (EMVA Eq. (44)) | 04.5 |
| (4.21)–(4.22) | $\mathrm{DSNU}_{1288}$, $\mathrm{PRNU}_{1288}$ | 04.5 |
| (4.23) | Spatial variance versus signal (PRNU term) | 04.5 |
| (4.23a) | White-noise gain of the EMVA high-pass filter | 04.5, 04.10 |
| (4.24)–(4.25) | Generative noise model and $\operatorname{Var}(y\mid x)=ax+b$ | 04.6 |
| (4.26) | $a$ and $b$ from $K$, dark noise and quantization | 04.6 |
| (4.27) | Black-level error $b'=b+a\delta$ | 04.6 |
| (4.28) | Normalization to $[0,1]$ | 04.6 |
| (4.29) | Deterministic scaling $a'=ka$, $b'=k^2b$ | 04.6, 04.13 |
| (4.30) | Average and sum of $N$ independent frames | 04.6 |
| (4.31) | Moments of a normal variable clipped at 0 | 04.6 |
| (4.32), (4.32a) | Two-frame difference variance and its general expectation | 04.7 |
| (4.33) | Two-frame spatial covariance | 04.5, 04.7 |
| (4.34) | Multi-frame temporal variance | 04.7 |
| (4.35), (4.35a) | Photon transfer relation; expectation after dark subtraction | 04.7, 04.11 |
| (4.36), (4.36a) | Uncertainty of a variance estimate | 04.7 |
| (4.37) | Variance bias from a brightness change between two frames | 04.7 |
| (4.38)–(4.39) | Gain chain; $K$ and $1/K$ | 04.8 |
| (4.40) | Two independent HCG/LCG ratio estimates | 04.8 |
| (4.49)–(4.51) | SNR, absolute sensitivity threshold, dynamic range | 04.12 |
| (4.52)–(4.53) | Total SNR, maximum SNR | 04.12 |
| (4.55) | Heteroscedastic Gaussian approximation | 04.13 |
| (4.56) | Moments used for statistical validation | 04.13 |

## Figures

All figures are SVG files in `assets/04_Sensor_Noise/`, generated by [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py).

| Figure | Label | Content | Topic |
|---|---|---|---|
| 4-1 | Concept | Signal chain from photons to RAW and the noise injection points (photons / e⁻ / V / DN) | 04.1, 04.8 |
| 4-2 | Concept | Temporal statistics along time per pixel vs spatial statistics across the averaged image | 04.1, 04.7 |
| 4-3 | Concept | Frame difference: fixed pattern cancels, temporal variance doubles | 04.7 |
| 4-4 | Theory | Noise versus signal (log–log): read/dark floor, shot noise, PRNU, total, saturation | 04.2, 04.3, 04.6 |
| 4-5 | Simulated | PTC of synthetic frames with fit range, excluded points and fit line | 04.7, 04.11 |
| 4-6 | Simulated + Theory | $\operatorname{Var}(y\mid x)=ax+b$ with binned sample variances and 95 % band | 04.6, 04.13 |
| 4-7 | Concept | Dark and flat capture and processing flow | 04.9, 04.10 |
| 4-8 | Simulated | Synthetic dark pattern split into row, column and pixel components | 04.5 |
| 4-9 | Concept | PRNU flow A versus flow B | 04.5, 04.10 |
| 4-10 | Theory | SNR of HCG and LCG model parameters, linear ranges, switch point | 04.8 |
| 4-11 | Theory | (a) quantization variance versus code phase; (b) clipped distribution near 0 and $W$ | 04.3, 04.6 |
| 4-12 | Theory | Normalized variance and SNR of a long and a short exposure | 04.13 |
| 4-13 | Concept | RAW synthesis: clean signal → noise → float or RAW output → validation | 04.13 |
| 4-14 | Concept | RGGB mosaic split into R / Gr / Gb / B planes | 04.11 |
| 4-15 | Theory | EMVA SNR versus photons, threshold, saturation, DR | 04.12 |

## Terms

The same table appears in all three languages. The Korean column has not yet been reviewed by a native-speaking image-sensor engineer.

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

## Code and reproducible environment

- Package: [sensor_noise](../../../examples/python/sensor_noise/README.md) (noise model, SNR/DR, exposure normalization, HCG/LCG comparison, PTC fitting, dark and flat calibration, RAW synthesis). Every tool returns `{"v": …, "notes": […], "invalid": […], "label": …}`; quantities that cannot be computed are `null`, never NaN.
- [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py): a complete synthetic calibration loop (generate RAW → dark statistics → flat statistics → PTC points → PTC fit → noise model → RAW synthesis → theory versus synthetic statistics).
- [sensor_noise_capture_example.py](../../../examples/python/sensor_noise_capture_example.py): writes an unpacked little-endian uint16 capture and its `noise-capture-record/0.2` record into a temporary folder and reads it with `calibrate_dark`.
- [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py): all figures of this chapter.

The Python blocks in the pages run as they are from `examples/python`. Set up the environment from the repository root:

```bash
python -m pip install -r requirements-examples.txt
cd examples/python
python sensor_noise_workflow.py
```

!!! note "Reproducible environment"
    `requirements-examples.txt` lists NumPy, SciPy and jsonschema. They are needed for the examples and the tests (SciPy and jsonschema only for the tests). The site build keeps its own `requirements.txt`. The JavaScript calculator tests need Node.js 18 or newer: put `node` on `PATH` or set the environment variable `SENSOR_NOISE_NODE` to the executable. Run `python -m unittest discover -s tests -p "test_sensor_noise*.py" -v` and `node tests/sensor_noise_calculator.test.js` from the repository root. A skipped cross-language test means the checks were not run; it is not a pass.

## Verification limits

- **No hardware measurement.** Every number in this chapter is an example parameter, a theoretical result or a simulation. No dark path, DCG timing or black-level clamp behaviour of any device has been verified.
- **Sources not read or only partly read:** Janesick's *Photon Transfer* [R3], the text of Foi 2009 [R11] (title page and abstract only), the TPAMI extension [R6], ISO 15739 and ISO 12232 [R12] (not even the scope page), the CVPR 2020 final PDF [R5] (only arXiv v2 was read), Hasinoff 2010 [R9] and Mäkitalo & Foi 2013 [R8]. Foi 2008 [R4] was read in the author's final version only, so journal page numbers are not cited. For these sources the chapter cites only the bibliographic entry, or the sections and equations that were actually read.
- EMVA 1288 does not specify the border handling of its high-pass filter, and its Appendix E.3 derivation was not studied in detail. Eq. (50) and Eq. (51) of [R1] are ambiguous in wording; the choices made here are stated in 04.7 and 04.11.
- The only vendor source on dual conversion gain [R14] is one web page without device parameters. No floating-diffusion, conversion-gain or full-well value, and no "same charge packet" statement, is derived from it.
- The Korean terms have not yet been reviewed by a native-speaking reviewer.

## References for the whole chapter

Each topic lists only the sources it uses. The verification level states what was actually read.

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf> (download page: <https://www.emva.org/standards-technology/emva-1288/emva-standard-1288-downloads-2/>). License © EMVA, CC 4.0 BY-ND. Full text read; section, equation and page numbers checked.
- [R2] EMVA, *EMVA Standard 1288, Release 4.0 General*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf>. Only the foreword and scope were read.
- [R3] J. R. Janesick, *Photon Transfer: DN → λ*, SPIE Press, 2007. DOI [10.1117/3.725073](https://doi.org/10.1117/3.725073). Bibliographic data only; text not read.
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Transactions on Image Processing*, 17(10):1737–1754, Oct. 2008. DOI [10.1109/TIP.2008.2001399](https://doi.org/10.1109/TIP.2008.2001399). Author's final version read (§II and §IV); only section and equation numbers are cited.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764 (IEEE Xplore pagination; the CVF open-access PDF is paginated differently). DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. arXiv v2 §1–§3.2 read; the conference PDF was not read.
- [R6] K. Wei, Y. Fu, Y. Zheng, J. Yang, "Physics-based Noise Modeling for Extreme Low-light Photography," *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 2021. DOI [10.1109/TPAMI.2021.3103114](https://doi.org/10.1109/TPAMI.2021.3103114). Bibliographic data only.
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037 (IEEE Xplore pagination; the CVF open-access PDF is paginated differently). DOI [10.1109/CVPR.2019.01129](https://doi.org/10.1109/CVPR.2019.01129); arXiv:1811.11127. arXiv §3.1 read.
- [R8] M. Mäkitalo, A. Foi, "Optimal Inversion of the Generalized Anscombe Transformation for Poisson-Gaussian Noise," *IEEE Transactions on Image Processing*, 22(1):91–103, 2013. DOI [10.1109/TIP.2012.2202675](https://doi.org/10.1109/TIP.2012.2202675). Bibliographic data only.
- [R9] S. W. Hasinoff, F. Durand, W. T. Freeman, "Noise-optimal capture for high dynamic range photography," CVPR 2010, pp. 553–560. DOI [10.1109/CVPR.2010.5540167](https://doi.org/10.1109/CVPR.2010.5540167). Bibliographic data only.
- [R10] A. Abdelhamed, S. Lin, M. S. Brown, "A High-Quality Denoising Dataset for Smartphone Cameras," CVPR 2018, pp. 1692–1700. DOI [10.1109/CVPR.2018.00182](https://doi.org/10.1109/CVPR.2018.00182). Bibliographic data only.
- [R11] A. Foi, "Clipped noisy images: Heteroskedastic modeling and practical denoising," *Signal Processing*, 89(12):2609–2629, Dec. 2009. DOI [10.1016/j.sigpro.2009.04.035](https://doi.org/10.1016/j.sigpro.2009.04.035). Only the title page and abstract of the author's preprint were read.
- [R12] ISO 15739 (digital camera noise measurement) and ISO 12232 (exposure index and ISO speed). Not accessed; no clause is cited.
- [R13] BIPM, 26th CGPM (2018), Resolution 1, "On the revision of the International System of Units (SI)." <https://www.bipm.org/en/-/resolution-cgpm-26-1>. Read: since 20 May 2019 the elementary charge is exactly $1.602\,176\,634\times10^{-19}$ C.
- [R14] Sony Semiconductor Solutions, "Hybrid Frame-HDR (HF-HDR)" technology page. <https://www.sony-semicon.com/en/technology/mobile/hf-hdr.html>. Read on 2026-12-09. It describes reading a long exposure with high and low conversion gain and combining the two (DCG-HDR). It gives no device parameters and does not state that both readouts come from the same charge packet.

---

[← Previous: 03 Sensor Timing](../03_Sensor_Timing/README.md) | [Contents](../README.md) | [Next: 04.1 Noise Fundamentals →](01_Noise_Fundamentals.md)
