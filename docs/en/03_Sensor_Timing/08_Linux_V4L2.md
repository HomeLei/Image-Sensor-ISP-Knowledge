**English** | [简体中文](../../zh-CN/03_Sensor_Timing/08_Linux_V4L2.md) | [한국어](../../ko-KR/03_Sensor_Timing/08_Linux_V4L2.md)

# 03.8 Linux V4L2 Sensor Driver

A raw-sensor driver that follows the Linux camera-sensor guide does not expose "frame rate" as a setting [5]. It exposes the timing parameters of 03.1–03.5 as V4L2 controls, and user space (libcamera, a vendor HAL, or a test tool) computes frame rate and exposure from them. Some older drivers also implement frame-interval operations; ov5640, for example, has `ov5640_enum_frame_interval()` and `ov5640_try_frame_interval()` [10].

## 1. Timing controls

| Control | Type, unit | Meaning | Section |
|---|---|---|---|
| `V4L2_CID_PIXEL_RATE` | 64-bit, read-only, pixel/s | Pixel-array rate $f_\text{pix}$ that HTS counts [1] | 03.1 |
| `V4L2_CID_LINK_FREQ` | integer menu, Hz | CSI-2 link frequency $= 1/(2\,\mathrm{UI})$ [1]. A driver whose link frequency is not user-configurable can report it through `.get_mbus_config()` instead [8] | 03.1 |
| `V4L2_CID_HBLANK` | integer, pixels | Horizontal blanking; HTS = width + HBLANK [2] | 03.2 |
| `V4L2_CID_VBLANK` | integer, lines | Vertical blanking; VTS = height + VBLANK [2] | 03.2 |
| `V4L2_CID_EXPOSURE` | integer | Exposure. The control reference lists its unit as "[Unit?]" [3]; raw-sensor drivers normally use **lines** | 03.4 |
| `V4L2_CID_EXPOSURE_ABSOLUTE` | integer, 100 µs | Exposure time in 100 µs units [4]; mainly used by UVC-type cameras, not raw sensors | – |
| `V4L2_CID_ANALOGUE_GAIN` | integer, sensor-specific code | Gain before the ADC [2] | 03.5 |
| `V4L2_CID_DIGITAL_GAIN` | integer, often 0x100 = ×1 | Gain after the ADC [1] | 03.5 |
| `V4L2_CID_TEST_PATTERN` | menu | Sensor test pattern; useful to check the link without optics | 03.9 |

The frame interval of a raw camera sensor is defined by the Linux camera-sensor guide [5]:

$$
T_\text{frame} = \frac{(W_\text{crop} + \mathrm{HBLANK}) \times (H_\text{crop} + \mathrm{VBLANK})}{\text{pixel rate}}
\tag{3.23}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $W_\text{crop}, H_\text{crop}$ | analogue crop rectangle. The guide adds: "Devices that have no analogue crop, use the full source image size, i.e. pixel array size." [5] | pixels, lines |
| HBLANK, VBLANK | the controls above | pixels, lines |
| pixel rate | `V4L2_CID_PIXEL_RATE` | pixel/s |

This is (3.3)–(3.7) written with controls. The guide calls the formula "bus independent" [5]. It only holds if the driver reports the pixel rate in the same unit that HTS counts in each mode, and if the blanking controls refer to the analogue crop. Some drivers refer HBLANK and VBLANK to the output format size instead and scale `PIXEL_RATE` to match; imx219 does this in its 2×2 binning modes [6]. For such a driver use the output size in (3.23); with the analogue crop the imx219 1640×1232 example gives 41.88 ms instead of 16.65 ms, 2.52 times too long (not exactly the binning factor, because the blanking is not scaled; 03.2 §1, 03.6). In such a mode `HBLANK`, `VBLANK` and `PIXEL_RATE` are control-domain values that make (3.23) give the right frame interval: $(W + \mathrm{HBLANK})/\text{pixel rate}$ (9.76 µs in the example) is not the physical line period of the sensor (3560 / 182.4 MHz = 19.52 µs in the registers, with the ADC converting two lines together [6]). Use these values for the frame time and the frame-average data rate only, not for per-line timing or link rates (03.3).

