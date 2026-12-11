[English](../../en/01_Optics/04_Focus_and_Depth_of_Field.md) | [简体中文](../../zh-CN/01_Optics/04_Focus_and_Depth_of_Field.md) | **한국어**

# 01.4 초점과 피사계 심도

렌즈는 정확히 하나의 물체 거리에만 초점을 맞춥니다. 그보다 가깝거나 먼 물체는 센서 위에 작은 블러 원을 만들며, 이 블러 원이 합의된 직경보다 작게 유지되는 한 선명한 것으로 간주합니다. 이 페이지에서는 정확한 근점 및 원점 한계, 과초점 거리와 상 측 초점 심도를 유도하고, 널리 쓰이는 근사식이 언제 정확한지 보여 줍니다.

> **학습 목표**
>
> - 착란원(CoC)이 광학 상수가 아니라 규약임을 설명합니다.
> - 정확한 근점/원점 한계와 과초점 거리를 계산하고, 원점 한계가 무한대가 되는 경우를 알아봅니다.
> - 근사식 $2Ncs^2/f^2$가 정확해지는 두 가지 조건을 압니다.
> - 물체 측 피사계 심도와 상 측 초점 심도를 구분하고, 반폭과 전폭을 구분합니다.

## 1. 블러 원과 착란원

![그림 1-6. 착란원](../../../assets/01_Optics/fig1-6_circle_of_confusion.svg)

*그림 1-6. 개념, 축척 무관(개념도). 렌즈가 $s$에 초점을 맞추고 있을 때, 더 가까운 점은 센서 뒤에, 더 먼 점은 센서 앞에 초점을 맺으며, 각각 센서 위에 블러 원을 만듭니다. 블러가 착란원보다 작게 유지되는 거리 범위가 피사계 심도입니다. `examples/python/optics_figures.py`로 생성.*

거리 $x$에 있는 물체는 $s_i(x)$에 결상됩니다. 센서가 $s_i(s)$에 있을 때($s$에 초점), 직경 $f/N$인 입사동에서 나온 원뿔은 센서를 다음 직경의 블러 원으로 자릅니다.

$$b(x)=\frac fN\,\frac{\lvert s_i(x)-s_i(s)\rvert}{s_i(x)}.$$

$b=c$로 놓고 $x$에 대해 풀면 두 한계가 얻어집니다.

**착란원 $c$는 규약입니다(프로젝트 규칙).** 출력 크기와 관찰 거리에 따라 달라집니다. 흔한 선택은 "유효 감광 영역의 대각선을 상수로 나눈 값" 또는 "픽셀 피치의 1~2배"입니다. 계산기에는 **착란원의 기본값이 없습니다**. 반드시 입력해야 하며(그렇지 않으면 `E_REQUIRED`), 입력값은 결과에 함께 표시됩니다. 계산기에 미리 채워진 값은 예시로 표시됩니다.

## 2. 정확한 한계

얇은 렌즈, 렌즈 위치의 동공($m_p=1$), 렌즈로부터의 거리, 센서 위의 착란원 직경 $c$:

$$H=\frac{f^2}{Nc}+f,\qquad h=\frac{Nc\,(s-f)}{f^2}=\frac{s-f}{H-f}\tag{1.12}$$

$$D_n=\frac{s(H-f)}{H+s-2f}=\frac{s}{1+h},\qquad D_f=\begin{cases}\dfrac{s(H-f)}{H-s}=\dfrac{s}{1-h}, & h<1\ (s<H)\\ \infty, & h\ge1\ (s\ge H)\end{cases}\tag{1.13}$$

$$\text{DoF}=D_f-D_n=\frac{2sh}{1-h^2}\quad(h<1)\tag{1.13a}$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $H$ | 과초점 거리 | mm |
| $h$ | 무차원 초점 파라미터, $s=H$에서 $h=1$ | 1 |
| $s$ | 초점 거리(초점을 맞춘 물체 거리) | mm |
| $D_n$, $D_f$ | 근점 한계와 원점 한계 | mm |
| $c$ | 센서 위의 착란원 직경 | mm (µm로 입력) |

