[English](../../en/04_Sensor_Noise/09_Dark_Frame_Calibration.md) | [简体中文](../../zh-CN/04_Sensor_Noise/09_Dark_Frame_Calibration.md) | **한국어**

# 04.9 다크 프레임 캘리브레이션

다크 프레임에는 블랙 레벨, 시간 암노이즈, 암신호 불균일성, 암전류, 핫 픽셀이 담겨 있습니다. 또한 다크 프레임은 모든 PTC 포인트와 모든 플랫 필드에 필요한 정합된 기준 프레임입니다. 이 페이지에서는 프로토콜 A를 실제 절차로 옮기고, 다크 도구 `calibrate_dark`가 무엇을 보고하며 무엇을 의도적으로 보고하지 않는지 보여 주고, `noise-capture-record/0.2` 기록으로 기술한 RAW 파일을 도구에 입력하는 방법을 설명하며, 캡처 품질 진단 항목과 그 한계를 정리합니다.

> **학습 목표**
>
> - 네 가지 다크 관련 양을 구분한다: 선언된 블랙 레벨, 노출 0에서의 페데스탈, $t$에서의 다크 평균, 그리고 $t$에서의 시간 암노이즈 분산과 $t\to0$에서의 리드 노이즈.
> - 다크 캡처(노출, 프레임 수, 순서, 고정 마스크)를 계획하고, 분산법과 평균법으로 암전류를 피팅합니다.
> - 언팩된 RAW 캡처를 `noise-capture-record/0.2` 기록으로 기술하고, 리더가 무엇을 거부하는지 압니다.
> - 품질 경고를 임계값 및 오경보 특성과 함께 엔지니어링 힌트로 해석합니다.

## 1. 다크 캘리브레이션이 제공하는 것

| 출력 | 의미 | 얻는 방법 |
|---|---|---|
| `declared_bl_dn` | 메타데이터나 레지스터의 블랙 레벨 | 읽은 값이며, 측정값이 아님 |
| `pedestal_t0_dn` | 노출 0에서의 다크 평균, $\mu_{y.\text{dark}}(0)$ | $t$에 대한 다크 평균의 선형 외삽 |
| `dark_mean_dn_at_t` | 밝은 프레임과 같은 노출에서의 다크 평균 | 측정한 다크 프레임 |
| `var_dark_dn2_at_t` | $t$에서의 시간 암노이즈 분산 | 프레임 쌍은 (4.32), 스택은 (4.34) |
| `var_dark_dn2_t0`, `read_noise_e_t0` | $t\to0$으로 외삽한 다크 분산과, 이로부터 (4.13)으로 구한 리드 노이즈 | 최소 세 개의 노출 |
| DSNU 전체 / 로우 / 컬럼 / 픽셀 | 공간 성분, 04.5의 (4.18)–(4.20) | 평균한 스택 |
| 암전류 | 분산법과 평균법에 의한 e⁻/s 단위의 $\mu_I$ | $t$에 대한 기울기(04.4) |
| 핫 픽셀 후보 | 평균 다크 이미지의 로버스트 이상값 | §6 |

가장 짧은 노출은 노출 0이 아닙니다. $\mu_I=60$ e⁻/s, $t_\text{min}=0.1$ s, $K=0.5$ DN/e⁻이면 $t_\text{min}$에서의 다크 평균은 페데스탈보다 3 DN 높고 다크 분산은 1.5 DN² 높습니다. 시간 암노이즈는 0.1 s에서 4.655 e⁻이지만 $t=0$으로 외삽하면 3.958 e⁻입니다(이론). 고정 노출에서의 값에는 암전류 샷 노이즈가 포함되어 있으므로 리드 노이즈가 **아닙니다**.

픽셀 단위 차감에 사용하는 마스터 다크는 정합된 $L_D$개 프레임의 픽셀별 평균입니다.

$$
\bar D[m][n]=\frac{1}{L_D}\sum_{l=0}^{L_D-1}D_l[m][n],\qquad
\operatorname{Var}\big(\bar D[m][n]\big)=\frac{\sigma_D^2}{L_D}
\tag{4.42}
$$

마스터 다크의 잔여 시간 노이즈 $\sigma_D^2/L_D$는 이를 사용해 보정한 모든 프레임에 똑같이 들어가며, 이후에 평균해도 사라지지 않습니다(04.10). `calibrate_dark`는 통계값을 보고하며 마스터 다크 이미지는 반환하지 않습니다. 마스터 다크 이미지는 NumPy에서 `stack.mean(axis=0)`입니다.

## 2. 프로토콜 A: 캡처

![그림 4-7. 다크 및 플랫 워크플로](../../../assets/04_Sensor_Noise/fig4-7_dark_flat_workflow.svg)

*그림 4-7. 개념: 다크 및 플랫 캡처와 처리 흐름(프로토콜 A, B, C → F). `examples/python/sensor_noise_figures.py`로 생성했습니다.*

