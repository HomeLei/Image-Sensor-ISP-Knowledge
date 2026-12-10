[English](../../en/04_Sensor_Noise/08_System_Gain_and_Conversion_Gain.md) | [简体中文](../../zh-CN/04_Sensor_Noise/08_System_Gain_and_Conversion_Gain.md) | **한국어**

# 04.8 시스템 게인과 변환 게인

센서 분야에서 "게인"은 적어도 네 가지 서로 다른 대상을 가리킵니다. µV/e⁻ 단위의 플로팅 디퓨전 변환 게인, PTC로 측정하는 DN/e⁻ 단위의 전체 시스템 게인 $K$, 많은 도구가 "게인"이라고 부르는 그 역수 $1/K$(e⁻/DN), 그리고 아날로그 게인과 디지털 게인 설정입니다. ISO 감도는 또 다른 개념입니다. 이 페이지에서는 이들을 구분하고, 체인의 어떤 요소가 $K$를 바꾸는지, 아날로그 게인과 디지털 게인이 노이즈 파라미터에 어떻게 다르게 작용하는지를 보이며, RAW 데이터가 보여 줄 수 있는 범위를 넘어서는 주장을 하지 않고 고 변환 게인 모드와 저 변환 게인 모드(HCG/LCG)를 비교하는 방법을 설명합니다.

> **학습 목표**
>
> - CG [µV/e⁻], $K$ [DN/e⁻], $1/K$ [e⁻/DN]를 구분하고, 모든 게인 값에 단위를 함께 적습니다.
> - RAW 데이터로는 $K$만 얻을 수 있으며, 플로팅 디퓨전 변환 게인 자체는 결코 얻을 수 없다는 점을 압니다.
> - 아날로그 게인, 디지털 게인, 변환 게인 전환이 $a$와 $b$를 어떻게 바꾸는지 예측합니다.
> - 서로 독립적인 두 비율 추정값으로 HCG와 LCG를 비교하고, 결합 다이내믹 레인지를 게이트 조건이 붙은 이론적 상한으로 해석합니다.

## 1. 세 가지 양, 세 가지 단위

$$
K\ [\text{DN/e}^-],\qquad \frac1K\ [\text{e}^-/\text{DN}],\qquad
\sigma_{e}=\frac{\sigma_{\text{DN}}}{K},\ \ \sigma^2_e=\frac{\sigma^2_\text{DN}}{K^2}
\tag{4.39}
$$

| 양 | 기호 | 단위 | 정의되는 곳 | RAW만으로 측정 가능 여부 |
|---|---|---|---|---|
| 플로팅 디퓨전의 변환 게인 | $\mathrm{CG}_\text{FD}=q/C_\text{FD}$ | V/e⁻ (보통 µV/e⁻) | 픽셀 회로(02장) | 불가 |
| 전체 시스템 게인 | $K$ | DN/e⁻ | EMVA §2.1, 식 (5) [R1]; PTC 기울기(04.7) | **가능** |
| 시스템 게인의 역수 | $1/K$ | e⁻/DN | DN을 전자 수로 환산 | 가능, $1/K$로서 |
| 아날로그 / 디지털 게인 설정 | $G_\text{a}$, $G_\text{d}$ | × | 센서 레지스터(03장, (3.15)) | 상대값만 가능 |
| ISO 설정 | – | – | 카메라 출력 노출 지수(ISO 12232, 이 장에서는 원문을 읽지 않음 [R12]) | 불가. $G_\text{a}$, $G_\text{d}$, CG 모드에 대한 벤더 매핑 |

이 장에서는 항상 EMVA의 $K$를 사용합니다. 일부 문헌과 도구은 $1/K$를 "게인" 또는 "변환 게인"이라고 부르므로, 단위가 없는 값은 모호합니다. $K=0.5$ DN/e⁻에서 4 DN rms의 노이즈는 8 e⁻ rms이며, $1/K=2$ e⁻/DN입니다.

