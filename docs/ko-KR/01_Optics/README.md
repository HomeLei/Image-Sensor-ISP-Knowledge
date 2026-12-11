[English](../../en/01_Optics/README.md) | [简体中文](../../zh-CN/01_Optics/README.md) | **한국어**

# 01 광학 기초 (Optics)

렌즈는 각 픽셀에 도달하는 빛의 양, 샘플링 전 이미지의 선명도, 장면의 어느 각도가 어느 픽셀에 맺히는지, 그리고 빛이 어떤 각도로 입사하는지를 결정합니다. 이후의 모든 장은 이 물리량을 바탕으로 합니다. 센서는 빛을 변환하고(02), 타이밍은 노출을 정하며(03), 노이즈는 광자 수에 따라 달라지고(04), ISP는 쉐이딩과 왜곡을 보정합니다(07, 11). 이 장에서는 센서 또는 ISP 엔지니어에게 필요한 광학량을 유도하고, 각 식이 성립하는 조건을 밝히며, 같은 식을 따르는 다섯 개의 계산기와 Python 코드를 제공합니다.

> **학습 목표**
>
> - 센서 기하로부터 초점 거리, 화각, 상거리와 내부 파라미터를 계산합니다. 유한 물체 거리, 크롭, 비닝과 리사이즈를 포함합니다.
> - 공칭, 작동, NA 등가 F 넘버를 구분하고, F 넘버와 T 스톱, 물체 측 피사계 심도와 상 측 초점 심도를 구분합니다.
> - 에어리 패턴, PSF, LSF, OTF와 MTF를 정확하게 설명하고, 광학 MTF와 픽셀 개구 MTF를 결합합니다.
> - $Q=\lambda N_w/p$를 사용하여 흔한 과잉 일반화 없이 샘플링과 앨리어싱을 판단합니다.
> - 순방향 왜곡 모델, 카메라 내부 파라미터와 그 좌표 규약을 올바르게 적용합니다.
> - 렌즈와 센서의 CRA 테이블을 비교하고, 상대 조도를 이상 기준과 대비하여 판단하며, 분광 체인을 올바른 단위로 적분합니다.

> **이 장에서 수치에 붙는 라벨**
>
> - **이론**: 이 장의 식에 예시 파라미터를 넣은 결과입니다.
> - **이상 모델**: 결과가 이상화(얇은 렌즈, 수차 없음, 작은 조리개, 균일한 픽셀 응답, 단색광)에 기반합니다. 실제 렌즈는 체계적으로 다릅니다.
> - **공급사 파라미터**: 렌즈 또는 센서 공급사로부터 받아야 하는 값입니다(CRA 테이블, IR 차단 에지, $n_\text{eff}$, 투과율). 이 장은 기본값을 제공하지 않습니다.
> - **프로젝트 규칙**: 이 프로젝트의 규약입니다(착란원은 반드시 입력해야 하고, 센서 크기는 광학 포맷에서 유도하지 않으며, 광학/기계 비네팅 용어, 계산기의 상태 규칙).
> - **개념**: 개략도입니다.
> - 이 장에는 측정 데이터가 없습니다. 모든 파라미터는 예시 값이며 실제 렌즈나 센서를 나타내지 않습니다.

## 기술 로드맵

주제는 빛의 경로를 따라갑니다.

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

권장 순서: 기하와 노출은 01.1 → 01.2 → 01.3 → 01.4, 해상도와 샘플링은 01.5 → 01.6 → 01.7, 이미지 결함, 기하 모델과 픽셀에 도달하는 빛은 01.8 → 01.9 → 01.10 → 01.11의 순서로 읽고, 01.12에서 모든 내용을 종합합니다.

## 주제

