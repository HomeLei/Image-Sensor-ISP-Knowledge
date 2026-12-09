[English](../../en/03_Sensor_Timing/08_Linux_V4L2.md) | **简体中文** | [한국어](../../ko-KR/03_Sensor_Timing/08_Linux_V4L2.md)

# 03.8 Linux V4L2 传感器驱动

遵循 Linux 相机传感器指南的 RAW 传感器驱动并不把“帧率”作为一个设置项暴露出来 [5]。它把 03.1–03.5 中的时序参数作为 V4L2 控制暴露出来，由用户空间（libcamera、厂商 HAL 或测试工具）据此计算帧率和曝光。一些较早的驱动也实现了帧间隔操作；例如 ov5640 就有 `ov5640_enum_frame_interval()` 和 `ov5640_try_frame_interval()` [10]。

## 1. 时序相关控制

| 控制 | 类型、单位 | 含义 | 章节 |
|---|---|---|---|
| `V4L2_CID_PIXEL_RATE` | 64 位，只读，pixel/s | HTS 所计数的像素阵列速率 $f_\text{pix}$ [1] | 03.1 |
| `V4L2_CID_LINK_FREQ` | 整数菜单，Hz | CSI-2 链路频率 $= 1/(2\,\mathrm{UI})$ [1]。链路频率不可由用户配置的驱动可以改为通过 `.get_mbus_config()` 报告 [8] | 03.1 |
| `V4L2_CID_HBLANK` | 整数，像素 | 水平消隐；HTS = width + HBLANK [2] | 03.2 |
| `V4L2_CID_VBLANK` | 整数，行 | 垂直消隐；VTS = height + VBLANK [2] | 03.2 |
| `V4L2_CID_EXPOSURE` | 整数 | 曝光。控制参考文档中其单位写作 "[Unit?]" [3]；RAW 传感器驱动通常以**行**为单位 | 03.4 |
| `V4L2_CID_EXPOSURE_ABSOLUTE` | 整数，100 µs | 以 100 µs 为单位的曝光时间 [4]；主要用于 UVC 类摄像头，而非 RAW 传感器 | – |
| `V4L2_CID_ANALOGUE_GAIN` | 整数，因传感器而异的码值 | ADC 之前的增益 [2] | 03.5 |
| `V4L2_CID_DIGITAL_GAIN` | 整数，通常 0x100 = ×1 | ADC 之后的增益 [1] | 03.5 |
| `V4L2_CID_TEST_PATTERN` | 菜单 | 传感器测试图案；可在不装镜头的情况下检查链路 | 03.9 |

RAW 相机传感器的帧间隔由 Linux camera-sensor 指南定义 [5]：

$$
T_\text{frame} = \frac{(W_\text{crop} + \mathrm{HBLANK}) \times (H_\text{crop} + \mathrm{VBLANK})}{\text{pixel rate}}
\tag{3.23}
$$

| 符号 | 含义 | 单位 |
|---|---|---|
| $W_\text{crop}, H_\text{crop}$ | 模拟裁剪矩形。该指南补充道："Devices that have no analogue crop, use the full source image size, i.e. pixel array size."（没有模拟裁剪的设备使用完整的源图像尺寸，即像素阵列尺寸。）[5] | 像素，行 |
| HBLANK, VBLANK | 上表中的控制 | 像素，行 |
| pixel rate | `V4L2_CID_PIXEL_RATE` | pixel/s |

这就是用控制量写出的 (3.3)–(3.7)。该指南称此公式 "bus independent"（与总线无关）[5]。只有当驱动在每种模式下上报的像素速率与 HTS 计数所用的单位一致，并且消隐控制参照的是模拟裁剪尺寸时，该公式才成立。有些驱动把 HBLANK 和 VBLANK 参照到输出格式尺寸，并相应缩放 `PIXEL_RATE`；imx219 在其 2×2 binning 模式下就是这样做的 [6]。对于这样的驱动，应在 (3.23) 中使用输出尺寸；若用模拟裁剪尺寸，imx219 1640×1232 示例得到 41.88 ms 而不是 16.65 ms，长了 2.52 倍（并不恰好等于 binning 系数，因为消隐没有被缩放；03.2 §1、03.6）。在这类模式下，`HBLANK`、`VBLANK` 和 `PIXEL_RATE` 是控制域的数值，其作用是让 (3.23) 给出正确的帧间隔：$(W + \mathrm{HBLANK})/\text{pixel rate}$（示例中为 9.76 µs）并不是传感器的物理行周期（寄存器给出 3560 / 182.4 MHz = 19.52 µs，ADC 每次同时转换两行 [6]）。这些数值只能用于帧时间和帧平均数据速率，不能用于逐行时序或链路速率（03.3）。

