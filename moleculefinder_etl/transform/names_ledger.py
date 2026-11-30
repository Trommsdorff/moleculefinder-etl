"""The names ledger: a name appears on "Also called" only after a read has kept it (TRUST-8C, Garrett's word, 2026-11-30).

The "Also called" line under a molecule's name used to print whatever Wikidata's aliases or PubChem's synonyms held,
after shape filters (assemble.display_synonyms). The 2026-11-30 audit read all 2,194 names on 798 lines and found 247
that are not names of the molecule (a different substance, a class, a mixture, a product, a misspelling, a foreign
form). One rule replaces the proposals' three: **a name is shown only when the ledger says it was read and kept.**

The ledger is a seed, ``sources/seeds/names_ledger.yaml``: per molecule, each name it has judged, as

    Paracetamol: kept, 2026-11-30 audit                  # read and kept
    ethene: kept, by hand (TRUST-8B finding 3)           # a line chosen by hand (other_names.yaml)
    Floxin: {dropped: 2026-11-30 audit, why: "...", search: no}

A dropped entry is this molecule's do-not-use list (the name may be right on another page: "Floxin" is ofloxacin's
brand, "niacin" is nicotinic acid). ``search: no`` also takes it out of the record's search names (``synonyms``),
because it names a different substance, a class or a mixture and would lead a search to the wrong page; a misspelling,
a foreign form or a brand a person might type keeps its place in search (``search: keep``).

A name with no entry is WAITING: it is not shown, the weekly run counts it (its summary, never a stop) and the weekly
chemistry read judges up to ``review.names.WEEKLY_CAP`` of them; its verdicts reach the ledger only through a reviewed
commit (the read writes a proposed change into trust-reports/). A Latin or foreign-language form (``foreign_name``:
"Tomoxetinum", "Clorfeniramina", "Mefenaminsaeure", "Acide tannique") never reaches the waiting list: it is set aside.

What this module writes on each record (``apply``), after the title's parenthetical is chosen:
- ``also_called``: the line the page prints (web lib/molecule-page.ts alsoCalled), kept names only, in the built line's
  order (the hand line's order where there is one). An empty list prints no line at all.
- ``title_synonym``: unchanged while kept; a dropped or waiting one is chosen again from kept names, except the six
  frozen titles held until the 2026-12-08 freeze release (``TITLE_SYNONYMS_HELD``).
- ``synonyms``: less every dropped name marked ``search: no``.
``display_synonyms`` and ``wikidata_names`` stay the built candidate lists (the title rule and the /vs names check read
them); every surface that SHOWS a name reads ``also_called`` (the web's answer "What else is X called?" keeps only the
Wikidata names on it, and the CC0 dataset's ``other_names`` likewise).
"""
from __future__ import annotations

import functools
import re

import yaml

from moleculefinder_etl.config import SEEDS_DIR

LEDGER = SEEDS_DIR / "names_ledger.yaml"

KEPT, DROPPED, WAITING, FOREIGN = "kept", "dropped", "waiting", "foreign"

#: The audit's verdicts whose names leave search too (they name something else); the others stay searchable.
SEARCH_DROP_VERDICTS = ("different substance", "class", "mixture")

# ── the freeze (titles move only at the 2026-12-08 release; FREEZE-RELEASE-2026-12-08.md) ─────────────────────────────
#: Six titles whose parenthetical is a name the audit dropped. The title stays, character for character, until the
#: release; the "Also called" line already leaves the name out. Flip to False at the release (then the parenthetical is
#: chosen again from kept names, and the six titles move: listed there).
TITLE_SYNONYMS_HELD = True
HELD_TITLE_SYNONYMS = {
    "cefuroxime": "Ceftin",                 # cefuroxime axetil's brand, a different substance (CHECK)
    "isopropyl-alcohol": "Rubbing Alcohol",  # a solution (SURE)
    "magnesium-hydroxide": "milk of magnesia",   # a suspension (SURE)
    "naphthalene": "Mothballs",             # a product (CHECK)
    "sodium-hypochlorite": "bleach",        # a solution (CHECK)
    "sucralose": "Splenda",                 # a product (SURE)
}


