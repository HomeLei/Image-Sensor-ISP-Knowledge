[English](../../en/04_Sensor_Noise/11_Noise_Parameter_Fitting.md) | [简体中文](../../zh-CN/04_Sensor_Noise/11_Noise_Parameter_Fitting.md) | **한국어**

# 04.11 노이즈 파라미터 피팅

광자 전달 곡선(04.7)의 품질은 거기에 들어가는 포인트와 거기서 나오는 회귀의 품질을 넘지 못합니다. 이 페이지에서는 프로토콜 C(밝은 쌍과 다크 쌍을 PTC 포인트로 변환), 그 포인트를 프로토콜 F로 넘기는 `ptc-points/1.0` 문서, 그리고 피팅 자체를 다룹니다. 피팅에는 EMVA 피팅 범위, OLS와 2패스 WLS, 이 프로젝트의 x 오차 게이트, 선형성 확인, 불확도, 두 PTC 흐름의 암노이즈 출력, 네 개의 Bayer 채널이 포함됩니다.

> **학습 목표**
>
> - 정합된 밝은 쌍과 다크 쌍으로 PTC 포인트를 만들고, 이를 변환 없이 `ptc-points/1.0` 문서로 피팅에 전달합니다.
> - EMVA 0–70 % 피팅 범위, 포화 및 캡처 품질에 따른 제외, 1 % x 오차 게이트(프로젝트 규칙)를 적용합니다.
> - OLS와 2패스 WLS 중에서 선택하고, 도구가 언제 대체 방법으로 돌아가는지, 언제 표준 오차가 N/A인지 압니다.
> - 고정 노출에서의 시간 암노이즈(흐름 A)와 $t\to0$으로 외삽한 리드 노이즈(흐름 B)를 구분하고, 절편에서 리드 노이즈를 읽지 않습니다.
> - 올바른 CFA 위상으로 R, Gr, Gb, B를 따로 피팅합니다.

## 1. 캡처에서 PTC 포인트로(프로토콜 C)

EMVA 광자 전달 관계 [R1, §2.4, 식 (15), p.10]는 시간 분산과 평균을 연결합니다.

$$
\sigma_y^2=\underbrace{K^2\sigma_d^2+\sigma_q^2}_{\text{offset}}+\underbrace{K}_{\text{slope}}\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.35}
$$

각 포인트 $i$는 **같은 노출 시간과 설정**을 가진 밝은 쌍과 다크 쌍으로 이루어집니다. 평균은 EMVA 식 (16)을, 시간 분산은 식 (18)의 두 프레임 차분을 사용합니다 [R1, §2.5, p.10] (04.7). 각 포인트는 이로부터 RAW 밝은 평균 $\mu_{L,i}$, RAW 다크 평균 $\mu_{D,i}$, 밝은 시간 분산 $v_{L,i}$와 다크 시간 분산 $v_{D,i}$를 기록하고, 다음을 유도합니다.

$$
x_i=\mu_{L,i}-\mu_{D,i},\qquad u_i=v_{L,i}-v_{D,i},\qquad E[u_i]=K\,x_i,\quad E[\text{intercept}]=0
\tag{4.35a}
$$

다크 **평균**을 차감하면 블랙 레벨과 평균 암신호가 제거되고, 다크 **분산**을 차감하면 리드 노이즈, 양자화 노이즈, 암전류 샷 노이즈가 제거됩니다. 둘 다 정합된 다크 쌍이 필요합니다.

| 흐름 | 변화시키는 것 | 다크 쌍 |
|---|---|---|
| A, `A_fixed_exposure` | 한 노출에서 조도를 변화 | 최소 한 쌍. 드리프트를 감시하기 위해 몇 단계마다 반복 촬영을 권장 |
| B, `B_fixed_irradiance` | 고정 조도에서 노출 시간을 변화(EMVA §6.5, 방법 I) | **노출마다** 정합된 한 쌍 [R1, §6.5, p.21]. 가장 짧은 노출의 다크 쌍으로 다른 노출의 쌍을 대신해서는 안 됨 |

EMVA는 최소 50개의 노출 단계(양산 테스트에서는 9개도 가능)와 단계당 두 프레임을 요구합니다 [R1, §6.5, p.21]. 이 프로젝트의 회귀 테스트는 규범적 주장 없이 최소 12단계를 사용하며, $L\ge32$ 프레임으로 찍은 대표 단계 세 개를 프레임 상관 검사(04.9)에 사용합니다.

