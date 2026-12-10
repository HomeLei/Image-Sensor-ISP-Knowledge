[English](../../en/04_Sensor_Noise/02_Photon_Shot_Noise.md) | [简体中文](../../zh-CN/04_Sensor_Noise/02_Photon_Shot_Noise.md) | **한국어**

# 04.2 광자 샷 노이즈

완벽한 센서가 완벽하게 안정된 빛 아래에 있더라도 프레임마다 전자의 개수는 달라집니다. 광자가 무작위로 도착하기 때문입니다. 이 페이지에서는 이 과정의 포아송 통계를 유도하고, 양자 효율이 통계를 포아송으로 유지한다는 것을 보이며, 샷 노이즈 분산이 신호에 선형으로 증가하는 이유(PTC 기울기의 기원)를 설명하고, 변동하는 광원이 무엇을 더하는지 보여 줍니다.

> **학습 목표**
>
> - 포아송 계수에 대해 평균 = 분산을 유도하고, 그 배후의 가정을 설명합니다.
> - 양자 효율(이항 솎아내기)이 전자 개수를 포아송으로 유지하는 이유를 설명합니다.
> - 샷 노이즈를 전자 영역과 DN 영역 사이에서 변환하고, DN 단위의 분산이 기울기 $K$로 증가하는 이유를 설명합니다.
> - 변동하는 광원의 추가 분산과 그것이 국소 PTC 기울기에 미치는 영향을 계산합니다.

## 1. 포아송 통계

광자가 일정한(또는 천천히 변하는) 비율로 서로 독립적으로 도착하면, 노출 동안 센 개수 $N$은 기대 개수 $\lambda$를 파라미터로 하는 포아송 분포를 따릅니다.

$$
P(N=n)=\frac{e^{-\lambda}\lambda^n}{n!},\qquad E[N]=\operatorname{Var}(N)=\lambda
\tag{4.5, 4.6}
$$

**유도.** 평균은 다음과 같습니다.

$$
\begin{aligned}E[N]&=\sum_{n\ge1}n\,e^{-\lambda}\lambda^n/n!\\&=\lambda\sum_{n\ge1}e^{-\lambda}\lambda^{n-1}/(n-1)!=\lambda\end{aligned}
$$

같은 방법으로 $E[N(N-1)]=\lambda^2$이므로 분산은 다음과 같습니다.

$$
\begin{aligned}\operatorname{Var}(N)&=E[N(N-1)]+E[N]\\&\quad-E[N]^2=\lambda\end{aligned}
$$

비율이 시간에 따라 변해도 개수는 여전히 포아송이며, 이때 $\lambda$는 노출 동안 비율을 적분한 값입니다. EMVA 1288은 수집된 전하의 포아송 분포를 모델의 전제로 삼습니다([R1] §2.4). 이 장도 이를 따르며, 특수 광원의 통계(열광의 번칭, 레이저)는 다루지 않습니다.

## 2. 양자 효율은 계수를 포아송으로 유지한다

각 광자는 다른 광자와 독립적으로 확률 $\eta$로 전자 하나를 만듭니다(이항 솎아내기). 광자 개수의 확률 생성 함수 $G_{N_p}(z)=\exp(\mu_p(z-1))$를 사용하면 다음과 같습니다.

$$
G_{N_e}(z)=G_{N_p}(1-\eta+\eta z)=\exp\big(\mu_p\eta(z-1)\big)
\ \Rightarrow\ \mu_e=\eta\mu_p,\ \ \sigma_e^2=\mu_e
\tag{4.7}
$$

전자 개수도 다시 평균 $\eta\mu_p$의 포아송입니다. 오른쪽 결과는 [R1] 식 (13)(§2.4)입니다. 픽셀당 광자 1000개, $\eta=0.6$인 시뮬레이션은 다음과 같습니다.

```python
import numpy as np

rng = np.random.Generator(np.random.PCG64(2))
n = 1_000_000
photons = rng.poisson(1000.0, n)
electrons = rng.binomial(photons, 0.6)           # each photon gives one electron with probability 0.6
print(f"photons   mean {photons.mean():8.1f}  variance {photons.var():8.1f}")
print(f"electrons mean {electrons.mean():8.1f}  variance {electrons.var():8.1f}")

lam = 10_000.0 * (1.0 + 0.01 * rng.standard_normal(n))   # 1 % frame-to-frame source fluctuation
mixed = rng.poisson(lam)
print(f"mixed     mean {mixed.mean():8.0f}  variance {mixed.var():8.0f}")
```

```text
photons   mean   1000.0  variance   1002.9
electrons mean    600.0  variance    600.8
mixed     mean    10000  variance    20015
```

(시뮬레이션.) 전자의 평균과 분산은 둘 다 약 600입니다. 마지막 줄은 4절에서 다룹니다.

