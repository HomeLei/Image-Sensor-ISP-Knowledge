[English](../../en/04_Sensor_Noise/README.md) | [简体中文](../../zh-CN/04_Sensor_Noise/README.md) | **한국어**

# 04 센서 노이즈

모든 RAW 값은 확률 변수의 한 표본입니다. 이 장에서는 그 무작위성이 어디에서 오는지(광자, 리드아웃 체인, ADC, 암전류, 픽셀 간 차이), 선형 RAW 영역에서 이를 어떻게 모델로 쓰는지, 다크 프레임, 플랫 필드, 광자 전달 곡선으로 모델 파라미터를 어떻게 측정하는지, 그리고 같은 모델을 따르는 RAW 노이즈를 어떻게 합성하는지 설명합니다. 측정 정의는 EMVA 1288 Release 4.0 Linear [R1]을 따릅니다. 픽셀 구조(4T 픽셀, CDS, 플로팅 디퓨전)는 [02 이미지 센서](../02_Image_Sensor/README.md)에서 설명하며, 노이즈 제거 알고리즘은 07, 11, 12장에서 다룹니다.

> **이 장에서 수치에 붙이는 라벨**
>
> - **이론**: 이 장의 수식으로 얻은 결과입니다.
> - **EMVA 1288**: EMVA 1288 Release 4.0 Linear [R1]의 규범적 서술이며, 절 번호와 수식 번호를 함께 인용합니다.
> - **시뮬레이션**: Python 예제의 출력(합성 데이터)입니다. 측정이라고 부르지 않습니다.
> - **프로젝트 규칙 / 엔지니어링 권장 사항**: 이 프로젝트에서 내린 선택이며, 어떤 표준의 요구 사항도 아닙니다(예: 1 % x 오차 게이트, 9셀 가장자리 크롭, 0.10 패턴 상관 휴리스틱, lag = 2 블록).
> - **개념**: 개략도입니다.
> - 이 버전에는 실측 센서 데이터가 없습니다. 모든 파라미터 값은 예시 파라미터이며 실제 센서를 나타내지 않습니다. 어떤 도구 결과도 EMVA 1288 적합성이나 하드웨어 검증을 주장하지 않습니다. 표준의 개별 요구 사항을 충족하는 것은 적합성(conformance)이 아닙니다.

## 주제

| 번호 | 주제 | 다루는 질문 |
|---|---|---|
| 04.1 | [노이즈 기초](01_Noise_Fundamentals.md) | 확률 변수, 시간 노이즈 vs 공간 노이즈, 데이터 영역(DN_raw / DN / e⁻ / 정규화), 표기법 |
| 04.2 | [광자 샷 노이즈](02_Photon_Shot_Noise.md) | 포아송 통계, QE 솎아내기(thinning), 샷 노이즈 스케일링, 광원 변동에 의한 혼합 포아송 |
| 04.3 | [리드 노이즈와 양자화 노이즈](03_Read_and_Quantization_Noise.md) | 리드 노이즈, $\Delta^2/12$와 그 조건, EMVA 저신호 한계, 고정 노출에서의 시간 암노이즈 vs 리드 노이즈 |
| 04.4 | [다크 신호와 암전류](04_Dark_Signal_and_Dark_Current.md) | 노출 시간과 온도에 따른 암신호, 암전류 샷 노이즈, 핫 픽셀 |
| 04.5 | [FPN, DSNU, PRNU](05_FPN_DSNU_PRNU.md) | DSNU, PRNU, 로우/컬럼/픽셀 분해(EMVA 식 (44) vs ANOVA), 다중 프레임 보정, 결함, RTS |
| 04.6 | [포아송-가우시안 모델](06_Poisson_Gaussian_Model.md) | $\operatorname{Var}(y\mid x)=ax+b$, 블랙 레벨 규약과 오차, 정규화, 스케일링, 클리핑 |
| 04.7 | [광자 전달 곡선](07_Photon_Transfer_Curve.md) | 2프레임 차분, 다중 프레임 분산, PTC, 피팅 범위, 불확도, 드리프트 |
| 04.8 | [시스템 게인과 변환 게인](08_System_Gain_and_Conversion_Gain.md) | CG(µV/e⁻) vs $K$(DN/e⁻) vs $1/K$(e⁻/DN), 게인 체인, 아날로그 게인 vs 디지털 게인, HCG/LCG |
| 04.9 | [다크 프레임 캘리브레이션](09_Dark_Frame_Calibration.md) | 다크 캡처 프로토콜, 다크 도구, RAW 파일 읽기(`noise-capture-record/0.2`), 품질 진단 |
| 04.10 | [플랫 필드 캘리브레이션](10_Flat_Field_Calibration.md) | 플랫 필드 프로토콜, PRNU 흐름 A와 B, 하이패스 필터, 게인 맵 vs 응답 맵, 조명 균일도 |
| 04.11 | [노이즈 파라미터 피팅](11_Noise_Parameter_Fitting.md) | PTC 및 피팅 프로토콜, `ptc-points/1.0` 전달, OLS/WLS, x 오차 게이트, 선형성, 베이어 채널 |
| 04.12 | [SNR과 다이내믹 레인지](12_SNR_and_Dynamic_Range.md) | EMVA SNR, $\mu_{p.\min}$, DR, 전체 SNR, 출력과 경계 |
| 04.13 | [RAW 노이즈 합성](13_RAW_Noise_Synthesis.md) | 노출 정규화, 합성 알고리즘, 두 가지 출력 모드, 노이즈 버짓, 통계적 검증, 학습 데이터 관련 주의 사항 |
| 04.14 | [엔지니어링 가이드](14_Engineering_Guide.md) | 체크리스트, 흔한 실수, 트러블슈팅, 품질 경고, 대형 배열, 재현 가능한 환경 |

