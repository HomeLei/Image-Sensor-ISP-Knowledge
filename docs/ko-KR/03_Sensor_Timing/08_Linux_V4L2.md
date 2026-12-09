[English](../../en/03_Sensor_Timing/08_Linux_V4L2.md) | [简体中文](../../zh-CN/03_Sensor_Timing/08_Linux_V4L2.md) | **한국어**

# 03.8 Linux V4L2 센서 드라이버

Linux 카메라 센서 가이드를 따르는 RAW 센서 드라이버는 "프레임 레이트"를 설정 항목으로 제공하지 않습니다 [5]. 대신 03.1–03.5의 타이밍 파라미터를 V4L2 컨트롤로 제공하고, 유저 스페이스(libcamera, 벤더 HAL, 또는 테스트 툴)가 이를 바탕으로 프레임 레이트와 노출을 계산합니다. 일부 오래된 드라이버는 프레임 인터벌 오퍼레이션도 구현합니다. 예를 들어 ov5640에는 `ov5640_enum_frame_interval()`과 `ov5640_try_frame_interval()`이 있습니다 [10].

## 1. 타이밍 컨트롤

| 컨트롤 | 타입, 단위 | 의미 | 섹션 |
|---|---|---|---|
| `V4L2_CID_PIXEL_RATE` | 64비트, 읽기 전용, pixel/s | HTS가 카운트하는 픽셀 어레이 레이트 $f_\text{pix}$ [1] | 03.1 |
| `V4L2_CID_LINK_FREQ` | 정수 메뉴, Hz | CSI-2 링크 주파수 $= 1/(2\,\mathrm{UI})$ [1]. 링크 주파수를 사용자가 설정할 수 없는 드라이버는 대신 `.get_mbus_config()`로 보고할 수 있음 [8] | 03.1 |
| `V4L2_CID_HBLANK` | 정수, pixels | 수평 블랭킹, HTS = width + HBLANK [2] | 03.2 |
| `V4L2_CID_VBLANK` | 정수, lines | 수직 블랭킹, VTS = height + VBLANK [2] | 03.2 |
| `V4L2_CID_EXPOSURE` | 정수 | 노출. 컨트롤 레퍼런스는 단위를 "[Unit?]"로 표기 [3], RAW 센서 드라이버는 보통 **라인** 단위 사용 | 03.4 |
| `V4L2_CID_EXPOSURE_ABSOLUTE` | 정수, 100 µs | 100 µs 단위의 노출 시간 [4], 주로 UVC 계열 카메라에서 사용하며 RAW 센서용이 아님 | – |
| `V4L2_CID_ANALOGUE_GAIN` | 정수, 센서별 코드 | ADC 이전 게인 [2] | 03.5 |
| `V4L2_CID_DIGITAL_GAIN` | 정수, 흔히 0x100 = ×1 | ADC 이후 게인 [1] | 03.5 |
| `V4L2_CID_TEST_PATTERN` | 메뉴 | 센서 테스트 패턴, 광학계 없이 링크를 확인할 때 유용 | 03.9 |

RAW 카메라 센서의 프레임 인터벌은 Linux camera-sensor 가이드에 다음과 같이 정의되어 있습니다 [5]:

$$
T_\text{frame} = \frac{(W_\text{crop} + \mathrm{HBLANK}) \times (H_\text{crop} + \mathrm{VBLANK})}{\text{pixel rate}}
\tag{3.23}
$$

| 기호 | 의미 | 단위 |
|---|---|---|
| $W_\text{crop}, H_\text{crop}$ | 아날로그 크롭 사각형. 가이드는 "Devices that have no analogue crop, use the full source image size, i.e. pixel array size."(아날로그 크롭이 없는 디바이스는 전체 소스 이미지 크기, 즉 픽셀 어레이 크기를 사용)라고 덧붙임 [5] | pixels, lines |
| HBLANK, VBLANK | 위의 컨트롤 | pixels, lines |
| pixel rate | `V4L2_CID_PIXEL_RATE` | pixel/s |

