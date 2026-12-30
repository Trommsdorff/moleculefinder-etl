"""The wrong-drawings pass (2026-11-26; Garrett's word on decisions 2 and 5 of the extended-solids review). Brief:
../EXTENDED-SOLIDS-2-PROMPT.md. Three changes, each a deliberate remake the drawing guard LISTS:

A. calcium oxide, magnesium oxide, silicon carbide and tungsten carbide get the "No single structure" panel
   (seeds/structure_none.yaml), as titanium dioxide, silicon dioxide and zinc oxide have;
B. simeticone is drawn as a repeat unit in place of PubChem's drawing (seeds/repeat_units.yaml `replaces`), as
   carboxymethyl cellulose is;
C. five metal compounds are drawn with their metal's bonds (seeds/structure_display.yaml `metal_bonds`), the record
   otherwise PubChem's. The four cobalamins were stopped and reported, not drawn (the HISTORY record says why).
"""
from __future__ import annotations

import json
import math
import re
import shutil
from pathlib import Path

import pytest
import yaml
from rdkit import Chem

from moleculefinder_etl.config import SEEDS_DIR
from moleculefinder_etl.transform import assemble, claims, drawings, structures
from moleculefinder_etl.transform import drawing_guard as DG
from tests.fixtures import built_names

SNAP = Path(__file__).resolve().parents[1] / "data" / "snapshots"
CLAIM_WORDS = re.compile(r"\b(only|first|most|leading|largest|world's|never|always)\b", re.IGNORECASE)
LATTICES = {  # slug: (PubChem's formula, PubChem's SMILES, CID, the conventional formula shown, or None)
    "calcium-oxide": ("CaO", "O=[Ca]", 14778, None),
    "magnesium-oxide": ("MgO", "O=[Mg]", 14792, None),
    "silicon-carbide": ("CSi", "[C-]#[Si+]", 9863, "SiC"),
    "tungsten-carbide": ("CW", "[C-]#[W+]", 2724274, "WC"),
}
METALS = {  # slug: (metal, PubChem CID of the record)
    "cisplatin": ("Pt", 5460033), "sodium-ferrocyanide": ("Fe", 26129), "chromium-iii-picolinate": ("Cr", 151932),
    "thimerosal": ("Hg", 5908), "chlorophyll-a": ("Mg", 12085802),
}
COBALAMINS = ("cyanocobalamin", "vitamin-b12", "hydroxocobalamin", "methylcobalamin")


def _rec(slug):
    return json.loads((SNAP / "molecules" / f"{slug}.json").read_text())


def _seed(name):
    return yaml.safe_load((SEEDS_DIR / name).read_text())


# ── A. four more panels ──────────────────────────────────────────────────────────────────────────────────────────
def test_the_four_lattices_are_drawn_with_nothing_and_keep_their_formula_unit():
    for slug, (formula, smiles, cid, shown) in LATTICES.items():
        r = _rec(slug)
        assert r["cid"] == cid and r["molecular_formula"] == formula and r["isomeric_smiles"] == smiles, slug
        assert r["structure_svg"] is None and r["structure_svg_key"] is None and r["has_3d"] is False, slug
        assert not r.get("structure_parts") and not r.get("structure_repeat_unit"), slug
        assert all(v is None for k, v in r["descriptors"].items() if k != "confidence"), slug
        assert r["structure_none"] == assemble.structure_none_for(slug, formula)
        assert r["structure_none"].get("formula") == shown, slug


