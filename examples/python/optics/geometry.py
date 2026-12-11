"""Thin-lens geometry, sensor sampling and pixel-center transforms."""

import math

from .common import Invalid, atan2_forward, divide, hypot2, note, response, validate

PROJECTIONS = "@rectilinear|equidistant|equisolid|stereographic|orthographic"
DIMENSIONS = dict(
    n_x="count", n_y="count", pitch_um="pos", width_mm="pos", height_mm="pos"
)
CROP = dict(
    crop_n_x="count",
    crop_n_y="count",
    crop_x0="index",
    crop_y0="index",
    binning="count",
)
RESIZE = dict(resize_out_n_x="count", resize_out_n_y="count")
SIZE_OUTPUT = (
    "width_mm height_mm diag_mm native_pitch_um binned_n_x binned_n_y "
    "binned_pitch_um out_n_x out_n_y out_sample_pitch_x_um out_sample_pitch_y_um"
)
OUTPUT = (
    "optical_format " + SIZE_OUTPUT + " s_i_mm m focus_extension_mm hfov_deg vfov_deg "
    "dfov_deg f_mm_for_target fx_px fy_px fx_px_at_infinity fy_px_at_infinity "
    "object_field_w_mm object_field_h_mm"
)


def required_dimensions(p, schema):
    if any(k not in schema for k in p):
        return []
    pixel = any(k in p for k in ("n_x", "n_y", "pitch_um", *CROP, *RESIZE))
    direct = any(k in p for k in ("width_mm", "height_mm"))
    if pixel:
        return ["n_x", "n_y", "pitch_um"] + (
            ["width_mm", "height_mm"] if direct else []
        )
    if not direct and "optical_format" in p:
        return []
    return ["width_mm", "height_mm"]


def sensor(p):
    if "n_x" not in p:
        if "width_mm" not in p:
            raise Invalid("E_FORMAT_NOT_DIMENSION", "optical_format")
        w, h = p["width_mm"], p["height_mm"]
        return dict(width_mm=w, height_mm=h, diag_mm=hypot2(w, h)), None
    pitch = p["pitch_um"]
    # Converting before multiplication keeps native size finite when N*p would overflow.
    scale = pitch / 1000
    nx, ny = p["n_x"], p["n_y"]
    for key, n in (("width_mm", nx), ("height_mm", ny)):
        native = n * scale
        if key in p and abs(p[key] - native) > 1e-9 * max(p[key], native):
            raise Invalid("E_INPUT_CONFLICT", key)
    axes = []
    for axis, n in (("x", nx), ("y", ny)):
        count = p.get(f"crop_n_{axis}", n)
        if count > n:
            raise Invalid("E_RANGE", f"crop_n_{axis}")
        gap = n - count
        key = f"crop_{axis}0"
        if key not in p and gap % 2:
            raise Invalid("E_REQUIRED", key)
        start = p.get(key, gap / 2)
        if start > gap:
            raise Invalid("E_RANGE", key)
        axes.append((n, count, start))
    binning = p.get("binning", 1)
    if any(count % binning for _, count, _ in axes):
        raise Invalid("E_RANGE", "binning")
    (_, cx, _), (_, cy, _) = axes
    bx, by = cx / binning, cy / binning
    ox, oy = p.get("resize_out_n_x", bx), p.get("resize_out_n_y", by)
    w, h = cx * scale, cy * scale
    bp = pitch * binning
    return dict(
        width_mm=w,
        height_mm=h,
        diag_mm=hypot2(w, h),
        native_pitch_um=pitch,
        binned_n_x=bx,
        binned_n_y=by,
        binned_pitch_um=bp,
        out_n_x=ox,
        out_n_y=oy,
        out_sample_pitch_x_um=pitch * (cx / ox) if ox != bx else bp,
        out_sample_pitch_y_um=pitch * (cy / oy) if oy != by else bp,
    ), (axes, scale)


def conjugate(f, s, field):
    if s is None:
        return f, 0, 0
    if s <= f:
        raise Invalid("E_OBJECT_INSIDE_FOCUS", field)
    m = f / (s - f)
    extension = f * m
    return f + extension, -m, extension


def working_number(n, magnification, pupil):
    return n * (1 + magnification / pupil)


def fovs(size, roi, projection, scale, notes):
    keys = ("hfov_deg", "vfov_deg", "dfov_deg")
    if off_center(roi):
        note(notes, "I_FOV_ASYMMETRIC")
        if projection != "rectilinear":
            return dict.fromkeys(keys)
        axes, pitch = roi
        result = [
            (
                atan2_forward((start + count - n / 2) * pitch, scale)
                - atan2_forward((start - n / 2) * pitch, scale)
            )
            * (180 / math.pi)
            for n, count, start in axes
        ]
        return dict(zip(keys, (*result, None)))
    result = {}
    for key, dim in zip(keys, ("width_mm", "height_mm", "diag_mm")):
        radius = size[dim] / 2
        r = divide(radius, scale)
        angle = None
        if projection == "rectilinear":
            angle = atan2_forward(radius, scale)
        elif projection == "stereographic":
            angle = 2 * atan2_forward(radius / 2, scale)
        elif projection == "equidistant" and r < math.pi:
            angle = r
        elif projection == "equisolid" and r < 2:
            angle = 2 * atan2_forward(r / 2, math.sqrt((1 - r / 2) * (1 + r / 2)))
        elif projection == "orthographic" and r <= 1:
            angle = atan2_forward(r, math.sqrt((1 - r) * (1 + r)))
        if angle is None:
            note(notes, "W_PROJECTION_AXIS_DOMAIN", key)
        result[key] = None if angle is None else (2 * angle) * (180 / math.pi)
    if all(v is None for v in result.values()):
        raise Invalid("E_PROJECTION_DOMAIN", "projection")
    return result


