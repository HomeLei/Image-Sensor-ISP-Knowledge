"""Validation and JSON response protocol for the optics calculators."""

import math


class Invalid(Exception):
    def __init__(self, code, field, diag=None):
        self.code, self.field, self.diag = code, field, diag


def fields(names):
    return dict.fromkeys(names.split())


def number(value):
    if type(value) in (int, float):
        try:
            return math.isfinite(float(value))
        except OverflowError:
            pass
    return False


# A schema preserves input order separately from the validation stages.
def validate(params, schema, required=()):
    if not isinstance(params, dict):
        raise Invalid("E_SHAPE", "params")
    unknown = sorted(params.keys() - schema.keys(), key=str)
    if unknown:
        raise Invalid("E_UNSUPPORTED_FIELD", str(unknown[0]))
    for key in schema:
        if key in required and params.get(key) is None:
            raise Invalid("E_REQUIRED", key)
    leaves = []
    for key, rule in schema.items():
        if key not in params:
            continue
        value = params[key]
        if rule.startswith("array"):
            _, limit, width = rule.split(":")
            if not isinstance(value, list) or len(value) > int(limit):
                raise Invalid("E_SHAPE", key)
            if not value:
                raise Invalid("E_EMPTY", key)
            for i, row in enumerate(value):
                path = f"{key}[{i}]"
                if int(width):
                    if not isinstance(row, list) or len(row) != int(width):
                        raise Invalid("E_SHAPE", path)
                    for j, cell in enumerate(row):
                        leaves.append((f"{path}[{j}]", cell, "num"))
                else:
                    leaves.append((path, row, "nonneg"))
        else:
            leaves.append((key, value, rule))
    for path, value, rule in leaves:
        if rule == "nullable" and value is None:
            continue
        if rule.startswith("@") or rule in ("str", "bool"):
            if not isinstance(value, bool if rule == "bool" else str):
                raise Invalid("E_RANGE", path)
        elif not number(value):
            raise Invalid("E_NONFINITE", path)
    for path, value, rule in leaves:
        if rule.startswith("@") and value not in rule[1:].split("|"):
            raise Invalid("E_RANGE", path)
        if rule == "pos" and value <= 0:
            raise Invalid("E_NONPOSITIVE", path)
        if rule in ("int", "count", "index") and (
            value % 1 or rule == "count" and value < 1 or rule == "index" and value < 0
        ):
            raise Invalid("E_RANGE", path)
        if rule == "nonneg" and value < 0:
            raise Invalid("E_RANGE", path)
        bounds = {
            "wavelength": (200, 2000, True),
            "angle": (0, 90, False),
            "azimuth": (0, 360, False),
            "fraction": (0, 1, True),
        }
        if rule in bounds:
            lo, hi, closed = bounds[rule]
            if (
                value < lo
                or value > hi
                or not closed
                and value == hi
                or rule == "angle"
                and value == 0
            ):
                raise Invalid("E_RANGE", path)
    # All scalar and element arithmetic uses the decoded binary64 inputs.
    return {k: normalize_input(v) for k, v in params.items()}


def normalize_input(value):
    if type(value) in (float, int):
        return float(value)
    if isinstance(value, list):
        return [normalize_input(v) for v in value]
    return value


def finite_output(value, path):
    if type(value) in (int, float):
        if not number(value):
            raise Invalid("E_NUMERIC_OVERFLOW", path)
        return value if value else 0
    if isinstance(value, list):
        return [finite_output(x, f"{path}[{i}]") for i, x in enumerate(value)]
    if isinstance(value, dict):
        return {k: finite_output(v, f"{path}.{k}") for k, v in value.items()}
    return value


def response(keys, compute=None):
    result = dict(
        v=fields(keys), notes=[["info", "W_MODEL_IDEAL"]], invalid=[], label="theory"
    )
    notes = []
    try:
        if compute is None:
            raise Invalid("E_UNSUPPORTED_ENTRY", "entry")
        v = compute(notes)
        result["v"] = {k: finite_output(v.get(k), k) for k in result["v"]}
        result["notes"].extend(notes)
    except Invalid as error:
        result["notes"] += [["err", "invalid"], ["err", error.code, error.field]]
        result["invalid"] = [error.field]
        if error.diag is not None:
            result["diag"] = error.diag
    return result


def positive_derived(value, field):
    if not math.isfinite(value) or value <= 0:
        raise Invalid("E_NUMERIC_OVERFLOW", field)
    return value


def divide(n, d):
    """Nonnegative derived division, leaving overflow for the response layer."""
    return n / d if d else math.inf


def hypot2(x, y):
    """Scaled norm with the same operation order in Python and JS."""
    high, low = max(abs(x), abs(y)), min(abs(x), abs(y))
    if not high or not math.isfinite(high):
        return high
    ratio = low / high
    return high * math.sqrt(1 + ratio * ratio)


def atan_unit(x):
    """atan on [0,1] with fixed reduction and evaluation across runtimes."""
    reduced = x > 0.41421356237309503
    t = (x - 1) / (x + 1) if reduced else x
    square = -t * t
    series = 0
    for i in range(23, -1, -1):
        series = 1 / (2 * i + 1) + square * series
    angle = t * series
    return math.pi / 4 + angle if reduced else angle


def atan2_forward(y, x):
    """Angle from the positive x-axis for x >= 0."""
    a = abs(y)
    if a <= x:
        angle = atan_unit(a / x) if x else 0
    else:
        angle = math.pi / 2 - atan_unit(x / a)
    return -angle if y < 0 else angle


def note(notes, code, field=None):
    notes.append(
        ["warn" if code.startswith("W_") else "info", code]
        + ([] if field is None else [field])
    )
