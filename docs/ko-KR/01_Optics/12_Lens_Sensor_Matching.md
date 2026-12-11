[English](../../en/01_Optics/12_Lens_Sensor_Matching.md) | [简体中文](../../zh-CN/01_Optics/12_Lens_Sensor_Matching.md) | **한국어**

# 01.12 렌즈와 센서 매칭

센서에 맞는 렌즈(또는 렌즈에 맞는 센서)를 고른다는 것은 앞의 페이지들에서 하나씩 유도한 조건들을 점검한다는 뜻입니다: 이미지 서클이 유효 감광 영역을 덮는지, 화각이 맞는지, 광학계와 샘플링이 어떤 관계인지, CRA 곡선이 일치하는지, 초점 심도가 조립 공차보다 큰지, 광축에 얼마나 많은 빛이 도달하는지. 이 페이지에서는 이들을 하나의 체크리스트로 모읍니다. 새로운 물리는 도입하지 않으며, 의도적으로 **전체 합격/불합격을 제시하지 않습니다**: 임계값은 렌즈와 센서 공급사, 그리고 제품 요구 사항에서 나옵니다.

> **학습 목표**
>
> - 각 매칭 점검을 필요한 식과 입력으로 수행합니다.
> - 다섯 가지 상태 `ok`, `warn`, `info`, `partial`, `n/a`를 올바르게 해석합니다.
> - 체크리스트에 단일한 전체 판정이 없는 이유를 설명합니다.

## 1. 체크리스트

| 점검 항목 | 식 | 필요한 입력(없으면 `n/a`) | 상태 |
|---|---|---|---|
| 이미지 서클 | $\varnothing_\text{req}=D+2(\lvert\vec e\rvert+\delta_\text{dec})$ | 유효 감광 영역(01.2), `image_circle_mm`, `sensor_offset_mm`, `decenter_tol_mm` | $\varnothing_\text{IC}\ge\varnothing_\text{req}$이면 `ok`, 아니면 `warn` |
| FOV | (1.3)/(1.4) | `f_mm`, 유효 감광 영역, 선택적 목표값 | 목표값과 비교, 목표값이 없으면 `info` |
| 샘플링 | $Q$ (1.24) | `lambda_nm`, `pitch_um`, $N_w$ | `info`; Tool C와 같은 레이블, 위험 플래그, 경고 |
| 나이퀴스트에서의 MTF | $\nu_N$에서 (1.19) × (1.20) | 샘플링과 같음 | `info`, 이상 기준 |
| CRA | (1.29)와 01.10의 규칙 | x축이 명시된 두 CRA 테이블 | `ok` / `warn` / `info` / `partial` / `n/a` |
| cos⁴ 기준 | 렌즈 CRA에서의 (1.27) | 렌즈 CRA 테이블 | `info`, "이상 기준" |
| 초점 | 반폭 $N_wc$ (1.15) | `coc_um`, $N_w$(또는 $N$, `s_mm`, `pupil_mag`), `focus_tolerance_halfwidth_um` | 공차 ≤ $N_wc$이면 `ok`, 아니면 `warn` |
| 축상 조도 | $\tau/N_w^2$ (1.10)/(1.11) | `tau`, $N_w$ | `info`; 같은 F 넘버 정의끼리만 비교 |

**이미지 서클.** $D$는 유효 영역의 대각선, $\lvert\vec e\rvert$는 광축으로부터 유효 감광 영역 중심까지의 오프셋, $\delta_\text{dec}$는 방사 방향 조립 편심 공차입니다. 이 식은 광축에 중심을 둔 원형 이미지 서클에 최악의 방사 방향 오프셋을 더한 경우의 충분한 기하학적 조건입니다. 공급사가 이미지 서클을 정의하는 방식(RI 임계값, MTF 임계값, 또는 기구적 정의)은 서로 다릅니다(**공급사 파라미터**). 의도적으로 센서를 다 덮지 않는 원형 어안 렌즈는 `warn`이 되며, 사용자가 이를 수용할 수 있습니다.

**샘플링**은 비닝이 설정되어 있으면 비닝된 샘플 피치를 사용합니다. 레이블과 `aliasing_possible`은 01.7을 그대로 따르며, 적용 범위(이상적인 단색, 모노크롬 정사각 격자, 주축)도 여기에 똑같이 적용됩니다.