## 2. 控制之间的依赖关系

| 当此项改变时 | 驱动必须更新 | 原因 |
|---|---|---|
| 模式 / 格式（`set_fmt`） | `PIXEL_RATE`（若与模式相关）；`HBLANK`、`VBLANK`、`EXPOSURE` 的范围、默认值**以及当前值**。许多驱动会把消隐重置为模式默认值：imx219 在 `set_fmt` 中对 `VBLANK` 和 `HBLANK` 调用 `__v4l2_ctrl_s_ctrl()` [6] | 最小消隐和模拟裁剪发生变化 |
| `VBLANK` | `EXPOSURE` 的最大值 | 最大曝光随 VTS 变化（3.12） |
| `LINK_FREQ`（若可选） | `PIXEL_RATE`，前提是像素阵列时钟随链路配置变化 | 因传感器而异：在 CCS 模型中 VT 和 OP 支路各有分频器（03.1），而 imx290 在其两种链路频率下都保持 `PIXEL_RATE` 为 148.5 Mpixel/s 不变 |

imx219 驱动展示了常见的做法 [6]。设置 `V4L2_CID_VBLANK` 时，它先按 `height + vblank - IMX219_EXPOSURE_OFFSET * rate_factor` 重新计算最大曝光，并对曝光控制调用 `__v4l2_ctrl_modify_range()`；之后才写寄存器，而且仅在设备处于使用中时（`pm_runtime_get_if_in_use()`）才写。在 imx219 中这意味着正在出流：在 autosuspend 延迟期间传感器可能仍处于上电状态，但该调用返回 0，写入被跳过。未处于使用中时设置的值，会在开始出流时通过 `__v4l2_ctrl_handler_setup()` 写入 [6]。内核传感器驱动指南推荐改用 `pm_runtime_get_if_active()`，它 "returns a non-zero value if it succeeded getting the power count or runtime PM was disabled, in either of which cases the driver may proceed to access the device"（若成功获取电源计数或运行时 PM 被禁用，则返回非零值，这两种情况下驱动都可以继续访问设备）[9]。

**计算示例（imx219 驱动常量，理论）。** 像素速率 182.4 Mpixel/s（2-Lane；4-Lane 时为 281.6 Mpixel/s），1920×1080，HTS 3448（HBLANK 1528）：

| 目标 FPS | VTS (3.8) | VBLANK | 实际 FPS (3.23) | 最大曝光（行） |
|---|---|---|---|---|
| 30 | 1764 | 684 | 29.989 | 1760 |
| 25 | 2117 | 1037 | 24.988 | 2113 |
| 15 | 3527 | 2447 | 14.999 | 3523 |

公式 (3.8) 对 VTS 向上取整，因此帧率等于或略低于目标值。驱动默认值（VTS 1763）给出 30.006 fps；采用哪种取整方式由应用决定。

## 3. 设备树

传感器的 CSI-2 端点（endpoint）给出 Lane 配置、时钟模式和允许的链路频率 [7]。本例沿用 imx219 binding 中的示例 [11]：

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

- `link-frequencies` 是总线时钟的频率，单位 Hz；对 D-PHY，Lane 比特率是该值的两倍（3.1）。在这里写入比特率是常见错误。
- 驱动会将该列表与自身支持的频率进行核对（imx219 使用 `v4l2_link_freq_to_bitmap()`），并检查 Lane 数（imx219 为 2 或 4）[6]。
- `clock-noncontinuous` 选择在数据包之间进入 LP 状态的时钟 Lane。imx219 binding 允许该属性，其示例也设置了它；接收端必须配置为相同的模式（03.9）[7][11]。imx219 binding 不使用 `clock-lanes`。
- 外部时钟由单独的 `clocks` / `clock-frequency` 属性给出（03.1）。