**조건.** EMVA 1288 Linear는 시간 노이즈가 암노이즈와 샷 노이즈로만 이루어진다고 가정하므로 전자 증배 CCD와 이미지 인텐시파이어는 제외됩니다([R1] §1.2, 가정 4). 또한 광자 하나가 최대 하나의 전자를 만든다고 가정하는데, 이는 심자외선 영역에서 성립하지 않습니다([R1] §1.2, 가정 6).

## 3. 신호에 따른 샷 노이즈

(4.7)과 선형 신호 모델 $\mu_y-\mu_{y.\text{dark}}=K\mu_e$로부터 다음을 얻습니다.

$$
\sigma_e=\sqrt{\mu_e},\qquad \mathrm{SNR}_\text{shot}=\sqrt{\mu_e},\qquad
\sigma^2_{y,\text{shot}}=K^2\mu_e=K\,(\mu_y-\mu_{y.\text{dark}})
\tag{4.8}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $\mu_e$ | 광전자의 평균 개수 | e⁻ |
| $K$ | 전체 시스템 게인 | DN/e⁻ |
| $\mu_y-\mu_{y.\text{dark}}$ | 순평균 신호 | DN |
| $\sigma^2_{y,\text{shot}}$ | DN 단위의 샷 노이즈 분산 | DN² |

- **전자 영역.** 표준편차는 신호의 제곱근에 비례해 증가합니다. 로그–로그 그래프에서 기울기 1/2입니다.
- **DN 영역.** **분산**은 순신호에 선형으로, 기울기 $K$로 증가합니다. 광자 전달 곡선의 기울기는 여기에서 나옵니다(04.7).
- **노출.** 노출을 두 배로 하면 $\mathrm{SNR}_\text{shot}$은 $\sqrt2$배, 즉 +3.01 dB가 됩니다.

**예제(이론).**

| $\mu_e$ [e⁻] | 1 | 10 | 100 | 1 000 | 10 000 |
|---|---|---|---|---|---|
| $\sigma_e$ [e⁻] | 1 | 3.16 | 10 | 31.6 | 100 |
| $\mathrm{SNR}_\text{shot}$ [dB] | 0 | 10 | 20 | 30 | 40 |

$K=0.5$ DN/e⁻일 때 순신호 1000 DN은 2000 e⁻이고, 그 샷 노이즈 분산은 $0.5\times1000=500$ DN²입니다(표준편차 22.4 DN이며, $\sqrt{1000}=31.6$ DN이 아님). RAW 합성 도구는 가우시안 부분을 끈 상태에서 이를 재현합니다.

```python
import numpy as np
from sensor_noise.raw_synthesis import synthesize

out = synthesize(np.full(1_000_000, 1000.0), output_mode="linear_float",
                 K=0.5, b_measured_dn2=0.0, seed=3)
y = out["v"]["y"]
print(f"mean {y.mean():.2f} DN  variance {y.var():.2f} DN^2  third moment {np.mean((y - y.mean())**3):.1f} DN^3")
print(out["label"], out["notes"])
```

```text
mean 999.98 DN  variance 500.80 DN^2  third moment 248.9 DN^3
simulated [['info', 'I_SIMULATED']]
```

(시뮬레이션.) 분산은 500 DN²에서 표준 오차(약 0.7 DN²) 이내에 있습니다. 스케일된 포아송 계수의 3차 중심 모멘트는 $K^2x=250$ DN³이며, 같은 분산의 가우시안이라면 0입니다. 이 비대칭(skew)이 저신호에서 포아송-가우시안 모델과 이분산 가우시안 모델을 구별합니다(04.13).

![그림 4-4. 신호에 따른 노이즈](../../../assets/04_Sensor_Noise/fig4-4_noise_vs_signal.svg)

*그림 4-4. 이론. 로그–로그 축에서 신호(e⁻)에 따른 노이즈(e⁻): 리드/다크 플로어(기울기 0), 샷 노이즈 $\sqrt{\mu_e}$(기울기 1/2), $\mu_e$에 비례하는 PRNU(기울기 1), 이들의 합, 그리고 포화. 파라미터: $K=0.5$ DN/e⁻, $\sigma_d=2$ e⁻, PRNU 1 %, $\mu_{e.\text{sat}}=10\,000$ e⁻. `examples/python/sensor_noise_figures.py`로 생성.*

**교차점(이론, 그림 4-4의 파라미터).** 시간 플로어는 $\sigma_d^2+\sigma_q^2/K^2=4+\tfrac{1}{12}/0.25=13/3$ e⁻²이므로, 샷 노이즈는 $\mu_e=13/3\approx4.33$ e⁻($x=b/a=13/6$ DN)에서 플로어와 같아집니다. 샷 노이즈는 $\mu_e=1/\mathrm{PRNU}^2=10\,000$ e⁻($x=a/\mathrm{PRNU}^2=5000$ DN)에서 PRNU 항과 같아집니다. 이 파라미터에서는 PRNU 항이 포화 용량에 이르러서야 샷 노이즈에 도달합니다.

## 4. 변동하는 광원: 혼합 포아송

