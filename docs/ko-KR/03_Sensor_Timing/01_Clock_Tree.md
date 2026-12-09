[English](../../en/03_Sensor_Timing/01_Clock_Tree.md) | [简体中文](../../zh-CN/03_Sensor_Timing/01_Clock_Tree.md) | **한국어**

# 03.1 클록 트리

대부분의 CSI-2 센서에는 두 개의 클록 도메인이 있습니다. 하나는 **픽셀 어레이와 ADC 타이밍**을 구동하며 라인 타임과 프레임 레이트를 결정합니다. 다른 하나는 **MIPI 송신기**를 구동하며 데이터가 칩 밖으로 나가는 속도를 결정합니다. 두 도메인은 흔히 하나의 PLL에서 파생되며, 그 사이의 출력 FIFO가 두 레이트가 얼마나 달라도 되는지를 제한합니다. 별도의 출력 클록이 아예 없는 센서도 있습니다. Linux CCS PLL 코드에는 "doesn't have OP clocks at all"(OP 클록이 전혀 없는) 센서를 위한 플래그가 있습니다 [1]. 프레임 레이트 및 링크 브링업 버그의 대부분은 이 도메인들의 클록을 혼동하는 데서 비롯됩니다.

## 1. 정의

| 클록 | 다른 이름 | 의미 | 단위 |
|---|---|---|---|
| 외부 클록 $f_\text{ext}$ | INCK, EXTCLK, MCLK, XCLK | SoC 또는 오실레이터가 공급하는 기준 클록. PLL 입력 | Hz |
| PLL 출력 $f_\text{pll}$ | VCO 클록 | $f_\text{ext}$를 프리 디바이더로 나눈 뒤 PLL 멀티플라이어를 곱한 값 | Hz |
| 픽셀 레이트 $f_\text{pix}$ | 픽셀 어레이 레이트, Linux `V4L2_CID_PIXEL_RATE` | 픽셀 어레이를 읽는 속도(초당 픽셀 수). 이 장에서 HTS는 $f_\text{pix}$의 주기 단위로 카운트함. CCS 모델에서는 $f_\text{pix} = \text{vt\_pix\_clk} \times N_\text{VT lanes}$이므로, 픽셀 경로가 하나일 때만 VT 픽셀 클록과 같음 [1] | pixel/s |
| VT 픽셀 클록 | PCLK, `vt_pix_clk` | VT 브랜치 끝단의 비디오 타이밍 클록 | Hz |
| OP 클록 | `op_sys_clk`, `op_pix_clk` | MIPI 송신기와 출력 FIFO에 공급되는 출력(operational) 타이밍 클록 | Hz |
| 링크 주파수 $f_\text{link}$ | `link_freq`, `link-frequencies` | CSI-2 버스 클록의 주파수. D-PHY에서는 $f_\text{link} = 1/(2\,\mathrm{UI})$ | Hz |
| 레인 비트레이트 $R_\text{lane}$ | 레인당 데이터 레이트, Mbps/lane | 데이터 레인 하나가 초당 전송하는 비트 수 | bit/s |

그림 3-1은 일반적인 구조를 보여 줍니다. 명칭은 Linux CCS 드라이버가 사용하는 PLL 모델을 따르며, 이 모델은 "corresponds to MIPI CCS 1.1"(MIPI CCS 1.1에 대응)입니다 [2][3]. 프런트 엔드(`pre_pll_clk_div`, `pll_multiplier`. 듀얼 PLL 센서에는 두 번째 프런트 엔드가 있음)와, 비디오 타이밍(VT) 및 출력(OP) 브랜치를 위한 두 개의 백 엔드(`sys_clk_div`, `pix_clk_div`)로 구성됩니다.

![그림 3-1. 센서 클록 트리](../../../assets/03_Sensor_Timing/fig3-1_clock_tree.svg)

*그림 3-1. 일반적인 센서 클록 트리. VT 브랜치는 HTS가 세는 픽셀 레이트를 결정하고, OP 브랜치는 MIPI 링크 레이트를 결정합니다.*

> **벤더별 차이.** 레지스터 이름, 디바이더 개수, VT와 OP가 하나의 PLL을 공유하는지 여부는 센서 계열마다 모두 다릅니다. CCS 모델은 이해를 위한 참고 모델일 뿐 특정 센서를 설명하는 것이 아닙니다. 클록 트리는 반드시 데이터시트를 보고 매핑해야 합니다.

## 2. 관계식

**PLL.** 단순한 단일 PLL의 경우:

$$
f_\text{pll} = \frac{f_\text{ext}}{\text{pre\_pll\_clk\_div}} \times \text{pll\_multiplier}
$$

각 브랜치는 이후 $f_\text{pll}$을 분주합니다. 프리 디바이더를 거친 PLL 입력과 VCO 출력은 데이터시트에 명시된 범위 안에 있어야 합니다. 이 한계값은 센서마다 다릅니다.

**링크 주파수와 레인 비트레이트(D-PHY).** Linux 컨트롤 레퍼런스는 CSI-2에 대해 `V4L2_CID_LINK_FREQ`를 $1/(2\,\mathrm{UI})$로 정의하며, 여기서 UI는 레인 상의 1비트 주기입니다 [4]. D-PHY 레인은 클록의 양쪽 에지에서 데이터를 전송하므로:

$$
R_\text{lane} = 2\,f_\text{link} \qquad \text{(D-PHY)}
\tag{3.1}
$$

디바이스 트리 바인딩도 표현만 다를 뿐 같은 내용을 말합니다. `link-frequencies`는 "the actual frequency of the bus, not bits per clock per lane value"(레인당 클록당 비트 값이 아니라 버스의 실제 주파수)입니다 [5].

**버스 상의 픽셀 레이트.** Linux 송신기/수신기 가이드는 CSI-2 버스 픽셀 레이트를 다음과 같이 제시합니다 [6]:

$$
f_\text{pix,bus} = \frac{f_\text{link} \times 2 \times N_\text{lane} \times 16}{k \times \text{bpp}},
\qquad k = 16\ \text{(D-PHY)},\ k = 7\ \text{(C-PHY, 16b/7s)}
\tag{3.2}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $f_\text{link}$ | `V4L2_CID_LINK_FREQ` 값 | Hz |
| $N_\text{lane}$ | 데이터 레인 수(D-PHY) 또는 트리오 수(C-PHY) | – |
| bpp | 버스 상의 픽셀당 비트 수(RAW10 → 10) | bit |
| $k$ | D-PHY는 16. C-PHY는 Linux 가이드에 나온 대로 7이며, 이는 6-wirestate 16b/7s 인코딩(3선 트리오에서 7 심볼당 16비트)에 해당합니다. C-PHY v3.0에서 18-wirestate 32b/9s 인코딩이 추가되었으며 [10], (3.2)는 이를 다루지 않습니다 | – |

같은 가이드는 이 버스 픽셀 레이트가 `V4L2_CID_PIXEL_RATE`가 보고하는 픽셀 어레이 레이트와 "is not the same thing as"(같은 것이 아니다)라고 경고합니다 [6]. 어레이 레이트(VT 도메인)는 프레임 타이밍을 결정하고, 버스 레이트(OP 도메인)는 데이터를 실어 보낼 만큼 충분히 높아야 합니다(03.3). 둘을 같게 유지하는 센서도 있고, 링크를 더 빠르게 구동하면서 라인을 버퍼링하는 센서도 있습니다.

## 3. 공개 드라이버 소스 기반 계산 예제

아래 상수는 데이터시트가 아니라 메인라인 Linux 드라이버에서 가져온 것입니다. 위 공식이 실제 코드와 어떻게 맞아떨어지는지 보여 줍니다.

| 드라이버 | 외부 클록 | 링크 주파수 | 레인, 포맷 | 레인 비트레이트 (3.1) | 버스 픽셀 레이트 (3.2) | 드라이버의 `PIXEL_RATE` |
|---|---|---|---|---|---|---|
| imx219 [7] | 24 MHz(허용되는 유일한 값) | 456 MHz | 2, RAW10 | 912 Mbit/s | 182.4 Mpixel/s | 182.4 Mpixel/s |
| imx290 [8] | 37.125 또는 74.25 MHz | 445.5 MHz (1080p) | 2, RAW12 | 891 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |
| imx290 [8] | 37.125 또는 74.25 MHz | 222.75 MHz (1080p) | 4, RAW12 | 445.5 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |

imx290 드라이버 주석은 이 쌍을 직접 명시합니다. 예를 들어 "222.75MHz or 445.5Mbit/s per lane" [8]이며, 이는 수식 (3.1)과 같습니다. 세 행 모두에서 레인 비트레이트는 $f_\text{pix} \times \text{bpp} / N_\text{lane}$과 같습니다. 즉 이 드라이버들은 어레이가 픽셀을 생성하는 속도 그대로 픽셀을 실어 보낼 수 있도록 링크 크기를 정합니다(03.3, 수식 3.10). 같은 imx290 링크에서 RAW10을 쓰면 버스 픽셀 레이트는 178.2 Mpixel/s가 되어 어레이 레이트보다 높으므로 링크에 여유가 생깁니다. ov5640 드라이버는 반대 방향으로, `link_freq = pixel_rate * bpp / (2 * num_lanes)`로 픽셀 레이트에서 링크 주파수를 유도합니다 [9].

## 4. 드라이버에서

- 외부 클록 주파수는 보통 디바이스 트리에 지정되고 `probe()`에서 검사합니다. imx219 드라이버는 24 MHz 이외의 값을 모두 거부하고 [7], imx290 드라이버는 37.125 또는 74.25 MHz를 허용하며 그에 맞게 `INCKSEL` 레지스터를 설정합니다 [8].
- PLL 설정은 보통 런타임에 계산하지 않고 모드 테이블이나 링크 주파수 테이블의 일부로 둡니다. 드라이버는 어레이 픽셀 레이트를 읽기 전용 컨트롤(`V4L2_CID_PIXEL_RATE`)로 제공합니다 [4]. 사용자가 선택할 수 있는 링크 주파수는 정수 메뉴(`V4L2_CID_LINK_FREQ`)로 제공합니다. 링크 주파수를 사용자가 설정할 수 없는 드라이버는 대신 "should report it through the `.get_mbus_config()` subdev pad operation"(`.get_mbus_config()` 서브디바이스 패드 오퍼레이션으로 보고해야 한다) [6].
- CSI-2 수신기는 D-PHY 타이밍을 설정하기 위해 센서 서브디바이스에서 링크 주파수를 읽습니다("Receiver drivers should use `v4l2_get_link_freq()`", 수신기 드라이버는 `v4l2_get_link_freq()`를 사용해야 한다) [6]. 이 값이 틀리면 센서가 정상 동작하더라도 수신기가 실패할 수 있습니다.

## 5. 흔한 실수와 디버깅

| 증상 | 예상 원인 | 확인 사항 |
|---|---|---|
| 센서 드라이버 probe 실패("link frequency not supported"), 또는 수신기가 에러를 보고하거나 데이터가 없음 | `link-frequencies`를 비트레이트로 기입(2배 큰 값). DT 값을 자체 테이블과 대조하는 드라이버(imx219는 `v4l2_link_freq_to_bitmap()` 사용 [7])는 probe에서 실패하고, 그렇지 않으면 수신기가 잘못된 값을 받음 | DT 값을 (3.1)과 비교. 이 값은 클록 주파수임 |
| 프레임 레이트가 일정 배수만큼 틀림 | 잘못된 도메인의 픽셀 레이트 사용(VT 대신 OP), CCS 모델의 VT 레인 계수 누락, 또는 센서가 다른 클록으로 HTS를 카운트 | HTS가 실제로 세는 클록으로 다시 계산(03.2) |
| I²C ACK 없음 또는 센서가 스트리밍하지 않음 | 외부 클록 없음 또는 범위 밖, PLL 락 안 됨(unlock) | MCLK 핀을 스코프로 측정, DT `clock-frequency` 확인, 데이터시트 파워업 시퀀스 확인 |
| 한 모드에서만 동작 | PLL 테이블이 하나의 링크 주파수에 묶여 있음 | 각 모드의 PLL과 링크 주파수 쌍 확인 |

## 참고문헌

1. Linux kernel source, `drivers/media/i2c/ccs-pll.h` and `ccs-pll.c` (`CCS_PLL_FLAG_NO_OP_CLOCKS`, `CCS_PLL_FLAG_FIFO_DERATING`, `pixel_rate_pixel_array = pix_clk_freq_hz * vt_lanes`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
2. Linux kernel documentation, *MIPI CCS camera sensor driver* (PLL calculator, `struct ccs_pll`): <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
3. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
4. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_LINK_FREQ`, `V4L2_CID_PIXEL_RATE`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
5. Linux device-tree binding `video-interfaces.yaml` (`link-frequencies`, `data-lanes`): <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
6. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
7. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
8. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
9. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
10. MIPI Alliance, *C-PHY* specification overview (6-wirestate 16b7s, 18-wirestate 32b9s since v3.0): <https://www.mipi.org/specifications/c-phy>

---

[03 센서 타이밍](README.md) | [다음: 03.2 라인 및 프레임 타이밍 →](02_Line_and_Frame_Timing.md)
