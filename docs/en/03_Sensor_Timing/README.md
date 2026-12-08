**English** | [简体中文](../../zh-CN/03_Sensor_Timing/README.md) | [한국어](../../ko-KR/03_Sensor_Timing/README.md)

# 03 Sensor Timing

Writing a sensor driver or setting a frame rate means working with HTS, VTS and exposure lines.

## 1. Rolling vs global shutter

- **Rolling shutter**: each row starts exposure and is read out in turn. Simple and low noise, but moving objects skew ("jello effect").
- **Global shutter**: all pixels expose at the same time. Good for fast motion and machine vision, but pixels are more complex, noisier and more expensive.

## 2. Frame structure

```text
|<------------- HTS (line length) ------------->|
+---------------------------+------------------+  ---
|     Active pixels         | Horizontal blank |   ^
|     (active width)        |     (HBlank)     |   |
+---------------------------+------------------+  VTS (frame length)
|            Vertical blank (VBlank)            |   |
+----------------------------------------------+  ---
```

- **HTS / line length**: pixel clocks per line (active + horizontal blanking).
- **VTS / frame length**: lines per frame (active + vertical blanking).
- **Line time**: $T_{\text{line}} = \dfrac{\mathrm{HTS}}{f_{\text{pclk}}}$

## 3. Frame rate

$$
\mathrm{FPS} = \frac{f_{\text{pclk}}}{\mathrm{HTS} \times \mathrm{VTS}}
$$

Example: $f_{\text{pclk}} = 74.25\,\text{MHz}$, HTS = 2200, VTS = 1125 gives 30 fps.

**Lowering the frame rate**: keep HTS and increase VTS (longer vertical blanking). Line time stays the same, so exposure precision is unaffected.

## 4. Exposure control

- Exposure is usually set in lines: $T_{\text{exp}} = N_{\text{lines}} \times T_{\text{line}}$.
- The maximum exposure is usually VTS minus a fixed margin (see the datasheet).
- Longer exposure needs a larger VTS, which lowers the frame rate.
- Registers usually have **group hold / double buffering** so exposure and gain take effect on the same frame and the image does not flicker.

## 5. Anti-flicker

- Under 50 Hz mains, lights flicker at 100 Hz; exposure in multiples of 10 ms avoids banding.
- Under 60 Hz mains, use multiples of 8.33 ms.
- The AE algorithm enforces this (see [08 3A Algorithms](../08_3A_Algorithms/README.md)).

## 6. Multi-sensor sync

- **Master / slave mode**: a master sensor or an external FSIN / XVS signal triggers all sensors so they expose together, for stereo or panorama stitching.
- Automotive multi-camera systems also carry sync over the SerDes link.

## Further reading

- The "Frame Timing" and "Exposure Control" sections of sensor datasheets

---

[← Previous: 02 Image Sensor](../02_Image_Sensor/README.md) | [Contents](../README.md) | [Next: 04 Sensor Noise →](../04_Sensor_Noise/README.md)
