[English](../../en/06_Image_Format/README.md) | [简体中文](../../zh-CN/06_Image_Format/README.md) | **한국어**

# 06 이미지 포맷 (Image Format)

센서가 출력하는 RAW, ISP 가 출력하는 YUV / RGB, 최종 인코딩된 JPEG / HEIF 까지, 데이터가 메모리에 어떻게 배치되는지 아는 것이 디버깅의 기본입니다.

## 1. RAW 포맷

- **Bayer 배열**: RGGB, GRBG, GBRG, BGGR 이며 왼쪽 위 2×2 픽셀로 결정됩니다. 미러 / 플립을 하면 배열이 바뀌므로 ISP 설정도 함께 바꿔야 합니다.
- **비트 수**: RAW8 / RAW10 / RAW12 / RAW14 / RAW16
- **MIPI 패킹(Packed)**: RAW10 은 4픽셀을 5바이트에 담습니다. 앞의 4바이트는 각 픽셀의 상위 8비트, 5번째 바이트는 4픽셀의 하위 2비트입니다.
- **언패킹(Unpacked)**: 픽셀당 16 bit 로 처리하기 쉽지만 대역폭을 낭비합니다.

```text
RAW10 Packed:  [P0 상위8][P1 상위8][P2 상위8][P3 상위8][P3하위2|P2하위2|P1하위2|P0하위2]
```

## 2. YUV 포맷

| 포맷 | 샘플링 | 메모리 배치 |
|---|---|---|
| YUV444 | 모든 픽셀에 Y, U, V | 평면 또는 인터리브 |
| YUYV / UYVY | 4:2:2 | 패킹 인터리브: Y0 U0 Y1 V0 |
| NV16 | 4:2:2 | Y 평면 + UV 인터리브 평면 |
| I420 / YV12 | 4:2:0 | Y, U, V 세 평면 |
| NV12 / NV21 | 4:2:0 | Y 평면 + UV(또는 VU) 인터리브 평면, 가장 많이 씀 |

NV12 한 프레임 크기는 $W \times H \times 1.5$ 바이트입니다. 하드웨어는 보통 **Stride(행 간격)** 를 16 / 64 / 128 바이트로 정렬하도록 요구합니다.

## 3. 색 공간과 범위

- **BT.601**: SD, **BT.709**: HD, **BT.2020**: UHD / HDR
- RGB → YUV 변환 계수는 표준마다 다르며, 인코딩과 디코딩 양쪽이 같아야 색이 틀어지지 않습니다.
- **Full Range(0~255) 와 Limited Range(Y: 16~235, UV: 16~240)**: 잘못 쓰면 화면이 뿌옇거나 과포화됩니다.
- **sRGB 감마**: 디스플레이의 전달 함수이며, ISP 의 감마 모듈은 이 곡선에 맞는 데이터를 출력해야 합니다.

## 4. 저장 및 교환 포맷

- **JPEG**: 8 bit, 가장 범용적
- **HEIF / HEIC**: 압축 효율이 더 높고 10 bit 지원
- **DNG**: 공개 RAW 컨테이너, 블랙 레벨, 화이트 레벨, CCM 등 메타데이터를 저장해 후처리에 편리
- **PNG / TIFF**: 무손실, 알고리즘 디버깅과 중간 결과 저장에 적합

## 5. 디버깅 팁

- RAW 를 저장할 때 너비, 높이, 비트 수, Bayer 배열, 블랙 레벨을 함께 기록해야 나중에 해석할 수 있습니다.
- Python + NumPy 로 RAW 를 빠르게 읽고 시각화할 수 있습니다([examples](../../../examples/README.md) 참고).

---

[← 이전 장: 05 센서 인터페이스 (Sensor Interface)](../05_Sensor_Interface/README.md) | [목차](../README.md) | [다음 장: 07 ISP 파이프라인 (ISP Pipeline) →](../07_ISP_Pipeline/README.md)
