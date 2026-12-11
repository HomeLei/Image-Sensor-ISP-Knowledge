"""Engineering calculators for ideal optics models."""

from .common import response
from .depth_of_field import depth_of_field
from .diffraction import diffraction_mtf
from .distortion import (
    OUTPUT as DISTORTION_FIELDS,
    distort,
    distortion_curve,
    distortion_grid,
)
from .geometry import geometry, intrinsics_transform
from .matching import matching

_ENTRIES = {
    f.__name__: f
    for f in (
        geometry,
        intrinsics_transform,
        depth_of_field,
        diffraction_mtf,
        distort,
        distortion_curve,
        distortion_grid,
        matching,
    )
}


def calculate(entry, params):
    """Dispatch a calculator with the shared unsupported-entry response."""
    fn = _ENTRIES.get(entry) if isinstance(entry, str) else None
    return (
        fn(params)
        if fn
        else response(DISTORTION_FIELDS if entry == "undistort" else "")
    )
