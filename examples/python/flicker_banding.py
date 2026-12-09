"""Rolling-shutter flicker banding model (chapter 03, section 03.7).

Light from AC-powered lamps is modulated at twice the mains frequency
(100 Hz for 50 Hz mains, 120 Hz for 60 Hz mains). Modelled as

    I(t) = I0 * (1 + m * cos(2*pi*f_l*t))                         Eq. (3.19)

Row r of a rolling-shutter sensor integrates from t_r = r * T_line to
t_r + T_exp, so its signal is

    E_r / (I0 * T_exp) = 1 + m * sinc(f_l * T_exp) * cos(2*pi*f_l*(t_r + T_exp/2))
    sinc(x) = sin(pi*x) / (pi*x)                                   Eq. (3.20)

Banding disappears when T_exp is an integer multiple of 1/f_l (10 ms / 8.33 ms), Eq. (3.22).
The modulation depth m depends on the lamp: m = 1 is used here as a worst case,
so the curves are SIMULATED, not measured.

Usage:
    python flicker_banding.py            # writes assets/03_Sensor_Timing/fig3-7_flicker_banding.svg
"""
import os

import numpy as np

T_LINE = 2200 / 74.25e6          # 1080p30 example line time (CTA-861 VIC 34) [s]
ROWS = 1080
M = 1.0                           # modulation depth (assumed worst case)


def row_signal(t_exp, f_light, t_line=T_LINE, rows=ROWS, m=M, phase=0.0):
    """Normalized row brightness E_r / (I0 * T_exp), Eq. (3.20)."""
    t_r = np.arange(rows) * t_line + phase
    return 1 + m * np.sinc(f_light * t_exp) * np.cos(2 * np.pi * f_light * (t_r + t_exp / 2))


def band_period_rows(f_light, t_line=T_LINE):
    """Eq. (3.21): rows per banding period = 1 / (f_light * T_line)."""
    return 1 / (f_light * t_line)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8), dpi=100)
    for t_exp, c in [(10e-3, "#0f8b8d"), (5e-3, "#1f4e79"), (2e-3, "#b45309"), (1e-3, "#c2410c")]:
        a.plot(row_signal(t_exp, 100.0), np.arange(ROWS), color=c, lw=1.6,
               label=f"T_exp = {t_exp * 1e3:g} ms")
    a.invert_yaxis()
    a.set_xlabel("normalized row brightness")
    a.set_ylabel("row")
    a.set_title("(a) 100 Hz light, T_line = 29.63 us, m = 1", fontsize=10)
    a.legend(fontsize=8, loc="lower right")
    a.grid(alpha=0.3)

    t = np.linspace(0.05e-3, 35e-3, 2000)
    for f, c in [(100.0, "#1f4e79"), (120.0, "#b45309")]:
        b.plot(t * 1e3, M * np.abs(np.sinc(f * t)), color=c, lw=1.8,
               label=f"{f:g} Hz light ({f / 2:g} Hz mains)")
    b.set_xlabel("exposure time T_exp [ms]")
    b.set_ylabel("banding amplitude  m·|sinc(f·T_exp)|")
    b.set_title("(b) banding amplitude vs exposure (simulated)", fontsize=10)
    b.legend(fontsize=8)
    b.grid(alpha=0.3)

    fig.tight_layout()
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "..", "assets", "03_Sensor_Timing", "fig3-7_flicker_banding.svg")
    fig.savefig(out, facecolor="white", metadata={"Date": None})
    print("saved", os.path.normpath(out))
    print(f"rows per band period: 100 Hz -> {band_period_rows(100):.1f}, 120 Hz -> {band_period_rows(120):.1f}")


if __name__ == "__main__":
    main()