def test_the_four_lines_are_the_briefs_and_keep_the_house_rules():
    want = {
        "calcium-oxide": "a crystal lattice of calcium and oxygen ions with no single molecule, each calcium among six "
                         "oxygens; its formula, CaO, gives the ratio, one calcium to each oxygen.",
        "magnesium-oxide": "a crystal lattice of magnesium and oxygen ions with no single molecule, each magnesium "
                           "among six oxygens; its formula, MgO, gives the ratio, one magnesium to each oxygen.",
        "silicon-carbide": "a network of silicon and carbon with no single molecule, each silicon bonded to four "
                           "carbons and each carbon to four silicons; its formula, SiC, gives the ratio, one silicon "
                           "to each carbon.",
        "tungsten-carbide": "a crystal lattice of tungsten and carbon with no single molecule, each carbon among six "
                            "tungstens; its formula, WC, gives the ratio, one tungsten to each carbon.",
    }
    for slug, line in want.items():
        assert _rec(slug)["structure_none"]["line"] == line
        assert not CLAIM_WORDS.search(line) and "—" not in line and "–" not in line


def test_silicon_carbide_loses_its_3d_model_of_the_false_molecule():
    assert _rec("silicon-carbide")["has_3d"] is False


def test_also_called_keeps_the_everyday_names_and_never_the_false_molecules():
    # Everyday, mineral and compositional names only. PASTED-10 (2026-12-28): the names the sources gave when the rule was
    # written are this test's own input (Wikidata's had already moved once, on 2026-12-07: "MgO" gone from magnesium oxide).
    for title, wikidata, pubchem, line in [
            ("Calcium oxide", ["caustic lime", "quicklime", "calx", "calcium monoxide"], ["Airlock"],
             ["caustic lime", "quicklime", "calx", "calcium monoxide"]),
            ("Magnesium oxide", ["magnesia", "magmitt"], ["Animag", "Anscor P"], ["magnesia", "magmitt"]),
            ("Silicon carbide", ["carbon silicide", "Carborundum", "silicon monocarbide", "SiC"], ["Betarundum"],
             ["carbon silicide", "Carborundum", "silicon monocarbide", "SiC"])]:
        formula, smiles, _, _ = LATTICES[title.lower().replace(" ", "-")]
        built = built_names(title, wikidata, pubchem, {"SMILES": smiles, "MolecularFormula": formula})
        assert built["also_called"] == line, title
    # Tungsten carbide's two "methanidylidyne" names (the WC molecule that does not exist) are in drop_names: off the
    # line, still in search.
    dropped = {"methanidylidynetungsten(1+)", "methanidylidynetungstenylium"}
    assert assemble.structure_none_dropped_names("tungsten-carbide") == dropped
    wc = built_names("Tungsten carbide", ["methanidylidynetungstenylium"], sorted(dropped),
                     props={"SMILES": "[C-]#[W+]", "MolecularFormula": "CW"})
    assert wc["display_synonyms"] == wc["wikidata_names"] == wc["also_called"] == []
    assert dropped <= set(wc["synonyms"])
    for slug in LATTICES:                                  # and on the committed snapshot, whatever the week gave
        r = _rec(slug)
        for key in ("display_synonyms", "wikidata_names", "also_called"):
            assert not dropped & {n.casefold() for n in r[key]}, (slug, key)
        assert not [n for n in r["also_called"] if "ylidyne" in n.casefold() or "ylium" in n.casefold()], slug


def test_none_of_the_four_or_simeticone_is_in_a_pair_a_door_or_a_week():
    slugs = set(LATTICES) | {"simethicone"}
    comparisons = json.loads((SNAP / "comparisons.json").read_text())
    pairs = json.loads((SNAP / "compare_drawings.json").read_text())["pairs"]
    for slug in slugs:
        assert not any(slug in (c.get("a"), c.get("b")) for c in comparisons.values()), slug
        assert not any(slug in key.split("-vs-") for key in pairs), slug
    doors = json.dumps(json.loads((SNAP / "doors.json").read_text()))
    assert not any(f'"{s}"' in doors for s in slugs)
    assert not any(w.get("slug") in slugs for w in _seed("featured.yaml")["weeks"])


