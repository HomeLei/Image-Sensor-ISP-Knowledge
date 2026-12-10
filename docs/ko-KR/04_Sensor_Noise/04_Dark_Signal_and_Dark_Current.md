[English](../../en/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md) | [简体中文](../../zh-CN/04_Sensor_Noise/04_Dark_Signal_and_Dark_Current.md) | **한국어**

# 04.4 다크 신호와 암전류

가려진 픽셀도 전하를 모읍니다. 열로 생성된 전자가 노출 동안 축적되기 때문입니다. 이 페이지에서는 노출 시간의 함수로서 암신호와 그 노이즈를 모델링하고, 암전류를 측정하는 서로 독립적인 두 방법과 이들로 시스템 게인을 확인하는 방법을 보이며, 최단 노출이 노출 0이 아닌 이유를 설명하고, 핫 픽셀과 온도를 다룹니다. 이 페이지의 제목에는 "열 노이즈"라는 말을 쓰지 않습니다. 열 노이즈는 보통 리드아웃 회로의 존슨 노이즈를 뜻하기 때문입니다(04.3).

> **학습 목표**
>
> - 다크 평균과 다크 분산을 노출 시간의 선형 함수로, e⁻ 단위와 DN 단위로 씁니다.
> - 평균 기울기와 분산 기울기로부터 암전류를 추정하고, 그 비로 $K$를 확인합니다.
> - 여러 "다크" 양을 구별합니다: 선언된 블랙 레벨, $t=0$에서의 페디스털, $t$에서의 다크 평균, $t$에서의 다크 분산과 리드 노이즈.
> - 고정된 픽셀 집합과 독립적인 결함 마스크를 사용하고, 낡은 모델로 온도 외삽을 하지 않습니다.

## 1. 암신호와 암전류 샷 노이즈

암전류 $\mu_I$(e⁻/(pixel·s))는 빛 없이 생성되는 전하이며, 주로 열 생성과 누설에 의해 생깁니다. 광전자와 마찬가지로 암전자도 개수로 세어지므로 그 개수는 포아송을 따르고 분산은 평균과 같습니다. 전자 영역에서는 다음과 같습니다([R1] §3.1, 식 (29), (30)).

$$
\mu_d=\mu_{d.0}+\mu_It,\qquad \sigma_d^2=\sigma_{d.0}^2+\mu_It
\tag{4.15, 4.16}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $t$ | 노출 시간 | s |
| $\mu_{d.0}$, $\sigma_{d.0}^2$ | $t=0$에서의 다크 평균과 다크 분산 | e⁻, e⁻² |
| $\mu_I$ | 암전류 | e⁻/(pixel·s) |

DN 단위로는 $\mu_{y.\text{dark}}(t)=\mu_{y.\text{dark}}(0)+K\mu_It$, $\sigma^2_{y.\text{dark}}(t)=\sigma^2_{y.\text{dark}}(0)+K^2\mu_It$입니다. (4.16)의 두 번째 항이 **암전류 샷 노이즈**입니다. 노출 $t$에서 측정한 시간 암노이즈가 리드 노이즈보다 큰 이유가 이것입니다(04.3).

**예제(이론).** $K=0.5$ DN/e⁻, $\mu_I=60$ e⁻/s, $t=0$에서의 다크 분산 4 DN²(리드 노이즈 $\sigma_{d.0}^2=(4-1/12)/0.25=15.67$ e⁻²). 다크 평균은 30 DN/s, 다크 분산은 15 DN²/s로 증가합니다. 암전류 샷 노이즈는 $t=15.67/60=0.26$ s에서 리드 노이즈와 같아집니다.

## 2. 암전류의 두 가지 추정

여러 노출 시간에서 측정한 다크 평균과 다크 시간 분산을 각각 직선으로 피팅합니다. 평균 기울기는 $S_\mu=K\mu_I$(DN/s), 분산 기울기는 $S_\sigma=K^2\mu_I$(DN²/s)입니다. 따라서 다음과 같습니다.

- 평균법: $\mu_I=S_\mu/K$
- 분산법: $\mu_I=S_\sigma/K^2$
- 일관성 검사: $S_\sigma/S_\mu=K$. 다크 프레임만으로 PTC 게인을 독립적으로 확인할 수 있습니다.

