[English](../../en/04_Sensor_Noise/01_Noise_Fundamentals.md) | [简体中文](../../zh-CN/04_Sensor_Noise/01_Noise_Fundamentals.md) | **한국어**

# 04.1 노이즈 기초

RAW 픽셀 값은 고정된 수가 아니라 확률 변수의 한 표본입니다. 이 페이지에서는 이 장의 나머지 부분에서 사용할 개념을 정리합니다. 평균과 분산, 독립 노이즈원이 더해지는 방식, 프레임마다 바뀌는 노이즈(시간 노이즈)와 픽셀 간에 고정되어 있는 차이(공간 노이즈)의 구별, 수치가 속할 수 있는 데이터 영역(광자, 전자, RAW 코드, 블랙 레벨 보정 코드, 정규화 값), 그리고 기호입니다.

> **학습 목표**
>
> - 평균과 분산을 올바르게 계산하고, 독립 노이즈원을 분산으로 더합니다.
> - 시간 노이즈와 공간 불균일성을 구별하고, 단일 프레임에는 둘이 섞여 있는 이유를 설명합니다.
> - 모든 수치의 영역과 단위를 명시합니다: 광자, e⁻, DN_raw, DN 또는 정규화 값.
> - ADC 고유 스텝 `adc_lsb_dn`과 저장 컨테이너를 설명하고, 양자화 분산이 이들에 따라 달라지는 이유를 설명합니다.
> - RAW 합성에 사용하는 네 가지 데이터 상태 S0–S3를 구별합니다.

## 1. 확률 변수로서의 노이즈

하나의 픽셀, 고정된 장면, 고정된 설정으로 많은 프레임을 캡처합니다. 값은 프레임마다 다릅니다. 그 평균이 신호이고, 그 퍼짐이 노이즈입니다. $n$개의 표본 $y_i$에 대해 다음과 같습니다.

$$
\hat\mu=\frac1n\sum_{i=1}^{n}y_i,\qquad
\hat\sigma^2_\text{unbiased}=\frac{1}{n-1}\sum_{i=1}^{n}(y_i-\hat\mu)^2
\tag{4.1, 4.2}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $y_i$ | 표본(한 프레임의 한 픽셀, 또는 한 영상의 한 픽셀) | DN_raw 또는 DN |
| $\hat\mu$ | 표본 평균 | $y$와 같음 |
| $\hat\sigma^2$ | 표본 분산 | DN² |

- **분모.** EMVA 1288은 공간 분산과 프레임 차분 분산을 $NM-1$이 아니라 $NM$으로 나눕니다. 약 백만 픽셀의 영상에서는 상대 차이가 약 $10^{-6}$이기 때문입니다([R1] §2.5, 각주 6). 이 장의 도구는 기본적으로 EMVA를 따르며 불편 추정 옵션을 제공합니다. $L$개 프레임 스택에 대한 픽셀별 시간 분산은 $L-1$을 사용합니다([R1] 식 (65)).
- **수치 계산.** 분산은 2패스(먼저 평균) 또는 Welford 갱신으로 계산하고, 절대로 $E[y^2]-E[y]^2$로 계산하지 않습니다. 평균이 크고 분산이 작으면 큰 두 수의 차가 대부분의 유효 자릿수를 잃습니다.

노이즈는 표준편차 $\sigma$(신호와 같은 단위) 또는 분산 $\sigma^2$(단위의 제곱)로 나타냅니다. 독립 노이즈원의 분산은 더해지므로 수식은 분산으로 씁니다.

$$
\operatorname{Var}\Big(\sum_j X_j\Big)=\sum_j\operatorname{Var}(X_j)\ \ (\text{independent}),\qquad
\operatorname{Var}(cX)=c^2\operatorname{Var}(X)
\tag{4.3}
$$

**예제(이론).** 서로 독립인 10 e⁻의 샷 노이즈와 2 e⁻의 리드 노이즈: $12$ e⁻가 아니라 $\sqrt{100+4}=10.198$ e⁻입니다. 게인 $c=0.5$ DN/e⁻는 104 e⁻²를 $0.25\times104=26$ DN²로 바꿉니다.

(4.3)의 왼쪽 식은 독립성이 필요합니다. 한 로우의 모든 픽셀이 공유하는 로우 노이즈나 프레임 전체의 오프셋은 픽셀들을 상관시키며, 이때는 공분산을 더해야 합니다(04.7과 04.13에서 이것이 중요한 경우를 보여 줍니다).

## 2. 시간 노이즈와 공간 불균일성

