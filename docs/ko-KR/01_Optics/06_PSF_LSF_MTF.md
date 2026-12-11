[English](../../en/01_Optics/06_PSF_LSF_MTF.md) | [简体中文](../../zh-CN/01_Optics/06_PSF_LSF_MTF.md) | **한국어**

# 01.6 PSF, LSF와 MTF

선명도는 공간 주파수의 함수로 다룰 때 가장 유용합니다. 즉, 미세한 정현파 패턴의 콘트라스트가 광학계와 픽셀을 거친 뒤 얼마나 남는지를 봅니다. 이 페이지에서는 PSF → OTF → MTF의 연결, 선 응답과 에지 응답, 회절 한계 MTF, 픽셀 개구 MTF, 그리고 MTF를 곱할 수 있는 조건을 정의합니다. MTF 측정(슬랜티드 에지)은 10장에서 다룹니다.

> **학습 목표**
>
> - 적분이 1인 PSF로부터 OTF를 유도하고, LSF와 ESF가 무엇인지 설명합니다.
> - 회절 한계 MTF와 픽셀 개구 MTF를 계산합니다.
> - MTF를 곱셈으로 연쇄할 수 있는 조건과, 그것에 통계적 독립성이 필요하지 않은 이유를 이해합니다.
> - 다색 전달을 올바른 순서(복소 OTF 먼저)로 평균합니다.

## 1. PSF에서 MTF까지

- **PSF**(점 확산 함수) $h(x,y)$는 한 점의 상입니다. 적분이 1일 때(01.5, (1.16a)) 평균 밝기를 보존하는 블러 커널입니다.
- **OTF**(광학 전달 함수)는 그 2차원 푸리에 변환입니다.

$$\mathrm{OTF}(\nu_x,\nu_y)=\iint h(x,y)\,e^{-i2\pi(\nu_xx+\nu_yy)}\,dx\,dy$$

$\iint h=1$이므로 별도의 정규화 없이 $\mathrm{OTF}(0,0)=1$입니다.
- **MTF**(변조 전달 함수)는 그 크기 $\mathrm{MTF}=\lvert\mathrm{OTF}\rvert$이며, 위상은 PTF(위상 전달 함수)입니다. 음의 실수 OTF(예: 디포커스에서의 콘트라스트 반전)는 양의 MTF와 180°의 위상을 가집니다.
- **LSF**(선 확산 함수)는 선의 상, 즉 PSF의 투영입니다: $\ell(x)=\int h(x,y)\,dy$. PSF의 적분이 1이면 LSF의 적분도 1입니다, $\int\ell\,dx=1$(단위: 1/길이). 그 1차원 푸리에 변환은 $\nu_y=0$ 방향의 OTF입니다.
- **ESF**(에지 확산 함수)는 단위 계단인 이상적인 직선 에지의 상으로, $e(x)=\int_{-\infty}^{x}\ell(t)\,dt$이며 0에서 1로 올라갑니다. 그 미분은 정규화하지 않은 이 LSF, $de/dx=\ell(x)$이며, 피크가 1이 되도록 스케일한 LSF가 아닙니다. 10장의 슬랜티드 에지 방법은 이 관계에 기반합니다.
- 회전 대칭 PSF의 경우 OTF는 한켈 변환 $2\pi\int_0^\infty h(r)\,J_0(2\pi\nu r)\,r\,dr$입니다.

주파수 단위는 밀리미터당 사이클(cy/mm)입니다. 라인 페어 하나가 한 주기이므로 lp/mm와 cy/mm는 같은 값을 가집니다. MTF는 우함수입니다: $\mathrm{MTF}(-\nu)=\mathrm{MTF}(\nu)$. 계산기는 $\nu\ge0$만 받습니다.

![그림 1-9. PSF, LSF와 ESF](../../../assets/01_Optics/fig1-9_psf_lsf_esf.svg)

