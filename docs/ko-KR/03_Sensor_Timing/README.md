[English](../../en/03_Sensor_Timing/README.md) | [简体中文](../../zh-CN/03_Sensor_Timing/README.md) | **한국어**

# 03 센서 타이밍

센서 타이밍은 카메라 엔지니어가 동시에 맞춰야 하는 네 가지를 연결합니다. 센서 내부의 **클록**, 프레임 레이트를 결정하는 **라인 길이와 프레임 길이**, 밝기를 결정하는 **노출과 게인**, 그리고 데이터를 실어 보내야 하는 **MIPI 링크**입니다. 이 장에서는 각각을 설명하고, 서로 어떻게 제약하는지, 그리고 Linux 센서 드라이버에서 어떻게 나타나는지 설명합니다.

> **이 장에서 수치에 붙이는 라벨**
>
> - **이론값**: 이 장의 수식으로 계산한 결과입니다.
> - **표준 타이밍**: 공개된 비디오 타이밍(CTA-861)으로, 검증 가능한 편리한 수치로만 사용합니다.
> - **공개 드라이버 소스**: 메인라인 Linux 드라이버에서 인용한 상수이며 링크를 함께 표기합니다. 드라이버는 데이터시트가 아닙니다.
> - **시뮬레이션**: Python 예제의 출력입니다.
> - 이 장의 어떤 내용도 측정 결과가 아니며, 공개 소스 링크가 없는 한 실제 센서의 레지스터 값은 제시하지 않습니다.
> - **소스가 보여 줄 수 있는 범위**: 공개된 사양 개요 페이지는 표준이 무엇을 다루는지를 보여 줄 뿐 전문(全文)이 아닙니다. 드라이버 코드는 한 드라이버가 무엇을 하는지를 보여 줄 뿐 센서나 표준이 무엇을 요구하는지를 보여 주지 않습니다. 제품 소개 자료는 이름과 기능을 보여 줄 뿐 타이밍은 보여 주지 않습니다.
> - **소스 버전**: 드라이버 링크는 Linux `master` 브랜치를 가리킵니다. `imx219.c`, `ov5640.c`, `v4l2-ctrls-core.c`에 관한 서술은 커밋 `b83b037f934e`(2026-12-08)에서 다시 확인했고, 그 밖의 드라이버 관련 서술은 2026년 12월의 `master`에서 확인했습니다. 행 번호는 바뀌므로 함수, 매크로, 레지스터 이름을 기준점으로 제시합니다.

## 주제

| 번호 | 주제 | 다루는 질문 |
|---|---|---|
| 03.1 | [클록 트리](01_Clock_Tree.md) | 외부 클록, PLL, 픽셀 클록, MIPI 링크 주파수, 레인 비트레이트: 각각 무엇인지 |
| 03.2 | [라인 및 프레임 타이밍](02_Line_and_Frame_Timing.md) | HTS / VTS / HMAX / VMAX / 라인 길이 / 프레임 길이, 블랭킹, 벤더별 차이 |
| 03.3 | [프레임 레이트와 계산 예제](03_Frame_Rate.md) | 프레임 레이트 공식, 1080p30 / 1440p60 / 4K30 예제, MIPI 대역폭, 계산기, Python |
| 03.4 | [노출과 리드아웃](04_Exposure_and_Readout.md) | Coarse/fine 노출, 노출 한계, 롤링 셔터 vs 글로벌 셔터, 리드아웃 스큐 |
| 03.5 | [게인, 그룹 홀드, 프레임 지연](05_Gain_and_Control_Latency.md) | 아날로그 / 디지털 게인, 원자적 업데이트, 노출과 게인이 서로 다른 프레임에 적용되는 이유 |
| 03.6 | [동작 모드](06_Operating_Modes.md) | 리니어 vs 스태거드(DOL 방식) HDR 타이밍, 비닝, 스키핑, 크롭 |
| 03.7 | [플리커와 멀티 센서 동기화](07_Flicker_and_Sync.md) | 상용 전원 플리커 밴딩 모델, 플리커 프리 노출, 마스터/슬레이브 동기화 |
| 03.8 | [Linux V4L2 센서 드라이버](08_Linux_V4L2.md) | `PIXEL_RATE`, `LINK_FREQ`, `HBLANK`, `VBLANK`, `EXPOSURE`, 게인 컨트롤과 그 관계 |
| 03.9 | [트러블슈팅](09_Troubleshooting.md) | FPS 오류, 노출 오류, 플리커, MIPI 대역폭 부족 |

권장 순서: 03.1 → 03.2 → 03.3 → 03.4 → 03.5, 나머지는 필요에 따라 읽습니다. 드라이버 개발자는 03.3에서 바로 03.8로 넘어가도 됩니다.

## 수식과 그림

| 수식 | 의미 | 주제 |
|---|---|---|
| (3.1)–(3.2) | 레인 비트레이트와 링크 주파수, 버스 픽셀 레이트 | 03.1 |
| (3.3)–(3.4) | 액티브 크기와 블랭킹으로부터 HTS와 VTS | 03.2 |
| (3.5)–(3.10) | 라인 타임, 프레임 타임, FPS, 목표 FPS에 대한 VTS, MIPI 프레임 평균 / 픽셀 / 라인 평균 레이트 | 03.3 |
| (3.11)–(3.14) | 노출 시간, 최대 노출, 리드아웃 스큐, 롤링 셔터 기울어짐(shear) | 03.4 |
| (3.15)–(3.16) | 총 게인과 dB 단위 게인 | 03.5 |
| (3.17)–(3.18) | 스태거드 HDR 노출 한계와 노출 비율 | 03.6 |
| (3.19)–(3.22) | 광원 모델, 밴딩, 밴드 주기, 플리커 프리 노출 | 03.7 |
| (3.23) | Linux 프레임 인터벌 | 03.8 |