## 2. How the controls depend on each other

| When this changes | The driver must update | Why |
|---|---|---|
| Mode / format (`set_fmt`) | `PIXEL_RATE` (if mode dependent); ranges, defaults **and current values** of `HBLANK`, `VBLANK`, `EXPOSURE`. Many drivers reset the blanking to the mode default: imx219 calls `__v4l2_ctrl_s_ctrl()` on `VBLANK` and `HBLANK` in `set_fmt` [6] | Minimum blanking and the analogue crop change |
| `VBLANK` | Maximum of `EXPOSURE` | Maximum exposure follows VTS (3.12) |
| `LINK_FREQ` (if selectable) | `PIXEL_RATE`, if the pixel-array clock changes with the link configuration | Sensor specific: in the CCS model the VT and OP branches have their own dividers (03.1), and imx290 keeps `PIXEL_RATE` constant at 148.5 Mpixel/s for both of its link frequencies |

The imx219 driver shows the usual pattern [6]. When `V4L2_CID_VBLANK` is set, it first recomputes the maximum exposure as `height + vblank - IMX219_EXPOSURE_OFFSET * rate_factor` and calls `__v4l2_ctrl_modify_range()` on the exposure control; only then does it write the registers, and only if the device is in use (`pm_runtime_get_if_in_use()`). In imx219 that means streaming: during the autosuspend delay the sensor can still be powered, but the call returns 0 and the write is skipped. Values set while not in use are applied when streaming starts, through `__v4l2_ctrl_handler_setup()` [6]. The kernel sensor-driver guide recommends `pm_runtime_get_if_active()` instead, which "returns a non-zero value if it succeeded getting the power count or runtime PM was disabled, in either of which cases the driver may proceed to access the device" [9].

**Worked example (imx219 driver constants, theory).** Pixel rate 182.4 Mpixel/s (2-lane; 281.6 Mpixel/s with 4 lanes), 1920×1080, HTS 3448 (HBLANK 1528):

| Target FPS | VTS (3.8) | VBLANK | Resulting FPS (3.23) | Max exposure (lines) |
|---|---|---|---|---|
| 30 | 1764 | 684 | 29.989 | 1760 |
| 25 | 2117 | 1037 | 24.988 | 2113 |
| 15 | 3527 | 2447 | 14.999 | 3523 |

Equation (3.8) rounds VTS up, so the frame rate is at or just below the target. The driver default (VTS 1763) gives 30.006 fps; which rounding to use is an application choice.

## 3. Device tree

The CSI-2 endpoint of the sensor gives the lanes, the clock mode and the allowed link frequencies [7]. The example follows the example in the imx219 binding [11]:

```dts
/* Example only: values from the imx219 2-lane case (03.1). */
port {
    sensor_out: endpoint {
        remote-endpoint = <&csi2_in>;
        data-lanes = <1 2>;
        clock-noncontinuous;
        link-frequencies = /bits/ 64 <456000000>;   /* Hz, bus clock, not bit rate */
    };
};
```

- `link-frequencies` is in Hz of the bus clock; for D-PHY the lane bit rate is twice the value (3.1). Writing the bit rate here is a common mistake.
- The driver checks the list against its own supported frequencies (imx219 uses `v4l2_link_freq_to_bitmap()`) and the number of lanes (2 or 4 for imx219) [6].
- `clock-noncontinuous` selects a clock lane that goes to LP between packets. The imx219 binding allows it and its example sets it; the receiver must be configured for the same mode (03.9) [7][11]. The imx219 binding does not use `clock-lanes`.
- The external clock is a separate `clocks` / `clock-frequency` property (03.1).

## 4. Driver skeleton

The structure below follows the mainline pattern. Register names (`REG_*`) and constants are **hypothetical** placeholders, not the registers of any real sensor.

