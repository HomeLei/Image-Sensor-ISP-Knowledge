[English](../../en/04_Sensor_Noise/05_FPN_DSNU_PRNU.md) | [简体中文](../../zh-CN/04_Sensor_Noise/05_FPN_DSNU_PRNU.md) | **한국어**

# 04.5 FPN, DSNU, PRNU

시간 노이즈는 프레임마다 바뀌지만 고정 패턴 노이즈(FPN)는 바뀌지 않습니다. 모든 픽셀은 저마다 다크 오프셋과 감도를 가지며, 로우와 컬럼은 리드아웃 회로를 통해 오프셋을 공유할 수 있습니다. 이 페이지에서는 EMVA 1288이 측정하는 방식대로 암신호 불균일성(DSNU)과 광응답 불균일성(PRNU)을 정의하고, 평균 영상에 남은 시간 노이즈가 이들을 어떻게 편향시키는지 보이며, EMVA 식 (44)의 로우/컬럼/픽셀 분해를 설명합니다. 여기에는 이 분해가 2원 ANOVA 추정량이 아닌 이유와 그 성분이 음수가 될 수 있는 이유도 포함됩니다.

> **학습 목표**
>
> - 공간 분산 $s^2$(고정 패턴)을 시간 분산 $\sigma^2$와 분리하고, $L$프레임 평균에서 시간 잔차를 보정합니다.
> - EMVA의 정확해로 로우, 컬럼, 픽셀 성분을 계산하고, 그것이 특이(singular)해지는 경우를 압니다.
> - 음수 성분을 올바르게 해석합니다. 이는 부호를 가진 유한 표본 추정값이지, 음의 물리적 분산이 아닙니다.
> - PRNU 흐름 A(공간 분산 차감)와 흐름 B(픽셀별 다크 템플릿)를 구별하고, DSNU를 두 번 빼지 않습니다.

## 1. 고정 패턴의 발생 원인

| 패턴 | 전형적인 원인(개념) | 나타나는 영역 | 비례 요인 |
|---|---|---|---|
| 픽셀 DSNU | 픽셀별 암전류와 오프셋 차이 | 다크 프레임 | 암전류 성분은 노출 시간과 온도 |
| 로우 / 컬럼 오프셋 | 공유 로우 드라이버, 컬럼 증폭기, 컬럼 ADC | 다크 및 밝은 프레임 | 대부분 일정. 게인과 모드에 따라 바뀔 수 있음 |
| PRNU | 양자 효율, 마이크로렌즈와 필 팩터, 변환 게인의 차이 | 다크 차감 후 밝은 프레임 | 순신호에 비례 |
| 결함 픽셀 | 핫, 데드, 스턱 픽셀 | 둘 다 | 디바이스에 따라 다름 |
| RTS 픽셀 | 픽셀을 이산 레벨 사이에서 전환시키는 트랩 | 시간적이지만 픽셀 고유 | 이 장에서 모델링하지 않음 |

표의 원인은 일반적인 메커니즘이며 특정 센서에 대한 서술이 아닙니다. EMVA 1288 Release 4.0 Linear [R1]은 암전류의 불균일성(DCNU)이나 풀 웰의 불균일성을 범위에 포함하지 않습니다(§4, p.13). 이 장은 노출에 따른 DSNU 증가를 엔지니어링 지표로만 보고합니다(04.4).

고정 패턴 노이즈는 공간적이며, 영상 전체에 걸쳐 측정하고 기호 $s^2$를 씁니다. 시간 노이즈는 시간 방향으로 측정하며 기호 $\sigma^2$를 씁니다(04.1). 단일 프레임에서는 둘이 더해지므로(EMVA 식 (17)), 단일 프레임 분산은 PTC 양이 아닙니다(04.7).

## 2. 평균 영상의 공간 분산

$L$개 프레임을 평균하여 $\langle y\rangle[m][n]$($M$개 로우, $N$개 컬럼, 평균 $\mu_y$)을 얻습니다. 공간 분산은 $MN$으로 나누는 모집단 모멘트입니다(EMVA §4.2, 식 (33)–(35)).

$$
s^2_{y.\text{measured}}=\frac{1}{MN}\sum_{m=0}^{M-1}\sum_{n=0}^{N-1}\big(\langle y\rangle[m][n]-\mu_y\big)^2
\tag{4.18}
$$