| 그림 | 내용 | 주제 |
|---|---|---|
| 3-1 | 센서 클록 트리 | 03.1 |
| 3-2 | 수평 / 수직 타이밍 | 03.2 |
| 3-3 | 노출 / 리드아웃 타이밍 | 03.4 |
| 3-4 | 롤링 셔터 vs 글로벌 셔터 | 03.4 |
| 3-5 | 노출 / 게인 컨트롤 지연 | 03.5 |
| 3-6 | 스태거드 HDR 타이밍 | 03.6 |
| 3-7 | 플리커 밴딩(시뮬레이션) | 03.7 |

## 용어

아래 표는 세 언어 모두에 동일하게 실려 있으며, 사이트 전체 용어집의 기초가 됩니다.

| English | 简体中文 | 한국어 | Symbol | Unit |
|---|---|---|---|---|
| External (input) clock | 外部时钟（输入时钟） | 외부 클록(입력 클록) | $f_\text{ext}$ | Hz |
| PLL output clock | PLL 输出时钟 | PLL 출력 클록 | $f_\text{pll}$ | Hz |
| Pixel rate (pixel-array rate) | 像素速率（像素阵列速率） | 픽셀 레이트(픽셀 어레이 레이트) | $f_\text{pix}$ | pixel/s |
| Link frequency | 链路频率 | 링크 주파수 | $f_\text{link}$ | Hz |
| Lane bit rate | Lane 比特率 | 레인 비트레이트 | $R_\text{lane}$ | bit/s |
| Line length (HTS, HMAX) | 行长（HTS、HMAX） | 라인 길이(HTS, HMAX) | $\mathrm{HTS}$ | pixel periods |
| Frame length (VTS, VMAX) | 帧长（VTS、VMAX） | 프레임 길이(VTS, VMAX) | $\mathrm{VTS}$ | lines |
| Horizontal blanking | 水平消隐（行消隐） | 수평 블랭킹 | $\mathrm{HBLANK}$ | pixel periods |
| Vertical blanking | 垂直消隐（场消隐） | 수직 블랭킹 | $\mathrm{VBLANK}$ | lines |
| Line time | 行时间 | 라인 타임 | $T_\text{line}$ | s |
| Frame time | 帧时间 | 프레임 타임 | $T_\text{frame}$ | s |
| Exposure (integration) time | 曝光（积分）时间 | 노출(적분) 시간 | $T_\text{exp}$ | s or lines |
| Readout time / skew | 读出时间 / 读出偏斜（skew） | 리드아웃 시간 / 스큐 | $T_\text{readout}$ | s |
| Analog gain | 模拟增益 | 아날로그 게인 | $G_\text{a}$ | ×, dB |
| Digital gain | 数字增益 | 디지털 게인 | $G_\text{d}$ | ×, dB |
| Group hold | 分组保持（Group Hold） | 그룹 홀드 | – | – |
| Control (frame) delay | 生效延迟（帧延迟） | 적용 지연(프레임 지연) | – | frames |
| Rolling shutter | 卷帘快门（滚动快门） | 롤링 셔터 | – | – |
| Global shutter | 全局快门 | 글로벌 셔터 | – | – |
| Staggered (DOL-type) HDR | 交错式（DOL 类）HDR | 스태거드(DOL 방식) HDR | – | – |
| Flicker banding | 闪烁条纹 | 플리커 밴딩 | – | – |

## 이 장 전체의 참고문헌

각 주제마다 참고한 자료를 따로 나열합니다. 주요 자료는 다음과 같습니다.

1. MIPI Alliance, *Camera Command Set (CCS)*, v1.1.1 (2023). 비회원용 공개 버전이 있습니다: <https://www.mipi.org/specifications/camera-command-set>
2. MIPI Alliance, *CSI-2*, *D-PHY*, *C-PHY* specification pages: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>, <https://www.mipi.org/specifications/c-phy>
3. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers* (link frequency, CSI-2 pixel rate, LP-11): <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. Linux kernel documentation, *Image Source* and *Image Process* control references: <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>, <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
6. Linux kernel documentation, *MIPI CCS camera sensor driver*: <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
7. libcamera, `camera_sensor_properties.cpp` (per-sensor control delays): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
8. Linux mainline sensor drivers used as public examples: [imx219.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c), [imx290.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c), [ov5640.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c)
9. CTA-861 video timings as tabulated in the Linux DRM EDID code: [drm_edid.c](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c)
10. Sony Semiconductor Solutions, *Security camera image sensor technology* (DOL HDR description): <https://www.sony-semicon.com/en/technology/security/index.html>

이 장의 코드: [sensor_timing.py](../../../examples/python/sensor_timing.py), [flicker_banding.py](../../../examples/python/flicker_banding.py).

---

[← 이전: 02 이미지 센서](../02_Image_Sensor/README.md) | [목차](../README.md) | [다음: 04 센서 노이즈 →](../04_Sensor_Noise/README.md)
