**English** | [简体中文](../../zh-CN/03_Sensor_Timing/03_Frame_Rate.md) | [한국어](../../ko-KR/03_Sensor_Timing/03_Frame_Rate.md)

# 03.3 Frame Rate and Worked Examples

## 1. Formulas

With HTS counted in periods of the pixel rate $f_\text{pix}$ (03.2):

$$
T_\text{line} = \frac{\mathrm{HTS}}{f_\text{pix}}
\tag{3.5}
$$

$$
T_\text{frame} = \mathrm{VTS} \times T_\text{line}
\tag{3.6}
$$

$$
\mathrm{FPS} = \frac{1}{T_\text{frame}} = \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{VTS}}
\tag{3.7}
$$

To reach a target frame rate with a fixed line length, choose the smallest VTS whose frame rate does not exceed the target:

$$
\mathrm{VTS} = \left\lceil \frac{f_\text{pix}}{\mathrm{HTS} \times \mathrm{FPS}_\text{target}} \right\rceil,
\qquad H + \mathrm{VBLANK}_\text{min} \le \mathrm{VTS} \le \mathrm{VTS}_\text{max}
\tag{3.8}
$$

| Symbol | Unit | Notes |
|---|---|---|
| $f_\text{pix}$ | pixel/s | pixel-array rate (Linux `V4L2_CID_PIXEL_RATE`) |
| HTS | pixel periods | must be counted in the same clock as $f_\text{pix}$ |
| VTS | lines | integer; because (3.8) rounds up, the real FPS is equal to or slightly below the target. It must also lie on the driver's VBLANK step grid (for example step 2 in the imx219 binned modes [2]) |
| $\mathrm{VBLANK}_\text{min}$, $\mathrm{VTS}_\text{max}$ | lines | sensor specific; for example the imx219 driver uses VBLANK ≥ 32 and frame length ≤ 0xfffe [2] |
| $T_\text{line}$, $T_\text{frame}$ | s | |

**Conditions and limits.** (3.5)–(3.8) assume a free-running sensor in a fixed mode. They do not hold when the sensor is externally triggered (frame time set by the trigger), when it extends VTS automatically for long exposure, or when HTS is counted in a different clock. The target is treated as an upper bound. If the VTS from (3.8) is below $H + \mathrm{VBLANK}_\text{min}$, the target is above the maximum frame rate: the smallest allowed VTS gives the highest frame rate that stays below the target. If it is above $\mathrm{VTS}_\text{max}$, the target cannot be reached with this HTS and pixel rate. With a VBLANK step, round VTS up to the next value of $H + \mathrm{VBLANK}_\text{min} + k \cdot \text{step}$. VTS must also stay at least exposure + margin (3.12), or the exposure is limited. The formulas say nothing about whether the MIPI link can carry the data; that is checked with (3.9)–(3.10).

## 2. Is the MIPI link fast enough?

The payload of a frame can be described by three per-lane bit rates. They are compared with the physical lane rate $R_\text{lane} = 2 f_\text{link}$ (3.1, D-PHY). Which of them the link must reach depends on how the transmitter buffers the data between the pixel array and the lanes:

$$
R_\text{avg} = \frac{W \times H_\text{tx} \times \mathrm{FPS} \times \text{bpp}}{N_\text{lane}},
\qquad H_\text{tx} = H + N_\text{emb}
\tag{3.9}
$$

$$
\begin{aligned}
R_\text{pix} &= \frac{f_\text{pix} \times \text{bpp}}{N_\text{lane}} \\[6pt]
R_\text{line} &= \frac{W \times \text{bpp}}{N_\text{lane} \times T_\text{line}} = R_\text{pix} \times \frac{W}{\mathrm{HTS}}
\end{aligned}
\tag{3.10}
$$

