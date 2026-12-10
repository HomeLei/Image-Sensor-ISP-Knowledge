"""Figures for chapter 04 Sensor Noise.

Every data curve is computed with the ``sensor_noise`` package in this folder,
so a figure always matches the code. The figures are labelled:

* Theory     - evaluated from the chapter's equations with example parameters
* Simulated  - statistics of synthetic frames (fixed PCG64 seeds), not measurements
* Concept    - a schematic

The parameters are example values, not data of any real sensor.

Usage (from examples/python):
    python sensor_noise_figures.py                # writes ../../assets/04_Sensor_Noise/*.svg
    python sensor_noise_figures.py --out DIR      # writes elsewhere
"""
import argparse
import os
from math import erf, sqrt

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

from sensor_noise.conversion_gain import compare_conversion_gain  # noqa: E402
from sensor_noise.dark_calibration import spatial_components  # noqa: E402
from sensor_noise.exposure_normalization import normalize_exposure  # noqa: E402
from sensor_noise.flat_calibration import ptc_points_from_stacks  # noqa: E402
from sensor_noise.noise_metrics import noise_metrics  # noqa: E402
from sensor_noise.noise_model import noise_model, rectified_normal_moments  # noqa: E402
from sensor_noise.ptc_fitting import fit_ptc  # noqa: E402
from sensor_noise.raw_synthesis import synthesize  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "..", "..", "assets", "04_Sensor_Noise")

# Colour-blind-safe palette (Okabe-Ito) on a white card; readable in both site themes.
C = dict(blue="#0072B2", orange="#E69F00", green="#009E73", red="#D55E00",
         purple="#CC79A7", sky="#56B4E9", yellow="#F0E442", grey="#666666", dark="#222222")
FILL = dict(blue="#DCEBF7", orange="#FCEFD6", green="#D9F2EA", red="#F9E1D6",
            purple="#F5E4EE", grey="#EEEEEE")

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "legend.fontsize": 9,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "svg.fonttype": "path",
    "svg.hashsalt": "sensor-noise-ch04", "axes.grid": True, "grid.alpha": .3,
    "axes.spines.top": False, "axes.spines.right": False,
})

# Example parameters shared by the theory figures (not a real sensor).
K, SIGMA_D, PRNU, MU_SAT, ETA = 0.5, 2.0, 0.01, 10000.0, 0.6


def tag(ax, text, fig_level=False):
    """Put the provenance label (Theory / Simulated / Concept) in the corner."""
    kw = dict(fontsize=9, color=C["dark"], ha="right", va="top",
              bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C["grey"], lw=.8))
    if fig_level:
        fig = ax if isinstance(ax, plt.Figure) else ax.figure
        fig.text(.995, .985, text, **kw)
    else:
        ax.text(.98, .98, text, transform=ax.transAxes, zorder=10, **kw)


def save(fig, out, name):
    path = os.path.join(out, name)
    fig.savefig(path, facecolor="white", metadata={"Date": None, "Creator": None})
    plt.close(fig)
    try:
        shown = os.path.relpath(path, HERE)
    except ValueError:  # output on another drive
        shown = path
    print("wrote", shown.replace(os.sep, "/"))


def concept_axes(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w * 10)
    ax.set_ylim(0, h * 10)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, color="blue", fs=9.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=1.2",
                                fc=FILL.get(color, "white"), ec=C[color], lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=C["dark"], fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, p, q, color="dark", style="-|>", lw=1.3, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12, color=C[color],
                                 lw=lw, linestyle=ls, shrinkA=0, shrinkB=0))


# --------------------------------------------------------------------- 4-1
def fig_signal_chain(out):
    fig, ax = concept_axes(10.5, 3.8)
    stages = [("Photons\n$\\mu_p$", "photons"), ("Photodiode\n$\\eta$", "e$^-$"),
              ("Floating\ndiffusion, CG", "V"), ("Analog gain\n$g_A$", "V"),
              ("ADC\n$\\Delta$, $W$", "DN$_{raw}$"), ("Digital gain\n$g_D$", "DN"),
              ("Black level\n$-\\,BL$", "DN"), ("RAW out\n$y$", "DN")]
    w, gap, y0 = 11, 2, 18
    xs = [1.5 + i * (w + gap) for i in range(len(stages))]
    for i, (x, (name, unit)) in enumerate(zip(xs, stages)):
        box(ax, x, y0, w, 9, name, "blue" if i < 3 else "green" if i < 5 else "purple", fs=9)
        ax.text(x + w / 2, y0 + 10.2, unit, ha="center", fontsize=9, color=C["grey"])
        if i:
            arrow(ax, (xs[i - 1] + w, y0 + 4.5), (x, y0 + 4.5))
    noises = {0: ("photon arrival\nis Poisson", "red"),
              1: ("shot noise $\\mu_e$;\ndark-current\nshot noise; PRNU", "red"),
              2: ("reset / read\nnoise $\\sigma_r$;\nDSNU (offset)", "orange"),
              4: ("quantization\n$\\Delta^2/12$;\nclip at $W$", "orange"),
              5: ("scales $a$ by $g$,\n$b$ by $g^2$", "purple"),
              6: ("BL error;\nclip at 0", "purple")}
    for idx, (text, col) in noises.items():
        x = xs[idx]
        box(ax, x, 1.5, w, 10, text, col, fs=8.4)
        arrow(ax, (x + w / 2, 11.5), (x + w / 2, y0), col, ls="--")
    ax.text(52.5, 34.5, "Where noise enters the imaging chain (units change at each stage)",
            ha="center", fontsize=10.5, color=C["dark"])
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-1_signal_chain.svg")


