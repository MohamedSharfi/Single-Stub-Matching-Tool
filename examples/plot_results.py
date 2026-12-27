"""Reproduce the graphs and numbers in the README's Results section.

1. Draw the matching network.
2. Compare the line lengths and gain of the manual Smith chart design with the
   ones from the tool.
3. Sweep both designs over frequency.

The matching networks are ideal lines designed by stubmatch, so this shows what
the maths predicts, not what a real board would measure.
Needs numpy and matplotlib.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stubmatch as sm

DESIGNS = [  # f0 in GHz, gamma_S, gamma_L
    (7.0, (0.720, 107.95), (0.196, -17.73)),
    (10.0, (0.786, 147.70), (0.220, -169.95)),
]
# Line and stub lengths worked out by hand: (source, load) for each design.
SMITH_CHART = [
    ((0.163, 0.176), (0.380, 0.061)),
    ((0.098, 0.189), (0.092, 0.054)),
]
PURPLE, GOLD = "#6d28d9", "#e0a100"


def interpolate(rows, f):
    """Interpolate each S-parameter in magnitude and unwrapped phase."""
    f0 = np.array([r[0] for r in rows])
    out = []
    for i in range(1, 5):
        s = np.array([r[i] for r in rows])
        out.append(np.interp(f, f0, abs(s))
                   * np.exp(1j * np.interp(f, f0, np.unwrap(np.angle(s)))))
    return out


def amplifier(rows, f0, source, load, f):
    """S21, S11 and S22 of the transistor with both matching networks."""
    s11, s21, s12, s22 = interpolate(rows, f)

    def network(m):
        """Port-side reflection, transmission and transistor-side reflection."""
        beta = 2 * np.pi * f / f0
        jb = 1j * np.tan(beta * m.stub)
        r = -jb / (2 + jb)
        t = 2 / (2 + jb) * np.exp(-1j * beta * m.line)
        return r, t, r * np.exp(-2j * beta * m.line)

    ri, ti, gs_f = network(source)
    ro, to, gl_f = network(load)
    d = (1 - s11 * gs_f) * (1 - s22 * gl_f) - s12 * s21 * gs_f * gl_f
    g_in = s11 + s12 * s21 * gl_f / (1 - s22 * gl_f)
    g_out = s22 + s12 * s21 * gs_f / (1 - s11 * gs_f)
    return (ti * s21 * to / d,
            ri + ti**2 * g_in / (1 - gs_f * g_in),
            ro + to**2 * g_out / (1 - gl_f * g_out))


def db(x):
    return 20 * np.log10(np.maximum(abs(x), 1e-6))


def designs():
    """Yield f0 and the (source, load) networks of each method."""
    for (f0, *gammas), by_hand in zip(DESIGNS, SMITH_CHART):
        yield f0, {
            "tool": [sm.stub_match(sm.polar(*gamma))[0] for gamma in gammas],
            "Smith chart": [sm.Match(*lengths) for lengths in by_hand],
        }


def plot_sweep(rows):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    styles = {"tool": dict(lw=3, ls="-", colors=(PURPLE, GOLD)),
              "Smith chart": dict(lw=1.5, ls="--", colors=("#1f0a4d", "#5c3d00"))}
    for ax, (f0, methods) in zip(axes, designs()):
        f = np.linspace(max(2, f0 - 5), f0 + 5, 2001)
        for method, networks in methods.items():
            style = styles[method]
            sweep = amplifier(rows, f0, *networks, f)
            for y, name, color in zip(sweep, ("S21", "S11"), style["colors"]):
                ax.plot(f, db(y), color=color, lw=style["lw"], ls=style["ls"],
                        label=f"{name}, {method}")
        ax.axvline(f0, color="#9ca3af", lw=0.8, ls=":")
        ax.set_title(f"{f0:g} GHz amplifier")
        ax.set_xlabel("Frequency (GHz)")
        ax.set_ylim(-30, 20)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Magnitude (dB)")
    axes[0].legend(loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "amplifier_sweep.png", dpi=150)


def compare_designs(rows):
    """Print the lengths, gain and input match of each method."""
    for f0, methods in designs():
        for method, (source, load) in methods.items():
            s21, s11, _ = (db(v[0]) for v in
                           amplifier(rows, f0, source, load, np.array([f0])))
            print(f"{f0:g} GHz {method}: line 1 {source.line:.3f}, stub 1 {source.stub:.3f}, "
                  f"line 2 {load.line:.3f}, stub 2 {load.stub:.3f}, "
                  f"gain {s21:.2f} dB, S11 {s11:.1f} dB")


def draw_schematic():
    """The network used by both amplifiers."""
    fig, ax = plt.subplots(figsize=(11, 3.7))
    wire = dict(color="#1f2328", lw=1.8, solid_capstyle="round", zorder=1)
    for side, port, n, color in ((-1, "Source", 1, PURPLE), (1, "Load", 2, GOLD)):

        def box(x, y, w, h):
            ax.add_patch(plt.Rectangle((side * x - w / 2, y - h / 2), w, h,
                                       fc=color, ec="#1f2328", lw=1.2, zorder=2))

        ax.plot([side * 0.55, side * 5.1], [0, 0], **wire)
        ax.plot([side * 3.9, side * 3.9], [0, -2.1], **wire)
        box(2.2, 0, 1.9, 0.34)       # series line
        box(3.9, -1.35, 0.34, 1.7)   # open stub
        ax.plot(side * 3.9, 0, "o", color="#1f2328", ms=6, zorder=3)
        ax.plot(side * 5.1, 0, "o", mfc="white", mec="#1f2328", ms=9, mew=1.8, zorder=3)
        ax.text(side * 5.1, 0.35, f"{port}\n50 ohm", ha="center", va="bottom")
        ax.text(side * 2.2, 0.35, f"Line {n}", ha="center", va="bottom",
                weight="bold", size=12)
        ax.text(side * 3.55, -1.35, f"Stub {n}\n(open)", weight="bold", size=12,
                ha="left" if side < 0 else "right", va="center")
    # Transistor: gate on the left, drain on the right, source to ground.
    ax.add_patch(plt.Circle((0, 0), 0.62, fc="white", ec="#1f2328", lw=1.6, zorder=2))
    for xs, ys in (([-0.62, -0.2], [0, 0]), ([-0.2, -0.2], [-0.3, 0.3]),
                   ([-0.05, -0.05], [-0.36, 0.36]),
                   ([-0.05, 0.3, 0.3, 0.62], [0.24, 0.24, 0, 0]),
                   ([-0.05, 0.12, 0.12], [-0.24, -0.24, -1.1]),
                   ([-0.13, 0.37], [-1.1, -1.1]), ([-0.04, 0.28], [-1.2, -1.2]),
                   ([0.05, 0.19], [-1.3, -1.3])):
        ax.plot(xs, ys, **{**wire, "zorder": 3})
    ax.text(0, 0.78, "ATF-35076", ha="center", va="bottom")
    ax.set_xlim(-5.8, 5.8)
    ax.set_ylim(-2.4, 1.35)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "schematic.png", dpi=150)


if __name__ == "__main__":
    transistor = sm.read_s2p(ROOT / "data" / "ATF-35076.s2p")
    draw_schematic()
    compare_designs(transistor)
    plot_sweep(transistor)
