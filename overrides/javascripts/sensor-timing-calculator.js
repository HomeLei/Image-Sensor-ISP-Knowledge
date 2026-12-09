/* Sensor Timing Calculator (chapter 03 Sensor Timing).
 *
 * One script for all three languages: the page supplies the labels and the
 * message texts (elements with data-msg), the script only computes numbers.
 * Formulas follow chapter 03, equations (3.1)-(3.22). All results are
 * theoretical. The link check is a bandwidth ESTIMATE of the payload, not a
 * hardware verification: packet headers, LP<->HS switching, the usable HS
 * window, the transmitter's buffering and the receiver are not modelled.
 *
 * Inputs are in two groups:
 *   sensor timing   pix, hts, vts, w, h, exp, margin, minvb, vtsmax, vtsstep,
 *                   fps, basis
 *   CSI-2 transfer  bpp, lanes, emb, link, ovh
 * basis = "array":   f_pix and HTS are the physical pixel-array timing, one
 *                    line period per output line (line-level rates valid);
 *         "control": f_pix and HTS are in a control domain that may be
 *                    normalised (for example V4L2 PIXEL_RATE scaled by a
 *                    binning factor): only the frame time and the
 *                    frame-average payload are used for the link.
 *
 * compute(p) is a pure function (no DOM access) so that it can be tested:
 * see tests/sensor_timing_calculator.test.js, tests/sensor_timing_vectors.json
 * and tests/sensor_timing_regression.json. The same rules are implemented in
 * examples/python/sensor_timing.py.
 */
