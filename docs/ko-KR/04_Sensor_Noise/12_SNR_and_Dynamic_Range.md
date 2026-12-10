[English](../../en/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md) | [简体中文](../../zh-CN/04_Sensor_Noise/12_SNR_and_Dynamic_Range.md) | **한국어**

# 04.12 SNR과 다이내믹 레인지

신호 대 잡음비와 다이내믹 레인지는 노이즈 모델을 사람들이 센서 간에 비교하는 두 개의 숫자로 요약합니다. 이 숫자들은 모두가 같은 정의를 사용할 때만 비교할 수 있습니다. 이 페이지에서는 SNR, 절대 감도 임계값 $\mu_{p.\min}$, DR에 대한 EMVA 1288 정의, 고정 패턴 노이즈를 포함한 총 SNR, SNR/DR 도구의 출력 분류와 경계 사례, 그리고 다른 장에서 쓰는 단순화된 DR 식과의 차이 크기를 다룹니다.

> **학습 목표**
>
> - EMVA 파라미터로부터 시간 SNR과 총 SNR을 전자 단위와 광자 단위로 계산합니다.
> - 양자화 항과 $+1/2$를 포함한 EMVA의 정확한 해를 사용해 SNR = 1로부터 $\mu_{e.\min}$을 유도합니다.
> - 포화 용량으로부터 DR을 계산하고, 포화 용량, 풀 웰 용량, ADC 코드 상한을 구분합니다.
> - 단순화된 비율 "풀 웰 / 리드 노이즈"가 왜 더 높은 DR을 주는지, 예제에서 얼마나 높은지 설명합니다.
> - 출력 분류 `measured`, `dr_lower_bound`와 `null` 또는 경고를 반환하는 경계 사례를 구별합니다.

## 1. 시간 SNR

EMVA는 SNR을 순평균을 시간 표준편차로 나눈 값으로 정의하고, 이를 픽셀당 광자 수의 함수로 씁니다 [R1, §2.6, 식 (20)(21), p.11].

$$
\mathrm{SNR}=\frac{\mu_y-\mu_{y.\text{dark}}}{\sigma_y},\qquad
\mathrm{SNR}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\sigma_q^2/K^2+\eta\mu_p}}
\tag{4.49}
$$

| 기호 | 단위 | 의미 |
|---|---|---|
| $\mu_p$ | photons | 노출 동안 픽셀 면적당 평균 광자 수 |
| $\eta$ | 1 | 총 양자 효율. $\mu_e=\eta\mu_p$ |
| $\sigma_d$ | e⁻ | 시간 암노이즈(04.3) |
| $\sigma_q^2/K^2$ | e⁻² | 입력으로 환산한 양자화 분산(고유 ADC 스텝에서 $\sigma_q^2=1/12$ DN²) |
| $K$ | DN/e⁻ | 전체 시스템 게인(04.8) |

낮은 신호에서는 바닥 $\sigma_d^2+\sigma_q^2/K^2$가 지배적이어서 SNR이 $\mu_e$에 선형으로 증가하고, 높은 신호에서는 샷 노이즈가 지배적이어서 SNR이 $\sqrt{\mu_e}$에 가까워집니다. $\eta=1$이고 암노이즈가 없으면 이상적인 센서는 $\mathrm{SNR}=\sqrt{\mu_p}$를 가집니다 [R1, 식 (23), p.11].

## 2. 절대 감도 임계값

임계값은 SNR = 1이 되는 신호입니다. (4.49)를 1로 두면 이차방정식 $\mu_e^2=\sigma_d^2+\sigma_q^2/K^2+\mu_e$와 그 양의 근을 얻습니다 [R1, 식 (26)(27), p.11–12].

$$
\mu_{e.\min}=\sqrt{\sigma_d^2+\sigma_q^2/K^2+\tfrac14}+\tfrac12,\qquad
\mu_{p.\min}=\mu_{e.\min}/\eta
\tag{4.50}
$$

Release 4.0은 Release 3.1의 이전 근사 $\sigma_{y.\text{dark}}/K+1/2$ 대신 이 정확한 해를 사용합니다 [R1, App. E.1 item 6, p.48]. 임계값은 항상 전자 단위의 노이즈 바닥보다 위에 있습니다. $\sigma_d=\sigma_q=0$인 이상적인 센서도 $\mu_{e.\min}=1$ e⁻를 가지는데, 전자 하나에서 자기 자신의 샷 노이즈가 전자 하나이기 때문입니다.

