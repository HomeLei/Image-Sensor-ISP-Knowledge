[English](../../en/04_Sensor_Noise/03_Read_and_Quantization_Noise.md) | [简体中文](../../zh-CN/04_Sensor_Noise/03_Read_and_Quantization_Noise.md) | **한국어**

# 04.3 리드 노이즈와 양자화 노이즈

빛이 전혀 없어도 센서는 노이즈가 섞인 코드를 출력합니다. 리드아웃 체인이 노이즈를 더하고, ADC가 연속 값을 정수로 반올림하기 때문입니다. 이 페이지에서는 리드아웃 노이즈원이 입력 환산될 때 어떻게 합쳐지는지 보이고, 양자화 분산 $\Delta^2/12$를 그 성립 조건과 함께 유도하며, EMVA 1288의 시간 암노이즈 정의와 저신호 한계를 제시하고, 자주 혼동되는 두 양, 즉 고정 노출에서의 시간 암노이즈와 노출 0으로 외삽한 리드 노이즈를 구별합니다.

> **학습 목표**
>
> - 리드아웃 노이즈원을 입력으로 환산하고, 아날로그 게인이나 HCG가 입력 환산 노이즈를 낮추는 이유를 설명합니다.
> - $\Delta^2/12$가 유효한 조건을 말하고, 데이터 자체 단위의 ADC 고유 스텝 $\Delta$를 사용합니다.
> - 측정한 다크 분산으로부터 $\sigma_d$를 계산하고, EMVA 저암노이즈 상한을 적용합니다.
> - 고정 노출에서의 시간 암노이즈, 리드 노이즈($t\to0$), PTC 절편을 구별합니다.

## 1. 리드 노이즈

"리드 노이즈"는 플로팅 디퓨전의 전하와 디지털 코드 사이에서 더해지는 시간 노이즈를 통틀어 말합니다. 상관 이중 샘플링(CDS) 후 남은 리셋 노이즈, 소스 팔로워의 열 노이즈와 1/f 노이즈, 컬럼 증폭기와 ADC의 노이즈, 랜덤 텔레그래프 신호(RTS) 노이즈가 여기에 속합니다. 회로는 [02 이미지 센서](../02_Image_Sensor/README.md)에서 설명합니다. 입력(전자)으로 환산하면 독립 노이즈원은 다음과 같이 더해집니다.

$$
\sigma_{d}^2=\sum_j\frac{\sigma_{v,j}^2}{A_j^2}
\tag{4.10}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $\sigma_{v,j}$ | 유입 지점에서 노이즈원 $j$의 표준편차 | V 또는 DN |
| $A_j$ | 플로팅 디퓨전 전하에서 그 지점까지의 전체 게인 | V/e⁻ 또는 DN/e⁻ |
| $\sigma_d$ | 입력 환산 시간 암노이즈 | e⁻ |

늦게 유입되는 노이즈원은 그 앞에 있는 모든 게인으로 나뉩니다. 이것이 [03.5](../03_Sensor_Timing/05_Gain_and_Control_Latency.md)에서 설명한 대로 더 높은 아날로그 게인이나 고변환 게인 모드가 입력 환산 노이즈를 낮추는 이유이며, DN 단위의 다크 분산 $b$가 아날로그 게인의 제곱에 비례해 증가하지 않는 이유이기도 합니다(04.8).

**예제(이론, 예시 파라미터를 사용한 설계 모델).** 아날로그 게인 앞의 노이즈 1.5 e⁻, 뒤의 노이즈 1.0 DN, 아날로그 게인 1배에서 $K=0.5$ DN/e⁻라고 합니다. 양자화를 제외하면 $\sigma_d^2=1.5^2+1.0^2/0.5^2=6.25$ e⁻²이므로 $\sigma_d=2.5$ e⁻입니다. 아날로그 게인 4($K=2$ DN/e⁻)에서는 $1.5^2+1.0^2/2^2=2.5$ e⁻², $\sigma_d=1.58$ e⁻입니다. DN 단위의 다크 분산 $K^2\sigma_\text{pre}^2+\sigma_\text{post}^2$는 1.5625에서 10 DN²로 증가하며, 이는 16배가 아니라 6.4배입니다. 이 2단 분리는 이 프로젝트의 설계 모델이며 EMVA 정의가 아닙니다.