# ── B. simeticone ────────────────────────────────────────────────────────────────────────────────────────────────
def test_simeticone_is_drawn_as_its_repeat_unit_in_place_of_pubchems_drawing():
    r = _rec("simethicone")
    u = r["structure_repeat_unit"]
    assert r["structure_svg"] is None and r["cid"] == 6433516 and r["macromolecule"] is True
    assert u["label"] == "Two units of the chain" and u["linkage"] == "siloxane" and u["units"] == 2
    assert u["smiles"] == "*[Si](C)(C)O[Si](C)(C)O*" and "CID 6433516" in u["replaces"]
    assert u["line"] == ("Simethicone is polydimethylsiloxane, a silicone chain of alternating silicon and oxygen with "
                         "two methyl groups on each silicon, mixed with a small share of finely divided silica.")
    # everything PubChem derived from its record's structure goes, as for carboxymethyl cellulose
    for k in ("molecular_formula", "molecular_weight", "isomeric_smiles", "canonical_smiles", "inchi", "inchikey"):
        assert r[k] is None, k
    assert r["has_3d"] is False and all(v is None for k, v in r["descriptors"].items() if k != "confidence")


def test_the_unit_is_a_fragment_of_polydimethylsiloxane():
    spec = drawings.load_repeat_seed()["simethicone"]
    mol = Chem.MolFromSmiles(spec["smiles"])
    assert len(mol.GetSubstructMatches(Chem.MolFromSmarts(spec["linkage_smarts"]))) == spec["linkages"] == 1
    # the ends closed: join the two chain ends (each * to the atom across from it), giving a ring
    rw = Chem.RWMol(mol)
    stars = [a.GetIdx() for a in rw.GetAtoms() if a.GetAtomicNum() == 0]
    ends = [rw.GetAtomWithIdx(s).GetNeighbors()[0].GetIdx() for s in stars]
    rw.AddBond(ends[0], ends[1], Chem.BondType.SINGLE)
    for s in sorted(stars, reverse=True):
        rw.RemoveAtom(s)
    ring = rw.GetMol()
    Chem.SanitizeMol(ring)
    for a in ring.GetAtoms():
        nb = sorted(n.GetSymbol() for n in a.GetNeighbors())
        if a.GetSymbol() == "Si":   # every silicon carries two methyls and two oxygens
            assert nb == ["C", "C", "O", "O"] and all(n.GetTotalNumHs() == 3 for n in a.GetNeighbors()
                                                      if n.GetSymbol() == "C")
        elif a.GetSymbol() == "O":  # silicon and oxygen alternate
            assert nb == ["Si", "Si"]
    assert Chem.MolToSmiles(ring) == Chem.MolToSmiles(Chem.MolFromSmiles("C[Si]1(C)O[Si](C)(C)O1"))
    # and it is the repeat of a longer polydimethylsiloxane chain
    chain = Chem.MolFromSmiles("C[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)C")
    assert chain.HasSubstructMatch(Chem.MolFromSmarts("[Si](C)(C)O[Si](C)(C)O"))


def test_the_silica_share_is_not_given_as_a_figure():
    # No source the licence rule allows states it (the USP monograph's 4.0 to 7.0 percent is not one).
    assert not re.search(r"\d", drawings.load_repeat_seed()["simethicone"]["line"])


# ── C. metal bonds ───────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("slug", sorted(METALS))
def test_each_metal_compound_is_drawn_from_its_checked_display_structure(slug):
    metal, cid = METALS[slug]
    r = _rec(slug)
    d = r["structure_display"]
    e = _seed("structure_display.yaml")["metal_bonds"][slug]
    assert d["kind"] == "metal_bonds" and d["metal"] == metal and d["smiles"] == e["smiles"]
    assert r["cid"] == cid and r["has_3d"] is False and d["has_3d"] is False
    assert r["structure_svg_key"] == structures.svg_key(d["smiles"]) and structures.drawn_smiles(r) == d["smiles"]
    assert structures.svg_for(d["smiles"]) == r["structure_svg"]     # drawn from it, here and now
    # the build-time proof, run again: the record's own pieces with the metal's bonds drawn in
    assert structures.metal_bonds_problems(e["smiles"], r["isomeric_smiles"], metal, e["bonded"],
                                           e.get("charges") or []) == []
    # nothing else on the record is the display structure's
    assert r["isomeric_smiles"] != d["smiles"] and "." in r["isomeric_smiles"]
    assert not CLAIM_WORDS.search(d["line"]) and "PubChem" in d["line"]


