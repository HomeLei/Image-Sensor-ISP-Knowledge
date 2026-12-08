**English** | [简体中文](../../zh-CN/12_AI_ISP/README.md) | [한국어](../../ko-KR/12_AI_ISP/README.md)

# 12 AI ISP

Deep learning is replacing or enhancing parts of the traditional ISP. This chapter covers the main directions and what matters when shipping them.

## 1. Main directions

| Direction | Notes | Examples / datasets |
|---|---|---|
| AI denoising | CNN denoising in RAW or YUV | DnCNN, SIDD dataset |
| Low-light enhancement | Recover images from very dark RAW | Learning to See in the Dark (SID) |
| AI demosaicking | Joint demosaic and denoise | Deep Joint Demosaicking and Denoising |
| End-to-end ISP | One network does RAW → RGB | PyNET, Zurich RAW to RGB dataset |
| Super-resolution | Single or multi-frame upscaling | ESRGAN, handheld multi-frame SR |
| AI 3A | Networks estimate illuminant, exposure, focus | Color constancy networks |
| Style / enhancement | Learn a retoucher's style | MIT-Adobe FiveK dataset |

## 2. Two deployment architectures

- **Hybrid (mainstream)**: keep the traditional ISP and move only the blocks that gain the most (denoising, HDR fusion, SR) to the NPU. Controllable, tunable, lower power.
- **End-to-end**: one network replaces the whole pipeline. Higher ceiling, but hard to explain, hard to tune, and compute hungry.

## 3. Data and training

- **Paired data**: low/high quality pairs, such as short + long exposure, or high ISO + averaged low ISO frames.
- **Synthetic data**: add noise to clean RAW with a noise model (see [04 Sensor Noise](../04_Sensor_Noise/README.md)). Cheaper to collect, but must match the real sensor noise.
- **Sensor dependence**: models are usually tied to a specific sensor and module; a new sensor needs new noise calibration or fine-tuning.

## 4. Challenges

- **Compute and power**: real-time 4K30 needs efficient networks (lightweight convolutions, tiling).
- **Quantization**: going from FP32 to INT8 / INT16 can hurt quality; use quantization-aware training.
- **Hallucination**: generative networks can invent detail that is not there. Be careful in automotive, medical and security uses.
- **Temporal stability**: frame-by-frame video processing flickers; use temporal information.

## Further reading

- Chen et al., *Learning to See in the Dark*, CVPR 2018
- Ignatov et al., *Replacing Mobile Camera ISP with a Single Deep Learning Model*, 2020

---

[← Previous: 11 ISP Tuning](../11_ISP_Tuning/README.md) | [Contents](../README.md) | [Next: 13 Embedded Deployment →](../13_Embedded_Deployment/README.md)