# --------------------------------------------------------------------- 4-2
def fig_temporal_spatial(out):
    fig, ax = concept_axes(9, 3.6)
    rng = np.random.Generator(np.random.PCG64(4021))
    base = rng.normal(0, 1, (6, 6))
    for i in range(5):
        x0, y0 = 4 + i * 2.2, 6 + i * 2.2
        img = base + rng.normal(0, .8, (6, 6))
        ax.imshow(img, cmap="Greys", extent=(x0, x0 + 16, y0, y0 + 16), zorder=2 + i,
                  vmin=-3, vmax=3, interpolation="nearest")
        ax.add_patch(Rectangle((x0, y0), 16, 16, fill=False, ec=C["dark"], lw=.8, zorder=2 + i))
    ax.text(14, 2.4, "$L$ frames of a static scene", ha="center", fontsize=9.5)
    # one pixel through time
    ax.add_patch(FancyArrowPatch((6.5, 18.6), (15.5, 27.6), arrowstyle="-|>", mutation_scale=12,
                                 color=C["red"], lw=2, zorder=20))
    ax.text(4, 34.5, "red arrow: one pixel over time", fontsize=9, color=C["red"])
    box(ax, 34, 21, 23, 11, "Temporal variance\n$\\sigma_y^2$: per pixel across frames,\nthen averaged over pixels", "red", 9)
    box(ax, 34, 5, 23, 11, "Spatial variance\n$s_y^2$: across pixels of the\nframe average $\\langle y\\rangle$", "blue", 9)
    arrow(ax, (25, 24), (34, 26.5), "red")
    arrow(ax, (25, 12), (34, 10.5), "blue")
    avg = base
    ax.imshow(avg, cmap="Greys", extent=(64, 80, 6, 22), vmin=-3, vmax=3, interpolation="nearest")
    ax.add_patch(Rectangle((64, 6), 16, 16, fill=False, ec=C["dark"], lw=.8))
    ax.text(72, 2.4, "average of $L$ frames:\nfixed pattern remains", ha="center", fontsize=9, va="center")
    arrow(ax, (57, 10.5), (64, 12), "blue")
    ax.text(72, 30, "temporal: random in time\nspatial: fixed in time", ha="center", fontsize=9, color=C["grey"])
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-2_temporal_spatial.svg")


# --------------------------------------------------------------------- 4-3
def fig_frame_difference(out):
    rng = np.random.Generator(np.random.PCG64(4031))
    n = 48
    pattern = 6 * rng.normal(0, 1, (n, n)) + np.linspace(-15, 15, n)[None, :]
    a = 200 + pattern + rng.normal(0, 4, (n, n))
    b = 200 + pattern + rng.normal(0, 4, (n, n))
    d = a - b
    fig, axs = plt.subplots(1, 3, figsize=(9, 3.6))
    for axi, img, title in zip(axs, (a, b, d), ("frame A", "frame B", "A $-$ B")):
        axi.imshow(img, cmap="Greys", interpolation="nearest",
                   vmin=img.mean() - 3 * img.std(), vmax=img.mean() + 3 * img.std())
        axi.set_xticks([])
        axi.set_yticks([])
        axi.grid(False)
        axi.set_title(title)
        for s in axi.spines.values():
            s.set_visible(True)
    axs[0].set_xlabel(f"spatial var. {a.var():.0f} DN$^2$")
    axs[1].set_xlabel(f"spatial var. {b.var():.0f} DN$^2$")
    axs[2].set_xlabel(f"var(A$-$B)/2 = {d.var() / 2:.1f} DN$^2$ (set: 16)")
    fig.suptitle("Fixed pattern cancels in the difference; temporal variance doubles", fontsize=10.5)
    fig.tight_layout(rect=(0, .04, .93, .94))
    tag(fig, "Simulated", fig_level=True)
    save(fig, out, "fig4-3_frame_difference.svg")


