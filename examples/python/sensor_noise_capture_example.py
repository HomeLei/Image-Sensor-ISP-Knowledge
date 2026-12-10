"""Read a dark capture from RAW files with a noise-capture-record/0.2 (chapter 04, page 04.9).

The script writes a small synthetic capture into a temporary folder:

* 8 dark frames, 64 x 48 pixels, 12-bit codes in 16-bit little-endian containers
  (unpacked, LSB aligned, adc_lsb_dn = 1), each row padded to 136 bytes;
* one .raw file per frame, with its SHA-256 in the record.

It then reads the capture with ``calibrate_dark(path, capture_record=record)``,
checks that the result equals the in-memory array call, and shows what the
reader rejects. The data are synthetic; the record format is the point.

Usage (from examples/python):
    python sensor_noise_capture_example.py
"""
import copy
import hashlib
import tempfile
from pathlib import Path

import numpy as np

from sensor_noise.dark_calibration import calibrate_dark
from sensor_noise.raw_synthesis import synthesize

WIDTH, HEIGHT, FRAMES, WHITE, BL = 64, 48, 8, 4095, 64
STRIDE = 136                                 # bytes per row: 64 x 2 bytes + 8 bytes padding

# Synthetic dark frames (codes 0..4095) from the RAW synthesis tool, fixed seeds.
frames = np.stack([synthesize(np.zeros((HEIGHT, WIDTH)), output_mode="raw_quantized", K=.5,
                              b_pre_quantization_dn2=4, bl_dn=BL, white_level=WHITE,
                              seed=900 + i)["v"]["raw"] for i in range(FRAMES)])

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    entries = []
    for i, frame in enumerate(frames):
        padded = np.zeros((HEIGHT, STRIDE // 2), dtype="<u2")   # little-endian uint16 rows
        padded[:, :WIDTH] = frame
        name = f"dark_{i:03d}.raw"
        data = padded.tobytes()
        (folder / name).write_bytes(data)
        entries.append(dict(file=name, frame_index=i, timestamp_ns=i * 33_333_333, kind="dark",
                            exposure_s_effective=0.01, analog_gain_effective=1.0,
                            sha256=hashlib.sha256(data).hexdigest()))

    record = {
        "schema": "noise-capture-record/0.2",
        "format": {"width": WIDTH, "height": HEIGHT, "raw_stride_bytes": STRIDE,
                   "container_bits": 16, "adc_bits": 12, "packing": "unpacked",
                   "endianness": "little", "alignment": "lsb", "adc_lsb_dn": 1,
                   "requant_step_dn": None, "white_level": WHITE},
        "frames": entries,
    }

    first = folder / entries[0]["file"]          # path of the first frame file
    from_file = calibrate_dark(first, white_level=WHITE, capture_record=record)
    from_array = calibrate_dark(frames, white_level=WHITE)
    v = from_file["v"]
    print(f"frames read           {FRAMES} files, {WIDTH} x {HEIGHT}, stride {STRIDE} bytes")
    print(f"dark mean             {v['dark_mean_dn_at_t']:.4f} DN_raw")
    print(f"temporal variance     {v['var_dark_dn2_at_t']:.4f} DN^2")
    print(f"same as array call    {from_file == from_array}")

    # What the reader rejects: each change gives an error status, no result.
    for field, value in [("packing", "mipi_raw12"), ("endianness", "big"),
                         ("alignment", "msb"), ("raw_stride_bytes", 128)]:
        bad = copy.deepcopy(record)
        bad["format"][field] = value
        out = calibrate_dark(first, white_level=WHITE, capture_record=bad)
        print(f"{field + ' = ' + repr(value):30} -> {out['notes'][-1][1]}")
    bad = copy.deepcopy(record)
    del bad["format"]["packing"]
    print(f"{'packing missing':30} -> {calibrate_dark(first, white_level=WHITE, capture_record=bad)['notes'][-1][1]}")
    bad = copy.deepcopy(record)
    bad["frames"][3]["sha256"] = "0" * 64
    print(f"{'wrong sha256 (frame 3)':30} -> {calibrate_dark(first, white_level=WHITE, capture_record=bad)['notes'][-1][1]}")
