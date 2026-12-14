"""Newton's method on f(x) = x^2 - 2: its tangent lines, and its iterates.

Writes newton-tangents.png and .pdf beside itself (three steps from x0 = 3),
and prints the table of iterates from x0 = 1 that the notes show, so that
their numbers are computed, not typed. A helper: run it when this changes.
"""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# The documents' font: Calibri where it is installed, else Carlito, its free twin
from matplotlib import font_manager  # noqa: E402

_have = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Calibri", "Carlito") if f in _have), "sans-serif")
HERE = Path(__file__).resolve().parent


def f(x):
    return x**2 - 2


def df(x):
    return 2 * x


def newton_iterates(x0, steps):
    xs = [x0]
    for _ in range(steps):
        xs.append(xs[-1] - f(xs[-1]) / df(xs[-1]))
    return xs


xs = newton_iterates(3.0, 3)


def draw(name, size):
    """The figure, with its text at size points: 10 for the notes, larger for slides."""
    plt.rcParams.update({"font.family": FONT, "font.size": size, "mathtext.fontset": "stixsans"})
    fig, ax = plt.subplots(figsize=(5, 2.8))
    x = np.linspace(0.9, 3.2, 200)
    ax.axhline(0.0, color="0.6", linewidth=0.8)
    ax.plot(x, f(x), label=r"$f(x) = x^2 - 2$")
    for n in range(3):
        ax.plot([xs[n], xs[n + 1]], [f(xs[n]), 0.0], ls="--", color="C1")
        ax.plot([xs[n], xs[n]], [0.0, f(xs[n])], ls=":", color="0.5")
        ax.plot([xs[n]], [f(xs[n])], marker="o", color="C1")
        ax.annotate(
            f"$x_{n}$", (xs[n], 0.0), textcoords="offset points", xytext=(0, -13), ha="center"
        )
    ax.plot([math.sqrt(2)], [0.0], marker="o", color="0.2")
    ax.annotate(r"$x^*$", (math.sqrt(2), 0.0), textcoords="offset points", xytext=(-12, 4))
    ax.set_xlim(0.9, 3.2)
    ax.set_ylim(-1.6, 7.8)
    ax.set_xlabel("$x$")
    ax.legend(loc="upper left", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(HERE / f"{name}.{ext}", dpi=200)
    plt.close(fig)


draw("newton-tangents", 10)  # the notes
draw("newton-tangents-slides", 15)  # the slides, shown smaller: larger text

# The table of iterates, printed as Markdown: saved as _newton-table.qmd and
# included by the notes (scripts/check_outputs.py checks it still matches)
xs = newton_iterates(1.0, 4)
errors = [abs(v - math.sqrt(2)) for v in xs]
print("| $n$ | $x_n$ | $e_n = \\lvert x_n - \\sqrt{2} \\rvert$ | $e_n / e_{n-1}^2$ |")
print("|---:|---:|---:|---:|")
for n, (v, e) in enumerate(zip(xs, errors, strict=True)):
    ratio = "" if n == 0 else f"{e / errors[n - 1] ** 2:.3f}"
    print(f"| {n} | {v:.15f} | {e:.1e} | {ratio} |")
