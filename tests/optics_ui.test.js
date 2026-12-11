"use strict";
// Node tests for the chapter 01 page UI (overrides/javascripts/optics-ui.js).
// They check the tool definitions without a browser: parameter construction (empty optional
// fields are omitted, never passed as own undefined properties), the example values against the
// core, the message tables in three languages and the wording rules. This is not a browser test.
const assert = require("assert");
const path = require("path");
const ui = require(path.join(__dirname, "..", "overrides", "javascripts", "optics-ui.js"));
const api = require(path.join(__dirname, "..", "overrides", "javascripts", "optics-calculator.js"));

let passed = 0;
function test(name, fn) {
    try { fn(); passed++; }
    catch (e) { console.error("FAIL " + name + "\n" + (e && e.stack || e)); process.exitCode = 1; }
}
function ownUndefined(x, where = "params") {
    if (Array.isArray(x)) return x.flatMap((v, i) => ownUndefined(v, where + "[" + i + "]"));
    if (x === null || typeof x !== "object") return [];
    return Object.keys(x).flatMap(k => x[k] === undefined ? [where + "." + k] : ownUndefined(x[k], where + "." + k));
}
// Reproduce the page's gather(): every field with its default text, fields hidden for the model skipped.
function gatherDefaults(panel, overrides = {}) {
    const sel = {};
    panel.fields.forEach(f => { if (f.kind === "sel") sel[f.k] = overrides[f.k] ?? f.def; });
    const g = {};
    panel.fields.forEach(f => {
        if (f.show && !f.show(sel)) return;
        const raw = overrides[f.k] ?? f.def;
        g[f.k] = f.kind === "sel" ? raw : f.kind === "rows" ? ui.parseRows(raw, f.width) :
                 f.kind === "list" ? ui.parseList(raw) : ui.parse(raw);
    });
    return g;
}
function runPanel(panel, overrides) {
    const p = ui.clean(panel.build(gatherDefaults(panel, overrides)));
    return { p, x: panel.run(api, p) };
}
const TOOL_NAMES = ["geometry", "dof", "diffraction_mtf", "distortion", "matching"];

test("exactly five tools", () => {
    assert.deepStrictEqual(Object.keys(ui.TOOLS).sort(), [...TOOL_NAMES].sort());
});

test("parse: empty is undefined, numbers are numbers, junk stays a string", () => {
    assert.strictEqual(ui.parse(""), undefined);
    assert.strictEqual(ui.parse("   "), undefined);
    assert.strictEqual(ui.parse("1e-3"), 0.001);
    assert.strictEqual(ui.parse("-0.1"), -0.1);
    assert.strictEqual(typeof ui.parse("Infinity"), "string");
    assert.strictEqual(typeof ui.parse("NaN"), "string");
    assert.strictEqual(typeof ui.parse("1,5"), "string");
    assert.deepStrictEqual(ui.parseRows("0 0\n0.2, 10", 2), [[0, 0], [0.2, 10]]);
    assert.strictEqual(typeof ui.parseRows("0 0 1", 2), "string");
    assert.deepStrictEqual(ui.parseList("0, 250 500"), [0, 250, 500]);
});

test("clean removes own undefined properties recursively", () => {
    const c = ui.clean({ a: 1, b: undefined, c: { d: undefined, e: [1, { f: undefined }] } });
    assert.deepStrictEqual(c, { a: 1, c: { e: [1, {}] } });
    assert.deepStrictEqual(ownUndefined(c), []);
});

test("P2-4: built parameters never contain own undefined properties", () => {
    for (const name of TOOL_NAMES) {
        ui.TOOLS[name].panels.forEach((panel, i) => {
            // all optional text fields emptied
            const empty = {};
            panel.fields.forEach(f => { if (f.kind === "opt" || f.kind === "list" || f.kind === "rows") empty[f.k] = ""; });
            for (const ov of [{}, empty]) {
                const p = ui.clean(panel.build(gatherDefaults(panel, ov)));
                assert.deepStrictEqual(ownUndefined(p), [], name + " panel " + i);
                // and the raw builder output passed through clean has no undefined either for nested objects
                const x = panel.run(api, p);
                const r = x.r;
                assert.ok(!r.invalid.includes("undefined"), name);
                // an empty optional field must never be reported as non-finite (that is what an own undefined would cause)
                assert.ok(!r.notes.some(n => n[1] === "E_NONFINITE"), name + " " + JSON.stringify(r.notes));
            }
        });
    }
});