| 번호 | 주제 | 다루는 질문 |
|---|---|---|
| 01.1 | [결상 광학 기초](01_Imaging_Optics_Fundamentals.md) | 얇은 렌즈와 두꺼운 렌즈, 주평면, 조리개와 동공, 주광선과 주변 광선, 초점 이동량 |
| 01.2 | [센서 포맷, 초점 거리와 화각](02_Sensor_Format_Focal_Length_FOV.md) | 유효 감광 영역, 광학 포맷, 크롭 → 비닝 → 리사이즈, 직선 투영과 어안 화각, 유한 공액, 중심을 벗어난 ROI |
| 01.3 | [조리개, F 넘버, T 스톱과 상면 조도](03_Aperture_F_Number_T_Stop.md) | 세 가지 F 넘버, 사출동, 카메라 방정식, T 스톱과 그 비교 조건 |
| 01.4 | [초점과 피사계 심도](04_Focus_and_Depth_of_Field.md) | 착란원, 정확한 근점/원점 한계, 과초점 거리, 상 측 초점 심도 |
| 01.5 | [회절과 에어리 디스크](05_Diffraction_and_Airy_Disk.md) | 진폭, 강도와 단위 적분 PSF, 첫 번째 암환, FWHM, 원내 에너지 |
| 01.6 | [PSF, LSF와 MTF](06_PSF_LSF_MTF.md) | PSF → OTF → MTF, LSF와 ESF, 회절 MTF, 픽셀 개구 MTF, 캐스케이드 |
| 01.7 | [공간 샘플링, 나이퀴스트와 앨리어싱](07_Sampling_Nyquist_Aliasing.md) | 나이퀴스트, 앨리어스 주파수, 2차원 나이퀴스트 영역, 베이어 격자, $Q$와 $Q\ge2$의 의미 |
| 01.8 | [수차와 미광](08_Aberrations_and_Stray_Light.md) | 다섯 가지 단색 수차, 축상 색수차와 배율 색수차, 상면 만곡, 미광 |
| 01.9 | [왜곡과 카메라 모델](09_Distortion_and_Camera_Models.md) | 핀홀 모델, 크롭과 리사이즈에서의 내부 파라미터, Brown–Conrady와 Kannala–Brandt 순방향 모델 |
| 01.10 | [CRA, 상대 조도, 비네팅과 컬러 쉐이딩](10_CRA_Relative_Illumination_Shading.md) | 주광선 각도, cos⁴ 기준, 비네팅, CRA 테이블 비교 |
| 01.11 | [분광 응답과 필터](11_Spectral_Response_and_Filters.md) | 에너지 스펙트럼과 광자 스펙트럼, 분광 체인, QE 이중 계산, IR 차단 필터의 각도 이동 |
| 01.12 | [렌즈와 센서 매칭](12_Lens_Sensor_Matching.md) | 매칭 체크리스트와 그 상태, 완전한 예시 |

## 수식

수식 번호는 세 언어에서 모두 같습니다.

| 수식 | 의미 | 주제 |
|---|---|---|
| (1.1)–(1.2) | 얇은 렌즈 방정식과 배율, 뉴턴 형식 | 01.1 |
| (1.3)–(1.4) | 직선 투영 화각, 목표 화각에 대한 초점 거리(무한 및 유한 물체 거리) | 01.2 |
| (1.5) | 픽셀 수와 피치로부터의 유효 감광 영역, 대각선 | 01.2 |
| (1.6)–(1.9) | F 넘버, 동공 배율을 포함한 작동 F 넘버, NA 등가 F 넘버, 스톱 | 01.3 |
| (1.10) | 카메라 방정식(무수차(aplanatic) 형식과 평면 동공 형식) | 01.3 |
| (1.11) | T 스톱 | 01.3 |
| (1.12)–(1.15) | 과초점 거리와 $h$, 정확한 근점/원점 한계와 피사계 심도, 근사식, 상 측 초점 심도 | 01.4 |
| (1.16)–(1.18) | 에어리 강도와 단위 적분 PSF, 첫 번째 암환과 직경, FWHM과 첫 번째 링 에너지 | 01.5 |
| (1.19)–(1.21) | 회절 MTF, 픽셀 개구 MTF, 캐스케이드 MTF | 01.6 |
| (1.22)–(1.24) | 샘플링과 나이퀴스트 주파수, 앨리어스 주파수, $Q$ | 01.7 |
| (1.25) | 핀홀 카메라 모델과 내부 파라미터 | 01.9 |
| (1.26) | Brown–Conrady 왜곡 | 01.9 |
| (1.27) | cos⁴ 기준(상 측) | 01.10 |
| (1.28)–(1.29) | CRA 기하, CRA 불일치 | 01.10 |
| (1.30) | 간섭 필터의 각도 이동 | 01.11 |
| (1.31) | 분광 체인 적분 | 01.11 |

