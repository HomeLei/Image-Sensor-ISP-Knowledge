[English](../../en/03_Sensor_Timing/03_Frame_Rate.md) | [简体中文](../../zh-CN/03_Sensor_Timing/03_Frame_Rate.md) | **한국어**

# 03.3 프레임 레이트와 계산 예제

## 1. 공식

HTS를 픽셀 레이트 $f_\text{pix}$의 주기 단위로 카운트할 때(03.2):

$$
T_\text{line} = \frac{\mathrm{HTS}}{f_\text{pix}}
\tag{3.5}
$$

$$
T_\text{frame} = \mathrm{VTS} \times T_\text{line}
\tag{3.6}
$$

$$
\mathrm{FPS} = \frac{1}{T_\text{frame}} = \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{VTS}}
\tag{3.7}
$$

라인 길이를 고정한 상태에서 목표 프레임 레이트를 맞추려면, 프레임 레이트가 목표를 넘지 않는 범위에서 가장 작은 VTS를 선택합니다:

$$
\mathrm{VTS} = \left\lceil \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{FPS}_\text{target}} \right\rceil,
\qquad H + \mathrm{VBLANK}_\text{min} \le \mathrm{VTS} \le \mathrm{VTS}_\text{max}
\tag{3.8}
$$

| 기호 | 단위 | 비고 |
|---|---|---|
| $f_\text{pix}$ | pixel/s | 픽셀 어레이 레이트(Linux `V4L2_CID_PIXEL_RATE`) |
| HTS | pixel periods | $f_\text{pix}$와 같은 클록으로 카운트해야 함 |
| VTS | lines | 정수. (3.8)에서 올림(ceil)하므로 실제 FPS는 목표와 같거나 약간 낮아짐. 또한 드라이버의 VBLANK 스텝 그리드 위에 있어야 함(예: imx219 비닝 모드에서는 스텝 2 [2]) |
| $\mathrm{VBLANK}_\text{min}$, $\mathrm{VTS}_\text{max}$ | lines | 센서마다 다름. 예: imx219 드라이버는 VBLANK ≥ 32, 프레임 길이 ≤ 0xfffe를 사용 [2] |
| $T_\text{line}$, $T_\text{frame}$ | s | |

**조건과 한계.** (3.5)–(3.8)은 고정 모드에서 프리런(free-running)하는 센서를 가정합니다. 센서가 외부 트리거로 동작하는 경우(프레임 타임이 트리거로 결정됨), 긴 노출 시 VTS를 자동으로 늘리는 경우, HTS가 다른 클록으로 카운트되는 경우에는 성립하지 않습니다. 목표는 상한으로 취급합니다. (3.8)로 구한 VTS가 $H + \mathrm{VBLANK}_\text{min}$보다 작으면 목표가 최대 프레임 레이트보다 높은 것이며, 허용되는 가장 작은 VTS가 목표를 넘지 않는 가장 높은 프레임 레이트를 줍니다. $\mathrm{VTS}_\text{max}$보다 크면 이 HTS와 픽셀 레이트로는 목표에 도달할 수 없습니다. VBLANK 스텝이 있으면 VTS를 $H + \mathrm{VBLANK}_\text{min} + k \cdot \text{step}$ 중 다음 값으로 올림합니다. 또한 VTS는 노출 + 마진(3.12) 이상이어야 하며, 그렇지 않으면 노출이 제한됩니다. 이 식들은 MIPI 링크가 데이터를 실어 보낼 수 있는지에 대해서는 아무것도 말해 주지 않으며, 이는 (3.9)–(3.10)으로 확인합니다.

## 2. MIPI 링크 속도는 충분한가?

프레임의 페이로드는 레인당 비트레이트 세 가지로 나타낼 수 있습니다. 이 값들을 물리적 레인 레이트 $R_\text{lane} = 2 f_\text{link}$(3.1, D-PHY)와 비교합니다. 링크가 이 중 어느 레이트에 도달해야 하는지는 송신기가 픽셀 어레이와 레인 사이에서 데이터를 어떻게 버퍼링하는지에 따라 달라집니다:

$$
R_\text{avg} = \frac{W \times H_\text{tx} \times \mathrm{FPS} \times \text{bpp}}{N_\text{lane}},
\qquad H_\text{tx} = H + N_\text{emb}
\tag{3.9}
$$