test("P2-4: empty optional fields are absent, not undefined, in specific builders", () => {
    const geo = ui.TOOLS.geometry.panels[0];
    const p = ui.clean(geo.build(gatherDefaults(geo)));
    for (const k of ["crop_n_x", "crop_x0", "binning", "resize_out_n_x", "target_fov_deg", "fov_axis", "s_o_mm"])
        assert.ok(!Object.prototype.hasOwnProperty.call(p, k), k);
    const dof = ui.TOOLS.dof.panels[0];
    assert.ok(!Object.prototype.hasOwnProperty.call(ui.clean(dof.build(gatherDefaults(dof))), "pupil_mag"));
    const m = ui.TOOLS.matching.panels[0];
    const q = ui.clean(m.build(gatherDefaults(m, { lens_cra_table: "", sensor_cra_table: "" })));
    for (const k of ["lens_cra_table", "lens_cra_x_unit", "lens_field_norm_radius_mm", "lens_cra_axisymmetric", "sensor_cra_table"])
        assert.ok(!Object.prototype.hasOwnProperty.call(q, k), k);
    const intr = ui.TOOLS.geometry.panels[1];
    const ip = ui.clean(intr.build(gatherDefaults(intr, { convention: "" })));
    assert.ok(!Object.prototype.hasOwnProperty.call(ip, "convention"));
    assert.deepStrictEqual(intr.run(api, ip).r.notes.at(-1), ["err", "E_REQUIRED", "convention"]);
});

test("example values produce valid results that match the chapter examples", () => {
    const g = runPanel(ui.TOOLS.geometry.panels[0]).x.r;
    assert.deepStrictEqual(g.invalid, []);
    assert.ok(Math.abs(g.v.hfov_deg - 53.13010235415598) < 1e-12);
    const k = runPanel(ui.TOOLS.geometry.panels[1]).x.r.v;
    assert.deepStrictEqual([k.fx, k.fy, k.cx, k.cy], [400, 250, 154.5, 54.5]);
    const d = runPanel(ui.TOOLS.dof.panels[0]).x.r.v;
    assert.ok(Math.abs(d.dof_mm - 868.1) < 0.1);
    const c = runPanel(ui.TOOLS.diffraction_mtf.panels[0]).x.r.v;
    assert.strictEqual(c.regime, "Q>2");
    const e = runPanel(ui.TOOLS.distortion.panels[0]).x;
    assert.deepStrictEqual(e.r.v.points_distorted.slice(0, 2), [[0.4875, 0], [0.2925, 0.39]]);
    assert.strictEqual(e.r.v.points_distorted[2], null);           // 1.2 > r_max: not mapped
    assert.ok(e.r.notes.some(n => n[1] === "W_POINT_OUTSIDE_RMAX"));
    const ek = runPanel(ui.TOOLS.distortion.panels[0], { model: "kb4" }).x;
    assert.deepStrictEqual(ek.r.invalid, []);
    assert.strictEqual(ek.r.v.points_distorted[2], null);          // 63.4° > 60°
    const f = runPanel(ui.TOOLS.matching.panels[0]).x.r.v;
    assert.strictEqual(f.overall_pass, null);
    assert.deepStrictEqual(f.checklist.map(r => r.status), ["ok", "ok", "info", "info", "ok", "info", "warn", "info"]);
});

test("geometry: off-centre ROI gives N/A (null), never 0, and the inverse is rejected", () => {
    const geo = ui.TOOLS.geometry.panels[0];
    const r = runPanel(geo, { crop_x0: "1000", crop_n_x: "3000" }).x.r;
    assert.strictEqual(r.v.dfov_deg, null);
    assert.ok(r.notes.some(n => n[1] === "I_FOV_ASYMMETRIC"));
    const fish = runPanel(geo, { crop_x0: "1000", crop_n_x: "3000", projection: "equidistant" }).x.r;
    assert.deepStrictEqual([fish.v.hfov_deg, fish.v.vfov_deg, fish.v.dfov_deg], [null, null, null]);
    assert.strictEqual(ui.fmt(null), null);                        // rendered as N/A by the page
    const inv = runPanel(geo, { crop_x0: "1000", crop_n_x: "3000", f_mm: "", target_fov_deg: "60" }).x.r;
    assert.deepStrictEqual(inv.invalid, ["target_fov_deg"]);
    assert.ok(geo.why("dfov_deg", { r }));
});

