"""Per-criterion optical matching using common physical coordinates."""

from bisect import bisect_left
import math

from .common import Invalid, divide, note, response, validate
from .diffraction import frequencies, sampling, transfer
from .geometry import (
    CROP,
    DIMENSIONS,
    PROJECTIONS,
    conjugate,
    fovs,
    required_dimensions,
    sensor,
    working_number,
)


def cra_schema(side):
    return {
        f"{side}_{key}": rule
        for key, rule in dict(
            cra_table="array:9007199254740991:2",
            cra_x_unit="@mm|field",
            field_norm_radius_mm="pos",
            cra_azimuth_deg="azimuth",
            cra_axisymmetric="bool",
        ).items()
    }


SCHEMA = dict(
    **DIMENSIONS,
    **CROP,
    sensor_offset_mm="nonneg",
    **cra_schema("sensor"),
    f_mm="pos",
    N="pos",
    pupil_mag="pos",
    N_w="pos",
    tau="fraction",
    image_circle_mm="pos",
    image_circle_criterion="str",
    projection=PROJECTIONS,
    **cra_schema("lens"),
    lambda_nm="wavelength",
    target_hfov_deg="pos",
    s_mm="num",
    decenter_tol_mm="nonneg",
    cra_tol_deg="nonneg",
    coc_um="pos",
    focus_tolerance_halfwidth_um="nonneg",
)


def table_for(p, side):
    key = f"{side}_cra_table"
    if key not in p:
        return None
    table = p[key]
    for i, (height, _) in enumerate(table):
        if i and height <= table[i - 1][0]:
            raise Invalid("E_SHAPE", f"{key}[{i}][0]")
    for i, (height, angle) in enumerate(table):
        if height < 0 or not 0 <= angle < 90:
            raise Invalid("E_RANGE", f"{key}[{i}][{0 if height<0 else 1}]")
    norm = (
        p[f"{side}_field_norm_radius_mm"] if p[f"{side}_cra_x_unit"] == "field" else 1
    )
    h = [x * norm for x, _ in table]
    for i, x in enumerate(h):
        if not math.isfinite(x):
            raise Invalid("E_NUMERIC_OVERFLOW", f"{key}[{i}][0]")
    return h, [a for _, a in table]


def interpolate(table, x):
    h, a = table
    i = bisect_left(h, x)
    if h[i] == x:
        return a[i]
    return a[i - 1] + (a[i] - a[i - 1]) * ((x - h[i - 1]) / (h[i] - h[i - 1]))


def cra_compare(p, sensor_table, lens_table, required, notes):
    value = dict(
        max_abs_diff_deg=None,
        at_mm=None,
        coverage=None,
        within_tolerance=None,
        covered_from_mm=None,
        covered_to_mm=None,
    )
    tol = p.get("cra_tol_deg")
    if sensor_table is None or lens_table is None:
        note(
            notes,
            "I_MISSING_INPUT",
            "sensor_cra_table" if sensor_table is None else "lens_cra_table",
        )
        return value, "n/a", "missing input"
    sb, lb = sensor_table[0], lens_table[0]
    lo, hi = max(0, sb[0], lb[0]), min(required, sb[-1], lb[-1])
    coverage = (
        "none"
        if hi < lo
        else (
            "single_point"
            if hi == lo
            else "full" if lo == 0 and hi == required else "partial"
        )
    )
    value.update(
        coverage=coverage,
        covered_from_mm=lo if hi >= lo else None,
        covered_to_mm=hi if hi >= lo else None,
    )
    a, b = p.get("sensor_cra_azimuth_deg"), p.get("lens_cra_azimuth_deg")
    aa, ba = p.get("sensor_cra_axisymmetric", False), p.get(
        "lens_cra_axisymmetric", False
    )
    if a is not None and b is not None and a != b:
        note(notes, "I_AZIMUTH_DIFFERS")
        return value, "n/a", "different azimuth"
    if not ((aa or a is not None) and (ba or b is not None)):
        note(notes, "I_AZIMUTH_UNKNOWN")
        return value, "n/a", "unknown azimuth"
    if hi <= lo:
        if hi < lo:
            return value, "n/a", "no common coverage"
        return value, "n/a", "centre only" if lo == 0 else "single point"
    nodes = sorted(
        {lo, hi, *[x for x in sb if lo < x < hi], *[x for x in lb if lo < x < hi]}
    )
    diff, neg_at = max(
        (abs(interpolate(sensor_table, x) - interpolate(lens_table, x)), -x)
        for x in nodes
    )
    value.update(max_abs_diff_deg=diff, at_mm=-neg_at)
    if tol is None:
        return value, "info", "no tolerance"
    value["within_tolerance"] = diff <= tol
    if diff > tol:
        note(notes, "W_CRA_MISMATCH", "cra")
        return value, "warn", "tolerance exceeded"
    return (
        (value, "ok", "within tolerance")
        if coverage == "full"
        else (value, "partial", "partial coverage")
    )


