**English** | [简体中文](../../zh-CN/03_Sensor_Timing/02_Line_and_Frame_Timing.md) | [한국어](../../ko-KR/03_Sensor_Timing/02_Line_and_Frame_Timing.md)

# 03.2 Line and Frame Timing

Every rolling-shutter sensor contains a **timing generator**: a horizontal counter that counts pixel periods up to the line length, and a vertical counter that counts lines up to the frame length. Readout, reset (start of exposure) and the output packets are all scheduled from these two counters. HTS, VTS, HMAX, VMAX, line length and frame length are different names for the end values of these counters.

## 1. Definitions

$$
\mathrm{HTS} = W + \mathrm{HBLANK}
\tag{3.3}
$$

$$
\mathrm{VTS} = H + \mathrm{VBLANK}
\tag{3.4}
$$

| Symbol | Meaning | Unit | Condition |
|---|---|---|---|
| $W$ | active width that the blanking is referenced to | pixels | analogue crop in the kernel guide; output size in some drivers (see the note below) |
| $H$ | active height that the blanking is referenced to | lines | as for $W$ |
| $\mathrm{HTS}$ | line length: total pixel periods per line | pixel periods of $f_\text{pix}$ | only meaningful together with the clock it counts |
| $\mathrm{HBLANK}$ | horizontal blanking | pixel periods of $f_\text{pix}$ | has a sensor-specific minimum |
| $\mathrm{VTS}$ | frame length: total lines per frame | lines | has a minimum set by $H$ plus overhead |
| $\mathrm{VBLANK}$ | vertical blanking | lines | the usual knob for frame rate |

Linux uses exactly this split: `V4L2_CID_HBLANK` is in pixels, `V4L2_CID_VBLANK` is in lines, and in the `V4L2_CID_VBLANK` description "every line has length of the image width plus horizontal blanking at the pixel rate defined by `V4L2_CID_PIXEL_RATE` control in the same sub-device" [1].

> **Which width and height?** The Linux camera-sensor guide defines the frame interval with the **analogue crop** size plus blanking [6]. Some mainline drivers reference the blanking controls to the **output format** size instead and scale the reported pixel rate to match. In 2×2 analogue-binning modes the imx219 driver writes `LINE_LENGTH = format width + HBLANK` and `FRM_LENGTH = (format height + VBLANK) / 2`, and doubles `PIXEL_RATE` [3]; the ov5640 driver also computes HBLANK from the output width [5]. Example (imx219 1640×1232 binned mode, driver defaults, theory): HBLANK 1920, VBLANK 474, `PIXEL_RATE` 364.8 Mpixel/s. With the output size, $(1640+1920)(1232+474)/364.8\,\text{M} = 16.65$ ms, which matches the registers (line length 3560 at 182.4 MHz × 853 lines). With the analogue crop 3280×2464 the same formula gives 41.88 ms, 2.52 times too long; the ratio is not the binning factor because the blanking is not scaled. Use the size that the driver's blanking is referenced to, and confirm with a measured frame rate (03.9).

> **Control domain and physical timing.** In such a mode the pair `PIXEL_RATE` and HTS is a control-domain description: it makes the V4L2 controls count correctly and gives the right frame time, but $\mathrm{HTS}/f_\text{pix}$ (3560 / 364.8 MHz = 9.76 µs here) is not the physical line period. The registers give 3560 / 182.4 MHz = 19.52 µs per line period, and the driver comment says the ADC "operates on two lines together" [3]. Frame time and frame-average data rate can be computed from the control-domain values; per-line timing and link rates need the physical timing of the mode (03.3, clock basis in the calculator).

![Figure 3-2. Horizontal and vertical timing](../../../assets/03_Sensor_Timing/fig3-2_hv_timing.svg)

*Figure 3-2. One frame laid out as HTS × VTS. LV and FV show when line and frame data are valid on a parallel interface; on CSI-2 the frame and line boundaries are marked by short packets (FS/FE, optional LS/LE) and the active data by long packets.*

## 2. Names used by different vendors

The concepts are the same; the register names and the clock they are counted in are not. The table uses only public Linux driver source; register addresses are quoted from the drivers and are given to show naming, not as a configuration.