test("geometry: resize keeps the physical size; native row is computed by the core", () => {
    const geo = ui.TOOLS.geometry.panels[0];
    const x = runPanel(geo, { resize_out_n_x: "1000", resize_out_n_y: "750" }).x;
    assert.deepStrictEqual([x.r.v.width_mm, x.r.v.height_mm], [4, 3]);
    assert.deepStrictEqual([x.r.v.out_sample_pitch_x_um, x.r.v.out_sample_pitch_y_um], [4, 4]);
    assert.deepStrictEqual([x.native.v.width_mm, x.native.v.height_mm], [4, 3]);
    const f = runPanel(geo, { s_o_mm: "1000" }).x.r.v;
    assert.ok(Math.abs(f.fx_px - 4016.064257028113) < 1e-9);       // finite conjugate uses the actual s_i
});

test("geometry: physical dimensions omit inactive pixel operations and preserve N/A", () => {
    const panel = ui.TOOLS.geometry.panels[0];
    const result = runPanel(panel, {size_mode: "physical", width_mm: "5", height_mm: "3",
        pitch_um: "9", crop_n_x: "100", resize_out_n_x: "25"}).x;
    assert.deepStrictEqual(result.r.invalid, []);
    assert.strictEqual(result.r.v.width_mm, 5);
    assert.strictEqual(result.native.v.width_mm, 5);
    assert.strictEqual(result.r.v.native_pitch_um, null);
    assert.strictEqual(result.r.v.out_sample_pitch_x_um, null);
    assert.ok(result.r.notes.some(n => n[1] === "I_NO_PITCH"));
});

test("dof: CoC required, far infinity is a success, null vs invalid distinct", () => {
    const dof = ui.TOOLS.dof.panels[0];
    const none = runPanel(dof, { coc_um: "" }).x.r;
    assert.deepStrictEqual(none.invalid.length > 0 || none.notes.some(n => n[1] === "E_REQUIRED"), true);
    const inf = runPanel(dof, { s_mm: "3000" }).x.r;
    assert.deepStrictEqual(inf.invalid, []);
    assert.strictEqual(inf.v.far_infinite, true);
    assert.strictEqual(inf.v.far_mm, null);
    assert.ok(dof.rows.filter(r => r[4] === "far").map(r => r[1]).includes("far_mm"));
    const fin = runPanel(dof, { s_mm: "2670" }).x.r.v;
    assert.strictEqual(fin.far_infinite, false);
    assert.strictEqual(ui.fmt(fin.far_mm), "1.0680e+7");           // large but finite: scientific, not ∞
    assert.strictEqual(ui.fmt(1e-9), "1.0000e-9");                 // tiny values are never shown as 0
});

test("diffraction: strict warning survives the rounded Q=2 label", () => {
    const c = ui.TOOLS.diffraction_mtf.panels[0];
    const x = runPanel(c, { lambda_nm: "500", N_w: "2", pitch_um: "0.5000000000001" }).x;
    assert.strictEqual(x.r.v.regime, "Q=2");
    assert.strictEqual(x.r.v.aliasing_possible, true);
    const texts = c.texts(x).map(t => t[1][0]);
    assert.ok(texts.includes(ui.MSG.W_ALIASING_POSSIBLE[0]));
    assert.ok(texts.some(t => /strict test Q < 2 is true/.test(t)));
    assert.ok(texts.includes(ui.SCOPE[0]));
    const y = runPanel(c, { lambda_nm: "500", N_w: "2", pitch_um: "0.5" }).x;
    assert.strictEqual(y.r.v.aliasing_possible, false);
    assert.ok(c.texts(y).map(t => t[1][0]).includes(ui.PASSBAND[0]));
    const z = runPanel(c, { nu_cy_mm: "0 700 1000" }).x.r;             // cutoff 649.35
    assert.deepStrictEqual(z.v.mtf_diff.slice(1), [0, 0]);
    assert.ok(z.notes.filter(n => n[1] === "W_ABOVE_CUTOFF").length === 2);
});

