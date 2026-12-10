[English](../../en/04_Sensor_Noise/07_Photon_Transfer_Curve.md) | [简体中文](../../zh-CN/04_Sensor_Noise/07_Photon_Transfer_Curve.md) | **한국어**

# 04.7 광자 전달 곡선

광자 전달 곡선(PTC)은 평균 신호에 대한 시간 분산을 그린 것입니다. 그 기울기는 DN/e⁻ 단위의 시스템 게인 $K$이며, 04.6의 포아송-가우시안 파라미터를 측정하는 표준 방법입니다. 이 페이지에서는 2프레임 및 다중 프레임 시간 분산 추정량을 유도하고, "차분을 2로 나누기"가 옳은 조건을 나열하며, 정합된 밝은 쌍과 다크 쌍으로 PTC를 만드는 방법, 회귀 절편이 리드 노이즈가 아닌 이유, 그리고 어떤 점을 피팅에 넣어야 하는지 보여 줍니다.

> **학습 목표**
>
> - 프레임 쌍(EMVA 식 (18))과 스택(식 (65))으로 시간 분산을 추정하고, 각각이 무엇을 제거하는지 압니다.
> - 2프레임 추정량의 조건과, 각 조건이 깨질 때 편향의 방향을 나열합니다.
> - 정합된 밝은 쌍과 다크 쌍으로 PTC 포인트를 만들고, 포화의 0–70 %라는 EMVA 범위에서 $K$를 피팅합니다.
> - 다크 차감 피팅의 절편이 진단 지표인 이유와, 고정 노출 암노이즈가 리드 노이즈가 아닌 이유를 설명합니다.

## 1. 2프레임 차분

같은 조건에서 찍은 두 프레임을 다음과 같이 모델링합니다.

$$
y_k[i]=\mu+f[i]+c_k+n_k[i],\qquad k\in\{0,1\}
$$

여기서 $f$는 고정 패턴(DSNU와 PRNU, 두 프레임에서 동일), $c_k$는 프레임 공통 모드 항, $n_k$는 시간 노이즈(평균 0, 픽셀 간과 프레임 간에 독립, 분산 $\sigma_i^2$)입니다. 차분 $d=y_0-y_1$은 $f$를 상쇄합니다. EMVA 식 (18) [R1]은 시간 분산을 다음과 같이 추정합니다.

$$
\hat\sigma_y^2=\frac{1}{2NM}\sum_i d[i]^2-\frac12\big(\hat\mu_{[0]}-\hat\mu_{[1]}\big)^2
=\frac12\cdot\frac{1}{NM}\sum_i\big(d[i]-\bar d\big)^2
\tag{4.32}
$$

두 번째 항, 즉 프레임 평균 차이에 대한 보정은 Release 4.0에서 새로 도입되었습니다(부록 E.1, 항목 4). 차분의 분산은 시간 분산의 두 배이므로 계수 1/2이 붙습니다(그림 4-3).

![그림 4-3. 프레임 차분](../../../assets/04_Sensor_Noise/fig4-3_frame_difference.svg)

*그림 4-3. 시뮬레이션: 같은 고정 패턴과 서로 독립인 시간 노이즈($\sigma$ = 4 DN, 분산 16 DN²)를 갖는 합성 48 × 48 프레임 두 장. A − B에서 고정 패턴은 상쇄되고 시간 분산은 두 배가 되므로, 차분 분산의 절반이 시간 분산의 추정값이 됩니다. `examples/python/sensor_noise_figures.py`로 생성.*

