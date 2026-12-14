"""Check: every page is one of the course's page types, and offers its downloads.

Each page says what it is in its front matter, and the website shows it: a
label under its title (categories) and, in its margin, a "Downloads" box
(other-links). The types, and what each must have:

  Overview     the home page, the week, each day, the downloads page:
               web only, no downloads, no section numbers
  Document, Lab, Case study
               numbered sections; Downloads: PDF and Word
  Lecture      the same, and its slides: web, PDF and PowerPoint

This checks every page against its type, that every lecture has slides, that
a page using the course's code (materials/) offers it ("Code and data"), that
every download link points to a file in _site/, that the downloads page links
every document the build made and every file in _site/downloads/, and that no
PDF, Word or PowerPoint file links a .qmd source (which only the website can
follow), and that every image on the website has a description (alt text) for
readers who can't see it. A document is any PDF, Word or PowerPoint file in _site/ outside
figures/ and downloads/. Run it after quarto render (and after any helper that
writes into _site/downloads/).

    python scripts/check_pages.py        exit 1 on a problem
"""

import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
TYPES = {"Overview", "Document", "Lecture", "Lab", "Case study"}
NEEDS = {
    "Document": ["PDF", "Word"],
    "Lab": ["PDF", "Word"],
    "Case study": ["PDF", "Word"],
    "Lecture": ["PDF", "Word", "Slides", "Slides: PDF", "Slides: PowerPoint"],
}


def pages():
    """The website's pages: every .qmd except partials, slides and the references' records."""
    for p in sorted(ROOT.rglob("*.qmd")):
        rel = p.relative_to(ROOT)
        if (
            p.name.startswith("_")
            or p.name == "slides.qmd"
            or any(part.startswith(("_", ".")) or part == "references" for part in rel.parts)
        ):
            continue
        yield p


def front(p):
    m = re.match(r"---\n(.*?)\n---\n", p.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    return m.group(1) if m else ""


def documents():
    """The build's documents: PDF, Word and PowerPoint files, not figures or downloads."""
    for f in sorted(SITE.rglob("*")):
        rel = f.relative_to(SITE)
        if f.suffix in {".pdf", ".docx", ".pptx"} and not {
            "figures",
            "downloads",
            "site_libs",
        } & set(rel.parts):
            yield f


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    problems, counts = [], {}
    for p in pages():
        rel, fm = p.relative_to(ROOT).as_posix(), front(p)
        m = re.search(r"^categories: \[(.*)\]$", fm, re.M)
        kind = m.group(1).strip() if m else None
        if kind not in TYPES:
            problems.append(f"{rel}: no page type (categories: [{' | '.join(sorted(TYPES))}])")
            continue
        counts[kind] = counts.get(kind, 0) + 1
        links = dict(re.findall(r'- text: "([^"]+)"\n\s+href: (\S+)', fm))
        numbered = re.search(r"^number-sections: true$", fm, re.M)
        if kind == "Overview":
            if links or numbered:
                problems.append(f"{rel}: an overview has no downloads and no section numbers")
            continue
        if not numbered:
            problems.append(f"{rel}: a {kind.lower()} has numbered sections")
        for need in NEEDS[kind]:
            if need not in links:
                problems.append(f"{rel}: its Downloads lack {need!r}")
        if "materials/" in p.read_text(encoding="utf-8") and "Code and data (zip)" not in links:
            zips = (
                sorted((SITE / "downloads").glob("*-code.zip"))
                if (SITE / "downloads").exists()
                else []
            )
            name = zips[0].name if zips else "<code>-code.zip"
            href = os.path.relpath(ROOT / "downloads" / name, p.parent).replace(os.sep, "/")
            problems.append(
                f"{rel}: uses the course's code, but its Downloads lack it; add to its other-links:\n"
                f'      - text: "Code and data (zip)"\n        href: {href}\n        icon: file-earmark-zip'
                + ("" if zips else "\n    (run python scripts/make_pack.py first, to make the zip)")
            )
        if kind == "Lecture" and not (p.parent / "slides.qmd").exists():
            problems.append(f"{rel}: a lecture without slides.qmd")
        for text, href in links.items():
            target = (SITE / p.parent.relative_to(ROOT) / href).resolve()
            if not target.exists():
                problems.append(f"{rel}: its download {text!r} ({href}) is not in _site/")
    # the downloads page lists every file the build made, and only those
    listed = set()
    listed_text = (ROOT / "downloads.qmd").read_text(encoding="utf-8")
    for inc in re.findall(r"\{\{< include (\S+) >\}\}", listed_text):  # a table written by plan.py
        listed_text += (ROOT / inc).read_text(encoding="utf-8")
    for href in re.findall(r"\]\(([^)]+\.(?:pdf|docx|pptx))\)", listed_text):
        listed.add(href)
        if not (SITE / href).exists():
            problems.append(f"downloads.qmd: {href} is not in _site/")
    for f in documents():
        rel = f.relative_to(SITE).as_posix()
        if rel not in listed:
            problems.append(f"downloads.qmd: does not list {rel}")
    for f in sorted((SITE / "downloads").glob("*")) if (SITE / "downloads").exists() else []:
        if f"downloads/{f.name}" not in listed_text:
            problems.append(f"downloads.qmd: does not link downloads/{f.name}")
    # outside the web, a link to a .qmd source cannot be followed (the kit's print-links.lua)
    for f in documents():
        rel = f.relative_to(SITE).as_posix()
        if f.suffix == ".pdf":
            bad = re.findall(rb"/URI\s*\(([^)]*?\.qmd[^)]*)\)", f.read_bytes())
        elif f.suffix in {".docx", ".pptx"}:
            with zipfile.ZipFile(f) as z:
                bad = [
                    t
                    for n in z.namelist()
                    if n.endswith(".rels")
                    for t in re.findall(rb'Target="([^"]*?\.qmd[^"]*)"', z.read(n))
                ]
        else:
            continue
        for t in sorted(set(bad))[:3]:
            problems.append(f"{rel}: links the source {t.decode(errors='replace')}")
    for f in sorted(SITE.rglob("*.html")):  # every image described, for screen readers
        if "site_libs" in f.parts:
            continue
        for img in re.findall(r"<img\b[^>]*>", f.read_text(encoding="utf-8")):
            alt = re.search(r'\balt="([^"]*)"', img)
            if not alt or not alt.group(1).strip():
                src = re.search(r'\bsrc="([^"]*)"', img)
                problems.append(
                    f"{f.relative_to(SITE).as_posix()}: the image {src.group(1) if src else '?'} "
                    'has no description: add fig-alt="..." (or a caption)'
                )
    for p in problems:
        print("PROBLEM:", p)
    print(
        f"{sum(counts.values())} pages checked ("
        + ", ".join(f"{n} {k.lower()}" for k, n in sorted(counts.items()))
        + "): "
        + (
            "each has its type's downloads and numbering."
            if not problems
            else f"{len(problems)} problems."
        )
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
