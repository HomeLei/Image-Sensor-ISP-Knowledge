/* Browser integration test of the Sensor Timing Calculator (chapter 03.3).
 *
 * Runs on a built chapter 03.3 page (any language) and drives the real HTML
 * controls: preset buttons, text inputs, the clock-basis select, the output
 * table and the notes. It checks what the pure-function tests cannot:
 * unparsable text in an optional field, preset wiring, message texts present
 * for every key the script can emit, and that no "ok" note is ever shown.
 *
 * Usage: open .../03_Sensor_Timing/03_Frame_Rate/ (en, zh-CN or ko-KR), run
 * this file in the page (DevTools console or an automation tool). It returns
 * and stores window.SENSOR_TIMING_DOM_RESULT = {passed, failed, failures}.
 */
(function () {
  "use strict";
  var el = document.querySelector("[data-timing-calculator]");
  var passed = 0, failures = [];
  function check(name, ok, detail) { if (ok) passed++; else failures.push(name + ": " + detail); }
  function inp(k) { return el.querySelector('[data-k="' + k + '"]'); }
  function set(k, v) {
    var i = inp(k); i.value = v;
    i.dispatchEvent(new Event("input", { bubbles: true }));
    i.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function out(k) { return el.querySelector('[data-o="' + k + '"]').textContent; }
  function preset(n) { el.querySelector('[data-preset="' + n + '"]').click(); }
  function notes() { return [].slice.call(el.querySelectorAll("[data-o=notes] p")); }
  function msg(k) { var m = el.querySelector('[data-msg="' + k + '"]'); return m ? m.textContent : null; }
  function hasNote(k) { var t = msg(k); return notes().some(function (p) { return p.textContent.indexOf(t) === 0; }); }
  function noOk(name) { check(name + " [no ok note]", el.querySelectorAll(".tc-ok").length === 0, "tc-ok shown"); }

  if (!el) return { passed: 0, failed: 1, failures: ["no calculator on this page"] };

  var KEYS = ["invalid", "out_of_range", "blank_negative", "vblank_min", "vts_step", "vts_over_max",
              "margin_ge_vts", "exp_over", "packing", "basis_control", "line_time_array",
              "line_time_control", "fps_capped", "fps_too_low",
              "fps_out_of_range", "exp_limits_target", "link_missing", "link_mode_invalid",
              "link_below_avg", "link_control_basis", "link_model_na", "link_ge_avg", "link_ge_line",
              "link_ge_pix", "link_margin_short"];
  KEYS.forEach(function (k) { check("message " + k, !!msg(k), "missing data-msg"); });
  window.SensorTimingCalc.ORDER.forEach(function (k) {
    var i = inp(k);
    check("field " + k, !!i, "missing");
    if (i && i.tagName === "INPUT") check("field " + k + " is text", i.type === "text", i.type);
  });

  preset("1080p30");
  check("preset 1080p30 fps", out("fps") === "30.0000", out("fps"));
  check("preset 1080p30 link_missing", hasNote("link_missing"), "no note");
  noOk("1080p30");

  // unparsable text in an optional field must be rejected, not treated as empty
  ["1e", "0x10", "--", "1,5", "Infinity"].forEach(function (s) {
    set("fps", s);
    check("fps '" + s + "' marked", inp("fps").classList.contains("tc-bad"), "not marked");
    check("fps '" + s + "' no result", out("fps") === "–", out("fps"));
    check("fps '" + s + "' invalid note", hasNote("invalid"), "no invalid note");
  });
  set("fps", "");
  check("empty optional field accepted", !inp("fps").classList.contains("tc-bad") && out("fps") === "30.0000", out("fps"));

  // Bandwidth: lane rate below the frame-average payload
  preset("1080p30"); set("emb", "300"); set("link", "190");
  check("Frame payload: R_avg", out("mipi_avg") === "397.44", out("mipi_avg"));
  check("Frame payload: below avg", hasNote("link_below_avg"), "no note");
  check("Frame payload: error level", notes().some(function (p) { return p.classList.contains("tc-err"); }), "no tc-err");
  noOk("Below frame payload floor");
  ["190", "198.72", ""].forEach(function (link) {
    set("link", link);
    check("Frame payload floor at link " + (link || "unset"), out("mipi_avg") === "397.44" &&
          out("link_avg") === "198.72", out("mipi_avg") + " / " + out("link_avg"));
    ["mipi_line", "mipi_pix", "mipi_req", "link_pix", "link_req"].forEach(function (key) {
      check("Unavailable line-model output " + key + " at link " + (link || "unset"), out(key) === "N/A", out(key));
    });
  });
  check("Line-model explanation with no link frequency", hasNote("link_model_na") &&
        hasNote("link_missing"), "missing note");

  // Clock basis: control-domain preset
  preset("imx219_bin");
  check("Clock basis: basis select", inp("basis").value === "control", inp("basis").value);
  check("Clock basis: frame time", out("tframe") === "16.6485", out("tframe"));
  check("Clock basis: no R_line", out("mipi_line") === "N/A", out("mipi_line"));
  check("Clock basis: no R_pix", out("mipi_pix") === "N/A", out("mipi_pix"));
  check("Clock basis: control note", hasNote("link_control_basis"), "no note");
  check("Equivalent control-domain line time", out("tline") === "9.7588" &&
        el.querySelector("[data-line-time-label]").textContent === msg("line_time_control"), out("tline"));
  ["readout", "skew", "duty"].forEach(function (key) {
    check("Unavailable physical output in control domain: " + key, out(key) === "N/A", out(key));
  });
  set("basis", "array");
  check("Clock basis: array basis gives R_pix", out("mipi_pix") === "1,824.00", out("mipi_pix"));
  check("Physical line-time label restored",
        el.querySelector("[data-line-time-label]").textContent === msg("line_time_array"), "label");

  // Target VTS: step grid and upper bound
  preset("imx219_bin"); set("fps", "75");
  check("Target frame rate: VTS", out("vts_target") === "1,368", out("vts_target"));
  preset("1080p30"); set("fps", "40");
  check("Target frame rate: capped VTS", out("vts_target") === "1,080", out("vts_target"));
  check("Target frame rate: capped note", hasNote("fps_capped"), "no note");

  // Invalid inputs: geometry error stops the link estimate; margin >= VTS
  preset("1080p30"); set("hts", "1900"); set("link", "500");
  check("Invalid input: mode invalid", hasNote("link_mode_invalid"), "no note");
  check("Invalid input: no frame-average estimate with invalid geometry", out("mipi_avg") === "N/A" &&
        out("link_avg") === "N/A", out("mipi_avg") + " / " + out("link_avg"));
  noOk("Invalid timing geometry");
  preset("1080p30"); set("margin", "1200");
  check("Invalid input: margin", hasNote("margin_ge_vts") && out("maxexp") === "–", out("maxexp"));
  preset("1080p30"); set("lanes", "5");
  check("Invalid input: lanes 5", inp("lanes").classList.contains("tc-bad"), "not marked");
  preset("1080p30"); set("pix", "1e308");
  check("Invalid input: pix overflow", inp("pix").classList.contains("tc-bad") && out("fps") === "–", out("fps"));

  preset("1080p30");
  var result = { passed: passed, failed: failures.length, failures: failures };
  window.SENSOR_TIMING_DOM_RESULT = result;
  return result;
})();