이 비는 $S_\mu\ne0$일 때만 정의됩니다. 암전류 평균 보상이나 옵티컬 블랙 클램프가 있으면 암전류가 존재하더라도 평균 기울기가 0에 가까울 수 있습니다. 평균 기울기가 0이라는 것은 암전류가 0이라는 증거가 **아닙니다**. 이때 EMVA 1288은 분산법만 허용하며([R1] §3.1, §7.1), 이 방법도 보상이 시간 분산을 바꾸지 않는다고 가정합니다. $|S_\mu|$가 표준 오차의 세 배보다 작으면 도구는 평균법과 비에 대해 `E_MEAN_SLOPE_UNRESOLVED`와 함께 `null`을 반환합니다.

```python
from sensor_noise.dark_calibration import fit_dark_current

ts = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
plain = [dict(t_s=t, mean_dn=64 + 30 * t, var_dn2=4 + 15 * t) for t in ts]
clamped = [dict(t_s=t, mean_dn=64.0, var_dn2=4 + 15 * t) for t in ts]   # mean held by a clamp
for name, series in (("no clamp", plain), ("clamped mean", clamped)):
    r = fit_dark_current(series, 0.5)
    v = r["v"]
    print(name)
    for key in ("pedestal_t0_dn", "var_dark_dn2_t0", "read_noise_e_t0", "dark_current_e_per_s_var",
                "dark_current_e_per_s_mean", "slope_ratio"):
        print(f"  {key:26s} {v[key]}")
    print("  notes", r["notes"])
```

```text
no clamp
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  60.0
  slope_ratio                0.5
  notes []
clamped mean
  pedestal_t0_dn             64.0
  var_dark_dn2_t0            4.0
  read_noise_e_t0            3.958114029012639
  dark_current_e_per_s_var   60.0
  dark_current_e_per_s_mean  None
  slope_ratio                None
  notes [['err', 'E_MEAN_SLOPE_UNRESOLVED', 'slope_ratio']]
```

(이론, 정확한 입력 계열.) 두 방법 모두 60 e⁻/s를 주고, 비 $15/30=0.5$는 $K$와 같습니다. 평균이 클램프되면 분산법만 남습니다. 두 기울기가 모두 분해되었는데 서로 일치하지 않으면, 장노출 중의 자기 발열, 분산을 바꾸는 보상, 또는 포아송이 아닌 암신호가 원인일 수 있습니다. 도구는 경고를 내며, 비에 대한 물리적 해석은 제시하지 않습니다.

## 3. 네 가지 "다크" 양

| 필드 | 의미 | 구하는 방법 |
|---|---|---|
| `declared_bl_dn` | 메타데이터나 레지스터의 블랙 레벨 | 읽은 값이며 측정하지 않음 |
| `pedestal_t0_dn` | $\mu_{y.\text{dark}}(0)$, 노출 0에서의 다크 평균 | 다크 평균을 $t=0$으로 선형 외삽 |
| `dark_mean_dn_at_t` | 라이트 프레임과 같은 노출에서의 다크 평균 | 측정한 다크 쌍 |
| `var_dark_dn2_at_t` / `read_noise_e_t0` | 각 $t$에서의 시간 다크 분산, $t=0$으로의 외삽과 (4.13)으로 구한 리드 노이즈 | 측정 후 외삽 |

이들은 서로를 대신할 수 없습니다. **최단 노출은 노출 0이 아닙니다.** 1절의 예에서 $t_\text{min}=0.1$ s이면, $t_\text{min}$에서의 다크 평균은 페디스털보다 3 DN 높고 다크 분산은 $t=0$ 값보다 1.5 DN² 높습니다.

```python
from sensor_noise.temporal_statistics import dark_from_variance

K, mu_I, t_min = 0.5, 60.0, 0.1               # DN/e-, e-/s, s
v_t0 = 4.0                                     # dark variance at t = 0, DN^2
v_tmin = v_t0 + K**2 * mu_I * t_min            # adds dark-current shot noise, 1.5 DN^2
for name, v in (("at t_min = 0.1 s", v_tmin), ("extrapolated to t = 0", v_t0)):
    r = dark_from_variance(v, K)["v"]
    print(f"{name:22s} var {v:4.2f} DN^2 -> {r['sigma_d_e']:.4f} e- ({r['status']})")
```