## 2. 게인 체인

![그림 4-1. 신호 체인](../../../assets/04_Sensor_Noise/fig4-1_signal_chain.svg)

*그림 4-1. 개념: 광자 → e⁻ (η, 샷 노이즈) → 플로팅 디퓨전 전압(CG, 리드 노이즈) → 아날로그 게인 → ADC(양자화, 클리핑) → 디지털 게인 → 블랙 레벨 → RAW. 광자, e⁻, V, DN 단계의 노이즈 주입 지점을 함께 표시합니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

이상적인 선형 체인에서는 다음과 같습니다.

$$
K=\underbrace{\frac{q}{C_\text{FD}}}_{\mathrm{CG}_\text{FD}}\cdot A_\text{SF}\cdot G_\text{a}\cdot G_\text{ADC}\cdot G_\text{d}
\tag{4.38}
$$

| 인자 | 의미 | 단위 |
|---|---|---|
| $q/C_\text{FD}$ | 플로팅 디퓨전에서 전자 하나당 전압 스텝(이상적인 커패시터) | V/e⁻ |
| $A_\text{SF}$ | 소스 팔로워 전압 게인(< 1) | V/V |
| $G_\text{a}$ | 아날로그 게인(컬럼 앰프 또는 ADC 램프 기울기) | V/V |
| $G_\text{ADC}$ | ADC 변환 계수 | DN/V |
| $G_\text{d}$ | 디지털 게인 | DN/DN |

기본 전하의 SI 값 [R13]을 사용하면 $C_\text{FD}=1$ fF에서 $q/C_\text{FD}=160.2$ µV/e⁻가 됩니다(이론, 산술 예시이며 특정 디바이스가 아님). (4.38)은 **어떤** 인자가 $K$를 바꾸는지만 보여 줍니다. 일부 아키텍처에서는 아날로그 게인이 ADC 램프로 구현되므로 $G_\text{a}$와 $G_\text{ADC}$를 분리할 수 없습니다. "변환 게인을 xx µV/e⁻로 측정했다"라는 주장에는 RAW 데이터 외에 ADC와 아날로그 체인의 전압 전달 특성이 필요합니다. 그렇지 않다면 측정한 것은 $K$입니다.

## 3. 아날로그 게인과 디지털 게인은 노이즈에 다르게 작용한다

아날로그 게인 앞에서 더해지는 노이즈를 $\sigma_\text{pre}$(e⁻), 아날로그 게인 뒤이자 디지털 게인 앞에서 더해지는 노이즈를 $\sigma_\text{post}$(ADC DN)라 하고, $K=K_0G_\text{a}G_\text{d}$라고 둡니다. 이 2단 모델은 이 장의 설계 모델이며 EMVA 규칙이 아닙니다.

$$
a=K_0G_\text{a}G_\text{d},\qquad
b=(K_0G_\text{a}G_\text{d})^2\sigma_\text{pre}^2+G_\text{d}^2\big(\sigma_\text{post}^2+\tfrac1{12}\big)
$$

- **디지털 게인**은 04.6의 스케일링 법칙 (4.29)에 따라 $a$를 $G_\text{d}$배, $b$를 $G_\text{d}^2$배로 스케일합니다. 입력 환산 노이즈는 변하지 않으므로 디지털 게인은 SNR을 개선하지 않습니다.
- **아날로그 게인**은 $a$를 $G_\text{a}$배로 스케일하지만, $b$는 $G_\text{a}^2$보다 느리게 증가합니다. 게인 이후의 노이즈는 입력으로 환산할 때 더 큰 게인으로 나뉘기 때문입니다:

    $$
    \begin{aligned}\sigma_d^2&=\sigma_\text{pre}^2\\&\quad+(\sigma_\text{post}^2+1/12)/(K_0G_\text{a})^2\end{aligned}
    $$

    이것이 높은 아날로그 게인이나 HCG가 입력 환산 노이즈를 낮추는 이유입니다(03.5).