01.8에는 번호가 붙은 수식이 없습니다(개념 페이지).

## 그림

모든 그림은 `assets/01_Optics/`에 있는 SVG 파일이며 [optics_figures.py](../../../examples/python/optics_figures.py)로 생성합니다. 정량적 곡선은 `optics` 패키지 또는 번호가 붙은 수식에서 나옵니다. 그림 안의 라벨은 세 언어 모두 영어입니다.

| 그림 | 라벨 | 내용 | 주제 |
|---|---|---|---|
| 1-1 | 개념 | 주평면, 초점, H'에서 측정한 초점 거리 | 01.1 |
| 1-2 | 개념 | 조리개(개구 조리개), 입사동과 사출동, 주광선과 주변 광선 | 01.1 |
| 1-3 | 이론 | 물체 거리에 따른 초점 이동량 $s_i-f$, $f=4$ mm | 01.1, 01.4 |
| 1-4 | 이론 | 초점 거리에 따른 직선 투영 화각, 다섯 가지 투영 함수 | 01.2, 01.9 |
| 1-5 | 개념 | F 넘버(기하)와 T 스톱(복사 측정) | 01.3 |
| 1-6 | 개념 | 더 가까운 물체와 더 먼 물체가 센서 위에 만드는 블러 원 | 01.4 |
| 1-7 | 이론 | 정확한 근점/원점 한계, 과초점 거리, 근사 비율 | 01.4 |
| 1-8 | 이론 | 에어리 프로파일(진폭과 강도)과 1 µm 격자를 겹친 2차원 패턴 | 01.5 |
| 1-9 | 이론 | 이상적인 회절 한계 렌즈의 PSF, LSF와 ESF | 01.6 |
| 1-10 | 이론 | 세 가지 작동 F 넘버의 회절 MTF, 픽셀 MTF, 곱 | 01.6 |
| 1-11 | 이론 | 1 µm 간격으로 샘플링한 700 cy/mm는 300 cy/mm와 구별할 수 없음 | 01.7 |
| 1-12 | 이론 | 피치에 따른 나이퀴스트에서의 MTF, 2차원 나이퀴스트 영역과 광학 통과 대역 | 01.7 |
| 1-13 | 개념 | 축상 색수차와 배율 색수차 | 01.8 |
| 1-14 | 개념 | 상면 만곡과 비점 수차 | 01.8 |
| 1-15 | 이론 | 배럴, 핀쿠션, 머스태시 격자(순방향 Brown 모델) | 01.9 |
| 1-16 | 이론 | 방사 매핑, 단조성 한계와 백분율 왜곡 | 01.9 |
| 1-17 | 이론 | 이상적인 직선 투영 이미지에서의 원근 늘어남 | 01.9 |
| 1-18 | 이론 | cos⁴ 기준, 예시용 두 원 기계 비네팅 | 01.10 |
| 1-19 | 이론 + 개념 | 공통 상고에서의 CRA 테이블, 마이크로렌즈 시프트 | 01.10 |
| 1-20 | 이론 | 예시 곡선을 사용한 분광 체인 | 01.11 |
| 1-21 | 이론 | 0–15°에서 간섭 필터의 특성 이동 | 01.11 |
| 1-22 | 개념 | 매칭 체크리스트 흐름(다이어그램은 01.12에 있음) | 01.12 |

## 계산기와 Python 예제

페이지에 있는 다섯 개의 계산기와 Python 패키지는 같은 수식을 계산합니다. JavaScript 코어와 Python 패키지는 같은 테스트 벡터로 비교합니다. 페이지 계산기는 입력을 읽고, 코어를 호출하고, 그 결과를 그리기만 합니다.