## 2. 전달 문서 `ptc-points/1.0`

`ptc_points_from_stacks`(프로토콜 C)가 **출력**하고 `fit_ptc`(프로토콜 F)가 **입력**받는 것은 같은 문서이며, 그 사이에 어댑터는 없습니다. 문서의 JSON Schema(draft 2020-12)는 [`ptc-points.schema.json`](../../../examples/python/sensor_noise/ptc-points.schema.json)입니다.

| 수준 | 필드 |
|---|---|
| 최상위 | `schema` = `"ptc-points/1.0"`, `domain` = `"raw"`, `adc_lsb_dn` = 1, `white_level`, `ptc_flow`, `points`, 선택 항목 `saturation_reference` {`mean_light`, `dark_mean`, 0.001–0.002 범위의 `frac_at_white`} |
| 포인트 | `point_id`, `exposure_s`(유효 노출), `n_pixels`, 선택 항목 `n_pixels_dark`, `mean_light`, `light_temporal_variance`(이미 2로 나눈 값), `dark_mean`, `dark_temporal_variance`, `dark_pair_id`, `black_level`(엔지니어링 관례 B에서만), `frac_at_white`, `frac_at_zero`, `flags` |

모든 평균은 **블랙 레벨을 포함한 RAW 코드**입니다. 블랙 레벨이 이미 차감된 데이터는 거부되므로 블랙 레벨을 두 번 차감할 수 없습니다. 스키마는 구조와 타입을 고정합니다. 일부 규칙은 다른 필드에 의존하므로 도구가 실행 시간에 확인합니다.

- 평균은 선언된 화이트 레벨의 $[0,W]$ 안에 있어야 하며, 분산은 음수가 아니어야 합니다(`E_NEGATIVE_VARIANCE`).
- 다크 평균, 다크 분산, `dark_pair_id`는 함께 있거나 함께 없어야 합니다(없어도 되는 경우는 엔지니어링 관례 B뿐이며, 그 외에는 `E_NO_MATCHED_DARK`).
- 같은 `dark_pair_id`를 공유하는 포인트는 동일한 다크 필드를 가져야 합니다(`E_DARK_GROUP_INCONSISTENT`). 흐름 B에서는 하나의 다크 그룹을 여러 노출에 재사용할 수 없습니다.
- 흐름 A는 모든 포인트가 하나의 노출이어야 합니다(`E_CONVENTION_REQUIRES_FIXED_T`).
- 알 수 없는 플래그는 거부됩니다. 플래그가 없다고 해서 백색 노이즈가 증명되는 것은 아닙니다.

## 3. 피팅 범위, 제외, 선형성

![그림 4-5. PTC 피팅 범위](../../../assets/04_Sensor_Noise/fig4-5_ptc_fit_range.svg)

*그림 4-5. PTC 피팅 범위. 시뮬레이션. 합성 RAW 프레임 쌍(64 × 64 픽셀, 포인트당 두 프레임, K = 0.5 DN/e⁻, 양자화 전 b = 4 DN², 블랙 레벨 64, W = 4095)에서 순평균(DN)에 대한 다크 차감 시간 분산: 사용한 포인트, 순포화의 70 %를 넘어 제외된 포인트, OLS 피팅 직선, 0.1–0.2 % 규칙으로 찾은 포화 레벨. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

**EMVA 피팅 범위.** 게인 회귀는 최소값부터 포화의 70 %까지의 포인트, 즉 $0\le x_i\le0.7(\mu_{y.\text{sat}}-\mu_{y.\text{dark}})$를 사용하며, 오프셋과 기울기를 모두 미지수로 둡니다 [R1, §6.6, 식 (50), p.23]. 포화는 픽셀의 0.1–0.2 %가 최대값에 도달하는 평균입니다 [R1, §6.6, p.23]. 도구은 순포화를 `mu_sat_dn`에서, 없으면 `saturation_reference`에서, 그것도 없으면 `frac_at_white`가 0.001–0.002 범위에 있는 첫 포인트에서 가져옵니다. 어느 것도 없으면 피팅을 거부합니다. 식 (50)은 순평균으로 쓰여 있지만 뒤따르는 본문은 RAW 밝은 평균을 언급합니다. 두 방식은 다크 평균이 일정할 때만 같은 기울기를 줍니다. 이 프로젝트는 항상 순평균 $x_i$를 사용합니다.

