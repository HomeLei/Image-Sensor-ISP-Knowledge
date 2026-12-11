"""Exact predicates for calibrated angular and radial domains."""

from fractions import Fraction as F
from functools import lru_cache
import math


def evaluate(coeff, x):
    value = 0
    for c in reversed(coeff):
        value = value * x + c
    return value


def trim(poly):
    while poly and poly[-1] == 0:
        poly.pop()
    return poly


def sturm(poly):
    sequence = [trim(list(poly))]
    derivative = [i * c for i, c in enumerate(poly) if i]
    if trim(derivative):
        sequence.append(derivative)
    while len(sequence) > 1:
        a, b = sequence[-2:]
        rem = list(a)
        while len(rem) >= len(b):
            shift = len(rem) - len(b)
            lead = rem[-1] / b[-1]
            for i, c in enumerate(b):
                rem[i + shift] -= lead * c
            trim(rem)
        if not rem:
            break
        sequence.append([-c for c in rem])
    return sequence


def variations(sequence, x):
    signs = [p[-1] if x is None else evaluate(p, x) for p in sequence]
    signs = [s > 0 for s in signs if s]
    return sum(a != b for a, b in zip(signs, signs[1:]))


def first_root(coeff, upper):
    """First positive real root, including even multiplicities and the upper endpoint."""
    if not any(coeff):
        return None
    seq = sturm([F(1), *(F(c) * (2 * i + 3) for i, c in enumerate(coeff))])
    start = variations(seq, F(0))
    limit = None if upper is None else F(upper) ** 2
    if start == variations(seq, limit):
        return None
    hi = F(1) if limit is None else min(F(1), limit)
    lo = F(0)
    if variations(seq, hi) == start:
        while variations(seq, hi) == start:
            lo, hi = hi, hi * 2 if limit is None else min(hi * 2, limit)
    else:
        while variations(seq, hi / 2) != start:
            hi /= 2
        lo = hi / 2
    for _ in range(64):
        middle = (lo + hi) / 2
        if variations(seq, middle) == start:
            lo = middle
        else:
            hi = middle
    root = (lo + hi) / 2
    exponent = (root.numerator.bit_length() - root.denominator.bit_length()) // 2
    return math.ldexp(math.sqrt(float(root / F(2) ** (2 * exponent))), exponent)


def series_interval(x, bits, kind):
    """Alternating Taylor enclosure on reduced arguments."""
    threshold = F(1, 1 << bits)
    term = F(1) if kind == "cos" else x
    total = term
    i = 0
    while True:
        if kind == "atan":
            term *= -x * x * F(2 * i + 1, 2 * i + 3)
        else:
            order = 2 * i + (kind == "sin")
            term *= -x * x / F((order + 1) * (order + 2))
        i += 1
        other = total + term
        if abs(term) <= threshold:
            return min(total, other), max(total, other)
        total = other


@lru_cache(maxsize=8)
def pi_interval(bits):
    a, b = series_interval(F(1, 5), bits + 6, "atan")
    c, d = series_interval(F(1, 239), bits + 6, "atan")
    # Round outward to dyadics before entering the trigonometric series.
    unit = 1 << bits
    return F(math.floor((16 * a - 4 * d) * unit), unit), F(
        math.ceil((16 * b - 4 * c) * unit), unit
    )


@lru_cache(maxsize=64)
def angle_boundary(limit, bits):
    after = math.nextafter(limit, math.inf)
    midpoint = (F(limit) + F(after)) / 360
    pi_lo, pi_hi = pi_interval(bits)
    lo, hi = midpoint * pi_lo, midpoint * pi_hi
    sin_lo = series_interval(lo, bits, "sin")[0]
    sin_hi = series_interval(hi, bits, "sin")[1]
    cos_lo = series_interval(hi, bits, "cos")[0]
    cos_hi = series_interval(lo, bits, "cos")[1]
    return (max(F(0), sin_lo) / cos_hi) ** 2, (
        None if cos_lo <= 0 else (sin_hi / cos_lo) ** 2
    )


def inside_angle(x, y, z, limit):
    if limit is None or (x == 0 and y == 0):
        return True
    # Compare to the midpoint above the allowed binary64 angle, without
    # rounding either the ray norm or its angle first.
    radial = F(x) ** 2 + F(y) ** 2
    axial = F(z) ** 2
    if radial == axial:
        return limit >= 45
    bits = 72
    ratio = radial / axial
    while True:
        lo, hi = angle_boundary(limit, bits)
        if ratio < lo:
            return True
        if hi is not None and ratio > hi:
            return False
        bits *= 2
