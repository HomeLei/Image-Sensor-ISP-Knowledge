/* Chapter 04 interactive calculators (page UI only).
 *
 * All numbers come from window.SensorNoiseCalculator (sensor-noise-calculator.js),
 * the same core that the Node tests compare with the Python tools. This file only
 * reads inputs, calls the core, formats the outputs and draws simple charts.
 *
 * Markup: <div class="timing-calc noise-calc" data-noise-calculator="TOOL" data-lang="en|zh|ko"></div>
 * TOOL: noise_model, dark_noise, compare_conversion_gain, fit_ptc, noise_metrics, normalize_exposure.
 */
(function () {
  "use strict";
  var LANGS = { en: 0, zh: 1, ko: 2 };

  var UI = {
    reset: ["Reset to example", "恢复示例值", "예제 값으로 초기화"],
    result: ["Result", "结果", "결과"],
    na: ["N/A", "N/A", "N/A"],
    invalid: ["Invalid input, no result:", "输入无效，未给出结果：", "입력이 유효하지 않아 결과가 없습니다:"],
    ok: ["Computed from the chapter's equations (theory, not a measurement).",
         "按本章公式计算（理论值，不是测量值）。",
         "이 장의 수식으로 계산한 값입니다(이론값이며 측정값이 아님)."],
    nochart: ["", "", ""],
    yes: ["yes", "是", "예"], no: ["no", "否", "아니요"], unknown: ["not stated", "未说明", "미기재"],
    inputs: ["Inputs", "输入", "입력"],
    chart: ["Chart", "图", "그래프"]
  };

  var MSG = {
    E_REQUIRED: ["A required value is missing", "缺少必需的值", "필수 값이 없습니다"],
    E_RANGE: ["A value is outside its allowed range or of the wrong type", "数值超出允许范围或类型不对", "값이 허용 범위를 벗어났거나 형식이 맞지 않습니다"],
    E_NONFINITE: ["A value is not a finite number", "数值不是有限数", "값이 유한한 수가 아닙니다"],
    E_NONPOSITIVE: ["A value must be greater than 0", "数值必须大于 0", "값은 0보다 커야 합니다"],
    E_SHAPE: ["A list has the wrong length or format", "列表长度或格式不对", "목록의 길이나 형식이 맞지 않습니다"],
    E_EMPTY: ["A list is empty", "列表为空", "목록이 비어 있습니다"],
    E_WHITE_LEVEL_RANGE: ["The white level must be a positive integer", "白电平必须是正整数", "화이트 레벨은 양의 정수여야 합니다"],
    E_BL_GE_WHITE: ["The black level must be below the white level", "黑电平必须低于白电平", "블랙 레벨은 화이트 레벨보다 낮아야 합니다"],
    E_FIT_TOO_FEW_POINTS: ["Fewer than 3 points inside the fit range", "拟合区间内少于 3 个点", "피팅 구간 안의 점이 3개 미만입니다"],
    E_FIT_DEGENERATE: ["The points do not define a line", "这些点不能确定一条直线", "점들로 직선을 정할 수 없습니다"],
    E_FIT_NONPOSITIVE_SLOPE: ["The fitted slope is not positive", "拟合斜率不为正", "피팅 기울기가 양수가 아닙니다"],
    E_NEGATIVE_VARIANCE: ["A variance is negative", "方差为负", "분산이 음수입니다"],
    E_ZERO_SLOPE: ["Zero slope with a negative offset: no root", "斜率为零且偏置为负：无零点", "기울기가 0이고 오프셋이 음수여서 근이 없습니다"],
    E_ZERO_READ_NOISE: ["Zero dark noise: the simplified DR is undefined", "暗噪声为零：简化 DR 无定义", "암노이즈가 0이어서 단순화 DR이 정의되지 않습니다"],
    E_RANDOM_SCALE_UNSUPPORTED: ["An estimated (random) scale factor is not supported", "不支持估计得到的（随机）缩放系数", "추정된(랜덤) 배율은 지원하지 않습니다"],
    E_ADC_STEP_UNSUPPORTED: ["Only adc_lsb_dn = 1 is supported here", "此处只支持 adc_lsb_dn = 1", "여기서는 adc_lsb_dn = 1만 지원합니다"],
    E_DARK_GROUP_INCONSISTENT: ["One dark group has different values", "同一暗组的数值不一致", "같은 다크 그룹의 값이 서로 다릅니다"],
    E_NO_MATCHED_DARK: ["A matched dark is missing", "缺少匹配的暗场", "매칭된 다크가 없습니다"],
    E_CONVENTION_REQUIRES_FIXED_T: ["This convention needs one exposure time", "该约定要求曝光时间相同", "이 규약은 노출 시간이 하나여야 합니다"],
    E_DARK_EXTRAPOLATION_FAILED: ["The dark variance cannot be extrapolated to t = 0", "暗方差无法外推到 t = 0", "다크 분산을 t = 0으로 외삽할 수 없습니다"],
    W_SATURATED: ["The signal is beyond saturation: N/A", "信号超过饱和：N/A", "신호가 포화를 넘었습니다: N/A"],
    W_LOW_DARK_NOISE: ["Dark variance below 0.24 Δ²: only an upper bound 0.40 Δ/K is given", "暗方差低于 0.24 Δ²：只给出上限 0.40 Δ/K", "다크 분산이 0.24 Δ² 미만이어서 상한 0.40 Δ/K만 제공합니다"],
    W_BELOW_THRESHOLD: ["Saturation is below the detection threshold", "饱和低于检测阈值", "포화가 검출 임계값보다 낮습니다"],
    W_NEGATIVE_B: ["The offset b is negative", "偏置 b 为负", "오프셋 b가 음수입니다"],
    W_NEGATIVE_INTERCEPT: ["The residual intercept is significantly negative", "残余截距显著为负", "잔여 절편이 유의하게 음수입니다"],
    W_NONLINEAR: ["Simplified linearity check above 3 % (a hint, sample-size dependent)", "简化线性检查超过 3%（提示，受样本量影响）", "단순화 선형성 검사가 3 %를 넘었습니다(표본 크기에 따른 힌트)"],
    W_WLS_FALLBACK: ["WLS conditions not met: OLS used", "不满足 WLS 条件：改用 OLS", "WLS 조건을 만족하지 않아 OLS를 사용했습니다"],
    W_X_ERROR: ["A point fails the 1 % x-error gate and is excluded", "某点未通过 1% x 误差门控，已排除", "1 % x 오차 기준을 통과하지 못한 점은 제외되었습니다"],
    W_GAIN_ORDER: ["K of HCG is lower than K of LCG: check the labels", "HCG 的 K 小于 LCG 的 K：请检查标签", "HCG의 K가 LCG의 K보다 작습니다: 라벨을 확인하십시오"],
    W_REQUANT_UNVERIFIED: ["Requantization noise independence not confirmed: b' is N/A", "未确认再量化噪声独立：b' 为 N/A", "재양자화 노이즈의 독립성이 확인되지 않아 b'는 N/A입니다"],
    W_NEGATIVE_COMPONENT: ["The corrected value is negative (a finite-sample estimate)", "修正值为负（有限样本估计）", "보정값이 음수입니다(유한 표본 추정값)"],
    W_FRAME_CORRELATION: ["A point carries the frame_correlation flag", "某点带有 frame_correlation 标志", "frame_correlation 플래그가 있는 점이 있습니다"],
    I_ASSUMED_ADC_LIMITED: ["Saturation assumed from the ADC top: (W − BL)/K", "饱和按 ADC 码顶假设：(W − BL)/K", "포화를 ADC 상한 (W − BL)/K로 가정했습니다"]
  };

  function L3(en, zh, ko) { return [en, zh, ko]; }
  var YN = [["true", UI.yes], ["false", UI.no]];

  // Field: [key, label, default, kind ("num" | "opt" | "sel" | "text"), tool path, options]
  var TOOLS = {
    noise_model: {
      fields: [
        ["K", L3("System gain K [DN/e⁻]", "系统增益 K [DN/e⁻]", "시스템 게인 K [DN/e⁻]"), "0.5", "num", "K"],
        ["sd", L3("Dark noise σ_d [e⁻]", "暗噪声 σ_d [e⁻]", "암노이즈 σ_d [e⁻]"), "2", "num", "sigma_d_e"],
        ["sat", L3("Saturation μ_e.sat [e⁻]", "饱和 μ_e.sat [e⁻]", "포화 μ_e.sat [e⁻]"), "10000", "num", "mu_e_sat"],
        ["dsnu", L3("DSNU [e⁻] (optional)", "DSNU [e⁻]（可选）", "DSNU [e⁻] (선택)"), "1", "opt", "dsnu_e"],
        ["prnu", L3("PRNU [%] (optional)", "PRNU [%]（可选）", "PRNU [%] (선택)"), "1", "opt", "prnu"],
        ["step", L3("ADC step adc_lsb_dn [DN]", "ADC 步长 adc_lsb_dn [DN]", "ADC 스텝 adc_lsb_dn [DN]"), "1", "num", "adc_lsb_dn"],
        ["q", L3("Include Δ²/12", "包含 Δ²/12", "Δ²/12 포함"), "true", "sel", "include_quantization", YN],
        ["x", L3("Signal x [DN above BL]", "信号 x [扣黑电平后 DN]", "신호 x [BL 차감 후 DN]"), "100", "num", "x_dn"]
      ],
      outputs: [
        ["a_dn", "a = K", "DN"], ["b_dn2", "b", "DN²"],
        ["x_read_eq_shot_dn", L3("shot = floor at x", "散粒 = 底噪 处的 x", "샷 = 플로어인 x"), "DN"],
        ["x_shot_eq_prnu_dn", L3("PRNU = shot at x", "PRNU = 散粒 处的 x", "PRNU = 샷인 x"), "DN"],
        ["var_temporal_dn2", L3("temporal variance at x (4.25)", "x 处时间方差 (4.25)", "x에서 시간 분산 (4.25)"), "DN²", 0],
        ["var_spatial_dn2", L3("spatial variance at x", "x 处空间方差", "x에서 공간 분산"), "DN²", 0],
        ["var_single_frame_dn2", L3("single-frame total variance", "单帧总方差", "단일 프레임 총 분산"), "DN²", 0],
        ["snr", L3("temporal SNR at x", "x 处时间 SNR", "x에서 시간 SNR"), "", 0],
        ["snr_db", L3("temporal SNR at x", "x 处时间 SNR", "x에서 시간 SNR"), "dB", 0],
        ["snr_total", L3("total SNR (with DSNU, PRNU)", "总 SNR（含 DSNU、PRNU）", "총 SNR(DSNU, PRNU 포함)"), "", 0]
      ],
      build: function (g) {
        return { K: g.K, sigma_d_e: g.sd, mu_e_sat: g.sat, dsnu_e: g.dsnu, prnu: pct(g.prnu),
                 adc_lsb_dn: g.step, include_quantization: g.q, x_dn: [g.x] };
      },
      call: function (api, p) { return api.noiseModel(p); },
      chart: function (api, p, r) {
        var top = p.mu_e_sat * p.K, xs = logspace(Math.max(top * 1e-5, 1e-3), top, 80);
        var v = api.noiseModel(Object.assign({}, p, { x_dn: xs })).v;
        return { x: L3("signal x [DN]", "信号 x [DN]", "신호 x [DN]"), y: L3("noise [DN rms]", "噪声 [DN rms]", "노이즈 [DN rms]"),
                 series: [{ xs: xs, ys: v.var_temporal_dn2.map(sqrtOrNull), cls: "c1",
                            name: L3("temporal", "时间", "시간") },
                          { xs: xs, ys: v.var_single_frame_dn2.map(sqrtOrNull), cls: "c2",
                            name: L3("single frame total", "单帧总计", "단일 프레임 합계") }],
                 vline: p.x_dn[0] > 0 ? p.x_dn[0] : null };
      }
    },
    dark_noise: {
      fields: [
        ["v", L3("Dark temporal variance [DN²]", "暗时间方差 [DN²]", "다크 시간 분산 [DN²]"), "4.083333", "num", "var_dark_dn2"],
        ["K", L3("System gain K [DN/e⁻]", "系统增益 K [DN/e⁻]", "시스템 게인 K [DN/e⁻]"), "0.5", "num", "K"],
        ["step", L3("ADC step adc_lsb_dn [DN]", "ADC 步长 adc_lsb_dn [DN]", "ADC 스텝 adc_lsb_dn [DN]"), "1", "num", "adc_lsb_dn"],
        ["qv", L3("Quantization variance [DN²] (optional, default Δ²/12)", "量化方差 [DN²]（可选，默认 Δ²/12）", "양자화 분산 [DN²] (선택, 기본 Δ²/12)"), "", "opt", "quant_var_dn2"],
        ["s2", L3("Measured spatial variance s² [DN²]", "实测空间方差 s² [DN²]", "측정 공간 분산 s² [DN²]"), "1.5", "num", "s2_measured"],
        ["sig2", L3("Temporal variance σ² [DN²]", "时间方差 σ² [DN²]", "시간 분산 σ² [DN²]"), "4.083333", "num", "sigma2"],
        ["Lf", L3("Frames averaged L", "平均帧数 L", "평균 프레임 수 L"), "16", "num", "L"],
        ["h", L3("Filter factor h (optional, default 1)", "滤波系数 h（可选，默认 1）", "필터 계수 h (선택, 기본 1)"), "", "opt", "h"]
      ],
      outputs: [
        ["sigma_d_e", L3("temporal dark noise σ_d", "时间暗噪声 σ_d", "시간 암노이즈 σ_d"), "e⁻"],
        ["status", L3("status", "状态", "상태"), ""],
        ["corrected", L3("spatial variance s² − h σ²/L", "空间方差 s² − h σ²/L", "공간 분산 s² − h σ²/L"), "DN²"]
      ],
      build: function (g) {
        return [{ var_dark_dn2: g.v, K: g.K, adc_lsb_dn: g.step, quant_var_dn2: g.qv },
                { s2_measured: g.s2, sigma2: g.sig2, L: g.Lf, h: g.h }];
      },
      call: function (api, p) {
        var a = api.darkFromVariance(p[0]), b = api.stackCorrect(p[1]);
        return { v: Object.assign({}, a.v, b.v), notes: a.notes.concat(b.notes),
                 invalid: a.invalid.concat(b.invalid) };
      }
    },
    compare_conversion_gain: {
      assume: L3("Theory example. A saturation value typed here is used as the ADC top of a theoretical mode (capacity_source = adc_top_theory), not as a measured full-well capacity; analog and digital gain are 1 and the exposure is fixed at 0.01 s. The linear ranges and the common light domain are your declarations, not checks of data.",
                  "理论示例。此处填写的饱和值作为理论模式的 ADC 上限使用（capacity_source = adc_top_theory），不是实测的满阱容量；模拟增益与数字增益为 1，曝光固定为 0.01 s。线性范围与共同光域是你的声明，不是对数据的检查。",
                  "이론 예제입니다. 여기에 입력한 포화 값은 이론 모드의 ADC 상한(capacity_source = adc_top_theory)으로 쓰이며 측정한 풀 웰 용량이 아닙니다. 아날로그·디지털 게인은 1, 노출은 0.01 s로 고정됩니다. 선형 범위와 공통 광 영역은 사용자의 선언이며 데이터 검사가 아닙니다."),
      fields: [
        ["hk", L3("HCG K [DN/e⁻]", "HCG K [DN/e⁻]", "HCG K [DN/e⁻]"), "2", "num", "H.K"],
        ["hs", L3("HCG σ_d [e⁻]", "HCG σ_d [e⁻]", "HCG σ_d [e⁻]"), "1.5", "num", "H.sigma_d_e"],
        ["hsat", L3("HCG saturation [e⁻] (optional)", "HCG 饱和 [e⁻]（可选）", "HCG 포화 [e⁻] (선택)"), "1919.5", "opt", "H.mu_e_sat"],
        ["lk", L3("LCG K [DN/e⁻]", "LCG K [DN/e⁻]", "LCG K [DN/e⁻]"), "0.5", "num", "L.K"],
        ["ls", L3("LCG σ_d [e⁻]", "LCG σ_d [e⁻]", "LCG σ_d [e⁻]"), "4", "num", "L.sigma_d_e"],
        ["lsat", L3("LCG saturation [e⁻] (optional)", "LCG 饱和 [e⁻]（可选）", "LCG 포화 [e⁻] (선택)"), "7678", "opt", "L.mu_e_sat"],
        ["bl", L3("Black level BL [DN]", "黑电平 BL [DN]", "블랙 레벨 BL [DN]"), "256", "num", "bl_dn"],
        ["w", L3("White level W [DN]", "白电平 W [DN]", "화이트 레벨 W [DN]"), "4095", "num", "white_level"],
        ["hlo", L3("HCG linear range from [e⁻]", "HCG 线性范围下限 [e⁻]", "HCG 선형 범위 하한 [e⁻]"), "3", "opt", "linear_range"],
        ["hhi", L3("HCG linear range to [e⁻]", "HCG 线性范围上限 [e⁻]", "HCG 선형 범위 상한 [e⁻]"), "1900", "opt", "linear_range"],
        ["llo", L3("LCG linear range from [e⁻]", "LCG 线性范围下限 [e⁻]", "LCG 선형 범위 하한 [e⁻]"), "20", "opt", "linear_range"],
        ["lhi", L3("LCG linear range to [e⁻]", "LCG 线性范围上限 [e⁻]", "LCG 선형 범위 상한 [e⁻]"), "7600", "opt", "linear_range"],
        ["sw", L3("Switch point [e⁻] (optional)", "切换点 [e⁻]（可选）", "전환점 [e⁻] (선택)"), "1800", "opt", "switch_e"],
        ["tgt", L3("SNR target at switch (optional)", "切换点 SNR 目标（可选）", "전환점 SNR 목표 (선택)"), "40", "opt", "snr_target"],
        ["dom", L3("Same light domain confirmed", "已确认同一光照域", "동일 광 도메인 확인"), "true", "sel", "same_light_domain",
         [["true", UI.yes], ["false", UI.no], ["", UI.unknown]]]
      ],
      outputs: [
        ["r_K", L3("gain ratio K_H / K_L", "增益比 K_H / K_L", "게인 비 K_H / K_L"), ""],
        ["H.floor_e", L3("HCG dark floor", "HCG 暗底噪", "HCG 다크 플로어"), "e⁻"],
        ["H.dr_db", L3("HCG DR (own range)", "HCG DR（自身范围）", "HCG DR(자체 범위)"), "dB"],
        ["L.floor_e", L3("LCG dark floor", "LCG 暗底噪", "LCG 다크 플로어"), "e⁻"],
        ["L.dr_db", L3("LCG DR (own range)", "LCG DR（自身范围）", "LCG DR(자체 범위)"), "dB"],
        ["snr_switch_hcg", L3("HCG SNR at switch", "切换点 HCG SNR", "전환점 HCG SNR"), ""],
        ["snr_switch_lcg", L3("LCG SNR at switch", "切换点 LCG SNR", "전환점 LCG SNR"), ""],
        ["snr_step_db", L3("SNR step at switch", "切换点 SNR 跳变", "전환점 SNR 단차"), "dB"],
        ["dr_combined_ideal_db", L3("combined DR, theoretical upper bound", "合成 DR 理论上限", "합성 DR 이론 상한"), "dB"],
        ["combined_status", L3("combined status", "合成状态", "합성 상태"), ""]
      ],
      build: function (g) {
        function m(k, s, sat) {
          var o = { K: k, sigma_d_e: s, bl_dn: g.bl, white_level: g.w, analog_gain: 1, digital_gain: 1,
                    exposure_s_effective: 0.01 };
          if (sat !== undefined) { o.mu_e_sat = sat; o.capacity_source = "adc_top_theory"; }
          return o;
        }
        function range(a, b) { return a === undefined && b === undefined ? undefined : [a, b]; }
        return { H: m(g.hk, g.hs, g.hsat), L: m(g.lk, g.ls, g.lsat),
                 linear_range_e_H: range(g.hlo, g.hhi), linear_range_e_L: range(g.llo, g.lhi),
                 switch_e: g.sw, snr_target: g.tgt, same_light_domain: g.dom };
      },
      call: function (api, p) { return api.compareConversionGain(p); },
      chart: function (api, p, r) {
        var s = [], names = { H: "HCG", L: "LCG" };
        ["H", "L"].forEach(function (k, i) {
          var m = r.v[k], xs = logspace(0.1, m.mu_e_sat, 80);
          var ys = api.noiseMetrics({ K: m.K, mu_e_sat: m.mu_e_sat, eta: 1, mu_e_eval: xs,
                                      sigma_d_e: p[k].sigma_d_e }).v.snr;
          s.push({ xs: xs, ys: ys, cls: i ? "c2" : "c1", name: [names[k], names[k], names[k]] });
        });
        return { x: L3("signal μ_e [e⁻]", "信号 μ_e [e⁻]", "신호 μ_e [e⁻]"), y: ["SNR", "SNR", "SNR"],
                 series: s, vline: p.switch_e > 0 ? p.switch_e : null, hline: p.snr_target > 0 ? p.snr_target : null };
      }
    },
    fit_ptc: {
      assume: L3("Simplified flow A for typed summary points: all points share one matched dark pair (D), the same pixel count n and an exposure of 0.01 s, and the fraction of pixels at white or at zero is set to 0. The clipping, dark-matching and exposure checks of the tool are therefore not exercised here; use the Python tool with measured summaries for real data.",
                  "对手工输入汇总点的简化流程 A：所有点共用一对匹配暗帧（D）、相同像素数 n 和 0.01 s 曝光，处于白电平或 0 的像素比例设为 0。因此这里不会执行工具的截断、暗帧匹配和曝光检查；真实数据请用 Python 工具处理实测汇总。",
                  "직접 입력한 요약 점을 위한 단순화 흐름 A입니다. 모든 점이 정합된 다크 쌍 하나(D), 같은 픽셀 수 n, 0.01 s 노출을 공유하며 화이트 레벨 또는 0에 있는 픽셀 비율은 0으로 둡니다. 따라서 도구의 클리핑, 다크 정합, 노출 검사는 여기서 실행되지 않습니다. 실제 데이터는 측정 요약과 함께 Python 도구를 사용하십시오."),
      fields: [
        ["pts", L3("Points: mean_light  light_temporal_variance (one pair per line, DN_raw / DN²)",
                   "点：mean_light  light_temporal_variance（每行一对，DN_raw / DN²）",
                   "점: mean_light  light_temporal_variance (한 줄에 한 쌍, DN_raw / DN²)"),
         "114 29.083333\n264 104.083333\n564 254.083333\n1064 504.083333\n1564 754.083333\n2064 1004.083333\n2564 1254.083333\n3564 1500", "text", "points"],
        ["md", L3("Matched dark mean [DN_raw]", "匹配暗场均值 [DN_raw]", "매칭 다크 평균 [DN_raw]"), "64", "num", "dark_mean"],
        ["vd", L3("Dark temporal variance [DN²]", "暗时间方差 [DN²]", "다크 시간 분산 [DN²]"), "4.083333", "num", "dark_temporal_variance"],
        ["n", L3("Pixels per point n", "每点像素数 n", "점당 픽셀 수 n"), "4096", "num", "n_pixels"],
        ["w", L3("White level W [DN]", "白电平 W [DN]", "화이트 레벨 W [DN]"), "4095", "num", "white_level"],
        ["sat", L3("Net saturation μ_sat [DN]", "净饱和 μ_sat [DN]", "순 포화 μ_sat [DN]"), "3800", "opt", "mu_sat_dn"],
        ["white", L3("White noise confirmed", "已确认白噪声", "백색 노이즈 확인"), "false", "sel", "noise_whiteness_confirmed", YN],
        ["method", L3("Method", "方法", "방법"), "ols", "sel", "method",
         [["ols", ["OLS", "OLS", "OLS"]], ["wls_model", ["WLS (model weights)", "WLS（模型权重）", "WLS(모델 가중치)"]]]]
      ],
      outputs: [
        ["K_dn_per_e", L3("system gain K", "系统增益 K", "시스템 게인 K"), "DN/e⁻"],
        ["inv_K_e_per_dn", "1/K", "e⁻/DN"],
        ["K_se", L3("standard error of K", "K 的标准误", "K의 표준 오차"), "DN/e⁻"],
        ["resid_intercept_dn2", L3("residual intercept (not read noise)", "残余截距（不是读出噪声）", "잔여 절편(리드 노이즈 아님)"), "DN²"],
        ["temporal_dark_noise_e_at_t", L3("temporal dark noise at this exposure", "该曝光下时间暗噪声", "이 노출에서 시간 암노이즈"), "e⁻"],
        ["read_noise_e", L3("read noise (needs flow B, t → 0)", "读出噪声（需流程 B，t → 0）", "리드 노이즈(흐름 B, t → 0 필요)"), "e⁻"],
        ["n_used", L3("points used", "使用点数", "사용한 점 수"), ""],
        ["x_max_used_dn", L3("largest x used", "使用的最大 x", "사용한 최대 x"), "DN"],
        ["method", L3("method applied", "实际方法", "적용 방법"), ""],
        ["linearity_dev_simplified", L3("simplified linearity deviation", "简化线性偏差", "단순화 선형성 편차"), ""]
      ],
      build: function (g, bad) {
        var lines = String(g.pts || "").split(/\n/).map(function (s) { return s.trim(); }).filter(Boolean);
        var points = lines.map(function (line, i) {
          var parts = line.split(/[\s,;]+/);
          var ml = parse(parts[0]), vl = parse(parts[1]);
          if (parts.length !== 2 || typeof ml !== "number" || typeof vl !== "number") bad.push("points");
          return { point_id: "P" + (i + 1), exposure_s: 0.01, n_pixels: g.n, mean_light: ml,
                   light_temporal_variance: vl, frac_at_white: 0, frac_at_zero: 0, n_pixels_dark: g.n,
                   dark_mean: g.md, dark_temporal_variance: g.vd, dark_pair_id: "D", black_level: null, flags: [] };
        });
        return { ptc_points: { schema: "ptc-points/1.0", domain: "raw", adc_lsb_dn: 1, white_level: g.w,
                               ptc_flow: "A_fixed_exposure", points: points },
                 mu_sat_dn: g.sat, method: g.method, noise_whiteness_confirmed: g.white };
      },
      call: function (api, p) { return api.fitPtc(p); },
      chart: function (api, p, r) {
        var pts = p.ptc_points.points, xs = pts.map(function (o) { return o.mean_light - o.dark_mean; });
        var used = [], ex = [], ux = [], ex_x = [];
        var excluded = {};
        (r.v.excluded || []).forEach(function (e) { excluded[e.point_id] = 1; });
        pts.forEach(function (o, i) {
          if (excluded[o.point_id]) { ex_x.push(xs[i]); ex.push(r.v.u_dn2[i]); }
          else { ux.push(xs[i]); used.push(r.v.u_dn2[i]); }
        });
        var k = r.v.K_dn_per_e, c = r.v.resid_intercept_dn2, xm = r.v.x_max_used_dn;
        return { linear: true, x: L3("x = mean_light − dark_mean [DN]", "x = mean_light − dark_mean [DN]", "x = mean_light − dark_mean [DN]"),
                 y: L3("u = light − dark temporal variance [DN²]", "u = 亮暗时间方差之差 [DN²]", "u = 명·암 시간 분산 차 [DN²]"),
                 series: [{ xs: [0, xm], ys: [c, k * xm + c], cls: "c3", name: L3("fit", "拟合", "피팅") },
                          { xs: ux, ys: used, cls: "c1", dots: true, name: L3("used", "已使用", "사용") },
                          { xs: ex_x, ys: ex, cls: "c2", dots: true, name: L3("excluded", "已排除", "제외") }] };
      }
    },
    noise_metrics: {
      fields: [
        ["K", L3("System gain K [DN/e⁻]", "系统增益 K [DN/e⁻]", "시스템 게인 K [DN/e⁻]"), "0.5", "num", "K"],
        ["sat", L3("Saturation μ_e.sat [e⁻]", "饱和 μ_e.sat [e⁻]", "포화 μ_e.sat [e⁻]"), "10000", "num", "mu_e_sat"],
        ["kind", L3("Saturation source", "饱和来源", "포화 출처"), "adc_top_theory", "sel", "mu_e_sat_kind",
         [["measured_saturation_capacity", L3("measured (EMVA)", "实测（EMVA）", "측정(EMVA)")],
          ["adc_top_theory", L3("ADC top (theory)", "ADC 码顶（理论）", "ADC 상한(이론)")],
          ["fwc_theory", L3("full well (theory)", "满阱（理论）", "풀웰(이론)")]]],
        ["eta", L3("Quantum efficiency η", "量子效率 η", "양자 효율 η"), "0.6", "num", "eta"],
        ["sd", L3("Dark noise σ_d [e⁻]", "暗噪声 σ_d [e⁻]", "암노이즈 σ_d [e⁻]"), "2", "num", "sigma_d_e"],
        ["step", L3("ADC step adc_lsb_dn [DN]", "ADC 步长 adc_lsb_dn [DN]", "ADC 스텝 adc_lsb_dn [DN]"), "1", "num", "adc_lsb_dn"],
        ["dsnu", L3("DSNU [e⁻] (optional)", "DSNU [e⁻]（可选）", "DSNU [e⁻] (선택)"), "", "opt", "dsnu_e"],
        ["prnu", L3("PRNU [%] (optional)", "PRNU [%]（可选）", "PRNU [%] (선택)"), "", "opt", "prnu"],
        ["x", L3("Evaluate at μ_e [e⁻]", "评估点 μ_e [e⁻]", "평가 지점 μ_e [e⁻]"), "100", "num", "mu_e_eval"]
      ],
      outputs: [
        ["mu_e_min", L3("detection threshold μ_e.min", "检测阈值 μ_e.min", "검출 임계값 μ_e.min"), "e⁻"],
        ["mu_p_min", L3("detection threshold μ_p.min", "检测阈值 μ_p.min", "검출 임계값 μ_p.min"), "photons"],
        ["dr_db", L3("dynamic range DR (4.51)", "动态范围 DR (4.51)", "다이내믹 레인지 DR (4.51)"), "dB"],
        ["dr_stops", "DR", "stops"],
        ["dr_simplified_db", L3("simplified DR μ_e.sat/σ_d (comparison only)", "简化 DR μ_e.sat/σ_d（仅对比）", "단순화 DR μ_e.sat/σ_d(비교용)"), "dB"],
        ["snr", L3("temporal SNR at μ_e", "μ_e 处时间 SNR", "μ_e에서 시간 SNR"), "", 0],
        ["snr_db", L3("temporal SNR at μ_e", "μ_e 处时间 SNR", "μ_e에서 시간 SNR"), "dB", 0],
        ["snr_total", L3("total SNR at μ_e", "μ_e 处总 SNR", "μ_e에서 총 SNR"), "", 0],
        ["snr_max_shot_db", L3("shot-limited SNR at saturation", "饱和处散粒极限 SNR", "포화에서 샷 한계 SNR"), "dB"],
        ["status", L3("status", "状态", "상태"), ""]
      ],
      build: function (g) {
        return { K: g.K, mu_e_sat: g.sat, mu_e_sat_kind: g.kind, eta: g.eta, sigma_d_e: g.sd,
                 adc_lsb_dn: g.step, dsnu_e: g.dsnu, prnu: pct(g.prnu), mu_e_eval: [g.x] };
      },
      call: function (api, p) { return api.noiseMetrics(p); },
      chart: function (api, p, r) {
        var xs = logspace(0.1, p.mu_e_sat, 80), v = api.noiseMetrics(Object.assign({}, p, { mu_e_eval: xs })).v;
        return { x: L3("signal μ_e [e⁻]", "信号 μ_e [e⁻]", "신호 μ_e [e⁻]"), y: ["SNR", "SNR", "SNR"],
                 series: [{ xs: xs, ys: v.snr, cls: "c1", name: L3("temporal", "时间", "시간") },
                          { xs: xs, ys: v.snr_total, cls: "c2", name: L3("total", "总计", "합계") }],
                 vline: r.v.mu_e_min };
      }
    },
    normalize_exposure: {
      fields: [
        ["op", L3("Operation", "操作", "연산"), "digital_scale", "sel", "operation",
         [["digital_scale", L3("digital scale ×k", "数字缩放 ×k", "디지털 배율 ×k")],
          ["exposure_rescale", L3("short exposure ×k (b_short)", "短曝光 ×k（b_short）", "짧은 노출 ×k (b_short)")],
          ["average_N", L3("average of N frames", "N 帧平均", "N 프레임 평균")],
          ["sum_N", L3("sum of N frames", "N 帧求和", "N 프레임 합")],
          ["bl_error", L3("black-level error δ", "黑电平误差 δ", "블랙 레벨 오차 δ")],
          ["normalize_unit", L3("normalize to [0, 1]", "归一化到 [0, 1]", "[0, 1] 정규화")]]],
        ["a", L3("a [DN]", "a [DN]", "a [DN]"), "0.5", "num", "a_dn"],
        ["b", L3("b [DN²]", "b [DN²]", "b [DN²]"), "4", "num", "b_dn2"],
        ["k", L3("Gain k (fixed, not estimated)", "增益 k（固定值，非估计值）", "게인 k(고정값, 추정값 아님)"), "4", "opt", "k"],
        ["bs", L3("b of the short exposure [DN²]", "短曝光的 b [DN²]", "짧은 노출의 b [DN²]"), "4", "opt", "b_short_dn2"],
        ["N", L3("Frames N", "帧数 N", "프레임 수 N"), "4", "opt", "N"],
        ["ind", L3("Frames independent", "帧间独立", "프레임 독립"), "true", "sel", "frames_independent", YN],
        ["d", L3("Black-level error δ [DN]", "黑电平误差 δ [DN]", "블랙 레벨 오차 δ [DN]"), "2", "opt", "delta_dn"],
        ["bl", L3("Black level BL [DN]", "黑电平 BL [DN]", "블랙 레벨 BL [DN]"), "0", "num", "bl_dn"],
        ["w", L3("White level W [DN]", "白电平 W [DN]", "화이트 레벨 W [DN]"), "4095", "num", "white_level"],
        ["rq", L3("Requantize after", "之后再量化", "이후 재양자화"), "false", "sel", "requantize", YN],
        ["rqi", L3("Requantization noise independent", "再量化噪声独立", "재양자화 노이즈 독립"), "true", "sel", "requant_independent", YN],
        ["x", L3("Evaluate at x (DN; 0–1 for normalize)", "评估点 x（DN；归一化时 0–1）", "평가 지점 x (DN; 정규화 시 0–1)"), "100", "opt", "x_eval_dn"]
      ],
      outputs: [
        ["a_prime_dn", "a'", "DN"], ["b_prime_dn2", "b'", "DN²"], ["clip_level_dn", L3("clip level", "截断电平", "클리핑 레벨"), "DN"],
        ["a_prime_norm", L3("a' (normalized)", "a'（归一化）", "a'(정규화)"), ""],
        ["b_prime_norm2", L3("b' (normalized)", "b'（归一化）", "b'(정규화)"), ""],
        ["clip_level_norm", L3("clip level (normalized)", "截断电平（归一化）", "클리핑 레벨(정규화)"), ""],
        ["var_at_x_dn2", L3("variance at x", "x 处方差", "x에서 분산"), "DN²"],
        ["var_at_x_norm2", L3("variance at x (normalized)", "x 处方差（归一化）", "x에서 분산(정규화)"), ""],
        ["snr_at_x", L3("SNR at x", "x 处 SNR", "x에서 SNR"), ""],
        ["zero_var_x_dn", L3("x where variance reaches 0", "方差降到 0 的 x", "분산이 0이 되는 x"), "DN"],
        ["requant_var_dn2", L3("added requantization variance", "附加再量化方差", "추가 재양자화 분산"), "DN²"]
      ],
      build: function (g) {
        var norm = g.op === "normalize_unit";
        return { operation: g.op, a_dn: g.a, b_dn2: g.b, k: g.k, b_short_dn2: g.bs, N: g.N,
                 frames_independent: g.ind, delta_dn: g.d, bl_dn: g.bl, white_level: g.w,
                 requantize: g.rq, requant_independent: g.rqi,
                 x_eval_dn: norm ? undefined : g.x, x_eval_norm: norm ? g.x : undefined };
      },
      call: function (api, p) { return api.normalizeExposure(p); },
      chart: normalizeChart
    }
  };

  // ------------------------------------------------------------------ helpers
  var DECIMAL = /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/;
  function parse(s) {
    s = String(s == null ? "" : s).trim();
    if (s === "") return undefined;
    return DECIMAL.test(s) ? Number(s) : s;
  }
  function pct(v) { return typeof v === "number" ? v / 100 : v; }
  function sqrtOrNull(v) { return typeof v === "number" && v >= 0 ? Math.sqrt(v) : null; }
  function logspace(a, b, n) {
    var out = [], la = Math.log10(a), lb = Math.log10(b);
    for (var i = 0; i < n; i++) out.push(Math.pow(10, la + (lb - la) * i / (n - 1)));
    return out;
  }
  // Chart of normalize_exposure. Each curve is sampled only over its own valid domain:
  // the input data over 0 ... W - BL (net DN before the operation), the output over
  // 0 ... clip_level_dn (net DN after the operation). Both end points come from the core.
  function normalizeChart(api, p, r) {
    var note;
    if (p.operation === "normalize_unit") {
      return { x: ["", "", ""], y: ["", "", ""], series: [],
               note: L3("No chart for normalization to [0, 1]: the output is in normalized units (clip level 1); a', b' and the variance at x are given in the table.",
                        "归一化到 [0, 1] 不绘图：输出为归一化单位（截断电平为 1）；a'、b' 和 x 处方差见上表。",
                        "[0, 1] 정규화는 그래프를 그리지 않습니다. 출력은 정규화 단위(클리핑 레벨 1)이며 a', b'와 x에서의 분산은 표에 있습니다.") };
    }
    if (r.v.a_prime_dn == null || r.v.clip_level_dn == null) return null;
    var input = { operation: "digital_scale", k: 1, a_dn: p.a_dn,
                  b_dn2: p.operation === "exposure_rescale" ? p.b_short_dn2 : p.b_dn2,
                  bl_dn: p.bl_dn, white_level: p.white_level };
    var top0 = api.normalizeExposure(input).v.clip_level_dn, top1 = r.v.clip_level_dn;
    // Positive start of the logarithmic x grid, derived from the valid upper limits:
    // four decades below the smaller positive clip level (no fixed floor, so very small
    // but legal output ranges are still drawn).
    function usable(t) { return typeof t === "number" && isFinite(t) && t > 0; }
    var tops = [top0, top1].filter(usable);
    var lo = tops.length ? Math.min.apply(null, tops) * 1e-4 : NaN;
    function grid(top) {
      if (!(usable(top) && usable(lo) && top > lo)) return [];
      var xs = logspace(lo, top, 60);
      xs[xs.length - 1] = top;
      return xs;
    }
    function curve(q, xs) {
      return xs.map(function (x) { return api.normalizeExposure(Object.assign({}, q, { x_eval_dn: x })).v.var_at_x_dn2; });
    }
    var x0 = grid(top0), x1 = grid(top1), y0 = curve(input, x0), y1 = curve(p, x1);
    var ends = { xs: [], ys: [], dots: true, cls: "c3",
                 name: L3("end of valid range (clip level)", "有效范围终点（截断电平）", "유효 범위 끝(클리핑 레벨)") };
    if (x0.length) { ends.xs.push(top0); ends.ys.push(y0[y0.length - 1]); }
    if (x1.length) { ends.xs.push(top1); ends.ys.push(y1[y1.length - 1]); }
    note = L3("Each curve stops at its own clip level: before (input data) at W − BL = " + fmt(top0) +
              " DN, after the operation at " + (top1 > 0 ? fmt(top1) + " DN" : "– (no valid range)") +
              ". Beyond a clip level the data are saturated; a x + b is not a prediction there and is not drawn.",
              "每条曲线止于自己的截断电平：运算前（输入数据）为 W − BL = " + fmt(top0) +
              " DN，运算后为 " + (top1 > 0 ? fmt(top1) + " DN" : "–（无有效范围）") +
              "。超过截断电平的数据已饱和，a x + b 在那里不是预测，因此不绘出。",
              "각 곡선은 자신의 클리핑 레벨에서 끝납니다. 연산 전(입력 데이터)은 W − BL = " + fmt(top0) +
              " DN, 연산 후는 " + (top1 > 0 ? fmt(top1) + " DN" : "–(유효 범위 없음)") +
              "입니다. 클리핑 레벨을 넘는 데이터는 포화되어 a x + b가 예측이 아니므로 그리지 않습니다.");
    // A valid range whose values cannot be placed on a log axis (e.g. underflow to 0)
    // is reported instead of silently disappearing.
    function drawable(xs, ys) {
      var n = 0;
      xs.forEach(function (x, i) {
        var y = ys[i];
        if (typeof x === "number" && typeof y === "number" && isFinite(x) && isFinite(y) && x > 0 && y > 0) n++;
      });
      return n;
    }
    var lost = [];
    if (usable(top0) && drawable(x0, y0) < 2) lost.push(0);
    if (usable(top1) && r.v.b_prime_dn2 != null && drawable(x1, y1) < 2) lost.push(1);
    if (lost.length) {
      var names = [["before", "after"], ["运算前", "运算后"], ["연산 전", "연산 후"]];
      note = note.map(function (t, li) {
        var which = lost.map(function (i) { return names[li][i]; }).join(li ? "、" : ", ");
        return t + [" The " + which + " curve cannot be drawn on the logarithmic axis at this scale; the values in the table remain valid.",
                    "在此量级下" + which + "曲线无法画在对数坐标上；表中的数值仍然有效。",
                    " 이 크기에서는 " + which + " 곡선을 로그 축에 그릴 수 없습니다. 표의 값은 여전히 유효합니다."][li];
      });
    }
    return { x: L3("net signal x in each curve's own domain [DN]", "各曲线自身数据域中的净信号 x [DN]", "각 곡선 자체 영역의 순 신호 x [DN]"),
             y: L3("variance [DN²]", "方差 [DN²]", "분산 [DN²]"),
             series: [{ xs: x0, ys: y0, cls: "c1", name: L3("before: input data a x + b", "运算前：输入数据 a x + b", "연산 전: 입력 데이터 a x + b") },
                      { xs: x1, ys: y1, cls: "c2", name: L3("after: a' x + b'", "运算后：a' x + b'", "연산 후: a' x + b'") },
                      ends],
             note: note, domains: { before: top0, after: top1 } };
  }
  function getPath(obj, path) {
    return path.split(".").reduce(function (o, k) { return o == null ? undefined : o[k]; }, obj);
  }
  function fmt(v) {
    if (v === null || v === undefined) return null;
    if (typeof v === "boolean" || typeof v === "string") return String(v);
    if (typeof v !== "number" || !isFinite(v)) return null;
    var a = Math.abs(v);
    if (a !== 0 && (a < 1e-3 || a >= 1e7)) return v.toExponential(4);
    return v.toLocaleString("en-US", { maximumSignificantDigits: 6 });
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  // ------------------------------------------------------------------ chart (inline SVG)
  var NS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }
  function drawChart(box, spec, li) {
    box.textContent = "";
    if (!spec) return;
    drawSvg(box, spec, li);
    if (spec.note) box.appendChild(el("p", "tc-note nc-chart-note", spec.note[li]));
  }
  // Break an SVG text into lines no wider than max (user units); returns the number of lines.
  function wrapText(t, max, lh) {
    if (!(max > 0) || typeof t.getComputedTextLength !== "function" || t.getComputedTextLength() <= max) return 1;
    var s = t.textContent, x = t.getAttribute("x"), lines = [], cur = "";
    (/\s/.test(s) ? s.split(/(\s+)/) : s.split("")).forEach(function (w) {
      t.textContent = (cur + w).trim();
      if (cur.trim() && t.getComputedTextLength() > max) { lines.push(cur.trim()); cur = w.trim() ? w : ""; }
      else cur += w;
    });
    if (cur.trim()) lines.push(cur.trim());
    t.textContent = "";
    lines.forEach(function (line, i) { svg("tspan", { x: x, dy: i ? lh : 0 }, t).textContent = line; });
    return lines.length;
  }
  function drawSvg(box, spec, li) {
    var W = 560, H = 300, m = { l: 62, r: 14, t: 12, b: 46 };
    // Narrow containers (phones): draw at the container's own width so the text keeps its nominal
    // size, thin the tick labels to the room available and put the legend under the plot.
    // Wider containers keep the fixed 560 × 300 layout.
    var bw = box.clientWidth, compact = bw > 0 && bw < 560, PH = 190;
    if (compact) { W = Math.max(260, Math.floor(bw)); m = { l: 58, r: 22, t: 12, b: 46 }; H = m.t + PH + m.b; }
    var lin = !!spec.linear, pts = [];
    spec.series.forEach(function (s) {
      s.xs.forEach(function (x, i) {
        var y = s.ys[i];
        if (typeof x === "number" && typeof y === "number" && isFinite(x) && isFinite(y) && (lin || (x > 0 && y > 0))) pts.push([x, y]);
      });
    });
    if (spec.hline) pts.push([pts.length ? pts[0][0] : 1, spec.hline]);
    if (pts.length < 2) return;
    var tx = lin ? function (v) { return v; } : Math.log10, ix = lin ? function (v) { return v; } : function (v) { return Math.pow(10, v); };
    var xs = pts.map(function (p) { return tx(p[0]); }), ys = pts.map(function (p) { return tx(p[1]); });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    if (lin) { x0 = Math.min(0, x0); y0 = Math.min(0, y0); var py = (y1 - y0) * .05; y1 += py; }
    else { x0 = Math.floor(x0); x1 = Math.ceil(x1); y0 = Math.floor(y0); y1 = Math.ceil(y1); }
    if (x1 === x0) x1 = x0 + 1;
    if (y1 === y0) y1 = y0 + 1;
    function X(v) { return m.l + (tx(v) - x0) / (x1 - x0) * (W - m.l - m.r); }
    function Y(v) { return H - m.b - (tx(v) - y0) / (y1 - y0) * (H - m.t - m.b); }
    var root = svg("svg", { viewBox: "0 0 " + W + " " + H, "class": compact ? "nc-chart nc-compact" : "nc-chart", role: "img",
                            "aria-label": spec.y[li] + " / " + spec.x[li] }, box);
    var ytitle = null;
    if (compact) {                    // a long y title takes two lines; widen the left margin for it
      ytitle = svg("text", { x: 14, y: 0, "class": "nc-axis", "text-anchor": "middle" }, root);
      ytitle.textContent = spec.y[li];
      m.l += 14 * (wrapText(ytitle, PH - 4, 14) - 1);
    }
    function nice(s) {
      var p = Math.pow(10, Math.floor(Math.log10(s) + 1e-9)), d = Math.round(s / p * 10) / 10;
      return (d < 2 ? 2 : d < 5 ? 5 : 10) * p;
    }
    function ticks(a, b, room) {      // room: most labels that fit (narrow layout only)
      var out = [];
      if (!lin) {
        var de = Math.max(1, Math.ceil((b - a) / (room ? Math.max(1, room - 1) : 12)));   // at most ~12 decade labels
        for (var e = a; e <= b; e += de) out.push(e);
        return out;
      }
      var step = Math.pow(10, Math.floor(Math.log10((b - a) / 4))), n = (b - a) / step;
      if (n > 10) step *= 5; else if (n > 5) step *= 2;
      if (room) while (Math.floor((b - a) / step + 1e-9) + 1 > room) step = nice(step);
      for (var v = Math.ceil(a / step) * step; v <= b + 1e-9 * step; v += step) out.push(v);
      return out;
    }
    function label(v) { return lin ? fmt(v) : (v >= 0 && v <= 4 ? String(Math.pow(10, v)) : "1e" + v); }
    ticks(x0, x1, compact ? Math.max(2, Math.floor((W - m.l - m.r) / 46)) : 0).forEach(function (t) {
      var x = m.l + (t - x0) / (x1 - x0) * (W - m.l - m.r);
      svg("line", { x1: x, x2: x, y1: m.t, y2: H - m.b, "class": "nc-grid" }, root);
      svg("text", { x: x, y: H - m.b + (compact ? 20 : 16), "class": "nc-tick", "text-anchor": "middle" }, root).textContent = label(t);
    });
    ticks(y0, y1, compact ? Math.max(2, Math.floor(PH / 24)) : 0).forEach(function (t) {
      var y = H - m.b - (t - y0) / (y1 - y0) * (H - m.t - m.b);
      svg("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, "class": "nc-grid" }, root);
      svg("text", { x: m.l - 6, y: y + 4, "class": "nc-tick", "text-anchor": "end" }, root).textContent = label(t);
    });
    svg("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, "class": "nc-frame" }, root);
    var legY = 0, bottom = H;
    if (compact) {                    // x title (wrapped if needed), then the legend below the plot
      var xt = svg("text", { x: W / 2, y: H - m.b + 40, "class": "nc-axis", "text-anchor": "middle" }, root);
      xt.textContent = spec.x[li];
      var xl = wrapText(xt, W - 8, 15);
      legY = H - m.b + 40 + 15 * (xl - 1) + 24;
      bottom = legY - 10;
      ytitle.setAttribute("y", (m.t + H - m.b) / 2);
      ytitle.setAttribute("transform", "rotate(-90 14 " + (m.t + H - m.b) / 2 + ")");
    } else {
      svg("text", { x: (m.l + W - m.r) / 2, y: H - 8, "class": "nc-axis", "text-anchor": "middle" }, root).textContent = spec.x[li];
      svg("text", { x: 14, y: (m.t + H - m.b) / 2, "class": "nc-axis", "text-anchor": "middle",
                    transform: "rotate(-90 14 " + (m.t + H - m.b) / 2 + ")" }, root).textContent = spec.y[li];
    }
    var clip = "nc" + Math.random().toString(36).slice(2);
    var cp = svg("clipPath", { id: clip }, svg("defs", {}, root));
    svg("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b }, cp);
    var g = svg("g", { "clip-path": "url(#" + clip + ")" }, root);
    function inRange(v) { return lin || v > 0; }
    if (spec.hline && inRange(spec.hline)) svg("line", { x1: m.l, x2: W - m.r, y1: Y(spec.hline), y2: Y(spec.hline), "class": "nc-ref" }, g);
    if (spec.vline && inRange(spec.vline)) svg("line", { x1: X(spec.vline), x2: X(spec.vline), y1: m.t, y2: H - m.b, "class": "nc-ref" }, g);
    spec.series.forEach(function (s, si) {
      var d = "", pen = false;
      s.xs.forEach(function (x, i) {
        var y = s.ys[i], ok = typeof x === "number" && typeof y === "number" && isFinite(y) && inRange(x) && inRange(y);
        if (!ok) { pen = false; return; }
        if (s.dots) svg("circle", { cx: X(x), cy: Y(y), r: 3.5, "class": "nc-dot nc-" + s.cls }, g);
        else { d += (pen ? "L" : "M") + X(x).toFixed(1) + " " + Y(y).toFixed(1); pen = true; }
      });
      if (d) svg("path", { d: d, "class": "nc-line nc-" + s.cls }, g);
      if (compact) {
        svg("rect", { x: 6, y: legY - 8, width: 14, height: 4, "class": "nc-key nc-" + s.cls }, root);
        var lt = svg("text", { x: 26, y: legY - 2, "class": "nc-tick" }, root);
        lt.textContent = s.name[li];
        var nl = wrapText(lt, W - 30, 14);
        bottom = legY - 2 + 14 * (nl - 1) + 6;
        legY += 18 + 14 * (nl - 1);
        return;
      }
      var lx = m.l + 10, ly = m.t + 16 + si * 16;
      svg("rect", { x: lx, y: ly - 8, width: 14, height: 4, "class": "nc-key nc-" + s.cls }, root);
      svg("text", { x: lx + 20, y: ly - 2, "class": "nc-tick" }, root).textContent = s.name[li];
    });
    if (compact) root.setAttribute("viewBox", "0 0 " + W + " " + Math.ceil(bottom));
  }

  // ------------------------------------------------------------------ calculator
  function setup(root) {
    var api = window.SensorNoiseCalculator, tool = TOOLS[root.getAttribute("data-noise-calculator")];
    if (!api || !tool) return;
    var lang = (root.getAttribute("data-lang") || document.documentElement.lang || "en").slice(0, 2);
    var li = LANGS[lang] == null ? 0 : LANGS[lang];
    function tr(v) { return Array.isArray(v) ? v[li] : v; }
    root.textContent = "";
    var bar = el("div", "tc-presets"), reset = el("button", null, UI.reset[li]);
    reset.type = "button";
    bar.appendChild(reset);
    root.appendChild(bar);
    root.appendChild(el("p", "tc-group", UI.inputs[li]));
    var grid = el("div", "tc-grid"), inputs = {};
    tool.fields.forEach(function (f) {
      var lab = el("label", f[3] === "text" ? "nc-wide" : null, tr(f[1])), inp;
      if (f[3] === "sel") {
        inp = el("select");
        f[5].forEach(function (o) { var opt = el("option", null, tr(o[1])); opt.value = o[0]; inp.appendChild(opt); });
      } else if (f[3] === "text") {
        inp = el("textarea"); inp.rows = 6; inp.spellcheck = false;
      } else {
        inp = el("input"); inp.type = "text"; inp.setAttribute("inputmode", "decimal");
      }
      inp.setAttribute("data-k", f[0]);
      inp.value = f[2];
      lab.appendChild(inp);
      grid.appendChild(lab);
      inputs[f[0]] = { el: inp, f: f };
    });
    root.appendChild(grid);
    if (tool.assume) root.appendChild(el("p", "tc-note nc-assume", tool.assume[li]));
    root.appendChild(el("p", "tc-group", UI.result[li]));
    var table = el("table"), rows = {};
    tool.outputs.forEach(function (o) {
      var tr0 = el("tr"), td = el("td", null, tr(o[1])), val = el("td");
      tr0.appendChild(td); tr0.appendChild(val); table.appendChild(tr0);
      rows[o[0]] = { td: val, unit: tr(o[2]), index: o[3] };
    });
    root.appendChild(table);
    var notes = el("div"), chartBox = el("div", "nc-chart-box");
    root.appendChild(notes);
    if (tool.chart) root.appendChild(chartBox);

    function gather(bad) {
      var g = {};
      Object.keys(inputs).forEach(function (k) {
        var f = inputs[k].f, raw = inputs[k].el.value;
        if (f[3] === "sel") g[k] = raw === "true" ? true : raw === "false" ? false : raw === "" ? undefined : raw;
        else if (f[3] === "text") g[k] = raw;
        else {
          var v = parse(raw);
          if (v === undefined && f[3] === "num") bad.push(f[4]);
          if (typeof v === "string") bad.push(f[4]);
          g[k] = v;
        }
      });
      return g;
    }
    function render() {
      var bad = [], g = gather(bad), p = tool.build(g, bad), r;
      if (bad.length) r = { v: {}, notes: [["err", "invalid"]], invalid: bad };
      else r = tool.call(api, p);
      Object.keys(inputs).forEach(function (k) {
        var path = inputs[k].f[4];
        var hit = r.invalid.some(function (f) {
          return f === path || f.split(/[.\[]/).pop() === path || f.indexOf(path + ".") === 0 ||
                 f.indexOf(path + "[") === 0 || (path === "points" && /^points\[/.test(f)) ||
                 f.replace(/^[HL]\./, "") === path && path.indexOf(".") < 0 && false;
        });
        inputs[k].el.classList.toggle("tc-bad", hit);
      });
      Object.keys(rows).forEach(function (k) {
        var row = rows[k], v = getPath(r.v, k);
        if (row.index != null && Array.isArray(v)) v = v[row.index];
        var s = r.invalid.length ? "–" : fmt(v);
        row.td.textContent = s === null ? UI.na[li] : s + (row.unit && s !== "–" ? " " + row.unit : "");
      });
      notes.textContent = "";
      var shown = r.invalid.length ? r.notes.filter(function (n) { return n[1] !== "invalid"; }) : r.notes;
      if (r.invalid.length) {
        var head = el("p", "tc-note tc-err", UI.invalid[li] + " " + r.invalid.join(", "));
        notes.appendChild(head);
      } else {
        notes.appendChild(el("p", "tc-note tc-ok", UI.ok[li]));
      }
      shown.forEach(function (n) {
        var text = MSG[n[1]] ? MSG[n[1]][li] : n[1];
        var q = el("p", "tc-note tc-" + n[0], n[1] + ": " + text + (n[2] ? " (" + n[2] + ")" : ""));
        notes.appendChild(q);
      });
      if (tool.chart) drawChart(chartBox, r.invalid.length ? null : tool.chart(api, p, r), li);
    }
    reset.addEventListener("click", function () {
      Object.keys(inputs).forEach(function (k) { inputs[k].el.value = inputs[k].f[2]; });
      render();
    });
    Object.keys(inputs).forEach(function (k) {
      inputs[k].el.addEventListener("input", render);
      inputs[k].el.addEventListener("change", render);
    });
    render();
    if (tool.chart) {                 // redraw when the chart box changes width in or out of the narrow layout
      var drawnW = chartBox.clientWidth, pending = 0;
      window.addEventListener("resize", function () {
        clearTimeout(pending);
        pending = setTimeout(function () {      // after the layout has settled
          var w = chartBox.clientWidth;
          if (!root.isConnected || w === drawnW || (w >= 560 && drawnW >= 560)) return;
          drawnW = w;
          render();
        }, 120);
      });
    }
  }

  if (typeof module === "object" && module.exports) {
    module.exports = { TOOLS: TOOLS, normalizeChart: normalizeChart, logspace: logspace, parse: parse };
    return;
  }

  function init() {
    document.querySelectorAll("[data-noise-calculator]").forEach(function (root) {
      if (!root.dataset.ready) { root.dataset.ready = "1"; setup(root); }
    });
  }
  if (typeof document$ !== "undefined") document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