**모델 가정.** EMVA 1288은 리드아웃 관련 노이즈를 신호와 무관한 정규 분포로 다룹니다([R1] §2.4). 실제 리드 노이즈는 긴 꼬리를 가질 수 있습니다. [R5]는 이를 Tukey-lambda 분포로 피팅합니다(arXiv v2 §3.1, 식 (4). arXiv 버전만 읽음). RTS, 프레임 간 1/f 상관, 비가우시안 꼬리는 (4.10)에 포함되지 않습니다.

## 2. 양자화 노이즈와 그 조건

반올림 오차가 $[-\Delta/2,\Delta/2)$에서 균일하면 다음과 같습니다.

$$
\sigma_q^2=\frac{1}{\Delta}\int_{-\Delta/2}^{\Delta/2}e^2\,de=\frac{\Delta^2}{12},\qquad
\Delta=1\text{ DN (native ADC codes)}\ \Rightarrow\ \sigma_q^2=\tfrac1{12}\ \text{DN}^2
\tag{4.11}
$$

이 공식은 다음 조건을 모두 필요로 합니다.

1. **매끄러운 입력.** 연속 입력이 여러 코드에 걸쳐 퍼져 있을 때, 즉 노이즈 표준편차가 $\Delta$ 정도이거나 그보다 클 때만 오차가 균일에 가깝고 신호와 무상관입니다(3절).
2. **EMVA 한계.** 보정 $\sigma_y^2-1/12$를 적용하면 $\sigma_y\ge0.4$ DN일 때 표준편차 추정 오차는 0.04 DN 미만입니다(몬테카를로, [R1] 부록 C.4). 따라서 $\sigma^2_{y.\text{dark}}\ge0.24$ DN²라는 요구 조건이 있으며, 그 아래에서는 상한만 보고합니다(4절).
3. **이상적인 ADC.** 코드 폭이 모두 같아야 합니다. 실제 ADC의 미분 비선형성(DNL)은 모델링하지 않습니다.
4. **데이터 단위의 스텝.**
   - $s$비트 왼쪽 시프트: $\Delta=2^s$ 저장 DN(04.1).
   - 재반올림 없는 디지털 게인 $G_\text{d}$: 코드 간격이 $G_\text{d}$이고, 양자화 분산은 $G_\text{d}^2/12$입니다.
   - 디지털 게인 뒤에 반올림: 두 번째 반올림 오차가 첫 번째와 독립이고 균일하다는 것이 검증된 경우에**만** 출력 DN² 단위로 $1/12$를 하나 더 더합니다. 반례: 정수 $G_\text{d}$는 출력을 정수 격자 위에 유지하므로 두 번째 오차는 항상 0입니다. $G_\text{d}=3/2$이고 입력이 정수이면 오차는 0과 1/2 두 값만 가지며, 평균과 분산은 0과 1/12가 아니라 1/4과 1/16입니다. 재양자화 항의 기본값은 1/12가 아니라 "미지, 데이터로부터 결정"입니다.

## 3. 매우 낮은 노이즈에서의 양자화

연속 노이즈가 코드 하나 정도보다 작으면, 반올림된 값의 분산은 신호 중심이 코드 격자에 대해 어디에 있는지(코드 위상, 예: 정수 또는 반정수 블랙 레벨)에 따라 달라집니다. 가우시안 $Z$에 대한 $\lfloor Z+\tfrac12\rfloor$의 정확한 분산은 정규 분포 함수로 계산할 수 있습니다.

```python
from math import erf, sqrt, floor

def quantized_variance(sigma, phase):
    """Exact variance of floor(Z + 1/2) for Z ~ N(phase, sigma^2)."""
    cdf = lambda z: 0.5 * (1.0 + erf((z - phase) / (sigma * sqrt(2.0))))
    ks = range(floor(phase - 12 * sigma) - 1, floor(phase + 12 * sigma) + 2)
    p = {k: cdf(k + 0.5) - cdf(k - 0.5) for k in ks}
    m = sum(k * w for k, w in p.items())
    return sum((k - m) ** 2 * w for k, w in p.items())

for sigma in (0.3, 0.5, 0.7, 1.0):
    phases = [i / 20 for i in range(11)]                  # 0, 0.05, ..., 0.5 code
    errors = [quantized_variance(sigma, c) - sigma**2 - 1 / 12 for c in phases]
    worst = max(errors, key=abs)
    print(f"sigma {sigma:.1f}: phase 0 -> {quantized_variance(sigma, 0.0):.6f}, "
          f"phase 0.5 -> {quantized_variance(sigma, 0.5):.6f}, "
          f"sigma^2 + 1/12 = {sigma**2 + 1/12:.6f}, worst error {worst:+.1e}")
```