권장 순서: 04.1 → 04.2 → 04.3 → 04.4 → 04.5 → 04.6 → 04.7 → 04.8. 모델(04.6)이 측정(04.7)보다 먼저 나오는 이유는 PTC가 그 모델의 파라미터를 측정하는 방법이기 때문입니다. 04.9–04.11은 캘리브레이션 워크플로이고, 04.12–04.13은 그 결과를 사용하며, 04.14는 실무 규칙을 모아 둡니다.

## 수식

수식 번호는 세 언어에서 모두 같습니다. 번호가 건너뛴 곳은 의도된 것입니다.

| 수식 | 의미 | 주제 |
|---|---|---|
| (4.1)–(4.3) | 표본 평균, 불편 표본 분산, 독립 변수 합의 분산과 스케일된 변수의 분산 | 04.1 |
| (4.5)–(4.7) | 포아송 분포, 평균 = 분산, QE 솎아내기 | 04.2 |
| (4.8) | e⁻ 및 DN 단위에서 신호에 따른 샷 노이즈 | 04.2 |
| (4.9) | 혼합 포아송 분산(변동하는 광원) | 04.2 |
| (4.10) | 리드아웃 노이즈원의 입력 환산 합 | 04.3 |
| (4.11) | 양자화 분산 $\Delta^2/12$ | 04.3 |
| (4.12)–(4.14) | 시간 다크 분산, 다크 분산으로부터의 $\sigma_d$, 저암노이즈 상한 | 04.3 |
| (4.15)–(4.16) | 노출 시간에 따른 암신호와 다크 분산 | 04.4 |
| (4.17) | 이전 EMVA 릴리스의 배증 온도 모델(역사적 참고용) | 04.4 |
| (4.18) | 평균 이미지의 공간 분산(모집단 적률) | 04.5 |
| (4.19) | $L$개 프레임 평균 후의 공간 분산 | 04.5 |
| (4.20) | 로우, 컬럼, 픽셀 성분(EMVA 식 (44)) | 04.5 |
| (4.21)–(4.22) | $\mathrm{DSNU}_{1288}$, $\mathrm{PRNU}_{1288}$ | 04.5 |
| (4.23) | 신호에 따른 공간 분산(PRNU 항) | 04.5 |
| (4.23a) | EMVA 하이패스 필터의 백색 노이즈 게인 | 04.5, 04.10 |
| (4.24)–(4.25) | 생성 노이즈 모델과 $\operatorname{Var}(y\mid x)=ax+b$ | 04.6 |
| (4.26) | $K$, 다크 노이즈, 양자화로 나타낸 $a$와 $b$ | 04.6 |
| (4.27) | 블랙 레벨 오차 $b'=b+a\delta$ | 04.6 |
| (4.28) | $[0,1]$로의 정규화 | 04.6 |
| (4.29) | 결정적 스케일링 $a'=ka$, $b'=k^2b$ | 04.6, 04.13 |
| (4.30) | 독립 프레임 $N$개의 평균과 합 | 04.6 |
| (4.31) | 0에서 클리핑된 정규 변수의 적률 | 04.6 |
| (4.32), (4.32a) | 2프레임 차분 분산과 그 일반적 기댓값 | 04.7 |
| (4.33) | 2프레임 공간 공분산 | 04.5, 04.7 |
| (4.34) | 다중 프레임 시간 분산 | 04.7 |
| (4.35), (4.35a) | 광자 전달 관계, 다크 차감 후의 기댓값 | 04.7, 04.11 |
| (4.36), (4.36a) | 분산 추정값의 불확도 | 04.7 |
| (4.37) | 두 프레임 사이 밝기 변화에 의한 분산 편향 | 04.7 |
| (4.38)–(4.39) | 게인 체인, $K$와 $1/K$ | 04.8 |
| (4.40) | 서로 독립인 두 HCG/LCG 비 추정값 | 04.8 |
| (4.49)–(4.51) | SNR, 절대 감도 임계값, 다이내믹 레인지 | 04.12 |
| (4.52)–(4.53) | 전체 SNR, 최대 SNR | 04.12 |
| (4.55) | 이분산 가우시안 근사 | 04.13 |
| (4.56) | 통계적 검증에 사용하는 모멘트 | 04.13 |

