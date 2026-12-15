"""Helper: the course's plan, course.yml, written out as the tables and lists
the pages include, and checked.

course.yml holds the module, its outcomes and marking criteria, its days, and
each day's sessions with their 15-minute blocks. Pages quote single values
from it while Quarto builds ({{< meta course.hand-in >}}); everything that is
a table or a list is written here, as files the pages include:

  week1/dayN-*/<session>/_blocks.qmd   each session's blocks (Q1, Q2... and times worked out)
  week1/dayN-*/<session>/_session.qmd  its time, summary, outcome and evidence
  week1/dayN-*/index.qmd               each day's page
  week1/_timetable.qmd                 the week's timetable
  week1/_days.qmd, _week.qmd           the week's days, for the week's page and the home page
  design/_session-map.qmd              each session's outcome, evidence, prerequisite and risk
  design/_outcomes-map.qmd             each outcome: where it is developed and assessed
  design/_themes.qmd                   each session's teaching type, assessment and themes
  handbook/_module-outcomes.qmd        the module's outcomes
  handbook/_programme-outcomes.qmd     the programme's outcomes
  _downloads.qmd                       every document in every format
  _bundles.qmd                         the downloads page's code and pack sections
  glossary/_glossary.qmd, _notation.qmd  the glossary and notation, each entry with
                                       the session that introduces it
  _quarto.yml                          the sidebar's sessions, if it marks where they go
  week1/figures/                       the learning-type charts, their table and alt texts

    python scripts/plan.py            write them all; commit what it writes
    python scripts/plan.py check      exit 1 if the plan does not add up, a written
                                      file differs from what it gives, or a session
                                      lacks a document or has another title; it
                                      also counts the placeholders left to write
    python scripts/plan.py check --release
                                      the same, and also exit 1 if any session is
                                      still an outline or any placeholder is left
    python scripts/plan.py export     write the plan as an Excel workbook (course-plan.xlsx)
    python scripts/plan.py import [book.xlsx [course.yml]]
                                      write course.yml from a workbook
    python scripts/plan.py report     the plan in numbers: outcomes, load, acquisition
    python scripts/plan.py new D2-L1  scaffold a session's documents from the plan
                                      (never over an existing file), with a
                                      marker, a section and a placeholder per block

The build never runs this: it needs only the files written here, so the
course builds with Quarto alone. It stops on a plan that does not add up: blocks that do not fill
their session, sessions that overlap, an unknown learning type or outcome.
"""

import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "course.yml"
QUARTO = ROOT / "_quarto.yml"
FIGURES = ROOT / "week1" / "figures"
GENERATED = "<!-- Written by scripts/plan.py from course.yml: do not edit. -->"
BEGIN, END = "# >>> sessions: written by scripts/plan.py from course.yml", "# <<< sessions"

# The six types of the ABC learning design, in its order, with the Okabe-Ito
# colours (distinguishable with colour-vision deficiency).
TYPES = {
    "Acquisition": "#0072B2",
    "Discussion": "#E69F00",
    "Practice": "#009E73",
    "Collaboration": "#CC79A7",
    "Investigation": "#56B4E9",
    "Production": "#D55E00",
}
KINDS = {  # the letters of a session's ID: what it is called, its usual length, its documents
    "IN": ("Introduction", "lecture", 60, ["notes", "slides"]),
    "L": ("Lecture", "lecture", 60, ["notes", "slides"]),
    "B": ("Lab", "lab", 120, ["workbook"]),
    "CS": ("Case study", "case study", 120, ["brief"]),
}
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


# ------------------------------------------------------------------ the plan


def clock(v):
    """A time as "HH:MM". YAML 1.1 (Python) reads an unquoted 10:30 as 630."""
    if isinstance(v, int):
        return f"{v // 60:02d}:{v % 60:02d}"
    return str(v)


