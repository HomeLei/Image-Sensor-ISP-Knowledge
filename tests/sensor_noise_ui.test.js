/* Plot-domain tests for the chapter 04 page calculators (sensor-noise-ui.js).
 * The UI file exports its pure tool definitions under Node; no DOM is needed.
 * Run: node tests/sensor_noise_ui.test.js
 */
"use strict";
const assert = require("node:assert/strict");
const api = require("../overrides/javascripts/sensor-noise-calculator.js");
globalThis.SensorNoiseCalculator = api;
const ui = require("../overrides/javascripts/sensor-noise-ui.js");

const tool = ui.TOOLS.normalize_exposure;
let cases = 0;

function close(a, b, msg) {
  assert.ok(typeof a === "number" && Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)), `${msg}: ${a} != ${b}`);
}

// Same field keys as the page form; build() turns them into core parameters.
function form(over) {
  return Object.assign({ op: "digital_scale", a: 0.5, b: 4, k: 4, bs: 4, N: 4, ind: true, d: 2,
                         bl: 0, w: 4095, rq: false, rqi: true, x: 100 }, over);
}
function chartFor(over) {
  const p = tool.build(form(over));
  const r = tool.call(api, p);
  return { p, r, c: tool.chart(api, p, r) };
}
function lastOf(a) { return a[a.length - 1]; }

// Every curve: increasing x, first point > 0, last point exactly at its own clip level,
// no sample beyond it, and the plotted values equal a x + b of that curve.
function checkCurve(s, top, a, b, label) {
  assert.ok(s.xs.length >= 2, label + " has samples");
  assert.equal(lastOf(s.xs), top, label + " ends at its clip level");
  assert.ok(s.xs.every((x, i) => x > 0 && x <= top && (i === 0 || x > s.xs[i - 1])), label + " stays inside (0, top]");
  s.xs.forEach((x, i) => close(s.ys[i], a * x + b, `${label} value at x=${x}`));
}

