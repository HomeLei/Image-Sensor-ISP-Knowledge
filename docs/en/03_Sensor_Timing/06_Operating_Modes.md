**English** | [简体中文](../../zh-CN/03_Sensor_Timing/06_Operating_Modes.md) | [한국어](../../ko-KR/03_Sensor_Timing/06_Operating_Modes.md)

# 03.6 Operating Modes: Linear, Staggered HDR, Binning

A sensor "mode" is a complete set of clock, window, readout and timing settings. Changing the mode can change the meaning of HTS, VTS and the exposure registers. This topic covers how timing differs between linear and staggered (line-interleaved) HDR modes, and what binning, skipping and cropping do to the formulas of 03.2–03.4.

## 1. Linear mode

Linear mode is the case used so far: one exposure per frame, one readout per row, and equations (3.3)–(3.14) apply directly. Each row is reset once and read once per frame (Figure 3-3).

## 2. Staggered (line-interleaved) HDR

**Idea.** The sensor reads every row twice (or three times) per frame, each time after a different integration time. In the model used in this section, the read pointers of the long and short exposures run through the array together, a fixed number of lines apart, so the long and short versions of each row are output close together in time. Real sensors may use other read orders and extra time slots. The ISP (or the sensor) merges them into one HDR frame ([09 HDR](../09_HDR/README.md)).

Vendor names for this scheme differ. Sony calls it **DOL HDR** (digital-overlap HDR) and describes it as capturing a short and a long exposure "in succession" [1]; other vendors use names such as "staggered HDR". These are vendor terms for line-interleaved multi-exposure readout; the internal implementation is not public in detail. **[Implementation details to verify per datasheet]**

![Figure 3-6. Staggered HDR timing](../../../assets/03_Sensor_Timing/fig3-6_staggered_hdr.svg)

*Figure 3-6. Two-exposure staggered HDR. The short-exposure read pointer follows the long-exposure read pointer by D lines; the short exposure must start (reset) after the long read of the same row. Drawn for timing model (b), two conversions per line period (see below).*

**Timing constraint (model).** The following limits hold only for this sampling model: (1) the long and the short sample of a row come from the same photodiode; (2) within one frame the long read of a row comes before its short read; (3) the short exposure of the row is reset after its long read; (4) $D$ is counted in the actual line periods of that exposure. The short exposure must then fit between the long read and the short read:

$$
T_\text{short} \le D \times T_\text{line} - T_\text{margin}
\tag{3.17}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $D$ | read-pointer offset between long and short exposure | lines |
| $T_\text{line}$ | line time of the HDR mode | s |
| $T_\text{margin}$ | sensor-specific margin (reset/read overhead) | s |