# --------------------------------------------------------------------- 4-4
def fig_noise_vs_signal(out):
    mu_e = np.logspace(-1, np.log10(MU_SAT), 300)
    nm = noise_model(K, SIGMA_D, MU_SAT, list(mu_e * K), prnu=PRNU)["v"]
    total = np.sqrt(nm["var_single_frame_dn2"]) / K
    floor = np.sqrt(nm["b_dn2"]) / K
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.loglog(mu_e, np.full_like(mu_e, floor), color=C["orange"], lw=1.6,
              label=f"dark floor $\\sqrt{{\\sigma_d^2+\\Delta^2/(12K^2)}}$ = {floor:.2f} e$^-$")
    ax.loglog(mu_e, np.sqrt(mu_e), color=C["blue"], lw=1.6, label="shot noise $\\sqrt{\\mu_e}$ (slope 1/2)")
    sel = PRNU * mu_e >= .3
    ax.loglog(mu_e[sel], PRNU * mu_e[sel], color=C["purple"], lw=1.6, label="PRNU $\\cdot\\mu_e$ (slope 1)")
    ax.loglog(mu_e, total, color=C["dark"], lw=2.2, label="total (single frame)")
    ax.axvline(MU_SAT, color=C["red"], ls="--", lw=1.2)
    ax.text(MU_SAT * 1.12, .45, "saturation $\\mu_{e.sat}$", ha="left", va="bottom", fontsize=9,
            color=C["red"], rotation=90)
    x = nm["x_read_eq_shot_dn"] / K
    ax.axvline(x, color=C["grey"], ls=":", lw=1)
    ax.text(x * 1.15, .4, f"shot = floor at {x:.2f} e$^-$", fontsize=8.6, color=C["grey"])
    ax.text(.12, .985, f"PRNU = shot at {nm['x_shot_eq_prnu_dn'] / K:,.0f} e$^-$ (= saturation here)",
            transform=ax.transAxes, fontsize=8.6, color=C["grey"], va="top")
    ax.set_xlabel("mean signal $\\mu_e$ [e$^-$]")
    ax.set_ylabel("noise [e$^-$ rms]")
    ax.set_ylim(.3, 300)
    ax.set_xlim(.1, 3e4)
    ax.legend(loc="upper left", bbox_to_anchor=(0, .93), frameon=True)
    ax.set_title(f"Noise versus signal: K = {K} DN/e$^-$, $\\sigma_d$ = {SIGMA_D:g} e$^-$, PRNU = {PRNU:.0%}")
    fig.tight_layout()
    tag(ax, "Theory")
    save(fig, out, "fig4-4_noise_vs_signal.svg")


# --------------------------------------------------------------------- 4-5
def synthetic_ptc():
    """Two-frame pairs at 13 levels plus one saturation point.

    The saturation point is the first level (searched upward in 1 DN steps, fixed
    seeds) at which 0.1-0.2 % of the light pixels equal the white level W, the
    rule the fit tool uses for the net saturation signal.
    """
    light, dark, pairing = {}, {}, []
    opts = dict(output_mode="raw_quantized", K=K, b_pre_quantization_dn2=4, bl_dn=64)

    def pair(x, i):
        target = np.full((64, 64), float(x))
        return np.stack([synthesize(target, seed=4050 + 4 * i + j, **opts)["v"]["raw"] for j in (0, 1)])

    xs = [20, 60, 150, 300, 500, 800, 1200, 1700, 2200, 2700, 3200, 3600, None, 4100]
    for x in range(3700, 4031):
        if .001 <= (pair(x, 12) == 4095).mean() <= .002:
            xs[12] = x
            break
    for i, x in enumerate(xs):
        lid, did = f"L{i}", f"D{i}"
        target = np.full((64, 64), float(x))
        light[lid] = pair(x, i)
        dark[did] = np.stack([synthesize(0 * target, seed=4050 + 4 * i + j, **opts)["v"]["raw"] for j in (2, 3)])
        pairing.append(dict(light=lid, dark=did))
    doc = ptc_points_from_stacks(light, dark, pairing, exposure_s=.01, white_level=4095)
    return doc, fit_ptc(doc)


