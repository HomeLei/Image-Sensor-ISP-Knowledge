"use strict";
// Extreme-value regression tests for the chart code of the chapter 01 page UI.
// The UI script is loaded into a separate VM context with a minimal DOM, and every case runs
// with its own time limit, so a chart loop that never ends fails the case instead of hanging.
// The browser test with real input events is separate; this file needs only Node.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const api = require(path.join(__dirname, "..", "overrides", "javascripts", "optics-calculator.js"));
const UI_FILE = process.env.OPTICS_UI_FILE || path.join(__dirname, "..", "overrides", "javascripts", "optics-ui.js");
const LIMIT_MS = 2000;
const MAX = Number.MAX_VALUE;

// Minimal DOM: enough for el(), svg(), appendChild, removeChild, querySelectorAll("*").
class Node {
    constructor(tag) { this.tagName = tag; this.attrs = {}; this.children = []; this.parent = null; this._text = ""; this.className = ""; this.style = {}; this.clientWidth = 0; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
    appendChild(c) { c.parent = this; this.children.push(c); return c; }
    removeChild(c) { this.children = this.children.filter(x => x !== c); c.parent = null; return c; }
    querySelectorAll(sel) {
        assert.strictEqual(sel, "*");
        const out = [];
        (function walk(n) { n.children.forEach(c => { out.push(c); walk(c); }); })(this);
        return out;
    }
    set textContent(t) { this._text = String(t); if (t === "") this.children = []; }
    get textContent() { return this._text + this.children.map(c => c.textContent).join(""); }
}
const documentMock = { createElement: t => new Node(t), createElementNS: (ns, t) => new Node(t) };
const ctx = vm.createContext({ module: { exports: {} }, document: documentMock, window: {}, console, Number, Math });
vm.runInContext(fs.readFileSync(UI_FILE, "utf8"), ctx, { filename: "optics-ui.js", timeout: LIMIT_MS });
ctx.CORE = api;
const ui = ctx.module.exports;
assert.ok(ui.chart, "chart helpers exported");

let passed = 0;
function test(name, fn) {
    try { fn(); passed++; }
    catch (e) { console.error("FAIL " + name + "\n" + (e && e.stack || e)); process.exitCode = 1; }
}
// Run an expression inside the VM with the time limit (a non-terminating loop throws here).
function inVm(code, vars) {
    Object.assign(ctx, vars || {});
    return vm.runInContext(code, ctx, { timeout: LIMIT_MS });
}
function ticks(a, b, n) { return inVm("module.exports.chart.niceTicks(A, B, N)", { A: a, B: b, N: n }); }
function nextDown(x) { const f = new Float64Array([x]); const u = new BigUint64Array(f.buffer); u[0] += x > 0 ? -1n : 1n; return f[0]; }
function nextUp(x) { const f = new Float64Array([x]); const u = new BigUint64Array(f.buffer); u[0] += x >= 0 ? 1n : -1n; return f[0]; }
function finiteSvg(root) {
    const nodes = [root].concat(root.querySelectorAll("*"));
    const keys = ["x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "width", "height", "d", "viewBox", "transform"];
    nodes.forEach(n => keys.forEach(k => {
        const v = n.getAttribute(k);
        if (v === null) return;
        assert.ok(!/NaN|Infinity/.test(v), n.tagName + " " + k + "=" + v);
        (v.match(/-?\d+(\.\d+)?(e[+-]?\d+)?/g) || []).forEach(t => assert.ok(Math.abs(Number(t)) < 1e6, n.tagName + " " + k + "=" + v));
    }));
    return nodes.length;
}
// Object-side positions: near label < focus label < far label, and the band has a visible width.
function dofOrder(s, hasFar) {
    const texts = s.querySelectorAll("*").filter(n => n.tagName === "text" && / mm$/.test(n.textContent));
    const near = texts.find(n => n.getAttribute("y") === "88" && !/^s = /.test(n.textContent));
    const focus = texts.find(n => /^s = /.test(n.textContent));
    const far = texts.filter(n => n.getAttribute("y") === "88")[1];
    const band = s.querySelectorAll("*").find(n => n.tagName === "rect" && n.getAttribute("class") === "oc-band");
    assert.ok(near && focus && band);
    assert.ok(Number(near.getAttribute("x")) < Number(focus.getAttribute("x")), "near < s");
    if (hasFar) assert.ok(far && Number(focus.getAttribute("x")) < Number(far.getAttribute("x")), "s < far");
    assert.ok(Number(band.getAttribute("width")) > 20, "band width");
}
function box(width) { const b = new Node("div"); b.clientWidth = width || 700; return b; }
function draw(kind, x, width) {
    const b = box(width);
    inVm("module.exports.chart.DRAW[K](BOX, X, 0)", { K: kind, BOX: b, X: x });
    return b;
}
function svgs(b) { return [b].concat(b.querySelectorAll("*")).filter(n => n.tagName === "svg"); }
function degraded(b) { return b.querySelectorAll("*").some(n => /oc-degraded/.test(n.className)); }

test("niceTicks: 0 to MAX_VALUE terminates with finite increasing ticks", () => {
    for (const n of [2, 4, 6, 7]) {
        const t = ticks(0, MAX, n);
        assert.ok(t.length >= 2 && t.length <= n + 3, String(t.length));
        t.forEach((v, i) => { assert.ok(Number.isFinite(v)); if (i) assert.ok(v > t[i - 1]); });
        assert.ok(t[t.length - 1] <= MAX);
    }
});

test("niceTicks: neighbours of the largest finite value, full range, tiny and zero spans", () => {
    const cases = [[nextDown(MAX), MAX], [-MAX, MAX], [0, nextDown(MAX)], [1, nextUp(1)], [5e-324, 1e-323],
                   [1e300, nextUp(1e300)], [-1, 1], [0, 1e-320], [123.456, 123.456 + 1e-12]];
    for (const [a, b] of cases) {
        const t = ticks(a, b, 6);
        assert.ok(t.length >= 1 && t.length <= 9, a + " " + b + " " + t.length);
        t.forEach((v, i) => { assert.ok(Number.isFinite(v)); if (i) assert.ok(v > t[i - 1]); assert.ok(v >= a && v <= b + Math.abs(b) * 1e-9 + 1e-300); });
    }
    assert.deepStrictEqual(Array.from(ticks(0, 0, 6)), [0]);
    assert.deepStrictEqual(Array.from(ticks(5, 5, 6)), [5]);
    assert.deepStrictEqual(Array.from(ticks(NaN, 1, 6)), []);
    assert.deepStrictEqual(Array.from(ticks(0, Infinity, 6)), [0]);
});

test("niceTicks: ordinary ranges keep the usual 1-2-5 steps", () => {
    assert.deepStrictEqual(Array.from(ticks(0, 1000, 7)), [0, 200, 400, 600, 800, 1000]);
    assert.deepStrictEqual(Array.from(ticks(0, 1.05, 6)), [0, 0.2, 0.4, 0.6000000000000001, 0.8, 1]);
    assert.deepStrictEqual(Array.from(ticks(-12, 3, 6)), [-10, -5, 0]);
    assert.deepStrictEqual(Array.from(ticks(0, 649.35, 7)), [0, 100, 200, 300, 400, 500, 600]);
    assert.deepStrictEqual(Array.from(ticks(-0.5, 0.5, 4)), [-0.5, 0, 0.5]);
});

test("interval and axis: zero span widened, mapping finite and clamped", () => {
    const iv = (a, b) => Array.from(inVm("module.exports.chart.interval(A, B)", { A: a, B: b }));
    assert.deepStrictEqual(iv(0, 0), [-1, 1]);
    assert.deepStrictEqual(iv(MAX, MAX), [MAX / 2, MAX]);
    assert.deepStrictEqual(iv(-MAX, -MAX), [-MAX, -MAX / 2]);
    assert.deepStrictEqual(iv(3, 1), [1, 3]);
    assert.strictEqual(inVm("module.exports.chart.interval(NaN, 1)"), null);
    const pos = inVm("var f = module.exports.chart.axis(-MAXV, MAXV); [f(-MAXV), f(0), f(MAXV), f(1e308)]", { MAXV: MAX });
    assert.deepStrictEqual(Array.from(pos).slice(0, 3), [0, 0.5, 1]);
    assert.ok(Math.abs(pos[3] - (0.5 + 1e308 / 2 / MAX)) < 1e-15);
    const clamp = inVm("var g = module.exports.chart.axis(0, 1); [g(MAXV), g(-MAXV), g(0.25)]", { MAXV: MAX });
    assert.deepStrictEqual(Array.from(clamp), [5, -4, 0.25]);
    const r = Array.from(inVm("module.exports.chart.range([[0, MAXV]], 0.08, true)", { MAXV: MAX }));
    assert.deepStrictEqual(r, [-MAX * 0.08, MAX]);
});

test("P1 tool C: nu = MAX_VALUE draws a finite chart with Nyquist and cutoff", () => {
    const r = api.diffraction_mtf({ lambda_nm: 500, N_w: 2, pitch_um: 1, nu_cy_mm: [MAX] });
    assert.deepStrictEqual(r.invalid, []);
    assert.deepStrictEqual([r.v.mtf_diff[0], r.v.mtf_pix[0], r.v.mtf_product[0]], [0, 0, 0]);
    for (const w of [700, 375]) {
        const b = draw("mtf", { r: r, p: {} }, w);
        assert.strictEqual(svgs(b).length, 1);
        assert.ok(!degraded(b));
        assert.ok(finiteSvg(svgs(b)[0]) > 10);
        const refs = b.querySelectorAll("*").filter(n => /oc-ref/.test(n.getAttribute("class") || ""));
        assert.strictEqual(refs.length, 2);
    }
});

test("tool C: two frequencies 0 and MAX_VALUE, and the ordinary default grid", () => {
    const r = api.diffraction_mtf({ lambda_nm: 500, N_w: 2, pitch_um: 1, nu_cy_mm: [0, MAX] });
    finiteSvg(svgs(draw("mtf", { r: r, p: {} }))[0]);
    const d = api.diffraction_mtf({ lambda_nm: 550, N_w: 2.8, pitch_um: 0.7 });
    const b = draw("mtf", { r: d, p: {} });
    const s = svgs(b)[0];
    finiteSvg(s);
    const paths = s.querySelectorAll("*").filter(n => n.tagName === "path");
    assert.strictEqual(paths.length, 3);
    const ticksText = s.querySelectorAll("*").filter(n => n.tagName === "text" && /oc-tick/.test(n.getAttribute("class"))).map(n => n.textContent);
    assert.ok(ticksText.includes("200") && ticksText.includes("1"), ticksText.join(","));
});

test("P1 tool B: far = MAX_VALUE (finite) draws without Infinity coordinates", () => {
    const p = { f_mm: 2 ** 971, N: 1, coc_um: 1000 * 2 ** 971, s_mm: nextDown(2 ** 972) };
    const r = api.depth_of_field(p);
    assert.deepStrictEqual(r.invalid, []);
    assert.strictEqual(r.v.far_mm, MAX);
    assert.strictEqual(r.v.far_infinite, false);
    for (const w of [700, 375]) {
        const b = draw("dof", { r: r, p: p }, w);
        assert.ok(!degraded(b));
        const s = svgs(b)[0];
        finiteSvg(s);
        assert.ok(s.textContent.includes("1.7977e+308 mm"));
        dofOrder(s, true);
        assert.ok(!s.textContent.includes("∞"));
    }
});

test("tool B: physical infinity and an ordinary case", () => {
    const p = { f_mm: 4, N: 2, coc_um: 3, s_mm: 3000 };
    const r = api.depth_of_field(p);
    assert.strictEqual(r.v.far_infinite, true);
    const s = svgs(draw("dof", { r: r, p: p }))[0];
    finiteSvg(s);
    assert.ok(s.textContent.includes("→ ∞"));
    dofOrder(s, false);
    const q = { f_mm: 4, N: 2, coc_um: 3, s_mm: 1000 };
    const s2 = svgs(draw("dof", { r: api.depth_of_field(q), p: q }))[0];
    finiteSvg(s2);
    assert.ok(!s2.textContent.includes("∞"));
    dofOrder(s2, true);
});

test("tool E: distortion charts finite for ordinary and strong coefficients", () => {
    for (const k1 of [-0.1, 0.3, 1e6]) {
        const c = { model: "brown5", k1: k1, r_max: 1 };
        const x = { curve: api.distortion_curve(c), grid: api.distortion_grid(c), kb: false };
        const b = box(700);
        inVm("module.exports.chart.DRAW.distortion(BOX, X, 0)", { BOX: b, X: x });
        svgs(b).forEach(finiteSvg);
    }
});

test("degraded chart: unusable axis gives a three-language note instead of an SVG", () => {
    const b = box(700);
    const out = inVm("module.exports.chart.lineChart(BOX, { x: ['x','x','x'], y: ['y','y','y'], xr: [NaN, 1], yr: [0, 1], series: [] }, 0)", { BOX: b });
    assert.strictEqual(out, null);
    assert.strictEqual(svgs(b).length, 0);
    assert.ok(degraded(b));
    const note = ui.UI.noChart;
    assert.strictEqual(note.length, 3);
    note.forEach(s => assert.ok(s.length > 20));
    assert.ok(/table/.test(note[0]) && /表/.test(note[1]) && /표/.test(note[2]));
});

console.log("optics UI extreme-value tests passed: " + passed);