| 항목 | 요구 사항 | 수준 |
|---|---|---|
| 차광 | 다크 박스와 캡 사용. 가장 긴 노출에서 덮개가 있을 때와 없을 때의 평균을 비교하고, 누광 점검을 반복 | 프로젝트 규칙 |
| 온도 | 첫 프레임 전에 열평형 도달(EMVA §6.5). 프레임마다 온도 기록 | EMVA shall / 프로젝트 규칙 |
| 노출당 프레임 수 | 시간 분산용 다크 쌍 [EMVA shall]. 평균과 마스터 다크용 $L_D\ge16$ 프레임 [프로젝트 규칙]. 불균일성용 $L=100$–500 [EMVA should, 일반적인 값] | 혼합 |
| 노출 시간 | 권장 최대값까지 등간격으로 최소 여섯 개(EMVA §7.1) | EMVA shall |
| 순서 | 자기 발열이 $t$와 공선형이 되지 않도록 교차 배치($t_1,t_6,t_2,t_5,\dots$) | 프로젝트 규칙 |
| 픽셀 집합 | 독립적인 학습용 스택으로 만든 하나의 ROI와 하나의 결함 마스크를 모든 $t$에 사용. 클리핑된 핫 픽셀을 노출마다 따로 제외하지 않음(04.5 §6) | 프로젝트 규칙 |
| 오프셋 | 코드 0인 픽셀이 약 0.5 % 미만(EMVA §6.5) | EMVA shall |
| 보상 | 암전류 평균 보상이나 옵티컬 블랙 클램핑이 활성화되어 있는지 기록. 활성화되어 있으면 평균법은 실패함(§4) | EMVA §3.1, §7.1 |

이 항목들을 충족한다고 EMVA 준수가 되는 것은 아닙니다. 이 장의 출력은 엔지니어링 분석입니다.

## 3. 배열에 대한 다크 도구

`calibrate_dark`는 고유 RAW 코드로 된 정수 스택(프레임, 로우, 컬럼), 또는 파일과 그 캡처 기록(§7)을 입력으로 받습니다. `cfa`를 지정하면 네 개의 Bayer 플레인을 분리해 채널별로 보고합니다. `K_dn_per_e`를 지정하면 전자 단위 값을 추가합니다.

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.temporal_statistics import dark_from_variance

rng = np.random.Generator(np.random.PCG64(11))
pattern = 64 + rng.normal(0, 1.0, (64, 64))                  # pixel DSNU, 1 DN rms
frames = np.rint(pattern + rng.normal(0, 2.0, (16, 64, 64))).astype(np.uint16)   # Simulated, t = 0.1 s
r = calibrate_dark(frames, white_level=4095, cfa="RGGB", K_dn_per_e=0.5)
for name, ch in r["v"]["channels"].items():
    print(name, "mean", round(ch["dark_mean_dn_at_t"], 2), "var", round(ch["var_dark_dn2_at_t"], 3),
          "DSNU", round(ch["dsnu_e"], 2), "e-  hot", ch["hot_pixel_count"], " read_noise_e_t0", ch["read_noise_e_t0"])
print(sorted({n[1] for n in r["notes"]}))
print("sigma_d at t:", dark_from_variance(5.5, 0.5)["v"], " at t->0:", dark_from_variance(4.0, 0.5)["v"])
print("low dark variance:", dark_from_variance(0.2, 0.5)["v"])
```

```text
R mean 63.98 var 4.082 DSNU 2.06 e-  hot 0  read_noise_e_t0 None
Gr mean 63.95 var 4.082 DSNU 1.96 e-  hot 0  read_noise_e_t0 None
Gb mean 64.03 var 4.11 DSNU 2.02 e-  hot 0  read_noise_e_t0 None
B mean 64.03 var 4.099 DSNU 1.91 e-  hot 0  read_noise_e_t0 None
['W_NEGATIVE_COMPONENT']
sigma_d at t: {'sigma_d_e': 4.654746681256314, 'status': 'measured'}  at t->0: {'sigma_d_e': 3.958114029012639, 'status': 'measured'}
low dark variance: {'sigma_d_e': 0.8, 'status': 'upper_bound'}
```

이 스택은 시뮬레이션입니다(로우 패턴과 컬럼 패턴이 없으므로 부호가 있는 로우/컬럼 성분이 0 주위에 흩어지고 그중 하나가 음수가 되어 `W_NEGATIVE_COMPONENT`가 나옵니다, 04.5). 노출이 하나뿐이라 외삽을 할 수 없으므로 `read_noise_e_t0`는 null입니다. 다크 분산 5.5 DN²와 4.0 DN²는 §1의 $t_\text{min}$ 예시입니다. 다크 분산이 $0.24\Delta^2$ 미만이면(여기서는 0.2 DN²) EMVA 상한 $0.40\Delta/K$(식 (54))만 얻을 수 있으며, 상태는 `upper_bound`입니다(04.3). 이 도구의 DSNU는 전대역 값이며, $\mathrm{DSNU}_{1288}$에는 EMVA 하이패스 필터가 필요합니다(04.5 §4, 04.10).

## 4. 노출 시간에 따른 암전류

`fit_dark_current`는 클리핑되지 않은 노출들에 대해 다크 평균과 다크 분산을 피팅합니다(04.4의 모델 (4.15), (4.16)). 분산 기울기 $S_\sigma=K^2\mu_I$는 **분산법** $\mu_I=S_\sigma/K^2$를, 평균 기울기 $S_\mu=K\mu_I$는 **평균법** $S_\mu/K$를 주며, $S_\sigma/S_\mu=K$로 PTC 게인을 교차 검증합니다. 이 비율은 평균 기울기가 분해될 때, 즉 $S_\mu\ge3\,\mathrm{SE}$일 때만 정의됩니다. 그렇지 않으면 도구은 해당 필드에 대해 `E_MEAN_SLOPE_UNRESOLVED`를 보고합니다. 평균 기울기가 0이라는 것은 암전류가 0이라는 증거가 **아닙니다**. 평균 보상이나 클램핑이 있으면 분산법만 사용할 수 있으며, 그것도 보상이 시간 분산을 바꾸지 않는 경우에 한합니다(EMVA §3.1, §7.1).

```python
from sensor_noise.dark_calibration import fit_dark_current

