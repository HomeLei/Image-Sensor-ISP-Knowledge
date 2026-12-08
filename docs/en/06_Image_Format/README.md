**English** | [简体中文](../../zh-CN/06_Image_Format/README.md) | [한국어](../../ko-KR/06_Image_Format/README.md)

# 06 Image Format

From sensor RAW, to ISP YUV / RGB output, to JPEG / HEIF: knowing how data is laid out in memory is basic debugging knowledge.

## 1. RAW formats

- **Bayer order**: RGGB, GRBG, GBRG or BGGR, set by the top-left 2×2 block. Mirror and flip change it, so the ISP settings must change too.
- **Bit depth**: RAW8 / RAW10 / RAW12 / RAW14 / RAW16.
- **MIPI packed**: RAW10 stores 4 pixels in 5 bytes: four bytes of upper 8 bits, then one byte holding the four 2-bit remainders.
- **Unpacked**: 16 bits per pixel; easy to process but wastes bandwidth.

```text
RAW10 packed:  [P0 hi8][P1 hi8][P2 hi8][P3 hi8][P3lo2|P2lo2|P1lo2|P0lo2]
```

## 2. YUV formats

| Format | Sampling | Layout |
|---|---|---|
| YUV444 | Y, U, V for every pixel | Planar or interleaved |
| YUYV / UYVY | 4:2:2 | Packed: Y0 U0 Y1 V0 |
| NV16 | 4:2:2 | Y plane + interleaved UV plane |
| I420 / YV12 | 4:2:0 | Separate Y, U and V planes |
| NV12 / NV21 | 4:2:0 | Y plane + interleaved UV (or VU) plane; the most common |

One NV12 frame is $W \times H \times 1.5$ bytes. Hardware often requires the **stride** to be aligned to 16, 64 or 128 bytes.

## 3. Color space and range

- **BT.601**: SD; **BT.709**: HD; **BT.2020**: UHD / HDR.
- RGB-to-YUV coefficients differ by standard. Encoder and decoder must agree or colors shift.
- **Full range (0-255) vs limited range (Y 16-235, UV 16-240)**: mixing them up gives a washed-out or oversaturated image.
- **sRGB gamma**: the display transfer function; the ISP gamma block targets it.

## 4. Storage and exchange formats

- **JPEG**: 8 bit, universal.
- **HEIF / HEIC**: better compression, supports 10 bit.
- **DNG**: open RAW container; stores black level, white level, CCM and other metadata for later processing.
- **PNG / TIFF**: lossless; good for algorithm debugging and intermediate results.

## 5. Debugging tips

- When saving RAW, also record width, height, bit depth, Bayer order and black level, or the file is hard to read later.
- Python + NumPy is enough to load and view RAW quickly (see [examples](../../../examples/README.md)).

---

[← Previous: 05 Sensor Interface](../05_Sensor_Interface/README.md) | [Contents](../README.md) | [Next: 07 ISP Pipeline →](../07_ISP_Pipeline/README.md)
