[English](../../en/03_Sensor_Timing/02_Line_and_Frame_Timing.md) | [简体中文](../../zh-CN/03_Sensor_Timing/02_Line_and_Frame_Timing.md) | **한국어**

# 03.2 라인 및 프레임 타이밍

모든 롤링 셔터 센서에는 **타이밍 제너레이터**가 있습니다. 픽셀 주기를 라인 길이까지 세는 수평 카운터와, 라인을 프레임 길이까지 세는 수직 카운터로 구성됩니다. 리드아웃, 리셋(노출 시작), 출력 패킷은 모두 이 두 카운터를 기준으로 스케줄링됩니다. HTS, VTS, HMAX, VMAX, 라인 길이, 프레임 길이는 모두 이 카운터들의 종료 값을 가리키는 서로 다른 이름입니다.

## 1. 정의

$$
\mathrm{HTS} = W + \mathrm{HBLANK}
\tag{3.3}
$$

$$
\mathrm{VTS} = H + \mathrm{VBLANK}
\tag{3.4}
$$

| 기호 | 의미 | 단위 | 조건 |
|---|---|---|---|
| $W$ | 블랭킹의 기준이 되는 액티브 폭 | pixels | 커널 가이드에서는 아날로그 크롭(analogue crop), 일부 드라이버에서는 출력 크기(아래 참고 참조) |
| $H$ | 블랭킹의 기준이 되는 액티브 높이 | lines | $W$와 동일 |
| $\mathrm{HTS}$ | 라인 길이: 라인당 총 픽셀 주기 수 | $f_\text{pix}$의 픽셀 주기 | 어떤 클록으로 카운트하는지와 함께 봐야만 의미가 있음 |
| $\mathrm{HBLANK}$ | 수평 블랭킹 | $f_\text{pix}$의 픽셀 주기 | 센서마다 다른 최솟값이 있음 |
| $\mathrm{VTS}$ | 프레임 길이: 프레임당 총 라인 수 | lines | $H$에 오버헤드를 더한 최솟값이 있음 |
| $\mathrm{VBLANK}$ | 수직 블랭킹 | lines | 프레임 레이트를 조정하는 일반적인 수단 |

Linux는 정확히 이 구분을 사용합니다. `V4L2_CID_HBLANK`는 픽셀 단위, `V4L2_CID_VBLANK`는 라인 단위이며, `V4L2_CID_VBLANK` 설명에 따르면 "every line has length of the image width plus horizontal blanking at the pixel rate defined by `V4L2_CID_PIXEL_RATE` control in the same sub-device"(모든 라인의 길이는 같은 서브디바이스의 `V4L2_CID_PIXEL_RATE` 컨트롤로 정의된 픽셀 레이트 기준으로 이미지 폭에 수평 블랭킹을 더한 값)입니다 [1].

> **어떤 폭과 높이인가?** Linux 카메라 센서 가이드는 프레임 인터벌을 **아날로그 크롭(analogue crop)** 크기에 블랭킹을 더한 값으로 정의합니다 [6]. 일부 메인라인 드라이버는 블랭킹 컨트롤의 기준을 **출력 포맷** 크기로 두고, 그에 맞게 보고하는 픽셀 레이트를 스케일링합니다. 2×2 아날로그 비닝 모드에서 imx219 드라이버는 `LINE_LENGTH = format width + HBLANK`, `FRM_LENGTH = (format height + VBLANK) / 2`를 쓰고 `PIXEL_RATE`를 2배로 합니다 [3]. ov5640 드라이버도 출력 폭으로 HBLANK를 계산합니다 [5]. 예(imx219 1640×1232 비닝 모드, 드라이버 기본값, 이론값): HBLANK 1920, VBLANK 474, `PIXEL_RATE` 364.8 Mpixel/s. 출력 크기를 쓰면 $(1640+1920)(1232+474)/364.8\,\text{M} = 16.65$ ms이며, 레지스터 값(182.4 MHz에서 라인 길이 3560 × 853라인)과 일치합니다. 아날로그 크롭 3280×2464를 쓰면 같은 공식이 41.88 ms를 주어 2.52배 길어집니다. 블랭킹은 스케일링되지 않으므로 이 비율은 비닝 배율과 같지 않습니다. 드라이버의 블랭킹이 기준으로 삼는 크기를 사용하고, 측정한 프레임 레이트로 확인하십시오(03.9).

