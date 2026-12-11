[English](../../en/01_Optics/03_Aperture_F_Number_T_Stop.md) | [简体中文](../../zh-CN/01_Optics/03_Aperture_F_Number_T_Stop.md) | **한국어**

# 01.3 조리개, F 넘버, T 스톱과 상면 조도

F 넘버는 서로 다른 두 가지를 제어합니다. 광원뿔의 기하(피사계 심도, 회절)와, 렌즈 투과율과 함께 결정되는 센서 위의 조도입니다. 이 페이지에서는 흔히 혼동되는 세 가지 F 넘버를 구분하고, 사출동으로부터 작동 F 넘버를 유도하며, 카메라 방정식과 그 조건을 제시하고, T 스톱이 같은 두 렌즈가 언제 같은 노출을 주는지 설명합니다.

> **학습 목표**
>
> - 공칭, 기하학적 작동, NA 등가 F 넘버를 구분하고, 각 식에 어느 것이 필요한지 압니다.
> - 유한 배율에서 사출동 거리와 작동 F 넘버를 유도합니다.
> - 카메라 방정식을 엄밀한 형식과 근축 형식으로 사용합니다.
> - "같은 T 스톱"이 "같은 축상 조도"를 뜻하게 되는 다섯 가지 조건을 제시합니다.

## 1. 세 가지 F 넘버

