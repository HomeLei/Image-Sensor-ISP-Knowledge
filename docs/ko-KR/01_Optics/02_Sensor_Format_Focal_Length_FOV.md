[English](../../en/01_Optics/02_Sensor_Format_Focal_Length_FOV.md) | [简体中文](../../zh-CN/01_Optics/02_Sensor_Format_Focal_Length_FOV.md) | **한국어**

# 01.2 센서 포맷, 초점 거리와 화각

화각(FOV)은 두 길이에서 나옵니다. 실제로 읽어 내는 감광 영역의 크기와 상거리입니다. 이 페이지에서는 유효 감광 영역을 정의하고, "광학 포맷" 명칭이 크기가 아닌 이유를 설명하며, 크롭, 비닝과 리사이즈의 순서를 고정하고, 무한 및 유한 물체 거리에서 직선 투영과 어안 투영의 화각 식을 제시합니다. 중심을 벗어난 관심 영역(ROI)도 포함합니다.

> **학습 목표**
>
> - 픽셀 수와 피치로부터 유효 감광 영역을 계산하고, 픽셀 피치, 픽셀 개구와 출력 샘플 피치를 구분합니다.
> - 크롭 → 비닝 → 리사이즈를 고정된 순서로 적용하고, 각 단계가 어떤 물리량을 바꾸는지 설명합니다.
> - 무한대와 유한 물체 거리에서 직선 투영 화각과 목표 화각에 대한 초점 거리를 계산합니다.
> - 어안 투영의 각도 정의역과, 중심을 벗어난 ROI에 단일 대각 화각이 없는 이유를 이해합니다.

## 1. 유효 감광 영역

$$W=N_x p_x,\quad H=N_y p_y,\quad D=\sqrt{W^2+H^2}\tag{1.5}$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $N_x$, $N_y$ | 현재 판독 모드가 사용하는 유효 픽셀 수 | 1 |
| $p_x$, $p_y$ | 고유 픽셀 피치 | µm ((1.5)에서는 mm로 변환) |
| $W$, $H$, $D$ | 유효 감광 영역의 폭, 높이, 대각선 | mm |

"유효 감광 영역"은 옵티컬 블랙 행과 열을 제외하고 현재 모드의 출력 이미지를 이루는 픽셀을 뜻합니다. 데이터 시트에는 전체, 유효(effective), 활성(active), 권장 영역이 나열되어 있으며, 출력 이미지에 맞는 것을 사용해야 합니다. 03장(03.2, 03.6)에서 아날로그 크롭과 출력 크기를 설명하며, 여기서도 같은 규칙이 적용됩니다.

**크기의 두 가지 출처(프로젝트 규칙).** 크기는 픽셀 수와 피치로 주어지거나, 데이터 시트의 폭과 높이로 주어질 수 있습니다. 둘 다 주어지면 상대 오차 $10^{-9}$ 이내로 일치해야 하며, 그렇지 않으면 계산기는 `E_INPUT_CONFLICT`를 보고합니다. 폭과 높이만 주어지면 피치에 의존하는 모든 결과(픽셀 단위 초점 거리, 나이퀴스트, $Q$, 출력 피치)는 `I_NO_PITCH`와 함께 N/A가 됩니다.

### 광학 포맷은 크기가 아니다

1/2.3"나 2/3" 같은 명칭은 비디콘(Vidicon) 촬상관의 외경에서 유래합니다. 어떤 공식으로도 센서 크기로 변환되지 않습니다 [S3-08]. 2차 자료는 "포맷 ≈ 대각선 × 3/2"라는 대략적인 규칙과 표 값(Type 1 ≈ 대각선 15.9 mm, Type 1/2.3 ≈ 7.8 mm)을 제시하며 [S4-01], 제조사들도 이 명칭을 일관되게 적용하지 않습니다. Edmund Optics는 예를 들어 1/2"에 대해 수평 6.4 mm, 2/3"에 대해 8.8 mm를 제시합니다 [S3-01]. 이것은 사례일 뿐 공식이 아닙니다. **프로젝트 규칙:** 계산기는 포맷 문자열로부터 크기를 유도하지 않습니다(`E_FORMAT_NOT_DIMENSION`). 픽셀 수와 피치, 또는 데이터 시트의 유효 감광 영역 치수를 사용합니다.