def matching(params):
    def compute(notes):
        required = ["lambda_nm"]
        if isinstance(params, dict):
            required += required_dimensions(params, SCHEMA)
            for side in ("sensor", "lens"):
                if f"{side}_cra_table" in params:
                    required.append(f"{side}_cra_x_unit")
                    if params.get(f"{side}_cra_x_unit") == "field":
                        required.append(f"{side}_field_norm_radius_mm")
        p = validate(params, SCHEMA, required)
        st, lt = (table_for(p, side) for side in ("sensor", "lens"))
        for side in ("sensor", "lens"):
            az = f"{side}_cra_azimuth_deg"
            if p.get(f"{side}_cra_axisymmetric") and az in p:
                raise Invalid("E_INPUT_CONFLICT", az)
        size, roi = sensor(p)
        f, n, s, pupil = p.get("f_mm"), p.get("N"), p.get("s_mm"), p.get("pupil_mag", 1)
        projection = p.get("projection", "rectilinear")
        nw = p.get("N_w")
        if n is not None and s is not None and nw is not None:
            raise Invalid("E_INPUT_CONFLICT", "N_w")
        if s is not None and projection != "rectilinear":
            raise Invalid("E_FINITE_CONJUGATE_UNSUPPORTED", "s_mm")
        si, m = (None, None) if f is None else conjugate(f, s, "s_mm")[:2]
        if nw is None and n is not None and m is not None and s is not None:
            nw = working_number(n, abs(m), pupil)
        derived = dict(
            m_abs=None if m is None else abs(m),
            s_i_mm=si,
            N_w=nw,
            z_XP_mm=(
                None if f is None or m is None or s is None else f * (pupil + abs(m))
            ),
            D_XP_mm=None if f is None or n is None else pupil * (f / n),
        )
        checklist = []

        def missing(key):
            item = ["info", "I_MISSING_INPUT", key]
            if item not in notes:
                notes.append(item)

        def row(item, value=None, status="n/a", criterion=None, reason=None, used=()):
            checklist.append(
                dict(
                    item=item,
                    value=value,
                    criterion=criterion,
                    status=status,
                    reason=reason or ("missing input" if status == "n/a" else status),
                    inputs_used=[k for k in used if k in p],
                )
            )

        d = size["diag_mm"]
        offset = p.get("sensor_offset_mm", 0)
        if "sensor_offset_mm" not in p:
            missing("sensor_offset_mm")
        circle, decenter = p.get("image_circle_mm"), p.get("decenter_tol_mm")
        if circle is None or decenter is None:
            missing("image_circle_mm" if circle is None else "decenter_tol_mm")
            row("image_circle")
        else:
            need = d + 2 * (offset + decenter)
            if circle < need:
                note(notes, "W_IMAGE_CIRCLE_SHORT", "image_circle_mm")
            row(
                "image_circle",
                dict(required_mm=need, supplied_mm=circle),
                "ok" if circle >= need else "warn",
                dict(required_mm=need, definition=p.get("image_circle_criterion")),
                used=(
                    "image_circle_mm",
                    "sensor_offset_mm",
                    "decenter_tol_mm",
                    "image_circle_criterion",
                ),
            )
        hfov = (
            None if si is None else fovs(size, roi, projection, si, notes)["hfov_deg"]
        )
        target = p.get("target_hfov_deg")
        if hfov is None:
            if si is None:
                missing("f_mm")
            row("fov")
        else:
            row(
                "fov",
                dict(hfov_deg=hfov),
                "info" if target is None else "ok" if hfov >= target else "warn",
                None if target is None else dict(target_hfov_deg=target),
                used=("f_mm", "s_mm", "projection", "target_hfov_deg"),
            )
        pitch = size.get("binned_pitch_um")
        if nw is None or pitch is None:
            missing("N_w" if nw is None else "pitch_um")
            row("sampling")
            row("mtf_at_nyquist")
        else:
            wave = p["lambda_nm"]
            row(
                "sampling",
                sampling(wave, nw, pitch, notes),
                "info",
                used=("lambda_nm", "N_w", "pitch_um", "binning"),
            )
            cutoff, nyquist = frequencies(wave, nw, pitch)
            row(
                "mtf_at_nyquist",
                transfer(nyquist, cutoff, pitch),
                "info",
                used=("lambda_nm", "N_w", "pitch_um", "binning"),
            )
        cra, status, reason = cra_compare(p, st, lt, d / 2 + offset, notes)
        tol = p.get("cra_tol_deg")
        row(
            "cra",
            cra,
            status,
            None if tol is None else dict(cra_tol_deg=tol),
            reason,
            used=(
                *cra_schema("sensor"),
                *cra_schema("lens"),
                "sensor_offset_mm",
                "cra_tol_deg",
            ),
        )
        if lt is None:
            missing("lens_cra_table")
            row("cos4_reference")
        else:
            row(
                "cos4_reference",
                dict(
                    samples=[[x, math.cos(math.radians(a)) ** 4] for x, a in zip(*lt)]
                ),
                "info",
                reason="ideal reference",
                used=tuple(cra_schema("lens")),
            )
        c, tol = p.get("coc_um"), p.get("focus_tolerance_halfwidth_um")
        if c is None or nw is None or tol is None:
            missing(
                "coc_um"
                if c is None
                else "N_w" if nw is None else "focus_tolerance_halfwidth_um"
            )
            row("focus")
        else:
            half = nw * c
            row(
                "focus",
                dict(half_width_um=half, total_width_um=2 * half),
                "ok" if tol <= half else "warn",
                dict(focus_tolerance_halfwidth_um=tol),
                used=(
                    "coc_um",
                    "N_w",
                    "N",
                    "s_mm",
                    "pupil_mag",
                    "focus_tolerance_halfwidth_um",
                ),
            )
        if nw is None or "tau" not in p:
            missing("tau" if "tau" not in p else "N_w")
            row("axial_irradiance")
        else:
            tau = p["tau"]
            row(
                "axial_irradiance",
                dict(relative=(tau / nw) / nw),
                "info",
                used=("tau", "N_w", "N", "s_mm", "pupil_mag"),
            )
        return dict(checklist=checklist, derived=derived, overall_pass=None)

    return response("checklist derived overall_pass", compute)