| # | 조건 | 깨질 경우 |
|---|---|---|
| C1 | 같은 고정 패턴: 같은 노출, 게인, CG 모드, 온도, 블랙 레벨 클램프. 프레임마다 번갈아 바뀌는 패턴이 없을 것 | 패턴 차이가 분산을 더함 |
| C2 | 독립적인 시간 노이즈: 시간 필터링, 프레임 평균, 잔상(lag), 손실 압축이 없을 것. 스트림의 연속 프레임을 사용하고 시작 과도 구간은 피할 것(EMVA §6.5) | 양의 상관이 추정값을 낮게 편향시킴 |
| C3 | 같은 기대 신호(안정된 빛) | 드리프트 잔차, §4 |
| C4 | 0이나 $W$에서 클리핑이 없을 것 | 분산이 너무 낮음 |
| C5 | 비선형 처리가 없을 것(EMVA §1.2) | 모델이 적용되지 않음 |
| C6 | 픽셀 간 노이즈가 독립일 것 | 로우 노이즈는 시간 노이즈이므로 올바르게 포함되지만 불확도가 커짐 |
| C7 | 두 프레임의 분산이 같고 프레임 간 상관이 없을 것 | 일반식 (4.32a) |

### 1.1 일반적 기댓값

$P=I-\tfrac1n\mathbf 1\mathbf 1^\top$(프레임 평균 제거), $\Sigma_k=\operatorname{Cov}(\mathbf n_k)$, $\Sigma_{01}=\operatorname{Cov}(\mathbf n_0,\mathbf n_1)$, 고정 성분의 차이 $\delta\mathbf f=\mathbf f_0-\mathbf f_1$를 사용하면 다음과 같습니다(이 장에서 유도).

$$
E[\hat\sigma_y^2]=\frac{\operatorname{tr}\big[P(\Sigma_0+\Sigma_1-\Sigma_{01}-\Sigma_{10})\big]}{2n}+\frac{\lVert P\,\delta\mathbf f\rVert^2}{2n}
\tag{4.32a}
$$

- 균일한 프레임 간 상관 $\rho$는 추정값을 $(1-\rho)$배로 만듭니다. 기울기와 다크 분산이 모두 줄어들므로 $K$가 과소 추정됩니다. $\rho=0.05$, $K=0.5$이면 기울기는 0.475가 됩니다(이론).
- 전역 공통 모드 항 $c_k$는 $P$에 의해 제거되고, 로우 노이즈는 유지됩니다. 동일한 두 프레임은 $\hat\sigma^2=0$을 주므로 중복 프레임 검사로 쓸 수 있습니다(프레임 인덱스도 확인하십시오).
- 롤링 셔터에서는 조명 플리커가 차분 영상에 로우 줄무늬를 만들며, 이는 $\lVert P\delta\mathbf f\rVert^2$에 들어갑니다. 차분 영상의 로우 평균 스펙트럼을 확인하십시오.

### 1.2 통계적 불확도

독립적이고 가우시안에 가까우며 등분산인 픽셀에 대해서는 다음과 같습니다(EMVA 식 (19)).

$$
\frac{\operatorname{sd}(\hat\sigma_y^2)}{\sigma_y^2}\approx\sqrt{\frac{2}{NM}}
\tag{4.36}
$$

베이어 채널당 256×256 픽셀이면 약 0.55 %입니다. 일반적으로 공분산 $\Sigma_d$를 갖는 평균 0의 가우시안 차분에 대해서는 다음과 같습니다.

$$
E[\hat\sigma^2]=\frac{\operatorname{tr}(P\Sigma_d)}{2n},\qquad
\operatorname{Var}(\hat\sigma^2)=\frac{\operatorname{tr}(P\Sigma_dP\Sigma_d)}{2n^2}
\tag{4.36a}
$$

분산이 1과 9인 두 픽셀은 평균 2.5, SE $\sqrt{12.5}=3.536$을 줍니다. 백색 노이즈 1에 로우 노이즈 1이 더해진 2×2 배열은 백색 노이즈일 때의 1.414 대신 SE 1.173을 줍니다(이론). 따라서 도구는 호출자가 균일한 신호와 백색 노이즈를 확인한 경우에만 단순 SE $\sqrt{2/n}\,\hat\sigma^2$을 보고하며, 그렇지 않으면 SE는 N/A입니다.

## 2. 2프레임 공간 공분산

쌍의 공간 성분은 평균을 제거한 두 프레임의 교차 공분산입니다(EMVA 식 (32), §4.2).