평균 영상에는 여전히 분산 $\sigma_y^2/L$의 시간 노이즈가 들어 있습니다. EMVA 식 (36)은 이를 제거합니다.

$$
s^2_{y.\text{stack}}=s^2_{y.\text{measured}}-\sigma_y^2/L
\tag{4.19}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $\langle y\rangle$ | $L$개 프레임의 픽셀별 평균 | DN |
| $\sigma_y^2$ | 한 프레임의 시간 분산(04.7) | DN² |
| $L$ | 평균한 프레임 수 | 1 |

조건: 프레임이 독립이고, 시간 노이즈가 공간적으로 백색이며, 보정을 분산과 **같은 필터 영역에서** 수행해야 합니다. EMVA 하이패스 필터를 거친 뒤에는 백색 노이즈 잔차에 1보다 작은 계수가 곱해집니다(04.10). 거기에 전 대역의 $\sigma_y^2/L$을 적용하면 과보정됩니다. EMVA는 §4.2의 분산 외의 불균일성 양을 보통 $L=100$–500인 평균 영상에서 계산합니다(§8, p.29). 프레임이 두 개뿐이면 대신 부호를 가진 2프레임 공분산 (4.33)을 사용합니다(04.7).

**예제(이론, 이 장의 C-1 픽스처).** $\sigma^2_{y.50}=504$ DN²인 50 % 밝기 스택 $L=100$ 프레임은 $s^2_{y.\text{measured}}=109.04$ DN²를 줍니다. (4.19)는 5.04 DN²를 빼서 104 DN²를 반환합니다.

## 3. 로우, 컬럼, 픽셀 성분

### 3.1 EMVA 모멘트 방정식

$\mu_y[n]$을 컬럼 평균($M$개 로우에 대한 평균), $\mu_y[m]$을 로우 평균($N$개 컬럼에 대한 평균)이라고 합니다. EMVA 식 (38)–(41)은 이들의 공간 분산 $s^2_{y.\text{cav}}$와 $s^2_{y.\text{rav}}$를 제수 $N$과 $M$으로 정의하며, 둘 다 같은 전체 평균 $\mu_y$를 중심으로 합니다. 컬럼 평균에는 여전히 픽셀 분산의 $1/M$이, 로우 평균에는 $1/N$이 들어 있으므로, 전체 $S=s^2_y$, 컬럼 평균 모멘트 $C=s^2_{y.\text{cav}}$, 로우 평균 모멘트 $R=s^2_{y.\text{rav}}$(시간 잔차는 이미 제거)로 쓰면 식 (37)과 (42)는 다음 연립 일차 방정식이 됩니다.

$$
S=s^2_\text{row}+s^2_\text{col}+s^2_\text{pixel},\qquad
C=s^2_\text{col}+\frac{s^2_\text{pixel}}{M},\qquad
R=s^2_\text{row}+\frac{s^2_\text{pixel}}{N}
$$

그 정확해가 EMVA 식 (44)입니다(p.15).

$$
s^2_\text{pixel}=\frac{MN}{MN-M-N}\,\big(S-C-R\big),\qquad
s^2_\text{col}=C-\frac{s^2_\text{pixel}}{M},\qquad
s^2_\text{row}=R-\frac{s^2_\text{pixel}}{N}
\tag{4.20}
$$

EMVA는 이 정확해를 요구하며, 식 (45)는 대형 배열에 대한 근사일 뿐입니다. 도구는 (4.20)을 사용합니다.

| 경우 | 결과 |
|---|---|
| $M=N=2$ | $MN-M-N=0$: 연립 방정식이 특이하므로 성분은 N/A, 전체 값은 유지 |
| 로우 하나 또는 컬럼 하나 | 세 성분을 따로 식별할 수 없음. N/A |
| 결함 마스크가 균형 잡힌 직사각형을 깨뜨림 | 전체 $S$만 보고. 로우, 컬럼, 픽셀은 N/A |
| 어떤 성분이 $<0$ | 부호를 유지하고 경고 `W_NEGATIVE_COMPONENT`. 그 제곱근(e⁻ 단위 DSNU)은 N/A |

### 3.2 정확해는 ANOVA 추정량이 아니다

2원 배치의 상호작용 제곱합은 다음과 같습니다.