ts = [0.1, 0.5, 0.9, 1.3, 1.7, 2.1]                     # six equally spaced exposures [s]
series = [dict(t_s=t, mean_dn=64 + 30 * t, var_dn2=4 + 15 * t, se_mean_dn=0.01) for t in ts]
v = fit_dark_current(series, 0.5)["v"]
print("pedestal_t0_dn", round(v["pedestal_t0_dn"], 6), " var_dark_dn2_t0", round(v["var_dark_dn2_t0"], 6),
      " read_noise_e_t0", round(v["read_noise_e_t0"], 6), v["read_noise_status"])
print("dark current [e-/s]: mean method", round(v["dark_current_e_per_s_mean"], 6),
      " variance method", round(v["dark_current_e_per_s_var"], 6), " slope ratio", round(v["slope_ratio"], 6))
clamped = [dict(p, mean_dn=64.0) for p in series]       # mean compensated, variance still grows
r = fit_dark_current(clamped, 0.5)
print("compensated:", round(r["v"]["dark_current_e_per_s_var"], 6), r["v"]["dark_current_e_per_s_mean"],
      r["v"]["slope_ratio"], r["notes"])
print("four exposures:", fit_dark_current(series[:4], 0.5)["notes"])
print("two exposures:", fit_dark_current(series[:2], 0.5)["notes"][1])
```

```text
pedestal_t0_dn 64.0  var_dark_dn2_t0 4.0  read_noise_e_t0 3.958114 measured
dark current [e-/s]: mean method 60.0  variance method 60.0  slope ratio 0.5
compensated: 60.0 None None [['err', 'E_MEAN_SLOPE_UNRESOLVED', 'slope_ratio']]
four exposures: [['warn', 'W_FEWER_THAN_EMVA']]
two exposures: ['err', 'E_FIT_TOO_FEW_POINTS', 'exposure_series']
```

이론 입력: 평균 $64+30t$ DN, 분산 $4+15t$ DN², $K=0.5$ DN/e⁻. 두 방법 모두 60 e⁻/s를 주며, 비율은 $K$를 돌려줍니다. 평균이 보상되면 분산법만 남습니다. 노출이 여섯 개 미만이어도 `W_FEWER_THAN_EMVA`와 함께 계산은 수행되지만, 노출이 두 개면 다크 피팅 자체를 하지 않습니다. 두 방법이 일치하지 않으면(평균 기울기는 분해되는데 분산 기울기가 0인 경우) 도구은 `W_DARK_METHOD_DISAGREEMENT` 경고를 내고, 비율에 물리적 해석을 부여하지 않습니다. 같은 시리즈를 `calibrate_dark`에 `exposure_series`로 전달할 수 있으며, 요약값으로도, 노출별 프레임 그룹으로도 전달할 수 있습니다. EMVA는 암전류가 유의하지 않더라도 1시그마 불확도와 함께 보고하도록 요구합니다(§7.1).

## 5. 품질 진단

모든 진단은 **원래 RAW 코드**에 대해 동작하며, 프레임별로, 그리고 `cfa`를 지정하면 채널별로 집계됩니다. 경고에는 위치가 표시됩니다(`B[0]`은 B 플레인의 프레임 0). 이 진단들은 엔지니어링 힌트입니다. 어떤 진단도 파라미터를 바꾸지 않으며, 어떤 진단도 하드웨어 준수를 입증하지 않습니다.

| 키 | 집계 대상 | 임계값 | 비고 |
|---|---|---|---|
| `W_UNDERFLOW` | RAW 코드가 **0**인 비율 | 프레임과 채널별로 0.5 % 초과(엄격) | EMVA §6.5는 코드 0 픽셀이 약 0.5 % 미만일 것을 요구함. 오프셋이 너무 낮음 |
| `W_ZERO_PILEUP` | RAW 코드가 **선언된 블랙 레벨**과 같은 비율 | 프레임과 채널별로 > 0.5 %. `declared_bl_dn` / `bl_declared`가 없으면 N/A | 코드 누적(파일업)에 대한 힌트일 뿐임. 양자화와 작은 블랙 레벨로도 정상적으로 발생하며, 노이즈가 몇 DN인 다크 프레임에서는 구조상 상당한 비율의 코드가 블랙 레벨에 놓임. 데이터가 클리핑되었다고 결론 내리기 전에 옵티컬 블랙 영역과 비교할 것 |
| `W_SATURATED` | RAW 코드가 $W$와 같은 비율 | 프레임과 채널별로 > 0.2 % | 프로젝트 규칙. EMVA는 포화를 0.1–0.2 %로 정의함(§6.6) |
| `W_DRIFT` | 프레임 쌍의 두 프레임 평균의 차이 | $>5\sqrt{2\hat\sigma^2/n}$ **그리고** 두 프레임 평균 절댓값의 평균의 $>0.2\,\%$를 모두 만족 | 프로젝트 규칙. 한 임계값만으로는 경고하지 않음 |
| `W_FRAME_CORRELATION` | 서로 겹치지 않는 프레임 블록에서 구한 lag-1과 lag-$k$ 차분 분산의 비 $V_1/V_k$, $k=2$ | $\lvert V_1/V_k-1\rvert>3\,\mathrm{SE}$ | ≥ 32 프레임, 최소 세 블록, `capture_conditions_confirmed=True`가 필요함. 그렇지 않으면 N/A |
| `I_ADC_CODE_FACTOR` | 모든 코드의 최대공약수(> 1인 경우) | 정보 | `adc_lsb_dn`을 확인하라는 힌트. ADC 비트 심도를 결정하지 않으며 어떤 파라미터도 바꾸지 않음 |
| `W_NOISY_REFERENCE` | 유한 개 프레임 평균인 "깨끗한" 합성 목표 | 경고 | RAW 합성에 속함. [04.13](13_RAW_Noise_Synthesis.md) 참고 |

프레임 상관을 좀 더 자세히 보면, 다섯 프레임으로 된 각 블록은 프레임을 공유하지 않는 lag-1 쌍 하나와 lag-2 쌍 하나를 줍니다. SE는 블록별 값의 퍼짐에서 구합니다. 32 프레임이면 블록이 여섯 개뿐이므로, 3-SE 규칙은 자유도 5인 검정처럼 동작하여 백색 노이즈에서도 오경보를 냅니다. 32 프레임에서 백색 노이즈 시드 200개로 수행한 한 시뮬레이션에서 경보율은 약 2 %였습니다. 이 수치는 일반적인 보장이 아닙니다. "임계값 이내"가 프레임의 독립성을 증명하지는 않으므로, PTC 피팅에는 여전히 명시적인 `noise_whiteness_confirmed`가 필요합니다. 대표 스택에서 lag 의존성이 나타나면 `ptc_points_from_stacks`는 영향을 받는 포인트에 `frame_correlation` 플래그를 추가하고, 피팅은 표준 오차를 보고하지 않습니다(04.11).

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.quality import frame_correlation

rng = np.random.Generator(np.random.PCG64(21))
def codes(mean, sigma, shape):                    # Simulated integer RAW codes
    return np.clip(np.rint(mean + rng.normal(0, sigma, shape)), 0, 4095).astype(np.uint16)
def flagged(r, prefix):
    return [n[1:] for n in r["notes"] if n[1].startswith(prefix)]

d = codes(64, 2.0, (2, 64, 64))
d[0, 1::2, 1::2][0, :16] = 0                     # 16 of 1024 B samples of frame 0 at code 0
r = calibrate_dark(d, white_level=4095, cfa="RGGB")
print("underflow per channel:", flagged(r, "W_UNDERFLOW"), " B:", 16 / 1024, " whole frame:", 16 / 4096)
print("underflow, no CFA split:", flagged(calibrate_dark(d, white_level=4095), "W_UNDERFLOW"))
r = calibrate_dark(codes(4093, 3.0, (2, 64, 64)), white_level=4095)
print("saturated:", flagged(r, "W_SATURATED"))
r = calibrate_dark(codes(64, 2.0, (2, 64, 64)), white_level=4095, declared_bl_dn=64)
print("pile-up at BL:", flagged(r, "W_ZERO_PILEUP"),
      [round(x, 3) for x in r["v"]["quality"]["zero_pileup_by_frame"]])
r = calibrate_dark(codes(64, 2.0, (2, 64, 64)) * 16, white_level=65535)
print("code factor:", flagged(r, "I_ADC_CODE_FACTOR"), r["v"]["quality"]["adc_code_common_factor"],
      " variance still in stored DN:", round(r["v"]["var_dark_dn2_at_t"], 1))
p = codes(1000, 2.0, (2, 64, 64)); p[1] += 3      # +3 DN step: > 5 SE and > 0.2 % of 1000 DN
r = calibrate_dark(p, white_level=4095)
print("drift:", flagged(r, "W_DRIFT"), r["v"]["quality"]["drift"]["status"])
s = codes(64, 2.0, (32, 64, 64))
print("frame correlation, not confirmed:", frame_correlation(s)["v"]["status"])
c = frame_correlation(s, capture_conditions_confirmed=True)["v"]
print("frame correlation, confirmed:", c["status"], "blocks", c["n_blocks"], "ratio", round(c["ratio"], 3))
```

