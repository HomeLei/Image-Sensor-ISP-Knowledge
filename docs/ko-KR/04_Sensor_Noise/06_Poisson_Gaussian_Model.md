[English](../../en/04_Sensor_Noise/06_Poisson_Gaussian_Model.md) | [简体中文](../../zh-CN/04_Sensor_Noise/06_Poisson_Gaussian_Model.md) | **한국어**

# 04.6 포아송-가우시안 모델

샷 노이즈(04.2)는 포아송이며 신호와 함께 증가하고, 리드 노이즈와 양자화 노이즈(04.3)는 신호에 의존하지 않습니다. 이 둘을 합치면 PTC 피팅(04.7, 04.11)이 측정하고 RAW 노이즈 합성(04.13)이 사용하는 2파라미터 모델 $\operatorname{Var}(y\mid x)=ax+b$가 됩니다. 이 페이지에서는 모델을 제시하고, $a$와 $b$에 무엇이 들어 있는지, 어떤 블랙 레벨 규약이 $x$를 정의하는지, 그리고 블랙 레벨 오차, 정규화, 스케일링, 평균, 클리핑이 파라미터를 어떻게 바꾸는지 설명합니다.

> **학습 목표**
>
> - DN 영역에서 생성 모델을 쓰고, $a=K$와 $b$의 구성 요소를 식별합니다.
> - 블랙 레벨 규약(A: 정합된 다크 프레임, B: 노출 0 페디스털)을 선택하고 기록합니다.
> - 블랙 레벨 오차, 정규화, 결정적 게인, 평균 또는 합산 후의 $a$와 $b$를 예측합니다.
> - 아핀 법칙이 적용되지 않는 경우를 알아봅니다: 무작위 스케일, 상관된 프레임, 선형 필터, 클리핑.

## 1. 생성 모델

하나의 베이어 채널과 하나의 설정(게인, 변환 게인 모드, 비트 심도)에 대해, 블랙 레벨을 제거한 상태($y$는 DN, 음수 값 유지)에서 다음과 같습니다.

$$
y=K\,(n_e+n_\text{th})+r+\epsilon_q,\qquad
n_e\sim\mathrm{Poisson}(\mu_e),\ n_\text{th}\sim\mathrm{Poisson}(\mu_It),\ r\sim\mathcal N(0,K^2\sigma_{d.0}^2)
\tag{4.24}
$$

모든 항은 서로 독립입니다. 분산은 더해지고 포아송 분산은 평균과 같으므로, $x=E[y]$(아래 규약 A)로 두면 다음과 같습니다.

$$
\operatorname{Var}(y\mid x)=a\,x+b
\tag{4.25}
$$

$$
a=K\ [\text{DN}],\qquad
b=K^2\big(\sigma_{d.0}^2+\mu_It\big)+\sigma_q^2\ [\text{DN}^2]
\tag{4.26}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $K$ | 전체 시스템 게인(04.8) | DN/e⁻ |
| $\mu_e$ | 광전자의 평균 개수 | e⁻ |
| $\mu_It$ | 노출 $t$에서 암전류 전자의 평균 개수(04.4) | e⁻ |
| $\sigma_{d.0}$ | 리드 노이즈, 입력 환산, $t\to0$ | e⁻ |
| $\sigma_q^2$ | 양자화 분산, 고유 스텝 $\Delta$에 대해 $\Delta^2/12$(04.3) | DN² |

기울기의 단위는 DN²/DN = DN입니다. 평균 $\mu_e$개의 전자는 $K\mu_e$ DN으로, 그 포아송 분산은 $K^2\mu_e=K\cdot(K\mu_e)$ DN²로 나타나므로 기울기는 $K$와 같습니다. EMVA 표기로 (4.25)는 식 (15)입니다 [R1]. Foi 등은 같은 구조를 $z=y+\sigma(y)\xi$, $\sigma^2(y)=ay+b$로 씁니다(§II, 식 (1)–(3)) [R4].

조건: 선형 응답, 하나의 설정, 클리핑 없음, 공간 처리(디모자이크, 노이즈 제거, 샤프닝) 없음, 각 베이어 위치를 따로 피팅(EMVA §6.6, p.24). 이 모델은 시간 모델입니다. PRNU, 로우 노이즈 상관, RTS, 비가우시안 꼬리는 포함하지 않습니다.

## 2. 두 가지 블랙 레벨 규약