$$
\begin{aligned}
R_\text{pix} &= \frac{f_\text{pix} \times \text{bpp}}{N_\text{lane}} \\[6pt]
R_\text{line} &= \frac{W \times \text{bpp}}{N_\text{lane} \times T_\text{line}} = R_\text{pix} \times \frac{W}{\mathrm{HTS}}
\end{aligned}
\tag{3.10}
$$

| 레이트 | 이름 | 의미 |
|---|---|---|
| $R_\text{avg}$ | 프레임 평균 페이로드 | 한 프레임의 페이로드를 프레임 타임 전체에 분산한 값. 레인 레이트가 이보다 낮으면 버퍼링과 관계없이 이 모드를 전송할 수 **없음**. 다른 모든 경우의 필요조건 |
| $R_\text{line}$ | 라인 평균 페이로드 | 한 라인의 페이로드를 HBLANK를 포함한 한 라인 주기에 분산한 값. 물리적인 라인 주기가 필요 |
| $R_\text{pix}$ | 액티브 스트리밍 레이트 | 라인을 읽는 동안 어레이가 페이로드를 생성하는 레이트. 레이트 차이를 전혀 평활화할 수 없는 송신기는 이 레이트에 도달해야 함. 예를 들어 Linux CCS PLL 코드는 센서가 "FIFO derating"을 지원하지 않는 한, 어레이 픽셀 레이트가 CSI-2 픽셀 레이트보다 높은 설정을 거부함 [3] |
| $R_\text{lane}$ | 물리적 레인 레이트 | 각 레인의 비트레이트. D-PHY에서는 $2 f_\text{link}$ |

$N_\text{emb}$는 프레임당 추가로 전송되는 라인 수(임베디드 데이터, OB(optical black) 로우)입니다. (3.9)는 이 라인들을 이미지와 같은 폭, 같은 비트 깊이의 라인으로 취급하며, 이는 **가정**입니다. 임베디드 데이터는 흔히 별도의 데이터 타입과 길이를 가지며, 다중 노출 모드나 다중 가상 채널 모드는 프레임당 둘 이상의 이미지를 전송합니다. 이런 경우에는 프레임당 실제 페이로드와 패킷 스케줄을 사용하십시오. $\mathrm{VTS} \ge H_\text{tx}$일 때 $R_\text{line}/R_\text{avg} = \mathrm{VTS}/H_\text{tx}$이고, $W \le \mathrm{HTS}$이므로:

$$
R_\text{avg} \le R_\text{line} \le R_\text{pix}
$$

$R_\text{avg}$와 $R_\text{line}$의 차이는 수직 블랭킹에서만, $R_\text{line}$과 $R_\text{pix}$의 차이는 수평 블랭킹에서만 생깁니다. $H_\text{tx} > \mathrm{VTS}$이면 이 순서가 성립하지 않으며 라인 모델을 적용할 수 없습니다.

**레인 레이트가 각 레이트 사이에 있을 때의 의미(페이로드만).**

| 레인 레이트 | 추정 |
|---|---|
| $R_\text{lane} < R_\text{avg}$ | 이 모드를 전송할 수 없음 |
| $R_\text{avg} \le R_\text{lane} < R_\text{line}$ | 여러 라인에 걸쳐 데이터를 버퍼링하고 일부를 수직 블랭킹 동안 전송할 때만 가능. 버퍼가 얼마나 깊어야 하는지는 레이트만이 아니라 송신기가 패킷을 스케줄링하는 방식(누적 도착량 대 처리량)에 따라 달라지며, 반드시 한 라인 전체일 필요는 없음. 이 장에서는 추정하지 않음 |
| $R_\text{line} \le R_\text{lane} < R_\text{pix}$ | 송신기가 라인 내에서 레이트를 평활화할 때(라인의 일부를 HBLANK 동안 전송할 때)만 가능 |
| $R_\text{lane} \ge R_\text{pix}$ | 어레이가 생성하는 속도 그대로 페이로드를 전송할 수 있음 |

