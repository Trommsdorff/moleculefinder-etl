"""HOUSEKEEPING-1 (2026-12-17), lines 7 and 9: butylated hydroxyanisole's drawing kept, with its caption and the atoms
check covered by the one-isomer rule; potassium iodide's line cites its thyroid-blocking tablet's DailyMed label, matched
to the molecule by UNII, on the record only.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from rdkit import Chem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

from moleculefinder_etl.review import drawings as D
from moleculefinder_etl.transform import assemble, claims, structures
from moleculefinder_etl.transform import relationships as rel

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots"
RULINGS = yaml.safe_load(D.RULINGS.read_text())
NO_SEEDS = {"none": {}, "display": {}, "metal": {}, "units": {}, "parts": {"defaults": [], "molecules": {}}}
BHA_BOTH = "COC1=CC=C(O)C(=C1)C(C)(C)C.COC1=CC(=C(O)C=C1)C(C)(C)C"   # 3-tert-butyl- and 2-tert-butyl-4-methoxyphenol
ONE = {"smiles": "CC(C)(C)C1=C(C=CC(=C1)OC)O", "formula": "C11H16O2", "weight": 180.24}
CAPTION = "Both isomers of commercial BHA are drawn; the formula and weight are those of one."


def rec(slug: str, smiles: str, formula: str | None = None) -> dict:
    m = Chem.MolFromSmiles(smiles)
    return {"slug": slug, "cid": 1, "title": slug, "isomeric_smiles": smiles, "molecular_formula": formula or CalcMolFormula(m),
            "descriptors": {"formal_charge": 0}, "structure_svg": structures.svg_for(smiles),
            "structure_svg_key": structures.svg_key(smiles), "scope_family": "other", "summary": None, "has_3d": True,
            "structure_parts": None, "structure_repeat_unit": None}


def atoms(recs: dict, notes: dict, rulings: dict | None = None) -> tuple[dict, list]:
    rv = D.Review(RULINGS if rulings is None else rulings)
    D.check_drawings(rv, recs, {**NO_SEEDS, "notes": notes}, {})
    return ({f["slug"]: f["shape"] for f in rv.findings if f["fact"] == "atoms"},
            [c[1] for c in rv.covered["kept-as-drawn"] if c[0] == "atoms"])


# ── line 7: butylated hydroxyanisole ────────────────────────────────────────────────────────────────────────────────
def test_a_kept_two_isomer_drawing_whose_note_declares_one_isomer_is_covered_for_atoms():
    bha = rec("butylated-hydroxyanisole", BHA_BOTH, "C11H16O2")
    found, covered = atoms({"butylated-hydroxyanisole": bha}, {"butylated-hydroxyanisole": {"one_isomer": ONE}})
    assert found == {} and covered == ["butylated-hydroxyanisole"]


@pytest.mark.parametrize("what,notes,smiles,formula,ruled", [
    ("no one-isomer note", {}, BHA_BOTH, "C11H16O2", True),
    ("not on the kept-as-drawn ruling", {"one_isomer": ONE}, BHA_BOTH, "C11H16O2", False),
    ("the pieces are not copies of the formula", {"one_isomer": ONE}, "COC1=CC=C(O)C(=C1)C(C)(C)C.CCO", "C11H16O2", True),
    ("one piece only, the wrong formula", {"one_isomer": ONE}, "COC1=CC=C(O)C=C1", "C11H16O2", True),
    ("the note's formula is not the record's", {"one_isomer": {**ONE, "formula": "C12H18O2"}}, BHA_BOTH, "C11H16O2", True),
])
def test_every_other_formula_mismatch_is_still_a_finding(what, notes, smiles, formula, ruled):
    rulings = RULINGS if ruled else {**RULINGS, "allow": {k: v for k, v in RULINGS["allow"].items() if k != "kept-as-drawn"}}
    r = rec("butylated-hydroxyanisole", smiles, formula)
    found, _ = atoms({"butylated-hydroxyanisole": r}, {"butylated-hydroxyanisole": notes} if notes else {}, rulings)
    assert found == {"butylated-hydroxyanisole": "the drawn structure is not the record's formula and charge"}, what


def test_ivermectin_on_the_same_ruling_is_not_covered_for_atoms_by_it():
    """The ruling covers atoms only through a one-isomer note; ivermectin has none (its record is the mixture)."""
    found, covered = atoms({"ivermectin": rec("ivermectin", "CCO", "C2H7O")}, {})
    assert "ivermectin" in found and covered == []


def test_the_ruling_is_recorded_with_its_date_and_covers_atoms():
    kept = RULINGS["allow"]["kept-as-drawn"]
    assert "atoms" in kept["covers"] and "butylated-hydroxyanisole" in kept["records"]
    assert any(str(r["date"]) == "2026-12-17" and "one-isomer" in r["what"] for r in kept["later"])


def test_the_live_bha_record_is_not_an_atoms_finding_and_carries_its_caption():
    recs = {"butylated-hydroxyanisole": json.loads((SNAP / "molecules" / "butylated-hydroxyanisole.json").read_text())}
    rv = D.Review(RULINGS)
    D.check_drawings(rv, recs, {**NO_SEEDS, "notes": assemble._notes_seed()}, {})
    assert not [f for f in rv.findings if f["fact"] == "atoms"]
    note = recs["butylated-hydroxyanisole"]["structure_note"]
    assert note["caption"] == CAPTION and note["line"].startswith("The drawing shows both of its isomers")


def test_the_caption_is_words_only_held_to_the_house_rules_and_the_claim_rule(monkeypatch, tmp_path):
    assert assemble.structure_note_for("butylated-hydroxyanisole", True, None)["caption"] == CAPTION
    assert "caption" not in assemble.structure_note_for("ivermectin", True, None)
    seed = {"molecules": {"x": {"line": "A line long enough to pass the house rules for a note.", "basis": "b",
                                "caption": "Both are drawn \u2014 one formula."}}}
    f = tmp_path / "structure_notes.yaml"
    f.write_text(yaml.safe_dump(seed))
    monkeypatch.setattr(assemble, "STRUCTURE_NOTES", f)
    assemble._notes_seed.cache_clear()
    try:
        with pytest.raises(SystemExit, match="dash"):
            assemble.structure_note_for("x", True, None)
    finally:
        monkeypatch.undo()
        assemble._notes_seed.cache_clear()
    keys = {k for _kind, k, _t in claims.corpus()}                    # the claim rule reads the caption too
    assert {"note.butylated-hydroxyanisole.line", "note.butylated-hydroxyanisole.caption"} <= keys


# ── line 9: potassium iodide ────────────────────────────────────────────────────────────────────────────────────────
KI_LINE = "A salt added to table salt as a source of iodide, and the tablet taken to protect the thyroid in a radiation emergency."


class Table:
    def __init__(self, m):
        self.m = m

    def cid(self, unii):
        return self.m.get(unii)


def _ki(monkeypatch, cite: dict):
    monkeypatch.setattr(rel, "load_why_it_matters", lambda: {"potassium-iodide": KI_LINE})
    monkeypatch.setattr(rel, "load_why_cites", lambda: {"potassium-iodide": [cite]})
    return [{"slug": "potassium-iodide", "cid": 4875}]


def _cite() -> dict:
    return dict(rel.load_why_cites()["potassium-iodide"][0])


def test_the_label_cite_is_matched_to_the_molecule_by_its_unii(monkeypatch):
    mols = _ki(monkeypatch, _cite())
    rel.attach_why_it_matters(mols, unii_table=Table({"1C4QK22F9J": 4875}))
    c = mols[0]["why_it_matters"]["cites"][0]
    assert c["source"] == "dailymed" and c["setid"] == "ea98aef8-93b6-4fac-be35-eb17a1a04a92" and c["version"] == 12


@pytest.mark.parametrize("table,change,words", [
    ({"1C4QK22F9J": 5462224}, {}, "resolves to CID 5462224, not the record's CID 4875"),   # another substance's code
    (None, {}, "FDA UNII table is not in data/raw_cache"),
    ({"1C4QK22F9J": 4875}, {"setid": "not-a-set-id"}, "not a DailyMed set id"),
    ({"1C4QK22F9J": 4875}, {"url": "https://example.com/label"}, "not the label's own DailyMed page"),
    ({"1C4QK22F9J": 4875}, {"category": "UNAPPROVED DRUG OTHER"}, "marketing category"),
    ({"1C4QK22F9J": 4875}, {"version": None}, "version number"),
    ({"1C4QK22F9J": 4875}, {"uses": ""}, "needs its uses"),
])
def test_a_label_cite_that_does_not_hold_stops_the_build(monkeypatch, table, change, words):
    mols = _ki(monkeypatch, {**_cite(), **change})
    if table is None:
        monkeypatch.setattr("moleculefinder_etl.sources.fda_unii.cached", lambda **k: None)
    with pytest.raises(SystemExit, match="why_cites.yaml compile failed") as e:
        rel.attach_why_it_matters(mols, unii_table=Table(table) if table else None)
    assert words in str(e.value)


def test_the_real_label_code_resolves_to_potassium_iodide_in_the_fdas_table():
    from moleculefinder_etl.sources import fda_unii
    table = fda_unii.cached(max_age_days=10**6)
    if table is None:
        pytest.skip("the FDA UNII table is not in data/raw_cache here")
    assert table.cid("1C4QK22F9J") == 4875


def test_the_live_record_says_the_line_and_cites_the_label_with_no_product_page():
    r = json.loads((SNAP / "molecules" / "potassium-iodide.json").read_text())
    assert r["why_it_matters"]["text"] == KI_LINE and r["description"] == KI_LINE
    (c,) = r["why_it_matters"]["cites"]
    assert (c["source"], c["product"], c["unii"], c["category"]) == ("dailymed", "iOSAT", "1C4QK22F9J", "NDA")
    assert c["uses"] == "Helps prevent radioactive iodine from getting into the thyroid gland during a nuclear radiation emergency."
    products = json.loads((SNAP / "products.json").read_text())
    rows = products if isinstance(products, list) else products.get("products") or list(products.values())
    assert not [p for p in rows if isinstance(p, dict) and "iosat" in json.dumps(p).lower()]