def test_the_metal_lines_are_in_the_claim_corpus():
    keys = {k for kind, k, _ in claims.corpus() if kind == "part"}
    for slug in METALS:
        assert f"display.{slug}.line" in keys


def test_a_cyanide_bonded_by_its_nitrogen_fails():
    rec = _rec("sodium-ferrocyanide")["isomeric_smiles"]
    wrong = "[C-]#N->[Fe+2](<-N#[C-])(<-N#[C-])(<-N#[C-])(<-N#[C-])<-N#[C-].[Na+].[Na+].[Na+].[Na+]"
    e = _seed("structure_display.yaml")["metal_bonds"]["sodium-ferrocyanide"]
    assert structures.metal_bonds_problems(wrong, rec, "Fe", e["bonded"], []) != []


def test_a_missing_bond_or_a_wrong_atom_fails():
    e = _seed("structure_display.yaml")["metal_bonds"]
    cis = _rec("cisplatin")["isomeric_smiles"]
    assert structures.metal_bonds_problems("[NH3]->[Pt]([Cl])[Cl].N", cis, "Pt", e["cisplatin"]["bonded"], [])
    # a chloride moved to the nitrogen: the formula holds, the pieces do not
    assert structures.metal_bonds_problems("Cl[NH2]->[Pt](<-[NH3])Cl.[H]", cis, "Pt", e["cisplatin"]["bonded"], [])
    # a charge change the entry does not list
    th = _rec("thimerosal")["isomeric_smiles"]
    assert structures.metal_bonds_problems(e["thimerosal"]["smiles"], th, "Hg", e["thimerosal"]["bonded"], [])
    # a stereocentre turned the other way
    chl = _rec("chlorophyll-a")["isomeric_smiles"]
    flipped = e["chlorophyll-a"]["smiles"].replace("[C@@H]", "[C@H]", 1)
    assert flipped != e["chlorophyll-a"]["smiles"]
    assert structures.metal_bonds_problems(flipped, chl, "Mg", e["chlorophyll-a"]["bonded"],
                                           e["chlorophyll-a"]["charges"])


def test_a_bad_entry_stops_the_build(monkeypatch):
    seed = assemble._metal_bonds_seed()
    monkeypatch.setitem(seed, "cisplatin", {**seed["cisplatin"], "charges": [{"element": "Pt", "record": 2,
                                                                               "drawn": 0}]})
    with pytest.raises(SystemExit, match="metal_bonds: cisplatin"):
        assemble.structure_display_for("cisplatin", _rec("cisplatin")["isomeric_smiles"])


def _label_centres(svg: str) -> dict[int, tuple[float, float]]:
    """Each labelled atom's position in a drawing: the centre of its label glyphs' points."""
    pts: dict[int, list[tuple[float, float]]] = {}
    for m in re.finditer(r"<path class='atom-(\d+)' d='([^']*)'", svg):
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", m.group(2))]
        pts.setdefault(int(m.group(1)), []).extend(zip(nums[0::2], nums[1::2]))
    return {i: (sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)) for i, p in pts.items()}


def test_cisplatin_is_drawn_cis_in_the_finished_picture():
    """The two chlorides on adjacent corners and the two ammonia on adjacent corners, read from the shipped SVG's own
    coordinates (opposite corners would be transplatin, a different compound)."""
    r = _rec("cisplatin")
    mol = Chem.MolFromSmiles(r["structure_display"]["smiles"])
    at = _label_centres(r["structure_svg"])
    pt = next(a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "Pt")
    cl = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "Cl"]
    n = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "N"]

    def angle(i, j):
        (px, py), (ax, ay), (bx, by) = at[pt], at[i], at[j]
        a1, a2 = math.atan2(ay - py, ax - px), math.atan2(by - py, bx - px)
        d = abs(math.degrees(a1 - a2)) % 360
        return min(d, 360 - d)

    assert 60 < angle(*cl) < 120 and 60 < angle(*n) < 120          # adjacent corners: about 90 degrees
    assert all(angle(c, x) > 60 for c in cl for x in n)
    # transplatin, drawn the same way, fails the same reading
    trans = "[NH3]->[Pt](<-[NH3])([Cl])[Cl] |(-1.061,-1.061,;0,0,;1.061,1.061,;-1.061,1.061,;1.061,-1.061,)|"
    tsvg = structures.svg_for(trans)
    at = _label_centres(tsvg)
    assert angle(*cl) > 150