```text
at t_min = 0.1 s       var 5.50 DN^2 -> 4.6547 e- (measured)
extrapolated to t = 0  var 4.00 DN^2 -> 3.9581 e- (measured)
```

(이론.) 4.6547 e⁻는 0.1 s에서의 시간 암노이즈이며, 3.9581 e⁻만이 리드 노이즈입니다. 같은 이유로 노출을 바꾸는 PTC에서는 각 노출 시간마다 정합된 다크 쌍이 따로 필요합니다. 최단 노출의 다크 프레임을 모든 노출에 재사용해서는 안 됩니다(04.7).

## 4. 고정 픽셀 집합과 핫 픽셀

일부 픽셀은 암전류가 훨씬 높습니다(핫 픽셀). EMVA 1288은 보편적인 임계값을 제시하지 않으며, 결함을 로그 히스토그램과 누적 히스토그램으로 기술하고 임계값은 애플리케이션에 맡깁니다([R1] §4.4).

**모든 노출 시간에 하나의 고정된 픽셀 집합을 사용합니다.** 각 $t$마다 화이트 레벨에 도달한 핫 픽셀을 제거하면 모집단이 바뀌어 기울기가 편향됩니다. **예제(이론):** 다크 기울기가 30 DN/s와 300 DN/s인 같은 크기의 두 픽셀 그룹이 있고, 두 번째 그룹은 $t=0,0.5,\dots,2.5$ s 중 가장 긴 노출에서 $W=800$에 클리핑됩니다. 그 노출에서만 클리핑된 픽셀을 제거하면 평균 기울기는 $480/7\approx68.6$ DN/s가 됩니다. 두 번째 그룹을 모든 노출에서 제외하는 고정 마스크는 올바른 30 DN/s를 줍니다. 장노출에서 클리핑이 생기면 픽셀을 빼는 대신 유효한 노출 범위를 보고합니다.

**프로젝트 규칙.** 결함 마스크는 분석 대상 프레임이 아니라 **독립적인 학습 스택**에서 만듭니다. 다크 도구는 스택 평균이 중앙값보다 `hot_k`×$s=\max(1.4826\,\mathrm{MAD},\Delta/\sqrt{12})$ 이상 높은 픽셀을 핫 픽셀로 표시하며, 기본값은 `hot_k = 5`입니다. 핫 픽셀 세 개가 있는 시뮬레이션 예제는 다음과 같습니다.

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

def dark_stack(seed, frames=16, size=64):
    rng = np.random.Generator(np.random.PCG64(seed))
    offset = np.full((size, size), 64.0)
    offset[[5, 20, 40], [7, 33, 50]] += 40.0             # three hot pixels (same sites in every capture)
    noisy = offset + rng.normal(0.0, 2.0, (frames, size, size))
    return np.floor(noisy + 0.5).astype(np.uint16)       # integer RAW codes

train = calibrate_dark(dark_stack(10), white_level=4095, K_dn_per_e=0.5, array_output=True)
mask = train["v"]["hot_mask"]
print("training stack: hot pixels", train["v"]["hot_pixel_count"],
      " threshold", round(train["v"]["hot_threshold_dn"], 2), "DN")

r = calibrate_dark(dark_stack(11), white_level=4095, K_dn_per_e=0.5, defect_mask=mask)["v"]
print(f"analysis stack: mean {r['dark_mean_dn_at_t']:.3f} DN, "
      f"temporal variance {r['var_dark_dn2_at_t']:.3f} DN^2, read_noise_e_t0 {r['read_noise_e_t0']}")
