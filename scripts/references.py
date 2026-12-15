"""Helper and check: every reference the course cites, backed by a verified record.

Each source has a folder, references/<key>/, named by its citation key:
  source.json   its bibliographic record, how it was verified, and its files
  notes.md      what the course cites it for, and where in the source
  files/        the PDF or other copies: never in git (copyright)
The contract is references/README.md.

    python scripts/references.py add <DOI>            [--key KEY]
    python scripts/references.py add --isbn <ISBN>    [--key KEY]
    python scripts/references.py file <key> <path or URL> [--role main] [--name NAME]
    python scripts/references.py bib                  write references.bib and the reading list
    python scripts/references.py check [--online]     exit 1 on a problem

`add` asks Crossref (a DOI) or Open Library (an ISBN) for the record, so the
title, authors, year and source come from the registry, not from memory.
Requests carry a generic client name and no personal details. `bib` writes
references.bib from the records: never edit it by hand. `check` needs no
network unless --online, which asks the registries again.
"""

import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / "references"
BIB = ROOT / "references.bib"
LIST = REFS / "_reading-list.qmd"
AGENT = "coursekit-references/0.1 (course materials reference check)"


# ---------------------------------------------------------------- registries


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def link_problem(r):
    """None if the record's link resolves, else what is wrong. A DOI is asked of doi.org's
    handle service, which publishers cannot block; another address is asked for directly."""
    try:
        if r.get("doi"):
            h = fetch("https://doi.org/api/handles/" + urllib.parse.quote(r["doi"]))
            return None if h.get("responseCode") == 1 else f"doi.org does not know DOI {r['doi']}"
        req = urllib.request.Request(r["url"], headers={"User-Agent": AGENT}, method="HEAD")
        with urllib.request.urlopen(req, timeout=30):
            return None
    except Exception as e:
        return f"its link does not resolve ({e})"


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def crossref(doi):
    m = fetch("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
    kind = {
        "journal-article": "article",
        "book": "book",
        "monograph": "book",
        "edited-book": "book",
        "book-chapter": "chapter",
        "proceedings-article": "article",
    }.get(m.get("type"), m.get("type"))
    year = None
    for k in ("published-print", "published", "issued", "published-online"):
        parts = (m.get(k) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    authors = [
        f"{a['family']}, {a.get('given', '')}".strip(", ")
        for a in m.get("author", [])
        if "family" in a
    ]
    lic = [x.get("URL") for x in m.get("license", []) if x.get("URL")]
    return {
        "kind": kind,
        "title": strip_tags((m.get("title") or [""])[0]),
        "authors": authors,
        "year": year,
        "container": strip_tags((m.get("container-title") or [None])[0]) or None,
        "volume": m.get("volume"),
        "issue": m.get("issue"),
        "pages": m.get("page"),
        "publisher": m.get("publisher"),
        "isbn": (m.get("ISBN") or [None])[0],
        "doi": m["DOI"].lower(),
        "url": "https://doi.org/" + m["DOI"].lower(),
        "terms": lic[0] if lic else None,
    }


def openlibrary(isbn):
    isbn = re.sub(r"[^0-9Xx]", "", isbn)
    b = fetch(f"https://openlibrary.org/isbn/{isbn}.json")
    authors = []
    for a in b.get("authors", []):
        name = fetch(f"https://openlibrary.org{a['key']}.json").get("name", "")
        parts = name.rsplit(" ", 1)
        authors.append(f"{parts[1]}, {parts[0]}" if len(parts) == 2 else name)
    year = re.search(r"\d{4}", b.get("publish_date", ""))
    return {
        "kind": "book",
        "title": b.get("title", "") + (": " + b["subtitle"] if b.get("subtitle") else ""),
        "authors": authors,
        "year": int(year.group()) if year else None,
        "container": None,
        "volume": None,
        "issue": None,
        "pages": None,
        "publisher": (b.get("publishers") or [None])[0],
        "isbn": isbn,
        "doi": None,
        "url": f"https://openlibrary.org/isbn/{isbn}",
        "terms": None,
    }


# ---------------------------------------------------------------- records


def today():
    d = dt.date.today()
    return f"{d.year:04d}-{d.month:02d}-{d.day:02d}"


def ascii_key(s):
    return re.sub(
        r"[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    )


def load(key):
    return json.loads((REFS / key / "source.json").read_text(encoding="utf-8"))


def save(key, rec):
    (REFS / key).mkdir(parents=True, exist_ok=True)
    (REFS / key / "source.json").write_text(
        json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def cmd_add(args):
    isbn = "--isbn" in args
    ident = args[args.index("--isbn") + 1] if isbn else args[0]
    key = args[args.index("--key") + 1] if "--key" in args else None
    meta = openlibrary(ident) if isbn else crossref(ident)
    if not key:
        key = ascii_key(meta["authors"][0].split(",")[0]) + str(meta["year"])
    if (REFS / key / "source.json").exists():
        print(f"{key}: a record exists already; not changed.")
        return 1
    against = "openlibrary" if isbn else "crossref"
    rec = {
        "key": key,
        **meta,
        "access": "unknown",
        "free_url": None,
        "verified": {
            "date": today(),
            "against": against,
            "record": meta["isbn"] if isbn else meta["doi"],
        },
        "files": [],
        "history": [
            {
                "date": today(),
                "event": "added",
                "by": "scripts/references.py add",
                "note": f"record from {against} ({meta['isbn'] if isbn else meta['doi']}); generic client name, no personal details",
            }
        ],
    }
    save(key, rec)
    notes = REFS / key / "notes.md"
    if not notes.exists():
        notes.write_text(
            f"# {key}\n\n{citation(rec)}\n\n## What the course cites it for\n\n"
            "| Where | What it supports | Where in the source | Checked against the source |\n"
            "|---|---|---|---|\n",
            encoding="utf-8",
        )
    print(f"{key}: {citation(rec)}")
    return 0


def pdf_pages(path):
    try:
        out = subprocess.run(
            ["pdfinfo", str(path)], capture_output=True, text=True, timeout=30
        ).stdout
        m = re.search(r"^Pages:\s+(\d+)", out, re.M)
        if m:
            return int(m.group(1))
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def cmd_file(args):
    key, source = args[0], args[1]
    role = args[args.index("--role") + 1] if "--role" in args else "main"
    url = args[args.index("--url") + 1] if "--url" in args else None
    name = args[args.index("--name") + 1] if "--name" in args else None
    rec = load(key)
    if source.startswith(("https://", "http://")):  # download it
        url = source
        req = urllib.request.Request(url, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        path = REFS / key / "files" / (name or f"{key}_{role}.pdf")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    else:
        path = Path(source)
        data = path.read_bytes()
    dest = REFS / key / "files" / path.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != path.resolve():
        dest.write_bytes(data)
    entry = {
        "name": path.name,
        "role": role,
        "md5": hashlib.md5(data).hexdigest(),
        "bytes": len(data),
        "pages": pdf_pages(dest) if path.suffix.lower() == ".pdf" else None,
        "download_url": url,
        "retrieved": today(),
        "method": "downloaded" if url else "filed by hand",
    }
    rec["files"] = [f for f in rec["files"] if f["name"] != path.name] + [entry]
    rec["history"].append(
        {"date": today(), "event": "filed", "by": "scripts/references.py file", "note": path.name}
    )
    save(key, rec)
    print(f"{key}: filed {path.name} ({entry['bytes']} bytes, md5 {entry['md5']})")
    return 0


# ---------------------------------------------------------------- outputs


def citation(r):
    names = [a.split(",")[0] for a in r["authors"]]
    who = (
        names[0]
        if len(names) == 1
        else (" and ".join(names) if len(names) == 2 else names[0] + " et al.")
    )
    where = r["container"] or r["publisher"] or ""
    return f"{who} ({r['year']}). {r['title']}. {where}."


def tex(s):
    s = str(s)
    for a, b in [("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_")]:
        s = s.replace(a, b)
    return s


def bibentry(r):
    kind = {"article": "article", "book": "book", "chapter": "incollection"}.get(r["kind"], "misc")
    fields = [
        ("author", " and ".join(r["authors"])),
        ("title", "{" + tex(r["title"]) + "}" if r["kind"] != "book" else tex(r["title"])),
        (
            "journal" if kind == "article" else "booktitle",
            r["container"] if kind != "book" else None,
        ),
        ("volume", r.get("volume")),
        ("number", r.get("issue")),
        ("pages", (r.get("pages") or "").replace("-", "--") or None),
        (
            "publisher",
            "{" + tex(r["publisher"]) + "}" if r.get("publisher") and kind != "article" else None,
        ),  # braces: "and" is not a list
        ("edition", r.get("edition")),
        ("year", r["year"]),
        ("doi", r.get("doi")),
        ("isbn", r.get("isbn") if not r.get("doi") else None),
        ("url", r.get("url") if not r.get("doi") else None),
    ]
    body = ",\n".join(f"  {k:<9} = {{{v}}}" for k, v in fields if v)
    return f"@{kind}{{{r['key']},\n{body},\n}}\n"


def records():
    return [load(p.parent.name) for p in sorted(REFS.glob("*/source.json"))]


def uses():
    """Which documents cite each key."""
    found = {}
    for doc in ROOT.rglob("*.qmd"):
        rel = doc.relative_to(ROOT).parts
        if rel[0] in ("references", "_site", "_extensions") or any(
            part.startswith(("_", ".")) for part in rel[:-1]
        ):
            continue
        for key in set(re.findall(r"@([a-z]+\d{4}[a-z]*)\b", doc.read_text(encoding="utf-8"))):
            found.setdefault(key, []).append(doc.relative_to(ROOT).as_posix())
    return found


def cmd_bib(_args):
    recs = records()
    BIB.write_text(
        "% Written by scripts/references.py from references/*/source.json: do not edit.\n\n"
        + "\n".join(bibentry(r) for r in recs),
        encoding="utf-8",
    )
    used = uses()
    rows = [
        "<!-- Written by scripts/references.py: do not edit. -->",
        "",
        "| Source | Access | Cited in |",
        "|----------------------------|---------|-----------------|",
    ]
    for r in recs:
        link = (
            f"[{r['doi']}](https://doi.org/{r['doi']})"
            if r.get("doi")
            else f"[{r['url']}]({r['url']})"
        )
        if r.get("free_url"):
            link += f"; [free copy]({r['free_url']})"
        n = len(set(used.get(r["key"], [])))
        rows.append(
            f"| [@{r['key']}]: {link} | {r['access']} | {n} document{'' if n == 1 else 's'} |"
        )
    LIST.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"wrote {BIB.relative_to(ROOT)} ({len(recs)} entries) and {LIST.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------- check


def claims(key):
    """The rows of a source's notes.md: the citing document, and whether the claim was checked."""
    out = {}
    notes = REFS / key / "notes.md"
    if notes.exists():
        for line in notes.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\| `([^`]+)` \|.*\| ([^|]+) \|$", line)
            if m:
                out[m.group(1)] = m.group(2).strip()
    return out


REQUIRED = ["key", "kind", "title", "authors", "year", "access", "verified", "files", "history"]
# what each kind of source needs for a reader to find it (and a style to print it);
# an article's volume and pages are compared with the registry online instead, since
# a conference paper often has no volume and some journals number articles, not pages
KIND_NEEDS = {
    "article": ["container"],
    "book": ["publisher"],
    "chapter": ["container", "publisher", "pages"],
}
NAMES = {
    "container": "journal or book",
    "volume": "volume",
    "pages": "pages",
    "publisher": "publisher",
}
# the fields compared with the registry by check --online
COMPARED = ["title", "year", "authors", "container", "volume", "issue", "pages", "publisher"]


def same_value(field, a, b):
    """A record's value and the registry's, alike once case, punctuation and dash
    style are set aside; authors by their family names."""

    def norm(v):
        v = str(v).casefold().replace("&", "and")
        return re.sub(r"[\W_]+", " ", v).strip()

    if field == "authors":
        return [norm(x).split(" ")[0] for x in a or []] == [norm(x).split(" ")[0] for x in b or []]
    return norm(a) == norm(b)


def cmd_check(args):
    sys.stdout.reconfigure(encoding="utf-8")
    online = "--online" in args
    problems, todo = [], []
    recs = {r["key"]: r for r in records()}
    for key, r in recs.items():
        missing = [
            f for f in REQUIRED if f not in r or r[f] in (None, "", []) and f not in ("files",)
        ]
        if missing:
            problems.append(f"{key}: missing {', '.join(missing)}")
        lacking = [NAMES[f] for f in KIND_NEEDS.get(r.get("kind"), []) if not r.get(f)]
        if lacking:
            problems.append(
                f"{key}: an {r['kind']} needs its {', '.join(lacking)}"
                if r["kind"] == "article"
                else f"{key}: a {r['kind']} needs its {', '.join(lacking)}"
            )
        if not (r.get("doi") or r.get("url")):  # an ISBN alone gives the reader nothing to follow
            problems.append(f"{key}: no DOI or URL: every source needs a link to find it online")
        if not (r.get("verified") or {}).get("date"):
            problems.append(f"{key}: not verified")
        notes = REFS / key / "notes.md"
        if not notes.exists():
            problems.append(f"{key}: no notes.md")
        for f in r.get("files", []):
            p = REFS / key / "files" / f["name"]
            if not p.exists():
                todo.append(
                    f"{key}: {f['name']} is not on this machine"
                    + (f" (from {f['download_url']})" if f.get("download_url") else "")
                )
            elif hashlib.md5(p.read_bytes()).hexdigest() != f["md5"]:
                problems.append(f"{key}: {f['name']} does not match its md5")
        if not r.get("files"):  # no citation without a copy, checked
            problems.append(
                f"{key}: no copy filed: download it from its link and file it"
                + (f" ({r['url']})" if r.get("url") else "")
            )
        if online:
            try:
                # ask again the registry the record was verified against (an ISBN-verified book may
                # also carry its e-book DOI, whose registry entry differs in title and date)
                src = (r.get("verified") or {}).get("against")
                fresh = (
                    openlibrary(r["isbn"])
                    if src == "openlibrary" and r.get("isbn")
                    else crossref(r["doi"])
                    if r.get("doi")
                    else openlibrary(r["isbn"])
                    if r.get("isbn")
                    else None
                )
            except Exception as e:  # a registry that does not answer
                problems.append(f"{key}: could not re-verify online ({e})")
                fresh = None
            if r.get("doi") or r.get("url"):
                bad = link_problem(r)
                if bad:
                    problems.append(f"{key}: {bad}")
            if fresh:
                # every field the registry has, except one the record corrects on purpose
                # (differs_from_registry: {"field": "why"}, e.g. a title the publisher misspells)
                excused = r.get("differs_from_registry") or {}
                for field in COMPARED:
                    if fresh.get(field) in (None, "", []) or field in excused:
                        continue
                    if not same_value(field, r.get(field), fresh[field]):
                        problems.append(
                            f"{key}: the registry's {field} is {fresh[field]!r}, "
                            f"the record's {r.get(field)!r}"
                        )
    for key, docs in sorted(uses().items()):
        if key not in recs:
            problems.append(
                f"@{key} is cited in {', '.join(sorted(set(docs)))} but has no record in references/"
            )
            continue
        rows = claims(key)
        for doc in sorted(set(docs)):
            if doc not in rows:
                problems.append(f"{key}: cited in {doc}, but its notes.md does not say what for")
        for doc, checked in rows.items():
            if not checked.lower().startswith("yes"):
                problems.append(
                    f"{key}: the claim in {doc} is not checked against the filed copy ({checked})"
                )
    expected = (
        "% Written by scripts/references.py from references/*/source.json: do not edit.\n\n"
        + "\n".join(bibentry(r) for r in [recs[k] for k in sorted(recs)])
    )
    if not BIB.exists() or BIB.read_text(encoding="utf-8").replace("\r\n", "\n") != expected:
        problems.append(
            "references.bib is not what the records give: run `python scripts/references.py bib`"
        )
    for p in problems:
        print("PROBLEM:", p)
    for t in todo:
        print("note:   ", t)
    print(
        f"{len(recs)} records checked"
        + (" online" if online else "")
        + ": "
        + (
            "every source has a link and a filed copy, and every claim is recorded as checked against it."
            if not problems
            else f"{len(problems)} problems."
        )
        + (
            f" ({len(todo)} filed {'copy is' if len(todo) == 1 else 'copies are'} recorded but not on this machine,"
            " so not compared with the record: normal in a fresh copy, since copies stay out of git.)"
            if todo
            else ""
        )
    )
    return 1 if problems else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or sys.argv[1] not in {"add", "file", "bib", "check"}:
        print(__doc__)
        return 2
    REFS.mkdir(exist_ok=True)
    return {"add": cmd_add, "file": cmd_file, "bib": cmd_bib, "check": cmd_check}[sys.argv[1]](
        sys.argv[2:]
    )


if __name__ == "__main__":
    sys.exit(main())