이것들은 페이로드의 대역폭 **추정**입니다. 링크의 검증이 아닙니다. 패킷 헤더와 푸터, LP↔HS 전환, 송신기에서 사용 가능한 HS 윈도우, 수신기의 한계가 추가로 더해지며, 실제 송신기의 버퍼링은 센서마다 다릅니다 **[검증 필요: 데이터시트 확인]**. 라인 단위 레이트 $R_\text{line}$과 $R_\text{pix}$에는 물리적 어레이 타이밍의 $f_\text{pix}$와 HTS도 필요합니다. 드라이버가 컨트롤을 위해 스케일링한 픽셀 레이트(예: imx219 비닝 모드에서 2배로 한 `PIXEL_RATE`, 03.2)는 올바른 프레임 타임과 $R_\text{avg}$를 주지만 물리적인 라인 주기는 주지 않습니다. 이런 값으로는 $R_\text{avg}$만 확인할 수 있습니다. 전송 라인 수가 VTS보다 크면 라인 모델의 레이트와 설계 목표를 N/A로 표시합니다. 링크 주파수를 입력하지 않아도 프레임 평균 페이로드의 하한은 표시합니다.

**프로토콜 오버헤드.** 각 CSI-2 롱 패킷에는 헤더와 푸터가 붙고, 많은 링크가 라인마다 LP↔HS 전환을 합니다 [4][5]. 오버헤드를 라인당 고정 시간 $T_\text{ovh}$로 모델링하면 라인 단위 요구 조건은 $R \ge W\,\text{bpp} / (N_\text{lane}(T_\text{line} - T_\text{ovh}))$가 되며, 이를 위해서는 $T_\text{line} > T_\text{ovh}$여야 합니다. 고정 바이트와 전환 시간을 따로 세면 각 라인에 대해 $R \ge 8\,(B_\text{payload} + B_\text{packet}) / (N_\text{lane}(T_\text{window} - T_\text{switch}))$가 됩니다. 여기서 $T_\text{window}$는 그 라인에 사용할 수 있는 시간, $T_\text{switch}$는 LP↔HS 전환 시간입니다. 쇼트 패킷(FS/FE, 선택적인 LS/LE)에는 별도의 타임 슬롯이 필요합니다. $T_\text{ovh}$, $T_\text{switch}$, $T_\text{window}$는 송신기와 수신기의 D-PHY 타이밍에 따라 달라지며, 이 장에서는 구체적인 수치를 제시하지 않습니다. 이 장에서는 **$R_\text{line} \times 1.2$의 설계 목표(규격값이 아닌 엔지니어링 가정)**를 사용합니다. 순수한 고정 시간 오버헤드에 대해 계수 1.2는 $T_\text{ovh} \le T_\text{line}/6$를 커버합니다. $1.2\,(T_\text{line} - T_\text{ovh}) \ge T_\text{line}$이기 때문입니다. 설계 목표에 도달했다고 해서 링크가 동작한다는 증명이 되지는 않습니다. 어떤 레이트에 대한 링크 주파수는 (3.1)에 따라 D-PHY의 경우 $f_\text{link} = R/2$입니다.

## 3. 계산 예제

모든 결과는 **이론값**입니다. 1080p30과 4K30 타이밍은 CTA-861 비디오 타이밍(Linux DRM EDID 코드에 표로 정리된 VIC 34와 VIC 95 [1])이며, 공개되어 있어 검증하기 쉽기 때문에 사용합니다. 이는 디스플레이 타이밍이지 센서 설정이 아닙니다. 그 블랭킹(프런트 포치, 싱크, 백 포치)은 센서에서는 의미가 없으며, HBLANK는 HTS의 12.7%에 불과합니다. 센서는 흔히 훨씬 더 많은 블랭킹이 필요합니다. imx219의 최소 라인 길이는 폭 1920픽셀에서 44%에 해당합니다 [2]. 1440p60 세트는 설명용으로만 선택한 값입니다. imx219 열은 Linux 드라이버 소스의 상수를 사용합니다 [2].