```text
sigma 0.3: phase 0 -> 0.095582, phase 0.5 -> 0.251716, sigma^2 + 1/12 = 0.173333, worst error +7.8e-02
sigma 0.5: phase 0 -> 0.325413, phase 0.5 -> 0.341254, sigma^2 + 1/12 = 0.333333, worst error +7.9e-03
sigma 0.7: phase 0 -> 0.573203, phase 0.5 -> 0.573463, sigma^2 + 1/12 = 0.573333, worst error +1.3e-04
sigma 1.0: phase 0 -> 1.083333, phase 0.5 -> 1.083333, sigma^2 + 1/12 = 1.083333, worst error +1.1e-08
```

(이론, 정확한 계산.) $\sigma=0.3$ 코드에서 반올림된 분산은 위상에 따라 0.096 또는 0.252이며, $\sigma^2+1/12=0.173$입니다. $\sigma\approx1$ 코드 이상에서는 "1/12를 더한다"는 규칙이 약 $10^{-8}$ DN² 정확도로 맞습니다. 연속 분산이 1/60 DN²로 더 작으면 출력 분산은 정수 위상에서 0.000108 DN², 반정수 위상에서 0.25 DN²입니다. 따라서 정당한 디지털 분산이 1/12보다 훨씬 작을 수 있습니다.

![그림 4-11. 양자화와 클리핑](../../../assets/04_Sensor_Noise/fig4-11_quantization_clipping.svg)

*그림 4-11. 이론. (a) $\sigma$ = 0.1, 0.3, 0.5, 1 DN인 가우시안 노이즈에서 평균의 코드 위상에 따른 반올림 코드의 정확한 분산(점선: $\sigma^2+\Delta^2/12$). (b) $\sigma$ = 2 DN, 평균 0일 때 블랙 레벨 차감 후 0에서의 클리핑: 질량의 절반이 0에 쌓이고, 평균은 0.80 DN, 분산은 4 DN²가 아니라 1.36 DN²가 됩니다 (4.31). `examples/python/sensor_noise_figures.py`로 생성.*

**합성에 대한 영향.** 디지털 코드에서 측정한 다크 분산 $b$에는 이미 양자화(와 로우 노이즈)가 포함되어 있습니다. 코드로 반올림하는 RAW 합성에는 **양자화 전** 연속 분산(`b_pre_quantization_dn2`)이 필요합니다. 이는 기본값처럼 $b-1/12$를 빼서 얻을 수 없습니다. 노이즈가 낮으면 결과가 틀리거나 음수가 되기도 합니다. 그래서 합성 도구는 이 값을 명시적으로 요구합니다(04.13). 로우 노이즈는 $b$의 일부이며, 그 위에 따로 더하지 않습니다.

## 4. EMVA 시간 암노이즈와 그 하한

빛이 없을 때 EMVA 1288은 코드의 시간 분산과 입력 환산 암노이즈를 다음과 같이 씁니다.

$$
\sigma^2_{y.\text{dark}}=K^2\sigma_d^2+\sigma_q^2,\qquad
\sigma_d=\frac{\sqrt{\sigma^2_{y.\text{dark}}-\sigma_q^2}}{K}
\tag{4.12, 4.13}
$$

$$
\sigma^2_{y.\text{dark}}<0.24\ \text{DN}^2\ \Rightarrow\ \sigma_d<\frac{0.40}{K}
\tag{4.14}
$$

(4.12)는 빛이 없을 때의 [R1] 식 (14), (4.13)은 [R1] 식 (53), (4.14)는 [R1] 식 (54)입니다(§6.6). 낮은 경우 EMVA 1288은 이후 SNR 계산을 위해 $\sigma_{y.\text{dark}}$를 0.49 DN으로 둡니다(04.12). 또한 가능한 최소 게인을 요구하며, 그 게인에서 $\sigma_{y.\text{dark}}<0.5$ DN이면 암노이즈를 신뢰성 있게 측정할 수 없다고 명시합니다([R1] §6.5).

