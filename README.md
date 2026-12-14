# Numerical Methods (EX7001): a sample course made with coursekit

The course's website: <https://greenwich-george.github.io/coursekit-sample/>.
It was made with [coursekit](https://github.com/greenwich-george/coursekit),
whose writing guide explains how every part of it works.

An invented one-week MSc module, written once in Markdown and built by Quarto
into a website, HTML slides, PDF, Beamer slides, Word and PowerPoint. Every
name in it is made up. It shows what a course made with coursekit looks like,
and is the model for writing one.

## Build it

You need [Quarto](https://quarto.org) (1.11.9 is the version last checked)
and, for the PDFs, TinyTeX (`quarto install tinytex`). Then, in this folder:

```bash
$ quarto render
```

The website and every document are written to `_site/`. Stop any
`quarto preview` first: it rebuilds files while the full build moves them.

## Check it

The checks and helpers use Python: `pip install -r requirements.txt`. Every
course made with coursekit has the plan, blocks, references, pack and page
checks (coursekit's writing guide, "Checking a course", lists them); the sample adds
two of its own, for its labs' tests and for the outputs its documents show.

| Command | What it checks or makes |
|---|---|
| `python scripts/plan.py check` | the plan adds up (blocks fill their sessions, no overlaps, known outcomes), and every file written from it is current |
| `python scripts/make_pack.py` | after the build: the course's code as one zip, and the review and handover pack |
| `python scripts/check_pages.py` | after the pack: each page's type, downloads and numbering; every download exists; no PDF or Office file links a source |
| `python scripts/check_blocks.py` | each written session's block markers and slide list match its plan (`_blocks.qmd`), times included |
| `python scripts/check_outputs.py` | every output shown in a document still comes from its code (needs Julia, via `JULIA`, for the case study) |
| `python scripts/references.py check` | every cited source has a link, a filed copy, and each claim checked (`--online` asks the registries too) |
| `python -m pytest -q week1` | the labs' and case studies' Python tests |
| `python scripts/plan.py` | a helper: writes everything that comes from the plan (see below); commit what it writes |

CI (`.github/workflows/publish.yml`) runs all of these on every push, then
builds the course and keeps the website as a download; it publishes to GitHub
Pages when the repository variable `PAGES` is `true`.

## The plan

`course.yml` is the course's plan, written once: the module and its outcomes,
the marking criteria, and each day's sessions with their 15-minute blocks.
Pages quote single values from it while Quarto builds (`{{< meta
course.hand-in >}}`); `python scripts/plan.py` writes everything that is a
table or a list from it, as files the pages include (each named `_*.qmd`, and
marked "written by scripts/plan.py"): each session's blocks, each day's page,
the timetable, the session, outcomes and themes maps, the module's and
programme's outcomes, the Downloads table, the sidebar's sessions, and the
learning-type charts. Never edit those files: edit `course.yml`, and run it.

## Where things are

The module's own pages sit at the top: `index.qmd`, `handbook/`, `guide/`,
`reading.qmd`, `assessment/`, `downloads.qmd` and `design/`. The rest is
organised like this:

- `week1/dayN-*/`: a page per day, and a folder per session:
  - `notes.qmd` and `slides.qmd` (a lecture), `workbook.qmd` (a lab) or `brief.qmd` (a case study);
  - `_blocks.qmd`: the session's blocks of 15 minutes, written from the plan and included in its pages;
  - `materials/`: its code, tests and data, which students download as one zip.
- `references/`: a verified record of every source cited (see its README).
- `_extensions/coursekit/`: the kit: every format's settings and templates.

## Change a session

A change to a session starts with the plan, and ends with a look at the result:

1. Edit its entry in `course.yml` (times, outcomes, blocks), and run
   `python scripts/plan.py`; commit what it writes.
2. Edit its notes and slides, or its workbook or brief, keeping the block
   markers in step (`check_blocks.py` compares them with the plan).
3. Build, run the checks, and look at the result in each format.

Each page states its type, its numbering and its downloads in its front
matter: copy them from a page of the same type.

*Teaching from it.* The decks have no speaker notes: each lecture's notes
are its script, block by block, with the exercises and their solutions. The
module design gives the reasoning behind the plan.

## Licence

The course's written content is licensed under CC BY 4.0, and its code under
MIT; see [LICENSE](LICENSE). The quarto-live extension keeps its own MIT
licence, in its folder.