$x$는 항상 "RAW 빼기 RAW"(또는 순신호 빼기 순신호)입니다. 도구는 어떤 규약을 사용했는지 명시해야 합니다.

| 규약 | $x$ | $a$ | $b$ | 용도 |
|---|---|---|---|---|
| A: 다크 프레임 차감 | $E[y_\text{raw}]-E[y_\text{raw,dark}](t)$, **같은** 노출의 다크 프레임 | $K$ | $K^2(\sigma_{d.0}^2+\mu_It)+\sigma_q^2$, $t$에 따라 변함 | 고정 노출(PTC 흐름 A) |
| B: 페디스털 차감 | $E[y_\text{raw}]-\mathrm{BL}_0$, $\mathrm{BL}_0$ = 노출 0 다크 평균(`pedestal_t0_dn`) | $K$ | $K^2\sigma_{d.0}^2+\sigma_q^2$, $t$와 무관 | 암전류 전자를 $x$에 포함 |

규약 B는 포아송 암전류와, 차감하는 레벨이 실제로 노출 0의 다크 평균일 것을 필요로 합니다. 암전류 보상이나 옵티컬 블랙 클램프가 있으면 성립하지 않습니다(EMVA §3.1, p.12). 이미 블랙 레벨이 보정된 $y$에서 RAW 다크 평균을 빼서는 안 됩니다. 블랙 레벨이 두 번 제거됩니다.

## 3. 노이즈 영역과 교차점

04.5의 고정 패턴을 (4.25)에 더하면 단일 프레임 분산 $V(x)=b+ax+s^2_{y.\text{dark}}+\mathrm{PRNU}^2x^2$이 됩니다.

| 영역 | 지배 항 | 표준편차의 로그-로그 기울기 |
|---|---|---|
| 암부 | $b$(리드 + 양자화) | 0 |
| 중간 톤 | $ax$(샷 노이즈) | 1/2 |
| 하이라이트 | $\mathrm{PRNU}^2x^2$ | 1 |
| 클리핑 | 절단된 분포 | 분산 감소 |

리드 노이즈는 $x=b/a$에서 샷 노이즈와 같아지고, 샷 노이즈는 $x=a/\mathrm{PRNU}^2$, 즉 $\mu_e=1/\mathrm{PRNU}^2$ 전자에서 PRNU와 같아집니다.

![그림 4-4. 신호에 따른 노이즈](../../../assets/04_Sensor_Noise/fig4-4_noise_vs_signal.svg)

*그림 4-4. 이론: 전자 단위 신호에 따른 노이즈의 로그–로그 그래프: 리드/다크 플로어, 샷 노이즈 $\propto\sqrt{\mu}$, PRNU $\propto\mu$, 전체, 포화. K = 0.5 DN/e⁻, σ_d = 2 e⁻, PRNU 1 %, μe.sat = 10 000 e⁻. `examples/python/sensor_noise_figures.py`로 생성.*

**예제(이론).** $K=0.5$ DN/e⁻, $\sigma_d=2$ e⁻, DSNU 1 e⁻, PRNU 1 %, 포화 10 000 e⁻를 $x=0$, 50, 1000, 6000 DN에서 계산합니다.

```python
from sensor_noise.noise_model import noise_model

r = noise_model(0.5, 2.0, 10000, [0, 50, 1000, 6000], dsnu_e=1.0, prnu=0.01)
v = r["v"]
print("a [DN] =", v["a_dn"], " b [DN^2] =", round(v["b_dn2"], 6))
print("temporal [DN^2]:", [None if t is None else round(t, 4) for t in v["var_temporal_dn2"]])
print("spatial  [DN^2]:", v["var_spatial_dn2"])
print("log-log slope :", [None if s is None else round(s, 4) for s in v["slope_loglog"]])
print("read = shot at x =", round(v["x_read_eq_shot_dn"], 4), "DN; shot = PRNU at x =", v["x_shot_eq_prnu_dn"], "DN")
print(r["notes"])
```

```text
a [DN] = 0.5  b [DN^2] = 1.083333
temporal [DN^2]: [1.0833, 26.0833, 501.0833, None]
spatial  [DN^2]: [0.25, 0.5, 100.25, None]
log-log slope : [0.0, 0.4792, 0.4989, None]
read = shot at x = 2.1667 DN; shot = PRNU at x = 5000.0 DN
[['warn', 'W_SATURATED', 'x_dn[3]']]
```

