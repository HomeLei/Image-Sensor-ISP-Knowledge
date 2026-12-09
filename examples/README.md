# Examples / 示例代码 / 예제 코드

Code shared by all three languages. / 三种语言共用的示例代码。/ 세 언어가 함께 쓰는 예제 코드입니다.

| File | Description | 说明 | 설명 |
|---|---|---|---|
| [python/simple_isp_pipeline.py](python/simple_isp_pipeline.py) | Minimal ISP: BLC → AWB → Demosaic → CCM → Gamma | 最简 ISP 流程 | 가장 단순한 ISP 흐름 |
| [python/sensor_timing.py](python/sensor_timing.py) | Sensor timing calculator: line time, FPS, VTS for a target FPS (with range checks), exposure range, CSI-2 payload rates R_avg / R_line / R_pix, link bandwidth estimate (not a verification) (chapter 03) | 传感器时序计算：行时间、帧率、目标帧率 VTS（含范围与步长检查）、曝光范围、CSI-2 有效载荷速率 R_avg / R_line / R_pix、链路带宽估算（不是验证）（第 03 章） | 센서 타이밍 계산: 라인 타임, FPS, 목표 FPS용 VTS(범위·스텝 검사 포함), 노출 범위, CSI-2 페이로드 레이트 R_avg / R_line / R_pix, 링크 대역폭 추정(검증 아님)(03장) |
| [python/flicker_banding.py](python/flicker_banding.py) | Simulated rolling-shutter flicker banding; writes Figure 3-7 (needs matplotlib) | 卷帘快门工频闪烁条纹仿真，生成图 3-7（需要 matplotlib） | 롤링 셔터 플리커 밴딩 시뮬레이션, 그림 3-7 생성(matplotlib 필요) |

## Run / 运行 / 실행

```bash
pip install numpy          # Pillow is optional, for PNG output
python examples/python/simple_isp_pipeline.py
```

The script writes `output_raw_preview.ppm` and `output_isp.ppm` (plus `.png` if Pillow is installed) next to itself.
To process your own RAW (16-bit little-endian, unpacked RAW10, RGGB):

```bash
python examples/python/simple_isp_pipeline.py frame.raw 1920 1080
```

Sensor timing (standard library only for the calculator; numpy + matplotlib for the figure):

```bash
python examples/python/sensor_timing.py                      # worked examples of chapter 03.3
python examples/python/sensor_timing.py --pix 74.25e6 --hts 2200 --vts 1125 --width 1920 --height 1080 --fps 25
python examples/python/sensor_timing.py --pix 182.4e6 --hts 3448 --vts 1763 --width 1920 --height 1080 --min-vblank 32 --vts-max 65534 --link 456e6
python examples/python/sensor_timing.py --pix 364.8e6 --hts 3560 --vts 1706 --width 1640 --height 1232 --margin 8 --min-vblank 32 --vts-step 2 --vts-max 65534 --basis control --link 456e6
python examples/python/flicker_banding.py                    # regenerates assets/03_Sensor_Timing/fig3-7_flicker_banding.svg
```

The Python tests use the standard library. Running the JavaScript test from the command line requires Node.js with `node` on PATH and uses only Node.js built-in modules.

```bash
python -m unittest discover -s tests -v
node tests/sensor_timing_calculator.test.js
```

Without Node.js, run `tests/sensor_timing_calculator.test.js` in a browser on the chapter 03.3 page after defining `window.SENSOR_TIMING_VECTORS` and `window.SENSOR_TIMING_REGRESSION` (the two JSON files); `tests/sensor_timing_dom.test.js` drives the real calculator controls on that page.

## Adding examples / 新增示例 / 예제 추가

- One folder per language or tool (`python/`, `c/`, `matlab/` ...).
- Keep comments in English so every reader can follow; explain concepts in the docs.
- Do not commit large RAW files; link to a public dataset instead (see [references](../references/README.md)).