| | 시간 노이즈 | 공간 불균일성(고정 패턴) |
|---|---|---|
| 변화 | 프레임마다 | 픽셀마다, 모든 프레임에서 동일 |
| 통계량 | 한 픽셀의 시간에 따른 분산, $\sigma^2$ | 평균 영상의 픽셀 간 분산, $s^2$ |
| 예 | 광자 샷 노이즈, 리드 노이즈, 암전류 샷 노이즈, 양자화, 시간 로우 노이즈, RTS | DSNU(오프셋), PRNU(게인 차이), 로우/컬럼 오프셋, 결함 |
| $L$개 프레임 평균으로 감소 | 예, $1/L$로 | 아니요 |
| 페이지 | 04.2–04.4 | 04.5, 04.10 |

EMVA 1288은 시간 분산을 $\sigma^2$로, 공간 분산을 $s^2$로 씁니다([R1] §4.2). 이 장도 같은 표기를 따릅니다. **한** 프레임의 픽셀 간 분산에는 둘 다 들어 있습니다. 즉 고정 패턴에 시간 노이즈의 한 실현값이 더해진 것입니다([R1] 식 (17)). $L$개 프레임을 평균하면 시간 성분은 $\sigma^2/L$로 줄지만 패턴은 남습니다. 그래서 평균 영상에서 측정한 공간 분산은 $\sigma^2/L$만큼 보정해야 합니다(04.5).

![그림 4-2. 시간 통계와 공간 통계](../../../assets/04_Sensor_Noise/fig4-2_temporal_spatial.svg)

*그림 4-2. 개념. $L$개 프레임의 스택: 시간 통계는 각 픽셀에서 시간 방향으로, 공간 통계는 평균 영상의 픽셀들에 걸쳐 계산합니다. `examples/python/sensor_noise_figures.py`로 생성.*

**예제(시뮬레이션).** $L=64$ 프레임, 128 × 128 픽셀의 합성 스택이며, 약 4 DN²의 고정 패턴과 9 DN²의 백색 시간 노이즈를 갖습니다.

```python
import numpy as np
from sensor_noise.temporal_statistics import temporal_var_stack, stack_correct

rng = np.random.Generator(np.random.PCG64(1))
L, H, W = 64, 128, 128
pattern = rng.normal(0.0, 2.0, (H, W))                        # fixed pattern, about 4 DN^2
frames = 100.0 + pattern + rng.normal(0.0, 3.0, (L, H, W))    # temporal noise, 9 DN^2

temporal = temporal_var_stack(frames)["v"]["sigma2"]
single = frames[0].var()
averaged = frames.mean(axis=0).var()
spatial = stack_correct(averaged, temporal, L)["v"]["corrected"]
print(f"pattern variance      {pattern.var():.3f} DN^2")
print(f"temporal (stack)      {temporal:.3f} DN^2")
print(f"single frame          {single:.3f} DN^2")
print(f"averaged image        {averaged:.3f} DN^2")
print(f"spatial, corrected    {spatial:.3f} DN^2")
```

```text
pattern variance      3.959 DN^2
temporal (stack)      8.974 DN^2
single frame          12.741 DN^2
averaged image        4.095 DN^2
spatial, corrected    3.954 DN^2
```

단일 프레임 분산은 패턴 분산과 시간 분산의 합에 가깝습니다. 평균 영상에는 여전히 $\sigma^2/L=0.140$ DN²의 시간 노이즈가 남아 있으며, 이를 빼면 공간 추정값(3.954 DN²)이 넣어 준 패턴(3.959 DN²)과 일치합니다. `stack_correct`는 백색 노이즈 보정만 적용합니다. 노이즈가 백색인지는 따로 확인해야 합니다(04.5, 04.10).

## 3. 신호 체인과 영역

![그림 4-1. 신호 체인과 노이즈 유입 지점](../../../assets/04_Sensor_Noise/fig4-1_signal_chain.svg)

*그림 4-1. 개념. 광자 → 전자(양자 효율 $\eta$, 샷 노이즈) → 플로팅 디퓨전 전압(변환 게인 CG, 리드 노이즈) → 아날로그 게인 → ADC(양자화, 클리핑) → 디지털 게인 → 블랙 레벨 → RAW. 체인을 따라가는 단위: 광자, e⁻, V, DN. `examples/python/sensor_noise_figures.py`로 생성.*

각 노이즈원은 이 체인의 한 지점에서 유입되고, 그 뒤의 모든 게인에 의해 스케일됩니다. 따라서 같은 노이즈라도 영역에 따라 수치가 다르며, 이 장의 모든 값에는 영역을 함께 표기합니다.