```text
underflow per channel: [['W_UNDERFLOW', 'B[0]']]  B: 0.015625  whole frame: 0.00390625
underflow, no CFA split: []
saturated: [['W_SATURATED', 'dark_stack[0]'], ['W_SATURATED', 'dark_stack[1]']]
pile-up at BL: [['W_ZERO_PILEUP', 'dark_stack[0]'], ['W_ZERO_PILEUP', 'dark_stack[1]']] [0.193, 0.195]
code factor: [['I_ADC_CODE_FACTOR', 'dark_stack']] 16  variance still in stored DN: 1029.6
drift: [['W_DRIFT', 'dark_stack']] drift
frame correlation, not confirmed: not_applicable
frame correlation, confirmed: within_threshold blocks 6 ratio 1.008
```

해석: B 플레인에서 코드 0이 1.6 %이면 `B[0]`에 대해 경고하지만, 같은 0 코드가 프레임 전체로는 0.39 %에 불과하므로 채널 분리가 없으면 눈에 띄지 않고 지나갑니다. 노이즈가 2 DN인 다크 프레임에서는 약 19 %의 코드가 블랙 레벨과 같으므로, 깨끗한 데이터에서도 `W_ZERO_PILEUP`이 발생합니다. 모든 코드가 16의 배수이면 힌트 계수 16이 나오지만 분산은 저장 DN 단위 그대로입니다. `adc_lsb_dn = 16`이 확인된 경우에만 약 1030/256 ≈ 4 고유 DN²가 되며, 어차피 §7의 파일 리더는 그런 데이터를 거부합니다. 캡처 조건이 확인되지 않으면 프레임 상관 검사는 N/A를 반환합니다.