def off_center(roi):
    return roi is not None and any(
        start != (n - count) / 2 for n, count, start in roi[0]
    )


def target_focal(size, projection, axis, target, distance, roi):
    upper = 180 if projection in ("rectilinear", "orthographic") else 360
    if (
        off_center(roi)
        or not 0 < target <= upper
        or target == upper
        and projection != "orthographic"
    ):
        raise Invalid("E_FOV_DOMAIN", "target_fov_deg")
    t = math.radians(target / 2)
    radius = size[{"h": "width_mm", "v": "height_mm", "d": "diag_mm"}[axis]] / 2
    denominator = {
        "rectilinear": lambda: math.tan(t),
        "equidistant": lambda: t,
        "equisolid": lambda: 2 * math.sin(t / 2),
        "stereographic": lambda: 2 * math.tan(t / 2),
        "orthographic": lambda: math.sin(t),
    }[projection]()
    g = divide(radius, denominator)
    if distance is None:
        return g
    # Parallel combination, avoiding the potentially overflowing g*s product.
    return g / (1 + g / distance) if g <= distance else distance / (1 + distance / g)


def geometry(params):
    schema = dict(
        f_mm="pos",
        target_fov_deg="num",
        fov_axis="@h|v|d",
        **DIMENSIONS,
        optical_format="str",
        **CROP,
        **RESIZE,
        s_o_mm="nullable",
        projection=PROJECTIONS,
    )

    def compute(notes):
        required = (
            required_dimensions(params, schema) if isinstance(params, dict) else []
        )
        if isinstance(params, dict):
            if params.get("target_fov_deg") is not None:
                required += ["target_fov_deg", "fov_axis"]
            elif params.keys() != {"optical_format"}:
                required += ["f_mm"]
        p = validate(params, schema, required)
        size, roi = sensor(p)
        target = p.get("target_fov_deg")
        f = p.get("f_mm")
        if target is not None and f is not None:
            raise Invalid("E_INPUT_CONFLICT", "target_fov_deg")
        proj, s = p.get("projection", "rectilinear"), p.get("s_o_mm")
        if s is not None and proj != "rectilinear":
            raise Invalid("E_FINITE_CONJUGATE_UNSUPPORTED", "s_o_mm")
        if target is not None:
            f = target_focal(size, proj, p["fov_axis"], target, s, roi)
        lens = conjugate(f, s, "s_o_mm")
        si, m, ext = lens
        if abs(m) > 0.1:
            note(notes, "W_PARAXIAL_LIMIT", "m")
        v = dict(
            size,
            optical_format=p.get("optical_format"),
            s_i_mm=si,
            m=m,
            focus_extension_mm=ext,
            f_mm_for_target=f if target is not None else None,
        )
        v.update(fovs(size, roi, proj, si, notes))
        if target is not None:
            v[{"h": "hfov_deg", "v": "vfov_deg", "d": "dfov_deg"}[p["fov_axis"]]] = (
                target
            )
        if roi is None:
            note(notes, "I_NO_PITCH", "native_pitch_um")
        else:
            for axis in "xy":
                pitch = v[f"out_sample_pitch_{axis}_um"] / 1000
                v[f"f{axis}_px"] = divide(si, pitch)
                v[f"f{axis}_px_at_infinity"] = divide(f, pitch)
        if s is not None:
            for out, dim in (("w", "width_mm"), ("h", "height_mm")):
                v[f"object_field_{out}_mm"] = size[dim] * divide(s, si)
        return v

    return response(OUTPUT, compute)


def intrinsics_transform(params):
    schema = dict(
        fx="pos",
        fy="pos",
        cx="num",
        cy="num",
        crop_x0="int",
        crop_y0="int",
        scale_x="pos",
        scale_y="pos",
        convention="@half_pixel|origin",
        sample_origin_u0="num",
        sample_origin_v0="num",
    )

    def compute(notes):
        required = ["fx", "fy", "cx", "cy", "scale_x", "scale_y", "convention"]
        custom = isinstance(params, dict) and any(
            k in params for k in ("sample_origin_u0", "sample_origin_v0")
        )
        if custom:
            required += ["sample_origin_u0", "sample_origin_v0"]
        p = validate(params, schema, required)
        sx, sy = p["scale_x"], p["scale_y"]
        half = 0.5 if not custom and p["convention"] == "half_pixel" else 0
        x0 = p.get("sample_origin_u0", p.get("crop_x0", 0))
        y0 = p.get("sample_origin_v0", p.get("crop_y0", 0))
        tx, ty = (half - x0) * sx - half, (half - y0) * sy - half
        return dict(
            fx=p["fx"] * sx,
            fy=p["fy"] * sy,
            cx=(p["cx"] - x0 + half) * sx - half,
            cy=(p["cy"] - y0 + half) * sy - half,
            A=[[sx, 0, tx], [0, sy, ty], [0, 0, 1]],
        )

    return response("fx fy cx cy A", compute)