## 3. 다이내믹 레인지

$$
\mathrm{DR}=\frac{\mu_{p.\text{sat}}}{\mu_{p.\min}}=\frac{\mu_{e.\text{sat}}}{\mu_{e.\min}},\qquad
\mathrm{DR}_\text{dB}=20\log_{10}\mathrm{DR}
\tag{4.51}
$$

DR은 EMVA 식 (28) [R1, p.12]이며, dB 관례는 §6.6 [R1, p.24]을 따릅니다. 도구은 $\log_2\mathrm{DR}$도 스톱 단위로 제공합니다. $\mu_{e.\text{sat}}$는 **포화 용량**, 즉 픽셀의 0.1–0.2 %가 최대값에 도달하는 평균 신호입니다 [R1, §6.6, p.23]. 포화 용량은 보통 풀 웰 용량보다 작습니다 [R1, §2.7, p.11]. 다음 세 가지 용량을 섞어 쓰면 안 됩니다.

| 용량 | 정의 | 도구 레이블 `mu_e_sat_kind` |
|---|---|---|
| EMVA 포화 용량 | 0.1–0.2 % 규칙으로 측정 | `measured_saturation_capacity` |
| ADC 코드 상한 $(W-\mathrm{BL})/K$ | 코드 범위로부터 구한 이론값 | `adc_top_theory`(기본값) |
| 풀 웰 용량(FWC) | 픽셀의 물리적 전하 용량. RAW에서 직접 측정할 수 없음 | `fwc_theory` |

레이블은 변경 없이 출력으로 전달됩니다. 이론적인 용량이 도구를 거쳤다고 해서 측정값이 되지는 않습니다.

여기서 DR은 하나의 게인에서 하나의 노출이 갖는 범위입니다. HCG/LCG 모드의 결합 DR(04.8)은 이론적 상한이며, 두 선형 범위의 겹침 구간 안에서, 두 포화 끝점보다 엄격하게 아래에서, LCG SNR 목표가 충족될 때만 유효합니다. 다중 노출 HDR은 09장의 주제입니다.

## 4. 고정 패턴 노이즈를 포함한 총 SNR

한 프레임 안에서는 공간 불균일성이 시간 노이즈에 더해집니다 [R1, §8.5, 식 (69), p.30]. 포화에서의 샷 노이즈 한계는 EMVA 식 (55) [R1, p.24]입니다.

$$
\mathrm{SNR}_\text{total}(\mu_p)=\frac{\eta\mu_p}{\sqrt{\sigma_d^2+\mathrm{DSNU}_{1288}^2+\sigma_q^2/K^2+\eta\mu_p+\mathrm{PRNU}_{1288}^2(\eta\mu_p)^2}},\qquad
\mathrm{SNR}_\max=\sqrt{\mu_{e.\text{sat}}}
\tag{4.52, 4.53}
$$

PRNU 항은 $\mu_e^2$처럼 증가하므로 총 SNR은 결코 $1/\mathrm{PRNU}$를 넘을 수 없지만, 시간 SNR은 $\sqrt{\mu_e}$로 계속 증가합니다. "최대 SNR" 값은 두 가지이며 도구은 둘 다 보고합니다: `snr_max_shot` $=\sqrt{\mu_{e.\text{sat}}}$(샷 노이즈만)와 `snr_at_sat` $=\mu_{e.\text{sat}}/\sqrt{\sigma_d^2+\sigma_q^2/K^2+\mu_{e.\text{sat}}}$(바닥 포함).

![그림 4-15. EMVA SNR과 다이내믹 레인지](../../../assets/04_Sensor_Noise/fig4-15_snr_dr.svg)

*그림 4-15. EMVA SNR과 다이내믹 레인지. 이론. 픽셀당 광자 수에 대한 SNR과 이상적인 SNR, μp.min, 포화, DR. K = 0.5 DN/e⁻, σd = 2 e⁻, μe.sat = 10 000 e⁻, η = 0.6, PRNU와 DSNU 없음. 실제 센서가 아닌 모델 파라미터입니다. `examples/python/sensor_noise_figures.py`로 생성했습니다.*

## 5. 계산 예제

모델 파라미터(이론, 실제 센서 아님): $K=0.5$ DN/e⁻, $\sigma_d=2$ e⁻, $\sigma_q^2=1/12$ DN², $\mu_{e.\text{sat}}=10\,000$ e⁻, $\eta=0.6$. 총 SNR에는 추가로 DSNU = 1 e⁻, PRNU = 1 %.

