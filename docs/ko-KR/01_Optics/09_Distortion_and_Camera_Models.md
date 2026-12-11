[English](../../en/01_Optics/09_Distortion_and_Camera_Models.md) | [简体中文](../../zh-CN/01_Optics/09_Distortion_and_Camera_Models.md) | **한국어**

# 01.9 왜곡과 카메라 모델

컴퓨터 비전과 ISP의 기하 처리는 카메라 모델을 사용합니다: 내부 파라미터 행렬로 기술되는 핀홀 투영과, 실제 렌즈가 그로부터 얼마나 벗어나는지를 기술하는 왜곡 모델입니다. 이 페이지에서는 내부 파라미터와 그것이 크롭 및 리사이즈에서 어떻게 바뀌는지, Brown–Conrady 및 Kannala–Brandt 순방향 모델, 백분율 왜곡과 그 단조성 한계, 그리고 렌즈 왜곡과 원근의 차이를 정의합니다.

> **학습 목표**
>
> - 내부 파라미터 행렬 $K$를 사용하고, 카메라 모델의 주점을 렌즈의 광학적 또는 기계적 중심과 구별합니다.
> - 명시적인 픽셀 중심 규약을 사용하여 크롭과 스케일에 따른 내부 파라미터를 올바른 순서로 변환합니다.
> - Brown–Conrady 및 Kannala–Brandt 순방향 모델과 백분율 왜곡을 계산합니다.
> - 방사 방향 단조성이 2차원 왜곡 맵의 가역성을 증명하지 않는 이유를 설명합니다.
> - 렌즈 왜곡과 원근을 구별합니다.

## 1. 핀홀 모델과 내부 파라미터

$$s\begin{bmatrix}u\\v\\1\end{bmatrix}=\underbrace{\begin{bmatrix}f_x&0&c_x\\0&f_y&c_y\\0&0&1\end{bmatrix}}_{K}\begin{bmatrix}X_c\\Y_c\\Z_c\end{bmatrix},\qquad f_x=\frac{s_i}{p_x^\text{out}},\ f_y=\frac{s_i}{p_y^\text{out}}\tag{1.25}$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $(X_c,Y_c,Z_c)$ | 카메라 좌표계의 점, 카메라 앞쪽에서 $Z_c>0$ | 임의의 길이 |
| $x'=X_c/Z_c$, $y'=Y_c/Z_c$ | 정규화 영상 좌표 | 1 |
| $f_x$, $f_y$ | 상거리를 출력 샘플 피치로 나눈 값 | 픽셀 |
| $(c_x,c_y)$ | 주점 | 픽셀 |
| $(u,v)$ | 연속 픽셀 좌표; 정수 값이 픽셀 중심 | 픽셀 |

- **픽셀 좌표(프로젝트 규칙).** 픽셀 $i$는 $[i-\tfrac12,\,i+\tfrac12]$를 차지합니다. OpenCV와 마찬가지로 정수 좌표가 픽셀 중심입니다[S2-01].
- **$f_x$는 실제 상거리를 사용합니다.** 무한대 초점에서는 $s_i=f$이고 $f_x=f/p$입니다. 더 가까이 초점을 맞추면 $s_i>f$가 됩니다. Tool A는 `fx_px`($s_i$ 사용)와 `fx_px_at_infinity`를 모두 출력합니다. $f=4$ mm, 1 m에 초점, 1 µm 피치일 때 $f_x=4016.064$ px이며, 내부 파라미터로부터 구한 FOV는 52.9466°로 (1.3)과 일치합니다.
- **주점과 광학 중심.** $(c_x,c_y)$는 광축이 영상과 만나는 픽셀입니다. 조립 시의 편심과 크롭은 이를 영상 중심에서 벗어나게 합니다. 이는 렌즈의 기계적 중심도, 이미지 서클의 중심도, 01.1의 "주평면"도 아닙니다.
- **내부 파라미터로부터의 FOV**(스큐 0, 폭 $N$)

$$\mathrm{HFOV}=\arctan\frac{c_x+1/2}{f_x}+\arctan\frac{N-1/2-c_x}{f_x}$$

$f_x=800$, $N=640$일 때 중심에 있으면($c_x=319.5$) 43.6028°, $c_x=300.5$이면 43.5836°입니다.
- 줌과 초점은 $f$와 $c$를 바꿉니다. 캘리브레이션은 그것을 수행한 초점 및 줌 상태에서만 유효합니다.

## 2. 크롭과 스케일에 따른 내부 파라미터