## 6. 핫 픽셀

도구은 평균 다크 이미지에서 평균이 median + `hot_k`·$s$를 넘는 픽셀을 핫 픽셀 후보로 표시합니다. 여기서 $s=\max(1.4826\,\mathrm{MAD},\ \Delta/\sqrt{12})$이고 `hot_k`의 기본값은 5입니다 [프로젝트 규칙]. 하한 $\Delta/\sqrt{12}$는 대부분의 픽셀이 같은 코드를 가질 때(MAD = 0)에도 임계값이 유한하게 유지되도록 합니다. EMVA는 임계값을 규정하지 않으며, 결함을 로그 히스토그램과 누적 히스토그램으로 기술합니다(§4.4, §8.8). 결함 마스크는 독립적인 학습용 스택으로 만들고 모든 노출에 고정해서 사용하십시오(04.5 §6).

```python
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

stack = np.full((2, 10, 10), 64, dtype=np.uint16)
stack[:, 3, 7] = 200                                    # one hot pixel, otherwise flat
listed = calibrate_dark(stack, white_level=4095)["v"]
arrays = calibrate_dark(stack, white_level=4095, array_output=True)["v"]
print("hot pixels:", listed["hot_pixel_count"], " threshold [DN]:", round(listed["hot_threshold_dn"], 10))
print("default hot_mask:", type(listed["hot_mask"]).__name__,
      " array_output:", type(arrays["hot_mask"]).__name__, arrays["hot_mask"].dtype,
      np.argwhere(arrays["hot_mask"]).tolist())
print("same mask:", np.array_equal(np.array(listed["hot_mask"]), arrays["hot_mask"]))
```

```text
hot pixels: 1  threshold [DN]: 65.443375673
default hot_mask: list  array_output: ndarray bool [[3, 7]]
same mask: True
```

