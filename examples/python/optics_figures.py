"""Figures for chapter 01 Optics.

Every quantitative curve is computed with the ``optics`` package in this
folder, or, where the package has no entry for it (Airy profile, projection
functions, cos^4, filter angle shift), directly from the chapter's numbered
equations. The figures are labelled:

* Theory   - evaluated from the chapter's equations with example parameters
* Concept  - a schematic; geometry is not to scale unless the figure says so

The parameters are example values, not data of any real lens or sensor.
Labels are neutral English shared by the three language versions; the
captions on the pages are localised.

Usage (from examples/python):
    python optics_figures.py               # writes ../../assets/01_Optics/*.svg
    python optics_figures.py --out DIR     # writes elsewhere

Dependencies: requirements-figures.txt (NumPy, Matplotlib). The optics
package itself uses only the Python standard library.
"""
import argparse
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

from optics import calculate  # noqa: E402
from optics.spectrum import integrate_spectrum  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "..", "..", "assets", "01_Optics")

# Colour-blind-safe palette (Okabe-Ito) on a white card.
C = dict(blue="#0072B2", orange="#E69F00", green="#009E73", red="#D55E00",
         purple="#CC79A7", sky="#56B4E9", yellow="#F0E442", grey="#666666", dark="#222222")
FILL = dict(blue="#DCEBF7", orange="#FCEFD6", green="#D9F2EA", red="#F9E1D6",
            purple="#F5E4EE", grey="#EEEEEE", sky="#E3F2FB")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.titlesize": 11.5,
    "axes.labelsize": 11, "legend.fontsize": 9.5, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "svg.fonttype": "path", "svg.hashsalt": "optics-ch01", "axes.grid": True, "grid.alpha": .3,
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.8,
})
J11 = 3.8317059702075123156   # first positive zero of J1


def ok(result):
    if result["invalid"]:
        raise RuntimeError("optics core rejected an example input: %r" % (result["notes"],))
    return result["v"]


def tag(ax, text):
    """Provenance label (Theory / Concept) in the axes corner."""
    ax.text(.98, .98, text, transform=ax.transAxes, zorder=10, fontsize=9.5, color=C["dark"],
            ha="right", va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C["grey"], lw=.8))


def save(fig, out, name):
    path = os.path.join(out, name)
    fig.savefig(path, facecolor="white", metadata={"Date": None, "Creator": None})
    plt.close(fig)
    print("wrote", name)


def concept_axes(w, h, xlim, ylim):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def arrow(ax, a, b, color=C["dark"], lw=1.4, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11, color=color, lw=lw, linestyle=ls))


def lens(ax, x, h, color=C["blue"], w=0.35):
    """A simple biconvex lens outline centred at x with half height h."""
    t = np.linspace(-1, 1, 60)
    ax.fill(np.r_[x + w * (1 - t ** 2), x - w * (1 - t[::-1] ** 2)], np.r_[h * t, h * t[::-1]],
            fc=FILL["sky"], ec=color, lw=1.4)


def bessel(n, x):
    """J_n(x) from Bessel's integral; the periodic trapezoid rule converges geometrically."""
    tau = np.arange(512) * (2 * np.pi / 512)
    x = np.asarray(x, dtype=float)
    return np.cos(n * tau[None, :] - x[..., None] * np.sin(tau[None, :])).mean(axis=-1)


# --------------------------------------------------------------------------- 01.1
def fig_thick_lens(out):
    fig, ax = concept_axes(6.4, 2.9, (-6.2, 6.2), (-2.3, 2.9))
    ax.plot([-6, 6], [0, 0], color=C["grey"], lw=.9, ls=(0, (6, 3)))
    for x in (-0.9, 0.5):
        lens(ax, x, 1.9, w=0.25)
    H, Hp, F, Fp = -1.2, 0.8, -4.2, 3.8
    for x, name, c in ((H, "H", C["red"]), (Hp, "H'", C["red"])):
        ax.plot([x, x], [-2.0, 2.0], color=c, lw=1.4, ls=(0, (4, 2)))
        ax.text(x, 2.15, name, ha="center", color=c, fontsize=11)
    for x, name in ((F, "F"), (Fp, "F'")):
        ax.plot(x, 0, "o", color=C["dark"], ms=4)
        ax.text(x, -0.35, name, ha="center", fontsize=11)
    # an incoming ray parallel to the axis refracts at H' and passes through F'
    ax.plot([-6, Hp], [1.2, 1.2], color=C["orange"], lw=1.6)
    ax.plot([Hp, 5.8], [1.2, 1.2 - (5.8 - Hp) * 1.2 / (Fp - Hp)], color=C["orange"], lw=1.6)
    arrow(ax, (Hp, -1.55), (Fp, -1.55), color=C["dark"])
    arrow(ax, (Fp, -1.55), (Hp, -1.55), color=C["dark"])
    ax.text((Hp + Fp) / 2, -1.95, "f' (from H')", ha="center", fontsize=10)
    ax.text(-6.0, 2.55, "Principal planes H, H' (optics). Not the camera-model principal point (c_x, c_y).",
            fontsize=9.5, color=C["dark"])
    ax.text(5.9, -2.25, "Concept - not to scale", ha="right", fontsize=9, color=C["grey"])
    save(fig, out, "fig1-1_thick_lens.svg")


def pupil_layout():
    """Paraxial two-group thin-lens model used for Figure 1-2 (example values, arbitrary length unit).

    Front group (focal length F1) at z = -D, aperture stop at z = 0, rear group (F2) at z = +D.
    The entrance and exit pupils are the images of the stop through the front and the rear group.
    Rays are traced with the thin-lens refraction u' = u - y/f, so every ray from the same object
    point meets the others at the same paraxial image point. Returns all drawn coordinates, so the
    geometry can be checked independently.
    """
    D, F1, F2, A = 1.6, 3.75, 4.25, 0.55          # group positions, focal lengths, stop semi-diameter
    zo, ho = -6.0, 1.0                            # object plane and off-axis object height

    def image(s_o, f):                            # thin lens: distance of the image of a point at s_o
        return 1.0 / (1.0 / f - 1.0 / s_o)

    s_ep = image(D, F1)                           # < 0: virtual image of the stop, on the stop side
    s_xp = image(D, F2)
    pupils = dict(ep=(-D - s_ep, A * (-s_ep / D)), xp=(D + s_xp, A * (-s_xp / D)))
    s1 = image(-D - zo, F1)                       # object -> intermediate image -> final image
    zi = D + image(D - (-D + s1), F2)

    def trace(y0, u0):
        """Real path from the object plane to the image plane; returns [(z, y)] at each plane."""
        y1 = y0 + u0 * (-D - zo)
        u1 = u0 - y1 / F1
        ys = y1 + u1 * D
        y2 = ys + u1 * D
        u2 = u1 - y2 / F2
        return [(zo, y0), (-D, y1), (0.0, ys), (D, y2), (zi, y2 + u2 * (zi - D))], (u0, u2)

    def aim(y0, target):                          # launch slope that reaches height `target` at the stop
        a0 = trace(y0, 0.0)[0][2][1]
        a1 = trace(y0, 1.0)[0][2][1]
        return (target - a0) / (a1 - a0)

    rays = {}
    for name, y0, t in (("chief", ho, 0.0), ("upper_rim", ho, A), ("lower_rim", ho, -A), ("axial_marginal", 0.0, A)):
        pts, slopes = trace(y0, aim(y0, t))
        rays[name] = dict(points=pts, slopes=slopes)
    # construction lines (not light paths): the object-space segment of the chief ray extended to
    # the entrance-pupil plane, and its image-space segment extended back to the exit-pupil plane
    c = rays["chief"]
    (z0, y0), (z1, y1) = c["points"][0], c["points"][1]
    (z3, y3), (z4, y4) = c["points"][3], c["points"][4]
    zep, zxp = pupils["ep"][0], pupils["xp"][0]
    ext = dict(object_side=[(z1, y1), (zep, y0 + c["slopes"][0] * (zep - z0))],
               image_side=[(z3, y3), (zxp, y3 + c["slopes"][1] * (zxp - z3))])
    return dict(D=D, F1=F1, F2=F2, A=A, zo=zo, ho=ho, zi=zi, pupils=pupils, rays=rays, extensions=ext)


