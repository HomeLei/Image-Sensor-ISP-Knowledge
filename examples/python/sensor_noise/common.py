"""Common validation and JSON-safe results for sensor noise tools."""
from functools import wraps
from inspect import Parameter, signature
from math import isfinite
from numbers import Real
from typing import Any

class InputError(ValueError):
    """A validation error identified by code and field path."""
    def __init__(self, code: str, field: str):
        super().__init__(code, field)
        self.code, self.field = code, field

def number(value: Any, field: str, *, lo: float | None = None,
           hi: float | None = None, positive: bool = False) -> float:
    """Validate a finite real scalar against its declared domain."""
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise InputError("E_NONFINITE", field)
    if (positive and value <= 0) or (lo is not None and value < lo) or (hi is not None and value > hi):
        raise InputError("E_NONPOSITIVE" if positive else "E_RANGE", field)
    return float(value)

def integer(value: Any, field: str, *, lo: int = 0, hi: int = 2**53-1) -> int:
    """Validate a finite integer in a closed interval."""
    v = number(value, field, lo=lo, hi=hi)
    if not v.is_integer():
        raise InputError("E_RANGE", field)
    return int(v)

def choice(value: Any, field: str, choices: tuple) -> Any:
    """Check an enumerated field."""
    if value not in choices:
        raise InputError("E_RANGE", field)
    return value

def boolean(value: Any, field: str) -> bool:
    """Require an actual boolean."""
    if not isinstance(value, bool):
        raise InputError("E_RANGE", field)
    return value

def white_level(value: Any) -> int:
    """Validate the representable ADC maximum."""
    try:
        return integer(value, "white_level", lo=1, hi=2**32-1)
    except InputError:
        raise InputError("E_WHITE_LEVEL_RANGE", "white_level") from None

def raw_levels(bl: Any, w: Any) -> tuple[float, int]:
    """Check RAW pedestal and maximum in native codes."""
    white = white_level(w)
    black = number(bl, "bl_dn", lo=0)
    if black >= white:
        raise InputError("E_BL_GE_WHITE", "bl_dn")
    return black, white

def result(values: dict, notes: list | None = None, label: str = "theory") -> dict:
    """Wrap successful values and nonfatal notes."""
    def check(value, path):
        if isinstance(value, dict):
            for key, item in value.items():
                check(item, f"{path}.{key}")
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                check(item, f"{path}[{index}]")
        elif isinstance(value, Real) and not isfinite(value):
            raise InputError("E_NONFINITE", path)
    for field, value in values.items():
        check(value, field)
    return {"v": values, "notes": notes or [], "invalid": [], "label": label}

def checked(label: str, fields: str = ""):
    """Translate expected input errors at public tool boundaries."""
    def decorate(func):
        sig = signature(func)
        @wraps(func)
        def wrapped(*args, **kwargs):
            try:
                try:
                    bound = sig.bind_partial(*args, **kwargs)
                except TypeError:
                    unexpected = next((key for key in kwargs if key not in sig.parameters), "arguments")
                    raise InputError("E_SHAPE", unexpected) from None
                for key, parameter in sig.parameters.items():
                    if parameter.default is Parameter.empty and key not in bound.arguments:
                        raise InputError("E_REQUIRED", key)
                return func(*args, **kwargs)
            except InputError as exc:
                code, field = exc.code, exc.field
            except OverflowError:
                code, field = "E_NONFINITE", "result"
            except KeyError as exc:
                code, field = "E_REQUIRED", str(exc.args[0])
            return {"v": dict.fromkeys(fields.split()), "notes": [["err", "invalid"], ["err", code, field]],
                    "invalid": [field], "label": label}
        return wrapped
    return decorate

def series(values: Any, field: str, *, lo: float | None = None) -> list[float]:
    """Check a nonempty scalar vector, preserving the failing index."""
    if not isinstance(values, (list, tuple)):
        raise InputError("E_SHAPE", field)
    if not values:
        raise InputError("E_EMPTY", field)
    return [number(x, f"{field}[{i}]", lo=lo) for i, x in enumerate(values)]