이는 (3.3)–(3.7)을 컨트롤로 표현한 것입니다. 가이드는 이 공식을 "bus independent"(버스와 무관)라고 부릅니다 [5]. 드라이버가 각 모드에서 HTS가 카운트하는 것과 같은 단위로 픽셀 레이트를 보고하고, 블랭킹 컨트롤이 아날로그 크롭을 기준으로 할 때만 성립합니다. 일부 드라이버는 HBLANK와 VBLANK의 기준을 출력 포맷 크기로 두고 그에 맞게 `PIXEL_RATE`를 스케일링합니다. imx219는 2×2 비닝 모드에서 이렇게 합니다 [6]. 이런 드라이버에서는 (3.23)에 출력 크기를 사용해야 합니다. 아날로그 크롭을 쓰면 imx219 1640×1232 예에서 16.65 ms가 아니라 41.88 ms가 나와 2.52배 길어집니다(블랭킹은 스케일링되지 않으므로 정확히 비닝 계수와 같지는 않음, 03.2 §1, 03.6). 이런 모드에서 `HBLANK`, `VBLANK`, `PIXEL_RATE`는 (3.23)이 올바른 프레임 인터벌을 주도록 하는 컨트롤 도메인 값입니다. $(W + \mathrm{HBLANK})/\text{pixel rate}$(이 예에서는 9.76 µs)는 센서의 물리적인 라인 주기가 아닙니다(레지스터 기준으로는 3560 / 182.4 MHz = 19.52 µs이며, ADC가 두 라인을 함께 변환함 [6]). 이 값들은 프레임 타임과 프레임 평균 데이터 레이트에만 사용하고, 라인 단위 타이밍이나 링크 레이트에는 사용하지 마십시오(03.3).

## 2. 컨트롤 간 의존 관계

| 변경 대상 | 드라이버가 업데이트해야 하는 것 | 이유 |
|---|---|---|
| 모드 / 포맷(`set_fmt`) | `PIXEL_RATE`(모드에 따라 다를 경우), `HBLANK`, `VBLANK`, `EXPOSURE`의 범위, 기본값 **및 현재 값**. 많은 드라이버가 블랭킹을 모드 기본값으로 리셋함: imx219는 `set_fmt`에서 `VBLANK`와 `HBLANK`에 대해 `__v4l2_ctrl_s_ctrl()`을 호출 [6] | 최소 블랭킹과 아날로그 크롭이 바뀜 |
| `VBLANK` | `EXPOSURE`의 최댓값 | 최대 노출은 VTS를 따름 (3.12) |
| `LINK_FREQ`(선택 가능한 경우) | 픽셀 어레이 클록이 링크 설정에 따라 바뀌는 경우 `PIXEL_RATE` | 센서마다 다름: CCS 모델에서는 VT와 OP 브랜치가 각자의 디바이더를 가지며(03.1), imx290은 두 링크 주파수 모두에서 `PIXEL_RATE`를 148.5 Mpixel/s로 일정하게 유지 |

imx219 드라이버가 일반적인 패턴을 보여 줍니다 [6]. `V4L2_CID_VBLANK`가 설정되면 먼저 최대 노출을 `height + vblank - IMX219_EXPOSURE_OFFSET * rate_factor`로 다시 계산하고 노출 컨트롤에 대해 `__v4l2_ctrl_modify_range()`를 호출합니다. 그 다음에야 레지스터를 기록하며, 이는 디바이스가 사용 중일 때(`pm_runtime_get_if_in_use()`)만 수행합니다. imx219에서 이는 스트리밍 중을 뜻합니다. 오토서스펜드 지연 동안에는 센서에 아직 전원이 들어와 있을 수 있지만, 이 호출은 0을 반환하고 쓰기는 생략됩니다. 사용 중이 아닐 때 설정한 값은 스트리밍이 시작될 때 `__v4l2_ctrl_handler_setup()`을 통해 적용됩니다 [6]. 커널 센서 드라이버 가이드는 대신 `pm_runtime_get_if_active()`를 권장하며, 이 함수는 "returns a non-zero value if it succeeded getting the power count or runtime PM was disabled, in either of which cases the driver may proceed to access the device"(전원 카운트를 얻는 데 성공했거나 런타임 PM이 비활성화된 경우 0이 아닌 값을 반환하며, 어느 경우든 드라이버는 디바이스에 접근해도 된다) [9].