| Rate | Name | Meaning |
|---|---|---|
| $R_\text{avg}$ | frame-average payload | the payload of one frame spread over the whole frame time. A lane rate below it **cannot** carry the mode, whatever the buffering. It is a necessary condition for every other case |
| $R_\text{line}$ | line-average payload | one line's payload spread over one line period, HBLANK included. Needs the physical line period |
| $R_\text{pix}$ | active streaming rate | the rate at which the array produces payload while a line is read. A transmitter that cannot smooth any rate difference has to reach it. The Linux CCS PLL code, for example, rejects a configuration whose array pixel rate is above the CSI-2 pixel rate unless the sensor supports "FIFO derating" [3] |
| $R_\text{lane}$ | physical lane rate | the bit rate on each lane, $2 f_\text{link}$ for D-PHY |

$N_\text{emb}$ counts extra lines sent per frame (embedded data, optical-black rows). (3.9) treats them as lines of the same width and bit depth as the image: an **assumption**. Embedded data often has its own data type and length, and multi-exposure or multi-virtual-channel modes send more than one image per frame; for those, use the real payload per frame and the packet schedule. When $\mathrm{VTS} \ge H_\text{tx}$, $R_\text{line}/R_\text{avg} = \mathrm{VTS}/H_\text{tx}$, and with $W \le \mathrm{HTS}$:

$$
R_\text{avg} \le R_\text{line} \le R_\text{pix}
$$

Only vertical blanking separates $R_\text{avg}$ from $R_\text{line}$; only horizontal blanking separates $R_\text{line}$ from $R_\text{pix}$. If $H_\text{tx} > \mathrm{VTS}$ the order does not hold and the line model does not apply.

**What a lane rate between the rates means (payload only).**

| Lane rate | Estimate |
|---|---|
| $R_\text{lane} < R_\text{avg}$ | the mode cannot be carried |
| $R_\text{avg} \le R_\text{lane} < R_\text{line}$ | possible only if data is buffered across lines and sent partly during vertical blanking. How deep that buffer must be depends on how the transmitter schedules the packets (cumulative arrival versus service), not only on the rates; it is not necessarily a full line, and this chapter does not estimate it |
| $R_\text{line} \le R_\text{lane} < R_\text{pix}$ | possible only if the transmitter smooths the rate within a line (sends part of a line during HBLANK) |
| $R_\text{lane} \ge R_\text{pix}$ | the payload can be sent as fast as the array produces it |

These are bandwidth **estimates** of the payload. They are not a verification of a link: packet headers and footers, LP↔HS switching, the usable HS window of the transmitter and the receiver's limits come on top, and the buffering of a real transmitter is sensor specific **[To verify per datasheet]**. The line-level rates $R_\text{line}$ and $R_\text{pix}$ also need $f_\text{pix}$ and HTS of the physical array timing. A pixel rate that a driver scales for its controls (for example the doubled `PIXEL_RATE` of the imx219 binned modes, 03.2) gives the right frame time and $R_\text{avg}$, but not the physical line period; with such values only $R_\text{avg}$ can be checked. When the transmitted line count exceeds VTS, the calculator shows N/A for the line-model rates and their design target, and retains the frame-average payload lower bound even without a link frequency.

**Protocol overhead.** Each CSI-2 long packet adds a header and a footer, and many links make an LP↔HS transition every line [4][5]. If the overhead is modelled as a fixed time $T_\text{ovh}$ per line, the line-level requirement becomes $R \ge W\,\text{bpp} / (N_\text{lane}(T_\text{line} - T_\text{ovh}))$, which needs $T_\text{line} > T_\text{ovh}$. Counting the fixed bytes and the switching time separately gives $R \ge 8\,(B_\text{payload} + B_\text{packet}) / (N_\text{lane}(T_\text{window} - T_\text{switch}))$ for each line, where $T_\text{window}$ is the time available for the line and $T_\text{switch}$ the LP↔HS switching time; short packets (FS/FE, optional LS/LE) need their own time slots. $T_\text{ovh}$, $T_\text{switch}$ and $T_\text{window}$ depend on the D-PHY timing of transmitter and receiver; this chapter does not give numbers for them. This chapter uses a **design target of $R_\text{line} \times 1.2$ (an engineering assumption, not a specification value)**. Against a pure fixed-time overhead, a factor of 1.2 covers $T_\text{ovh} \le T_\text{line}/6$, because $1.2\,(T_\text{line} - T_\text{ovh}) \ge T_\text{line}$. Reaching the design target is not proof that the link works. The link frequency for a rate follows from (3.1): $f_\text{link} = R/2$ for D-PHY.