모든 픽셀 좌표 변환은 동차 변환 $K'=A\,K$이며, 왜곡 계수는 바뀌지 않습니다[S2-01]. 입력 픽셀 단위의 크롭 원점 $(x_0,y_0)$와 스케일 $s_x,s_y$(출력/입력)에 대해 두 가지 규약이 있습니다.

| 규약 | 매핑 | $A$ | 사용하는 경우 |
|---|---|---|---|
| 반픽셀 중심 보존 | $u'=s_x(u-x_0+\tfrac12)-\tfrac12$ | $\begin{bmatrix}s_x&0&s_x(\tfrac12-x_0)-\tfrac12\\0&s_y&s_y(\tfrac12-y_0)-\tfrac12\\0&0&1\end{bmatrix}$ | 각 출력 픽셀이 입력 픽셀 블록의 면적 평균인 경우(2 × 2 평균 비닝, 면적 리사이즈) |
| 원점(점) | $u'=s_x(u-x_0)$ | $\begin{bmatrix}s_x&0&-s_xx_0\\0&s_y&-s_yy_0\\0&0&1\end{bmatrix}$ | 출력 샘플 0이 입력 픽셀 $x_0$의 중심인 경우($k$번째마다 샘플, 스키핑) |

- **일반 규칙:** $u'=(u-u_0)/k$이며, $u_0$는 출력 샘플 0의 실제 샘플링 무게중심을 입력 좌표로 나타낸 것입니다. 반픽셀은 $u_0=x_0+(k-1)/2$, 원점은 $u_0=x_0$에 해당합니다. 베이어 동색 비닝의 무게중심은 센서가 결정합니다(**공급사 파라미터**).
- **라이브러리 함수 이름으로 규약을 추론하지 마십시오.** nearest, align-corners, half-pixel 같은 이름은 라이브러리마다 의미가 다릅니다. 먼저 실제 좌표 매핑을 확인하십시오.
- **순서가 중요합니다.** 크롭 후 스케일: 크롭 오프셋은 입력 픽셀 단위입니다. 스케일 후 크롭: 오프셋은 출력 픽셀 단위입니다. 일반적으로 두 연산은 교환되지 않습니다.
- 계산기는 규약을 명시적으로 선택하도록 요구합니다(그렇지 않으면 `E_REQUIRED`).

예를 들어 align-corners는 아래 식의 배율을 사용할 수 있습니다.

$$s=(N_\text{out}-1)/(N_\text{in}-1)$$

```python
# Run from examples/python
from optics import calculate

K = {"fx": 800, "fy": 1000, "cx": 319.5, "cy": 239.5}
cases = [("crop (10, 20)", dict(crop_x0=10, crop_y0=20, scale_x=1, scale_y=1, convention="half_pixel")),
         ("half-pixel scale", dict(scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + half-pixel", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="half_pixel")),
         ("crop + origin", dict(crop_x0=10, crop_y0=20, scale_x=0.5, scale_y=0.25, convention="origin"))]
for name, op in cases:
    v = calculate("intrinsics_transform", dict(K, **op))["v"]
    print(f"{name:18s} fx={v['fx']} fy={v['fy']} cx={v['cx']} cy={v['cy']}")
print(calculate("intrinsics_transform", dict(K, scale_x=0.5, scale_y=0.5))["notes"][-1])
```

출력:

```text
crop (10, 20)      fx=800.0 fy=1000.0 cx=309.5 cy=219.5
half-pixel scale   fx=400.0 fy=250.0 cx=159.5 cy=59.5
crop + half-pixel  fx=400.0 fy=250.0 cx=154.5 cy=54.5
crop + origin      fx=400.0 fy=250.0 cx=154.75 cy=54.875
['err', 'E_REQUIRED', 'convention']
```

여기서 두 규약은 출력 픽셀의 4분의 1만큼 차이가 납니다. 캘리브레이션된 카메라에서 이러한 오프셋은 체계적인 재투영 오차가 됩니다.

## 3. Brown–Conrady 왜곡

$r^2=x'^2+y'^2$인 정규화 좌표 $(x',y')$에 대해:

$$\begin{aligned}x''&=x'(1+k_1r^2+k_2r^4+k_3r^6)+2p_1x'y'+p_2(r^2+2x'^2)\\ y''&=y'(1+k_1r^2+k_2r^4+k_3r^6)+p_1(r^2+2y'^2)+2p_2x'y'\end{aligned}\tag{1.26}$$