(function (root) {
  "use strict";

  var PRESETS = {
    "1080p30": { pix: 74.25, hts: 2200, vts: 1125, w: 1920, h: 1080, exp: 1000, margin: 4, minvb: "", vtsmax: "", vtsstep: "", fps: "", basis: "array", bpp: 10, lanes: 2, emb: 0, link: "", ovh: 20 },
    "1440p60": { pix: 252, hts: 2800, vts: 1500, w: 2560, h: 1440, exp: 1000, margin: 4, minvb: "", vtsmax: "", vtsstep: "", fps: "", basis: "array", bpp: 10, lanes: 4, emb: 0, link: "", ovh: 20 },
    "2160p30": { pix: 297, hts: 4400, vts: 2250, w: 3840, h: 2160, exp: 2000, margin: 4, minvb: "", vtsmax: "", vtsstep: "", fps: "", basis: "array", bpp: 10, lanes: 4, emb: 0, link: "", ovh: 20 },
    "imx219":  { pix: 182.4, hts: 3448, vts: 1763, w: 1920, h: 1080, exp: 1000, margin: 4, minvb: 32, vtsmax: 65534, vtsstep: 1, fps: "", basis: "array", bpp: 10, lanes: 2, emb: 0, link: 456, ovh: 20 },
    // Linux imx219 driver, 1640x1232 2x2 analogue binning, 2 lanes: V4L2
    // control-domain values (PIXEL_RATE x rate_factor 2, VBLANK step 2,
    // exposure margin 4 x 2). See 03.2 and 03.8.
    "imx219_bin": { pix: 364.8, hts: 3560, vts: 1706, w: 1640, h: 1232, exp: 1000, margin: 8, minvb: 32, vtsmax: 65534, vtsstep: 2, fps: "", basis: "control", bpp: 10, lanes: 2, emb: 0, link: 456, ovh: 20 }
  };

  var MAX_INT = 9007199254740991;   // 2^53 - 1, largest exactly representable integer
  var MAX_LANES = 4;                // model domain of this calculator (D-PHY, 1-4 data lanes)

  // Field rules. "int": positive integer; "int0": integer >= 0; "pos": > 0;
  // "nonneg": >= 0; "lanes": integer 1..MAX_LANES; "basis": array|control.
  // opt: an empty field is allowed (NaN means empty). scale: unit factor that
  // must still give a finite number.
  var RULES = {
    pix: ["pos", false, 1e6], hts: ["int", false], vts: ["int", false],
    w: ["int", false], h: ["int", false], exp: ["nonneg", false],
    margin: ["nonneg", false], minvb: ["int0", true], vtsmax: ["int", true],
    vtsstep: ["int", true], fps: ["pos", true], basis: ["basis", true],
    bpp: ["int", false], lanes: ["lanes", false], emb: ["int0", true],
    link: ["pos", true, 1e6], ovh: ["nonneg", false]
  };
  var ORDER = ["pix", "hts", "vts", "w", "h", "exp", "margin", "minvb", "vtsmax",
               "vtsstep", "fps", "basis", "bpp", "lanes", "emb", "link", "ovh"];

  function isInt(x) { return isFinite(x) && Math.floor(x) === x && Math.abs(x) <= MAX_INT; }
  function empty(x) {
    return x === undefined || x === null || x === "" || (typeof x === "number" && isNaN(x));
  }

  function validate(p) {
    var bad = [];
    ORDER.forEach(function (k) {
      var x = p[k], r = RULES[k];
      if (empty(x)) { if (!r[1]) bad.push(k); return; }
      if (r[0] === "basis") { if (x !== "array" && x !== "control") bad.push(k); return; }
      if (typeof x !== "number" || !isFinite(x)) { bad.push(k); return; }
      var ok = r[0] === "int" ? (isInt(x) && x > 0)
             : r[0] === "int0" ? (isInt(x) && x >= 0)
             : r[0] === "lanes" ? (isInt(x) && x >= 1 && x <= MAX_LANES)
             : r[0] === "pos" ? x > 0
             : x >= 0;
      if (ok && r[2] && !isFinite(x * r[2])) ok = false;   // overflow after unit conversion
      if (!ok) bad.push(k);
    });
    return bad;
  }

  function given(x) { return typeof x === "number" && isFinite(x); }

  /* Smallest VTS >= vmin on the grid vmin + k*step whose frame rate
   * pix/(hts*VTS) does not exceed the target. The comparison uses the same
   * expression as the reported frame rate, so the result never exceeds the
   * target as reported. Returns {vts, capped} or null if not representable. */
  function vtsForTarget(pix, hts, target, vmin, step) {
    var x = pix / (hts * target);
    if (!isFinite(x) || x > MAX_INT) return null;
    var c = Math.max(1, Math.ceil(x));
    while (c > 1 && pix / (hts * (c - 1)) <= target) c--;
    while (pix / (hts * c) > target) c++;
    var capped = false;
    if (c < vmin) { c = vmin; capped = true; }
    if (step > 1) c = vmin + Math.ceil((c - vmin) / step) * step;
    return c > MAX_INT ? null : { vts: c, capped: capped };
  }

  /* p: numbers, pix in Mpixel/s, link in MHz, ovh in %, fps in frame/s,
   * basis "array" (default) or "control". Empty optional fields are NaN (or
   * missing). Returns { invalid: [keys], v: {values in SI units}, notes: [[level, key]] }.
   * Levels: "err", "warn", "info". There is deliberately no "ok" level. */
  function compute(p) {
    var res = { invalid: validate(p), v: {}, notes: [] };
    if (res.invalid.length) { res.notes.push(["err", "invalid"]); return res; }

    var v = res.v, notes = res.notes;
    var pix = p.pix * 1e6, hts = p.hts, vts = p.vts, w = p.w, h = p.h,
        emb = given(p.emb) ? p.emb : 0, exp = p.exp, margin = p.margin,
        minvb = given(p.minvb) ? p.minvb : 0, step = given(p.vtsstep) ? p.vtsstep : 1,
        basis = empty(p.basis) ? "array" : p.basis, bpp = p.bpp, lanes = p.lanes,
        ovh = p.ovh / 100, physical = basis === "array";

    v.tline = hts / pix;                       // (3.5)
    v.tframe = vts * v.tline;                  // (3.6)
    v.fps = pix / (hts * vts);                 // (3.7)
    v.hblank = hts - w;                        // (3.3)
    v.vblank = vts - h;                        // (3.4)
    v.readout = physical ? h * v.tline : NaN;  // (3.13) H physical line slots
    v.skew = physical ? (h - 1) * v.tline : NaN;
    v.duty = physical ? h / vts : NaN;
    v.exptime = exp * v.tline;                 // (3.11)
    v.maxexp = NaN; v.maxexptime = NaN;
    var vmin = h + minvb;
    v.fps_max = pix / (hts * vmin);
    v.flk50 = 0.01 / v.tline;                  // (3.22), 1 / (2 f_mains)
    v.flk60 = (1 / 120) / v.tline;

    // ---- sensor timing checks
    var geomErr = false;
    if (hts < w || vts < h) { notes.push(["err", "blank_negative"]); geomErr = true; }
    else {
      if (v.vblank < minvb) notes.push(["warn", "vblank_min"]);
      else if ((vts - vmin) % step !== 0) notes.push(["warn", "vts_step"]);
    }
    if (given(p.vtsmax) && vts > p.vtsmax) { notes.push(["err", "vts_over_max"]); geomErr = true; }
    if (margin >= vts) notes.push(["err", "margin_ge_vts"]);
    else {
      v.maxexp = vts - margin;                 // (3.12)
      v.maxexptime = v.maxexp * v.tline;
      if (exp > v.maxexp) notes.push(["warn", "exp_over"]);
    }
    if ((w * bpp) % 8 !== 0) notes.push(["warn", "packing"]);
    if (!physical) notes.push(["info", "basis_control"]);

    // ---- (3.8) VTS for a target frame rate (an upper bound on the FPS)
    v.vts_target = NaN; v.fps_target = NaN;
    if (given(p.fps) && !geomErr) {
      var t = vtsForTarget(pix, hts, p.fps, vmin, step);
      if (t === null) notes.push(["err", "fps_out_of_range"]);
      else if (given(p.vtsmax) && t.vts > p.vtsmax) notes.push(["err", "fps_too_low"]);
      else {
        v.vts_target = t.vts;
        v.fps_target = pix / (hts * t.vts);
        if (t.capped) notes.push(["warn", "fps_capped"]);
        if (exp + margin > t.vts) notes.push(["warn", "exp_limits_target"]);
      }
    }

    // ---- MIPI CSI-2 D-PHY payload rates per lane (3.1), (3.2), (3.9), (3.10)
    var htx = h + emb;
    v.mipi_avg = geomErr ? NaN : w * htx * v.fps * bpp / lanes;  // (3.9)
    v.mipi_line = NaN; v.mipi_pix = NaN; v.mipi_req = NaN; v.link_pix = NaN; v.link_req = NaN;
    var lineModel = physical && !geomErr && htx <= vts;
    if (lineModel) {
      v.mipi_pix = pix * bpp / lanes;                    // (3.10) active streaming rate
      v.mipi_line = v.mipi_pix * w / hts;                // (3.10) line-average payload = W bpp / (N T_line)
      v.mipi_req = v.mipi_line * (1 + ovh);              // design target (assumption)
      v.link_pix = v.mipi_pix / 2;                       // (3.1)
      v.link_req = v.mipi_req / 2;
    }
    v.link_avg = v.mipi_avg / 2;
    v.lane_rate = NaN; v.bus_pix = NaN;
    if (!given(p.link)) {
      notes.push(["info", "link_missing"]);
      if (physical && !geomErr && !lineModel) notes.push(["info", "link_model_na"]);
    }
    else {
      var lane = 2 * p.link * 1e6;                       // physical lane rate (3.1)
      v.lane_rate = lane;
      v.bus_pix = lane * lanes / bpp;                    // (3.2), D-PHY
      if (geomErr) notes.push(["info", "link_mode_invalid"]);
      // Treat differences of at most two relative machine epsilons as equality.
      else if (v.mipi_avg - lane > v.mipi_avg * (2 * Number.EPSILON))
        notes.push(["err", "link_below_avg"]);
      else if (!physical) notes.push(["info", "link_control_basis"]);
      else if (!lineModel) notes.push(["info", "link_model_na"]);
      else {
        if (lane >= v.mipi_pix) notes.push(["info", "link_ge_pix"]);
        else if (lane >= v.mipi_line) notes.push(["warn", "link_ge_line"]);
        else notes.push(["warn", "link_ge_avg"]);
        if (lane < v.mipi_req) notes.push(["info", "link_margin_short"]);
      }
    }

    // ---- no infinite result may be shown
    var over = Object.keys(v).some(function (k) {
      return typeof v[k] === "number" && !isNaN(v[k]) && !isFinite(v[k]);
    });
    if (over) { res.v = {}; res.notes = [["err", "out_of_range"]]; }
    return res;
  }

  // ---------------------------------------------------------------- DOM part
  function fmt(x, d) {
    if (typeof x !== "number" || !isFinite(x)) return "–";
    return x.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  }

  var DECIMAL = /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/;

  // output key -> [scale, decimals]
  var OUT = {
    tline: [1e6, 4], tframe: [1e3, 4], fps: [1, 4], hblank: [1, 0], vblank: [1, 0],
    readout: [1e3, 4], skew: [1e3, 4], duty: [100, 1], exptime: [1e3, 4], maxexp: [1, 0],
    maxexptime: [1e3, 4], vts_target: [1, 0], fps_target: [1, 4], fps_max: [1, 4],
    flk50: [1, 2], flk60: [1, 2], mipi_avg: [1e-6, 2], mipi_pix: [1e-6, 2],
    mipi_line: [1e-6, 2], mipi_req: [1e-6, 2], link_avg: [1e-6, 2], link_pix: [1e-6, 2],
    link_req: [1e-6, 2], lane_rate: [1e-6, 2], bus_pix: [1e-6, 2]
  };

  function setup(el) {
    function inp(k) { return el.querySelector('[data-k="' + k + '"]'); }
    function msg(k) { var e = el.querySelector('[data-msg="' + k + '"]'); return e ? e.textContent : k; }
    function label(k) {
      var i = inp(k), l = i && i.closest("label");
      return l ? l.firstChild.textContent.trim() : k;
    }

    function read() {
      var p = {};
      ORDER.forEach(function (k) {
        var i = inp(k);
        if (!i) { p[k] = NaN; return; }
        if (i.tagName === "SELECT") { p[k] = i.value; return; }
        // The fields are text inputs (inputmode="decimal"): a number input
        // would hide unparsable text such as "1e" as an empty value, which
        // could not be told apart from an empty optional field. Anything
        // that is not a plain decimal number is kept as a string so that
        // validate() rejects it. badInput is still checked in case a page
        // uses number inputs.
        if (i.validity && i.validity.badInput) { p[k] = "bad"; return; }
        var s = String(i.value).trim();
        p[k] = s === "" ? NaN : (DECIMAL.test(s) ? Number(s) : s);
      });
      return p;
    }

    function render() {
      var p = read(), r = compute(p);
      el.querySelector("[data-line-time-label]").textContent =
        msg(p.basis === "control" ? "line_time_control" : "line_time_array");
      Object.keys(OUT).forEach(function (k) {
        var e = el.querySelector('[data-o="' + k + '"]');
        if (!e) return;
        var value = r.v[k];
        e.textContent = typeof value === "number" && isNaN(value) && e.hasAttribute("data-na")
          ? "N/A" : fmt(value * OUT[k][0], OUT[k][1]);
      });
      ORDER.forEach(function (k) {
        var i = inp(k);
        if (i) i.classList.toggle("tc-bad", r.invalid.indexOf(k) >= 0);
      });
      var box = el.querySelector("[data-o=notes]");
      box.innerHTML = "";
      r.notes.forEach(function (n) {
        var t = msg(n[1]);
        if (n[1] === "invalid") t += " " + r.invalid.map(label).join(", ");
        var q = document.createElement("p");
        q.className = "tc-note tc-" + n[0];
        q.textContent = t;
        box.appendChild(q);
      });
    }

    el.querySelectorAll("[data-preset]").forEach(function (b) {
      b.addEventListener("click", function () {
        var p = PRESETS[b.getAttribute("data-preset")];
        Object.keys(p).forEach(function (k) { if (inp(k)) inp(k).value = p[k]; });
        render();
      });
    });
    el.querySelectorAll("input, select").forEach(function (e) {
      e.addEventListener("input", render);
      e.addEventListener("change", render);
    });
    render();
  }

  function init() {
    document.querySelectorAll("[data-timing-calculator]").forEach(function (el) {
      if (!el.dataset.ready) { el.dataset.ready = "1"; setup(el); }
    });
  }

  var api = { compute: compute, validate: validate, PRESETS: PRESETS, ORDER: ORDER };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root) root.SensorTimingCalc = api;

  if (typeof document !== "undefined") {
    if (typeof document$ !== "undefined") document$.subscribe(init);
    else document.addEventListener("DOMContentLoaded", init);
  }
})(typeof window !== "undefined" ? window : null);
