**English** | [简体中文](../../zh-CN/03_Sensor_Timing/09_Troubleshooting.md) | [한국어](../../ko-KR/03_Sensor_Timing/09_Troubleshooting.md)

# 03.9 Troubleshooting

Four problems account for most sensor-timing bring-up issues. Each section lists symptoms, causes in order of likelihood, and steps to confirm them. Equation numbers refer to this chapter.

## 1. Frame rate is wrong

**Symptoms.** Measured FPS differs from the computed value; FPS is off by a constant ratio (×2, ×0.5, 1.001…); FPS drops when exposure increases; FPS changes with the mode but not as expected; frame intervals jump between two values.

| Cause | How to confirm |
|---|---|
| Pixel rate from the wrong clock domain (OP instead of VT), or HTS counted in a different clock (03.1, 03.2) | Ratio between measured and computed FPS is a clean number (for example 2 or 1.25); recompute with the clock the datasheet says HTS counts |
| Sensor clamps HTS/VTS to a minimum, or rounds to a step | Read back the line/frame length registers after stream on |
| The 3A loop (libcamera, HAL) raises VBLANK to allow a longer exposure; this is intended behaviour | VBLANK changes in the control log or frame metadata as the scene gets darker; set a frame-duration limit if a fixed rate is needed |
| Exposure longer than VTS − margin and the sensor extends the frame automatically (03.4). Sensor and driver specific: in many Linux drivers the exposure control range ends at VTS − margin, so the value is limited instead [1] | FPS recovers when exposure is reduced |
| Binning mode: frame length or pixel rate not scaled, or the frame interval computed with the analogue crop instead of the output size the driver uses (03.2, 03.6) | Error appears only in binned modes, often by a factor near 2 or 2.5 |
| User space returns buffers too late, so the driver has no buffer and drops frames | `v4l2_buffer.sequence` skips numbers while the receiver reports no errors [2]; queue more buffers or process faster |
| Receiver drops frames (CRC/ECC errors, FIFO overflow) | Compare sensor frame counter or embedded data with received sequence numbers; check receiver error counters |
| External clock differs from the value assumed | Measure MCLK with a scope or frequency counter |

**Measurement.**

1. Timestamp at least 300 frames from the receiver (buffer timestamps), average the interval, and compare with (3.7) and (3.23).
2. Look at the distribution, not only the mean. A bimodal distribution (for example 33 ms and 66 ms) points to frames missing between the sensor and the buffer, but AE switching VTS between two values, a trigger, or software timing can produce it too. Separate the causes: compare the sensor frame counter (embedded data, if available) with `sequence` gaps (buffer starvation) and the receiver's frame and error counters, and check which clock the timestamps come from.
3. If available, scope the frame-sync output (XVS-type pin, 03.7) for a direct measurement. Activity on the CSI-2 clock lane alone does not mark frame boundaries: in continuous-clock mode the clock lane runs between frames too.

## 2. Exposure is wrong

**Symptoms.** Brightness does not follow the exposure control; image brighter when exposure decreases; brightness doubles in some modes; brightness steps at short exposure; one-frame flash when AE changes.

| Cause | How to confirm |
|---|---|
| Unit mismatch: lines vs µs vs 100 µs (03.4, 03.8) | Sweep the control; fit brightness vs value (03.4 experiment) |
| Inverted shutter register (SHS-type) written as duration | Brightness decreases as the value increases |
| Value limited by the maximum (3.12) after a VBLANK change (clamped by the control framework, rejected, or not written, depending on the driver; 03.8) | Read back the control value; set VBLANK before EXPOSURE |
| Binning factor not applied | Error only in binned modes; slope of the linearity fit changes by 2 |
| Coarse quantization at short exposure (03.4) | Steps of 1 line are large relative changes; use fine integration or gain |
| Exposure and gain delays differ, not compensated (03.5) | Step test: one intermediate frame between the old and new level |
| Register not latched (group hold not released) | Value never takes effect until another write |

## 3. Flicker and banding

**Symptoms.** Horizontal bands indoors; bands rolling up or down; brightness pumping in video; LEDs or displays blinking.

| Cause | How to confirm |
|---|---|
| Exposure not a multiple of $1/f_\text{l}$ (3.22) | Band period equals (3.21) for 100 Hz or 120 Hz |
| Wrong mains setting (50 vs 60 Hz) | Measure band period in rows; compute $f_\text{l} = 1/(N_\text{band} T_\text{line})$ |
| Bright scene forces exposure below one light period | Banding only appears above a brightness threshold |
| Short exposure in staggered HDR | Banding only in the short-exposure regions of the merged image |
| Frame period not an integer multiple of the light period | Bands roll. They stand still when $f_\text{l}/\mathrm{FPS}$ is an integer (under 100 Hz light: 50, 33.3 or 25 fps; under 120 Hz: 60, 40 or 30 fps), apart from a slow drift (03.7) |
| Exposure shorter than the LED PWM period | LEDs dark or blinking at short exposure (03.7) |

**Quick check.** Point the camera at a white wall under the suspect lamp, fix exposure at 1 ms, capture a frame and plot the mean of each row. The number of rows between peaks gives $f_\text{l}$ through (3.21).

