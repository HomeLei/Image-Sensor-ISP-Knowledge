# Image Sensor & ISP Knowledge

**English** | [简体中文](README.zh-CN.md) | [한국어](README.ko-KR.md)

📖 **Online documentation:** [https://homelei.github.io/Image-Sensor-ISP-Knowledge/](https://homelei.github.io/Image-Sensor-ISP-Knowledge/)

An open knowledge base about **image sensors** and **image signal processing (ISP)**. It starts at lens optics and goes through sensor timing, noise, interfaces, the ISP pipeline, 3A, HDR, image quality, tuning, AI ISP and embedded deployment. A sensor bring-up case study at the end ties it all together.

## Who is this for

- Embedded, driver and algorithm engineers who are new to camera / ISP work
- Engineers doing sensor bring-up or image quality tuning
- Students and hobbyists who want a structured view of the imaging chain

## Contents

1. [01 Optics](docs/en/01_Optics/README.md)
2. [02 Image Sensor](docs/en/02_Image_Sensor/README.md)
3. [03 Sensor Timing](docs/en/03_Sensor_Timing/README.md)
4. [04 Sensor Noise](docs/en/04_Sensor_Noise/README.md)
5. [05 Sensor Interface](docs/en/05_Sensor_Interface/README.md)
6. [06 Image Format](docs/en/06_Image_Format/README.md)
7. [07 ISP Pipeline](docs/en/07_ISP_Pipeline/README.md)
8. [08 3A Algorithms](docs/en/08_3A_Algorithms/README.md)
9. [09 HDR (High Dynamic Range)](docs/en/09_HDR/README.md)
10. [10 Image Quality](docs/en/10_Image_Quality/README.md)
11. [11 ISP Tuning](docs/en/11_ISP_Tuning/README.md)
12. [12 AI ISP](docs/en/12_AI_ISP/README.md)
13. [13 Embedded Deployment](docs/en/13_Embedded_Deployment/README.md)
14. [14 Sensor Case Study](docs/en/14_Sensor_Case_Study/README.md)

## Repository layout

```text
Image-Sensor-ISP-Knowledge/
├── README.md              English home
├── README.zh-CN.md        Chinese home
├── README.ko-KR.md        Korean home
├── docs/
│   ├── zh-CN/             Simplified Chinese docs (chapters 01-14)
│   ├── en/                English docs
│   └── ko-KR/             Korean docs
├── assets/                Images shared by all three languages
├── examples/              Code shared by all three languages
└── references/            Public reference material
```

## Suggested learning path

1. **Basics**: 01 Optics → 02 Image Sensor → 06 Image Format
2. **Sensor drivers**: 03 Timing → 05 Interface → 14 Case Study
3. **ISP algorithms**: 04 Noise → 07 ISP Pipeline → 08 3A → 09 HDR
4. **Quality and engineering**: 10 Image Quality → 11 ISP Tuning → 12 AI ISP → 13 Embedded Deployment

## Quick start

```bash
pip install numpy
python examples/python/simple_isp_pipeline.py
```

The script runs a minimal ISP on synthetic Bayer RAW data: BLC → AWB → Demosaic → CCM → Gamma.

## Contributing

Issues and pull requests are welcome:

- Folder names are in English; document text is in each folder's language.
- When adding a chapter, create the same folder under `zh-CN`, `en` and `ko-KR`. If a translation is not ready yet, add a short placeholder.
- Put images in `assets/<chapter>/` and code in `examples/`. Both are shared by all languages.