여기서는 MAD가 0이므로 $s=1/\sqrt{12}$이고 임계값은 $64+5/\sqrt{12}=65.4434$ DN입니다. (코드 64와 200은 공약수 8도 공유하므로, 이 장난감 스택은 `I_ADC_CODE_FACTOR`도 추가로 발생시킵니다.)

### 대형 배열

`array_output=True`를 지정하면 `calibrate_dark`의 핫 마스크를 NumPy 불리언 배열로, `prnu_flow_b`(플랫 흐름 B, 04.10)의 맵을 NumPy 마스크 배열로 반환합니다. 기본 중첩 리스트 인터페이스는 호환성을 위해 유지되며, 성능이 같다고 주장하지는 않습니다. JSON으로 내보낼 때는 경계에서 `tolist()`를 호출하고(마스크된 샘플은 null이 됨), 수치 작업과 NPY 내보내기에는 배열을 유지하십시오.

!!! note "벤치마크가 아닌 한 번의 시간 관측"
    한 머신에서 2048×2048 크기의 상수 프레임 두 개로 `array_output`만 바꾸어 실행했을 때, 전대역 `prnu_flow_b`는 배열로 약 0.26 s, 중첩 리스트로 약 57 s가 걸렸고, `calibrate_dark`는 약 0.37 s 대 약 17 s가 걸렸습니다. 이는 이 조건에서의 단일 관측입니다. 실제 90 프레임 캡처나 하이패스 처리의 실행 시간을 예측하지 않습니다.

## 7. RAW 파일 읽기: `noise-capture-record/0.2`

배열 대신 `calibrate_dark(path, white_level=..., capture_record=record)`는 디스크에 저장된 캡처를 받습니다. 기록은 바이트 구성을 명시적으로 기술하며, 파일 길이로부터 아무것도 추측하지 않습니다. 리더는 고유 ADC 스텝이 1인 **언팩, 리틀 엔디언, LSB 정렬** 샘플을 지원합니다. MIPI RAW10/RAW12나 다른 어떤 패킹 형식도 언팩하지 않습니다. 신뢰할 수 있는 도구로 먼저 언팩하고 그 결과를 언팩 형식으로 선언하십시오.

| 필드 | 의미 | 리더의 규칙 |
|---|---|---|
| `schema` | 기록 버전 | 반드시 `"noise-capture-record/0.2"` |
| `format.width`, `format.height` | 로우당 유효 샘플 수, 프레임당 로우 수 | ≥ 1인 정수 |
| `format.container_bits` | 저장된 샘플당 비트 수 | `.raw` 파일: 16만 허용. NPY: 8, 16, 32 또는 64이며, 배열의 정수 크기와 일치해야 함 |
| `format.adc_bits` | 고유 ADC 비트 심도 | ≤ `container_bits`. `white_level`은 2의 `adc_bits` 거듭제곱보다 작아야 함. 기록만 하며 재스케일에는 사용하지 않음 |
| `format.endianness` | 바이트 순서 | `"little"`만 허용 |
| `format.alignment` | 컨테이너 안에서 ADC 비트의 위치 | `"lsb"`만 허용. MSB 정렬 데이터(예: 16비트의 상위 비트에 놓인 12비트)는 고유 스텝이 저장 DN 16이므로 거부됨 |
| `format.packing` | 샘플 패킹 | 반드시 선언해야 하며 `"unpacked"`여야 함 |
| `format.raw_stride_bytes` | **로우 패딩을 포함한** 저장 로우당 바이트 수 | ≥ 폭 × 샘플당 바이트 수이고 샘플 크기의 배수. 패딩은 건너뜀. NPY 입력에는 패딩이 없어야 함(stride = 폭 × itemsize) |
| `format.adc_lsb_dn` | 저장 DN 단위의 고유 ADC 스텝 | 반드시 1(`adc_lsb_dn` 인수도 마찬가지) |
| `format.requant_step_dn` | 이후 재양자화의 스텝 | 반드시 `null` |
| `format.white_level` | 유효한 최대 코드 | `white_level` 인수와 같아야 함 |
| `format.bl_declared` | 선언된 블랙 레벨 | `declared_bl_dn` 인수가 주어지지 않으면 그 값으로 사용(`W_ZERO_PILEUP`용). 차감에는 사용하지 않음 |
| `frames[]` | 캡처 순서대로 최소 두 항목 | 아래 참고 |
| `frames[].file` | `path`와 같은 디렉터리의 파일 이름만(하위 경로 없음). `.raw` 또는 `.npy` | `path`는 첫 프레임의 파일이어야 함 |
| `frames[].frame_index` | 센서 프레임 카운터 | 정수, 고유, 엄격히 증가 |
| `frames[].timestamp_ns` | 캡처 시각 | 0부터 $2^{63}-1$까지의 정수, 감소하지 않음 |
| `frames[].kind` | 이 도구에서는 `"dark"` | 그 외의 값은 거부됨 |
| `frames[].exposure_s_effective` | 프레임 메타데이터나 레지스터 리드백에서 얻은 실제 적용 노출 | 양수 |
| `frames[].analog_gain_effective`, `digital_gain_effective` | 실제 적용 게인(선택) | 있으면 양수 |
| `frames[].sha256` | 파일 다이제스트(선택) | 16진수 64자리, 파일과 대조함 |