def fig_ptc_fit_range(out):
    doc, fit = synthetic_ptc()
    v = fit["v"]
    x = np.array([p["mean_light"] - p["dark_mean"] for p in doc["points"]])
    u = np.array(v["u_dn2"])
    excluded = {e["point_id"]: e["reason"] for e in v["excluded"]}
    used = np.array([p["point_id"] not in excluded for p in doc["points"]])
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.plot(x[used], u[used], "o", color=C["blue"], ms=6, label=f"used in fit ({used.sum()})")
    ax.plot(x[~used], u[~used], "s", mfc="white", mec=C["red"], ms=6, mew=1.4,
            label=f"excluded: beyond 70 % of $\\mu_{{sat}}$ ({(~used).sum()})")
    xx = np.linspace(0, v["x_max_used_dn"], 50)
    ax.plot(xx, v["K_dn_per_e"] * xx + v["resid_intercept_dn2"], color=C["dark"], lw=1.6,
            label=f"OLS fit: slope K = {v['K_dn_per_e']:.3f} DN/e$^-$ (set 0.5)")
    ax.axvline(v["mu_sat_dn"], color=C["red"], ls="--", lw=1.2)
    ax.text(v["mu_sat_dn"] - 40, u.max() * .08, "$\\mu_{sat}$: 0.1-0.2 %\nof pixels at $W$", ha="right",
            fontsize=9, color=C["red"])
    ax.axvline(.7 * v["mu_sat_dn"], color=C["grey"], ls=":", lw=1.2)
    ax.text(.7 * v["mu_sat_dn"] - 40, u.max() * .95, "70 %", ha="right", fontsize=9, color=C["grey"], va="top")
    ax.set_xlabel("mean signal $\\mu_y-\\mu_{y.dark}$ [DN]")
    ax.set_ylabel("temporal variance $\\sigma_y^2-\\sigma_{y.dark}^2$ [DN$^2$]")
    ax.set_title("Photon transfer curve of synthetic frames (64 $\\times$ 64, two frames per point)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    tag(ax, "Simulated")
    save(fig, out, "fig4-5_ptc_fit_range.svg")


# --------------------------------------------------------------------- 4-6
def fig_poisson_gaussian(out):
    a, b = K, 4.0
    clean = np.repeat(np.linspace(0, 600, 31), 2000).reshape(31, 2000)
    noisy = synthesize(clean, output_mode="linear_float", K=a, b_measured_dn2=b, seed=4061)["v"]["y"]
    x = clean[:, 0]
    var = noisy.var(axis=1, ddof=1)
    n = clean.shape[1]
    th = a * x + b
    half = 1.96 * np.sqrt(2 / (n - 1)) * th
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.fill_between(x, th - half, th + half, color=FILL["blue"], label="95 % range of the sample variance")
    ax.plot(x, th, color=C["blue"], lw=1.8, label=f"model Var$(y|x) = a x + b$, a = {a}, b = {b:g} DN$^2$")
    ax.plot(x, var, "o", color=C["red"], ms=4, label=f"sample variance, {n} pixels per level")
    ax.set_xlabel("clean signal $x$ [DN above black level]")
    ax.set_ylabel("variance [DN$^2$]")
    ax.set_title("Poisson-Gaussian model: variance grows linearly with signal")
    ax.legend(loc="upper left")
    fig.tight_layout()
    tag(ax, "Simulated + Theory")
    save(fig, out, "fig4-6_poisson_gaussian.svg")


# --------------------------------------------------------------------- 4-7
def fig_dark_flat_workflow(out):
    fig, ax = concept_axes(10, 4.6)
    box(ax, 2, 33, 26, 9, "A  Dark capture\nshutter closed, same exposure,\ngain, temperature, mode", "grey", 9)
    box(ax, 2, 18, 26, 9, "Dark statistics\nmean, temporal var., DSNU,\nhot pixels, quality flags", "grey", 9)
    box(ax, 36, 33, 26, 9, "B  Flat capture\nuniform light, several levels,\nmatched dark per level", "orange", 9)
    box(ax, 36, 18, 26, 9, "Flat statistics\npair mean / variance,\nPRNU (flow A or B)", "orange", 9)
    box(ax, 70, 33, 27, 9, "C  ptc-points/1.0\nsummary per point:\nlight and matched dark", "blue", 9)
    box(ax, 70, 18, 27, 9, "F  PTC fit\nK, 1/K, dark noise,\nread noise (t$\\to$0)", "blue", 9)
    box(ax, 36, 3, 26, 9, "Noise model\n$a = K$, $b$ (measured / pre-quant.)", "green", 9)
    box(ax, 70, 3, 27, 9, "SNR / DR, synthesis,\nexposure normalization", "green", 9)
    for p, q in [((15, 33), (15, 27)), ((49, 33), (49, 27)), ((28, 22.5), (36, 22.5)),
                 ((62, 22.5), (70, 37.5)), ((83.5, 33), (83.5, 27)), ((70, 20), (62, 8)),
                 ((62, 7.5), (70, 7.5)), ((15, 18), (36, 6))]:
        arrow(ax, p, q)
    ax.text(32, 28.6, "matched dark,\nsubtracted once", fontsize=8.4, color=C["grey"], ha="center", va="bottom")
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-7_dark_flat_workflow.svg")


# --------------------------------------------------------------------- 4-8
def fig_row_column_pixel(out):
    rng = np.random.Generator(np.random.PCG64(4081))
    m = n = 64
    row = rng.normal(0, 1.0, (m, 1))
    col = rng.normal(0, .7, (1, n))
    pix = rng.normal(0, 1.5, (m, n))
    img = row + col + pix
    total, r, c, p = spatial_components(img)
    fig, axs = plt.subplots(1, 4, figsize=(10, 3.2))
    panels = [(img, f"total pattern\n$s^2$ = {total:.2f}"),
              (np.repeat(row, n, 1), f"row component\nEq. (44): {r:.2f}  (drawn {row.var():.2f})"),
              (np.repeat(col, m, 0), f"column component\nEq. (44): {c:.2f}  (drawn {col.var():.2f})"),
              (pix, f"pixel component\nEq. (44): {p:.2f}  (drawn {pix.var():.2f})")]
    for axi, (im, title) in zip(axs, panels):
        axi.imshow(im, cmap="Greys", vmin=-5, vmax=5, interpolation="nearest")
        axi.set_title(title, fontsize=9.5)
        axi.set_xticks([])
        axi.set_yticks([])
        axi.grid(False)
    fig.suptitle("Dark pattern = row + column + pixel components (64 $\\times$ 64, values in DN$^2$)",
                 fontsize=10.5)
    fig.tight_layout(rect=(0, 0, .94, .93))
    tag(fig, "Simulated", fig_level=True)
    save(fig, out, "fig4-8_row_column_pixel.svg")


# --------------------------------------------------------------------- 4-9
def fig_prnu_paths(out):
    fig, ax = concept_axes(10, 5.2)
    ax.text(25, 49, "Flow A: separate statistics (EMVA path)", ha="center", fontsize=10.5, color=C["dark"])
    ax.text(75, 49, "Flow B: dark-subtracted gain image", ha="center", fontsize=10.5, color=C["dark"])
    box(ax, 3, 38, 20, 8, "flat stack, mean $\\bar F$\n$L_B$ frames, $\\sigma_B^2$", "orange", 9)
    box(ax, 27, 38, 20, 8, "dark stack, mean $\\bar D$\n$L_D$ frames, $\\sigma_D^2$", "grey", 9)
    box(ax, 2, 23, 22, 10, "$s^2_F=\\mathrm{var}_R(H\\bar F)$\n$-\\,c_R(H)\\,\\sigma_B^2/L_B$", "orange", 9.5)
    box(ax, 26, 23, 22, 10, "$s^2_D=\\mathrm{var}_R(H\\bar D)$\n$-\\,c_R(H)\\,\\sigma_D^2/L_D$", "grey", 9.5)
    box(ax, 4, 8, 42, 10, "PRNU$_A$ = $\\sqrt{s^2_F - s^2_D}\\,/\\,(\\mu_F-\\mu_D)$\n"
        "dark spatial variance subtracted once", "purple", 9.5)
    for p, q in [((13, 38), (13, 33)), ((37, 38), (37, 33)), ((13, 23), (20, 18)), ((37, 23), (30, 18))]:
        arrow(ax, p, q)
    box(ax, 54, 38, 19, 8, "flat stack, mean $\\bar F$\n$L_B$ frames, $\\sigma_B^2$", "orange", 9)
    box(ax, 77, 38, 20, 8, "master dark $\\bar D$\n$L_D$ frames, $\\sigma_D^2$", "grey", 9)
    box(ax, 60, 25, 30, 8, "$G=\\bar F-\\bar D$ pixel by pixel\n(DSNU removed here)", "blue", 9.5)
    box(ax, 52, 6, 46, 14, "", "purple", 9.5)
    ax.text(75, 13, "$s^2_{G,corr}=\\mathrm{var}_R(HG)-c_R(H)\\,(\\sigma_B^2/L_B+\\sigma_D^2/L_D)$\n"
            "PRNU$_B$ = $\\sqrt{s^2_{G,corr}}\\,/\\,\\bar G$\nno second DSNU subtraction",
            ha="center", va="center", fontsize=9.5, color=C["dark"], linespacing=1.7)
    for p, q in [((63, 38), (70, 33)), ((87, 38), (80, 33)), ((75, 25), (75, 20))]:
        arrow(ax, p, q)
    ax.plot([50, 50], [6, 48], color=C["grey"], lw=.8, ls=":")
    ax.text(50, 1.6, "$c_R(H)$: finite-ROI factor of the centred spatial variance over the retained region $R$ "
            "(not the per-point factor $h$); full band: $H=I$, $c_R(I)=1-1/n$",
            ha="center", fontsize=8.6, color=C["dark"])
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-9_prnu_paths.svg")


# --------------------------------------------------------------------- 4-10
HCG = dict(bl_dn=256, white_level=4095, analog_gain=1, digital_gain=1, exposure_s_effective=.01,
           K=2, sigma_d_e=1.5, capacity_source="adc_top_theory", mu_e_sat=1919.5)
LCG = dict(bl_dn=256, white_level=4095, analog_gain=1, digital_gain=1, exposure_s_effective=.01,
           K=.5, sigma_d_e=4, capacity_source="adc_top_theory", mu_e_sat=7678)


def fig_hcg_lcg(out):
    r = compare_conversion_gain(HCG, LCG, linear_range_e_H=[3, 1900], linear_range_e_L=[20, 7600],
                                same_light_domain=True, switch_e=1800, snr_target=40)["v"]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for key, m, col, lo, hi in (("H", HCG, "blue", 3, 1900), ("L", LCG, "orange", 20, 7600)):
        floor2 = r[key]["floor_e"] ** 2
        mu = np.logspace(-1, np.log10(m["mu_e_sat"]), 300)
        snr = mu / np.sqrt(mu + floor2)
        mu, snr = mu[snr >= .1], snr[snr >= .1]
        name = "HCG" if key == "H" else "LCG"
        ax.loglog(mu, snr, color=C[col], lw=1.4, ls=":")
        sel = (mu >= lo) & (mu <= hi)
        ax.loglog(mu[sel], snr[sel], color=C[col], lw=2.2,
                  label=f"{name}: K = {m['K']:g} DN/e$^-$, floor {r[key]['floor_e']:.2f} e$^-$, "
                        f"sat. {m['mu_e_sat']:g} e$^-$")
    ax.axvline(1800, color=C["grey"], ls="--", lw=1.1)
    ax.text(1800 * .9, .2, "switch\n1800 e$^-$", ha="right", fontsize=9, color=C["grey"])
    ax.axhline(40, color=C["green"], ls="--", lw=1)
    ax.text(.12, 46, "SNR target 40", fontsize=9, color=C["green"])
    ax.set_xlabel("signal $\\mu_e$ [e$^-$]")
    ax.set_ylabel("temporal SNR")
    ax.set_ylim(.1, 200)
    ax.set_title(f"HCG/LCG: combined DR upper bound {r['dr_combined_ideal_db']:.1f} dB "
                 f"({r['combined_status']})", fontsize=10.5)
    ax.legend(loc="upper left")
    ax.text(.99, .03, "model parameters, not a real sensor; solid = declared linear range",
            transform=ax.transAxes, ha="right", fontsize=8.6, color=C["grey"])
    fig.tight_layout()
    tag(ax, "Theory")
    save(fig, out, "fig4-10_hcg_lcg.svg")


# --------------------------------------------------------------------- 4-11
def quantized_variance(mu, sigma):
    """Exact variance of round-half-up(mu + sigma Z) for a Gaussian Z."""
    codes = np.arange(np.floor(mu - 8 * sigma) - 1, np.ceil(mu + 8 * sigma) + 2)
    cdf = np.array([.5 * (1 + erf((c + .5 - mu) / (sigma * sqrt(2)))) for c in codes])
    cdf_lo = np.array([.5 * (1 + erf((c - .5 - mu) / (sigma * sqrt(2)))) for c in codes])
    p = cdf - cdf_lo
    mean = (p * codes).sum()
    return (p * (codes - mean) ** 2).sum()


def fig_quantization_clipping(out):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9))
    phase = np.linspace(0, 1, 201)
    for s, col in ((.1, "red"), (.3, "orange"), (.5, "blue"), (1., "green")):
        v = [quantized_variance(ph, s) for ph in phase]
        a1.plot(phase, v, color=C[col], lw=1.6, label=f"$\\sigma$ = {s:g} DN")
        a1.axhline(s * s + 1 / 12, color=C[col], lw=.9, ls=":")
    a1.set_xlabel("code phase of the mean (fraction of 1 DN)")
    a1.set_ylabel("variance of quantized output [DN$^2$]")
    a1.set_title("(a) dotted: $\\sigma^2+\\Delta^2/12$ (fixed-centre Gaussian, no clipping)\n"
                 "max. error over the phase: 2.4 % at $\\sigma=0.5\\,\\Delta$, "
                 "$<10^{-6}$ DN$^2$ at $\\sigma=\\Delta$", fontsize=9.5)
    a1.legend(loc="center right", fontsize=8.6)
    a1.set_ylim(0, 1.25)
    tag(a1, "Theory")
    s = 2.0
    mom = rectified_normal_moments(s)["v"]
    xx = np.linspace(-8, 8, 400)
    pdf = np.exp(-xx ** 2 / (2 * s * s)) / (s * sqrt(2 * np.pi))
    a2.fill_between(xx[xx >= 0], pdf[xx >= 0], color=FILL["blue"])
    a2.plot(xx, pdf, color=C["grey"], lw=1, ls=":", label="before clipping, mean 0")
    a2.plot(xx[xx >= 0], pdf[xx >= 0], color=C["blue"], lw=1.6, label="kept above 0")
    a2.bar(0, .5, width=.35, color=C["red"], alpha=.85, label="mass piled up at 0 (50 %)")
    a2.axvline(mom["mean_dn"], color=C["red"], ls="--", lw=1)
    a2.set_xlabel("signal after black-level subtraction [DN]")
    a2.set_ylabel("probability density / mass")
    a2.set_title(f"(b) clip at 0, $\\sigma$ = {s:g}: mean {mom['mean_dn']:.2f}, "
                 f"var. {mom['variance_dn2']:.2f} (not {s * s:g})", fontsize=10)
    a2.legend(loc="upper left", fontsize=8.6)
    a2.set_ylim(0, .6)
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig4-11_quantization_clipping.svg")


