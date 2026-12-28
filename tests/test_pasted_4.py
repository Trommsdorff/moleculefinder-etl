"""Brief PASTED-4 (Cowork, 2026-12-23): Valtrex's ingredient before its moiety (line 5), the two status records read again
(line 6), and ubiquinol's right PubChem record (lines 7 and 8). Part A's tests (a browser that stops answering, the
browser tests on the Mac) are in tests/test_review_walk.py."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from moleculefinder_etl.config import RAW_CACHE
from moleculefinder_etl.sources import fda_unii
from moleculefinder_etl.transform import products

SNAP = Path(__file__).resolve().parents[1] / "data" / "snapshots"


def rec(slug: str) -> dict:
    return json.loads((SNAP / "molecules" / f"{slug}.json").read_text())


# ── line 5: the ingredient's own code, then its moiety ──────────────────────────────────────────────────────────────
def test_an_actives_own_code_is_read_before_its_moiety():
    by_unii = {"X4HES1O11F": ("acyclovir", "cid")}
    active = {"role": "active", "name": "VALACYCLOVIR HYDROCHLORIDE", "unii": "G447S0T1VC", "moiety": ["X4HES1O11F"]}
    # ruled a salt of a molecule with a page: that molecule, on the ingredient's own code
    assert products._resolve(active, by_unii, {"G447S0T1VC": ("valacyclovir", "alias")}) == \
        ("valacyclovir", "alias", "G447S0T1VC")
    # no page for the ingredient itself: the moiety, as before
    assert products._resolve(active, by_unii, {}) == ("acyclovir", "moiety", "X4HES1O11F")
    # PubChem's parent of an active's own code is still never taken (zinc acetate's is acetic acid): the hand list rules
    assert products._resolve(active, by_unii, {"G447S0T1VC": ("valacyclovir", "parent")})[0] == "acyclovir"


def test_valtrex_is_tied_to_valacyclovir_by_code():
    row = next(p for p in json.loads((SNAP / "products.json").read_text())["products"] if p["slug"] == "valtrex")
    active = [m for m in row["molecules"] if m["role"] == "active"]
    assert [(m["slug"], m["match"], m["unii"], m["listed_as"]) for m in active] == [
        ("valacyclovir", "alias", "G447S0T1VC", "VALACYCLOVIR HYDROCHLORIDE")]
    assert "acyclovir" not in {m["slug"] for m in row["molecules"]}
    assert "valtrex" in {p["slug"] for p in rec("valacyclovir")["products"]}
    assert {p["slug"] for p in rec("acyclovir")["products"]} == {"zovirax"}


#: Actives whose own code PubChem's parent rule would send to ANOTHER catalog molecule than the page names, each read by
#: hand. A new one is a person's call: a line in unii_aliases.yaml (the ingredient has a page of its own) or a line here.
READ_BY_HAND = {
    "4B3SC438HI": "methylphenidate hydrochloride: PubChem files the racemic salt under the dex form; the moiety is right",
    "H2ZEY72PME": "zinc acetate: the parent rule gives acetic acid, the counter-ion's acid, never the active",
    "U6WSN5SQ1Z": "zinc gluconate: the parent rule gives gluconic acid, the same way",
}


@pytest.mark.skipif(not (RAW_CACHE / "dailymed").is_dir(), reason="the label cache is not here (mfetl sync-inputs)")
def test_no_other_label_lists_an_active_under_its_moiety_when_the_ingredient_has_a_page(pinned_inputs):
    # pinned_inputs (PASTED-7): on the ordinary expiry every label read as absent from the sixth day after the refresh
    records = [json.loads(f.read_text()) for f in sorted((SNAP / "molecules").glob("*.json"))]
    table, seed = fda_unii.cached(), products.load_seed()
    direct = products.unii_index(records, products.read_uniis([int(r["cid"]) for r in records if int(r["cid"]) > 0]),
                                 table, products.load_unii_substances())
    codes = products.label_uniis(seed)
    parents = products.read_parents(codes, table)
    props = products.read_props(sorted({c for cs in parents.values() for c in cs}))
    ruled = products.parent_index(records, {u: list(parents.get(u, [])) for u in codes if u not in direct}, props,
                                  products.load_unii_aliases(), table)
    found, actives = {}, 0
    for p in seed:
        for ing in ((products.spl_cached(p["item"]) or {}).get("ingredients") or []) if p["source"] == "dailymed" else []:
            if ing["role"] != "active" or not ing.get("unii"):
                continue
            actives += 1
            own = direct.get(ing["unii"]) or ruled.get(ing["unii"])
            if own and own[0] != products._resolve(ing, direct, ruled)[0]:
                found[ing["unii"]] = (p["slug"], ing["name"], own[0])
    assert actives > 500
    assert set(found) <= set(READ_BY_HAND), {u: f for u, f in found.items() if u not in READ_BY_HAND}


# ── line 6: the status and its evidence on both pages ───────────────────────────────────────────────────────────────
def test_both_antivirals_are_prescription_each_on_its_own_evidence():
    a, v = rec("acyclovir")["medicine_status"], rec("valacyclovir")["medicine_status"]
    assert (a["status"], a["otc"], v["status"], v["otc"]) == ("prescription", [], "prescription", [])
    apps = lambda s: [(e["kind"], e["application"].replace(" ", ""), e.get("slug")) for e in s["prescription"]]
    assert apps(a) == [("licence", "NDA018604", None), ("label", "NDA021478", "zovirax")]
    assert apps(v) == [("licence", "NDA020487", None), ("label", "NDA020487", "valtrex")]     # the same application


# ── lines 7 and 8: ubiquinol ────────────────────────────────────────────────────────────────────────────────────────
def test_ubiquinol_is_the_reduced_form_of_coenzyme_q10():
    u, q = rec("ubiquinol"), rec("coenzyme-q10")
    assert (u["cid"], u["molecular_formula"], u["molecular_weight"], u["inchikey"]) == \
        (9962735, "C59H92O4", 865.4, "QNTNKSLOFHEFPK-UPTCCGCDSA-N")
    assert q["molecular_formula"] == "C59H90O4"                    # two hydrogens fewer, as the page's own line says
    code = json.loads((SNAP.parent / "seed" / "unii_index.json").read_text())["uniis"]["M9NL0C577Y"]
    assert (code["slug"], code["how"]) == ("ubiquinol", "cid")      # the FDA's own link for its code
    assert "phenols" in {c["slug"] for c in u["categories"]} and "alcohols" not in {c["slug"] for c in u["categories"]}
    assert not [f.name for f in SNAP.rglob("*.json") if "6504740" in f.read_text()]       # the wrong record is nowhere


def test_ubiquinols_drawing_is_a_hydroquinone_with_its_whole_tail():
    Chem = pytest.importorskip("rdkit.Chem")
    u = rec("ubiquinol")
    m = Chem.MolFromSmiles(u["isomeric_smiles"])
    n = lambda s: len(m.GetSubstructMatches(Chem.MolFromSmarts(s)))
    assert n("[OX2H]c1c([CH3])c([CH2])c([OX2H])c(O[CH3])c1O[CH3]") == 1       # OH, CH3, tail, OH, OCH3, OCH3 around the ring
    assert (n("[OX2H]c"), n("[OX2H][CX4]"), n("[CH3]O-c"), n("[CH3]-c")) == (2, 0, 2, 1)
    stereo = [str(b.GetStereo()) for b in m.GetBonds() if str(b.GetBondType()) == "DOUBLE"]
    assert len(stereo) == 10 and stereo.count("STEREOE") == 9                 # ten isoprene units; the last has no E or Z
    drawn = {int(a) for a in re.findall(r"atom-(\d+)", u["structure_svg"])}
    assert drawn == set(range(m.GetNumHeavyAtoms())) and len(drawn) == 63       # every heavy atom is drawn
    assert u["structure_svg_key"] == "b04470282f008d7d1d5c00593c1c6caa5ea08152"      # the one drawing read and approved (DRAWING-RECIPES section 21)
    assert [p["id"] for p in u["structure_parts"]["parts"]] == ["phenol", "ether", "benzene-ring"]