| 항목 | 1080p30 | 2560×1440p60 | 4K30 | imx219 1920×1080 (드라이버 상수) |
|---|---|---|---|---|
| 출처 | CTA-861 VIC 34 | 설명용 예시 | CTA-861 VIC 95 | Linux `imx219.c` |
| $f_\text{pix}$ | 74.25 Mpixel/s | 252 Mpixel/s | 297 Mpixel/s | 182.4 Mpixel/s |
| $W \times H$ | 1920 × 1080 | 2560 × 1440 | 3840 × 2160 | 1920 × 1080 |
| HTS × VTS | 2200 × 1125 | 2800 × 1500 | 4400 × 2250 | 3448 × 1763 |
| HBLANK / VBLANK | 280 / 45 | 240 / 60 | 560 / 90 | 1528 / 683 |
| $T_\text{line}$ (3.5) | 29.6296 µs | 11.1111 µs | 14.8148 µs | 18.9035 µs |
| $T_\text{frame}$ (3.6) | 33.3333 ms | 16.6667 ms | 33.3333 ms | 33.3269 ms |
| FPS (3.7) | 30.000 | 60.000 | 30.000 | 30.006 |
| 리드아웃 $H \times T_\text{line}$ (3.13) | 32.00 ms | 16.00 ms | 32.00 ms | 20.42 ms |
| 레인, 포맷 | 2, RAW10 | 4, RAW10 | 4, RAW10 | 2, RAW10 |
| 레인당 $R_\text{avg}$ (3.9), $N_\text{emb} = 0$ | 311.04 Mbit/s | 552.96 Mbit/s | 622.08 Mbit/s | 311.10 Mbit/s |
| 레인당 $R_\text{line}$ (3.10) | 324.00 Mbit/s | 576.00 Mbit/s | 648.00 Mbit/s | 507.84 Mbit/s |
| $R_\text{line} \times 1.2$ (가정 마진) | 388.80 Mbit/s | 691.20 Mbit/s | 777.60 Mbit/s | 609.41 Mbit/s |
| 설계 목표 $R_\text{line} \times 1.2$에 대한 $f_\text{link}$ (3.1) | 194.40 MHz | 345.60 MHz | 388.80 MHz | 304.71 MHz |
| 레인당 $R_\text{pix}$ (3.10) | 371.25 Mbit/s | 630.00 Mbit/s | 742.50 Mbit/s | 912.00 Mbit/s |
| $R_\text{pix}$에 대한 $f_\text{link}$ (3.1) | 185.63 MHz | 315.00 MHz | 371.25 MHz | 456.00 MHz |

예제에 대한 참고 사항:

- **링크 행의 조건.** 모든 행은 임베디드 데이터 라인이 없는 D-PHY에 대한 페이로드 추정이며, 검증된 링크 설정이 아닙니다. 설계 목표 행은 가정한 20% 마진을 $R_\text{line}$에 곱셈으로 적용합니다. 다른 관례를 쓰면 다른 수치가 나옵니다(4K30의 경우: $R_\text{avg} \times 1.2$ = 746.50, $R_\text{line} / 0.8$ = 810.00 Mbit/s). 활성 스트리밍 레이트에서 데이터를 전송할 수 있는지는 사용 가능한 전송 윈도우와 패킷 오버헤드에 달려 있습니다.
- **"2K"는 모호합니다.** 2048 × 1080(DCI 2K)을 뜻할 수도 있고 2560 × 1440(소비자 제품에서 흔함)을 뜻할 수도 있습니다. 이 예제는 2560 × 1440을 사용합니다. 사양서에는 "2K"가 아니라 해상도를 명시해야 합니다.
- **1080p30을 25 fps로 낮추기**: (3.8)에 따라 $\mathrm{VTS} = \lceil 74.25\times10^6 / (2200 \times 25) \rceil = 1350$ 라인입니다. 라인 타임, 리드아웃 시간, 라인 레이트 $R_\text{pix}$와 $R_\text{line}$은 변하지 않으며, $R_\text{avg}$만 낮아집니다.
- **imx219 교차 검증.** 드라이버의 2레인 링크 주파수는 456 MHz이므로 (3.1)에 따라 $R_\text{lane} = 912$ Mbit/s입니다. 이는 정확히 $R_\text{pix} = 182.4\,\text{M} \times 10 / 2$입니다. (3.2)에 따르면 버스는 RAW10에서 182.4 Mpixel/s를 전송하며, 이는 어레이 픽셀 레이트와 같습니다. 드라이버는 링크를 $R_\text{line}$(507.84 Mbit/s)이 아니라 $R_\text{pix}$에 맞춰 설정합니다. 이는 드라이버의 선택일 뿐이며, 센서가 버퍼링할 수 있는지 여부를 보여 주지는 않습니다. 이 드라이버의 1080p 모드는 픽셀 어레이를 크롭한 것이므로 20.4 ms의 리드아웃은 1080개 로우만을 포함합니다.

## 4. 센서 타이밍 계산기