# --------------------------------------------------------------------- 4-12
def fig_exposure_normalization(out):
    a, b, k = K, 4.0, 4
    v = normalize_exposure(a, b, operation="digital_scale", k=k)["v"]
    x = np.logspace(0, np.log10(4000), 300)
    snr_long = x / np.sqrt(a * x + b)
    snr_short = x / np.sqrt(v["a_prime_dn"] * x + v["b_prime_dn2"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9))
    a1.loglog(x, a * x + b, color=C["blue"], lw=1.8, label=f"long exposure: a = {a}, b = {b:g}")
    a1.loglog(x, v["a_prime_dn"] * x + v["b_prime_dn2"], color=C["orange"], lw=1.8,
              label=f"short $\\times${k}: a' = {v['a_prime_dn']:g}, b' = {v['b_prime_dn2']:g}")
    a1.set_xlabel("normalized signal [DN]")
    a1.set_ylabel("variance [DN$^2$]")
    a1.set_title("(a) $a' = k\\,a$, $b' = k^2 b$ for a fixed gain $k$", fontsize=10)
    a1.legend(loc="upper left", fontsize=8.6)
    tag(a1, "Theory")
    a2.loglog(x, snr_long, color=C["blue"], lw=1.8, label="long exposure")
    a2.loglog(x, snr_short, color=C["orange"], lw=1.8, label=f"short exposure $\\times${k}")
    a2.set_xlabel("normalized signal [DN]")
    a2.set_ylabel("SNR")
    a2.set_title("(b) same brightness, lower SNR after scaling", fontsize=10)
    a2.legend(loc="upper left", fontsize=8.6)
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig4-12_exposure_normalization.svg")


