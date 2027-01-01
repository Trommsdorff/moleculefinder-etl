"""Assemble the per-molecule record — the M1 contract that flows fetch → transform
→ load → export.

One rich, self-contained dict per molecule: identity + structure (from PubChem),
descriptors, parsed toxicity/GHS, functional-group + curated categories, curated
overlays merged, interactive hooks (`hooks.hooks_for`, plan §7.1), a build-time
2D SVG, and — attached in a second pass — top-N similarity edges. Every value is
labeled through `confidence.py`, and every source key is run through the license
firewall (`registry.assert_not_blocked`) as it is stamped on.
"""
from __future__ import annotations
import functools
import logging
import re

import yaml

from .weights import description_places, format_weight
from .confidence import label_for
from . import names, slugs, categories, hooks, structures, similarity, families, buckets, toxicity, renames
from . import ghs as ghs_wording
from ..config import SEEDS_DIR
from ..sources import registry
from ..sources.registry import LicenceRuleError, assert_not_blocked
from ..sources.wikidata import is_placeholder

log = logging.getLogger("mfetl")

# PubChem renamed these properties (CanonicalSMILES→ConnectivitySMILES,
# IsomericSMILES→SMILES); read the new names, fall back to the old for safety.
_ISO_KEYS = ("SMILES", "IsomericSMILES")
_CAN_KEYS = ("ConnectivitySMILES", "CanonicalSMILES")


def _src(key: str) -> str:
    """Stamp a source key, tripping the license firewall on any BLOCKED source."""
    assert_not_blocked(key)
    return key


def _first(props: dict, keys) -> "str | None":
    for k in keys:
        if props.get(k):
            return props[k]
    return None


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


@functools.lru_cache(maxsize=1)
def _food_hub_names() -> dict[str, str]:
    """{hub slug: name} from food_hubs.yaml. A curated overlay's ``foods:`` row names its category with the
    hub's own name when the hub exists, so a hub reads the same whichever molecule supplies it: with
    glucose and fructose off Table sugar (Garrett, 2026-11-10) sucrose's overlay row alone supplied the hub
    and its title-cased slug, "Table Sugar", would have changed /in/table-sugar's title."""
    data = yaml.safe_load((SEEDS_DIR / "food_hubs.yaml").read_text()) or {}
    return {str(k): v["name"] for k, v in data.items() if isinstance(v, dict) and v.get("name")}


def _titleize(slug: str) -> str:
    return slug.replace("-", " ").replace("_", " ").strip().title()


# Greek letters in chemical names. PubChem/Wikidata names arrive two broken ways: a
# mis-cased CAPITAL greek prefix (e.g. "Β-Hydroxybutyric" — that leading char is a greek
# capital beta, which reads as a latin "B"), and a spelled-out prefix ("alpha-Pinene").
# Positional/stereo prefixes are conventionally a LOWERCASE greek symbol, so normalize both.
# Capital Delta is left alone (the Δn double-bond convention, e.g. Δ9-THC). Word-bounded so
# ordinary words are safe (Betaine, Alanine, Gamma unaffected). Display title only; synonyms
# keep their spelled-out forms so "beta-..." stays searchable, and slugs are untouched.
_GREEK_WORD = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "omega": "ω"}
_GREEK_WORD_RE = re.compile(r"\b(" + "|".join(_GREEK_WORD) + r")-", re.I)


def _normalize_greek(name: "str | None") -> "str | None":
    if not name:
        return name
    out = _GREEK_WORD_RE.sub(lambda m: _GREEK_WORD[m.group(1).lower()] + "-", name)
    # Mis-cased capital greek (U+0391-03A9) -> lowercase (+0x20), except capital Delta.
    return "".join(chr(ord(c) + 0x20) if (0x391 <= ord(c) <= 0x3A9 and c != "Δ") else c
                   for c in out)


# Type slugs whose display name _titleize would mangle (acronyms).
_TYPE_NAMES = {"nsaid": "NSAID"}

# scope_family values that never become a /in/ hub. "other" is the Scope B CSV's
# explicit "no family fits" marker on 87 rows, not a family.
FAMILY_HUB_EXCLUDE = frozenset({"other"})


# Registry/cross-reference codes that make poor display or search synonyms.
_CODE_PREFIX = re.compile(
    r"^(SCHEMBL|DTXSID|DTXCID|CHEMBL|CHEBI|UNII|EINECS|NSC|AKOS|MFCD|ZINC|BDBM|"
    r"CID|SID|HMS|HY-|CAS-|EC-|RefChem|InChI|Q\d)", re.I)


def _is_code(s: str) -> bool:
    return (":" in s or bool(_CODE_PREFIX.match(s)) or bool(re.fullmatch(r"[\d\-]+", s))
            or (" " not in s and sum(c.isdigit() for c in s) >= 4))   # e.g. "SCHEMBL1055817"


def _clean_synonyms(syns, title: "str | None") -> list[str]:
    """Pick the display synonyms in PubChem's order, then STORE them in a stable one.

    Two different jobs, and conflating them is what made the snapshot churn. *Selection*
    has to follow PubChem's ordering, which is the only signal we have for which names a
    person would recognise (its head is remarkably stable: "acetaminophen, Paracetamol,
    4-Acetamidophenol..." for months). *Storage* must not, because further down that list
    PubChem freely swaps neighbours between rebuilds, and a pure re-sort of the shipped
    list removed 80 of the 156 synonym-only file changes in the 2026-09-06 weekly diff.

    So: take the first 12 non-code names the way we always did, then sort those twelve
    alphabetically with the title pinned first. An adjacent swap upstream now lands on
    the same stored list, and only a name genuinely entering or leaving the top twelve
    moves the file.
    """
    out: list[str] = []
    seen: dict[str, int] = {}          # dedup key -> slot in `out`
    for s in ([title] + list(syns or [])):
        s = (s or "").strip()
        if not s or _is_code(s):       # skip CAS/registry cross-reference codes
            continue
        low = s.lower()
        if low in seen:
            # "Advil" and "advil " are one name in two dresses. Which one PubChem happens
            # to list first is not stable, so pick the representative by the string itself.
            slot = seen[low]
            out[slot] = min(out[slot], s)
            continue
        seen[low] = len(out)
        out.append(s)
        if len(out) >= 12:
            break
    head = out[:1] if title and out and out[0].lower() == title.strip().lower() else []
    rest = out[len(head):]
    # casefold first so case alone cannot decide the order; the exact string breaks that tie.
    return head + sorted(rest, key=lambda s: (s.casefold(), s))


# ── Display synonyms (Garrett, 2026-09-12) ───────────────────────────────────────────────────
# `synonyms` above is the search list, stored alphabetically for determinism since run 3, and
# the page used to print its first four, so acetaminophen's line under the H1 led with
# "4'-Hydroxyacetanilide". This is a separate list for reading: Wikidata's English label and
# aliases in Wikidata's order, then those stored PubChem synonyms, kept only when a reader can
# use the name. Every input is deterministic (the label and aliases come in each item's own
# stored order, see sources/wikidata.py::names_for_qids), so the line is too.
DISPLAY_SYNONYMS_MAX = 4
DISPLAY_SYNONYM_MAX_LEN = 25
_NAME_PUNCTUATION = frozenset(" -'’")      # space, hyphen, straight and curly apostrophe
# A one-letter word followed by a space marks a garbled name (Garrett, 2026-09-12): a space dropped
# into a word ("C ochineal") or a hyphen lost ("N acetylcysteine", "L Thyroxin beta"). Words are
# split on spaces, so a letter joined by a hyphen or an apostrophe is not a word ("E-Z Prep",
# "baker's ammonia"), and a letter that ends the name has no space after it ("vitamin A"). The rule
# is literal: it also drops real names written that way ("neovitamin A acid", "K citrate").
_GARBLED_NAME = re.compile(r"(?:^| )[^\W\d_] ")


def _readable_name(s: str) -> bool:
    """Starts with a letter; only letters, spaces, hyphens and apostrophes; 25 characters or
    fewer; not all capitals beyond 5 characters ("APAP" stays, "CAFFEINE" does not); no
    one-letter word followed by a space ("C ochineal" is garbled)."""
    if not s or len(s) > DISPLAY_SYNONYM_MAX_LEN or not s[0].isalpha():
        return False
    if not all(c.isalpha() or c in _NAME_PUNCTUATION for c in s):
        return False
    if _GARBLED_NAME.search(s):
        return False
    return not (len(s) > 5 and s == s.upper())


# A name this many single-letter edits from the title, or fewer, is the title respelled.
NEAR_TITLE_EDITS = 2
_GREEK_SPELLED = {letter: word for word, letter in _GREEK_WORD.items()}    # "β" -> "beta"


def _title_forms(title: "str | None") -> list[str]:
    """The title as names are compared with it: casefolded, plus a copy with its Greek letters
    spelled out. The page prints "β-Alanine" (_normalize_greek) where the sources say
    "beta-alanine", and that is the title, not another name for it."""
    own = (title or "").strip().casefold()
    if not own:
        return []
    spelled = "".join(_GREEK_SPELLED.get(c, c) for c in own)
    return [own] if spelled == own else [own, spelled]


def _within_edits(a: str, b: str, limit: int) -> bool:
    """True when ``a`` and ``b`` are at most ``limit`` single-letter edits apart (Levenshtein)."""
    if abs(len(a) - len(b)) > limit:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return False
        prev = cur
    return prev[-1] <= limit


def _near_title(key: str, forms: list[str]) -> bool:
    """A casefolded name that contains the title, sits inside it, or is within two letters of it."""
    return any(t in key or key in t or _within_edits(key, t, NEAR_TITLE_EDITS) for t in forms)


def display_synonyms(title: "str | None", wikidata_names, pubchem_synonyms,
                     do_not_use=None) -> list[str]:
    """Up to four names for the line under the H1; the title's parenthetical is one of them.

    ``wikidata_names`` is the chosen item's English label followed by its aliases, in that
    order; ``pubchem_synonyms`` the stored synonym list. A near duplicate of the title is
    dropped (Garrett, 2026-09-12), case-insensitively: a name that contains the title
    ("Aluminium flake"), sits inside it ("Al"), or is within two letters of it ("aluminum" under
    Aluminium, "acyclovir" under Aciclovir). So is a name on the do-not-use list, which names
    something other than the molecule ("chamomile" under Apigenin): ``do_not_use`` is the
    casefolded list, the seed file by default (see synonym_do_not_use). So is a Latin remedy or
    pharmacopoeia label name ("Aurum Metallicum", latin_pharmacy_name). Duplicates are compared
    case-insensitively and the first one kept. The four are counted after the filters, so a
    dropped name makes room.
    """
    forms = _title_forms(title)
    skip = synonym_do_not_use() if do_not_use is None else do_not_use
    out: list[str] = []
    seen: set[str] = set()
    for raw in [*(wikidata_names or []), *(pubchem_synonyms or [])]:
        name = (raw or "").strip()
        key = name.casefold()
        if (not _readable_name(name) or key in seen or key in skip or _near_title(key, forms)
                or latin_pharmacy_name(name)):
            continue
        seen.add(key)
        out.append(name)
        if len(out) == DISPLAY_SYNONYMS_MAX:
            break
    return out


# ── Latin pharmacy and remedy names (Garrett's ruling at the phase 8 deploy, 2026-11-14) ──────
# Gold's line read "Also called Aurum Metallicum": the label name of a homeopathic remedy, which
# PubChem lists as a synonym. Homeopathic and old pharmacopoeia labels name a substance in Latin, a
# noun and a Latin adjective ("Argentum metallicum", "Natrum muriaticum", "Acidum citricum",
# "Calcarea gluconica", "Carboneum oxygenisatum", "Kali iodatum") or a Latin genitive salt
# ("Natrii sulphis", "Calcii gluconas"). Nobody calls the substance that, so such a name never
# reaches the line under the H1, the "What else is X called?" answer or the title. The search list
# (`synonyms`) keeps them. The rule reads the words' Latin endings, which English never uses, and
# every word of the name must be Latin-shaped, so "fused silica" or "colloidal silica" is not one.
# A one-word Latin form ("Silicium", "Argentum", "Tomoxetinum") is not judged by this rule: it
# cannot be told apart from a real name by its shape ("Meldonium", "Columbium").
_LATIN_QUALIFIER = re.compile(r"^(?:[a-z]+(?:icum|icus|osum)|crudum|purum|[a-z]*(?:od|or|ur|is|om|yd)atum"
                              r"|acidum|alcoholum)$")
_METALLICUM = re.compile(r"^metal+icum$")                     # and its misspellings ("Metalicum")
_LATIN_NOUN = re.compile(r"^[a-z]+(?:um|ea|ia|ii|i|[^o]us)$")    # not "-ous": "vitreous", "diatomaceous"
_LATIN_FEMININE_QUALIFIER = re.compile(r"^[a-z]+ica$")       # after "Calcarea" or "Magnesia" only
_LATIN_SALT = re.compile(r"^[a-z]+(?:as|is)$")                # after a genitive: "Natrii sulphis"


def latin_pharmacy_name(name: str) -> bool:
    """True for a Latin remedy or pharmacopoeia label name ("Aurum Metallicum", "Natrum muriaticum",
    "Acidum lacticum", "Calcarea gluconica", "Natrii sulphis"); see the note above."""
    words = (name or "").casefold().replace("-", " ").split()
    if any(_METALLICUM.match(w) for w in words):
        return True
    if len(words) not in (2, 3):
        return False
    if (any(_LATIN_QUALIFIER.match(w) for w in words)
            and all(_LATIN_QUALIFIER.match(w) or _LATIN_NOUN.match(w) for w in words)):
        return True
    if len(words) == 2:
        first, second = words
        if first.endswith(("ea", "ia")) and _LATIN_FEMININE_QUALIFIER.match(second):
            return True
        if first.endswith("ii") and _LATIN_SALT.match(second):
            return True
    return False