**제외(프로젝트 규칙).** 다음 경우 포인트는 출력에는 남지만 피팅에서는 빠집니다.

- $x_i$가 피팅 범위 밖에 있음(`fit_range`).
- 밝은 픽셀의 0.2 % 넘게 $W$와 같거나, 플래그 `illumination_drift` 또는 `saturated`가 붙어 있음(`capture_quality`).
- x 오차 게이트를 통과하지 못함(`x_error`, 아래 참고).

품질 제외를 적용하지 않은 결과는 `unexcluded`로 보고되므로, 제외의 효과를 확인할 수 있습니다.

**x 오차 게이트(프로젝트 규칙).** 밝은 쌍과 다크 쌍이 독립이고, 프레임이 독립이며, 픽셀이 백색이고 분산이 같다면 $\mathrm{SE}(x_i)^2\approx v_{L,i}/(2n_{L,i})+v_{D,i}/(2n_{D,i})$입니다. $x_i\le0$이거나 $\mathrm{SE}(x_i)/x_i>1\,\%$인 포인트는 `W_X_ERROR`와 함께 제외되며, 정확히 1 %인 포인트는 유지됩니다. 조건이 확인되지 않으면 SE는 N/A이고 양수인 포인트는 `unverified`로 표시됩니다. 이 포인트는 엔지니어링 점추정에는 여전히 들어가지만, 게이트를 통과했다고 주장하지는 않습니다. 1 % 한계는 이 프로젝트의 엔지니어링 선택이며 EMVA 요구 사항이 아닙니다.

**선형성 확인.** EMVA는 0–70 % 범위에서 국소 기울기의 평균 상대 편차가 3 % 미만일 것을 요구하며, 국소 기울기를 3차 B-스플라인으로 계산합니다 [R1, 식 (51), p.23–24]. 본문은 "평균"이라고 하지만 인쇄된 식에는 $1/n$이 없으며, 이 프로젝트는 $1/n$이 있는 것으로 해석합니다. 도구은 대신 인접 포인트 간 차분을 사용합니다(`linearity_dev_simplified`, 3 %를 넘으면 `W_NONLINEAR`). 이 단순화한 확인은 EMVA의 확인이 아니며, EMVA §6.9의 5–95 % 응답 선형성과도 다른 검사입니다. 작은 ROI의 두 프레임 분산으로는 국소 기울기가 크게 흔들리므로, 정확히 선형인 모델의 데이터에서도 이 단순화 확인이 `W_NONLINEAR`를 낼 수 있습니다. 합성 워크플로 `examples/python/sensor_noise_workflow.py`(점당 96×96 픽셀)에서 이런 경우를 볼 수 있습니다. 3 % 임계값은 이 때문에 바꾸지 않습니다.

휘어진 PTC는 절편에도 나타납니다. $x=[100,400,900,1600]$, $u=0.5x+4+10^{-4}x^2$이면 `fit_ptc`는 기울기 0.6733, 절편 −37.44 DN², 단순화 편차 12.04 %, `W_NONLINEAR`, `W_NEGATIVE_INTERCEPT`를 반환합니다(이론). 음의 절편은 잘못된 모델의 증상이며, 음의 노이즈가 아닙니다.

## 4. OLS와 2패스 WLS

**OLS**가 기준선입니다. 각 $u_i$의 분산은 대략 $v_{L,i}^2$에 따라 커지므로, `method="wls_model"`은 플러그인 WLS 점추정을 제공합니다.

1. 게인 피팅에 사용한 **고유한** 다크 그룹에 대해 다크 분산을 풀링합니다:

    $$
    \bar v_D=\frac{\sum_g(n_{D,g}-1)v_{D,g}}{\sum_g(n_{D,g}-1)}
    $$

    여러 포인트가 재사용한 다크 쌍은 한 번만 계산합니다.
2. OLS에서 시작해 $\hat v_{L,i}=\hat Kx_i+\hat c+\bar v_D$를 예측하고 $w_i^{-1}=2\hat v_{L,i}^2/n_{L,i}+2\bar v_D^2/n_{D,i}$로 둡니다.
3. 다시 피팅하고 한 번 더 반복합니다(2패스).