| 영역 | 표기 | 정의 | 단위 |
|---|---|---|---|
| RAW 코드 | $y_\text{raw}$ | 블랙 레벨을 포함한 센서 출력 코드 | DN_raw |
| 선형 DN | $y=y_\text{raw}-\mathrm{BL}$ | 블랙 레벨을 뺀 값, **음수 값 유지** | DN |
| 입력 환산 | $y/K$ | 전자 등가량. 기대 순신호 $(\mu_y-\mu_{y.\text{dark}})/K$만이 광전자의 평균 개수 $\mu_e$임 | e⁻(등가) |
| 광자 | $\mu_p$ | 노출 동안 픽셀 면적에 입사한 광자의 평균 개수 | photons |
| 정규화 | $y_n=y/(W-\mathrm{BL})$ | 블랙 레벨에서 0, 화이트 레벨에서 1. 양자화나 클리핑 전에는 0보다 작거나 1보다 클 수 있음 | 1 |

- $K$(DN/e⁻)는 EMVA 1288의 전체 시스템 게인입니다([R1] §2.1, 식 (5)). 그 역수 $1/K$(e⁻/DN)도 일부 도구에서 "게인"이라고 부르므로, 단위가 없는 게인 값은 모호합니다. 변환 게인 CG(µV/e⁻)는 다른 양입니다(04.8).
- 입력 환산 노이즈 $\sigma/K$는 설정을 비교하기에 편리하지만, 단일 값 $y/K$는 전자 개수가 아닙니다. 리드 노이즈와 양자화도 포함하기 때문입니다.
- 블랙 레벨을 빼도 분산은 바뀌지 않습니다. 단, 그 후 0에서 아무것도 클리핑되지 않아야 합니다. 클리핑은 평균과 분산 모두에 편향을 줍니다(04.6).

## 4. 코드, 스텝, 컨테이너

"DN"은 항상 **분석 대상 데이터의** 코드 스텝을 뜻합니다. ADC 출력이 다른 정렬로 저장되면, ADC 고유 스텝은 더 이상 저장 코드 하나가 아닙니다.

| 양 | 필드 | 의미 |
|---|---|---|
| ADC 고유 스텝 | `adc_lsb_dn` ($\Delta$) | 저장 데이터에서 ADC 고유 코드 하나의 크기. LSB 정렬 데이터는 1, $s$비트 왼쪽 시프트 후에는 $2^s$ |
| 저장 스텝 | `storage_dn` | 저장된 정수의 스텝, 항상 1 |
| 재양자화 스텝 | `requant_step_dn` | 이후 재양자화가 있는 경우 그 스텝 |
| 컨테이너 | `container_bits` | 저장 워드의 폭, 예: 16 bits |

예: 16비트 컨테이너에 MSB 정렬된 12비트 데이터는 `adc_lsb_dn = 16`이고, 6비트 왼쪽 시프트된 10비트 데이터는 `adc_lsb_dn = 64`입니다. 두 번째 경우 저장 단위의 양자화 분산은 $1/12$ DN²가 아니라 $64^2/12=341.33$ DN²입니다(04.3). 입력 환산 노이즈는 바뀌지 않습니다. $K$에도 같은 64가 곱해지기 때문입니다.

```python
from sensor_noise.noise_model import noise_model

native = noise_model(0.25, 3.0, 4000, [0.0])["v"]                    # 10-bit codes, step 1
stored = noise_model(0.25 * 64, 3.0, 4000, [0.0], adc_lsb_dn=64)["v"]  # same data shifted left by 6
for name, v in (("native", native), ("stored", stored)):
    a, b = v["a_dn"], v["b_dn2"]
    print(f"{name:6s}  a = {a:6.2f} DN/e-   b = {b:9.4f} DN^2   floor = {b**0.5 / a:.4f} e-")
print(f"ratio of b: {stored['b_dn2'] / native['b_dn2']:.1f}")
```

```text
native  a =   0.25 DN/e-   b =    0.6458 DN^2   floor = 3.2146 e-
stored  a =  16.00 DN/e-   b = 2645.3333 DN^2   floor = 3.2146 e-
ratio of b: 4096.0
```

(이론, 예시 파라미터: $K=0.25$ DN/e⁻, $\sigma_d=3$ e⁻.) 분산은 $64^2=4096$배가 되고, 전자 단위의 플로어는 3.2146 e⁻로 유지됩니다. 코드 값들이 공통 인수를 가진다는 것은 시프트를 암시할 뿐 정렬을 증명하지는 않으므로, 정렬 방식은 캡처와 함께 기록해야 합니다(04.9).

**도구 적용 범위.** 이 장의 파일 리더와 RAW 합성은 `adc_lsb_dn = 1`인 ADC 고유 코드만 받습니다. 시프트된 데이터는 먼저 나누어 고유 코드로 되돌려야 합니다. 배열 수준 함수와 계산기 함수는 명시된 경우 다른 스텝도 받습니다.