| Naming | Where it appears | Line length | Frame length | How the driver relates it to blanking |
|---|---|---|---|---|
| CCS / SMIA style | MIPI CCS [2]; imx219 driver [3] | `line_length_pck`; imx219 `LINE_LENGTH_A` (0x0162) | `frame_length_lines`; imx219 `FRM_LENGTH_A` (0x0160) | `LINE_LENGTH = width + HBLANK`, `FRM_LENGTH = height + VBLANK` |
| HMAX / VMAX | Sony sensors; imx290 driver [4] | `HMAX` (0x301c, 16 bit) | `VMAX` (0x3018, 24 bit, max 0x3ffff) | `HMAX = width + HBLANK`, `VMAX = height + VBLANK`, with a fixed 148.5 Mpixel/s pixel rate |
| HTS / VTS | OmniVision sensors; ov5640 driver [5] | `TIMING_HTS` (0x380c) | `TIMING_VTS` (0x380e) | `hblank = htot - width`; `VTS = height + vblank` |

Things that differ between vendors and must be checked in the datasheet:

- **Which clock the line length counts.** The formulas in this chapter assume HTS is counted in periods of $f_\text{pix}$. A driver can always present the pair that way (imx290 does, with a constant pixel rate). Whether a datasheet defines its line-length register in that clock or in another one (for example the input clock, or a clock that changes with the readout mode) is sensor specific. **[To verify per datasheet]**
- **Minimum values and steps.** In the imx219 driver the minimum line length is 3448 (3560 with 2×2 analogue binning) with a step of 8, and the minimum vertical blanking is 32 lines [3]. The ov5640 driver uses a minimum vertical blanking of 24 and a maximum VTS of 3375, both marked "FIXME: not documented" [5].
- **Binning factors.** The imx219 driver divides the frame-length and exposure register values by 2 in 2×2 analogue binning mode and doubles the reported pixel rate [3]. The same HTS/VTS formulas hold only after this conversion, and only with the size convention described in §1.

## 3. What the counters do (hardware view)

1. The horizontal counter runs from 0 to HTS−1 at $f_\text{pix}$. During the first part of each line the column ADCs convert the selected row and the data are shifted out; the rest is horizontal blanking (ADC settling, row switching, overhead).
2. When the horizontal counter wraps, the vertical counter increments. Lines 0 to $H-1$ are read out; lines $H$ to VTS−1 are vertical blanking. Some sensors read optical-black (OB) rows or send embedded-data lines in or around this period; whether they appear on the output is sensor and mode dependent.
3. The **read pointer** follows the vertical counter. The **reset pointer** (start of exposure) runs the same sequence, but $N_\text{exp}$ lines ahead (03.4). This is why exposure is naturally counted in lines.
4. When the vertical counter reaches VTS, a new frame starts. Writing a larger VTS stretches vertical blanking without touching line time.

## 4. Choosing HBLANK versus VBLANK

| Change | Effect | When to use |
|---|---|---|
| Increase VBLANK (VTS) | Lower FPS. Line time, readout skew and exposure step unchanged. Longer maximum exposure | Normal way to lower frame rate or allow longer exposure |
| Increase HBLANK (HTS) | Lower FPS. Longer line time, more rolling-shutter skew, coarser exposure step. Longer gap between line packets and a lower line-average data rate (3.10); the bit rate on the lanes does not change | When the receiver, ISP input or an output FIFO cannot keep up with the line data, or a minimum line length is required |
| Decrease either | Higher FPS, until the minimum blanking or the link bandwidth is reached | High-frame-rate modes |

## 5. Debugging

- **Read back what the sensor actually uses.** Many sensors clamp HTS/VTS to their minimum, or extend VTS automatically when the exposure is too long (behaviour is sensor specific). Read the registers back after streaming starts.
- **Check width + HBLANK.** If the driver writes `width + HBLANK` but the datasheet counts line length in a different clock, frame rate will be off by a fixed ratio.
- **Check the active size used in (3.3).** Use the size the driver's blanking controls are referenced to: the analogue crop in the kernel guide [6], the output format size in drivers such as imx219 in binned modes (§1). In modes without binning or scaling the two are equal.

## References

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
3. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
4. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
5. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
6. Linux kernel documentation, *Using camera sensor drivers* (frame interval): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>

---

[← Previous: 03.1 Clock Tree](01_Clock_Tree.md) | [03 Sensor Timing](README.md) | [Next: 03.3 Frame Rate and Worked Examples →](03_Frame_Rate.md)
