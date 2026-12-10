[English](../../en/04_Sensor_Noise/13_RAW_Noise_Synthesis.md) | [简体中文](../../zh-CN/04_Sensor_Noise/13_RAW_Noise_Synthesis.md) | **한국어**

# 04.13 RAW 노이즈 합성

캘리브레이션한 파라미터는 두 방향으로 사용됩니다. 노출 정규화는 프레임을 스케일하거나, 평균하거나, 합할 때 $a$와 $b$가 어떻게 바뀌는지를 묻습니다. 노이즈 합성은 깨끗한 이미지로부터 캘리브레이션한 통계를 갖는 새 RAW 데이터를 생성하며, 예를 들어 테스트나 디노이저 학습에 사용합니다. 이 페이지에서는 두 가지를 모두 다룹니다: 스케일링 규칙과 그 적용 한계, 두 가지 출력 모드와 노이즈 버짓을 갖는 합성 알고리즘, 무작위 출력을 검증하는 방법, 그리고 결과가 학습 데이터가 될 때 주의할 점입니다.

> **학습 목표**
>
> - $a'=ka$, $b'=k^2b$를 결정론적 스케일 $k$에만 적용하고, 노출을 정렬할 때는 각 노출 자신의 $b(t)$를 사용합니다.
> - `linear_float`(측정된 디지털 $b$)와 `raw_quantized`(명시적인 양자화 전 $b$) 중에서 선택하고, 왜 기본값 $b-1/12$가 없는지 압니다.
> - RAW 계약을 설명한다: 블랙 레벨, 반올림(half-up), 그다음 클리핑, 그다음 부호 없는 정수로의 캐스트.
> - 그 자체가 $N$개 프레임의 평균인 깨끗한 기준 이미지를 다룹니다.
> - 사전 등록한 시드와 고정 임계값으로 무작위 출력을 검증하는 방법을 설명합니다.

## 1. 노출 정규화

**정리(이론).** $y$가 블랙 레벨 차감 후 DN 도메인에 있고 $\operatorname{Var}(y\mid x)=ax+b$이며, 결정론적 상수 $k>0$에 대해 $y'=ky$라고 합시다. 그러면 $x'=kx$이고 다음이 성립합니다.

$$
\operatorname{Var}(y'\mid x')=k^2(ax+b)=(ka)\,x'+k^2b
\ \Rightarrow\ a'=ka,\ \ b'=k^2b
\tag{4.29}
$$

조건:

1. $k$는 고정되어 있고 신호와 무관해야 합니다. AE가 현재 프레임에서 계산한 게인이나, 같은 노이즈 데이터에서 추정한 게인은 확률 변수입니다.
2. 블랙 레벨 차감 후에 곱합니다. $y_\text{raw}$를 스케일하면 블랙 레벨이 $k\,\mathrm{BL}$로 스케일되며, 이를 다시 제거해야 합니다.
3. 클리핑과 재양자화가 없어야 합니다. 스케일된 값을 반올림하면 약 1/12 출력 DN²가 더해지며, 그것도 04.3의 조건에서만 그렇습니다.
4. 클리핑 지점도 함께 스케일됩니다. $k$로 정규화한 단노출은 $k(W-\mathrm{BL})$에서 포화됩니다.

| 연산 | $a'$ | $b'$ |
|---|---|---|
| HDR 단노출 × 노출비 $r$(같은 게인) | $ra$ | $r^2b$ |
| 독립 프레임 $N$개의 평균 | $a/N$ | $b/N$ |
| 프레임 $N$개의 합, 또는 디지털 2×2 동일 색 합산 | $a$ | $Nb$ |
| LCG × $r=K_H/K_L$로 HCG 스케일에 맞춤 | $K_H$ | $r^2b_L$ |
| 공간적으로 변하는 게인 $g(i)$(렌즈 셰이딩 보정) | $g(i)a$ | $g(i)^2b$, 노이즈가 위치에 따라 변함 |

노출 시간을 바꾸면 $a$와 $b$가 아니라 $x$가 바뀝니다(관례 A에서 $b$가 암전류에 따라 커지는 것은 예외). 아날로그 게인이나 변환 게인 모드를 바꾸는 것은 애초에 스케일링이 아닙니다(04.8).