```python
from sensor_noise.noise_metrics import noise_metrics

r = noise_metrics(0.5, 10000, 0.6, [1, 10, 100, 1000, 10000], sigma_d_e=2.0,
                  dsnu_e=1.0, prnu=0.01)["v"]          # model parameters, not a sensor
print("noise floor   %.6f e-^2" % r["noise_floor_e2"])
print("mu_e.min      %.6f e-,  mu_p.min %.6f photons" % (r["mu_e_min"], r["mu_p_min"]))
print("DR            %.2f = %.2f dB = %.2f stops" % (r["dr"], r["dr_db"], r["dr_stops"]))
print("simplified    %.2f dB  (mu_e.sat / sigma_d, not EMVA)" % r["dr_simplified_db"])
print("SNR           ", [round(v, 4) for v in r["snr"]])
print("SNR total     ", [round(v, 4) for v in r["snr_total"]])
print("SNR_max shot  %.1f (%.1f dB), SNR at saturation %.4f"
      % (r["snr_max_shot"], r["snr_max_shot_db"], r["snr_at_sat"]))
```

출력:

```text
noise floor   4.333333 e-^2
mu_e.min      2.640872 e-,  mu_p.min 4.401453 photons
DR            3786.63 = 71.57 dB = 11.89 stops
simplified    73.98 dB  (mu_e.sat / sigma_d, not EMVA)
SNR            [0.433, 2.6414, 9.7901, 31.5545, 99.9783]
SNR total      [0.3974, 2.5529, 9.6976, 30.0783, 70.7013]
SNR_max shot  100.0 (40.0 dB), SNR at saturation 99.9783
```

바닥은 $4+\tfrac{1/12}{0.25}=13/3$ e⁻²입니다. $\mu_e=10\,000$에서 시간 SNR은 99.98이지만, PRNU 때문에 총 SNR은 70.70으로 제한됩니다.

## 6. 단순화된 DR 식

[02장](../02_Image_Sensor/README.md)과 다른 간이 추정은 $\mathrm{DR}=20\log_{10}(\mathrm{FWC}/\sigma_\text{read})$를 사용합니다. §5의 파라미터로는 $20\log_{10}(10\,000/2)=73.98$ dB가 되며, EMVA 정의의 71.57 dB보다 2.41 dB, 즉 0.4 스톱 높습니다. 세 가지가 다릅니다.

| 항목 | 단순화 | EMVA (4.50)–(4.51) |
|---|---|---|
| 상단 | FWC | 포화 용량, 보통 더 작음 |
| 하단 | $\sigma_\text{read}$ | $\mu_{e.\min}$: SNR = 1, 양자화와 $+1/2$ 샷 항 포함 |
| 노이즈 | 리드 노이즈만 | 측정 노출에서의 시간 암노이즈와 양자화 |

단순화된 수치는 같은 관례 아래에서 빠르게 비교할 때 유용합니다. 이는 EMVA 값이 아니며, 도구은 이를 "simplified, not EMVA"(단순화, EMVA 아님)로 표시합니다(`dr_simplified_db`).

## 7. 출력 분류와 경계

| 경우 | 도구 동작 |
|---|---|
| 암노이즈 `measured` | 계산한 대로의 $\mu_{e.\min}$과 DR |
| 다크 분산이 $0.24\Delta^2$ 미만(EMVA 식 (54)) | $\sigma_{y.\text{dark}}=0.49\Delta$ DN을 대입함. $\mu_{e.\min}$은 **상한**, DR은 **하한**. `status = "dr_lower_bound"`, `W_LOW_DARK_NOISE` |
| 다크 입력이 유효하지 않음 | 출력 없음 |
| $\sigma_d=0$이고 $\sigma_q=0$(이론) | $\mu_{e.\min}=1$ e⁻. 단순화 DR은 `E_ZERO_READ_NOISE`와 함께 `null` |
| $\mu_e=0$ | SNR = 0, dB 단위 SNR은 `null` |
| DR < 1(포화가 임계값보다 아래) | `W_BELOW_THRESHOLD`와 함께 값을 반환함. 다이내믹 레인지라고 부르지 않음 |

