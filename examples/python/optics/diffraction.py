"""Monochromatic diffraction and principal-axis sampling."""

import math

from .common import (
    Invalid,
    atan_unit,
    divide,
    finite_output,
    note,
    positive_derived,
    response,
    validate,
)

OUTPUT = (
    "airy_r1_um airy_diameter_um fwhm_um ee_first_ring psf_peak_per_um2 "
    "airy_diameter_over_pitch cutoff_cy_mm nyquist_cy_mm Q nyquist_over_cutoff "
    "mtf_diff mtf_pix mtf_product mtf_at_nyquist nu_cy_mm alias_cy_mm aliasing_possible regime"
)
AIRY_RADIUS = 1.2196698912665044549
FWHM = 1.0289939699621880515
ENCIRCLED = 0.83778486917331435451


def sampling(wavelength, nw, pitch, notes, path="Q"):
    q = divide(wavelength * nw, pitch * 1000)
    risk = q < 2
    if risk:
        note(notes, "W_ALIASING_POSSIBLE", path)
    return dict(
        Q=q,
        nyquist_over_cutoff=q / 2,
        aliasing_possible=risk,
        regime="Q=2" if abs(q - 2) <= 2e-12 else "Q<2" if risk else "Q>2",
    )


def frequencies(wavelength, nw, pitch):
    """Cutoff is checked first (M08 step 1); Nyquist is checked in output order."""
    cutoff = positive_derived(divide(1e6, wavelength * nw), "cutoff_cy_mm")
    return cutoff, divide(500, pitch)


def sin_reduced(x):
    """sin on [0, π/2], with fixed-order Taylor evaluation."""
    square = -x * x
    term = total = x
    for i in range(1, 14):
        term *= square / ((2 * i) * (2 * i + 1))
        total += term
    return total


def optical_mtf(nu, cutoff):
    if nu >= cutoff:
        return 0
    s = nu / cutoff
    if s <= 0.9:
        chord = math.sqrt((1 - s) * (1 + s))
        angle = (
            math.pi / 2 - atan_unit(s / chord) if s < chord else atan_unit(chord / s)
        )
        return (2 / math.pi) * (angle - s * chord)
    eps = (cutoff - nu) / cutoff
    x = 4 * atan_unit(math.sqrt((eps / 2) / (1 - eps / 2)))
    term = x * x * x / 6
    total = term
    order = 3
    while term:
        term *= -x * x / ((order + 1) * (order + 2))
        total += term
        order += 2
        if abs(term) < 1e-17 * abs(total):
            break
    return total / math.pi


def pixel_mtf(nu, aperture):
    x = (aperture / 1000) * nu
    if not math.isfinite(x):
        # Both factors are finite binary64 values, so the exact product is
        # M * 2**E with M < 2**106. Rounding overflows only when the product
        # is at least 2**1023, so E >= 918 and the product is an even
        # integer: sinpi is exactly 0 and so is the transfer value.
        return 0
    if x < 1e-8:
        return 1 - (math.pi * x) ** 2 / 6
    fractional = x % 1
    if not fractional:
        return 0
    return min(
        1, (sin_reduced(math.pi * min(fractional, 1 - fractional)) / math.pi) / x
    )


def transfer(nu, cutoff, aperture):
    diff, pix = optical_mtf(nu, cutoff), pixel_mtf(nu, aperture)
    return dict(diff=diff, pix=pix, product=diff * pix)


def diffraction_mtf(params):
    schema = dict(
        lambda_nm="wavelength",
        N_w="pos",
        pitch_um="pos",
        aperture_um="pos",
        nu_cy_mm="array:4096:0",
    )

    def compute(notes):
        p = validate(params, schema, ("lambda_nm", "N_w", "pitch_um"))
        wavelength, nw, pitch = (p[k] for k in ("lambda_nm", "N_w", "pitch_um"))
        aperture = p.get("aperture_um", pitch)
        if aperture > pitch:
            raise Invalid("E_RANGE", "aperture_um")
        cutoff, nyquist = frequencies(wavelength, nw, pitch)
        length = (wavelength * nw) / 1000
        radius = AIRY_RADIUS * length
        v = dict(
            airy_r1_um=radius,
            airy_diameter_um=2 * radius,
            fwhm_um=FWHM * length,
            ee_first_ring=ENCIRCLED,
            psf_peak_per_um2=divide(math.pi / 4, length) / length,
            airy_diameter_over_pitch=2 * radius / pitch,
            cutoff_cy_mm=cutoff,
            nyquist_cy_mm=nyquist,
            **sampling(wavelength, nw, pitch, notes),
        )
        # Scalar outputs precede the frequency arrays in the output table:
        # report the first unrepresentable one before building the grid.
        for key in OUTPUT.split():
            if key in v:
                finite_output(v[key], key)
        if "nu_cy_mm" in p:
            grid = p["nu_cy_mm"]
        else:
            top = positive_derived(1.2 * max(cutoff, nyquist), "nu_cy_mm[120]")
            grid = [
                i * top / 120 if top <= 1e306 else (i / 120) * top for i in range(121)
            ]
            grid[-1] = top
        diff, pix, product, alias = [], [], [], []
        for i, nu in enumerate(grid):
            t = transfer(nu, cutoff, aperture)
            diff.append(t["diff"])
            pix.append(t["pix"])
            product.append(t["product"])
            if nu >= cutoff:
                note(notes, "W_ABOVE_CUTOFF", f"nu_cy_mm[{i}]")
            if math.isfinite(2 * nyquist):
                r = nu % (2 * nyquist)
                alias.append(min(r, 2 * nyquist - r))
            else:
                alias.append(nu if nu <= nyquist else nyquist - (nu - nyquist))
        return dict(
            v,
            mtf_diff=diff,
            mtf_pix=pix,
            mtf_product=product,
            nu_cy_mm=grid,
            alias_cy_mm=alias,
            mtf_at_nyquist=transfer(nyquist, cutoff, aperture),
        )

    return response(OUTPUT, compute)
