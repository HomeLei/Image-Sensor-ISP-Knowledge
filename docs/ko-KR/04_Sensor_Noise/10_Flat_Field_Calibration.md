[English](../../en/04_Sensor_Noise/10_Flat_Field_Calibration.md) | [简体中文](../../zh-CN/04_Sensor_Noise/10_Flat_Field_Calibration.md) | **한국어**

# 04.10 플랫 필드 캘리브레이션

플랫 필드는 균일하게 조명되고 초점이 흐려진 타깃을 찍은 프레임 스택입니다. 그 평균 이미지는 각 픽셀이 같은 빛에 얼마나 강하게 응답하는지, 즉 광응답 불균일성(PRNU)을 보여 줍니다. 이 페이지에서는 플랫 스택과 다크 스택으로부터 PRNU 값과 픽셀별 게인 맵을 구하는 방법(프로토콜 B), 공개된 두 흐름이 각각 무엇을 차감하는지, 어떤 보정에 백색 노이즈 확인이 필요한지, 그리고 게인 맵이 왜 자동으로 센서 특성이 되지는 않는지를 설명합니다.

> **학습 목표**
>
> - PRNU 흐름 A(공간 분산을 따로 구함, EMVA 경로)와 흐름 B(픽셀 단위 다크 템플릿, 엔지니어링 방법)를 구분하고, DSNU를 두 번 차감하지 않습니다.
> - EMVA 하이패스 필터, 9셀 가장자리 크롭, 유한 ROI 중심화 계수 $c_R(H)$를 측정한 분산과 같은 도메인에서 적용합니다.
> - 시간 잔차 보정이 N/A가 되는 조건을 말할 수 있고, 밝은 스택과 다크 스택의 백색 노이즈 확인을 따로 유지합니다.
> - 게인 맵(보정 승수)과 응답 맵을 구분하고, 게인 맵과 함께 템플릿 노이즈를 보고합니다.
> - 패턴 상관 진단과 타일 균일도 대리 지표를 기술적(記述的) 엔지니어링 힌트로 해석합니다.

## 1. 플랫 스택에 담긴 것

픽셀 $i$의 평균 플랫 이미지와 평균 다크 이미지를 다음과 같이 씁니다.

$$
\begin{aligned}F_i&=\mu_\text{net}(1+p_i)+d_i\\&\quad+\text{temporal residual}\\D_i&=d_i+\text{temporal residual}\end{aligned}
$$

여기서 $p$는 PRNU 패턴(상대값), $d$는 블랙 레벨을 포함한 다크 패턴(DSNU), $\mu_\text{net}$은 평균 순신호입니다. EMVA 1288은 두 불균일성을 모두 하이패스 필터링한 평균 이미지에서 정의합니다 [R1, §8.3, 식 (66)(67), p.30].

$$
\mathrm{DSNU}_{1288}=\frac{s_{y.\text{dark}}}{K}\ [\text{e}^-],\qquad
\mathrm{PRNU}_{1288}=\frac{\sqrt{s^2_{y.50}-s^2_{y.\text{dark}}}}{\mu_{y.50}-\mu_{y.\text{dark}}}\ [\%]
\tag{4.21, 4.22}
$$

$$
s_y^2=s^2_{y.\text{dark}}+\mathrm{PRNU}_{1288}^2\,(\mu_y-\mu_{y.\text{dark}})^2
\tag{4.23}
$$

(4.23)은 EMVA 식 (68) [R1, §8.5, p.30]입니다. 공간 분산은 신호의 **제곱**에 비례해 증가하고, 시간 샷 분산은 선형으로만 증가합니다(04.5, 04.7). 이 식은 다크 패턴과 광응답 패턴 사이의 공분산을 무시합니다.

평균 이미지에도 시간 노이즈가 여전히 남아 있습니다. 독립적인 $L$개 프레임에 대해 측정한 공간 분산은 $\sigma_y^2/L$만큼 과대합니다 [R1, 식 (36), p.14].

$$
s^2_{y.\text{stack}}=s^2_{y.\text{measured}}-\sigma_y^2/L
\tag{4.19}
$$