# --------------------------------------------------------------------- 4-13
def fig_raw_synthesis(out):
    fig, ax = concept_axes(10, 4.2)
    box(ax, 2, 26, 17, 11, "clean linear\nsignal $x$ [DN]\n(BL removed)", "grey", 9)
    box(ax, 23, 26, 21, 11, "pixel noise\nPoisson: $K\\cdot$Poi$(x/K)$\n+ Gaussian, var. $b-\\sigma_{row}^2$", "red", 9)
    box(ax, 48, 26, 17, 11, "row noise\n$\\sigma_{row}$ shared\nper row (inside $b$)", "orange", 9)
    box(ax, 72, 31, 26, 8, "S1 linear_float\nuses measured $b$", "blue", 9)
    box(ax, 72, 18, 26, 11, "S3 raw_quantized\nuses pre-quantization $b$;\n+BL, round half up, clip, cast", "purple", 9)
    box(ax, 23, 4, 42, 10, "statistical validation: fixed PCG64 seeds,\nmean / variance tests against theory", "green", 9)
    box(ax, 72, 4, 26, 10, "W_NOISY_REFERENCE if $x$ is\nan average of $N$ frames", "grey", 8.6)
    for p, q in [((19, 31.5), (23, 31.5)), ((44, 31.5), (48, 31.5)), ((65, 33), (72, 35)),
                 ((65, 30), (72, 25)), ((85, 18), (65, 10))]:
        arrow(ax, p, q)
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-13_raw_synthesis.svg")


