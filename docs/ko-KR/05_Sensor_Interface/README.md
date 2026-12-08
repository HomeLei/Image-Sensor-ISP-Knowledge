[English](../../en/05_Sensor_Interface/README.md) | [简体中文](../../zh-CN/05_Sensor_Interface/README.md) | **한국어**

# 05 센서 인터페이스 (Sensor Interface)

센서는 데이터 인터페이스로 영상을 SoC 에 보내고, 제어 인터페이스로 레지스터 설정을 받습니다.

## 1. 제어 인터페이스

- **I²C / SCCB / CCI**: 해상도, 프레임 레이트, 노출, 게인 등 레지스터 설정. 디바이스 주소는 보통 7비트, 레지스터 주소는 대부분 16비트입니다.
- **제어 신호**: XCLR / RESET(리셋), PWDN(전원 차단), MCLK / INCK(입력 클록, 보통 24 MHz, 27 MHz, 37.125 MHz)
- **전원 인가 순서**: 각 전원(AVDD, DVDD, DOVDD), 클록, 리셋 순서를 데이터시트대로 지켜야 합니다. 그렇지 않으면 동작하지 않거나 소자가 손상될 수 있습니다.

## 2. 데이터 인터페이스

| 인터페이스 | 특징 | 주요 용도 |
|---|---|---|
| DVP (병렬) | 8~12 bit 데이터 + PCLK/HSYNC/VSYNC | 저해상도, 저비용 |
| MIPI CSI-2 over D-PHY | 차동 직렬, 1/2/4 Lane, Lane 당 최대 약 2.5~4.5 Gbps | 스마트폰, 보안, 대부분의 임베디드 플랫폼 |
| MIPI CSI-2 over C-PHY | 3선 Trio 인코딩, 대역폭 효율이 높음 | 고급 스마트폰 |
| LVDS / SLVS / SLVS-EC | 고속 차동 | 산업용, 방송용 |
| GMSL / FPD-Link (SerDes) | 동축 케이블 하나로 장거리 전송 | 차량용 |

## 3. MIPI CSI-2 기초

- **HS / LP 모드**: 고속 모드로 데이터를, 저전력 모드로 제어 상태를 전송합니다.
- **패킷 구조**: 숏 패킷(프레임 시작 / 끝, 라인 시작 / 끝)과 롱 패킷(영상 데이터)
- **데이터 타입**: RAW8 = 0x2A, RAW10 = 0x2B, RAW12 = 0x2C, YUV422 8-bit = 0x1E 등
- **가상 채널(VC)**: 하나의 물리 링크에서 여러 스트림을 구분하며, HDR 다중 노출이나 여러 센서 통합에 쓰입니다.

## 4. 대역폭 계산

$$
\text{Lane 당 속도} = \frac{W \times H \times \mathrm{FPS} \times \text{bpp}}{N_{\text{lane}}} \times (1 + \text{오버헤드})
$$

예: 3840×2160, 30 fps, RAW10, 4 Lane 이면 유효 데이터는 약 $3840 \times 2160 \times 30 \times 10 \approx 2.49\,\text{Gbps}$, Lane 당 약 622 Mbps 입니다. 블랭킹과 프로토콜 오버헤드를 고려해 보통 Lane 당 800 Mbps 이상으로 설정합니다.

블랭킹 구간에도 링크 시간이 쓰이므로 실제로는 HTS × VTS 로 계산하는 것이 더 정확합니다.

## 5. 자주 겪는 문제

- **데이터 없음**: 전원, MCLK, 리셋, I²C 로 Chip ID 를 읽을 수 있는지, 센서가 Streaming 상태인지 확인합니다.
- **CRC / ECC 오류**: 링크 속도가 한계를 넘었거나 배선, 커넥터의 신호 무결성 문제입니다.
- **영상 밀림, 깨짐**: 센서와 SoC 양쪽의 Lane 수, 데이터 타입, 해상도, Lane 순서가 일치하지 않습니다.

## 더 읽을거리

- MIPI Alliance CSI-2 / D-PHY 규격 (회원 전용, 공개된 해설 자료가 많음)
- 리눅스 커널 문서: `Documentation/driver-api/media/camera-sensor.rst`

---

[← 이전 장: 04 센서 노이즈 (Sensor Noise)](../04_Sensor_Noise/README.md) | [목차](../README.md) | [다음 장: 06 이미지 포맷 (Image Format) →](../06_Image_Format/README.md)
