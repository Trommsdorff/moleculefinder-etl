"""American spelling in the hand-written copy (brief spelling-us-2026-12, lines 1, 2, 3 and 10).

Every string the seeds (``sources/seeds/``) and the curated files (``sources/curated/``) hold is read, and a British
form from the brief's line 1 (aluminium, colour, centre, haem-, anaesth-, licence, ...) or line 2 (-ise, -isation,
-yse) fails the test. The keep rules of line 3 are the exceptions, written out below: names (every synonym, "Also
called" name, display name, brand, listed_as name and proper name), quoted label, regulator, register and licence-page
words, source titles, code identifiers and field values, and the files the brief leaves alone (line 14: part layers,
drawings and drawing rulings, fix holds, the licence registry). Comments are not read: YAML drops them.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from moleculefinder_etl.config import CURATED_DIR, SEEDS_DIR
from moleculefinder_etl.transform.assemble import ELEMENT_HUBS, element_hub_slug

# ── line 1: the word list, every inflected form ────────────────────────────────────────────────────────────────────
LINE_1 = re.compile(
    r"\b(?:aluminium\w*|caesium\w*|\w*sulph\w*|\w*colour\w*|\w*flavour\w*|\w*odour\w*|\w*vapour\w*|\w*behaviour\w*"
    r"|fibres?|\w*centres?|\w*litres?|\w*metres?|grey\w*|mould\w*|liquorice|jeweller\w*|petrol|tyres?|crisps"
    r"|programmes?|\w*tonnes?|licences?|defence\w*|haem\w*|\w*aemi(?:a|as|c)|oestr\w*|\w*anaesth\w*|paediatric\w*"
    r"|oedema\w*|diarrhoea\w*|\w*glycaemic\w*)\b",
    re.IGNORECASE,
)

# ── line 2: -ise, -isation, -yse ───────────────────────────────────────────────────────────────────────────────────
LINE_2 = re.compile(r"\b\w+(?:is(?:e|es|ed|ing|ation|ations)|ys(?:e|ed|ing))\b", re.IGNORECASE)
LINE_2_KEEP = {
    # the brief's own list (line 2)
    "exercise", "otherwise", "promise", "raise", "rise", "surprise", "advertise", "advise", "revise", "comprise",
    "bruise", "anise", "mayonnaise", "precise", "noise",
    # words that are spelled -ise in American English too, or are not -ise verbs at all
    "arise", "praise", "poise", "wise", "likewise", "clockwise", "premise", "expertise", "franchise", "merchandise",
    "enterprise", "concise", "demise", "paradise", "cruise", "disguise", "devise", "supervise", "improvise",
    "televise", "excise", "incise", "treatise", "despise", "compromise", "crises", "chemise", "imprecise", "turquoise",
    "porpoise", "tortoise", "valise", "reprise", "apprise", "chastise", "guise", "elise", "louise", "denise",
}

# ── line 3: names and proper names kept as they are ───────────────────────────────────────────────────────────────
KEEP_NAMES = {
    "oestroglandol", "fibrex", "haematococcus",
}

# Files the brief leaves alone (line 14) or that hold only names, keys and rulings, never page copy.
SKIP_FILES = {
    "structure_parts.yaml",       # part layers (line 14)
    "compare_drawings.yaml",      # pair drawings (line 14)
    "repeat_units.yaml",          # repeat units (line 14)
    "licences.yaml", "licences_discontinued.yaml", "licences_mhra.yaml",  # the licence registry (line 14)
    "names_ledger.yaml",          # names (line 3): the British titles are kept here on purpose (line 4)
    "other_names.yaml",           # "Also called" names (line 3)
    "title_changes.yaml",         # rulings: the old and the new titles
    "brands.yaml", "otc_allowlist.yaml", "synonym_do_not_use.yaml", "unii_aliases.yaml", "wikidata_pins.yaml",
    "pubchem_not_compound.yaml", "name_breaks.yaml", "conventional_formulas.yaml",  # names and identifiers
    "colour_additives.yaml",      # register names of the color additives, and a file name the brief keeps (line 3)
    "approvals.yaml",             # register entries: application numbers, products and their register words
    "hazard_statements.yaml",     # GHS statements, the regulator's words
    "claims_allowed.yaml",        # the claim allowlist: its `why` notes are reasons, not page copy
    "dataset_published.yaml",     # the dataset (line 14)
}

# Keys whose values are names, identifiers, quotes from a source, or reasons that no page prints.
SKIP_KEYS = {"slug"}  # an address: slugs never change (line 7)
# Per file, the keys that hold a reason a person reads in the seed and the build never exports (checked against the
# snapshot when this test was written): why an LD50 form is held, and the proof behind a drawing's layout.
SKIP_FILE_KEYS = {
    "ld50_forms.yaml": {"why"},
    "structure_display.yaml": {"basis", "from"},
    "structure_none.yaml": {"basis"},
    "structure_notes.yaml": {"basis"},
}

# A line said on purpose in the source's own spelling (line 6: "the on-purpose sentences turn round").
ON_PURPOSE = (
    "called paracetamol outside the US",
    "known outside the US as chlorphenamine",
    "known as pethidine outside the United States",
)

QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")


def _strings(node, path=()):
    """Every (key path, string) under a parsed YAML node."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, (*path, str(k)))
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v, path)
    elif isinstance(node, str):
        yield path, node


def _kept_ise(word: str) -> bool:
    """A word of the line 2 keep list in any inflected form: rises, raised, surprising."""
    w = word.casefold()
    forms = {w}
    if w.endswith("ing"):
        forms.add(w[:-3] + "e")
    if w.endswith(("s", "d")):
        forms.add(w[:-1])
    return bool(forms & LINE_2_KEEP)