| 이름 | 정의 | 용도 | 조건 |
|---|---|---|---|
| 공칭 $N$ | $N=f/D_\text{EP}$ (1.6) | 사양, 무한대 초점 | 입사동이 조리개(개구 조리개)로 정해짐 |
| 기하학적 작동 $N_w$ | $N_w=z_\text{XP}/D_\text{XP}$ (1.7) | 유한 공액에서의 피사계 심도와 초점 심도, 근축 조도, 근축 회절 차단 주파수 | 탄젠트 정의 $\tan\theta'_m=1/(2N_w)$, 평면 사출동 |
| NA 등가 $N_\text{NA}$ | $N_\text{NA}=1/(2\,\mathrm{NA}')$, $\mathrm{NA}'=n'\sin\theta'_m$ (1.8) | 엄밀한 조도, 높은 NA에서의 회절 차단 주파수 | 사인 정의 |

$$N=\frac{f}{D_\text{EP}}\tag{1.6}$$

$D_\text{EP}$는 앞유리의 직경이 아니라 입사동, 즉 앞에서 본 조리개의 상(01.1)의 직경입니다.

## 2. 사출동과 작동 F 넘버

![그림 1-5. F 넘버와 T 스톱](../../../assets/01_Optics/fig1-5_f_number_vs_t_stop.svg)

*그림 1-5. 개념, 축척 무관(개념도). F 넘버는 길이의 비이며(원뿔 각도를 정함), T 스톱은 투과율 $\tau$도 포함합니다(도달하는 빛의 양을 정함). `examples/python/optics_figures.py`로 생성.*

렌즈를 동공 배율 $m_p=D_\text{XP}/D_\text{EP}$와 상 배율 $m$(실상에서는 음수)을 갖는 공기 중의 등가 얇은 렌즈로 취급합니다.

$$D_\text{XP}=m_p D_\text{EP},\qquad z_\text{XP}=f\,(m_p+\lvert m\rvert),\qquad N_w=\frac{z_\text{XP}}{D_\text{XP}}=N\left(1+\frac{\lvert m\rvert}{m_p}\right)\tag{1.7}$$

**유도.** 두 동공은 횡배율 $m_p$로 공액 관계에 있습니다. 공액 평면에서 후측 주평면으로부터의 상 측 거리는 $f(1-m)$이므로, 사출동은 후측 주평면 뒤 $f(1-m_p)$에 있습니다(음수이면 그 앞에 있음을 뜻합니다). 상은 그 뒤 $s_i=f(1+\lvert m\rvert)$에 있습니다. 차이는 $z_\text{XP}=f(m_p+\lvert m\rvert)$이고, 이를 $D_\text{XP}=m_pf/N$로 나누면 (1.7)이 됩니다.

- $\lvert m\rvert\to0$(무한대 초점): $N_w\to N$.
- $m_p=1$이고 $\lvert m\rvert=1$인 매크로: $N_w=2N$, 이미지가 2스톱 어두워집니다.
- 근접 초점에서 망원형 또는 레트로포커스형 렌즈($m_p\ne1$)는 $N(1+\lvert m\rvert)$를 따르지 않습니다.
- 실제 렌즈의 동공 배율과 동공 위치는 설계 데이터에서 나옵니다(**공급사 파라미터**).

## 3. 개구수와 스톱

$$N_\text{NA}=\frac1{2\,\mathrm{NA}'}\tag{1.8}$$

$$\Delta\text{stops}=2\log_2\frac{N_2}{N_1}\tag{1.9}$$

- 무한대 초점에서 무수차(aplanatic) 렌즈(사인 조건을 만족하는 렌즈)는 $\sin\theta'_m=D_\text{EP}/(2f)$이므로 $N_\text{NA}=N$입니다 [S3-02].
- 평면 동공 기하에서는 $N_\text{NA}=\sqrt{1+4N_w^2}/2$이며, $N_w=3$이면 3.04138입니다.
- 공칭 F 넘버는 반올림된 값입니다. f/2 → f/2.8은 정확히 1스톱이 아니라 $2\log_2 1.4=0.971$스톱입니다.

## 4. 카메라 방정식

광축 위에서, 복사 휘도 $L$인 램버시안 물체에 대해, 비네팅이 없고 양쪽이 공기일 때:

$$E'=\pi L\,\tau\sin^2\theta'_m=\frac{\pi L\tau}{4N_\text{NA}^2}\ \ \text{(strict, uniform cone)};\qquad E'\approx\frac{\pi L\tau}{4N_w^2}\ \ \text{(paraxial)}\tag{1.10}$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $L$ | 물체의 복사 휘도 | W/(m²·sr) (또는 측광 등가량) |
| $\tau$ | 렌즈의 축상 투과율 | 1 |
| $E'$ | 광축 위의 상면 조도 | W/m² |
| $\theta'_m$ | 상 측 주변 광선 각도 | rad |

- **유도.** 무손실 시스템에서 복사 휘도는 광선을 따라 보존됩니다(손실이 있으면 $\tau$를 곱함). 반각 $\theta'_m$인 원뿔에 걸쳐 $L\cos\theta$를 적분하면 $\pi L\sin^2\theta'_m$이 됩니다 [S3-12].
- 근축 형식은 $\sin\theta'_m$을 $\tan\theta'_m$으로 대체합니다. 평면 동공 기하에서는 엄밀한 값을 상대량 $1/(4N_w^2)$만큼 과대평가합니다. $N_w=2$에서 6.25 %, $N_w=6$에서 0.69 %입니다.
- 렌즈를 비교할 때는 양쪽에 같은 정의를 사용합니다. $N_\text{NA}$(사인) 또는 $N_w$(탄젠트) 중 하나입니다.
- 축외 조도는 더 떨어집니다. 01.10의 상대 조도를 참조합니다.

$E'$로부터 나오는 픽셀당 광자 플럭스가 04장의 샷 노이즈를 결정합니다.

## 5. T 스톱

$$T=\frac{N}{\sqrt{\tau}},\qquad \text{transmission loss}=-\log_2\tau\ \text{stop}\tag{1.11}$$

$\tau$는 전체 축상 투과율입니다(모든 렌즈 요소, 코팅과 필터 포함, 비네팅은 미포함). (1.10)으로부터 $E'\propto\tau/N^2=1/T^2$입니다.

"같은 T 스톱이면 같은 축상 조도"는 다음 조건이 **모두** 참일 때만 성립합니다.

1. 같은 장면 복사 휘도 $L$, 램버시안 물체;
2. 같은 공액, 근접 초점에서는 무한대의 $T$가 아니라 작동 값 $T_w=N_w/\sqrt\tau$를 사용;
3. 같은 광원 스펙트럼과 같은 센서 분광 응답으로 가중한 $\tau$(공급사의 T 스톱은 자체 스펙트럼으로 측정한 값이며 **공급사 파라미터**임);
4. 같은 F 넘버 정의($N$ 또는 $N_\text{NA}$), 그리고 근축 형식을 쓸 수 있을 만큼 작은 조리개;
5. 광축 위에서만, 축외 조도에는 상대 조도도 포함됨(01.10).

Schneider-Kreuznach 노트 [S3-13]의 서술은 이러한 암묵적 조건 아래의 엔지니어링 서술입니다.

**F 넘버와 T 스톱:** F 넘버는 기하이며 피사계 심도와 회절을 결정하고, T 스톱은 투과율을 포함하며 노출을 결정합니다. 어느 쪽도 다른 쪽을 대체하지 않습니다.

## 6. 실제 렌즈와의 차이

- 휴대폰 카메라 모듈은 보통 고정 조리개를 가지며, 공칭 F 넘버는 설계값입니다.
- 투과율은 파장에 따라 달라지므로 단일 $\tau$는 가중값입니다. IR 차단 필터와 커버 글라스를 포함했는지 밝혀야 합니다.
- 근접 초점에서 실제 렌즈의 작동 F 넘버를 구하려면 동공 배율이 필요하며, 이는 공급사만 알고 있습니다.

## 7. 엔지니어링 예시

**이론.** $f=4$ mm, $N=2$, $m_p=2$, 물체 거리 8 mm(따라서 $\lvert m\rvert=1$), $\tau=0.8$:

```python
# Run from examples/python
import math
from optics import calculate

r = calculate("matching", {"width_mm": 4, "height_mm": 3, "f_mm": 4, "N": 2, "pupil_mag": 2,
                           "s_mm": 8, "lambda_nm": 550, "tau": 0.8})
d = r["v"]["derived"]
print("|m| =", d["m_abs"], " N_w =", d["N_w"], " z_XP =", d["z_XP_mm"], "mm  D_XP =", d["D_XP_mm"], "mm")
row = next(x for x in r["v"]["checklist"] if x["item"] == "axial_irradiance")
print(row["status"], row["value"])
print("f/2 -> f/2.8:", round(2 * math.log2(2.8 / 2), 3), "stop;  T for N = 2, tau = 0.8:", round(2 / math.sqrt(0.8), 3))
```

출력:

```text
|m| = 1.0  N_w = 3.0  z_XP = 12.0 mm  D_XP = 4.0 mm
info {'relative': 0.08888888888888889}
f/2 -> f/2.8: 0.971 stop;  T for N = 2, tau = 0.8: 2.236
```

$N_w=2(1+1/2)=3$이며 $2\times2=4$가 아닙니다. 동공 배율이 영향을 줍니다. 상대 축상 조도 $\tau/N_w^2=0.8/9$는 근축 이상값입니다(**이상 모델**). $N=2$, $\tau=0.8$의 T 스톱은 $\sqrt5\approx2.236$이며, 0.32스톱의 손실입니다.

## 8. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| 매크로 거리에서 공칭 $N$을 사용함 | 동공 배율을 포함한 (1.7)의 $N_w$를 사용합니다 |
| 모든 렌즈에 $N_w=N(1+\lvert m\rvert)$를 적용함 | $m_p=1$일 때만 성립합니다 |
| 한 렌즈는 $N$으로, 다른 렌즈는 $N_\text{NA}$로 조도를 비교함 | 양쪽에 같은 정의를 사용합니다 |
| 피사계 심도에 T 스톱을 사용함 | 피사계 심도와 회절에는 F 넘버를 사용합니다 |
| 축외에서도 "같은 T 스톱이면 같은 이미지 밝기" | 광축 위에서만, 그리고 다섯 가지 조건 아래에서만 성립합니다 |

## 참고 문헌

- [S3-02] Edmund Optics, *System Throughput, f/#, and Numerical Aperture*(f/#와 NA).
- [S3-12] J. E. Greivenkamp, OPTI-502 *Radiative Transfer*(카메라 방정식, 일부).
- [S3-13] Schneider-Kreuznach, *Lenses, lights, camera and action*(T 스톱의 정의와 예시).

---

[← 이전: 01.2 센서 포맷, 초점 거리와 화각](02_Sensor_Format_Focal_Length_FOV.md) | [목차](README.md) | [다음: 01.4 초점과 피사계 심도 →](04_Focus_and_Depth_of_Field.md)
