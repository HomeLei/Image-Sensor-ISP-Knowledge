"""Sensor timing calculator (chapter 03 Sensor Timing).

Computes line time, frame rate, rolling-shutter readout time, exposure range
and the MIPI CSI-2 D-PHY payload rates of one sensor mode, with the same rules
as the browser calculator in chapter 03.3
(overrides/javascripts/sensor-timing-calculator.js).

All numbers printed by this script are THEORETICAL results of the formulas in
chapter 03. The link check is a bandwidth ESTIMATE of the payload, not a
hardware verification: packet headers, LP<->HS switching, the usable HS
window, the transmitter's buffering and the receiver are not modelled.

The example parameter sets are:

  * "1080p30 (CTA-861 VIC 34)"  - standard video timing, 74.25 MHz, 2200 x 1125
  * "4K30 (CTA-861 VIC 95)"     - standard video timing, 297 MHz, 4400 x 2250
  * "2560x1440p60"              - parameters chosen for illustration only
  * "IMX219 1080p (Linux driver)" - constants from the mainline Linux imx219
    driver source (pixel rate, minimum line length, default frame length,
    minimum VBLANK, maximum frame length, link frequency); not a datasheet
    and not a measurement
  * "IMX219 1640x1232 binned (Linux driver)" - V4L2 control-domain values of
    the same driver (PIXEL_RATE x 2, VBLANK step 2); clock basis "control"

None of them is a register configuration of a real sensor. Display timings
(CTA-861) have small horizontal blanking; real sensors often need more.

Payload rates per lane (eq. 3.9, 3.10):
  R_avg  = W * (H + N_emb) * FPS * bpp / lanes   frame-average payload
  R_line = W * bpp / (lanes * T_line)             line-average payload
  R_pix  = f_pix * bpp / lanes                    active streaming rate
R_avg is a necessary condition for every link judgement. R_line and R_pix
need f_pix and HTS of the physical pixel array (clock basis "array"); with a
normalised control-domain pixel rate (basis "control", for example V4L2
PIXEL_RATE scaled by binning) only the frame time and R_avg are used.
The overhead margin (default 20 %, an engineering assumption) gives a design
target R_line x (1 + margin); it is reported, never used as a pass.

Usage:
    python sensor_timing.py                 # print the example table
    python sensor_timing.py --pix 74.25e6 --hts 2200 --vts 1125 \\
        --width 1920 --height 1080 --bpp 10 --lanes 2 --exp-lines 1000 --fps 25
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Optional

MAX_INT = 2**53 - 1   # largest integer the browser calculator represents exactly
MAX_LANES = 4         # model domain of this calculator (D-PHY, 1-4 data lanes)


@dataclass
class Mode:
    name: str
    pixel_rate: float      # f_pix [pixel/s] (the clock HTS counts)
    hts: int               # line length [pixel periods] = width + HBLANK
    vts: int               # frame length [lines]        = height + VBLANK
    width: int             # active width [pixels] (size the blanking refers to)
    height: int            # active height [lines]
    bpp: int = 10          # bits per pixel on the CSI-2 bus (RAW10 -> 10)
    lanes: int = 2         # number of CSI-2 data lanes
    exp_lines: float = 0   # coarse exposure [lines]; 0 -> use the maximum
    exp_margin: float = 4  # lines by which exposure must stay below VTS (sensor specific!)
    overhead: float = 0.2  # design margin on R_line (assumption)
    emb_lines: int = 0     # extra transmitted lines per frame, same width/bpp assumed
    min_vblank: int = 0    # minimum VBLANK [lines] (sensor specific)
    vts_max: Optional[int] = None  # maximum VTS [lines] (register limit)
    vts_step: int = 1      # VBLANK step [lines]; VTS = H + min_vblank + k * step
    basis: str = "array"   # "array" (physical) or "control" (normalised, e.g. V4L2)
    label: str = "theory"


# ---------------------------------------------------------------- formulas
def line_time(m: Mode) -> float:
    """Eq. (3.5): T_line = HTS / f_pix  [s]."""
    return m.hts / m.pixel_rate


def frame_time(m: Mode) -> float:
    """Eq. (3.6): T_frame = VTS * T_line  [s]."""
    return m.vts * line_time(m)


def fps(m: Mode) -> float:
    """Eq. (3.7): FPS = f_pix / (HTS * VTS)  [frame/s]."""
    return m.pixel_rate / (m.hts * m.vts)


def bus_pixel_rate(link_freq_hz: float, lanes: int, bpp: int, k: int = 16) -> float:
    """Eq. (3.2), Linux tx-rx.rst: pixel_rate = link_freq * 2 * lanes * 16 / k / bpp.

    k = 16 for D-PHY. The Linux guide gives k = 7 for C-PHY: that is the
    6-wirestate 16b/7s encoding, with "lanes" counting trios; C-PHY v3.0 and
    later also define an 18-wirestate 32b/9s encoding, which this formula
    does not cover.
    """
    return link_freq_hz * 2 * lanes * 16 / k / bpp


def vts_for_target(pix: float, hts: int, target: float, vmin: int, step: int = 1):
    """Eq. (3.8): smallest VTS >= vmin on the grid vmin + k*step whose frame
    rate pix / (hts * VTS) does not exceed the target (the target is an upper
    bound). The comparison uses the same expression as the reported frame
    rate. Returns (vts, capped) or None when VTS is not representable.
    capped = True: the target is above the maximum frame rate, vmin is used.
    """
    x = pix / (hts * target)
    if not math.isfinite(x) or x > MAX_INT:
        return None
    c = max(1, math.ceil(x))
    while c > 1 and pix / (hts * (c - 1)) <= target:
        c -= 1
    while pix / (hts * c) > target:
        c += 1
    capped = c < vmin
    if capped:
        c = vmin
    if step > 1:
        c = vmin + -(-(c - vmin) // step) * step
    return None if c > MAX_INT else (c, capped)


# ------------------------------------------------- calculator (mirror of JS)
# field -> (rule, optional, unit scale)
_FIELDS = {
    "pix": ("pos", False, 1e6), "hts": ("int", False, None), "vts": ("int", False, None),
    "w": ("int", False, None), "h": ("int", False, None), "exp": ("nonneg", False, None),
    "margin": ("nonneg", False, None), "minvb": ("int0", True, None),
    "vtsmax": ("int", True, None), "vtsstep": ("int", True, None),
    "fps": ("pos", True, None), "basis": ("basis", True, None),
    "bpp": ("int", False, None), "lanes": ("lanes", False, None),
    "emb": ("int0", True, None), "link": ("pos", True, 1e6), "ovh": ("nonneg", False, None),
}


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _is_int(x) -> bool:
    return _is_num(x) and math.isfinite(x) and float(x).is_integer() and abs(x) <= MAX_INT


def validate_fields(p: dict) -> list[str]:
    """Names of invalid calculator fields (same rules as validate() in the JS)."""
    bad = []
    for k, (rule, optional, scale) in _FIELDS.items():
        x = p.get(k)
        if x is None or x == "" or (isinstance(x, float) and math.isnan(x)):
            if not optional:
                bad.append(k)
            continue
        if rule == "basis":
            if x not in ("array", "control"):
                bad.append(k)
            continue
        if not _is_num(x) or not math.isfinite(x):
            bad.append(k)
            continue
        ok = {"int": _is_int(x) and x > 0,
              "int0": _is_int(x) and x >= 0,
              "lanes": _is_int(x) and 1 <= x <= MAX_LANES,
              "pos": x > 0, "nonneg": x >= 0}[rule]
        if ok and scale and not math.isfinite(x * scale):
            ok = False   # overflow after unit conversion
        if not ok:
            bad.append(k)
    return bad


def _given(p, k) -> bool:
    x = p.get(k)
    return _is_num(x) and math.isfinite(x)


def compute(p: dict) -> dict:
    """Mirror of compute() in sensor-timing-calculator.js.

    p uses the calculator's fields and units (pix in Mpixel/s, link in MHz,
    ovh in %, basis "array"/"control"); None means an empty field. Returns
    {"invalid", "v", "notes"} with the same keys as the JS function; values in
    SI units, None for an output that is not available. Note levels are
    "err", "warn" and "info"; there is deliberately no "ok" level.
    """
    invalid = validate_fields(p)
    if invalid:
        return {"invalid": invalid, "v": {}, "notes": [["err", "invalid"]]}

    pix = p["pix"] * 1e6
    hts, vts, w, h = int(p["hts"]), int(p["vts"]), int(p["w"]), int(p["h"])
    emb = int(p["emb"]) if _given(p, "emb") else 0
    exp, margin = p["exp"], p["margin"]
    minvb = int(p["minvb"]) if _given(p, "minvb") else 0
    step = int(p["vtsstep"]) if _given(p, "vtsstep") else 1
    basis = p.get("basis") or "array"
    bpp, lanes, ovh = int(p["bpp"]), int(p["lanes"]), p["ovh"] / 100
    physical = basis == "array"
    vtsmax = int(p["vtsmax"]) if _given(p, "vtsmax") else None
    notes = []
    v = {}

    v["tline"] = hts / pix                               # (3.5)
    v["tframe"] = vts * v["tline"]                       # (3.6)
    v["fps"] = pix / (hts * vts)                         # (3.7)
    v["hblank"] = hts - w                                # (3.3)
    v["vblank"] = vts - h                                # (3.4)
    v["readout"] = h * v["tline"] if physical else None  # (3.13) H physical line slots
    v["skew"] = (h - 1) * v["tline"] if physical else None
    v["duty"] = h / vts if physical else None
    v["exptime"] = exp * v["tline"]                      # (3.11)
    v["maxexp"] = v["maxexptime"] = None
    vmin = h + minvb
    v["fps_max"] = pix / (hts * vmin)
    v["flk50"] = 0.01 / v["tline"]                       # (3.22)
    v["flk60"] = (1 / 120) / v["tline"]

    geom_err = False
    if hts < w or vts < h:
        notes.append(["err", "blank_negative"])
        geom_err = True
    elif v["vblank"] < minvb:
        notes.append(["warn", "vblank_min"])
    elif (vts - vmin) % step != 0:
        notes.append(["warn", "vts_step"])
    if vtsmax is not None and vts > vtsmax:
        notes.append(["err", "vts_over_max"])
        geom_err = True
    if margin >= vts:
        notes.append(["err", "margin_ge_vts"])
    else:
        v["maxexp"] = vts - margin                       # (3.12)
        v["maxexptime"] = v["maxexp"] * v["tline"]
        if exp > v["maxexp"]:
            notes.append(["warn", "exp_over"])
    if (w * bpp) % 8 != 0:
        notes.append(["warn", "packing"])
    if not physical:
        notes.append(["info", "basis_control"])

    v["vts_target"] = v["fps_target"] = None
    if _given(p, "fps") and not geom_err:
        t = vts_for_target(pix, hts, p["fps"], vmin, step)
        if t is None:
            notes.append(["err", "fps_out_of_range"])
        elif vtsmax is not None and t[0] > vtsmax:
            notes.append(["err", "fps_too_low"])
        else:
            v["vts_target"] = t[0]
            v["fps_target"] = pix / (hts * t[0])
            if t[1]:
                notes.append(["warn", "fps_capped"])
            if exp + margin > t[0]:
                notes.append(["warn", "exp_limits_target"])

    htx = h + emb
    v["mipi_avg"] = None if geom_err else w * htx * v["fps"] * bpp / lanes  # (3.9)
    for k in ("mipi_line", "mipi_pix", "mipi_req", "link_pix", "link_req"):
        v[k] = None
    line_model = physical and not geom_err and htx <= vts
    if line_model:
        v["mipi_pix"] = pix * bpp / lanes                # (3.10) active streaming rate
        v["mipi_line"] = v["mipi_pix"] * w / hts         # (3.10) line-average payload
        v["mipi_req"] = v["mipi_line"] * (1 + ovh)       # design target (assumption)
        v["link_pix"] = v["mipi_pix"] / 2                # (3.1)
        v["link_req"] = v["mipi_req"] / 2
    v["link_avg"] = None if geom_err else v["mipi_avg"] / 2
    v["lane_rate"] = v["bus_pix"] = None
    if not _given(p, "link"):
        notes.append(["info", "link_missing"])
        if physical and not geom_err and not line_model:
            notes.append(["info", "link_model_na"])
    else:
        lane = 2 * p["link"] * 1e6                       # physical lane rate (3.1)
        v["lane_rate"] = lane
        v["bus_pix"] = lane * lanes / bpp                # (3.2), D-PHY
        if geom_err:
            notes.append(["info", "link_mode_invalid"])
        elif v["mipi_avg"] - lane > v["mipi_avg"] * (2 * math.ulp(1.0)):
            notes.append(["err", "link_below_avg"])      # necessary condition
        elif not physical:
            notes.append(["info", "link_control_basis"])
        elif not line_model:
            notes.append(["info", "link_model_na"])
        else:
            if lane >= v["mipi_pix"]:
                notes.append(["info", "link_ge_pix"])
            elif lane >= v["mipi_line"]:
                notes.append(["warn", "link_ge_line"])
            else:
                notes.append(["warn", "link_ge_avg"])
            if lane < v["mipi_req"]:
                notes.append(["info", "link_margin_short"])

    if any(x is not None and not math.isfinite(x) for x in v.values()):
        return {"invalid": [], "v": {}, "notes": [["err", "out_of_range"]]}
    return {"invalid": [], "v": v, "notes": notes}


def mode_params(m: Mode, target_fps: Optional[float] = None,
                link_freq_hz: Optional[float] = None) -> dict:
    """Convert a Mode (SI units) to calculator fields (Mpixel/s, MHz, %)."""
    return {"pix": m.pixel_rate / 1e6, "hts": m.hts, "vts": m.vts, "w": m.width,
            "h": m.height, "exp": m.exp_lines, "margin": m.exp_margin,
            "minvb": m.min_vblank, "vtsmax": m.vts_max, "vtsstep": m.vts_step,
            "fps": target_fps, "basis": m.basis, "bpp": m.bpp, "lanes": m.lanes,
            "emb": m.emb_lines,
            "link": None if link_freq_hz is None else link_freq_hz / 1e6,
            "ovh": m.overhead * 100}


MESSAGES = {
    "invalid": "invalid input",
    "out_of_range": "a derived value is not finite (input out of range)",
    "blank_negative": "HTS < W or VTS < H: blanking cannot be negative; no target or link estimate",
    "vblank_min": "VBLANK is below the minimum VBLANK",
    "vts_step": "VTS is not on the VBLANK step grid H + min VBLANK + k * step",
    "vts_over_max": "VTS is above the maximum VTS; no target or link estimate",
    "margin_ge_vts": "exposure margin >= VTS: no exposure is possible",
    "exp_over": "exposure exceeds VTS - margin (clamped, rejected or VTS extended: sensor/driver specific)",
    "packing": "W x bpp is not a whole number of bytes per line: check the CSI-2 packing of this format",
    "basis_control": "control domain: equivalent line time is a control unit;"
                     " physical readout span and row skew are unavailable",
    "fps_capped": "target above the maximum FPS: smallest allowed VTS used, FPS stays below the target",
    "fps_too_low": "target FPS not reachable: VTS would be above the maximum VTS",
    "fps_out_of_range": "target FPS out of range: VTS not representable",
    "exp_limits_target": "exposure + margin > target VTS: exposure will be limited",
    "link_missing": "insufficient information: no link frequency given",
    "link_mode_invalid": "insufficient information: the sensor timing has errors",
    "link_below_avg": "lane rate < R_avg: below the frame-average payload, this mode cannot be carried",
    "link_control_basis": "lane rate >= R_avg; line-level rates need the physical array timing"
                          " (insufficient information)",
    "link_model_na": "H + N_emb > VTS: line model not applicable,"
                     " use the real packet schedule",
    "link_ge_avg": "R_avg <= lane rate < R_line: needs buffering across lines (depth not estimated)",
    "link_ge_line": "R_line <= lane rate < R_pix: needs rate smoothing within a line (TX buffering)",
    "link_ge_pix": "lane rate >= R_pix: payload estimate met without smoothing",
    "link_margin_short": "lane rate below the design target R_line x (1 + margin) (assumption)",
}


def report(m: Mode, target_fps: Optional[float] = None,
           link_freq_hz: Optional[float] = None) -> None:
    r = compute(mode_params(m, target_fps, link_freq_hz))
    v = r["v"]
    print(f"--- {m.name}  [{m.label}]")
    if r["invalid"] or not v:
        for level, key in r["notes"]:
            print(f"  [{level}] {MESSAGES[key]}" + (": " + ", ".join(r["invalid"]) if r["invalid"] else ""))
        return

    def f(x, s, d):
        return "N/A" if x is None else f"{x * s:.{d}f}"

    n_exp = m.exp_lines or v["maxexp"]
    line_label = "Equivalent Line Time" if m.basis == "control" else "Physical Line Time"
    print(f"  {line_label} = {v['tline'] * 1e6:.4f} us")
    print(f"  T_frame     = {v['tframe'] * 1e3:10.4f} ms   FPS = {v['fps']:.4f}"
          f"   (max {v['fps_max']:.4f} at VTS = H + min VBLANK {m.min_vblank})")
    print(f"  Physical Readout Span [ms] = {f(v['readout'], 1e3, 4)}")
    print(f"  First-to-last Row Skew [ms] = {f(v['skew'], 1e3, 4)}")
    if v["maxexp"] is not None:
        print(f"  exposure    = {n_exp:g} lines = {n_exp * v['tline'] * 1e3:.4f} ms"
              f"   (max {v['maxexp']:g} lines = {v['maxexptime'] * 1e3:.4f} ms,"
              f" margin {m.exp_margin:g} assumed)")
    print(f"  flicker-free step: {v['flk50']:.2f} lines (10 ms) / {v['flk60']:.2f} lines (8.33 ms)")
    print(f"  CSI-2 payload, {m.lanes} lanes RAW{m.bpp}, per lane [Mbit/s]:"
          f" R_avg {f(v['mipi_avg'], 1e-6, 2)}, R_line {f(v['mipi_line'], 1e-6, 2)},"
          f" R_pix {f(v['mipi_pix'], 1e-6, 2)},"
          f" design target R_line x {1 + m.overhead:g} {f(v['mipi_req'], 1e-6, 2)}")
    print(f"  D-PHY link_freq for these rates [MHz]: R_avg {f(v['link_avg'], 1e-6, 2)},"
          f" R_pix {f(v['link_pix'], 1e-6, 2)}, design target {f(v['link_req'], 1e-6, 2)}")
    if target_fps is not None:
        if v["vts_target"] is None:
            print(f"  VTS for {target_fps:.15g} fps: not reachable")
        else:
            print(f"  VTS for {target_fps:.15g} fps = {v['vts_target']} lines"
                  f" -> {v['fps_target']:.4f} fps")
    if link_freq_hz is not None:
        print(f"  given link_freq {link_freq_hz / 1e6:.2f} MHz -> lane {v['lane_rate'] / 1e6:.2f} Mbit/s,"
              f" bus pixel rate {v['bus_pix'] / 1e6:.2f} Mpixel/s")
    for level, key in r["notes"]:
        print(f"  [{level}] {MESSAGES[key]}")


EXAMPLES = [
    Mode("1080p30 (CTA-861 VIC 34)", 74.25e6, 2200, 1125, 1920, 1080, bpp=10, lanes=2,
         label="standard video timing, theoretical"),
    Mode("2560x1440p60", 252e6, 2800, 1500, 2560, 1440, bpp=10, lanes=4,
         label="illustrative parameters, theoretical"),
    Mode("4K30 (CTA-861 VIC 95)", 297e6, 4400, 2250, 3840, 2160, bpp=10, lanes=4,
         label="standard video timing, theoretical"),
    Mode("IMX219 1920x1080 (Linux imx219 driver constants)", 182.4e6, 3448, 1763,
         1920, 1080, bpp=10, lanes=2, exp_margin=4, min_vblank=32, vts_max=0xfffe,
         label="public driver source values, theoretical calculation"),
    Mode("IMX219 1640x1232 2x2 binned (Linux imx219, V4L2 control domain)", 364.8e6,
         3560, 1706, 1640, 1232, bpp=10, lanes=2, exp_margin=8, min_vblank=32,
         vts_max=0xfffe, vts_step=2, basis="control",
         label="public driver source values, theoretical calculation"),
]


def main(argv: Optional[list[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pix", type=float, help="pixel rate f_pix [pixel/s], e.g. 74.25e6")
    ap.add_argument("--hts", type=int, help="line length [pixel periods]")
    ap.add_argument("--vts", type=int, help="frame length [lines]")
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--bpp", type=int, default=10)
    ap.add_argument("--lanes", type=int, default=2, help="D-PHY data lanes, 1-4")
    ap.add_argument("--exp-lines", type=float, default=0,
                    help="coarse exposure in lines; zero or omitted prints the estimated maximum")
    ap.add_argument("--margin", type=float, default=4)
    ap.add_argument("--overhead", type=float, default=20, help="design margin on R_line [%%]")
    ap.add_argument("--emb-lines", type=int, default=0)
    ap.add_argument("--min-vblank", type=int, default=0)
    ap.add_argument("--vts-max", type=int)
    ap.add_argument("--vts-step", type=int, default=1, help="VBLANK step [lines]")
    ap.add_argument("--basis", choices=("array", "control"), default="array",
                    help="clock basis of --pix/--hts: physical array or (normalised) control domain")
    ap.add_argument("--fps", type=float, help="target FPS (upper bound): also print the VTS")
    ap.add_argument("--link", type=float, help="given link frequency [Hz], e.g. 456e6")
    a = ap.parse_args(argv)

    mode_args = (a.pix, a.hts, a.vts, a.width, a.height)
    if all(x is None for x in mode_args):
        if a.fps is not None or a.link is not None:
            ap.error("--fps and --link need a mode: --pix --hts --vts --width --height")
        for m in EXAMPLES:
            report(m)
        # Consistency check with the Linux imx219 driver (2-lane, RAW10):
        # link frequency 456 MHz -> bus pixel rate should equal PIXEL_RATE 182.4 Mpixel/s.
        print("\nLinux imx219 driver check: bus pixel rate at 456 MHz, 2 lanes, RAW10 ="
              f" {bus_pixel_rate(456e6, 2, 10) / 1e6:.1f} Mpixel/s (driver PIXEL_RATE 182.4)")
        return
    if any(x is None for x in mode_args):
        ap.error("give all of --pix --hts --vts --width --height, or none of them")

    m = Mode("custom", a.pix, a.hts, a.vts, a.width, a.height, a.bpp, a.lanes,
             a.exp_lines, a.margin, a.overhead / 100, a.emb_lines, a.min_vblank,
             a.vts_max, a.vts_step, a.basis, label="theoretical")
    p = mode_params(m, a.fps, a.link)
    bad = validate_fields(p)
    if bad:
        ap.error("invalid value for: " + ", ".join(bad) +
                 " (HTS, VTS, width, height, bpp, vts-step: positive integers <= 2^53-1;"
                 " lanes: 1-4; pixel rate, fps, link: finite and > 0; exposure, margin,"
                 " overhead, emb-lines, min-vblank: >= 0)")
    report(m, a.fps, a.link)


if __name__ == "__main__":
    main()
