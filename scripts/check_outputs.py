"""Check: every output shown in a document still matches the code.

Where a document shows what code prints (a table, a result), the output is
not typed: it is saved in a file next to the code and quoted into the
document. This reruns each script and compares what it prints with the saved
file, so that a document can never show output its code no longer produces.

    python scripts/check_outputs.py            exit 1 if an output differs
    python scripts/check_outputs.py --update   rewrite the saved outputs

Only outputs that come out the same every time are saved this way; timings,
which vary, are measured once by a helper and shown as one machine's data.
Julia is the program named by the environment variable JULIA, else julia.
"""

import difflib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
JULIA = os.environ.get("JULIA", "julia")

# (folder, command, the saved output), the folder relative to the course
OUTPUTS = [
    (
        "week1/day1-roots/d1-l1-root-finding",
        [PYTHON, "figures/newton.py"],
        "figures/_newton-table.qmd",
    ),
    ("week1/day1-roots/d1-b1-root-finder/materials", [PYTHON, "steps_table.py"], "steps_table.out"),
    (
        "week1/day3-linear-systems/d3-l1-direct-methods/materials",
        [PYTHON, "hilbert.py"],
        "hilbert.out",
    ),
    ("week1/day5-case-studies/d5-cs1-heat/materials", [JULIA, "centre.jl"], "centre.out"),
]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    update = "--update" in sys.argv
    failed = 0
    for folder, cmd, saved in OUTPUTS:
        here = ROOT / folder
        target = here / saved
        try:
            run = subprocess.run(cmd, cwd=here, capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            print(
                f"CANNOT RUN {cmd[0]!r}, for {folder}/{saved}: is it installed? (Julia: set JULIA)"
            )
            failed += 1
            continue
        if run.returncode != 0:
            print(f"FAILED to run, in {folder}: {' '.join(cmd)}\n{run.stderr}")
            failed += 1
            continue
        now = run.stdout.replace("\r\n", "\n")
        if update:
            target.write_text(now, encoding="utf-8", newline="\n")
            print(f"updated {folder}/{saved}")
            continue
        before = target.read_text(encoding="utf-8").replace("\r\n", "\n") if target.exists() else ""
        if now == before:
            print(f"matches: {folder}/{saved}")
        else:
            failed += 1
            print(f"DIFFERS: {folder}/{saved}")
            print(
                "".join(
                    difflib.unified_diff(
                        before.splitlines(True), now.splitlines(True), "saved", "now"
                    )
                )
            )
    if failed:
        print(
            f"{failed} output(s) differ or failed: fix the code, or run with --update if the change is meant."
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
