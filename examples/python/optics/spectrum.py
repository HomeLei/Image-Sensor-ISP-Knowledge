"""Spectral response integration for optical examples with explicit units."""

import math

from .common import number

PLANCK = 6.62607015e-34
LIGHT_SPEED = 299792458


def integrate_spectrum(
    wavelength_nm,
    spectrum,
    qe,
    *,
    kind,
    lens_transmission=None,
    ir_cut=None,
    cfa=None,
    qe_includes_cfa=False,
    qe_includes_ir_cut=False,
    area_m2=None,
    normalize=False
):
    """Return value and unit for a shared strictly increasing wavelength grid.

    kind: 'power' (W/nm), 'irradiance' (W/(m²·nm)), 'photons'
    (photons/(s·nm)), 'photon_irradiance' (photons/(s·m²·nm)), or
    'relative' (dimensionless relative photon weights). Optional area is for
    uniform irradiance. normalize divides a relative integral by the integral
    of its incident weights on the same grid.
    """
    units = {
        "power": "e-/s",
        "irradiance": "e-/(s*m^2)",
        "photons": "e-/s",
        "photon_irradiance": "e-/(s*m^2)",
        "relative": "nm",
    }
    if kind not in units:
        raise ValueError("unknown spectrum kind")
    if (qe_includes_cfa and cfa is not None) or (
        qe_includes_ir_cut and ir_cut is not None
    ):
        raise ValueError(
            "transmission already included in the quantum-efficiency curve"
        )
    if area_m2 is not None and (
        kind not in ("irradiance", "photon_irradiance")
        or not number(area_m2)
        or area_m2 <= 0
    ):
        raise ValueError(
            "area is only applicable to uniform irradiance and must be positive"
        )
    if normalize and kind != "relative":
        raise ValueError("normalization requires relative photon weights")
    count = len(wavelength_nm)
    if (
        count < 2
        or any(not number(x) or x <= 0 for x in wavelength_nm)
        or any(b <= a for a, b in zip(wavelength_nm, wavelength_nm[1:]))
    ):
        raise ValueError(
            "wavelength grid must be finite, positive and strictly increasing"
        )
    curves = [
        spectrum,
        qe,
        *[c for c in (lens_transmission, ir_cut, cfa) if c is not None],
    ]
    for i, curve in enumerate(curves):
        if len(curve) != count or any(
            not number(x) or x < 0 or i and x > 1 for x in curve
        ):
            raise ValueError("curve values or shape are invalid")
    steps = [b - a for a, b in zip(wavelength_nm, wavelength_nm[1:])]

    def trap(values):
        return math.fsum(
            (a / 2 + b / 2) * step for a, b, step in zip(values, values[1:], steps)
        )

    energy = kind in ("power", "irradiance")
    samples = [
        math.prod(values) * ((lam * 1e-9) / (PLANCK * LIGHT_SPEED) if energy else 1)
        for lam, values in zip(wavelength_nm, zip(*curves))
    ]
    value = trap(samples)
    unit = units[kind]
    if area_m2 is not None:
        value *= area_m2
        unit = "e-/s"
    if normalize:
        denominator = trap(spectrum)
        if not denominator:
            raise ValueError("normalization requires a positive incident integral")
        value /= denominator
        unit = "1"
    if not math.isfinite(value):
        raise OverflowError("spectral integral cannot be represented")
    return {"value": value, "unit": unit}
