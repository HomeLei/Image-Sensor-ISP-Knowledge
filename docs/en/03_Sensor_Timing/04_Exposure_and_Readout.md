**English** | [简体中文](../../zh-CN/03_Sensor_Timing/04_Exposure_and_Readout.md) | [한국어](../../ko-KR/03_Sensor_Timing/04_Exposure_and_Readout.md)

# 03.4 Exposure and Readout

## 1. How a rolling-shutter sensor exposes

A rolling-shutter sensor has no mechanical shutter. Exposure of a row starts when the row is **reset** and ends when it is **read**. The timing generator runs two row pointers driven by the same line counter (03.2): the reset pointer and, $N_\text{exp}$ lines later, the read pointer. Every row therefore integrates for the same time, but rows start one line time apart (Figure 3-3).

![Figure 3-3. Exposure and readout timing](../../../assets/03_Sensor_Timing/fig3-3_exposure_readout.svg)

*Figure 3-3. Exposure (shaded) and readout of two consecutive frames of a rolling-shutter sensor in linear mode.*

## 2. Exposure time

$$
T_\text{exp} = N_\text{coarse} \times T_\text{line} + \frac{N_\text{fine}}{f_\text{pix}}
\tag{3.11}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $N_\text{coarse}$ | coarse integration time | lines |
| $N_\text{fine}$ | fine integration time (if supported) | pixel periods of the clock that HTS counts (03.2) |
| $T_\text{line}$ | line time (3.5) | s |

MIPI CCS defines coarse and fine integration-time parameters (`coarse_integration_time` 0x0202, `fine_integration_time` 0x0200 in the Linux CCS register list) [1][5]. Many sensors expose only the coarse part, or have a fixed fine part. The exact formula, offsets and units are sensor specific.

**Upper limit.** A row's exposure ends when the row is read, and the next exposure of that row starts at its next reset. In a free-running sensor each row is read once per frame, so the reset for a frame cannot come before the readout of the previous frame of the same row. The exposure therefore has to fit in one frame period, minus a sensor-specific margin:

$$
N_\text{coarse,max} = \mathrm{VTS} - N_\text{margin}
\tag{3.12}
$$

CCS defines the margin as a sensor limit (`coarse_integration_time_max_margin`, 0x1006), and the Linux CCS driver sets the exposure maximum to analogue-crop height + VBLANK − that margin [5][6]. Public driver source shows how different the details are:

| Driver | Exposure register | Unit | Limits used by the driver |
|---|---|---|---|
| imx219 [2] | `EXPOSURE` (0x015a) | lines | min 4; max = frame length − 4 (`IMX219_EXPOSURE_OFFSET`). In 2×2 analogue binning the control is in output lines: max = frame length − 8, step 2, and the driver writes the value divided by 2 |
| imx290 [3] | `SHS1` (0x3020–0x3022, 24 bit, `CCI_REG24_LE`) | lines, **counted from the frame start** | the driver writes `VMAX − exposure − 1`; max = VMAX − 2 (`IMX290_EXPOSURE_OFFSET`) |
| ov5640 [4] | `AEC_PK_EXPOSURE` (0x3500–0x3502) | lines, written shifted left by 4 bits (`exposure <<= 4`) | three different rules in the driver: the V4L2 control range ends at height + VBLANK − 4; a manual exposure is written only if it is smaller than `AEC_PK_VTS` (0x350c) + the current VTS, otherwise the write is skipped (`ov5640_set_ctrl_exposure()`); the capture-exposure transfer at a mode switch extends VTS to exposure + 4 when the exposure exceeds VTS − 4 |

So "exposure = 1000" can mean 1000 lines of integration, or a shutter position that gives VMAX − 1001 lines, depending on the sensor. Always convert through the driver or the datasheet.

**Longer than one frame.** If $N_\text{coarse}$ exceeds (3.12), the sensor or driver clamps it, rejects or skips the write, or extends VTS so that the frame rate drops (the ov5640 row above shows all three behaviours in one driver, on different paths). Which one happens is sensor and driver specific. Linux drivers usually make the exposure range follow VBLANK, so user space increases VBLANK first (03.8).

**Quantization at short exposure.** Coarse exposure moves in steps of $T_\text{line}$. In the 4K30 example (03.3) $T_\text{line} = 14.81$ µs. A target of 125 µs (1/8000 s) is 8.44 lines, so the sensor can give 8 lines (118.5 µs, −5.2%) or 9 lines (133.3 µs, +6.7%). Neighbouring values differ by 12.5% in brightness. AE in bright scenes must hide these steps with fine integration (if available) or gain.

## 3. Readout skew and rolling-shutter distortion

Rows are read one line time apart, so the first and last active rows are captured at different moments:

$$
T_\text{readout} \approx H \times T_\text{line}
\tag{3.13}
$$