def _wikidata_names(row: dict) -> list:
    """The canon row's Wikidata label, then its aliases."""
    return [row.get("wikidata_label"), *(row.get("wikidata_aliases") or [])]


def wikidata_display_names(title: "str | None", row: dict) -> list[str]:
    """Up to four other names from Wikidata alone: the label, then the aliases, through exactly the
    synonym line's filters (readable, not the title or a near duplicate of it, not on the do-not-use
    list) with no PubChem synonym behind them (Garrett, 2026-10-21: PubChem's trade-name noise must
    not reach the "What else is X called?" answer). Exported on its own as ``wikidata_names``."""
    return display_synonyms(title, _wikidata_names(row), [])


# ── Names that are not the molecule (Garrett, 2026-09-12) ────────────────────────────────────
# PubChem lists some synonyms that name something else: the plant a compound is found in, the
# insect a pigment is made from, a class of compounds, a material. They stay off the synonym line
# (display_synonyms) and out of the title's parenthetical (title_synonym).
SYNONYM_DO_NOT_USE = SEEDS_DIR / "synonym_do_not_use.yaml"


@functools.lru_cache(maxsize=1)
def synonym_do_not_use() -> frozenset:
    """The casefolded names never shown as another name for a molecule (seeds/synonym_do_not_use.yaml):
    not on the synonym line and not in the title's parenthetical. Every entry needs a name and a
    reason, and a duplicate fails the run."""
    if not SYNONYM_DO_NOT_USE.exists():
        return frozenset()
    names: list[str] = []
    problems: list[str] = []
    for entry in yaml.safe_load(SYNONYM_DO_NOT_USE.read_text()) or []:
        name = str((entry or {}).get("name") or "").strip()
        if not name or not str((entry or {}).get("why") or "").strip():
            problems.append(f"an entry needs a name and a why: {entry!r}")
            continue
        names.append(name.casefold())
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        problems.append("listed twice: " + ", ".join(dupes))
    if problems:
        raise SystemExit(f"{SYNONYM_DO_NOT_USE.name}: " + "; ".join(problems))
    return frozenset(names)


ESSENTIAL_AMINO_ACIDS = SEEDS_DIR / "essential_amino_acids.yaml"