$b=K^2\sigma_d^2+1/12=1+1/12$ DN²입니다. 6000 DN에서 신호는 12 000 e⁻로 포화를 넘으므로, 그 점의 모든 출력은 `W_SATURATED`와 함께 `null`입니다. 5000 DN의 교차점은 10 000 e⁻에 해당합니다.

![그림 4-6. 포아송-가우시안 분산 법칙](../../../assets/04_Sensor_Noise/fig4-6_poisson_gaussian.svg)

*그림 4-6. 시뮬레이션 + 이론: 직선 Var(y|x) = ax + b와 합성 데이터의 구간별 표본 분산, 95 % 밴드. `examples/python/sensor_noise_figures.py`로 생성.*

## 4. 블랙 레벨 오차

차감한 블랙 레벨이 $\widehat{\mathrm{BL}}=\mathrm{BL}+\delta$이면 $x'=x-\delta$이고 다음과 같습니다.

$$
\operatorname{Var}(y\mid x')=a\,x'+(b+a\delta)\quad\Rightarrow\quad b'=b+a\delta
\tag{4.27}
$$

블랙 레벨을 너무 낮게 추정하면($\delta<0$) $b'$가 낮아지며 음수가 될 수도 있고, 너무 높게 추정하면 높아집니다. 음수 $b$는 음의 리드 노이즈 분산이 아니라 **진단 지표**(블랙 레벨, 오프셋 또는 피팅 범위)이며, 이때 모델은 $x'\ge-b'/a$에서만 의미가 있습니다. Foi 등은 페디스털 $p_0$를 통해 같은 결론에 이릅니다. 아날로그 게인 $\theta$에서 모델은 $y\ge\theta p_0$에 대해 사용됩니다(§II.A) [R4]. 합성 도구는 $b<0$을 거부합니다.

## 5. 정규화, 결정적 스케일링, 평균

$s=W-\mathrm{BL}$로 $[0,1]$에 정규화하면 다음과 같습니다.

$$
y_n=\frac{y}{s}\ \Rightarrow\ a_n=\frac{a}{s},\qquad b_n=\frac{b}{s^2}
\tag{4.28}
$$

$W-\mathrm{BL}$ 대신 $W$로 정규화하거나, 블랙 레벨을 빼기 전에 정규화하면 다른 수치가 나옵니다. $s$와 순서를 기록하십시오.

블랙 레벨 차감 후 클리핑이나 재양자화 없이 **결정적** 계수 $k>0$를 적용하면 다음과 같습니다.

$$
y'=ky:\qquad a'=k\,a,\qquad b'=k^2\,b
\tag{4.29}
$$

같은 $K$를 갖는 서로 독립인 $N$개 프레임에 대해서는 다음과 같습니다.

$$
\text{mean: } a'=\frac aN,\ b'=\frac bN;\qquad
\text{sum: } a'=a,\ b'=N\,b
\tag{4.30}
$$

| 연산 | $a$, $b$에 대한 영향 |
|---|---|
| 디지털 게인 $G_\text{d}$, HDR 단노출 비율 $r$(같은 게인) | $k=G_\text{d}$ 또는 $r$로 (4.29). 입력 환산 노이즈는 불변 |
| 노출 시간 | $a$가 아니라 $x$를 바꿈. 규약 A에서는 $b$가 암전류에 따라 바뀜 |
| 아날로그 게인 | $a\propto G_\text{a}$이지만 $b$는 $G_\text{a}^2$보다 느리게 증가(04.8) |
| 변환 게인 모드 | 새로운 $K$. $b$는 따로 캘리브레이션해야 함(04.8) |
| 보간, 선형 필터 $\mathbf y'=A\mathbf y$ | 공분산 $A\Sigma A^\top$. 인접 출력이 상관됨 |
| 무작위 또는 추정된 스케일 | (4.29)가 아님. 도구가 거부함(04.13) |
| 상관된 프레임(반복 프레임, 시간 노이즈 제거) | $b/N$이 아니라 $\operatorname{Var}(\bar y)=\mathbf 1^\top\Sigma_t\mathbf 1/N^2$ |

스케일된 결과를 다시 반올림하는 경우, 두 번째 반올림 오차가 독립이고 균일함을 보일 수 있을 때만 출력 DN² 단위로 $1/12$를 더합니다. 정수 게인은 값을 정수 격자 위에 남기므로 아무것도 더하지 않습니다(04.3). 클리핑 지점도 스케일됩니다. $k$를 적용한 뒤에는 $k(W-\mathrm{BL})$입니다.

**예제(이론).** $a=0.5$, $b=4$, 12비트 RAW, $\mathrm{BL}=256$, $W=4095$:

```python
from sensor_noise.exposure_normalization import normalize_exposure

v = normalize_exposure(0.5, 4.0, operation="bl_error", delta_dn=-10)
print("BL 10 DN too low: b' =", v["v"]["b_prime_dn2"], " zero variance at x' =", v["v"]["zero_var_x_dn"], v["notes"])
v = normalize_exposure(0.5, 4.0, operation="normalize_unit", bl_dn=256, white_level=4095)["v"]
print("normalized: a_n =", f"{v['a_prime_norm']:.6e}", " b_n =", f"{v['b_prime_norm2']:.6e}")
for k in (1, 4):
    v = normalize_exposure(0.5, 4.0, operation="digital_scale", k=k, x_eval_dn=1000)["v"]
    print(f"k={k}: a'={v['a_prime_dn']}, b'={v['b_prime_dn2']}, Var at x'=1000: {v['var_at_x_dn2']}, SNR {v['snr_at_x']:.4f}")
v = normalize_exposure(0.5, 4.0, operation="average_N", N=4, frames_independent=True)["v"]
print("average of 4 independent frames: a' =", v["a_prime_dn"], " b' =", v["b_prime_dn2"])
print("average without independence:", normalize_exposure(0.5, 4.0, operation="average_N", N=4)["notes"][1])
v = normalize_exposure(0.5, 4.0, operation="linear_combination", weights=[0.5, 0.5],
                       covariance=[[504, 504], [504, 504]])["v"]
print("mean of two identical frames at x=1000:", v["var_at_x_dn2"], "DN^2 (not 252)")
```

```text
BL 10 DN too low: b' = -1.0  zero variance at x' = 2.0 [['warn', 'W_NEGATIVE_B']]
normalized: a_n = 1.302423e-04  b_n = 2.714087e-07
k=1: a'=0.5, b'=4.0, Var at x'=1000: 504.0, SNR 44.5435
k=4: a'=2.0, b'=64.0, Var at x'=1000: 2064.0, SNR 22.0113
average of 4 independent frames: a' = 0.125  b' = 1.0
average without independence: ['err', 'E_RANGE', 'frames_independent']
mean of two identical frames at x=1000: 504.0 DN^2 (not 252)
```

단노출을 4배로 스케일하여 장노출의 밝기에 맞추면, 같은 출력 레벨에서 SNR이 절반이 됩니다(22.0 vs 44.5). 샷 노이즈가 지배적이면 SNR 비는 $\sqrt r$이고, 리드 노이즈가 지배적이면 $r$입니다. 평균 도구는 호출자가 프레임이 독립이라고 명시하지 않으면 $b$를 $N$으로 나누기를 거부합니다. 동일한 두 프레임을 평균하면 전체 분산이 그대로 유지됩니다. 노출 정규화와 그 함정은 04.13에서 이어집니다.

## 6. 블랙 레벨 차감 후 0에서의 클리핑

다크 신호 $y\sim\mathcal N(0,\sigma^2)$를 $\max(y,0)$으로 클리핑하면 **정류된(rectified)** 정규 분포가 됩니다. 모든 음수 값이 0이 되므로 확률 질량의 절반이 0에 놓입니다. 그 모멘트(이론)는 다음과 같습니다.

$$
E[\max(y,0)]=\frac{\sigma}{\sqrt{2\pi}}\approx0.398942\,\sigma,\qquad
\operatorname{Var}[\max(y,0)]=\sigma^2\Big(\frac12-\frac1{2\pi}\Big)\approx0.340845\,\sigma^2
\tag{4.31}
$$

이는 절단 정규 분포($y>0$만 남김)의 모멘트가 아닙니다. Foi 등은 정규화 영역에서 $\tilde z=\max(0,\min(z,1))$로 클리핑을 다루고(§IV, 식 (29)–(30)), 정류 분포의 밀도를 제시합니다(식 (31)) [R4].

```python
import numpy as np
from sensor_noise.noise_model import rectified_normal_moments

print(rectified_normal_moments(1.0)["v"])
y = np.random.Generator(np.random.PCG64(7)).normal(0.0, 1.0, 1_000_000)   # dark, BL already removed
clipped = np.maximum(y, 0.0)
print(round(clipped.mean(), 3), round(clipped.var(), 3), round(float(np.mean(clipped == 0)), 3))
```

```text
{'mean_dn': 0.3989422804014327, 'variance_dn2': 0.3408450569081046}
0.399 0.341 0.5
```

다크 평균은 올라가고 분산은 실제 값의 약 34 %로 떨어지므로, 클리핑된 데이터로 구한 PTC나 암노이즈 추정값은 두 좌표 모두에서 틀립니다. 이 장의 도구는 블랙 레벨 차감 후에도 항상 음수 값을 유지합니다. 블랙 레벨에 코드가 쌓이는 현상은 경고 `W_ZERO_PILEUP`만 발생시킵니다. 정당한 양자화와 작은 블랙 레벨도 이를 만들기 때문에, 그것만으로 클리핑을 증명할 수 없습니다(04.9 §5).

![그림 4-11. 양자화와 클리핑](../../../assets/04_Sensor_Noise/fig4-11_quantization_clipping.svg)

*그림 4-11. 이론. (a) $\sigma$ = 0.1, 0.3, 0.5, 1 DN인 가우시안 노이즈에서 평균의 코드 위상에 따른 반올림 코드의 정확한 분산(점선: $\sigma^2+\Delta^2/12$). (b) $\sigma$ = 2 DN, 평균 0일 때 블랙 레벨 차감 후 0에서의 클리핑: 질량의 절반이 0에 쌓이고, 평균은 0.80 DN, 분산은 4 DN²가 아니라 1.36 DN²가 됩니다 (4.31). `examples/python/sensor_noise_figures.py`로 생성.*

## 7. 대화형 계산기

아래 계산기는 주어진 $K$, $\sigma_d$, DSNU, PRNU, 포화에 대해 이 페이지의 이론 모델을 계산합니다. 입력한 신호 값에서의 시간 분산 $ax+b$, 공간 분산, 단일 프레임 분산, SNR, 로그–로그 기울기와 두 교차점을 보여 줍니다. 이론 전용입니다. 데이터를 피팅하지 않으며, 규약 A와 클리핑 없는 선형 센서를 가정하고, 양자화가 활성화된 경우에만 $\Delta^2/12$를 더합니다. 포화를 넘는 점은 `W_SATURATED`와 함께 N/A를 반환하며, PRNU가 0이면 PRNU 교차점은 N/A입니다.

<div class="timing-calc noise-calc" data-noise-calculator="noise_model" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 8. 흔한 실수

| 실수 | 결과 |
|---|---|
| $b$를 "리드 노이즈"라고 부름 | $b$는 DN² 단위이며 양자화를, 규약 A에서는 암전류 샷 노이즈도 포함합니다 |
| 피팅과 합성에서 규약 A와 B를 섞음 | $b$가 $K^2\mu_It$만큼 어긋납니다 |
| 블랙 레벨 차감 후 0으로 클리핑 | 다크 평균이 너무 높고, 분산은 실제의 약 34 % |
| 피팅된 음수 $b$를 물리량으로 취급 | 블랙 레벨이나 피팅 범위 문제의 신호입니다 (4.27) |
| 무작위 또는 추정된 $k$, 또는 상관된 프레임에 $a'=ka$, $b'=k^2b$를 적용 | 분산이 틀립니다. §5의 표를 참조하십시오 |
| $a$, $b$를 변환하지 않고 렌즈 셰이딩 게인이나 화이트 밸런스 게인 뒤에 노이즈를 적용 | 위치 또는 채널에 따른 오차. 이들 게인 전에 노이즈를 더하거나 파라미터를 변환합니다 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 사용: §2.4 식 (14)–(15), §3.1, §6.6.
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Trans. Image Process.*, 17(10):1737–1754, Oct. 2008. DOI 10.1109/TIP.2008.2001399. 저자 최종본만 읽었습니다(§II, 식 (1)–(6) 및 §II.A, §IV, 식 (29)–(31)). 저널 페이지 번호는 인용하지 않습니다.

규약 B의 결과, 블랙 레벨 오차 (4.27), 스케일링 규칙 (4.29)–(4.30), 정류 정규 분포의 모멘트 (4.31)은 이 장에서 유도한 것입니다. 하드웨어 측정은 하지 않았습니다.

---

[← 이전: 04.5 FPN, DSNU, PRNU](05_FPN_DSNU_PRNU.md) | [04 센서 노이즈](README.md) | [다음: 04.7 광자 전달 곡선 →](07_Photon_Transfer_Curve.md)