다크 그룹이 불완전하거나 백색 노이즈가 확인되지 않은 경우(`dark_or_white_noise_unconfirmed`), 엔지니어링 아핀 피팅인 경우(`engineering_affine`), 또는 예측 분산이 양수가 아닌 경우(`nonpositive_prediction`), 도구은 `W_WLS_FALLBACK`과 사유를 표시하고 OLS로 돌아갑니다. 풀링한 다크 분산은 근사적인 작업용 가중치이며, 특히 노출마다 다크 분산이 다를 때 그렇습니다. GLS와 부트스트랩은 구현되어 있지 않습니다.

## 5. 불확도: 명시된 조건에서만

밝은 쌍과 다크 쌍이 독립이고, 픽셀이 독립이며, 노이즈가 가우시안에 가까우면 $\operatorname{Var}(u_i)\approx2v_{L,i}^2/n_{L,i}+2v_{D,i}^2/n_{D,i}$입니다(EMVA 식 (19)의 분산 형태). 다크 쌍을 공유하면 $u_i$들이 서로 상관됩니다. 따라서 계수 공분산은 다음과 같은 샌드위치 형태입니다.

$$
\begin{aligned}&(X^\top WX)^{-1}X^\top W\operatorname{Cov}(\mathbf u)\\&\quad WX(X^\top WX)^{-1}\end{aligned}
$$

여기서 공분산은 다음과 같습니다.

$$
\begin{aligned}\operatorname{Cov}(\mathbf u)&=\operatorname{diag}(\operatorname{Var}v_{L,i})\\&\quad+\sum_g\operatorname{Var}(v_{D,g})\mathbf 1_g\mathbf 1_g^\top\end{aligned}
$$

다크 그룹이 하나뿐이면 절편 분산에만 더해지고, 그룹이 여러 개이면 기울기에도 영향을 줍니다.

`K_se`, `K_ci95`(±1.96 SE), `resid_intercept_se`와 포인트별 SE는 `noise_whiteness_confirmed=True`이고, 모든 포인트에 픽셀 수, 다크 필드, `dark_pair_id`가 있으며, 어떤 포인트에도 `frame_correlation`, `row_noise`, `column_noise`, `spatial_correlation`이 붙어 있지 않을 때만 제공됩니다. 그렇지 않으면 이 값들은 `null`(N/A)이고 `ci_kind`도 `null`입니다. 이 플래그는 밝은 쌍과 다크 쌍이 독립이고, 각 쌍 안의 프레임이 독립이며, 픽셀이 공간적으로 백색이고 분산이 같다는 의미입니다. 도구가 이를 대신 검사해 줄 수는 없습니다.

## 6. 암노이즈: 흐름 A와 흐름 B

두 흐름은 서로 다른 다크 관련 양을 산출하며, 어느 쪽도 절편에서 나오지 않습니다.

| 출력 | 흐름 A(고정 노출) | 흐름 B(고정 조도) |
|---|---|---|
| `var_dark_dn2` | 그 노출에서 측정한 다크 분산의 풀링값 | 포인트마다 하나의 값 |
| `temporal_dark_noise_e_at_t` | 이 노출에서의 $\sqrt{v_D-\sigma_q^2}/K$. 암전류 샷 노이즈를 포함함 | `null` |
| `var_dark_dn2_t0` | `null` | 다크 분산을 $t\to0$으로 선형 외삽한 값. 서로 다른 노출이 **최소 3개** 필요하고 기울기와 절편이 음수가 아니어야 하며, 그렇지 않으면 `E_DARK_EXTRAPOLATION_FAILED`와 함께 `null` |
| `read_noise_e` | `null` (`not_available`) | $\sqrt{v_D(0)-\sigma_q^2}/K$ |

둘 다 실제 `quant_var_dn2`(기본값 1/12)로 EMVA 식 (53)을 사용합니다. 고유 ADC 스텝과 기본 양자화 분산에서 $0\le v_D<0.24$ DN²이면 상한 $0.40/K$만 얻습니다(EMVA 식 (54). 상태 `upper_bound`, `W_LOW_DARK_NOISE`). 다른 양자화 분산을 사용하는 경우 $v_D$가 그보다 작으면 값은 N/A입니다. `input_referred_total_floor_e` $=\sqrt{v_D}/K$는 양자화를 포함하므로 $\sigma_d$가 아닙니다.