## 그림

모든 그림은 `assets/04_Sensor_Noise/`에 있는 SVG 파일이며, [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py)로 생성합니다.

| 그림 | 라벨 | 내용 | 주제 |
|---|---|---|---|
| 4-1 | 개념 | 광자에서 RAW까지의 신호 체인과 노이즈 유입 지점(광자 / e⁻ / V / DN) | 04.1, 04.8 |
| 4-2 | 개념 | 픽셀별 시간 방향 시간 통계 vs 평균 영상의 픽셀 간 공간 통계 | 04.1, 04.7 |
| 4-3 | 개념 | 프레임 차분: 고정 패턴은 상쇄되고 시간 분산은 두 배가 됨 | 04.7 |
| 4-4 | 이론 | 신호에 따른 노이즈(로그–로그): 리드/다크 플로어, 샷 노이즈, PRNU, 전체, 포화 | 04.2, 04.3, 04.6 |
| 4-5 | 시뮬레이션 | 합성 프레임의 PTC와 피팅 범위, 제외된 점, 피팅 직선 | 04.7, 04.11 |
| 4-6 | 시뮬레이션 + 이론 | $\operatorname{Var}(y\mid x)=ax+b$와 구간별 표본 분산, 95 % 밴드 | 04.6, 04.13 |
| 4-7 | 개념 | 다크 및 플랫 캡처와 처리 흐름 | 04.9, 04.10 |
| 4-8 | 시뮬레이션 | 로우, 컬럼, 픽셀 성분으로 분해한 합성 다크 패턴 | 04.5 |
| 4-9 | 개념 | PRNU 흐름 A vs 흐름 B | 04.5, 04.10 |
| 4-10 | 이론 | HCG와 LCG 모델 파라미터의 SNR, 선형 범위, 전환점 | 04.8 |
| 4-11 | 이론 | (a) 코드 위상에 따른 양자화 분산, (b) 0과 $W$ 부근에서 클리핑된 분포 | 04.3, 04.6 |
| 4-12 | 이론 | 장노출과 단노출의 정규화 분산과 SNR | 04.13 |
| 4-13 | 개념 | RAW 합성: 클린 신호 → 노이즈 → float 또는 RAW 출력 → 검증 | 04.13 |
| 4-14 | 개념 | R / Gr / Gb / B 평면으로 분리한 RGGB 모자이크 | 04.11 |
| 4-15 | 이론 | 광자 수에 따른 EMVA SNR, 임계값, 포화, DR | 04.12 |

## 용어

세 언어 모두에 같은 표가 있습니다. 한국어 열은 아직 한국어를 모국어로 하는 이미지 센서 엔지니어의 검토를 받지 않았습니다.