def fig_pupils(out):
    g = pupil_layout()
    D, A = g["D"], g["A"]
    fig, ax = concept_axes(6.6, 4.3, (-6.5, 6.5), (-3.95, 2.6))
    ax.plot([-6.3, 6.3], [0, 0], color=C["grey"], lw=.9, ls=(0, (6, 3)))
    for z, name in ((-D, "front group"), (D, "rear group")):
        lens(ax, z, 1.75, w=0.22)
        ax.text(z, 1.95, name, ha="center", fontsize=9)
    ax.plot([0, 0], [A, 1.75], color=C["dark"], lw=3)
    ax.plot([0, 0], [-1.75, -A], color=C["dark"], lw=3)
    ax.text(0, 2.2, "aperture stop", ha="center", fontsize=9.5)
    for key, c, label, ha, dx in (("ep", C["blue"], "EP: image of the stop\nthrough the front group", "left", 0.12),
                                  ("xp", C["green"], "XP: image of the stop\nthrough the rear group", "right", -0.12)):
        z, r = g["pupils"][key]
        ax.plot([z, z], [-r, r], color=c, lw=2.4, ls=(0, (2, 1.5)))
        ax.plot(z, 0, "o", color=c, ms=4.5, zorder=6)
        ax.text(z + dx, -1.9, label, ha=ha, va="top", fontsize=8.5, color=c)
    # construction lines first (dashed), then the real rays (solid)
    for seg in g["extensions"].values():
        ax.plot([p[0] for p in seg], [p[1] for p in seg], color=C["red"], lw=1.1, ls=(0, (4, 2.5)))
    for name, col, lw in (("axial_marginal", C["sky"], 1.3), ("upper_rim", C["purple"], 1.3),
                          ("lower_rim", C["purple"], 1.3), ("chief", C["red"], 1.9)):
        pts = g["rays"][name]["points"]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=lw)
    zo, ho, zi = g["zo"], g["ho"], g["zi"]
    yi = g["rays"]["chief"]["points"][-1][1]
    arrow(ax, (zo, 0), (zo, ho), color=C["dark"], lw=1.6)
    arrow(ax, (zi, 0), (zi, yi), color=C["dark"], lw=1.6)
    ax.text(zo, ho + 0.15, "object", ha="center", fontsize=9.5)
    ax.text(zi, yi - 0.2, "image", ha="center", va="top", fontsize=9.5)
    ax.text(-6.3, -2.62, "Red: chief ray, through the stop centre. Red dashed: its object-side and image-side segments\n"
            "extended; they pass through the EP and XP centres (construction lines, not light paths).\n"
            "Purple: rim rays of the same object point. Light blue: marginal ray of the axial object point.",
            fontsize=8.2, va="top", color=C["dark"])
    ax.text(6.4, -3.88, "Theory - paraxial two-group thin-lens model (not a real lens design); nodal points not shown",
            ha="right", fontsize=8.2, color=C["grey"])
    save(fig, out, "fig1-2_stop_and_pupils.svg")


def fig_image_distance(out):
    f = 4.0
    so = np.geomspace(8.0, 1e5, 160)
    si = [ok(calculate("geometry", {"f_mm": f, "width_mm": 4, "height_mm": 3, "s_o_mm": float(s)}))["s_i_mm"]
          for s in so]
    one_m = ok(calculate("geometry", {"f_mm": f, "width_mm": 4, "height_mm": 3, "s_o_mm": 1000}))
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.semilogx(so, np.array(si) - f, color=C["blue"], label="focus extension s_i - f")
    ax.set_yscale("log")
    ax.axvline(1000, color=C["grey"], ls="--", lw=1)
    ax.plot(1000, one_m["focus_extension_mm"], "o", color=C["red"])
    ax.annotate("s_o = 1 m: %.2f um" % (one_m["focus_extension_mm"] * 1000), (1000, one_m["focus_extension_mm"]),
                xytext=(1800, 0.3), arrowprops=dict(arrowstyle="->", color=C["dark"]), fontsize=10)
    ax.set_xlabel("object distance s_o [mm] (from front principal plane)")
    ax.set_ylabel("s_i - f [mm]")
    ax.set_title("Thin lens, f = 4 mm: image distance beyond f")
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-3_focus_extension.svg")


def fig_fov(out):
    fs = np.linspace(1.0, 12.0, 111)
    rows = [ok(calculate("geometry", {"f_mm": float(f), "width_mm": 4, "height_mm": 3})) for f in fs]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 7.0))
    for key, name, c in (("hfov_deg", "horizontal", C["blue"]), ("vfov_deg", "vertical", C["orange"]),
                         ("dfov_deg", "diagonal", C["green"])):
        a1.plot(fs, [r[key] for r in rows], color=c, label=name)
    a1.set_xlabel("focal length f [mm]")
    a1.set_ylabel("FOV [deg]")
    a1.set_title("(a) Rectilinear FOV, 4 x 3 mm active area, focus at infinity")
    a1.legend(loc="center right")
    tag(a1, "Theory")
    th = np.linspace(0, 179.0, 600)
    t = np.radians(th)
    curves = [("rectilinear  f tan(theta)", np.where(th < 89.0, np.tan(np.minimum(t, np.radians(89.0))), np.nan), C["dark"]),
              ("equidistant  f theta", t, C["blue"]),
              ("equisolid  2f sin(theta/2)", 2 * np.sin(t / 2), C["green"]),
              ("stereographic  2f tan(theta/2)", 2 * np.tan(t / 2), C["orange"]),
              ("orthographic  f sin(theta)", np.where(th <= 90.0, np.sin(t), np.nan), C["purple"])]
    for name, r, c in curves:
        a2.plot(th, r, color=c, label=name)
    a2.set_ylim(0, 4.2)
    a2.set_xlim(0, 180)
    a2.set_xlabel("field angle theta [deg] (half angle)")
    a2.set_ylabel("image height r / f")
    a2.set_title("(b) Projection functions (f = 1)")
    a2.legend(loc="upper left", fontsize=9)
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-4_fov_and_projections.svg")


# --------------------------------------------------------------------------- 01.3
def fig_f_vs_t(out):
    fig, ax = concept_axes(6.4, 3.1, (0, 12.8), (0, 6.2))

    def box(x, y, w, h, title, lines, color, fill):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", fc=fill, ec=color, lw=1.4))
        ax.text(x + w / 2, y + h - 0.45, title, ha="center", va="top", fontsize=11, fontweight="bold", color=color)
        for i, s in enumerate(lines):
            ax.text(x + 0.25, y + h - 1.25 - 0.62 * i, s, va="top", fontsize=10)

    box(0.3, 0.5, 5.9, 5.2, "Geometric: F-number", ["N = f / D_EP", "N_w = N (1 + |m| / m_p)",
                                                     "sets: depth of field,", "diffraction (N_w),",
                                                     "depth of focus"], C["blue"], FILL["blue"])
    box(6.6, 0.5, 5.9, 5.2, "Radiometric: T-stop", ["T = N / sqrt(tau)", "tau: lens transmittance",
                                                     "sets: image irradiance", "(exposure) only",
                                                     "same T => same irradiance*"], C["orange"], FILL["orange"])
    ax.text(12.5, 0.15, "*under the five conditions of 01.3.   Concept", ha="right", fontsize=9, color=C["grey"])
    save(fig, out, "fig1-5_f_number_vs_t_stop.svg")


# --------------------------------------------------------------------------- 01.4
def fig_coc(out):
    fig, ax = concept_axes(6.4, 2.9, (-6.4, 6.4), (-2.2, 2.6))
    ax.plot([-6.2, 6.2], [0, 0], color=C["grey"], lw=.9, ls=(0, (6, 3)))
    lens(ax, -1.5, 1.6, w=0.25)
    sensor = 3.2
    ax.plot([sensor, sensor], [-1.9, 1.9], color=C["dark"], lw=2.4)
    ax.text(sensor, 2.1, "sensor", ha="center", fontsize=10)
    # three image points: in focus (on sensor), near object (behind sensor), far object (in front)
    for xi, c, name in ((sensor, C["green"], "focused object"), (4.9, C["red"], "nearer object"),
                        (1.9, C["blue"], "farther object")):
        for y0 in (1.5, -1.5):
            ax.plot([-1.5, xi], [y0, 0], color=c, lw=1.2)
            if xi < sensor:
                ax.plot([xi, sensor], [0, -y0 * (sensor - xi) / (xi + 1.5)], color=c, lw=1.2, ls=(0, (3, 2)))
        ax.plot(xi, 0, "o", color=c, ms=4)
    blur_near = 1.5 * (4.9 - sensor) / (4.9 + 1.5)
    blur_far = 1.5 * (sensor - 1.9) / (1.9 + 1.5)
    ax.plot([sensor + 0.12] * 2, [-blur_near, blur_near], color=C["red"], lw=4, solid_capstyle="butt")
    ax.plot([sensor - 0.12] * 2, [-blur_far, blur_far], color=C["blue"], lw=4, solid_capstyle="butt")
    ax.text(sensor + 0.35, -1.25, "blur diameters b\non the sensor\n(compare with c)", fontsize=9.5)
    ax.text(-6.2, 1.9, "green: focused object\nred: nearer object\nblue: farther object", fontsize=9.5)
    ax.text(6.3, -2.15, "Concept - not to scale", ha="right", fontsize=9, color=C["grey"])
    save(fig, out, "fig1-6_circle_of_confusion.svg")