**절편은 리드 노이즈가 아닙니다.** 다크 차감 후 절편의 기댓값은 0입니다. 이를 $\sqrt{(\text{intercept}-\sigma_q^2)}/K$에 넣으면 −1/12의 제곱근을 구하게 됩니다. 도구은 절편을 `resid_intercept_dn2`로 보고하며, 이는 블랙 레벨이나 다크의 불일치, 비선형성에 대한 진단값입니다. 음의 절편은 `W_NEGATIVE_INTERCEPT`를 발생시키며(SE를 구할 수 있으면 −1.96 SE 미만일 때만, SE가 N/A이면 모든 음수 값에 대해), 어떤 종류의 물리적 한계도 주지 않습니다.

**엔지니어링 아핀 피팅.** `fit_rule="engineering_affine"`은 $v_L$을 $x$에 대해(관례 A, 고정 노출 전용) 또는 $x^B=\text{mean\_light}-\text{black\_level}$에 대해(관례 B, 노출 0 페데스탈) 피팅하고 `a_dn`과 `b_affine_dn2`를 반환합니다. 이는 EMVA 결과가 아닙니다. 그 `b_affine_dn2`는 04.13의 `linear_float` 합성에 사용하는 측정된 디지털 $b$입니다.

요약 포인트 형식으로 정확한 모델 수치($v_L=0.5x+v_D$, 이론)에 대한 출력과 게이트를 보입니다.

```python
from sensor_noise.ptc_fitting import fit_ptc

def doc(rows, nd=65536, vd=4.0):               # rows: (net x, n_pixels), v_L = 0.5 x + v_D
    pts = [dict(point_id=f"P{i}", exposure_s=0.01, n_pixels=n, n_pixels_dark=nd,
                mean_light=64.0 + x, light_temporal_variance=0.5 * x + vd, dark_mean=64.0,
                dark_temporal_variance=vd, dark_pair_id="D0", frac_at_white=0.0,
                frac_at_zero=0.0) for i, (x, n) in enumerate(rows)]
    return dict(schema="ptc-points/1.0", domain="raw", adc_lsb_dn=1, white_level=4095,
                ptc_flow="A_fixed_exposure", points=pts)

f = fit_ptc(doc([(100, 65536), (400, 65536), (900, 65536), (1600, 65536)]),
            mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]
print("K = %.4f, intercept = %.4f DN^2, SE(u) at x = 1600: %.4f DN^2"
      % (f["K_dn_per_e"], f["resid_intercept_dn2"], f["u_se_dn2"][3]))
print("temporal dark noise at t: %.4f e- (%s), read_noise_e: %s, floor incl. quantization: %.4f e-"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"],
         f["input_referred_total_floor_e"]))

g = fit_ptc(doc([(99, 44), (100, 44), (101, 44), (0, 44), (-1, 44), (500, 65536), (1000, 65536)],
                nd=32, vd=16.0), mu_sat_dn=3000.0, noise_whiteness_confirmed=True)
print("x gate:", g["v"]["x_gate"])
print("x/SE(x) at 100: %.4f" % (100 / g["v"]["x_se_dn"][1]), " notes:", g["notes"])
```

출력:

```text
K = 0.5000, intercept = 0.0000 DN^2, SE(u) at x = 1600: 4.4416 DN^2
temporal dark noise at t: 3.9581 e- (measured), read_noise_e: None, floor incl. quantization: 4.0000 e-
x gate: ['excluded_x_error', 'used', 'used', 'excluded_x_error', 'excluded_x_error', 'used', 'used']
x/SE(x) at 100: 100.0000  notes: [['warn', 'W_X_ERROR', 'points[0]'], ['warn', 'W_X_ERROR', 'points[3]'], ['warn', 'W_X_ERROR', 'points[4]']]
```

$x=100$에서 상대 오차는 정확히 1 %이므로 포인트가 유지되고, $x=99$에서는 1.007 %이므로 제외되며, $x\le0$은 항상 제외됩니다. 다크 분산 4 DN²는 이 노출에서 3.9581 e⁻의 시간 암노이즈를 주며, 흐름 A이므로 `read_noise_e`는 `None`으로 남습니다.

## 7. Bayer 채널(프로토콜 E)

![그림 4-14. Bayer 채널 분리](../../../assets/04_Sensor_Noise/fig4-14_bayer_channels.svg)