$$
\begin{aligned}\mathrm{SS}_\text{int}&=\sum_{m,n}(y-\mu_y[m]-\mu_y[n]+\mu_y)^2\\&=MN\,(S-C-R)\end{aligned}
$$

두 추정량은 이를 서로 다르게 나눕니다.

| 추정량 | 픽셀 성분 | 성질 |
|---|---|---|
| EMVA 식 (44) | $\mathrm{SS}_\text{int}/(MN-M-N)$ | 모집단 모멘트 방정식의 정확한 선형 해 |
| 균형 2원 ANOVA, 잔차 평균 제곱 | $\mathrm{SS}_\text{int}/\big((M-1)(N-1)\big)$ | 백색 노이즈에 대해 불편 |

분모는 정확히 1만큼 다릅니다. $(M-1)(N-1)=MN-M-N+1$. 따라서 분산이 1인 백색 노이즈 영상에서 기댓값은 다음과 같습니다(이론).

$$
E\big[s^2_\text{pixel}\big]=\frac{(M-1)(N-1)}{MN-M-N},\qquad E[\text{ANOVA}]=1 .
$$

2×3 데이터에서는 2, 4×4에서는 1.125, 64×64에서는 약 1.00025입니다. "정확해"와 "유한 표본에서 불편"은 서로 다른 성질입니다. 이 장은 표준이 식 (44)를 규정하므로 EMVA를 따릅니다. 차이는 작은 배열에서만 의미가 있습니다.

### 3.3 계산 예제와 음수 성분

2×3 영상 $\begin{bmatrix}2&1&3\\2&5&5\end{bmatrix}$(픽스처 D-5)의 경우: 평균 3, 편차 제곱합 14, $S=7/3$. 로우 평균 2와 4, $R=1$. 컬럼 평균 2, 3, 4, $C=2/3$. 그러면 $S-C-R=2/3$, $MN-M-N=1$이고, (4.20)은 다음을 줍니다.

| 전체 | 로우 | 컬럼 | 픽셀 |
|---|---|---|---|
| 7/3 | −1/3 | −4/3 | 4 |

$\mathrm{SS}_\text{int}=4$입니다. ANOVA는 잔차 평균 제곱 2를, 식 (44)는 4를 보고합니다. 로우와 컬럼 성분이 음수라는 것이 분산이 음수라는 뜻은 아닙니다. 이들은 유한 표본 모멘트 추정값입니다. 로우나 컬럼이 적으면 픽셀 항이 크고 불확실하며, $s^2_\text{pixel}/M$과 $s^2_\text{pixel}/N$을 빼는 과정에서 지나치게 뺄 수 있습니다. 순수 백색 노이즈에서도 2×3 배열의 로우와 컬럼 성분 기댓값은 음수입니다(−1/2과 −2/3). 도구는 부호를 유지하고, 절대 0으로 클리핑하지 않으며, 제곱근은 N/A로 보고합니다.

```python
import numpy as np
from sensor_noise.dark_calibration import spatial_components

d5 = np.array([[2, 1, 3], [2, 5, 5]], dtype=float)
print("Eq. (44) total, row, column, pixel:", [round(c, 6) for c in spatial_components(d5)])
inter = d5 - d5.mean(axis=1, keepdims=True) - d5.mean(axis=0) + d5.mean()
print("interaction sum of squares:", (inter**2).sum(), "-> ANOVA residual mean square:", (inter**2).sum() / 2)
print("2x2 components:", spatial_components(np.array([[1.0, 2.0], [3.0, 5.0]]))[1:])

rng = np.random.Generator(np.random.PCG64(912))
for m, n in [(2, 3), (4, 4)]:
    est = np.array([spatial_components(rng.standard_normal((m, n))) for _ in range(20000)])
    ss = est[:, 3] * (m * n - m - n)                  # interaction sum of squares
    print(f"{m}x{n} white noise: mean Eq. (44) pixel {est[:, 3].mean():.2f} "
          f"(theory {(m-1)*(n-1)/(m*n-m-n):.3f}), mean ANOVA {(ss / ((m-1)*(n-1))).mean():.2f}")
```

출력:

```text
Eq. (44) total, row, column, pixel: [2.333333, -0.333333, -1.333333, 4.0]
interaction sum of squares: 4.0 -> ANOVA residual mean square: 2.0
2x2 components: (None, None, None)
2x3 white noise: mean Eq. (44) pixel 1.99 (theory 2.000), mean ANOVA 1.00
4x4 white noise: mean Eq. (44) pixel 1.13 (theory 1.125), mean ANOVA 1.00
```

몬테카를로 줄은 시뮬레이션입니다(크기당 20 000회 추출). 구현을 해석적 기댓값과 대조하는 것이며, 하드웨어 근거가 아닙니다.

### 3.4 성분에 포함된 시간 잔차

EMVA는 세 모멘트에서 시간 잔차를 각각 $\sigma^2/L$, $\sigma^2/(LM)$, $\sigma^2/(LN)$으로 제거합니다. 다크 도구는 대신 같은 영역에서 데이터로부터 이 잔차를 추정합니다. 쌍에서는 반차분 영상으로, 스택에서는 프레임별 편차를 $L-1$로 나눈 값으로 추정합니다. (4.20)이 선형이므로 백색 노이즈에서 둘의 기댓값은 같습니다. 이는 엔지니어링 대체 방법이며 EMVA 완전 적합을 주장하지 않습니다.

![그림 4-8. 로우, 컬럼, 픽셀 성분](../../../assets/04_Sensor_Noise/fig4-8_row_column_pixel.svg)

*그림 4-8. 시뮬레이션: 로우(σ = 1.0 DN), 컬럼(σ = 0.7 DN), 픽셀(σ = 1.5 DN) 성분으로 만든 합성 64 × 64 다크 패턴, 세 맵, 그리고 실제로 추출된 분산 옆에 나란히 둔 식 (44) 추정값. `examples/python/sensor_noise_figures.py`로 생성.*

**예제(시뮬레이션).** 16프레임, 64×64 다크 스택이며, 로우 오프셋 분산 0.25 DN², 컬럼 오프셋 1 DN², 픽셀 오프셋 2.25 DN², 시간 노이즈 2 DN을 갖고 정수 코드로 반올림됩니다.

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(4))
L, M, N = 16, 64, 64
row = rng.normal(0, 0.5, (M, 1))            # row offsets, variance 0.25 DN^2
col = rng.normal(0, 1.0, (1, N))            # column offsets, variance 1 DN^2
pix = rng.normal(0, 1.5, (M, N))            # pixel offsets, variance 2.25 DN^2
frames = np.rint(64 + row + col + pix + rng.normal(0, 2.0, (L, M, N))).astype(np.uint16)

v = calibrate_dark(frames, white_level=4095, K_dn_per_e=0.5)["v"]
print("temporal dark variance [DN^2]:", round(v["var_dark_dn2_at_t"], 3))
print("spatial total [DN^2]:", round(v["spatial_variance_dn2"], 3))
print("components [DN^2]:", {k: round(float(x), 3) for k, x in v["spatial_components_dn2"].items()})
print("pattern actually drawn:", round(row.var(), 3), round(col.var(), 3), round(pix.var(), 3))
print("DSNU total/row/col/pixel [e-]:", [round(v[k], 3) for k in ("dsnu_e", "dsnu_row_e", "dsnu_col_e", "dsnu_pixel_e")])
```

```text
temporal dark variance [DN^2]: 4.084
spatial total [DN^2]: 3.491
components [DN^2]: {'row': 0.229, 'column': 1.039, 'pixel': 2.223}
pattern actually drawn: 0.236 1.072 2.221
DSNU total/row/col/pixel [e-]: [3.737, 0.958, 2.038, 2.982]
```

추정값은 공칭 분산이 아니라 실제로 추출된 패턴을 따릅니다. 유한한 패턴은 하나의 표본이기 때문입니다. 시간 분산은 $4+1/12$ DN²(가우시안 노이즈와 반올림)에 가깝습니다. `calibrate_dark`의 DSNU 값은 전 대역 값입니다. 이 도구는 EMVA 하이패스 필터를 적용하지 않으므로, 이 값들은 엔지니어링 값이며 $\mathrm{DSNU}_{1288}$이 아닙니다.

## 4. EMVA가 정의하는 DSNU와 PRNU

EMVA §8.3(식 (66), (67), p.30)은 둘 다 하이패스 필터링한 평균 영상에서 정의합니다(7×7 박스, 다음 11×11 박스, 다음 3×3 이항 필터를 적용한 결과를 영상에서 뺌, §8.1).

$$
\mathrm{DSNU}_{1288}=\frac{s_{y.\text{dark}}}{K}\ [\text{e}^-]
\tag{4.21}
$$

$$
\mathrm{PRNU}_{1288}=\frac{\sqrt{s^2_{y.50}-s^2_{y.\text{dark}}}}{\mu_{y.50}-\mu_{y.\text{dark}}}\ [\%]
\tag{4.22}
$$

또한 PRNU가 신호에 의존하지 않는 선형 센서에서는 공간 분산이 순신호의 제곱에 비례해 증가합니다(EMVA §8.5, 식 (68)).

$$
s_y^2=s^2_{y.\text{dark}}+\mathrm{PRNU}_{1288}^2\,(\mu_y-\mu_{y.\text{dark}})^2
\tag{4.23}
$$

샷 노이즈는 신호에 선형으로, PRNU는 제곱으로 증가하므로 높은 신호에서는 PRNU가 단일 프레임 노이즈를 지배합니다. PRNU = 1 %이면 둘은 $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻에서 같아집니다(이론, 04.6).

**예제(이론, C-1).** 보정된 공간 분산 $s^2_{y.50}=104$ DN², $s^2_{y.\text{dark}}=4$ DN², 순신호 1000 DN, $K=0.5$ DN/e⁻:

```python
from math import sqrt
from sensor_noise.temporal_statistics import stack_correct

