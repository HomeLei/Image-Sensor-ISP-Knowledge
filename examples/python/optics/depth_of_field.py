"""Exact thin-lens depth of field from binary64 inputs."""

from fractions import Fraction
import math

from .common import Invalid, note, response, validate
from .geometry import working_number

OUTPUT = (
    "H_mm h near_mm far_mm far_infinite dof_mm N_w depth_of_focus_half_um "
    "depth_of_focus_total_um coc_um_used"
)


def rounded(value):
    if value is None or isinstance(value, bool):
        return value
    try:
        return float(value)
    except OverflowError:
        return math.inf


def depth_of_field(params):
    schema = dict(f_mm="pos", N="pos", coc_um="pos", s_mm="num", pupil_mag="pos")

    def compute(notes):
        p = validate(params, schema, ("f_mm", "N", "coc_um", "s_mm"))
        f, n, c, s, pupil = (Fraction(p.get(key, 1)) for key in schema)
        if s <= f:
            raise Invalid("E_OBJECT_INSIDE_FOCUS", "s_mm")
        c /= 1000
        a = f * f
        b = n * c * (s - f)
        residual = a - b
        infinite = residual <= 0
        nw = working_number(n, f / (s - f), pupil)
        near = s * a / (a + b)
        far = None if infinite else s * a / residual
        if infinite:
            note(notes, "W_FAR_INFINITE", "far_mm")
        values = (
            f + a / (n * c),
            b / a,
            near,
            far,
            infinite,
            None if infinite else far - near,
            nw,
            nw * c * 1000,
            2 * nw * c * 1000,
            p["coc_um"],
        )
        return {key: rounded(value) for key, value in zip(OUTPUT.split(), values)}

    return response(OUTPUT, compute)