$$
s_y^2=\frac{1}{NM}\sum_i\big(y_0[i]-\hat\mu_{[0]}\big)\big(y_1[i]-\hat\mu_{[1]}\big)
\tag{4.33}
$$

그 기댓값은 음이 아닌 패턴 분산이지만, 유한 표본에서는 음수가 될 수 있습니다. 프레임 [1, 3]과 [3, 1]은 −1을 줍니다. 도구는 부호를 유지하고 `W_NEGATIVE_ESTIMATE`로 경고하며, 제곱근을 취하지 않습니다(04.5).

## 3. 다중 프레임 시간 분산

$L$프레임 스택에 대해 EMVA 식 (65)(§8.2)는 픽셀별 표본 분산을 평균합니다.

$$
s^2[m][n]=\frac{1}{L-1}\sum_{l=0}^{L-1}\Big(y[l][m][n]-\frac1L\sum_{l'}y[l'][m][n]\Big)^2,\qquad
\sigma^2_{y.\text{stack}}=\frac{1}{MN}\sum_{m,n}s^2[m][n]
\tag{4.34}
$$

(4.34)에는 프레임 평균 보정이 없습니다. 프레임 간 공통 모드 변동과 광 드리프트가 **포함**됩니다. (4.32)는 이들을 제거합니다. 스택에서 공통 모드를 제거하면 둘이 일치하지만, 실제 전역 시간 노이즈도 함께 제거됩니다. 쌍 결과와 스택 결과는 같은 선택을 했을 때만 비교하고, 그 선택을 기록하십시오(`common_mode: removed | included`). (4.34)의 상대 불확도는 약 $\sqrt{2/(MN(L-1))}$입니다.

![그림 4-2. 시간 통계와 공간 통계](../../../assets/04_Sensor_Noise/fig4-2_temporal_spatial.svg)

*그림 4-2. 개념: L프레임 스택. 픽셀별 시간 방향의 시간 통계 vs 평균 영상 전체에 걸친 공간 통계. `examples/python/sensor_noise_figures.py`로 생성.*

## 4. 광원 드리프트

두 번째 프레임이 $(1+\varepsilon)$배 밝고, 픽셀 응답이 $\mu(1+p[i])$이며, PRNU가 $p$의 공간 표준편차와 같다고 하면 다음과 같습니다(이 장에서 유도).

$$
\Delta\hat\sigma_y^2\approx\frac{(\varepsilon\mu\,\mathrm{PRNU})^2}{2}\ \text{with the mean correction of (4.32)},\qquad
\Delta\hat\sigma_y^2\approx\frac{(\varepsilon\mu)^2}{2}\ \text{without it}
\tag{4.37}
$$

**예제(이론).** $\varepsilon=1\,\%$, $\mu=1000$ DN, PRNU 1 %: 잔차는 보정을 적용하면 0.005 DN², 적용하지 않으면 50 DN²입니다(실제 분산 504 DN²의 약 +9.9 %).

```python
import numpy as np
from sensor_noise.temporal_statistics import (temporal_var_two_frame, spatial_cov_two_frame,
                                              temporal_var_stack)

f0, f1 = [10, 12, 14, 16], [11, 11, 15, 15]
print("pair variance:", temporal_var_two_frame(f0, f1)["v"]["sigma2"],
      " spatial covariance:", spatial_cov_two_frame(f0, f1)["v"]["s2"])
print("frame B + 2 DN offset:", temporal_var_two_frame(f0, [13, 13, 17, 17])["v"]["sigma2"])
r = spatial_cov_two_frame([1, 3], [3, 1])
print("signed covariance:", r["v"]["s2"], r["notes"])
print("identical frames:", temporal_var_two_frame([5, 7, 9], [5, 7, 9])["v"]["sigma2"])
print("opposite row offsets:", temporal_var_two_frame([1, 1, 3, 3], [3, 3, 1, 1])["v"]["sigma2"])
print("stack, 2 pixels x 4 frames:", temporal_var_stack([[1, 10], [2, 10], [3, 10], [4, 10]])["v"]["sigma2"])
g0 = np.array([1010.0, 990.0, 1010.0, 990.0])      # PRNU exactly 1 %, no temporal noise
g1 = 1.01 * g0                                      # light 1 % brighter in frame B
print("drift, Eq. (18):", round(temporal_var_two_frame(g0, g1)["v"]["sigma2"], 6),
      " without mean correction:", round(float(np.mean((g0 - g1) ** 2) / 2), 6))
```

