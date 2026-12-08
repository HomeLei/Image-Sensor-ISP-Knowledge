**English** | [简体中文](../../zh-CN/09_HDR/README.md) | [한국어](../../ko-KR/09_HDR/README.md)

# 09 HDR (High Dynamic Range)

Real scenes can exceed 120 dB of dynamic range (backlit portraits, tunnel exits), while a single sensor exposure usually covers 60-75 dB. HDR keeps highlights from clipping and shadows from going black.

## 1. Dynamic range

$$
\mathrm{DR} = 20\log_{10}\left(\frac{\text{max signal}}{\text{noise floor}}\right)\ \text{dB}
$$

About 6.02 dB is one stop (EV).

## 2. Sensor-level HDR

| Method | Principle | Pros | Cons |
|---|---|---|---|
| Multi-frame | Several frames at different exposures | Simple | Ghosting on motion |
| DOL / staggered | Long and short exposures interleaved by line | Small time gap, less ghosting | Some motion artifacts remain |
| DCG (dual conversion gain) | Read one exposure at high and low conversion gain | No time gap, no ghosting | Limited extension |
| Split pixel | Large pixel for shadows, small pixel for highlights | Simultaneous; good for automotive | Complex process |
| LOFIC | In-pixel overflow capacitor holds extra charge | Extends full well in one exposure | Complex process |

## 3. Companding

Automotive sensors often compress 20-24 bit linear HDR to 12-16 bit with a **PWL (piecewise linear)** curve. The ISP decompands it back to linear.

## 4. Fusion

1. Scale each exposure by its exposure ratio to a common linear scale.
2. Weight by brightness: short exposure for highlights, long for shadows, smooth blend in between.
3. Motion detection: where long and short frames disagree, use one frame only to avoid ghosts.

## 5. Tone mapping

The fused linear HDR must be squeezed into 8-10 bit for display:

- **Global tone mapping**: one curve for the whole image (Reinhard, log). Simple but weak local contrast.
- **Local tone mapping**: adapts to local brightness (bilateral or guided filter based). Keeps detail, but watch for halos and an unnatural "HDR look".

## 6. Automotive: LED flicker

LED traffic lights and car lamps are PWM driven. A short exposure can miss the on phase, so the light appears off. Split pixel, LOFIC and other methods that keep a long enough exposure window address this: **LFM (LED flicker mitigation)**.

## Further reading

- Reinhard et al., *High Dynamic Range Imaging*
- Debevec & Malik, *Recovering High Dynamic Range Radiance Maps from Photographs*

---

[← Previous: 08 3A Algorithms](../08_3A_Algorithms/README.md) | [Contents](../README.md) | [Next: 10 Image Quality →](../10_Image_Quality/README.md)
