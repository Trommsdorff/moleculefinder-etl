"""The chemistry findings (TRUST-8B, 2026-11-30; Cowork's rulings on the weekly chemistry read of 2026-11-29).

A new kind of display entry (a proton transfer in a salt: dimenhydrinate), the "Also called" lines chosen by hand
and the names they drop, the nutrient clause kept to the nutrients, and fluorine's F2 record held for the 2026-12-08
release behind ``canon.FLUORINE_F2_HELD``.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.transform import assemble, canon, drawing_guard, structures

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots" / "molecules"
SEEDS = ROOT / "moleculefinder_etl" / "sources" / "seeds"

DIMEN_RECORD = "CN1C2=C(C(=O)N(C1=O)C)NC(=N2)Cl.CN(C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2"
DIMEN_SALT = "CN1C2=C(C(=O)N(C1=O)C)[N-]C(=N2)Cl.C[NH+](C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2"
TRANSFER = [{"base": "[#7+;H1](-[CH3])(-[CH3])-[CH2]-[CH2]-O", "acid": "[#7-]1:c(Cl):n:c:c:1"}]


def rec(slug: str) -> dict:
    return json.loads((SNAP / f"{slug}.json").read_text())


# ── the salts: a proton transfer in a salt ─────────────────────────────────────────────────────────────────────────
def test_dimenhydrinate_drawn_as_its_ions_proves_itself():
    assert structures.proton_transfer_problems(DIMEN_SALT, DIMEN_RECORD, TRANSFER) == []


@pytest.mark.parametrize("display, why", [
    (DIMEN_RECORD, "matches 0 atoms"),                                              # nothing moved
    ("CN1C2=C(C(=O)N(C1=O)C)N=C(Cl)[N-]2.C[NH+](C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2", "record's own pieces"),  # N9 tautomer
    ("CN1C2=C(C(=O)N(C1=O)C)[N-]C(=N2)Cl.C[N+](C)(C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2", "formula"),     # a methyl, not H
    ("CN1C2=C(C(=O)N(C1=O)C)[N-]C(=N2)Cl.CN(C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2", "formula"),          # a proton lost
])
def test_a_salt_that_is_not_the_record_fails(display, why):
    problems = structures.proton_transfer_problems(display, DIMEN_RECORD, [
        {"base": "[#7+;H1]", "acid": "[#7-]"}] if "N9" in why else TRANSFER)
    assert problems and any(why in p for p in problems), problems


def test_the_n9_anion_does_not_give_back_the_records_n7_tautomer():
    display = "CN1C2=C(C(=O)N(C1=O)C)N=C(Cl)[N-]2.C[NH+](C)CCOC(C1=CC=CC=C1)C2=CC=CC=C2"
    problems = structures.proton_transfer_problems(display, DIMEN_RECORD, [{"base": "[#7+;H1]", "acid": "[#7-]"}])
    assert any("record's own pieces" in p for p in problems), problems


def test_the_seed_entry_and_the_snapshot_carry_the_salt():
    got = assemble.structure_display_for("dimenhydrinate", DIMEN_RECORD)
    assert got["kind"] == "salt" and got["smiles"] == DIMEN_SALT and got["has_3d"] is False
    r = rec("dimenhydrinate")
    assert r["structure_display"]["kind"] == "salt"
    assert r["isomeric_smiles"] == DIMEN_RECORD                 # the record's identifiers stay its own
    assert r["structure_svg_key"] == structures.svg_key(DIMEN_SALT)
    assert r["has_3d"] is False


def test_a_bad_salt_entry_stops_the_build(monkeypatch):
    monkeypatch.setattr(assemble, "_salts_seed", lambda: {"dimenhydrinate": {
        "smiles": DIMEN_RECORD, "transfers": TRANSFER, "line": "x", "from": "x", "basis": "x"}})
    with pytest.raises(SystemExit, match="salts: dimenhydrinate"):
        assemble.salt_for("dimenhydrinate", DIMEN_RECORD)


def test_the_guard_names_the_salt_as_the_reason():
    why = drawing_guard._smiles_moved({"isomeric_smiles": DIMEN_RECORD, "structure_display": {"kind": "salt"}},
                                      {"isomeric_smiles": DIMEN_RECORD})
    assert "salts" in why and "removed" not in why


# ── "Also called" ──────────────────────────────────────────────────────────────────────────────────────────────────
BAD = {"ethylene": ["gasocrine signal", "gasotransmitter"], "glucosamine": ["Mannosamin"],
       "kojic-acid": ["acido kojico", "Beaute", "Cleansing Pasds", "TurmericKojicSoap"],
       "isoamyl-alcohol": ["Fusel oil"]}
LINES = {"ethylene": ["ethene", "olefiant gas"], "glucosamine": ["chitosamine", "2-amino-2-deoxy-D-glucose"],
         "kojic-acid": ["5-hydroxy-2-(hydroxymethyl)-4-pyrone"],
         "isoamyl-alcohol": ["isopentyl alcohol", "isopentanol", "isobutylcarbinol", "3-methylbutan-1-ol"]}


@pytest.mark.parametrize("slug", sorted(BAD))
def test_the_bad_names_are_off_every_line_and_the_hand_line_ships(slug):
    r = rec(slug)
    skip = assemble.synonym_do_not_use()
    for name in BAD[slug]:
        assert name.casefold() in skip
        for key in ("display_synonyms", "wikidata_names", "other_names"):
            assert name.casefold() not in {n.casefold() for n in r.get(key) or []}, (slug, key, name)
        assert (r.get("title_synonym") or "").casefold() != name.casefold()
    assert r["other_names"] == LINES[slug]
    carried = {n.casefold() for n in r["synonyms"] + (r.get("wikidata_names") or [])}
    assert all(n.casefold() in carried for n in LINES[slug])


def test_a_hand_name_the_record_does_not_carry_stops_the_build(monkeypatch, tmp_path):
    seed = tmp_path / "other_names.yaml"
    seed.write_text(yaml.safe_dump({"ethylene": {"names": ["ethene", "polyethylene"], "why": "test"}}))
    monkeypatch.setattr(assemble, "OTHER_NAMES", seed)
    with pytest.raises(SystemExit, match="polyethylene"):
        assemble.attach_other_names([rec("ethylene")])


# ── the nutrient clause ──────────────────────────────────────────────────────────────────────────────────────────
def test_glucosamine_is_not_counted_among_the_nutrients():
    d = rec("glucosamine")["description"]
    assert "counted among the everyday nutrients" not in d
    assert d.endswith("Glucosamine (C6H13NO5, 179 g/mol) is an amino sugar the body builds from glucose and glutamine.")


@pytest.mark.parametrize("slug", ["linoleic-acid", "retinol", "cholecalciferol"])
def test_the_true_nutrient_lines_are_unchanged(slug):
    assert rec(slug)["description"].endswith("counted among the everyday nutrients.")


def test_the_nutrient_clause_goes_only_to_vitamins_and_the_essential_fatty_acids():
    base = {"title": "X", "molecular_formula": None, "molecular_weight": None, "scope_bucket": "nutrient-vitamin"}
    assert "nutrients" in assemble._identity_clause({**base, "slug": "x", "scope_family": "vitamin"})
    assert "nutrients" in assemble._identity_clause({**base, "slug": "alpha-linolenic-acid", "scope_family": "fatty-acid"})
    assert "nutrients" not in assemble._identity_clause({**base, "slug": "stearic-acid", "scope_family": "fatty-acid"})
    assert assemble._identity_clause({**base, "slug": "chitin", "scope_family": "sugar"}) == "X is a sugar."


# ── fluorine, held for the 2026-12-08 release ────────────────────────────────────────────────────────────────────
def test_fluorine_is_held_as_the_atom_until_the_release():
    with (SEEDS / "scope_b_core.csv").open(newline="") as f:
        row = next(r for r in csv.DictReader(f) if r["molecule"] == "Fluorine")
    assert row["pubchem_cid"] == "24524"                       # the F2 record, as iodine is I2
    assert canon.FLUORINE_F2_HELD is True                       # the release flips it (FREEZE-RELEASE-2026-12-08.md)
    assert canon.held_cid("Fluorine", 24524) == 5360525
    assert canon.held_cid("Iodine", 807) == 807
    r = rec("fluorine")
    assert r["cid"] == 5360525 and r["molecular_formula"] == "F" and "structure_note" not in r
    assert assemble.structure_note_for("fluorine", True, None) is None


def test_the_fluorine_note_is_ready_for_the_release(monkeypatch):
    monkeypatch.setattr(canon, "FLUORINE_F2_HELD", False)
    note = assemble.structure_note_for("fluorine", True, None)
    assert "F2 molecule" in note["line"] and "18.998 g/mol" in note["line"]
    assert canon.held_cid("Fluorine", 24524) == 24524