def _british(text: str) -> list[str]:
    """The line 1 and line 2 forms in a copy string, after the line 3 exceptions are taken out."""
    text = QUOTED.sub(" ", text)
    for keep in ON_PURPOSE:
        text = text.replace(keep, " ")
    found = [m.group(0) for m in LINE_1.finditer(text)]
    found += [m.group(0) for m in LINE_2.finditer(text) if not _kept_ise(m.group(0))]
    return [w for w in found if w.casefold() not in KEEP_NAMES]


def _copy_files() -> list[Path]:
    files = sorted(SEEDS_DIR.rglob("*.yaml")) + sorted(CURATED_DIR.rglob("*.yaml"))
    return [f for f in files if f.name not in SKIP_FILES]


def _hits() -> list[str]:
    hits = []
    for f in _copy_files():
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        for path, text in _strings(data):
            if path and (path[-1] in SKIP_KEYS or path[-1] in SKIP_FILE_KEYS.get(f.name, ())):
                continue
            words = _british(text)
            if words:
                rel = f.relative_to(SEEDS_DIR.parent)
                hits.append(f"{rel} {'.'.join(path)}: {', '.join(sorted(set(words)))}")
    return hits


def test_hand_written_copy_is_in_american_spelling():
    hits = _hits()
    assert not hits, "British spelling in hand-written copy (brief spelling-us-2026-12, lines 1 and 2):\n" + "\n".join(hits)


def test_the_check_catches_each_kind_of_british_form():
    for text in ("its colour", "a fibre", "the centre", "haemoglobin", "leukaemia", "an anaesthetic",
                 "in petrol", "a licence", "it oxidises", "crystallisation", "hydrolysed", "120 micrometres"):
        assert _british(text), text


def test_the_check_keeps_line_3_and_the_on_purpose_sentences():
    for text in ("Acetaminophen, called paracetamol outside the US, eases pain.",
                 "Chlorpheniramine, known outside the US as chlorphenamine, is an antihistamine.",
                 'The label says "colour" here.', "Oestroglandol", "Exercise raises it; otherwise it rises.",
                 "aluminum, cesium, color, center, licenses, oxidizes"):
        assert not _british(text), text


def test_skipped_files_are_only_those_the_brief_names_or_name_only_files():
    # A skip must name a file that exists, so a renamed copy file cannot slip past the check.
    present = {f.name for f in SEEDS_DIR.rglob("*.yaml")} | {f.name for f in CURATED_DIR.rglob("*.yaml")}
    assert SKIP_FILES <= present, sorted(SKIP_FILES - present)


# ── line 4: the element hub's name follows the title; brief PASTED-1 (2026-12-20) moved its address too ───────────────
def test_aluminum_hub_name_follows_the_title_and_keeps_its_address():
    assert ELEMENT_HUBS["Al"] == "Aluminum"
    assert element_hub_slug("Al") == "element-aluminum"     # /in/element-aluminium answers 308 (slug_renames.yaml)
    assert element_hub_slug("Fe") == "element-" + ELEMENT_HUBS["Fe"].lower()


# ── lines 4 and 6: the nine titles, their rulings, and the British or international name kept as "Also called" ────
# Keyed by today's address: brief PASTED-1 (2026-12-20) moved each from its British or international slug.
NINE = {
    "aluminum": "Aluminum", "aluminum-hydroxide": "Aluminum hydroxide", "aluminum-oxide": "Aluminum oxide",
    "cesium": "Cesium", "acyclovir": "Acyclovir", "valacyclovir": "Valacyclovir",
    "chlorpheniramine": "Chlorpheniramine", "cyclosporine": "Cyclosporine", "meperidine": "Meperidine",
}


def test_the_nine_titles_are_curated_ruled_and_keep_the_old_name():
    changes = yaml.safe_load((SEEDS_DIR / "title_changes.yaml").read_text(encoding="utf-8"))
    other = yaml.safe_load((SEEDS_DIR / "other_names.yaml").read_text(encoding="utf-8"))
    ledger = yaml.safe_load((SEEDS_DIR / "names_ledger.yaml").read_text(encoding="utf-8"))
    flat = yaml.dump(changes)
    for slug, title in NINE.items():
        curated = yaml.safe_load((CURATED_DIR / f"{slug}.yaml").read_text(encoding="utf-8"))
        assert curated["slug"] == slug and curated["display_name"] == title, slug
        assert f"title: {title}" in flat, slug
        assert slug in yaml.dump(other), slug
        assert slug in ledger, slug


# ── attach_other_names: the Wikipedia title counts as a name the record carries (lines 4 and 6) ─────────────────────
def test_also_called_may_name_the_wikipedia_title(tmp_path, monkeypatch):
    from moleculefinder_etl.transform import assemble

    seed = tmp_path / "other_names.yaml"
    seed.write_text("x:\n  names: [Aluminium hydroxide]\n  why: the title is now Aluminum hydroxide\n")
    monkeypatch.setattr(assemble, "OTHER_NAMES", seed)
    rec = {"slug": "x", "synonyms": ["Al(OH)3"], "wikidata_names": [], "wikipedia_title": "Aluminium hydroxide"}
    assert assemble.attach_other_names([rec]) == ["x"]
    assert rec["other_names"] == ["Aluminium hydroxide"]

    bare = {"slug": "x", "synonyms": ["Al(OH)3"], "wikidata_names": []}
    try:
        assemble.attach_other_names([bare])
    except SystemExit as e:
        assert "is not a name the record carries" in str(e)
    else:
        raise AssertionError("a name the record does not carry must stop the build")
