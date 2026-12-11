"""Forward Brown and KB4 distortion with calibration-domain diagnostics."""

import math
from fractions import Fraction

from .common import Invalid, note, positive_derived, response, validate
from .exact_numeric import evaluate, first_root, inside_angle

OUTPUT = "points_distorted theta_deg r_u distortion_pct radial_monotonic grid"


def distortion(entry, params):
    def compute(notes):
        kb = isinstance(params, dict) and params.get("model") == "kb4"
        coefficients = "k1 k2 k3 k4" if kb else "k1 k2 k3"
        schema = dict(model="@brown5|kb4", **dict.fromkeys(coefficients.split(), "num"))
        if not kb:
            schema.update(p1="num", p2="num")
        radius = "theta_max_deg" if kb else "r_max"
        axis = "theta_deg" if kb else "r_u"
        required = ["model"]
        if entry == "distort":
            schema["points"] = "array:10000:3" if kb else "array:10000:2"
            required.append("points")
        schema[radius] = "angle" if kb else "pos"
        if entry != "distort":
            required.append(radius)
        if entry == "distortion_curve":
            schema[axis] = "array:4096:0"
        else:
            intrinsics = ("fx", "fy", "cx", "cy")
            schema.update(fx="pos", fy="pos", cx="num", cy="num")
            if isinstance(params, dict) and any(k in params for k in intrinsics):
                required.extend(intrinsics)
        p = validate(params, schema, required)
        if kb:
            for i, (_, _, z) in enumerate(p.get("points", [])):
                if z <= 0:
                    raise Invalid("E_POINT_BEHIND_CAMERA", f"points[{i}]")
        limit = p.get(radius)
        coeff = [p.get(k, 0) for k in coefficients.split()]
        root = first_root(
            coeff,
            (math.pi / 2 if limit is None else math.radians(limit)) if kb else limit,
        )
        if root is not None:
            diag = (
                {"theta_monotonic_limit_deg": math.degrees(root)}
                if kb
                else {"r_u_monotonic_limit": root}
            )
            raise Invalid("E_DISTORTION_NONMONOTONIC", radius, diag)
        power = [0, *coeff]
        warning = "W_POINT_OUTSIDE_THETA_MAX" if kb else "W_POINT_OUTSIDE_RMAX"

        def mapping(point):
            x, y = point[:2]
            if kb:
                z = point[2]
                trans = max(abs(x), abs(y))
                if trans:
                    ux, uy = x / trans, y / trans
                    unit = math.hypot(ux, uy)
                    scale = max(trans, z)
                    theta = math.atan2((trans / scale) * unit, z / scale)
                    factor = 1 + evaluate(power, theta * theta)
                    if trans < z and (r := (trans / z) * unit) < 1e-8:
                        factor *= 1 - r * r / 3
                        x, y = (x / z) * factor, (y / z) * factor
                    else:
                        d = theta * factor
                        x, y = ux / unit * d, uy / unit * d
            elif x or y:
                r2 = x * x + y * y
                p1, p2 = p.get("p1", 0), p.get("p2", 0)
                radial = 1 + evaluate([0, *trim_zeros(coeff)], r2) if any(coeff) else 1
                xd, yd = x * radial, y * radial
                if p1:
                    xd += (2 * p1 * x) * y
                    yd += p1 * (r2 + 2 * y * y)
                if p2:
                    xd += p2 * (r2 + 2 * x * x)
                    yd += (2 * p2 * x) * y
                x, y = xd, yd
            if "fx" in p:
                x, y = p["fx"] * x + p["cx"], p["fy"] * y + p["cy"]
            return [x, y]

        if entry == "distort":
            values = []
            bound2 = Fraction(limit) ** 2 if not kb and limit is not None else None
            for i, point in enumerate(p["points"]):
                valid = (
                    inside_angle(*point, limit)
                    if kb
                    else bound2 is None
                    or sum(Fraction(v) ** 2 for v in point) <= bound2
                )
                if not valid:
                    note(notes, warning, f"points[{i}]")
                values.append(mapping(point) if valid else None)
            return dict(points_distorted=values, radial_monotonic=True)
        if entry == "distortion_curve":
            samples = p.get(axis)
            if samples is None:
                samples = [(i / 100) * limit for i in range(101)]
            values = []
            note(notes, "I_DISTORTION_DEF_RADIAL")
            for i, s in enumerate(samples):
                if s > limit:
                    values.append(None)
                    note(notes, warning, f"{axis}[{i}]")
                elif s == 0:
                    values.append(None)
                    note(notes, "I_PCT_UNDEFINED_AT_CENTER", f"distortion_pct[{i}]")
                else:
                    t = math.radians(s) if kb else s
                    values.append(
                        100 * evaluate([0, *trim_zeros(coeff)], t * t)
                        if any(coeff)
                        else 0
                    )
            return {axis: samples, "distortion_pct": values, "radial_monotonic": True}
        r = positive_derived(math.tan(math.radians(limit)) if kb else limit, "grid")
        grid = []
        for vertical in (True, False):
            for i in range(1, 20):
                unit = (i - 10) / 10
                fixed = r * unit
                end = r * math.sqrt((1 - unit) * (1 + unit))
                mapped = []
                for j in range(21):
                    free = end * ((j - 10) / 10)
                    xy = (fixed, free) if vertical else (free, fixed)
                    mapped.append(mapping((*xy, 1) if kb else xy))
                grid.extend([[a, b] for a, b in zip(mapped, mapped[1:])])
        return dict(grid=grid, radial_monotonic=True)

    return response(OUTPUT, compute)


def trim_zeros(coeff):
    end = len(coeff)
    while end and not coeff[end - 1]:
        end -= 1
    return coeff[:end]


def distort(params):
    return distortion("distort", params)


def distortion_curve(params):
    return distortion("distortion_curve", params)


def distortion_grid(params):
    return distortion("distortion_grid", params)
