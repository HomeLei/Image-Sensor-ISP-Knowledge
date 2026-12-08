# 이미지 센서 & ISP 지식 저장소

[English](README.md) | [简体中文](README.zh-CN.md) | **한국어**

📖 **온라인 문서:** [https://homelei.github.io/Image-Sensor-ISP-Knowledge/ko-KR/](https://homelei.github.io/Image-Sensor-ISP-Knowledge/ko-KR/)

**이미지 센서(Image Sensor)** 와 **이미지 신호 처리(ISP)** 지식을 체계적으로 정리한 오픈 문서 저장소입니다. 렌즈 광학부터 센서 타이밍, 노이즈, 인터페이스, ISP 파이프라인, 3A, HDR, 화질 평가, 튜닝, AI ISP, 임베디드 배포까지 다루며, 마지막 장에서 센서 Bring-up 사례로 앞의 내용을 하나로 연결합니다.

## 대상 독자

- 카메라 / ISP 분야를 처음 접하는 임베디드, 드라이버, 알고리즘 엔지니어
- 센서 Bring-up 이나 화질 튜닝을 담당하는 엔지니어
- 영상 획득 체인을 체계적으로 공부하고 싶은 학생과 취미 개발자

## 목차

1. [01 광학 기초 (Optics)](docs/ko-KR/01_Optics/README.md)
2. [02 이미지 센서 (Image Sensor)](docs/ko-KR/02_Image_Sensor/README.md)
3. [03 센서 타이밍 (Sensor Timing)](docs/ko-KR/03_Sensor_Timing/README.md)
4. [04 센서 노이즈 (Sensor Noise)](docs/ko-KR/04_Sensor_Noise/README.md)
5. [05 센서 인터페이스 (Sensor Interface)](docs/ko-KR/05_Sensor_Interface/README.md)
6. [06 이미지 포맷 (Image Format)](docs/ko-KR/06_Image_Format/README.md)
7. [07 ISP 파이프라인 (ISP Pipeline)](docs/ko-KR/07_ISP_Pipeline/README.md)
8. [08 3A 알고리즘 (3A Algorithms)](docs/ko-KR/08_3A_Algorithms/README.md)
9. [09 HDR (High Dynamic Range)](docs/ko-KR/09_HDR/README.md)
10. [10 화질 평가 (Image Quality)](docs/ko-KR/10_Image_Quality/README.md)
11. [11 ISP 튜닝 (ISP Tuning)](docs/ko-KR/11_ISP_Tuning/README.md)
12. [12 AI ISP](docs/ko-KR/12_AI_ISP/README.md)
13. [13 임베디드 배포 (Embedded Deployment)](docs/ko-KR/13_Embedded_Deployment/README.md)
14. [14 센서 사례 실습 (Sensor Case Study)](docs/ko-KR/14_Sensor_Case_Study/README.md)

## 저장소 구조

```text
Image-Sensor-ISP-Knowledge/
├── README.md              영문 홈
├── README.zh-CN.md        중국어 홈
├── README.ko-KR.md        한국어 홈
├── docs/
│   ├── zh-CN/             중국어 간체 문서 (01 ~ 14장)
│   ├── en/                영문 문서
│   └── ko-KR/             한국어 문서
├── assets/                세 언어가 함께 쓰는 이미지
├── examples/              세 언어가 함께 쓰는 예제 코드
└── references/            공개 참고 자료
```

## 추천 학습 순서

1. **기초**: 01 광학 → 02 이미지 센서 → 06 이미지 포맷
2. **센서 드라이버**: 03 타이밍 → 05 인터페이스 → 14 사례
3. **ISP 알고리즘**: 04 노이즈 → 07 ISP 파이프라인 → 08 3A → 09 HDR
4. **화질과 엔지니어링**: 10 화질 평가 → 11 ISP 튜닝 → 12 AI ISP → 13 임베디드 배포

## 빠르게 실행해 보기

```bash
pip install numpy
python examples/python/simple_isp_pipeline.py
```

합성한 Bayer RAW 데이터로 가장 단순한 ISP 흐름(BLC → AWB → Demosaic → CCM → Gamma)을 실행합니다.

## 기여 방법

Issue 와 Pull Request 를 환영합니다.

- 폴더 이름은 영어로 통일하고, 문서 내용은 각 언어로 작성합니다.
- 새 장을 추가할 때는 `zh-CN`, `en`, `ko-KR` 세 폴더에 같은 이름의 폴더를 만듭니다. 번역이 아직 없으면 안내 문구만 먼저 넣어도 됩니다.
- 이미지는 `assets/<장 이름>/`, 코드는 `examples/` 에 두며 세 언어가 함께 사용합니다.
