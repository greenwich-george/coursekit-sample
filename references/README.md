# References and their sources

Every source the course cites has a verified record here, so that no reference
can be invented, misremembered or cited for more than it says. A source may be
cited only when all three steps are done: **it has a link** where anyone can
find and download it, **a copy was downloaded** from it and filed, and **every
claim made from it was checked** against that copy. Until then, it is not cited. The course's
`references.bib` is written from these records; never edit it by hand.

## One folder per source

```text
references/
  <key>/                one per source, named by its citation key (@key)
    source.json         its record: bibliographic details, how it was verified, its files
    notes.md            what the course cites it for, and where in the source
    files/              copies (PDF, supplementary files): never in git (copyright)
  _reading-list.qmd     written by the helper; included by reading.qmd
  README.md             this file
```

A key is the first author's family name and the year, lower-case ASCII
(`sulimayers2003` for two authors, `bezanson2017` for more), with a letter
added if two clash.

## The rules

1. No citation without a record. A document may cite `@key` only if
   `references/<key>/` exists. The check fails otherwise.
2. Records come from the registry, not from memory. `source.json` is
   filled from Crossref (by DOI) or Open Library (by ISBN): title, authors,
   year and source are the publisher's. Search the registry by title and
   authors first if the DOI is not known. Never type a DOI from memory.
3. Every source has a link to a place where it can be downloaded: its
   DOI, or, if it has none, a URL. A paywall is fine (students and reviewers
   get access through the university); an obscure source that is hard to get
   is not cited, and nor, for now, is a print-only book. An ISBN alone is not
   a link. The reference
   lists print it in every format; `check --online` confirms it resolves.
4. Every source has a filed copy, downloaded from its link (or supplied
   from a library, and identified from its own title and copyright pages).
   The check fails without one, print books included.
5. Every use is recorded. `notes.md` has a row for each document that
   cites the source: what the citation supports, and where in the source
   (chapter, section, page). The check fails if a citing document has no row.
6. Every claim is checked against the copy. The last column of each row
   starts "yes", with when and against which copy; anything else fails the
   check. If a source does not support what the course says, the course is
   changed, not the note. A claim that is hard to verify against the source
   is reworded or dropped.
7. Copies stay out of git. Files in `files/` are listed in `source.json`
   with their md5, size, pages, where they were downloaded from and when, so
   anyone can fetch the same copy and prove it is the same; the files
   themselves are git-ignored, by `references/.gitignore` (`*/files/`), which
   every course made from the template gets. Share copies among staff
   privately.

## `source.json`

| Field | What it holds |
|---|---|
| `key`, `kind` | the citation key; `article`, `book`, `chapter` or other |
| `title`, `authors`, `year`, `container`, `volume`, `issue`, `pages`, `publisher`, `edition` | the bibliographic record, from the registry |
| `doi`, `isbn`, `url` | its link: a DOI, or else a URL to find and download it (required); an ISBN for a book |
| `terms` | its licence, where the registry gives one |
| `access`, `free_url` | `open`, `paywalled`, `print` or `unknown`; a free copy's address, such as a preprint |
| `verified` | the date, the registry (`crossref`, `openlibrary`) and the identifier it was checked by |
| `files[]` | each copy: `name`, `role` (`main`, `preprint`, `si`), `md5`, `bytes`, `pages`, `download_url`, `retrieved`, `method` |
| `history[]` | dated events: added, filed, access recorded, corrected |
| `differs_from_registry` | optional: a field the record corrects on purpose, and why (`{"title": "the publisher's record misspells it"}`); `check --online` then leaves it alone |

## The helper and the check

Run from the course's folder, with its Python environment:

```bash
$ python scripts/references.py add 10.1137/141000671 --key bezanson2017
$ python scripts/references.py add --isbn 9780415803878 --key laurillard2012
$ python scripts/references.py file bezanson2017 https://arxiv.org/pdf/1411.1607 --role preprint
$ python scripts/references.py bib
$ python scripts/references.py check
$ python scripts/references.py check --online
```

- `add` fetches the record and creates the folder, with a `notes.md` to
  fill in. Requests carry a generic client name and no personal details.
- `file` files a copy, from a path on your computer or a URL, and records
  its md5, size, pages and origin. Publishers that refuse automated downloads
  (most do) need the copy saved from a browser first, then filed from its
  path.
- `bib` writes `references.bib` and `references/_reading-list.qmd` from
  the records. Run it after any change, and commit what it writes.
- `check` fails on a citation without a record, a citing document
  without its row in `notes.md`, a record missing its details or its
  verification, a source missing what its kind needs (an article its journal;
  a book its publisher; a chapter its book, publisher and pages), a record with no filed copy, a claim not marked as checked
  against the copy, a copy whose md5 does not match, or a `references.bib`
  that the records would not give. It lists, without failing, the copies that
  are recorded but not on this machine: normal in a fresh copy, since copies
  stay out of git; their md5 can't be compared until they are fetched again.
  `--online` also asks the registries again, compares every field they have
  (title, year, authors, journal, volume, issue, pages, publisher; case,
  punctuation and dash style aside), and follows each link. CI runs the check.

What the check proves, and what it doesn't: it proves the records are
complete and consistent, that every claim was *recorded* as checked by a
person against a named copy, and that any copy on this machine is the one
recorded. It doesn't read the sources again: only a person can re-verify a
claim, by opening the copy at the place `notes.md` gives.

## Adding a source

1. Find it in the registry by its title and authors (Crossref's search,
   <https://search.crossref.org/>, or the publisher's page), and note its DOI
   or ISBN.
2. `python scripts/references.py add <DOI>` (or `--isbn`), with `--key` if
   the suggested key is not the one you want.
3. Download a copy from its link (open access, a preprint, or your library's
   copy) and file it: `python scripts/references.py file <key> <path or URL>`.
   No copy, no citation.
4. Check the claim against the copy, then cite it, and add its row to
   `notes.md`: where, what it supports, where in the source, and "yes", with
   the date and the copy.
5. `python scripts/references.py bib`, then `check`.

## In the documents

The reference lists print each source's DOI (or its URL, if it has no DOI), in
the same words in every format: on the web, in the PDF and in Word, it is a
link. The course's reading list (`reading.qmd`) shows every source, its link,
a free copy's link where there is one, its access, and how many documents cite
it.