```text
pair variance: 0.5  spatial covariance: 4.0
frame B + 2 DN offset: 0.5
signed covariance: -1.0 [['warn', 'W_NEGATIVE_ESTIMATE']]
identical frames: 0.0
opposite row offsets: 2.0
stack, 2 pixels x 4 frames: 0.8333333333333334
drift, Eq. (18): 0.005  without mean correction: 50.005
```

일정한 오프셋은 쌍 분산을 바꾸지 않습니다. 로우 노이즈(두 프레임에서 반대 방향의 로우 오프셋)는 유지됩니다. 스택은 픽셀마다 $L-1$을 사용합니다(5/3과 0을 평균).

## 5. PTC와 시스템 게인

다크 분산과 샷 노이즈 분산을 더하면 다음과 같습니다(EMVA 식 (15)).

$$
\sigma_y^2=\underbrace{K^2\sigma_d^2+\sigma_q^2}_{\text{offset}}+\underbrace{K}_{\text{slope}}\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.35}
$$

### 5.1 포인트당 일곱 가지 양

각 포인트 $i$는 **같은 노출과 설정**에서의 밝은 쌍과 다크 쌍으로 이루어집니다. 다음을 따로 기록합니다. 밝은 평균 $\mu_{L,i}$와 다크 평균 $\mu_{D,i}$(둘 다 블랙 레벨을 포함한 RAW), 순평균 $x_i=\mu_{L,i}-\mu_{D,i}$, 밝은 시간 분산과 다크 시간 분산 $v_{L,i}$, $v_{D,i}$ (4.32), 다크 공간 공분산 $s^2_{D,i}$ (4.33), 그리고 $u_i=v_{L,i}-v_{D,i}$. 다크 **평균**을 빼면 블랙 레벨과 평균 암전류가 제거되고, 다크 **분산**을 빼면 리드 노이즈, 양자화 노이즈, 암전류 샷 노이즈가 제거됩니다. 그러면 다음과 같습니다.

$$
E[u_i]=K\,x_i,\qquad E[\text{intercept}]=0
\tag{4.35a}
$$

$(x_i,u_i)$ 회귀의 절편(`resid_intercept_dn2`)은 기댓값이 0입니다. 이는 잔차 진단 지표(블랙 레벨 또는 다크 불일치, 비선형성)이며, 암노이즈가 **아닙니다**. 암노이즈는 측정한 다크 분산 $v_D$에서 양자화 분산을 뺀 값으로부터 구합니다(04.3의 (4.13)). 절편을 (4.13)에 넣으면 $-1/12$의 제곱근이 나옵니다.

### 5.2 두 가지 흐름

| 흐름 | 신호를 바꾸는 방법 | 다크 프레임 | 다크 데이터로 얻는 것 |
|---|---|---|---|
| A, 고정 노출 | 조도를 바꾸고 $t$는 일정 | 정합된 쌍 하나 또는 여러 개 | **그 노출에서의** 시간 암노이즈 `temporal_dark_noise_e_at_t`. 암전류 샷 노이즈를 포함하며, `read_noise_e`는 null |
| B, 고정 조도 | 노출을 바꿈(EMVA §6.5, 방법 I) | **모든** $t$마다 정합된 쌍 [EMVA 필수] | $t\to0$으로 외삽한 다크 분산으로 리드 노이즈 `read_noise_e`를 얻음 |

흐름 B에서는 암전류 때문에 $\mu_D$와 $v_D$가 모두 $t$와 함께 증가합니다. 정합된 다크 차감을 하면 (4.35a)는 여전히 성립합니다. 이 장의 반례($K=0.5$, 초당 광전자 1000개, 암전류 60 e⁻/s, $v_D(t)=4+15t$)는 다음을 줍니다(이론).

