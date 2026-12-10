# Sensor noise tools

Use a Python virtual environment and install the example and test dependencies
from the project root with `python -m pip install -r requirements-examples.txt`.
Node.js 18 or newer is needed for JavaScript regression and cross-language
parity. Put `node` on PATH or set `SENSOR_NOISE_NODE` to the executable path.

Run `python -m unittest discover -s tests -p "test_sensor_noise*.py" -v` and
`node tests/sensor_noise_calculator.test.js`. A skipped parity test means the
cross-language checks were not executed. SciPy and jsonschema are used only
for tests.

`calibrate_dark` can read arrays or a file with a
`noise-capture-record/0.2` record. For a native RAW file declare
`packing: "unpacked"`, little endian, LSB alignment, 16 container bits and
an ADC step of one. Set `raw_stride_bytes` to the actual row pitch, including
padding. Integer NPY arrays must match the declared container, dimensions
and frame count. Each frame identifies its file, frame index, timestamp,
kind and effective exposure. Frame names are local to the capture directory.
The engineering size limit is 512 MiB per capture.

Pass `array_output=True` to `calibrate_dark` for a boolean NumPy hot mask
and to `prnu_flow_b` for NumPy masked maps. Defaults retain the nested-list
interface. For JSON export, call `tolist()` at the boundary; masked samples
become null. Keep arrays for numerical work and NPY export.

A two-point dark-current series does not provide a dark fit here. A PTC fit
can still report gain when its independent point count suffices, with the
unsupported dark extrapolation marked unavailable. Capture warnings are
engineering diagnostics and do not establish hardware compliance.

## Chapter 04 example scripts

Run these from `examples/python`:

- `python sensor_noise_workflow.py` runs a complete synthetic loop and prints a report. The loop generates RAW frames, computes dark and flat statistics, hands the PTC points over (ptc-points/1.0), fits the PTC, builds the noise model, synthesizes RAW frames, and compares theory with the synthetic statistics. It is a simulation diagnostic, not a calibration of a real sensor.
- `python sensor_noise_capture_example.py` writes unpacked little-endian uint16 dark frames and a `noise-capture-record/0.2` record into a temporary folder, reads them back with `calibrate_dark`, and shows which formats are rejected.
- `python sensor_noise_figures.py` regenerates the chapter figures in `assets/04_Sensor_Noise/`. It needs Matplotlib in addition to `requirements-examples.txt`. Every data curve comes from this package with fixed seeds.