- $k_1,k_2,k_3$는 방사 왜곡 계수, $p_1,p_2$는 접선(편심) 왜곡 계수이며, 좌표가 정규화되어 있으므로 모두 무차원입니다. OpenCV는 이들을 $(k_1,k_2,p_1,p_2,k_3)$ 순서로 두며, 유리식 항 $k_4..k_6$, 얇은 프리즘 항 $s_1..s_4$, 틸트 항 $\tau_x,\tau_y$도 가지고 있습니다[S2-01]. 계산기는 이들을 구현하지 않습니다(`E_UNSUPPORTED_FIELD`).
- **순방향 전용.** (1.26)은 왜곡 없는 좌표를 왜곡된 좌표로 매핑합니다. 계산기는 이 방향만 구현합니다.
- **캘리브레이션 반지름.** 선택 항목인 `r_max`는 계수가 유효한 반지름을 선언합니다. 그 너머의 점은 null입니다(`W_POINT_OUTSIDE_RMAX`). 곡선과 그리드에는 `r_max`가 필요합니다.
- (1.26)은 경험적인 캘리브레이션 모델이며, 그 계수에는 직접적인 렌즈 설계상의 의미가 없습니다. 콧수염형 왜곡에는 고차 항이 필요하며[S3-06], 왜곡은 초점 거리(피사체 거리)에 따라 변합니다[S3-06]. 원 문헌: Brown 1966 [S2-05] (서지 정보만).

**백분율 왜곡.** $D\%=100\,(r_d-r_u)/r_u$이며, 음수는 배럴 왜곡입니다[S3-06]. $r_u=0$에서는 0/0이므로, 계산기는 0이 아니라 `I_PCT_UNDEFINED_AT_CENTER`와 함께 N/A를 출력합니다. TV 왜곡과 그 밖의 측정 정의는 10장에서 다룹니다.

![그림 1-15. 왜곡 그리드](../../../assets/01_Optics/fig1-15_distortion_grids.svg)

*그림 1-15. 이론. $r_\text{max}=1$(점선)로 잘린 그리드 위의 순방향 Brown 모델: 배럴 $k_1=-0.1$, 핀쿠션 $k_1=+0.1$, 콧수염형 $k_1=-0.3$, $k_2=+0.3$. `examples/python/optics_figures.py`로 생성.*

### 단조성 한계

방사 맵은 $[0,r_\text{max}]$에서 단조여야 합니다.

$$r_d(r_u)=r_u(1+k_1r_u^2+k_2r_u^4+k_3r_u^6),\qquad 1+3k_1r^2+5k_2r^4+7k_3r^6>0$$

계산기는 첫 번째 영점을 (샘플링이 아니라) 정확히 구하며, 그것이 범위 안에 있으면 `E_DISTORTION_NONMONOTONIC`을 반환하고 `diag`에 한계를 제공합니다. $k_1=-0.4$일 때 한계는 $r_u=0.912871$이며, 그 너머에서는 맵이 되접혀 $r_u=1$과 $r_u=0.822876$이 모두 0.6으로 매핑됩니다.

![그림 1-16. 왜곡 곡선](../../../assets/01_Optics/fig1-16_distortion_curve.svg)

*그림 1-16. 이론, $k_1=-0.4$. (a) 방사 맵은 단조성 한계 너머에서 되접힙니다. (b) $[0,0.9]$에서의 백분율 왜곡. $r_u=0$에서는 정의되지 않습니다. `examples/python/optics_figures.py`로 생성.*

**방사 방향 단조성은 2차원 가역성이 아닙니다.** 모든 $k=0$, $p_1=0$, $p_2=1$일 때 $y=0$ 위에서 맵은 $x''=x+3x^2$입니다: 방사 방향 검사는 통과하지만 $x=-1/2$와 $x=1/6$이 모두 $1/4$로 매핑됩니다. 따라서 계산기는 "방사 방향 단조"만 보고하며, "가역"이라고는 보고하지 않습니다.

## 4. 역매핑과 왜곡 보정(개념)

왜곡 보정에는 (1.26)의 역함수가 필요한데, 이는 닫힌 형태가 없습니다. 반복 해법(고정점 또는 뉴턴)은 근이 유일하다거나 캘리브레이션 영역 안에 있다는 것을 증명하지 않고도 작은 잔차로 수렴할 수 있습니다(위의 예는 근이 두 개입니다). 안전한 역함수에는 선언된 계수 영역, 유일성 논거(예: 전체 영역에서 양의 야코비 행렬식), 근이 영역 안에 있는지에 대한 검사, 수렴 예산이 필요합니다. **계산기는 역함수도 왜곡 보정도 제공하지 않습니다**. `undistort`는 `E_UNSUPPORTED_ENTRY`를 반환합니다. 아래 흐름도는 ISP 또는 비전 파이프라인에서 역함수가 어디에 위치하는지 보여 줍니다.