## 2. 크롭, 비닝과 리사이즈

순서는 고정되어 있으며 각 단계는 교환 가능하지 않습니다(**프로젝트 규칙**).

1. **크롭**(ROI)은 `crop_x0, crop_y0`에서 시작하는 `crop_n_x × crop_n_y`개의 고유 픽셀을 선택합니다. 물리적 유효 감광 영역, 화각과 물체 측 커버리지를 바꿉니다. 시작 위치를 명시하지 않으면 크롭은 중앙에 있어야 하며, 이를 위해서는 차이 $N-N_\text{crop}$가 짝수여야 합니다.
2. **나누어떨어짐 검사.** 크롭된 픽셀 수는 비닝 계수 $k$로 나누어떨어져야 합니다. 센서마다 처리 방식이 다르므로(**공급사 파라미터**) 계산기는 마지막 행이나 열을 버리지 않습니다.
3. **$k\times k$ 비닝**은 샘플 피치 $kp$에서 $N/k$개의 출력 픽셀을 만듭니다. 물리적 유효 감광 영역은 그대로입니다.
4. **리사이즈**(순수 디지털)는 출력 샘플 수와 출력 샘플 피치 $W/N_\text{out}$만 바꾸며, 이 피치는 축마다 다를 수 있습니다. 물리적 크기, 화각, 물체 커버리지 또는 물리적 픽셀 개구는 바꾸지 **않습니다**.

그 결과 세 가지 서로 다른 "픽셀 크기"가 생깁니다.

| 물리량 | 의미 | 바꾸는 요인 |
|---|---|---|
| 고유 피치 $p$ | 물리적 픽셀의 간격 | 없음(센서가 고정) |
| 픽셀 개구 $a\le p$ | 빛을 모으는 영역의 폭, 샘플링 전 픽셀 MTF를 결정함(01.6) | 이 모델에서는 없음. 비닝된 픽셀의 유효 개구는 전하 또는 값을 결합하는 방식에 따라 달라짐(**공급사 파라미터**) |
| 출력 샘플 피치 | 센서 위에서 출력 샘플의 간격 | 비닝, 리사이즈 |

출력 샘플 피치가 출력 이미지의 나이퀴스트 주파수를 결정합니다(01.7). 리사이즈는 자체 리샘플링 필터도 적용하며, 그 전달 함수는 여기서 모델링하지 않습니다.

## 3. 직선 투영 화각

![그림 1-4. 화각과 투영](../../../assets/01_Optics/fig1-4_fov_and_projections.svg)

*그림 1-4. 이론. (a) 무한대 초점에서 4 × 3 mm 유효 감광 영역의 수평, 수직, 대각 직선 투영 화각. (b) $f=1$ mm에서 다섯 가지 투영의 상고. 점선은 등입체각($r=2f$) 투영과 정사영($r=f$) 투영이 끝나는 위치를 표시합니다. `examples/python/optics_figures.py`로 생성.*

화각은 앞쪽 절점을 향하는 광선으로 정합니다. 이 광선은 광축과 같은 각도로 뒤쪽 절점에서 나오므로(공기 중에서 절점은 주평면 위에 있음) 상고는 $r=s_i\tan\theta$입니다. 이 절점 광선은 근축 작도용이며 일반적으로 주광선이 아닙니다(01.1). 무한대의 물체에서는 한 시야점의 모든 광선이 평행하므로 어디에서 재든 각도가 같습니다. 유한 물체 거리에서 (1.3)은 이 절점 기준 각도를 사용합니다.

$$\mathrm{FOV}_d = 2\arctan\frac{d}{2\,s_i},\qquad s_i=\frac{f\,s_o}{s_o-f}\ \ (s_o\ \text{finite}),\qquad s_i=f\ \ (s_o=\infty)\tag{1.3}$$

$$g=\frac{d}{2\tan(\mathrm{FOV}_d/2)},\qquad f=\begin{cases}\dfrac{s_o\,g}{s_o+g}, & s_o\ \text{finite}\\[4pt] g, & s_o=\infty\end{cases}\tag{1.4}$$