def minutes(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def hhmm(n):
    return f"{n // 60:02d}:{n % 60:02d}"


def kind(s):
    code = re.match(r"D\d+-([A-Z]+)\d*$", s["id"]).group(1)
    return KINDS[code]


def label(s):
    """Lecture 1, Lab 2, Case study 3, Introduction."""
    name = kind(s)[0]
    n = re.search(r"(\d+)$", s["id"])
    return f"{name} {n.group(1)}" if n and not s["id"].endswith("-IN") else name


def heading(s, short=False):
    """The session's heading: its label and title. short: its short title, if it has
    one, for the sidebar (and so the breadcrumbs), where a long title crowds a phone."""
    title = (s.get("short") if short else None) or s["title"]
    return f"{label(s)}: {title[0].lower() + title[1:] if s['id'].endswith('-IN') else title}"


# The plan's contract: each part's fields, required or optional, and their kinds.
# load() checks it first, so a mistake in course.yml is reported plainly, not as a
# crash later on. Fields not listed (hand-in, when, team...) are free to add.
TEXT, NUMBER, LIST, TIME = "text", "a number", "a list", 'a time, "HH:MM"'
CONTRACT = {
    "course": (
        {"code": TEXT, "title": TEXT, "outcomes": LIST, "criteria": LIST, "days": LIST},
        {
            "programme-outcomes": LIST,
            "themes": LIST,
            "documents": LIST,
            "glossary": LIST,
            "notation": LIST,
        },
    ),
    "outcome": ({"id": TEXT, "text": TEXT}, {}),
    "criterion": ({"name": TEXT, "weight": NUMBER, "outcomes": LIST}, {}),
    "document": ({"title": TEXT, "page": TEXT, "file": TEXT}, {}),
    "day": (
        {
            "day": NUMBER,
            "title": TEXT,
            "folder": TEXT,
            "question": TEXT,
            "goal": TEXT,
            "sessions": LIST,
        },
        {},
    ),
    "session": (
        {
            "id": TEXT,
            "folder": TEXT,
            "title": TEXT,
            "start": TIME,
            "end": TIME,
            "timetable": TEXT,
            "summary": TEXT,
            "achieve": TEXT,
            "evidence": TEXT,
            "blocks": LIST,
        },
        # optional; prerequisite, risk, teaching and assessment are for a module design
        # page only (shown there as a dash if missing)
        {
            "short": TEXT,  # a short title, for the sidebar and the breadcrumbs
            "outcomes": LIST,
            "themes": LIST,
            "status": TEXT,
            "notes": TEXT,
            "prerequisite": TEXT,
            "risk": TEXT,
            "teaching": TEXT,
            "assessment": TEXT,
        },
    ),
    "block": ({"learning": TEXT, "do": TEXT, "have": TEXT}, {"blocks": NUMBER}),
    "glossary entry": ({"term": TEXT, "definition": TEXT, "introduced": TEXT}, {}),
    "notation entry": ({"symbol": TEXT, "meaning": TEXT, "introduced": TEXT}, {}),
}


def kind_problem(value, want):
    """Why a value is not of the kind the contract wants, or None."""
    if want == TEXT and not isinstance(value, (str, int, float)):
        return "should be text"
    if want == NUMBER and (isinstance(value, bool) or not isinstance(value, (int, float))):
        return "should be a number"
    if want == LIST and not isinstance(value, list):
        return "should be a list (lines starting with -)"
    if want == TIME and not (
        isinstance(value, int) or (isinstance(value, str) and re.fullmatch(r"\d\d?:\d\d", value))
    ):
        return 'should be a time in quotes, such as "09:30"'
    return None


def contract_problems(data):
    """Every way course.yml breaks the contract, each with where it is."""
    out = []

    def check(item, part, where):
        if not isinstance(item, dict):
            out.append(f"{where}: should be a set of fields (name: value), not {item!r}")
            return False
        required, optional = CONTRACT[part]
        for field, want in required.items():
            if item.get(field) in (None, ""):
                out.append(f"{where}: missing {field!r} ({want})")
            elif why := kind_problem(item[field], want):
                out.append(f"{where}: {field!r} {why}")
        for field, want in optional.items():
            if item.get(field) not in (None, "") and (why := kind_problem(item[field], want)):
                out.append(f"{where}: {field!r} {why}")
        return True

    if not check(data, "course", "course"):
        return out
    for key, part in (
        ("outcomes", "outcome"),
        ("programme-outcomes", "outcome"),
        ("criteria", "criterion"),
        ("documents", "document"),
        ("glossary", "glossary entry"),
        ("notation", "notation entry"),
    ):
        for i, item in enumerate(data.get(key) or [], 1):
            check(item, part, f"{key}, entry {i}")
    for i, day in enumerate(data.get("days") or [], 1):
        where = f"days, entry {i}" + (f" (day {day.get('day')})" if isinstance(day, dict) else "")
        if not check(day, "day", where):
            continue
        for j, s in enumerate(day.get("sessions") or [], 1):
            sw = f"{where}, session {s.get('id', j) if isinstance(s, dict) else j}"
            if not check(s, "session", sw):
                continue
            for k, b in enumerate(s.get("blocks") or [], 1):
                if check(b, "block", f"{sw}, block {k}") and ":" not in str(b.get("learning", ":")):
                    out.append(
                        f'{sw}, block {k}: learning should be "Type: phase", '
                        f'such as "Practice: apply"'
                    )
    return out


def load():
    raw = yaml.safe_load(PLAN.read_text(encoding="utf-8"))
    data = raw.get("course") if isinstance(raw, dict) else None
    if data is None:
        return {}, ["course.yml: everything goes under one top-level key, course:"]
    broken = contract_problems(data)
    if broken:  # nothing else can be trusted to read the plan
        return data, broken
    problems = []
    outcome_ids = {o["id"] for o in data["outcomes"]} | {
        o["id"] for o in data.get("programme-outcomes", [])
    }
    for day in data["days"]:
        last_end = 0
        for s in day["sessions"]:
            s["start"], s["end"] = clock(s["start"]), clock(s["end"])
            t = minutes(s["start"])
            if t < last_end:
                problems.append(
                    f"{s['id']}: starts at {s['start']}, before the previous session ends"
                )
            for b in s["blocks"]:
                n = b.get("blocks", 1)
                first = (
                    len(
                        [
                            x
                            for x in s["blocks"][: s["blocks"].index(b)]
                            for _ in range(x.get("blocks", 1))
                        ]
                    )
                    + 1
                )
                b["id"] = f"Q{first}" if n == 1 else f"Q{first}–Q{first + n - 1}"
                b["time"] = hhmm(t) if n == 1 else f"{hhmm(t)}–{hhmm(t + 15 * n)}"
                b["minutes"] = 15 * n
                t += 15 * n
                if b["learning"].split(":")[0] not in TYPES:
                    problems.append(f"{s['id']} {b['id']}: unknown learning type {b['learning']!r}")
            if t != minutes(s["end"]):
                problems.append(
                    f"{s['id']}: its blocks end at {hhmm(t)}, the session at {s['end']}"
                )
            last_end = minutes(s["end"])
            for o in s.get("outcomes", []):
                if o not in outcome_ids:
                    problems.append(f"{s['id']}: unknown outcome {o}")
            s["day"] = day
    for c in data["criteria"]:
        for o in c["outcomes"]:
            if o not in outcome_ids:
                problems.append(f"criterion {c['name']!r}: unknown outcome {o}")
    # every day, session and folder is named once in the whole course, however many weeks
    seen = {}
    for day in data["days"]:
        for what, value in (("day number", day["day"]), ("day folder", day["folder"])):
            seen.setdefault((what, value), []).append(f"day {day['day']}")
        for s in day["sessions"]:
            # a session's folder also names its downloads (code-folder-notes.pdf), so it is
            # unique in the whole course, not only in its day
            for what, value in (("session ID", s["id"]), ("session folder", s["folder"])):
                seen.setdefault((what, value), []).append(s["id"])
    for (what, value), users in seen.items():
        if len(users) > 1:
            problems.append(f"the {what} {value!r} is used more than once ({', '.join(users)})")
    return data, problems


def sessions(data):
    return [s for day in data["days"] for s in day["sessions"]]


def docfile(data, s, doc):
    return f"{data['code'].lower()}-{s['folder']}-{doc}"


# ------------------------------------------------------------- the writings


def blocks_file(s):
    rows = [
        f"| {b['id']}, {b['time']} | {b['learning']} | {b['do']} | {b['have']} |"
        for b in s["blocks"]
    ]
    return (
        "\n".join(
            [
                GENERATED,
                f"<!-- {s['id']}'s blocks of 15 minutes, included in its documents and its day's page. -->",
                "",
                "| Block | Learning | What you do | What you will have |",
                "|---------|-----------------|------------------------------------|--------------------------|",
                *rows,
            ]
        )
        + "\n"
    )


def lower(text):
    return text[0].lower() + text[1:] if text else text


def session_file(s):
    return (
        "\n".join(
            [
                GENERATED,
                "",
                f"From {s['start']} to {s['end']}. {s['summary']}",
                "",
                f"By the end, you can {lower(s['achieve'])}",
                "",
                f"You will leave with {lower(s['evidence'])}",
            ]
        )
        + "\n"
    )


def day_page(data, day):
    out = [
        "---",
        f'title: "Day {day["day"]}: {day["title"]}"',
        f'subtitle: "{day["question"]}"',
        "categories: [Overview]",
        "format: coursekit-html",
        "---",
        "",
        GENERATED,
        "",
        f"By the end of the day, you can {day['goal']}.",
        "",
        f"{{{{< include {charts_from(day)}/_day{day['day']}-mix.qmd >}}}}",
        "",
        "Each session below is planned in blocks of 15 minutes: what you do in each, its learning type "
        "and how you engage (after the colon), and what you will have at the end of it.",
        "",
    ]
    for s in day["sessions"]:
        docs = kind(s)[3]
        links = [f"**{s['start']}–{s['end']}**"]
        if "notes" in docs:
            if s.get("notes"):
                title = next(d["title"] for d in data["documents"] if d["page"] == s["notes"])
                up = "../" * (day["folder"].count("/") + 1)
                links.append(f"[Notes: the {title.lower()}]({up}{s['notes']})")
            else:
                links.append(f"[Notes]({s['folder']}/notes.qmd)")
            links.append(f"[Slides]({s['folder']}/slides.qmd)")
        elif "workbook" in docs:
            links.append(f"[Workbook]({s['folder']}/workbook.qmd)")
        else:
            links.append(f"[Brief]({s['folder']}/brief.qmd)")
        if s.get("status") == "outline":
            links.append("*outline*")
        if s.get("browser"):
            links.append("*runs Python in your browser*")
        out += [
            f"# {heading(s)}",
            "",
            " · ".join(links),
            "",
            s["summary"],
            "",
            f"{{{{< include {s['folder']}/_blocks.qmd >}}}}",
            "",
        ]
    return "\n".join(out)


def timetable(data):
    groups = []  # days with the same times share a table
    for day in data["days"]:
        slots = [(s["start"], s["end"]) for s in day["sessions"]]
        for g in groups:
            if g[0] == slots:
                g[1].append(day)
                break
        else:
            groups.append((slots, [day]))
    out = [
        GENERATED,
        "<!-- The week's timetable, included by the week's page and the handbook. -->",
        "",
    ]
    for slots, days in groups:
        out.append("| Day | " + " | ".join(f"{a}–{b}" for a, b in slots) + " |")
        out.append("|---|" + "---|" * len(slots))
        for day in days:
            out.append(
                f"| **{day['day']}: {day['title']}** | "
                + " | ".join(s["timetable"] for s in day["sessions"])
                + " |"
            )
        out.append("")
    lunch = {}
    for day in data["days"]:
        gaps = [
            (minutes(b["start"]) - minutes(a["end"]), a["end"])
            for a, b in zip(day["sessions"], day["sessions"][1:], strict=False)
        ]
        if gaps and max(gaps)[0] >= 45:
            lunch[day["day"]] = max(gaps)[1]
    if lunch:
        usual = Counter(lunch.values()).most_common(1)[0][0]
        others = [f"{t} on day {d}" for d, t in lunch.items() if t != usual]
        out.append(f"Lunch is from {usual}" + (f" ({', '.join(others)})" if others else "") + ".")
    return "\n".join(out) + "\n"


def session_map(data):
    out = [GENERATED, ""]
    for day in data["days"]:
        out += [
            f"## Day {day['day']}: {day['title']}",
            "",
            "| Session | What students achieve | Evidence | MLOs |",
            "|---------|------------------------------------------|----------------------------|-------|",
        ]
        for s in day["sessions"]:
            _, word, usual, _ = kind(s)
            length = minutes(s["end"]) - minutes(s["start"])
            what = word + (f", {length} minutes" if length != usual else "")
            title = heading(s) if s["id"].endswith("-IN") else s["title"]
            out.append(
                f"| **{s['id']}**, {s['start']} | **{title}** ({what}). {s['achieve']} | {s['evidence']} | "
                f"{', '.join(s.get('outcomes') or []) or 'none'} |"
            )
        out += [
            "",
            "| Session | Prerequisite | Risk, and how it is handled |",
            "|----------|---------------------------|----------------------------------|",
        ]
        out += [
            f"| {s['id']} | {s.get('prerequisite') or '–'} | {s.get('risk') or '–'} |"
            for s in day["sessions"]
        ]
        out.append("")
    return "\n".join(out)


def outcomes_map(data):
    out = [
        GENERATED,
        "",
        "| Outcome | Developed in | Assessed by (marking criteria) |",
        "|------------------|----------------------------|--------------------|",
    ]
    for o in data["outcomes"]:
        dev = [s["id"] for s in sessions(data) if o["id"] in (s.get("outcomes") or [])]
        crit = [c["name"] for c in data["criteria"] if o["id"] in c["outcomes"]]
        crit = (
            "; ".join([crit[0]] + [c[0].lower() + c[1:] for c in crit[1:]])
            if crit
            else "not assessed"
        )
        out.append(
            f"| **{o['id']}:** {o['text']} | {', '.join(dev)} ({len(dev)} sessions) | {crit} |"
        )
    return "\n".join(out) + "\n"


def themes_table(data):
    names = data["themes"]
    out = [
        GENERATED,
        "",
        "| Session | Teaching type | Assessment | " + " | ".join(names) + " |",
        "|---|---|---|" + ":-:|" * len(names),
    ]
    for s in sessions(data):
        marks = ["Yes" if t in s.get("themes", []) else "" for t in names]
        out.append(
            f"| {s['id']} | {s.get('teaching') or '–'} | {s.get('assessment') or '–'} | "
            + " | ".join(marks)
            + " |"
        )
    return "\n".join(out) + "\n"


def outcome_list(outcomes, what):
    items = [f"- **{o['id']}:** {o['text']}" for o in outcomes]
    items = [i + ";" for i in items[:-1]] + [items[-1] + "."]
    return "\n".join([GENERATED, f"<!-- {what} -->", "", *items]) + "\n"


def counted(day):
    c = Counter(
        kind(s)[1] if not s["id"].endswith("-IN") else "introduction" for s in day["sessions"]
    )
    parts = []
    for word, plural in [
        ("introduction", "introductions"),
        ("lecture", "lectures"),
        ("lab", "labs"),
        ("case study", "case studies"),
    ]:
        n = c.get(word, 0)
        if n:
            parts.append(
                ("an " + word)
                if n == 1 and word == "introduction"
                else f"{WORDS[n]} {word if n == 1 else plural}"
            )
    return ", ".join(parts)


def days_tables(data):
    week = [
        GENERATED,
        "",
        "| Day | Theme | The day's question | By the end of the day, you can |",
        "|---|---|---|---|",
    ]
    home = [GENERATED, "", "| Day | Theme | Sessions |", "|---|---|---|"]
    for day in data["days"]:
        rel = day["folder"].split("/", 1)[1]
        week.append(
            f"| {day['day']} | [{day['title']}]({rel}/index.qmd) | {day['question']} | {day['goal']} |"
        )
        home.append(
            f"| {day['day']} | [{day['title']}]({day['folder']}/index.qmd) | {counted(day)} |"
        )
    return "\n".join(week) + "\n", "\n".join(home) + "\n"


def downloads(data):
    """Every document in every format. Each link also has a full name for screen
    readers ("D1-L1 notes, PDF"), since "PDF" alone means little out of context."""
    out = [GENERATED, "", "| Document | Web | PDF | Word | PowerPoint |", "|---|---|---|---|---|"]

    def link(text, href, name):
        return f'[{text}]({href}){{aria-label="{name}, {text}"}}'

    def slides_row(s, path):
        f = f"{path}/{docfile(data, s, 'slides')}"
        note = " (outline)" if s.get("status") == "outline" else ""
        name = f"{s['id']} slides"
        return (
            f"| {s['id']} slides{note} | {link('web', f'{path}/slides.qmd', name)} | {link('PDF', f + '.pdf', name)} | | "
            f"{link('PowerPoint', f + '.pptx', name)} |"
        )

    for d in data["documents"]:
        name = d["title"]
        out.append(
            f"| {d['title']} | {link('web', d['page'], name)} | {link('PDF', d['file'] + '.pdf', name)} | "
            f"{link('Word', d['file'] + '.docx', name)} | |"
        )
        for s in sessions(data):
            if s.get("notes") == d["page"]:
                out.append(slides_row(s, f"{s['day']['folder']}/{s['folder']}"))
    for s in sessions(data):
        if s.get("notes"):
            continue
        path = f"{s['day']['folder']}/{s['folder']}"
        for doc in kind(s)[3]:
            if doc == "slides":
                out.append(slides_row(s, path))
                continue
            f = f"{path}/{docfile(data, s, doc)}"
            note = " (outline)" if s.get("status") == "outline" else ""
            name = f"{s['id']} {doc}"
            out.append(
                f"| {s['id']} {s['title']}{note} | {link('web', f'{path}/{doc}.qmd', name)} | "
                f"{link('PDF', f + '.pdf', name)} | {link('Word', f + '.docx', name)} | |"
            )
    return "\n".join(out) + "\n"


def bundles(data):
    """The downloads page's sections for the course's code (if it has any) and
    its handover pack, whose file names come from the course's code."""
    code = data["code"].lower()
    first = [d["title"].lower() for d in data.get("documents", [])][:2]
    has_code = any(
        (ROOT / s["day"]["folder"] / s["folder"] / "materials").exists() for s in sessions(data)
    )
    out = [GENERATED, ""]
    if has_code:
        out += [
            "# The course's code",
            "",
            f"[Download the code](downloads/{code}-code.zip): the labs' and case studies' code, tests and",
            "data, in the course's own folders, with the Python packages they need",
            "(`requirements.txt`). Each page that uses it says which folder to open.",
            "",
        ]
    out += [
        "# The whole course as one pack",
        "",
        f"[Download the pack](downloads/{code}-review-and-handover-pack.zip): every document as Word,",
        "PowerPoint and PDF, in folders that follow the course, with the module's own",
        "documents first"
        + (f" ({' and '.join(first)})" if first else "")
        + (", and the course's code" if has_code else "")
        + ". It is rebuilt with every release of the course.",
        "",
    ]
    return "\n".join(out)


def sidebar(data, text):
    """_quarto.yml with the sidebar's weeks, days and sessions written between the
    markers: a section per week folder (week1/, week2/, ...), a section per day."""
    i, j = text.index(BEGIN), text.index(END)
    indent = text[text.rindex("\n", 0, i) + 1 : i]
    lines = [BEGIN]
    weeks = defaultdict(list)
    for day in data["days"]:
        weeks[day["folder"].split("/")[0]].append(day)
    for week, days in weeks.items():
        n = re.sub(r"\D", "", week)
        lines.append(f'- section: "{"Week " + n if n else week}"')
        if (ROOT / week / "index.qmd").exists():
            lines.append(f"  href: {week}/index.qmd")
        lines.append("  contents:")
        for day in days:
            lines += [
                f'    - section: "Day {day["day"]}: {day["title"]}"',
                f"      href: {day['folder']}/index.qmd",
                "      contents:",
            ]
            for s in day["sessions"]:
                if s.get("notes"):
                    continue  # its notes are a module document, already in the sidebar
                doc = kind(s)[3][0]
                lines += [
                    f"        - href: {day['folder']}/{s['folder']}/{doc}.qmd",
                    f'          text: "{heading(s, short=True)}"',
                ]
    lines.append(END)
    return text[:i] + ("\n" + indent).join(lines) + text[j + len(END) :]


def minutes_by_day(data):
    by_day = defaultdict(lambda: defaultdict(int))
    for s in sessions(data):
        for b in s["blocks"]:
            by_day[s["day"]["day"]][b["learning"].split(":")[0]] += b["minutes"]
    return by_day


def abc_table(by_day):
    days = sorted(by_day)
    total = {k: sum(by_day[d].get(k, 0) for d in days) for k in TYPES}
    whole = sum(total.values())
    lines = [
        GENERATED,
        "",
        "| Learning type | " + " | ".join(f"Day {d}" for d in days) + " | Week | Share |",
        "|---|" + "---:|" * (len(days) + 2),
    ]
    for k in TYPES:
        lines.append(
            f"| {k} | "
            + " | ".join(str(by_day[d].get(k, 0)) for d in days)
            + f" | {total[k]} | {100 * total[k] / whole:.0f}% |"
        )
    lines.append(
        "| **Total (minutes)** | "
        + " | ".join(f"**{sum(by_day[d].values())}**" for d in days)
        + f" | **{whole}** | |"
    )
    return "\n".join(lines) + "\n"


def charts_from(day):
    """The path from a day's page to the charts' folder, wherever the day is (week 2's too)."""
    return os.path.relpath(FIGURES, ROOT / day["folder"]).replace(os.sep, "/")


def day_alt(day, mins):
    d = day["day"]
    values = ", ".join(f"{k} {mins[k]} minutes" for k in TYPES if mins.get(k))
    return (
        GENERATED + "\n\n" + f"![]({charts_from(day)}/day{d}-mix){{fig-alt=\"How day {d}'s "
        f'{sum(mins.values())} minutes divide between the learning types: {values}."}}\n'
    )


def writings(data):
    """Every file this writes, as {path: text}."""
    files = {}
    for day in data["days"]:
        files[ROOT / day["folder"] / "index.qmd"] = day_page(data, day)
        for s in day["sessions"]:
            files[ROOT / day["folder"] / s["folder"] / "_blocks.qmd"] = blocks_file(s)
            files[ROOT / day["folder"] / s["folder"] / "_session.qmd"] = session_file(s)
    files[ROOT / "week1" / "_timetable.qmd"] = timetable(data)
    files[ROOT / "week1" / "_days.qmd"], files[ROOT / "_week.qmd"] = days_tables(data)
    files[ROOT / "design" / "_session-map.qmd"] = session_map(data)
    files[ROOT / "design" / "_outcomes-map.qmd"] = outcomes_map(data)
    files[ROOT / "design" / "_themes.qmd"] = themes_table(data)
    files[ROOT / "handbook" / "_module-outcomes.qmd"] = outcome_list(
        data["outcomes"],
        "The module's outcomes, included in the handbook and the course introduction's slides.",
    )
    files[ROOT / "handbook" / "_programme-outcomes.qmd"] = outcome_list(
        data["programme-outcomes"], "The programme's outcomes, included in the handbook."
    )
    files[ROOT / "_downloads.qmd"] = downloads(data)
    files[ROOT / "_bundles.qmd"] = bundles(data)
    if data.get("glossary") or data.get("notation"):
        files[ROOT / "glossary" / "_glossary.qmd"], files[ROOT / "glossary" / "_notation.qmd"] = (
            words_tables(data)
        )
    quarto = QUARTO.read_text(encoding="utf-8")
    if BEGIN in quarto:  # a course with a sidebar marks where its sessions go
        files[QUARTO] = sidebar(data, quarto)
    by_day = minutes_by_day(data)
    files[ROOT / "design" / "_abc-analysis.qmd"] = abc_table(by_day)
    for d in sorted(by_day):
        day = next(x for x in data["days"] if x["day"] == d)
        files[FIGURES / f"_day{d}-mix.qmd"] = day_alt(day, by_day[d])
    # A shared table is written only if a page includes it: a course without a
    # module design or a glossary page gets no tables for them.
    used = " ".join(
        f.read_text(encoding="utf-8")
        for f in ROOT.rglob("*.qmd")
        if not {"_site", "_extensions", ".quarto"} & set(f.relative_to(ROOT).parts)
    )
    session_folders = {
        ROOT / day["folder"] / se["folder"] for day in data["days"] for se in day["sessions"]
    }
    keep = {}
    for path, text in files.items():
        always = (
            path == QUARTO
            or path.name == "index.qmd"
            or path.parent in session_folders
            or path.parent == FIGURES
        )
        if always or f"{path.name} >}}}}" in used:
            keep[path] = text
    return keep, by_day


# ---------------------------------------------------------------- scaffold

PLACEHOLDER = "*To write:*"
DOCWORD = {"notes": "notes", "workbook": "workbook", "brief": "brief", "slides": "slides"}
CATEGORY = {"L": "Lecture", "IN": "Lecture", "B": "Lab", "CS": "Case study"}


def front(data, s, doc):
    """A session document's front matter: its title, type, downloads and file names."""
    code = re.match(r"D\d+-([A-Z]+)", s["id"]).group(1)
    day = s["day"]["day"]
    what = label(s)[0].lower() + label(s)[1:]
    out = docfile(data, s, doc)
    if doc == "slides":
        lines = [
            "---",
            f'title: "{s["title"]}"',
            f'subtitle: "Day {day}, {what}"',
            "format:",
            "  coursekit-revealjs: default",
            "  coursekit-beamer:",
            f"    output-file: {out}",
            "  coursekit-pptx:",
            f"    output-file: {out}",
            "---",
        ]
        return "\n".join(lines)
    status = "outline" if s.get("status") == "outline" else DOCWORD[doc]
    links = [
        ("PDF", f"{out}.pdf", "file-earmark-pdf"),
        ("Word", f"{out}.docx", "file-earmark-word"),
    ]
    folder = ROOT / s["day"]["folder"] / s["folder"]
    if (folder / "materials").exists():
        up = "../" * (s["day"]["folder"].count("/") + 2)
        links.append(
            (
                "Code and data (zip)",
                f"{up}downloads/{data['code'].lower()}-code.zip",
                "file-earmark-zip",
            )
        )
    if doc == "notes":
        sl = docfile(data, s, "slides")
        links += [
            ("Slides", "slides.html", "easel"),
            ("Slides: PDF", f"{sl}.pdf", "file-earmark-pdf"),
            ("Slides: PowerPoint", f"{sl}.pptx", "file-earmark-ppt"),
        ]
    lines = [
        "---",
        f'title: "{s["title"]}"',
        f'subtitle: "Day {day}, {what}: {status}"',
        f"categories: [{CATEGORY[code]}]",
        "number-sections: true",
        "other-links:",
    ]
    for text, href, icon in links:
        lines += [f'  - text: "{text}"', f"    href: {href}", f"    icon: {icon}"]
    lines += [
        "format:",
        "  coursekit-html: default",
        "  coursekit-pdf:",
        f"    output-file: {out}",
        "  coursekit-docx:",
        f"    output-file: {out}",
        "---",
    ]
    return "\n".join(lines)


def scaffold(data, s, doc):
    """A new document for a session: its frame from the plan, with placeholders to write."""
    if doc == "slides":
        items = [
            f"- **{b['id']} · {b['learning'].split(':')[0]}:** {lower(b['do'])}"
            for b in s["blocks"]
        ]
        body = [
            "",
            "## This session",
            "",
            *items,
            "",
            "Each block is 15 minutes; the notes give each in full.",
            "",
        ]
        for b in s["blocks"]:
            body += [f"## {b['do']}", "", f"- {PLACEHOLDER} {lower(b['have'])}", ""]
        return front(data, s, doc) + "\n" + "\n".join(body)
    word = {"notes": "notes and slides", "workbook": "workbook", "brief": "brief"}[doc]
    verb = "are" if doc == "notes" else "is"
    body = [
        "",
        '::: {.callout-note title="An outline"}',
        f"This session is planned, not yet written: its plan is complete, but its {word} {verb} not.",
        ":::",
        "",
        "{{< include _session.qmd >}}",
        "",
        "# This session",
        "",
        "The session's plan, in blocks of 15 minutes:",
        "",
        "{{< include _blocks.qmd >}}",
        "",
    ]
    for b in s["blocks"]:
        body += [
            f"# {b['do']}",
            "",
            '::: {.block custom-style="Block marker"}',
            f"**{b['id']} · {b['learning']} · {b['time']}** · {b['do']}",
            ":::",
            "",
            f"{PLACEHOLDER} what students do, and what they will have: {lower(b['have'])}.",
            "",
        ]
    return front(data, s, doc) + "\n" + "\n".join(body)


def documents(s):
    """The documents a session has in its own folder."""
    return [d for d in kind(s)[3] if not (d == "notes" and s.get("notes"))]


def new(data, ids):
    """Write the documents of the sessions named; never over an existing file."""
    found = {s["id"]: s for s in sessions(data)}
    for sid in ids:
        if sid not in found:
            print(f"{sid}: not in course.yml: add it there first.")
            return 1
        s = found[sid]
        folder = ROOT / s["day"]["folder"] / s["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        for doc in documents(s):
            f = folder / f"{doc}.qmd"
            if f.exists():
                print(f"kept   {f.relative_to(ROOT).as_posix()} (it exists)")
                continue
            f.write_text(scaffold(data, s, doc), encoding="utf-8")
            print(f"wrote  {f.relative_to(ROOT).as_posix()}")
    print(
        "Then run python scripts/plan.py, to write the sessions' blocks and the pages that list them."
    )
    return 0


def session_problems(data):
    """Each session has its documents, with the plan's title; and what is left to write."""
    problems, left = [], {}
    for s in sessions(data):
        folder = ROOT / s["day"]["folder"] / s["folder"]
        for doc in documents(s):
            f = folder / f"{doc}.qmd"
            rel = f.relative_to(ROOT).as_posix()
            if not f.exists():
                problems.append(f"{rel}: missing (python scripts/plan.py new {s['id']})")
                continue
            text = f.read_text(encoding="utf-8")
            m = re.search(r'^title: "(.*)"$', text, re.M)
            if not m or m.group(1) != s["title"]:
                problems.append(
                    f"{rel}: its title is {m.group(1) if m else None!r}, the plan's {s['title']!r}"
                )
            if docfile(data, s, doc) not in text:
                problems.append(f"{rel}: its file name is not {docfile(data, s, doc)}")
            n = text.count(PLACEHOLDER)
            if n:
                left[rel] = n
            elif 'title="An outline"' in text:
                problems.append(
                    f"{rel}: nothing is left to write, but it still says it is an outline: "
                    "delete its 'An outline' note (and the session's status: outline in course.yml)"
                )
    # a day page written by plan.py for a day the plan no longer has (a renamed or removed day)
    days = {(ROOT / day["folder"] / "index.qmd").resolve() for day in data["days"]}
    for page in ROOT.glob("week*/*/index.qmd"):
        if page.resolve() not in days and "Written by scripts/plan.py" in page.read_text(
            encoding="utf-8"
        ):
            problems.append(
                f"{page.relative_to(ROOT).as_posix()}: a day page for a day no longer in the plan "
                "(renamed or removed): delete it, with its folder if nothing else is in it"
            )
    return problems, left


# ------------------------------------------------- alignment, load, words


def alignment_problems(data):
    """Every outcome developed and assessed; weights add up; the brief agrees."""
    problems = []
    for o in data["outcomes"]:
        if not any(o["id"] in (s.get("outcomes") or []) for s in sessions(data)):
            problems.append(f"{o['id']}: no session develops it")
        if not any(o["id"] in c["outcomes"] for c in data["criteria"]):
            problems.append(f"{o['id']}: no marking criterion assesses it")
    total = sum(c["weight"] for c in data["criteria"])
    if total != 100:
        problems.append(f"the marking criteria's weights add up to {total}, not 100")
    brief = data.get("brief")
    if brief:
        text = (ROOT / brief).read_text(encoding="utf-8")
        found = {
            m.group(1): (int(m.group(2)), [x.strip() for x in m.group(3).split(",")])
            for m in re.finditer(r"^\| (?:\*\*)?(.+?)(?:\*\*)? \((\d+)%, ([^)]*)\) \|", text, re.M)
        }
        for c in data["criteria"]:
            if found.get(c["name"]) != (c["weight"], c["outcomes"]):
                problems.append(
                    f"{brief}: its criterion {c['name']!r} is {found.get(c['name'])}, "
                    f"the plan's ({c['weight']}, {c['outcomes']})"
                )
        for name in set(found) - {c["name"] for c in data["criteria"]}:
            problems.append(f"{brief}: criterion {name!r} is not in the plan")
    return problems


def word_problems(data):
    """Each glossary term and symbol is introduced by a session whose documents use it."""
    problems = []
    found = {s["id"]: s for s in sessions(data)}
    for group, key in (("glossary", "term"), ("notation", "symbol")):
        for item in data.get(group, []):
            s = found.get(item["introduced"])
            if not s:
                problems.append(
                    f"{group} {item[key]!r}: introduced in {item['introduced']}, which is not a session"
                )
                continue
            folder = ROOT / s["day"]["folder"] / s["folder"]
            text = " ".join(
                f.read_text(encoding="utf-8")
                for f in folder.glob("*.qmd")
                if not f.name.startswith("_")
            )
            needle = item.get("appears", item[key])
            if needle.lower() not in text.lower():
                problems.append(
                    f"{group} {item[key]!r}: not found in {s['id']}'s documents, which introduce it"
                )
    return problems


def words_tables(data):
    """The glossary and the notation, as tables, each entry with the session that introduces it."""
    found = {s["id"]: s for s in sessions(data)}

    def where(sid):
        s = found[sid]
        return f"{sid}, {label(s).lower()} on day {s['day']['day']}"

    gloss = [GENERATED, "", "| Term | Meaning | Introduced in |", "|---|---|---|"]
    gloss += [
        f"| **{g['term']}** | {g['definition']} | {where(g['introduced'])} |"
        for g in sorted(data.get("glossary", []), key=lambda g: g["term"].lower())
    ]
    notation = [GENERATED, "", "| Symbol | Meaning | Unit | Introduced in |", "|---|---|---|---|"]
    notation += [
        f"| {n['symbol']} | {n['meaning']} | {n.get('unit') or '–'} | {where(n['introduced'])} |"
        for n in data.get("notation", [])
    ]
    return "\n".join(gloss) + "\n", "\n".join(notation) + "\n"


def report(data):
    """The plan in numbers: outcomes, load by day, and the longest acquisition."""
    print("Outcomes:")
    for o in data["outcomes"]:
        dev = [s for s in sessions(data) if o["id"] in (s.get("outcomes") or [])]
        crit = [c for c in data["criteria"] if o["id"] in c["outcomes"]]
        days = sorted({s["day"]["day"] for s in dev})
        print(
            f"  {o['id']}: {len(dev)} sessions, on days {', '.join(map(str, days))}; "
            f"assessed by {', '.join(c['name'] for c in crit)} ({sum(c['weight'] for c in crit)}% of the marks touch it)"
        )
    print("Load:")
    for day in data["days"]:
        mins = sum(minutes(s["end"]) - minutes(s["start"]) for s in day["sessions"])
        first, last = day["sessions"][0]["start"], day["sessions"][-1]["end"]
        print(
            f"  day {day['day']}: {mins / 60:.1f} hours taught, {first} to {last}, {len(day['sessions'])} sessions"
        )
    longest = max(
        (
            (sum(b["minutes"] for b in run), s["id"])
            for s in sessions(data)
            for run in runs(s["blocks"], "Acquisition")
        ),
        default=(0, ""),
    )
    print(f"Longest acquisition without a break in type: {longest[0]} minutes ({longest[1]})")


def runs(blocks, kind_name):
    run = []
    for b in blocks + [None]:
        if b and b["learning"].startswith(kind_name):
            run.append(b)
        else:
            if run:
                yield run
            run = []


# ------------------------------------------------------------------- Excel

WORKBOOK = ROOT / "course-plan.xlsx"
# charts without the time they were made, so a run that changes nothing changes no file
STAMPLESS = {"pdf": {"CreationDate": None}, "png": {"Software": None}}
MODULE_KEYS = ["code", "title", "programme", "level", "credits", "when", "team", "hand-in", "brief"]
SESSION_KEYS = [
    "day",
    "id",
    "folder",
    "title",
    "short",
    "timetable",
    "start",
    "end",
    "status",
    "browser",
    "notes",
    "summary",
    "achieve",
    "evidence",
    "outcomes",
    "prerequisite",
    "risk",
    "teaching",
    "assessment",
    "themes",
]
LISTS = {"outcomes", "themes"}  # cells holding a comma-separated list
DAY_KEYS = ["day", "folder", "title", "question", "goal"]
BLOCK_KEYS = ["blocks", "learning", "do", "have"]
PLAN_PARTS = [
    "programme-outcomes",
    "outcomes",
    "criteria",
    "themes",
    "documents",
    "days",
    "glossary",
    "notation",
]  # the parts with a sheet of their own


def extra_keys(items, known):
    """Fields an author added beyond the known ones: each gets its own column."""
    return sorted({k for x in items for k in x if k not in known})


def plain(data):
    """The plan as course.yml holds it: no worked-out fields, no back-links."""
    out = {k: v for k, v in data.items() if k != "days"}
    out["days"] = []
    for day in data["days"]:
        d = {k: v for k, v in day.items() if k != "sessions"}
        d["sessions"] = []
        for s in day["sessions"]:
            x = {k: v for k, v in s.items() if k not in ("day", "blocks")}
            x["blocks"] = [
                {k: v for k, v in b.items() if k not in ("id", "time", "minutes")}
                for b in s["blocks"]
            ]
            d["sessions"].append(x)
        out["days"].append(d)
    return out


def export_xlsx(data, path):
    """The plan as a workbook, a sheet per part, for authors who plan in Excel."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    grey = PatternFill("solid", fgColor="EEEEEE")

    def sheet(name, header, rows, worked=()):
        ws = wb.create_sheet(name)
        ws.append(header)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append(["" if v is None else v for v in r])
        for i, h in enumerate(header, start=1):
            letter = ws.cell(1, i).column_letter
            ws.column_dimensions[letter].width = min(
                60, max(10, max(len(str(c.value or "")) for c in ws[letter]) + 2)
            )
            if h in worked:  # worked out by plan.py: shown, never read back
                for c in ws[letter]:
                    c.fill = grey
        ws.freeze_panes = "A2"
        return ws

    wb.remove(wb.active)
    module_keys = MODULE_KEYS + extra_keys([data], MODULE_KEYS + PLAN_PARTS)
    sheet("Module", ["key", "value"], [[k, data.get(k)] for k in module_keys])
    sheet(
        "Outcomes",
        ["level", "id", "text"],
        [["programme", o["id"], o["text"]] for o in data.get("programme-outcomes", [])]
        + [["module", o["id"], o["text"]] for o in data["outcomes"]],
    )
    sheet(
        "Criteria",
        ["name", "weight", "outcomes"],
        [[c["name"], c["weight"], ", ".join(c["outcomes"])] for c in data["criteria"]],
    )
    sheet("Themes", ["theme"], [[t] for t in data["themes"]])
    sheet(
        "Documents",
        ["title", "page", "file"],
        [[d["title"], d["page"], d["file"]] for d in data["documents"]],
    )
    day_keys = DAY_KEYS + extra_keys(data["days"], DAY_KEYS + ["sessions"])
    sheet("Days", day_keys, [[d.get(k) for k in day_keys] for d in data["days"]])
    session_keys = SESSION_KEYS + extra_keys(sessions(data), SESSION_KEYS + ["blocks"])
    rows = []
    for s in sessions(data):
        row = []
        for k in session_keys:
            v = s["day"]["day"] if k == "day" else s.get(k)
            row.append(", ".join(v) if k in LISTS and isinstance(v, list) else v)
        rows.append(row)
    sheet("Sessions", session_keys, rows)
    all_blocks = [b for s in sessions(data) for b in s["blocks"]]
    block_extra = extra_keys(all_blocks, BLOCK_KEYS + ["id", "time", "minutes"])
    rows = [
        [
            s["id"],
            b.get("blocks", 1),
            b["learning"].split(":")[0].strip(),
            b["learning"].split(":", 1)[1].strip(),
            b["do"],
            b["have"],
            b["id"],
            b["time"],
        ]
        + [b.get(k) for k in block_extra]
        for s in sessions(data)
        for b in s["blocks"]
    ]
    ws = sheet(
        "Blocks",
        [
            "session",
            "blocks",
            "type",
            "phase",
            "do",
            "have",
            "block (worked out)",
            "time (worked out)",
        ]
        + block_extra,
        rows,
        worked=("block (worked out)", "time (worked out)"),
    )
    dv = DataValidation(type="list", formula1='"' + ",".join(TYPES) + '"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"C2:C{max(2, ws.max_row + 200)}")
    sheet(
        "Glossary",
        ["term", "definition", "introduced", "appears"],
        [
            [g["term"], g["definition"], g["introduced"], g.get("appears")]
            for g in data.get("glossary", [])
        ],
    )
    sheet(
        "Notation",
        ["symbol", "meaning", "unit", "introduced", "appears"],
        [
            [n["symbol"], n["meaning"], n.get("unit"), n["introduced"], n.get("appears")]
            for n in data.get("notation", [])
        ],
    )
    wb.properties.creator = "coursekit plan.py"
    wb.save(path)


def import_xlsx(path):
    """A plan from a workbook made by export_xlsx (or filled in by hand)."""
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)

    def rows(name):
        ws = wb[name]
        header = [c.value for c in ws[1]]
        for r in ws.iter_rows(min_row=2, values_only=True):
            if any(v not in (None, "") for v in r):
                yield {h: v for h, v in zip(header, r, strict=False) if h and v not in (None, "")}

    def as_list(v):
        return [x.strip() for x in str(v).split(",") if x.strip()] if v else []

    def text(v):
        if hasattr(v, "strftime"):  # Excel made a time of "09:30"
            return v.strftime("%H:%M")
        return v

    module = {r["key"]: r["value"] for r in rows("Module") if "value" in r}
    data = {k: module[k] for k in MODULE_KEYS if k in module}
    data.update({k: v for k, v in module.items() if k not in MODULE_KEYS})  # added fields
    outs = list(rows("Outcomes"))
    data["programme-outcomes"] = [
        {"id": o["id"], "text": o["text"]} for o in outs if o.get("level") == "programme"
    ]
    data["outcomes"] = [
        {"id": o["id"], "text": o["text"]} for o in outs if o.get("level") == "module"
    ]
    data["criteria"] = [
        {"name": c["name"], "weight": int(c["weight"]), "outcomes": as_list(c["outcomes"])}
        for c in rows("Criteria")
    ]
    data["themes"] = [t["theme"] for t in rows("Themes")]
    data["documents"] = [dict(d) for d in rows("Documents")]
    data["days"] = [
        {
            "day": int(d["day"]),
            "folder": d["folder"],
            "title": d["title"],
            "question": d["question"],
            "goal": d["goal"],
            **{k: v for k, v in d.items() if k not in DAY_KEYS},  # added fields
            "sessions": [],
        }
        for d in rows("Days")
    ]
    byday = {d["day"]: d for d in data["days"]}
    found = {}
    for r in rows("Sessions"):
        s = {}
        for k in SESSION_KEYS[1:] + [k for k in r if k not in SESSION_KEYS]:  # added fields last
            if k in r:
                v = text(r[k])
                s[k] = as_list(v) if k in LISTS else (bool(v) if k == "browser" else v)
        s.setdefault("outcomes", [])
        s["blocks"] = []
        byday[int(r["day"])]["sessions"].append(s)
        found[s["id"]] = s
    for b in rows("Blocks"):
        blk = {"learning": f"{b['type']}: {b['phase']}", "do": b["do"], "have": b["have"]}
        if int(b.get("blocks", 1)) != 1:
            blk = {"blocks": int(b["blocks"]), **blk}
        known = {"session", "blocks", "type", "phase", "do", "have"}
        blk.update({k: v for k, v in b.items() if k not in known and "(worked out)" not in k})
        found[b["session"]]["blocks"].append(blk)
    for group, keys in (
        ("Glossary", ["term", "definition", "introduced", "appears"]),
        ("Notation", ["symbol", "meaning", "unit", "introduced", "appears"]),
    ):
        items = [{k: r[k] for k in keys if k in r} for r in rows(group)]
        if items:
            data[group.lower()] = items
    return data


def dump_yaml(data):
    """course.yml's text for a plan, as plan.py import writes it."""
    import re as _re

    order = [
        "code",
        "title",
        "programme",
        "level",
        "credits",
        "when",
        "team",
        "hand-in",
        "brief",
        "programme-outcomes",
        "outcomes",
        "criteria",
        "themes",
        "documents",
        "days",
        "glossary",
        "notation",
    ]
    order += [k for k in data if k not in order]  # added fields, after the known ones
    body = yaml.safe_dump(
        {"course": {k: data[k] for k in order if k in data}},
        sort_keys=False,
        allow_unicode=True,
        width=100,
    )
    body = _re.sub(r"^(\s+(?:start|end): )'?(\d\d:\d\d)'?$", r'\1"\2"', body, flags=_re.M)
    return "# The course's plan, imported from a workbook by scripts/plan.py import.\n" + body


def plan_differences(a, b, where="course"):
    """Where two plans differ, field by field (empty fields aside), as readable paths."""
    empty = (None, "", [], False)
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in list(a) + [k for k in b if k not in a]:
            va, vb = a.get(k), b.get(k)
            if va in empty and vb in empty:
                continue
            name = va.get("id", k) if isinstance(va, dict) else k
            out += plan_differences(va, vb, f"{where}.{name}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            label = x.get("id") or x.get("day") or i + 1 if isinstance(x, dict) else i + 1
            out += plan_differences(x, y, f"{where}[{label}]")
        return out
    return [] if a == b else [f"{where}: {a!r} -> {b!r}"]


def same_plan(a, b):
    """Two plans equal in substance (empty fields and list formatting aside)."""

    def norm(x):
        if isinstance(x, dict):
            return {k: norm(v) for k, v in x.items() if v not in (None, "", [], False)}
        if isinstance(x, list):
            return [norm(v) for v in x]
        return x

    return norm(a) == norm(b)


# ------------------------------------------------------------------ charts


def charts(by_day):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    have = {f.name for f in font_manager.fontManager.ttflist}
    font = next(
        (f for f in ("Calibri", "Carlito") if f in have), "sans-serif"
    )  # the documents' font
    plt.rcParams.update({"font.family": font, "font.size": 10})
    FIGURES.mkdir(parents=True, exist_ok=True)
    for d, mins in sorted(by_day.items()):
        total = sum(mins.values())
        fig, ax = plt.subplots(figsize=(7, 0.9))
        left = 0
        for k, colour in TYPES.items():
            m = mins.get(k, 0)
            if not m:
                continue
            ax.barh(0, m, left=left, color=colour, height=0.6)
            share = 100 * m / total
            if share >= 6:
                ax.text(
                    left + m / 2,
                    0,
                    f"{k}\n{share:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=8 if share >= 10 else 6.5,
                    color="white" if k in ("Acquisition", "Production") else "black",
                )
            left += m
        ax.set_xlim(0, total)
        ax.axis("off")
        fig.tight_layout(pad=0.2)
        for ext in ("png", "pdf"):
            fig.savefig(FIGURES / f"day{d}-mix.{ext}", dpi=200, metadata=STAMPLESS[ext])
        plt.close(fig)
    days = sorted(by_day)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    bottom = [0] * len(days)
    for k, colour in TYPES.items():
        values = [by_day[d].get(k, 0) for d in days]
        ax.bar([f"Day {d}" for d in days], values, bottom=bottom, color=colour, label=k, width=0.6)
        bottom = [b + v for b, v in zip(bottom, values, strict=True)]
    ax.set_ylabel("minutes")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"week-mix.{ext}", dpi=200, metadata=STAMPLESS[ext])
    plt.close(fig)


# -------------------------------------------------------------------- main

COMMANDS = {None, "check", "new", "report", "export", "import"}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    command = sys.argv[1] if len(sys.argv) > 1 else None
    if command not in COMMANDS:  # --help, or anything unknown: say what it does
        print(__doc__)
        return 0 if command in ("-h", "--help", "help") else 2
    data, problems = load()
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        return 1
    if sys.argv[1:2] == ["new"]:
        return new(data, sys.argv[2:])
    if sys.argv[1:2] == ["export"]:
        target = Path(sys.argv[2]) if len(sys.argv) > 2 else WORKBOOK
        export_xlsx(data, target)
        lost = plan_differences(plain(data), import_xlsx(target))
        for d in lost:
            print("PROBLEM: the workbook would change", d)
        if lost:
            print(f"wrote {target}, but it does not hold the whole plan: {len(lost)} differences.")
            return 1
        print(f"wrote {target}: the plan, a sheet per part; it imports back unchanged.")
        return 0
    if sys.argv[1:2] == ["import"]:
        source = Path(sys.argv[2]) if len(sys.argv) > 2 else WORKBOOK
        target = Path(sys.argv[3]) if len(sys.argv) > 3 else PLAN
        new_plan = import_xlsx(source)
        if target.exists():  # what the import changes, before it is written
            old = yaml.safe_load(target.read_text(encoding="utf-8"))["course"]
            changes = plan_differences(old, new_plan)
            for c in changes:
                print("change:", c)
            print(f"{len(changes)} change{'s' if len(changes) != 1 else ''} from {source}.")
        target.write_text(dump_yaml(new_plan), encoding="utf-8")
        print(f"wrote {target} from {source}: now run python scripts/plan.py")
        return 0
    if sys.argv[1:2] == ["report"]:
        report(data)
        return 0
    files, by_day = writings(data)
    if sys.argv[1:2] == ["check"]:
        release = "--release" in sys.argv[2:]
        more, left = session_problems(data)
        outlines = [s["id"] for s in sessions(data) if s.get("status") == "outline"]
        if release:
            more += [f"{sid}: still an outline (status: outline in course.yml)" for sid in outlines]
            more += [
                f"{rel}: {n} placeholder{'s' if n != 1 else ''} left to write"
                for rel, n in sorted(left.items())
            ]
        more += alignment_problems(data) + word_problems(data)
        if WORKBOOK.exists() and not same_plan(plain(data), import_xlsx(WORKBOOK)):
            more.append(
                f"{WORKBOOK.name} does not import to the same plan as course.yml: "
                "run python scripts/plan.py export (or import, if the workbook is the newer)"
            )
        for p in more:
            print("PROBLEM:", p)
        # quarto use template leaves out a course's dotfiles: the starter keeps copies
        for kept, target, restore in (
            ("gitignore", ".gitignore", "cp scripts/repo/gitignore .gitignore"),
            (
                "publish.yml",
                ".github/workflows/publish.yml",
                "mkdir -p .github/workflows && cp scripts/repo/publish.yml .github/workflows/",
            ),
        ):
            if (ROOT / "scripts" / "repo" / kept).exists() and not (ROOT / target).exists():
                print(f"note: no {target} (quarto use template leaves it out): {restore}")
        n, d, total = sum(left.values()), len(left), len(sessions(data))
        print(
            f"Status: {total} sessions planned, {total - len(outlines)} written in full, "
            f"{len(outlines)} outline{'s' if len(outlines) != 1 else ''}; "
            f"{n} placeholder{'s' if n != 1 else ''} left in {d} document{'s' if d != 1 else ''}"
            + (" (allowed while writing; `check --release` fails on them)." if not release else ".")
        )
        stale = [
            p
            for p, text in files.items()
            if not p.exists() or p.read_text(encoding="utf-8").replace("\r\n", "\n") != text
        ]
        for p in stale:
            print(
                "PROBLEM:",
                p.relative_to(ROOT).as_posix(),
                "differs from what course.yml gives: run python scripts/plan.py",
            )
        bad = len(stale) + len(more)
        print(
            f"{len(sessions(data))} sessions in {len(data['days'])} days: "
            + (
                "the plan adds up, and every written file is current."
                if not bad
                else f"{bad} problem{'s' if bad != 1 else ''} ({len(stale)} written files out of date)."
            )
        )
        return 1 if stale or more else 0
    changed = 0
    for p, text in files.items():
        if not p.exists() or p.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            changed += 1
            print("wrote", p.relative_to(ROOT).as_posix())
    charts(by_day)
    for d in sorted(by_day):
        print(
            f"Day {d}: {sum(by_day[d].values())} min: "
            + ", ".join(f"{k} {by_day[d][k]}" for k in TYPES if by_day[d].get(k))
        )
    print(f"{changed} files written, and the charts; {len(files) - changed} already current.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