def fig_dof(out):
    f, N, c = 4.0, 2.0, 3.0
    ref = ok(calculate("depth_of_field", {"f_mm": f, "N": N, "coc_um": c, "s_mm": 1000}))
    H = ref["H_mm"]
    s = np.geomspace(50, 6000, 300)
    rows = [ok(calculate("depth_of_field", {"f_mm": f, "N": N, "coc_um": c, "s_mm": float(x)})) for x in s]
    near = np.array([r["near_mm"] for r in rows])
    far = np.array([np.nan if r["far_infinite"] else r["far_mm"] for r in rows])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 7.0))
    a1.loglog(s, near, color=C["blue"], label="near limit")
    a1.loglog(s, far, color=C["red"], label="far limit (finite)")
    a1.loglog(s, s, color=C["grey"], lw=1, ls=":", label="focus distance s")
    a1.axvline(H, color=C["dark"], ls="--", lw=1)
    a1.text(H * 1.05, 120, "H = %.0f mm\nfar limit = infinity\nfor s >= H" % H, fontsize=9.5)
    a1.set_xlabel("focus distance s [mm]")
    a1.set_ylabel("limit distance [mm]")
    a1.set_title("(a) Exact limits, f = 4 mm, N = 2, c = 3 um")
    a1.legend(loc="upper left")
    tag(a1, "Theory")
    # approximation ratio (1.14): only shown where the exact DoF is finite
    fin = ~np.isnan(far)
    exact = np.array([r["dof_mm"] for r, keep in zip(rows, fin) if keep])
    approx = 2 * N * (c / 1000) * s[fin] ** 2 / f ** 2
    a2.semilogx(s[fin], approx / exact, color=C["purple"], label="approximation / exact")
    a2.axhspan(0.99, 1.0101, color=FILL["green"], label="within about 1 %")
    a2.set_ylim(0.0, 1.2)
    a2.set_xlabel("focus distance s [mm]")
    a2.set_ylabel("ratio")
    a2.set_title("(b) DoF ~ 2Ncs^2/f^2 needs small f/s and small h")
    a2.legend(loc="upper left")
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-7_depth_of_field.svg")


# --------------------------------------------------------------------------- 01.5
def fig_airy(out):
    lam, nw, pitch = 550.0, 2.0, 1.0
    v = ok(calculate("diffraction_mtf", {"lambda_nm": lam, "N_w": nw, "pitch_um": pitch, "nu_cy_mm": [0]}))
    L = lam * nw / 1000.0                      # lambda N_w in um
    alpha = math.pi / L
    r = np.linspace(0, 3.2, 641)
    x = alpha * r
    amp = np.where(x > 0, 2 * bessel(1, x) / np.where(x > 0, x, 1), 1.0)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 7.6))
    a1.plot(r, amp ** 2, color=C["blue"], label="peak-normalised intensity I/I0")
    a1.plot(r, amp, color=C["orange"], ls="--", label="normalised amplitude 2J1(v)/v")
    a1.axhline(0, color=C["grey"], lw=.8)
    a1.axvline(v["airy_r1_um"], color=C["red"], lw=1, ls=":")
    a1.text(v["airy_r1_um"] + 0.04, 0.32, "first dark ring\nr1 = %.3f um" % v["airy_r1_um"], fontsize=9.5)
    a1.annotate("", (v["fwhm_um"] / 2, 0.5), (0.0, 0.5), arrowprops=dict(arrowstyle="<->", color=C["green"]))
    a1.text(v["fwhm_um"] / 2 + 0.05, 0.47, "FWHM / 2", color=C["green"], fontsize=9.5)
    a1.set_xlim(0, 3.2)
    a1.set_xlabel("radius r [um]")
    a1.set_ylabel("relative value")
    a1.set_title("(a) Airy pattern, 550 nm, N_w = 2 (monochromatic, ideal)")
    a1.legend(loc="upper right", bbox_to_anchor=(1.0, 0.88))
    tag(a1, "Theory")
    g = np.linspace(-3.0, 3.0, 241)
    X, Y = np.meshgrid(g, g)
    R = alpha * np.hypot(X, Y)
    I = np.where(R > 0, (2 * bessel(1, R) / np.where(R > 0, R, 1)) ** 2, 1.0)
    a2.imshow(np.log10(np.maximum(I, 1e-4)), extent=(-3, 3, -3, 3), origin="lower", cmap="Greys_r",
              vmin=-4, vmax=0, interpolation="nearest")
    for k in np.arange(-3.0, 3.01, pitch):
        a2.axvline(k, color=C["sky"], lw=.8)
        a2.axhline(k, color=C["sky"], lw=.8)
    a2.add_patch(Circle((0, 0), v["airy_r1_um"], fill=False, ec=C["red"], lw=1.2, ls="--"))
    a2.set_aspect("equal")
    a2.grid(False)
    a2.set_xlabel("x [um]")
    a2.set_ylabel("y [um]")
    a2.set_title("(b) log10(I/I0) with a 1.0 um grid (scale only)")
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-8_airy_pattern.svg")


# --------------------------------------------------------------------------- 01.6
def psf_lsf_esf_data(lam=550.0, nw=2.0, nodes=2001):
    """Data of Figure 1-9 for an ideal circular pupil (example values).

    The LSF and ESF are obtained by numerical integration (trapezoid rule, `nodes` equally spaced
    frequencies on [0, cutoff]) of the diffraction MTF returned by the optics package; the MTF is
    zero beyond the cutoff, so no truncated PSF window is involved. Units: x in um; the LSF is the
    un-normalised line spread function in 1/um (its integral over x is OTF(0) = 1); the ESF is
    dimensionless and rises from 0 to 1. The PSF cut is the Airy pattern divided by its peak.
    """
    L = lam * nw / 1000.0                                    # lambda * N_w in um
    nu = np.linspace(0, 1e6 / (lam * nw), nodes)             # cy/mm on [0, cutoff]
    mtf = np.array(ok(calculate("diffraction_mtf", {"lambda_nm": lam, "N_w": nw, "pitch_um": 1.0,
                                                     "nu_cy_mm": [float(q) for q in nu]}))["mtf_diff"])
    xs = np.linspace(-4, 4, 401)                             # um
    w = np.full(nu.size, nu[1] - nu[0])
    w[0] = w[-1] = w[0] / 2                                  # trapezoid weights
    k = 2 * np.pi * nu[None, :] * (xs[:, None] / 1000.0)
    # l(x) = 2 * int_0^nuc MTF(nu) cos(2 pi nu x) dnu   [1/mm] -> divided by 1000 -> [1/um]
    lsf = 2 * (mtf[None, :] * np.cos(k) * w[None, :]).sum(axis=1) / 1000.0
    # ESF(x) = 1/2 + int_0^nuc MTF(nu) sin(2 pi nu x) / (pi nu) dnu  (limit 2x at nu = 0, x in mm)
    sinc_term = np.where(nu[None, :] > 0, np.sin(k) / (2 * np.pi * np.where(nu > 0, nu, 1)[None, :]), xs[:, None] / 1000.0)
    esf = 0.5 + 2 * (mtf[None, :] * sinc_term * w[None, :]).sum(axis=1)
    x = math.pi / L * np.abs(xs)
    psf_rel = np.where(x > 0, (2 * bessel(1, x) / np.where(x > 0, x, 1)) ** 2, 1.0)
    return dict(lam=lam, nw=nw, nodes=nodes, xs=xs, psf_rel=psf_rel, lsf=lsf, esf=esf)


def fig_psf_lsf_esf(out):
    d = psf_lsf_esf_data()
    xs, lsf, esf = d["xs"], d["lsf"], d["esf"]
    i0 = int(np.argmin(np.abs(xs)))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 6.2), sharex=True)
    a1.plot(xs, d["psf_rel"], color=C["blue"], label="PSF cut h(x, 0) / h(0, 0)")
    a1.plot(xs, lsf / lsf[i0], color=C["orange"], label="LSF l(x) / l(0)")
    a1.set_ylabel("peak-normalised")
    a1.set_ylim(-0.05, 1.3)
    a1.set_title("(a) Shapes: PSF and LSF, each divided by its own peak", fontsize=10.5)
    a1.legend(loc="upper left", fontsize=9)
    tag(a1, "Theory")
    a2.plot(xs, esf, color=C["green"], label="ESF, 0 to 1 (left axis)")
    a2.set_ylabel("ESF (dimensionless)")
    a2.set_ylim(-0.05, 1.1)
    a2.set_xlabel("x [um]")
    b2 = a2.twinx()
    b2.plot(xs, lsf, color=C["orange"], label="LSF l(x), 1/um (right)")
    step = xs[1] - xs[0]
    deriv = (esf[2:] - esf[:-2]) / (2 * step)
    b2.plot(xs[1:-1][::12], deriv[::12], "o", ms=3.5, color=C["dark"], label="dESF/dx, numerical (right)")
    b2.set_ylabel("LSF [1/um]")
    b2.set_ylim(-0.05 * lsf[i0] / 1.05, lsf[i0] * 1.1 / 1.05)
    b2.grid(False)
    b2.spines["right"].set_visible(True)
    h1, l1 = a2.get_legend_handles_labels()
    h2, l2 = b2.get_legend_handles_labels()
    b2.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8, framealpha=1)
    a2.set_title("(b) ESF and its derivative, which equals the un-normalised LSF", fontsize=10.5)
    fig.suptitle("550 nm, N_w = 2, ideal lens\nLSF and ESF: trapezoid integration of the MTF, 2001 nodes (numerical)",
                 fontsize=10)
    fig.tight_layout()
    save(fig, out, "fig1-9_psf_lsf_esf.svg")