```python
from sensor_noise.noise_metrics import noise_metrics

low = noise_metrics(0.5, 10000, 0.6, [0], var_dark_dn2=0.2)      # below 0.24 DN^2
print(low["v"]["status"], "mu_e.min <= %.4f e-, DR >= %.2f dB" % (low["v"]["mu_e_min"], low["v"]["dr_db"]),
      low["notes"], "SNR(0) =", low["v"]["snr"], low["v"]["snr_db"])
below = noise_metrics(0.5, 2, 0.6, [1], sigma_d_e=2.0)            # saturation below threshold
print("DR = %.4f" % below["v"]["dr"], below["notes"])
ideal = noise_metrics(0.5, 10000, 1.0, [100], sigma_d_e=0.0, quant_var_dn2=0.0)
print("mu_e.min = %.1f e-, SNR(100) = %.1f, simplified:" % (ideal["v"]["mu_e_min"], ideal["v"]["snr"][0]),
      ideal["v"]["dr_simplified_db"], ideal["notes"])
```

출력:

```text
dr_lower_bound mu_e.min <= 1.6002 e-, DR >= 75.92 dB [['warn', 'W_LOW_DARK_NOISE']] SNR(0) = [0.0] [None]
DR = 0.7573 [['warn', 'W_BELOW_THRESHOLD']]
mu_e.min = 1.0 e-, SNR(100) = 10.0, simplified: None [['err', 'E_ZERO_READ_NOISE', 'dr_simplified_db']]
```

**EMVA App. C.4는 식 (26)이 아닙니다.** 이 부록은 엔지니어링 예시로 $255/0.49=520.408$을 인용합니다 [R1, App. C.4, p.45–46]. 같은 수치($\sigma_{y.\text{dark}}=0.49$ DN, $K=1$, 순포화 255, 별도의 양자화 항 없음)에 식 (26)–(28)을 적용하면 $\mu_{e.\min}=1.20007$ e⁻, DR = 212.487(46.547 dB)이 됩니다. 도구은 식 (26)–(28)만 사용합니다.

## 8. SNR/DR 계산기

이 계산기는 입력한 파라미터에 대해 브라우저에서 (4.49)–(4.53)을 계산합니다: 노이즈 바닥, $\mu_{e.\min}$, $\mu_{p.\min}$, 비율·dB·스톱 단위의 DR, 선택한 신호에서의 SNR과 총 SNR, 두 가지 최대 SNR 값, 그리고 비교용 단순화 DR. 이는 이론 계산기입니다. 결과의 품질은 파라미터의 품질을 넘지 못하며, 용량은 입력할 때의 레이블을 유지합니다. 계산기는 §7의 규칙을 적용합니다: 다크 분산이 $0.24\Delta^2$ 미만이면 값 대신 한계값을 주고, 노이즈 바닥이 0이면 단순화 DR을 N/A로 두며, DR < 1은 다이내믹 레인지로 보고하지 않고 플래그로 표시합니다.

<div class="timing-calc noise-calc" data-noise-calculator="noise_metrics" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 9. 흔한 실수와 한계

- **FWC를 상단으로 사용함.** EMVA DR은 포화 용량을 사용합니다. 데이터시트의 FWC나 $(W-\mathrm{BL})/K$로 구한 FWC는 다른, 이론적인 양입니다.
- **긴 노출에 $t\to0$의 리드 노이즈를 사용함.** 측정 노출에서의 암노이즈에는 암전류 샷 노이즈가 포함됩니다(04.4).
- **양자화를 빠뜨림.** $K$가 작으면 항 $\sigma_q^2/K^2$를 무시할 수 없습니다. §5에서 $K=0.5$ DN/e⁻일 때 이 항은 1/3 e⁻²를 더합니다.
- **서로 다른 관례의 dB 단위 SNR을 비교함.** 여기서 dB 단위 SNR은 진폭 비의 $20\log_{10}$입니다. 비교하는 수치의 관례를 확인하십시오.
- **한계.** 선형 카메라, 하나의 설정, 하나의 노출. 이 페이지의 모든 수치는 모델 파라미터를 사용한 이론값이며, 측정값은 없고, 여기의 어떤 것도 EMVA 1288 결과가 아닙니다.

## 참고문헌

- [R1] EMVA, *EMVA Standard 1288: Standard for Characterization of Image Sensors and Cameras, Release 4.0 Linear*, 16 June 2021. <https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf>

---

[← 이전: 04.11 노이즈 파라미터 피팅](11_Noise_Parameter_Fitting.md) | [04 센서 노이즈](README.md) | [다음: 04.13 RAW 노이즈 합성 →](13_RAW_Noise_Synthesis.md)