기대 개수 $\lambda$ 자체가 프레임마다 변하면(광원 드리프트, 플리커, 불안정한 전원), 전체 분산의 법칙에 따라 다음과 같습니다.

$$
\operatorname{Var}(N)=E[\lambda]+\operatorname{Var}(\lambda)
\tag{4.9}
$$

**예제(이론, 위 시뮬레이션의 마지막 줄과 일치).** 프레임 간 표준편차가 1 %인 $\lambda=10\,000$ e⁻는 $(0.01\times10\,000)^2=10\,000$ e⁻²를 더하며, 이는 샷 노이즈 자체와 같은 크기입니다. 분산은 순수 샷 분산의 두 배가 됩니다(원점을 지나는 할선의 기울기도 두 배). 분산 곡선 $v(\mu)=\mu+c^2\mu^2$의 **국소** 기울기는 이 지점에서 $1+2c^2\mu=3$이므로, 이 신호 부근에서 피팅한 PTC는 $K$의 세 배인 기울기를 줍니다. 이것이 PTC 측정에서 광원을 모니터링해야 하는 이유입니다(04.7). PRNU와의 차이에 유의하십시오. (4.9)는 프레임 사이에서 변하는 시간적 효과이고, PRNU(04.5)는 픽셀 간에 고정된 것입니다.

## 5. 이미징 체인에서의 위치와 조건

샷 노이즈는 포토다이오드에서 생기고 그림 4-1의 모든 게인을 거칩니다. DN 단위에서는 표준편차에 $K$가, 분산에 $K^2$가 곱해집니다. 즉 순 신호 $x=K\mu_e$에 대해 $\sigma^2_{y,\text{shot}}=K^2\mu_e=Kx$입니다(4.8). 샷 노이즈는 신호의 일부이며 나중에 더해지는 것이 아닙니다. 절대 샷 노이즈와 상대 샷 노이즈는 반대 방향으로 변합니다. 모으는 전자 수 $N_e$가 많을수록 표준편차 $\sigma_\text{shot}=\sqrt{N_e}$ e⁻는 **커지고**, 상대 노이즈 $\sigma_\text{shot}/N_e=1/\sqrt{N_e}$는 작아지므로 샷 노이즈 한계 SNR $\sqrt{N_e}$는 높아집니다. 100 e⁻에서 400 e⁻로 늘면 샷 노이즈는 10 e⁻에서 20 e⁻로 커지고, 상대 노이즈는 10 %에서 5 %로 줄어듭니다(이론). 따라서 더 많은 빛, 더 긴 노출, 더 큰 픽셀, 더 높은 $\eta$는 SNR을 높이고, 독립 프레임 $n$개를 평균하면 상대 노이즈가 $1/\sqrt{nN_e}$로 줄어듭니다. 이 중 어느 것도 더 큰 신호의 절대 샷 노이즈를 작게 만들지는 않습니다.

(4.8)은 다음 조건에서 성립합니다.

- 응답이 선형이고 $K$가 신호에 의존하지 않을 것
- 아무것도 클리핑되지 않을 것(0에서도 $W$에서도)
- 데이터가 비선형 처리를 거치지 않았을 것. 구간 선형(piecewise-linear) 압신 RAW는 먼저 압축을 풀어야 하며, 압축 해제 후에는 구간마다 양자화 스텝이 다릅니다(09장).

(4.8)은 시간 노이즈만 기술합니다. 고정 PRNU 항은 04.5에서 더합니다.

## 6. 흔한 실수

| 실수 | 틀린 이유 |
|---|---|
| "DN 단위의 샷 노이즈는 $\sqrt{\text{DN}}$이다" | $K=1$ DN/e⁻일 때만 성립합니다. DN 단위에서는 **분산**이 순신호의 $K$배입니다 |
| 블랙 레벨을 포함한 RAW 평균을 사용 | 블랙 레벨과 암신호에는 광자 샷 노이즈가 없습니다. $\mu_y-\mu_{y.\text{dark}}$를 사용합니다 |
| DN 값에 직접 포아송 노이즈를 샘플링 | 먼저 $K$로 나누어 전자를 샘플링한 뒤 다시 곱합니다(04.13) |
| 빛이 드리프트하는 동안 PTC 기울기를 읽음 | 광원 변동이 $c^2\mu^2$를 더해 국소 기울기를 높입니다 (4.9) |
| 디모자이크, 노이즈 제거, 샤프닝을 거친 영상에서 샷 노이즈를 측정 | 공간 처리가 백색 노이즈 모델을 깨뜨립니다([R1] §1.2, 가정 3) |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 인용: §1.2 가정 3, 4, 6, §2.4 식 (13).

---

[← 이전: 04.1 노이즈 기초](01_Noise_Fundamentals.md) | [04 센서 노이즈](README.md) | [다음: 04.3 리드 노이즈와 양자화 노이즈 →](03_Read_and_Quantization_Noise.md)