def fig_mtf(out):
    lam, pitch = 550.0, 1.0
    nu = [float(q) for q in np.linspace(0, 1100, 441)]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    styles = {2.0: C["blue"], 2.8: C["orange"], 4.0: C["green"]}
    for nw, c in styles.items():
        v = ok(calculate("diffraction_mtf", {"lambda_nm": lam, "N_w": nw, "pitch_um": pitch, "nu_cy_mm": nu}))
        ax.plot(nu, v["mtf_diff"], color=c, label="diffraction, N_w = %.1f (cutoff %.0f)" % (nw, v["cutoff_cy_mm"]))
        if nw == 2.0:
            ax.plot(nu, v["mtf_pix"], color=C["grey"], ls="--", label="pixel aperture, a = 1.0 um")
            ax.plot(nu, v["mtf_product"], color=C["red"], ls=":", lw=2.2, label="product, N_w = 2.0")
            ax.axvline(v["nyquist_cy_mm"], color=C["dark"], lw=1)
            ax.text(v["nyquist_cy_mm"] + 8, 0.92, "Nyquist\n500 cy/mm", fontsize=9.5)
    ax.set_xlim(0, 1100)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("spatial frequency [cy/mm]")
    ax.set_ylabel("MTF")
    ax.set_title("Monochromatic 550 nm, on axis, best focus")
    ax.legend(loc="upper right", fontsize=9, bbox_to_anchor=(1.0, 0.85))
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-10_mtf.svg")


# --------------------------------------------------------------------------- 01.7
def fig_alias(out):
    v = ok(calculate("diffraction_mtf", {"lambda_nm": 550, "N_w": 2, "pitch_um": 1.0, "nu_cy_mm": [700]}))
    fa = v["alias_cy_mm"][0]
    x = np.linspace(0, 10, 1001)                   # um
    xs = np.arange(0, 11)                          # sample centres, pitch 1 um
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(x, np.cos(2 * np.pi * 0.7 * x), color=C["blue"], label="700 cy/mm (above Nyquist)")
    ax.plot(x, np.cos(2 * np.pi * fa / 1000 * x), color=C["orange"], ls="--", label="%.0f cy/mm (alias)" % fa)
    ax.plot(xs, np.cos(2 * np.pi * 0.7 * xs), "o", color=C["red"], ms=6, label="samples, pitch 1.0 um")
    ax.set_xlabel("x [um]")
    ax.set_ylabel("amplitude")
    ax.set_ylim(-1.3, 1.9)
    ax.set_title("Point samples cannot tell 700 from 300 cy/mm (1-D)")
    ax.legend(loc="upper left", ncol=2, fontsize=9)
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-11_aliasing.svg")


def fig_q(out):
    lam, nw = 550.0, 2.8
    pitches = np.linspace(0.4, 4.0, 181)
    rows = [ok(calculate("diffraction_mtf", {"lambda_nm": lam, "N_w": nw, "pitch_um": float(p), "nu_cy_mm": [0]}))
            for p in pitches]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 8.4), gridspec_kw=dict(height_ratios=[1, 1.15]))
    a1.plot(pitches, [r["mtf_at_nyquist"]["diff"] for r in rows], color=C["blue"], label="diffraction MTF at Nyquist")
    a1.plot(pitches, [r["mtf_at_nyquist"]["pix"] for r in rows], color=C["grey"], ls="--", label="pixel MTF at Nyquist (2/pi)")
    a1.plot(pitches, [r["mtf_at_nyquist"]["product"] for r in rows], color=C["red"], label="product")
    p2 = lam * nw / 2000.0
    a1.axvline(p2, color=C["dark"], lw=1)
    a1.text(p2 + 0.05, 0.85, "Q = 2\np = %.2f um" % p2, fontsize=9.5)
    a1.set_xlabel("pixel pitch p [um]  (Q = lambda N_w / p)")
    a1.set_ylabel("MTF at Nyquist")
    a1.set_ylim(0, 1)
    a1.set_title("(a) 550 nm, N_w = 2.8, full-width square pixel aperture")
    a1.legend(loc="lower right", fontsize=9)
    tag(a1, "Theory")
    p = 1.0
    nyq = 500.0 / p
    zones = [("mono square: |nu_x|, |nu_y| <= 1/(2p)", [(-nyq, -nyq), (nyq, -nyq), (nyq, nyq), (-nyq, nyq)], C["blue"], "-"),
             ("Bayer G quincunx: |nu_x +- nu_y| <= 1/(2p)", [(0, -nyq), (nyq, 0), (0, nyq), (-nyq, 0)], C["green"], "--"),
             ("Bayer R/B: |nu_x|, |nu_y| <= 1/(4p)", [(-nyq / 2, -nyq / 2), (nyq / 2, -nyq / 2), (nyq / 2, nyq / 2), (-nyq / 2, nyq / 2)],
              C["purple"], ":")]
    for name, pts, c, ls in zones:
        a2.add_patch(Polygon(pts, closed=True, fill=False, ec=c, lw=2, ls=ls, label=name))
    a2.add_patch(Circle((0, 0), nyq, fill=True, fc=FILL["orange"], ec=C["orange"], lw=1.5, zorder=0,
                        label="optical passband at Q = 2 (radius = cutoff)"))
    a2.set_xlim(-620, 620)
    a2.set_ylim(-620, 620)
    a2.set_aspect("equal")
    a2.set_xlabel("nu_x [cy/mm]")
    a2.set_ylabel("nu_y [cy/mm]")
    a2.set_title("(b) First Nyquist zones, p = 1 um (ideal point sampling)")
    a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=9, ncol=1)
    fig.tight_layout()
    save(fig, out, "fig1-12_q_and_nyquist_zones.svg")


# --------------------------------------------------------------------------- 01.8
def fig_chromatic(out):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 3.0))
    for ax in (a1, a2):
        ax.set_xlim(-3.2, 3.6)
        ax.set_ylim(-2.2, 2.4)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.plot([-3.1, 3.5], [0, 0], color=C["grey"], lw=.8, ls=(0, (6, 3)))
        lens(ax, -1.8, 1.6, w=0.22)
    for xf, c in ((1.4, C["blue"]), (2.0, C["green"]), (2.6, C["red"])):
        for y0 in (1.3, -1.3):
            a1.plot([-1.8, xf], [y0, 0], color=c, lw=1.2)
    a1.set_title("Axial (longitudinal) colour:\nfoci shift along the axis", fontsize=10)
    for yi, c in ((0.85, C["blue"]), (1.05, C["green"]), (1.25, C["red"])):
        a2.plot([-3.0, -1.8, 2.6], [-0.9, -0.35, yi], color=c, lw=1.2)
    a2.plot([2.6, 2.6], [-1.8, 1.8], color=C["dark"], lw=2)
    a2.set_title("Lateral colour:\nmagnification differs by colour", fontsize=10)
    a2.text(3.5, -2.15, "Concept - not to scale", ha="right", fontsize=8.5, color=C["grey"])
    fig.tight_layout()
    save(fig, out, "fig1-13_chromatic_aberration.svg")


def fig_field_curvature(out):
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    h = np.linspace(0, 1, 101)
    ax.plot(-0.6 * h ** 2, h, color=C["blue"], label="tangential focal surface")
    ax.plot(-0.25 * h ** 2, h, color=C["orange"], label="sagittal focal surface")
    ax.axvline(0, color=C["dark"], lw=2, label="flat sensor")
    ax.set_xlabel("focus position along the axis (arbitrary units)")
    ax.set_ylabel("normalised image height")
    ax.set_xticks([])
    ax.set_title("Field curvature and astigmatism (shape only)")
    ax.legend(loc="lower left", fontsize=9)
    tag(ax, "Concept - not to scale")
    fig.tight_layout()
    save(fig, out, "fig1-14_field_curvature_astigmatism.svg")


