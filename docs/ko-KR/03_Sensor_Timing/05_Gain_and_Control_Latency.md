[English](../../en/03_Sensor_Timing/05_Gain_and_Control_Latency.md) | [简体中文](../../zh-CN/03_Sensor_Timing/05_Gain_and_Control_Latency.md) | **한국어**

# 03.5 게인, 그룹 홀드, 프레임 지연

노출, 게인, 프레임 길이는 센서가 스트리밍하는 동안 I²C로 기록됩니다. 이 주제에서는 각 게인의 역할, 여러 레지스터 쓰기를 원자적으로 만드는 방법, 그리고 새 값이 서로 다른 프레임에서 이미지에 반영되는 이유를 설명합니다.

## 1. 아날로그 게인과 디지털 게인

| | 아날로그 게인 $G_\text{a}$ | 디지털 게인 $G_\text{d}$ |
|---|---|---|
| 위치 | ADC 이전(컬럼 앰프 또는 ADC 램프) | ADC 이후, 디지털 곱셈 |
| Linux 컨트롤 | `V4L2_CID_ANALOGUE_GAIN`: "performed in the analogue domain before A/D conversion"(A/D 변환 전 아날로그 도메인에서 수행) [1] | `V4L2_CID_DIGITAL_GAIN`: 일반적으로 "the control value divided by e.g. 0x100"(컨트롤 값을 예컨대 0x100으로 나눈 값)이므로 0x100은 게인 없음을 뜻함 [2] |
| SNR에 대한 영향 | 앰프 이후의 리드 노이즈(ADC, 양자화)가 중요할 때 SNR 개선. 입력 환산 시 $G_\text{a}$로 나뉘기 때문 | SNR 개선 없음: 신호와 노이즈가 함께 스케일됨, 출력 코드가 듬성듬성해짐, 하이라이트가 더 일찍 클리핑됨 |
| 일반적인 용도 | 저조도용 주 게인 | 미세 스텝, 또는 아날로그 게인이 최대에 도달한 후 추가 범위 |

$$
G_\text{total} = G_\text{a} \times G_\text{d}
\tag{3.15}
$$

$$
G_\text{dB} = 20 \log_{10} G
\tag{3.16}
$$

예를 들어 $G = 16$은 24.08 dB입니다. 센서의 선형 범위 안에서 이미지 밝기는 $T_\text{exp} \times G_\text{total}$에 비례하므로, AE는 보통 노출을 먼저 올리고(SNR 최선), 그다음 아날로그 게인, 마지막으로 디지털 게인을 올립니다([08 3A 알고리즘](../08_3A_Algorithms/README.md)).

**게인 코드와 게인 값.** 레지스터 코드에서 게인으로의 매핑은 센서마다 다릅니다. 코드에 선형인 센서도 있고, dB 스텝을 쓰는 센서도 있으며, 역수 법칙을 쓰는 센서도 있습니다. MIPI CCS는 이를 네 개의 디바이스 상수로 기술합니다. libcamera는 이 모델을 `gain = (m0 * x + c0) / (m1 * x + c1)`로 구현하며 "either m0 or m1 shall be zero"(m0과 m1 중 하나는 0)라고 명시합니다 [12]. $m_1 = 0$이면 분모가 상수 $c_1$이 되어 게인은 코드 $x$에 선형인 $(m_0 x + c_0)/c_1$이고, $m_0 = 0$이면 $c_0 / (m_1 x + c_1)$입니다. Linux CCS 문서는 같은 식을 분자에 괄호 없이 싣고 "either m0 or c0 will be zero"(m0과 c0 중 하나는 0)라는 조건을 제시합니다 [3]. 일반적인 연산자 우선순위대로 글자 그대로 읽으면 이 식은 다른 함수가 되며($m_0 = 2$, $c_0 = 0$, $m_1 = 0$, $c_1 = 4$, $x = 8$일 때 4가 아니라 16), 두 개의 0 조건도 서로 일치하지 않습니다. 이 장에서는 CCS 사양서 본문을 참조할 수 없었습니다. **[검증 필요: CCS 사양서 확인]** 같은 페이지는 선형 부분과 지수 부분을 분리한 대체 아날로그 게인 모델 `gain = linear * 2 ^ exponent`도 설명합니다 [3]. 데이터시트의 표나 공식을 사용해야 하며, 절대 선형이라고 가정해서는 안 됩니다.