```mermaid
flowchart LR
  A["Calibration<br/>K, distortion coefficients,<br/>valid radius"] --> B["For each output pixel:<br/>ideal ray (pinhole)"]
  B --> C["Forward model (1.26)<br/>gives the source position"]
  C --> D["Resample the input image<br/>(interpolation)"]
  D --> E["Undistorted image"]
  F["Inverse model<br/>(needs domain and uniqueness)"] -.-> G["Point coordinates only"]
```

*그림 M-2. 개념. 리맵 방식의 왜곡 보정은 각 출력 픽셀에 대해 **순방향** 모델을 계산하고 리샘플링합니다. 역함수가 필요한 것은 점 좌표 보정뿐입니다. 이 페이지의 계산기는 순방향 모델만 구현합니다.*

## 5. Kannala–Brandt 어안 모델

OpenCV 어안 모델은 Kannala–Brandt 모델의 부분 집합입니다[S2-02], [S2-04].

$$\theta=\arctan r,\quad r=\sqrt{x'^2+y'^2},\qquad \theta_d=\theta(1+k_1\theta^2+k_2\theta^4+k_3\theta^6+k_4\theta^8),\qquad (x_d,y_d)=\frac{\theta_d}{r}(x',y')$$

- 입력은 $Z>0$인 방향 $(X,Y,Z)$입니다(그렇지 않으면 `E_POINT_BEHIND_CAMERA`). $x'=X/Z$를 거치므로 각도 $\theta=\arctan r$은 90° 미만이며, 이것이 OpenCV 정규화 순방향 모델의 정의역입니다. 일반적인 각도 모델 $\theta=\operatorname{atan2}(\sqrt{X^2+Y^2},Z)$는 180°를 넘는 범위를 기술할 수 있지만, 이 순방향 경로는 아닙니다.
- 모든 $k=0$이면 이 모델은 등거리 투영 $r=f\theta$입니다(01.2). Kannala–Brandt의 원래 모델에는 자유로운 홀수 차수 계수가 다섯 개 있으며, OpenCV는 첫 번째를 1로 고정합니다.
- 광축 위에서 출력은 $(0,0)$이며, 광축에 매우 가까운 곳에서는 비율 $\theta/r$에 $1-r^2/3$을 사용합니다.
단조성 검사에는 아래 식의 전체 도함수를 사용합니다.

$$1+3k_1\theta^2+5k_2\theta^4+7k_3\theta^6+9k_4\theta^8$$

$k_4=-0.01$만 있을 때 한계는 77.418°입니다. 곡선과 그리드에는 (0°, 90°) 범위의 `theta_max_deg`가 필요하며, 그 너머의 점은 `W_POINT_OUTSIDE_THETA_MAX`와 함께 null이 됩니다.

## 6. 왜곡과 원근

![그림 1-17. 원근](../../../assets/01_Optics/fig1-17_perspective_vs_distortion.svg)

*그림 1-17. 이론. 이상적인 직선 투영(렌즈 왜곡 없음)으로 결상한 같은 크기의 작은 구들은 가장자리로 갈수록 방사 방향으로 $1/\cos\theta$만큼 늘어납니다. `examples/python/optics_figures.py`로 생성.*

- **렌즈 왜곡:** 피사체 거리가 고정되어 있을 때, 렌즈가 그 투영 모델에서 벗어나기 때문에 배율이 화면 위치에 따라 변합니다. (1.26) 또는 어안 모델로 기술되며 기하학적 리맵으로 보정할 수 있습니다.
- **원근:** 카메라 위치와 피사체 거리에 의해 정해집니다. 가까운 물체는 더 크게 보이며, 광각 직선 투영 영상은 가장자리 근처의 물체를 늘어나게 합니다(그림 1-17). 왜곡이 없는 이상적인 렌즈에서도 나타나며, "왜곡 보정"으로는 없어지지 않습니다. Edmund는 작동 거리에 따른 배율 변화를 시차(parallax)라고 부르며 왜곡과 구별합니다[S3-06].

## 7. 엔지니어링 예제

**EX-8, 이론.** Brown $k_1=-0.1$, KB4 $k_4=-0.01$:

```python
# Run from examples/python
from optics import calculate

r = calculate("distort", {"model": "brown5", "k1": -0.1, "points": [[0.5, 0.0], [0.3, 0.4]], "r_max": 1.0})
print("Brown k1=-0.1:", r["v"]["points_distorted"], r["v"]["radial_monotonic"])
c = calculate("distortion_curve", {"model": "brown5", "k1": -0.1, "r_max": 1.0, "r_u": [0, 0.5, 1.0]})
print("D% at r_u = 0, 0.5, 1.0:", c["v"]["distortion_pct"], [n[1] for n in c["notes"] if n[0] == "info"])
bad = calculate("distortion_curve", {"model": "brown5", "k1": -0.4, "r_max": 1.0})
print("k1=-0.4 on [0, 1]:", bad["invalid"], bad["notes"][-1], bad["diag"])
kb = calculate("distort", {"model": "kb4", "k4": -0.01, "points": [[1, 0, 1], [0, 0, 1]], "theta_max_deg": 60})
print("KB4:", kb["v"]["points_distorted"], kb["v"]["radial_monotonic"])
print(calculate("undistort", {})["notes"][-1])
```

출력:

```text
Brown k1=-0.1: [[0.4875, 0], [0.2925, 0.39]] True
D% at r_u = 0, 0.5, 1.0: [None, -2.5, -10.0] ['W_MODEL_IDEAL', 'I_DISTORTION_DEF_RADIAL', 'I_PCT_UNDEFINED_AT_CENTER']
k1=-0.4 on [0, 1]: ['r_max'] ['err', 'E_DISTORTION_NONMONOTONIC', 'r_max'] {'r_u_monotonic_limit': 0.9128709291752768}
KB4: [[0.7842610365002678, 0], [0, 0]] True
['err', 'E_UNSUPPORTED_ENTRY', 'entry']
```

$r_u=0.5$에서 $-2.5$ %(배럴)이고, 중심에서는 N/A입니다. $k_1=-0.4$인 경우는 $[0,1]$에서 거부되며, 진단 정보로 한계 0.9129를 보고합니다. 방향 $(1,0,1)$은 45°($\pi/4=0.7854$ rad)이며, $k_4=-0.01$이 이를 0.78426으로 약간 줄입니다. undistort 항목은 없습니다.

## 계산기 {#calculator}

Tool E는 Brown–Conrady(k1, k2, k3, p1, p2) 및 Kannala–Brandt(k1..k4) **순방향** 모델을 점, 방사 곡선, 그리드에 대해 계산합니다. 선언된 영역 밖의 점은 그리지 않으며, 곡선은 null 값에서 끊깁니다. 단조성 검사는 방사 맵에 대한 진단일 뿐 가역성의 증명이 아닙니다. 역함수는 없습니다.

<div class="timing-calc optics-calc" data-optics-calculator="distortion" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 8. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| $(c_x,c_y)$를 영상 중심이나 렌즈 중심으로 취급함 | 광축이 영상과 만나는 위치이며, 캘리브레이션으로 측정합니다 |
| 규약 없이 $c_x$를 $s$배 함 | 실제 리샘플링에 맞춰 반픽셀 또는 원점(또는 $u_0$)을 선택합니다 |
| 크롭과 리사이즈의 순서를 바꿈 | 오프셋의 좌표계가 다르므로 결과가 달라집니다 |
| 중심에서 왜곡을 0 %로 보고함 | 정의되지 않습니다(0/0) |
| "방사 방향 단조이므로 가역이다" | 접선 항이 2차원 맵을 되접을 수 있습니다 |
| 넓은 화각의 어안 렌즈에 (1.26)을 피팅함 | 어안 모델을 사용합니다 |
| 광각에서의 늘어남을 "왜곡"이라고 부름 | 그것은 원근이며, 왜곡이 없는 렌즈에서도 나타납니다 |

## 참고 문헌

- [S2-01] OpenCV, *Camera Calibration and 3D Reconstruction*(픽셀 규약, 계수 순서, 내부 파라미터).
- [S2-02] OpenCV, *Fisheye camera model*.
- [S2-03] Z. Zhang, IEEE TPAMI 2000(서지 정보만).
- [S2-04] J. Kannala, S. S. Brandt, IEEE TPAMI 2006(§II).
- [S2-05] D. C. Brown, "Decentering Distortion of Lenses", 1966(서지 정보만).
- [S2-08] OpenCV Python 튜토리얼 *Camera Calibration*.
- [S3-06] Edmund Optics, *Distortion*(백분율 정의; 콧수염형 왜곡; 초점 의존성; 시차).
- [S4-04] P. Bourke, *Fisheye types*(2차 자료).

---

[← 이전: 01.8 수차와 미광](08_Aberrations_and_Stray_Light.md) | [목차](README.md) | [다음: 01.10 CRA, 상대 조도, 비네팅과 컬러 쉐이딩 →](10_CRA_Relative_Illumination_Shading.md)