**데이터(프로토콜 B).** 포화의 약 50 %에서 $L_B\ge100$ 프레임으로 찍은 플랫 스택(EMVA는 $L=100$–500을 일반적인 값으로 봄 [R1, §8, p.29]. 최소 100은 프로젝트 규칙)과, 같은 노출, 온도, 설정에서 $L_D\ge16$ 프레임으로 찍은 다크 스택(프로젝트 규칙)이 필요합니다. 플랫 스택의 어떤 픽셀도 화이트 레벨 $W$에 도달해서는 안 됩니다. 포화의 25 %와 75 %에서 각각 $L\ge32$로 찍은 추가 플랫 스택 두 개로 PRNU가 신호에 의존하는지 확인합니다(프로젝트 규칙).

![그림 4-7. 다크 및 플랫 캡처와 처리 흐름](../../../assets/04_Sensor_Noise/fig4-7_dark_flat_workflow.svg)

*그림 4-7. 다크 및 플랫 캡처와 처리 흐름. 개념. 프로토콜 A(다크)는 정합된 다크 데이터와 마스터 템플릿을, 프로토콜 B(플랫)는 PRNU 흐름과 게인 맵을 제공하며, 프로토콜 C는 PTC 포인트를 프로토콜 F로 넘깁니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

## 2. 두 가지 PRNU 흐름

![그림 4-9. PRNU 흐름 A와 흐름 B](../../../assets/04_Sensor_Noise/fig4-9_prnu_paths.svg)

*그림 4-9. PRNU 흐름 A와 흐름 B. 개념. 흐름 A는 플랫 평균과 다크 평균을 따로 필터링하고, 각각의 중심화 공간 분산에서 자신의 시간 잔차 $c_R(H)\,\sigma^2/L$을 뺀 뒤 다크 공간 분산을 한 번 차감합니다. 흐름 B는 정합된 다크 템플릿을 픽셀 단위로 차감하고($G=\bar F-\bar D$), 잔차 $c_R(H)(\sigma_B^2/L_B+\sigma_D^2/L_D)$를 뺀 뒤 DSNU를 더 차감하지 않습니다. $c_R(H)$는 §3의 유한 ROI 계수이며 단일 점 계수 $h$가 아닙니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

**흐름 A: 공간 분산의 차감(EMVA 식 (67) 경로).** 플랫 스택과 다크 스택을 따로 평균하며, 픽셀 단위로 서로 빼지 않습니다. 두 평균 이미지를 같은 하이패스 필터 $H$(§3)로 필터링하고, 각각을 자신의 시간 잔차 $c_R(H)\,\sigma^2/L$로 보정한 뒤 다음을 구합니다.

$$
s^2_F=\operatorname{var}_R(H\bar F)-c_R(H)\frac{\sigma_B^2}{L_B},\qquad
s^2_D=\operatorname{var}_R(H\bar D)-c_R(H)\frac{\sigma_D^2}{L_D},\qquad
\mathrm{PRNU}_A=\frac{\sqrt{s^2_F-s^2_D}}{\mu_F-\mu_D}.
$$

$\operatorname{var}_R$는 남긴 영역 $R$에서 중심화한 공간 분산이고, $c_R(H)$는 §3의 유한 ROI 계수이며 (4.23a)의 단일 점 계수 $h$가 아닙니다. 다크 공간 분산은 여기서 **한 번** 차감됩니다. 출력: `prnu_emva_flow_a`, 그리고 $K$가 주어지면 보정된 다크 분산으로부터 구한 `dsnu_e`.

**흐름 B: 픽셀 단위 다크 템플릿(엔지니어링 방법, EMVA 아님).** 프로토콜 A의 마스터 다크 $\bar D$(같은 노출, 온도, 설정)로 $G_i=\bar F_i-\bar D_i=\mu_\text{net}(1+p_i)+e_i$를 만듭니다. 다크 패턴 $d_i$는 픽셀 단위로 상쇄되고, $e_i$에는 두 스택의 시간 잔차만 남습니다. 서로 독립적인 스택에 대해 보정된 전체 분산은 다음과 같습니다.