**(4.29)가 적용되지 않는 경우.**

| 경우 | 올바른 처리 |
|---|---|
| 일반 선형 연산(보간, 디모자이킹의 선형 부분, 리샘플링) | $\Sigma'=A\Sigma A^\top$. 출력끼리 상관된다. 분산이 504인 독립 픽셀 두 개를 평균하면 "각 픽셀 × 1/2"에 따른 126이 아니라 252가 된다 |
| 독립이 아닌 프레임의 평균(반복 프레임, 시간 디노이저 출력) | $\operatorname{Var}(\bar y)=\mathbf 1^\top\Sigma_t\mathbf 1/N^2$. 동일한 프레임 두 개를 평균하면 252가 아니라 504가 된다 |
| 무작위 $k$ | $\operatorname{Var}(kY)\ne E[k]^2\operatorname{Var}(Y)$. $Y=k\in\{1,2\}$가 같은 확률이면 참 분산은 2.25이지만 결정론적 식은 0.5625를 준다. 도구은 이 경우를 **거부**하며(`E_RANDOM_SCALE_UNSUPPORTED`) 분산을 출력하지 않는다 |
| 서로 다른 노출의 프레임을 하나의 스케일로 정렬 | 암전류 샷 노이즈를 포함한 각 노출 자신의 $b(t)$를 사용한 뒤 $k^2$를 곱한다 |
| $K$가 다른 프레임, 또는 클리핑된 프레임 | 적용할 수 없다. 정규화와 클리핑 확인을 따로 한다 |

**단위 정규화.** `normalize_unit`은 $s=W-\mathrm{BL}$로 나눕니다(04.6): $a_n=a/s$, $b_n=b/s^2$. 대신 $W$로 나누거나 블랙 레벨을 차감하기 전에 정규화하면 다른 수치가 나오므로, 순서를 기록해야 합니다.

**재양자화.** `requantize=True`일 때 도구은 `requant_independent=True`로 반올림 오차가 독립이고 균일하다고 선언한 경우에만 $1/12$ 출력 DN²를 더합니다. 그렇지 않으면 분산은 `W_REQUANT_UNVERIFIED`와 함께 `null`입니다.

```python
from sensor_noise.exposure_normalization import normalize_exposure as ne

r = ne(0.5, 4.0, k=4, x_eval_dn=1000, bl_dn=256, white_level=4095)["v"]   # short frame x 4
print("a' = %g, b' = %g, Var(1000) = %g, SNR = %.4f, clip at %g DN"
      % (r["a_prime_dn"], r["b_prime_dn2"], r["var_at_x_dn2"], r["snr_at_x"], r["clip_level_dn"]))
print("long frame: Var(1000) = %g, SNR = %.4f" % (0.5 * 1000 + 4, 1000 / (0.5 * 1000 + 4) ** 0.5))
e = ne(0.5, 10.0, operation="exposure_rescale", k=4, b_short_dn2=4 + 15 * 0.1)["v"]
print("own b(t_short) = 5.5 -> b' =", e["b_prime_dn2"], "(long-exposure b = 10 would give 160)")
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True)
print("requantized, independence not declared:", q["v"]["var_at_x_dn2"], q["notes"])
q = ne(0.5, 4.0, k=4, x_eval_dn=1000, requantize=True, requant_independent=True)
print("requantized, independence declared: %.4f" % q["v"]["var_at_x_dn2"])
u = ne(0.5, 4.0, operation="normalize_unit", bl_dn=256, white_level=4095)["v"]
print("unit scale: a_n = %.10e, b_n = %.10e" % (u["a_prime_norm"], u["b_prime_norm2"]))
z = ne(0.5, 4.0, k=4, scale_is_estimated=True)
print(z["v"]["b_prime_dn2"], z["notes"])
```

출력(이론):

```text
a' = 2, b' = 64, Var(1000) = 2064, SNR = 22.0113, clip at 15356 DN
long frame: Var(1000) = 504, SNR = 44.5435
own b(t_short) = 5.5 -> b' = 88.0 (long-exposure b = 10 would give 160)
requantized, independence not declared: None [['warn', 'W_REQUANT_UNVERIFIED']]
requantized, independence declared: 2064.0833
unit scale: a_n = 1.3024225059e-04, b_n = 2.7140870140e-07
None [['err', 'invalid'], ['err', 'E_RANDOM_SCALE_UNSUPPORTED', 'scale_is_estimated']]
```