```c
/* Hypothetical sensor: illustrates control handling only. */
#define REG_FRAME_LENGTH   0x0000   /* placeholder */
#define REG_LINE_LENGTH    0x0002   /* placeholder */
#define REG_COARSE_EXP     0x0004   /* placeholder */
#define REG_ANALOG_GAIN    0x0006   /* placeholder */
#define EXPOSURE_MARGIN    4        /* lines, from datasheet (3.12) */
#define EXPOSURE_DEFAULT   1000     /* lines, placeholder */

/*
 * Called by the control framework with the handler lock held. Set
 * s->sd.state_lock = s->hdl.lock in probe so that this lock also protects
 * the sub-device state read below (as imx219 and imx290 do).
 */
static int mysensor_set_ctrl(struct v4l2_ctrl *ctrl)
{
	struct mysensor *s = container_of(ctrl->handler, struct mysensor, hdl);
	const struct v4l2_mbus_framefmt *fmt = mysensor_active_fmt(s);
	int active, ret = 0;

	/* 1. Keep dependent ranges consistent, even when powered off. */
	if (ctrl->id == V4L2_CID_VBLANK) {
		int exp_max = fmt->height + ctrl->val - EXPOSURE_MARGIN;

		ret = __v4l2_ctrl_modify_range(s->exposure, s->exposure->minimum,
					       exp_max, 1,
					       min_t(s64, exp_max, EXPOSURE_DEFAULT));
		if (ret)
			return ret;
	}

	/*
	 * 2. Write registers only if the device is powered. Non-zero: proceed
	 *    (negative means runtime PM is disabled and no reference was taken).
	 *    Values set while powered off are written at stream start by
	 *    __v4l2_ctrl_handler_setup().
	 */
	active = pm_runtime_get_if_active(s->dev);
	if (!active)
		return 0;

	switch (ctrl->id) {
	case V4L2_CID_VBLANK:	/* (3.4) VTS = height + VBLANK */
		cci_write(s->regmap, REG_FRAME_LENGTH, fmt->height + ctrl->val, &ret);
		break;
	case V4L2_CID_HBLANK:	/* (3.3) HTS = width + HBLANK */
		cci_write(s->regmap, REG_LINE_LENGTH, fmt->width + ctrl->val, &ret);
		break;
	case V4L2_CID_EXPOSURE:	/* lines (3.11) */
		cci_write(s->regmap, REG_COARSE_EXP, ctrl->val, &ret);
		break;
	case V4L2_CID_ANALOGUE_GAIN:
		cci_write(s->regmap, REG_ANALOG_GAIN, ctrl->val, &ret);
		break;
	default:
		ret = -EINVAL;
	}

	if (active > 0)
		pm_runtime_put(s->dev);
	return ret;
}
```

Points that depend on the sensor and are **not** shown: unit conversion for inverted shutter registers (imx290 writes `VMAX - exposure - 1`, 03.4), binning factors (imx219 `rate_factor`), group hold around multi-register updates (03.5), and register widths. The V4L2 control framework calls `s_ctrl` per control, so atomic multi-control updates need group hold or a driver-side batch. Controls that must always be handled together can be grouped with `v4l2_ctrl_cluster()`, so that `s_ctrl` is called once for the cluster.

**Stream start.** A CSI-2 transmitter briefly drives the lanes to LP-11 (D-PHY) or LP-111 (C-PHY) before high-speed mode; the guide notes this "may be as short as 100 µs" [8]. Most receivers handle it in hardware; receivers that need software involvement ask the sensor driver to hold LP-11 through the `.pre_streamon()` / `.post_streamoff()` sub-device operations [8]. Whether a sensor can do that without streaming is sensor specific.

## 5. User-space tools

```sh
# List the sensor sub-device controls (current value, range, step)
v4l2-ctl -d /dev/v4l-subdev0 --list-ctrls

# Read the timing controls
v4l2-ctl -d /dev/v4l-subdev0 --get-ctrl=pixel_rate,horizontal_blanking,vertical_blanking,exposure

# 25 fps in the imx219 example above: VBLANK = 1037
v4l2-ctl -d /dev/v4l-subdev0 --set-ctrl=vertical_blanking=1037
v4l2-ctl -d /dev/v4l-subdev0 --set-ctrl=exposure=2000

# Show the media graph, formats and links
media-ctl -p
```

