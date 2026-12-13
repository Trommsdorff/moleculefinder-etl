"""TRUST-10 (2026-12-01, ../TRUST-10-OVERLAPPING-DRAWINGS-PROMPT.md): drawings that overlap themselves, radical marks
on elements and metal centres, and the tautomers.

A. The drawings review's check 11 (a drawing that overlaps itself) and check 12 (radical marks), on the real snapshot.
B. The eight stored peptide layouts: no overlap, the record's stereo read back centre by centre from the wedges, the
   chain from its N-terminus on the left, the part layers lighting the atoms main lit.
C. The radical-marks rule (recipe 2026-12-01.1): which atoms it clears, that it takes only the dots, the 49 drawings.
D. The tautomer kind: its check, and cytosine and guanine drawn as the form found in DNA.

TRUST-10B (the deploy, Garrett's word 2026-12-01, ../TRUST-10B-DRAWINGS-DEPLOY-PROMPT.md): ruling 1, every metal and
metalloid atom drawn without radical marks (bismuth subsalicylate, stannous fluoride, copper(II) sulfate, sucralfate);
ruling 2, adenine and GTP as the form in DNA and RNA; ruling 3, insulin held for a hand layout; ruling 4, leptin's
record is a fragment, so leptin has the no-drawing panel and its layout never shipped.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from rdkit import Chem

from moleculefinder_etl.review import drawings as D
from moleculefinder_etl.transform import assemble, claims, structures

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
SEED = yaml.safe_load((ROOT / "moleculefinder_etl" / "sources" / "seeds" / "structure_display.yaml").read_text())
RULINGS = yaml.safe_load(D.RULINGS.read_text())

# Seven since the deploy (TRUST-10B ruling 4): leptin's record is the hormone's last 18 amino acids, not leptin.
PEPTIDES = ("ghrelin", "cholecystokinin", "glucagon", "semaglutide", "tesamorelin", "tirzepatide",
            "vasoactive-intestinal-peptide")
LEFT = ("insulin",)            # no layout tried crossed no bond: left as it is (docs/DRAWING-RECIPES.md section 18)

# The 47 element pages that showed RDKit's radical dots before the rule, with their dot counts (2026-12-01), and the
# two metal centres of display structures. Fluorine left the list at release B (2026-12-13): it is now F2, no dot.
ELEMENT_DOTS = {
    "aluminium": 3, "americium": 1, "antimony": 3, "arsenic": 3, "astatine": 1, "barium": 2, "beryllium": 2,
    "bismuth": 3, "boron": 3, "caesium": 1, "calcium": 2, "carbon": 4, "cobalt": 1, "copper": 1,
    "francium": 1, "gallium": 3, "germanium": 4, "gold": 1, "indium": 3, "iridium": 1, "lanthanum": 1, "lead": 4,
    "lithium": 1, "magnesium": 2, "manganese": 1, "niobium": 1, "phosphorus": 3, "polonium": 2, "potassium": 1,
    "protactinium": 1, "radium": 2, "rhodium": 1, "scandium": 1, "selenium": 2, "silicon": 4, "silver": 1,
    "sodium": 1, "strontium": 2, "sulfur": 2, "tantalum": 1, "technetium": 1, "tellurium": 2, "thallium": 1,
    "tin": 4, "vanadium": 1, "yttrium": 1}
METAL_CENTRES = {"chlorophyll-a": 2, "magnesium-glycinate": 2}
# Ruling 1 at the deploy: every metal and metalloid atom, bonded, bare or an ion (unpaired electrons RDKit drew as dots).
OTHER_METALS = {"bismuth-subsalicylate": 1, "stannous-fluoride": 2, "copper-ii-sulfate": 1, "sucralfate": 19}

# Main's part layers (ETL 4932164): id and atoms lit, which the remade layers must equal.
PARTS_MAIN = {
    "ghrelin": ["carboxylic-acid", "ester", "amide"],
    "cholecystokinin": ["carboxylic-acid", "amide", "guanidine"],
    "glucagon": ["carboxylic-acid", "amide", "phenol"],
    "semaglutide": ["carboxylic-acid", "amide", "phenol"],
    "tesamorelin": ["carboxylic-acid", "amide", "phenol"],
    "tirzepatide": ["carboxylic-acid", "amide", "phenol"],
    "vasoactive-intestinal-peptide": ["carboxylic-acid", "amide", "phenol"],
    "cytosine": ["ring-system"], "guanine": ["ring-system"], "chlorophyll-a": ["ester", "ketone", "ring-system"],
    # the deploy (TRUST-10B): remade with the same atoms
    "adenine": ["ring-system"], "guanosine-triphosphate": ["phosphate", "alcohol", "ether"],
    "bismuth-subsalicylate": ["ring-system"], "sucralfate": ["acetal", "ring-system"]}


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


def all_recs() -> dict:
    return {p.stem: json.loads(p.read_text()) for p in sorted(MOLECULES.glob("*.json"))}


def _layouts_script():
    spec = importlib.util.spec_from_file_location("peptide_layouts", ROOT / "scripts" / "peptide_layouts.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def review():
    rv = D.Review(RULINGS)
    recs = all_recs()
    numbers = D.check_overlaps(rv, recs)
    D.check_radicals(rv, recs)
    return rv, numbers


# ── A. check 11 ──────────────────────────────────────────────────────────────────────────────────
def test_the_thresholds_are_the_stated_ones():
    assert (D.OVERLAP_ATOM_ATOM, D.OVERLAP_ATOM_BOND, D.OVERLAP_FINDING, D.CONTACT_FINDING) == (0.40, 0.25, 30, 5)


def test_a_crossing_is_counted_and_an_accepted_one_is_not():
    m = Chem.MolFromSmiles("CC.CC")
    svg = structures.svg_for("CC.CC")
    assert D.overlap_numbers(svg, m)["crossings"] == []          # RDKit lays two ethanes apart
    # a drawn cross: two bonds through one point
    pos = {0: (0.0, 0.0), 1: (10.0, 10.0), 2: (0.0, 10.0), 3: (10.0, 0.0)}
    assert D._crosses(pos[0], pos[1], pos[2], pos[3]) and not D._crosses(pos[0], pos[2], pos[1], pos[3])


def test_on_the_snapshot_only_insulin_is_left_held_and_the_seven_overlap_nowhere(review):
    rv, numbers = review
    found = {f["slug"] for f in rv.findings if f["fact"] == "overlap"}
    assert found == set()                    # insulin is held by a ruling (ruling 3), not a daily finding
    assert [(f, s) for f, s, _ in rv.covered["hand-layout-wanted"]] == [("overlap", "insulin")]
    assert numbers["insulin"]["contact_flags"] >= D.CONTACT_FINDING
    for s in PEPTIDES:
        k = numbers[s]
        assert k["method"] == "identical" and k["instances"] == 0 and k["contact_flags"] == 0, s
        assert k["atom_atom"] >= 0.65 and k["atom_bond"] >= 0.50, s


def test_the_cobalamins_one_crossing_is_the_ruled_one(review):
    _, numbers = review
    for s in ("cyanocobalamin", "vitamin-b12", "hydroxocobalamin", "methylcobalamin"):
        assert numbers[s]["crossings"] == [] and numbers[s]["instances"] == 0, s
        m = Chem.MolFromSmiles(structures.drawn_smiles(rec(s)))
        (a, b), _ = RULINGS["crossings"][s][0]["bonds"]
        assert {m.GetAtomWithIdx(a).GetSymbol(), m.GetAtomWithIdx(b).GetSymbol()} == {"N", "Co"}, s
        assert len(D.overlap_numbers(rec(s)["structure_svg"], m)["crossings"]) == 1, s     # without the ruling


# ── A. check 12 ──────────────────────────────────────────────────────────────────────────────────
def test_no_element_or_metal_centre_is_drawn_with_radical_marks(review):
    rv, _ = review
    assert [f for f in rv.findings if f["fact"] == "radical marks"] == []
    note = next(n for n in rv.notes if n.startswith("Check 12"))
    assert note.endswith(": nitric-oxide N.")     # a real radical keeps its mark; nothing else has a dot


def test_check_12_finds_a_dotted_element():
    rv = D.Review(RULINGS)
    m = Chem.MolFromSmiles("[Ba]")
    d = structures.drawer()
    d.DrawMolecule(m)
    d.FinishDrawing()
    dotted = {**rec("barium"), "structure_svg": d.GetDrawingText()}
    D.check_radicals(rv, {"barium": dotted})
    assert [(f["slug"], f["detail"]) for f in rv.findings] == [("barium", "Ba (2)")]


# ── B. the layouts ───────────────────────────────────────────────────────────────────────────────
def test_the_seven_are_drawn_from_their_stored_layouts():
    assert set(SEED["layouts"]) == {"calcitonin", *PEPTIDES}
    for s in PEPTIDES:
        r = rec(s)
        assert r["structure_display"]["kind"] == "layout", s
        assert structures.drawn_smiles(r) == SEED["layouts"][s]["smiles"], s
        assert r["structure_svg_key"] == structures.svg_key(SEED["layouts"][s]["smiles"]), s
        assert structures.layout_problems(SEED["layouts"][s]["smiles"], r["isomeric_smiles"]) == [], s
    assert all(s not in SEED["layouts"] for s in LEFT)
    # leptin's layout (RDKit's own depictor's, `engine: rdkit`) came off before it shipped; CoordGen's carry no engine
    assert "leptin" not in SEED["layouts"]
    assert {s for s in SEED["layouts"] if SEED["layouts"][s].get("engine")} == set()
    assert all("engine" not in rec(s)["structure_display"] for s in ("calcitonin", *PEPTIDES))


def test_a_layout_engine_other_than_rdkit_stops_the_build(monkeypatch):
    bad = {"ghrelin": {**SEED["layouts"]["ghrelin"], "engine": "coordgen"}}
    monkeypatch.setattr(assemble, "_layouts_seed", lambda: bad)
    with pytest.raises(SystemExit):
        assemble.layout_for("ghrelin", rec("ghrelin")["isomeric_smiles"])
    ok = {"ghrelin": {**SEED["layouts"]["ghrelin"], "engine": "rdkit"}}
    monkeypatch.setattr(assemble, "_layouts_seed", lambda: ok)
    assert assemble.layout_for("ghrelin", rec("ghrelin")["isomeric_smiles"])["engine"] == "rdkit"


def test_each_layout_keeps_the_records_stereo_centre_by_centre():
    P = _layouts_script()
    for s in PEPTIDES:
        assert P.stereo_problems(SEED["layouts"][s]["smiles"], rec(s)["isomeric_smiles"]) == [], s


def test_each_chain_reads_from_its_n_terminus_on_the_left():
    P = _layouts_script()
    for s in PEPTIDES:
        m = Chem.MolFromSmiles(SEED["layouts"][s]["smiles"])
        chain = P.chains(m)[0]
        _, d = structures.draw(Chem.Mol(m))
        xs = [d.GetDrawCoords(i).x for i in range(m.GetNumAtoms())]
        n = d.GetDrawCoords(chain[0][0]).x
        assert n < (min(xs) + max(xs)) / 2, s


def test_the_part_layers_light_the_atoms_main_lit():
    for s, ids in PARTS_MAIN.items():
        parts = rec(s)["structure_parts"]["parts"]
        assert [p["id"] for p in parts] == ids, s
        assert parts and all(p["atoms"] and p["layer"] for p in parts), s


def test_the_layout_and_tautomer_lines_are_plain():
    for kind in ("layouts", "tautomers"):
        for s, e in SEED[kind].items():
            if s == "calcitonin":
                continue
            for f in ("line", "from", "basis"):
                assert "—" not in e[f] and "–" not in e[f], (s, f)
            assert claims.words_in(e["line"]) == [], s


# ── C. the radical-marks rule ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("smiles, cleared", [
    ("[Ba]", [0]), ("[Au]", [0]), ("[C]", [0]), ("[S]", [0]),
    ("[N]=O", []),                                       # nitric oxide: a real radical keeps its mark
    ("[Cu+2].[O-]S(=O)(=O)[O-]", [0]),                   # an ion (ruling 1 at the deploy: every metal atom)
    ("F[Sn]F", [1]), ("C1=CC=C2C(=C1)C(=O)O[Bi]O2.O", [9]),   # bonded metals
    ("[B](C)C", [0]),                                    # a metalloid
    ("O", []), ("CCO", []), ("C[S]", []),                # a nonmetal radical in a molecule keeps its mark
])
def test_which_atoms_the_rule_clears(smiles, cleared):
    assert structures.unmarked_atoms(Chem.MolFromSmiles(smiles)) == cleared


def test_the_display_metal_centres_are_cleared():
    for s in METAL_CENTRES:
        m = Chem.MolFromSmiles(structures.drawn_smiles(rec(s)))
        assert [m.GetAtomWithIdx(i).GetSymbol() for i in structures.unmarked_atoms(m)] == ["Mg"], s


def test_only_the_key_of_a_cleared_drawing_moves():
    for smi in ("CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "[N]=O"):
        assert structures.svg_key(smi) == structures.svg_key(smi, radical_marks=False)
    assert structures.svg_key("[Ba]") != structures.svg_key("[Ba]", radical_marks=False)


def test_the_rule_takes_the_dots_and_nothing_else():
    m = Chem.MolFromSmiles("[Ba]")
    d = structures.drawer()
    d.DrawMolecule(m)
    d.FinishDrawing()
    dotted = structures._paint(d.GetDrawingText(), m)
    clean = structures.without_marks(dotted, m)
    assert structures.radical_dots(dotted) == {0: 2} and structures.radical_dots(clean) == {}
    kept = [ln for ln in dotted.splitlines() if not structures._DOT.search(ln + "\n")]
    assert clean.splitlines() == kept
    assert structures.without_marks(clean, m) == clean              # already clear: unchanged
    with pytest.raises(ValueError):
        structures.without_marks(dotted.replace(structures._DOT.search(dotted).group(0), "", 1), m)


def test_the_53_drawings_carry_no_dots_on_their_cleared_atoms():
    recs = all_recs()
    elements = [s for s, r in recs.items() if r.get("structure_svg")
                and Chem.MolFromSmiles(structures.drawn_smiles(r)).GetNumAtoms() == 1
                and s not in ("water", "methane", "ammonia", "hydrogen-sulfide")]
    assert len(elements) == 69          # 70 until release B: fluorine is now the F2 molecule, two atoms
    every = {**ELEMENT_DOTS, **METAL_CENTRES, **OTHER_METALS}
    for s, dots in every.items():
        r = recs[s]
        sm = structures.drawn_smiles(r)
        m = Chem.MolFromSmiles(sm)
        assert sum(m.GetAtomWithIdx(i).GetNumRadicalElectrons() for i in structures.unmarked_atoms(m)) == dots, s
        assert not set(structures.radical_dots(r["structure_svg"])) & set(structures.unmarked_atoms(m)), s
        assert r["structure_svg_key"] == structures.svg_key(sm) != structures.svg_key(sm, radical_marks=False), s
    # exactly these 53 carry the rule in their key: every other drawing's key is the one main shipped
    moved = {s for s, r in recs.items() if r.get("structure_svg")
             and structures._marks_cleared(structures.drawn_smiles(r))}
    assert moved == set(every)
    # and no drawing anywhere has a dot on a metal or metalloid atom
    for s, r in recs.items():
        if r.get("structure_svg"):
            m = Chem.MolFromSmiles(structures.drawn_smiles(r))
            assert not set(structures.radical_dots(r["structure_svg"])) & set(structures.unmarked_atoms(m)), s


# ── D. tautomers ─────────────────────────────────────────────────────────────────────────────────
def test_the_tautomer_check_passes_the_two_and_stops_the_wrong():
    assert structures.tautomer_problems("NC1=NC(=O)NC=C1", "C1=C(NC(=O)N=C1)N", 1) == []
    assert structures.tautomer_problems("NC1=NC2=C(N=CN2)C(=O)N1", "C1=NC2=C(N1)C(=O)N=C(N2)N", 2) == []
    assert structures.tautomer_problems("NC1=NC(=O)NC=C1", "C1=C(NC(=O)N=C1)N", 2)        # the wrong count
    assert structures.tautomer_problems("C1=C(NC(=O)N=C1)N", "C1=C(NC(=O)N=C1)N", 1)       # the record itself
    assert structures.tautomer_problems("NC1=NC(=O)NC=C1C", "C1=C(NC(=O)N=C1)N", 1)        # another molecule
    assert structures.tautomer_problems("NC1=NC(=O)OC=C1", "C1=C(NC(=O)N=C1)N", 1)         # another skeleton


def test_a_tautomer_that_fails_stops_the_build(monkeypatch):
    bad = {"cytosine": {**SEED["tautomers"]["cytosine"], "hydrogens_moved": 2}}
    monkeypatch.setattr(assemble, "_tautomers_seed", lambda: bad)
    with pytest.raises(SystemExit):
        assemble.tautomer_for("cytosine", rec("cytosine")["isomeric_smiles"])


def test_cytosine_and_guanine_are_drawn_as_the_form_in_dna():
    assert set(SEED["tautomers"]) == {"cytosine", "guanine", "adenine", "guanosine-triphosphate"}
    for s, form in (("cytosine", "4-aminopyrimidin-2(1H)-one"), ("guanine", "2-amino-1,9-dihydro-6H-purin-6-one"),
                    ("adenine", "9H-purin-6-amine")):
        r = rec(s)
        d = r["structure_display"]
        assert d["kind"] == "tautomer" and d["form"] == form and d["has_3d"] is False, s
        assert d["line"].startswith("Drawn as the tautomer found in DNA"), s
        assert "PubChem's one-line structure writes" in d["line"], s
        assert structures.drawn_smiles(r) == SEED["tautomers"][s]["smiles"], s
        assert r["structure_svg_key"] == structures.svg_key(d["smiles"]), s
    for s in ("thymine", "uracil"):                          # checked: already the form in DNA and RNA
        assert rec(s).get("structure_display") is None, s


def test_adenine_and_gtp_are_drawn_as_the_form_in_dna_and_rna():
    # ruling 2 at the deploy: adenine 7H -> 9H; GTP's guanine N3-H -> N1-H, as guanine's own page draws it
    assert structures.tautomer_problems("NC1=NC=NC2=C1N=CN2", "C1=NC2=NC=NC(=C2N1)N", 1) == []
    g = rec("guanosine-triphosphate")
    d = g["structure_display"]
    assert d["kind"] == "tautomer" and d["has_3d"] is False and g["has_3d"] is False
    assert d["line"].startswith("Its guanine is drawn as the tautomer found in DNA and RNA, with the ring hydrogen on N1")
    m = Chem.MolFromSmiles(structures.drawn_smiles(g))
    assert m.HasSubstructMatch(Chem.MolFromSmarts("[NX3H2]c1nc2c([nX2]c[nX3]2)c(=O)[nH]1"))
    a = rec("adenine")
    assert a["has_3d"] is False and a["structure_display"]["line"].startswith("Drawn as the tautomer found in DNA and RNA")
    assert Chem.MolFromSmiles(structures.drawn_smiles(a)).HasSubstructMatch(
        Chem.MolFromSmarts("[NX3H2]c1ncnc2c1[nX2]c[nX3H]2"))
    # every other nucleoside and nucleotide shows the biological form (checked again at the deploy)
    for s in ("adenosine", "adenosine-monophosphate", "adenosine-diphosphate", "adenosine-triphosphate",
              "cyclic-adenosine-monophosphate", "s-adenosyl-methionine", "nicotinamide-adenine-dinucleotide",
              "flavin-adenine-dinucleotide", "coenzyme-a", "acetyl-coa"):
        assert Chem.MolFromSmiles(structures.drawn_smiles(rec(s))).HasSubstructMatch(
            Chem.MolFromSmarts("[NX3H2]c1ncnc2c1[nX2]c[nX3]2")), s


# ── TRUST-10B ruling 4: leptin ───────────────────────────────────────────────────────────────────
def test_leptin_has_the_no_drawing_panel_and_none_of_the_fragments_values():
    r = rec("leptin")
    assert r["cid"] == 157010069 and r["structure_svg"] is None and r["structure_parts"] is None
    assert r["structure_none"]["line"] == ("a protein, a chain of 146 amino acids folded into a compact bundle; it is too "
                                           "large to draw atom by atom.")
    for k in ("molecular_formula", "molecular_weight", "isomeric_smiles", "canonical_smiles", "inchi", "inchikey",
              "structure_display"):
        assert r.get(k) is None, k
    assert r["macromolecule"] is True and r["has_3d"] is False and r["edges"] == [] and r["hooks"] == []
    assert all(v is None for k, v in r["descriptors"].items() if k != "confidence")
    assert {c["kind"] for c in r["categories"]} <= {"bucket", "family"}      # no hub computed from the fragment