- **변환 게인 전환**은 $C_\text{FD}$를 바꾸므로 $K$를 바꾸고, $b$도 모드별로 캘리브레이션해야 하는 방식으로 바꿉니다(§4).

Brooks 등은 같은 구조인 $\lambda_\text{shot}=g_dg_a$와 $\lambda_\text{read}=g_d^2\sigma_r^2$를 사용합니다(arXiv 버전, §3.1, 식 (2)) [R7]. Wei 등은 이 구조를 가정하지 않고, 대신 $\log\sigma$를 $\log K$에 대해 경험적으로 회귀합니다(arXiv v2, §3.2, 식 (7)) [R5].

```python
from math import sqrt
from sensor_noise.exposure_normalization import normalize_exposure

q = 1.602176634e-19                          # elementary charge [C], SI defined value
print("q / 1 fF =", round(q / 1e-15 * 1e6, 7), "uV/e-")

K = 0.5                                      # DN/e-, from a PTC slope
print("1/K =", 1 / K, "e-/DN;  4 DN rms =", 4 / K, "e- rms")

K0, s_pre, s_post = 0.5, 1.5, 2.0            # two-stage model parameters (Theory)
def two_stage(Ga, Gd):
    a = K0 * Ga * Gd
    return a, a**2 * s_pre**2 + Gd**2 * (s_post**2 + 1 / 12)
for Ga, Gd in [(1, 1), (2, 1), (4, 1), (1, 2)]:
    a, b = two_stage(Ga, Gd)
    print(f"Ga={Ga} Gd={Gd}: a={a:.2f} DN, b={b:.4f} DN^2, input-referred {sqrt(b) / a:.4f} e-")

a1, b1 = two_stage(1, 1)
v = normalize_exposure(a1, b1, operation="digital_scale", k=2)["v"]
print("digital gain 2 via (4.29): a' =", v["a_prime_dn"], " b' =", round(v["b_prime_dn2"], 4))
```

```text
q / 1 fF = 160.2176634 uV/e-
1/K = 2.0 e-/DN;  4 DN rms = 8.0 e- rms
Ga=1 Gd=1: a=0.50 DN, b=4.6458 DN^2, input-referred 4.3108 e-
Ga=2 Gd=1: a=1.00 DN, b=6.3333 DN^2, input-referred 2.5166 e-
Ga=4 Gd=1: a=2.00 DN, b=13.0833 DN^2, input-referred 1.8085 e-
Ga=1 Gd=2: a=1.00 DN, b=18.5833 DN^2, input-referred 4.3108 e-
digital gain 2 via (4.29): a' = 1.0  b' = 18.5833
```

아날로그 게인 2와 디지털 게인 2는 같은 $K=1$ DN/e⁻를 주지만, $b$는 6.33 DN² 대 18.58 DN²이고, 입력 환산 노이즈는 2.52 e⁻ 대 변하지 않은 4.31 e⁻입니다(이론, 예시 파라미터). 따라서 $K$가 같은 두 설정이라도 노이즈 캘리브레이션은 각각 따로 해야 합니다.

## 4. HCG와 LCG

듀얼 변환 게인 픽셀은 플로팅 디퓨전을 작은 커패시턴스(HCG: 큰 $K$, 낮은 입력 환산 노이즈, 전자 기준으로 작은 포화)나 큰 커패시턴스(LCG: 작은 $K$, 더 큰 포화)로 읽습니다. 적어도 하나의 공개된 벤더 페이지는 하나의 장노출을 HCG와 LCG로 읽어 두 결과를 결합하는 제품 방식을 설명합니다 [R14]. 그 페이지는 디바이스 파라미터를 제시하지 않으며, 두 읽기가 같은 전하 패킷을 사용한다고 명시하지도 않습니다. 퓨전 전략은 09장에서 다루며, 이 페이지는 각 모드의 **노이즈 캘리브레이션**을 다룹니다.

