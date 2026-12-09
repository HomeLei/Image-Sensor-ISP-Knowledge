**English** | [简体中文](../../zh-CN/03_Sensor_Timing/05_Gain_and_Control_Latency.md) | [한국어](../../ko-KR/03_Sensor_Timing/05_Gain_and_Control_Latency.md)

# 03.5 Gain, Group Hold and Frame Delay

Exposure, gain and frame length are written over I²C while the sensor is streaming. This topic explains what each gain does, how a group of register writes is made atomic, and why the new values reach the image on different frames.

## 1. Analog and digital gain

| | Analog gain $G_\text{a}$ | Digital gain $G_\text{d}$ |
|---|---|---|
| Where | Before the ADC (column amplifier or ADC ramp) | After the ADC, a digital multiplication |
| Linux control | `V4L2_CID_ANALOGUE_GAIN`: "performed in the analogue domain before A/D conversion" [1] | `V4L2_CID_DIGITAL_GAIN`: typically "the control value divided by e.g. 0x100", so 0x100 means no gain [2] |
| Effect on SNR | Improves SNR when read noise after the amplifier (ADC, quantization) matters, because it is referred back to the input divided by $G_\text{a}$ | No SNR improvement: signal and noise are scaled together; output codes become sparse; highlights clip earlier |
| Typical use | Main gain for low light | Fine steps, or extra range after analog gain is at its maximum |

$$
G_\text{total} = G_\text{a} \times G_\text{d}
\tag{3.15}
$$

$$
G_\text{dB} = 20 \log_{10} G
\tag{3.16}
$$

For example $G = 16$ is 24.08 dB. Within the linear range of the sensor, image brightness is proportional to $T_\text{exp} \times G_\text{total}$, so AE usually raises exposure first (best SNR), then analog gain, and digital gain last ([08 3A Algorithms](../08_3A_Algorithms/README.md)).

**Gain code to gain value.** The mapping from register code to gain is sensor specific: some sensors are linear in code, some use dB steps, some a reciprocal law. MIPI CCS describes it with four device constants. libcamera implements the model as `gain = (m0 * x + c0) / (m1 * x + c1)` and states that "either m0 or m1 shall be zero" [12]. With $m_1 = 0$ the denominator is the constant $c_1$ and the gain is linear in the code $x$: $(m_0 x + c_0)/c_1$; with $m_0 = 0$ it is $c_0 / (m_1 x + c_1)$. The Linux CCS documentation prints the same expression without parentheses around the numerator and gives the condition "either m0 or c0 will be zero" [3]. Read literally with the usual operator precedence, that expression is a different function (for $m_0 = 2$, $c_0 = 0$, $m_1 = 0$, $c_1 = 4$, $x = 8$ it gives 16 instead of 4), and the two zero conditions do not agree. The CCS specification text was not available for this chapter. **[To verify against the CCS specification]** The same page also describes an alternate analogue gain model, `gain = linear * 2 ^ exponent`, with separate linear and exponential parts [3]. Use the datasheet table or formula; never assume linearity.

Conversion-gain switching (HCG/LCG, DCG) is a third, pixel-level gain. It is covered in [02 Image Sensor](../02_Image_Sensor/README.md) and [09 HDR](../09_HDR/README.md).

## 2. Group hold: atomic register updates

**Problem.** One I²C register write with a 16-bit register address and 8-bit data is 4 bytes on the bus (device address, two address bytes, data), about $4 \times 9 = 36$ bit periods. At 400 kHz (Fast-mode) that is 90 µs, or about 93–95 µs with START, STOP and the bus-free time between transfers (theory, no clock stretching). Updating exposure (2 bytes), gain (2 bytes) and frame length (2 bytes) as six single writes takes about 0.54–0.57 ms on the bus: about 18–19 lines in the 1080p30 example and 49–51 lines in the 1440p60 example of 03.3. Writing each 16-bit value with register auto-increment (5 bytes per value) shortens this somewhat; the group-hold writes below add two more transfers. In Linux the software overhead per transfer (driver, I²C controller, scheduling) comes on top and is often larger than the bus time; measure it on the target. If a frame boundary falls in the middle of the sequence, one frame gets the new exposure and the old gain, and the image flashes.

**Mechanism.** Many sensors double-buffer their exposure, gain and frame-length registers: writes go to a shadow copy, and the active copy is updated at a defined point, usually near the frame boundary. Which registers are double-buffered and where each one is latched can differ between registers and sensors. A **group hold** (CCS: `grouped_parameter_hold`, register 0x0104 [4][7]; Sony example: `IMX296_CTRL08_REGHOLD` in the imx296 driver [8]) tells the sensor to keep all writes in the shadow copy until the hold is released, then apply them together at the next update point. Release the hold early in the frame: if the release comes after the latch point of that frame, the whole group takes effect one frame later. Some sensors offer other launch modes for a held group **[To verify per datasheet]**.

Typical sequence (names are generic; see the datasheet for the register):

```text
write GROUP_HOLD = 1
write EXPOSURE (high, low)
write ANALOG_GAIN (high, low)
write FRAME_LENGTH (high, low)
write GROUP_HOLD = 0      -> all values move to the active set at the next update point
```

Group hold makes the write **atomic**. It does **not** make every control take effect on the same frame.

## 3. Frame delay: why exposure and gain land on different frames

![Figure 3-5. Control latency](../../../assets/03_Sensor_Timing/fig3-5_control_latency.svg)

*Figure 3-5. Values written together in frame N. With an exposure delay of 2 and a gain delay of 1, frame N+1 has the old exposure and the new gain.*