- **단위.** 0.24 DN², 0.49 DN, $0.40/K$는 **ADC 고유 코드** 단위입니다. 고유 코드를 순수하게 스케일한 $y_s=\Delta y$ 데이터(예: 왼쪽 시프트)에서는 판정 조건이 $\sigma^2_{y.\text{dark}}<0.24\Delta^2$이고, 상한은 $K_s=\Delta K$로 $0.40\Delta/K_s$입니다. 전자 단위에서는 아무것도 바뀌지 않습니다. 오프셋이나 비정수 재양자화가 있으면 고유 코드로 되돌아가야 합니다.
- **$\sigma^2_{y.\text{dark}}$의 출처.** 같은 설정과 노출에서 **측정한 다크 프레임 쌍**의 시간 분산이어야 합니다(04.7, 04.9).
- **출력 분류.** `measured`($\sigma^2_{y.\text{dark}}\ge0.24\Delta^2$, 임계값 자체는 측정으로 간주), `upper_bound`(그 미만, (4.14)), 그리고 분산이 실제로 사용한 양자화 분산보다 작으면 N/A(`not_available`)입니다.

```python
from sensor_noise.temporal_statistics import dark_from_variance, stack_correct

cases = [(4.0, 0.5, 1, None),          # measured dark variance, native codes
         (4.0 * 256, 8.0, 16, None),   # the same data shifted left by 4 bits
         (0.2, 0.5, 1, None),          # below 0.24 LSB^2: upper bound only
         (0.2 * 256, 8.0, 16, None),   # the same, shifted
         (0.05, 0.5, 1, 0.1)]          # explicit quantization variance larger than the dark variance
for v, K, step, q in cases:
    r = dark_from_variance(v, K, adc_lsb_dn=step, quant_var_dn2=q)["v"]
    sd = "null" if r["sigma_d_e"] is None else f"{r['sigma_d_e']:.4f}"
    print(f"var {v:7.2f} DN^2  K {K:4.1f}  step {step:2d}  ->  sigma_d {sd:>7s} e-  {r['status']}")
print("stack correction:", stack_correct(109.04, 504.0, 100)["v"]["corrected"], "DN^2")
```

```text
var    4.00 DN^2  K  0.5  step  1  ->  sigma_d  3.9581 e-  measured
var 1024.00 DN^2  K  8.0  step 16  ->  sigma_d  3.9581 e-  measured
var    0.20 DN^2  K  0.5  step  1  ->  sigma_d  0.8000 e-  upper_bound
var   51.20 DN^2  K  8.0  step 16  ->  sigma_d  0.8000 e-  upper_bound
var    0.05 DN^2  K  0.5  step  1  ->  sigma_d    null e-  not_available
stack correction: 104.0 DN^2
```

(이론.) 고유 코드에서와 4비트 시프트 후 모두 $\sqrt{4-1/12}/0.5=3.9581$ e⁻입니다. 낮은 경우는 두 표현 모두에서 상한 $0.40/0.5=0.8$ e⁻를 줍니다. 마지막 줄은 6절의 스택 보정입니다.

## 5. 고정 노출에서의 시간 암노이즈 vs 리드 노이즈

노출 $t$로 찍은 다크 프레임에는 암전류 샷 노이즈 $K^2\mu_It$가 들어 있습니다(04.4). 따라서 여기에서 (4.13)으로 계산한 노이즈는 리드 노이즈가 아니라 **그 노출에서의 시간 암노이즈**입니다. 리드 노이즈는 $t\to0$의 양입니다.

| 양 | 구하는 방법 | 암전류 샷 노이즈 포함 여부 | 도구 필드 |
|---|---|---|---|
| $t$에서의 시간 암노이즈 | 노출 $t$에서 정합된 다크 쌍의 다크 분산에 (4.13) 적용(PTC 흐름 A, 고정 노출) | 예 | `temporal_dark_noise_e_at_t` |
| 리드 노이즈($t\to0$) | 여러 노출의 다크 분산을 $t=0$으로 외삽한 뒤 (4.13) 적용(흐름 B, 가변 노출) | 아니요 | `read_noise_e`, `read_noise_e_t0` |
| 전체 입력 환산 플로어 | $\sqrt{\sigma^2_{y.\text{dark}}}/K$, 양자화 포함 | 예 | `input_referred_total_floor_e` |
| 다크 차감 후 PTC 절편 | $x$에 대한 $v_L-v_D$의 회귀 | – | `resid_intercept_dn2`(진단 전용) |