데이터시트나 드라이버의 값을 입력하십시오. 모든 계산은 위의 수식으로 브라우저 안에서 수행됩니다. 결과는 이론값이며, 노출 마진, 최소 블랭킹, VBLANK 스텝, VTS 최댓값, HTS가 카운트하는 클록은 센서마다 다릅니다. 선택 항목은 비워 두어도 됩니다. 잘못된 입력은 표시되며 결과가 나타나지 않습니다. 링크 섹션은 **페이로드의 대역폭 추정이며 검증이 아닙니다**. 패킷 오버헤드, 사용 가능한 HS 윈도우, 송신기의 버퍼링, 수신기는 포함되지 않으며, 계산기는 링크를 "통과"로 보고하지 않습니다.

기하 파라미터가 유효하지 않으면(예: HTS < W) 프레임 평균 레이트와 이에 해당하는 링크 주파수를 N/A로 표시합니다. 웹 계산기에서 노출 입력이 0이면 0라인을 뜻하며 노출 시간은 0입니다. Python CLI에서 `--exp-lines 0`을 지정하거나 `--exp-lines`를 생략하면 입력 모드의 추정 최대 노출을 표시합니다. 수치 입력에는 배정밀도 부동소수점을 사용하므로 임계값에 매우 가까운 십진수는 해당 임계값으로 반올림될 수 있습니다.