| English | 简体中文 | 한국어 | 기호 | 단위 |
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

## 코드와 재현 가능한 환경

- 패키지: [sensor_noise](../../../examples/python/sensor_noise/README.md)(노이즈 모델, SNR/DR, 노출 정규화, HCG/LCG 비교, PTC 피팅, 다크 및 플랫 캘리브레이션, RAW 합성). 모든 도구는 `{"v": …, "notes": […], "invalid": […], "label": …}`를 반환하며, 계산할 수 없는 양은 NaN이 아니라 항상 `null`입니다.
- [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py): 완전한 합성 캘리브레이션 루프(RAW 생성 → 다크 통계 → 플랫 통계 → PTC 포인트 → PTC 피팅 → 노이즈 모델 → RAW 합성 → 이론 vs 합성 통계).
- [sensor_noise_capture_example.py](../../../examples/python/sensor_noise_capture_example.py): 언팩된 리틀 엔디언 uint16 캡처와 그 `noise-capture-record/0.2` 기록을 임시 폴더에 쓰고, `calibrate_dark`로 읽습니다.
- [sensor_noise_figures.py](../../../examples/python/sensor_noise_figures.py): 이 장의 모든 그림.

각 페이지의 Python 블록은 `examples/python`에서 그대로 실행됩니다. 저장소 루트에서 환경을 설정합니다.

```bash
python -m pip install -r requirements-examples.txt
cd examples/python
python sensor_noise_workflow.py
```

!!! note "재현 가능한 환경"
    `requirements-examples.txt`에는 NumPy, SciPy, jsonschema가 들어 있습니다. 이들은 예제와 테스트에 필요합니다(SciPy와 jsonschema는 테스트에만 필요). 사이트 빌드는 자체 `requirements.txt`를 사용합니다. JavaScript 계산기 테스트에는 Node.js 18 이상이 필요합니다. `node`를 `PATH`에 두거나 환경 변수 `SENSOR_NOISE_NODE`에 실행 파일을 지정하십시오. 저장소 루트에서 `python -m unittest discover -s tests -p "test_sensor_noise*.py" -v`와 `node tests/sensor_noise_calculator.test.js`를 실행합니다. 언어 간 테스트가 건너뛰어졌다면 검사가 실행되지 않은 것이며, 통과가 아닙니다.

## 검증 한계

- **하드웨어 측정 없음.** 이 장의 모든 수치는 예시 파라미터, 이론 결과 또는 시뮬레이션입니다. 어떤 디바이스의 다크 경로, DCG 타이밍, 블랙 레벨 클램프 동작도 검증하지 않았습니다.
- **읽지 않았거나 일부만 읽은 소스:** Janesick의 *Photon Transfer* [R3], Foi 2009 [R11]의 본문 (제목 페이지와 초록만 읽음), TPAMI 확장판 [R6], ISO 15739 및 ISO 12232 [R12] (적용 범위 페이지조차 읽지 않음), CVPR 2020 최종 PDF [R5] (arXiv v2만 읽음), Hasinoff 2010 [R9], Mäkitalo & Foi 2013 [R8]. Foi 2008 [R4]는 저자 최종본만 읽었으므로 저널 페이지 번호는 인용하지 않습니다. 이들 소스에 대해 이 장은 서지 항목만, 또는 실제로 읽은 절과 수식만 인용합니다.
- EMVA 1288은 하이패스 필터의 경계 처리를 규정하지 않으며, 그 부록 E.3의 유도는 자세히 검토하지 않았습니다. [R1]의 식 (50)과 식 (51)은 문구가 모호합니다. 여기서 택한 해석은 04.7과 04.11에 명시합니다.
- 듀얼 변환 게인에 관한 유일한 벤더 소스 [R14]는 디바이스 파라미터가 없는 웹 페이지 하나입니다. 이로부터 플로팅 디퓨전, 변환 게인, 풀 웰 값을 도출하지 않았으며, "같은 전하 패킷"이라는 서술도 도출하지 않았습니다.
- 한국어 용어는 아직 모국어 사용자의 검토를 받지 않았습니다.

## 장 전체 참고문헌