### 4.1 서로 독립적인 두 비율 추정값

$$
r_K=\frac{K_H}{K_L}\ \ (\text{ratio of the two PTC slopes}),\qquad
r_R=\frac{\mu_{y,H}-\mu_{y.\text{dark},H}}{\mu_{y,L}-\mu_{y.\text{dark},L}}\ \ (\text{response ratio at one exposure})
\tag{4.40}
$$

일반적으로 $r_R=r_K\,\mu_{e,H}/\mu_{e,L}$입니다. 따라서 $r_R=r_K$로 일치한다는 것은 두 읽기의 **기댓값** 광전자 수가 같다는 것만 보여 줍니다. 기댓값 전자 수가 같은 서로 독립적인 두 노출도 같은 비율을 줍니다. "같은 전하 패킷"이라는 주장에는 별도의 근거(공개된 타이밍 또는 동일 프레임 상관 측정)가 필요합니다. $r_K$는 시스템 게인의 비율이며 아날로그 게인과 디지털 게인을 포함하므로, RAW 데이터만으로는 플로팅 디퓨전 변환 게인의 비율로 바꿀 수 없습니다. 각 모드의 모든 게인 설정과 유효 노출을 기록하십시오(프로토콜 D).

$r_R$의 표준 오차에는 짝지어진 신호의 공분산이 포함되어야 합니다:

$$
\begin{aligned}\operatorname{Var}(\hat r)&\approx r^2\,[v_X/X^2+v_Y/Y^2\\&\qquad-2c_{XY}/(XY)]\end{aligned}
$$

비율 검정 $|r_K-r_R|\le3\sqrt{u_{rK}^2+u_{rR}^2-2\,\mathrm{cov}}$(계수 3은 프로젝트 규칙)는 "같은 비율과 양립함" 또는 "양립하지 않음"만 말할 수 있으며, 같음을 증명하지는 않습니다. 공분산이 주어지지 않으면 도구은 두 추정값을 서로 독립으로 가정했다고 표시합니다.

```python
from sensor_noise.conversion_gain import compare_conversion_gain

common = dict(bl_dn=256, white_level=4095, analog_gain=1.0, digital_gain=1.0, exposure_s_effective=0.01)
H, L = dict(K=2.0, sigma_d_e=1.5, **common), dict(K=0.5, sigma_d_e=4.0, **common)
for r_R in (4.0, 5.0, 2000 / 520):
    v = compare_conversion_gain(H, L, r_R=r_R, u_rK=0.02, u_rR=0.03)["v"]
    print(f"r_R={r_R:.6f}: {v['ratio_status']}, mu_e_H/mu_e_L={v['mu_e_ratio_H_over_L']:.4f},",
          "assumed independent:", v["ratio_estimates_assumed_independent"])
for cov in (0.8, 0.0):
    v = compare_conversion_gain(H, L, signal_H=2000, signal_L=500, var_H=4, var_L=0.25, cov_HL=cov)["v"]
    print(f"cov_HL={cov}: r_R={v['r_R']}, SE={v['r_R_se']:.10f}")
```

```text
r_R=4.000000: compatible_with_equal_ratio, mu_e_H/mu_e_L=1.0000, assumed independent: True
r_R=5.000000: not_compatible, mu_e_H/mu_e_L=1.2500, assumed independent: True
r_R=3.846154: not_compatible, mu_e_H/mu_e_L=0.9615, assumed independent: True
cov_HL=0.8: r_R=4.0, SE=0.0025298221
cov_HL=0.0: r_R=4.0, SE=0.0056568542
```

여기서는 같은 프레임에서 읽은 신호의 양의 공분산을 무시하면 SE가 두 배 이상이 됩니다.

### 4.2 LCG를 HCG 스케일로 맞추기