<div class="timing-calc" data-timing-calculator>
  <div class="tc-presets">
    <button type="button" data-preset="1080p30">1080p30 (CTA-861)</button>
    <button type="button" data-preset="1440p60">2560×1440p60 (설명용 예시)</button>
    <button type="button" data-preset="2160p30">4K30 (CTA-861)</button>
    <button type="button" data-preset="imx219">imx219 1080p (드라이버 상수)</button>
    <button type="button" data-preset="imx219_bin">imx219 1640×1232 비닝 (드라이버, 컨트롤 도메인)</button>
  </div>
  <p class="tc-group">센서 타이밍</p>
  <div class="tc-grid">
    <label>픽셀 레이트 f_pix [Mpixel/s]<input data-k="pix" type="text" inputmode="decimal" step="any" min="0" value="74.25"></label>
    <label>HTS (라인 길이) [pixel periods]<input data-k="hts" type="text" inputmode="decimal" step="1" min="1" value="2200"></label>
    <label>VTS (프레임 길이) [lines]<input data-k="vts" type="text" inputmode="decimal" step="1" min="1" value="1125"></label>
    <label>액티브 폭 W [pixels]<input data-k="w" type="text" inputmode="decimal" step="1" min="1" value="1920"></label>
    <label>액티브 높이 H [lines]<input data-k="h" type="text" inputmode="decimal" step="1" min="1" value="1080"></label>
    <label>f_pix와 HTS의 클록 기준<select data-k="basis"><option value="array" selected>물리적 어레이 타이밍</option><option value="control">컨트롤 도메인 (정규화됨, 예: V4L2 비닝)</option></select></label>
    <label>노출 [lines]<input data-k="exp" type="text" inputmode="decimal" step="any" min="0" value="1000"></label>
    <label>노출 마진 [lines]<input data-k="margin" type="text" inputmode="decimal" step="any" min="0" value="4"></label>
    <label>최소 VBLANK [lines] (선택)<input data-k="minvb" type="text" inputmode="decimal" step="1" min="0" value=""></label>
    <label>VBLANK 스텝 [lines] (선택)<input data-k="vtsstep" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>최대 VTS [lines] (선택)<input data-k="vtsmax" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>목표 FPS, 상한 (선택)<input data-k="fps" type="text" inputmode="decimal" step="any" min="0" value=""></label>
  </div>
  <p class="tc-group">CSI-2 전송 (D-PHY)</p>
  <div class="tc-grid">
    <label>픽셀당 비트 수<input data-k="bpp" type="text" inputmode="decimal" step="1" min="1" value="10"></label>
    <label>데이터 레인 수 (1–4)<input data-k="lanes" type="text" inputmode="decimal" step="1" min="1" max="4" value="2"></label>
    <label>추가 라인 수 N_emb, 같은 폭으로 가정 (선택)<input data-k="emb" type="text" inputmode="decimal" step="1" min="0" value="0"></label>
    <label>링크 주파수 [MHz] (선택)<input data-k="link" type="text" inputmode="decimal" step="any" min="0" value=""></label>
    <label>R_line에 대한 설계 마진 [%]<input data-k="ovh" type="text" inputmode="decimal" step="any" min="0" value="20"></label>
  </div>
  <table>
    <tr><td data-line-time-label>물리 라인 타임 (3.5)</td><td><span data-o="tline"></span> µs</td></tr>
    <tr><td>프레임 타임 T_frame (3.6)</td><td><span data-o="tframe"></span> ms</td></tr>
    <tr><td>프레임 레이트 (3.7)</td><td><span data-o="fps"></span> fps</td></tr>
    <tr><td>HBLANK / VBLANK</td><td><span data-o="hblank"></span> pixel periods / <span data-o="vblank"></span> lines</td></tr>
    <tr><td>물리 리드아웃 시간 (3.13), 프레임 대비 비율</td><td><span data-o="readout" data-na></span> ms, <span data-o="duty" data-na></span> %</td></tr>
    <tr><td>첫 로우와 마지막 로우 사이의 스큐</td><td><span data-o="skew" data-na></span> ms</td></tr>
    <tr><td>노출 시간 (3.11)</td><td><span data-o="exptime"></span> ms</td></tr>
    <tr><td>최대 노출 VTS − 마진 (3.12)</td><td><span data-o="maxexp"></span> lines = <span data-o="maxexptime"></span> ms</td></tr>
    <tr><td>이 HTS에서의 최대 FPS (VTS = H + 최소 VBLANK)</td><td><span data-o="fps_max"></span> fps</td></tr>
    <tr><td>목표 FPS에 대한 VTS (3.8), 결과 FPS</td><td><span data-o="vts_target"></span> lines, <span data-o="fps_target"></span> fps</td></tr>
    <tr><td>플리커 프리 노출 스텝: 10 ms (50 Hz 전원) / 8.33 ms (60 Hz 전원) (3.22)</td><td><span data-o="flk50"></span> / <span data-o="flk60"></span> lines</td></tr>
    <tr><td>레인당 프레임 평균 페이로드 R_avg (3.9), D-PHY 링크 주파수 (3.1)</td><td><span data-o="mipi_avg" data-na></span> Mbit/s, <span data-o="link_avg" data-na></span> MHz</td></tr>
    <tr><td>레인당 라인 평균 페이로드 R_line (3.10)</td><td><span data-o="mipi_line" data-na></span> Mbit/s</td></tr>
    <tr><td>설계 목표 R_line × (1 + 마진), D-PHY 링크 주파수 (3.1)</td><td><span data-o="mipi_req" data-na></span> Mbit/s, <span data-o="link_req" data-na></span> MHz</td></tr>
    <tr><td>레인당 액티브 스트리밍 레이트 R_pix (3.10), D-PHY 링크 주파수 (3.1)</td><td><span data-o="mipi_pix" data-na></span> Mbit/s, <span data-o="link_pix" data-na></span> MHz</td></tr>
    <tr><td>입력한 링크 주파수 → 물리적 레인 레이트 (3.1), 버스 픽셀 레이트 (3.2)</td><td><span data-o="lane_rate"></span> Mbit/s, <span data-o="bus_pix"></span> Mpixel/s</td></tr>
  </table>
  <div data-o="notes"></div>
  <span data-msg="invalid" hidden>잘못된 입력입니다. HTS, VTS, W, H, 픽셀당 비트 수, VBLANK 스텝에는 2^53 − 1 이하의 양의 정수를, 데이터 레인 수에는 1–4를, 픽셀 레이트에는 유한한 양수를, 노출, 마진, 설계 마진, N_emb, 최소 VBLANK에는 0 이상의 값을, 선택 항목에는 양수를 입력하십시오. 확인할 항목:</span>
  <span data-msg="out_of_range" hidden>파생 값이 유한하지 않습니다. 입력이 범위를 벗어났습니다.</span>
  <span data-msg="blank_negative" hidden>HTS는 W 이상, VTS는 H 이상이어야 합니다. 블랭킹은 음수가 될 수 없습니다. 목표 VTS와 링크 추정은 제시하지 않습니다.</span>
  <span data-msg="vblank_min" hidden>VBLANK가 입력한 최소 VBLANK보다 작습니다.</span>
  <span data-msg="vts_step" hidden>VTS가 H + 최소 VBLANK + k × VBLANK 스텝 그리드 위에 있지 않습니다.</span>
  <span data-msg="vts_over_max" hidden>VTS가 입력한 최대 VTS보다 큽니다. 목표 VTS와 링크 추정은 제시하지 않습니다.</span>
  <span data-msg="margin_ge_vts" hidden>노출 마진이 VTS보다 작지 않습니다. 노출이 불가능합니다.</span>
  <span data-msg="exp_over" hidden>노출이 VTS − 마진을 초과합니다. 센서와 드라이버에 따라 클램프되거나, 거부되거나, 기록되지 않거나, VTS가 늘어나 프레임 레이트가 떨어집니다.</span>
  <span data-msg="packing" hidden>W × 픽셀당 비트 수가 라인당 정수 바이트가 아닙니다. 이 포맷의 CSI-2 패킹을 확인하십시오.</span>
  <span data-msg="line_time_array" hidden>물리 라인 타임 (3.5)</span>
  <span data-msg="line_time_control" hidden>등가 라인 타임 (Equivalent Line Time, 3.5)</span>
  <span data-msg="basis_control" hidden>등가 라인 타임은 컨트롤 단위입니다. 물리 리드아웃 시간과 첫 로우와 마지막 로우 사이의 스큐는 N/A로 표시하며, 프레임 타임과 프레임 평균 페이로드는 계속 계산합니다.</span>
  <span data-msg="fps_capped" hidden>목표가 최대 FPS보다 높습니다. 허용되는 가장 작은 VTS를 사용하며, 프레임 레이트는 목표보다 낮게 유지됩니다.</span>
  <span data-msg="fps_too_low" hidden>목표 FPS에 도달할 수 없습니다. VTS가 최대 VTS보다 커야 합니다. HTS를 늘리거나 픽셀 레이트를 낮추십시오.</span>
  <span data-msg="fps_out_of_range" hidden>목표 FPS가 범위를 벗어났습니다. 필요한 VTS를 표현할 수 없습니다.</span>
  <span data-msg="exp_limits_target" hidden>목표 VTS에서는 입력한 노출이 더 이상 들어가지 않으므로(노출 + 마진 > VTS) 노출이 제한됩니다.</span>
  <span data-msg="link_missing" hidden>링크 추정을 위한 정보가 부족합니다. 링크 주파수를 입력하십시오.</span>
  <span data-msg="link_mode_invalid" hidden>링크 추정을 위한 정보가 부족합니다. 센서 타이밍에 오류가 있습니다.</span>
  <span data-msg="link_below_avg" hidden>레인 레이트가 프레임 평균 페이로드 R_avg보다 낮습니다. 이 링크 주파수로는 이 모드를 전송할 수 없습니다.</span>
  <span data-msg="link_control_basis" hidden>레인 레이트가 R_avg에 도달합니다. 라인 단위 추정을 위한 정보가 부족합니다. R_line과 R_pix에는 물리적 어레이 타이밍이 필요합니다.</span>
  <span data-msg="link_model_na" hidden>H + N_emb가 VTS보다 커서 라인 모델과 설계 목표는 N/A입니다. 실제 페이로드와 패킷 스케줄을 사용하십시오.</span>
  <span data-msg="link_ge_avg" hidden>추정: R_avg ≤ 레인 레이트 < R_line. 여러 라인에 걸쳐 데이터를 버퍼링하고 수직 블랭킹 동안 전송할 때만 가능합니다. 버퍼 깊이는 패킷 스케줄에 따라 달라지며 여기서는 추정하지 않습니다.</span>
  <span data-msg="link_ge_line" hidden>추정: R_line ≤ 레인 레이트 < R_pix. 송신기가 라인 내에서 레이트를 평활화할 때만 가능합니다(데이터시트 확인).</span>
  <span data-msg="link_ge_pix" hidden>추정: 레인 레이트 ≥ R_pix. 어레이가 생성하는 속도 그대로 페이로드를 전송할 수 있습니다. 패킷 오버헤드, HS 윈도우, 수신기는 검사하지 않습니다.</span>
  <span data-msg="link_margin_short" hidden>레인 레이트가 설계 목표 R_line × (1 + 마진)(가정, §2 참조)보다 낮습니다.</span>