| 계산기 | 페이지 | 계산 내용 |
|---|---|---|
| A 기하, 화각과 내부 파라미터 | [01.2](02_Sensor_Format_Focal_Length_FOV.md#calculator) | 유효 감광 영역, 크롭/비닝/리사이즈, 화각, 목표 화각에 대한 초점 거리, $f_x$, 크롭과 스케일에서의 내부 파라미터 |
| B 피사계 심도 | [01.4](04_Focus_and_Depth_of_Field.md#calculator) | 정확한 근점/원점 한계, 과초점 거리, $N_w$, 초점 심도 |
| C 회절, MTF와 샘플링 | [01.7](07_Sampling_Nyquist_Aliasing.md#calculator) | 에어리 물리량, 차단 주파수, 나이퀴스트, $Q$, 광학/픽셀/곱 MTF, 앨리어스 주파수 |
| E 왜곡(순방향만) | [01.9](09_Distortion_and_Camera_Models.md#calculator) | Brown–Conrady와 Kannala–Brandt 순방향 매핑, 곡선, 격자, 단조성 검사 |
| F 매칭 체크리스트 | [01.12](12_Lens_Sensor_Matching.md#calculator) | 이미지 서클, 화각, 샘플링, 나이퀴스트에서의 MTF, CRA, cos⁴ 기준, 초점, 축상 조도 |

Python:

- 패키지: [optics](../../../examples/python/optics/__init__.py)(표준 라이브러리만 사용). 모든 함수는 `{"v": …, "notes": […], "invalid": […], "label": "theory"}`를 반환합니다. 계산할 수 없는 값은 `null`/`None`이며 NaN이 되는 일은 없습니다.
- 주제별 예제: 화각의 순방향과 역방향 계산, 유한 공액과 중심을 벗어난 ROI(01.2), 얇은 렌즈와 초점 이동량(01.1), 작동 F 넘버(01.3), 피사계 심도와 과초점 거리(01.4), 에어리 물리량(01.5), 광학 MTF와 픽셀 MTF(01.6), $Q$와 앨리어싱(01.7), 내부 파라미터 스케일링, Brown–Conrady와 Kannala–Brandt(01.9), CRA 비교(01.10), 분광 적분(01.11), 전체 체크리스트(01.12).
- `# Run from examples/python`으로 시작하는 모든 Python 블록은 `examples/python` 폴더에서 표시된 그대로 실행되며, 그 뒤의 텍스트 블록은 실제 출력입니다. 이 줄이 없는 블록은 수식 스니펫이나 의사 코드이며 실행용이 아닙니다.

```bash
cd examples/python
python -c "from optics import calculate; print(calculate('geometry', {'f_mm': 4, 'width_mm': 4, 'height_mm': 3})['v']['hfov_deg'])"
```

그림을 다시 생성하려면 별도의 그림용 요구 사항(`requirements-figures.txt`: 버전이 고정된 NumPy와 Matplotlib)을 설치하고 `examples/python`에서 `python optics_figures.py`를 실행합니다. 계산기와 사이트 빌드에는 필요하지 않습니다.

## 자주 혼동하는 개념

| 쌍 | 차이 | 페이지 |
|---|---|---|
| 초점 거리 / 주평면 / 작동 거리 | $f$는 후측 주평면에서 측정하고, 물체 거리는 전측 주평면에서 측정합니다. 렌즈 앞면에서 잰 기계적 작동 거리는 또 다른 세 번째 수치입니다 | 01.1, 01.2 |
| 주평면 / 주점 | 광학: 평면 H, H'. 카메라 모델: 광축이 이미지와 만나는 픽셀 $(c_x,c_y)$ | 01.1, 01.9 |
| 입사동 / 사출동 | 같은 조리개를 물체 공간과 상 공간에서 본 상 | 01.1, 01.3 |
| 공칭 / 작동 / NA 등가 F 넘버 | $f/D_\text{EP}$; $N(1+\lvert m\rvert/m_p)$; $1/(2\,\mathrm{NA}')$ | 01.3 |
| F 넘버 / T 스톱 | 기하(피사계 심도, 회절) 대 투과된 빛(노출) | 01.3 |
| 피사계 심도 / 초점 심도 | 물체 측 거리 범위 대 상 측 초점 허용 오차 | 01.4 |
| 에어리 반경 / 직경 | 첫 번째 암환 반경 $1.22\lambda N_w$, 직경 $2.44\lambda N_w$ | 01.5 |
| PSF 진폭 / 피크 정규화 / 단위 적분 | 같은 패턴의 세 가지 정규화이며 단위가 다릅니다 | 01.5 |
| LSF / OTF / MTF | 선 응답, PSF의 푸리에 변환, 그 크기(절댓값) | 01.6 |
| 광학 MTF / 픽셀 개구 MTF | 렌즈 블러 대 픽셀이 개구 위에서 수행하는 적분 | 01.6 |
| 샘플링 전 전달 / 이산 샘플링 | 선형 시불변(위치 불변) 블러 대 스펙트럼 복제(앨리어싱) | 01.6, 01.7 |
| 나이퀴스트 / 차단 주파수 | 샘플링 한계 $1/(2p)$ 대 광학 한계 $1/(\lambda N_w)$ | 01.7 |
| 물리적 크기 / 광학 포맷 | 픽셀 수 × 피치 대 촬상관 시대의 공칭 명칭 | 01.2 |
| 피치 / 픽셀 개구 / 출력 샘플 피치 | 고유 간격, 빛을 모으는 폭, 비닝과 리사이즈 후의 간격 | 01.2, 01.6 |
| 크롭 / 비닝 / 리사이즈 | 면적을 바꿈, 피치와 개구를 바꿈, 출력 샘플링만 바꿈 | 01.2 |
| 왜곡 / 원근 | 렌즈가 자신의 투영에서 벗어나는 것 대 시점의 기하 | 01.9 |
| 순방향 / 역방향 왜곡 | 구현된 매핑 대 추가 조건이 필요한 해 | 01.9 |
| 주점 / 광학 중심 | 광축의 상 대 렌즈의 기계적 중심 또는 이미지 서클의 중심 | 01.9 |
| CRA / 물체 측 화각 | 상 측 주광선 각도 대 화각을 정하는 물체 측 각도 | 01.2, 01.10 |
| 광학 / 기계 비네팅 / 픽셀 각도 응답 | 렌즈 내부에서의 가려짐, 경통과 후드에 의한 가려짐, 픽셀 적층 구조 내부의 손실 | 01.10 |
| 에너지 / 광자 스펙트럼; 파워 / 조도 | W/nm 대 photons/(s·nm), 검출기당 대 m²당 | 01.11 |
| QE / CFA 이중 계산 | 채널별 QE에는 이미 CFA가 포함되어 있습니다 | 01.11 |

## 다른 장과의 관계

- [02 이미지 센서](../02_Image_Sensor/README.md): 픽셀 구조, 마이크로렌즈, QE의 의미. 이 장은 피치, 필 팩터와 QE를 입력으로 사용합니다.
- [03 센서 타이밍](../03_Sensor_Timing/README.md): 노출 시간과 비닝/스키핑 모드(03.6). 이 장은 그 광학적 결과(샘플링 피치와 위상)를 다룹니다.
- [04 센서 노이즈](../04_Sensor_Noise/README.md): 샷 노이즈를 결정하는 광자 수는 01.3의 상면 조도에서 시작합니다. 렌즈 쉐이딩 보정은 노이즈를 증폭합니다(04.6).
- [07 ISP 파이프라인](../07_ISP_Pipeline/README.md): 렌즈 쉐이딩 보정과, 플랫폼에 있는 경우 기하 보정.
- [10 화질 평가](../10_Image_Quality/README.md): MTF(슬랜티드 에지), 왜곡과 쉐이딩의 측정. 이 장은 모델을 제공하며 측정 절차는 다루지 않습니다.
- [11 ISP 튜닝](../11_ISP_Tuning/README.md): 렌즈 쉐이딩 캘리브레이션.

## 검증 한계

- **측정 없음.** 모든 수치는 예시 파라미터이거나 이상 모델의 결과입니다. 어떤 공급사의 렌즈나 센서도 측정하지 않았습니다.
- **교과서는 서지 정보로만 인용합니다.** Hecht, Born & Wolf, Goodman, Boreman, Smith, Ray와 Kingslake는 이번 버전을 위해 읽지 않았으며, 수식이나 페이지 번호를 이들에서 가져오지 않았습니다. 피사계 심도 공식은 01.4에서 유도합니다. 이에 대한 교과서 출처는 아직 확인 중입니다: **[To verify: textbook DoF derivation]**.
- **일부만 읽음:** University of Arizona의 복사 측정 및 화질 강의 노트 [S3-12], [S3-16] (텍스트 레이어만), 회절 MTF에 관한 SPIE 발췌 [S3-24], Montana State 강의 [S3-25].
- **사용하지 않음:** 실제 렌즈가 cos⁴를 넘거나 밑돌 수 있다는 주장은 초록으로만 알려져 있어 01.10에서 다음과 같이 표시합니다: **[To verify]**. 공개된 센서 CRA 사양을 찾지 못했으므로 어떤 장치의 CRA 값도 제시하지 않습니다.
- **한국어 텍스트:** 한국어 페이지는 한국어를 모국어로 하는 광학 또는 이미지 센서 엔지니어의 검토를 받지 않았습니다.

## 장 전체 참고 문헌

각 페이지에는 그 페이지가 사용하는 출처만 나열합니다. 수준은 실제로 무엇을 읽었는지를 나타냅니다. **텍스트**(관련 본문을 읽음), **일부**(일부만 읽음, 예: PDF의 텍스트 레이어), **서지 정보**(서지 기록만 확인, 저작의 내용을 인용하지 않음), **2차 자료**(백과사전 또는 리뷰 사이트, 배경 지식용)입니다. 웹 페이지는 2026-12-10에 접속했습니다.

교과서(서지 정보만):

- [S1-01] E. Hecht, *Optics*, 5th ed., Pearson. ISBN 978-0-13-397722-6.
- [S1-02] M. Born, E. Wolf, *Principles of Optics*, 7th ed. (60th anniversary edition), Cambridge University Press, 2019. DOI [10.1017/9781108769914](https://doi.org/10.1017/9781108769914).
- [S1-03] J. W. Goodman, *Introduction to Fourier Optics*, 4th ed., Macmillan Learning, 2017. ISBN 978-1-319-11916-4.
- [S1-04] G. D. Boreman, *Modulation Transfer Function in Optical and Electro-Optical Systems*, SPIE Press, 2001. DOI [10.1117/3.419857](https://doi.org/10.1117/3.419857).
- [S1-05] W. J. Smith, *Modern Optical Engineering*, 4th ed., McGraw-Hill, 2008. ISBN 978-0-07-147687-4.
- [S1-06] S. F. Ray, *Applied Photographic Optics*, 3rd ed., Focal Press, 2002. DOI [10.4324/9780080499253](https://doi.org/10.4324/9780080499253).
- [S1-07] R. Kingslake, *Optics in Photography*, SPIE Press, 1992. DOI [10.1117/3.43160](https://doi.org/10.1117/3.43160).

논문과 소프트웨어 문서:

- [S2-01] OpenCV 4.x, *Camera Calibration and 3D Reconstruction*. <https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html>. 문서 사이트가 자동 접근을 거부하여 `modules/calib3d/include/opencv2/calib3d.hpp`(4.x 브랜치)의 소스 주석과 대조했습니다. 텍스트.
- [S2-02] OpenCV 4.x, *Fisheye camera model*. <https://docs.opencv.org/4.x/db/d58/group__calib3d__fisheye.html>. 같은 소스와 대조했습니다. 텍스트.
- [S2-03] Z. Zhang, "A flexible new technique for camera calibration," *IEEE TPAMI* 22(11):1330–1334, 2000. DOI [10.1109/34.888718](https://doi.org/10.1109/34.888718). 서지 정보만.
- [S2-04] J. Kannala, S. S. Brandt, "A generic camera model and calibration method for conventional, wide-angle, and fish-eye lenses," *IEEE TPAMI* 28(8):1335–1340, 2006. DOI [10.1109/TPAMI.2006.153](https://doi.org/10.1109/TPAMI.2006.153). 저자 버전 §II를 읽음.
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses," *Photogrammetric Engineering* 32(3):444–462, 1966. 서지 정보만(도서관 기록만).
- [S2-07] R. D. Fiete, "Image quality and λFN/p for remote sensing systems," *Optical Engineering* 38(7):1229–1240, 1999. DOI [10.1117/1.602169](https://doi.org/10.1117/1.602169). 서지 기록과 초록.
- [S2-08] OpenCV 4.x Python 튜토리얼 *Camera Calibration*(소스 `py_calibration.markdown`). 텍스트.

공급사 및 대학 자료:

- [S3-01] Edmund Optics, *Understanding Focal Length and Field of View*. <https://www.edmundoptics.com/knowledge-center/application-notes/imaging/understanding-focal-length-and-field-of-view/>. 텍스트(edmundoptics.eu 지역 사이트 사본에서 읽음).
- [S3-02] Edmund Optics, *System Throughput, f/#, and Numerical Aperture*. 텍스트(지역 사이트 사본).
- [S3-03] Edmund Optics, *The Airy Disk and Diffraction Limit*. 텍스트(지역 사이트 사본).
- [S3-04] Edmund Optics, *Depth of Field and Depth of Focus*. 텍스트(지역 사이트 사본).
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*. 텍스트(지역 사이트 사본).
- [S3-06] Edmund Optics, *Distortion*. 텍스트(지역 사이트 사본).
- [S3-07] Edmund Optics, *Sensor Relative Illumination, Roll-Off, and Vignetting*. 텍스트(edmundoptics.co.uk 지역 사이트 사본에서 읽음).
- [S3-08] Edmund Optics, *Imaging Electronics 101: Understanding Camera Sensors for Machine Vision Applications*. 텍스트(지역 사이트 사본). 마이크로렌즈에 관한 오래된 서술 하나는 사용하지 않습니다.
- [S3-09] Edmund Optics, *Telecentric Design Topics*. 텍스트(지역 사이트 사본).
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer* 강의 노트, University of Arizona, 2019. 일부.
- [S3-13] Schneider-Kreuznach, *Lenses, lights, camera and action: Applying cinematography lessons to machine vision*. 텍스트.
- [S3-14] University of Tennessee Phys222 *Resolving power*; KTH *Modulation transfer function* 강의 노트. 텍스트.
- [S3-15] Imatest, *Diffraction and optimum aperture*. <https://www.imatest.com/docs/diffraction-and-optimum-aperture/>. 텍스트(해당 페이지에서 괄호 안에 쓰인 N의 정의 하나가 반대로 되어 있어 사용하지 않습니다).
- [S3-16] R. Juergens, OPTI 517 *Image Quality* 강의 노트, University of Arizona. 일부.
- [S3-17] Opticks 문서, *Static Contributors to the MTF: Detector*. <https://opticks.readthedocs.io/en/latest/models/sharpness/sharpness_pt2_det.html>. 텍스트.
- [S3-18] Andover Corporation, *Optical Bandpass Filters Fundamentals*. <https://andovercorp.com/optical-bandpass-filters-fundamentals/>. 텍스트.
- [S3-19] Thorlabs FDS100 실리콘 포토다이오드 사양서(대학 연구실이 호스팅하는 사본). 텍스트. 단일 장치이며 공급사 파라미터입니다.
- [S3-20] Shimadzu의 실리콘 검출기 범위에 관한 UV-Vis FAQ; PVEducation, *General properties of silicon*. 텍스트.
- [S3-21] IDEX Health & Science (Semrock), *Filter Spectra at Non-normal Angles of Incidence*. 텍스트(정성적).
- [S3-22] Alluxa, *Specifying hard coated filters*. 텍스트(정성적).
- [S3-24] [S1-04]의 SPIE 발췌, *Diffraction MTF*. 일부.
- [S3-25] J. A. Shaw, EELE582 *Optical System Design – MTF*, Montana State University. 일부.
- [S3-26] Alluxa, *Angle of Incidence (AOI) and Polarization*. <https://alluxa.com/optical-filter-specs/angle-of-incidence-aoi-and-polarization/>. 텍스트.

배경 지식용:

- [S4-01] R. Butler, "Making sensor sizes less misleading," DPReview, 2022-07-28. 2차 자료.
- [S4-02] Wikipedia, *Anti-aliasing filter*. 2차 자료.
- [S4-04] P. Bourke, *Fisheye types*. 2차 자료.

표준:

- [S5-01] ISO 12233:2024, *Digital cameras — Resolution and spatial frequency responses*, edition 5. 카탈로그 항목만.

---

[← 이전: 목차](../README.md) | [목차](../README.md) | [다음: 01.1 결상 광학 기초 →](01_Imaging_Optics_Fundamentals.md)