LCG 데이터에 $r_K$를 곱하는 것은 결정론적 스케일 (4.29)입니다.

$$
a'=r_K\,K_L=K_H,\qquad b'=r_K^2\,b_L
\tag{4.41}
$$

이 스케일링 후에는 샷 노이즈 항이 두 모드에서 같지만(같은 전자 수), LCG의 바닥 $b'$가 더 큽니다. 광전자를 공유하는 두 브랜치의 노이즈는 양의 상관을 가지므로, 퓨전에서 이들을 독립인 것처럼 가중할 수 없습니다(09장).

### 4.3 예시와 결합 다이내믹 레인지

실제 센서가 아닌 모델 파라미터: 12비트, $\mathrm{BL}=256$, $W=4095$. HCG $K_H=2$ DN/e⁻, $\sigma_{d,H}=1.5$ e⁻. LCG $K_L=0.5$ DN/e⁻, $\sigma_{d,L}=4$ e⁻. 두 모드의 포화는 모두 ADC로 결정된다고 가정합니다: $(W-\mathrm{BL})/K$.

![그림 4-10. HCG와 LCG](../../../assets/04_Sensor_Noise/fig4-10_hcg_lcg.svg)

*그림 4-10. 이론: HCG(K = 2, σ_d = 1.5 e⁻, 포화 1919.5 e⁻)와 LCG(K = 0.5, σ_d = 4 e⁻, 포화 7678 e⁻)의 전자 수에 따른 SNR, 선형 범위, 1800 e⁻에서의 전환, SNR 목표 40. 실제 센서가 아닌 모델 파라미터입니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

이상적인 결합 DR은 HCG의 노이즈 바닥과 LCG의 포화를 사용합니다: $20\log_{10}(\mu_{e.\text{sat},L}/\mu_{e.\min,H})$(DR 정의는 04.12 참고). 이는 **이론적 상한**입니다. 도구은 다음 조건이 모두 충족될 때만 이 값을 보고하며, 그렇지 않으면 N/A와 함께 아래 순서에서 **처음** 실패한 상태를 반환합니다.

| 순서 | 상태 | 실패한 조건 |
|---|---|---|
| 1 | `missing_inputs` | 선형 범위, 출처가 명시된 포화 끝점, 전환점, SNR 목표 또는 광 도메인 명시가 누락됨 |
| 2 | `light_domain_unconfirmed` | 두 모드가 같은 입력광을 본다는 것이 확인되지 않음 |
| 3 | `invalid_endpoints_or_ranges` | 범위가 음수이거나, 유한하지 않거나, 순서가 맞지 않거나, 해당 브랜치의 포화보다 위에 있음 |
| 4 | `no_overlap` | 두 선형 범위가 겹치지 않음 |
| 5 | `switch_at_or_above_saturation` | 전환점이 두 포화 끝점보다 엄격하게 아래에 있지 않음 |
| 6 | `switch_outside_overlap` | 전환점이 선형 범위의 겹침 구간 밖에 있음 |
| 7 | `lcg_snr_below_target` | 전환점에서 LCG가 SNR 목표에 도달하지 못함 |
| – | `ideal_upper_bound` | 모든 조건 충족. 끝점 출처와 함께 값을 보고함 |

결합 상태와 관계없이 각 모드의 독립적인 결과는 항상 보고됩니다.