def test_the_cobalamins_were_left_to_their_own_pass():
    # Not drawn in this pass; the cobalamins pass (2026-11-26, tests/test_cobalamins.py) drew them, with `top` and
    # `stereo_from`, which none of this pass's five entries uses.
    seed = _seed("structure_display.yaml")["metal_bonds"]
    for slug in METALS:
        assert "top" not in seed[slug] and "stereo_from" not in seed[slug], slug
    for slug in COBALAMINS:
        assert seed[slug]["metal"] == "Co" and _rec(slug)["structure_display"]["kind"] == "metal_bonds", slug


# ── the guard lists exactly this pass's changes ─────────────────────────────────────────────────────────────────
def test_the_guard_lists_exactly_the_passs_changes(tmp_path):
    """Against a shipped snapshot shaped as main was before this pass (each of the ten with a drawing, the five metal
    compounds with no display structure, simeticone with its PubChem SMILES and no repeat unit), the guard lists the
    four removals, simeticone's remake, the five redraws and their three part sets, and stops nothing."""
    shipped = tmp_path / "snapshots"
    shutil.copytree(SNAP / "molecules", shipped / "molecules")
    shutil.copy(SNAP / "compare_drawings.json", shipped / "compare_drawings.json")
    for slug in [*LATTICES, *METALS, "simethicone"]:
        p = shipped / "molecules" / f"{slug}.json"
        r = json.loads(p.read_text())
        r["structure_svg"], r["structure_svg_key"] = "<svg/>", "shipped-key"
        r.pop("structure_display", None)
        if r.get("structure_parts"):
            r["structure_parts"] = {**r["structure_parts"], "key": "shipped-parts-key"}
        if slug == "simethicone":
            r["isomeric_smiles"] = "CO[Si](C)(C)O[Si](C)(C)C.O=[Si]=O"
            r["structure_repeat_unit"] = None
        p.write_text(json.dumps(r))
    by_cid, pairs = DG.shipped(SNAP)
    v = DG.check([by_cid[c] for c in sorted(by_cid)], pairs, shipped, allow_seeds=False)
    assert v.stops == []
    removed = "removed, it no longer has a drawing"

    def redrawn(slug, metal):
        return (f"{slug} (structure drawing): redrawn, its display structure changed "
                f"(structure_display.yaml metal_bonds: drawn with the {metal} bonds)")

    def parts(slug, metal):
        return (f"{slug} (structure parts): remade, its display structure changed "
                f"(structure_display.yaml metal_bonds: drawn with the {metal} bonds), its drawing changed")

    want = {f"{s} (structure drawing): {removed}" for s in LATTICES}
    want |= {("simethicone (structure drawing): removed, replaced by its repeat unit (repeat_units.yaml `replaces`), "
              "a deliberate remake"), "simethicone (repeat unit): new, added in repeat_units.yaml"}
    want |= {redrawn(s, m) for s, (m, _) in METALS.items()}
    want |= {parts(s, METALS[s][0]) for s in ("thimerosal", "chlorophyll-a", "chromium-iii-picolinate")}
    assert set(v.made) == want and len(v.made) == len(want) == 14