# --------------------------------------------------------------------------- 01.9
def fig_distortion_grids(out):
    cases = [("barrel, k1 = -0.1", {"k1": -0.1}), ("pincushion, k1 = +0.1", {"k1": 0.1}),
             ("moustache, k1 = -0.3, k2 = +0.3", {"k1": -0.3, "k2": 0.3})]
    fig, axs = plt.subplots(1, 3, figsize=(6.4, 2.6))
    for ax, (name, k) in zip(axs, cases):
        g = ok(calculate("distortion_grid", dict(model="brown5", r_max=1.0, **k)))["grid"]
        ax.add_collection(LineCollection([[tuple(a), tuple(b)] for a, b in g], colors=C["blue"], linewidths=.8))
        ax.add_patch(Circle((0, 0), 1.0, fill=False, ec=C["grey"], lw=.8, ls=":"))
        ax.set_xlim(-1.25, 1.25)
        ax.set_ylim(-1.25, 1.25)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(name, fontsize=9)
    fig.text(0.99, 0.02, "Theory - forward Brown model, r_max = 1 (dotted)", ha="right", fontsize=8.5, color=C["grey"])
    fig.tight_layout()
    save(fig, out, "fig1-15_distortion_grids.svg")


def fig_distortion_curve(out):
    bad = calculate("distortion_curve", {"model": "brown5", "k1": -0.4, "r_max": 1.2})
    limit = bad["diag"]["r_u_monotonic_limit"]
    good = ok(calculate("distortion_curve", {"model": "brown5", "k1": -0.4, "r_max": 0.9}))
    r = np.linspace(0, 1.2, 241)
    rd = r * (1 - 0.4 * r ** 2)                  # equation (1.26), radial part
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 6.8))
    a1.plot(r, rd, color=C["blue"], label="r_d = r_u (1 + k1 r_u^2), k1 = -0.4")
    a1.plot(r, r, color=C["grey"], ls=":", label="no distortion")
    a1.axvline(limit, color=C["red"], lw=1)
    a1.text(limit + 0.02, 0.15, "monotonic limit\nr_u = %.6f" % limit, fontsize=9.5, color=C["red"])
    a1.set_xlabel("undistorted radius r_u (normalised)")
    a1.set_ylabel("distorted radius r_d")
    a1.set_title("(a) Radial map folds back beyond the limit")
    a1.legend(loc="upper left", fontsize=9)
    tag(a1, "Theory")
    pct = [np.nan if x is None else x for x in good["distortion_pct"]]
    a2.plot(good["r_u"], pct, color=C["orange"])
    a2.set_xlabel("undistorted radius r_u (normalised), r_max = 0.9")
    a2.set_ylabel("distortion [%]")
    a2.set_title("(b) D% = 100 (r_d - r_u) / r_u (undefined at r_u = 0)")
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-16_distortion_curve.svg")


def fig_perspective(out):
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    f = 1.0
    for deg in (0, 20, 40, 55):
        t = math.radians(deg)
        x = f * math.tan(t)
        ratio = 1 / math.cos(t)                  # radial / tangential magnification in r = f tan(theta)
        ax.add_patch(Ellipse((x, 0), 0.2 * ratio, 0.2, fc=FILL["blue"], ec=C["blue"], lw=1.4))
        ax.text(x, -0.32, "%d deg\n%.2f : 1" % (deg, ratio), ha="center", va="top", fontsize=9.5)
    ax.set_xlim(-0.3, 1.75)
    ax.set_ylim(-0.75, 0.35)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Equal small spheres in an ideal rectilinear image (no lens distortion)", fontsize=10)
    ax.text(1.75, -0.74, "Theory - stretch ratio 1/cos(theta)", ha="right", fontsize=8.5, color=C["grey"])
    fig.tight_layout()
    save(fig, out, "fig1-17_perspective_vs_distortion.svg")


