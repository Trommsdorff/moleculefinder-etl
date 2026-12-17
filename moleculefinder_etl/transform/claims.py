"""The claim rule for curated copy (build plan everyday chemistry 2026-11, phase 2, the copy sweep).

A curated line may say "only", "first", "most", "leading", "largest", "world's", "never" or "always"
when (a) our own data shows it and the build asserts it, or (b) it is a standard, datable fact of
chemistry, biology or history (the first benzodiazepine, the only metal liquid at room temperature),
or (c) the word ranks nothing ("only about two hours", "the first half of the cycle"). A claim about
how common something is, what people do, or a health outcome is rewritten to what our data supports,
or loses the word. A finding of a US government agency counts under (b), basis ``history``, when the
line names the agency as its source (Garrett, 2026-11-10): "the FDA called it the first new class of
pain medicine in over 20 years" (suzetrigine), "the US EPA ranks it second only to smoking as a cause
of lung cancer" (radon). The same finding with no agency named is a health-outcome claim and is not.

Every curated line that keeps such a word has an entry in ``sources/seeds/claims_allowed.yaml`` with
its basis, pinned to the exact text of the line by a short hash. So a NEW line carrying a word, or an
EDITED line that carries one, has no matching entry and stops the build (``check_lines``, at the start
of ``stage_transform``, and in pytest) until someone writes down why it stands. A ``data`` basis names
a check in ``DATA_CHECKS``, which the export preflight runs against the built catalog
(``check_data_claims``): if the data stops showing the claim, the run refuses.

The lines covered: every why-it-matters line, every editorial paragraph, every comparison paragraph,
every comparison answer line, every door seed's new writing (phase 4: titles, ledes, card lines,
stop headings; kind ``door``), the drawing seeds' writing (phase 5A; kind ``part``) and the display
structures' lines (phase 3A: ``structure_display.yaml``'s ``line`` and ``model_line``, kind ``part``).
Answer lines are never edited by the sweep (they are the /vs pages' descriptions); an answer line that
overreaches is held with basis ``held`` and listed for Garrett.

The web repo's ``lib/copy-rules.ts`` carries the same word list (``CLAIM_WORDS``) for strings written
there; a test in each repo pins the list, so a change has to be made in both.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

SOURCES = Path(__file__).resolve().parent.parent / "sources"
SEEDS_DIR = SOURCES / "seeds"
CURATED_DIR = SOURCES / "curated"
CLAIMS_ALLOWED = SEEDS_DIR / "claims_allowed.yaml"

# The words, in the plan's order. The web's lib/copy-rules.ts CLAIM_WORDS must equal this list.
CLAIM_WORDS = ("only", "first", "most", "leading", "largest", "world's", "never", "always")
# Curly and straight apostrophes both count as "world's"; "first" inside "twenty-first" or
# "first-line" counts too (a hyphen is a word boundary), and the entry says why it stands.
CLAIM_RE = re.compile(r"\b(only|first|most|leading|largest|world[’']s|never|always)\b", re.IGNORECASE)

# Phrases a curated-list page may not use (decision 8): a curated list is a selection, never all.
# The web's lib/copy-rules.ts COMPLETENESS holds the same phrases.
COMPLETENESS = ("every molecule in", "all the molecules in", "the molecules in it")

# The bases an entry may give. `data` must also name a check in DATA_CHECKS.
BASES = {
    "data": "our own data shows it, and the build asserts it",
    "science": "a standard fact of chemistry, biology or pharmacology",
    "history": "a standard, datable fact of history, regulation or discovery, or a US government agency's finding the line attributes to it by name",
    "ordinary": "the word ranks nothing (\"only about\", \"the first half\", \"first-line\")",
    "held": "a comparison answer line, never edited by the sweep; listed for Garrett",
}

KINDS = ("why_it_matters", "editorial", "comparison", "answer", "door", "part", "featured")


class ClaimError(SystemExit):
    """A curated line carries a claim word with no entry, or an entry no longer matches its line."""


def normalise(text: str) -> str:
    return " ".join((text or "").split())


def line_id(text: str) -> str:
    """The short hash an entry pins its line by: sha256 of the whitespace-normalised text."""
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()[:12]


def words_in(text: str) -> list[str]:
    """The claim words a line carries, lower-cased, apostrophe straightened, once each, sorted."""
    return sorted({m.lower().replace("’", "'") for m in CLAIM_RE.findall(text or "")})


def corpus(seeds: Path = SEEDS_DIR, curated: Path = CURATED_DIR) -> list[tuple[str, str, str]]:
    """Every curated line the rule covers, as (kind, key, text)."""
    out: list[tuple[str, str, str]] = []
    wim = yaml.safe_load((seeds / "why_it_matters.yaml").read_text()) or {}
    out += [("why_it_matters", str(k), normalise(v)) for k, v in wim.items()]
    for f in sorted(curated.glob("*.yaml")):
        d = yaml.safe_load(f.read_text()) or {}
        if d.get("editorial"):
            out.append(("editorial", str(d.get("slug") or f.stem), normalise(d["editorial"])))
    cmp = yaml.safe_load((seeds / "comparisons.yaml").read_text()) or {}
    for pair, v in cmp.items():
        out.append(("comparison", str(pair), normalise(v.get("text"))))
        if v.get("answer"):
            out.append(("answer", str(pair), normalise(v["answer"])))
    # The doors' new writing (phase 4, 2026-11): titles, ledes, card lines, stop headings. A claim word
    # there needs an entry under `door:` like any other curated line.
    from .doors import DOORS_DIR, door_strings, load_seeds
    out += [("door", key, text) for key, text in door_strings(load_seeds(seeds / DOORS_DIR.name))]
    # The drawing seeds' new writing (phase 5A, 2026-11-12): part labels, sentences and notes, pair
    # captions, repeat unit labels. A claim word there needs an entry under `part:`.
    from . import drawings
    out += [("part", key, text) for key, text in drawings.strings(
        seeds / drawings.PARTS_YAML.name, seeds / drawings.COMPARE_YAML.name,
        seeds / drawings.REPEAT_YAML.name)]
    # The display structures' lines (phase 3A, 2026-11-14): the sentences the molecule page's notes
    # give for a sugar drawn as its ring and for its 3D model. Drawing seeds too, so kind `part`,
    # keyed display.<slug>.line and display.<slug>.model_line.
    disp = seeds / "structure_display.yaml"
    if disp.exists():
        seed = yaml.safe_load(disp.read_text()) or {}
        for slug, d in (seed.get("molecules") or {}).items():
            for f in ("line", "model_line"):
                if isinstance((d or {}).get(f), str) and d[f].strip():
                    out.append(("part", f"display.{slug}.{f}", normalise(d[f])))
        # The wrong-drawings pass (2026-11-26): a metal compound drawn with its metal's bonds, one line each; a salt
        # drawn as its ions (2026-11-30); a stored layout (TRUST-8C, 2026-11-30); a tautomer (TRUST-10, 2026-12-01).
        for section in ("metal_bonds", "salts", "layouts", "tautomers"):
            for slug, d in (seed.get(section) or {}).items():
                if isinstance((d or {}).get("line"), str) and d["line"].strip():
                    out.append(("part", f"display.{slug}.line", normalise(d["line"])))
    # The drawing-findings pass (2026-11-27): the note printed with a true drawing of a defined mixture.
    notes = seeds / "structure_notes.yaml"
    if notes.exists():
        for slug, d in ((yaml.safe_load(notes.read_text()) or {}).get("molecules") or {}).items():
            for f in ("line", "caption"):            # the caption under the drawing (HOUSEKEEPING-1 line 7)
                if isinstance((d or {}).get(f), str) and d[f].strip():
                    out.append(("part", f"note.{slug}.{f}", normalise(d[f])))
    # The 2026-12-care tranche: the no-structure line of a lattice drawn with nothing.
    none = seeds / "structure_none.yaml"
    if none.exists():
        for slug, d in ((yaml.safe_load(none.read_text()) or {}).get("molecules") or {}).items():
            if isinstance((d or {}).get("line"), str) and d["line"].strip():
                out.append(("part", f"none.{slug}.line", normalise(d["line"])))
    # The molecule of the week's hooks (trust 6B, 2026-11-28): each week's line is the home page's and the archive's,
    # and none was under the rule until the reader walk found "most Halloween candy". Kind `featured`, key week.<n>.
    feat = seeds / "featured.yaml"
    if feat.exists():
        for w in ((yaml.safe_load(feat.read_text()) or {}).get("weeks") or []):
            if isinstance((w or {}).get("hook"), str) and w["hook"].strip():
                out.append(("featured", f"week.{w['week']}", normalise(w["hook"])))
    return out


def load_allowed(path: Path = CLAIMS_ALLOWED) -> dict[tuple[str, str], dict]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    out: dict[tuple[str, str], dict] = {}
    for kind in KINDS:
        for key, entry in (data.get(kind) or {}).items():
            out[(kind, str(key))] = entry or {}
    return out


def line_problems(lines=None, allowed=None) -> list[str]:
    """Every way the curated copy and claims_allowed.yaml disagree, one line each."""
    lines = corpus() if lines is None else lines
    allowed = load_allowed() if allowed is None else allowed
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for kind, key, text in lines:
        found = words_in(text)
        if not found:
            continue
        seen.add((kind, key))
        entry = allowed.get((kind, key))
        where = f"{kind} {key}"
        if entry is None:
            problems.append(f"{where}: carries {', '.join(found)} with no entry in claims_allowed.yaml "
                            f"(line {line_id(text)})")
            continue
        if entry.get("line") != line_id(text):
            problems.append(f"{where}: the line was edited since its entry was written (entry "
                            f"{entry.get('line')}, line now {line_id(text)}); re-check its basis")
        if sorted(entry.get("words") or []) != found:
            problems.append(f"{where}: entry lists {sorted(entry.get('words') or [])}, the line carries {found}")
        basis = entry.get("basis")
        if basis not in BASES:
            problems.append(f"{where}: basis {basis!r} is not one of {sorted(BASES)}")
        if not normalise(entry.get("why")):
            problems.append(f"{where}: no written reason (why)")
        if basis == "data" and entry.get("check") not in DATA_CHECKS:
            problems.append(f"{where}: a data basis must name a check in DATA_CHECKS, not {entry.get('check')!r}")
        if basis == "held" and kind != "answer":
            problems.append(f"{where}: only an answer line may be held")
    for kind, key in sorted(set(allowed) - seen):
        problems.append(f"{kind} {key}: entry in claims_allowed.yaml for a line that no longer carries a claim word")
    return problems


# ── The site's own words (trust 6B, 2026-11-28) ───────────────────────────────────────────────────────────
# The build checked claim words in the curated data text above, but not in the web's own templates, static pages,
# board names or notes: the rule had a hole exactly where the site talks about itself (the reader walk found it). Since
# trust 6B ONE check reads every string a page shows: the web's built-page test (moleculefinder-web
# lib/claims-built.test.ts, lib/claim-check.ts) on every built page, and the reader walk (review/walk.py) on the live
# pages, both from the same file: snapshots/claims_allowed.json, which the export writes from THIS module and
# claims_allowed.yaml. A line found on a page with a claim word must be (a) a curated line with an entry above, (b) a
# `site:` entry (the line's own text, the pages it appears on, its basis, the ruling's date), or (c) in a `classes:`
# class (the legal pages; text the page marks as quoted from a label); names and quotations are not claims.

# The bases a `site:` entry may give: the corpus's own, and three for the site's words about itself.
SITE_BASES = {
    "rule": "a statement about how MoleculeFinder works, made true by the named test or standing rule (`check`)",
    "practice": "states the site's own practice or its own use of words",
    "computed": "computed from what the same page shows",
    "ranking": "a ranking among the molecules on MoleculeFinder, and the same view says so (the completeness rule)",
    "science": BASES["science"],
    "history": BASES["history"],
    "ordinary": BASES["ordinary"],
}
CLASSES = ("legal", "label_quote")
# A `{...}` in a site entry's text stands for a name the page fills in ("Only on {product}'s label").
_SLOT = re.compile(r"\{[a-z_]+\}")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_site(path: Path = CLAIMS_ALLOWED) -> tuple[dict[str, dict], dict[str, dict]]:
    """The `site:` entries and the `classes:` of claims_allowed.yaml."""
    if not path.exists():
        return {}, {}
    data = yaml.safe_load(path.read_text()) or {}
    return ({str(k): v or {} for k, v in (data.get("site") or {}).items()},
            {str(k): v or {} for k, v in (data.get("classes") or {}).items()})


def site_problems(site=None, classes=None) -> list[str]:
    """Every way a `site:` entry or a class is malformed, one line each."""
    if site is None or classes is None:
        site, classes = load_site()
    out: list[str] = []
    for key, e in sorted(site.items()):
        where = f"site {key}"
        text = normalise(e.get("text"))
        if not text:
            out.append(f"{where}: no text (the line itself)")
            continue
        found = words_in(_SLOT.sub(" ", text))
        if not found:
            out.append(f"{where}: the text carries no claim word, so it needs no entry")
        if sorted(e.get("words") or []) != found:
            out.append(f"{where}: entry lists {sorted(e.get('words') or [])}, the text carries {found}")
        pages = e.get("pages")
        if not pages or not isinstance(pages, list) or not all(isinstance(p, str) and p.startswith("/") for p in pages):
            out.append(f"{where}: `pages` must list the addresses it appears on (a trailing * for a family)")
        if e.get("basis") not in SITE_BASES:
            out.append(f"{where}: basis {e.get('basis')!r} is not one of {sorted(SITE_BASES)}")
        if e.get("basis") == "rule" and not normalise(e.get("check")):
            out.append(f"{where}: a rule basis must name the test or standing rule that makes it true (`check`)")
        if not _DATE.match(str(e.get("ruled") or "")):
            out.append(f"{where}: `ruled` must be the ruling's date (YYYY-MM-DD)")
        if not normalise(e.get("why")):
            out.append(f"{where}: no written reason (why)")
    for key, c in sorted(classes.items()):
        if key not in CLASSES:
            out.append(f"classes {key}: not one of {list(CLASSES)}")
        if not _DATE.match(str(c.get("ruled") or "")) or not normalise(c.get("why")):
            out.append(f"classes {key}: needs `ruled` (YYYY-MM-DD) and `why`")
    if "legal" in classes and not classes["legal"].get("pages"):
        out.append("classes legal: `pages` must list the legal pages' addresses")
    if "label_quote" in classes and not classes["label_quote"].get("marker"):
        out.append("classes label_quote: `marker` must name the attribute the page puts on a label's own words")
    return out


def rendered(text: str) -> str:
    """A curated line as a page prints it: an LD50 token is a figure and a Markdown link is its words."""
    t = re.sub(r"\{ld50:[^}]*\}", " ", text or "")
    return normalise(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t))


def export_allowed(lines=None, allowed=None, site=None, classes=None) -> dict:
    """snapshots/claims_allowed.json: what the built-page check and the walk read (deterministic, sorted)."""
    lines = corpus() if lines is None else lines
    allowed = load_allowed() if allowed is None else allowed
    if site is None or classes is None:
        site, classes = load_site()
    covered = []
    for kind, key, text in lines:
        e = allowed.get((kind, key))
        if e is not None and words_in(text):
            covered.append({"kind": kind, "key": key, "words": sorted(e.get("words") or []),
                            "basis": e.get("basis"), "text": rendered(text)})
    covered.sort(key=lambda x: (x["kind"], x["key"]))
    return {
        "about": ("The claim rule's allowed lines (moleculefinder-etl sources/seeds/claims_allowed.yaml, written by "
                  "transform/claims.py export_allowed). Read by the web's built-page claim check and the reader walk."),
        "words": list(CLAIM_WORDS),
        "lines": covered,
        "site": [{"key": k, **{f: site[k][f] for f in ("text", "pages", "words", "basis", "check", "ruled", "why")
                                 if f in site[k]}} for k in sorted(site)],
        "classes": {k: classes[k] for k in sorted(classes)},
    }


def check_lines() -> None:
    """Stop the build on any problem (start of stage_transform; pytest runs the same)."""
    problems = line_problems() + site_problems()
    if problems:
        raise ClaimError("claim check failed (sources/seeds/claims_allowed.yaml):\n  " + "\n  ".join(problems))


# ── Claims our own data must keep showing ─────────────────────────────────────
def _board_rank(boards: dict, board: str, slug: str) -> int | None:
    for e in (boards.get(board) or {}).get("entries") or []:
        if e.get("slug") == slug:
            return e.get("rank")
    return None


def _rtx(by_slug: dict, boards: dict) -> str | None:
    rtx, cap = by_slug.get("resiniferatoxin") or {}, by_slug.get("capsaicin") or {}
    if _board_rank(boards, "spiciest", "resiniferatoxin") != 1:
        return "resiniferatoxin is no longer first on the Spiciest board"
    a, b = rtx.get("scoville_shu"), cap.get("scoville_shu")
    if not a or not b or not 500 <= a / b <= 2000:
        return f"resiniferatoxin is no longer roughly a thousand times capsaicin ({a} against {b} SHU)"
    return None


def _ethanethiol(by_slug: dict, boards: dict) -> str | None:
    r = _board_rank(boards, "pungent", "ethanethiol")
    return None if r is not None and r <= 3 else f"ethanethiol is not in the Most pungent board's top three (rank {r})"


def _glucose(by_slug: dict, boards: dict) -> str | None:
    v = (by_slug.get("glucose") or {}).get("relative_sweetness")
    return None if v is not None and 0.7 <= v <= 0.8 else f"glucose's relative sweetness is {v}, not about three quarters"


def _nicotine(by_slug: dict, boards: dict) -> str | None:
    # The curated half-life property (phase 10: the still-in-the-system hook that also carried it stopped).
    hl = [p.get("value_num") for p in (by_slug.get("nicotine") or {}).get("properties") or []
          if p.get("key") == "half_life_hours"]
    hl = [x for x in hl if x is not None]
    return None if hl and 1.5 <= hl[0] <= 2.5 else f"nicotine's half-life is {hl}, not about two hours"


DATA_CHECKS = {
    "rtx_tops_spiciest": _rtx,
    "ethanethiol_tops_pungent": _ethanethiol,
    "glucose_three_quarters_sweet": _glucose,
    "nicotine_half_life_two_hours": _nicotine,
}


def data_problems(molecules: list[dict], boards: dict, allowed=None) -> list[str]:
    allowed = load_allowed() if allowed is None else allowed
    by_slug = {m["slug"]: m for m in molecules}
    out = []
    for (kind, key), entry in sorted(allowed.items()):
        if entry.get("basis") != "data":
            continue
        # A line ships only on its own molecule's page; with that molecule out of the catalog (a
        # test fixture, a removed row) there is no page, so nothing to hold true.
        if kind in ("why_it_matters", "editorial") and key not in by_slug:
            continue
        fn = DATA_CHECKS.get(entry.get("check"))
        err = fn(by_slug, boards) if fn else f"unknown check {entry.get('check')!r}"
        if err:
            out.append(f"{kind} {key}: {err}")
    return out


def check_data_claims(molecules: list[dict], boards: dict) -> None:
    """The export preflight: refuse a catalog that no longer shows a claim a line rests on."""
    problems = data_problems(molecules, boards)
    if problems:
        raise ClaimError("claim check failed, a line's data no longer holds (claims_allowed.yaml):\n  "
                         + "\n  ".join(problems))