## 3. Worked examples

All results are **theoretical**. The 1080p30 and 4K30 timings are CTA-861 video timings (VIC 34 and VIC 95, as tabulated in the Linux DRM EDID code [1]), used because they are published and easy to verify. They are display timings, not sensor configurations: their blanking (front porch, sync, back porch) has no sensor meaning, and HBLANK is only 12.7% of HTS. Sensors often need much more; the imx219 minimum line length gives 44% at 1920 pixels wide [2]. The 1440p60 set is chosen for illustration only. The imx219 row uses constants from the Linux driver source [2].

| Quantity | 1080p30 | 2560×1440p60 | 4K30 | imx219 1920×1080 (driver constants) |
|---|---|---|---|---|
| Source | CTA-861 VIC 34 | illustrative | CTA-861 VIC 95 | Linux `imx219.c` |
| $f_\text{pix}$ | 74.25 Mpixel/s | 252 Mpixel/s | 297 Mpixel/s | 182.4 Mpixel/s |
| $W \times H$ | 1920 × 1080 | 2560 × 1440 | 3840 × 2160 | 1920 × 1080 |
| HTS × VTS | 2200 × 1125 | 2800 × 1500 | 4400 × 2250 | 3448 × 1763 |
| HBLANK / VBLANK | 280 / 45 | 240 / 60 | 560 / 90 | 1528 / 683 |
| $T_\text{line}$ (3.5) | 29.6296 µs | 11.1111 µs | 14.8148 µs | 18.9035 µs |
| $T_\text{frame}$ (3.6) | 33.3333 ms | 16.6667 ms | 33.3333 ms | 33.3269 ms |
| FPS (3.7) | 30.000 | 60.000 | 30.000 | 30.006 |
| Readout $H \times T_\text{line}$ (3.13) | 32.00 ms | 16.00 ms | 32.00 ms | 20.42 ms |
| Lanes, format | 2, RAW10 | 4, RAW10 | 4, RAW10 | 2, RAW10 |
| $R_\text{avg}$ per lane (3.9), $N_\text{emb} = 0$ | 311.04 Mbit/s | 552.96 Mbit/s | 622.08 Mbit/s | 311.10 Mbit/s |
| $R_\text{line}$ per lane (3.10) | 324.00 Mbit/s | 576.00 Mbit/s | 648.00 Mbit/s | 507.84 Mbit/s |
| $R_\text{line} \times 1.2$ (assumed margin) | 388.80 Mbit/s | 691.20 Mbit/s | 777.60 Mbit/s | 609.41 Mbit/s |
| $f_\text{link}$ for the design target $R_\text{line} \times 1.2$ (3.1) | 194.40 MHz | 345.60 MHz | 388.80 MHz | 304.71 MHz |
| $R_\text{pix}$ per lane (3.10) | 371.25 Mbit/s | 630.00 Mbit/s | 742.50 Mbit/s | 912.00 Mbit/s |
| $f_\text{link}$ for $R_\text{pix}$ (3.1) | 185.63 MHz | 315.00 MHz | 371.25 MHz | 456.00 MHz |

Notes on the examples:

- **Conditions of the link rows.** All rows are payload estimates for D-PHY without embedded-data lines, not verified link settings. The design-target row applies the assumed 20% margin to $R_\text{line}$ by multiplication; other conventions give other numbers (for 4K30: $R_\text{avg} \times 1.2$ = 746.50, $R_\text{line} / 0.8$ = 810.00 Mbit/s). The available transmission window and packet overhead determine whether the link can carry the data at the active streaming rate.
- **"2K" is ambiguous.** It can mean 2048 × 1080 (DCI 2K) or 2560 × 1440 (common in consumer products). The example uses 2560 × 1440; state the resolution, not "2K", in specifications.
- **Lowering 1080p30 to 25 fps** with (3.8): $\mathrm{VTS} = \lceil 74.25\times10^6 / (2200 \times 25) \rceil = 1350$ lines. Line time, readout time and the line rates $R_\text{pix}$ and $R_\text{line}$ stay the same; only $R_\text{avg}$ drops.
- **imx219 cross-check.** The driver's 2-lane link frequency is 456 MHz, so $R_\text{lane} = 912$ Mbit/s by (3.1). That is exactly $R_\text{pix} = 182.4\,\text{M} \times 10 / 2$: by (3.2) the bus carries 182.4 Mpixel/s in RAW10, equal to the array pixel rate. The driver configures the link for $R_\text{pix}$, not for $R_\text{line}$ (507.84 Mbit/s). That is the driver's choice; it does not show whether the sensor could buffer. The 1080p mode in that driver is a crop of the pixel array, so the 20.4 ms readout covers 1080 rows only.

## 4. Sensor Timing Calculator

Enter values from your datasheet or driver. Everything is computed in the browser with the equations above. Results are theoretical; the exposure margin, minimum blanking, VBLANK step, VTS maximum and the clock that HTS counts are sensor specific. Optional fields may be left empty. Invalid entries are marked and no result is shown. The link section gives a **bandwidth estimate of the payload, not a verification**: packet overhead, the usable HS window, the transmitter's buffering and the receiver are not included, and the calculator never reports a link as "passed".

Invalid geometry (for example, HTS < W) leaves the frame-average rate and its equivalent link frequency at N/A. In the web calculator, an exposure of 0 means zero lines and yields zero exposure time. In the Python CLI, `--exp-lines 0` or an omitted `--exp-lines` displays the estimated maximum exposure for the entered mode. Numeric inputs use double precision, so decimal values extremely close to a threshold can round to that threshold.