| 회귀 | 기울기 | 절편 |
|---|---|---|
| $(x_i,u_i)$, 정합된 다크 평균과 분산 | 0.5 | 0 |
| $(x_i,v_{L,i})$, 다크 평균만 | 0.53 | 4 |
| 규약 B, $x=\mu_L-\mathrm{BL}_{t=0}$ | 0.5 | 4($t=0$ 다크 분산) |
| $u_i$ 대 밝은 프레임의 RAW 평균(다크 신호 포함)을 x축으로 | 25/53 | – |

다크 분산을 빼지 않으면 암전류 샷 분산이 $x$와 함께 $t$에 따라 증가하여 게인으로 계산됩니다: $K(1+\mu_I/I_p)=0.53$. 최단 노출의 다크 프레임을 모든 $t$에 사용해서는 절대 안 됩니다.

### 5.3 피팅 범위와 검사

- EMVA는 최솟값부터 포화의 70 %까지, $x_i\le0.7(\mu_{y.\text{sat}}-\mu_{y.\text{dark}})$ 범위에서 오프셋과 기울기를 모두 미지수로 두고 피팅합니다(§6.6, 식 (50)) [EMVA 필수]. x축은 순평균입니다. 이 부분에서 EMVA의 본문과 수식은 모호하며, 순평균을 사용하는 것은 프로젝트 규칙입니다.
- 포화는 픽셀의 0.1–0.2 %가 최댓값에 도달하는 평균이며(§6.6, p.23), PTC의 분산 최대점이 아닙니다(부록 E.1, 항목 5).
- $W$에 도달한 픽셀이 0.2 %를 넘는 점, 드리프트가 있는 점, 캡처 플래그가 있는 점은 제외합니다 [프로젝트 규칙]. $\mathrm{SE}(x)/x>1\,\%$인 저신호 점은 출력에는 남기되 피팅에는 사용하지 않습니다 [프로젝트 규칙].
- EMVA의 선형성 검사는 B-스플라인 국소 기울기를 사용합니다(식 (51), 평균 상대 편차 < 3 %). 도구는 인접 점 차분을 사용하는데, 이는 **단순화된** 검사이므로 EMVA 검사라고 불러서는 안 됩니다. 또한 §6.9의 5–95 % 응답 선형성과도 다릅니다.

![그림 4-5. PTC와 피팅 범위](../../../assets/04_Sensor_Noise/fig4-5_ptc_fit_range.svg)

*그림 4-5. 시뮬레이션: 합성 프레임의 PTC. 평균(DN)에 대한 시간 분산, 사용한 점, 포화나 캡처 품질 때문에 제외한 점, 피팅 직선, 포화. `examples/python/sensor_noise_figures.py`로 생성.*

## 6. 예제: 시뮬레이션 PTC, 흐름 A

여덟 레벨의 밝은 쌍과 정합된 다크 쌍 하나, 128×128 픽셀, $K=0.5$ DN/e⁻, 블랙 레벨 64, 가우시안 리드 노이즈 2 DN, 정수 코드로 반올림. `ptc_points_from_stacks`는 `fit_ptc`가 그대로 읽는 `ptc-points/1.0` 문서를 씁니다(04.11).

```python
import numpy as np
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

rng = np.random.Generator(np.random.PCG64(2024))
K, BL, SIGMA_READ_DN, SHAPE = 0.5, 64, 2.0, (2, 128, 128)
def pair(mu_e):                          # Simulated: Poisson electrons, Gaussian read noise, rounding
    e = rng.poisson(mu_e, SHAPE) if mu_e > 0 else np.zeros(SHAPE)
    y = BL + K * e + rng.normal(0, SIGMA_READ_DN, SHAPE)
    return np.clip(np.rint(y), 0, 4095).astype(np.uint16)

levels_e = [200, 600, 1200, 2000, 3000, 4000, 5000, 6500]
light = {f"L{i}": pair(m) for i, m in enumerate(levels_e)}
dark = {"D0": pair(0)}                  # one matched dark pair, same exposure (flow A)
doc = ptc_points_from_stacks(light, dark, [{"light": k, "dark": "D0"} for k in light],
                             exposure_s=0.01, white_level=4095)
fit = fit_ptc(doc, mu_sat_dn=4000.0)["v"]
print("K_dn_per_e", round(fit["K_dn_per_e"], 4), " 1/K", round(fit["inv_K_e_per_dn"], 3))
print("resid_intercept_dn2", round(fit["resid_intercept_dn2"], 3), " used", fit["n_used"], fit["excluded"])
print("temporal_dark_noise_e_at_t", round(fit["temporal_dark_noise_e_at_t"], 3), fit["temporal_dark_noise_status"])
print("read_noise_e", fit["read_noise_e"], fit["read_noise_status"])
```