def key(name) -> str:
    """How names are compared: whitespace collapsed, casefolded."""
    return " ".join(str(name or "").split()).casefold()


# ── the foreign-language filter (widened, TRUST-8C section 2) ─────────────────────────────────────────────────────────
# The audit dropped 78 foreign forms. These shapes catch most of them, and no kept name (a test holds both):
# - a French, Spanish, Italian, Latin or Czech acid ("Acide tannique", "Acido yohimbico", "Kyselina gallova") and a
#   German acid ("Mefenaminsaeure", "Oelsauere", "milchsäure"), a German, Polish or Czech salt word ("Natriumsulfit",
#   "Azotyn sodowy", "Dusitan sodny"): always;
# - a Latin pharmacopoeia or INN form, its last word ending "-inum", "-olum", "-onum", "-enum", "-idum", "-opum", "-ylum"
#   or "-atum" ("Tomoxetinum", "chininum", "Levodopum", "ipratropii bromidum"), never an English word of that shape
#   (aluminum, platinum, molybdenum, petrolatum): always;
# - a Spanish or Italian form ending "-ina", "-ida", "-ona", "-ano", "-ile" or "-olo" ("Clorfeniramina",
#   "Hidrotiazida", "Oximetolona", "Metoxiflurano", "Minossidile"): only when it sits within a few letters of the
#   molecule's own English name (its title or a kept name), because a brand has those endings too ("Allergina",
#   "Resvida", "Astenile" are kept brands); and a German "-in" for the title's "-ine" ("L-Arginin" under Arginine).
# ``english`` is the title first, then the kept names. 50 of the audit's 78 foreign forms match; the rest (German nouns
# like "Kampfer", "Jod", "Acrylglas") wait for the read, which drops them by name.
_ACID_WORDS = frozenset({"acide", "acido", "ácido", "kyselina", "d'acide"})
_GERMAN_ACID = re.compile(r"(?:s(?:ae|ä|a)ure|sauere)$")
_SALT_WORDS = re.compile(r"^(?:natrium|kalium)[a-z]+$|^(?:sodowy|sodny|sodný|sodico|sódico|sodique|dinatrium)$")
_LATIN_INN = re.compile(r"[a-z]{3,}(?:inum|olum|onum|enum|idum|opum|ylum|atum)$")
_ENGLISH_UM = ("aluminum", "platinum", "molybdenum", "petrolatum", "laudanum", "datum")
_ROMANCE = re.compile(r"[a-z]{4,}(?:ina|ida|ona|ano|ile|olo)$")
_GERMAN_IN = re.compile(r"[a-z]{3,}in$")


