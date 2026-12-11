**English** | [简体中文](../../zh-CN/01_Optics/12_Lens_Sensor_Matching.md) | [한국어](../../ko-KR/01_Optics/12_Lens_Sensor_Matching.md)

# 01.12 Lens and Sensor Matching

Choosing a lens for a sensor (or a sensor for a lens) means checking a set of conditions that the earlier pages derived one by one: does the image circle cover the active area, is the field of view right, how do optics and sampling relate, do the CRA curves agree, is the depth of focus larger than the assembly tolerance, and how much light reaches the axis. This page assembles them into a checklist. It introduces no new physics, and it deliberately gives **no overall pass/fail**: the thresholds come from the lens and sensor vendors and from the product requirements.

> **Learning goals**
>
> - Run each matching check with the equation and inputs it needs.
> - Read the five statuses `ok`, `warn`, `info`, `partial` and `n/a` correctly.
> - Explain why the checklist has no single overall verdict.

## 1. The checklist

| Check | Equation | Required inputs (otherwise `n/a`) | Status |
|---|---|---|---|
| Image circle | $\varnothing_\text{req}=D+2(\lvert\vec e\rvert+\delta_\text{dec})$ | active area (01.2), `image_circle_mm`, `sensor_offset_mm`, `decenter_tol_mm` | `ok` if $\varnothing_\text{IC}\ge\varnothing_\text{req}$, else `warn` |
| FOV | (1.3)/(1.4) | `f_mm`, active area, optional target | compared with a target, else `info` |
| Sampling | $Q$ (1.24) | `lambda_nm`, `pitch_um`, $N_w$ | `info`; same label, risk flag and warning as Tool C |
| MTF at Nyquist | (1.19) × (1.20) at $\nu_N$ | same as sampling | `info`, ideal reference |
| CRA | (1.29) and the rules of 01.10 | both CRA tables with their x axes | `ok` / `warn` / `info` / `partial` / `n/a` |
| cos⁴ reference | (1.27) at the lens CRA | lens CRA table | `info`, "ideal reference" |
| Focus | half width $N_wc$ (1.15) | `coc_um`, $N_w$ (or $N$, `s_mm`, `pupil_mag`), `focus_tolerance_halfwidth_um` | `ok` if tolerance ≤ $N_wc$, else `warn` |
| Axial irradiance | $\tau/N_w^2$ (1.10)/(1.11) | `tau`, $N_w$ | `info`; compare only with the same F-number definition |

**Image circle.** $D$ is the active diagonal, $\lvert\vec e\rvert$ the offset of the active-area centre from the optical axis, $\delta_\text{dec}$ the radial assembly decentre tolerance. The formula is a sufficient geometric condition for a circular image circle centred on the axis with worst-case radial offsets added. How the vendor defines the image circle (by an RI threshold, an MTF threshold or mechanically) differs (**vendor parameter**). A circular fisheye that intentionally does not cover the sensor gives `warn`, which the user may accept.

**Sampling** uses the binned sample pitch when binning is set. Its label and `aliasing_possible` follow 01.7 exactly; the scope (ideal monochromatic, monochrome square lattice, principal axis) applies here too.

**Focus** compares a **half-width** tolerance with the half depth of focus $N_wc$; equality counts as satisfied.

## 2. Statuses

| Status | Meaning | Is it a pass? |
|---|---|---|
| `ok` | the check has a criterion and meets it over the whole required range | for this row only |
| `warn` | the check has a criterion and does not meet it | no |
| `info` | a value without a criterion (no tolerance, or an ideal reference) | no judgement |
| `partial` | within tolerance, but only part of the required range was compared | **no** |
| `n/a` | a required input is missing, or the data are not comparable | no judgement |

- `overall_pass` is always `null`. The calculator never turns the rows into a single verdict, a score or a pass rate, because each threshold comes from a vendor or product requirement, and because a missing or partial row cannot be shown as a pass.
- Without a tolerance, without common coverage, with only centre data or with missing inputs, no row can be `ok`, and nothing can mean "the whole field passes".
- Rows that are `n/a` are listed with the reason and with `I_MISSING_INPUT` (or the azimuth note), so that missing data are visible.

```mermaid
flowchart TD
  S["Lens and sensor data"] --> I{"Required inputs<br/>for this row?"}
  I -- "no" --> NA["n/a<br/>(reason shown)"]
  I -- "yes" --> C{"Comparable?<br/>(azimuth, common range)"}
  C -- "no" --> NA
  C -- "yes" --> T{"Criterion or<br/>tolerance given?"}
  T -- "no" --> INFO["info<br/>(value only)"]
  T -- "yes" --> M{"Met over the<br/>compared range?"}
  M -- "no" --> W["warn"]
  M -- "yes" --> F{"Whole required<br/>range covered?"}
  F -- "yes" --> OK["ok"]
  F -- "no" --> P["partial<br/>(not a pass)"]
  OK --> R["Rows listed separately;<br/>no overall verdict"]
  W --> R
  P --> R
  INFO --> R
  NA --> R
```