**Why exposure is late.** In a rolling-shutter sensor the integration of frame N+1 starts while frame N is still being read out (Figure 3-3). By the time a new exposure value is latched at the end of frame N, the first rows of frame N+1 have already started integrating with the old value. The first frame that can use it completely is N+2. Gain is applied at readout, so it can take effect one frame earlier. These frame numbers assume that the write (or the group-hold release) happens early in frame N, before the latch point; a later write moves everything one frame later. An exposure longer than one frame (VTS extended) can add delay. Some sensors deliberately delay the gain internally so that it lands with the exposure, which gives equal delays (the 2/2 rows below). libcamera states the convention as "parameters set during frame N will take effect for frame N+2" for a delay of 2 [5].

**Published values.** libcamera keeps per-sensor delays "expressed in number of frames" between applying a control and seeing it in the output [5]. Examples from that source:

| Sensor (libcamera database) | Exposure delay | Gain delay | VBLANK delay |
|---|---|---|---|
| imx219 | 2 | 1 | 2 |
| imx290, imx462 | 2 | 2 | 2 |
| imx477, imx708 | 2 | 2 | 3 |
| ov5647 | 2 | 2 | 2 (comment: the sensor is run in a mode where the gain delay is "bumped up to 2"; delays marked to be verified) |
| imx327, ov5640 | listed with empty delays; libcamera then falls back to defaults 2 / 1 / 2 and logs "Assuming unverified defaults" [9] | | |

These are values used by libcamera, measured or set by its developers, not datasheet guarantees. They can depend on the mode and on how the driver programs the sensor.

**Compensation.** The 3A loop must know which frame each setting applies to:

- Write each control early by its own delay so that all values land on the same frame. libcamera does this with its `DelayedControls` helper [6].
- Tag each output frame with the exposure and gain actually used. Some sensors can output the applied values in embedded-data lines; when available, that is the most reliable source. For example, the Raspberry Pi camera helper for imx477 reads exposure (0x0202) and gain (0x0204) from the embedded data [10]; Linux defines generic CSI-2 line-based metadata formats to carry such lines [11]. **[Availability and format are sensor specific]**
- In the AE loop, wait for the delay before evaluating the effect of a change, or the loop overshoots and oscillates.

## 4. Reproducible experiment: measure the delays

1. Uniform target, linear mode, fixed frame rate, AE off.
2. While streaming, write a large exposure step (for example ×2) inside a group hold, and record the time of the write in the same clock as the frame timestamps, relative to the start of frame (the receiver's start-of-frame timestamp, or a frame-sync output on a scope). The buffer sequence number alone is not enough: a buffer is dequeued long after its frame started, so its number does not tell where in the sensor frame the write landed.
3. Record the mean ROI brightness of the following frames. The first frame with the full step gives the exposure delay. A frame with a partial step (top rows brighter than bottom rows, or the reverse) shows the latch point inside the frame.
4. Repeat the step at several write times within the frame (early, middle, late). A write after the latch point moves the result one frame later; the change between two write times locates the latch point.
5. Where the sensor outputs embedded data or the pipeline reports the applied values per frame, check that the image change matches the applied values.
6. Repeat with an analog-gain step, then with both together. If the combined step shows an intermediate frame, the delays differ (Figure 3-5).

## 5. Debugging

| Symptom | Likely cause |
|---|---|
| One-frame brightness flash when AE changes | Exposure and gain delays differ and are not compensated; or no group hold |
| AE oscillates around the target | The loop does not account for the frame delay |
| Top and bottom of one frame differ after a change | Value latched mid-frame (no double buffering for that register, or write crossed the update point) |
| Gain steps uneven | Non-linear gain code (§1) treated as linear |

## References

1. Linux kernel documentation, *Image Source Control Reference* (`V4L2_CID_ANALOGUE_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
2. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_DIGITAL_GAIN`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
3. Linux kernel documentation, *MIPI CCS camera sensor driver* (user space, analogue gain model): <https://docs.kernel.org/userspace-api/media/drivers/ccs.html>
4. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
5. libcamera, `camera_sensor_properties.cpp` (`SensorDelays`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_properties.cpp>
6. libcamera, `delayed_controls.cpp`: <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/delayed_controls.cpp>
7. Linux kernel source, CCS register list `drivers/media/i2c/ccs/ccs-regs.asc` (`grouped_parameter_hold`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs/ccs-regs.asc>
8. Linux driver `imx296.c` (`IMX296_CTRL08_REGHOLD`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx296.c>
9. libcamera, `camera_sensor_legacy.cpp` (`CameraSensorLegacy::sensorDelays()`): <https://github.com/libcamera-org/libcamera/blob/master/src/libcamera/sensor/camera_sensor_legacy.cpp>
10. Raspberry Pi libcamera, `cam_helper_imx477.cpp` (`expHiReg = 0x0202`, `gainHiReg = 0x0204`): <https://github.com/raspberrypi/libcamera/blob/main/src/ipa/rpi/cam_helper/cam_helper_imx477.cpp>
11. Linux kernel documentation, *Generic line-based metadata formats*: <https://docs.kernel.org/userspace-api/media/v4l/metafmt-generic.html>
12. libcamera, `CameraSensorHelper::AnalogueGainLinear` (internal API documentation, analogue gain model of MIPI CCS): <https://docs.libcamera.org/master/internal-api/structlibcamera_1_1ipa_1_1CameraSensorHelper_1_1AnalogueGainLinear.html>

---

[← Previous: 03.4 Exposure and Readout](04_Exposure_and_Readout.md) | [03 Sensor Timing](README.md) | [Next: 03.6 Operating Modes →](06_Operating_Modes.md)