$$
s^2_{G,\text{corr}}=s^2_G-c_R(H)\left(\frac{\sigma_B^2}{L_B}+\frac{\sigma_D^2}{L_D}\right),\qquad
\mathrm{PRNU}_B=\frac{\sqrt{s^2_{G,\text{corr}}}}{\bar G},
$$

전대역 결과에서는 $H=I$입니다. 출력: `prnu_template_flow_b_highpass`와 `prnu_template_flow_b_fullband`. **DSNU는 다시 차감하지 않습니다**. DSNU는 이미 차분 이미지에서 빠져 있습니다. 도구 `prnu_flow_b`에는 DSNU 인수가 없습니다.

차감 순서는 모델의 이상화된 수치로 확인할 수 있습니다(이론. $\mu_\text{net}=1000$ DN, 광응답 분산 100 DN², DSNU 분산 4 DN², 잔차 5.04 DN²와 0.25 DN²는 직접 주어짐. `stack_correct`가 각 단계를 재현함).

| 흐름 | 측정한 공간 분산 (DN²) | 차감량 (DN²) | PRNU |
|---|---|---|---|
| A, 플랫 / 다크 | 109.04 / 4.25 | 5.04 / 0.25, 그다음 차이 | 1 % |
| B, 차분 이미지 | 105.29 | 5.04 + 0.25 | 1 % |
| DSNU 4를 다시 차감한 B(잘못됨) | 105.29 | 5.04 + 0.25 + 4 | 0.97980 % |

$p$와 $d$가 무상관이면 흐름 A와 흐름 B의 기댓값은 같습니다. 상관이 있으면 흐름 A에는 EMVA 분산 모델에 없는 교차항 $2\operatorname{Cov}(\mu_\text{net}p,d)$가 더해집니다. 상관이 +1 / −1인 네 픽셀 구성에서는 흐름 A가 1.1832 % / 0.7746 %, 흐름 B가 1 %를 줍니다(이론. 참값 1 %). 따라서 두 출력은 서로 다른 이름을 가지며 섞어 쓰면 안 됩니다. 흐름 A의 $\bar D$와 흐름 B의 템플릿에 같은 다크 스택을 사용하면 두 결과의 오차가 상관되므로, 둘이 일치하더라도 독립적인 교차 검증이 되지 않습니다.

## 3. 하이패스 필터, 가장자리 크롭, 유한 ROI 중심화

EMVA는 하이패스 필터로 조명 불균일성을 제거합니다. 7×7 박스, 11×11 박스, 3×3 이항 필터를 차례로 적용해 평활 이미지를 얻고, 이를 원본에서 뺍니다 [R1, §8.1, p.29]. 분리 가능한 커널 $k$는 축당 19탭이며 2-D 중심 계수는 $1/121$입니다. 독립적인 백색 노이즈에 대해 $H=\delta-k$의 출력 한 점은 다음 분산 계수를 가집니다.

$$
h=1-2k_0+\sum k_j^2=\frac{555\,977\,745}{562\,448\,656}\approx0.988495
\tag{4.23a}
$$

$h$는 점별 계수입니다. **전체 공간 분산**을 보정할 때는 유지된 유한 개 출력 집합에 대한 중심화도 고려해야 합니다. 고정 마스크, 유효 영역 선택 $R$, 출력 수 $n$, 중심화 행렬 $P=I-\mathbf 1\mathbf 1^\top/n$에 대해 다음이 성립합니다.

$$
c_R(H)=\operatorname{tr}(PRHH^\top R^\top)/n=h-\|H^\top R^\top\mathbf 1\|^2/n^2,\qquad c_R(I)=1-1/n .
$$

밝은 스택과 다크 스택은 각자의 $\sigma^2/L$로 보정합니다. 상수와 선형 램프는 유효 영역에서 $H$를 거치면 0이 되므로, 완만한 조명 기울기는 사라지며, 실제 저주파 PRNU와 렌즈 셰이딩도 함께 사라집니다.