## 5. 합성을 위한 네 가지 데이터 상태

분석과 합성에서는 수치가 어떤 상태에 속하는지 밝혀야 합니다.

| 상태 | 표기 | 정의 | 블랙 레벨 | 양자화 / 클리핑 |
|---|---|---|---|---|
| S0 클린 신호 | $x$ | 블랙 레벨 차감 후의 기대 순신호 | 없음 | 아니요 |
| S1 노이즈 포함 float | $y$ | $x$에 시간 노이즈를 더한 실수 값, 클리핑 없음 | 없음 | 아니요 |
| S2 블랙 레벨 포함 | $y+\mathrm{BL}$ | 실수 값 | 있음 | 아니요 |
| S3 RAW | $r=\operatorname{clip}(\lfloor y+\mathrm{BL}+\tfrac12\rfloor,0,W)$ | 정수 코드 | 있음 | 예 |

S1의 모멘트로 S3를 검증할 수는 없습니다. S3의 평균에는 블랙 레벨이 들어 있고, 0과 $W$ 부근에서는 클리핑이 평균과 분산을 모두 S1에서 벗어나게 합니다(04.13).

## 6. 기호

| 기호 | 의미 | 단위 |
|---|---|---|
| $\mu_p$ | 픽셀당 광자의 평균 개수 | photons |
| $\eta$ | 전체 양자 효율(필 팩터와 마이크로렌즈 포함) | 1 |
| $\mu_e$ | 광전자의 평균 개수 | e⁻ |
| $K$ | 전체 시스템 게인 | DN/e⁻ |
| $\mu_y$, $\sigma_y^2$ | 평균, 시간 분산 | DN, DN² |
| $\mu_{y.\text{dark}}$, $\sigma^2_{y.\text{dark}}$ | 빛이 없을 때의 평균과 시간 분산 | DN, DN² |
| $\sigma_d$ | 시간 암노이즈, 입력 환산 | e⁻ |
| $\sigma_q^2$ | 양자화 분산 | DN² |
| $s_y^2$ | 공간 분산 | DN² |
| $\mu_I$ | 암전류 | e⁻/(pixel·s) |
| $\mathrm{BL}$, $W$ | 블랙 레벨, 화이트 레벨(유효한 최대 코드) | DN_raw |
| $a$, $b$ | 포아송-가우시안 파라미터([R4]의 표기) | DN, DN² |
| $\mathrm{CG}$ | 변환 게인 | µV/e⁻ |
| $G_\text{a}$, $G_\text{d}$ | 아날로그 게인, 디지털 게인([03.5](../03_Sensor_Timing/05_Gain_and_Control_Latency.md)와 같음) | × |

## 7. 흔한 실수

| 실수 | 결과 | 올바른 방법 |
|---|---|---|
| 표준편차를 더함 | 전체 노이즈가 너무 큼 | 독립 노이즈원의 분산을 더함 (4.3) |
| 한 프레임의 분산을 "노이즈"로 간주 | 고정 패턴과 시간 노이즈가 섞임 | 프레임 차분이나 스택을 사용 (04.7) |
| 블랙 레벨 차감 후 0에서 클리핑 | 어두운 영역에서 평균은 너무 높고 분산은 너무 낮음 | 음수 값을 유지 |
| 시프트되거나 스케일된 데이터에 $1/12$ DN²를 사용 | 양자화 항이 $\Delta^2$배만큼 틀림 | 데이터 자체 단위의 고유 스텝 $\Delta$를 사용 |
| 단위 없는 게인 수치 | $K$와 $1/K$를 혼동 | 항상 DN/e⁻ 또는 e⁻/DN을 표기 |
| $E[y^2]-E[y]^2$로 계산 | 평균이 클 때 상쇄 오차 | 2패스 또는 Welford 분산 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 인용: §2.1 식 (5), §2.5 식 (17)과 각주 6, §4.2, §8.2 식 (65).
- [R4] A. Foi, M. Trimeche, V. Katkovnik, K. Egiazarian, "Practical Poissonian-Gaussian Noise Modeling and Fitting for Single-Image Raw-Data," *IEEE Transactions on Image Processing*, 17(10):1737–1754, 2008. DOI [10.1109/TIP.2008.2001399](https://doi.org/10.1109/TIP.2008.2001399). 여기서는 표기 $a$, $b$만 사용합니다(저자 최종본, §II).

---

[← 이전: 04 센서 노이즈](README.md) | [04 센서 노이즈](README.md) | [다음: 04.2 광자 샷 노이즈 →](02_Photon_Shot_Noise.md)