**계산 예제(imx219 드라이버 상수, 이론값).** 픽셀 레이트 182.4 Mpixel/s(2레인. 4레인에서는 281.6 Mpixel/s), 1920×1080, HTS 3448(HBLANK 1528):

| 목표 FPS | VTS (3.8) | VBLANK | 결과 FPS (3.23) | 최대 노출(라인) |
|---|---|---|---|---|
| 30 | 1764 | 684 | 29.989 | 1760 |
| 25 | 2117 | 1037 | 24.988 | 2113 |
| 15 | 3527 | 2447 | 14.999 | 3523 |

수식 (3.8)은 VTS를 올림하므로 프레임 레이트는 목표와 같거나 약간 낮습니다. 드라이버 기본값(VTS 1763)은 30.006 fps를 주며, 올림/내림 중 어느 쪽을 쓸지는 애플리케이션이 선택합니다.

## 3. 디바이스 트리

센서의 CSI-2 엔드포인트는 레인, 클록 모드, 허용되는 링크 주파수를 지정합니다 [7]. 아래 예는 imx219 바인딩의 예를 따릅니다 [11]:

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

- `link-frequencies`는 버스 클록의 Hz 값이며, D-PHY에서 레인 비트레이트는 이 값의 2배입니다 (3.1). 여기에 비트레이트를 쓰는 것은 흔한 실수입니다.
- 드라이버는 이 목록을 자신이 지원하는 주파수(imx219는 `v4l2_link_freq_to_bitmap()` 사용) 및 레인 수(imx219는 2 또는 4)와 대조하여 검사합니다 [6].
- 외부 클록은 별도의 `clocks` / `clock-frequency` 속성입니다(03.1).
- `clock-noncontinuous`는 패킷 사이에 LP로 전환되는 클록 레인을 선택합니다. imx219 바인딩은 이를 허용하며 바인딩 예에서도 설정하고 있습니다. 수신기도 같은 모드로 설정되어야 합니다(03.9) [7][11]. imx219 바인딩은 `clock-lanes`를 사용하지 않습니다.

## 4. 드라이버 골격

아래 구조는 메인라인 패턴을 따릅니다. 레지스터 이름(`REG_*`)과 상수는 **가상**의 플레이스홀더이며, 실제 어떤 센서의 레지스터도 아닙니다.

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

센서에 따라 다르며 여기에 **포함되지 않은** 사항: 반전된 셔터 레지스터의 단위 변환(imx290은 `VMAX - exposure - 1`을 기록, 03.4), 비닝 계수(imx219 `rate_factor`), 여러 레지스터 업데이트를 감싸는 그룹 홀드(03.5), 레지스터 폭. V4L2 컨트롤 프레임워크는 컨트롤마다 `s_ctrl`을 호출하므로, 여러 컨트롤의 원자적 업데이트에는 그룹 홀드나 드라이버 측 일괄 처리가 필요합니다. 항상 함께 처리해야 하는 컨트롤은 `v4l2_ctrl_cluster()`로 묶을 수 있으며, 그러면 클러스터에 대해 `s_ctrl`이 한 번 호출됩니다.