기록의 다른 필드(디바이스, 요청 설정, CFA 위상, 플립, 유효 영역, ROI, 마스크, 온도)는 캡처를 문서화하지만 리더가 적용하지는 않습니다. `cfa`, `roi`, `defect_mask`는 `calibrate_dark`에 명시적으로 전달하십시오. 기록의 JSON에는 NaN이나 Infinity가 들어가면 안 되며, 알 수 없는 값에는 `null`을 사용하십시오.

**파일.** 모든 프레임이 **같은** 파일을 가리키거나(하나의 연속 파일에 프레임이 연달아 저장됨), 모든 프레임이 **각자의** 파일을 가리켜야 합니다(파일당 한 프레임). 둘을 섞으면 거부됩니다. `.raw` 파일의 길이는 정확히 프레임 수 × 높이 × stride 바이트여야 합니다. 정수 NPY 파일은 선언된 컨테이너 폭, 형상, 프레임 수와 일치해야 하고, 리틀 엔디언이어야 하며, 로우 패딩이 없어야 합니다. 512 MiB보다 큰 캡처(stride × 높이 × 프레임 수, 또는 개별 파일 하나)는 `E_CAPTURE_SIZE`로 거부됩니다. 이는 리더의 엔지니어링 한계입니다.

**예시(시뮬레이션).** 로우마다 패딩 샘플이 8개인 32×48 다크 프레임 네 장을 하나의 연속 리틀 엔디언 uint16 파일로 기록합니다. 파일 결과는 배열 결과와 같습니다.

```python
import json, tempfile
from pathlib import Path
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(9))
L, H, W, PAD = 4, 32, 48, 8                       # 8 padding pixels at the end of every row
frames = np.rint(64 + rng.normal(0, 2.0, (L, H, W))).astype("<u2")    # Simulated codes
stored = np.full((L, H, W + PAD), 4000, dtype="<u2")                  # padding must be ignored
stored[:, :, :W] = frames

record = {
    "schema": "noise-capture-record/0.2",
    "label": "simulated",
    "format": {"width": W, "height": H, "container_bits": 16, "adc_bits": 12,
               "endianness": "little", "alignment": "lsb", "packing": "unpacked",
               "raw_stride_bytes": 2 * (W + PAD), "adc_lsb_dn": 1, "requant_step_dn": None,
               "white_level": 4095, "bl_declared": 64},
    "frames": [{"file": "dark_t010.raw", "frame_index": 100 + i, "timestamp_ns": 33_333_333 * i,
                "kind": "dark", "exposure_s_effective": 0.01} for i in range(L)],
}
with tempfile.TemporaryDirectory() as tmp:
    raw = Path(tmp) / "dark_t010.raw"
    stored.tofile(raw)                            # one contiguous file, frames back to back
    (Path(tmp) / "record.json").write_text(json.dumps(record))
    rec = json.loads((Path(tmp) / "record.json").read_text())
    from_file = calibrate_dark(raw, white_level=4095, capture_record=rec)
    from_array = calibrate_dark(frames, white_level=4095, declared_bl_dn=64)
    print("file bytes:", raw.stat().st_size, "= frames x height x stride =", L * H * 2 * (W + PAD))
    print("file result equals array result:", from_file["v"] == from_array["v"])
    print("temporal dark variance [DN^2]:", round(from_file["v"]["var_dark_dn2_at_t"], 4))
```

```text
file bytes: 14336 = frames x height x stride = 14336
file result equals array result: True
temporal dark variance [DN^2]: 4.2414
```

패딩 값 4000은 통계에 전혀 반영되지 않으며, `bl_declared`는 결과의 선언된 블랙 레벨이 됩니다. 다음은 같은 프레임을 프레임당 정수 NPY 파일 하나로 저장한 경우와, 리더가 거부하는 기록들입니다.