*그림 1-9. 이론. 550 nm, $N_w=2$, 이상 렌즈. LSF와 ESF는 잘린 PSF 창이 아니라 회절 MTF(차단 주파수 너머에서 0)로부터 수치 적분(사다리꼴 공식, $[0,\nu_c]$ 위 2001개 주파수 노드)으로 계산하며, 결과는 정확한 값이 아니라 수치 근사입니다. 적분 1 정규화는 그림의 창이 아니라 $\mathrm{OTF}(0)=1$에서 옵니다. $\lvert x\rvert\le4$ µm 안에서 LSF의 적분은 약 0.964인데, 꼬리가 창 밖으로 이어지기 때문입니다. (a) PSF 단면과 LSF를 각각 자신의 피크로 나눈 것으로, 모양 비교용입니다. (b) ESF(왼쪽 축, 0에서 1로의 계단)와 적분이 1이고 표시용 피크 스케일링을 하지 않은 LSF, 단위 1/µm(오른쪽 축, 피크 $\ell(0)=8/(3\pi\lambda N_w)\approx0.772$ µm⁻¹). 점은 ESF의 수치 미분이며 적분이 1이고 표시용 피크 스케일링을 하지 않은 LSF 위에 놓입니다. `examples/python/optics_figures.py`로 생성.*

## 2. 회절 한계 MTF

원형 동공, 비간섭성, 단색, 수차 없음:

$$\mathrm{MTF}_\text{diff}(\nu)=\frac2\pi\left[\arccos s - s\sqrt{1-s^2}\right]=\frac{2\phi-\sin2\phi}{\pi},\quad \phi=\arccos s,\quad s=\frac{|\nu|}{\nu_c}\le1\tag{1.19}$$