# --------------------------------------------------------------------- 4-14
def fig_bayer_channels(out):
    fig, ax = concept_axes(10, 3.8)
    col = {"R": "#E57373", "Gr": "#81C784", "Gb": "#4CAF50", "B": "#64B5F6"}
    names = [["R", "Gr"], ["Gb", "B"]]
    cell = 3.6

    def mosaic(x0, y0, shift=0, label=""):
        for i in range(4):
            for j in range(4):
                nm = names[i % 2][(j + shift) % 2]
                ax.add_patch(Rectangle((x0 + j * cell, y0 + (3 - i) * cell), cell, cell, fc=col[nm], ec="white"))
                ax.text(x0 + (j + .5) * cell, y0 + (3.5 - i) * cell, nm, ha="center", va="center", fontsize=8)
        ax.text(x0 + 2 * cell, y0 - 3, label, ha="center", fontsize=9.5)

    mosaic(3, 10, 0, "RGGB mosaic")
    arrow(ax, (19, 17), (25, 17))
    for k, nm in enumerate(("R", "Gr", "Gb", "B")):
        x0 = 27 + k * 10.5
        for i in range(2):
            for j in range(2):
                ax.add_patch(Rectangle((x0 + j * cell, 12 + (1 - i) * cell + 2), cell, cell, fc=col[nm], ec="white"))
        ax.text(x0 + cell, 10, f"{nm} plane\n(H/2 $\\times$ W/2)", ha="center", fontsize=8.6, va="top")
    ax.text(47, 32, "analyse each channel separately: K, offsets and PRNU differ by channel",
            ha="center", fontsize=9.5)
    mosaic(76, 10, 1, "crop by 1 column $\\to$ GRBG")
    ax.plot([72.5, 72.5], [4, 30], color=C["grey"], lw=.8, ls=":")
    tag(ax, "Concept", fig_level=True)
    save(fig, out, "fig4-14_bayer_channels.svg")


