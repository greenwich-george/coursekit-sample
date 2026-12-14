"""Check: each written session's markers and slide list match its blocks.

A session's blocks are written once, in its _blocks.qmd. Its document (notes,
workbook or brief) opens each part with a block marker, and its slides list
the blocks on "This session"; both repeat the block's ID and learning type.
This checks that they still agree with _blocks.qmd:

  - every block has exactly one marker in the document, and its learning type,
    phase and time match;
  - the slides' list names every block, with its learning type.

Outlined sessions (whose document has no markers) are skipped.

    python scripts/check_blocks.py        exit 1 on a mismatch
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def blocks(path, times=None):
    """Each block's learning type and phase, by its ID; and, into times, its time."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("| Q"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            q, _, when = cells[0].partition(",")
            out[q.strip()] = cells[1]
            if times is not None:
                times[q.strip()] = when.strip()
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    problems, checked = [], 0
    for b in sorted(ROOT.glob("week*/day*/*/_blocks.qmd")):
        when = {}
        plan = blocks(b, when)
        for doc in [b.parent / n for n in ("notes.qmd", "workbook.qmd", "brief.qmd")]:
            if not doc.exists():
                continue
            text = doc.read_text(encoding="utf-8")
            timed = re.findall(
                r"^\*\*(Q\d+(?:–Q\d+)?) · ([A-Za-z]+: [a-z ]+) · ([0-9:–]+)\*\*", text, flags=re.M
            )
            markers = [(q, learning) for q, learning, _ in timed]
            if not markers:
                continue  # an outline
            checked += 1
            seen = [q for q, _ in markers]
            for q, _, t in timed:
                if q in when and when[q] != t:
                    problems.append(
                        f"{doc.relative_to(ROOT)}: marker {q} says {t}, the blocks say {when[q]}"
                    )
            for q, _learning in plan.items():
                n = seen.count(q)
                if n != 1:
                    problems.append(f"{doc.relative_to(ROOT)}: block {q} has {n} markers")
            for q, learning in markers:
                if q not in plan:
                    problems.append(f"{doc.relative_to(ROOT)}: marker {q} is not a block")
                elif plan[q] != learning:
                    problems.append(
                        f"{doc.relative_to(ROOT)}: marker {q} says {learning!r}, the blocks say {plan[q]!r}"
                    )
        slides = b.parent / "slides.qmd"
        if slides.exists():
            listed = dict(
                re.findall(
                    r"^- \*\*(Q\d+(?:–Q\d+)?) · ([A-Za-z]+):\*\*",
                    slides.read_text(encoding="utf-8"),
                    flags=re.M,
                )
            )
            for q, learning in plan.items():
                if listed.get(q) != learning.split(":")[0]:
                    problems.append(
                        f"{slides.relative_to(ROOT)}: 'This session' has {q} as {listed.get(q)!r}, "
                        f"the blocks say {learning.split(':')[0]!r}"
                    )
    for p in problems:
        print(p)
    print(
        f"{checked} documents' block markers checked against the plan"
        " (outlines included; this checks timing, not completion): "
        + ("all match." if not problems else f"{len(problems)} problems.")
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