정규화된 밝기가 같을 때, 스케일한 단노출의 분산은 장노출에 비해 샷 노이즈 항에서 4배, 바닥에서 16배입니다. SNR 비는 샷 노이즈가 지배적인 곳에서 $\sqrt r$, 바닥이 지배적인 곳에서 $r$입니다.

![그림 4-12. 노출 정규화](../../../assets/04_Sensor_Noise/fig4-12_exposure_normalization.svg)

*그림 4-12. 노출 정규화. 이론. 장노출(a = 0.5 DN, b = 4 DN²)과 k = 4로 스케일한 단노출(a′ = 2 DN, b′ = 64 DN²)에 대해 정규화된 신호에 따른 (a) 분산과 (b) SNR. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

계산기는 이 연산 중 일부를 브라우저에서 제공합니다: 디지털 스케일링, 단노출 자신의 $b$를 사용한 재스케일, 독립 프레임 $N$개의 평균과 합, 블랙 레벨 오차, 단위 정규화. 주어진 공분산을 갖는 선형 결합과 무작위 스케일 거부는 Python과 JavaScript 도구(`normalize_exposure`)의 기능이며 이 페이지 컨트롤에는 없습니다. 이론 전용입니다. 독립성이 선언되지 않은 재양자화에는 N/A를 반환하고 연산 후의 클리핑 레벨(DN 단위, 단위 정규화에서는 1)을 보고하며, 그래프는 각 곡선을 자신의 클리핑 레벨까지만 그립니다. 실제 프레임이 독립이었는지, 클리핑되지 않았는지는 확인하지 않습니다.

<div class="timing-calc noise-calc" data-noise-calculator="normalize_exposure" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 2. 합성 알고리즘

DN 도메인에서 하나의 Bayer 채널에 대해(이론. 생성 모델은 04.6의 (4.24)):

```text
input : clean x >= 0 [DN, black level removed], K [DN/e-], sigma_r [DN],
        BL [DN_raw], W [DN_raw], optional sigma_row [DN], seed
1. lam   = x / K                         # expected electrons
2. n     ~ Poisson(lam)                  # exact sampler, independent per pixel
3. y     = K * n + Normal(0, sigma_r^2)  # + row offset Normal(0, sigma_row^2) shared by one row
4. y_raw = clip(round(y + BL), 0, W)
5. output y_raw and metadata {seed, generator, parameters, label: "Simulated"}
```

검증에 사용하는 S1 모멘트는 다음과 같습니다.

$$
E[y]=x,\qquad \operatorname{Var}(y)=Kx+\sigma_r^2\ (+\sigma_\text{row}^2),\qquad
\mu_3(y)=K^3\lambda=K^2x
\tag{4.56}
$$

3차 중심 모멘트는 포아송 부분에서 나오며, 포아송-가우시안 모델을 이분산 가우시안 근사와 구별해 줍니다.

$$
y=x+\sqrt{\max(ax+b,0)}\,\xi,\quad \xi\sim\mathcal N(0,1)
\tag{4.55}
$$

이 근사는 평균과 분산은 맞추지만 왜도가 0입니다 [R7, §3.1, 식 (1)]. $\lambda$가 작으면(예를 들어 10 미만) 둘의 차이가 눈에 띕니다. 도구은 두 가지를 모두 제공하며(`noise_model="poisson_gaussian"` 또는 `"hetero_gaussian"`) 어느 쪽을 사용했는지 기록합니다.

![그림 4-13. RAW 노이즈 합성](../../../assets/04_Sensor_Noise/fig4-13_raw_synthesis.svg)

*그림 4-13. RAW 노이즈 합성. 개념. 깨끗한 선형 신호 → 포아송 및 가우시안 픽셀 노이즈 → b에 포함된 로우 노이즈 → S1 부동소수점 출력 또는 S3 RAW 출력(블랙 레벨, 반올림(half-up), 클리핑, 캐스트) → 통계적 검증. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

![그림 4-6. 포아송-가우시안 분산](../../../assets/04_Sensor_Noise/fig4-6_poisson_gaussian.svg)