*Figure 1-22. Concept. Status logic of one checklist row. Rows are never combined into an overall pass.*

## 3. Engineering example

**EX-11, Theory.** 4000 × 3000 at 1 µm, $f=2$ mm, $N_w=2$, 550 nm, target horizontal FOV 90°, image circle 6 mm with 0.5 mm decentre tolerance, $\tau=0.9$, CoC 2 µm with a ±5 µm focus tolerance, and the CRA tables of 01.10 with a 2° tolerance:

```python
# Run from examples/python
from optics import calculate

lens = [[0.0, 0.0], [0.2, 10.0], [0.4, 18.0], [0.6, 25.0], [0.8, 30.0], [1.0, 33.0]]
sensor = [[0.0, 0.0], [0.2, 8.0], [0.4, 16.0], [0.6, 24.0], [0.8, 30.0], [1.0, 34.0]]
r = calculate("matching", {
    "n_x": 4000, "n_y": 3000, "pitch_um": 1.0, "f_mm": 2.0, "N_w": 2, "lambda_nm": 550,
    "target_hfov_deg": 90, "image_circle_mm": 6.0, "decenter_tol_mm": 0.5, "tau": 0.9,
    "coc_um": 2, "focus_tolerance_halfwidth_um": 5,
    "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5, "lens_cra_table": lens,
    "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5, "sensor_cra_table": sensor,
    "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True, "cra_tol_deg": 2.0})
for row in r["v"]["checklist"]:
    print(f"{row['item']:16s} {row['status']:8s} {row['reason']:16s} {row['value']}")
print("overall_pass:", r["v"]["overall_pass"])
print(sorted({n[1] for n in r["notes"]}))
```

Output:

```text
image_circle     ok       ok               {'required_mm': 6.0, 'supplied_mm': 6.0}
fov              ok       ok               {'hfov_deg': 90.0}
sampling         info     info             {'Q': 1.1, 'nyquist_over_cutoff': 0.55, 'aliasing_possible': True, 'regime': 'Q<2'}
mtf_at_nyquist   info     info             {'diff': 0.3368301287489333, 'pix': 0.6366197723675815, 'product': 0.2144327198906891}
cra              ok       within tolerance {'max_abs_diff_deg': 2.0, 'at_mm': 0.5, 'coverage': 'full', 'within_tolerance': True, 'covered_from_mm': 0, 'covered_to_mm': 2.5}
cos4_reference   info     ideal reference  {'samples': [[0, 1.0], [0.5, 0.9406018657828263], [1.0, 0.818135621484342], [1.5, 0.6746877826349033], [2.0, 0.5625000000000001], [2.5, 0.49472699574304285]]}
focus            warn     warn             {'half_width_um': 4.0, 'total_width_um': 8.0}
axial_irradiance info     info             {'relative': 0.225}
overall_pass: None
['I_MISSING_INPUT', 'W_ALIASING_POSSIBLE', 'W_MODEL_IDEAL']
```

Reading the result:

- The image circle needs $5+2(0+0.5)=6$ mm and exactly 6 mm is supplied: `ok` at equality. `I_MISSING_INPUT` is the note that `sensor_offset_mm` was not given and was taken as 0.
- The horizontal FOV meets the 90° target.
- $Q=1.1$: in the ideal model the optical passband extends beyond Nyquist, so `W_ALIASING_POSSIBLE` is attached. This is information, not a failure; what it means for the product depends on the scene, the CFA and the processing (01.7).
- The CRA difference reaches exactly the 2° tolerance over the full radius: `ok`.
- The half depth of focus $N_wc=4$ µm is smaller than the ±5 µm assembly tolerance: `warn`.
- The cos⁴ row is an ideal reference (56.25 % at the 30° lens CRA), not a predicted RI.
- `overall_pass` is `None`: one `warn`, several `info` rows and no overall verdict.

## Calculator

Tool F evaluates the checklist. Each row shows its value, criterion, status and reason; the CRA row also shows the common image height, azimuth handling, coverage, maximum difference and tolerance result. `partial` and `n/a` are shown as such, never as a pass, and there is no overall score.

<div class="timing-calc optics-calc" data-optics-calculator="matching" data-lang="en"><p>This calculator needs JavaScript.</p></div>

## 4. Common mistakes

| Mistake | Correction |
|---|---|
| Summarising the checklist as "pass" | Each row stands alone; thresholds come from vendors and requirements |
| Counting `partial` as a pass | Part of the range was not compared |
| Leaving out rows with missing data | Show them as `n/a` with the reason |
| Using the cos⁴ row as the expected corner brightness | It is an ideal reference; use the vendor's RI |
| Ignoring the sensor offset in the image-circle check | Offset and decentre add to the required diameter |
| Comparing a total focus tolerance with the half width | Compare half with half |

## References

All checks are applications of the models on pages 01.2–01.11; see the references there. The status rules and the absence of an overall verdict are conventions of this project.

---

[← Previous: 01.11 Spectral Response and Filters](11_Spectral_Response_and_Filters.md) | [Contents](README.md) | [Next: 02 Image Sensor →](../02_Image_Sensor/README.md)
