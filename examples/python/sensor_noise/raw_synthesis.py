"""Generate simulated RAW using explicit continuous or digital noise budgets."""
import numpy as np
from numpy.typing import ArrayLike, NDArray

from .common import InputError, checked, choice, integer, number, raw_levels, result

def quantize_raw(values: ArrayLike, bl_dn: float, white_level: int) -> NDArray:
    """Apply float64 half-up rounding, saturation, then unsigned casting."""
    black, white = raw_levels(bl_dn, white_level)
    with np.errstate(over="ignore", invalid="ignore"):
        v = np.asarray(values, dtype=np.float64) + black
    if not np.isfinite(v).all():
        raise InputError("E_NONFINITE", "raw")
    fraction, integral = np.modf(v)
    integral += fraction >= .5
    integral -= fraction < -.5
    return np.clip(integral, 0, white).astype(np.uint16 if white <= 65535 else np.uint32)

@checked("simulated", "y raw meta")
def synthesize(clean_dn: ArrayLike, *, output_mode: str, K: float | dict[str, float],
               b_measured_dn2: float | None = None, b_pre_quantization_dn2: float | None = None,
               noise_model: str = "poisson_gaussian", sigma_row_dn: float = 0,
               adc_lsb_dn: float = 1, bl_dn: float = 0, white_level: int = 4095,
               negative_policy: str = "error", seed: int | None = None,
               rng: np.random.Generator | None = None, cfa: str = "RGGB",
               reference_frame_count: int | None = None) -> dict:
    """Sample S1 floats or native S3 codes using independent pixel and shared row noise."""
    choice(output_mode, "output_mode", ("linear_float", "raw_quantized"))
    choice(noise_model, "noise_model", ("poisson_gaussian", "hetero_gaussian"))
    choice(negative_policy, "negative_policy", ("error", "clamp"))
    if number(adc_lsb_dn, "adc_lsb_dn") != 1:
        raise InputError("E_ADC_STEP_UNSUPPORTED", "adc_lsb_dn")
    raw = output_mode == "raw_quantized"
    field = "b_pre_quantization_dn2" if raw else "b_measured_dn2"
    budget = b_pre_quantization_dn2 if raw else b_measured_dn2
    if budget is None:
        raise InputError("E_NOISE_BUDGET_UNIDENTIFIABLE" if raw else "E_REQUIRED", field)
    budget = number(budget, field)
    if budget < 0:
        raise InputError("E_B_NEGATIVE", field)
    row = number(sigma_row_dn, "sigma_row_dn", lo=0)
    if row*row > budget and not np.isclose(row*row, budget, rtol=1e-15, atol=0):
        raise InputError("E_ROW_EXCEEDS_B", "sigma_row_dn")
    if raw:
        raw_levels(bl_dn, white_level)
    try:
        arr = np.asarray(clean_dn, dtype=np.float64)
    except (TypeError, ValueError):
        raise InputError("E_SHAPE", "clean_dn") from None
    if not arr.size:
        raise InputError("E_EMPTY", "clean_dn")
    if arr.ndim not in (1, 2):
        raise InputError("E_SHAPE", "clean_dn")
    for mask, code in [(~np.isfinite(arr), "E_NONFINITE"), (arr < 0, "E_NEGATIVE_CLEAN")]:
        if mask.any() and (code != "E_NEGATIVE_CLEAN" or negative_policy != "clamp"):
            at = "".join(f"[{i}]" for i in np.argwhere(mask)[0])
            raise InputError(code, "clean_dn" + at)
    clamped = int(np.count_nonzero(arr < 0))
    if clamped:
        arr = np.maximum(arr, 0)
    if isinstance(K, dict):
        from .temporal_statistics import channel_slices
        if arr.ndim != 2:
            raise InputError("E_SHAPE", "clean_dn")
        gain = np.empty_like(arr)
        for channel, sl in channel_slices(cfa).items():
            gain[sl] = number(K[channel], f"K.{channel}")
    else:
        gain = number(K, "K")
    poisson = noise_model == "poisson_gaussian"
    if np.any(gain <= 0 if poisson else gain < 0):
        raise InputError("E_K_NONPOSITIVE" if poisson else "E_RANGE", "K")
    if rng is None:
        if seed is not None:
            integer(seed, "seed")
        rng = np.random.Generator(np.random.PCG64(seed))
    elif seed is not None or not isinstance(rng, np.random.Generator) or type(rng.bit_generator) is not np.random.PCG64:
        raise InputError("E_RANGE", "rng")
    pixel_budget = max(0., budget-row*row)
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        if poisson:
            lam = arr / gain
            if np.any(lam > 1e9):
                raise InputError("E_LAMBDA_RANGE", "clean_dn")
            y = rng.poisson(lam)*gain
            if pixel_budget:
                y += rng.normal(0, pixel_budget**.5, arr.shape)
        else:
            variance = gain*arr+pixel_budget
            if not np.isfinite(variance).all():
                raise InputError("E_NONFINITE", "variance")
            y = arr + rng.normal(0, np.sqrt(variance), arr.shape)
        if row:
            y += rng.normal(0, row, (arr.shape[0], 1) if arr.ndim == 2 else (1,))
    if not np.isfinite(y).all():
        raise InputError("E_NONFINITE", "output")
    out = quantize_raw(y, bl_dn, white_level) if raw else y
    meta = {"label": "simulated", "state": "S3" if raw else "S1", "output_mode": output_mode,
            "seed": seed, "bit_generator": "PCG64", "numpy_version": np.__version__,
            "noise_budget": "pre_quantization" if raw else "measured_digital",
            "budget": {"b_dn2": budget, "row_dn2": row**2}, "clamped_count": clamped,
            "params": {"K": K, "noise_model": noise_model, "adc_lsb_dn": adc_lsb_dn,
                       "bl_dn": bl_dn if raw else None, "white_level": white_level if raw else None},
            "clamped_target_mean_dn": float(np.mean(arr)) if clamped else None,
            "frac_at_white": float(np.mean(out == white_level)) if raw else None,
            "frac_at_zero": float(np.mean(out == 0)) if raw else None}
    notes=[["info","I_SIMULATED"]]
    if reference_frame_count is not None:
        count=integer(reference_frame_count,"reference_frame_count",lo=1)
        meta["reference_residual_variance_fraction"]=1/count
        notes.append(["warn","W_NOISY_REFERENCE"])
    return result({"raw" if raw else "y": out, "meta": meta},notes,"simulated")
