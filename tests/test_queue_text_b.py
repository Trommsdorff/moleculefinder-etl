"""Brief queue-text-b-2026-12 (Cowork, 2026-12-26): items 2, 3, 5, 7, 8 and 9. Item 1 is tests/test_upstream.py; item 6
and the page side of items 2 and 5 are the web's lib/queue-text-b.test.ts."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.config import CURATED_DIR, SEEDS_DIR
from moleculefinder_etl.transform import (
    assemble,
    fda_names,
    names_ledger,
    relationships,
)

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
snap = pytest.mark.skipif(not MOLECULES.exists(), reason="no snapshot")


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


# ── item 2: the essential amino acids ─────────────────────────────────────────────────────────────────────────────────
NINE = ["histidine", "isoleucine", "leucine", "lysine", "methionine", "phenylalanine", "threonine", "tryptophan", "valine"]
LINE = ("Your body cannot make this one: it is an essential amino acid that has to come from food, mainly the protein you "
        "eat.")


def test_the_seed_is_the_nine_the_line_and_the_reason():
    seed = yaml.safe_load(assemble.ESSENTIAL_AMINO_ACIDS.read_text())
    assert seed["molecules"] == NINE and seed["line"] == LINE and seed["reason"].strip()


@snap
def test_the_nine_records_carry_the_line_and_glycine_does_not():
    for slug in NINE:
        assert rec(slug)["body_line"] == {"text": LINE, "confidence": "from_source", "source": "curated"}, slug
    assert "body_line" not in rec("glycine")
    have = {p.stem for p in MOLECULES.glob("*.json") if "body_line" in json.loads(p.read_text())}
    assert have == set(NINE)


def test_the_line_goes_only_on_an_amino_acid_of_the_body(tmp_path, monkeypatch):
    seed = tmp_path / "e.yaml"
    monkeypatch.setattr(assemble, "ESSENTIAL_AMINO_ACIDS", seed)
    amino = {"slug": "x", "scope_bucket": "body-endogenous", "scope_family": "amino-acid"}
    seed.write_text("line: A line.\nreason: why\nmolecules: [x, not-in-this-build]\n")
    assert assemble.attach_essential_amino_acids([amino]) == ["x"]
    assert amino["body_line"]["text"] == "A line."
    with pytest.raises(SystemExit, match="not among the body's own amino acids"):
        assemble.attach_essential_amino_acids([{**amino, "scope_family": "vitamin"}])
    seed.write_text("line: A line.\nmolecules: [x]\n")
    with pytest.raises(SystemExit, match="needs line, reason and molecules"):
        assemble.attach_essential_amino_acids([amino])


# ── item 3: copper(II) sulfate ────────────────────────────────────────────────────────────────────────────────────────
COPPER = ("Without water it is a white to gray powder; the vivid blue crystals of a school chemistry lesson are its hydrate. "
          "It is used as a pool algaecide, a root killer in sewers and a fungicide in vineyards.")


def test_copper_sulfates_line_is_the_briefs_and_fits():
    assert relationships.load_why_it_matters()["copper-ii-sulfate"] == COPPER and len(COPPER) <= 200


@snap
def test_copper_sulfates_line_leads_its_description():
    r = rec("copper-ii-sulfate")
    assert r["why_it_matters"]["text"] == COPPER and r["description"].startswith(COPPER)


# ── item 5: chitosan is grouped by its repeat unit ────────────────────────────────────────────────────────────────────
@snap
def test_chitosan_is_grouped_by_its_repeat_unit_like_the_other_polymers():
    marks = {c["slug"]: c.get("from") for c in rec("chitosan")["categories"] if c["kind"] in ("functional_group", "element")}
    assert marks.get("alcohols") == marks.get("amines") == "repeat_unit" and set(marks.values()) == {"repeat_unit"}
    assert {c.get("from") for c in rec("chitin")["categories"] if c["kind"] == "functional_group"} == {"repeat_unit"}


def test_a_ruling_that_is_not_the_records_own_unit_stops_the_build():
    ruled = assemble.group_ruling_smiles("chitosan")
    assemble._check_ruling_is_the_unit("chitosan", ruled)                      # the two seeds name one structure
    with pytest.raises(SystemExit, match="is not the repeat unit"):
        assemble._check_ruling_is_the_unit("chitosan", "*OCC(N)CO*")


# ── item 7: the twelve names of the 2026-12-15 chemistry read ─────────────────────────────────────────────────────────
READ = "2026-12-15 chemistry read"
KEPT = {"androstenedione": ["Androtex"], "ascorbic-acid": ["L-ascorbic acid", "ascorbic acid"], "calcitriol": ["Calcijex"],
        "indomethacin": ["Artracin", "Idomethine", "Imbrilon", "Indocid"],
        "tretinoin": ["beta-retinoic acid", "all-trans-retinoic acid"]}
DROPPED = {"butylated-hydroxyanisole": "Butylhydroxyanisole CRS", "tretinoin": "retionic acid"}


def test_the_twelve_names_are_in_the_ledger_with_their_source():
    seed = yaml.safe_load((SEEDS_DIR / "names_ledger.yaml").read_text())
    assert sum(map(len, KEPT.values())) + len(DROPPED) == 12
    for slug, names in KEPT.items():
        for n in names:
            assert seed[slug][n] == f"kept, {READ}", (slug, n)
    for slug, n in DROPPED.items():
        e = seed[slug][n]
        assert e["dropped"] == READ and e["search"] == "keep" and e["why"], (slug, n)


@snap
def test_a_dropped_name_is_not_shown():
    for slug, n in DROPPED.items():
        assert n not in rec(slug)["also_called"], slug


# ── item 8: five medicines by their US names (their addresses followed with brief us-addresses-2026-12) ───────────────
FIVE = {"indomethacin": ("Indometacin", "Indomethacin"), "cephalexin": ("Cefalexin", "Cephalexin"),
        "clomiphene": ("Clomifene", "Clomiphene"), "dicyclomine": ("Dicycloverine", "Dicyclomine"),
        "rifampin": ("Rifampicin", "Rifampin")}


def test_the_five_titles_are_curated_ruled_and_the_old_name_is_kept_by_hand():
    changes = yaml.safe_load((SEEDS_DIR / "title_changes.yaml").read_text())
    ledger = names_ledger.load()
    for slug, (old, new) in FIVE.items():
        curated = yaml.safe_load((CURATED_DIR / f"{slug}.yaml").read_text())
        assert (curated["slug"], curated["display_name"]) == (slug, new)
        assert changes[slug]["title"] == new and "Garrett" in changes[slug]["ruled"]
        assert "by hand (brief queue-text-b-2026-12 item 8" in ledger.entry(slug, old), slug


@snap
def test_the_five_pages_are_titled_by_the_us_name_and_still_carry_the_old_one():
    for slug, (old, new) in FIVE.items():
        r = rec(slug)
        assert (r["slug"], r["title"]) == (slug, new)
        assert r["also_called"][0].casefold() == old.casefold(), slug


@snap
def test_no_page_text_prints_an_old_title_as_the_title():
    """Every row and sentence built from a title follows it: no `title`, `name` or neighbor title in the snapshot is an
    old one, and no hand-written line uses it but dicyclomine's own, which says what it is called elsewhere."""
    old = {o.casefold() for o, _ in FIVE.values()}

    def walk(node, where):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("title", "name", "neighbor_title", "molecule") and isinstance(v, str) and v.casefold() in old:
                    yield f"{where}.{k}: {v}"
                yield from walk(v, f"{where}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk(v, f"{where}[{i}]")

    found = []
    for p in sorted((ROOT / "data" / "snapshots").rglob("*.json")):
        found += walk(json.loads(p.read_text()), p.stem)
    assert not found, found[:20]
    lines = {s: t for s, t in relationships.load_why_it_matters().items() if any(o in t.casefold() for o in old)}
    assert set(lines) == {"dicyclomine"}
    assert lines["dicyclomine"].endswith("It is known as dicycloverine outside the United States.")


# ── item 9: every medicine title beside the FDA's preferred name ──────────────────────────────────────────────────────
DIFFERENCES = ROOT / "tests" / "fixtures" / "fda-title-differences-2026-12.json"


def test_the_comparison_sets_case_and_salts_aside_and_nothing_else():
    assert fda_names.same_name("Atorvastatin", "ATORVASTATIN ANHYDROUS")
    assert fda_names.same_name("5-Fluorouracil", "5 FLUOROURACIL")
    assert not fda_names.same_name("Indometacin", "INDOMETHACIN")
    assert not fda_names.same_name("Thyroxine", "LEVOTHYROXINE")
    uniis = {"AAAAAAAAAA": {"slug": "indomethacin", "how": "cid", "name": "INDOMETHACIN"},
             "BBBBBBBBBB": {"slug": "indomethacin", "how": "parent", "name": "INDOMETACIN SODIUM"},
             "CCCCCCCCCC": {"slug": "f", "how": "cid", "name": "SOMETHING ELSE"}}
    page = {"slug": "indomethacin", "title": "Indometacin", "scope_bucket": "prescription-medicine"}
    food = {"slug": "f", "title": "F", "scope_bucket": "food"}
    lone = {**page, "slug": "lone"}
    assert fda_names.compare([page, food, lone], uniis) == ({"indomethacin": ["Indometacin", ["INDOMETHACIN"]]}, ["lone"])
    assert fda_names.compare([{**page, "title": "Indomethacin"}], uniis) == ({}, [])
    assert fda_names.is_medicine({**food, "products": [{"slug": "p", "role": "active"}]}) and not fda_names.is_medicine(food)


@snap
def test_the_titles_that_differ_from_the_fdas_name_are_the_ones_listed_for_cowork():
    """The list in the brief's report, held against the edition of the FDA table it was made from. A newer edition is a
    Monday refresh's business, not this test's."""
    index = json.loads((ROOT / "data" / "seed" / "unii_index.json").read_text())
    want = json.loads(DIFFERENCES.read_text())
    if want["table"] not in index["source"]:
        pytest.skip("not the FDA table the list was made from")
    records = [json.loads(p.read_text()) for p in sorted(MOLECULES.glob("*.json"))]
    differs, no_row = fda_names.compare(records, index["uniis"])
    changed = {s: v for s, v in differs.items() if want["differs"].get(s) != v}
    gone = sorted(set(want["differs"]) - set(differs))
    # A page no code reaches was looked up in the table by eye: its FDA name is written beside it (null: no such row).
    assert not changed and not gone and no_row == list(want["no_row_read_by_hand"]), (
        f"new or changed: {json.dumps(changed)}; no longer different: {gone}; no FDA row: {json.dumps(no_row)}")
    assert not set(FIVE) & set(differs)