컨버전 게인 전환(HCG/LCG, DCG)은 세 번째 게인으로, 픽셀 레벨에서 동작합니다. 이는 [02 이미지 센서](../02_Image_Sensor/README.md)와 [09 HDR](../09_HDR/README.md)에서 다룹니다.

## 2. 그룹 홀드: 원자적 레지스터 업데이트

**문제.** 16비트 레지스터 주소와 8비트 데이터를 가진 I²C 레지스터 쓰기 1회는 버스 상에서 4바이트(디바이스 주소, 주소 2바이트, 데이터)이며, 약 $4 \times 9 = 36$ 비트 주기입니다. 400 kHz(Fast-mode)에서 90 µs이며, START, STOP과 전송 간 버스 프리 시간을 포함하면 약 93–95 µs입니다(이론값, 클록 스트레칭 없음). 노출(2바이트), 게인(2바이트), 프레임 길이(2바이트)를 단일 쓰기 6회로 업데이트하면 버스 상에서 약 0.54–0.57 ms가 걸리며, 이는 03.3의 1080p30 예제에서 약 18–19라인, 1440p60 예제에서 49–51라인에 해당합니다. 각 16비트 값을 레지스터 자동 증가(auto-increment)로 기록하면(값당 5바이트) 이 시간이 다소 줄어들고, 아래의 그룹 홀드 쓰기는 전송 2회를 추가합니다. Linux에서는 전송당 소프트웨어 오버헤드(드라이버, I²C 컨트롤러, 스케줄링)가 여기에 더해지며, 흔히 버스 시간보다 큽니다. 타깃에서 측정하십시오. 시퀀스 중간에 프레임 경계가 걸리면 한 프레임은 새 노출과 이전 게인을 받게 되어 그 프레임만 밝기가 튑니다.

**메커니즘.** 많은 센서는 노출, 게인, 프레임 길이 레지스터를 더블 버퍼링합니다. 쓰기는 섀도 레지스터에 저장되고, 액티브 레지스터는 정해진 시점(보통 프레임 경계 부근)에 갱신됩니다. 어떤 레지스터가 더블 버퍼링되는지, 각각이 어디서 래치되는지는 레지스터와 센서에 따라 다를 수 있습니다. **그룹 홀드**(CCS: `grouped_parameter_hold`, 레지스터 0x0104 [4][7]. Sony 예: imx296 드라이버의 `IMX296_CTRL08_REGHOLD` [8])는 홀드가 해제될 때까지 모든 쓰기를 섀도 레지스터에 유지했다가, 다음 업데이트 시점에 한꺼번에 적용하도록 센서에 지시합니다. 홀드는 프레임 초반에 해제하십시오. 해제가 그 프레임의 래치 시점보다 늦으면 그룹 전체가 한 프레임 늦게 적용됩니다. 일부 센서는 홀드된 그룹에 대해 다른 적용(launch) 모드를 제공합니다 **[검증 필요: 데이터시트 확인]**.

일반적인 시퀀스(이름은 일반적인 명칭이며, 레지스터는 데이터시트 참고):

```text
write GROUP_HOLD = 1
write EXPOSURE (high, low)
write ANALOG_GAIN (high, low)
write FRAME_LENGTH (high, low)
write GROUP_HOLD = 0      -> all values move to the active set at the next update point
```

그룹 홀드는 쓰기를 **원자적으로** 만듭니다. 하지만 모든 컨트롤이 같은 프레임에 적용되도록 만들지는 **않습니다**.

## 3. 프레임 지연: 노출과 게인이 서로 다른 프레임에 적용되는 이유

![그림 3-5. 컨트롤 지연](../../../assets/03_Sensor_Timing/fig3-5_control_latency.svg)