*그림 4-6. 포아송-가우시안 분산. 시뮬레이션 + 이론. 합성 `linear_float` 데이터(0에서 600 DN까지 31개 레벨 각각에서 2000 픽셀)의 표본 분산을 모델 직선 Var(y|x) = ax + b(a = 0.5 DN, b = 4 DN²) 및 표본 분산의 95 % 범위와 비교합니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

## 3. 두 가지 출력 모드와 노이즈 버짓

| 항목 | `linear_float` | `raw_quantized` |
|---|---|---|
| 출력 상태 | S1: 노이즈가 있는 부동소수점, 블랙 레벨 없음, 양자화 안 됨, 클리핑 안 됨 | S3: 블랙 레벨을 포함한 고유 ADC 코드 |
| dtype | float64 | $W\le65535$이면 uint16, $2^{32}-1$까지는 uint32 |
| 노이즈 파라미터 | $K$와 **측정된 디지털** $b$ (`b_measured_dn2`) | $K$와 **양자화 전** $b$ (`b_pre_quantization_dn2`), 필수 |
| 양자화 | 없음 | float64에서 반올림(half-up) $\lfloor v+\tfrac12\rfloor$, 그다음 $[0,W]$로 클리핑, 그다음 캐스트 |
| 검증 | S1 모멘트 (4.56) | 코드의 정확한 이산 분포. S1 모멘트는 절대 사용하지 않음 |

세 가지 분산을 구분해야 합니다.

| 양 | 필드 | 의미 |
|---|---|---|
| 측정된 디지털 분산 | `b_measured_dn2` | 양자화된 RAW에서 측정한 신호 0에서의 시간 분산. 양자화, 로우 노이즈, 그 밖의 모든 디지털 효과를 포함함(04.11, `b_affine_dn2`) |
| 양자화 전 분산 | `b_pre_quantization_dn2` | ADC가 반올림하기 전 연속 노이즈의 분산. 사용자가 제공해야 함(독립적인 연속 캘리브레이션, 회로 시뮬레이션 또는 설계 가정) |
| 출력 분산 | – | 양자화와 클리핑 후 출력 코드의 분산. 위의 두 값과 블랙 레벨 위상으로부터 결정됨 |

**기본값 $b-1/12$는 없습니다.** $e=Q(Z)-Z$라고 쓰면 다음이 성립합니다.

$$
\begin{aligned}\operatorname{Var}(Q(Z))&=\operatorname{Var}(Z)+\operatorname{Var}(e)\\&\quad+2\operatorname{Cov}(Z,e)\end{aligned}
$$

$e$가 균일 분포에 가깝고 $Z$와 무상관일 때만 양자화가 1/12를 더합니다. $\sigma\ge1$ DN인 가우시안 노이즈, 고정된 신호 중심, 단위 코드 격자, 클리핑 없음의 조건에서 "+1/12"의 오차는 $1.1\times10^{-8}$ DN² 미만입니다(이론). 노이즈가 작으면 이 근사가 성립하지 않으며, 출력 분산은 블랙 레벨이 코드 격자의 어디에 놓이는지에 따라 달라집니다.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

for bl in (256, 256.5):                        # integer and half-integer black-level phase
    raw = synthesize(np.zeros((1000, 1000)), output_mode="raw_quantized", K=0.5,
                     b_pre_quantization_dn2=1 / 60, bl_dn=bl, white_level=4095, seed=3)["v"]["raw"]
    print("BL %.1f: output variance %.6f DN^2" % (bl, raw.astype(np.float64).var(ddof=1)))