<div class="timing-calc" data-timing-calculator>
  <div class="tc-presets">
    <button type="button" data-preset="1080p30">1080p30 (CTA-861)</button>
    <button type="button" data-preset="1440p60">2560×1440p60 (illustrative)</button>
    <button type="button" data-preset="2160p30">4K30 (CTA-861)</button>
    <button type="button" data-preset="imx219">imx219 1080p (driver constants)</button>
    <button type="button" data-preset="imx219_bin">imx219 1640×1232 binned (driver, control domain)</button>
  </div>
  <p class="tc-group">Sensor timing</p>
  <div class="tc-grid">
    <label>Pixel rate f_pix [Mpixel/s]<input data-k="pix" type="text" inputmode="decimal" step="any" min="0" value="74.25"></label>
    <label>HTS (line length) [pixel periods]<input data-k="hts" type="text" inputmode="decimal" step="1" min="1" value="2200"></label>
    <label>VTS (frame length) [lines]<input data-k="vts" type="text" inputmode="decimal" step="1" min="1" value="1125"></label>
    <label>Active width W [pixels]<input data-k="w" type="text" inputmode="decimal" step="1" min="1" value="1920"></label>
    <label>Active height H [lines]<input data-k="h" type="text" inputmode="decimal" step="1" min="1" value="1080"></label>
    <label>Clock basis of f_pix and HTS<select data-k="basis"><option value="array" selected>physical array timing</option><option value="control">control domain (normalised, e.g. V4L2 binned)</option></select></label>
    <label>Exposure [lines]<input data-k="exp" type="text" inputmode="decimal" step="any" min="0" value="1000"></label>
    <label>Exposure margin [lines]<input data-k="margin" type="text" inputmode="decimal" step="any" min="0" value="4"></label>
    <label>Minimum VBLANK [lines] (optional)<input data-k="minvb" type="text" inputmode="decimal" step="1" min="0" value=""></label>
    <label>VBLANK step [lines] (optional)<input data-k="vtsstep" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>Maximum VTS [lines] (optional)<input data-k="vtsmax" type="text" inputmode="decimal" step="1" min="1" value=""></label>
    <label>Target FPS, upper bound (optional)<input data-k="fps" type="text" inputmode="decimal" step="any" min="0" value=""></label>
  </div>
  <p class="tc-group">CSI-2 transfer (D-PHY)</p>
  <div class="tc-grid">
    <label>Bits per pixel<input data-k="bpp" type="text" inputmode="decimal" step="1" min="1" value="10"></label>
    <label>Data lanes (1–4)<input data-k="lanes" type="text" inputmode="decimal" step="1" min="1" max="4" value="2"></label>
    <label>Extra lines N_emb, same width assumed (optional)<input data-k="emb" type="text" inputmode="decimal" step="1" min="0" value="0"></label>
    <label>Link frequency [MHz] (optional)<input data-k="link" type="text" inputmode="decimal" step="any" min="0" value=""></label>
    <label>Design margin on R_line [%]<input data-k="ovh" type="text" inputmode="decimal" step="any" min="0" value="20"></label>
  </div>
  <table>
    <tr><td data-line-time-label>Physical Line Time (3.5)</td><td><span data-o="tline"></span> µs</td></tr>
    <tr><td>Frame time T_frame (3.6)</td><td><span data-o="tframe"></span> ms</td></tr>
    <tr><td>Frame rate (3.7)</td><td><span data-o="fps"></span> fps</td></tr>
    <tr><td>HBLANK / VBLANK</td><td><span data-o="hblank"></span> pixel periods / <span data-o="vblank"></span> lines</td></tr>
    <tr><td>Physical Readout Span (3.13), share of frame</td><td><span data-o="readout" data-na></span> ms, <span data-o="duty" data-na></span> %</td></tr>
    <tr><td>First-to-last Row Skew</td><td><span data-o="skew" data-na></span> ms</td></tr>
    <tr><td>Exposure time (3.11)</td><td><span data-o="exptime"></span> ms</td></tr>
    <tr><td>Maximum exposure VTS − margin (3.12)</td><td><span data-o="maxexp"></span> lines = <span data-o="maxexptime"></span> ms</td></tr>
    <tr><td>Maximum FPS at this HTS (VTS = H + minimum VBLANK)</td><td><span data-o="fps_max"></span> fps</td></tr>
    <tr><td>VTS for target FPS (3.8), resulting FPS</td><td><span data-o="vts_target"></span> lines, <span data-o="fps_target"></span> fps</td></tr>
    <tr><td>Flicker-free exposure step: 10 ms (50 Hz mains) / 8.33 ms (60 Hz mains) (3.22)</td><td><span data-o="flk50"></span> / <span data-o="flk60"></span> lines</td></tr>
    <tr><td>Frame-average payload per lane R_avg (3.9), D-PHY link frequency (3.1)</td><td><span data-o="mipi_avg" data-na></span> Mbit/s, <span data-o="link_avg" data-na></span> MHz</td></tr>
    <tr><td>Line-average payload per lane R_line (3.10)</td><td><span data-o="mipi_line" data-na></span> Mbit/s</td></tr>
    <tr><td>Design target R_line × (1 + margin), D-PHY link frequency (3.1)</td><td><span data-o="mipi_req" data-na></span> Mbit/s, <span data-o="link_req" data-na></span> MHz</td></tr>
    <tr><td>Active streaming rate per lane R_pix (3.10), D-PHY link frequency (3.1)</td><td><span data-o="mipi_pix" data-na></span> Mbit/s, <span data-o="link_pix" data-na></span> MHz</td></tr>
    <tr><td>Given link frequency → physical lane rate (3.1), bus pixel rate (3.2)</td><td><span data-o="lane_rate"></span> Mbit/s, <span data-o="bus_pix"></span> Mpixel/s</td></tr>
  </table>
  <div data-o="notes"></div>
  <span data-msg="invalid" hidden>Invalid input. Enter positive integers up to 2^53 − 1 for HTS, VTS, W, H, bits per pixel and the VBLANK step; 1 to 4 data lanes; a finite positive pixel rate; zero or more for exposure, margin, design margin, N_emb and minimum VBLANK; positive values for the optional fields. Check:</span>
  <span data-msg="out_of_range" hidden>A derived value is not finite: the input is out of range.</span>
  <span data-msg="blank_negative" hidden>HTS must be at least W and VTS at least H: blanking cannot be negative. No target VTS or link estimate is given.</span>
  <span data-msg="vblank_min" hidden>VBLANK is below the minimum VBLANK entered.</span>
  <span data-msg="vts_step" hidden>VTS is not on the grid H + minimum VBLANK + k × VBLANK step.</span>
  <span data-msg="vts_over_max" hidden>VTS is above the maximum VTS entered. No target VTS or link estimate is given.</span>
  <span data-msg="margin_ge_vts" hidden>The exposure margin is not smaller than VTS: no exposure is possible.</span>
  <span data-msg="exp_over" hidden>Exposure exceeds VTS − margin. Depending on the sensor and driver it is clamped, rejected or not written, or VTS is extended and the frame rate drops.</span>
  <span data-msg="packing" hidden>W × bits per pixel is not a whole number of bytes per line: check the CSI-2 packing of this format.</span>
  <span data-msg="line_time_array" hidden>Physical Line Time (3.5)</span>
  <span data-msg="line_time_control" hidden>Equivalent Line Time (3.5)</span>
  <span data-msg="basis_control" hidden>Equivalent Line Time is a control unit. Physical Readout Span and First-to-last Row Skew are N/A. Frame time and frame-average payload remain available.</span>
  <span data-msg="fps_capped" hidden>The target is above the maximum FPS: the smallest allowed VTS is used, and the frame rate stays below the target.</span>
  <span data-msg="fps_too_low" hidden>Target FPS is not reachable: it needs VTS above the maximum VTS. Increase HTS or lower the pixel rate.</span>
  <span data-msg="fps_out_of_range" hidden>Target FPS is out of range: the required VTS cannot be represented.</span>
  <span data-msg="exp_limits_target" hidden>At the target VTS the exposure entered no longer fits (exposure + margin > VTS): it will be limited.</span>
  <span data-msg="link_missing" hidden>Insufficient information for a link estimate: enter a link frequency.</span>
  <span data-msg="link_mode_invalid" hidden>Insufficient information for a link estimate: the sensor timing has errors.</span>
  <span data-msg="link_below_avg" hidden>The lane rate is below the frame-average payload R_avg: this mode cannot be carried at this link frequency.</span>
  <span data-msg="link_control_basis" hidden>The lane rate reaches R_avg. Insufficient information for the line-level estimate: R_line and R_pix need the physical array timing.</span>
  <span data-msg="link_model_na" hidden>H + N_emb exceeds VTS: the line model and its design target are N/A. Use the actual payload and packet schedule.</span>
  <span data-msg="link_ge_avg" hidden>Estimate: R_avg ≤ lane rate < R_line. Possible only if data is buffered across lines and sent during vertical blanking; the buffer depth depends on the packet schedule and is not estimated here.</span>
  <span data-msg="link_ge_line" hidden>Estimate: R_line ≤ lane rate < R_pix. Possible only if the transmitter smooths the rate within a line (check the datasheet).</span>
  <span data-msg="link_ge_pix" hidden>Estimate: lane rate ≥ R_pix. The payload can be sent as fast as the array produces it; packet overhead, the HS window and the receiver are not checked.</span>
  <span data-msg="link_margin_short" hidden>The lane rate is below the design target R_line × (1 + margin) (an assumption, see §2).</span>