- $d$는 선택한 방향(H, V 또는 D)의 유효 감광 영역 크기이며, 화각은 전각입니다.
- $g$는 목표 화각에 필요한 상거리이며, (1.4)는 얇은 렌즈 방정식 (1.1)을 $f$에 대해 풉니다. 유한 물체 거리에서 $f=g$를 쓰는 것은 무한대 분기를 잘못된 곳에 적용하는 것입니다.
- 유한 거리에서의 물체 측 커버리지(얇은 렌즈)는 $W_o=d\,s_o/s_i$입니다.
- 더 가까이 초점을 맞추면 같은 $f$에서 $s_i$가 길어지고 화각이 좁아집니다(01.1, "포커스 브리딩").

**기준 평면.** $s_o$는 전측 주평면에서, $s_i$는 후측 주평면에서 측정합니다. 얇은 렌즈에서는 둘 다 렌즈 평면이고 입사동도 그곳에 있으므로, 화각의 꼭짓점과 물체 거리의 원점이 일치합니다. 두꺼운 렌즈에서는 꼭짓점이 입사동이며, 이는 일반적으로 전측 주평면과 다릅니다 [S3-01]. 계산기는 얇은 렌즈 모델을 사용하며 `W_MODEL_IDEAL`을 붙입니다. 기계적 작동 거리는 공급사가 제공하는 "전측 주평면에서 렌즈 앞면까지" 거리를 사용하여 먼저 $s_o$로 변환해야 합니다.

**가정.** 왜곡 없는 직선 투영(실제 렌즈의 사양 화각에는 보통 왜곡이 포함되어 있으므로 [S3-01], (1.3)으로 그로부터 $f$를 복원할 수 없습니다), 광축에 중심을 둔 유효 감광 영역(중심을 벗어난 ROI는 아래 참조), 얇은 렌즈.

## 4. 어안 투영

어안 렌즈는 "왜곡이 강한 직선 투영 렌즈"가 아닙니다. 다른 투영 함수 $r(\theta)$를 따르며, 여기서 $r$은 상고, $\theta$는 물체 측 반각입니다 [S2-04].

| 투영 | $r(\theta)$ | $\theta(r)$ | 허용 반각 | 허용 상고 |
|---|---|---|---|---|
| 직선 투영 | $f\tan\theta$ | $\arctan(r/f)$ | $[0°,90°)$ | 모든 유한값 |
| 등거리 투영 | $f\theta$ | $r/f$ | $[0°,180°)$ | $r<\pi f$ |
| 등입체각 투영 | $2f\sin(\theta/2)$ | $2\arcsin(r/2f)$ | $[0°,180°)$ | $r<2f$ |
| 입체 투영 | $2f\tan(\theta/2)$ | $2\arctan(r/2f)$ | $[0°,180°)$ | 모든 유한값 |
| 정사영 | $f\sin\theta$ | $\arcsin(r/f)$ | $[0°,90°]$ | $r\le f$ |

- 전체 화각은 $2\theta$이며 180°를 넘을 수 있습니다(등거리 투영, 4 × 3 mm에서 $f=0.75$ mm이면 수평 305.58°).
- 상고가 정의역 밖에 있는 축은 `W_PROJECTION_AXIS_DOMAIN`과 함께 N/A가 되며, 모든 축이 정의역 밖이면 `E_PROJECTION_DOMAIN`입니다.
- 무한대에서의 역계산: 등거리 $f=R/\theta$, 등입체각 $f=R/(2\sin\tfrac\theta2)$, 입체 $f=R/(2\tan\tfrac\theta2)$, 정사영 $f=R/\sin\theta$이며, $R=d/2$이고 $\theta$는 목표 반각입니다.
- **프로젝트 규칙:** 유한 물체 거리는 직선 투영에서만 허용됩니다. 유한 $s_o$를 갖는 어안은 `E_FINITE_CONJUGATE_UNSUPPORTED`를 반환합니다. 유한 공액 어안 모델은 제공하지 않습니다.

## 5. 중심을 벗어난 ROI

계산기는 고유 유효 픽셀 배열의 중심이 광축 위에 있다고 가정합니다. 피치 $p$(mm)의 고유 픽셀 $N$개를 갖는 축에서, $x_0$에서 시작하는 $n$개 픽셀의 크롭은 다음과 같은 물리적 가장자리를 가집니다.