```

출력(시뮬레이션): `BL 256.0: output variance 0.000107 DN^2`와 `BL 256.5: output variance 0.250000 DN^2`. 양자화 전 분산 $1/60$은 "측정값 0.1에서 1/12를 뺀 값"에 해당하지만, 어느 위상도 0.1을 돌려주지 않습니다(정확한 값은 0.0001075와 0.25000). 따라서 `b_measured_dn2`만 주어진 `raw_quantized`는 `E_NOISE_BUDGET_UNIDENTIFIABLE`을 반환합니다. 도구은 기본값을 빼지도 않고, 양자화 전 값을 추론하려고 하지도 않습니다.

**로우 노이즈는 $b$ 안에 포함됩니다.** `sigma_row_dn`은 센서 로우마다 하나씩 주어지는 가우시안 오프셋으로, 그 로우의 두 색이 공유하며, 주어진 $b$의 **일부**입니다. 독립적인 픽셀 부분의 분산은 $b-\sigma_\text{row}^2$입니다. $\sigma_\text{row}^2>b$는 거부됩니다(`E_ROW_EXCEEDS_B`). 측정된 $b$ 위에 로우 노이즈를 더하면 이중으로 계산됩니다. 측정된 $b$에는 이미 로우 노이즈가 포함되어 있기 때문입니다.

**한계.** 정확한 포아송 모드는 $K\le0$(`E_K_NONPOSITIVE`), $b<0$(`E_B_NEGATIVE`), $\lambda>10^9$(`E_LAMBDA_RANGE`, 프로젝트 규칙)를 거부합니다. 음수인 깨끗한 값은 기본적으로 거부되며(`E_NEGATIVE_CLEAN`, 픽셀 인덱스 포함), `negative_policy="clamp"`를 지정하면 0으로 설정하고 개수를 세며, 검증 목표는 클램프된 값이 됩니다. `adc_lsb_dn`은 1이어야 합니다. 시프트하여 저장한 데이터는 먼저 고유 코드로 되돌려야 합니다.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize, quantize_raw

clean = np.full((1000, 1000), 1000.0)          # S0: 1000 DN above black level
s1 = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7)
y = s1["v"]["y"]
print("S1: mean %.3f, var %.2f (theory 1000 / 504), dtype %s"
      % (y.mean(), y.var(ddof=1), y.dtype), s1["v"]["meta"]["noise_budget"])
s3 = synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=4.0,
                bl_dn=256, white_level=4095, seed=7)
r = s3["v"]["raw"].astype(np.float64)
print("S3: mean %.3f, var %.2f (discrete theory 1256.000 / 504.0833), dtype %s"
      % (r.mean(), r.var(ddof=1), s3["v"]["raw"].dtype), s3["v"]["meta"]["noise_budget"])
bad = synthesize(clean, output_mode="raw_quantized", K=0.5, b_measured_dn2=4.0,
                 bl_dn=256, white_level=4095, seed=7)
print(bad["notes"])
print(quantize_raw([0.0, 0.5, -0.5, 4000.0], 256.5, 4095))   # half-up, clip, cast
ref = synthesize(clean, output_mode="linear_float", K=0.5, b_measured_dn2=4.0, seed=7,
                 reference_frame_count=8)
print(ref["notes"], ref["v"]["meta"]["reference_residual_variance_fraction"])
row = synthesize(np.zeros((4096, 1000)), output_mode="linear_float", K=0.5, b_measured_dn2=4.5,
                 sigma_row_dn=0.5 ** 0.5, seed=7)["v"]["y"]
print("row noise inside b: pixel var %.3f (b = 4.5), var of row means %.3f (theory 0.504)"
      % (row.var(ddof=1), row.mean(axis=1).var(ddof=1)))
print(synthesize(clean, output_mode="raw_quantized", K=0.5, b_pre_quantization_dn2=0.5,
                 sigma_row_dn=1.0, bl_dn=256, white_level=4095, seed=7)["notes"])
```

출력(시뮬레이션):

```text
S1: mean 1000.005, var 503.33 (theory 1000 / 504), dtype float64 measured_digital
S3: mean 1256.005, var 503.40 (discrete theory 1256.000 / 504.0833), dtype uint16 pre_quantization
[['err', 'invalid'], ['err', 'E_NOISE_BUDGET_UNIDENTIFIABLE', 'b_pre_quantization_dn2']]
[ 257  257  256 4095]
[['info', 'I_SIMULATED'], ['warn', 'W_NOISY_REFERENCE']] 0.125
row noise inside b: pixel var 4.496 (b = 4.5), var of row means 0.500 (theory 0.504)
[['err', 'invalid'], ['err', 'E_ROW_EXCEEDS_B', 'sigma_row_dn']]
```