**영역에 대한 프로젝트 규칙.** EMVA는 필터의 경계 처리를 규정하지 않습니다. 이 프로젝트는 유효 컨볼루션 영역만 유지합니다. **각 CFA 채널 이미지의 각 변에서 9셀을 잘라냅니다**(RAW 좌표로 18 픽셀). 크롭 후 직사각형은 최소 **64×64**여야 하고, 고정 결함 마스크를 적용한 뒤 최소 **4096**개 점이 남아야 합니다. 그렇지 않으면 도구은 `E_ROI_TOO_SMALL`을 반환합니다. 마스크된 픽셀은 컨볼루션 윈도 안에서 원래 코드를 유지합니다. 필터링 후에는 마스크된 중심 출력만 제거되며, 보간은 하지 않고, 마스크된 픽셀이 주변에 미치는 영향은 남습니다. 흐름 A와 흐름 B는 같은 도메인, ROI, 마스크를 사용하며, 두 흐름의 하이패스 결과끼리만 비교합니다.

마스크가 없는 78×78 유효 영역에서는 두 계수가 거의 다르지 않지만, 도구은 항상 $c_R$을 사용합니다.

```python
import numpy as np
from sensor_noise.flat_calibration import centered_white_factor

h, c = centered_white_factor(np.ones((78, 78), bool), True)
print("h = %.6f, c_R(H) = %.6f, c_R(I) = %.6f"
      % (h, c, centered_white_factor(np.ones((78, 78), bool), False)[1]))
```

출력: `h = 0.988495, c_R(H) = 0.988487, c_R(I) = 0.999836`.

## 4. 백색 노이즈 조건

잔차 $c_R(H)\sigma^2/L$은 백색 노이즈일 때만 정확합니다. 즉, 픽셀 간 분산이 같고, 로우, 컬럼 또는 다른 공간 상관이 없으며, 프레임이 서로 독립이어야 합니다. 이 조건은 **밝은 스택과 다크 스택에 대해 따로** 확인합니다. 다크 스택의 확인 결과로 플랫 스택을 대신할 수 없습니다. 플랫 스택에는 고유한 문제(롤링 셔터에서 로우 줄무늬로 나타나는 조명 플리커, 드리프트)가 있을 수 있기 때문입니다. 흐름 B에는 밝은 스택과 다크 스택이 서로 독립이어야 한다는 조건도 필요합니다.

따라서 도구은 명시적인 플래그를 받습니다: `light_noise_white`, `dark_noise_white`, 그리고 흐름 B의 경우 `stacks_independent`. 어느 플래그든 false이거나 알 수 없으면, 보정된 PRNU는 `E_CORRELATED_NOISE_UNSUPPORTED`와 함께 `null`(N/A)이 되고, 보정되지 않은 분산만 보고됩니다. 로우, 컬럼, 픽셀 성분에는 이에 대응하는 보정이 없으므로 N/A입니다. 보정된 차이가 음수이면 잘라내지 않습니다. PRNU는 N/A가 되고 `W_NEGATIVE_COMPONENT`가 발생합니다.

## 5. 게인 맵과 응답 맵

흐름 B는 각 채널에 대해 픽셀별 맵도 제공합니다. 두 맵은 서로 역수 관계입니다.

| 맵 | 정의 | 용도 |
|---|---|---|
| 응답 맵 $r_i$ (`response_map`) | $G_i/\bar G$ | 픽셀 $i$가 평균 대비 얼마나 강하게 응답하는지 |
| 게인 맵 $c_i$ (`gain_map`), 보정 승수 | $\bar G/G_i=1/r_i$ | 다크를 차감한 프레임에 $c_i$를 곱해 평탄화함 |

예(이론): $G=[90,110,100,100]$이면 $c=[10/9,\,10/11,\,1,\,1]$, $r=[0.9,\,1.1,\,1,\,1]$입니다. $G_i\le0$인 픽셀은 `null`이 되며 개수가 집계됩니다.