# --------------------------------------------------------------------------- 01.10
def lens_area(r1, r2, d):
    """Area of intersection of two circles (frozen OPT-M12-03 formula)."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a1 = r1 * r1 * math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1))
    a2 = r2 * r2 * math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
    return a1 + a2 - 0.5 * math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))


def fig_relative_illumination(out):
    th = np.linspace(0, 40, 161)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 6.6))
    a1.plot(th, 100 * np.cos(np.radians(th)) ** 4, color=C["blue"], label="cos^4(theta') reference")
    a1.plot(30, 56.25, "o", color=C["red"])
    a1.annotate("30 deg: 56.25 %", (30, 56.25), xytext=(10, 45), arrowprops=dict(arrowstyle="->"), fontsize=10)
    a1.set_xlabel("image-side chief ray angle theta' [deg]")
    a1.set_ylabel("RI_0 [%]")
    a1.set_title("(a) Ideal cos^4 reference (stated assumptions, not a limit)")
    a1.legend(loc="lower left")
    tag(a1, "Theory")
    d = np.linspace(0, 1.8, 181)
    frac = [lens_area(1.0, 0.8, x) / math.pi for x in d]
    a2.plot(d, frac, color=C["orange"], label="pupil r = 1, clipping aperture r = 0.8")
    a2.plot(0.6, lens_area(1.0, 0.8, 0.6) / math.pi, "o", color=C["red"])
    a2.annotate("offset 0.6: %.4f" % (lens_area(1.0, 0.8, 0.6) / math.pi), (0.6, lens_area(1.0, 0.8, 0.6) / math.pi),
                xytext=(0.95, 0.5), arrowprops=dict(arrowstyle="->"), fontsize=10)
    a2.set_xlabel("beam offset at the clipping aperture (normalised)")
    a2.set_ylabel("transmitted fraction")
    a2.set_title("(b) Mechanical vignetting, two-circle overlap (illustrative)")
    a2.legend(loc="lower left")
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-18_relative_illumination.svg")


def fig_cra(out):
    field = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    lens_t = [0, 10, 18, 25, 30, 33]
    sens_t = [0, 8, 16, 24, 30, 34]
    m = ok(calculate("matching", {
        "width_mm": 4, "height_mm": 3, "f_mm": 4, "N": 2, "lambda_nm": 550,
        "lens_cra_x_unit": "field", "lens_field_norm_radius_mm": 2.5,
        "lens_cra_table": [[a, b] for a, b in zip(field, lens_t)],
        "sensor_cra_x_unit": "field", "sensor_field_norm_radius_mm": 2.5,
        "sensor_cra_table": [[a, b] for a, b in zip(field, sens_t)],
        "lens_cra_axisymmetric": True, "sensor_cra_axisymmetric": True}))
    row = next(r for r in m["checklist"] if r["item"] == "cra")["value"]
    h = [2.5 * x for x in field]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 6.6), gridspec_kw=dict(height_ratios=[1.3, 1]))
    a1.plot(h, lens_t, "-o", color=C["blue"], label="lens CRA (example table)")
    a1.plot(h, sens_t, "-s", color=C["orange"], label="sensor design CRA (example table)")
    a1.axvline(row["at_mm"], color=C["red"], lw=1, ls="--")
    a1.text(row["at_mm"] + 0.05, 28, "max |difference| %.0f deg\nat h = %.1f mm" % (row["max_abs_diff_deg"], row["at_mm"]),
            fontsize=9.5, color=C["red"])
    a1.set_xlabel("image height h [mm] (field 1 = 2.5 mm)")
    a1.set_ylabel("CRA [deg]")
    a1.set_title("(a) CRA tables compared at a common image height")
    a1.set_ylim(-1, 40)
    a1.legend(loc="lower right", fontsize=9)
    tag(a1, "Theory")
    a2.set_xlim(0, 10)
    a2.set_ylim(0, 3.6)
    a2.set_aspect("equal")
    a2.axis("off")
    for i, x in enumerate((1.2, 4.2, 7.2)):
        a2.add_patch(Rectangle((x, 0.4), 2.0, 0.8, fc=FILL["green"], ec=C["green"]))
        shift = 0.35 * i
        a2.add_patch(Ellipse((x + 1.0 - shift, 1.55), 1.8, 0.7, fc=FILL["sky"], ec=C["blue"]))
        ang = math.radians(10 * i)
        a2.annotate("", (x + 1.0, 0.8), (x + 1.0 - 2.4 * math.tan(ang), 3.2), arrowprops=dict(arrowstyle="->", color=C["orange"]))
    a2.text(0.0, 3.4, "(b) microlens shifted toward the array centre as CRA grows (concept)", fontsize=9.5)
    a2.text(2.2, 0.05, "centre", ha="center", fontsize=9)
    a2.text(8.2, 0.05, "edge", ha="center", fontsize=9)
    fig.tight_layout()
    save(fig, out, "fig1-19_cra_mismatch.svg")


def fig_chief_marginal_ray(out):
    """Figure 1-22: chief/rim rays, exit pupil and CRA vs exit-pupil distance (01.10 S2).

    Reuses the verified paraxial geometry of pupil_layout() (01.3, Figure 1-2) rather than
    inventing new ray-tracing numbers. The exit pupil this model produces sits well behind the
    rear group (a virtual image of the stop), so the panel must span that full range, and the
    chief ray's backward extension to it is drawn dashed (a construction line, not a light path),
    matching the convention already used in Figure 1-2.
    """
    g = pupil_layout()
    D = g["D"]
    zxp, rxp = g["pupils"]["xp"]
    zi = g["zi"]
    chief = g["rays"]["chief"]["points"]
    upper = g["rays"]["upper_rim"]["points"]
    lower = g["rays"]["lower_rim"]["points"]
    yi = chief[-1][1]
    y2u, y4u = upper[3][1], upper[4][1]
    y2l, y4l = lower[3][1], lower[4][1]
    ext = g["extensions"]["image_side"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.3), gridspec_kw=dict(width_ratios=[1.35, 1]))
    a1.axis("off")
    pad = 0.5
    ylo = min(y4u, y4l, yi) - pad
    yhi = max(y2u, y2l, rxp, ext[1][1]) + pad
    a1.set_xlim(zxp - 0.3, zi + 0.7)
    a1.set_ylim(ylo, yhi)
    a1.set_aspect("equal")
    lens(a1, D, 1.75, w=0.22)
    a1.text(D, 1.95, "rear lens\ngroup", ha="center", fontsize=8.4)
    a1.plot([zxp, zxp], [-rxp, rxp], color=C["green"], lw=2.2, ls=(0, (2, 1.5)))
    a1.text(zxp, -rxp - 0.15, "exit pupil (XP)\n(virtual image of the\nstop, distance z_XP)",
            ha="center", va="top", fontsize=7.4, color=C["green"])
    a1.plot([p[0] for p in ext], [p[1] for p in ext], color=C["red"], lw=1.1, ls=(0, (4, 2.5)))
    a1.fill_between([D, zi], [y2u, y4u], [y2l, y4l], color=FILL["sky"], alpha=.6, zorder=0)
    a1.plot([D, zi], [y2u, y4u], color=C["purple"], lw=1.3, label="rim rays")
    a1.plot([D, zi], [y2l, y4l], color=C["purple"], lw=1.3)
    a1.plot([D, zi], [chief[3][1], chief[4][1]], color=C["red"], lw=2.0, label="chief ray")
    a1.plot([zi, zi], [ylo + 0.1, yhi - 0.1], color=C["dark"], lw=1.6)
    a1.text(zi, ylo + 0.15, "sensor", ha="center", va="bottom", fontsize=9)
    a1.plot([zi, zi + 0.6], [yi, yi], color=C["grey"], lw=1, ls="--")
    a1.text(zi + 0.65, yi, "local\nnormal", fontsize=7.6, color=C["grey"], va="center")
    a1.annotate("CRA  theta'", (zi, yi), xytext=(zi - 1.1, yi - 0.55),
                arrowprops=dict(arrowstyle="->", color=C["dark"]), fontsize=9.3, color=C["dark"])
    a1.plot(zi, yi, "o", color=C["dark"], ms=4, zorder=6)
    a1.legend(loc="upper left", fontsize=8.3, framealpha=.9)
    a1.set_title("(a) Chief and rim rays converge on one image point\n(dashed: virtual backward extension to the XP)", fontsize=8.8)
    tag(a1, "Concept")

    h = np.linspace(0, 3.2, 161)
    for zxp_ex, col in ((3.0, C["blue"]), (6.0, C["orange"])):
        a2.plot(h, np.degrees(np.arctan(h / zxp_ex)), color=col, label="z_XP = %.0f mm" % zxp_ex)
    a2.set_xlabel("image height h [mm]")
    a2.set_ylabel("CRA theta' [deg]")
    a2.set_title("(b) CRA vs height, eq. (1.28),\ntwo example z_XP", fontsize=9.8)
    a2.legend(loc="upper left", fontsize=9)
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-22_chief_marginal_ray.svg")


def fig_pixel_stack_angular_response(out):
    """Figure 1-23: pixel optical stack and illustrative angular acceptance (01.10 S3)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0), gridspec_kw=dict(width_ratios=[1.3, 1]))
    a1.axis("off")
    a1.set_xlim(-0.5, 9.5)
    a1.set_ylim(-0.3, 4.6)
    a1.set_aspect("equal")

    def stack(x0, shift, title):
        pd_w, cf_w, ml_w = 1.6, 1.3, 1.5
        a1.add_patch(Rectangle((x0 - pd_w / 2, 0.0), pd_w, 0.9, fc=FILL["grey"], ec=C["dark"], lw=1.3))
        a1.text(x0, 0.45, "photodiode", ha="center", va="center", fontsize=7.4)
        a1.add_patch(Rectangle((x0 - pd_w / 2, 0.9), pd_w, 1.1, fc="white", ec=C["grey"], lw=1.1))
        a1.text(x0, 1.45, "light guide /\nmetal stack", ha="center", va="center", fontsize=7.0)
        cx = x0 + shift
        a1.add_patch(Rectangle((cx - cf_w / 2, 2.0), cf_w, 0.55, fc=FILL["green"], ec=C["green"], lw=1.3))
        a1.text(cx, 2.275, "CFA", ha="center", va="center", fontsize=7.4)
        t = np.linspace(-1, 1, 40)
        mlx = cx + ml_w / 2 * t
        mly = 2.55 + 0.42 * (1 - t ** 2)
        a1.fill(mlx, mly, fc=FILL["sky"], ec=C["blue"], lw=1.3)
        a1.text(cx, 3.25, "microlens", ha="center", fontsize=7.4)
        ang = 0 if shift == 0 else 22
        x_src = cx - 1.6 * math.tan(math.radians(ang))
        arrow(a1, (x_src, 4.3), (cx, 2.9), color=C["orange"], lw=1.6)
        arrow(a1, (cx, 2.9), (x0, 0.95), color=C["orange"], lw=1.4, ls=(0, (3, 2)))
        a1.text(x0, -0.22, title, ha="center", fontsize=8.3)

    stack(2.2, 0.0, "array centre: no shift, CRA = 0")
    stack(7.0, -0.55, "near array edge: microlens + CFA\nshifted toward centre")
    a1.set_title("(a) CMOS pixel optical stack", fontsize=10)
    tag(a1, "Concept")

    dth = np.linspace(-40, 40, 161)
    dthc = 15.0
    A = np.exp(-(dth / dthc) ** 2)
    a2.plot(dth, A, color=C["blue"])
    a2.axvline(0, color=C["grey"], lw=1, ls=":")
    a2.text(0.5, 1.03, "pixel's own\ndesign CRA", fontsize=7.8, color=C["grey"])
    a2.set_xlabel("angle from the pixel's design CRA,\ndelta-theta [deg]")
    a2.set_ylabel("illustrative acceptance A(delta-theta)")
    a2.set_ylim(0, 1.18)
    a2.set_title("(b) Illustrative acceptance model,\neq. (1.33)", fontsize=9.8)
    tag(a2, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-23_pixel_stack_angular_response.svg")


def fig_fnumber_cos4_derivation(out):
    """Figure 1-24: beam half-angle vs F-number, and the cos^4 derivation geometry (01.10 S4)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0))
    Nw = np.linspace(0.9, 10, 161)
    u = np.degrees(np.arctan(1.0 / (2 * Nw)))
    a1.plot(Nw, u, color=C["blue"])
    for n in (1.4, 2.0, 4.0, 8.0):
        uu = math.degrees(math.atan(1.0 / (2 * n)))
        a1.plot(n, uu, "o", color=C["red"], ms=4)
        a1.annotate("N_w=%.1f: %.1f deg" % (n, uu), (n, uu), xytext=(n + 0.3, uu + 2), fontsize=8.1)
    a1.set_xlabel("working F-number N_w")
    a1.set_ylabel("marginal-ray half-angle u [deg] (paraxial)")
    a1.set_title("(a) Beam half-angle vs F-number\n(paraxial: tan u = 1/(2 N_w))", fontsize=9.3)
    tag(a1, "Theory")

    a2.axis("off")
    a2.set_xlim(-1.2, 3.6)
    a2.set_ylim(-2.3, 2.0)
    a2.set_aspect("equal")
    z = 1.8
    th = 32.0
    tr = math.radians(th)
    a2.plot([0, 0], [1.1, -2.0], color=C["grey"], lw=1, ls=(0, (6, 3)))
    a2.add_patch(Circle((0, 0.9), 0.35, fc=FILL["green"], ec=C["green"], lw=1.3))
    a2.text(0, 1.35, "exit pupil,\nface-on (on axis)", ha="center", va="bottom", fontsize=7.2, color=C["green"])
    a2.add_patch(Ellipse((1.7, 0.9), 0.35 * math.cos(tr) * 2, 0.35 * 2, fc=FILL["sky"], ec=C["blue"], lw=1.2))
    a2.text(1.7, 1.35, "same pupil,\nforeshortened by cos(theta')\nas seen off-axis", ha="center", va="bottom", fontsize=7.0, color=C["blue"])
    px, py = z * math.tan(tr), 0.9 - z
    a2.plot([0, px], [0.9, py], color=C["red"], lw=1.8)
    a2.plot(px, py, "o", color=C["dark"], ms=4)
    a2.text(px + 0.1, py, "sensor point", fontsize=7.8, va="center")
    mx, my = px * 0.5, (0.9 + py) * 0.5
    a2.text(mx + 0.15, my, "r = z_XP / cos(theta')\n(inverse-square: cos^2)", fontsize=7.2, color=C["dark"])
    a2.plot([px, px], [py, py - 0.6], color=C["dark"], lw=1.2, ls="--")
    a2.text(px + 0.08, py - 0.65, "sensor normal", fontsize=7.2)
    arc_t = np.linspace(-90, -90 + th, 24)
    a2.plot(px + 0.3 * np.cos(np.radians(arc_t)), py + 0.3 * np.sin(np.radians(arc_t)), color=C["dark"], lw=1.1)
    a2.text(px + 0.38, py - 0.3, "theta'\n(Lambert cosine)", fontsize=7.2)
    a2.set_title("(b) Geometric construction\nbehind eq. (1.32)", fontsize=9.6)
    tag(a2, "Concept")
    fig.tight_layout()
    save(fig, out, "fig1-24_fnumber_cos4_derivation.svg")


def fig_vignetting_types(out):
    """Figure 1-25: optical vignetting (cat's-eye) vs mechanical vignetting (01.10 S5)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0))
    a1.axis("off")
    a1.set_xlim(-1.8, 1.8)
    a1.set_ylim(-1.6, 1.6)
    a1.set_aspect("equal")
    a1.add_patch(Circle((0, 0), 1.0, fc="none", ec=C["grey"], lw=1.1, ls=":"))
    a1.text(0, 1.15, "on-axis aperture (full circle)", ha="center", fontsize=7.8, color=C["grey"])
    a1.add_patch(Circle((-0.28, 0), 1.0, fc=FILL["blue"], ec=C["blue"], lw=1.3, alpha=.55))
    a1.add_patch(Circle((0.28, 0), 0.85, fc=FILL["orange"], ec=C["orange"], lw=1.3, alpha=.55))
    a1.text(0, -1.35, "two internal apertures, offset as seen from\nan off-axis point: overlap = \"cat's-eye\" opening",
            ha="center", fontsize=8.0)
    a1.set_title("(a) Optical vignetting", fontsize=10)
    tag(a1, "Concept")

    a2.axis("off")
    apx, apr = 0.6, 1.0
    ipx, y_img = 5.6, 1.3
    edge_x, edge_half = 3.8, 0.9
    a2.set_xlim(-0.3, ipx + 0.9)
    a2.set_ylim(-2.3, 2.5)
    a2.set_aspect("equal")
    frac = (edge_x - apx) / (ipx - apx)
    for y0 in np.linspace(-apr, apr, 13):
        y_edge = y0 + (y_img - y0) * frac
        clipped = abs(y_edge) > edge_half
        col, ls = (C["grey"], ":") if clipped else (C["orange"], "-")
        a2.plot([apx, ipx], [y0, y_img], color=col, lw=1.3, ls=ls)
    a2.add_patch(Ellipse((apx, 0), 0.3, 2 * apr, fc=FILL["sky"], ec=C["blue"], lw=1.3))
    a2.text(apx, apr + 0.25, "aperture\nstop", ha="center", fontsize=7.8)
    a2.plot([edge_x, edge_x], [edge_half, 1.9], color=C["dark"], lw=3)
    a2.plot([edge_x, edge_x], [-1.95, -edge_half], color=C["dark"], lw=3)
    a2.text(edge_x, 2.35, "mechanical edge\n(barrel / hood / housing)", ha="center", va="top", fontsize=7.6)
    a2.plot(ipx, y_img, "o", color=C["dark"], ms=4)
    a2.text(ipx + 0.12, y_img, "off-axis\nimage point", fontsize=7.8, va="center")
    a2.text(0, -2.3, "grey dotted: ray blocked by the edge.  Orange: transmitted. Illustrative geometry only.",
            ha="left", va="bottom", fontsize=7.4, color=C["grey"])
    a2.set_title("(b) Mechanical vignetting", fontsize=10)
    tag(a2, "Concept")
    fig.tight_layout()
    save(fig, out, "fig1-25_optical_mechanical_vignetting.svg")


def fig_cra_curve_matching(out):
    """Figure 1-26: lens vs sensor CRA curves with a tolerance band (01.10 S6)."""
    h = np.linspace(0, 3.0, 161)
    sensor_cra = 30.0 * (h / 3.0) ** 1.05
    lens_cra = 30.0 * (h / 3.0) ** 0.85
    tol = 5.0
    fig, ax = plt.subplots(figsize=(7.4, 4.3))
    ax.fill_between(h, sensor_cra - tol, sensor_cra + tol, color=FILL["green"], alpha=.6,
                     label="example +/- %.0f deg tolerance band\n(a vendor's own figure, not universal)" % tol)
    ax.plot(h, sensor_cra, color=C["green"], lw=2.0, label="sensor design CRA (example)")
    ax.plot(h, lens_cra, color=C["blue"], lw=2.0, label="lens CRA (example)")
    diff = np.abs(lens_cra - sensor_cra)
    i_max = int(np.argmax(diff))
    ax.annotate("max |difference| = %.1f deg\nat h = %.2f mm" % (diff[i_max], h[i_max]),
                (h[i_max], lens_cra[i_max]), xytext=(h[i_max] - 1.6, lens_cra[i_max] + 6),
                arrowprops=dict(arrowstyle="->", color=C["red"]), fontsize=9, color=C["red"])
    ax.set_xlabel("image height h [mm]")
    ax.set_ylabel("CRA [deg]")
    ax.set_title("Lens vs sensor CRA curves and an example tolerance band\n(illustrative numbers, not a real device)", fontsize=10)
    ax.legend(loc="upper left", fontsize=8.3)
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-26_cra_curve_matching.svg")


def fig_rgb_color_shading(out):
    """Figure 1-27: per-channel RAW response divergence and the resulting colour cast (01.10 S7)."""
    h = np.linspace(0, 3.0, 151)
    ri0 = np.cos(np.arctan(h / 3.0)) ** 4
    widths = {"R": 3.6, "G": 3.0, "B": 2.5}
    colors = {"R": C["red"], "G": C["green"], "B": C["blue"]}
    chans = {k: ri0 * np.exp(-(h / w) ** 2 * 0.35) for k, w in widths.items()}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0), gridspec_kw=dict(width_ratios=[1.3, 1]))
    for k in ("R", "G", "B"):
        a1.plot(h, chans[k], color=colors[k], label="RAW_%s(h)" % k)
    a1.set_xlabel("image height h [mm]")
    a1.set_ylabel("relative response")
    a1.set_title("(a) Per-channel RAW response, eq. (1.34)\n(illustrative widths, not measured)", fontsize=9.2)
    a1.legend(loc="lower left", fontsize=9)
    tag(a1, "Theory")

    a2.axis("off")
    a2.set_xlim(-0.6, 11.8)
    a2.set_ylim(-0.6, 2.1)
    step = 4.0
    for i, hh in enumerate((0.0, 1.5, 3.0)):
        idx = int(np.argmin(np.abs(h - hh)))
        r, g, bb = chans["R"][idx], chans["G"][idx], chans["B"][idx]
        m = max(r, g, bb, 1e-9)
        col = (r / m, g / m, bb / m)
        cx = i * step
        a2.add_patch(Rectangle((cx, 0), 2.6, 1.3, fc=col, ec=C["dark"], lw=1.1))
        a2.text(cx + 1.3, -0.28, "h = %.1f mm" % hh, ha="center", fontsize=8.3)
        a2.text(cx + 1.3, 1.5, "R:G:B\n%.2f : 1.00 : %.2f" % (r / g, bb / g), ha="center", va="bottom", fontsize=7.2)
    a2.set_title("(b) Resulting colour cast relative to G\n(swatch, illustrative)", fontsize=9.2)
    tag(a2, "Concept")
    fig.tight_layout()
    save(fig, out, "fig1-27_rgb_color_shading.svg")