</div>

## 5. Python

[`examples/python/sensor_timing.py`](../../../examples/python/sensor_timing.py) implements (3.1)–(3.13) with the same rules as the calculator (input checks, clock basis, VTS range and step, payload estimate) and prints the table above. With no arguments it prints the examples; with arguments it checks one mode. Its default is 2 lanes, as in the calculator.

```bash
python examples/python/sensor_timing.py
python examples/python/sensor_timing.py --pix 74.25e6 --hts 2200 --vts 1125 \
    --width 1920 --height 1080 --bpp 10 --lanes 2 --fps 25
```

A minimal stand-alone version of (3.7) and (3.8) (the script itself works on a `Mode` object and also checks the VTS range):

```python
import math

def fps(pixel_rate, hts, vts):
    """Eq. (3.7): frame rate in frames/s. hts in pixel periods, vts in lines."""
    return pixel_rate / (hts * vts)

def vts_for_fps(pixel_rate, hts, target_fps):
    """Eq. (3.8): smallest VTS whose frame rate does not exceed the target.
    The caller must still check H + VBLANK_min <= VTS <= VTS_max and the step."""
    if not (math.isfinite(target_fps) and target_fps > 0):
        raise ValueError("target_fps must be finite and > 0")
    x = pixel_rate / (hts * target_fps)
    if not math.isfinite(x):
        raise ValueError("target_fps too small: VTS not representable")
    vts = max(1, math.ceil(x))
    # correct floating-point rounding with the same expression as fps()
    while vts > 1 and fps(pixel_rate, hts, vts - 1) <= target_fps:
        vts -= 1
    while fps(pixel_rate, hts, vts) > target_fps:
        vts += 1
    return vts

print(fps(74.25e6, 2200, 1125))          # 30.0  (CTA-861 VIC 34, theory)
print(vts_for_fps(74.25e6, 2200, 25))    # 1350
```