**템플릿 노이즈.** 유한한 스택의 시간 잔차는 맵 안에 고정됩니다. 픽셀당 상대 분산은 약 $(\sigma_B^2/L_B+\sigma_D^2/L_D)/G_i^2$이며, §2의 모델 수치에서는 $5.29\times10^{-6}$(상대 SE 0.23 %)입니다. 이 근사는 $G_i$가 평균에 가깝다고 가정하며 $\bar G$의 오차는 무시합니다. 이 오차는 같은 맵으로 보정한 이후 프레임들에서 **평균해도 사라지지 않으므로**, 도구은 맵과 함께 `gain_map_rel_se`를 보고합니다(백색 노이즈 플래그가 성립할 때만).

**게인 맵에 담긴 것.** 전대역 맵에는 센서 PRNU뿐 아니라 조명 불균일성과 렌즈 셰이딩도 포함됩니다. EMVA PRNU(하이패스)와 전대역 보정 맵은 서로 다른 질문에 답하므로 따로 보고합니다.

## 6. 패턴 상관 진단

흐름 A는 PRNU 패턴과 DSNU 패턴이 무상관이라고 가정합니다. 이를 같은 템플릿으로 확인하면 편향이 생깁니다:

$$
\begin{aligned}&E[\operatorname{Cov}(F-D,D)]\\&\quad=\operatorname{Cov}(\text{PRNU pattern},\\&\qquad\quad\text{DSNU pattern})-\sigma_D^2/L_D\end{aligned}
$$

따라서 무상관인 패턴에서도 가짜 음의 공분산이 나타납니다($\sigma_D^2=4$, $L_D=16$이면 −0.25 DN². 이론).

따라서 `pattern_correlation`은 플랫 스택 및 템플릿 $D_1$과 프레임을 공유하지 않고 눈에 띄는 드리프트도 없는 독립 다크 스택 $D_2$를 요구합니다. 그런 근거가 없으면 상태는 `undetermined`입니다. 근거가 있으면 도구은 같은 필터, 마스크, ROI에서 $\widehat{\operatorname{Cov}}(\bar F-\bar D_1,\bar D_2)$와, 부호가 있는 효과 비율 $2\widehat{\operatorname{Cov}}/V_B$를 보고합니다. 여기서 $V_B>0$은 같은 도메인에서 보정한 흐름 B 분산입니다. 결과는 **기술적(記述的)** 입니다. 필터링된 공간 패턴의 유효 표본 크기는 모델링하지 않으므로 표준 오차와 유의성은 N/A(`null`)입니다. 비율의 절댓값이 0.10을 넘으면 휴리스틱 경고 `W_PATTERN_CORRELATION`이 발생합니다(프로젝트 규칙). 비율이 0.10 미만이라고 해서 상관이 0임을 증명하지는 않습니다.

## 7. 조명 균일도

EMVA는 렌즈 없는 측정 셋업에 대해 센서 전체에서 조도 불균일성 $\Delta E\le3\,\%$를 권장합니다 [R1, §6.1, 식 (47), p.18–19]. $\Delta E$는 센서 평면에서 스캔하는 캘리브레이션된 광검출기로 측정하십시오. 이미지 자체로는 조명을 렌즈 및 센서와 분리할 수 없습니다. `tile_uniformity`는 타일 평균의 상대 퍼짐 $(\max-\min)/\text{mean}\times100$을 대리 지표(`I_UNIFORMITY_PROXY`)로만 보고합니다. 타일 평균 [98, 100, 102, 100]은 4.0 %를 줍니다. 광검출기에서 $\Delta E>3\,\%$가 나오면 흐름 B 게인 맵을 센서 PRNU 보정 맵으로 사용해서는 안 됩니다.

## 8. Python 예제: 합성 데이터에 대한 흐름 B

이 예제는 하나의 CFA 채널(96×96 픽셀, 크롭 후 78×78)을 만들며, 1 % PRNU 패턴, 블랙 레벨 64 위의 분산 4 DN² DSNU 패턴, $\mu_\text{net}=1000$ DN, 백색 시간 노이즈($\sigma_B^2=504$, $\sigma_D^2=4$ DN²)를 사용합니다. 모든 수치는 **시뮬레이션**입니다. 데이터가 구성상 백색이므로 백색 노이즈 플래그는 true입니다.