**초점**은 **반폭** 공차를 반 초점 심도 $N_wc$와 비교합니다. 같은 경우는 만족으로 간주합니다.

## 2. 상태

| 상태 | 의미 | 합격인가? |
|---|---|---|
| `ok` | 점검에 기준이 있고, 요구 범위 전체에서 이를 만족함 | 이 행에 한해서만 |
| `warn` | 점검에 기준이 있고, 이를 만족하지 않음 | 아니요 |
| `info` | 기준이 없는 값(허용치 없음, 또는 이상 기준) | 판정 없음 |
| `partial` | 허용치 이내이지만, 요구 범위의 일부만 비교됨 | **아니요** |
| `n/a` | 필요한 입력이 없거나, 데이터를 비교할 수 없음 | 판정 없음 |

- `overall_pass`는 항상 `null`입니다. 계산기는 행들을 하나의 판정, 점수, 합격률로 합치지 않습니다. 각 임계값은 공급사 또는 제품 요구 사항에서 나오며, 누락되었거나 부분적인 행을 합격으로 보여 줄 수 없기 때문입니다.
- 허용치가 없거나, 공통 커버리지가 없거나, 중심 데이터만 있거나, 입력이 누락된 경우에는 어떤 행도 `ok`가 될 수 없으며, 어떤 것도 "화면 전체가 합격"이라는 의미가 될 수 없습니다.
- `n/a`인 행은 이유와 함께 `I_MISSING_INPUT`(또는 방위 관련 노트)과 함께 나열되므로, 누락된 데이터가 드러납니다.

```mermaid
flowchart TD
  S["Lens and sensor data"] --> I{"Required inputs<br/>for this row?"}
  I -- "no" --> NA["n/a<br/>(reason shown)"]
  I -- "yes" --> C{"Comparable?<br/>(azimuth, common range)"}
  C -- "no" --> NA
  C -- "yes" --> T{"Criterion or<br/>tolerance given?"}
  T -- "no" --> INFO["info<br/>(value only)"]
  T -- "yes" --> M{"Met over the<br/>compared range?"}
  M -- "no" --> W["warn"]
  M -- "yes" --> F{"Whole required<br/>range covered?"}
  F -- "yes" --> OK["ok"]
  F -- "no" --> P["partial<br/>(not a pass)"]
  OK --> R["Rows listed separately;<br/>no overall verdict"]
  W --> R
  P --> R
  INFO --> R
  NA --> R
```

*그림 1-22. 개념. 체크리스트 한 행의 상태 판정 로직. 행들은 결코 전체 합격으로 합쳐지지 않습니다.*

## 3. 엔지니어링 예제

**EX-11, 이론.** 1 µm 피치의 4000 × 3000, $f=2$ mm, $N_w=2$, 550 nm, 목표 수평 FOV 90°, 0.5 mm 편심 공차의 6 mm 이미지 서클, $\tau=0.9$, ±5 µm 초점 공차의 CoC 2 µm, 그리고 2° 허용치의 01.10 CRA 테이블:

```python
# Run from examples/python
from optics import calculate

lens = [[0.0, 0.0], [0.2, 10.0], [0.4, 18.0], [0.6, 25.0], [0.8, 30.0], [1.0, 33.0]]
sensor = [[0.0, 0.0], [0.2, 8.0], [0.4, 16.0], [0.6, 24.0], [0.8, 30.0], [1.0, 34.0]]
r = calculate("matching", {
    "n_x": 4000, "n_y": 3000, "pitch_um": 1.0, "f_mm": 2.0, "N_w": 2, "lambda_nm": 550,
    "target_hfov_deg": 90, "image_circle_mm": 6.0, "decenter_tol_mm": 0.5, "tau": 0.9,
    "coc_um": 2, "focus_tolerance_halfwidth_um": 5,
    "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5, "lens_cra_table": lens,
    "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5, "sensor_cra_table": sensor,
    "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True, "cra_tol_deg": 2.0})
for row in r["v"]["checklist"]:
    print(f"{row['item']:16s} {row['status']:8s} {row['reason']:16s} {row['value']}")
print("overall_pass:", r["v"]["overall_pass"])
print(sorted({n[1] for n in r["notes"]}))
```

