"""The extended-solids pass (2026-11-26; Garrett's ruling 2 on the 2026-12-care review, 2026-11-15): silicon dioxide
and zinc oxide are drawn with nothing, as titanium dioxide is (seeds/structure_none.yaml, DRAWING-RECIPES section 13).
Brief: ../EXTENDED-SOLIDS-PROMPT.md. The rest of the catalog's extended solids are NOT changed here: they wait for
Garrett's ruling on the review page (web docs/design/extended-solids-review-2026-11.html)."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import yaml

from moleculefinder_etl.config import SEEDS_DIR
from moleculefinder_etl.transform import assemble
from moleculefinder_etl.transform import drawing_guard as DG
from tests.fixtures import built_names

SNAP = Path(__file__).resolve().parents[1] / "data" / "snapshots"
SOLIDS = {"silicon-dioxide": ("O2Si", "O=[Si]=O", 24261), "zinc-oxide": ("OZn", "O=[Zn]", 14806)}
CLAIM_WORDS = re.compile(r"\b(only|first|most|leading|largest|world's|never|always)\b", re.IGNORECASE)


def _rec(slug):
    return json.loads((SNAP / "molecules" / f"{slug}.json").read_text())


def test_structure_none_lists_exactly_the_ruled_lattices():
    # A new entry removes a live drawing: it comes only with Garrett's ruling and its own review page. The
    # wrong-drawings pass (2026-11-26, his word on decision 2) added four; tests/test_wrong_drawings.py holds them.
    # The deploy of the drawing findings (2026-11-27, Cowork's ruling 4) added shellac, not a lattice but a resin whose
    # PubChem record is a stand-in (`stand_in: true`); tests/test_drawing_findings.py holds it.
    seed = yaml.safe_load((SEEDS_DIR / "structure_none.yaml").read_text())["molecules"]
    lattices = {s for s, e in seed.items() if not e.get("stand_in")}
    assert lattices == {"titanium-dioxide", "silicon-dioxide", "zinc-oxide",
                        "calcium-oxide", "magnesium-oxide", "silicon-carbide", "tungsten-carbide"}
    # TRUST-10B (2026-12-01, Garrett's ruling 4) added leptin: its PubChem record is the hormone's last 18 amino acids
    # (tests/test_trust10.py holds it).
    assert set(seed) - lattices == {"shellac", "leptin"}


def test_each_is_drawn_with_nothing_and_keeps_its_formula_unit():
    for slug, (formula, smiles, cid) in SOLIDS.items():
        r = _rec(slug)
        assert r["cid"] == cid
        assert r["structure_svg"] is None and r["structure_svg_key"] is None and r["has_3d"] is False, slug
        assert not r.get("structure_parts") and not r.get("structure_repeat_unit"), slug
        # formula, weight and SMILES stay PubChem's (one formula unit)
        assert r["molecular_formula"] == formula and r["isomeric_smiles"] == smiles and r["molecular_weight"], slug
        # no computed descriptor of a molecule it does not have
        assert all(v is None for k, v in r["descriptors"].items() if k != "confidence"), slug
        assert r["structure_none"] == assemble.structure_none_for(slug)


def test_the_lines_say_network_or_lattice_with_the_formula_unit_and_keep_the_house_rules():
    si = _rec("silicon-dioxide")["structure_none"]["line"]
    zn = _rec("zinc-oxide")["structure_none"]["line"]
    assert si == ("a network of silicon and oxygen with no single molecule, each silicon bonded to four oxygens and "
                  "each oxygen to two silicons; its formula, SiO2, gives the ratio, one silicon to every two oxygens.")
    assert zn == ("a crystal lattice of zinc and oxygen with no single molecule, each zinc among four oxygens; its "
                  "formula, ZnO, gives the ratio, one zinc to each oxygen.")
    for line in (si, zn):
        assert not CLAIM_WORDS.search(line) and "—" not in line and "–" not in line


def test_no_pair_or_pair_drawing_used_their_drawings():
    comparisons = json.loads((SNAP / "comparisons.json").read_text())
    pairs = json.loads((SNAP / "compare_drawings.json").read_text())["pairs"]
    for slug in SOLIDS:
        assert not any(slug in (c.get("a"), c.get("b")) for c in comparisons.values())
        assert not any(slug in key.split("-vs-") for key in pairs)


def test_the_guard_lists_exactly_the_two_drawings_that_leave(tmp_path):
    """Against a shipped snapshot in which both still had their drawings (as on main before this pass), the guard
    lists each removal by name, stops nothing and changes no other count."""
    shipped = tmp_path / "snapshots"
    shutil.copytree(SNAP / "molecules", shipped / "molecules")
    shutil.copy(SNAP / "compare_drawings.json", shipped / "compare_drawings.json")
    for slug in SOLIDS:
        p = shipped / "molecules" / f"{slug}.json"
        r = json.loads(p.read_text())
        r["structure_svg"], r["structure_svg_key"] = "<svg/>", "shipped-key"
        p.write_text(json.dumps(r))
    by_cid, pairs = DG.shipped(SNAP)
    v = DG.check([by_cid[c] for c in sorted(by_cid)], pairs, shipped, allow_seeds=False)
    assert v.stops == []
    # listed in CID order (the guard walks the catalog by CID: zinc oxide 14806, silicon dioxide 24261)
    assert v.made == ["zinc-oxide (structure drawing): removed, it no longer has a drawing",
                      "silicon-dioxide (structure drawing): removed, it no longer has a drawing"]
    # 896 and 33 since the wrong-drawings pass (2026-11-26), which test_wrong_drawings.py lists on its own
    # 889 and 40 since the drawing-findings pass (2026-11-27), which tests/test_drawing_findings.py lists on its own
    # 888 and 41 since the drawing findings' deploy (2026-11-27: shellac's panel), listed there too
    # 887 and 42 since TRUST-10B (2026-12-01: leptin's panel), tests/test_trust10.py
    # 884 since release A (2026-12-13: amobarbital, secobarbital and oxymetholone removed)
    # 881 and 45 since brief PASTED-1 (2026-12-20: amylose, amylopectin and chitosan drawn as repeat units)
    assert v.lines[0] == "structure drawings: 881 carried, 0 repainted, 0 drawn, 45 with no drawing"


def test_zinc_oxide_leaves_the_molecule_of_the_week_for_avobenzone():
    # The week needs a drawable molecule (transform/featured.py). Week 22 (2027-05-31) has not run, so no archive
    # page or RSS item moves. Garrett's decision on the review page.
    weeks = yaml.safe_load((SEEDS_DIR / "featured.yaml").read_text())["weeks"]
    by_week = {w["week"]: w for w in weeks}
    assert by_week[22]["slug"] == "avobenzone"
    assert by_week[22]["hook"] == ("Sunscreen season: avobenzone filters long-wave UVA, and sunscreens pair it with a "
                                   "second filter that keeps sunlight from breaking it down.")
    assert not any(w.get("slug") in SOLIDS for w in weeks)
    assert _rec("avobenzone")["structure_svg"]


# ── The deploy's two amendments (2026-11-26, Cowork's review of the screenshots) ─────────────────────────────────
CONVENTIONAL = {"titanium-dioxide": ("O2Ti", "TiO2"), "silicon-dioxide": ("O2Si", "SiO2"), "zinc-oxide": ("OZn", "ZnO")}


def test_each_no_structure_page_shows_the_conventional_formula_and_keeps_pubchems():
    # An editorial display form of the same calculated formula, a seed field on the entry (never a rule guessed from
    # the formula). The record's molecular_formula (search, dataset, the formula-based logic) stays PubChem's.
    # Release B: one seed for every conventional formula (seeds/conventional_formulas.yaml).
    seed = yaml.safe_load((SEEDS_DIR / "conventional_formulas.yaml").read_text())["molecules"]
    for slug, (hill, shown) in CONVENTIONAL.items():
        r = _rec(slug)
        assert seed[slug] == shown and r["structure_none"]["formula"] == shown, slug
        assert r["molecular_formula"] == hill, slug
        assert assemble._formula_counts(shown) == assemble._formula_counts(hill), slug


def test_a_display_formula_with_other_atoms_stops_the_build(monkeypatch):
    import pytest
    monkeypatch.setitem(assemble._conventional_seed(), "silicon-dioxide", "SiO")
    with pytest.raises(SystemExit, match="does not hold the atoms"):
        assemble.structure_none_for("silicon-dioxide", "O2Si")


def test_the_counts_ignore_order():
    assert assemble._formula_counts("O2Si") == assemble._formula_counts("SiO2") == {"Si": 1, "O": 2}
    assert assemble._formula_counts("OZn") == assemble._formula_counts("ZnO")
    assert assemble._formula_counts("O2Ti") != assemble._formula_counts("TiO")


def test_also_called_drops_the_name_of_the_molecule_that_does_not_exist():
    # "Dioxosilane" names the single SiO2 molecule; silicon dioxide is a network. Everyday names stay, and the
    # record's `synonyms` (the search index) still hold it. "Diatomaceous silica" and "calamine" are mixtures (TRUST-8C).
    # PASTED-10 (2026-12-28): the names PubChem and Wikidata gave when the rule was written are this test's own input; the
    # live lists move with the weekly read ("Carplex" left silicon dioxide's on 2026-12-28 and stopped that refresh).
    si = built_names("Silicon dioxide", pubchem=["Acticel", "Carplex", "Diatomaceous silica", "Dioxosilane", "Silica"],
                     props={"SMILES": "O=[Si]=O", "MolecularFormula": "O2Si"})
    assert "Dioxosilane" not in si["display_synonyms"] and "Dioxosilane" in si["synonyms"]     # search keeps it
    assert si["also_called"] == ["Acticel", "Carplex"]
    zn = built_names("Zinc oxide", ["ZnO", "calamine", "philosopher's wool", "Chinese white"],
                     props={"SMILES": "O=[Zn]", "MolecularFormula": "OZn"})
    assert zn["also_called"] == ["ZnO", "philosopher's wool", "Chinese white"]
    ti = built_names("Titanium dioxide", ["titania"], ["Hombitan", "Tiofine", "Tioxide"],
                     props={"SMILES": "O=[Ti]=O", "MolecularFormula": "O2Ti"})
    assert ti["also_called"] == ["titania"]
    # and on the committed snapshot, whatever the week gave: none of them is on the printed line
    never = {"silicon-dioxide": {"dioxosilane", "diatomaceous silica"}, "zinc-oxide": {"calamine"}}
    for slug, names in never.items():
        assert not names & {n.casefold() for n in _rec(slug)["also_called"]}, slug
    assert "dioxosilane" not in {n.casefold() for n in _rec("silicon-dioxide")["display_synonyms"]}
    seed = yaml.safe_load((SEEDS_DIR / "structure_none.yaml").read_text())["molecules"]
    # tungsten carbide's two "methanidylidyne" names joined in the wrong-drawings pass (tests/test_wrong_drawings.py)
    assert {s for s, e in seed.items() if e.get("drop_names")} == {"silicon-dioxide", "tungsten-carbide"}
