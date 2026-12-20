"""THE COPY CHECK FOR AMERICAN SPELLING on the printed text of every page (brief PASTED-1 line 8, 2026-12-20).

Garrett's line, verbatim: "A copy check in the reviews that reads the printed text of every built page (the same text
the walk and the claim check read) and fails on the forms in tests/test_american_spelling.py, with that test's keep
rules (quoted source words, names and "Also called" lines, brands, source titles such as "Open Government Licence v3.0"
and "EFSA Panel on Food Additives and Flavourings"). It runs in the daily walk and in the gate (a British form HOLDS a
publish). Share one word list with tests/test_american_spelling.py; do not keep two."

THE WORD LIST is moleculefinder_etl/spelling.py, the one the seed test reads (``british_spans`` there is the test's
``british`` with the word's place kept): line 1's forms, line 2's -ise, -isation and -yse with its American keep list,
and line 3's word-level keep rules (text between quotation marks, the on-purpose sentences, a few proper names).

THE TEXT is the reader walk's blocks (review/walk.py ``html_probe``): the page's HTML read block by block, the Python
twin of the browser probe the walk runs and of the web's ``htmlBlocks`` that the built-page claim check reads (web
lib/claim-check.ts), with the same exclusions. Each block carries ``text`` and ``free``; in ``free`` every word inside a
name or a quotation is already replaced by "∎": a link to a molecule or label page, a formula, ``q``, ``cite``,
``blockquote``, ``code`` (the SMILES and identifiers), ``[translate=no]`` and the words a page marks as a label's own
(``[data-quote='label']``). One addition (``openable=True``): the text a reader opens by hand is read too, a part's
sentence behind its chip and a closed panel (the ``hidden`` attribute), because it is printed on the page and a reader
sees it with one press (camphor's "vapour" sentence sat behind its cage chip). aria-hidden text is still left out (it
is a twin of visible text, as a typeset formula's is). The walk reads the served HTML of each live page the same way,
so the walk and the gate read the same text.

THE KEEP RULES on top of that, each as the brief names it:
  - names and "Also called" lines: a block that is the line of other names under the H1 ("Also called ...") or the
    brands line ("Also sold as ...") is not read; and every name the snapshot carries that holds a British form (a
    molecule's title, preferred name, IUPAC name, Wikipedia title, other names, Wikidata names and brands; a label's
    product name and brand) is masked wherever it prints;
  - brands: the records' and the labels' brands, above;
  - source and document titles: derived from the source registry (sources/registry.py: each source's name, short name,
    PubChem depositor names, licence and attribution line, and the licence classes' meanings), every run of capitalised
    words in them that holds a British form ("Open Government Licence v3.0", "EFSA Panel on Food Additives and
    Flavourings"); a lower-case licence sentence such as "Publication requires a CAS licence" is not a title and is read;
  - Wikidata descriptions shown as the source's words: a record's Wikidata description (its ``summary``), printed whole,
    is the source's text (the page's notes name Wikidata as its source) and is masked.

A FINDING names the page, the word and the words around it. Where it runs:
  - the reader walk (``mfetl review walk``, daily): a copy finding (check 8), class "a British spelling ("<word>")";
  - the publish gate (review/publish.py): on the merged branch's built pages; any finding HOLDS the publish;
  - the fix agent's and the brief runner's checks (review/fix_checks.py ``check_web``), on the branch's build.

Run by hand on a build: ``python -m moleculefinder_etl.review.spelling --app <web>/.next/server/app --snapshot
<web>/data/snapshots``. Exit 0: none; 1: British forms found (listed); 2: no built page could be read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

from .. import spelling as words
from ..sources import registry

NAME = "spelling"
CONTEXT = 40                 # characters either side of the word in a finding
SHOWN_PAGES = 10             # pages named one by one in the gate's HELD reasons; the rest are counted
NAME_LINES = ("Also called ", "Also sold as ")
MASK = " ∎ "

# A run of capitalised words, joined by the small words a title uses, ending in a capitalised word or a version.
_TITLE = re.compile(r"[A-Z][A-Za-z'’-]*(?:\s+(?:(?:and|on|of|for|the|in|to)\s+)*(?:[A-Z][A-Za-z'’-]*|v\d+(?:\.\d+)*))+")


def source_titles() -> list[str]:
    """Every source or document title in the registry that holds a British form, longest first (so it is masked
    whole). Derived, not hand-listed: a source registered later brings its title with it."""
    texts: list[str | None] = []
    for key, s in registry.SOURCES.items():
        texts += [s.get("name"), s.get("license"), s.get("attribution"), registry.SHORT_NAMES.get(key),
                  *(s.get("pugview_names") or ())]
    texts += [meaning for _, _, meaning in registry.LICENCE_CLASSES.values()]
    found = {m.group(0) for t in texts for m in _TITLE.finditer(t or "") if words.british(m.group(0))}
    return sorted(found, key=lambda t: (-len(t), t))


def _name(x) -> str | None:
    if isinstance(x, dict):
        x = x.get("name")
    return x if isinstance(x, str) and x.strip() else None


def record_names(recs: Iterable[dict], products: Iterable[dict] = ()) -> list[str]:
    """The names the snapshot carries that hold a British form (a name stays a name: brief spelling-us-2026-12 line
    3), longest first. Group names are the site's own words and are not here; raw synonyms print only through the
    "Also called" line, which is not read."""
    names: set[str] = set()
    for r in recs:
        for x in (r.get("title"), r.get("preferred_name"), r.get("iupac_name"), r.get("wikipedia_title"),
                  *(r.get("other_names") or []), *(r.get("wikidata_names") or []), *(r.get("brands") or [])):
            n = _name(x)
            if n:
                names.add(n.strip())
    for p in products:
        if isinstance(p, dict):
            for x in (p.get("name"), p.get("brand")):
                n = _name(x)
                if n:
                    names.add(n.strip())
    return sorted((n for n in names if words.british(n)), key=lambda n: (-len(n), n))


def record_descriptions(recs: Iterable[dict]) -> list[str]:
    """Each record's Wikidata description (``summary``) that holds a British form: the source's own words."""
    out = {r["summary"].strip().rstrip(".") for r in recs if isinstance(r.get("summary"), str) and r["summary"].strip()}
    return sorted((d for d in out if words.british(d)), key=lambda d: (-len(d), d))


def _alternation(items: list[str], flags: int = 0) -> re.Pattern | None:
    if not items:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(i) for i in items) + r")(?!\w)", flags)


class Keep:
    """The keep rules that come from the snapshot and the registry: names, source titles, Wikidata descriptions."""

    def __init__(self, names: list[str], titles: list[str], descriptions: list[str]):
        self.names, self.titles, self.descriptions = names, titles, descriptions
        self._rx = [rx for rx in (_alternation(descriptions, re.IGNORECASE), _alternation(titles), _alternation(names))
                    if rx is not None]

    @classmethod
    def from_records(cls, recs: Iterable[dict], products: Iterable[dict] = ()) -> Keep:
        recs = list(recs)
        return cls(record_names(recs, products), source_titles(), record_descriptions(recs))

    @classmethod
    def from_snapshot(cls, snap: Path) -> Keep:
        recs = [json.loads(f.read_text()) for f in sorted((snap / "molecules").glob("*.json"))]
        prods: object = {}
        if (snap / "products.json").exists():
            prods = json.loads((snap / "products.json").read_text())
            prods = prods.get("products", prods) if isinstance(prods, dict) else prods
        items = prods.values() if isinstance(prods, dict) else prods if isinstance(prods, list) else []
        return cls.from_records(recs, [p for p in items if isinstance(p, dict)])

    def mask(self, text: str) -> str:
        for rx in self._rx:
            text = rx.sub(MASK, text)
        return text


def block_findings(path: str, blocks: Iterable[dict], keep: Keep) -> list[dict]:
    """Every British form in the blocks a page prints (the walk's blocks), after the keep rules. One finding per word
    and context on a page."""
    out, seen = [], set()
    for b in blocks:
        text = b.get("text") or ""
        if text.lstrip().startswith(NAME_LINES):
            continue
        free = keep.mask(b.get("free", text) or "")
        for s, e, w in words.british_spans(free):
            ctx = " ".join(free[max(0, s - CONTEXT):e + CONTEXT].split())
            if (w.lower(), ctx) in seen:
                continue
            seen.add((w.lower(), ctx))
            out.append({"page": path, "word": w, "context": ctx, "where": b.get("sel") or ""})
    return out


def page_of(app: Path, f: Path) -> str:
    """The address a built file is served at (web lib/claims-built.test.ts ``pageOf``, the same rule)."""
    rel = f.relative_to(app).as_posix().removesuffix(".html")
    return "/" if rel == "index" else "/" + rel.removesuffix("/index")


def built_findings(app: Path, snap: Path) -> tuple[int, list[dict]]:
    """Every built page (``<web>/.next/server/app/**/*.html``, the files the built-page claim check reads), read into
    the walk's blocks (``walk.html_probe``) and checked. Returns (pages read, findings)."""
    from .walk import html_probe  # here, not at the top: the walk imports this module

    keep = Keep.from_snapshot(snap)
    files = sorted(app.rglob("*.html")) if app.is_dir() else []
    out: list[dict] = []
    for f in files:
        out += block_findings(page_of(app, f), html_probe(f.read_text(errors="replace"), openable=True)["blocks"], keep)
    return len(files), out


def held_reasons(findings: list[dict], shown: int = SHOWN_PAGES) -> list[str]:
    """The publish gate's HELD reasons: one per page (its words and the words around the first), then a count."""
    by_page: dict[str, list[dict]] = {}
    for f in findings:
        by_page.setdefault(f["page"], []).append(f)
    out = []
    for page in sorted(by_page)[:shown]:
        fs = by_page[page]
        ws = ", ".join(f'"{w}"' for w in sorted({f["word"] for f in fs}, key=str.lower))
        out.append(f"a British spelling on a built page (brief PASTED-1 line 8): {page}: {ws} "
                   f"(in \"{fs[0]['context']}\")")
    if len(by_page) > shown:
        out.append(f"a British spelling on {len(by_page) - shown} more built page(s) (the gate's JSON lists every one)")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m moleculefinder_etl.review.spelling", description=__doc__.split("\n\n")[0])
    p.add_argument("--app", type=Path, required=True, help="the built pages: <web>/.next/server/app")
    p.add_argument("--snapshot", type=Path, required=True, help="the snapshot the build was made from (names)")
    p.add_argument("--json", type=Path, default=None, help="write every finding here")
    a = p.parse_args(argv)
    n, found = built_findings(a.app, a.snapshot)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps({"pages": n, "findings": found}, indent=1, ensure_ascii=False) + "\n")
    if not n:
        print(f"SPELLING: no built page read under {a.app}")
        return 2
    pages = sorted({f["page"] for f in found})
    print(f"SPELLING: {len(found)} British form(s) on {len(pages)} of {n} built pages")
    for f in found:
        print(f"  {f['page']}: \"{f['word']}\" in \"{f['context']}\"")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