def _near(a: str, b: str) -> bool:
    from moleculefinder_etl.transform.assemble import _within_edits
    return _within_edits(a, b, max(4, len(b) // 3))


def foreign_name(name: str, english=()) -> bool:
    """True for a Latin or foreign-language form of a drug or chemical name (see the note above). ``english`` is the
    molecule's own English names (its title and kept names), for the shapes a brand shares."""
    k = key(name)
    words = [w for w in re.split(r"[\s\-]+", k) if w]
    if not words:
        return False
    if words[0] in _ACID_WORDS or any(_GERMAN_ACID.search(w) for w in words) or any(_SALT_WORDS.match(w) for w in words):
        return True
    last = words[-1]
    if _LATIN_INN.fullmatch(last) and not last.endswith(_ENGLISH_UM):
        return True
    eng = {key(e) for e in english if e}
    eng_last = {e.replace("-", " ").split()[-1] for e in eng if e.split()}
    if _ROMANCE.fullmatch(last) and any(_near(k, e) or _near(last, e) for e in eng | eng_last):
        return True
    lone = len(words) == 1 or (len(words) == 2 and words[0] in ("l", "d", "dl", "alpha", "beta"))
    title_last = key(english[0]).replace("-", " ").split()[-1:] if english and english[0] else []
    return lone and bool(_GERMAN_IN.fullmatch(last)) and (last + "e") in title_last


# ── the ledger ────────────────────────────────────────────────────────────────────────────────────────────────────────
class Ledger:
    """slug -> {key(name): (status, entry)}; ``status`` is KEPT or DROPPED; ``entry`` the seed's value."""

    def __init__(self, data: dict | None):
        self.by_slug: dict[str, dict[str, tuple[str, object]]] = {}
        self.names: dict[tuple[str, str], str] = {}       # (slug, key) -> the name as the seed writes it
        problems: list[str] = []
        for slug, names in (data or {}).items():
            row: dict[str, tuple[str, object]] = {}
            for name, entry in (names or {}).items():
                k = key(name)
                if k in row:
                    problems.append(f"{slug}: {name!r} listed twice")
                    continue
                if isinstance(entry, str) and entry.startswith("kept, "):
                    row[k] = (KEPT, entry)
                elif isinstance(entry, dict) and entry.get("dropped"):
                    if entry.get("search") is False:        # YAML reads a bare "no" as False
                        entry["search"] = "no"
                    if not str(entry.get("why") or "").strip():
                        problems.append(f"{slug}: {name!r} is dropped with no why")
                    if entry.get("search") not in ("keep", "no"):
                        problems.append(f"{slug}: {name!r} needs search: keep or no")
                    row[k] = (DROPPED, entry)
                else:
                    problems.append(f"{slug}: {name!r}: not 'kept, <by what>' or {{dropped, why, search}}")
                    continue
                if any(d in str(name) for d in ("—", "–")):
                    problems.append(f"{slug}: a dash in {name!r}")
                self.names[(slug, k)] = str(name)
            self.by_slug[slug] = row
        if problems:
            raise SystemExit(f"{LEDGER.name}: " + "; ".join(problems))

    def status(self, slug: str, name: str) -> str | None:
        hit = self.by_slug.get(slug, {}).get(key(name))
        return hit[0] if hit else None

    def entry(self, slug: str, name: str):
        hit = self.by_slug.get(slug, {}).get(key(name))
        return hit[1] if hit else None

    def kept(self, slug: str, name: str) -> bool:
        return self.status(slug, name) == KEPT

    def counts(self) -> dict:
        out = {KEPT: 0, DROPPED: 0, "kept by hand": 0}
        for row in self.by_slug.values():
            for status, entry in row.values():
                out[status] += 1
                if status == KEPT and "by hand" in str(entry):
                    out["kept by hand"] += 1
        return out


@functools.lru_cache(maxsize=1)
def load() -> Ledger:
    return Ledger(yaml.safe_load(LEDGER.read_text()) if LEDGER.exists() else {})


# ── the line ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def candidates(rec: dict) -> list[str]:
    """The names the line would print with no ledger, in order: the hand line where there is one, else the title's
    parenthetical, then the Wikidata names or (with none) the synonym line; never the title itself, never twice. This
    is the line the 2026-11-30 audit read (scripts/also_called_audit.py printed it the same way)."""
    if rec.get("other_names"):
        return list(rec["other_names"])
    base = (rec.get("wikidata_names") or []) or (rec.get("display_synonyms") or [])
    out, seen = [], set()
    for n in ([rec["title_synonym"]] if rec.get("title_synonym") else []) + list(base):
        k = key(n)
        if not n or k in seen or k == key(rec.get("title")):
            continue
        seen.add(k)
        out.append(n)
    return out


def judge(rec: dict, ledger: Ledger) -> dict:
    """Each candidate's fate on this record: {"shown": [...], "waiting": [...], "dropped": [...], "foreign": [...]}."""
    out = {"shown": [], WAITING: [], DROPPED: [], FOREIGN: []}
    hand = bool(rec.get("other_names"))
    english = [rec.get("title")] + [ledger.names[(rec["slug"], k)] for k, (st, _) in ledger.by_slug.get(rec["slug"], {}).items()
                                     if st == KEPT]
    for n in candidates(rec):
        s = ledger.status(rec["slug"], n)
        if s == KEPT:
            out["shown"].append(n)
        elif s == DROPPED:
            out[DROPPED].append(n)
        elif hand:
            raise SystemExit(f"{LEDGER.name}: {rec['slug']}: the hand line's {n!r} has no ledger entry "
                             "(a name chosen by hand is 'kept, by hand')")
        elif foreign_name(n, english):
            out[FOREIGN].append(n)
        else:
            out[WAITING].append(n)
    return out


def waiting(records: list[dict], ledger: Ledger | None = None) -> list[dict]:
    """Every waiting name, in catalog order: [{"slug", "title", "name"}]."""
    ledger = ledger or load()
    return [{"slug": r["slug"], "title": r.get("title"), "name": n}
            for r in sorted(records, key=lambda r: r["slug"]) for n in judge(r, ledger)[WAITING]]


def _title_name(rec: dict, ledger: Ledger, title_synonym_fn, label: str | None, do_not_use) -> str | None:
    ts = rec.get("title_synonym")
    if not ts or ledger.kept(rec["slug"], ts):
        return ts
    if TITLE_SYNONYMS_HELD and HELD_TITLE_SYNONYMS.get(rec["slug"]) == ts:
        return ts
    kept = [n for n in (rec.get("display_synonyms") or []) if ledger.kept(rec["slug"], n)]
    why = (rec.get("why_it_matters") or {}).get("text")
    return title_synonym_fn(rec.get("title"), label, kept, [rec.get("description"), why], do_not_use)


def apply(records: list[dict], labels: dict | None = None, ledger: Ledger | None = None) -> dict:
    """Stamp ``also_called``, gate ``title_synonym`` and take search-drop names out of ``synonyms``. After
    attach_title_synonyms. Returns the counts for the log and the run summary."""
    from moleculefinder_etl.transform import assemble  # the title rule lives there
    ledger = ledger or load()
    skip = assemble.synonym_do_not_use()
    n = {"lines": 0, "names shown": 0, WAITING: 0, "waiting molecules": 0, DROPPED: 0, FOREIGN: 0,
         "titles held": [], "titles changed": [], "search removed": []}
    for rec in records:
        slug = rec["slug"]
        before = rec.get("title_synonym")
        rec["title_synonym"] = _title_name(rec, ledger, assemble.title_synonym, (labels or {}).get(rec.get("cid")), skip)
        if rec["title_synonym"] != before:
            n["titles changed"].append(f"{slug}: {before!r} -> {rec['title_synonym']!r}")
        elif before and not ledger.kept(slug, before):
            n["titles held"].append(f"{slug} ({before})")
        j = judge(rec, ledger)
        rec["also_called"] = j["shown"]
        n["lines"] += bool(j["shown"])
        n["names shown"] += len(j["shown"])
        n[WAITING] += len(j[WAITING])
        n["waiting molecules"] += bool(j[WAITING])
        n[DROPPED] += len(j[DROPPED])
        n[FOREIGN] += len(j[FOREIGN])
        syn = rec.get("synonyms")
        if syn:
            gone = [s for s in syn if ledger.status(slug, s) == DROPPED and (ledger.entry(slug, s) or {}).get("search") == "no"]
            if gone:
                rec["synonyms"] = [s for s in syn if s not in gone]
                n["search removed"] += [f"{slug}: {s}" for s in gone]
    check(records, ledger)
    return n


def check(records: list[dict], ledger: Ledger | None = None) -> None:
    """The ledger is total over every name a page shows: the line, and the title's parenthetical (kept, or one of the
    held six while the hold stands). Anything else stops the build."""
    ledger = ledger or load()
    problems = []
    for rec in records:
        slug = rec["slug"]
        for n in rec.get("also_called") or []:
            if not ledger.kept(slug, n):
                problems.append(f"{slug}: {n!r} is on the line but not kept in the ledger")
        ts = rec.get("title_synonym")
        if ts and not ledger.kept(slug, ts) and not (TITLE_SYNONYMS_HELD and HELD_TITLE_SYNONYMS.get(slug) == ts):
            problems.append(f"{slug}: the title's parenthetical {ts!r} is not kept in the ledger")
    if problems:
        raise SystemExit("names ledger: a shown name with no keeping read: " + "; ".join(problems[:20])
                         + (f" (and {len(problems) - 20} more)" if len(problems) > 20 else ""))