# ── the deploy's amendments (Cowork's review, 2026-11-26) ────────────────────────────────────────────────────────
def test_ferrocyanide_is_drawn_evenly_from_its_stored_layout():
    """Iron in the middle, six Fe-C bonds 60 degrees apart, each Fe-C-N straight, read from the shipped drawing's own
    geometry (this machine draws the display SMILES to the same bytes, so RDKit's drawer states every position)."""
    r = _rec("sodium-ferrocyanide")
    mol = Chem.MolFromSmiles(r["structure_display"]["smiles"])
    assert mol.GetNumConformers() == 1                       # the layout rides in the SMILES
    svg, d = structures.draw(Chem.Mol(mol))
    assert svg == r["structure_svg"]
    pos = {i: (d.GetDrawCoords(i).x, d.GetDrawCoords(i).y) for i in range(mol.GetNumAtoms())}
    fe = next(a for a in mol.GetAtoms() if a.GetSymbol() == "Fe")
    cs = [n.GetIdx() for n in fe.GetNeighbors()]
    assert len(cs) == 6 and all(mol.GetAtomWithIdx(c).GetSymbol() == "C" for c in cs)

    def bearing(a, b):
        return math.degrees(math.atan2(pos[b][1] - pos[a][1], pos[b][0] - pos[a][0])) % 360

    angles = sorted(bearing(fe.GetIdx(), c) for c in cs)
    gaps = [(angles[(i + 1) % 6] - angles[i]) % 360 for i in range(6)]
    assert all(abs(g - 60) < 3 for g in gaps), gaps
    for c in cs:
        n = next(x.GetIdx() for x in mol.GetAtomWithIdx(c).GetNeighbors() if x.GetSymbol() == "N")
        bend = abs((bearing(fe.GetIdx(), c) - bearing(c, n) + 180) % 360 - 180)
        assert bend < 3, (c, bend)                             # Fe, C and N in a line
    # the four Na+ in a column clear of the complex: all to one side of every cyanide nitrogen
    na = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "Na"]
    xs = {round(pos[i][0]) for i in na}
    assert len(na) == 4 and len(xs) == 1
    assert min(pos[i][0] for i in na) > max(pos[a.GetIdx()][0] for a in mol.GetAtoms() if a.GetSymbol() == "N") + 20


def test_ferrocyanide_says_whose_charge_the_4_minus_is():
    line = _rec("sodium-ferrocyanide")["structure_display"]["line"]
    assert line.endswith("The 4- written on the iron is the charge of the whole complex ion; the iron itself is "
                         "iron(II).")
    assert not CLAIM_WORDS.search(line) and "—" not in line and "–" not in line


def test_simeticones_line_drops_the_reference_standard_label():
    # PASTED-10 (2026-12-28): PubChem's names of 2026-11-26 are this test's own input. The live lists moved on 2026-12-28
    # ("Aligest Plus" came, and the USP label fell out of the twelve names kept), which stopped that refresh.
    r = built_names("Simeticone", pubchem=["Simethicon - USP CRS", "Mylanta Gas Relief", "Mylicon Infant's Drops",
                                          "Sentry Simethicone", "Simethicone"], slug="simethicone")
    assert r["display_synonyms"] == r["also_called"] == ["Mylanta Gas Relief", "Mylicon Infant's Drops", "Sentry Simethicone"]
    assert "Simethicon - USP CRS" in r["synonyms"]            # the search keeps it
    # and on the committed snapshot: no reference-standard or pharmacopoeia label on the printed line
    label = re.compile(r"\b(usp|crs|bp|ep|nf|reference standard)\b", re.IGNORECASE)
    assert not [n for n in _rec("simethicone")["also_called"] if label.search(n)]


def test_tungsten_carbides_alloy_sentence_left_with_the_freeze():
    # Cowork's amendment 3 waited for the freeze to end: release A (2026-12-13) gives the line its words, a compound,
    # not an alloy ("The alloy of drill bits" was held as the frozen meta description).
    r = _rec("tungsten-carbide")
    assert r["description"].startswith("The hard compound in drill bits, milling cutters and scratch-resistant watch cases.")
    assert r["description"] == r["why_it_matters"]["text"] and "alloy" not in r["description"]
