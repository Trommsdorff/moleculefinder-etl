"""The fix agent's lines of 2026-12-29 (the chemistry read's findings, approved by the checker). Each test holds the fact on
the structure the record carries, then what the committed snapshot says about it."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from rdkit import Chem

from moleculefinder_etl.transform import assemble, presence

SNAP = Path(__file__).resolve().parents[1] / "data" / "snapshots"
pytestmark = pytest.mark.skipif(not (SNAP / "molecules").exists(), reason="no snapshot")


def _rec(slug: str) -> dict:
    return json.loads((SNAP / "molecules" / f"{slug}.json").read_text())


def _has(slug: str, smarts: str) -> bool:
    return Chem.MolFromSmiles(_rec(slug)["isomeric_smiles"]).HasSubstructMatch(Chem.MolFromSmarts(smarts))


# ── qb6b87b: /m/butylated-hydroxyanisole ─────────────────────────────────────────────────────────────────────────────
def test_every_calculated_value_on_bhas_page_is_one_isomers():
    from rdkit.Chem import rdMolDescriptors
    r = _rec("butylated-hydroxyanisole")
    d = r["descriptors"]
    assert (d["h_bond_donors"], d["h_bond_acceptors"], d["tpsa"], d["rotatable_bonds"]) == (1, 2, 29.5, 2)
    assert d["complexity"] is None and d["xlogp"] is None       # neither adds up piece by piece; no source gives one's
    for piece in r["isomeric_smiles"].split("."):               # RDKit's own count of each drawn isomer agrees
        mol = Chem.MolFromSmiles(piece)
        assert rdMolDescriptors.CalcMolFormula(mol) == r["molecular_formula"]
        assert (rdMolDescriptors.CalcNumHBD(mol), rdMolDescriptors.CalcNumHBA(mol)) == (1, 2)
        assert abs(rdMolDescriptors.CalcTPSA(mol) - d["tpsa"]) < 0.06


def _mixture(**descriptors) -> dict:
    return {"slug": "butylated-hydroxyanisole", "molecular_formula": "C22H32O4", "molecular_weight": 360.5,
            "isomeric_smiles": _rec("butylated-hydroxyanisole")["isomeric_smiles"],
            "descriptors": {"xlogp": None, "tpsa": 58.9, "h_bond_donors": 2, "h_bond_acceptors": 4, "rotatable_bonds": 4,
                            "complexity": 320, "formal_charge": 0, "confidence": "from_source", **descriptors}}


def test_the_one_isomer_rule_divides_pubchems_values_and_refuses_ones_that_do_not_add_up():
    rec = _mixture()
    assemble.apply_one_isomer(rec)
    assert rec["molecular_formula"] == "C11H16O2" and rec["descriptors"]["h_bond_acceptors"] == 2
    assert rec["descriptors"]["formal_charge"] == 0 and rec["descriptors"]["confidence"] == "from_source"
    for bad in ({"h_bond_donors": 3}, {"tpsa": 60.0}, {"rotatable_bonds": None}):
        with pytest.raises(SystemExit, match="is not the record's"):
            assemble.apply_one_isomer(_mixture(**bad))


# ── qac7820: folic acid on /whats-in/leafy-greens, /in/leafy-greens and /whats-in/romaine-lettuce ─────────────────────
FOLATES = " natural folates, the vitamin B9 family; folic acid, C19H19N7O6, is the form added to fortified foods."


def test_every_list_that_names_folic_acid_for_natural_folates_prints_why_on_the_row():
    r = _rec("folic-acid")
    assert r["molecular_formula"] == "C19H19N7O6"
    prods = {p["slug"]: p for p in json.loads((SNAP / "products.json").read_text())["products"]}
    for slug, food in (("leafy-greens", "Greens hold"), ("romaine-lettuce", "Lettuce holds")):
        row = next(m for m in prods[slug]["molecules"] if m["slug"] == "folic-acid")
        assert row.get("note") == row["presence"]["note"] == food + FOLATES
        assert row["presence"]["value"] == "none" and "show_note" not in row["presence"]
    cat = next(c for c in r["categories"] if c["slug"] == "leafy-greens")
    assert cat["note"] == "Greens hold" + FOLATES
    # Where the maker does add folic acid itself, the row says nothing of the kind.
    for slug in ("bread", "breakfast-cereal"):
        row = next(m for m in prods[slug]["molecules"] if m["slug"] == "folic-acid")
        assert row["presence"]["value"] == "added" and "note" not in row


def test_show_note_needs_a_note_and_never_replaces_an_amount():
    errors: list[str] = []
    assert presence.parse({"presence": "natural", "show_note": True}, "x", errors) is None and "show_note" in errors[0]
    mark = presence.parse({"presence": "none", "presence_note": "Why.", "show_note": True}, "x", [])
    rows = [{"note": None}, {"note": "~95 mg"}]
    for row in rows:
        presence._stamp(row, mark)
    assert [row["note"] for row in rows] == ["Why.", "~95 mg"]


# ── q7cb86e: /vs/aspirin-vs-ibuprofen ────────────────────────────────────────────────────────────────────────────────
def test_only_aspirins_acid_is_on_the_ring_and_the_comparison_says_so():
    on_ring, one_carbon_away = "c[CX3](=O)[OX2H1]", "c[CX4][CX3](=O)[OX2H1]"
    assert _has("aspirin", on_ring) and not _has("aspirin", one_carbon_away)
    assert _has("ibuprofen", one_carbon_away) and not _has("ibuprofen", on_ring)
    text = json.loads((SNAP / "comparisons.json").read_text())["aspirin-vs-ibuprofen"]["text"]
    assert "carboxylic acid on an aromatic ring" not in text
    assert "joined directly in aspirin and through one carbon in ibuprofen" in text