```

```text
training stack: hot pixels 3  threshold 66.32 DN
analysis stack: mean 63.997 DN, temporal variance 4.095 DN^2, read_noise_e_t0 None
```

(시뮬레이션.) 학습 스택에서 얻은 마스크를 서로 독립인 두 번째 스택에 적용합니다. 그 시간 분산은 $4+1/12=4.083$ DN²(연속 노이즈와 반올림)에 가깝습니다. `read_noise_e_t0`는 `None`입니다. 노출 시간 하나로는 $t\to0$ 값을 얻을 수 없으며, 이를 위해 다크 도구에는 노출 계열이 필요합니다(04.9). 모든 통계량은 마스크 적용 전후를 함께 보고해야 하며, 그래야 아무것도 말없이 제거되지 않습니다.

암전류 불균일성(DCNU)은 EMVA 1288의 범위 밖입니다([R1] §4). 이 프로젝트는 노출 시간에 따른 DSNU의 증가를 비 EMVA로 표시한 엔지니어링 지표로만 보고합니다(04.5).

## 5. 온도

EMVA 1288의 이전 릴리스는 암전류가 $T_d$ 켈빈마다 두 배가 된다고 모델링했습니다.

$$
\mu_I=\mu_{I.\text{ref}}\,2^{(T-T_\text{ref})/T_d}
\tag{4.17}
$$

[R1] §3.2(식 (31))는 많은 최신 CMOS 센서가 더 이상 이런 단순한 지수 증가를 보이지 않는다고 서술하며, Release 4.0은 측정 데이터만 보고합니다([R1] 부록 E.1, 항목 2). (4.17)은 여기서 역사적 모델로만 제시합니다. 이를 사용해 암전류를 다른 온도로 외삽하지 마십시오. "6–8 °C마다 두 배" 같은 경험칙은 센서에 따라 다르므로 측정해야 합니다.

## 6. 측정 요약

전체 다크 프로토콜은 04.9에 있으며, 여기서 중요한 점은 다음과 같습니다.

1. 빛이 새지 않는 설치. 가장 긴 노출에서 광 누설을 확인합니다.
2. 첫 프레임 전에 열평형([R1] §6.5). 모든 프레임에 온도를 기록합니다.
3. 등간격 노출 시간을 최소 여섯 개 두고, 가장 긴 노출은 제조사 권장 최대값으로 합니다([R1] §7.1). 온도 의존성은 등간격 온도를 최소 여섯 개 둡니다([R1] §7.2).
4. **프로젝트 규칙:** 자기 발열이 $t$와 함께 증가하지 않도록 노출 시간을 교차 순서로 캡처합니다(예: $t_1,t_6,t_2,t_5,\dots$).
5. 모든 $t$에서 시간 분산용 다크 쌍과, 평균 및 마스터 다크용으로 더 긴 스택을 캡처합니다. ROI와 마스크는 고정합니다.
6. $t$에 대해 평균과 분산을 피팅합니다. 두 암전류 추정값과 그 적용 가능성, 페디스털, $t=0$ 분산과 리드 노이즈, 유효한 노출 범위를 보고하고, 암전류가 유의하지 않은 경우에도 그 값을 표준편차 하나와 함께 보고합니다([R1] §7.1).

## 7. 흔한 실수

| 실수 | 올바른 방법 |
|---|---|
| 최단 노출 다크 프레임을 노출 0으로 간주 | $t=0$으로 외삽합니다 |
| 다크 평균이 평탄하다는 이유로 "암전류 없음"이라고 결론 | 클램프나 보상을 확인하고, 분산법을 사용합니다 |
| 포화된 핫 픽셀을 각 $t$마다 따로 제거 | 독립적인 학습 스택에서 만든 고정 마스크 하나를 사용합니다 |
| 배증 온도 규칙으로 외삽 | 동작 온도에서 측정합니다 |
| 암전류 노이즈를 "열 노이즈"라고 부름 | 암전류 샷 노이즈는 포아송이며, 열(존슨) 노이즈는 리드아웃 체인에 속합니다 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 인용: §3.1 식 (29), (30), §3.2 식 (31), §4, §4.4, §6.5, §7.1, §7.2, 부록 E.1.

---

[← 이전: 04.3 리드 노이즈와 양자화 노이즈](03_Read_and_Quantization_Noise.md) | [04 센서 노이즈](README.md) | [다음: 04.5 FPN, DSNU, PRNU →](05_FPN_DSNU_PRNU.md)