- 차단 주파수는 $\nu_c=1/(\lambda N_w)$입니다(근축 근사; 엄밀하게는 $2\mathrm{NA}'/\lambda$, 01.3). 차단 주파수보다 높은 주파수에서 회절 MTF는 정확히 0이며, 계산기는 그러한 질의 주파수에 `W_ABOVE_CUTOFF`를 표시합니다.
- (1.19)는 서로 이동한 동공 두 개의 정규화된 겹침 면적(동공의 자기상관)입니다. 근축 모델에서 사출동 평면의 물리적 이동량은 $\Delta r=\lambda z_\text{XP}\nu$이며, $z_\text{XP}$는 사출동에서 상면까지의 거리입니다. 사출동 지름으로 나누면 $\Delta r/D_\text{XP}=\lambda N_w\nu=\nu/\nu_c=s$입니다. 무한대 초점에서는 $z_\text{XP}=fm_p$이고(01.3), $z_\text{XP}=f$일 때만 이동량을 $\lambda f\nu$로 쓸 수 있습니다. 무차원량 $\lambda\nu$는 방향 코사인 좌표의 이동량입니다.
- **수치 계산(프로젝트 규칙).** 차단 주파수 근처에서는 $1-s$의 유효 자릿수가 손실됩니다. 계산기는 $\varepsilon=(\nu_c-\nu)/\nu_c$를 직접 계산하고(Sterbenz 보조정리에 의해 정확), $\phi=2\arcsin\sqrt{\varepsilon/2}$로 두며, $x=2\phi$에 대해 $x-\sin x$를 급수로 합산합니다. 반환되는 binary64 차단 주파수가 경계이며, 그 이상의 주파수는 정확히 0을 반환합니다.

## 3. 픽셀 개구 MTF

샘플링 전에 각 픽셀은 감광 면적에 걸쳐 빛을 적분합니다. 폭 $a_x\times a_y$의 균일한 직사각형 개구에 대해서는 다음과 같습니다.

$$\mathrm{MTF}_\text{pix}(\nu_x,\nu_y)=\left\lvert\operatorname{sinc}(a_x\nu_x)\operatorname{sinc}(a_y\nu_y)\right\rvert,\qquad \operatorname{sinc}x=\frac{\sin\pi x}{\pi x}\tag{1.20}$$

- 1차원: $\nu_y=0$. 전폭 개구 $a=p$일 때 나이퀴스트 $1/(2p)$에서의 값은 $\operatorname{sinc}(1/2)=2/\pi\approx0.637$입니다.
- $\nu=k/a$에서의 영점은 정확합니다. 구현은 정확하게 범위 축소한 $\sin(\pi x)$를 사용하므로, 정수 $x$에서의 결과는 $1.2\times10^{-16}$이 아니라 0입니다.
- **픽셀 개구는 피치가 아닙니다.** $a\le p$는 빛을 모으는 폭이며, $a>p$는 거부됩니다(`E_RANGE`). 실제 픽셀의 유효 개구는 확산과 크로스토크를 포함하며 완전한 직사각형이 아닙니다(02장).
- **픽셀 MTF는 샘플링이 아닙니다.** 개구 적분은 이동 불변 저역 통과 필터입니다. 그 뒤에 오는 샘플링은 스펙트럼을 복제하며 MTF의 일부가 아닙니다(01.7).

## 4. 연쇄(캐스케이드)

$$\mathrm{OTF}_\text{sys}=\mathrm{OTF}_\text{opt}\cdot\mathrm{OTF}_\text{pix}\cdot\prod_k\mathrm{OTF}_k,\qquad \mathrm{MTF}_\text{sys}=\prod\lvert\mathrm{OTF}\rvert\tag{1.21}$$

조건: 모든 단계가 **결정론적 선형 이동 불변(LSI)** 연산자이고, 모두 같은 좌표(상면, 또는 배율을 통해 같은 주파수 단위로 환산한 좌표)로 표현되며, 직렬로 작용해야 합니다. 이는 합성곱 정리에서 나옵니다. **통계적 독립성은 필요하지 않으며 그 근거도 아닙니다**. 샘플링은 이동 불변이 아니므로 (1.21)은 샘플링 이전의 블러만 기술합니다.

**광학 MTF와 시스템 MTF.** 광학 MTF는 렌즈만 포함하며 화면 위치, 방위(탄젠셜/새지털), 디포커스, 파장에 따라 달라집니다. 시스템 MTF는 모든 LSI 단계, 즉 렌즈, 픽셀 개구, (있다면) 광학 저역 통과 필터, 선형 처리를 곱한 것입니다. 샤프닝은 시스템 MTF를 1보다 크게 만들 수 있습니다(10장).

![그림 1-10. MTF](../../../assets/01_Optics/fig1-10_mtf.svg)

*그림 1-10. 이론. 단색 550 nm, 광축 위, 최적 초점. 세 가지 작동 F 넘버에 대한 회절 MTF, $a=1$ µm에 대한 픽셀 개구 MTF, 그리고 $N_w=2$에서 둘의 곱. 세로선은 1 µm 피치의 나이퀴스트 주파수입니다. `examples/python/optics_figures.py`로 생성.*

## 5. 다색 전달

$$\mathrm{OTF}_\text{poly}(\nu)=\frac{\sum_i w_i\,\mathrm{OTF}_{\lambda_i}(\nu)}{\sum_i w_i},\qquad \mathrm{MTF}_\text{poly}=\lvert\mathrm{OTF}_\text{poly}\rvert$$

- **복소** OTF를 먼저 평균한 뒤 크기를 취합니다. OTF가 +0.5와 −0.5(디포커스에서의 콘트라스트 반전)인 같은 가중치의 두 성분은 다색 MTF 0을 줍니다. 크기를 평균하면 0.5가 됩니다.
- 수차 없는 회절 OTF(실수이며 음이 아님)에서는 두 순서의 결과가 같지만, 수차나 디포커스가 있으면 다릅니다.
- 가중치 $w_i$는 광자 기준입니다: 광원 광자 스펙트럼 × 투과율 × QE(01.11).
- 계산기는 **단색 전용**이며, `weights` 입력은 거부됩니다(`E_UNSUPPORTED_FIELD`).

## 6. 실제 렌즈와의 차이

- 실제 광학 MTF는 최대 회절 한계까지이며[S3-15], 화면 전체와 방위에 따라 달라집니다.
- 실제 픽셀에는 확산과 크로스토크가 있어 응답이 완전한 직사각형이 아닙니다.
- 측정된 MTF(10장)는 시스템 응답이며 샘플링 위상에도 의존합니다.

## 7. 엔지니어링 예제

**EX-6, 이론.** 550 nm, $N_w=2$, 전폭 개구의 1 µm 피치:

```python
# Run from examples/python
from optics import calculate

r = calculate("diffraction_mtf", {"lambda_nm": 550, "N_w": 2, "pitch_um": 1.0,
                                  "nu_cy_mm": [0, 250, 500, 909.09, 1000, 2000]})
v = r["v"]
print("cutoff =", round(v["cutoff_cy_mm"], 3), "cy/mm")
print("MTF at Nyquist:", {k: round(x, 4) for k, x in v["mtf_at_nyquist"].items()})
print("diffraction:", [round(x, 4) for x in v["mtf_diff"]])
print("pixel      :", [round(x, 4) for x in v["mtf_pix"]])
print([n for n in r["notes"] if n[1] == "W_ABOVE_CUTOFF"])
```

출력:

```text
cutoff = 909.091 cy/mm
MTF at Nyquist: {'diff': 0.3368, 'pix': 0.6366, 'product': 0.2144}
diffraction: [1.0, 0.6543, 0.3368, 0.0, 0, 0]
pixel      : [1.0, 0.9003, 0.6366, 0.0986, 0, 0]
[['warn', 'W_ABOVE_CUTOFF', 'nu_cy_mm[4]'], ['warn', 'W_ABOVE_CUTOFF', 'nu_cy_mm[5]']]
```

나이퀴스트(500 cy/mm)에서 이상적인 곱은 $0.337\times0.637=0.214$입니다. 차단 주파수 바로 아래인 909.09 cy/mm에서 회절 MTF는 매우 작지만 0은 아닙니다(반올림하면 0.0). 1000과 2000 cy/mm에서는 정확히 0이며 경고가 표시됩니다. 그곳에서 픽셀 MTF가 0인 이유는 1000과 2000 cy/mm가 $a=1$ µm일 때 sinc의 영점이기 때문입니다.

## 계산기 {#calculator}

회절, MTF 및 샘플링 계산기(Tool C)는 [01.7](07_Sampling_Nyquist_Aliasing.md#calculator) 페이지에 있으며, 같은 곡선을 계산합니다.

## 8. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| 피크 정규화된 PSF를 사용한 뒤 OTF를 영 주파수 값으로 정규화함 | 적분이 1인 PSF를 사용합니다. 그러면 OTF(0) = 1입니다 |
| "단계들이 독립이므로" MTF를 곱함 | 곱셈은 독립성이 아니라 LSI 연쇄에서 나옵니다 |
| MTF 곱에 앨리어싱을 포함함 | 샘플링은 이동 불변이 아닙니다. 앨리어싱은 01.7에서 다룹니다 |
| 파장에 대해 MTF를 평균함 | 복소 OTF를 평균한 뒤 크기를 취합니다 |
| 차단 주파수 너머에 0이 아닌 광학 MTF를 그림 | 회절 MTF는 $\nu\ge\nu_c$에서 정확히 0입니다 |
| 밝히지 않고 피치를 픽셀 개구로 사용함 | $a=p$는 전폭 가정이므로 명시합니다 |

## 참고 문헌

- [S1-03] J. W. Goodman, *Introduction to Fourier Optics*; [S1-04] G. D. Boreman, *Modulation Transfer Function in Optical and Electro-Optical Systems*(서지 정보만).
- [S3-05] Edmund Optics, *Introduction to Modulation Transfer Function*(식 (4)–(6)).
- [S3-15] Imatest, *Diffraction and optimum aperture*.
- [S3-16] R. Juergens, OPTI 517 *Image Quality*(일부).
- [S3-17] Opticks 문서, *Static Contributors to the MTF: Detector*.
- [S3-24] SPIE 발췌, *Diffraction MTF*(일부); [S3-25] J. A. Shaw, EELE582(일부).

---

[← 이전: 01.5 회절과 에어리 디스크](05_Diffraction_and_Airy_Disk.md) | [목차](README.md) | [다음: 01.7 공간 샘플링, 나이퀴스트와 앨리어싱 →](07_Sampling_Nyquist_Aliasing.md)