*그림 4-14. Bayer 채널 분리. 개념. RGGB 모자이크를 R, Gr, Gb, B 플레인으로 분리합니다. 크롭이나 플립은 CFA 위상을 바꿉니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

EMVA는 반복되는 컬러 패턴의 각 픽셀 위치를 따로 분석하도록 요구합니다 [R1, §6.6, p.24; §6.7, p.25]. R, Gr, Gb, B는 각각 자신의 프로토콜 C와 F, 자신의 포화 판정, 그리고 자신의 $K$, $b$, DSNU, PRNU를 가집니다. CFA 위상은 헤더 필드 하나가 아니라 센서 좌표에서 유도하십시오. 홀수 개의 컬럼을 크롭하면 컬럼 위상이 바뀌고, 홀수 개의 로우를 크롭하면 로우 위상이 바뀌며, 짝수 크기 이미지의 플립이나 180° 회전은 위상 하나 또는 둘 다를 바꿉니다(RGGB 기준: $x$를 1 크롭 → GRBG, $y$를 1 크롭 → GBRG, 180° 회전 → BGGR). 폭이나 높이가 홀수이면 이 규칙이 달라집니다. ROI 원점은 짝수 좌표에 둡니다(프로젝트 관례). 그렇지 않으면 도구은 `E_SHAPE`를 반환합니다.

채널 간 일관성 확인은 프로젝트 규칙입니다. 불확도 범위 안에서 $K$가 같다는 것은 엔지니어링상의 기대일 뿐 보장이 아닙니다(디바이스에 따라 다름). Gr/Gb 평균 차이, 채널별 블랙 레벨, 그리고 로우 또는 컬럼 DSNU가 일부 채널에만 나타나는지도 함께 보십시오.

## 8. Python 예제

**흐름 A, 네 채널.** 프레임은 04.13의 RAW 합성으로 시뮬레이션합니다($K=0.5$ DN/e⁻, 양자화 전 $b=4$ DN², 블랙 레벨 64, $W=4095$). 256×256 RGGB, 다섯 개의 광량 레벨, 공유되는 다크 쌍 하나를 사용합니다. 이 합성 셋업의 순포화는 3000 DN으로 직접 주어지므로, 2500 DN의 포인트는 70 % 범위 밖에 있습니다.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

rng = np.random.Generator(np.random.PCG64(11))
def pair(x_dn):                                # two simulated RAW frames, 256 x 256, RGGB
    clean = np.full((256, 256), float(x_dn))
    return np.stack([synthesize(clean, output_mode="raw_quantized", K=0.5,
                                b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                rng=rng)["v"]["raw"] for _ in range(2)])
levels = [100, 400, 900, 1600, 2500]           # net signal in DN; flow A, fixed exposure
light = {f"L{i}": pair(x) for i, x in enumerate(levels)}
dark = {"D0": pair(0)}                         # one matched dark pair, shared by all points
pairing = [{"light": key, "dark": "D0"} for key in light]

for ch in ("R", "Gr", "Gb", "B"):
    doc = ptc_points_from_stacks(light, dark, pairing, exposure_s=0.01, white_level=4095,
                                 cfa="RGGB", channel=ch)          # ptc-points/1.0
    f = fit_ptc(doc, mu_sat_dn=3000.0)["v"]                       # OLS, whiteness unconfirmed
    print(ch, "K = %.4f DN/e-" % f["K_dn_per_e"],
          "intercept = %+.2f DN^2" % f["resid_intercept_dn2"],
          "used", f["n_used"], "excluded", [e["reason"] for e in f["excluded"]])
print("temporal dark noise at t: %.3f e- (%s), read_noise_e: %s"
      % (f["temporal_dark_noise_e_at_t"], f["temporal_dark_noise_status"], f["read_noise_e"]))
print("x gate:", f["x_gate"], " K_se:", f["K_se"])

w = fit_ptc(doc, mu_sat_dn=3000.0, method="wls_model", noise_whiteness_confirmed=True)["v"]
print("B, WLS: K = %.4f, 95 %% interval [%.4f, %.4f], gate %s"
      % (w["K_dn_per_e"], *w["K_ci95"], w["x_gate"][0]))