def attach_essential_amino_acids(records: list[dict]) -> list[str]:
    """``rec['body_line']`` ({text, confidence, source}) on the nine essential amino acids
    (seeds/essential_amino_acids.yaml, brief queue-text-b-2026-12 item 2): the line the page prints in place of "Your own
    body makes this one.", which is not true of them. The seed's ``line``, ``reason`` and names are needed, and each name
    must be one of the body's own amino acids in the catalog; anything else stops the build. Returns the slugs."""
    seed = yaml.safe_load(ESSENTIAL_AMINO_ACIDS.read_text()) or {}
    text = " ".join(str(seed.get("line") or "").split())
    names = [str(s) for s in seed.get("molecules") or []]
    by_slug = {r["slug"]: r for r in records}
    problems = []
    if not text or not str(seed.get("reason") or "").strip() or not names:
        problems.append("needs line, reason and molecules")
    if any(d in text for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line")
    done = []
    for slug in names:
        rec = by_slug.get(slug)
        if rec is None:
            continue                     # a molecule not in this build (a smoke canon); the full build has them all
        if (rec.get("scope_bucket"), rec.get("scope_family")) != ("body-endogenous", "amino-acid"):
            problems.append(f"{slug}: is not among the body's own amino acids")
        rec["body_line"] = {"text": text, "confidence": "from_source", "source": _src("curated")}
        done.append(slug)
    if problems:
        raise SystemExit(f"{ESSENTIAL_AMINO_ACIDS.name}: " + "; ".join(problems))
    return done


OTHER_NAMES = SEEDS_DIR / "other_names.yaml"


def attach_other_names(records: list[dict], shipped: dict | None = None, held: list | None = None) -> list[str]:
    """``rec['other_names']``, the "Also called" line chosen by hand (seeds/other_names.yaml; the chemistry findings,
    2026-11-30). Every name must be one the record carries (its PubChem synonyms, its Wikidata names, its built
    line, or its Wikipedia title, the name the record is listed under there), compared without case, and none may be
    on the do-not-use list; otherwise the build stops. Returns the slugs.

    A name the record no longer carries but its page showed last week (``shipped``: {slug: the shipped record}, its
    hand line or its "Also called" line) is not a stop: it stays on the line and is appended to ``held`` for the run's
    report (transform/name_hold.py). A name that did not ship is a typing mistake of ours and still stops.

    The Wikipedia title counts since the American-spelling brief (spelling-us-2026-12, lines 4 and 6): a page that
    takes its American or US name as its title keeps the name it was titled by on "Also called", and for aluminium
    hydroxide that name ("Aluminium hydroxide", Wikipedia's title) is not among PubChem's first synonyms."""
    if not OTHER_NAMES.exists():
        return []
    seed = yaml.safe_load(OTHER_NAMES.read_text()) or {}
    by_slug = {r["slug"]: r for r in records}
    skip = synonym_do_not_use()
    problems: list[str] = []
    done: list[str] = []
    for slug, entry in seed.items():
        names = [" ".join(str(n).split()) for n in ((entry or {}).get("names") or [])]
        rec = by_slug.get(slug)
        if rec is None:
            continue                     # a molecule not in this build (a smoke canon); the full build has them all
        if not names or not str((entry or {}).get("why") or "").strip():
            problems.append(f"{slug}: needs names and a why")
            continue
        carried = {str(n).casefold() for key in ("synonyms", "wikidata_names", "display_synonyms")
                   for n in (rec.get(key) or []) if n}
        if rec.get("wikipedia_title"):
            carried.add(str(rec["wikipedia_title"]).casefold())
        prior = (shipped or {}).get(slug) or (shipped or {}).get(renames.old_slug(slug)) or {}
        showed = {str(n).casefold() for key in ("other_names", "also_called") for n in (prior.get(key) or [])}
        for n in names:
            if n.casefold() not in carried:
                if n.casefold() in showed:
                    if held is not None:
                        held.append({"page": f"/m/{slug}", "slug": slug, "name": n})
                else:
                    problems.append(f"{slug}: {n!r} is not a name the record carries, and it has not shipped before")
            if n.casefold() in skip:
                problems.append(f"{slug}: {n!r} is on the do-not-use list")
            if any(d in n for d in ("\u2014", "\u2013")):
                problems.append(f"{slug}: a dash in {n!r}")
        rec["other_names"] = names
        done.append(slug)
    if problems:
        raise SystemExit(f"{OTHER_NAMES.name}: " + "; ".join(problems))
    return done


# ── The title's parenthetical (Garrett, 2026-09-12) ──────────────────────────────────────────
# Run 6 put the first display synonym in the title wherever it fit: 608 of 788, including
# "Caffeine (Guaranine)", "Sucrose (Saccharose)" and "Aciclovir (Acyclovir)". It is selective
# now, and chosen here because its first rule needs the Wikidata label, which the web never sees.
def title_synonym(title: "str | None", label: "str | None", names, texts,
                  do_not_use=frozenset()) -> "str | None":
    """The name in the title's parenthetical, or None.

    Never when the title already has a parenthesis ("Estradiol (medication)"). Otherwise the
    Wikidata English label when it differs from our title: "Acetaminophen (Paracetamol)". The
    label differs when it survived display_synonyms, which drops the title and its near
    duplicates, so a respelled or unreadable label does not count. Otherwise the first display
    synonym that the page's own description or why_it_matters text also uses, as a whole word
    in any case: "Sodium bicarbonate (Baking soda)". Otherwise None. A name on the do-not-use
    list (casefolded, see synonym_do_not_use) is passed over by both rules, even though
    display_synonyms has already dropped it. ``names`` is the display list and the name comes
    back spelled as it is there; the web capitalises it.
    """
    if not title or "(" in title:
        return None
    names = [n for n in (names or []) if n and n.casefold() not in do_not_use]
    key = (label or "").strip().casefold()
    for n in names:
        if key and n.casefold() == key:
            return n
    for n in names:
        if any(_uses_name(text, n) for text in (texts or []) if text):
            return n
    return None


def _uses_name(text: str, name: str) -> bool:
    """``name`` appears in ``text`` as a whole word or phrase, in any case: "baking soda" is in
    "Baking soda. It releases...", and "tea" is not in "steam"."""
    return re.search(rf"(?<![^\W\d_]){re.escape(name)}(?![^\W\d_])", text, re.IGNORECASE) is not None


# ── One-element records (Garrett's ruling on the phase 10 review, 2026-11-15; built in phase 3A) ──
# On a record whose formula is one element (Fe, I2, O3), PubChem's synonym list is mostly the names
# of products that contain the element, indexed from their labels: bismuth "Colitis", polonium "Mens
# external delayed", iron "Ancor B, Ferrovac E". No rule tells them from a medicine's brand, so the
# "Also called" line on such a record uses Wikidata's names only, as the Short answers already do
# (Garrett, 2026-10-21). One exception keeps the frozen titles where they are: a PubChem name the
# page's own description or curated line uses as a whole word stays ("Chrome" under chromium,
# whose description speaks of chrome plating and whose title carries it). It applies to no other
# element today. Runs after attach_descriptions (the descriptions never read this line) and
# before attach_title_synonyms (which reads it).
_ONE_ELEMENT = re.compile(r"[A-Z][a-z]?\d*")


def one_element(rec: dict) -> bool:
    """True when the record's formula is a single element, with or without a count (Fe, I2, O3)."""
    return bool(_ONE_ELEMENT.fullmatch(rec.get("molecular_formula") or ""))


def apply_one_element_names(records: list[dict]) -> int:
    """Narrow every one-element record's ``display_synonyms`` to its Wikidata names, plus a PubChem
    name its own description or curated line uses. Returns how many lines changed."""
    changed = 0
    for rec in records:
        if not one_element(rec):
            continue
        texts = [rec.get("description"), (rec.get("why_it_matters") or {}).get("text")]
        wd = list(rec.get("wikidata_names") or [])
        own = {n.casefold() for n in wd}
        kept = [n for n in rec.get("display_synonyms") or []
                if n.casefold() not in own and any(_uses_name(t, n) for t in texts if t)]
        line = (wd + kept)[:DISPLAY_SYNONYMS_MAX]
        if line != rec.get("display_synonyms"):
            changed += 1
        rec["display_synonyms"] = line
    return changed


# ── Where an element's symbol comes from (Garrett, 2026-11-15; phase 3A) ──────────────────────
# Eleven symbols are not the English name's letters: Na from natrium, Fe from ferrum, W from wolfram.
# A small curated seed (seeds/element_symbols.yaml) gives each one's source name, shown as a short
# line on the element's page; kind Editorial, source MoleculeFinder curated.
ELEMENT_SYMBOLS = SEEDS_DIR / "element_symbols.yaml"


@functools.lru_cache(maxsize=1)
def element_symbols() -> dict:
    """slug -> {symbol, name, line} from the seed; each line must name its symbol and its name."""
    if not ELEMENT_SYMBOLS.exists():
        return {}
    data = yaml.safe_load(ELEMENT_SYMBOLS.read_text()) or {}
    out, problems = {}, []
    for slug, e in (data.get("elements") or {}).items():
        sym, name, line = (str((e or {}).get(k) or "").strip() for k in ("symbol", "name", "line"))
        if not (sym and name and line and (e or {}).get("from")):
            problems.append(f"{slug}: needs symbol, name, line and from")
        elif sym not in line or name not in line or not line.endswith("."):
            problems.append(f"{slug}: the line must name {sym} and {name} and end with a full stop")
        else:
            out[slug] = {"symbol": sym, "name": name, "line": line}
    if problems:
        raise SystemExit(f"{ELEMENT_SYMBOLS.name}: " + "; ".join(problems))
    return out


def attach_symbol_origins(records: list[dict]) -> int:
    """``symbol_origin`` on each seeded element record, and on no other (an absent key, not a null,
    so the 904 other records' files do not change and IndexNow resubmits none of them). A seed entry
    whose record is missing, or whose symbol is not the record's formula, stops the build."""
    seed = element_symbols()
    by_slug = {r["slug"]: r for r in records}
    problems = []
    for slug, e in seed.items():
        rec = by_slug.get(slug)
        if rec is None:
            problems.append(f"{slug}: not in the catalog")
        elif rec.get("molecular_formula") != e["symbol"]:
            problems.append(f"{slug}: formula {rec.get('molecular_formula')!r} is not {e['symbol']!r}")
        else:
            rec["symbol_origin"] = {**e, "confidence": "from_source", "source": _src("curated")}
    if problems:
        raise SystemExit(f"{ELEMENT_SYMBOLS.name}: " + "; ".join(problems))
    return len(seed)


def attach_title_synonyms(records: list[dict], labels: dict, do_not_use=None) -> None:
    """Stamp ``rec['title_synonym']`` on every record. Call after attach_descriptions, because
    the second rule reads the description. ``labels`` maps a CID to its Wikidata English label;
    ``do_not_use`` defaults to the seed list."""
    skip = synonym_do_not_use() if do_not_use is None else do_not_use
    for rec in records:
        why = (rec.get("why_it_matters") or {}).get("text")
        rec["title_synonym"] = title_synonym(rec.get("title"), labels.get(rec["cid"]),
                                             rec.get("display_synonyms"), [rec.get("description"), why],
                                             skip)


# A CAS Registry Number is 2–7 + 2 + 1 digits. The last digit is a checksum, which we verify
# so a same-shaped code (an EC number, a random dashed id) is never mistaken for a CAS.
_CAS_RE = re.compile(r"\b(\d{2,7}-\d{2}-\d)\b")


def _cas_checksum_ok(cas: str) -> bool:
    body, check = cas.replace("-", "")[:-1], int(cas[-1])
    return sum(int(d) * i for i, d in enumerate(reversed(body), start=1)) % 10 == check


def _extract_cas(syns) -> "str | None":
    """First checksum-valid CAS Registry Number among the PubChem synonyms (else None).
    ``_clean_synonyms`` drops CAS strings from the display list; this pulls the real one out
    so the web can show it beside the PubChem CID as an identity code."""
    for s in syns or []:
        m = _CAS_RE.search(str(s))
        if m and _cas_checksum_ok(m.group(1)):
            return m.group(1)
    return None


def _descriptors(props: dict) -> dict:
    return {
        "xlogp": props.get("XLogP"), "tpsa": props.get("TPSA"),
        "h_bond_donors": props.get("HBondDonorCount"),
        "h_bond_acceptors": props.get("HBondAcceptorCount"),
        "rotatable_bonds": props.get("RotatableBondCount"),
        "complexity": props.get("Complexity"), "formal_charge": props.get("Charge"),
        "confidence": label_for("descriptor"),
    }


def _prop(key: str, value, unit: "str | None", kind: str, source: str) -> dict:
    numeric = isinstance(value, (int, float))
    return {"key": key, "value_num": value if numeric else None,
            "value_text": None if numeric else str(value), "unit": unit,
            "confidence": label_for(kind), "source": _src(source)}


def _route(raw: "str | None") -> str:
    r = (raw or "oral").lower()
    return r if r in {"oral", "dermal", "inhalation", "iv"} else "other"


def _merge_curated(rec: dict, curated: dict) -> None:
    """Fold a curated YAML overlay into the record (hooks inputs, foods, editorial)."""
    cur: dict = {}
    hooks_c = curated.get("hooks") or {}

    sis = hooks_c.get("still_in_system") or {}
    if sis.get("half_life_hours") is not None:
        rec["half_life_hours"] = sis["half_life_hours"]
        rec["properties"].append(_prop("half_life_hours", sis["half_life_hours"], "h", "curated_fact", "curated"))
    if sis.get("serving_mg") is not None:
        cur["serving_mg"] = sis["serving_mg"]
        rec["properties"].append(_prop("serving_mg", sis["serving_mg"], "mg", "curated_fact", "curated"))

    dp = hooks_c.get("dose_poison") or {}
    if dp.get("ld50_mg_per_kg") is not None:
        row = {"endpoint": "LD50", "species": (dp.get("species") or "rat"),
               "route": _route(dp.get("route", "oral")), "value_num": dp["ld50_mg_per_kg"],
               "unit": "mg/kg", "confidence": label_for("ld50_raw")}
        key = (row["species"], row["route"], row["value_num"])
        # The source-licence rule (2026-10-23): a hand-pinned LD50 is a choice among reported
        # values, not a value of its own, so it must be one a displayable source reports with
        # the same species and route (parse_ld50 already kept only those). A pin that traces
        # to nothing stops the build rather than ship an unsourced number.
        traced = next((t for t in rec["toxicity"]
                       if (t["species"], t["route"], t["value_num"]) == key), None)
        if traced is None:
            raise LicenceRuleError(
                f"{rec.get('slug')}: the curated dose_poison pin {row['value_num']} mg/kg "
                f"({row['species']}, {row['route']}) is not reported by any source that may be "
                f"displayed; fix the pin in sources/curated/ or remove it")
        row["sources"] = list(traced.get("sources") or [])
        if traced.get("qualifier"):                  # a limit stays a limit (toxicity.py, 2026-11-15)
            row["qualifier"] = traced["qualifier"]
        rec["toxicity"] = [row] + [t for t in rec["toxicity"] if t is not traced]
        # A curated dose_poison overlay is hand-decided, so it wins outright over the
        # parsed rows, route and all. _apply_best_oral_ld50 leaves it alone.
        rec["ld50_mg_per_kg"] = dp["ld50_mg_per_kg"]
        rec["ld50_route"] = row["route"]
        rec["ld50_species"] = row["species"]
        if row.get("qualifier"):
            rec["ld50_qualifier"] = row["qualifier"]

    if curated.get("capsaicinoid_ppm") is not None:
        ppm = curated["capsaicinoid_ppm"]
        cur["capsaicinoid_ppm"] = ppm
        rec["scoville_shu"] = round(ppm * 16)            # SHU ≈ ppm × 16 (plan §7)
        rec["properties"].append(_prop("scoville_shu", rec["scoville_shu"], "SHU", "scoville", "curated"))
    elif curated.get("scoville_shu") is not None:
        # Direct pure-compound Scoville for pungent molecules that aren't capsaicinoids
        # (e.g. piperine), where a capsaicinoid ppm would be meaningless.
        rec["scoville_shu"] = curated["scoville_shu"]
        rec["properties"].append(_prop("scoville_shu", rec["scoville_shu"], "SHU", "scoville", "curated"))

    # Relative sweetness is not an overlay field: relationships.attach_sweetness reads it, with its
    # named source, from sources/seeds/sweetness.yaml (SEO run 1, 2026-10-28).

    if curated.get("smell_card"):
        cur["smell_card"] = curated["smell_card"]

    for food in curated.get("foods") or []:
        fslug = food.get("category")
        if fslug:
            rec["categories"].append({"slug": fslug, "name": _food_hub_names().get(fslug) or _titleize(fslug), "kind": "food",
                                      "note": food.get("note"), "confidence": label_for("curated_fact"),
                                      "source": _src("curated")})

    # Type / role tags (stimulant, methylxanthine, sweetener, ...): a curated
    # "what kind of molecule is this" membership that powers the roam role pills
    # and its own /in/<type> page.
    for tslug in curated.get("types") or []:
        rec["categories"].append({"slug": tslug, "name": _TYPE_NAMES.get(tslug, _titleize(tslug)), "kind": "type",
                                  "confidence": label_for("curated_fact"), "source": _src("curated")})

    if curated.get("editorial"):
        rec["content_blocks"].append({"block_type": "editorial", "body_md": curated["editorial"].strip()})

    if curated.get("tier"):
        rec["tier"] = curated["tier"]
    rec["curated"] = cur


def _apply_primary_ld50(rec: dict) -> None:
    """Stamp the molecule's one LD50 (value, route, species) and lead the toxicity list with it.

    toxicity.primary_ld50 chooses it; a curated dose_poison overlay has already pinned one by
    hand and keeps it (caffeine and capsaicin, each the row the rule would choose anyway).
    Leading the list with that row is what makes the Safety panel's first row the same LD50
    the dose hook, the boards and the /vs tables read. The other rows keep their order.

    A limit is not a value (2026-11-15): when the source gave the chosen figure as a bound ("> 10,000
    mg/kg"), the record says so in `ld50_qualifier` (toxicity.QUALIFIERS). The key is written ONLY
    then, so a record with a plain LD50 is byte for byte what it was; absent means a value."""
    if rec.get("ld50_mg_per_kg") is None:
        row = toxicity.primary_ld50(rec.get("toxicity"), rec.get("slug"))
        if row:
            rec["ld50_mg_per_kg"] = row["value_num"]
            rec["ld50_route"] = row["route"]
            rec["ld50_species"] = row["species"]
            if row.get("qualifier"):
                rec["ld50_qualifier"] = row["qualifier"]
            if row.get("form"):                      # the source's form (toxicity.apply_forms); absent = the record's own
                rec["ld50_form"] = row["form"]
    if rec.get("ld50_mg_per_kg") is None:
        return
    chosen = (rec["ld50_species"], rec["ld50_route"], rec["ld50_mg_per_kg"], rec.get("ld50_qualifier"))
    rows = rec["toxicity"]
    at = next((i for i, t in enumerate(rows) if toxicity.row_key(t) == chosen), None)
    if at:
        rows.insert(0, rows.pop(at))


# Garrett's ruling 3 (2026-12-06; release B): "Salts of organic acids" is its own family hub. A record the seed files as
# an organic acid whose structure is a carboxylate ANION with a positive ion beside it (sodium benzoate, potassium
# sorbate, calcium citrate ...) is a salt, not an acid: it has no acidic hydrogen on the carboxyl group left. A lone
# carboxylate anion (propionate) has no counter-ion and is not a salt: it stays. One rule, so a new salt row cannot be
# misfiled (tests/test_release_b.py).
# The carboxylate carbon carries a carbon or a single hydrogen (release C, as the carboxylic-acids group asks): a
# carbonate or bicarbonate ion (C(=O)([O-])[O-], every carbon neighbour an oxygen) is an inorganic salt, not one of these.
_CARBOXYLATE = "[CX3;$([CX3H1]),$([CX3][#6])](=O)[OX1-]"
_CATION = "[+,+2,+3,+4;!$([N+](=O)[O-]);!$([#7+][O-])]"   # +2 and up too: calcium and magnesium salts


# Release C line 7 (2026-12-16): the same rule for a record still filed under "other" (no family fits): a carboxylate
# anion with a positive ion beside it is a salt of an organic acid too (chromium(III) picolinate, lithium orotate,
# magnesium glycinate, tartrazine, thiomersal; tests/test_release_c.py).
SALT_FROM_FAMILIES = ("organic-acid", "other")


def ruled_family(rec: dict, family: str | None) -> str | None:
    """The family a record is filed under after the ruled rules (release B, C): an organic acid's salt is a salt."""
    if family not in SALT_FROM_FAMILIES:
        return family
    smiles = rec.get("isomeric_smiles") or rec.get("canonical_smiles") or ""
    if "." not in smiles:
        return family
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return family
    if mol.HasSubstructMatch(Chem.MolFromSmarts(_CARBOXYLATE)) and mol.HasSubstructMatch(Chem.MolFromSmarts(_CATION)):
        return "organic-acid-salt"
    return family


def apply_scope_bucket(rec: dict, bucket: "str | None", family: "str | None") -> None:
    """Stamp a record's Scope B bucket + family, and add a kind:"bucket" category so the
    bucket is roamable (its own /in/<bucket> page) and drives the primary color. Idempotent."""
    family = ruled_family(rec, family)
    rec["scope_bucket"] = bucket
    rec["scope_family"] = family
    if bucket:
        # Drop a curated type tag that duplicates the bucket slug (e.g. a type:"sweetener"
        # alongside bucket:"sweetener"): the web shows buckets under "Category" and types under
        # "Type", so the same word would appear twice. The bucket is the canonical membership.
        rec["categories"] = [c for c in rec["categories"]
                             if not (c.get("kind") == "type" and c.get("slug") == bucket)]
        if not any(c.get("kind") == "bucket" for c in rec["categories"]):
            rec["categories"].append({"slug": bucket, "name": buckets.bucket_label(bucket) or _titleize(bucket),
                                      "kind": "bucket", "confidence": label_for("curated_fact"),
                                      "source": _src("curated")})
    # kind:"family" (build plan 2026-09-05, phase 3). scope_family is set on 100% of
    # records and was never emitted as a category, so 36 ready-made groupings existed in
    # the data and none of them had a page. Thin ones are pruned later by
    # prune_thin_categories, so a one-member family never becomes a hub.
    #
    # "other" is the CSV's explicit "no family fits" value on 87 rows. A hub called
    # Other compounds holding a sixth of the canon would be a page about nothing, so it
    # is the one family that never gets one.
    if family and family not in FAMILY_HUB_EXCLUDE:
        label = ((_phrases().get("families") or {}).get(family) or {}).get("hub") or _titleize(family)
        if not any(c.get("kind") == "family" for c in rec["categories"]):
            rec["categories"].append({"slug": family, "name": label, "kind": "family",
                                      "confidence": label_for("curated_fact"),
                                      "source": _src("curated")})


# ── Descriptions (build plan 2026-09-05, phase 1) ────────────────────────────
# Until 2026-09 the meta description, the on-page "What is X?" answer and the
# FAQPage JSON-LD all read from Wikidata's one-line description, which for 292 of
# 498 molecules is the string "chemical compound": 498 pages, 164 distinct
# descriptions, mean length 30 characters. Search engines correctly read that as
# thin duplicated content.
#
# `build_description` composes a specific, unique sentence for EVERY record out of
# fields every record already has. The wording lives in
# sources/seeds/description_phrases.yaml so it stays consistent and editable.
#
# A curated `why_it_matters` line, when present, LEADS the description: it is the
# better sentence and it is the site's own voice. The template then supplies the
# identity clause behind it. That composition (rather than the plan's plain
# fallback chain) is deliberate: many curated lines are short by design, because
# they are also the roam SELECTED panel's caption, and a 41-character meta
# description is the exact failure this phase exists to fix. Composing keeps the
# curated voice AND clears the floor; a future short curated line cannot
# reintroduce the problem.
DESCRIPTION_PHRASES = SEEDS_DIR / "description_phrases.yaml"
MIN_DESCRIPTION = 100          # the floor verify-snapshot.mjs enforces on the web side
_warned_families: set = set()


@functools.lru_cache(maxsize=1)
def _phrases() -> dict:
    if not DESCRIPTION_PHRASES.exists():
        return {"families": {}, "buckets": {}, "ghs_pictograms": {}, "functional_groups": {}}
    return yaml.safe_load(DESCRIPTION_PHRASES.read_text()) or {}


def _fmt_num(v: float) -> str:
    """1580.0 -> '1,580'; 152.15 -> '152'; 0.0006 -> '0.0006'."""
    if v is None:
        return ""
    if abs(v) >= 10:
        return f"{round(v):,}"
    if abs(v) >= 1:
        return f"{v:.1f}".rstrip("0").rstrip(".")
    return f"{v:g}"


def _family_phrase(rec: dict) -> tuple[str, str]:
    """(article, noun phrase) for the record's scope family."""
    fam = (rec.get("scope_family") or "").strip().lower()
    entry = (_phrases().get("families") or {}).get(fam)
    if entry:
        return entry.get("article", "a"), entry.get("phrase", "compound")
    if fam and fam not in _warned_families:
        _warned_families.add(fam)
        log.warning("  description: no phrase for scope_family %r (falling back to 'compound'); "
                    "add it to description_phrases.yaml", fam)
    return "a", "compound"


def _identity_clause(rec: dict) -> str:
    """'Vanillin (C8H8O3, 152 g/mol) is a phenolic compound found in everyday food
    and flavor.' Hand-modeled macromolecules have no formula or weight, so they get
    the same sentence without the parenthetical."""
    article, phrase = _family_phrase(rec)
    bucket = _bucket_phrase(rec)
    # Release B (section 1, the padding rule at its root): a bucket clause that only restates the family ("an
    # over-the-counter medicine sold over the counter") is left off.
    if bucket and " ".join(bucket.split()[-3:]).replace("-", " ") in phrase.replace("-", " "):
        bucket = None
    ident = rec["title"]
    # The conventional formula where the seed gives one (KI, not IK: ruling 5, release B section 4).
    formula, mw = rec.get("formula_conventional") or rec.get("molecular_formula"), rec.get("molecular_weight")
    weight = format_weight(mw, description_places(mw)) if mw else None             # the one weight formatter
    if formula and mw:
        ident = f"{ident} ({formula}, {weight} g/mol)"
    elif formula:
        ident = f"{ident} ({formula})"
    own = (_phrases().get("identity_phrases") or {}).get(rec.get("slug"))
    if own:                                   # a hand-written clause (the chemistry findings, 2026-11-30)
        return f"{ident} is {' '.join(str(own).split())}."
    if phrase == "compound" and not bucket:
        # Never "is a compound" as the only fact (release B): say what the record does hold, or nothing.
        if formula and mw:
            return f"{rec['title']} has the formula {formula} and a molecular weight of {weight} g/mol."
        return f"{rec['title']} has the formula {formula}." if formula else ""
    return f"{ident} is {article} {phrase}" + (f" {bucket}." if bucket else ".")


def _bucket_phrase(rec: dict) -> str | None:
    """The bucket's clause, or None where description_phrases.yaml ``bucket_only_for`` keeps it to some families and
    molecules and this record is not one of them (the chemistry findings, 2026-11-30: glucosamine is no nutrient)."""
    bucket = rec.get("scope_bucket") or ""
    clause = (_phrases().get("buckets") or {}).get(bucket)
    only = (_phrases().get("bucket_only_for") or {}).get(bucket)
    if clause and only and (rec.get("scope_family") or "") not in (only.get("families") or []) \
            and rec.get("slug") not in (only.get("slugs") or []):
        return None
    return clause


def _hazard_clause(rec: dict) -> str:
    """'Labeled GHS Danger: corrosive and acutely toxic.' Factual label reporting,
    never a handling instruction (house rule: no advice)."""
    ghs = rec.get("ghs") or {}
    word = ghs.get("signal_word")
    if not word:
        return ""
    table = _phrases().get("ghs_pictograms") or {}
    words = [table[p] for p in table if p in set(ghs.get("pictograms") or [])][:2]
    if not words:
        return f"Labeled GHS signal word {word}."
    return f"Labeled GHS {word}: {' and '.join(words)}."


def _measure_clause(rec: dict) -> str:
    """The one measured number this molecule actually carries, if any. Ordered by
    how distinctive it is, so a sweetener leads with sweetness rather than LD50."""
    if rec.get("relative_sweetness"):
        return f"About {_fmt_num(rec['relative_sweetness'])} times as sweet as table sugar."
    if rec.get("scoville_shu"):
        return f"Rated {_fmt_num(rec['scoville_shu'])} Scoville heat units as a pure compound."
    if rec.get("odor_threshold"):
        return f"Detectable by smell at about {_fmt_num(rec['odor_threshold'])} ng per cubic metre of air."
    if rec.get("half_life_hours"):
        return f"Its reported half-life in the body is about {_fmt_num(rec['half_life_hours'])} hours."
    # The molecule's one LD50, and only an oral one, since the sentence says oral. This used to
    # read the first oral row and call it the lowest; no current description reaches the clause.
    if rec.get("ld50_mg_per_kg") is not None and rec.get("ld50_route") == "oral":
        return (f"Its reported oral LD50 is {toxicity.words(rec.get('ld50_qualifier'))}"
                f"{_fmt_num(rec['ld50_mg_per_kg'])} mg/kg "
                f"in the {rec['ld50_species']}.")
    return ""


def _structure_clause(rec: dict) -> str:
    """'Its structure carries an aromatic ring and a hydroxyl group.' Used only when
    the sentences above leave the description under the floor."""
    table = _phrases().get("functional_groups") or {}
    groups = [table[c["slug"]] for c in rec.get("categories") or []
              if c.get("kind") == "functional_group" and c.get("slug") in table][:2]
    if not groups:
        return ""
    return f"Its structure carries {' and '.join(groups)}."


def _food_clause(rec: dict) -> str:
    foods = [c["name"].lower() for c in rec.get("categories") or [] if c.get("kind") == "food"][:3]
    if not foods:
        return ""
    if len(foods) == 1:
        return f"On MoleculeFinder it is mapped to {foods[0]}."
    return f"On MoleculeFinder it is mapped to {', '.join(foods[:-1])} and {foods[-1]}."


def _synonym_clause(rec: dict) -> str:
    """'Also known as vanillic aldehyde.' Padding that earns its place: the synonym
    is a real query a reader might type."""
    syns = [x for x in (rec.get("synonyms") or []) if x and x.lower() != (rec["title"] or "").lower()][:2]
    if not syns:
        return ""
    return f"Also known as {' and '.join(syns).lower()}."


def _neighbor_clause(rec: dict) -> str:
    """'Its closest structural neighbor in the canon is ferulic acid.' Last padding
    clause, and the one that most invites a second page view."""
    edges = rec.get("edges") or []
    if not edges:
        return ""
    return f"Its closest structural neighbor in the MoleculeFinder canon is {edges[0]['neighbor_title'].lower()}."


def _provenance_clause(rec: dict) -> str:
    """The terminal clause, and the reason the floor is structurally guaranteed rather
    than merely observed. Every clause above depends on data a record MIGHT lack; a
    sparsely populated molecule (no GHS, no measured value, no foods, no matched
    functional group, no synonym, no neighbor) could otherwise land under the floor and
    hard-fail the build on a data refresh. This one is always true and always available.
    It is generic, so it fires last and only when nothing better is left."""
    return ("Every value on its MoleculeFinder page carries a source and a confidence "
            "label saying whether it was measured, computed, or inferred.")


def _macromolecule_clause(rec: dict) -> str:
    if not rec.get("macromolecule"):
        return ""
    return ("It has no single molecular formula, so MoleculeFinder carries it as a "
            "hand-modeled entry rather than one PubChem compound.")


def build_description(rec: dict) -> str:
    """The page description: unique per molecule, never under MIN_DESCRIPTION chars.

    Feeds the meta description, the on-page "What is X?" answer and the FAQPage
    acceptedAnswer (one string, so structured data can never drift from the visible
    page). Clauses are appended in order of value to a reader and stop as soon as
    the floor is cleared, so a molecule with a rich record does not get a padded
    sentence it does not need.
    """
    curated = ((rec.get("why_it_matters") or {}).get("text") or "").strip()
    if curated:
        # The curated line leads and, when it already clears the floor, stands alone.
        # A search snippet is cut around 155-160 characters, so bolting the identity
        # clause onto an already-good sentence would only push the interesting half
        # out of the snippet. The identity clause is the FIRST filler below instead.
        parts = [curated if curated.endswith((".", "!", "?")) else curated + "."]
        filler = (_identity_clause(rec),)
    else:
        parts = [_identity_clause(rec)]
        filler = ()

    # Optional clauses, best first. Appended only while the text is under the floor,
    # so a description stays a description and not a data dump.
    for clause in filler + (_macromolecule_clause(rec), _hazard_clause(rec),
                            _measure_clause(rec), _food_clause(rec), _structure_clause(rec),
                            _synonym_clause(rec), _neighbor_clause(rec),
                            _provenance_clause(rec)):
        if len(" ".join(parts)) >= MIN_DESCRIPTION:
            break
        if clause:
            parts.append(clause)
    return " ".join(p for p in parts if p)


def attach_descriptions(records: list[dict]) -> None:
    """Stamp ``rec['description']`` on every record. Call after the curated overlays
    (why_it_matters, foods, odor thresholds) are attached, so they can feed it.

    Uniqueness is a build-time guarantee, not a hope: every description opens with
    the molecule's own title, and titles are unique across the canon. This asserts
    it anyway, because a duplicate description is the precise defect phase 1 exists
    to remove and a silent regression would be invisible until Bing flagged it.
    """
    seen: dict[str, str] = {}
    clashes: list[str] = []
    short: list[str] = []
    for rec in records:
        d = build_description(rec)
        rec["description"] = d
        rec["description_source"] = ("MoleculeFinder curated"
                                     if (rec.get("why_it_matters") or {}).get("text")
                                     else "MoleculeFinder generated")
        if len(d) < MIN_DESCRIPTION:
            short.append(f"{rec['slug']} ({len(d)}): {d}")
        if d in seen:
            clashes.append(f"{rec['slug']} duplicates {seen[d]}: {d[:80]}")
        seen[d] = rec["slug"]
    if clashes:
        raise SystemExit("description build failed, duplicate description(s):\n  "
                         + "\n  ".join(clashes))
    if short:
        raise SystemExit(f"description build failed, {len(short)} under {MIN_DESCRIPTION} chars:\n  "
                         + "\n  ".join(short))
    # House rule (137 web standards): no em-dashes in visible site copy. The description
    # is visible copy on every molecule page, so enforce it where it is built.
    dashes = [r["slug"] for r in records if "\u2014" in r["description"]]
    if dashes:
        raise SystemExit("description build failed, em-dash in visible copy: " + ", ".join(dashes))
    lengths = sorted(len(r["description"]) for r in records)
    log.info("  descriptions: %d unique, %d..%d chars (mean %d)", len(seen), lengths[0],
             lengths[-1], sum(lengths) // len(lengths))


# ── Derived hubs (build plan 2026-09-05, phase 3) ────────────────────────────
# Three more groupings that are already implicit in every record and cost nothing but
# a pass over the snapshot: which elements a formula contains, which GHS hazard label
# a molecule carries, and how big it is. Each becomes its own /in/<slug> page through
# the existing category inversion, with no web change at all.

# Elements worth a hub. Carbon, hydrogen and oxygen are deliberately absent: they are
# in nearly every record, so a hub for them would list the whole canon and mean
# nothing. What is left is the heteroatoms and metals a reader can actually use as a
# filter.
ELEMENT_HUBS: dict[str, str] = {
    "N": "Nitrogen", "S": "Sulfur", "P": "Phosphorus",
    "F": "Fluorine", "Cl": "Chlorine", "Br": "Bromine", "I": "Iodine",
    "Na": "Sodium", "K": "Potassium", "Ca": "Calcium", "Mg": "Magnesium",
    "Fe": "Iron", "Zn": "Zinc", "Se": "Selenium", "Co": "Cobalt",
    "Cr": "Chromium", "Al": "Aluminum", "Bi": "Bismuth", "Li": "Lithium",
}
# The aluminum hub was published as /in/element-aluminium before the site took American spelling (brief
# spelling-us-2026-12 kept that address); brief PASTED-1 (2026-12-20) moved it to /in/element-aluminum, and the old
# address answers 308 (seeds/slug_renames.yaml).


def element_hub_slug(sym: str) -> str:
    """The /in/ slug of an element hub: ``element-`` and the element's name."""
    return "element-" + ELEMENT_HUBS[sym].lower()
# Two-letter symbols must be tried before one-letter ones, or "Na" reads as N + a.
_FORMULA_TOKEN = re.compile(r"([A-Z][a-z]?)")

# GHS pictogram / signal word -> hub. The wording is the label's own, reported as a
# fact about what suppliers filed, never as advice.
GHS_HUBS: dict[str, tuple[str, str]] = {
    "GHS01": ("explosive", "Explosive"),
    "GHS02": ("flammable", "Flammable"),
    "GHS03": ("oxidizing", "Oxidizing"),
    "GHS04": ("compressed-gas", "Compressed gas"),
    "GHS05": ("corrosive", "Corrosive"),
    "GHS06": ("acutely-toxic", "Acutely toxic"),
    "GHS07": ("irritant", "Irritant"),
    "GHS08": ("health-hazard", "Health hazard"),
    "GHS09": ("environmental-hazard", "Environmental hazard"),
}
SIGNAL_WORD_HUBS: dict[str, tuple[str, str]] = {
    "Danger": ("ghs-danger", "GHS Danger"),
    "Warning": ("ghs-warning", "GHS Warning"),
}

# Molecular-weight bands. Only the two ends: the middle of the distribution is where
# almost everything sits, so a band there would be a hub of 400 molecules.
SIZE_BANDS: list[tuple[str, str, float, float]] = [
    ("under-100-g-mol", "Under 100 g/mol", 0.0, 100.0),
    ("over-1000-g-mol", "Over 1000 g/mol", 1000.0, float("inf")),
]


def _elements_in(formula: "str | None") -> list[str]:
    """Element symbols present in a molecular formula, hub-worthy ones only."""
    if not formula:
        return []
    seen, out = set(), []
    for sym in _FORMULA_TOKEN.findall(formula):
        if sym in ELEMENT_HUBS and sym not in seen:
            seen.add(sym)
            out.append(sym)
    return out


def attach_derived_categories(records: list[dict]) -> None:
    """Stamp the element, GHS-hazard and size-band hubs on every record."""
    for rec in records:
        cats = rec["categories"]
        have = {(c.get("kind"), c.get("slug")) for c in cats}

        for sym in _elements_in(rec.get("molecular_formula")):
            # Prefix the slug so an element can never collide with a family or bucket of
            # the same name: /in/sulfur the family (9 sulfur compounds) and /in/sulfur the
            # element (55 molecules containing an S) are different questions.
            slug = element_hub_slug(sym)
            if ("element", slug) not in have:
                cats.append({"slug": slug, "name": ELEMENT_HUBS[sym], "kind": "element",
                             "confidence": label_for("functional_group"), "source": _src("pubchem")})

        ghs = rec.get("ghs") or {}
        # The hazard hubs are read off the GHS classification, so they cite its sources.
        ghs_src = "+".join(ghs.get("sources") or []) or "pubchem"
        for pic in ghs.get("pictograms") or []:
            hub = GHS_HUBS.get(pic)
            if hub and ("poison", hub[0]) not in have:
                cats.append({"slug": hub[0], "name": hub[1], "kind": "poison",
                             "confidence": label_for("ld50_raw"), "source": ghs_src})
        word = SIGNAL_WORD_HUBS.get(ghs.get("signal_word") or "")
        if word and ("poison", word[0]) not in have:
            cats.append({"slug": word[0], "name": word[1], "kind": "poison",
                         "confidence": label_for("ld50_raw"), "source": ghs_src})

        mw = rec.get("molecular_weight")
        if isinstance(mw, (int, float)):
            for slug, label, lo, hi in SIZE_BANDS:
                if lo <= mw < hi and ("size", slug) not in have:
                    cats.append({"slug": slug, "name": label, "kind": "size",
                                 "confidence": label_for("descriptor"), "source": _src("pubchem")})


# One /in/<slug> page can only be one kind. The web inverts categories BY SLUG, so a
# slug appearing under two kinds (family:"amino-acid" beside a curated
# type:"amino-acid") yields a single hub with an arbitrary label and an arbitrary
# confidence chip, depending only on which molecule file was read first. That was
# harmless while every kind used its own vocabulary; phase 3's family hubs put 11
# slugs into collision at once, so it is settled here instead of left to file order.
#
# Highest priority wins and the other memberships are rewritten onto it, so no
# molecule ever falls out of a hub it belonged in.
KIND_PRIORITY = ("bucket", "food", "product", "use", "family", "type", "drug_class",
                 "functional_group", "element", "poison", "size")


def unify_category_kinds(records: list[dict]) -> None:
    """Force every category slug to exactly one kind, corpus-wide."""
    kinds_by_slug: dict[str, set] = {}
    for rec in records:
        for c in rec["categories"]:
            kinds_by_slug.setdefault(c["slug"], set()).add(c.get("kind"))
    rank = {k: i for i, k in enumerate(KIND_PRIORITY)}
    winners = {slug: min(kinds, key=lambda k: rank.get(k, len(rank)))
               for slug, kinds in kinds_by_slug.items() if len(kinds) > 1}
    if not winners:
        return
    # The label to keep is the winning kind's own label, so /in/sweetener reads
    # "Sweetener" (the bucket) and not "Sweeteners" (the family).
    names = {}
    for rec in records:
        for c in rec["categories"]:
            if c["slug"] in winners and c.get("kind") == winners[c["slug"]]:
                names[c["slug"]] = c.get("name")
    for rec in records:
        out, seen = [], set()
        for c in rec["categories"]:
            slug = c["slug"]
            if slug in winners:
                c = {**c, "kind": winners[slug], "name": names.get(slug, c.get("name"))}
            key = (c["kind"], slug)
            if key in seen:
                continue
            seen.add(key)
            out.append(c)
        rec["categories"] = out
    log.info("  hubs: unified %d slug(s) onto one kind (%s)", len(winners),
             ", ".join(f"{s}->{k}" for s, k in sorted(winners.items())[:6]))


# Kinds that are DERIVED (computed from data, not hand-curated) and therefore safe to
# prune when they would make a near-empty page. A curated food or type membership is
# never pruned: it was written on purpose and a small curated hub is still a real one.
PRUNABLE_KINDS = ("family", "element", "poison", "size", "functional_group")
MIN_HUB_MEMBERS = 3


# The release B audit (2026-12-13, ../RELEASE-B-HUBS-AND-GROUPS-PROMPT.md section 2): "A correct group that has no hub yet
# (sterols, quaternary ammonium ions, phosphonic acids, epoxides, thioesters) gets a hub only with three or more members;
# with fewer, the molecule's group line names it without a link." These (kind, slug) pairs, when too thin for a hub, move
# from `categories` (every entry there is a hub) to the record's `groups_unlinked`, which the page prints as plain words.
# Any other thin membership is dropped as before, so no page gains a line this release did not rule.
NAMED_WITHOUT_HUB = frozenset({
    ("family", "sterol"), ("family", "steroid"), ("family", "quaternary-ammonium"), ("family", "amino-sugar"),
    ("family", "organic-acid-salt"),
    ("family", "nucleoside"),                 # release D line 2: adenosine, the one nucleoside, named without a hub
    ("functional_group", "epoxides"), ("functional_group", "phosphonic-acids"), ("functional_group", "thioesters"),
})


def prune_thin_categories(records: list[dict], min_members: int = MIN_HUB_MEMBERS) -> None:
    """Drop derived memberships whose hub would have fewer than `min_members` molecules.

    A one-member /in/<x> page is the thin content this whole build plan is about; it
    would be published, indexed, and hold nothing. Curated kinds are exempt. A ruled group
    (NAMED_WITHOUT_HUB) is kept on the record as ``groups_unlinked`` instead: named, not linked."""
    counts: dict[tuple, int] = {}
    for rec in records:
        for c in rec["categories"]:
            if c.get("kind") in PRUNABLE_KINDS:
                counts[(c["kind"], c["slug"])] = counts.get((c["kind"], c["slug"]), 0) + 1
    dropped = {k for k, n in counts.items() if n < min_members}
    if not dropped:
        return
    for rec in records:
        named = [{"slug": c["slug"], "name": c["name"], "kind": c["kind"],
                  "confidence": c.get("confidence"), "source": c.get("source")}
                 for c in rec["categories"] if (c.get("kind"), c.get("slug")) in dropped & NAMED_WITHOUT_HUB]
        if named:
            rec["groups_unlinked"] = named
        rec["categories"] = [c for c in rec["categories"]
                             if (c.get("kind"), c.get("slug")) not in dropped]
    log.info("  hubs: pruned %d derived hub(s) under %d members (%s)", len(dropped), min_members,
             ", ".join(sorted(f"{k}:{s}" for k, s in dropped)[:8]))


# ── Display structures (phase 3A, 2026-11-14) ─────────────────────────────────────────────────
# A sugar's PubChem record is its open chain; in water it is a ring, and the site's text describes
# the ring. seeds/structure_display.yaml gives the SMILES its drawing is drawn from, checked here to
# be the same sugar (structures.ring_opens_to). The record's identifiers are untouched.
STRUCTURE_DISPLAY = SEEDS_DIR / "structure_display.yaml"


@functools.lru_cache(maxsize=1)
def _display_file() -> dict:
    if not STRUCTURE_DISPLAY.exists():
        return {}
    return yaml.safe_load(STRUCTURE_DISPLAY.read_text()) or {}


def _display_seed() -> dict:
    """The sugars (phase 3A): a ring form in place of PubChem's open chain."""
    return _display_file().get("molecules") or {}


def _metal_bonds_seed() -> dict:
    """The metal bonds (the wrong-drawings pass, 2026-11-26): PubChem's one-line structure with its metal's bonds."""
    return _display_file().get("metal_bonds") or {}


def _salts_seed() -> dict:
    """The salts (the chemistry findings, 2026-11-30): PubChem's two neutral pieces drawn with the proton moved."""
    return _display_file().get("salts") or {}


def salt_for(slug: str, iso: str | None) -> dict | None:
    """The record's ``structure_display`` of kind ``salt`` ({kind, smiles, has_3d: false, line, confidence, source}) or
    None: a salt PubChem writes as its neutral acid and base, drawn with the proton on the base and the charge on the
    acid. Checked at every build by ``structures.proton_transfer_problems`` (the record's formula and pieces; each
    listed transfer moved back gives the record's own pieces exactly); a failure stops the build. No 3D model: PubChem's
    conformer would show the neutral pieces beside a drawing of the ions."""
    e = _salts_seed().get(slug)
    if not e:
        return None
    smiles, line = (str(e.get(k) or "").strip() for k in ("smiles", "line"))
    problems = []
    if not (smiles and line and str(e.get("basis") or "").strip() and str(e.get("from") or "").strip()
            and isinstance(e.get("transfers"), list) and e["transfers"]):
        problems.append("needs smiles, transfers, line, from and basis")
    elif not iso:
        problems.append("the record has no SMILES of its own")
    elif any(d in line for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line")
    else:
        problems += structures.proton_transfer_problems(smiles, iso, e["transfers"])
    if problems:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: salts: {slug}: " + "; ".join(problems))
    return {"kind": "salt", "smiles": smiles, "has_3d": False, "line": " ".join(line.split()),
            "confidence": "from_source", "source": _src("curated")}


def metal_bonds_for(slug: str, iso: str | None) -> dict | None:
    """The record's ``structure_display`` of kind ``metal_bonds`` ({kind, smiles, metal, has_3d: false, line, and
    ``form`` and ``cid`` when the display structure is a PubChem record's own, confidence, source}) or None. The
    display structure is checked at every build by ``structures.metal_bonds_problems`` (the record's formula and
    charge; the metal bonded to exactly the atoms the entry names; deleting those bonds gives back the record's own
    pieces, stereo included, charges moved only as listed); a failure stops the build. There is no 3D model: PubChem's
    conformer of the record shows the metal apart, which must not sit beside a drawing that bonds it.
    The cobalamins (2026-11-26) add two optional fields: ``top`` (the pattern of the group on top of the metal) and
    ``stereo_from`` (the entry whose stereo a record that leaves centres unspecified is drawn with; checked by
    ``structures.metal_bonds_problems``, ruling 4(d)). Neither reaches the record. A third, ``top_label`` (2026-11-27),
    writes a label on the top group's first atom into the drawn SMILES (``structures.labelled_top``)."""
    e = _metal_bonds_seed().get(slug)
    if not e:
        return None
    smiles, metal, line = (str(e.get(k) or "").strip() for k in ("smiles", "metal", "line"))
    problems = []
    if not (smiles and metal and line and str(e.get("basis") or "").strip() and str(e.get("from") or "").strip()
            and isinstance(e.get("bonded"), list) and e["bonded"] and isinstance(e.get("charges", []), list)):
        problems.append("needs smiles, metal, bonded, line, from and basis (and charges, a list, when any move)")
    elif ("cid" in e) != ("form" in e):
        problems.append("cid and form go together (a display structure that is a PubChem record's own)")
    elif not iso:
        problems.append("the record has no SMILES of its own")
    elif any(d in line for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line")
    elif "stereo_from" in e and not (e.get("top") and isinstance(_metal_bonds_seed().get(e["stereo_from"]), dict)
                                     and _metal_bonds_seed()[e["stereo_from"]].get("top")
                                     and "stereo_from" not in _metal_bonds_seed()[e["stereo_from"]]):
        problems.append("stereo_from names an entry with its own smiles and top (and no stereo_from of its own), and "
                        "needs this entry's top")
    else:
        ref = _metal_bonds_seed()[e["stereo_from"]] if "stereo_from" in e else None
        problems += structures.metal_bonds_problems(
            smiles, iso, metal, e["bonded"], e.get("charges") or [], top=e.get("top"),
            reference=(str(ref["smiles"]).strip(), ref["top"]) if ref else None)
    if problems:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: metal_bonds: {slug}: " + "; ".join(problems))
    if "top_label" in e:                    # the one carbon labelled in the drawing, set by the entry (2026-11-27)
        try:
            smiles = structures.labelled_top(smiles, metal, str(e.get("top") or ""), str(e["top_label"]).strip())
        except ValueError as err:
            raise SystemExit(f"{STRUCTURE_DISPLAY.name}: metal_bonds: {slug}: top_label: {err}") from err
    out = {"kind": "metal_bonds", "smiles": smiles, "metal": metal, "has_3d": False, "line": " ".join(line.split())}
    if "cid" in e:
        out.update({"cid": int(e["cid"]), "form": str(e["form"]).strip()})
    return {**out, "confidence": "from_source", "source": _src("curated")}


def _layouts_seed() -> dict:
    """Stored layouts (TRUST-8C, 2026-11-30): the record's own structure with coordinates, where RDKit's own layout
    puts the drawing across itself (calcitonin)."""
    return _display_file().get("layouts") or {}


def layout_for(slug: str, iso: str | None) -> dict | None:
    """The record's ``structure_display`` of kind ``layout`` ({kind, smiles, has_3d: None, line, confidence, source}) or
    None. The SMILES must be the record's own isomeric SMILES (the same molecule, stereo included; only the coordinates
    are added) and must carry coordinates; otherwise the build stops. ``has_3d`` is the record's own (the caller).
    ``engine: rdkit`` (TRUST-10: leptin) marks a layout by RDKit's own depictor rather than CoordGen; the record then
    carries ``engine`` and the page names the engine. An entry without it is CoordGen's and the record has no field."""
    e = _layouts_seed().get(slug)
    if not e:
        return None
    smiles, line = (str(e.get(k) or "").strip() for k in ("smiles", "line"))
    problems = []
    if not (smiles and line and str(e.get("basis") or "").strip() and str(e.get("from") or "").strip()):
        problems.append("needs smiles, line, from and basis")
    elif not iso:
        problems.append("the record has no SMILES of its own")
    elif any(d in line for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line")
    elif e.get("engine") not in (None, "rdkit"):
        problems.append(f"engine {e.get('engine')!r} is not rdkit (CoordGen's layouts name none)")
    else:
        problems += structures.layout_problems(smiles, iso)
    if problems:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: layouts: {slug}: " + "; ".join(problems))
    out = {"kind": "layout", "smiles": smiles, "has_3d": None, "line": " ".join(line.split()),
           "confidence": "from_source", "source": _src("curated")}
    if e.get("engine"):
        out["engine"] = e["engine"]
    return out


def _tautomers_seed() -> dict:
    """Tautomers (TRUST-10 section D, 2026-12-01): a record PubChem writes as a minor tautomer, drawn as the one found in
    DNA (cytosine, guanine)."""
    return _display_file().get("tautomers") or {}


def tautomer_for(slug: str, iso: str | None) -> dict | None:
    """The record's ``structure_display`` of kind ``tautomer`` ({kind, smiles, form, has_3d: false, line, confidence,
    source}) or None. Checked at every build by ``structures.tautomer_problems``: the record's own atoms, formula,
    charge and heavy-atom skeleton, exactly ``hydrogens_moved`` hydrogens elsewhere and the double bonds to suit;
    a failure stops the build. No 3D model: PubChem files every tautomer under the record's one CID, and its
    conformer is of the record's tautomer, not the one drawn."""
    e = _tautomers_seed().get(slug)
    if not e:
        return None
    smiles, form, line = (str(e.get(k) or "").strip() for k in ("smiles", "form", "line"))
    problems = []
    if not (smiles and form and line and str(e.get("basis") or "").strip() and str(e.get("from") or "").strip()
            and isinstance(e.get("hydrogens_moved"), int) and e["hydrogens_moved"] > 0):
        problems.append("needs smiles, form, hydrogens_moved, line, from and basis")
    elif not iso:
        problems.append("the record has no SMILES of its own")
    elif any(d in t for d in ("\u2014", "\u2013") for t in (line, form)):
        problems.append("a dash in the line")
    else:
        problems += structures.tautomer_problems(smiles, iso, e["hydrogens_moved"])
    if problems:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: tautomers: {slug}: " + "; ".join(problems))
    return {"kind": "tautomer", "smiles": smiles, "form": form, "has_3d": False, "line": " ".join(line.split()),
            "confidence": "from_source", "source": _src("curated")}


def structure_display_for(slug: str, iso: str | None) -> dict | None:
    """The record's ``structure_display`` ({smiles, form, cid, has_3d, line, confidence, source}) or
    None. An entry whose ring does not open to the record's own SMILES stops the build. A metal-bonds entry
    (``metal_bonds_for``) is the second kind."""
    if sum(slug in s for s in (_display_seed(), _metal_bonds_seed(), _salts_seed(), _layouts_seed(),
                               _tautomers_seed())) > 1:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: {slug} is under more than one of molecules, metal_bonds, salts, "
                         "layouts and tautomers")
    if slug in _layouts_seed():
        return layout_for(slug, iso)
    if slug in _tautomers_seed():
        return tautomer_for(slug, iso)
    if slug in _metal_bonds_seed():
        return metal_bonds_for(slug, iso)
    if slug in _salts_seed():
        return salt_for(slug, iso)
    e = _display_seed().get(slug)
    if not e:
        return None
    smiles, form, line, model_form, model_line = (str(e.get(k) or "").strip()
                                                  for k in ("smiles", "form", "line", "model_form", "model_line"))
    problems = []
    if not (smiles and form and line and e.get("basis") and isinstance(e.get("cid"), int)
            and isinstance(e.get("model_cid"), int) and model_form and model_line
            and isinstance(e.get("has_3d"), bool)):
        problems.append("needs smiles, form, cid, model_cid, model_form, model_line, has_3d, line and basis")
    elif not iso:
        problems.append("the record has no SMILES of its own")
    elif not structures.ring_opens_to(smiles, iso):
        problems.append(f"{form}'s ring does not open to the record's own SMILES {iso}: not the same sugar")
    elif any(d in t for d in ("\u2014", "\u2013") for t in (line, model_line)):
        problems.append("a dash in the line")
    if problems:
        raise SystemExit(f"{STRUCTURE_DISPLAY.name}: {slug}: " + "; ".join(problems))
    return {"smiles": smiles, "form": form, "cid": e["cid"], "has_3d": e["has_3d"],
            "line": " ".join(line.split()), "model_cid": e["model_cid"], "model_form": model_form,
            "model_line": " ".join(model_line.split()), "confidence": "from_source", "source": _src("curated")}


@functools.lru_cache(maxsize=1)
def _replacing_units() -> frozenset:
    """Slugs whose repeat unit replaces their PubChem drawing (repeat_units.yaml ``replaces``)."""
    from .drawings import load_repeat_seed
    return frozenset(s for s, u in load_repeat_seed().items() if (u or {}).get("replaces"))


def _replaced_by_unit(slug: str) -> bool:
    return slug in _replacing_units()


UNIT_HUBS = "repeat-unit"
GROUP_RULINGS = SEEDS_DIR / "group_rulings.yaml"


@functools.lru_cache(maxsize=1)
def _group_rulings() -> dict:
    """seeds/group_rulings.yaml ``groups_from`` (release D line 10). Each entry needs a parsing ``smiles`` and a
    ``reason``; a bad entry stops the build."""
    from rdkit import Chem
    data = (yaml.safe_load(GROUP_RULINGS.read_text()) or {}) if GROUP_RULINGS.exists() else {}
    out = {}
    for slug, e in (data.get("groups_from") or {}).items():
        smiles = str((e or {}).get("smiles") or "").strip()
        if not smiles or not str((e or {}).get("reason") or "").strip():
            raise SystemExit(f"group_rulings.yaml: {slug}: needs `smiles` and `reason`")
        if Chem.MolFromSmiles(smiles) is None:
            raise SystemExit(f"group_rulings.yaml: {slug}: the SMILES does not parse")
        out[str(slug)] = smiles
    return out


def group_ruling_smiles(slug: str) -> str | None:
    """The structure a record's functional groups are matched on by a ruling (group_rulings.yaml), or None: the
    record's own. Only the functional groups move; the drawing, formula and element hubs stay the record's."""
    return _group_rulings().get(slug)


def unit_hub_categories(slug: str) -> list[dict]:
    """The functional-group and element memberships of a record whose repeat unit replaces its PubChem record and whose
    seed entry says ``hubs: repeat-unit`` (the deploy of the drawing findings, Garrett's ruling 1, 2026-11-27): the
    same SMARTS and the same element list as every other record, matched on the unit's own atoms (its ``*`` chain ends
    are no element and match no group), so chitin is still among the amides and the alcohols and PMMA among the esters.
    Each membership is marked ``from: repeat_unit``: computed by RDKit from the curated unit, not from PubChem's record,
    which is a stand-in. The weight and the formula stay dropped, so no size hub and no weight board. A bad entry stops
    the build; no entry gives []."""
    from rdkit import Chem

    from .drawings import load_repeat_seed
    spec = load_repeat_seed().get(slug) or {}
    hubs = spec.get("hubs")
    if hubs is None:
        return []
    if hubs != UNIT_HUBS or not spec.get("replaces"):
        raise SystemExit(f"repeat_units.yaml: {slug}: `hubs` takes only {UNIT_HUBS!r}, on a unit that `replaces` the "
                         f"record's drawing")
    smiles = spec["smiles"]
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise SystemExit(f"repeat_units.yaml: {slug}: the unit's SMILES does not parse")
    mark = {"confidence": label_for("functional_group"), "source": _src("rdkit"), "from": "repeat_unit"}
    out = [{"slug": fg, "name": _titleize(fg), "kind": "functional_group", **mark}
           for fg in categories.functional_groups(smiles)]
    present = {a.GetSymbol() for a in mol.GetAtoms() if a.GetAtomicNum() > 0}
    out += [{"slug": element_hub_slug(sym), "name": name, "kind": "element", **mark}
            for sym, name in ELEMENT_HUBS.items() if sym in present]
    return out


def _check_ruling_is_the_unit(slug: str, ruled: str) -> None:
    """A record with both a group ruling and a repeat unit that gives its hubs is grouped by the unit, so the two must be
    one structure (compared canonically); two different ones stop the build until a person says which is right."""
    from rdkit import Chem

    from .drawings import load_repeat_seed
    unit = (load_repeat_seed().get(slug) or {}).get("smiles") or ""
    if Chem.CanonSmiles(unit) != Chem.CanonSmiles(ruled):
        raise SystemExit(f"group_rulings.yaml: {slug}: the ruled structure ({ruled}) is not the repeat unit the record's "
                         f"groups are matched on (repeat_units.yaml: {unit})")


def _check_unit_monomers(slug: str, iso: str | None) -> None:
    """The drawing-findings pass (2026-11-27): a separate-units repeat unit (acrylonitrile butadiene styrene) names in
    `monomers` the record's own SMILES, its three monomers, and each of its drawn units must be one of them opened into
    a chain (drawings.repeat_unit_marks). Here, before the record's structure is dropped, PubChem's SMILES must still
    be exactly those monomers, so the units stay derived from the record's own; a change stops the build."""
    from .drawings import canonical_pieces, load_repeat_seed
    spec = load_repeat_seed().get(slug) or {}
    if not spec.get("monomers"):
        return
    if not iso or canonical_pieces(iso) != canonical_pieces(spec["monomers"]):
        raise SystemExit(f"repeat_units.yaml: {slug}: `monomers` ({spec['monomers']}) is no longer PubChem's record "
                         f"of it ({iso}); read the record again before the units are drawn from it")


STRUCTURE_NONE = SEEDS_DIR / "structure_none.yaml"


@functools.lru_cache(maxsize=1)
def _none_seed() -> dict:
    if not STRUCTURE_NONE.exists():
        return {}
    return (yaml.safe_load(STRUCTURE_NONE.read_text()) or {}).get("molecules") or {}


def _formula_counts(formula: str) -> dict:
    """Element counts of a formula written in any order (``O2Si`` and ``SiO2`` both give {O: 2, Si: 1})."""
    counts: dict = {}
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        counts[el] = counts.get(el, 0) + int(n or 1)
    return counts


CONVENTIONAL_FORMULAS = SEEDS_DIR / "conventional_formulas.yaml"


@functools.lru_cache(maxsize=1)
def _conventional_seed() -> dict:
    if not CONVENTIONAL_FORMULAS.exists():
        return {}
    return (yaml.safe_load(CONVENTIONAL_FORMULAS.read_text()) or {}).get("molecules") or {}


def _formula_atoms(formula: str) -> tuple[dict, str]:
    """({element: count}, charge) of a formula written in any order, a group in parentheses counted times its
    subscript: ``Ca3(PO4)2`` gives {Ca: 3, P: 2, O: 8}; ``HCO3-`` gives ({H: 1, C: 1, O: 3}, "-")."""
    body, charge = formula.strip(), ""
    tail = re.search(r"[+-]+$", body)
    if tail:
        body, charge = body[:tail.start()], tail.group(0)

    def parse(s: str, i: int = 0) -> tuple[dict, int]:
        out: dict = {}
        while i < len(s) and s[i] != ")":
            if s[i] == "(":
                inner, i = parse(s, i + 1)
                i += 1                                     # the ")"
                k = re.match(r"\d*", s[i:]).group(0)
                i += len(k)
                for el, n in inner.items():
                    out[el] = out.get(el, 0) + n * int(k or 1)
                continue
            mm = re.match(r"([A-Z][a-z]?)(\d*)", s[i:])
            if not mm:
                raise ValueError(f"cannot read the formula {formula!r}")
            out[mm.group(1)] = out.get(mm.group(1), 0) + int(mm.group(2) or 1)
            i += len(mm.group(0))
        return out, i
    counts, _ = parse(body)
    return counts, charge


def conventional_formula_for(slug: str, formula: str | None) -> str | None:
    """The conventional way to write the record's formula (seeds/conventional_formulas.yaml; Garrett's ruling 5,
    release B) or None. It must hold exactly the atoms and charge of the record's formula, or the build stops."""
    shown = str(_conventional_seed().get(slug) or "").strip()
    if not shown:
        return None
    if not formula or _formula_atoms(shown) != _formula_atoms(formula):
        raise SystemExit(f"{CONVENTIONAL_FORMULAS.name}: {slug}: {shown} does not hold the atoms of the record's "
                         f"formula {formula}")
    return shown


def structure_none_for(slug: str, formula: str | None = None) -> dict | None:
    """The record's ``structure_none`` ({line, confidence, source} and, when the seed gives one, ``formula``) or
    None (the 2026-12-care tranche, seeds/structure_none.yaml): an extended solid PubChem gives a SMILES for, drawn
    with nothing. A bad entry stops the build.

    ``formula`` (the extended-solids deploy, 2026-11-26) is the conventional way to write the formula (SiO2) where
    PubChem's Hill order reads O2Si: an editorial display form of the same calculated formula. The record's
    ``molecular_formula`` stays PubChem's. When PubChem's formula is passed in, the two must hold the same atoms."""
    e = _none_seed().get(slug)
    if not e:
        return None
    line = " ".join(str(e.get("line") or "").split())
    shown = str(_conventional_seed().get(slug) or "").strip()     # one seed for every conventional formula (release B)
    problems = []
    if not (line and str(e.get("basis") or "").strip()):
        problems.append("needs line and basis")
    elif any(d in line for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line")
    if shown and formula and _formula_counts(shown) != _formula_counts(formula):
        problems.append(f"formula {shown} does not hold the atoms of PubChem's {formula}")
    if problems:
        raise SystemExit(f"{STRUCTURE_NONE.name}: {slug}: " + "; ".join(problems))
    out = {"line": line, "confidence": "from_source", "source": _src("curated")}
    if shown:
        out["formula"] = shown
    return out


STRUCTURE_NOTES = SEEDS_DIR / "structure_notes.yaml"


@functools.lru_cache(maxsize=1)
def _notes_seed() -> dict:
    if not STRUCTURE_NOTES.exists():
        return {}
    return (yaml.safe_load(STRUCTURE_NOTES.read_text()) or {}).get("molecules") or {}


# The calculated values that add up piece by piece in a record of several molecules, each with the rounding one value may
# carry (PubChem gives the surface area to a tenth).
ONE_ISOMER_COUNTS = {"h_bond_donors": 0, "h_bond_acceptors": 0, "tpsa": 0.05, "rotatable_bonds": 0}


def apply_one_isomer(rec: dict) -> None:
    """A record that is a defined two-isomer mixture prints the formula and weight of ONE isomer (release B, 2026-12-13;
    BHA: PubChem's mixture record printed C22H32O4, 361 g/mol). seeds/structure_notes.yaml ``one_isomer`` gives them;
    the SMILES must be one of the record's pieces, its formula the given one, the weight its average weight to 0.01.
    The SMILES, the drawing and the identifiers stay the record's. A bad entry stops the build.

    The other calculated values are one isomer's too (trust-fix qb6b87b, 2026-12-29: BHA printed 2 donors and 4
    acceptors beside C11H16O2). ``counts`` gives each of ONE_ISOMER_COUNTS; every piece must hold the one formula, and
    the pieces times the value must be PubChem's value for the record (the surface area to its rounding). XLogP and
    complexity do not add up piece by piece, so the record carries neither."""
    e = (_notes_seed().get(rec["slug"]) or {}).get("one_isomer")
    if not e:
        return
    from rdkit import Chem
    from rdkit.Chem import Descriptors, rdMolDescriptors
    iso = Chem.MolFromSmiles(e["smiles"])
    pieces = {Chem.MolToSmiles(Chem.MolFromSmiles(p)) for p in (rec.get("isomeric_smiles") or "").split(".") if p}
    problems = []
    if iso is None or Chem.MolToSmiles(iso) not in pieces:
        problems.append("its SMILES is not one of the record's pieces")
    elif rdMolDescriptors.CalcMolFormula(iso) != e["formula"]:
        problems.append(f"its SMILES holds {rdMolDescriptors.CalcMolFormula(iso)}, not {e['formula']}")
    elif abs(Descriptors.MolWt(iso) - float(e["weight"])) > 0.01:
        problems.append(f"its weight is {Descriptors.MolWt(iso):.3f}, not {e['weight']}")
    counts, whole = e.get("counts") or {}, rec.get("descriptors") or {}
    if set(counts) != set(ONE_ISOMER_COUNTS):
        problems.append(f"counts must give {', '.join(ONE_ISOMER_COUNTS)}")
    elif any(rdMolDescriptors.CalcMolFormula(Chem.MolFromSmiles(p)) != e["formula"] for p in pieces):
        problems.append(f"the record's pieces do not all hold {e['formula']}, so its values are not one isomer's times over")
    else:
        for key, rounding in ONE_ISOMER_COUNTS.items():
            n = len(pieces)
            if whole.get(key) is None or abs(n * counts[key] - whole[key]) > n * rounding + 1e-6:
                problems.append(f"{n} times {key} {counts[key]} is not the record's {whole.get(key)}")
    if problems:
        raise SystemExit(f"{STRUCTURE_NOTES.name}: {rec['slug']}: one_isomer: " + "; ".join(problems))
    rec["molecular_formula"] = e["formula"]
    rec["molecular_weight"] = float(e["weight"])
    rec["descriptors"] = {**whole, **counts, "xlogp": None, "complexity": None}


def structure_note_for(slug: str, has_drawing: bool, display: dict | None) -> dict | None:
    """The record's ``structure_note`` ({line, confidence, source}) or None (the drawing-findings pass, 2026-11-27,
    seeds/structure_notes.yaml): one plain sentence printed with a TRUE drawing that needs it to be read right (a
    defined mixture drawn as its two compounds). It changes no drawing. Only a record that has a drawing and no display
    structure (which carries its own line) may have one; a bad entry stops the build."""
    e = _notes_seed().get(slug)
    if not e:
        return None
    line = " ".join(str(e.get("line") or "").split())
    caption = " ".join(str(e.get("caption") or "").split())      # HOUSEKEEPING-1 line 7: printed under the drawing
    problems = []
    if not (line and str(e.get("basis") or "").strip()):
        problems.append("needs line and basis")
    elif any(d in line + caption for d in ("\u2014", "\u2013")):
        problems.append("a dash in the line or the caption")
    else:                                    # the drawing seeds' house rules (kind `note`, 30 to 280 characters)
        from .drawings import text_problems
        problems += text_problems([(f"note.{slug}.note", line)] + ([(f"note.{slug}.note", caption)] if caption else []))
    if not has_drawing:
        problems.append("the record has no drawing for the note to go with")
    if display:
        problems.append("the record has a display structure, which carries its own line")
    if problems:
        raise SystemExit(f"{STRUCTURE_NOTES.name}: {slug}: " + "; ".join(problems))
    return {"line": line, **({"caption": caption} if caption else {}), "confidence": "from_source", "source": _src("curated")}


def structure_none_stand_in(slug: str) -> bool:
    """True when the record's structure_none entry says ``stand_in: true`` (the deploy of the drawing findings,
    2026-11-27; shellac): PubChem's record is a stand-in made of pieces that are not the substance, so assemble drops
    every value computed from it, as for a polymer whose repeat unit replaces its record. Anything but true or absent
    stops the build."""
    e = _none_seed().get(slug) or {}
    v = e.get("stand_in")
    if v is None:
        return False
    if v is not True:
        raise SystemExit(f"{STRUCTURE_NONE.name}: {slug}: `stand_in` takes only true")
    return True


def structure_none_dropped_names(slug: str) -> set:
    """Lower-cased names a lattice's page does not list under "Also called" (seeds/structure_none.yaml
    ``drop_names``): a systematic name of the one-formula-unit molecule that does not exist ("dioxosilane")."""
    e = _none_seed().get(slug) or {}
    return {str(n).strip().lower() for n in (e.get("drop_names") or [])}


def _carried_svg(smiles: "str | None", prior: dict | None) -> dict:
    """``structure_svg`` + the fingerprint that says when it may be reused.

    RDKit lays the same molecule out differently on macOS and on Linux for the ~7% of the
    catalog whose depiction goes through a numerical minimiser (``structures`` docstring has
    the measurements). Re-rendering every week therefore rewrote 53 files on any run that
    happened on the other platform, for no change a reader could see. A record whose SMILES
    and recipe version are unchanged now keeps the exact SVG it shipped with; one whose recipe
    changed only in colour keeps its layout and takes the new colours.
    """
    if not smiles:
        return {"structure_svg": None, "structure_svg_key": None}
    key = structures.svg_key(smiles)
    if prior and prior.get("structure_svg"):
        # Normal path: the fingerprint says the structure and the recipe are both unchanged.
        # Adoption path: records exported before the key existed carry no fingerprint, so
        # fall back to comparing the SMILES they were drawn from. Without it the very run
        # that introduces the key would redraw all 769 structures on whatever platform it
        # happened to run on, which is the churn this exists to stop.
        # Repaint path (trust run 6, 2026-10-25): a drawing from an earlier recipe that differs
        # from this one only in colour (``structures.RECOLOURABLE``) is repainted, not redrawn.
        # rdkit 2026.09.1 lays out 406 of the 896 shipped drawings differently from the release
        # that drew them, so a redraw would have mirrored or rearranged them for a colour fix.
        # ``recolour`` touches only the colours of atom labels and dots (trust run 7, 2026-10-25,
        # repaints the untuned ones as well as the black), and matches a fresh draw byte for
        # byte wherever the layout agrees (tests/test_structure_palette.py). A drawing from
        # before the key is from an older recipe still, so the adoption path repaints too.
        prior_key = prior.get("structure_svg_key")
        if prior_key == key:
            return {"structure_svg": prior["structure_svg"], "structure_svg_key": key}
        # Radical-marks path (TRUST-10, recipe 2026-12-01.1): a drawing this recipe drew before the rule loses its
        # radical dots and nothing else, on any machine, instead of being redrawn.
        if key != structures.svg_key(smiles, radical_marks=False) == prior_key:
            from rdkit import Chem
            return {"structure_svg": structures.without_marks(prior["structure_svg"], Chem.MolFromSmiles(smiles)),
                    "structure_svg_key": key}
        older = ((prior_key is None and prior.get("isomeric_smiles") == smiles)
                 or prior_key in {structures.svg_key(smiles, recipe=v)
                                  for v in structures.RECOLOURABLE})
        if older:
            return {"structure_svg": structures.recolour(prior["structure_svg"], smiles),
                    "structure_svg_key": key}
    return {"structure_svg": structures.svg_for(smiles), "structure_svg_key": key}


def _carried_summary(row: dict, prior: dict | None) -> "str | None":
    """The canon row's Wikidata summary, unless a live read walked the SAME item back to the
    placeholder, in which case the summary this molecule shipped with.

    On 2026-09-25 a Wikidata editor reset Q414619's English description from "chemical
    compound CaHPO₄" to "chemical compound" (the formula became an alias). The Monday run read
    it live, and the export guard, which refuses a summary reverting to the placeholder however
    fresh the fetch, failed the whole week over dicalcium phosphate: a field no page shows
    (the page reads ``description`` first, and every record has one). Nothing a later run did
    would change the answer, so every Monday would have failed the same way.

    The guard's rule stands, the placeholder never replaces a real summary; this applies it
    instead of failing on it. The kept text was this item's own description until the edit.
    Everything else flows through: a real description replaces the old one, a record that
    shipped the placeholder keeps getting it, and a placeholder arriving with a DIFFERENT item
    is left to the guard, because that is the 2026-09-09 shape (one CID, two items, the wrong
    one won) and wants a person to look at ``wikidata._choose_item``.
    """
    summary = row.get("summary")
    if not (prior and is_placeholder(summary)):
        return summary
    shipped = prior.get("summary")
    same_item = bool(row.get("wikidata_qid")) and row.get("wikidata_qid") == prior.get("wikidata_qid")
    if same_item and shipped and not is_placeholder(shipped):
        log.info("  summary: kept %s's shipped %r; Wikidata %s now has only the placeholder",
                 prior.get("slug"), shipped, row["wikidata_qid"])
        return shipped
    return summary


def assemble_record(row: dict, fetched: dict, taken: set, prior: dict | None = None) -> dict:
    """Build one molecule record from a canon row + its fetched PubChem payload.

    ``prior`` is this molecule's record from the last exported snapshot, when there is one.
    It is used for exactly two things: carrying the drawn structure forward (see
    ``_carried_svg``) and keeping a real summary that Wikidata edited down to the placeholder
    (``_carried_summary``). A missing prior only means a redraw and the row's summary as is.
    """
    cid = row["cid"]
    props = fetched.get("props") or {}
    curated = fetched.get("curated") or {}
    syns = fetched.get("synonyms") or []
    summary = _carried_summary(row, prior)

    iso = _first(props, _ISO_KEYS)
    can = _first(props, _CAN_KEYS)
    title = row.get("enwiki_title") or names.preferred_name(cid, None, syns)
    pref = names.preferred_name(cid, row.get("enwiki_title"), syns)
    # Curated display-name override: PubChem/Wikidata sometimes prefer a non-US name
    # (e.g. "Paracetamol"); a US audience wants "Acetaminophen". Set before _clean_synonyms
    # so the overridden name is the title and the old name falls back into synonyms.
    if curated.get("display_name"):
        title = curated["display_name"]
    slug = slugs.unique_slug(curated.get("slug") or pref or title or f"cid-{cid}", taken)
    if _replaced_by_unit(slug):
        # Carboxymethyl cellulose (the 2026-12-care tranche; Garrett's decision 5 on the phase 3B review): its
        # repeat unit replaces PubChem's drawing because CID 24748 is two small molecules (open-chain glucose and
        # acetic acid), not the polymer. Everything PubChem or RDKit derives from that record's STRUCTURE goes
        # with it: formula, weight, SMILES, InChI and InChIKey, the computed descriptors and 3D, and so the
        # functional groups (Aldehydes among them), the similarity edges and the weight boards. The record keeps
        # its CID (PubChem's record of the substance), its title, names, Wikidata item and curated fields, and
        # reads like cellulose: a polymer drawn as its repeat unit, no single formula or weight.
        _check_unit_monomers(slug, iso)
        iso = can = None
        props = {}
    elif structure_none_stand_in(slug):
        # Shellac (the deploy of the drawing findings, Cowork's ruling 4, 2026-11-27): a natural resin with no single
        # molecule, whose PubChem record (CID 6850749) is two small acids standing in for it. It gets the "No single
        # structure" panel (structure_none.yaml) and, as a polymer whose unit replaces its record does (not as an
        # extended solid, which keeps the formula and weight of one formula unit), drops everything PubChem computed
        # from those pieces: formula, weight, SMILES and identifiers, descriptors, 3D model, and so the functional
        # groups computed from them. Its curated memberships stay.
        iso = can = None
        props = {}
    display = structure_display_for(slug, iso)
    no_drawing = structure_none_for(slug, props.get("MolecularFormula"))

    rec = {
        "cid": cid, "slug": slug, "title": _normalize_greek(title), "preferred_name": pref,
        "tier": row.get("tier", "canon"),
        "wikidata_qid": row.get("wikidata_qid"), "wikipedia_title": row.get("enwiki_title"),
        "pageviews_monthly": int(row.get("pageviews") or 0),
        "summary": summary,
        "summary_source": _src("wikidata") if summary else None,
        "iupac_name": None,
        "molecular_formula": props.get("MolecularFormula"),
        "molecular_weight": _to_float(props.get("MolecularWeight")),
        "canonical_smiles": can, "isomeric_smiles": iso,
        "inchi": props.get("InChI"), "inchikey": props.get("InChIKey"),
        # A CAS Registry Number is CAS's, not PubChem's: shown only if its source may be
        # displayed (the source-licence rule; registry "cas_registry" is restricted).
        "cas": _extract_cas(syns) if registry.may_display("cas_registry") else None,
        "synonyms": _clean_synonyms(syns, title),
        # The line under the H1 (see display_synonyms) and the title's parenthetical, which
        # attach_title_synonyms fills in once the description exists.
        "display_synonyms": display_synonyms(_normalize_greek(title), _wikidata_names(row),
                                             _clean_synonyms(syns, title)),
        # The Short answers' "What else is X called?" (run B2): the same filters, Wikidata only.
        "wikidata_names": wikidata_display_names(_normalize_greek(title), row),
        "title_synonym": None,
        # The drawing is drawn from the display structure when there is one (structures.drawn_smiles).
        # A lattice named in structure_none.yaml is drawn with nothing (no drawing, no parts, no 3D).
        **({"structure_svg": None, "structure_svg_key": None} if no_drawing
           else _carried_svg(display["smiles"] if display else iso, prior)),
        # "structure_display" is added below only when there is one (no null key on 913 records).
        # PubChem returns Volume3D only when a 3D conformer exists; the web hides the 3D toggle
        # when this is false (e.g. large peptides / polymers have a 2D depiction but no 3D). With a
        # display structure the 3D model is that ring form's conformer (its CID), read into the seed.
        "has_3d": (False if no_drawing else display["has_3d"] if display and display["has_3d"] is not None
                   else props.get("Volume3D") is not None),
        # A lattice drawn with nothing has no molecule for PubChem's computed descriptors to describe (they are of
        # the gas-phase O=[Ti]=O), so it carries none; its formula and weight stay, those of one formula unit.
        "descriptors": _descriptors({} if no_drawing else props),
        # A record whose own substance is not the form dosed (ld50_forms.yaml: caesium, sodium hypochlorite) keeps only a
        # value whose source names its form (release A, 2026-12-13); "pure caesium" would be a form no source gave.
        "toxicity": toxicity.apply_forms(slug, list(fetched.get("toxicity") or [])),
        # Phase 3A: the words for each code the US Hazard Communication Standard words (ghs.with_wording).
        "ghs": ghs_wording.with_wording(fetched.get("ghs")),
        "properties": [], "categories": [], "hooks": [], "edges": [], "content_blocks": [],
        "half_life_hours": None,
        # The molecule's one LD50 (_apply_primary_ld50 -> toxicity.primary_ld50), which also
        # leads `toxicity`, so the Safety panel, the dose hook, the boards and the /vs tables
        # read the same row. Route and species ride alongside the number so each of them can
        # show them; the boards and the hook take it only when it is oral.
        "ld50_mg_per_kg": None, "ld50_route": None, "ld50_species": None,
        "relative_sweetness": None, "scoville_shu": None,
        # Scope B grouping (populated for must-include seed molecules); hand_model flags
        # the structureless macromolecule variant. Uniform keys so every record has them.
        "scope_bucket": None, "scope_family": None,
        "hand_model": False, "macromolecule": False,
        # Carried off the canon row (the Scope B CSV columns). These were dropped here
        # until 2026-09: `assemble_handmodel` copied them, `assemble_record` did not, so
        # 480 of 498 records shipped without the flags the CSV had set for them.
        "is_otc": bool(row.get("is_otc")), "dual_use": bool(row.get("dual_use")),
        # Which catalog tranche this molecule arrived in (None for the original core).
        # Provenance only; nothing branches on it.
        "batch": row.get("batch") or None,
    }

    if display:
        if display.get("has_3d") is None:          # a stored layout: the record's own 3D model, if PubChem has one
            display = {**display, "has_3d": rec["has_3d"]}
        rec["structure_display"] = display
    note = structure_note_for(slug, bool(rec.get("structure_svg")), display)
    if note:                                 # the drawing-findings pass: added only when there is one
        rec["structure_note"] = note
    apply_one_isomer(rec)
    conventional = conventional_formula_for(slug, rec.get("molecular_formula"))
    if conventional:                         # release B: the formula as a page prints it (the record's stays PubChem's)
        rec["formula_conventional"] = conventional
    if no_drawing:
        rec["structure_none"] = no_drawing
        drop = structure_none_dropped_names(slug)
        if drop:
            for key in ("display_synonyms", "wikidata_names"):
                if rec.get(key):
                    rec[key] = [n for n in rec[key] if n.strip().lower() not in drop]
    if curated:
        _merge_curated(rec, curated)

    # A fetched compound with no SMILES has nothing to draw: PubChem carries the record
    # but not a depictable structure (monoclonal antibodies and other biologics). Flag it
    # so the web uses the structureless page variant instead of rendering an empty figure.
    # `hand_model` stays False: this molecule DOES have a real PubChem CID, and the sheet
    # line keys its "no single PubChem compound" wording off hand_model, not this flag.
    if not iso and not can:
        rec["macromolecule"] = True

    _apply_primary_ld50(rec)

    # The deploy of the drawing findings (Garrett's ruling 1, 2026-11-27): a polymer whose repeat unit replaces its
    # PubChem record takes its functional-group and element hubs from that unit (repeat_units.yaml `hubs`).
    unit_hubs = unit_hub_categories(slug)
    rec["categories"].extend(unit_hubs)
    # Functional-group categories (RDKit SMARTS → computed membership). A record with a group ruling
    # (seeds/group_rulings.yaml) is matched on the ruled structure instead of its own. Brief queue-text-b-2026-12 item 5:
    # a ruled record whose repeat unit already gave its hubs is grouped by that unit and marked so, like every other
    # polymer (chitosan); the ruling must then name the very same structure.
    ruled = group_ruling_smiles(slug)
    if ruled and unit_hubs:
        _check_ruling_is_the_unit(slug, ruled)
    if not unit_hubs:
        mark = {"from": "group_ruling"} if ruled else {}
        for fg in categories.functional_groups(ruled or iso or ""):
            rec["categories"].append({"slug": fg, "name": _titleize(fg), "kind": "functional_group",
                                      "confidence": label_for("functional_group"), "source": _src("rdkit"), **mark})

    # Scope B bucket (the primary color/roam dimension): from the canon row when the core
    # list supplies it. No-op for rows without one; the hand-model path stamps its own.
    apply_scope_bucket(rec, row.get("scope_bucket"), row.get("scope_family"))

    # Primary family (Color System Brief §2b): first kind:type membership that maps
    # to a hued family, else a scope family that owns a hue (release D: the nucleic families).
    # Consumed by the family pills/cards/neighbors/roam on the web.
    rec["family"] = families.family_of(rec["categories"], rec.get("scope_family"))

    # Hooks (plan §7.1). hooks.hooks_for reads these exact keys.
    rec["hooks"] = hooks.hooks_for({
        "cid": cid, "isomeric_smiles": iso, "half_life_hours": rec["half_life_hours"],
        "ld50_mg_per_kg": rec["ld50_mg_per_kg"], "ld50_route": rec["ld50_route"],
        "ld50_species": rec["ld50_species"], "curated": rec.get("curated") or {},
    })

    used = {"pubchem", "rdkit"}
    if rec["summary"] or rec["wikidata_qid"]:
        used.add("wikidata")
    if rec["pageviews_monthly"]:
        used.add("wikimedia_pageviews")
    # An overlay that only sets the address (``cid`` and ``slug``; brief us-addresses-2026-12) gives the page no curated
    # value, so it cites none: the record is the one that shipped under the old address.
    if set(curated) - {"cid", "slug"}:
        used.add("curated")
    rec["sources"] = sorted(_src(k) for k in used)

    rec.pop("curated", None)   # internal to assembly; its data now lives in hooks/props/categories
    return rec


def assemble_handmodel(row: dict, meta: dict, taken: set) -> dict:
    """Structureless record for a hand-modeled macromolecule / mixture (collagen, starch,
    gluten, hemoglobin...) that has NO single PubChem compound.

    These are force-included from the household must-include seed (`hand-model` handling).
    We deliberately DO NOT fabricate a structure, molecular weight or SMILES: the record
    carries curated identity + Scope B family/bucket only, every value confidence-labeled,
    and the web renders it with the macromolecule page variant (no 2D/3D). It gets no
    similarity edges (no fingerprint) and never qualifies for a numeric leaderboard.
    """
    cid = int(row["cid"])
    name = meta.get("name") or row.get("enwiki_title") or f"CID {cid}"
    slug = slugs.unique_slug(meta.get("slug") or name, taken)
    fam_slug = (meta.get("family") or "").strip().lower()

    rec = {
        "cid": cid, "slug": slug, "title": _normalize_greek(name), "preferred_name": name,
        "tier": row.get("tier", "marquee"),
        "wikidata_qid": row.get("wikidata_qid"), "wikipedia_title": row.get("enwiki_title"),
        "pageviews_monthly": int(row.get("pageviews") or 0),
        "summary": row.get("summary"),
        "summary_source": _src("wikidata") if row.get("summary") else None,
        "iupac_name": None, "molecular_formula": None, "molecular_weight": None,
        "canonical_smiles": None, "isomeric_smiles": None, "inchi": None, "inchikey": None,
        "cas": None,                 # no single compound ⇒ no CAS Registry Number
        "synonyms": [name],
        "display_synonyms": display_synonyms(_normalize_greek(name), _wikidata_names(row), []),
        "wikidata_names": wikidata_display_names(_normalize_greek(name), row),
        "title_synonym": None,       # attach_title_synonyms; a macromolecule's title never shows it
        "structure_svg": None,       # no single structure — the web variant omits the render
        "structure_svg_key": None,
        "descriptors": {"xlogp": None, "tpsa": None, "h_bond_donors": None,
                        "h_bond_acceptors": None, "rotatable_bonds": None,
                        "complexity": None, "formal_charge": None,
                        "confidence": label_for("descriptor")},
        "toxicity": [], "ghs": None,
        "properties": [], "categories": [], "hooks": [], "edges": [], "content_blocks": [],
        "half_life_hours": None, "ld50_mg_per_kg": None,
        "ld50_route": None, "ld50_species": None,
        "relative_sweetness": None, "scoville_shu": None,
        "scope_bucket": meta.get("bucket"), "scope_family": meta.get("family"),
        "hand_model": True, "macromolecule": True,
        "is_otc": bool(meta.get("is_otc")), "dual_use": bool(meta.get("dual_use")),
        "batch": row.get("batch") or None,
    }
    # The curated family becomes a kind:"type" membership, so the molecule groups on its
    # own /in/<family> page and survives filter-4. Confidence: hand-authored (from_source).
    if fam_slug:
        rec["categories"].append({"slug": fam_slug, "name": _TYPE_NAMES.get(fam_slug, _titleize(fam_slug)),
                                  "kind": "type", "confidence": label_for("curated_fact"),
                                  "source": _src("curated")})
    apply_scope_bucket(rec, meta.get("bucket"), meta.get("family"))
    rec["family"] = families.family_of(rec["categories"], rec.get("scope_family"))
    rec["sources"] = ["curated"] + (["wikidata"] if rec["summary"] else [])
    return rec


def attach_edges(records: list[dict], top_n: int | None = None, floor: float | None = None) -> None:
    """Compute Morgan fingerprints once and attach each record's top-N neighbors."""
    kwargs = {}
    if top_n is not None:
        kwargs["top_n"] = top_n
    if floor is not None:
        kwargs["floor"] = floor
    # Release B (2026-12-13): a one- or two-atom record (an element, F2, a binary salt such as KI) takes no part in the
    # similarity edges. Their fingerprints are a bit or two, so two tiny records scored as "close structural neighbors"
    # (silver and fluorine, 0.5) that share nothing a reader would call structure.
    smiles = [("" if similarity.atom_count(r["isomeric_smiles"]) <= 2 else r["isomeric_smiles"]) or ""
              for r in records]
    fps, index_map = similarity.morgan_fingerprints(smiles)
    for i, j, score in similarity.top_edges(fps, index_map, **kwargs):
        nbr = records[j]
        records[i]["edges"].append({
            "neighbor_cid": nbr["cid"], "neighbor_slug": nbr["slug"], "neighbor_title": nbr["title"],
            "neighbor_family": nbr.get("family"), "neighbor_bucket": nbr.get("scope_bucket"),
            "tanimoto": score, "method": "morgan_r2_2048", "confidence": label_for("similarity"),
        })


def apply_filter4(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Filter-4 (plan §4): demote orphans with zero hooks AND zero edges AND no category.
    Hand-modeled must-include molecules are always kept (they are curated on purpose and
    have no structure to earn edges)."""
    kept, deferred = [], []
    for r in records:
        (kept if (r.get("hand_model") or r["hooks"] or r["edges"] or r["categories"]) else deferred).append(r)
    return kept, deferred