각 주제는 자신이 사용하는 소스만 나열합니다. 검증 수준은 실제로 읽은 범위를 나타냅니다.

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf> (다운로드 페이지: <https://www.emva.org/standards-technology/emva-1288/emva-standard-1288-downloads-2/>). License © EMVA, CC 4.0 BY-ND. 전문을 읽었으며 절, 수식, 페이지 번호를 확인했습니다.
- [R2] EMVA, *EMVA Standard 1288, Release 4.0 General*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf>. 서문과 적용 범위만 읽었습니다.
- [R3] J. R. Janesick, *Photon Transfer: DN → λ*, SPIE Press, 2007. DOI [10.1117/3.725073](https://doi.org/10.1117/3.725073). 서지 정보만 확인했으며 본문은 읽지 않았습니다.
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Transactions on Image Processing*, 17(10):1737–1754, Oct. 2008. DOI [10.1109/TIP.2008.2001399](https://doi.org/10.1109/TIP.2008.2001399). 저자 최종본(§II와 §IV)을 읽었으며, 절 번호와 수식 번호만 인용합니다.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. arXiv v2 §1–§3.2를 읽었으며, 학회 PDF는 읽지 않았습니다.
- [R6] K. Wei, Y. Fu, Y. Zheng, J. Yang, "Physics-based Noise Modeling for Extreme Low-light Photography," *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 2021. DOI [10.1109/TPAMI.2021.3103114](https://doi.org/10.1109/TPAMI.2021.3103114). 서지 정보만 확인했습니다.
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI [10.1109/CVPR.2019.01129](https://doi.org/10.1109/CVPR.2019.01129); arXiv:1811.11127. arXiv §3.1을 읽었습니다.
- [R8] M. Mäkitalo, A. Foi, "Optimal Inversion of the Generalized Anscombe Transformation for Poisson-Gaussian Noise," *IEEE Transactions on Image Processing*, 22(1):91–103, 2013. DOI [10.1109/TIP.2012.2202675](https://doi.org/10.1109/TIP.2012.2202675). 서지 정보만 확인했습니다.
- [R9] S. W. Hasinoff, F. Durand, W. T. Freeman, "Noise-optimal capture for high dynamic range photography," CVPR 2010, pp. 553–560. DOI [10.1109/CVPR.2010.5540167](https://doi.org/10.1109/CVPR.2010.5540167). 서지 정보만 확인했습니다.
- [R10] A. Abdelhamed, S. Lin, M. S. Brown, "A High-Quality Denoising Dataset for Smartphone Cameras," CVPR 2018, pp. 1692–1700. DOI [10.1109/CVPR.2018.00182](https://doi.org/10.1109/CVPR.2018.00182). 서지 정보만 확인했습니다.
- [R11] A. Foi, "Clipped noisy images: Heteroskedastic modeling and practical denoising," *Signal Processing*, 89(12):2609–2629, Dec. 2009. DOI [10.1016/j.sigpro.2009.04.035](https://doi.org/10.1016/j.sigpro.2009.04.035). 저자 프리프린트의 제목 페이지와 초록만 읽었습니다.
- [R12] ISO 15739 (digital camera noise measurement) and ISO 12232 (exposure index and ISO speed). 접근하지 않았으며, 어떤 조항도 인용하지 않습니다.
- [R13] BIPM, 26th CGPM (2018), Resolution 1, "On the revision of the International System of Units (SI)." <https://www.bipm.org/en/-/resolution-cgpm-26-1>. 읽은 내용: 2019년 5월 20일부터 기본 전하는 정확히 $1.602\,176\,634\times10^{-19}$ C입니다.
- [R14] Sony Semiconductor Solutions, "Hybrid Frame-HDR (HF-HDR)" technology page. <https://www.sony-semicon.com/en/technology/mobile/hf-hdr.html>. 2026-12-09에 읽었습니다. 장노출 하나를 고변환 게인과 저변환 게인으로 읽어 두 결과를 합성하는 방식(DCG-HDR)을 설명합니다. 디바이스 파라미터는 제시하지 않으며, 두 리드아웃이 같은 전하 패킷에서 나온다고 서술하지도 않습니다.

---

[← 이전: 03 센서 타이밍](../03_Sensor_Timing/README.md) | [목차](../README.md) | [다음: 04.1 노이즈 기초 →](01_Noise_Fundamentals.md)