```

출력(시뮬레이션):

```text
R K = 0.5035 DN/e- intercept = -0.44 DN^2 used 4 excluded ['fit_range']
Gr K = 0.5001 DN/e- intercept = -1.35 DN^2 used 4 excluded ['fit_range']
Gb K = 0.5016 DN/e- intercept = -0.10 DN^2 used 4 excluded ['fit_range']
B K = 0.5021 DN/e- intercept = +0.24 DN^2 used 4 excluded ['fit_range']
temporal dark noise at t: 3.976 e- (measured), read_noise_e: None
x gate: ['unverified', 'unverified', 'unverified', 'unverified', 'unverified']  K_se: None
B, WLS: K = 0.5031, 95 % interval [0.4955, 0.5106], gate used
```

백색 여부가 확인되지 않으면 게이트는 `unverified`이고 SE도 없습니다. 마지막 피팅은 백색임을 선언하며, 여기서는 시뮬레이션의 구성상 참입니다. 실제 캡처에서는 04.9의 확인을 거쳐야 합니다. (4.35a)가 예측하는 대로 절편은 0 주위에 흩어집니다.

**흐름 B, 외삽에 의한 리드 노이즈.** 고정 조도(3000 e⁻/s), 암전류 60 e⁻/s, 노출마다 정합된 다크 쌍 하나씩을 가진 다섯 개의 노출, 채널 하나:

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize
from sensor_noise.flat_calibration import ptc_points_from_stacks
from sensor_noise.ptc_fitting import fit_ptc

K, I_p, I_d = 0.5, 3000.0, 60.0                # DN/e-, photo and dark e-/s (model values)
times = [0.2, 0.4, 0.6, 0.8, 1.0]              # flow B: fixed irradiance, varying exposure

def flow_b(seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    def pair(x_dn):
        clean = np.full((256, 256), x_dn)
        return np.stack([synthesize(clean, output_mode="raw_quantized", K=K,
                                    b_pre_quantization_dn2=4.0, bl_dn=64, white_level=4095,
                                    rng=rng)["v"]["raw"] for _ in range(2)])
    light = {f"L{t}": pair(K * (I_p + I_d) * t) for t in times}
    dark = {f"D{t}": pair(K * I_d * t) for t in times}   # one matched dark pair per exposure
    doc = ptc_points_from_stacks(light, dark, [{"light": f"L{t}", "dark": f"D{t}"} for t in times],
                                 exposure_s={f"L{t}": t for t in times}, white_level=4095,
                                 ptc_flow="B_fixed_irradiance")
    return fit_ptc(doc, mu_sat_dn=3000.0, noise_whiteness_confirmed=True)["v"]   # white by construction

for seed in (12, 13):                          # both seeds are shown, see the text below
    f = flow_b(seed)
    print("seed %d: K = %.4f DN/e-, 95 %% interval [%.4f, %.4f]" % (seed, f["K_dn_per_e"], *f["K_ci95"]))
    print("  dark variance per exposure:", [round(v, 2) for v in f["var_dark_dn2"]])
    print("  dark variance extrapolated to t = 0: %.3f DN^2" % f["var_dark_dn2_t0"])
    print("  read noise extrapolated from the dark pairs: %.3f e- (status %s)"
          % (f["read_noise_e"], f["read_noise_status"]))
    print("  temporal_dark_noise_e_at_t:", f["temporal_dark_noise_e_at_t"])
```

출력(시뮬레이션):

```text
seed 12: K = 0.5083 DN/e-, 95 % interval [0.5021, 0.5146]
  dark variance per exposure: [7.12, 10.11, 13.06, 16.09, 19.06]
  dark variance extrapolated to t = 0: 4.129 DN^2
  read noise extrapolated from the dark pairs: 3.957 e- (status measured)
  temporal_dark_noise_e_at_t: None
seed 13: K = 0.5006 DN/e-, 95 % interval [0.4944, 0.5068]
  dark variance per exposure: [7.1, 10.06, 13.1, 16.12, 19.2]
  dark variance extrapolated to t = 0: 4.036 DN^2
  read noise extrapolated from the dark pairs: 3.972 e- (status measured)
  temporal_dark_noise_e_at_t: None
```