> **컨트롤 도메인과 물리 타이밍.** 이런 모드에서 `PIXEL_RATE`와 HTS의 조합은 컨트롤 도메인의 기술입니다. V4L2 컨트롤의 계산이 맞도록 하고 올바른 프레임 타임을 주지만, $\mathrm{HTS}/f_\text{pix}$(여기서는 3560 / 364.8 MHz = 9.76 µs)는 물리적인 라인 주기가 아닙니다. 레지스터 값으로는 라인 주기가 3560 / 182.4 MHz = 19.52 µs이며, 드라이버 주석에는 ADC가 "operates on two lines together"라고 되어 있습니다 [3]. 프레임 타임과 프레임 평균 데이터 레이트는 컨트롤 도메인 값으로 계산할 수 있지만, 라인 단위 타이밍과 링크 레이트에는 해당 모드의 물리 타이밍이 필요합니다(03.3, 계산기의 클록 기준).

![그림 3-2. 수평 및 수직 타이밍](../../../assets/03_Sensor_Timing/fig3-2_hv_timing.svg)

*그림 3-2. HTS × VTS로 배치한 한 프레임. LV와 FV는 병렬 인터페이스에서 라인 데이터와 프레임 데이터가 유효한 구간을 나타냅니다. CSI-2에서는 프레임과 라인의 경계를 쇼트 패킷(FS/FE, 선택적으로 LS/LE)으로, 액티브 데이터를 롱 패킷으로 표시합니다.*

## 2. 벤더별 명칭

개념은 같지만 레지스터 이름과 카운트 기준 클록은 다릅니다. 아래 표는 공개 Linux 드라이버 소스만을 사용하며, 레지스터 주소는 드라이버에서 인용한 것으로 명명 방식을 보여 주기 위한 것이지 설정값으로 제시하는 것이 아닙니다.

| 명명 방식 | 출처 | 라인 길이 | 프레임 길이 | 드라이버에서 블랭킹과의 관계 |
|---|---|---|---|---|
| CCS / SMIA 방식 | MIPI CCS [2]; imx219 드라이버 [3] | `line_length_pck`; imx219 `LINE_LENGTH_A` (0x0162) | `frame_length_lines`; imx219 `FRM_LENGTH_A` (0x0160) | `LINE_LENGTH = width + HBLANK`, `FRM_LENGTH = height + VBLANK` |
| HMAX / VMAX | Sony 센서; imx290 드라이버 [4] | `HMAX` (0x301c, 16 bit) | `VMAX` (0x3018, 24 bit, 최대 0x3ffff) | `HMAX = width + HBLANK`, `VMAX = height + VBLANK`, 픽셀 레이트는 148.5 Mpixel/s 고정 |
| HTS / VTS | OmniVision 센서; ov5640 드라이버 [5] | `TIMING_HTS` (0x380c) | `TIMING_VTS` (0x380e) | `hblank = htot - width`; `VTS = height + vblank` |

벤더마다 다르므로 데이터시트에서 반드시 확인해야 하는 사항:

- **라인 길이가 어떤 클록을 세는가.** 이 장의 공식은 HTS가 $f_\text{pix}$의 주기 단위로 카운트된다고 가정합니다. 드라이버는 어떤 경우에도 이 쌍을 그런 방식으로 표현할 수 있습니다(imx290은 고정 픽셀 레이트로 그렇게 합니다). 데이터시트가 라인 길이 레지스터를 이 클록으로 정의하는지, 아니면 다른 클록(예: 입력 클록, 또는 리드아웃 모드에 따라 바뀌는 클록)으로 정의하는지는 센서마다 다릅니다. **[검증 필요: 데이터시트 확인]**
- **최솟값과 스텝.** imx219 드라이버에서 최소 라인 길이는 3448(2×2 아날로그 비닝 시 3560)이고 스텝은 8이며, 최소 수직 블랭킹은 32라인입니다 [3]. ov5640 드라이버는 최소 수직 블랭킹 24와 최대 VTS 3375를 사용하며, 둘 다 "FIXME: not documented"로 표시되어 있습니다 [5].
- **비닝 계수.** imx219 드라이버는 2×2 아날로그 비닝 모드에서 프레임 길이와 노출 레지스터 값을 2로 나누고, 보고하는 픽셀 레이트를 2배로 합니다 [3]. 같은 HTS/VTS 공식은 이 변환을 거친 후에만, 그리고 §1에서 설명한 크기 기준을 쓸 때에만 성립합니다.

