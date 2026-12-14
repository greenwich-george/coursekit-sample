"""The grid split between three MPI processes, by columns, with the middle
process's halo columns: copies of its neighbours' edge columns.

Writes halo.png and halo.pdf beside itself. A helper: run it when this changes."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# The documents' font: Calibri where it is installed, else Carlito, its free twin
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

_have = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Calibri", "Carlito") if f in _have), "sans-serif")
HERE = Path(__file__).resolve().parent
COLOURS = ["#0072B2", "#009E73", "#D55E00"]  # one per process (Okabe-Ito)


def draw(name, size):
    """The figure, with its text at size points: 10 for the notes, larger for slides."""
    plt.rcParams.update({"font.family": FONT, "font.size": size})
    low = -1.9 - 0.2 * (size - 10)  # the labels sit lower as they grow, so their arrows show
    cols, rows, per = 12, 6, 4
    fig, ax = plt.subplots(figsize=(6, 3.2))
    for p in range(3):
        ax.add_patch(Rectangle((p * per - 0.5, -0.5), per, rows, color=COLOURS[p], alpha=0.12))
        ax.text(
            p * per + per / 2 - 0.5,
            rows - 0.1,
            f"process {p}",
            ha="center",
            va="bottom",
            color=COLOURS[p],
        )
        for j in range(p * per, (p + 1) * per):
            for i in range(rows):
                ax.plot(j, i, "o", color=COLOURS[p], markersize=5)
    # the middle process's halo: the columns just outside it, copied from its neighbours
    for j, _source in [(per - 1, 0), (2 * per, 2)]:
        ax.add_patch(
            Rectangle((j - 0.35, -0.35), 0.7, rows - 0.3, fill=False, ls="--", lw=1.5, color="0.2")
        )
    ax.annotate(
        "halo: a copy of\nprocess 0's last column",
        (per - 1, -0.6),
        (per - 4.2, low),
        arrowprops=dict(arrowstyle="->", color="0.2"),
        ha="center",
        fontsize=size - 1,
    )
    ax.annotate(
        "halo: a copy of\nprocess 2's first column",
        (2 * per, -0.6),
        (2 * per + 3.2, low),
        arrowprops=dict(arrowstyle="->", color="0.2"),
        ha="center",
        fontsize=size - 1,
    )
    ax.set_xlim(-1, cols)
    ax.set_ylim(low - 0.7, rows + 0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(HERE / f"{name}.{ext}", dpi=200)
    plt.close(fig)


draw("halo", 10)  # the notes
draw("halo-slides", 14)  # the slides, shown smaller: larger text
