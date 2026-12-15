"""Build the course's code download and the review and handover pack.

1. The code, for students: every session's materials/ folder (the labs' and
   case studies' code, tests and data), and the scripts and data in its
   figures/ folder (so every figure can be redrawn; the images themselves
   are in the documents), in the course's own folder layout, with the
   course's requirements.txt, zipped into _site/downloads/<code>-code.zip.
   Nothing outside the sessions' folders goes in, so the assessment's
   marking notes and other staff documents never do.
   The pages that use code link it from their Downloads.
2. The pack: every document's Word, PowerPoint and PDF files from _site/, in
   folders that follow the course, with the module's own documents first, a
   short read-me, and the code; zipped into _site/downloads/, where the
   Downloads page links it.

Run it after `quarto render`; CI runs it before checking and publishing. It
builds no document itself: the files are the build's, and the code is the
sources'.

    python scripts/make_pack.py
"""

import re
import sys
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
COURSE = yaml.safe_load((ROOT / "course.yml").read_text(encoding="utf-8"))["course"]
CODE_NAME = COURSE["code"].lower()
KIT_VERSION = next(  # the kit's folder is _extensions/coursekit/, or under its owner's name
    (
        yaml.safe_load(f.read_text(encoding="utf-8")).get("version", "?")
        for f in sorted(ROOT.glob("_extensions/**/coursekit/_extension.yml"))
    ),
    "?",
)
FIGURE_SOURCES = {".py", ".jl", ".r", ".R", ".csv", ".txt", ".json"}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


TOP = f"{COURSE['code']}-{slug(COURSE['title'])}"
PACK = SITE / "downloads" / f"{CODE_NAME}-review-and-handover-pack.zip"
CODE = SITE / "downloads" / f"{CODE_NAME}-code.zip"
FIRST = {
    d["file"]: f"{i:02d}-{slug(d['title'])}"  # the module's own documents, in the plan's order
    for i, d in enumerate(COURSE.get("documents", []))
}
README = "\n".join(
    [
        f"{TOP}: the review and handover pack",
        "",
        f"{COURSE['title']} ({COURSE['code']}). Every document of the course, as editable",
        "Word files (slides as PowerPoint) and as PDF. Start with the module's own",
        "documents:",
        "",
        *[f"  {FIRST[d['file']]}" for d in COURSE.get("documents", [])],
        "  code/                   the course's code, tests and data, as students get it",
        "",
        "Then a folder per week and day, with a file per session: lecture notes and",
        'slides, lab workbooks, case-study briefs. A session marked "outline" in its',
        "title is planned but not yet written.",
        "",
        "The course's website shows the same documents; the Word and PowerPoint",
        "files can be edited and taught from without the tools that built them.",
        "",
        "Two handovers. This pack is the teaching handover: the documents as they",
        "are, to read, teach from and adapt. Its files are exports, so a change made",
        "in them doesn't reach the course itself. The course's source is its",
        "repository: the Markdown documents, the plan (course.yml), the code, the",
        "kit and its version, the Python requirements, and the build and check",
        "instructions in getting-started.md (or the README). That repository, at a",
        "tagged release, is the maintenance handover: change the course there, and",
        "rebuild.",
        "",
        f"Built with coursekit {KIT_VERSION}.",
        "",
    ]
)


def code_files():
    """The course's code: each session's materials/, the scripts and data in
    its figures/, and requirements.txt."""
    files = [ROOT / "requirements.txt"]
    for d in sorted(ROOT.glob("week*/day*/*/materials")):
        files += [p for p in sorted(d.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for d in sorted(ROOT.glob("week*/day*/*/figures")):
        files += [p for p in sorted(d.iterdir()) if p.suffix in FIGURE_SOURCES]
    return files


def main() -> int:
    if not SITE.exists():
        print("No _site/: run quarto render first.")
        return 1
    CODE.parent.mkdir(parents=True, exist_ok=True)
    code = code_files()
    if len(code) > 1:  # more than requirements.txt: the course has code to give students
        with zipfile.ZipFile(CODE, "w", zipfile.ZIP_DEFLATED) as z:
            for p in code:
                z.write(p, f"{CODE_NAME}-code/{p.relative_to(ROOT).as_posix()}")
        with zipfile.ZipFile(CODE) as z:  # check: exactly the chosen files, readable
            want = {f"{CODE_NAME}-code/{p.relative_to(ROOT).as_posix()}" for p in code}
            if set(z.namelist()) != want or z.testzip() is not None:
                print(f"{CODE.relative_to(ROOT)}: the zip does not hold the chosen files")
                return 1
        print(f"{CODE.relative_to(ROOT)}: {len(code)} files, {CODE.stat().st_size // 1024} KB")
    else:
        code = []
        CODE.unlink(missing_ok=True)
    files = [
        p
        for p in SITE.rglob(f"{CODE_NAME}-*")
        if p.suffix in {".docx", ".pptx", ".pdf"} and "downloads" not in p.parts
    ]
    PACK.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PACK, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{TOP}/README.txt", README)
        for p in sorted(files):
            rel = p.relative_to(SITE).with_suffix("").as_posix()
            if rel in FIRST:
                name = f"{TOP}/{FIRST[rel]}{p.suffix}"
            else:  # week1/day1-roots/<session>/<file>
                parts = p.relative_to(SITE).parts
                name = (
                    f"{TOP}/{parts[0]}/{parts[1]}/{p.name}" if len(parts) > 2 else f"{TOP}/{p.name}"
                )
            z.write(p, name)
        for p in code:
            z.write(p, f"{TOP}/code/{p.relative_to(ROOT).as_posix()}")
    print(f"{PACK.relative_to(ROOT)}: {len(files)} files, {PACK.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