두 실행은 같은 시드를 사용하므로 같은 난수를 뽑습니다. S3는 블랙 레벨과 반올림에서만 S1과 다릅니다. 여기서 $10^6$ 픽셀의 표본 분산은 표준 오차가 약 0.71 DN²이므로, 503.33은 504와 부합합니다. 반올림(half-up)은 $256.5$를 257로 보내고(half-even이면 256이 됨), $-0.5+256.5=256$은 256으로 유지되며, $4256.5$는 캐스트 전에 $W=4095$로 클리핑됩니다.

## 4. 노이즈가 있는 깨끗한 기준 이미지

깨끗한 이미지 자체가 $N$개 프레임의 평균이면 그 조건부 분산은 $(ax+b)/N$이며, 그 위에 $(a,b)$ 노이즈를 합성하면 총 분산은 $(ax+b)(1+1/N)$이 됩니다. $b$에서 $b/N$을 빼는 것은 해결책이 아닙니다. 필요한 보정 $(ax+b)(1-1/N)$은 알 수 없는 $x$에 의존하고, $b$와 $N$이 작으면 버짓이 음수가 되며, 결과는 더 이상 포아송이 아닙니다. 따라서 도구은 아무것도 바꾸지 않습니다. `reference_frame_count=N`을 지정하면 `W_NOISY_REFERENCE`를 발생시키고, 잔여 비율 $1/N$을 메타데이터에 한 번 기록합니다(위의 $N=8$에서는 0.125). 파라미터 $a$와 $b$는 주어진 그대로 유지되므로, 잔차는 보정되지도 않고 두 번 계산되지도 않습니다.

## 5. 통계적 검증

합성기는 무작위적이므로 그 테스트는 통계적입니다. 검증은 사전에 고정되며, 테스트 대상 구현에 맞추어 조정되지 않습니다.

- **생성기와 시드.** NumPy `Generator(PCG64)`. 하나의 루트 시드를 `SeedSequence.spawn`으로 20개의 자식 스트림으로 나누어 단언마다 하나씩 사용하며, 테스트를 실행하기 전에 등록했습니다. NumPy 버전을 기록합니다. 무작위 테스트는 Python 전용이며, 언어 간 난수 비교는 하지 않습니다.
- **단언.** 고정된 입력, 출력 상태(S1 또는 S3), 통계량(평균, 분산, 3차 중심 모멘트, 한 코드의 확률, 로우 평균 통계), 이론 또는 정확한 이산 분포에서 구한 기댓값, 독립 표본 단위(픽셀, 또는 로우 노이즈가 있으면 로우), 표본 크기($10^6$ 픽셀, 3차 모멘트는 $4\times10^6$, 로우 통계는 1000 픽셀로 된 4096 로우)를 갖는 20개의 단언.
- **임계값.** 사건 확률에는 정확한 등꼬리 이항 검정을, 신호 0 분산과 로우 통계에는 정확한 χ² 또는 정규 피벗을, 나머지 모멘트에는 중심 극한 정리와 함께 이론 SE를 사용합니다. 각 단언은 양측 명목 $\alpha=5\times10^{-5}$를 가지므로, 전체 묶음의 명목 위험은 0.001입니다(Bonferroni). 명시된 모델에서 유한 표본 보장을 갖는 것은 정확한 분기뿐이며, CLT 분기는 명목적이므로 따로 보고합니다.
- **결함 주입.** 의도적인 결함(양자화 이중 계산, 클리핑 우회)은 변경하지 않은 같은 통계 임계값에서 실패해야 합니다. half-even 반올림은 결정론적 벡터로 잡아냅니다(256.5는 257이 되어야 함).
- **실패 시.** 통계량, 기댓값, SE, 표본 크기, 시드를 보고합니다. 시드를 바꾸지 않고, 실행을 반복하지 않으며, 임계값을 다시 조정하지 않습니다. 히스토그램과 아래의 폐루프는 진단용이며 합격/불합격 테스트가 아닙니다.

## 6. 학습 데이터 관련 주의 사항