## 3. 카운터의 동작(하드웨어 관점)

1. 수평 카운터는 $f_\text{pix}$로 0부터 HTS−1까지 동작합니다. 각 라인의 앞부분에서 컬럼 ADC가 선택된 로우를 변환하고 데이터가 시프트 아웃되며, 나머지 구간은 수평 블랭킹(ADC 세틀링, 로우 전환, 오버헤드)입니다.
2. 수평 카운터가 랩어라운드하면 수직 카운터가 1 증가합니다. 라인 0부터 $H-1$까지 리드아웃되고, 라인 $H$부터 VTS−1까지는 수직 블랭킹입니다. 일부 센서는 이 구간 또는 그 전후에 OB(optical black) 로우를 읽거나 임베디드 데이터 라인을 전송합니다. 이것이 출력에 나타나는지는 센서와 모드에 따라 다릅니다.
3. **리드 포인터**는 수직 카운터를 따라갑니다. **리셋 포인터**(노출 시작)는 같은 시퀀스를 $N_\text{exp}$라인 앞서서 진행합니다(03.4). 이 때문에 노출은 자연스럽게 라인 단위로 카운트됩니다.
4. 수직 카운터가 VTS에 도달하면 새 프레임이 시작됩니다. VTS 레지스터에 더 큰 값을 쓰면 라인 타임은 그대로이고 수직 블랭킹만 늘어납니다.

## 4. HBLANK와 VBLANK 중 선택

| 변경 | 효과 | 사용 시점 |
|---|---|---|
| VBLANK(VTS) 증가 | FPS 감소. 라인 타임, 리드아웃 스큐, 노출 스텝은 변화 없음. 최대 노출 증가 | 프레임 레이트를 낮추거나 더 긴 노출을 허용하는 일반적인 방법 |
| HBLANK(HTS) 증가 | FPS 감소. 라인 타임 증가, 롤링 셔터 스큐 증가, 노출 스텝이 거칠어짐. 라인 패킷 사이 간격이 길어지고 라인 평균 데이터 레이트(3.10)가 낮아짐. 레인의 비트레이트는 변하지 않음 | 수신기, ISP 입력 또는 출력 FIFO가 라인 데이터를 따라가지 못할 때, 또는 최소 라인 길이가 요구될 때 |
| 둘 중 하나 감소 | 최소 블랭킹 또는 링크 대역폭에 도달할 때까지 FPS 증가 | 고 프레임 레이트 모드 |

## 5. 디버깅

- **센서가 실제로 사용하는 값을 읽어 봅니다.** 많은 센서가 HTS/VTS를 최솟값으로 클램프하거나, 노출이 너무 길면 VTS를 자동으로 늘립니다(동작은 센서마다 다름). 스트리밍 시작 후 레지스터를 다시 읽어 확인합니다.
- **width + HBLANK를 확인합니다.** 드라이버가 `width + HBLANK`를 쓰는데 데이터시트는 라인 길이를 다른 클록으로 카운트한다면, 프레임 레이트가 일정 비율만큼 어긋납니다.
- **(3.3)에 사용한 액티브 크기를 확인합니다.** 드라이버의 블랭킹 컨트롤이 기준으로 삼는 크기를 사용합니다. 커널 가이드에서는 아날로그 크롭 [6], imx219 같은 드라이버의 비닝 모드에서는 출력 포맷 크기입니다(§1). 비닝이나 스케일링이 없는 모드에서는 둘이 같습니다.

## 참고문헌

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
3. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
4. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
5. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
6. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>

---

[← 이전: 03.1 클록 트리](01_Clock_Tree.md) | [03 센서 타이밍](README.md) | [다음: 03.3 프레임 레이트와 계산 예제 →](03_Frame_Rate.md)