Sub-device node numbers and entity names differ between platforms. Control names in `v4l2-ctl` are derived from the control names (for example "Vertical Blanking" → `vertical_blanking`); check `--list-ctrls` on the target. Exposure must be set **after** VBLANK when increasing both, or it is checked against the old range. For an integer control such as `EXPOSURE`, the mainline control framework rounds an out-of-range value to the step and clamps it to the range (`std_validate_elem()` in `v4l2-ctrls-core.c` [13]); the V4L2 API also allows a driver to return `ERANGE` instead [12], and menu controls return `ERANGE`. This also happens when both are given in one `--set-ctrl` call (one `VIDIOC_S_EXT_CTRLS`): the values are validated against the current ranges before any of them is set [12]. When VBLANK is decreased, what happens to an exposure that no longer fits, the order of the register writes, the frame in which they latch and the recovery after an I²C error all depend on the driver; read the control back after the change. Set the format first and the controls afterwards, because `set_fmt` can reset the blanking (§2). Stop libcamera or a vendor HAL before setting controls by hand: their AE loop writes `VBLANK` and `EXPOSURE` while streaming and overwrites manual values.

## 6. Checklist for a new sensor driver

- [ ] `PIXEL_RATE` equals the clock that HTS counts, in every mode (03.1, 03.2).
- [ ] `LINK_FREQ` menu lists bus clock frequencies, matching DT `link-frequencies` (3.1).
- [ ] `HBLANK` and `VBLANK` minimums come from the datasheet; ranges updated on `set_fmt`; the size they refer to (analogue crop or output) is consistent with `PIXEL_RATE` (3.23).
- [ ] `EXPOSURE` in lines; maximum follows `VBLANK` (3.12); inverted or scaled registers converted.
- [ ] Gain code ranges and steps documented; analogue vs digital kept separate (03.5).
- [ ] Group hold used where several registers must change together.
- [ ] Frame interval computed with (3.23) matches the measured frame rate (03.9).
- [ ] Per-sensor control delays known for the 3A stack (03.5).

## References

1. Linux kernel documentation, *Image Process Control Reference*: <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
2. Linux kernel documentation, *Image Source Control Reference*: <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html>
3. Linux kernel documentation, *User Controls* (`V4L2_CID_EXPOSURE`): <https://docs.kernel.org/userspace-api/media/v4l/control.html>
4. Linux kernel documentation, *Camera Control Reference* (`V4L2_CID_EXPOSURE_ABSOLUTE`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-camera.html>
5. Linux kernel documentation, *Using camera sensor drivers* (frame interval configuration): <https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html>
6. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
7. Linux device-tree binding `video-interfaces.yaml`: <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
8. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
9. Linux kernel documentation, *Writing camera sensor drivers* (runtime PM, `pm_runtime_get_if_active()`): <https://docs.kernel.org/driver-api/media/camera-sensor.html>
10. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
11. Linux device-tree binding `sony,imx219.yaml`: <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/i2c/sony,imx219.yaml>
12. Linux kernel documentation, *ioctl VIDIOC_G_EXT_CTRLS, VIDIOC_S_EXT_CTRLS, VIDIOC_TRY_EXT_CTRLS* (out-of-range values, `ERANGE`): <https://docs.kernel.org/userspace-api/media/v4l/vidioc-g-ext-ctrls.html>
13. Linux kernel source `drivers/media/v4l2-core/v4l2-ctrls-core.c` (`std_validate_elem()`, `ROUND_TO_RANGE`), commit b83b037f934e: <https://github.com/torvalds/linux/blob/b83b037f934ea2bca81cc159e11e6814bb435ac7/drivers/media/v4l2-core/v4l2-ctrls-core.c>

---

[← Previous: 03.7 Flicker and Multi-Sensor Sync](07_Flicker_and_Sync.md) | [03 Sensor Timing](README.md) | [Next: 03.9 Troubleshooting →](09_Troubleshooting.md)