s2_light = stack_correct(109.04, 504, 100)["v"]["corrected"]   # Eq. (4.19): 109.04 - 504/100
s2_dark = 4.0
print("corrected light spatial variance [DN^2]:", round(s2_light, 6))
print("PRNU1288 [%]:", round(100 * sqrt(s2_light - s2_dark) / 1000, 6))
print("DSNU1288 [e-]:", sqrt(s2_dark) / 0.5)
```

```text
corrected light spatial variance [DN^2]: 104.0
PRNU1288 [%]: 1.0
DSNU1288 [e-]: 4.0
```

하이패스 필터는 조명 불균일을 제거하지만, 실제 저주파 PRNU와 렌즈 셰이딩도 함께 제거합니다. 보정용 플랫 필드 게인 맵은 모든 주파수를 유지합니다(04.10). 두 값은 따로 보고합니다.

## 5. 두 가지 PRNU 흐름과 이중 차감 함정

![그림 4-9. PRNU 흐름 A와 B](../../../assets/04_Sensor_Noise/fig4-9_prnu_paths.svg)

*그림 4-9. 개념: PRNU 흐름 A(플랫 평균과 다크 평균을 각각 하이패스하고 각자의 시간 잔차 $c_R(H)\,\sigma^2/L$로 보정한 뒤 다크 공간 분산을 한 번 차감) vs 흐름 B(픽셀별로 $G=\bar F-\bar D$, 잔차 $c_R(H)(\sigma_B^2/L_B+\sigma_D^2/L_D)$ 차감, 추가 DSNU 차감 없음). $c_R(H)$는 유한 ROI 계수(04.10 §3)이며 단일 점 계수 $h$가 아닙니다. `examples/python/sensor_noise_figures.py`로 생성.*

- **흐름 A**(EMVA 식 (67) 경로): 플랫 스택과 다크 스택을 따로 평균하고, 둘 다 필터링하고, 각각 자신의 시간 잔차를 보정한 뒤, 다크 공간 분산을 **한 번** 뺍니다. 그 물리적 해석은 PRNU 패턴과 DSNU 패턴이 무상관이라고 가정합니다.
- **흐름 B**(이 프로젝트의 엔지니어링 방법이며 EMVA가 아님): 정합된 마스터 다크를 픽셀별로 뺍니다, $G=\bar F-\bar D$. DSNU는 이미 $G$에서 사라졌고, 두 스택의 시간 잔차 $\sigma_B^2/L_B+\sigma_D^2/L_D$만 남습니다. DSNU 분산을 다시 빼는 것은 잘못입니다.

| 경로(이상화된 대수 픽스처, 이론) | 측정 공간 분산 [DN²] | 차감량 [DN²] | PRNU |
|---|---|---|---|
| A: 플랫 / 다크 | 109.04 / 4.25 | 5.04 / 0.25, 그다음 플랫 − 다크 | 1 % |
| B: 차분 영상 | 105.29 | 5.04 + 0.25 | 1 % |
| B, DSNU를 다시 차감(오류) | 105.29 | 5.04 + 0.25 + 4 | 0.9798 % |

이 픽스처는 시간 잔차를 직접 주지만, 실제 유한 ROI에서는 잔차에 중심화 계수 $c_R(H)$가 붙으며, 라이트 스택과 다크 스택 각각에 대해 백색 노이즈 조건이 확인되지 않으면 보정된 값은 N/A입니다(04.10). 두 흐름은 패턴이 무상관일 때만 같은 기댓값을 가집니다. 출력 이름도 다르며(`prnu_emva_flow_a`, `prnu_template_flow_b_*`), 섞어서는 안 됩니다.

## 6. 결함 픽셀과 RTS

EMVA는 보편적인 결함 임계값을 정하지 않습니다. 평균 다크 영상과 평균 밝은 영상의 로그 히스토그램과 누적 히스토그램으로 결함을 기술하고, 임계값은 애플리케이션에 맡깁니다(§4.4, p.15, §8.8) [R1].

이 장에서 사용하는 프로젝트 규칙:

1. 결함 마스크는 분석 대상 프레임이 아니라 **독립적인 학습 스택**에서 만듭니다.
2. 모든 노출 시간에 **같은 마스크**를 적용합니다. 포화된다는 이유로 노출마다 픽셀을 제거하면 픽셀 모집단이 바뀝니다. 픽스처 D-10(기울기 30과 300 DN/s, 두 번째 그룹은 장노출에서 클리핑)에서 노출별 제거는 $480/7\approx68.6$ DN/s를, 고정 마스크는 30 DN/s를 줍니다.
3. 통계량은 마스크 적용 전후를 함께 보고하며, 픽셀을 말없이 제거하지 않습니다.

다크 도구는 강건한 임계값(기본값: 중앙값 + 강건 퍼짐 5배)으로 핫 픽셀 후보를 표시합니다. 04.9 §6을 참조하십시오. 랜덤 텔레그래프 신호(RTS) 픽셀은 시간에 따라 이산 레벨 사이를 전환합니다. 이는 04.3의 가우시안 리드 노이즈 모델에 속하지 않으며, 이 장의 도구는 이를 모델링하지도 검출하지도 않습니다.

## 7. 흔한 실수

| 실수 | 결과 | 해결 |
|---|---|---|
| $L$프레임 평균의 공간 분산에 (4.19)를 적용하지 않음 | DSNU와 PRNU가 $\sigma^2/L$만큼 너무 큼 | 같은 필터 영역에서 시간 잔차를 뺍니다 |
| 분해에 식 (45)나 ANOVA 제수를 사용 | EMVA 해가 아니며, 작은 배열에서 크게 다름 | (4.20)을 사용합니다 |
| 음수 성분을 0으로 클리핑 | 전체 값이 편향되고 불확도가 감춰짐 | 부호 있는 값을 유지하고, 제곱근은 N/A로 보고합니다 |
| 마스크가 적용된(불균형) 영상을 분해 | 성분에 근거가 없음 | 전체 값만 보고합니다 |
| 픽셀별 다크 차감(흐름 B) 후 DSNU를 뺌 | PRNU가 너무 낮음 | 시간 잔차만 뺍니다 |
| 전 대역 DSNU를 $\mathrm{DSNU}_{1288}$과 비교 | 서로 다른 양 | 모든 값에 필터 영역을 명시합니다 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 사용: §4.2–§4.4(식 (33)–(45)), §8.1–§8.5 및 §8.8(식 (66)–(68)). 읽은 본문에는 하이패스 필터의 경계 처리가 규정되어 있지 않으며, 여기서 사용한 가장자리 크롭은 프로젝트 규칙입니다.

이 페이지를 위해 측정한 하드웨어는 없습니다. 모든 수치는 이론 또는 시뮬레이션입니다.

---

[← 이전: 04.4 다크 신호와 암전류](04_Dark_Signal_and_Dark_Current.md) | [04 센서 노이즈](README.md) | [다음: 04.6 포아송-가우시안 모델 →](06_Poisson_Gaussian_Model.md)