```python
import numpy as np
from sensor_noise.flat_calibration import prnu_flow_a, prnu_flow_b, pattern_correlation

rng = np.random.Generator(np.random.PCG64(4))
H = W = 96                                     # one CFA channel; 78 x 78 after the 9-cell crop
p = rng.normal(0, 0.01, (H, W))                # PRNU pattern, 1 %
d = 64 + rng.normal(0, 2, (H, W))              # DSNU pattern (variance 4 DN^2) on BL 64
def stack(mean, var, L):                       # white, independent temporal noise
    return np.rint(mean + rng.normal(0, var**0.5, (L, H, W))).astype(np.uint16)
flat = stack(1000 * (1 + p) + d, 504, 100)     # mu_net = 1000 DN, L_B = 100
dark1 = stack(d, 4, 16)                        # master dark D1, L_D = 16
dark2 = stack(d, 4, 16)                        # independent dark D2, diagnostics only
ok = dict(white_level=4095, light_noise_white=True, dark_noise_white=True)

b = prnu_flow_b(flat, dark1.mean(axis=0), 16, 4.0, stacks_independent=True, **ok)["v"]
s2 = b["s2_corrected_dn2"]["fullband"]
print("flow B full-band  %.4f %%" % (100 * b["prnu_template_flow_b_fullband"]))
print("flow B high-pass  %.4f %%" % (100 * b["prnu_template_flow_b_highpass"]))
print("wrong: DSNU 4 subtracted again  %.4f %%"
      % (100 * b["prnu_template_flow_b_fullband"] * (1 - 4 / s2) ** 0.5))
a = prnu_flow_a(flat, dark1, K_dn_per_e=0.5, **ok)["v"]
print("flow A high-pass  %.4f %%,  DSNU %.3f e-" % (100 * a["prnu_emva_flow_a"], a["dsnu_e"]))
print("gain map x response map = %.6f, rel. SE of gain map %.4f"
      % (b["gain_map"][5][7] * b["response_map"][5][7], b["gain_map_rel_se"][5][7]))

u = prnu_flow_b(flat, dark1.mean(axis=0), 16, 4.0, white_level=4095)   # whiteness unknown
print(u["v"]["prnu_template_flow_b_fullband"], u["notes"])

pc = pattern_correlation(flat.mean(axis=0) - dark1.mean(axis=0), dark2, independent=True,
                         frame_ids_light_dark1=list(range(116)),
                         frame_ids_dark2=list(range(116, 132)),
                         corrected_b_variance=b["s2_corrected_dn2"]["highpass"])["v"]
print(pc["status"], "effect ratio %.4f," % pc["effect_ratio"], "significance:", pc["significance"])
```

출력:

```text
flow B full-band  0.9905 %
flow B high-pass  0.9761 %
wrong: DSNU 4 subtracted again  0.9701 %
flow A high-pass  0.9779 %,  DSNU 3.998 e-
gain map x response map = 1.000000, rel. SE of gain map 0.0023
None [['err', 'E_CORRELATED_NOISE_UNSUPPORTED', 'prnu_template_flow_b']]
descriptive effect ratio 0.0051, significance: None
```

- 패턴 자체가 9216 픽셀의 무작위 추출이므로, 추정값은 시드마다 1 % 주위에 흩어집니다. 하이패스 값이 전대역 값보다 낮은 이유 중 하나는 $H$가 백색 PRNU 패턴도 감쇠시키기 때문입니다(평균적으로 $\sqrt h$만큼).
- DSNU를 다시 차감하면 §2의 표에서처럼 결과가 낮아집니다.
- 백색 여부를 알 수 없으면 보정된 값은 N/A이며, 보정되지 않은 수치를 조용히 내놓지 않습니다.

## 9. 대형 배열

기본적으로 `prnu_flow_b`는 맵을 중첩 Python 리스트로 반환하며, 유효하지 않은 픽셀은 `None`입니다. 이 인터페이스는 호환성을 위해 유지됩니다. `array_output=True`를 지정하면 같은 값을 NumPy 마스크 배열로 반환합니다.