```text
K_dn_per_e 0.4972  1/K 2.011
resid_intercept_dn2 0.703  used 7 [{'point_id': 'L7', 'reason': 'fit_range'}]
temporal_dark_noise_e_at_t 4.043 measured
read_noise_e None not_available
```

모든 값은 시뮬레이션입니다. 가장 높은 점(순신호 3250 DN)은 선언된 순포화 4000 DN의 70 %를 넘으므로 제외됩니다. $K$는 시뮬레이션 값 0.5와 약 0.6 % 이내로 일치하며, 절편은 노이즈 플로어가 아니라 작은 잔차입니다. 다크 결과는 이 한 노출에서의 시간 암노이즈입니다(시뮬레이션에 암전류가 없으므로 여기서 참값은 4 e⁻). 흐름 A에서 리드 노이즈는 N/A로 남습니다. 노이즈의 백색성이 확인되지 않았으므로 신뢰 구간도 N/A입니다(기본값 `noise_whiteness_confirmed=False`).

## 7. 흔한 실수

| 실수 | 결과 |
|---|---|
| y축에 단일 프레임 분산을 사용 | $s^2$(DSNU, PRNU)가 포함되어 곡선이 위로 휩니다 |
| 흐름 B에서 다크 분산을 빼지 않음 | 기울기가 너무 큼, $K(1+\mu_I/I_p)$ |
| 모든 $t$에 최단 노출 다크 프레임을 사용 | 나머지 모든 점에서 $x$와 $u$가 틀립니다 |
| 절편을 암노이즈나 리드 노이즈로 사용 | 기댓값이 0이며 음수일 수도 있습니다 |
| 고정 노출 암노이즈를 리드 노이즈로 보고 | 암전류 샷 노이즈를 포함합니다. 리드 노이즈에는 $t\to0$(흐름 B)이 필요합니다 |
| 분산 최대점까지 피팅 | 비선형 점과 클리핑된 점이 들어갑니다. EMVA 포화의 0–70 %를 사용합니다 |
| 시간 필터링되었거나 압축된 프레임 | 프레임이 상관되어 $K$가 $(1-\rho)$만큼 낮게 편향됩니다 |
| 공통 모드 처리 방식이 다른 쌍 결과와 스택 결과를 비교 | 정의의 차이일 뿐인 겉보기 불일치 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 사용: §2.4–§2.5(식 (15)–(19)), §4.2(식 (32)), §6.5–§6.6(식 (50), (51)), §8.2(식 (65)), 부록 E.1.
- [R3] J. R. Janesick, *Photon Transfer: DN → λ*, SPIE Press, 2007. DOI 10.1117/3.725073. 서지 항목만 확인했습니다. 책은 읽지 않았으며, 이 페이지의 어떤 내용도 이 책의 특정 장이나 페이지에 귀속시키지 않습니다 **[검증 필요]**.

(4.32a), (4.36a), (4.37)과 흐름 B 반례는 이 장에서 유도한 것입니다. 하드웨어 측정은 하지 않았습니다.

---

[← 이전: 04.6 포아송-가우시안 모델](06_Poisson_Gaussian_Model.md) | [04 센서 노이즈](README.md) | [다음: 04.8 시스템 게인과 변환 게인 →](08_System_Gain_and_Conversion_Gain.md)