*그림 3-5. 프레임 N에서 함께 기록한 값. 노출 지연이 2이고 게인 지연이 1이면 프레임 N+1은 이전 노출과 새 게인을 갖습니다.*

**노출이 늦게 반영되는 이유.** 롤링 셔터 센서에서는 프레임 N이 아직 리드아웃되는 동안 프레임 N+1의 적분이 시작됩니다(그림 3-3). 새 노출 값이 프레임 N의 끝에서 래치될 무렵에는 프레임 N+1의 첫 로우들이 이미 이전 값으로 적분을 시작한 상태입니다. 새 값을 온전히 사용할 수 있는 첫 프레임은 N+2입니다. 게인은 리드아웃 시점에 적용되므로 한 프레임 더 일찍 반영될 수 있습니다. 이 프레임 번호는 쓰기(또는 그룹 홀드 해제)가 프레임 N 초반, 래치 시점 이전에 이루어진다고 가정합니다. 쓰기가 더 늦으면 모든 것이 한 프레임씩 늦어집니다. 한 프레임보다 긴 노출(VTS 연장)은 지연을 더할 수 있습니다. 일부 센서는 게인이 노출과 함께 적용되도록 내부에서 의도적으로 게인을 지연시키며, 이 경우 지연이 같아집니다(아래 표의 2/2 행). libcamera는 지연이 2인 경우의 관례를 "parameters set during frame N will take effect for frame N+2"(프레임 N에 설정한 파라미터는 프레임 N+2에 적용된다)로 명시합니다 [5].

**공개된 값.** libcamera는 컨트롤을 적용한 시점과 출력에서 이를 확인하는 시점 사이의 센서별 지연을 "expressed in number of frames"(프레임 수로 표현)로 관리합니다 [5]. 해당 소스의 예:

| 센서(libcamera 데이터베이스) | 노출 지연 | 게인 지연 | VBLANK 지연 |
|---|---|---|---|
| imx219 | 2 | 1 | 2 |
| imx290, imx462 | 2 | 2 | 2 |
| imx477, imx708 | 2 | 2 | 3 |
| ov5647 | 2 | 2 | 2(주석: 센서를 게인 지연이 "bumped up to 2"(2로 상향)되는 모드로 구동, 지연값은 검증 필요로 표시됨) |
| imx327, ov5640 | 지연이 비어 있는 채로 등록됨. 이 경우 libcamera는 기본값 2 / 1 / 2로 대체하고 "Assuming unverified defaults"를 로그로 남김 [9] | | |

이 값들은 libcamera가 사용하는 값으로, libcamera 개발자들이 측정하거나 설정한 것이지 데이터시트가 보증하는 값이 아닙니다. 모드나 드라이버의 센서 설정 방식에 따라 달라질 수 있습니다.

**보상.** 3A 루프는 각 설정이 어느 프레임에 적용되는지 알아야 합니다:

- 각 컨트롤을 자신의 지연만큼 미리 기록하여 모든 값이 같은 프레임에 적용되도록 합니다. libcamera는 `DelayedControls` 헬퍼로 이를 수행합니다 [6].
- 각 출력 프레임에 실제로 사용된 노출과 게인을 태깅합니다. 일부 센서는 적용된 값을 임베디드 데이터 라인으로 출력할 수 있으며, 가능하다면 이것이 가장 신뢰할 수 있는 정보원입니다. 예를 들어 imx477용 Raspberry Pi 카메라 헬퍼는 임베디드 데이터에서 노출(0x0202)과 게인(0x0204)을 읽으며 [10], Linux는 이러한 라인을 전달하기 위한 범용 CSI-2 라인 기반 메타데이터 포맷을 정의합니다 [11]. **[지원 여부와 포맷은 센서마다 다름]**
- AE 루프에서는 변경의 효과를 평가하기 전에 지연만큼 기다려야 합니다. 그렇지 않으면 루프가 오버슈트하고 발진합니다.

## 4. 재현 가능한 실험: 지연 측정