</div>

## 5. Python

[`examples/python/sensor_timing.py`](../../../examples/python/sensor_timing.py)는 계산기와 같은 규칙(입력 검사, 클록 기준, VTS 범위와 스텝, 페이로드 추정)으로 (3.1)–(3.13)을 구현하며 위 표를 출력합니다. 인수 없이 실행하면 예제를 출력하고, 인수를 주면 하나의 모드를 검사합니다. 기본값은 계산기와 같이 2레인입니다.

```bash
python examples/python/sensor_timing.py
python examples/python/sensor_timing.py --pix 74.25e6 --hts 2200 --vts 1125 \
    --width 1920 --height 1080 --bpp 10 --lanes 2 --fps 25
```

(3.7)과 (3.8)의 최소 독립 실행 버전입니다(스크립트 자체는 `Mode` 객체를 사용하며 VTS 범위도 검사합니다):

```python
import math

def fps(pixel_rate, hts, vts):
    """Eq. (3.7): frame rate in frames/s. hts in pixel periods, vts in lines."""
    return pixel_rate / (hts * vts)

def vts_for_fps(pixel_rate, hts, target_fps):
    """Eq. (3.8): smallest VTS whose frame rate does not exceed the target.
    The caller must still check H + VBLANK_min <= VTS <= VTS_max and the step."""
    if not (math.isfinite(target_fps) and target_fps > 0):
        raise ValueError("target_fps must be finite and > 0")
    x = pixel_rate / (hts * target_fps)
    if not math.isfinite(x):
        raise ValueError("target_fps too small: VTS not representable")
    vts = max(1, math.ceil(x))
    # correct floating-point rounding with the same expression as fps()
    while vts > 1 and fps(pixel_rate, hts, vts - 1) <= target_fps:
        vts -= 1
    while fps(pixel_rate, hts, vts) > target_fps:
        vts += 1
    return vts

print(fps(74.25e6, 2200, 1125))          # 30.0  (CTA-861 VIC 34, theory)
print(vts_for_fps(74.25e6, 2200, 25))    # 1350
```