```python
from sensor_noise.conversion_gain import compare_conversion_gain

common = dict(bl_dn=256, white_level=4095, analog_gain=1.0, digital_gain=1.0, exposure_s_effective=0.01)
H = dict(K=2.0, sigma_d_e=1.5, **common)     # model parameters, not a real sensor
L = dict(K=0.5, sigma_d_e=4.0, **common)
r = compare_conversion_gain(H, L, switch_e=1919.5)
v = r["v"]
for m in ("H", "L"):
    x = v[m]
    print(m, "b", round(x["b_dn2"], 6), "floor", round(x["floor_e"], 6), "sat", x["mu_e_sat"],
          "mu_e_min", round(x["mu_e_min"], 6), "DR", round(x["dr_db"], 4), x["capacity_source"])
print("r_K", v["r_K"], " LCG on HCG scale: a'", v["lcg_norm_a_dn"], " b'", round(v["lcg_norm_b_dn2"], 6))
print("SNR at 1919.5 e-:", round(v["snr_switch_hcg"], 4), round(v["snr_switch_lcg"], 4), "step", round(v["snr_step_db"], 4), "dB")
print(v["combined_status"], v["dr_combined_ideal_db"], r["notes"])

Ht = dict(H, mu_e_sat=1919.5, capacity_source="adc_top_theory")   # declared theoretical end points
Lt = dict(L, mu_e_sat=7678.0, capacity_source="adc_top_theory")
gate = dict(linear_range_e_H=[3, 1900], linear_range_e_L=[20, 7600], same_light_domain=True)
cases = [("switch 1800, target 40", dict(switch_e=1800, snr_target=40)),
         ("switch 1800, target 50", dict(switch_e=1800, snr_target=50)),
         ("switch 1910 (above HCG linear end)", dict(switch_e=1910, snr_target=40)),
         ("light domain not confirmed", dict(switch_e=1800, snr_target=40, same_light_domain=False)),
         ("LCG range [2000, 7600]", dict(switch_e=1800, snr_target=40, linear_range_e_L=[2000, 7600]))]
for name, extra in cases:
    v = compare_conversion_gain(Ht, Lt, **{**gate, **extra})["v"]
    db = v["dr_combined_ideal_db"]
    print(f"{name}: {v['combined_status']}, {None if db is None else round(db, 4)}")
```

```text
H b 9.083333 floor 1.506928 sat 1919.5 mu_e_min 2.087713 DR 59.2703 assumed_adc_limited
L b 4.083333 floor 4.041452 sat 7678.0 mu_e_min 4.572264 DR 64.5023 assumed_adc_limited
r_K 4.0  LCG on HCG scale: a' 2.0  b' 65.333333
SNR at 1919.5 e-: 43.7862 43.6269 step 0.0317 dB
missing_inputs None [['info', 'I_ASSUMED_ADC_LIMITED']]
switch 1800, target 40: ideal_upper_bound, 71.3115
switch 1800, target 50: lcg_snr_below_target, None
switch 1910 (above HCG linear end): switch_outside_overlap, None
light domain not confirmed: light_domain_unconfirmed, None
LCG range [2000, 7600]: no_overlap, None
```

모든 값은 이론값입니다. 각 모드 단독으로는 59.3 dB와 64.5 dB이며, 게이트를 통과한 결합값은 최대 71.3 dB입니다. 전환점 1800 e⁻에서 LCG의 SNR은 42.24이므로 목표 40은 통과하고 50은 실패합니다. HCG 포화점에서는 샷 노이즈가 지배적이므로 두 모드 간 SNR 단차가 0.03 dB에 불과합니다. 다른 파라미터에서는 단차가 클 수 있습니다. 이 상한은 같은 전하 패킷, 같은 QE, ADC로 제한되는 포화(플로팅 디퓨전이 먼저 차면 $\mu_{e.\text{sat}}$가 더 작아짐), PRNU 없음을 가정하며, 검증된 선형 범위 밖의 신호는 다루지 않습니다.

## 5. 대화형 계산기