(3.13) counts $H$ line slots, the time the readout occupies. The time between the reads of the first and of the last active row is $(H-1)\,T_\text{line}$, which is zero for $H = 1$; the two differ by one line time, which matters only for small $H$. For an object moving horizontally at $v_x$ pixels per second, a vertical edge that spans $h$ rows is sheared by:

$$
\Delta x \approx v_x \times h \times T_\text{line}
\tag{3.14}
$$

For an edge that spans the full image height ($h \approx H$) this equals $v_x \times T_\text{readout}$.

**Example (theory).** 4K30 example: $T_\text{readout} = 2160 \times 14.81\ \mu\text{s} = 32.0$ ms. A vertical edge spanning the full height and moving at 1000 pixel/s is sheared by about 32 pixels from top to bottom; an edge spanning 540 rows by about 8 pixels. In the imx219 1080p example the readout is 20.4 ms, so a full-height edge at the same speed gives about 20 pixels.

Readout time is set by line time, not by exposure. A short exposure reduces motion blur but does not reduce rolling-shutter shear. Lower $T_\text{line}$ (smaller HTS or a higher pixel rate) or fewer rows reduce it.

## 4. Global shutter

![Figure 3-4. Rolling vs global shutter](../../../assets/03_Sensor_Timing/fig3-4_rolling_global_shutter.svg)

*Figure 3-4. Rolling shutter: each row starts one line time later. Global shutter: all rows integrate together, then charge is moved to in-pixel storage and read row by row.*

| Item | Rolling shutter | Global shutter |
|---|---|---|
| Exposure start | Row by row, $T_\text{line}$ apart | Same instant for all rows |
| Motion distortion | Shear and wobble (3.14) | None from readout (motion blur remains) |
| Pixel | Simpler (e.g. 4T) | Needs in-pixel storage; more transistors |
| Specific issues | Flicker banding (03.7) | Parasitic light sensitivity (PLS) of the storage node; usually higher noise or lower full well at the same pixel size |
| Readout | Row by row | Still row by row, after the global transfer |

Whether the next exposure can overlap the readout of the stored frame, and therefore the maximum frame rate at long exposure, depends on the global-shutter design. **[To verify per datasheet]**

## 5. Reproducible experiment: exposure linearity and offset

Purpose: confirm the exposure unit, step and offset of a sensor.

1. Fixed analog gain, uniform target (diffuser or integrating sphere), lens or light level set so the longest exposure stays below about 70% of saturation.
2. Sweep $N_\text{coarse}$ over its range (for example 16 values). Capture several frames per point.
3. For each point compute the mean of a central ROI per channel, minus the black level.
4. Fit mean = $a \cdot N_\text{coarse} + b$. A straight line only shows that the response is proportional to the control value; it does not show the unit, because a control counted in microseconds is just as linear. A non-zero intercept $b$ can be a fixed exposure offset (fine integration time, a hidden margin), but also a black-level residual or dark current, so it does not identify the offset on its own. A slope that changes with the mode can come from a different control scale (as in the imx219 binned mode), but also from charge summing or a different sensitivity in binning.
5. Determine the unit separately: change HTS (and so $T_\text{line}$) at a constant control value and check whether the signal scales with $T_\text{line}$ (unit: lines) or stays the same (unit: time); or use a pulsed light source with a known period as a time scale; or read the applied exposure from the registers or the embedded data.
6. Repeat at a second VTS. If the curve stops at a lower value, the maximum exposure follows VTS (3.12).

## 6. Debugging

| Symptom | Likely cause |
|---|---|
| Image brightness does not change with the exposure control | Value outside the range and clamped, or the write skipped (driver specific); exposure written in the wrong unit; register not latched (no group hold release) |
| Brighter when the exposure value decreases | Inverted shutter register (SHS-type: start position, not duration) |
| Brightness doubles in binning mode | Binning factor not applied to the exposure register |
| Frame rate drops when exposure increases | The 3A loop (libcamera, HAL) raises VBLANK to allow a longer exposure (03.9); or the sensor extends VTS automatically (sensor specific). in many Linux drivers the exposure control range ends at VTS − margin instead, so the value is limited rather than VTS extended [2][3]; the ov5640 manual path skips the write instead [4] |
| Banding at short exposure under room light | Exposure not a multiple of the light period (03.7) |

## References

1. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
2. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
4. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
5. Linux kernel source, CCS register list `drivers/media/i2c/ccs/ccs-regs.asc` (`fine_integration_time`, `coarse_integration_time`, `coarse_integration_time_max_margin`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-regs.asc>
6. Linux CCS driver `ccs-core.c` (`__ccs_update_exposure_limits()`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-core.c>

---

[← Previous: 03.3 Frame Rate and Worked Examples](03_Frame_Rate.md) | [03 Sensor Timing](README.md) | [Next: 03.5 Gain, Group Hold and Frame Delay →](05_Gain_and_Control_Latency.md)