$$L=(x_0-N/2)\,p,\qquad R=(x_0+n-N/2)\,p$$

그 축을 따른 직선 투영 각도 범위는 $\operatorname{atan2}(R,s_i)-\operatorname{atan2}(L,s_i)$이며, 유한 물체 거리에서는 실제 $s_i$를 사용합니다. 비닝과 리사이즈는 이 가장자리를 움직이지 않습니다. 축이 중심을 벗어나면 다음과 같습니다.

- 직선 투영의 H와 V 범위는 계산되지만, 대각선의 두 절반이 서로 달라 하나의 수로 기술할 수 없으므로 **대각 화각은 N/A**입니다.
- **모든 어안 화각은 N/A**입니다.
- 하나의 목표 각도로는 비대칭 범위를 정의할 수 없으므로 **모든 역계산(목표 화각에 대한 초점 거리)은 `E_FOV_DOMAIN`으로 거부됩니다**.
- `I_FOV_ASYMMETRIC`이 붙습니다. N/A는 절대 0으로 표시하지 않습니다.

크롭의 출력 주점은 픽셀 좌표이며, 여기서 추론하지 않고 01.9의 내부 파라미터 변환으로 계산합니다.

## 6. 실제 렌즈와의 차이

- 실제 렌즈는 어떤 투영에 왜곡이 더해진 것입니다. 사양 화각에는 보통 왜곡이 포함되며 이미지 서클에 따라 달라집니다.
- 화각의 꼭짓점은 렌즈 앞면이 아니라 입사동입니다 [S3-01].
- 내부 초점 렌즈는 초점을 맞추는 동안 $f$가 바뀌므로 브리딩이 달라집니다.

## 7. 엔지니어링 예시

**EX-1, 이론.** 피치 1 µm인 4000 × 3000 센서에 수평 화각 90°가 필요합니다.

```python
# Run from examples/python
from optics import calculate

sensor = {"n_x": 4000, "n_y": 3000, "pitch_um": 1.0}
inf = calculate("geometry", dict(sensor, target_fov_deg=90, fov_axis="h"))["v"]
print("infinity focus: f =", inf["f_mm_for_target"], "mm")
near = calculate("geometry", dict(sensor, target_fov_deg=90, fov_axis="h", s_o_mm=10))["v"]
print("object at 10 mm: f =", near["f_mm_for_target"], "mm, s_i =", near["s_i_mm"], "mm")
wrong = calculate("geometry", dict(sensor, f_mm=2, s_o_mm=10))["v"]
print("f = 2 mm used at 10 mm: HFOV =", round(wrong["hfov_deg"], 2), "deg")
```

출력:

```text
infinity focus: f = 2.0000000000000004 mm
object at 10 mm: f = 1.6666666666666672 mm, s_i = 2.000000000000001 mm
f = 2 mm used at 10 mm: HFOV = 77.32 deg
```

정확한 값은 2 mm와 5/3 mm이며, 마지막 자릿수는 binary64 반올림 오차입니다. 무한대 결과를 10 mm에서 사용하면 화각이 거의 13° 줄어듭니다.

**크롭, 비닝과 리사이즈, 이론.**

```python
# Run from examples/python
from optics import calculate

r = calculate("geometry", {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "f_mm": 4,
                           "crop_n_x": 3998, "crop_n_y": 2998, "binning": 2,
                           "resize_out_n_x": 1000, "resize_out_n_y": 750})
v = r["v"]
print("active area:", v["width_mm"], "x", v["height_mm"], "mm")
print("native pitch:", v["native_pitch_um"], "um; binned:", v["binned_n_x"], "x", v["binned_n_y"],
      "at", v["binned_pitch_um"], "um")
print("output:", v["out_n_x"], "x", v["out_n_y"], "samples, pitch",
      v["out_sample_pitch_x_um"], "x", v["out_sample_pitch_y_um"], "um")
print("HFOV:", round(v["hfov_deg"], 4), "deg; fx =", v["fx_px"], "px")
```

출력:

```text
active area: 3.998 x 2.998 mm
native pitch: 1.0 um; binned: 1999.0 x 1499.0 at 2.0 um
output: 1000.0 x 750.0 samples, pitch 3.998 x 3.997333333333333 um
HFOV: 53.1072 deg; fx = 1000.5002501250626 px
```