def fig_mesh_lsc(out):
    """Figure 1-28: mesh-based LSC gain map and bilinear interpolation (01.10 S9)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.2), gridspec_kw=dict(width_ratios=[1.2, 1]))
    nx, ny = 7, 5
    xs = np.linspace(-1, 1, nx)
    ys = np.linspace(-0.68, 0.68, ny)
    a1.add_patch(Rectangle((-1, -0.68), 2, 1.36, fc=FILL["grey"], ec=C["grey"], lw=1.0))
    gmax = 2.2
    for yy in ys:
        a1.plot(xs, [yy] * nx, color=C["dark"], lw=.5, alpha=.5)
    for xx in xs:
        a1.plot([xx] * ny, ys, color=C["dark"], lw=.5, alpha=.5)
    for yy in ys:
        for xx in xs:
            r2 = xx ** 2 + (yy / 0.68) ** 2
            gg = 1.0 + (gmax - 1.0) * min(r2, 1.0)
            size = 40 + 90 * (gg - 1.0) / (gmax - 1.0)
            a1.scatter(xx, yy, s=size, color=C["red"], alpha=.75, zorder=5)
    a1.set_xlim(-1.15, 1.15)
    a1.set_ylim(-0.85, 0.85)
    a1.set_aspect("equal")
    a1.axis("off")
    a1.text(0, 0.78, "mesh node, marker size/colour ~ gain G_c(h)", ha="center", fontsize=8.3)
    a1.set_title("(a) Sparse gain mesh over the image", fontsize=10)
    tag(a1, "Concept")

    a2.set_xlim(-0.3, 1.3)
    a2.set_ylim(-0.3, 1.3)
    a2.set_aspect("equal")
    nodes = {(0, 0): 1.0, (1, 0): 1.3, (0, 1): 1.25, (1, 1): 1.7}
    for (xx, yy), gg in nodes.items():
        a2.plot(xx, yy, "o", color=C["red"], ms=9)
        a2.text(xx, yy + 0.08, "%.2f" % gg, ha="center", fontsize=9, color=C["red"])
    a2.add_patch(Rectangle((0, 0), 1, 1, fc="none", ec=C["dark"], lw=1.2))
    px, py = 0.35, 0.6
    g00, g10, g01, g11 = nodes[(0, 0)], nodes[(1, 0)], nodes[(0, 1)], nodes[(1, 1)]
    gi = g00 * (1 - px) * (1 - py) + g10 * px * (1 - py) + g01 * (1 - px) * py + g11 * px * py
    a2.plot(px, py, "s", color=C["blue"], ms=8)
    a2.annotate("pixel: G = %.3f\n(bilinear)" % gi, (px, py), xytext=(px + 0.15, py - 0.22),
                arrowprops=dict(arrowstyle="->", color=C["blue"]), fontsize=8.6, color=C["blue"])
    a2.axis("off")
    a2.set_title("(b) Bilinear interpolation inside\none mesh cell", fontsize=10)
    tag(a2, "Concept")
    fig.tight_layout()
    save(fig, out, "fig1-28_mesh_lsc.svg")


def fig_lsc_noise_snr(out):
    """Figure 1-29: signal, noise and SNR before/after LSC gain (01.10 S10)."""
    a, b = 0.5, 4.0
    x0 = 2000.0
    h = np.linspace(0, 3.0, 151)
    ri0 = np.cos(np.arctan(h / 3.0)) ** 4
    x = x0 * ri0
    noise_before = np.sqrt(a * x + b)
    snr_before = x / noise_before
    gmax = 6.0
    gain = np.clip(1.0 / np.clip(ri0, 1e-6, None), 1.0, gmax)
    x_after = gain * x
    noise_after = gain * noise_before
    snr_after = x_after / noise_after
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(12.6, 3.9))
    a1.plot(h, x, color=C["grey"], label="before (falling)")
    a1.plot(h, x_after, color=C["blue"], label="after (restored)")
    a1.set_xlabel("image height h [mm]")
    a1.set_ylabel("mean signal [DN]")
    a1.set_title("(a) Signal", fontsize=10)
    a1.set_ylim(top=x0 * 1.18)  # headroom so the provenance tag does not cover the flat "after" line
    a1.legend(fontsize=8.3, loc="center left")
    tag(a1, "Theory")
    a2.plot(h, noise_before, color=C["grey"], label="before")
    a2.plot(h, noise_after, color=C["orange"], label="after (amplified)")
    a2.set_xlabel("image height h [mm]")
    a2.set_ylabel("noise std dev [DN]")
    a2.set_title("(b) Noise", fontsize=10)
    a2.set_ylim(top=noise_after.max() * 1.18)  # headroom so the provenance tag does not cover the curve
    a2.legend(fontsize=8.3, loc="upper left")
    tag(a2, "Theory")
    a3.plot(h, snr_before, color=C["dark"], lw=2.6, label="before")
    a3.plot(h, snr_after, color=C["red"], lw=1.3, ls="--", label="after (coincides)")
    a3.set_xlabel("image height h [mm]")
    a3.set_ylabel("SNR")
    a3.set_title("(c) SNR, eq. (1.38)", fontsize=10)
    a3.legend(fontsize=8.3)
    tag(a3, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-29_lsc_noise_snr.svg")


# --------------------------------------------------------------------------- 01.11
def fig_spectrum(out):
    lam = [400, 450, 500, 550, 600, 650, 700]
    S = [1] * 7
    tau_lens = [0.9] * 7
    tau_ir = [1, 1, 1, 1, 1, 0.5, 0]
    tg = [0, .1, .6, .9, .5, .1, 0]
    qe = [.5, .6, .7, .7, .6, .5, .4]
    res = integrate_spectrum(lam, S, qe, kind="relative", lens_transmission=tau_lens, ir_cut=tau_ir, cfa=tg)
    norm = integrate_spectrum(lam, S, qe, kind="relative", lens_transmission=tau_lens, ir_cut=tau_ir, cfa=tg, normalize=True)
    prod = [a * b * c * d * e for a, b, c, d, e in zip(S, tau_lens, tau_ir, tg, qe)]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for y, name, c, ls in ((tau_lens, "lens transmittance", C["grey"], ":"), (tau_ir, "IR-cut", C["red"], "--"),
                           (tg, "CFA green", C["green"], "-."), (qe, "QE (no CFA)", C["purple"], "--")):
        ax.plot(lam, y, color=c, ls=ls, marker=".", label=name)
    ax.fill_between(lam, prod, color=FILL["blue"])
    ax.plot(lam, prod, color=C["blue"], lw=2.2, marker="o", label="product (relative photon weights)")
    ax.text(402, 1.45, "trapezoid integral = %.3f nm\n/ 300 nm = %.5f (dimensionless)" % (res["value"], norm["value"]),
            ha="left", va="top", fontsize=9.5, bbox=dict(fc="white", ec=C["grey"], lw=.6))
    ax.set_xlabel("wavelength [nm]")
    ax.set_ylabel("value")
    ax.set_ylim(0, 1.5)
    ax.set_title("Spectral chain with example curves (not a real lens or sensor)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.8), fontsize=8.5, ncol=2)
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-20_spectral_chain.svg")


def fig_filter_shift(out):
    lam0, neff = 650.0, 1.8
    th = np.linspace(0, 15, 151)
    lam = lam0 * np.sqrt(1 - (np.sin(np.radians(th)) / neff) ** 2)   # equation (1.30), n0 = 1
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(th, lam, color=C["red"], label="lambda(theta), lambda0 = 650 nm, n_eff = 1.8 (example)")
    for t in (0, 5, 10, 15):
        y = lam0 * math.sqrt(1 - (math.sin(math.radians(t)) / neff) ** 2)
        ax.plot(t, y, "o", color=C["dark"])
        ax.text(t, y - 0.9, "%.2f" % y, ha="center", va="top", fontsize=9.5)
    ax.set_xlim(-0.5, 15.5)
    ax.set_ylim(640, 652)
    ax.set_xlabel("angle of incidence at the filter [deg] (collimated, <= 15 deg)")
    ax.set_ylabel("feature wavelength [nm]")
    ax.set_title("Interference filter feature shift, inside the source range only")
    ax.legend(loc="lower left", fontsize=9)
    tag(ax, "Theory")
    fig.tight_layout()
    save(fig, out, "fig1-21_filter_angle_shift.svg")


FIGURES = [fig_thick_lens, fig_pupils, fig_image_distance, fig_fov, fig_f_vs_t, fig_coc, fig_dof, fig_airy,
           fig_psf_lsf_esf, fig_mtf, fig_alias, fig_q, fig_chromatic, fig_field_curvature, fig_distortion_grids,
           fig_distortion_curve, fig_perspective, fig_relative_illumination, fig_cra,
           fig_chief_marginal_ray, fig_pixel_stack_angular_response, fig_fnumber_cos4_derivation,
           fig_vignetting_types, fig_cra_curve_matching, fig_rgb_color_shading, fig_mesh_lsc, fig_lsc_noise_snr,
           fig_spectrum, fig_filter_shift]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=DEFAULT_OUT, help="output folder")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for make in FIGURES:
        make(args.out)


if __name__ == "__main__":
    main()