The two loops make the result follow the contract exactly as `fps()` computes it: floating-point noise such as 1350.0000000000002 does not add a line, and a target just below 25 fps (for example 33750 / 1350.0000000005) gives 1351, not 1350.

## 6. Reproducing the frame rate on hardware

1. Stream for at least a few hundred frames and read the buffer timestamps (V4L2 `struct v4l2_buffer` timestamp, or the ISP's start-of-frame timestamps).
2. Compute the mean frame period from the timestamps and compare it with (3.6). Use the mean, not the first frames: AE and the pipeline may still be settling.
3. Read back HTS/VTS from the sensor registers while streaming. If the measured period differs from (3.6) by a fixed ratio, the pixel rate, the clock that HTS counts or the active size used for the blanking is wrong (03.1, 03.2). If it varies with exposure, the sensor or the 3A loop is extending VTS (03.9).

## References

1. Linux DRM EDID code, CTA-861 mode table (VIC 34: 74.25 MHz, 2200 × 1125; VIC 95: 297 MHz, 4400 × 2250): <https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_edid.c>
2. Linux driver `imx219.c` (pixel rate 182.4 Mpixel/s, minimum line length 3448, 1080p default frame length 1763, minimum VBLANK 32, maximum frame length 0xfffe, link frequency 456 MHz): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
3. Linux kernel source, `drivers/media/i2c/ccs-pll.c` (check "device does not support derating" when `pixel_rate_pixel_array > pixel_rate_csi`; flags `CCS_PLL_FLAG_FIFO_DERATING`, `CCS_PLL_FLAG_FIFO_OVERRATING`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
4. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
5. MIPI Alliance, *CSI-2* and *D-PHY*: <https://www.mipi.org/specifications/csi-2>, <https://www.mipi.org/specifications/d-phy>

---

[← Previous: 03.2 Line and Frame Timing](02_Line_and_Frame_Timing.md) | [03 Sensor Timing](README.md) | [Next: 03.4 Exposure and Readout →](04_Exposure_and_Readout.md)