1. 균일한 타깃, 리니어 모드, 고정 프레임 레이트, AE 끔.
2. 스트리밍 중 그룹 홀드 안에 큰 노출 스텝(예: ×2)을 기록하고, 기록 시각을 프레임 타임스탬프와 같은 클록으로, 프레임 시작 기준으로(수신기의 SOF(start-of-frame) 타임스탬프 또는 오실로스코프로 본 프레임 동기 출력) 기록합니다. 버퍼 시퀀스 번호만으로는 충분하지 않습니다. 버퍼는 그 프레임이 시작되고 한참 뒤에 디큐되므로, 번호만으로는 기록이 센서 프레임의 어느 위치에 들어갔는지 알 수 없습니다.
3. 이후 프레임들의 ROI 평균 밝기를 기록합니다. 스텝이 온전히 반영된 첫 프레임이 노출 지연을 알려 줍니다. 스텝이 부분적으로 반영된 프레임(위쪽 로우가 아래쪽보다 밝거나 그 반대)은 프레임 내부의 래치 시점을 보여 줍니다.
4. 프레임 내 여러 기록 시점(초반, 중간, 후반)에서 스텝을 반복합니다. 래치 시점 이후의 기록은 결과를 한 프레임 늦춥니다. 두 기록 시점 사이에서 결과가 바뀌는 곳이 래치 시점의 위치입니다.
5. 센서가 임베디드 데이터를 출력하거나 파이프라인이 프레임별로 적용된 값을 보고하는 경우, 이미지 변화가 적용된 값과 일치하는지 확인합니다.
6. 아날로그 게인 스텝으로 반복하고, 이어서 둘을 함께 반복합니다. 결합 스텝에서 중간 단계의 프레임이 나타나면 두 지연이 서로 다른 것입니다(그림 3-5).

## 5. 디버깅

| 증상 | 예상 원인 |
|---|---|
| AE 값이 바뀔 때 한 프레임만 밝기가 튐 | 노출과 게인 지연이 다른데 보상하지 않음, 또는 그룹 홀드 미사용 |
| AE가 목표값 주변에서 발진 | 루프가 프레임 지연을 고려하지 않음 |
| 변경 후 한 프레임의 위아래 밝기가 다름 | 프레임 중간에 값이 래치됨(해당 레지스터에 더블 버퍼링 없음, 또는 쓰기 도중에 업데이트 시점이 지나감) |
| 게인 스텝이 고르지 않음 | 비선형 게인 코드(§1)를 선형으로 취급 |

## 참고문헌

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_ANALOGUE_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_DIGITAL_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
3. Linux kernel documentation, *MIPI CCS camera sensor driver* (user space, analogue gain model): <https://docs.kernel.org/userspace-api/media/drivers/ccs.html>
4. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
5. libcamera, `camera_sensor_properties.cpp` (`SensorDelays`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
6. libcamera, `delayed_controls.cpp`: <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/delayed_controls.cpp>
7. Linux kernel source, CCS register list `drivers/media/i2c/ccs/ccs-regs.asc` (`grouped_parameter_hold`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-regs.asc>
8. Linux driver `imx296.c` (`IMX296_CTRL08_REGHOLD`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx296.c>
9. libcamera, `camera_sensor_legacy.cpp` (`CameraSensorLegacy::sensorDelays()`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_legacy.cpp>
10. Raspberry Pi libcamera, `cam_helper_imx477.cpp` (`expHiReg = 0x0202`, `gainHiReg = 0x0204`): <https://github.com/raspberrypi/libcamera/blob/main/src/ipa/rpi/cam_helper/cam_helper_imx477.cpp>
11. Linux kernel documentation, *Generic line-based metadata formats*: <https://docs.kernel.org/userspace-api/media/v4l/metafmt-generic.html>
12. libcamera, `CameraSensorHelper::AnalogueGainLinear` (internal API documentation, analogue gain model of MIPI CCS): <https://docs.libcamera.org/master/internal-api/structlibcamera_1_1ipa_1_1CameraSensorHelper_1_1AnalogueGainLinear.html>

---

[← 이전: 03.4 노출과 리드아웃](04_Exposure_and_Readout.md) | [03 센서 타이밍](README.md) | [다음: 03.6 동작 모드 →](06_Operating_Modes.md)