```python
import numpy as np
from sensor_noise.flat_calibration import prnu_flow_b

flat = np.full((2, 128, 128), 1064, np.uint16)  # constant frames: structure only
dark = np.full((128, 128), 64.0)
kw = dict(white_level=4095, light_noise_white=True, dark_noise_white=True,
          stacks_independent=True, highpass="fullband")
arr = prnu_flow_b(flat, dark, 2, 0.0, array_output=True, **kw)["v"]
lst = prnu_flow_b(flat, dark, 2, 0.0, **kw)["v"]
print(type(arr["gain_map"]).__name__, arr["gain_map"].shape, type(lst["gain_map"]).__name__)
print("same values:", np.array_equal(arr["gain_map"].filled(np.nan), np.array(lst["gain_map"], float)))
```

출력: `MaskedArray (128, 128) list`와 `same values: True`. `tolist()`는 JSON 경계에서만 호출하고(마스크된 샘플은 `null`이 됨), 수치 작업과 NPY 내보내기에는 배열을 유지하십시오. 두 인터페이스의 속도는 같지 않습니다. 한 머신에서의 단일 관측에서, 2048×2048 상수 프레임 두 개를 전대역으로 처리하는 데 `array_output=True`로는 0.26 s, 기본 리스트로는 약 57 s가 걸렸습니다. 이는 이상화된 입력에서의 한 번의 측정이며, 다른 크기, 데이터, 머신으로 일반화되지 않습니다.

## 10. 흔한 실수

| 실수 | 결과 | 올바른 방법 |
|---|---|---|
| 흐름 B 차분 이미지에서 DSNU 분산을 차감함 | PRNU가 너무 낮음(§2에서 1 % 대신 0.97980 %) | 흐름 B는 시간 잔차만 차감한다 |
| 하이패스 필터링 후 전대역 $\sigma^2/L$로 보정함 | 잘못된 잔차 | 같은 필터, ROI, 마스크에 대한 $c_R(H)$를 사용한다 |
| 다크 스택의 백색 확인 결과를 플랫 스택에 사용함 | 플랫 스택의 플리커나 드리프트를 놓침 | 각 스택을 확인한다. 그렇지 않으면 N/A로 보고한다 |
| 템플릿과 상관 확인에 같은 다크 스택을 사용함 | 가짜 공분산 $-\sigma_D^2/L_D$ | 프레임을 공유하지 않는 독립 $D_2$ |
| 전대역 게인 맵을 "센서 PRNU"라고 부름 | 조명과 렌즈 셰이딩이 포함됨 | 하이패스 PRNU와 전대역 맵을 따로 보고하고, $\Delta E$를 확인한다 |
| 타일 균일도를 $\Delta E$로 취급함 | 센서와 렌즈 패턴이 조명으로 계산됨 | 센서 평면에서 광검출기 스캔 |

## 11. 조건과 한계

- 선형 카메라, 신호 레벨과 무관한 PRNU, 단일 게인과 단일 모드, ISP 처리 없음. 각 CFA 채널은 따로 처리.
- EMVA는 필터 경계 처리를 규정하지 않습니다. 9셀 크롭, 64×64 및 4096점 최소 조건, 마스킹 규칙은 프로젝트 규칙입니다.
- 도구의 결과는 엔지니어링 분석입니다. EMVA 1288 측정이 아니며 준수를 주장하지 않습니다. 이 페이지에서는 하드웨어 데이터를 사용하지 않았습니다.
- DCNU와 풀 웰 불균일성은 EMVA 범위 밖이며 [R1, §4, p.13], 이 페이지의 범위 밖입니다.

다음 단계: 정합된 다크 데이터는 04.9에서, 로우/컬럼/픽셀 분해는 04.5에서, 전자 단위 DSNU를 위한 게인 $K$는 04.11에서 얻습니다.

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 섹션과 식은 PDF 본문에서 인용했습니다. 부록 E.3의 이론적 유도는 자세히 읽지 않았습니다.

---

[← 이전: 04.9 다크 프레임 캘리브레이션](09_Dark_Frame_Calibration.md) | [04 센서 노이즈](README.md) | [다음: 04.11 노이즈 파라미터 피팅 →](11_Noise_Parameter_Fitting.md)