크롭은 면적(과 화각)을 정하고, 비닝은 2 µm 샘플을 만들며, 리사이즈는 두 축에서 약간 다른 출력 피치를 줍니다. 화각은 크롭만 했을 때와 같습니다. $f_x$의 단위는 출력 픽셀입니다.

**중심을 벗어난 ROI, 이론.** 4000 픽셀 행의 1000번째 열에서 시작하는 3000 픽셀 크롭은 중심에서 500 픽셀 벗어나 있습니다.

```python
# Run from examples/python
from optics import calculate

roi = {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "f_mm": 4, "crop_x0": 1000, "crop_n_x": 3000}
r = calculate("geometry", roi)
print("H:", round(r["v"]["hfov_deg"], 4), "V:", round(r["v"]["vfov_deg"], 4), "D:", r["v"]["dfov_deg"])
print([n for n in r["notes"] if n[1] != "W_MODEL_IDEAL"])
fish = calculate("geometry", dict(roi, projection="equidistant"))["v"]
print("equidistant, off-centre:", fish["hfov_deg"], fish["vfov_deg"], fish["dfov_deg"])
inv = calculate("geometry", {"n_x": 4000, "n_y": 3000, "pitch_um": 1, "crop_x0": 1000,
                             "crop_n_x": 3000, "target_fov_deg": 60, "fov_axis": "h"})
print("inverse on an off-centre ROI:", inv["invalid"], inv["notes"][-1])
```

출력:

```text
H: 40.6013 V: 41.1121 D: None
[['info', 'I_FOV_ASYMMETRIC']]
equidistant, off-centre: None None None
inverse on an off-centre ROI: ['target_fov_deg'] ['err', 'E_FOV_DOMAIN', 'target_fov_deg']
```

중심을 벗어난 범위(40.60°)는 같은 폭의 중앙 범위(41.11°)보다 작습니다. 수직 축은 크롭되지 않았고 높이가 3000 픽셀이므로 여기서는 중앙 범위를 V로 보여 줍니다. `None`은 N/A입니다.

## 계산기 {#calculator}

도구 A는 유효 감광 영역, 크롭, 비닝과 리사이즈의 효과, 화각과 목표 화각에 대한 초점 거리를 계산합니다. 두 번째 패널은 크롭과 스케일에서의 내부 파라미터를 변환합니다(01.9). 결과는 이상적인 얇은 렌즈 모델에서 나옵니다.

<div class="timing-calc optics-calc" data-optics-calculator="geometry" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 8. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| "1/2.3인치"에서 센서 크기를 유도함 | 명칭은 크기가 아닙니다. 픽셀 수 × 피치 또는 데이터 시트의 유효 감광 영역을 사용합니다 |
| 근거리에서 $f=d/(2\tan(\mathrm{FOV}/2))$를 사용함 | 그것은 무한대 분기입니다. 유한 거리에서는 (1.4)를 사용합니다 |
| 리사이즈가 화각을 바꾼다고 가정함 | 리사이즈는 출력 샘플 피치만 바꿉니다 |
| 비닝된 피치를 픽셀 개구로 취급함 | 비닝된 픽셀의 개구는 비닝 방식에 따라 달라집니다 |
| 중심을 벗어난 크롭에 대해 대각 화각을 계산함 | N/A입니다. H와 V 범위는 비대칭 합입니다 |
| 물체 측 화각을 센서에서의 빛의 각도로 사용함 | 센서에서의 각도는 CRA입니다(01.10) |

## 참고 문헌

- [S3-01] Edmund Optics, *Understanding Focal Length and Field of View*((1.3)의 조건, 입사동에 있는 꼭짓점, 포맷 예시).
- [S3-08] Edmund Optics, *Imaging Electronics 101*(광학 포맷 명칭).
- [S4-01] R. Butler, DPReview, "Making sensor sizes less misleading"(2차 자료, 포맷 표 값).
- [S2-04] Kannala and Brandt, 2006(투영 함수).

---

[← 이전: 01.1 결상 광학 기초](01_Imaging_Optics_Fundamentals.md) | [목차](README.md) | [다음: 01.3 조리개, F 넘버, T 스톱과 상면 조도 →](03_Aperture_F_Number_T_Stop.md)