고정 노출(흐름 A) 피팅에서 `read_noise_e`는 null입니다. 노출 시간 하나로는 리드 노이즈와 암전류를 분리할 수 없기 때문입니다. **예제(이론):** $K=0.5$ DN/e⁻, 다크 분산 $4+15t$ DN². $t=0.1$ s에서 시간 암노이즈는 $\sqrt{5.5-1/12}/0.5=4.6547$ e⁻이고 전체 플로어는 $\sqrt{5.5}/0.5=4.6904$ e⁻입니다. $t=0$으로 외삽한 리드 노이즈는 3.9581 e⁻입니다(04.4에서 도구로 계산).

**PTC 절편은 리드 노이즈가 아닙니다.** 정합된 다크 분산을 빼고 나면 PTC 회귀의 기대 절편은 0입니다(04.7). 그 절편을 (4.13)에 넣으면 $-1/12$의 제곱근이 나옵니다. 절편은 블랙 레벨이나 다크 프레임 불일치, 비선형성을 진단하는 지표입니다. 암노이즈는 항상 측정한 다크 분산에서 양자화 분산을 뺀 값으로부터 구합니다.

## 6. 계산기

아래 계산기는 측정한 다크 시간 분산 $\sigma^2_{y.\text{dark}}$ [DN²], 시스템 게인 $K$ [DN/e⁻], ADC 고유 스텝, 선택적 양자화 분산에 대해 (4.13)과 (4.14)를 구현합니다. 결과는 `measured`, `upper_bound`(상한 $0.40\Delta/K$와 함께), 또는 분산이 양자화 분산보다 작으면 N/A로 보고합니다. 또한 $L$개 프레임의 평균에서 측정한 공간 분산에 대해, 필터 영역의 백색 노이즈 계수 $h$를 사용하는 스택 보정 $s^2-h\,\sigma^2/L$을 적용합니다(04.5). 둘 다 이론입니다. 계산기는 입력이 정합된 다크 쌍에서 나왔는지, 노이즈가 백색인지, 프레임이 독립인지 확인하지 않습니다. 이 조건들이 확인되지 않으면 보정된 값은 N/A로 취급해야 합니다. 보정된 값이 음수이면 클리핑하지 않고 플래그로 표시합니다.

<div class="timing-calc noise-calc" data-noise-calculator="dark_noise" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 7. 흔한 실수

| 실수 | 올바른 방법 |
|---|---|
| 30 ms 노출에서의 암노이즈를 "리드 노이즈"로 보고 | $t$에서의 시간 암노이즈라고 부르고, 리드 노이즈는 $t\to0$으로 외삽합니다(04.4) |
| PTC 절편을 다크 분산으로 사용 | 측정한 다크 쌍을 사용합니다. 절편은 진단 지표입니다 |
| 시프트된 16비트 데이터에서 $1/12$ DN²를 뺌 | 고유 스텝으로 $\Delta^2/12$를 빼거나, 고유 코드에서 작업합니다 |
| 디지털 게인마다 $1/12$를 더함 | 두 번째 반올림 오차가 균일하고 독립임이 검증된 경우에만 더합니다 |
| $\sigma^2_{y.\text{dark}}<0.24$ DN²에서 $\sigma_d$를 보고 | 상한 $0.40/K$만 보고합니다 |
| RAW 합성 버짓을 $b-1/12$로 도출 | 양자화 전 분산을 명시적으로 제공합니다(04.13) |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 인용: §2.4 식 (14), §6.5, §6.6 식 (53), (54), 부록 C.4.
- [R5] K. Wei, Y. Fu, J. Yang, H. Huang, "A Physics-Based Noise Formation Model for Extreme Low-Light Raw Denoising," CVPR 2020, pp. 2755–2764(IEEE Xplore 쪽 번호이며 CVF 오픈 액세스 PDF의 쪽 번호는 다름). DOI [10.1109/CVPR42600.2020.00283](https://doi.org/10.1109/CVPR42600.2020.00283); arXiv:2003.12751v2. arXiv v2 §1–§3.2만 읽었습니다. 인용: §3.1, 식 (4).

---

[← 이전: 04.2 광자 샷 노이즈](02_Photon_Shot_Noise.md) | [04 센서 노이즈](README.md) | [다음: 04.4 다크 신호와 암전류 →](04_Dark_Signal_and_Dark_Current.md)