- **무한대의 원점 한계.** $s\ge H$이면 원점 한계는 무한대입니다. 이는 유효한 결과입니다. 계산기는 `W_FAR_INFINITE`와 함께 "∞"를 표시하고, 원점 한계와 피사계 심도는 `far_infinite = true`와 함께 null(숫자가 아님)이 됩니다.
- $H$에 초점을 맞추면 (대략) $H/2$부터 무한대까지 모두 허용 범위에 들어갑니다.
- $s\le f$이면 실상이 없습니다(`E_OBJECT_INSIDE_FOCUS`).
- 도구 B는 유한한 초점 거리를 요구합니다. 무한대에 초점을 맞추는 경우(근점 한계 $H-f$)는 다른 문제 설정이므로 제공하지 않습니다.
- **수치 계산(프로젝트 규칙).** 계산기는 binary64 입력에 대해 (1.12)–(1.13)을 정확한 유리수 연산으로 계산하고 각 출력을 한 번만 반올림합니다. 따라서 무한대 원점 한계에 대한 부호 판정이 정확하며, 매우 크지만 유한한 원점 한계를 무한대로 오인하는 일이 없습니다. binary64에 들어가지 않는 출력은 ∞가 아니라 오류(`E_NUMERIC_OVERFLOW`)입니다.

![그림 1-7. 피사계 심도](../../../assets/01_Optics/fig1-7_depth_of_field.svg)

*그림 1-7. 이론. (a) $f=4$ mm, $N=2$, $c=3$ µm에서의 정확한 근점 및 원점 한계. 원점 한계는 $H$에서 무한대가 됩니다. (b) 근사식 (1.14)와 정확한 피사계 심도의 비율. `examples/python/optics_figures.py`로 생성.*

## 3. 근사식과 그 조건

$$\text{DoF}\approx\frac{2Ncs^2}{f^2},\qquad \frac{\text{approximation}}{\text{exact}}=\frac{s}{s-f}\,(1-h^2)\tag{1.14}$$

이 비율은 **두 가지** 조건이 필요함을 보여 줍니다. $f/s$가 작고 **또한** $h$가 작아야 합니다. $f/s\le0.01$이고 $h\le0.1$이면 비율은 $[0.99,\,1.0101]$ 안에 있으며 오차는 약 1 %입니다. $s<0.1H$(즉 작은 $h$)만 확인하는 것으로는 충분하지 않습니다. 초점 거리를 갓 넘는 거리에서는 근사식이 여러 자릿수만큼 틀립니다.

등가 형식: $H$로 쓴 (1.13)과 $h$로 쓴 (1.13)은 대수적으로 동일하며, (1.14)는 $h\to0$, $f/s\to0$일 때의 선도항입니다.

같은 구도(같은 배율)에서는 피사계 심도가 초점 거리와 대략 무관합니다.

## 4. 초점 심도(상 측)

$$\delta_{1/2}=N_w\,c,\qquad \delta_\text{total}=2N_w\,c\tag{1.15}$$

거리 $z_\text{XP}$에 있는 직경 $D_\text{XP}$의 사출동이 만드는 기하학적 원뿔에서, 센서를 광축을 따라 $\delta$만큼 움직이면 직경 $D_\text{XP}\delta/z_\text{XP}=\delta/N_w$의 블러가 생깁니다. 이를 $c$와 같게 놓으면 반폭 $N_wc$가 얻어지며, 이는 상의 앞뒤로 대칭이고 전폭은 $2N_wc$입니다.

- **피사계 심도**는 물체 측 거리 범위(mm~m)이고, **초점 심도**는 상 측 허용 오차(µm)입니다. 용도가 다른 서로 다른 물리량입니다. 전자는 장면을, 후자는 조립 및 초점 허용 오차를 기술합니다.
- 허용 오차가 **반폭**(±)인지 **전폭**인지 밝혀야 합니다. 매칭 체크리스트(01.12)는 반폭 허용 오차를 $N_wc$와 비교합니다.
- (1.15)는 1차 기하이며 회절, 수차와 사인/탄젠트 차이를 무시합니다. $c$는 직경입니다.

## 5. 실제 렌즈와의 차이

- 분리된 주평면과 렌즈에서 떨어진 입사동은 거리의 기준을 바꿉니다.
- 수차 때문에 "선명함"은 기하학적 임계값이 아니라 점진적인 특성이 됩니다.
- 픽셀 샘플링과 회절도 보이는 디포커스의 정도를 제한합니다(Edmund는 초점 심도를 "블러가 한 픽셀 안에 머무는 것"으로 정성적으로 다룹니다 [S3-04]).
- 식 (1.12)–(1.15)는 여기서 유도한 것이며, Edmund 페이지는 식이나 착란원 정의를 제시하지 않습니다. 교과서 출처는 아직 확인 중입니다: **[To verify: textbook DoF derivation]**.

## 6. 엔지니어링 예시

**EX-4, 이론.** $f=4$ mm, $N=2$, $c=3$ µm, 1 m에 초점:

```python
# Run from examples/python
from optics import calculate

r = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": 3, "s_mm": 1000})
v = r["v"]
print("H =", round(v["H_mm"], 3), "mm, h =", round(v["h"], 4))
print("near =", round(v["near_mm"], 1), "far =", round(v["far_mm"], 1), "DoF =", round(v["dof_mm"], 1), "mm")
print("depth of focus: +/-", round(v["depth_of_focus_half_um"], 3), "um (total", round(v["depth_of_focus_total_um"], 3), "um)")
for s in (2670, 2671):
    w = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": 3, "s_mm": s})
    print("s =", s, "-> far_infinite:", w["v"]["far_infinite"], "far_mm:", w["v"]["far_mm"],
          [n[1] for n in w["notes"] if n[1] == "W_FAR_INFINITE"])
print(calculate("depth_of_field", {"f_mm": 4, "N": 2, "s_mm": 1000})["notes"][-1])
```

출력:

```text
H = 2670.667 mm, h = 0.3735
near = 728.1 far = 1596.2 DoF = 868.1 mm
depth of focus: +/- 6.024 um (total 12.048 um)
s = 2670 -> far_infinite: False far_mm: 10680000.0 []
s = 2671 -> far_infinite: True far_mm: None ['W_FAR_INFINITE']
['err', 'E_REQUIRED', 'coc_um']
```

$H$ 바로 아래에서는 원점 한계가 유한하지만 매우 크고(10.68 km), 바로 위에서는 무한대입니다. 착란원이 없으면 결과도 없습니다. 초점 심도는 $N_w=N(1+\lvert m\rvert)=2\times1000/996$을 사용합니다.

**근사식의 정확도, 이론.**

```python
# Run from examples/python
from optics import calculate

for c_um, s in ((3, 1000), (1, 500)):
    v = calculate("depth_of_field", {"f_mm": 4, "N": 2, "coc_um": c_um, "s_mm": s})["v"]
    approx = 2 * 2 * (c_um / 1000) * s ** 2 / 4 ** 2        # teaching form (1.14)
    print(f"c={c_um} um, s={s} mm: f/s={4 / s:.4f}, h={v['h']:.4f}, "
          f"exact={v['dof_mm']:.2f} mm, approx={approx:.2f} mm, ratio={approx / v['dof_mm']:.5f}")
```

출력:

```text
c=3 um, s=1000 mm: f/s=0.0040, h=0.3735, exact=868.10 mm, approx=750.00 mm, ratio=0.86395
c=1 um, s=500 mm: f/s=0.0080, h=0.0620, exact=62.24 mm, approx=62.50 mm, ratio=1.00419
```

$h=0.37$에서는 근사식이 14 % 작게 나오고, $h=0.062$와 $f/s=0.008$에서는 0.5 % 이내입니다.

## 계산기 {#calculator}

도구 B는 정확한 한계, 과초점 거리, 작동 F 넘버와 초점 심도를 계산합니다. 착란원은 반드시 입력해야 하며, 미리 채워진 값은 예시입니다. "∞"는 물리적으로 무한한 원점 한계를 뜻하고, "N/A"는 해당 입력에 대해 정의되지 않는 값을 뜻합니다.

<div class="timing-calc optics-calc" data-optics-calculator="dof" data-lang="ko"><p>이 계산기는 JavaScript가 필요합니다.</p></div>

## 7. 흔한 실수

| 실수 | 바로잡기 |
|---|---|
| 착란원을 렌즈의 특성으로 취급함 | 관찰 규약입니다. 명시적으로 입력합니다 |
| $s<0.1H$이면 항상 $2Ncs^2/f^2$를 사용함 | $f/s$와 $h$가 모두 작아야 합니다 |
| 매우 큰 원점 한계를 ∞로 표시함 | $s\ge H$일 때만 무한대이며, 그 외에는 유한합니다 |
| ± 허용 오차를 초점 심도 전폭과 비교함 | 반폭은 반폭과 비교합니다 |
| 초점 심도를 "피사계 심도"라고 부름 | 상 측(µm) 대 물체 측(mm) |

## 참고 문헌

- [S3-04] Edmund Optics, *Depth of Field and Depth of Focus*(정성적, 식은 제시하지 않음).
- 피사계 심도 식은 이 페이지에서 유도합니다. 교과서 출처 **[To verify: textbook DoF derivation]**.

---

[← 이전: 01.3 조리개, F 넘버, T 스톱과 상면 조도](03_Aperture_F_Number_T_Stop.md) | [목차](README.md) | [다음: 01.5 회절과 에어리 디스크 →](05_Diffraction_and_Airy_Disk.md)