If, in addition, the long reset of the next frame may not come before the short read of this frame, the long exposure is limited to about $T_\text{frame} - D\,T_\text{line} - T_\text{margin}$. Sensors with extra time slots, another read order or their own register constraints (for example Sony's RHS/SHS settings) have different limits; Sony's public description of DOL HDR only says that the exposures are captured in succession [1]. Take the limits of a real mode from its datasheet. **[To verify per datasheet]**

The ratio of the two linear responses is

$$
R = \frac{T_\text{long}\,G_\text{long}}{T_\text{short}\,G_\text{short}}
\tag{3.18}
$$

$R$ is the factor the merge uses to bring both exposures to one scale. It is not by itself the gain in dynamic range: scaling the short exposure digitally by 0.5 doubles $R$ without collecting more light or raising the saturation point. An ideal estimate of the range extension is

$$
\Delta \mathrm{DR} \approx 20 \log_{10} \frac{T_\text{long}}{T_\text{short}}\ \text{dB}
$$

and it holds only if both exposures have the same input-referred saturation charge (same analogue and conversion gain), the noise floor of the merged image is set by the long exposure, and the two exposures overlap in a range the merge can use. Different analogue or conversion gains change saturation and read noise; that case needs a noise model ([09 HDR](../09_HDR/README.md)).

**Consequences for timing.**

| Item | Linear | 2-exposure staggered HDR |
|---|---|---|
| Rows read per frame | $H$ | exactly $2H$ reads, spread over about $H + D$ line periods |
| Output data per frame | $W \times H \times \text{bpp}$ | about 2× (two exposures, possibly with different virtual channels or data types) |
| Maximum frame rate at the same clocks | $f_\text{pix}/(\mathrm{HTS}\cdot\mathrm{VTS})$ | depends on the timing model below: about ½ (⅓ for three exposures) in case (a); limited by ADC throughput and by the link carrying about 2× the data in case (b) **[To verify per datasheet]** |
| Long exposure maximum | $\mathrm{VTS} - N_\text{margin}$ | in the model above, reduced by the short-exposure offset to roughly $\mathrm{VTS} - D - N_\text{margin}$ **[To verify per datasheet]**. VTS itself must be at least about $H + D$ + blanking |
| Short exposure maximum | – | (3.17) |
| Motion artifacts | rolling shear only | the long and short reads of a row are $D \cdot T_\text{line}$ apart; the centres of the two integrations are about $T_\text{long}/2 + D \cdot T_\text{line} - T_\text{short}/2$ apart, dominated by $T_\text{long}$; moving objects can show ghosting after merge |
| Flicker | banding if $T_\text{exp}$ is not a multiple of the light period | the short exposure is usually much shorter than 10 ms, so it can flicker even when the long exposure is flicker-safe (03.7) |

**Line period in HDR mode.** Write $T_\text{line,HDR}$ for the time between two successive rows of the same exposure. Two timing models occur, and which one a sensor uses is sensor specific **[To verify per datasheet]**:

- **(a) One conversion per line period.** The long and short reads share the ADC, so $T_\text{line,HDR} \approx 2\,T_\text{line}$ and the frame rate is about half of the linear mode (about a third with three exposures). This is the usual result when the linear mode already runs at the limit of the column ADCs or of the link.
- **(b) Two conversions per line period.** $T_\text{line,HDR} = T_\text{line}$, as drawn in Figure 3-6, and the frame time is about $(H + D + \text{blanking}) \times T_\text{line}$. The frame rate does not halve, but the sensor needs the extra ADC throughput and the link must carry about twice the data (03.3).

Each frame needs $2H$ row conversions and about twice the output data in both models. A linear mode that runs well below its maximum frame rate (for example a sensor capable of 120 fps used at 30 fps) can usually keep its frame rate in HDR.

**Choosing D (model above).** A larger $D$ allows a longer short exposure (3.17), but raises the minimum VTS (at least $H + D$ + blanking) and lowers the long-exposure maximum ($\mathrm{VTS} - D - N_\text{margin}$).

**Output separation.** The receiver must tell long and short lines apart. Depending on the sensor this is done with CSI-2 virtual channels, different data types, or line identifiers in the data. **[Method to verify per datasheet]** The Linux driver and receiver must be configured to match; see [05 Sensor Interface](../05_Sensor_Interface/README.md).

**Example (theory, model (b)).** In a staggered mode with $T_\text{line,HDR} = T_\text{line} = 14.81$ µs (the linear 4K30 line time) and $D = 64$ lines, (3.17) gives $T_\text{short} \le 0.948$ ms minus the margin. With $T_\text{long} = 30$ ms (≈2025 lines) and equal gain, $R \approx 32$; under the ideal conditions stated after (3.18) that is about 30 dB extra range. These numbers are illustrative, not settings of any sensor.

Other HDR methods (single-exposure DCG, split-pixel, multi-frame) are compared in [09 HDR](../09_HDR/README.md).

## 3. Binning, skipping and cropping

| Operation | What happens | Effect on timing formulas |
|---|---|---|
| Analogue crop (window) | Fewer rows and columns read | $H$ and $W$ in (3.3)/(3.4) shrink; minimum VTS drops, so FPS can rise at the same HTS |
| Skipping (subsampling) | Rows/columns skipped during readout | Fewer rows per frame; line time can stay the same; aliasing increases |
| Binning (charge or analogue/digital averaging) | 2×2 pixels combined | Fewer output rows and columns; some sensors change the line length or count lines in binned units |

The imx219 driver is a public example of the last point. In 2×2 analogue binning modes it uses a longer minimum line length (3560 instead of 3448; the driver comment says "the ADC operates on two lines together"), writes frame length and exposure divided by 2, moves exposure and VBLANK in steps of 2, and reports a doubled pixel rate (`rate_factor`) [2]. Its blanking controls refer to the output format size, so the frame interval follows from the output size, not from the analogue crop of the kernel guide [3] (03.2 §1: 16.65 ms instead of 41.88 ms in the 1640×1232 mode). Without these conversions, exposure would be twice the expected value and the computed FPS would be wrong.

**Rule.** Equations (3.3)–(3.14) hold in every mode only if $f_\text{pix}$, HTS, VTS, $W$, $H$ and exposure are all expressed in the same units and size convention the mode and driver actually use. Check this for each mode, not once per sensor.

## 4. Mode switching

- Changing resolution, binning or HDR mode usually requires stopping the stream, because PLL, window and output format change. Some sensors support seamless switching of a subset of settings. **[Sensor specific]**
- After a mode change, exposure and VBLANK ranges change. Drivers update the control ranges (03.8); user space must read them again.
- Keep the link frequency the same across modes where possible: the receiver D-PHY timing is configured from it (03.1).

## 5. Debugging

| Symptom | Likely cause |
|---|---|
| HDR frame rate is half of the linear mode | Common when the linear mode already runs at the ADC or link limit (one conversion per line period, model (a)); not a general rule |
| Short exposure cannot be set higher than a small value | Limit (3.17) from the read-pointer offset |
| Only long lines received; short lines dropped | Receiver not configured for the second virtual channel / data type |
| Exposure doubles after switching to a binned mode | Binning factor not applied in the driver |
| Moving objects show coloured edges in HDR merge | Long/short time offset; motion compensation needed in the merge |

## References

1. Sony Semiconductor Solutions, *Security camera image sensor technology* (section "DOL HDR", digital-overlap HDR): <https://www.sony-semicon.com/en/technology/security/index.html>
2. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux kernel documentation, *Using camera sensor drivers* (frame interval, analogue crop): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>

---

[← Previous: 03.5 Gain, Group Hold and Frame Delay](05_Gain_and_Control_Latency.md) | [03 Sensor Timing](README.md) | [Next: 03.7 Flicker and Multi-Sensor Sync →](07_Flicker_and_Sync.md)