**스트림 시작.** CSI-2 송신기는 고속 모드에 들어가기 전에 잠시 레인을 LP-11(D-PHY) 또는 LP-111(C-PHY)로 구동하며, 가이드는 이 구간이 "may be as short as 100 µs"(100 µs만큼 짧을 수 있다)라고 언급합니다 [8]. 대부분의 수신기는 이를 하드웨어로 처리하며, 소프트웨어 개입이 필요한 수신기는 `.pre_streamon()` / `.post_streamoff()` 서브디바이스 오퍼레이션을 통해 센서 드라이버에 LP-11 유지를 요청합니다 [8]. 센서가 스트리밍 없이 이를 할 수 있는지는 센서마다 다릅니다.

## 5. 유저 스페이스 툴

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

서브디바이스 노드 번호와 엔티티 이름은 플랫폼마다 다릅니다. `v4l2-ctl`의 컨트롤 이름은 컨트롤 명칭에서 유도됩니다(예: "Vertical Blanking" → `vertical_blanking`). 타깃에서 `--list-ctrls`로 확인하십시오. 둘 다 늘릴 때는 노출을 VBLANK **이후에** 설정해야 합니다. 그렇지 않으면 이전 범위를 기준으로 검사됩니다. `EXPOSURE` 같은 정수 컨트롤의 경우, 메인라인 컨트롤 프레임워크는 범위를 벗어난 값을 스텝 단위로 맞추고 범위로 클램프합니다(`v4l2-ctrls-core.c`의 `std_validate_elem()` [13]). V4L2 API는 드라이버가 대신 `ERANGE`를 반환하는 것도 허용하며 [12], 메뉴 컨트롤은 `ERANGE`를 반환합니다. 둘을 한 번의 `--set-ctrl` 호출(`VIDIOC_S_EXT_CTRLS` 1회)로 지정해도 마찬가지입니다. 어떤 값도 설정되기 전에 모든 값이 현재 범위와 대조하여 검증되기 때문입니다 [12]. VBLANK를 줄일 때 더 이상 들어가지 않는 노출이 어떻게 처리되는지, 레지스터 기록 순서, 기록이 래치되는 프레임, I²C 에러 후의 복구는 모두 드라이버에 따라 다릅니다. 변경 후에는 컨트롤 값을 다시 읽으십시오. `set_fmt`가 블랭킹을 리셋할 수 있으므로(§2) 포맷을 먼저 설정하고 컨트롤은 그 다음에 설정하십시오. 컨트롤을 수동으로 설정하기 전에 libcamera나 벤더 HAL을 정지하십시오. 이들의 AE 루프는 스트리밍 중에 `VBLANK`와 `EXPOSURE`를 기록하여 수동 값을 덮어씁니다.

## 6. 신규 센서 드라이버 체크리스트

- [ ] 모든 모드에서 `PIXEL_RATE`가 HTS가 카운트하는 클록과 같음(03.1, 03.2).
- [ ] `LINK_FREQ` 메뉴가 버스 클록 주파수를 나열하며 DT `link-frequencies`와 일치함 (3.1).
- [ ] `HBLANK`와 `VBLANK` 최솟값은 데이터시트에서 가져옴, `set_fmt`에서 범위 업데이트, 그 기준 크기(아날로그 크롭 또는 출력)가 `PIXEL_RATE`와 일관됨 (3.23).
- [ ] `EXPOSURE`는 라인 단위, 최댓값은 `VBLANK`를 따름 (3.12), 반전되거나 스케일된 레지스터는 변환.
- [ ] 게인 코드 범위와 스텝을 문서화, 아날로그와 디지털을 분리 유지(03.5).
- [ ] 여러 레지스터를 함께 바꿔야 하는 곳에 그룹 홀드 사용.
- [ ] (3.23)으로 계산한 프레임 인터벌이 측정 프레임 레이트와 일치(03.9).
- [ ] 3A 스택에서 센서별 컨트롤 지연을 파악(03.5).

## 참고문헌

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

[← 이전: 03.7 플리커와 멀티 센서 동기화](07_Flicker_and_Sync.md) | [03 센서 타이밍](README.md) | [다음: 03.9 트러블슈팅 →](09_Troubleshooting.md)
