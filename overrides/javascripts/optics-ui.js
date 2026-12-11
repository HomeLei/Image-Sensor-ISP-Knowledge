/* Chapter 01 interactive calculators (page UI only).
 *
 * All numbers come from window.OpticsCalculator (optics-calculator.js), the same core
 * that the Node tests compare with the Python package. This file only reads inputs,
 * builds the parameter objects, calls the core, formats the results and draws charts
 * from the arrays the core returns. It contains no optics formula.
 *
 * Markup: <div class="timing-calc optics-calc" data-optics-calculator="TOOL" data-lang="en|zh|ko"></div>
 * TOOL: geometry, dof, diffraction_mtf, distortion, matching.
 */
(function () {
  "use strict";
  var LANGS = { en: 0, zh: 1, ko: 2 };
  function L3(en, zh, ko) { return [en, zh, ko]; }

  var UI = {
    reset: L3("Reset to example", "恢复示例值", "예제 값으로 초기화"),
    example: L3("Prefilled values are an example, not a real lens or sensor.",
                "预填数值为示例，不对应任何真实镜头或传感器。",
                "미리 채운 값은 예제이며 실제 렌즈나 센서가 아닙니다."),
    inputs: L3("Inputs", "输入", "입력"),
    result: L3("Result", "结果", "결과"),
    na: L3("N/A", "N/A", "N/A"),
    inf: L3("∞", "∞", "∞"),
    invalid: L3("Invalid input, no result:", "输入无效，未给出结果：", "입력이 유효하지 않아 결과가 없습니다:"),
    ok: L3("Computed from the chapter's equations (ideal model, not a measurement).",
           "按本章公式计算（理想模型，不是测量值）。",
           "이 장의 수식으로 계산한 값입니다(이상 모델이며 측정값이 아님)."),
    optional: L3("empty = not given", "留空 = 不提供", "비워 두면 입력하지 않은 것으로 처리"),
    yes: L3("yes", "是", "예"), no: L3("no", "否", "아니요"),
    notChosen: L3("(not chosen)", "（未选择）", "(선택 안 함)"),
    noChart: L3("Chart not drawn: these values cannot be placed safely on a screen axis. The numbers in the table are unaffected.",
                "未绘制图表：这些数值无法安全地放到屏幕坐标轴上。表中的数值不受影响。",
                "그래프를 그리지 않았습니다: 이 값들은 화면 좌표축에 안전하게 배치할 수 없습니다. 표의 수치에는 영향이 없습니다.")
  };

  // Messages for every code the core can return.
  var MSG = {
    E_REQUIRED: L3("A required value is missing", "缺少必需的值", "필수 값이 없습니다"),
    E_RANGE: L3("A value is outside its allowed range", "数值超出允许范围", "값이 허용 범위를 벗어났습니다"),
    E_NONFINITE: L3("A value is not a finite number", "数值不是有限数", "값이 유한한 수가 아닙니다"),
    E_NONPOSITIVE: L3("A value must be greater than 0", "数值必须大于 0", "값은 0보다 커야 합니다"),
    E_SHAPE: L3("A list or table has the wrong length or format", "列表或表格的长度或格式不对", "목록이나 표의 길이 또는 형식이 맞지 않습니다"),
    E_EMPTY: L3("A list is empty", "列表为空", "목록이 비어 있습니다"),
    E_INPUT_CONFLICT: L3("Two inputs conflict; give only one of them", "两个输入相互冲突，只能给出其中一个", "두 입력이 충돌합니다. 하나만 입력하십시오"),
    E_UNSUPPORTED_FIELD: L3("This input is not supported", "不支持此输入", "지원하지 않는 입력입니다"),
    E_UNSUPPORTED_ENTRY: L3("This function is not provided (forward model only)", "不提供此功能（只有正向模型）", "이 기능은 제공하지 않습니다(정방향 모델만)"),
    E_OBJECT_INSIDE_FOCUS: L3("The object is at or inside the focal length: no real image", "物体位于焦距处或焦距以内：不成实像", "물체가 초점 거리 위나 안쪽에 있어 실상이 맺히지 않습니다"),
    E_FOV_DOMAIN: L3("The target FOV is outside the projection's domain, or the ROI is off-centre (inverse not defined)", "目标视场角超出投影的定义域，或 ROI 不居中（反求无定义）", "목표 화각이 투영의 정의역을 벗어났거나 ROI가 중심에 있지 않습니다(역계산 정의 안 됨)"),
    E_FINITE_CONJUGATE_UNSUPPORTED: L3("A finite object distance is supported only for the rectilinear projection", "只有直线投影支持有限物距", "유한 물체 거리는 직선 투영에서만 지원합니다"),
    E_PROJECTION_DOMAIN: L3("All axes are outside the projection's domain", "所有轴都超出投影的定义域", "모든 축이 투영의 정의역을 벗어났습니다"),
    E_FORMAT_NOT_DIMENSION: L3("An optical format name is not a size", "光学格式名称不是尺寸", "광학 포맷 이름은 크기가 아닙니다"),
    E_POINT_BEHIND_CAMERA: L3("A point has Z ≤ 0 (behind the camera)", "某点 Z ≤ 0（在相机后方）", "Z ≤ 0인 점이 있습니다(카메라 뒤쪽)"),
    E_DISTORTION_NONMONOTONIC: L3("The radial map is not monotonic in the declared range", "径向映射在声明范围内不单调", "선언한 범위에서 방사 매핑이 단조가 아닙니다"),
    E_NUMERIC_OVERFLOW: L3("A result cannot be represented as a finite number", "结果无法用有限数表示", "결과를 유한한 수로 나타낼 수 없습니다"),
    W_PROJECTION_AXIS_DOMAIN: L3("This axis is outside the projection's domain: N/A", "该轴超出投影定义域：N/A", "이 축은 투영의 정의역을 벗어났습니다: N/A"),
    W_POINT_OUTSIDE_RMAX: L3("Point outside r_max: not mapped", "点超出 r_max：未映射", "r_max 밖의 점: 매핑하지 않음"),
    W_POINT_OUTSIDE_THETA_MAX: L3("Point outside theta_max: not mapped", "点超出 theta_max：未映射", "theta_max 밖의 점: 매핑하지 않음"),
    W_FAR_INFINITE: L3("The far limit is at infinity (a valid result)", "远景深为无穷远（有效结果）", "원거리 한계가 무한대입니다(유효한 결과)"),
    W_PARAXIAL_LIMIT: L3("|m| > 0.1: the paraxial thin-lens model loses accuracy", "|m| > 0.1：近轴薄透镜模型精度下降", "|m| > 0.1: 근축 얇은 렌즈 모델의 정확도가 떨어집니다"),
    W_ABOVE_CUTOFF: L3("At or above the optical cutoff: diffraction MTF is exactly 0", "处于或高于光学截止频率：衍射 MTF 恰为 0", "광학 차단 주파수 이상: 회절 MTF는 정확히 0입니다"),
    W_ALIASING_POSSIBLE: L3("Optical cutoff exceeds Nyquist: some passband energy can alias.", "光学截止频率高于奈奎斯特频率：通带中有部分能量可能混叠。", "광학 차단 주파수가 나이퀴스트보다 높아 통과 대역의 일부 에너지가 앨리어싱될 수 있습니다."),
    W_CRA_MISMATCH: L3("CRA difference exceeds the tolerance", "CRA 差值超过容差", "CRA 차이가 허용 오차를 넘었습니다"),
    W_IMAGE_CIRCLE_SHORT: L3("Image circle smaller than required", "像圈小于所需直径", "이미지 서클이 필요한 크기보다 작습니다"),
    W_MODEL_IDEAL: L3("Ideal model (thin lens, no aberrations, monochromatic where stated)", "理想模型（薄透镜、无像差，注明处为单色）", "이상 모델(얇은 렌즈, 수차 없음, 표시한 경우 단색)"),
    I_NO_PITCH: L3("No pixel pitch: pitch-dependent values are N/A", "缺少像素间距：依赖间距的值为 N/A", "픽셀 피치가 없어 피치에 의존하는 값은 N/A입니다"),
    I_MISSING_INPUT: L3("Input not given", "未提供该输入", "입력하지 않음"),
    I_PCT_UNDEFINED_AT_CENTER: L3("Percentage distortion is undefined at the centre (0/0): N/A, not 0", "中心处百分比畸变无定义（0/0）：N/A，不是 0", "중심에서 백분율 왜곡은 정의되지 않습니다(0/0): 0이 아니라 N/A"),
    I_FOV_ASYMMETRIC: L3("Off-centre ROI: rectilinear diagonal FOV and all fisheye FOVs are N/A", "ROI 不居中：直线投影的对角视场角和所有鱼眼视场角为 N/A", "ROI가 중심에 있지 않음: 직선 투영 대각 화각과 모든 어안 화각은 N/A"),
    I_AZIMUTH_DIFFERS: L3("The two CRA tables have different azimuths: not comparable", "两张 CRA 表方位角不同：不可比较", "두 CRA 표의 방위각이 달라 비교할 수 없습니다"),
    I_AZIMUTH_UNKNOWN: L3("The azimuth of a CRA table is not stated: not comparable", "某张 CRA 表未说明方位角：不可比较", "CRA 표의 방위각이 명시되지 않아 비교할 수 없습니다"),
    I_DISTORTION_DEF_RADIAL: L3("D% = 100 (r_d − r_u) / r_u, radial definition", "D% = 100 (r_d − r_u) / r_u，径向定义", "D% = 100 (r_d − r_u) / r_u, 방사 정의")
  };

  var STATUS = {
    ok: L3("ok", "ok", "ok"), warn: L3("warn", "warn", "warn"), info: L3("info", "info", "info"),
    partial: L3("partial (not a pass)", "partial（不是通过）", "partial(통과 아님)"), "n/a": L3("n/a", "n/a", "n/a")
  };
  var REASON = {
    "ok": L3("criterion met", "满足判据", "기준 충족"),
    "warn": L3("criterion not met", "未满足判据", "기준 미충족"),
    "info": L3("value only, no criterion", "只给数值，无判据", "값만 제공, 기준 없음"),
    "missing input": L3("required input missing", "缺少必需输入", "필수 입력 없음"),
    "within tolerance": L3("within tolerance over the full radius", "全半径范围内满足容差", "전체 반경에서 허용 오차 이내"),
    "no tolerance": L3("no tolerance given: no judgement", "未给容差：不作判断", "허용 오차 없음: 판정하지 않음"),
    "partial coverage": L3("within tolerance, but only part of the radius was compared", "满足容差，但只比较了部分半径", "허용 오차 이내이지만 반경의 일부만 비교함"),
    "tolerance exceeded": L3("tolerance exceeded", "超过容差", "허용 오차 초과"),
    "different azimuth": L3("different azimuths: not comparable", "方位角不同：不可比较", "방위각이 달라 비교 불가"),
    "unknown azimuth": L3("azimuth not stated: not comparable", "方位角未说明：不可比较", "방위각 미기재: 비교 불가"),
    "no common coverage": L3("the tables share no image height", "两表没有共同像高", "두 표에 공통 이미지 높이가 없음"),
    "centre only": L3("only the centre is common: nothing to compare", "只有中心点重合：无可比较", "중심만 공통이어서 비교할 것이 없음"),
    "single point": L3("only a single common image height: nothing to compare", "只有一个共同像高：无可比较", "공통 이미지 높이가 한 점뿐이어서 비교할 것이 없음"),
    "ideal reference": L3("ideal reference under the stated assumptions, not a limit", "在所述假设下的理想参考，不是极限", "명시한 가정에서의 이상 기준이며 한계가 아님")
  };
  var ITEM = {
    image_circle: L3("Image circle", "像圈", "이미지 서클"),
    fov: L3("Horizontal FOV", "水平视场角", "수평 화각"),
    sampling: L3("Sampling (Q)", "采样（Q）", "샘플링(Q)"),
    mtf_at_nyquist: L3("MTF at Nyquist (ideal)", "奈奎斯特处 MTF（理想）", "나이퀴스트에서 MTF(이상)"),
    cra: L3("CRA", "CRA", "CRA"),
    cos4_reference: L3("cos⁴ (ideal reference)", "cos⁴（理想参考）", "cos⁴(이상 기준)"),
    focus: L3("Depth of focus vs tolerance", "焦深与公差", "초점 심도 대 허용 오차"),
    axial_irradiance: L3("Axial irradiance τ/N_w²", "轴上照度 τ/N_w²", "축상 조도 τ/N_w²")
  };

  // ------------------------------------------------------------------ helpers
  // Parse a text field: "" -> undefined (not given), a finite number -> number, else the raw string (invalid).
  function parse(raw) {
    var s = String(raw == null ? "" : raw).trim();
    if (s === "") return undefined;
    if (!/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(s)) return s;
    var v = Number(s);
    return isFinite(v) ? v : s;
  }
  // Parse rows of numbers ("x y" per line, commas or spaces); "" -> undefined; bad -> string.
  function parseRows(raw, width) {
    var s = String(raw == null ? "" : raw).trim();
    if (s === "") return undefined;
    var rows = [];
    var lines = s.split(/\n+/);
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim();
      if (!line) continue;
      var parts = line.split(/[\s,;]+/), row = [];
      for (var j = 0; j < parts.length; j++) {
        var v = parse(parts[j]);
        if (typeof v !== "number") return s;
        row.push(v);
      }
      if (width && row.length !== width) return s;
      rows.push(row);
    }
    return rows;
  }
  function parseList(raw) {
    var s = String(raw == null ? "" : raw).trim();
    if (s === "") return undefined;
    var out = [], parts = s.split(/[\s,;]+/);
    for (var i = 0; i < parts.length; i++) {
      var v = parse(parts[i]);
      if (typeof v !== "number") return s;
      out.push(v);
    }
    return out;
  }
  // P2-4: never pass an own property whose value is undefined. Optional inputs that were
  // not filled in are left out of the parameter object altogether.
  function clean(obj) {
    if (Array.isArray(obj)) return obj.map(clean);
    if (obj === null || typeof obj !== "object") return obj;
    var out = {};
    Object.keys(obj).forEach(function (k) { if (obj[k] !== undefined) out[k] = clean(obj[k]); });
    return out;
  }
  function getPath(obj, path) {
    return path.split(".").reduce(function (o, k) { return o == null ? undefined : o[k]; }, obj);
  }
  // Format without hiding small values: never rounds a nonzero value to 0.
  function fmt(v) {
    if (v === null || v === undefined) return null;
    if (typeof v === "boolean") return String(v);
    if (typeof v === "string") return v;
    if (typeof v !== "number" || !isFinite(v)) return null;
    if (v === 0) return "0";
    var a = Math.abs(v);
    if (a < 1e-3 || a >= 1e7) return v.toExponential(4);
    return v.toLocaleString("en-US", { maximumSignificantDigits: 6, useGrouping: false });
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function noteText(n, li) { return n[1] + ": " + (MSG[n[1]] ? MSG[n[1]][li] : n[1]) + (n[2] ? " (" + n[2] + ")" : ""); }
  function noteFor(r, keys) {
    for (var i = 0; i < r.notes.length; i++) {
      var f = r.notes[i][2];
      if (f && keys.some(function (k) { return f === k || f.indexOf(k + "[") === 0; })) return r.notes[i];
    }
    return null;
  }

  // ------------------------------------------------------------------ fields
  // Field: { k: parameter key, label: [3], def: default text, kind: "num" | "opt" | "sel" | "rows" | "list",
  //          opts: [[value, [3]]], width: columns for "rows", show: function (g) -> bool }
  function F(k, label, def, kind, extra) {
    var f = { k: k, label: label, def: def, kind: kind };
    if (extra) Object.keys(extra).forEach(function (x) { f[x] = extra[x]; });
    return f;
  }
  var OPT = L3(" (optional)", "（可选）", " (선택)");
  function opt(label) { return [label[0] + OPT[0], label[1] + OPT[1], label[2] + OPT[2]]; }
  var PROJ = [["rectilinear", L3("rectilinear", "直线", "직선")], ["equidistant", L3("equidistant", "等距", "등거리")],
              ["equisolid", L3("equisolid angle", "等立体角", "등입체각")], ["stereographic", L3("stereographic", "球极", "스테레오그래픽")],
              ["orthographic", L3("orthographic", "正交", "정사영")]];
  var AZ = [["axisymmetric", L3("axisymmetric", "轴对称", "축대칭")], ["azimuth", L3("azimuth given below", "下方给出方位角", "아래에 방위각 입력")],
            ["", L3("not stated", "未说明", "미기재")]];
  var UNIT = [["field", L3("field (normalised)", "field（归一化）", "field(정규화)")], ["mm", L3("image height [mm]", "像高 [mm]", "이미지 높이 [mm]")]];

  // ------------------------------------------------------------------ tools
  // A panel: { title, fields, build(g) -> params, run(api, p) -> {r, ...}, rows: [[label, getter, unit, keys]],
  //            texts(res, li) -> [[cls, text]], chart(res, li) -> spec, extra(res, li, box) }
  var TOOLS = {};

  function physicalSize(g) { return g.size_mode === "physical"; }
  function pixelSize(g) { return !physicalSize(g); }

  TOOLS.geometry = { panels: [{
    title: L3("Sensor geometry and field of view", "传感器几何与视场角", "센서 기하와 화각"),
    fields: [
      F("size_mode", L3("Size input", "尺寸输入方式", "크기 입력 방식"), "pixels", "sel",
        { opts: [["pixels", L3("Pixel count and pitch", "像素数与间距", "픽셀 수와 피치")],
                 ["physical", L3("Physical dimensions", "物理尺寸", "물리적 크기")]] }),
      F("width_mm", L3("Active width [mm]", "有效宽度 [mm]", "유효 폭 [mm]"), "4", "num", {show: physicalSize}),
      F("height_mm", L3("Active height [mm]", "有效高度 [mm]", "유효 높이 [mm]"), "3", "num", {show: physicalSize}),
      F("n_x", L3("Native pixels n_x", "原生像素 n_x", "원본 픽셀 n_x"), "4000", "num", {show: pixelSize}),
      F("n_y", L3("Native pixels n_y", "原生像素 n_y", "원본 픽셀 n_y"), "3000", "num", {show: pixelSize}),
      F("pitch_um", L3("Native pitch p [µm]", "原生像素间距 p [µm]", "원본 픽셀 피치 p [µm]"), "1.0", "num", {show: pixelSize}),
      F("crop_n_x", opt(L3("Crop width [px]", "裁剪宽度 [px]", "크롭 폭 [px]")), "", "opt", {show: pixelSize}),
      F("crop_n_y", opt(L3("Crop height [px]", "裁剪高度 [px]", "크롭 높이 [px]")), "", "opt", {show: pixelSize}),
      F("crop_x0", opt(L3("Crop start x0 [px] (empty = centred)", "裁剪起点 x0 [px]（空 = 居中）", "크롭 시작 x0 [px] (비우면 중앙)")), "", "opt", {show: pixelSize}),
      F("crop_y0", opt(L3("Crop start y0 [px] (empty = centred)", "裁剪起点 y0 [px]（空 = 居中）", "크롭 시작 y0 [px] (비우면 중앙)")), "", "opt", {show: pixelSize}),
      F("binning", opt(L3("Binning k (k × k)", "合并 k（k × k）", "비닝 k (k × k)")), "", "opt", {show: pixelSize}),
      F("resize_out_n_x", opt(L3("Resize output width [samples]", "缩放输出宽度 [样点]", "리사이즈 출력 폭 [샘플]")), "", "opt", {show: pixelSize}),
      F("resize_out_n_y", opt(L3("Resize output height [samples]", "缩放输出高度 [样点]", "리사이즈 출력 높이 [샘플]")), "", "opt", {show: pixelSize}),
      F("projection", L3("Projection", "投影", "투영"), "rectilinear", "sel", { opts: PROJ }),
      F("f_mm", opt(L3("Focal length f [mm] (or a target FOV)", "焦距 f [mm]（或目标视场角）", "초점 거리 f [mm] (또는 목표 화각)")), "4", "opt"),
      F("target_fov_deg", opt(L3("Target FOV [°] (inverse; leave f empty)", "目标视场角 [°]（反求；f 留空）", "목표 화각 [°] (역계산, f는 비움)")), "", "opt"),
      F("fov_axis", L3("Target FOV axis", "目标视场角方向", "목표 화각 축"), "h", "sel",
        { opts: [["h", L3("horizontal", "水平", "수평")], ["v", L3("vertical", "垂直", "수직")], ["d", L3("diagonal", "对角", "대각")]] }),
      F("s_o_mm", opt(L3("Object distance s_o [mm] (empty = infinity)", "物距 s_o [mm]（空 = 无穷远）", "물체 거리 s_o [mm] (비우면 무한대)")), "", "opt")
    ],
    build: function (g) {
      var p = {};
      var dimensions = physicalSize(g) ? ["width_mm", "height_mm"] :
        ["n_x", "n_y", "pitch_um", "crop_n_x", "crop_n_y", "crop_x0", "crop_y0", "binning",
         "resize_out_n_x", "resize_out_n_y"];
      dimensions.concat(["f_mm", "target_fov_deg", "s_o_mm"]).forEach(function (k) { p[k] = g[k]; });
      p.projection = g.projection;
      if (g.target_fov_deg !== undefined) p.fov_axis = g.fov_axis;
      return p;
    },
    run: function (api, p) {
      var r = api.geometry(p), native = null;
      if (!r.invalid.length) {        // the uncropped sensor with the same optics, for the "native" row
        var q = {};
        ["n_x", "n_y", "pitch_um", "width_mm", "height_mm", "f_mm", "target_fov_deg", "fov_axis", "s_o_mm", "projection"].forEach(function (k) {
          if (p[k] !== undefined) q[k] = p[k];
        });
        native = api.geometry(q);
      }
      return { r: r, native: native };
    },
    rows: [
      [L3("Native active area", "原生有效区", "원본 유효 영역"), function (x) { return x.native ? [x.native.v.width_mm, x.native.v.height_mm] : [null]; }, "mm", []],
      [L3("Native pitch", "原生像素间距", "원본 픽셀 피치"), "native_pitch_um", "µm"],
      [L3("Cropped active area (W × H)", "裁剪后有效区（W × H）", "크롭 후 유효 영역 (W × H)"), ["width_mm", "height_mm"], "mm"],
      [L3("Active diagonal", "有效区对角线", "유효 영역 대각선"), "diag_mm", "mm"],
      [L3("Binned resolution", "合并后分辨率", "비닝 후 해상도"), ["binned_n_x", "binned_n_y"], "px"],
      [L3("Binned sample pitch", "合并后采样间距", "비닝 후 샘플 피치"), "binned_pitch_um", "µm"],
      [L3("Output resolution (after resize)", "输出分辨率（缩放后）", "출력 해상도 (리사이즈 후)"), ["out_n_x", "out_n_y"], ""],
      [L3("Output sample pitch (x × y)", "输出采样间距（x × y）", "출력 샘플 피치 (x × y)"), ["out_sample_pitch_x_um", "out_sample_pitch_y_um"], "µm"],
      [L3("Image distance s_i", "像距 s_i", "상 거리 s_i"), "s_i_mm", "mm"],
      [L3("Magnification m", "放大率 m", "배율 m"), "m", ""],
      [L3("Focus extension s_i − f", "对焦移动量 s_i − f", "초점 이동량 s_i − f"), "focus_extension_mm", "mm"],
      [L3("Horizontal FOV", "水平视场角", "수평 화각"), "hfov_deg", "°"],
      [L3("Vertical FOV", "垂直视场角", "수직 화각"), "vfov_deg", "°"],
      [L3("Diagonal FOV", "对角视场角", "대각 화각"), "dfov_deg", "°"],
      [L3("Focal length for the target FOV", "目标视场角所需焦距", "목표 화각에 필요한 초점 거리"), "f_mm_for_target", "mm"],
      [L3("f_x, f_y (focused, output pixels)", "f_x、f_y（对焦状态，输出像素）", "f_x, f_y (초점 상태, 출력 픽셀)"), ["fx_px", "fy_px"], "px"],
      [L3("f_x, f_y at infinity", "无穷远时 f_x、f_y", "무한대에서 f_x, f_y"), ["fx_px_at_infinity", "fy_px_at_infinity"], "px"],
      [L3("Object-side coverage (W × H)", "物方覆盖（W × H）", "물체 측 범위 (W × H)"), ["object_field_w_mm", "object_field_h_mm"], "mm"]
    ],
    why: function (key, x) {
      if (key === "f_mm_for_target") return L3("only in target-FOV mode", "仅在目标视场角模式下有值", "목표 화각 모드에서만 값이 있음");
      if (key === "object_field_w_mm") return L3("object at infinity", "物体在无穷远", "물체가 무한대에 있음");
      if (/fov_deg$/.test(key) && x.r.notes.some(function (n) { return n[1] === "I_FOV_ASYMMETRIC"; })) return MSG.I_FOV_ASYMMETRIC;
      return null;
    },
    texts: function (x) {
      return [["tc-info", L3("Order: crop → binning → resize. Resize changes only the output samples and their pitch; the physical active area, the FOV and the pixel aperture stay the same. The native array centre is assumed to be on the optical axis.",
                             "顺序：裁剪 → 合并 → 缩放。缩放只改变输出样点及其间距；物理有效区、视场角和像素孔径不变。假定原生阵列中心位于光轴上。",
                             "순서: 크롭 → 비닝 → 리사이즈. 리사이즈는 출력 샘플과 그 피치만 바꾸며 물리적 유효 영역, 화각, 픽셀 개구는 그대로입니다. 원본 어레이의 중심이 광축 위에 있다고 가정합니다.")]];
    }
  }, {
    title: L3("Intrinsics under crop and scale", "裁剪与缩放后的内参", "크롭과 스케일 후 내부 파라미터"),
    fields: [
      F("fx", L3("f_x [px]", "f_x [px]", "f_x [px]"), "800", "num"),
      F("fy", L3("f_y [px]", "f_y [px]", "f_y [px]"), "1000", "num"),
      F("cx", L3("c_x [px]", "c_x [px]", "c_x [px]"), "319.5", "num"),
      F("cy", L3("c_y [px]", "c_y [px]", "c_y [px]"), "239.5", "num"),
      F("crop_x0", opt(L3("Crop start x0 [input px]", "裁剪起点 x0 [输入像素]", "크롭 시작 x0 [입력 px]")), "10", "opt"),
      F("crop_y0", opt(L3("Crop start y0 [input px]", "裁剪起点 y0 [输入像素]", "크롭 시작 y0 [입력 px]")), "20", "opt"),
      F("scale_x", L3("Scale s_x (output / input)", "比例 s_x（输出/输入）", "스케일 s_x (출력/입력)"), "0.5", "num"),
      F("scale_y", L3("Scale s_y (output / input)", "比例 s_y（输出/输入）", "스케일 s_y (출력/입력)"), "0.25", "num"),
      F("convention", L3("Pixel-centre convention (required)", "像素中心约定（必需）", "픽셀 중심 규약 (필수)"), "half_pixel", "sel",
        { opts: [["half_pixel", L3("half_pixel (area average)", "half_pixel（面积平均）", "half_pixel (면적 평균)")],
                 ["origin", L3("origin (point sampling)", "origin（点采样）", "origin (점 샘플링)")], ["", UI.notChosen]] }),
      F("sample_origin_u0", opt(L3("Sampling centroid u0 [input px] (replaces the convention)", "采样质心 u0 [输入像素]（取代约定）", "샘플링 중심 u0 [입력 px] (규약 대신 사용)")), "", "opt"),
      F("sample_origin_v0", opt(L3("Sampling centroid v0 [input px]", "采样质心 v0 [输入像素]", "샘플링 중심 v0 [입력 px]")), "", "opt")
    ],
    build: function (g) {
      return { fx: g.fx, fy: g.fy, cx: g.cx, cy: g.cy, crop_x0: g.crop_x0, crop_y0: g.crop_y0, scale_x: g.scale_x,
               scale_y: g.scale_y, convention: g.convention === "" ? undefined : g.convention,
               sample_origin_u0: g.sample_origin_u0, sample_origin_v0: g.sample_origin_v0 };
    },
    run: function (api, p) { return { r: api.intrinsics_transform(p) }; },
    rows: [
      [L3("f_x′, f_y′", "f_x′、f_y′", "f_x′, f_y′"), ["fx", "fy"], "px"],
      [L3("c_x′, c_y′ (principal point)", "c_x′、c_y′（主点）", "c_x′, c_y′ (주점)"), ["cx", "cy"], "px"]
    ],
    texts: function () {
      return [["tc-info", L3("Integer pixel coordinates are pixel centres. half_pixel: u′ = s(u − x0 + ½) − ½, for outputs that average a block of input pixels. origin: u′ = s(u − x0), for outputs that take every k-th sample. Choose from the actual resampling, not from a library function name. Crop then scale: the crop offset is in input pixels; for scale then crop, call twice with the second offset in output pixels.",
                             "整数像素坐标是像素中心。half_pixel：u′ = s(u − x0 + ½) − ½，适用于输出为输入像素块平均的情形。origin：u′ = s(u − x0)，适用于每隔 k 个取一个样点的情形。按实际重采样方式选择，不要依据库函数名称推断。先裁剪后缩放时裁剪偏移在输入像素；先缩放后裁剪时分两次计算，第二次偏移以输出像素计。",
                             "정수 픽셀 좌표는 픽셀 중심입니다. half_pixel: u′ = s(u − x0 + ½) − ½, 입력 픽셀 블록을 평균하는 출력에 사용합니다. origin: u′ = s(u − x0), k개마다 한 샘플을 취하는 출력에 사용합니다. 라이브러리 함수 이름이 아니라 실제 리샘플링 방식으로 고르십시오. 크롭 후 스케일이면 크롭 오프셋은 입력 픽셀 단위이고, 스케일 후 크롭이면 두 번 계산하며 두 번째 오프셋은 출력 픽셀 단위입니다.")]];
    }
  }] };

  TOOLS.dof = { panels: [{
    fields: [
      F("f_mm", L3("Focal length f [mm]", "焦距 f [mm]", "초점 거리 f [mm]"), "4", "num"),
      F("N", L3("F-number N", "F 数 N", "F 넘버 N"), "2", "num"),
      F("coc_um", L3("Circle of confusion c [µm] (required; 3 is an example)", "弥散圆 c [µm]（必需；3 为示例）", "착란원 c [µm] (필수, 3은 예제)"), "3", "num"),
      F("s_mm", L3("Focus distance s [mm]", "对焦距离 s [mm]", "초점 거리 s [mm]"), "1000", "num"),
      F("pupil_mag", opt(L3("Pupil magnification m_p (default 1)", "光瞳放大率 m_p（默认 1）", "동공 배율 m_p (기본 1)")), "", "opt")
    ],
    build: function (g) { return { f_mm: g.f_mm, N: g.N, coc_um: g.coc_um, s_mm: g.s_mm, pupil_mag: g.pupil_mag }; },
    run: function (api, p) { return { r: api.depth_of_field(p) }; },
    rows: [
      [L3("Hyperfocal distance H", "超焦距 H", "과초점 거리 H"), "H_mm", "mm"],
      [L3("Focus parameter h", "对焦参数 h", "초점 파라미터 h"), "h", ""],
      [L3("Near limit", "近景深极限", "근거리 한계"), "near_mm", "mm"],
      [L3("Far limit", "远景深极限", "원거리 한계"), "far_mm", "mm", null, "far"],
      [L3("Depth of field (object side)", "景深（物方）", "피사계 심도 (물체 측)"), "dof_mm", "mm", null, "far"],
      [L3("Working F-number N_w", "工作 F 数 N_w", "작동 F 넘버 N_w"), "N_w", ""],
      [L3("Depth of focus, half width ±N_w c (image side)", "焦深半宽 ±N_w c（像方）", "초점 심도 반폭 ±N_w c (상 측)"), "depth_of_focus_half_um", "µm"],
      [L3("Depth of focus, total width 2 N_w c", "焦深总宽 2 N_w c", "초점 심도 전체 폭 2 N_w c"), "depth_of_focus_total_um", "µm"],
      [L3("CoC used", "所用弥散圆", "사용한 착란원"), "coc_um_used", "µm"]
    ],
    texts: function () {
      return [["tc-info", L3("“∞” is a physically infinite far limit (focus at or beyond H). “N/A” is a value that is not defined for the input; an invalid input gives no result. The circle of confusion is a viewing convention and has no default.",
                             "“∞”表示远景深在物理上为无穷远（对焦距离不小于 H）。“N/A”表示该输入下没有定义的值；输入无效时不给结果。弥散圆是观看约定，没有默认值。",
                             "“∞”는 원거리 한계가 물리적으로 무한대임을 뜻합니다(초점 거리가 H 이상). “N/A”는 해당 입력에서 정의되지 않는 값이며, 입력이 유효하지 않으면 결과가 없습니다. 착란원은 관찰 조건에 따른 약속이며 기본값이 없습니다.")]];
    },
    draw: "dof"
  }] };

  var SCOPE = L3("Monochrome square sampling, principal axis only; Bayer CFA and demosaicing are not modelled.",
                 "单色方格采样，仅主轴方向；不模拟 Bayer CFA 和去马赛克。",
                 "단색 정사각 샘플링, 주축 방향만 다룹니다. Bayer CFA와 디모자이크는 모델링하지 않습니다.");
  var PASSBAND = L3("Ideal monochromatic model: the optical passband is already inside the first Nyquist zone; finer pixels record no new spatial frequencies and cannot reduce optical aliasing further.",
                    "理想单色模型：光学通带已位于第一奈奎斯特区内；更细的像素不会记录新的空间频率，也无法进一步减少光学混叠。",
                    "이상 단색 모델: 광학 통과 대역이 이미 제1 나이퀴스트 영역 안에 있습니다. 더 작은 픽셀은 새로운 공간 주파수를 기록하지 않으며 광학 앨리어싱을 더 줄일 수도 없습니다.");
  TOOLS.diffraction_mtf = { panels: [{
    fields: [
      F("lambda_nm", L3("Wavelength λ [nm] (200–2000)", "波长 λ [nm]（200–2000）", "파장 λ [nm] (200–2000)"), "550", "num"),
      F("N_w", L3("Working F-number N_w", "工作 F 数 N_w", "작동 F 넘버 N_w"), "2.8", "num"),
      F("pitch_um", L3("Sample pitch p [µm]", "采样间距 p [µm]", "샘플 피치 p [µm]"), "0.7", "num"),
      F("aperture_um", opt(L3("Pixel aperture a [µm] (default = p)", "像素孔径 a [µm]（默认 = p）", "픽셀 개구 a [µm] (기본 = p)")), "", "opt"),
      F("nu_cy_mm", opt(L3("Frequencies [cy/mm] (empty = default grid)", "频率 [cy/mm]（空 = 默认网格）", "주파수 [cy/mm] (비우면 기본 격자)")), "", "list")
    ],
    build: function (g) { return { lambda_nm: g.lambda_nm, N_w: g.N_w, pitch_um: g.pitch_um, aperture_um: g.aperture_um, nu_cy_mm: g.nu_cy_mm }; },
    run: function (api, p) { return { r: api.diffraction_mtf(p) }; },
    rows: [
      [L3("Airy radius r₁ (first dark ring)", "艾里斑半径 r₁（第一暗环）", "에어리 반경 r₁ (첫 번째 어두운 고리)"), "airy_r1_um", "µm"],
      [L3("Airy diameter 2r₁", "艾里斑直径 2r₁", "에어리 지름 2r₁"), "airy_diameter_um", "µm"],
      [L3("FWHM", "FWHM", "FWHM"), "fwhm_um", "µm"],
      [L3("Energy inside r₁", "r₁ 内能量", "r₁ 안의 에너지"), "ee_first_ring", ""],
      [L3("Unit-integral PSF peak", "单位积分 PSF 峰值", "단위 적분 PSF 피크"), "psf_peak_per_um2", "µm⁻²"],
      [L3("Airy diameter / pitch (ratio only, not a resolution criterion)", "艾里斑直径/像素间距（仅为比值，不是分辨率判据）", "에어리 지름 / 피치 (비율일 뿐 해상도 기준 아님)"), "airy_diameter_over_pitch", ""],
      [L3("Optical cutoff 1/(λ N_w)", "光学截止频率 1/(λ N_w)", "광학 차단 주파수 1/(λ N_w)"), "cutoff_cy_mm", "cy/mm"],
      [L3("Nyquist 1/(2p)", "奈奎斯特频率 1/(2p)", "나이퀴스트 1/(2p)"), "nyquist_cy_mm", "cy/mm"],
      [L3("Q = λ N_w / p", "Q = λ N_w / p", "Q = λ N_w / p"), "Q", ""],
      [L3("Nyquist / cutoff = Q/2", "奈奎斯特/截止 = Q/2", "나이퀴스트 / 차단 = Q/2"), "nyquist_over_cutoff", ""],
      [L3("Label (rounded)", "显示分类（经取整）", "표시 분류 (반올림)"), "regime", ""],
      [L3("Aliasing possible (strict Q < 2)", "可能混叠（严格 Q < 2）", "앨리어싱 가능 (엄격 Q < 2)"), "aliasing_possible", ""],
      [L3("MTF at Nyquist: optical", "奈奎斯特处 MTF：光学", "나이퀴스트에서 MTF: 광학"), "mtf_at_nyquist.diff", ""],
      [L3("MTF at Nyquist: pixel aperture", "奈奎斯特处 MTF：像素孔径", "나이퀴스트에서 MTF: 픽셀 개구"), "mtf_at_nyquist.pix", ""],
      [L3("MTF at Nyquist: product", "奈奎斯特处 MTF：乘积", "나이퀴스트에서 MTF: 곱"), "mtf_at_nyquist.product", ""]
    ],
    texts: function (x) {
      var v = x.r.v, out = [];
      if (v.aliasing_possible === true) {
        out.push(["tc-warn", MSG.W_ALIASING_POSSIBLE]);
        if (v.regime === "Q=2") out.push(["tc-warn", L3("The label shows “Q=2” because it is rounded; the strict test Q < 2 is true, so the aliasing warning stays.",
                                                         "显示分类经过取整，因此为“Q=2”；严格判据 Q < 2 成立，所以混叠警告保留。",
                                                         "표시 분류는 반올림되어 “Q=2”로 보이지만 엄격한 조건 Q < 2가 참이므로 앨리어싱 경고는 유지됩니다.")]);
      } else if (v.aliasing_possible === false) out.push(["tc-info", PASSBAND]);
      out.push(["tc-info", SCOPE]);
      return out;
    },
    draw: "mtf"
  }] };

  function isKb(g) { return g.model === "kb4"; }
  function isBrown(g) { return g.model !== "kb4"; }
  TOOLS.distortion = { panels: [{
    fields: [
      F("model", L3("Model (forward only)", "模型（只有正向）", "모델 (정방향만)"), "brown5", "sel",
        { opts: [["brown5", L3("Brown–Conrady (k1, k2, k3, p1, p2)", "Brown–Conrady（k1、k2、k3、p1、p2）", "Brown–Conrady (k1, k2, k3, p1, p2)")],
                 ["kb4", L3("Kannala–Brandt fisheye (k1..k4)", "Kannala–Brandt 鱼眼（k1..k4）", "Kannala–Brandt 어안 (k1..k4)")]] }),
      F("k1", opt(L3("k1", "k1", "k1")), "-0.1", "opt"),
      F("k2", opt(L3("k2", "k2", "k2")), "", "opt"),
      F("k3", opt(L3("k3", "k3", "k3")), "", "opt"),
      F("p1", opt(L3("p1 (tangential)", "p1（切向）", "p1 (접선)")), "", "opt", { show: isBrown }),
      F("p2", opt(L3("p2 (tangential)", "p2（切向）", "p2 (접선)")), "", "opt", { show: isBrown }),
      F("k4", opt(L3("k4", "k4", "k4")), "", "opt", { show: isKb }),
      F("r_max", L3("Calibrated radius r_max (normalised)", "标定有效半径 r_max（归一化）", "보정 유효 반경 r_max (정규화)"), "1", "num", { show: isBrown }),
      F("theta_max_deg", L3("Calibrated angle θ_max [°] (0–90)", "标定有效角 θ_max [°]（0–90）", "보정 유효 각 θ_max [°] (0–90)"), "60", "num", { show: isKb }),
      F("points_b", L3("Points x′ y′ (normalised, one per line)", "点 x′ y′（归一化，每行一个）", "점 x′ y′ (정규화, 한 줄에 하나)"), "0.5 0\n0.3 0.4\n1.2 0", "rows", { width: 2, show: isBrown, param: "points" }),
      F("points_k", L3("Directions X Y Z (Z > 0, one per line)", "方向 X Y Z（Z > 0，每行一个）", "방향 X Y Z (Z > 0, 한 줄에 하나)"), "1 0 1\n0 0 1\n2 0 1", "rows", { width: 3, show: isKb, param: "points" })
    ],
    build: function (g) {
      var kb = isKb(g), c = { model: g.model, k1: g.k1, k2: g.k2, k3: g.k3 };
      if (kb) { c.k4 = g.k4; c.theta_max_deg = g.theta_max_deg; } else { c.p1 = g.p1; c.p2 = g.p2; c.r_max = g.r_max; }
      var pts = kb ? g.points_k : g.points_b;
      return { points: clean(Object.assign({}, c, { points: pts })), curve: clean(c), grid: clean(c) };
    },
    run: function (api, p) {
      var a = api.distort(p.points), b = api.distortion_curve(p.curve), c = api.distortion_grid(p.grid);
      return { r: a, curve: b, grid: c, kb: p.curve.model === "kb4", pts: p.points.points };
    },
    rows: [[L3("Radially monotonic in the declared range", "在声明范围内径向单调", "선언 범위에서 방사 단조"), "radial_monotonic", ""]],
    texts: function (x) {
      var out = [["tc-info", x.kb ?
        L3("Forward model: θ = atan r, θ_d = θ (1 + k1 θ² + k2 θ⁴ + k3 θ⁶ + k4 θ⁸), output (θ_d / r)(x′, y′); θ in radians, coefficients dimensionless.",
           "正向模型：θ = atan r，θ_d = θ (1 + k1 θ² + k2 θ⁴ + k3 θ⁶ + k4 θ⁸)，输出 (θ_d / r)(x′, y′)；θ 以弧度计，系数无量纲。",
           "정방향 모델: θ = atan r, θ_d = θ (1 + k1 θ² + k2 θ⁴ + k3 θ⁶ + k4 θ⁸), 출력 (θ_d / r)(x′, y′). θ는 라디안, 계수는 무차원입니다.") :
        L3("Forward model (1.26): undistorted normalised (x′, y′) → distorted (x″, y″); all coefficients are dimensionless.",
           "正向模型 (1.26)：无畸变归一化坐标 (x′, y′) → 有畸变坐标 (x″, y″)；所有系数无量纲。",
           "정방향 모델 (1.26): 왜곡 없는 정규화 좌표 (x′, y′) → 왜곡된 좌표 (x″, y″). 모든 계수는 무차원입니다.")],
        ["tc-info", L3("The monotonic check concerns the radial map only; it does not prove that the 2-D map is invertible. No inverse (undistortion) is provided.",
                       "单调检查只针对径向映射，不能证明二维映射可逆。不提供逆映射（去畸变）。",
                       "단조성 검사는 방사 매핑만 대상으로 하며 2차원 매핑의 가역성을 증명하지 않습니다. 역매핑(왜곡 보정)은 제공하지 않습니다.")]];
      [x.curve, x.grid].forEach(function (res) {
        if (res.diag) {
          var d = res.diag.r_u_monotonic_limit !== undefined ? "r_u = " + fmt(res.diag.r_u_monotonic_limit)
                                                            : "θ = " + fmt(res.diag.theta_monotonic_limit_deg) + "°";
          out.push(["tc-err", L3("Monotonic limit (diagnostic): ", "单调极限（诊断）：", "단조 한계 (진단): ").map(function (s) { return s + d; })]);
        }
      });
      return out;
    },
    draw: "distortion"
  }] };

  TOOLS.matching = { panels: [{
    fields: [
      F("n_x", L3("Pixels n_x", "像素 n_x", "픽셀 n_x"), "4000", "num"),
      F("n_y", L3("Pixels n_y", "像素 n_y", "픽셀 n_y"), "3000", "num"),
      F("pitch_um", L3("Pitch p [µm]", "像素间距 p [µm]", "픽셀 피치 p [µm]"), "1.0", "num"),
      F("binning", opt(L3("Binning k", "合并 k", "비닝 k")), "", "opt"),
      F("sensor_offset_mm", opt(L3("Sensor offset from axis [mm] (default 0)", "传感器相对光轴偏移 [mm]（默认 0）", "광축 대비 센서 오프셋 [mm] (기본 0)")), "", "opt"),
      F("f_mm", opt(L3("Focal length f [mm]", "焦距 f [mm]", "초점 거리 f [mm]")), "2", "opt"),
      F("N_w", opt(L3("Working F-number N_w (or N with s)", "工作 F 数 N_w（或 N 加 s）", "작동 F 넘버 N_w (또는 N과 s)")), "2", "opt"),
      F("N", opt(L3("Nominal F-number N", "名义 F 数 N", "공칭 F 넘버 N")), "", "opt"),
      F("s_mm", opt(L3("Object distance s [mm] (empty = infinity)", "物距 s [mm]（空 = 无穷远）", "물체 거리 s [mm] (비우면 무한대)")), "", "opt"),
      F("pupil_mag", opt(L3("Pupil magnification m_p", "光瞳放大率 m_p", "동공 배율 m_p")), "", "opt"),
      F("tau", opt(L3("Transmittance τ", "透过率 τ", "투과율 τ")), "0.9", "opt"),
      F("lambda_nm", L3("Wavelength λ [nm] (required)", "波长 λ [nm]（必需）", "파장 λ [nm] (필수)"), "550", "num"),
      F("target_hfov_deg", opt(L3("Target horizontal FOV [°]", "目标水平视场角 [°]", "목표 수평 화각 [°]")), "90", "opt"),
      F("image_circle_mm", opt(L3("Image circle [mm]", "像圈 [mm]", "이미지 서클 [mm]")), "6", "opt"),
      F("decenter_tol_mm", opt(L3("Decentre tolerance [mm]", "偏心公差 [mm]", "디센터 허용 오차 [mm]")), "0.5", "opt"),
      F("coc_um", opt(L3("Circle of confusion c [µm]", "弥散圆 c [µm]", "착란원 c [µm]")), "2", "opt"),
      F("focus_tolerance_halfwidth_um", opt(L3("Focus tolerance, half width ± [µm]", "对焦公差半宽 ± [µm]", "초점 허용 오차 반폭 ± [µm]")), "5", "opt"),
      F("cra_tol_deg", opt(L3("CRA tolerance [°]", "CRA 容差 [°]", "CRA 허용 오차 [°]")), "2", "opt"),
      F("lens_cra_table", opt(L3("Lens CRA table: x  CRA[°] per line", "镜头 CRA 表：每行 x  CRA[°]", "렌즈 CRA 표: 한 줄에 x  CRA[°]")),
        "0 0\n0.2 10\n0.4 18\n0.6 25\n0.8 30\n1.0 33", "rows", { width: 2 }),
      F("lens_cra_x_unit", L3("Lens table x unit", "镜头表横轴单位", "렌즈 표 x 단위"), "field", "sel", { opts: UNIT }),
      F("lens_field_norm_radius_mm", opt(L3("Lens: image height of field 1 [mm]", "镜头：field 1 对应像高 [mm]", "렌즈: field 1의 이미지 높이 [mm]")), "2.5", "opt"),
      F("lens_az", L3("Lens table azimuth", "镜头表方位", "렌즈 표 방위"), "axisymmetric", "sel", { opts: AZ }),
      F("lens_cra_azimuth_deg", opt(L3("Lens azimuth [°]", "镜头方位角 [°]", "렌즈 방위각 [°]")), "", "opt"),
      F("sensor_cra_table", opt(L3("Sensor CRA table: x  CRA[°] per line", "传感器 CRA 表：每行 x  CRA[°]", "센서 CRA 표: 한 줄에 x  CRA[°]")),
        "0 0\n0.2 8\n0.4 16\n0.6 24\n0.8 30\n1.0 34", "rows", { width: 2 }),
      F("sensor_cra_x_unit", L3("Sensor table x unit", "传感器表横轴单位", "센서 표 x 단위"), "field", "sel", { opts: UNIT }),
      F("sensor_field_norm_radius_mm", opt(L3("Sensor: image height of field 1 [mm]", "传感器：field 1 对应像高 [mm]", "센서: field 1의 이미지 높이 [mm]")), "2.5", "opt"),
      F("sensor_az", L3("Sensor table azimuth", "传感器表方位", "센서 표 방위"), "axisymmetric", "sel", { opts: AZ }),
      F("sensor_cra_azimuth_deg", opt(L3("Sensor azimuth [°]", "传感器方位角 [°]", "센서 방위각 [°]")), "", "opt")
    ],
    build: function (g) {
      var p = {};
      ["n_x", "n_y", "pitch_um", "binning", "sensor_offset_mm", "f_mm", "N_w", "N", "s_mm", "pupil_mag", "tau", "lambda_nm",
       "target_hfov_deg", "image_circle_mm", "decenter_tol_mm", "coc_um", "focus_tolerance_halfwidth_um", "cra_tol_deg"]
        .forEach(function (k) { p[k] = g[k]; });
      ["lens", "sensor"].forEach(function (side) {
        var t = g[side + "_cra_table"];
        if (t === undefined) return;            // no table: leave all of its settings out
        p[side + "_cra_table"] = t;
        p[side + "_cra_x_unit"] = g[side + "_cra_x_unit"];
        if (g[side + "_cra_x_unit"] === "field") p[side + "_field_norm_radius_mm"] = g[side + "_field_norm_radius_mm"];
        if (g[side + "_az"] === "axisymmetric") p[side + "_cra_axisymmetric"] = true;
        else if (g[side + "_az"] === "azimuth") p[side + "_cra_azimuth_deg"] = g[side + "_cra_azimuth_deg"];
      });
      return p;
    },
    run: function (api, p) { return { r: api.matching(p) }; },
    rows: [],
    texts: function (x) {
      return [["tc-info", L3("overall_pass = null: the checklist gives no overall verdict, score or pass rate. Each row stands alone; thresholds come from the vendors and the product requirements. “partial” and “n/a” are not a pass. cos⁴ is an ideal reference, not a limit.",
                             "overall_pass = null：检查表不给出总体结论、分数或通过率。各行相互独立；阈值来自厂商和产品需求。“partial”和“n/a”都不是通过。cos⁴ 是理想参考，不是极限。",
                             "overall_pass = null: 체크리스트는 종합 판정, 점수, 통과율을 주지 않습니다. 각 행은 독립적이며 기준값은 공급사와 제품 요구사항에서 옵니다. “partial”과 “n/a”는 통과가 아닙니다. cos⁴는 이상 기준이며 한계가 아닙니다.")]];
    },
    draw: "matching"
  }] };

  // ------------------------------------------------------------------ value summaries for the matching table
  function summary(item, v, li) {
    if (!v) return UI.na[li];
    function n(x, u) { var s = fmt(x); return s === null ? UI.na[li] : s + (u ? " " + u : ""); }
    switch (item) {
      case "image_circle": return n(v.supplied_mm, "mm") + " / " + n(v.required_mm, "mm");
      case "fov": return n(v.hfov_deg, "°");
      case "sampling": return "Q = " + n(v.Q) + ", " + v.regime + ", aliasing_possible = " + v.aliasing_possible;
      case "mtf_at_nyquist": return n(v.diff) + " × " + n(v.pix) + " = " + n(v.product);
      case "cra": return v.max_abs_diff_deg === null ? UI.na[li] : n(v.max_abs_diff_deg, "°") + " @ " + n(v.at_mm, "mm");
      case "cos4_reference": return v.samples.map(function (s) { return n(s[0]) + ": " + n(100 * s[1]) + "%"; }).join(", ");
      case "focus": return "±" + n(v.half_width_um, "µm") + " (" + n(v.total_width_um, "µm") + ")";
      case "axial_irradiance": return n(v.relative);
    }
    return JSON.stringify(v);
  }
  function criterionText(c) {
    if (!c) return "–";
    return Object.keys(c).filter(function (k) { return c[k] !== null && c[k] !== undefined; })
      .map(function (k) { return k + " = " + (typeof c[k] === "number" ? fmt(c[k]) : String(c[k])); }).join(", ") || "–";
  }

  // ------------------------------------------------------------------ SVG charts
  var NS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }
  function num(x) { return typeof x === "number" && isFinite(x); }
  var MAXF = Number.MAX_VALUE;
  function sat(v) { return v > MAXF ? MAXF : v < -MAXF ? -MAXF : v; }
  // Axis interval that is finite, ordered and has a positive width. A zero width (a single
  // value, all zeros) is widened symmetrically; nothing here can overflow to Infinity.
  function interval(lo, hi) {
    if (!num(lo) || !num(hi)) return null;
    if (hi < lo) { var t = lo; lo = hi; hi = t; }
    if (hi > lo) return [lo, hi];
    var d = lo === 0 ? 1 : Math.abs(lo) / 2;
    return [sat(lo - d), sat(hi + d)];
  }
  // Normalised position of v in [lo, hi] (0 at lo, 1 at hi). Half values are used when a
  // difference would overflow; the result is clamped, so SVG coordinates stay bounded.
  function axis(lo, hi) {
    var den = hi - lo, hden = hi / 2 - lo / 2;
    return function (v) {
      var u = v - lo, t = isFinite(den) && isFinite(u) ? u / den : (v / 2 - lo / 2) / hden;
      if (t !== t) return NaN;
      return t < -4 ? -4 : t > 5 ? 5 : t;
    };
  }
  // Steps 1, 2, 5 x 10^k as before. At most maxN + 3 ticks (never more than 64). Every loop bound is finite; if the step is not
  // representable or the tick values stop increasing, only the two ends are returned.
  function niceTicks(a, b, maxN) {
    if (!num(a) || !num(b) || !(b > a)) return num(a) ? [a] : [];
    var ends = [a, b], h = b / 2 - a / 2;
    if (!(h > 0)) return ends;
    var raw = h / Math.max(2, maxN) * 2;
    if (!(raw > 0) || !isFinite(raw)) return ends;
    var mag = Math.pow(10, Math.floor(Math.log10(raw))), step = null;
    if (!(mag > 0) || !isFinite(mag)) return ends;
    [1, 2, 5, 10].some(function (k) { var st = k * mag; if (isFinite(st) && st >= raw) { step = st; return true; } return false; });
    if (step === null) return ends;
    var first = Math.ceil(a / step - 1e-9) * step, lim = Math.min(maxN + 3, 64), out = [];
    if (!isFinite(first)) return ends;
    for (var i = 0; i < lim; i++) {
      var v = first + i * step;
      if (!isFinite(v) || v > b + step * 1e-9) break;
      if (out.length && !(v > out[out.length - 1])) return ends;
      out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
    }
    return out.length ? out : ends;
  }
  // Last line of defence: every geometric SVG attribute must be finite; otherwise the chart is
  // removed and a note says so. The result table above it is not affected.
  var GEOM = ["x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "width", "height", "d", "viewBox", "transform"];
  function svgFinite(root) {
    var nodes = [root].concat(Array.prototype.slice.call(root.querySelectorAll("*")));
    return nodes.every(function (n) {
      return GEOM.every(function (k) { var v = n.getAttribute(k); return v === null || !/NaN|Infinity/.test(v); });
    });
  }
  function degrade(box, li) { box.appendChild(el("p", "tc-note tc-warn oc-degraded", UI.noChart[li])); return null; }
  // spec: { x:[3], y:[3], series:[{xs, ys, cls, name:[3]}], vlines:[{x, cls, name:[3]}], xr:[a,b], yr:[a,b], equal, segs }
  function lineChart(box, spec, li) {
    var bw = box.clientWidth, compact = bw > 0 && bw < 560;
    var W = compact ? Math.max(260, Math.floor(bw)) : 560, PH = compact ? 190 : 230;
    var m = { l: 56, r: 16, t: 12, b: 44 }, H = m.t + PH + m.b;
    var xi = spec.xr && interval(spec.xr[0], spec.xr[1]), yi = spec.yr && interval(spec.yr[0], spec.yr[1]);
    if (!xi || !yi) return degrade(box, li);
    var x0 = xi[0], x1 = xi[1], y0 = yi[0], y1 = yi[1];
    var PW = W - m.l - m.r;
    if (spec.equal) {                 // same scale on both axes (grids); half-widths in data units
      var hx = x1 / 2 - x0 / 2, hy = y1 / 2 - y0 / 2, cxm = x0 / 2 + x1 / 2, cym = y0 / 2 + y1 / 2;
      var ux = Math.max(hx, hy / PH * PW), uy = Math.max(hy, hx / PW * PH);
      if (!num(ux) || !num(uy)) return degrade(box, li);
      x0 = sat(cxm - ux); x1 = sat(cxm + ux); y0 = sat(cym - uy); y1 = sat(cym + uy);
      if (!(x1 > x0) || !(y1 > y0)) return degrade(box, li);
    }
    var ax = axis(x0, x1), ay = axis(y0, y1);
    function X(v) { return m.l + ax(v) * PW; }
    function Y(v) { return m.t + PH - ay(v) * PH; }
    var root = svg("svg", { viewBox: "0 0 " + W + " " + H, "class": compact ? "oc-chart oc-compact" : "oc-chart", role: "img",
                            "aria-label": spec.y[li] + " / " + spec.x[li] }, box);
    var nx = compact ? Math.max(2, Math.floor(PW / 60)) : 7;
    niceTicks(x0, x1, nx).forEach(function (t) {
      svg("line", { x1: X(t), x2: X(t), y1: m.t, y2: m.t + PH, "class": "oc-grid" }, root);
      svg("text", { x: X(t), y: m.t + PH + 16, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = fmt(t);
    });
    niceTicks(y0, y1, compact ? 4 : 6).forEach(function (t) {
      svg("line", { x1: m.l, x2: m.l + PW, y1: Y(t), y2: Y(t), "class": "oc-grid" }, root);
      svg("text", { x: m.l - 6, y: Y(t) + 4, "class": "oc-tick", "text-anchor": "end" }, root).textContent = fmt(t);
    });
    svg("rect", { x: m.l, y: m.t, width: PW, height: PH, "class": "oc-frame" }, root);
    svg("text", { x: m.l + PW / 2, y: H - 8, "class": "oc-axis", "text-anchor": "middle" }, root).textContent = spec.x[li];
    svg("text", { x: 14, y: m.t + PH / 2, "class": "oc-axis", "text-anchor": "middle",
                  transform: "rotate(-90 14 " + (m.t + PH / 2) + ")" }, root).textContent = spec.y[li];
    var clip = "oc" + Math.random().toString(36).slice(2);
    svg("rect", { x: m.l, y: m.t, width: PW, height: PH }, svg("clipPath", { id: clip }, svg("defs", {}, root)));
    var g = svg("g", { "clip-path": "url(#" + clip + ")" }, root);
    (spec.vlines || []).forEach(function (v, i) {
      if (!num(v.x)) return;
      svg("line", { x1: X(v.x), x2: X(v.x), y1: m.t, y2: m.t + PH, "class": "oc-ref oc-" + v.cls }, g);
      var tx = svg("text", { x: X(v.x) + 4, y: m.t + 14 + 14 * i, "class": "oc-tick oc-lbl-" + v.cls }, g);
      tx.textContent = v.name[li];
      if (X(v.x) + 4 + 8 * v.name[li].length > m.l + PW) { tx.setAttribute("x", X(v.x) - 4); tx.setAttribute("text-anchor", "end"); }
    });
    if (spec.segs) {
      var d = "";
      spec.segs.forEach(function (sg) {
        if (!sg || !sg[0] || !sg[1] || !num(sg[0][0]) || !num(sg[0][1]) || !num(sg[1][0]) || !num(sg[1][1])) return;
        d += "M" + X(sg[0][0]).toFixed(1) + " " + Y(sg[0][1]).toFixed(1) + "L" + X(sg[1][0]).toFixed(1) + " " + Y(sg[1][1]).toFixed(1);
      });
      if (d) svg("path", { d: d, "class": "oc-line oc-thin oc-c1" }, g);
    }
    var legY = m.t + 16;
    (spec.series || []).forEach(function (s, si) {
      var d = "", pen = false;
      s.xs.forEach(function (x, i) {              // null or non-finite values break the curve
        var y = s.ys[i];
        if (!num(x) || !num(y)) { pen = false; return; }
        if (s.dots) svg("circle", { cx: X(x), cy: Y(y), r: 3.5, "class": "oc-dot oc-" + s.cls }, g);
        else { d += (pen ? "L" : "M") + X(x).toFixed(1) + " " + Y(y).toFixed(1); pen = true; }
      });
      if (d) svg("path", { d: d, "class": "oc-line oc-" + s.cls + (s.dash ? " oc-dash" : "") }, g);
      if (!compact) {
        var lx = m.l + PW - 8;
        svg("rect", { x: lx - 16, y: legY + si * 16 - 6, width: 14, height: 4, "class": "oc-key oc-" + s.cls }, root);
        svg("text", { x: lx - 22, y: legY + si * 16, "class": "oc-tick", "text-anchor": "end" }, root).textContent = s.name[li];
      }
    });
    if (compact && spec.series && spec.series.length) {   // legend under the plot on narrow screens
      var ly = H + 4;
      spec.series.forEach(function (s) {
        svg("rect", { x: 6, y: ly + 4, width: 14, height: 4, "class": "oc-key oc-" + s.cls }, root);
        svg("text", { x: 26, y: ly + 10, "class": "oc-tick" }, root).textContent = s.name[li];
        ly += 18;
      });
      root.setAttribute("viewBox", "0 0 " + W + " " + (ly + 4));
    }
    if (!svgFinite(root)) { box.removeChild(root); return degrade(box, li); }
    return root;
  }
  function range(arrays, pad, zero) {
    var lo = Infinity, hi = -Infinity;
    arrays.forEach(function (a) { a.forEach(function (v) { if (num(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } }); });
    if (lo === Infinity) return null;
    if (zero) { lo = Math.min(0, lo); hi = Math.max(0, hi); }
    var p = (hi / 2 - lo / 2) * (2 * (pad || 0));      // finite for pad <= 0.5
    return [sat(lo - p), sat(hi + p)];
  }
  function order(xs) { return xs.map(function (x, i) { return i; }).sort(function (a, b) { return xs[a] - xs[b]; }); }
  function pick(arr, idx) { return idx.map(function (i) { return arr[i]; }); }

  function drawMtf(box, x, li) {
    var v = x.r.v, idx = order(v.nu_cy_mm), nu = pick(v.nu_cy_mm, idx);
    var cap = el("p", "oc-cap", L3("MTF from the core arrays; the optical MTF is exactly 0 at and beyond the cutoff.",
                                   "MTF 取自核心计算数组；在截止频率及以上光学 MTF 恰为 0。",
                                   "MTF는 코어 배열에서 가져오며 차단 주파수 이상에서 광학 MTF는 정확히 0입니다.")[li]);
    var xr = range([nu, [v.nyquist_cy_mm, v.cutoff_cy_mm]], 0, true);
    lineChart(box, {
      x: L3("spatial frequency [cy/mm]", "空间频率 [cy/mm]", "공간 주파수 [cy/mm]"), y: L3("MTF", "MTF", "MTF"),
      xr: xr, yr: [0, 1.05],
      series: [{ xs: nu, ys: pick(v.mtf_diff, idx), cls: "c1", name: L3("optical (diffraction)", "光学（衍射）", "광학 (회절)") },
               { xs: nu, ys: pick(v.mtf_pix, idx), cls: "c2", dash: true, name: L3("pixel aperture", "像素孔径", "픽셀 개구") },
               { xs: nu, ys: pick(v.mtf_product, idx), cls: "c3", name: L3("product", "乘积", "곱") }],
      vlines: [{ x: v.nyquist_cy_mm, cls: "ny", name: L3("Nyquist", "奈奎斯特", "나이퀴스트") },
               { x: v.cutoff_cy_mm, cls: "cut", name: L3("cutoff", "截止", "차단") }]
    }, li);
    box.appendChild(cap);
  }
  function drawDistortion(box, x, li) {
    var c = x.curve, g = x.grid;
    if (!c.invalid.length) {
      var xs = x.kb ? c.v.theta_deg : c.v.r_u;
      lineChart(box, {
        x: x.kb ? L3("field angle θ [°]", "视场角 θ [°]", "화각 θ [°]") : L3("undistorted radius r_u (normalised)", "无畸变半径 r_u（归一化）", "왜곡 없는 반경 r_u (정규화)"),
        y: L3("distortion D [%]", "畸变 D [%]", "왜곡 D [%]"),
        xr: range([xs], 0, true), yr: range([c.v.distortion_pct], 0.08, true) || [-1, 1],
        series: [{ xs: xs, ys: c.v.distortion_pct, cls: "c1", name: L3("D% (N/A at the centre)", "D%（中心处 N/A）", "D% (중심은 N/A)") }]
      }, li);
    }
    if (!g.invalid.length) {
      var all = [];
      g.v.grid.forEach(function (sg) { (sg || []).forEach(function (pt) { if (pt) all.push(pt); }); });
      var rx = range([all.map(function (p) { return p[0]; })], 0.05), ry = range([all.map(function (p) { return p[1]; })], 0.05);
      if (rx && ry) lineChart(box, {
        x: L3("x (distorted, normalised)", "x（畸变后，归一化）", "x (왜곡 후, 정규화)"), y: L3("y", "y", "y"),
        xr: rx, yr: ry, equal: true, segs: g.v.grid, series: []
      }, li);
    }
  }
  function drawDof(box, x, li) {
    var v = x.r.v;
    if (!num(v.near_mm) || !num(v.depth_of_focus_half_um)) return;
    var W = 560, H = 210, bw = box.clientWidth;
    if (bw > 0 && bw < 560) W = Math.max(280, Math.floor(bw));
    var root = svg("svg", { viewBox: "0 0 " + W + " " + H, "class": "oc-chart", role: "img",
                            "aria-label": "depth of field and depth of focus" }, box);
    // (a) object side, log distance axis
    var s = x.p.s_mm, far = v.far_infinite ? null : v.far_mm;
    // Log-distance axis. The margins are added in the log domain, so far = MAX_VALUE stays finite.
    var lo = Math.log10(v.near_mm) - Math.log10(2), hi = far ? Math.log10(far) + Math.log10(2) : Math.log10(s) + Math.log10(8);
    if (!num(lo) || !num(hi) || !(hi > lo)) { box.removeChild(root); return degrade(box, li); }
    var l = 16, r = W - 16;
    function X(dist) { var t = (Math.log10(dist) - lo) / (hi - lo); return l + (t < -1 ? -1 : t > 2 ? 2 : t) * (r - l); }
    svg("text", { x: l, y: 18, "class": "oc-axis" }, root).textContent =
      L3("(a) Object side: depth of field (log distance)", "(a) 物方：景深（对数距离）", "(a) 물체 측: 피사계 심도 (로그 거리)")[li];
    svg("line", { x1: l, x2: r, y1: 58, y2: 58, "class": "oc-frame" }, root);
    var x2 = far ? X(far) : r;
    svg("rect", { x: X(v.near_mm), y: 48, width: Math.max(2, x2 - X(v.near_mm)), height: 20, "class": "oc-band" }, root);
    if (!far) svg("text", { x: r - 2, y: 44, "class": "oc-tick", "text-anchor": "end" }, root).textContent = "→ ∞";
    svg("line", { x1: X(s), x2: X(s), y1: 40, y2: 76, "class": "oc-ref" }, root);
    svg("text", { x: X(v.near_mm), y: 88, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = fmt(v.near_mm) + " mm";
    svg("text", { x: X(s), y: 36, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = "s = " + fmt(s) + " mm";
    if (far) svg("text", { x: X(far), y: 88, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = fmt(far) + " mm";
    // (b) Image side: a band of fixed drawn width, labelled with ±N_w c (the value is in the table).
    var d = v.depth_of_focus_half_um, c0 = W / 2, hw = (W / 2 - 40) / 1.6;
    svg("text", { x: l, y: 122, "class": "oc-axis" }, root).textContent =
      L3("(b) Image side: depth of focus ±N_w c (µm)", "(b) 像方：焦深 ±N_w c（µm）", "(b) 상 측: 초점 심도 ±N_w c (µm)")[li];
    svg("line", { x1: l, x2: r, y1: 160, y2: 160, "class": "oc-frame" }, root);
    svg("rect", { x: c0 - hw, y: 150, width: 2 * hw, height: 20, "class": "oc-band oc-band2" }, root);
    svg("line", { x1: c0, x2: c0, y1: 140, y2: 180, "class": "oc-ref" }, root);
    svg("text", { x: c0, y: 136, "class": "oc-tick", "text-anchor": "middle" }, root).textContent =
      L3("image plane", "像面", "상면")[li];
    svg("text", { x: c0 - hw, y: 194, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = "−" + fmt(d) + " µm";
    svg("text", { x: c0 + hw, y: 194, "class": "oc-tick", "text-anchor": "middle" }, root).textContent = "+" + fmt(d) + " µm";
    if (!svgFinite(root)) { box.removeChild(root); return degrade(box, li); }
  }
  function drawMatching(box, x, li) {
    var t = el("table", "oc-check"), head = el("tr");
    [L3("Check", "检查项", "항목"), L3("Value", "数值", "값"), L3("Criterion", "判据", "기준"), L3("Status", "状态", "상태"), L3("Reason", "原因", "사유")]
      .forEach(function (h) { head.appendChild(el("th", null, h[li])); });
    t.appendChild(head);
    x.r.v.checklist.forEach(function (row) {
      var tr = el("tr");
      tr.appendChild(el("td", null, ITEM[row.item] ? ITEM[row.item][li] : row.item));
      tr.appendChild(el("td", null, summary(row.item, row.value, li)));
      tr.appendChild(el("td", null, criterionText(row.criterion)));
      var st = el("td", null, null), b = el("span", "oc-st oc-st-" + row.status.replace("/", ""), STATUS[row.status][li]);
      st.appendChild(b);
      tr.appendChild(st);
      tr.appendChild(el("td", null, REASON[row.reason] ? REASON[row.reason][li] : row.reason));
      t.appendChild(tr);
    });
    var wrap = el("div", "oc-scroll");
    wrap.appendChild(t);
    box.appendChild(wrap);
    var cra = x.r.v.checklist.filter(function (r0) { return r0.item === "cra"; })[0];
    if (cra) {
      var cv = cra.value, p = x.p;
      function az(side) {
        return p[side + "_cra_axisymmetric"] ? AZ[0][1][li] : p[side + "_cra_azimuth_deg"] !== undefined ? fmt(p[side + "_cra_azimuth_deg"]) + "°" : AZ[2][1][li];
      }
      var lines = [
        [L3("Compared at a common image height [mm]", "在共同像高 [mm] 处比较", "공통 이미지 높이 [mm]에서 비교"), cv.covered_from_mm === null ? UI.na[li] : fmt(cv.covered_from_mm) + " – " + fmt(cv.covered_to_mm) + " mm"],
        [L3("Azimuth (lens / sensor)", "方位（镜头/传感器）", "방위 (렌즈 / 센서)"), az("lens") + " / " + az("sensor")],
        [L3("Coverage", "覆盖", "커버리지"), cv.coverage === null ? UI.na[li] : cv.coverage],
        [L3("Maximum |difference|", "最大 |差值|", "최대 |차이|"), cv.max_abs_diff_deg === null ? UI.na[li] : fmt(cv.max_abs_diff_deg) + "° @ " + fmt(cv.at_mm) + " mm"],
        [L3("Within tolerance (compared range only)", "满足容差（仅比较区间）", "허용 오차 이내 (비교 구간만)"), cv.within_tolerance === null ? UI.na[li] : String(cv.within_tolerance)],
        [L3("CRA status", "CRA 状态", "CRA 상태"), STATUS[cra.status][li]]
      ];
      var d = el("table", "oc-detail");
      lines.forEach(function (ln) { var tr = el("tr"); tr.appendChild(el("td", null, ln[0][li])); tr.appendChild(el("td", null, ln[1])); d.appendChild(tr); });
      box.appendChild(el("p", "tc-group", L3("CRA comparison", "CRA 比较", "CRA 비교")[li]));
      box.appendChild(d);
    }
    box.appendChild(el("p", "tc-note tc-info", "overall_pass: " + (x.r.v.overall_pass === null ? "null" : String(x.r.v.overall_pass)) + " — " +
      L3("no overall verdict by design", "按设计不给总体结论", "설계상 종합 판정 없음")[li]));
  }
  var DRAW = { mtf: drawMtf, distortion: drawDistortion, dof: drawDof, matching: drawMatching };

  // ------------------------------------------------------------------ calculator
  function valueOf(row, r) {
    var g = row[1];
    if (typeof g === "function") return null;
    return Array.isArray(g) ? g.map(function (k) { return getPath(r.v, k); }) : [getPath(r.v, g)];
  }
  function setupPanel(api, panel, li, host) {
    function tr(v) { return Array.isArray(v) ? v[li] : v; }
    var sec = el("div", "oc-panel");
    if (panel.title) sec.appendChild(el("p", "oc-title", tr(panel.title)));
    var bar = el("div", "tc-presets"), reset = el("button", null, UI.reset[li]);
    reset.type = "button";
    bar.appendChild(reset);
    sec.appendChild(bar);
    sec.appendChild(el("p", "tc-note tc-info", UI.example[li]));
    sec.appendChild(el("p", "tc-group", UI.inputs[li]));
    var grid = el("div", "tc-grid"), inputs = {};
    panel.fields.forEach(function (f) {
      var wide = f.kind === "rows";
      var lab = el("label", wide ? "oc-wide" : null, tr(f.label)), inp;
      if (f.kind === "sel") {
        inp = el("select");
        f.opts.forEach(function (o) { var op = el("option", null, tr(o[1])); op.value = o[0]; inp.appendChild(op); });
      } else if (f.kind === "rows") {
        inp = el("textarea"); inp.rows = 4; inp.spellcheck = false;
      } else {
        inp = el("input"); inp.type = "text"; inp.setAttribute("inputmode", "decimal");
        if (f.kind === "opt" || f.kind === "list") inp.placeholder = UI.optional[li];
      }
      inp.setAttribute("data-optics-field", f.k);
      inp.value = f.def;
      lab.appendChild(inp);
      grid.appendChild(lab);
      inputs[f.k] = { el: inp, f: f, lab: lab };
    });
    sec.appendChild(grid);
    sec.appendChild(el("p", "tc-group", UI.result[li]));
    var table = el("table"), cells = [];
    (panel.rows || []).forEach(function (row) {
      var r0 = el("tr"), val = el("td");
      r0.appendChild(el("td", null, tr(row[0])));
      r0.appendChild(val);
      table.appendChild(r0);
      cells.push(val);
    });
    if (cells.length) sec.appendChild(table);
    var notes = el("div"), chart = el("div", "oc-chart-box");
    sec.appendChild(notes);
    sec.appendChild(chart);
    host.appendChild(sec);

    function gather(bad) {
      var g = {};
      Object.keys(inputs).forEach(function (k) {
        var f = inputs[k].f, raw = inputs[k].el.value, v;
        var shown = !f.show || f.show(gShow());
        inputs[k].lab.style.display = shown ? "" : "none";
        if (!shown) return;
        if (f.kind === "sel") v = raw;
        else if (f.kind === "rows") v = parseRows(raw, f.width);
        else if (f.kind === "list") v = parseList(raw);
        else v = parse(raw);
        if (typeof v === "string" && f.kind !== "sel") { bad.push(f.param || k); v = undefined; }
        if (v === undefined && f.kind === "num") bad.push(f.param || k);
        g[k] = v;
      });
      return g;
    }
    function gShow() {
      var g = {};
      Object.keys(inputs).forEach(function (k) { if (inputs[k].f.kind === "sel") g[k] = inputs[k].el.value; });
      return g;
    }
    function render() {
      var bad = [], g = gather(bad), p = clean(panel.build(g)), x;
      if (bad.length) x = { r: { v: {}, notes: [], invalid: bad }, p: p };
      else { x = panel.run(api, p); x.p = p; }
      var r = x.r, invalid = r.invalid.concat(x.curve ? x.curve.invalid : [], x.grid ? x.grid.invalid : []);
      Object.keys(inputs).forEach(function (k) {
        var key = inputs[k].f.param || k;
        inputs[k].el.classList.toggle("tc-bad", invalid.some(function (f) { return f === key || f.indexOf(key + "[") === 0 || f.indexOf(key + ".") === 0; }));
      });
      (panel.rows || []).forEach(function (row, i) {
        var cell = cells[i], vals = typeof row[1] === "function" ? row[1](x) : valueOf(row, r), keys = typeof row[1] === "function" ? [] : [].concat(row[1]);
        if (r.invalid.length) { cell.textContent = "–"; cell.title = ""; return; }
        if (row[4] === "far" && r.v.far_infinite === true) { cell.textContent = UI.inf[li] + (row[2] ? " " + row[2] : ""); cell.title = MSG.W_FAR_INFINITE[li]; return; }
        var s = vals.map(fmt);
        if (s.some(function (q) { return q === null; })) {
          var n = noteFor(r, keys), why = n ? (MSG[n[1]] || [n[1], n[1], n[1]]) : panel.why ? panel.why(keys[0], x) : null;
          cell.textContent = UI.na[li] + (why ? " — " + why[li] : "");
          cell.title = why ? why[li] : "";
          return;
        }
        cell.textContent = s.join(" × ") + (row[2] ? " " + row[2] : "");
        cell.title = "";
      });
      notes.textContent = "";
      if (invalid.length) {
        var errs = r.notes.concat(x.curve ? x.curve.notes : [], x.grid ? x.grid.notes : []).filter(function (n) { return n[0] === "err"; });
        notes.appendChild(el("p", "tc-note tc-err", UI.invalid[li] + " " + invalid.join(", ")));
        errs.forEach(function (n) { notes.appendChild(el("p", "tc-note tc-err", noteText(n, li))); });
        if (!r.invalid.length || !x.curve) { /* fall through for partial distortion results */ }
      } else notes.appendChild(el("p", "tc-note tc-ok", UI.ok[li]));
      if (!r.invalid.length) {
        var seen = {};
        r.notes.forEach(function (n) {
          if (n[0] === "err") return;
          var key = n[1] + (n[1] === "W_ABOVE_CUTOFF" || /^W_POINT/.test(n[1]) ? "" : n[2] || "");
          if (seen[key]) return;
          seen[key] = 1;
          var count = r.notes.filter(function (m) { return m[1] === n[1]; }).length;
          var q = noteText(n, li) + (count > 1 && (n[1] === "W_ABOVE_CUTOFF" || /^W_POINT/.test(n[1])) ? " ×" + count : "");
          notes.appendChild(el("p", "tc-note tc-" + n[0], q));
        });
      }
      if (panel.texts && !bad.length) panel.texts(x).forEach(function (t) { notes.appendChild(el("p", "tc-note " + t[0], t[1][li])); });
      chart.textContent = "";
      if (panel.draw === "distortion" && !bad.length) {
        if (!r.invalid.length) chart.appendChild(pointsTable(x, li));
        DRAW.distortion(chart, x, li);
      } else if (panel.draw && !r.invalid.length) DRAW[panel.draw](chart, x, li);
    }
    reset.addEventListener("click", function () {
      Object.keys(inputs).forEach(function (k) { inputs[k].el.value = inputs[k].f.def; });
      render();
    });
    Object.keys(inputs).forEach(function (k) {
      inputs[k].el.addEventListener("input", render);
      inputs[k].el.addEventListener("change", render);
    });
    render();
    return { render: render, chart: chart };
  }
  function pointsTable(x, li) {
    var t = el("table", "oc-detail"), head = el("tr");
    [L3("Input point", "输入点", "입력 점"), L3("Forward result", "正向结果", "정방향 결과")].forEach(function (h) { head.appendChild(el("th", null, h[li])); });
    t.appendChild(head);
    (x.pts || []).forEach(function (pt, i) {
      var out = x.r.v.points_distorted ? x.r.v.points_distorted[i] : null, tr = el("tr");
      tr.appendChild(el("td", null, "(" + pt.map(fmt).join(", ") + ")"));
      tr.appendChild(el("td", null, out ? "(" + out.map(fmt).join(", ") + ")" : UI.na[li] + " — " + (x.kb ? MSG.W_POINT_OUTSIDE_THETA_MAX : MSG.W_POINT_OUTSIDE_RMAX)[li]));
      t.appendChild(tr);
    });
    return t;
  }
  var resizeCleanup = new Map();
  function setup(root) {
    var api = window.OpticsCalculator, tool = TOOLS[root.getAttribute("data-optics-calculator")];
    if (!api || !tool) return;
    var lang = (root.getAttribute("data-lang") || document.documentElement.lang || "en").slice(0, 2);
    var li = LANGS[lang] == null ? 0 : LANGS[lang];
    root.textContent = "";
    var panels = tool.panels.map(function (panel) { return setupPanel(api, panel, li, root); });
    var drawn = root.clientWidth, pending = 0;
    function dispose() {
      clearTimeout(pending);
      window.removeEventListener("resize", onResize);
      resizeCleanup.delete(root);
    }
    function onResize() {                 // redraw when the card crosses the narrow-layout width
      clearTimeout(pending);
      pending = setTimeout(function () {
        if (!root.isConnected) { dispose(); return; }
        var w = root.clientWidth;
        if (w === drawn || (w >= 600 && drawn >= 600)) return;
        drawn = w;
        panels.forEach(function (p) { p.render(); });
      }, 120);
    }
    window.addEventListener("resize", onResize);
    resizeCleanup.set(root, dispose);
  }

  if (typeof module === "object" && module.exports) {
    module.exports = { TOOLS: TOOLS, MSG: MSG, UI: UI, REASON: REASON, STATUS: STATUS, ITEM: ITEM, SCOPE: SCOPE, PASSBAND: PASSBAND,
                       parse: parse, parseRows: parseRows, parseList: parseList, clean: clean, fmt: fmt, summary: summary,
                       chart: { niceTicks: niceTicks, interval: interval, axis: axis, range: range, lineChart: lineChart,
                                svgFinite: svgFinite, DRAW: DRAW } };
    return;
  }

  function init() {
    resizeCleanup.forEach(function (dispose, root) { if (!root.isConnected) dispose(); });
    document.querySelectorAll("[data-optics-calculator]").forEach(function (root) {
      if (!root.dataset.ready) { root.dataset.ready = "1"; setup(root); }
    });
  }
  if (typeof document$ !== "undefined") document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