// 1. k > 1 with BL = 0: before ends at W, after at k W (the reported defect: before was drawn to k W).
{
  const { c, r } = chartFor({ k: 4, bl: 0 });
  assert.deepEqual(c.domains, { before: 4095, after: 16380 });
  checkCurve(c.series[0], 4095, 0.5, 4, "k=4 before");
  checkCurve(c.series[1], 16380, 2, 64, "k=4 after");
  assert.equal(r.v.clip_level_dn, 16380);
  assert.ok(Math.max(...c.series[0].xs) < 8190, "no before sample at 8190 DN");
  cases++;
}
// 2. k > 1, 1 and 0 < k < 1 with non-zero black level: before always ends at W - BL.
for (const [k, after] of [[4, 15356], [1, 3839], [0.25, 959.75]]) {
  const { c } = chartFor({ k, bl: 256 });
  assert.deepEqual(c.domains, { before: 3839, after });
  checkCurve(c.series[0], 3839, 0.5, 4, `k=${k} before`);
  checkCurve(c.series[1], after, 0.5 * k, 4 * k * k, `k=${k} after`);
  // end markers sit on the two curve ends
  assert.deepEqual(c.series[2].xs, [3839, after]);
  close(c.series[2].ys[0], 0.5 * 3839 + 4, `k=${k} before end marker`);
  close(c.series[2].ys[1], 0.5 * k * after + 4 * k * k, `k=${k} after end marker`);
  assert.ok(c.note[0].includes("3,839") && c.note[0].includes(after.toLocaleString("en-US")), `k=${k} note`);
  cases++;
}
// 3. Short exposure rescale: the input curve uses the short exposure's own b.
{
  const { c } = chartFor({ op: "exposure_rescale", k: 4, b: 9, bs: 4, bl: 64 });
  checkCurve(c.series[0], 4031, 0.5, 4, "rescale before (b_short)");
  checkCurve(c.series[1], 16124, 2, 64, "rescale after");
  cases++;
}
// 4. Average and sum of N frames: the clip level of the output.
{
  const avg = chartFor({ op: "average_N", N: 4 }).c, sum = chartFor({ op: "sum_N", N: 4 }).c;
  assert.deepEqual(avg.domains, { before: 4095, after: 4095 });
  checkCurve(avg.series[1], 4095, 0.125, 1, "average_N after");
  assert.deepEqual(sum.domains, { before: 4095, after: 16380 });
  checkCurve(sum.series[1], 16380, 0.5, 16, "sum_N after");
  cases++;
}
// 5. Black-level error: target clip threshold W - BL - delta; no valid output range is drawn empty.
{
  const { c } = chartFor({ op: "bl_error", d: 2, bl: 256 });
  assert.deepEqual(c.domains, { before: 3839, after: 3837 });
  checkCurve(c.series[1], 3837, 0.5, 5, "bl_error after");
  const big = chartFor({ op: "bl_error", d: 5000, bl: 0 }).c;
  assert.equal(big.series[1].xs.length, 0, "no after curve without a valid range");
  assert.deepEqual(big.series[2].xs, [4095]);
  assert.ok(big.note[0].includes("no valid range"));
  cases++;
}
// 6. Requantization without declared independence: after values are N/A, nothing is drawn as valid.
{
  const { c, r } = chartFor({ rq: true, rqi: false });
  assert.equal(r.v.b_prime_dn2, null);
  assert.ok(c.series[1].ys.every(y => y === null), "after curve is N/A");
  assert.deepEqual(c.series[2].ys.length, 2);
  const indep = chartFor({ rq: true, rqi: true }).c;
  checkCurve(indep.series[1], 16380, 2, 64 + 1 / 12, "requantized after");
  cases++;
}
// 7. normalize_unit: no DN chart, explanatory note; normalized clip level shown in the table.
{
  const { c, r } = chartFor({ op: "normalize_unit", x: 0.5, bl: 256 });
  assert.equal(c.series.length, 0);
  assert.ok(c.note.every(t => t.length > 0));
  assert.equal(r.v.clip_level_norm, 1);
  close(r.v.a_prime_norm, 0.5 / 3839, "a' normalized");
  const outputs = tool.outputs.map(o => o[0]);
  assert.ok(outputs.includes("clip_level_norm"), "clip_level_norm is a table row");
  cases++;
}
// 8. Invalid input: core error -> no chart; UI parse of a non-number is rejected before the core.
{
  const bad = chartFor({ bl: 5000 });
  assert.ok(bad.r.invalid.length > 0);
  assert.equal(bad.c, null);
  const negK = chartFor({ k: -1 });
  assert.ok(negK.r.invalid.length > 0);
  assert.equal(negK.c, null);
  assert.equal(typeof ui.parse("4,0"), "string", "decimal comma is not a number");
  assert.equal(ui.parse("4e3"), 4000);
  cases++;
}
// 9. Assumption notes of the simplified calculators exist in all three languages.
{
  for (const name of ["compare_conversion_gain", "fit_ptc"]) {
    const a = ui.TOOLS[name].assume;
    assert.ok(Array.isArray(a) && a.length === 3 && a.every(t => t.length > 40), name + " assumption note");
  }
  cases++;
}
// 10. Very small but legal output ranges: the log grid starts at a positive value derived
// from the clip levels, so the output curve is drawn and ends at its own clip level.
function finitePositive(s, label) {
  assert.ok(s.xs.every(x => Number.isFinite(x) && x > 0), label + " x finite and > 0");
  assert.ok(s.ys.every(y => y === null || Number.isFinite(y)), label + " y finite or N/A");
}
for (const [label, over, top1] of [
  ["k = 1e-8, BL = 256", { k: 1e-8, bl: 256 }, 3839 * 1e-8],
  ["output clip level below 0.001 DN", { k: 0.0009 / 4095 }, 0.0009],
  ["output clip level equal to 0.001 DN", { k: 0.001 / 4095 }, 0.001],
  ["output clip level slightly above 0.001 DN", { k: 0.0011 / 4095 }, 0.0011],
  ["k = 1", { k: 1 }, 4095], ["k = 4", { k: 4 }, 16380], ["k = 0.25", { k: 0.25 }, 1023.75]]) {
  const { c, r, p } = chartFor(over);
  close(r.v.clip_level_dn, top1, label + " core clip level");
  const top0 = 4095 - p.bl_dn, k = p.k;
  const [before, after] = c.series;
  checkCurve(before, top0, 0.5, 4, label + " before");
  checkCurve(after, r.v.clip_level_dn, 0.5 * k, 4 * k * k, label + " after");
  assert.equal(after.xs.length, 60, label + " after curve has all samples");
  finitePositive(before, label + " before");
  finitePositive(after, label + " after");
  assert.equal(before.xs[0], after.xs[0], label + " common positive start");
  close(after.xs[0], Math.min(top0, r.v.clip_level_dn) * 1e-4, label + " start four decades below the smaller clip level");
  assert.ok(!/cannot be drawn/.test(c.note[0]), label + " no lost-curve note");
  cases++;
}
// 11. Values that underflow on a log axis are reported, not silently dropped.
{
  const { c, r } = chartFor({ k: 1e-300 });
  assert.ok(r.invalid.length === 0 && r.v.clip_level_dn > 0, "core result valid");
  assert.ok(c.series[1].ys.every(y => y === 0), "after values underflow to 0");
  assert.ok(/after curve cannot be drawn/.test(c.note[0]) && /table remain valid/.test(c.note[0]), "en note");
  assert.ok(c.note[1].includes("表中的数值仍然有效") && c.note[2].includes("표의 값은 여전히 유효합니다"), "zh/ko notes");
  finitePositive(c.series[0], "k = 1e-300 before");
  cases++;
}
// 12. Invalid input and the normalized domain still give no DN chart after the change.
{
  assert.equal(chartFor({ k: 0 }).c, null, "k = 0 rejected by the core");
  assert.equal(chartFor({ w: 4095.5 }).c, null, "non-integer white level rejected");
  const n = chartFor({ op: "normalize_unit", x: 1e-9 });
  assert.equal(n.c.series.length, 0);
  assert.equal(n.r.v.clip_level_norm, 1);
  cases++;
}
process.stdout.write(`${cases} UI chart cases passed\n`);