예제는 두 시드의 결과를 일부러 모두 출력합니다. 이 예제는 처음에 시드 12만으로 작성되었습니다. 그 95 % 구간 [0.5021, 0.5146]은 참값 $K=0.5$를 포함하지 않았고, 이후 페이지를 구간이 참값을 포함하는 시드 13으로 바꾸었습니다. 시드 13만 보여 주면 이 선택이 가려지므로 두 결과를 모두 남깁니다. 성립 조건(백색 노이즈, 프레임 독립, 대표본 근사) 아래에서 만든 95 % 구간은 반복의 약 5 %에서 참값을 포함하지 않을 것으로 예상되며, 시드 두 개로는 이 포함률을 추정할 수 없습니다. 모델 다크 분산은 $4+1/12+15t$ DN²입니다(측정된 디지털 분산에는 시뮬레이션 RAW의 양자화가 포함됨). 따라서 $t=1$ s에서의 암노이즈는 리드 노이즈(모델값 4 e⁻)보다 분명히 큽니다. 리드 노이즈는 0 s 촬영으로 직접 잰 값이 아니라 정합된 다크 쌍에서 $t=0$으로 외삽한 값이며, 상태 `measured`는 측정한 다크 프레임에서 얻었다는 뜻입니다. 정합된 다크를 차감하면 암전류 샷 노이즈가 기울기에 들어가지 않습니다.

## 9. PTC 피팅 계산기

이 계산기는 브라우저에서 `fit_ptc`와 같은 규칙으로 요약 포인트를 피팅합니다: EMVA 0–70 % 범위, 제외, x 오차 게이트, 대체 경로가 있는 OLS 또는 2패스 WLS, 흐름 A와 흐름 B의 암노이즈 출력. 이미 측정되었거나 시뮬레이션된 포인트를 대상으로 동작합니다. 포인트에 저장된 품질 필드(`frac_at_white`, 플래그)는 사용하지만 프레임은 보지 못하므로, 캡처 품질을 직접 확인할 수는 없습니다. 표준 오차와 구간은 백색 노이즈가 선언되고 모든 그룹 필드가 있을 때만 표시되며, 그렇지 않으면 N/A입니다. 결과는 입력한 수치에 대한 분석이며, 센서 측정값이 아닙니다.

<div class="timing-calc noise-calc" data-noise-calculator="fit_ptc" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 10. 흔한 실수

| 실수 | 결과 |
|---|---|
| 흐름 B에서 $u=v_L-v_D$ 대신 $v_L$을 피팅함 | 암전류 샷 노이즈가 기울기에 들어감($K(1+\mu_I/I_p)$, 04.7) |
| 가장 짧은 노출의 다크 쌍을 모든 노출에 사용함 | 긴 노출에서 $x$와 $u$가 틀어짐 |
| 절편에서 리드 노이즈를 읽음 | 음수의 제곱근, 또는 의미 없는 값 |
| `temporal_dark_noise_e_at_t`를 리드 노이즈로 보고함 | 암전류 샷 노이즈가 리드 노이즈로 계산됨 |
| 블랙 레벨을 차감한 평균을 전달함 | 스키마에서 거부됨(`domain`은 `raw`여야 함) |
| WLS 풀링에서 재사용된 다크 쌍을 포인트마다 한 번씩 계산함 | 그 다크 측정에 과도한 가중치가 부여됨 |
| 조건을 확인하지 않고 `K_ci95`를 인용함 | 프레임이나 픽셀이 상관되어 있을 때 거짓 정밀도 |

## 11. 조건과 한계

- 선형 카메라, 하나의 게인, 변환 게인 모드, 비트 심도, 신호와 무관한 $K$. 고유 ADC 스텝만 지원(`adc_lsb_dn` = 1).
- 피팅 범위는 EMVA 요구 사항입니다. x 오차 게이트, 0.2 % 캡처 품질 한계, 단순화한 선형성 확인, x축에 순평균을 사용하는 것은 프로젝트 규칙입니다.
- 표준 오차는 명시된 조건에서의 플러그인 근사입니다. 이 버전에는 GLS, 부트스트랩, 변수 오차(errors-in-variables) 회귀가 없습니다.
- 이 페이지의 모든 수치는 이론 또는 시뮬레이션이며, 실제 센서에서 나온 것은 없습니다. 도구 출력은 EMVA 1288 결과가 아닙니다.

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. Eq. (50)의 x축 해석과 Eq. (51)의 $1/n$ 해석은 모호한 본문에 대한 이 프로젝트의 해석입니다.

---

[← 이전: 04.10 플랫 필드 캘리브레이션](10_Flat_Field_Calibration.md) | [04 센서 노이즈](README.md) | [다음: 04.12 SNR과 다이내믹 레인지 →](12_SNR_and_Dynamic_Range.md)
