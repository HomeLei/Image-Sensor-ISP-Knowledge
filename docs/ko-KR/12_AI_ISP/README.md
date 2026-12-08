[English](../../en/12_AI_ISP/README.md) | [简体中文](../../zh-CN/12_AI_ISP/README.md) | **한국어**

# 12 AI ISP

딥러닝이 기존 ISP 의 일부 모듈을 대체하거나 강화하고 있습니다. 이 장에서는 주요 방향과 실제 적용 시 고려할 점을 다룹니다.

## 1. 주요 적용 분야

| 분야 | 설명 | 대표 연구 / 데이터셋 |
|---|---|---|
| AI 노이즈 제거 | RAW 또는 YUV 영역에서 CNN 으로 디노이즈 | DnCNN, SIDD 데이터셋 |
| 저조도 향상 | 매우 어두운 RAW 에서 영상 복원 | Learning to See in the Dark (SID) |
| AI 디모자이크 | 디모자이크와 노이즈 제거를 함께 수행 | Deep Joint Demosaicking and Denoising |
| 엔드투엔드 ISP | 네트워크 하나로 RAW → RGB | PyNET, Zurich RAW to RGB 데이터셋 |
| 초해상도 | 단일 / 다중 프레임 해상도 향상 | ESRGAN, 핸드헬드 다중 프레임 초해상도 |
| AI 3A | 광원, 노출, 초점을 네트워크로 추정 | 색 항상성 네트워크 |
| 스타일 / 보정 | 리터처의 보정 스타일 학습 | MIT-Adobe FiveK 데이터셋 |

## 2. 두 가지 적용 구조

- **하이브리드(주류)**: 기존 ISP 는 유지하고 노이즈 제거, HDR 합성, 초해상도처럼 효과가 큰 모듈만 NPU 로 넘깁니다. 제어와 튜닝이 쉽고 전력 소모가 상대적으로 적습니다.
- **엔드투엔드**: 파이프라인 전체를 네트워크 하나로 처리합니다. 성능 상한은 높지만 설명이 어렵고 튜닝이 어려우며 연산량이 큽니다.

## 3. 데이터와 학습

- **쌍 데이터**: 저화질 / 고화질 쌍. 예를 들어 단노출 + 장노출, 고 ISO + 저 ISO 다중 프레임 평균
- **합성 데이터**: 노이즈 모델([04 센서 노이즈](../04_Sensor_Noise/README.md) 참고)로 깨끗한 RAW 에 노이즈를 더합니다. 수집 비용은 줄지만 실제 센서 노이즈와 일치해야 합니다.
- **센서 의존성**: 모델은 보통 특정 센서, 모듈에 묶이며, 센서가 바뀌면 노이즈 재캘리브레이션이나 미세 조정이 필요합니다.

## 4. 적용 시 과제

- **연산량과 전력**: 4K 30fps 실시간 처리에는 효율적인 네트워크 구조(경량 컨볼루션, 타일 처리)가 필요합니다.
- **양자화**: FP32 에서 INT8 / INT16 으로 바꿀 때 화질이 떨어질 수 있어 양자화 인식 학습이 필요합니다.
- **환각(Hallucination)**: 생성형 네트워크는 존재하지 않는 디테일을 만들어낼 수 있으므로 차량, 의료, 보안 분야에서는 신중해야 합니다.
- **시간적 안정성**: 동영상을 프레임별로 처리하면 깜빡임이 생기기 쉬우므로 시간 정보를 활용해야 합니다.

## 더 읽을거리

- Chen et al., *Learning to See in the Dark*, CVPR 2018
- Ignatov et al., *Replacing Mobile Camera ISP with a Single Deep Learning Model*, 2020

---

[← 이전 장: 11 ISP 튜닝 (ISP Tuning)](../11_ISP_Tuning/README.md) | [목차](../README.md) | [다음 장: 13 임베디드 배포 (Embedded Deployment) →](../13_Embedded_Deployment/README.md)