아래 계산기는 별도로 캘리브레이션한 두 모드를 각 모드의 $K$, $\sigma_d$, 블랙 레벨, 화이트 레벨 및 선택적인 포화 값으로 비교합니다. 모드별 $b$, 입력 환산 노이즈 바닥, $\mu_{e.\min}$과 DR, 비율 $r_K$, HCG 스케일로 옮긴 LCG 파라미터, 전환점에서의 SNR을 계산합니다. 이론 전용입니다. 포화는 기본적으로 ADC 한계로 설정됩니다(가정값으로 표시). 결합 DR은 모든 게이트 입력이 주어지고 유효할 때만 이론적 상한으로 표시되며, 그렇지 않으면 §4.3 표에서 처음 실패한 상태와 함께 N/A를 표시합니다. 비율 검정은 양립 여부만 보고하며, 같음이나 공유 전하 패킷을 보고하지는 않습니다.

<div class="timing-calc noise-calc" data-noise-calculator="compare_conversion_gain" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 6. 흔한 실수

| 실수 | 올바른 해석 |
|---|---|
| PTC 기울기를 "µV/e⁻ 단위의 변환 게인"으로 보고함 | 기울기는 DN/e⁻ 단위의 $K$이다. µV/e⁻에는 ADC 전압 전달 특성이 필요하다 |
| 단위 없이 "게인 = 2"라고 인용함 | $K$, $1/K$ 또는 설정값일 수 있다. 항상 DN/e⁻, e⁻/DN 또는 ×를 명시한다 |
| ISO 숫자로 $K$를 계산함 | ISO는 벤더가 정한 설정에 매핑된다. 각 설정을 캘리브레이션한다 |
| 디지털 게인이 입력 환산 노이즈를 낮출 것으로 기대함 | 디지털 게인은 $a$와 $b$를 $k$와 $k^2$로 스케일한다. 같은 광량에서 SNR은 변하지 않는다 |
| $K$가 같은 두 설정에 하나의 노이즈 캘리브레이션을 재사용함 | 아날로그 게인과 디지털 게인은 서로 다른 $b$를 준다 |
| $r_R=r_K$를 공유 전하 패킷의 증거로 해석함 | 기댓값 전자 수가 같다는 것만 보여 준다 |
| 게이트 없이 HCG/LCG 결합 DR을 인용함 | 이는 겹침 구간 안에서, 두 포화 끝점 아래에서, LCG SNR 목표가 충족될 때만 유효한 상한이다 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 사용한 부분: §2.1, Eq. (5).
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI 10.1109/CVPR42600.2020.00283; arXiv:2003.12751v2. arXiv v2 본문(§3)만 읽었습니다.
- [R7] T. Brooks, B. Mildenhall, T. Xue, J. Chen, D. Sharlet, J. T. Barron, "Unprocessing Images for Learned Raw Denoising," CVPR 2019, pp. 11028–11037(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI 10.1109/CVPR.2019.01129; arXiv:1811.11127. §3.1의 arXiv 본문만 읽었습니다.
- [R12] ISO 15739 and ISO 12232. 원문에 접근하지 않았으며, 어떤 조항도 인용하지 않습니다 **[검증 필요: ISO 12232]**.
- [R13] BIPM, 26th CGPM (2018), Resolution 1, "On the revision of the International System of Units (SI)". <https://www.bipm.org/en/-/resolution-cgpm-26-1>. 기본 전하 $e=1.602\,176\,634\times10^{-19}$ C(정의값).
- [R14] Sony Semiconductor Solutions, "Hybrid Frame-HDR (HF-HDR)". <https://www.sony-semicon.com/en/technology/mobile/hf-hdr.html>. 그러한 제품 방식이 존재한다는 점만 뒷받침합니다. 디바이스 파라미터를 제시하지 않으며, 공유 전하 패킷도 명시하지 않습니다.

게인 체인 (4.38), 2단 모델, 비율 관계, 결합 DR 게이트는 이 장에서 유도한 것입니다. 하드웨어 측정은 하지 않았습니다.

---

[← 이전: 04.7 광자 전달 곡선](07_Photon_Transfer_Curve.md) | [04 센서 노이즈](README.md) | [다음: 04.9 다크 프레임 캘리브레이션 →](09_Dark_Frame_Calibration.md)