test("distortion: no inverse, centre percentage N/A, non-monotonic diagnostic only", () => {
    const e = ui.TOOLS.distortion.panels[0];
    const bad = runPanel(e, { k1: "-0.4" }).x;
    assert.deepStrictEqual(bad.curve.invalid, ["r_max"]);
    assert.ok(Math.abs(bad.curve.diag.r_u_monotonic_limit - 0.9128709291752768) < 1e-15);
    assert.ok(e.texts(bad).some(t => t[0] === "tc-err"));
    const ok = runPanel(e).x;
    assert.strictEqual(ok.curve.v.distortion_pct[0], null);
    const src = require("fs").readFileSync(path.join(__dirname, "..", "overrides", "javascripts", "optics-ui.js"), "utf8");
    assert.ok(!/undistort\(/.test(src), "no inverse call in the UI");
    assert.ok(!/api\.\w*inverse/i.test(src));
});

test("matching: statuses distinct, partial and n/a never a pass, P2-3 reasons translated", () => {
    const m = ui.TOOLS.matching.panels[0];
    const part = runPanel(m, { sensor_cra_table: "0 0\n0.2 8\n0.4 16\n0.6 24\n0.8 30" }).x.r.v;
    const cra = part.checklist.find(r => r.item === "cra");
    assert.strictEqual(cra.status, "partial");
    assert.ok(/not a pass/.test(ui.STATUS.partial[0]));
    const one = runPanel(m, { sensor_cra_table: "0 0", lens_cra_table: "0 0\n1 30" }).x.r.v.checklist.find(r => r.item === "cra");
    assert.strictEqual(one.status, "n/a");
    assert.strictEqual(one.reason, "centre only");
    for (const reason of ["single point", "centre only", "no common coverage", "different azimuth", "unknown azimuth",
                          "partial coverage", "within tolerance", "no tolerance", "tolerance exceeded", "missing input", "ideal reference"])
        assert.ok(ui.REASON[reason] && ui.REASON[reason].every(s => s.length), reason);
    const az = runPanel(m, { lens_az: "azimuth", lens_cra_azimuth_deg: "90", sensor_az: "azimuth", sensor_cra_azimuth_deg: "0" }).x.r.v;
    assert.strictEqual(az.checklist.find(r => r.item === "cra").reason, "different azimuth");
    assert.deepStrictEqual(Object.keys(ui.STATUS).sort(), ["info", "n/a", "ok", "partial", "warn"]);
    assert.strictEqual(new Set(Object.values(ui.STATUS).map(s => s[0])).size, 5);
    assert.ok(/ideal reference/.test(ui.ITEM.cos4_reference[0]));
    assert.strictEqual(m.texts({}).length, 1);
    assert.ok(/no overall verdict, score or pass rate/.test(m.texts({})[0][1][0]));
});

test("every core code has a message in three languages", () => {
    const src = require("fs").readFileSync(path.join(__dirname, "..", "overrides", "javascripts", "optics-calculator.js"), "utf8");
    const codes = [...new Set(src.match(/"[EWI]_[A-Z0-9_]+"/g).map(s => s.slice(1, -1)))].filter(c => c !== "W_");
    for (const c of codes) {
        assert.ok(ui.MSG[c], "missing message " + c);
        assert.strictEqual(ui.MSG[c].length, 3, c);
        ui.MSG[c].forEach(s => assert.ok(typeof s === "string" && s.length > 0, c));
    }
});

test("all labels have three non-empty languages", () => {
    function check(v, where) {
        if (Array.isArray(v) && v.length === 3 && v.every(s => typeof s === "string")) {
            v.forEach(s => assert.ok(s.length > 0, where));
        }
    }
    for (const name of TOOL_NAMES) ui.TOOLS[name].panels.forEach((p, i) => {
        p.fields.forEach(f => { assert.strictEqual(f.label.length, 3, name + " " + f.k); check(f.label, name + f.k); });
        (p.rows || []).forEach(r => { assert.strictEqual(r[0].length, 3); check(r[0], name); });
    });
    [ui.UI, ui.REASON, ui.STATUS, ui.ITEM].forEach(t => Object.keys(t).forEach(k => { assert.strictEqual(t[k].length, 3, k); }));
});

test("forbidden phrases do not appear in the UI strings", () => {
    const src = require("fs").readFileSync(path.join(__dirname, "..", "overrides", "javascripts", "optics-ui.js"), "utf8");
    const bad = [/no longer adds? resolution/i, /no resolution (gain|benefit)/i, /smaller pixels (do not|don't) (help|improve)/i,
                 /still reduces? aliasing/i, /无法再提升分辨率/, /没有分辨率收益/, /不再提升分辨率/, /仍(能|可|会)减少混叠/,
                 /해상도가 (더 )?올라가지 않/, /해상도 이득이 없/, /여전히 앨리어싱을 줄/];
    bad.forEach(re => assert.ok(!re.test(src), String(re)));
    assert.ok(!/Math\.(cos|sin|tan|atan|asin|acos|sqrt|pow)\(/.test(src.replace(/Math\.pow\(10, Math\.floor\(Math\.log10\(raw\)\)\)/, "")),
              "no optics math in the UI (only chart tick spacing)");
});

console.log("optics UI tests passed: " + passed);