```python
import copy, tempfile
from pathlib import Path
import numpy as np
from sensor_noise.dark_calibration import calibrate_dark

rng = np.random.Generator(np.random.PCG64(9))
frames = np.rint(64 + rng.normal(0, 2.0, (4, 32, 48))).astype("<u2")
record = {
    "schema": "noise-capture-record/0.2",
    "format": {"width": 48, "height": 32, "container_bits": 16, "adc_bits": 12,
               "endianness": "little", "alignment": "lsb", "packing": "unpacked",
               "raw_stride_bytes": 96, "adc_lsb_dn": 1, "requant_step_dn": None,
               "white_level": 4095, "bl_declared": 64},
    "frames": [{"file": f"dark_{i}.npy", "frame_index": i, "timestamp_ns": 33_333_333 * i,
                "kind": "dark", "exposure_s_effective": 0.01} for i in range(4)],
}
with tempfile.TemporaryDirectory() as tmp:
    for i in range(4):
        np.save(Path(tmp) / f"dark_{i}.npy", frames[i])       # one integer NPY file per frame
    first = Path(tmp) / "dark_0.npy"
    ok = calibrate_dark(first, white_level=4095, capture_record=record)
    print("per-frame NPY equals array call:",
          ok["v"] == calibrate_dark(frames, white_level=4095, declared_bl_dn=64)["v"])
    for key, value in [("packing", "mipi_raw10"), ("alignment", "msb"), ("endianness", "big"),
                       ("packing", None), ("adc_lsb_dn", 16), ("raw_stride_bytes", 112)]:
        bad = copy.deepcopy(record)
        if value is None:
            del bad["format"][key]                         # packing not declared
        else:
            bad["format"][key] = value
        print(f"{key}={value}:", calibrate_dark(first, white_level=4095, capture_record=bad)["notes"][1])
    bad = copy.deepcopy(record)
    for f in bad["frames"]:
        f["file"] = f["file"].replace(".npy", ".dng")      # a container the reader does not know
    print("DNG file:", calibrate_dark(Path(tmp) / "dark_0.dng", white_level=4095, capture_record=bad)["notes"][1])
```

```text
per-frame NPY equals array call: True
packing=mipi_raw10: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.packing']
alignment=msb: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.alignment']
endianness=big: ['err', 'E_CAPTURE_FORMAT', 'capture_record.format.endianness']
packing=None: ['err', 'E_REQUIRED', 'capture_record.format.packing']
adc_lsb_dn=16: ['err', 'E_ADC_STEP_UNSUPPORTED', 'capture_record.format.adc_lsb_dn']
raw_stride_bytes=112: ['err', 'E_SHAPE', 'dark_stack']
DNG file: ['err', 'E_CAPTURE_FORMAT', 'capture_record.frames.file']
```

거부되는 경우(오류에 필드 경로가 표시됨): MIPI 패킹이나 다른 어떤 패킹 RAW, MSB 정렬, 빅 엔디언 데이터, 패킹 선언 누락, 1이 아닌 고유 스텝, 선언된 재양자화, NPY 입력의 로우 패딩, 알 수 없는 컨테이너나 파일 형식(여기서는 DNG. 16비트가 아닌 컨테이너를 쓰는 `.raw` 파일, 부동소수점 또는 빅 엔디언 NPY도 해당), 잘못된 파일 길이, `white_level`보다 큰 코드, 필수 기록 필드나 프레임 필드 누락, 중복되거나 감소하는 프레임 인덱스, SHA-256 불일치.

## 8. 흔한 실수

| 실수 | 결과 |
|---|---|
| 선언된 블랙 레벨을 측정한 다크 평균으로 사용함 | 암전류와 클램프 오프셋을 무시하게 됨. 밝은 프레임의 노출에서 `dark_mean_dn_at_t`를 측정할 것 |
| 고정 노출 암노이즈를 리드 노이즈로 보고함 | $K^2\mu_It$가 포함됨. 리드 노이즈에는 $t\to0$ 외삽이 필요함 |
| 흐름 B PTC의 모든 노출에 다크 쌍 하나를 사용함 | 다른 모든 포인트의 $x$와 $u$가 틀어짐(04.7) |
| 블랙 레벨 차감 후 0으로 클리핑함 | 평균과 분산이 편향됨(04.6 §6) |
| 포화된 핫 픽셀을 노출마다 따로 제거함 | 암전류 기울기에 선택 편향이 생김(04.5 §6) |
| `W_ZERO_PILEUP`을 클리핑의 증거로, 또는 "임계값 이내"를 프레임 독립성의 증거로 간주함 | 둘 다 힌트일 뿐임 |
| 패킹되었거나 MSB 정렬된 RAW를 리더에 입력함 | 거부됨. 언팩한 뒤 그 결과를 정직하게 선언할 것 |

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>. 사용한 부분: §3.1, §4.4, §6.5–§6.6 (Eq. (54)), §7.1, §8, §8.8.

이 페이지의 도구, 임계값, 기록 형식은 이 프로젝트의 엔지니어링 관례입니다. 하드웨어 측정은 하지 않았으며, 모든 수치는 이론값 또는 시뮬레이션 값입니다.

---

[← 이전: 04.8 시스템 게인과 변환 게인](08_System_Gain_and_Conversion_Gain.md) | [04 센서 노이즈](README.md) | [다음: 04.10 플랫 필드 캘리브레이션 →](10_Flat_Field_Calibration.md)
