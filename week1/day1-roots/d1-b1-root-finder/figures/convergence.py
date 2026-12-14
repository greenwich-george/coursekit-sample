"""The lab's convergence plot: error against step, bisection and Newton.

Writes convergence.png and convergence.pdf beside itself. A helper: run it
when the code changes, and commit the images.
"""

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# The documents' font: Calibri where it is installed, else Carlito, its free twin
from matplotlib import font_manager  # noqa: E402

_have = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Calibri", "Carlito") if f in _have), "sans-serif")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "materials"))
from roots import bisect, newton  # noqa: E402

plt.rcParams.update({"font.family": FONT, "font.size": 10, "mathtext.fontset": "stixsans"})
ROOT = math.sqrt(2)
bisection = bisect(lambda x: x**2 - 2, 1.0, 2.0, 1e-12)
newtons = newton(lambda x: x**2 - 2, lambda x: 2 * x, 1.0, 1e-12)

fig, ax = plt.subplots(figsize=(5, 3))
for name, xs, marker in [("bisection", bisection, "."), ("Newton", newtons, "o")]:
    steps = np.arange(len(xs))
    errors = np.abs(np.array(xs) - ROOT)
    shown = errors > 0  # a log scale cannot show an error of exactly 0
    ax.semilogy(steps[shown], errors[shown], marker=marker, label=name)
steps = np.arange(len(bisection))
ax.semilogy(steps, 1.0 / 2.0 ** (steps + 1), "--", color="0.5", label="bisection bound")
ax.set_xlabel("step $n$")
ax.set_ylabel(r"error $|x_n - \sqrt{2}|$")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(HERE / f"convergence.{ext}", dpi=200)
print(f"bisection: {len(bisection) - 1} steps; Newton: {len(newtons) - 1} steps")