두 루프는 결과가 `fps()`가 계산하는 그대로 계약을 정확히 따르도록 합니다. 1350.0000000000002 같은 부동소수점 오차 때문에 라인이 하나 더해지지 않으며, 25 fps보다 아주 조금 낮은 목표(예: 33750 / 1350.0000000005)에 대해서는 1350이 아니라 1351을 줍니다.

## 6. 하드웨어에서 프레임 레이트 재현하기

1. 최소 수백 프레임 동안 스트리밍하면서 버퍼 타임스탬프(V4L2 `struct v4l2_buffer` 타임스탬프, 또는 ISP의 SOF(start-of-frame) 타임스탬프)를 읽습니다.
2. 타임스탬프로부터 평균 프레임 주기를 계산하여 (3.6)과 비교합니다. 첫 몇 프레임이 아니라 평균을 사용해야 합니다. AE와 파이프라인이 아직 안정화 중일 수 있기 때문입니다.
3. 스트리밍 중에 센서 레지스터에서 HTS/VTS를 다시 읽습니다. 측정 주기가 (3.6)과 일정 비율만큼 다르면 픽셀 레이트, HTS가 카운트하는 클록, 또는 블랭킹에 사용한 액티브 크기가 잘못된 것입니다(03.1, 03.2). 노출에 따라 달라진다면 센서 또는 3A 루프가 VTS를 늘리고 있는 것입니다(03.9).

## 참고문헌

1. Linux DRM EDID code, CTA-861 mode table (VIC 34: 74.25 MHz, 2200 × 1125; VIC 95: 297 MHz, 4400 × 2250): <https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c>
2. Linux driver `imx219.c` (pixel rate 182.4 Mpixel/s, minimum line length 3448, 1080p default frame length 1763, minimum VBLANK 32, maximum frame length 0xfffe, link frequency 456 MHz): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux kernel source, `drivers/media/i2c/ccs-pll.c` (check "device does not support derating" when `pixel_rate_pixel_array > pixel_rate_csi`; flags `CCS_PLL_FLAG_FIFO_DERATING`, `CCS_PLL_FLAG_FIFO_OVERRATING`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. MIPI Alliance, *CSI-2* and *D-PHY*: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>

---

[← 이전: 03.2 라인 및 프레임 타이밍](02_Line_and_Frame_Timing.md) | [03 센서 타이밍](README.md) | [다음: 03.4 노출과 리드아웃 →](04_Exposure_and_Readout.md)