## 4. MIPI bandwidth is insufficient

**Symptoms.** Receiver reports CRC/ECC or FIFO overflow errors; corrupted lines at the bottom of the frame; works at low FPS or resolution but not at high; works with 4 lanes but not 2; no image at all with the link clock running. Not every link error is a bandwidth problem: configuration mismatches give the same symptoms and are checked first.

| Type | Cause | How to confirm |
|---|---|---|
| Configuration | `link-frequencies` written as bit rate (2× too high), or a value the driver does not support | Drivers that match DT against their table (imx219: `v4l2_link_freq_to_bitmap()`) fail at probe [1]. Otherwise the receiver gets the wrong value through `v4l2_get_link_freq()` and computes a wrong D-PHY settle time [4]. Compare the DT value, the `LINK_FREQ` control and the sensor PLL table |
| Configuration | Receiver D-PHY timing (settle time) derived from a wrong link frequency | Errors disappear at a different link frequency; check `v4l2_get_link_freq()` use in the receiver driver [4] |
| Configuration | Continuous vs non-continuous clock mismatch | Compare `clock-noncontinuous` in the sensor and receiver endpoints with the sensor setting [5] |
| Configuration | Receiver not ready when the sensor leaves LP-11 (stream-on order) | Errors or no data only at the start of streaming; check whether the receiver needs LP-11 through `.pre_streamon()` [4] |
| Configuration | Lane count, lane order or polarity in DT differs from the board and the sensor configuration | Scrambled data, ECC/CRC errors or no frames at all; check `data-lanes` and `lane-polarities` [5] |
| Configuration | Media-bus code, CSI-2 data type or virtual channel differs between sensor, receiver and ISP | Receiver sees packets but no frames, or wrong bit depth; compare formats with `media-ctl -p` |
| Bandwidth | Lane bit rate below the payload rate: first the frame-average rate $R_\text{avg}$ (3.9), which is necessary in every case; then $R_\text{line}$ or $R_\text{pix}$ (3.10), depending on how the transmitter buffers, plus packet and LP↔HS overhead | Estimate with the calculator in 03.3 and compare with $2 f_\text{link}$ (3.1, D-PHY). The estimate does not include packet timing or the receiver; confirm with the sensor and receiver documentation |
| Bandwidth | Line data rate too high or line gap too short for the receiver or ISP input (HBLANK small); HBLANK does not change the bit rate on the lanes | Errors disappear when HBLANK is increased at the same FPS |
| Signal integrity | Cable, connector, skew | Errors depend on temperature or cable length; check eye diagram if available |

**Steps.**

1. Enable the sensor test pattern (`V4L2_CID_TEST_PATTERN` [3]) and capture RAW directly from the CSI-2 receiver, bypassing the ISP. If the pattern is corrupted there, suspect the link, the receiver configuration or a format/packing mismatch; the pixel array and the ISP are ruled out. Viewed through the ISP, a wrong ISP setting (Bayer order, black level, bit depth) can corrupt the pattern too. A clean pattern does not fully rule out marginal signal integrity.
2. Reduce FPS by increasing VBLANK. If errors remain, average bandwidth is not the problem; look at the line rates (3.10) and receiver timing.
3. Increase HBLANK at constant FPS (reduce VBLANK accordingly). If errors disappear, the line data rate was too high or the line gap too short for the receiver.
4. Try a lower bit depth (RAW10 instead of RAW12) where supported, to confirm a bandwidth-limited cause. Many drivers change the PLL or link frequency with the bit depth (ov5640 derives the link frequency from it [6]), so read `LINK_FREQ` before and after: the test changes more than one variable.

See [05 Sensor Interface](../05_Sensor_Interface/README.md) for CSI-2 packet structure and D-PHY details.

## 5. Bring-up order

| Step | Check | Pass criterion |
|---|---|---|
| 1 | Power, reset, MCLK | I²C ID register reads correctly |
| 2 | PLL and mode registers | Sensor enters streaming; LP-11 → HS transitions seen on lanes |
| 3 | Test pattern | Correct pattern, no receiver errors |
| 4 | Frame rate | Measured FPS matches (3.23) within the clock tolerance |
| 5 | Exposure and gain | Linear response; correct units; known frame delays |
| 6 | Flicker, HDR, sync | Per product requirements |

## References

1. Linux driver `imx219.c` (exposure range follows VBLANK; `v4l2_link_freq_to_bitmap()`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
2. Linux kernel documentation, *Buffers* (`struct v4l2_buffer`, `sequence`): <https://docs.kernel.org/userspace-api/media/v4l/buffer.html>
3. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_LINK_FREQ`, `V4L2_CID_TEST_PATTERN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers* (`v4l2_get_link_freq()`, LP-11, `.pre_streamon()`): <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. Linux device-tree binding `video-interfaces.yaml` (`data-lanes`, `lane-polarities`, `clock-noncontinuous`): <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
6. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>

---

[← Previous: 03.8 Linux V4L2 Sensor Driver](08_Linux_V4L2.md) | [03 Sensor Timing](README.md) | [Next chapter: 04 Sensor Noise →](../04_Sensor_Noise/README.md)
