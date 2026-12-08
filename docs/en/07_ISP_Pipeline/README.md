**English** | [简体中文](../../zh-CN/07_ISP_Pipeline/README.md) | [한국어](../../ko-KR/07_ISP_Pipeline/README.md)

# 07 ISP Pipeline

The ISP (image signal processor) turns sensor RAW data into an image that looks natural. Block names and order vary by vendor, but the main flow is much the same.

## 1. Typical flow

```mermaid
---
config:
  flowchart:
    nodeSpacing: 20
    rankSpacing: 25
    padding: 8
---
flowchart TB
    subgraph raw["RAW domain"]
        direction LR
        A["Sensor<br/>RAW"] --> B["BLC<br/>black level"] --> C["DPC<br/>defect pixels"] --> D["LSC<br/>lens shading"] --> E["RAW<br/>denoise"] --> F["AWB<br/>gains"] --> G["Demosaic"]
    end
    subgraph rgb["RGB / YUV domain"]
        direction LR
        H["CCM<br/>color correction"] --> I["Gamma /<br/>tone mapping"] --> J["RGB<br/>to YUV"] --> K["YUV<br/>denoise"] --> L["Sharpening"] --> M["Color enhance /<br/>scaling"] --> N["YUV<br/>output"]
    end
    raw --> rgb
```

## 2. Blocks

| Block | Purpose | Notes |
|---|---|---|
| BLC | Subtract black level (for example 64 at 10 bit) | Must come first, or every gain step after it is wrong |
| DPC | Detect and replace defect pixels | Static defect table plus dynamic detection |
| LSC | Correct vignetting and color shading | Grid gain tables calibrated per color temperature |
| RAW NR | Denoise in RAW | Most accurate noise model, best results |
| AWB gain | Multiply R and B by gains | Gains come from the AWB algorithm |
| Demosaic | Interpolate RGB from the single-channel Bayer | Edge-directed interpolation avoids zipper and false color |
| CCM | 3×3 matrix from sensor RGB to sRGB | Interpolated by color temperature |
| Gamma / TM | Nonlinear mapping for display and the eye | Global curve plus local tone mapping |
| CSC | RGB to YUV | BT.601 / 709 coefficients |
| YUV NR | Separate luma and chroma denoising | Chroma can be denoised harder |
| Sharpen | Boost edges and detail | Too much gives halos and amplified noise |
| CE / scaler | Saturation, hue, output scaling | Per output stream |

## 3. Statistics

The ISP also outputs **3A statistics** along the pipeline:

- **AE stats**: per-block luma means, histograms
- **AWB stats**: per-block R/G and B/G means
- **AF stats**: per-block high-frequency energy (contrast)

3A software reads them, computes new exposure, gain, white balance gains and focus position, and writes them back, closing the loop.

## 4. Design considerations

- **Bit width**: the RAW front end is usually 12-16 bit; after gamma it can drop to 8-10 bit.
- **Line buffers**: hardware ISPs stream line by line. Larger filter windows need more line buffers, which cost area.
- **Ordering**: for example, denoising before or after demosaic trades quality against cost.

## 5. Try it

See [examples/python/simple_isp_pipeline.py](../../../examples/python/simple_isp_pipeline.py): a few dozen lines of NumPy running BLC → AWB → Demosaic → CCM → Gamma.

---

[← Previous: 06 Image Format](../06_Image_Format/README.md) | [Contents](../README.md) | [Next: 08 3A Algorithms →](../08_3A_Algorithms/README.md)
