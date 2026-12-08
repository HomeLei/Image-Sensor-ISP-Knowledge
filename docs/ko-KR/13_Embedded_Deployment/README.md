[English](../../en/13_Embedded_Deployment/README.md) | [简体中文](../../zh-CN/13_Embedded_Deployment/README.md) | **한국어**

# 13 임베디드 배포 (Embedded Deployment)

이 장에서는 임베디드 SoC 위 카메라 시스템의 하드웨어, 소프트웨어 구조와 알고리즘을 기기에 올릴 때 고려할 엔지니어링 문제를 다룹니다.

## 1. 일반적인 시스템 구조

```text
Sensor ──MIPI──> CSI 수신기 ──> ISP 하드웨어 ──> DDR ──> 인코더 / 디스플레이 / NPU
   ^                                ^
   └── I²C 제어 <── 드라이버 / 3A ───┘ (통계 읽기, 파라미터 쓰기)
```

## 2. 소프트웨어 스택

| 플랫폼 | 프레임워크 | 설명 |
|---|---|---|
| Linux | V4L2 + Media Controller | 커널 표준 인터페이스, 센서 드라이버는 V4L2 subdev 로 구현 |
| Linux | libcamera | 사용자 공간 카메라 스택, ISP 와 3A(IPA 모듈)를 통합 관리 |
| Android | Camera HAL3 / AIDL | 제조사가 HAL 을 구현하고 앱은 Camera2 / CameraX 로 호출 |
| RTOS / 베어메탈 | 제조사 SDK | 자원이 제한된 일부 차량, IoT 기기 |

## 3. 센서 드라이버의 기본 구성

- 전원 켜기 / 끄기 순서 (레귤레이터, 클록, GPIO)
- I²C 읽기 / 쓰기와 Chip ID 확인
- 해상도 모드 표(레지스터 목록)와 MIPI 링크 주파수
- 노출, 게인, 플립, 테스트 패턴 등 제어 항목 (V4L2 controls)
- 디바이스 트리에 포트, Lane 수, 링크 주파수 기술

## 4. 알고리즘 배포 시 핵심

- **고정 소수점화**: 하드웨어 ISP 와 DSP 는 대부분 고정 소수점 연산을 쓰므로 비트 폭과 정밀도 손실을 평가해야 합니다.
- **메모리 대역폭**: 전체 해상도 영상을 한 번 더 읽고 쓸 때마다 DDR 대역폭을 많이 씁니다. 가능하면 칩 안에서 파이프라인으로 처리하세요.
- **지연**: 3A 설정은 보통 2~3 프레임 뒤에 적용되므로, 알고리즘은 설정이 적용되는 프레임 번호를 추적해야 합니다.
- **NPU 배포**: 모델 변환(ONNX → 제조사 툴체인), INT8 양자화, 연산자 지원 여부 확인, 큰 영상의 타일 처리
- **전력과 발열**: 장시간 동작 시 발열로 인한 클록 저하, 온도 상승에 따른 암전류와 노이즈 증가에 주의해야 합니다.

## 5. 디버깅 도구

- `v4l2-ctl`, `media-ctl`: V4L2 장치와 링크 확인, 설정
- `i2cdetect`, `i2ctransfer`: I²C 통신과 레지스터 확인
- RAW 를 캡처해 PC 에서 Python 으로 분석

---

[← 이전 장: 12 AI ISP](../12_AI_ISP/README.md) | [목차](../README.md) | [다음 장: 14 센서 사례 실습 (Sensor Case Study) →](../14_Sensor_Case_Study/README.md)
