"""Helper: measure the case study's speed-up, and plot it.

Runs the threaded solver (materials/time_threads.jl) on 1, 2, 4 and 8
threads, and the MPI solver (materials/heat_mpi.jl) on 1, 2, 4 and 8
processes, for one grid size; writes the times to timings.csv and the plot to
scaling.png and scaling.pdf, beside this script. Run it once on the machine
whose timings you want to show (it takes a few minutes), and commit the
results; the build does not run it.

    python figures/scaling.py [n] [sweeps]

The environment variables JULIA and MPIEXEC name the programs, if they are
not julia and mpiexec on the PATH.
"""

import csv
import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# The documents' font: Calibri where it is installed, else Carlito, its free twin
from matplotlib import font_manager  # noqa: E402

_have = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Calibri", "Carlito") if f in _have), "sans-serif")

HERE = Path(__file__).resolve().parent
MATERIALS = HERE.parent / "materials"
JULIA = os.environ.get("JULIA", "julia")
MPIEXEC = os.environ.get("MPIEXEC", "mpiexec")
WORKERS = [1, 2, 4, 8]


def ms_per_sweep(cmd):
    out = subprocess.run(cmd, cwd=MATERIALS, capture_output=True, text=True, check=True).stdout
    return float(re.search(r"([\d.]+) ms per sweep", out).group(1))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    sweeps = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    rows = []
    for w in WORKERS:
        t = ms_per_sweep([JULIA, f"-t{w}", "time_threads.jl", str(n), str(sweeps)])
        rows.append(("threads", w, t))
        m = ms_per_sweep(
            [MPIEXEC, "-n", str(w), JULIA, "--project=.", "heat_mpi.jl", str(n), str(sweeps)]
        )
        rows.append(("MPI", w, m))
        print(f"{w} workers: threads {t:.2f} ms, MPI {m:.2f} ms per sweep")
    with open(HERE / "timings.csv", "w", newline="") as f:
        csv.writer(f).writerows([("method", "workers", "ms_per_sweep"), *rows])

    plt.rcParams.update({"font.family": FONT, "font.size": 10})
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for method, marker in [("threads", "o"), ("MPI", "s")]:
        times = {w: t for m, w, t in rows if m == method}
        ax.plot(WORKERS, [times[1] / times[w] for w in WORKERS], marker=marker, label=method)
    ax.plot(WORKERS, WORKERS, "--", color="0.6", label="ideal")
    ax.set_xlabel("threads or processes")
    ax.set_ylabel("speed-up")
    ax.set_xticks(WORKERS)
    ax.legend(frameon=False)
    ax.set_title(f"Jacobi sweep, {n} × {n} grid", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(HERE / f"scaling.{ext}", dpi=200)


if __name__ == "__main__":
    main()