## 4. 驱动骨架

下面的结构沿用主线驱动的写法。寄存器名称（`REG_*`）和常量均为**假设**的占位符，并非任何真实传感器的寄存器。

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

以下因传感器而异的要点在骨架中**没有**体现：反向快门寄存器的单位换算（imx290 写入 `VMAX - exposure - 1`，03.4）、binning 系数（imx219 的 `rate_factor`）、多寄存器更新时的分组保持（03.5），以及寄存器位宽。V4L2 控制框架对每个控制分别调用 `s_ctrl`，因此要原子地更新多个控制，需要分组保持或在驱动侧做批量处理。必须始终一起处理的控制可以用 `v4l2_ctrl_cluster()` 组成簇，这样对整个簇只调用一次 `s_ctrl`。

**开始出流。** CSI-2 发送端在进入高速模式之前，会短暂地把各 Lane 驱动到 LP-11（D-PHY）或 LP-111（C-PHY）状态；该指南指出这段时间 "may be as short as 100 µs"（可能短至 100 µs）[8]。大多数接收端由硬件处理这一过程；需要软件参与的接收端，会通过 `.pre_streamon()` / `.post_streamoff()` 子设备操作请求传感器驱动保持 LP-11 [8]。传感器能否在不出流的情况下做到这一点，因传感器而异。

## 5. 用户空间工具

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

子设备节点编号和实体名称因平台而异。`v4l2-ctl` 中的控制名由控制的名称派生（例如 "Vertical Blanking" → `vertical_blanking`）；请在目标平台上用 `--list-ctrls` 确认。同时增大两者时，必须**先**设置 VBLANK **再**设置曝光，否则曝光会按旧的范围进行检查。对于 `EXPOSURE` 这样的整数控制，主线控制框架会把超出范围的值按步进取整并钳位到范围内（`v4l2-ctrls-core.c` 中的 `std_validate_elem()` [13]）；V4L2 API 也允许驱动改为返回 `ERANGE` [12]，而菜单控制会返回 `ERANGE`。即使在一次 `--set-ctrl` 调用（一次 `VIDIOC_S_EXT_CTRLS`）中同时给出两者，也会如此：在设置任何一个值之前，所有值都会先按当前范围进行校验 [12]。减小 VBLANK 时，已放不下的曝光会如何处理、寄存器的写入顺序、它们在哪一帧锁存，以及 I²C 出错后的恢复，都取决于驱动；修改后应回读控制值。应先设置格式，再设置控制，因为 `set_fmt` 可能会重置消隐（§2）。手动设置控制之前，应停止 libcamera 或厂商 HAL：它们的 AE 环路会在出流过程中写入 `VBLANK` 和 `EXPOSURE`，覆盖手动设置的值。

## 6. 新传感器驱动检查清单

- [ ] 在每种模式下，`PIXEL_RATE` 都等于 HTS 所计数的时钟（03.1、03.2）。
- [ ] `LINK_FREQ` 菜单列出的是总线时钟频率，并与 DT 中的 `link-frequencies` 一致（3.1）。
- [ ] `HBLANK` 和 `VBLANK` 的最小值取自数据手册；在 `set_fmt` 时更新范围；它们所参照的尺寸（模拟裁剪或输出尺寸）与 `PIXEL_RATE` 一致（3.23）。
- [ ] `EXPOSURE` 以行为单位；最大值随 `VBLANK` 变化（3.12）；反向或缩放的寄存器已做换算。
- [ ] 增益码值的范围和步进有文档说明；模拟增益与数字增益分开处理（03.5）。
- [ ] 多个寄存器必须一起改变时使用分组保持。
- [ ] 用 (3.23) 计算的帧间隔与实测帧率一致（03.9）。
- [ ] 3A 软件栈已知各传感器的控制生效延迟（03.5）。

## 参考文献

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

[← 上一节：03.7 闪烁与多传感器同步](07_Flicker_and_Sync.md) | [03 传感器时序](README.md) | [下一节：03.9 问题排查 →](09_Troubleshooting.md)