1. 노이즈는 비선형 ISP 단계 이전의 **선형 RAW 도메인**에서 더하십시오. 렌즈 셰이딩 보정이나 화이트 밸런스 같은 공간 게인이나 채널 게인 이전에 더하거나, §1에 따라 파라미터를 변환하십시오.
2. **각 센서 모드 자신의** $(a,b)$를 사용하십시오. HCG와 LCG, 또는 서로 다른 게인은 파라미터를 공유하지 않습니다.
3. 깨끗한 목표가 평균 이미지이면 **깨끗한 목표에도 잔여 노이즈가 있습니다**(§4).
4. **저조도 시뮬레이션.** 밝은 이미지를 $r$로 나누고, 합성한 뒤, $r$을 곱하는 것은 $a'=ra$, $b'=r^2b$와 같습니다. Wei 등은 100–300의 비율을 사용합니다 [R5, arXiv v2 §3.2].
5. **파라미터 분포는 이전되지 않습니다.** Brooks 등의 샘플링 분포는 하나의 데이터셋에서 나온 것이고 [R7, §3.1, 식 (3)], Wei 등의 결합 분포는 그들의 카메라에서 나온 것입니다 [R5, arXiv v2 §3.2, 식 (7)]. 다른 센서에 대해서는 다시 캘리브레이션하십시오.
6. **모델 밖의 성분.** Wei 등은 Tukey-lambda 리드 노이즈 분포, 로우 노이즈, 균일 양자화 노이즈도 모델링합니다 [R5, arXiv v2 §3.1, 식 (4)–(6)]. 이 버전은 가우시안 리드 노이즈와 선택적인 로우 노이즈만 구현합니다.
7. **클리핑된 데이터.** 0과 $W$ 근처의 통계는 S1 모멘트가 아니라 클리핑된 분포를 따릅니다 [R4, §IV, 식 (29)(30)].

## 7. 완전한 합성 루프

스크립트 [sensor_noise_workflow.py](../../../examples/python/sensor_noise_workflow.py)는 시뮬레이션 데이터로 이 장의 전체 체인을 실행합니다. 알려진 파라미터로 RAW 프레임을 생성하고, 다크 스택에서 다크 통계를(04.9), 플랫 스택에서 플랫 통계를(04.10) 계산하며, 프로토콜 C가 `ptc-points/1.0` 문서를 만들어 변경 없이 프로토콜 F의 PTC 피팅(04.11)에 넘기게 하고, 피팅된 값으로 노이즈 모델을 구성하며, 그 모델로 새 RAW 데이터를 합성하고, 마지막으로 합성 출력의 통계를 모델의 이론 모멘트와 비교합니다. 모든 단계의 보고서를 출력합니다.

이 루프는 도구들이 서로 일관되며, 선택한 크기의 표본 노이즈 범위 안에서 주어진 파라미터를 복원한다는 것을 보여 줍니다. 이는 **시뮬레이션 진단**입니다. 실제 데이터에는 시뮬레이션에 없는 비선형성, 상관 노이즈, 드리프트, 결함이 있으므로, 실제 센서가 얼마나 정확하게 캘리브레이션될지에 대해서는 아무것도 말해 주지 않습니다.

## 8. 조건과 한계

- 한 번에 하나의 Bayer 채널, 선형 RAW, 고유 ADC 스텝 1, 선택적인 로우 오프셋을 제외하면 독립적인 픽셀.
- 이 버전의 합성기에는 Tukey-lambda 꼬리, RTS, 컬럼 노이즈, 프레임 간 상관, PRNU가 없습니다.
- 모든 출력에는 시뮬레이션 레이블이 붙습니다. 이 페이지의 어떤 것도 측정값이 아니며, 특정 센서에 대한 진술도 아닙니다.

## 참고문헌

- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Trans. Image Process.*, 17(10):1737–1754, Oct. 2008. DOI 10.1109/TIP.2008.2001399. 저자 최종본으로 읽었으며, §II와 §IV의 식 번호만 인용합니다.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI 10.1109/CVPR42600.2020.00283; arXiv:2003.12751v2. arXiv v2 §1–3.2를 읽었으며, 학회 발표 버전은 읽지 않았습니다.
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI 10.1109/CVPR.2019.01129; arXiv:1811.11127. arXiv §3.1을 읽었습니다.

---

[← 이전: 04.12 SNR과 다이내믹 레인지](12_SNR_and_Dynamic_Range.md) | [04 센서 노이즈](README.md) | [다음: 04.14 엔지니어링 가이드 →](14_Engineering_Guide.md)