출력:

```text
image_circle     ok       ok               {'required_mm': 6.0, 'supplied_mm': 6.0}
fov              ok       ok               {'hfov_deg': 90.0}
sampling         info     info             {'Q': 1.1, 'nyquist_over_cutoff': 0.55, 'aliasing_possible': True, 'regime': 'Q<2'}
mtf_at_nyquist   info     info             {'diff': 0.3368301287489333, 'pix': 0.6366197723675815, 'product': 0.2144327198906891}
cra              ok       within tolerance {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full', 'within_tolerance': True, 'covered_from_mm': 0, 'covered_to_mm': 2.5}
cos4_reference   info     ideal reference  {'samples': [[0, 1.0], [0.5, 0.9406018657828263], [1.0, 0.818135621484342], [1.5, 0.6746877826349033], [2.0, 0.5625000000000001], [2.5, 0.49472699574304285]]}
focus            warn     warn             {'half_width_um': 4.0, 'total_width_um': 8.0}
axial_irradiance info     info             {'relative': 0.225}
overall_pass: None
['I_MISSING_INPUT', 'W_ALIASING_POSSIBLE', 'W_MODEL_IDEAL']
```

결과 해석:

- 이미지 서클에는 $5+2(0+0.5)=6$ mm가 필요하며 정확히 6 mm가 주어졌습니다: 같은 값에서 `ok`. `I_MISSING_INPUT`은 `sensor_offset_mm`이 주어지지 않아 0으로 간주했다는 노트입니다.
- 수평 FOV는 90° 목표를 만족합니다.
- $Q=1.1$: 이상 모델에서 광학 통과 대역이 나이퀴스트 너머까지 뻗어 있으므로 `W_ALIASING_POSSIBLE`이 붙습니다. 이는 정보이지 불합격이 아닙니다. 제품에 대해 무엇을 의미하는지는 장면, CFA, 처리에 따라 다릅니다(01.7).
- CRA 차이는 전체 반지름에 걸쳐 정확히 2° 허용치에 이릅니다: `ok`.
- 반 초점 심도 $N_wc=4$ µm가 ±5 µm 조립 공차보다 작습니다: `warn`.
- cos⁴ 행은 이상 기준(렌즈 CRA 30°에서 56.25 %)이며, 예측된 RI가 아닙니다.
- `overall_pass`는 `None`입니다: `warn` 하나, 여러 `info` 행이 있으며 전체 판정은 없습니다.

## 계산기 {#calculator}

Tool F는 체크리스트를 계산합니다. 각 행은 값, 기준, 상태, 이유를 보여 줍니다. CRA 행은 공통 상높이, 방위 처리, 커버리지, 최대 차이, 허용치 판정 결과도 보여 줍니다. `partial`과 `n/a`는 그대로 표시되며 결코 합격으로 표시되지 않고, 전체 점수도 없습니다.

<div class="timing-calc optics-calc" data-optics-calculator="matching" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 4. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| 체크리스트를 "합격"으로 요약함 | 각 행은 독립적입니다. 임계값은 공급사와 요구 사항에서 나옵니다 |
| `partial`을 합격으로 셈 | 범위의 일부가 비교되지 않았습니다 |
| 데이터가 누락된 행을 빼 버림 | 이유와 함께 `n/a`로 표시합니다 |
| cos⁴ 행을 예상 모서리 밝기로 사용함 | 이상 기준입니다. 공급사의 RI를 사용합니다 |
| 이미지 서클 점검에서 센서 오프셋을 무시함 | 오프셋과 편심은 요구 지름에 더해집니다 |
| 전체 초점 공차를 반폭과 비교함 | 반폭은 반폭과 비교합니다 |

## 참고 문헌

모든 점검은 01.2–01.11 페이지의 모델을 적용한 것입니다. 해당 페이지의 참고 문헌을 참조하십시오. 상태 규칙과 전체 판정이 없다는 점은 이 프로젝트의 규약입니다.

---

[← 이전: 01.11 분광 응답과 필터](11_Spectral_Response_and_Filters.md) | [목차](README.md) | [다음: 02 이미지 센서 →](../02_Image_Sensor/README.md)
