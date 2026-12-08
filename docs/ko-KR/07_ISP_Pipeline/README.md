[English](../../en/07_ISP_Pipeline/README.md) | [简体中文](../../zh-CN/07_ISP_Pipeline/README.md) | **한국어**

# 07 ISP 파이프라인 (ISP Pipeline)

ISP(Image Signal Processor)는 센서가 출력한 RAW 데이터를 사람 눈에 자연스러운 영상으로 바꿉니다. 제조사마다 모듈 이름과 순서가 조금씩 다르지만 큰 흐름은 같습니다.

## 1. 일반적인 흐름

```mermaid
---
config:
  flowchart:
    nodeSpacing: 20
    rankSpacing: 25
    padding: 8
---
flowchart TB
    subgraph raw["RAW 영역"]
        direction LR
        A["Sensor<br/>RAW"] --> B["BLC<br/>블랙 레벨 보정"] --> C["DPC<br/>불량 화소 보정"] --> D["LSC<br/>렌즈 쉐이딩 보정"] --> E["RAW<br/>노이즈 제거"] --> F["AWB<br/>게인"] --> G["Demosaic<br/>디모자이크"]
    end
    subgraph rgb["RGB / YUV 영역"]
        direction LR
        H["CCM<br/>색 보정"] --> I["Gamma /<br/>톤 매핑"] --> J["RGB<br/>to YUV"] --> K["YUV<br/>노이즈 제거"] --> L["샤프닝"] --> M["색 강조 /<br/>스케일링"] --> N["YUV<br/>출력"]
    end
    raw --> rgb
```

## 2. 모듈 설명

| 모듈 | 역할 | 핵심 |
|---|---|---|
| BLC | 블랙 레벨 제거 (예: 10 bit 에서 64) | 가장 먼저 해야 하며, 그렇지 않으면 이후 곱셈 연산이 모두 틀어짐 |
| DPC | 불량 화소 검출 및 대체 | 정적 불량 화소 표 + 동적 검출 |
| LSC | 비네팅과 색 쉐이딩 보정 | 색온도별로 격자 게인 표를 캘리브레이션 |
| RAW NR | RAW 영역 노이즈 제거 | 노이즈 모델이 가장 정확해 효과가 좋음 |
| AWB Gain | R, B 채널에 게인 곱하기 | 게인은 AWB 알고리즘이 계산 |
| Demosaic | 단일 채널 Bayer 에서 RGB 보간 | 에지 방향 적응형 보간으로 지퍼 현상과 위색 방지 |
| CCM | 3×3 행렬로 센서 RGB 를 sRGB 로 변환 | 색온도에 따라 보간 |
| Gamma / TM | 디스플레이와 사람 눈에 맞춘 비선형 변환 | 전역 곡선 + 지역 톤 매핑 |
| CSC | RGB → YUV | BT.601 / 709 계수 |
| YUV NR | 휘도, 색차 분리 노이즈 제거 | 색차는 더 강하게 가능 |
| Sharpen | 에지와 디테일 강조 | 너무 강하면 헤일로와 노이즈 증폭 |
| CE / Scaler | 채도, 색조 조정, 출력 스케일링 | 출력 스트림별 설정 |

## 3. 통계 모듈

ISP 하드웨어는 파이프라인 중간에서 **3A 통계** 도 출력합니다.

- **AE 통계**: 블록별 휘도 평균, 히스토그램
- **AWB 통계**: 블록별 R/G, B/G 평균
- **AF 통계**: 블록별 고주파 에너지(대비)

3A 소프트웨어가 이 통계를 읽어 노출, 게인, 화이트 밸런스 게인, 포커스 위치를 계산하고 다시 써 넣어 폐루프를 만듭니다.

## 4. 설계 시 고려 사항

- **비트 폭**: RAW 영역 앞단은 보통 12~16 bit, 감마 이후에는 8~10 bit 로 줄일 수 있습니다.
- **라인 버퍼**: 하드웨어 ISP 는 행 단위로 처리하므로 필터 창이 클수록 라인 버퍼가 많이 필요하고 면적과 비용이 늘어납니다.
- **순서 선택**: 예를 들어 노이즈 제거를 디모자이크 앞에 둘지 뒤에 둘지에 따라 품질과 비용이 달라집니다.

## 5. 직접 해 보기

[examples/python/simple_isp_pipeline.py](../../../examples/python/simple_isp_pipeline.py) 를 참고하세요. 수십 줄의 NumPy 코드로 BLC → AWB → Demosaic → CCM → Gamma 를 실행합니다.

---

[← 이전 장: 06 이미지 포맷 (Image Format)](../06_Image_Format/README.md) | [목차](../README.md) | [다음 장: 08 3A 알고리즘 (3A Algorithms) →](../08_3A_Algorithms/README.md)