# --------------------------------------------------------------------- 4-15
def fig_snr_dr(out):
    met = noise_metrics(K, MU_SAT, ETA, [0, 100, MU_SAT], sigma_d_e=SIGMA_D)["v"]
    floor2 = SIGMA_D ** 2 + (1 / 12) / K ** 2
    mu_p = np.logspace(0, np.log10(MU_SAT / ETA), 300)
    mu_e = ETA * mu_p
    snr = mu_e / np.sqrt(floor2 + mu_e)
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.loglog(mu_p, snr, color=C["blue"], lw=2, label="SNR = $\\eta\\mu_p/\\sqrt{\\sigma_d^2+\\Delta^2/(12K^2)+\\eta\\mu_p}$")
    ax.loglog(mu_p, np.sqrt(mu_p), color=C["grey"], lw=1.2, ls="--", label="ideal sensor $\\sqrt{\\mu_p}$")
    pmin = met["mu_e_min"] / ETA
    psat = MU_SAT / ETA
    ax.axvline(pmin, color=C["green"], ls=":", lw=1.2)
    ax.axvline(psat, color=C["red"], ls=":", lw=1.2)
    ax.text(pmin * 1.1, 30, f"$\\mu_{{p.min}}$ = {pmin:.2f}", fontsize=9, color=C["green"], va="top")
    ax.text(psat * .9, 3, f"$\\mu_{{p.sat}}$ = {psat:,.0f}", fontsize=9, color=C["red"], va="top", ha="right")
    ax.annotate("", (pmin, .3), (psat, .3), arrowprops=dict(arrowstyle="<->", color=C["dark"], lw=1.1))
    ax.text(sqrt(pmin * psat), .34, f"DR = 20 log$_{{10}}$($\\mu_{{p.sat}}/\\mu_{{p.min}}$) = {met['dr_db']:.2f} dB",
            ha="center", fontsize=9.5)
    ax.set_xlabel("photons per pixel $\\mu_p$")
    ax.set_ylabel("SNR")
    ax.set_ylim(.2, 200)
    ax.set_title(f"SNR and dynamic range: K = {K}, $\\eta$ = {ETA}, $\\sigma_d$ = {SIGMA_D:g} e$^-$, "
                 f"$\\mu_{{e.sat}}$ = {MU_SAT:,.0f} e$^-$", fontsize=10)
    ax.legend(loc="upper left")
    fig.tight_layout()
    tag(ax, "Theory")
    save(fig, out, "fig4-15_snr_dr.svg")


FIGURES = [fig_signal_chain, fig_temporal_spatial, fig_frame_difference, fig_noise_vs_signal,
           fig_ptc_fit_range, fig_poisson_gaussian, fig_dark_flat_workflow, fig_row_column_pixel,
           fig_prnu_paths, fig_hcg_lcg, fig_quantization_clipping, fig_exposure_normalization,
           fig_raw_synthesis, fig_bayer_channels, fig_snr_dr]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=DEFAULT_OUT, help="output folder")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for make in FIGURES:
        make(args.out)


if __name__ == "__main__":
    main()
