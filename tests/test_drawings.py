"""Phase 5A (2026-11-12): the drawing engine's proofs, over every shipped drawing.

transform/svg_geometry.py reads where each atom sits in a shipped drawing; transform/drawings.py
builds the parts, the aligned pairs and the repeat units on top. What these tests hold:

- every shipped drawing with a bond has proven atom positions, except four named ones;
- read from the SVG alone, the positions agree with RDKit's own wherever this machine redraws the
  shipped drawing byte for byte (the only place the truth can be had independently);
- with its highlight layer removed, every part drawing is the shipped drawing, path for path, and
  each dot sits where the shipped drawing's own lines put its atom;
- every aligned pair puts its common-core atoms on the same pixels in both drawings, read back
  from the two SVGs' bytes;
- no output carries black, and every colour is a band colour or the one amber;
- a run whose keys are current never reads, lays out or draws anything (the two-machine proof:
  the Linux weekly run carries every output untouched), and a palette change repaints;
- no shipped drawing has moved except with its own key (the manifest taken before phase 5A);
- starch's repeat unit is alpha-1,4 and cellulose's beta-1,4, and nothing else differs.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from pathlib import Path

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem

from moleculefinder_etl.transform import drawings as D
from moleculefinder_etl.transform import structures as S
from moleculefinder_etl.transform import svg_geometry as G

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "data" / "snapshots"
MANIFEST = Path(__file__).parent / "fixtures" / "shipped-drawings-2026-11-12.json"

# Bonded drawings with no proven positions on this machine: not reproduced by this RDKit, and the
# reading's own proof does not close (anchors off by 7.5 to 9 px, or a glyph count that differs).
# They keep their shipped drawing and carry no highlight. A new one here fails this test on purpose.
UNPROVEN = {"aldosterone", "insulin"}          # inulin left 2026-11-27, chitosan 2026-12-20 (brief PASTED-1): repeat units


def _records() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((SNAP / "molecules").glob("*.json"))]


@pytest.fixture(scope="module")
def records():
    return _records()


@pytest.fixture(scope="module")
def by_slug(records):
    return {r["slug"]: r for r in records}


@pytest.fixture(scope="module")
def pairs():
    return json.loads((SNAP / "compare_drawings.json").read_text())


@pytest.fixture(scope="module")
def sweep(records):
    """One pass over every shipped drawing: the proven reading (or the failure), and, where this
    machine draws the SMILES exactly as shipped, the reading from the SVG alone against RDKit."""
    out = {}
    for r in records:
        svg, smi = r.get("structure_svg"), S.drawn_smiles(r)
        if not svg:
            continue
        mol = Chem.MolFromSmiles(smi)
        row = {"bonded": mol.GetNumBonds() > 0}
        try:
            row["reading"] = G.read_positions(svg, mol)
        except G.UnreadableDrawing:
            row["reading"] = None
        fresh, d = S.draw(Chem.Mol(mol))
        if fresh == svg and row["bonded"]:
            try:
                alone = G.read_positions(svg, mol, use_identical=False)
            except G.UnreadableDrawing:
                row["alone_failed"] = True
            else:
                iso = {a.GetIdx() for a in mol.GetAtoms() if a.GetDegree() == 0}
                row["error"] = max(math.dist(alone.pos[i], (d.GetDrawCoords(i).x, d.GetDrawCoords(i).y))
                                   for i in alone.pos if i not in iso)
        out[r["slug"]] = row
    return out


# ── Positions ────────────────────────────────────────────────────────────────────────────────
def test_every_bonded_drawing_has_proven_positions_but_four(sweep):
    unproven = {s for s, row in sweep.items() if row["bonded"] and row["reading"] is None}
    assert unproven == UNPROVEN
    assert len(sweep) == 881          # brief PASTED-1 (2026-12-20): -3 (amylose, amylopectin, chitosan: repeat units);
    # before it 884: release A (2026-12-13): -3 (amobarbital, secobarbital, oxymetholone removed);
    # before it 887: TRUST-10B (2026-12-01): -1 (leptin, the no-structure panel, ruling 4);
                                      # the drawing findings' deploy (2026-11-27): -1 (shellac, the no-structure panel);
                                      # drawing findings (2026-11-27): -7 (six polymers and ABS, their repeat units);
                                      # phase 3B: +6 new drawings, -1 (carboxymethyl cellulose, now its repeat unit);
                                      # 2026-12-care: +2 (octinoxate, oxybenzone; titanium dioxide has none);
                                      # extended solids (2026-11-26): -2 (silicon dioxide, zinc oxide: lattices);
                                      # wrong drawings (2026-11-26): -5 (four lattices; simeticone, its repeat unit)
    methods = {}
    for row in sweep.values():
        if row["reading"]:
            methods[row["reading"].method] = methods.get(row["reading"].method, 0) + 1
    # every proof within its tolerance
    assert all(row["reading"].difference <= G.REDRAW_TOLERANCE
               for row in sweep.values() if row["reading"])
    assert sum(methods.values()) >= 878          # 880 until brief PASTED-1 (2026-12-20): amylose and amylopectin, repeat units


# Drawings this machine reproduces byte for byte (so proven that way) whose reading from the SVG
# alone does not prove itself: inorganic centres drawn with long or crossing bonds (cisplatin,
# permanganate, the siloxane of simeticone, sucralfate's aluminium) and liraglutide's close-contact layout.
# Wherever the reading does prove itself, it is right (the test below). Silicon dioxide left the set with its
# drawing (the extended-solids pass, 2026-11-26: a network solid, drawn with nothing). The wrong-drawings pass
# (2026-11-26): simeticone left (drawn as its repeat unit); chlorophyll a and chromium(III) picolinate joined, drawn
# with their metal's bonds (dative arrows, long bonds to the metal), proven like cisplatin by being byte-identical.
# The deploy's amendment (2026-11-26): sodium ferrocyanide joined, its layout now stored in the SMILES (six straight
# cyanides 60 degrees apart).
READ_ALONE_FAILS = {"chlorophyll-a", "chromium-iii-picolinate", "cisplatin", "liraglutide", "potassium-permanganate",
                    "sodium-ferrocyanide", "sucralfate",
                    "magnesium-glycinate",     # 2026-11-27: drawn with its metal's bonds, as chromium picolinate
                    "dimenhydrinate",          # 2026-11-30: drawn as its ions (structure_display.yaml salts); its charge
                                               # labels are proven like cisplatin's bonds, by being byte-identical
                    "calcitonin",              # 2026-11-30 (TRUST-8C): drawn from a stored layout (structure_display
                                               # layouts), proven like cisplatin's, by being byte-identical
                    # 2026-12-01 (TRUST-10): seven of the eight peptides drawn from stored layouts, the same proof
                    # (leptin's reading alone succeeded; its drawing left at the deploy, TRUST-10B ruling 4)
                    "cholecystokinin", "ghrelin", "glucagon", "semaglutide", "tesamorelin", "tirzepatide",
                    "vasoactive-intestinal-peptide"}


def test_the_reading_alone_agrees_with_rdkit_wherever_the_truth_is_known(sweep):
    assert {s for s, row in sweep.items() if row.get("alone_failed")} == READ_ALONE_FAILS
    errors = {s: row["error"] for s, row in sweep.items() if "error" in row}
    assert len(errors) >= 390               # 397 on 2026-11-12 (rdkit 2026.09.1, this Mac)
    worst = max(errors.items(), key=lambda kv: kv[1])
    assert worst[1] <= 0.25, worst          # 0.15 px on 2026-11-12


def test_a_lone_ion_is_never_lit_and_a_saltless_reading_needs_no_bond():
    mol = Chem.MolFromSmiles("[Na+].[Cl-]")
    assert D.find_parts(mol, "x", D.load_parts_seed()) == []


# ── Parts ────────────────────────────────────────────────────────────────────────────────────
def _terminal_double_mids(svg: str, mol) -> dict[int, tuple[float, float]]:
    lines: dict[tuple[int, int], list[tuple[float, ...]]] = {}
    for i, j, x1, y1, x2, y2 in re.findall(
            r"class='bond-\d+ atom-(\d+) atom-(\d+)' d='M (-?[\d.]+),(-?[\d.]+) L (-?[\d.]+),(-?[\d.]+)'", svg):
        lines.setdefault((int(i), int(j)), []).append(tuple(map(float, (x1, y1, x2, y2))))
    out = {}
    for (i, j), ls in lines.items():
        if len(ls) != 2:
            continue
        for atom, k in ((i, 0), (j, 2)):
            at = mol.GetAtomWithIdx(atom)
            if at.GetDegree() == 1 and at.GetSymbol() == "C" and f"class='atom-{atom}'" not in svg:
                out[atom] = ((ls[0][k] + ls[1][k]) / 2, (ls[0][k + 1] + ls[1][k + 1]) / 2)
    return out


def _dots(layer_svg: str) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in re.findall(r"M(-?[\d.]+),(-?[\d.]+)h0", layer_svg)]


def test_every_part_layer_removed_gives_the_shipped_drawing_path_for_path(records):
    seen = 0
    for r in records:
        sp = r.get("structure_parts")
        if not sp:
            continue
        shipped = G.parse_svg(r["structure_svg"])
        for p in sp["parts"]:
            composed = D.compose(r["structure_svg"], p["layer"])
            assert D.strip(composed, p["layer"]) == r["structure_svg"]
            paths = G.parse_svg(composed)
            assert len(paths) == len(shipped) + 1 and paths[0].cls == "mf-part"
            assert [(x.cls, x.d, x.style) for x in paths[1:]] == [(x.cls, x.d, x.style) for x in shipped]
            seen += 1
    assert seen > 1500


def test_every_dot_sits_where_the_shipped_lines_put_its_atom(records):
    """Independent of the redraw: an unlabelled atom is the point its bond lines meet in the
    shipped SVG itself; every part dot on such an atom must be on it."""
    checked = 0
    for r in records:
        sp = r.get("structure_parts")
        if not sp or not sp["parts"]:
            continue
        mol = Chem.MolFromSmiles(S.drawn_smiles(r))
        exact = G.exact_points(r["structure_svg"], G.drawing_mol(mol, r["structure_svg"]))
        # Phase 5B: a chain-end atom on a double bond (limonene's =CH2) is drawn as two parallel
        # lines either side of the bond's axis; exact_points takes one line's end, the atom sits
        # midway between the two (RDKit's own coordinates agree to 0.02 px). Hold the dot to that.
        exact.update(_terminal_double_mids(r["structure_svg"], mol))
        for p in sp["parts"]:
            for a, (x, y) in zip(p["atoms"], _dots(p["layer"])):
                if a in exact:
                    assert math.dist((x, y), exact[a]) <= 0.5, (r["slug"], p["id"], a)
                    checked += 1
    assert checked > 5000


def test_caffeine_has_its_three_curated_parts(by_slug):
    caf = by_slug["caffeine"]
    parts = {p["id"]: p for p in caf["structure_parts"]["parts"]}
    assert list(parts) == ["xanthine-core", "methyl-groups", "carbonyl-oxygens"]
    mol = Chem.MolFromSmiles(caf["isomeric_smiles"])
    sym = lambda ids: sorted(mol.GetAtomWithIdx(i).GetSymbol() for i in ids)
    assert sym(parts["xanthine-core"]["atoms"]) == ["C"] * 5 + ["N"] * 4
    assert sym(parts["methyl-groups"]["atoms"]) == ["C"] * 3
    assert len(parts["methyl-groups"]["bonds"]) == 3
    assert sym(parts["carbonyl-oxygens"]["atoms"]) == ["O", "O"]
    assert parts["xanthine-core"]["label"] == "The xanthine core"
    assert all(p["confidence"] == "from_source" and p["sentence"] and p["layer"] for p in parts.values())


def test_a_curated_part_that_no_longer_matches_stops_the_build():
    seed = copy.deepcopy(D.load_parts_seed())
    seed["molecules"]["caffeine"]["parts"][1]["expect"] = {"matches": 4}
    with pytest.raises(D.DrawingSeedError, match="methyl-groups"):
        D.find_parts(Chem.MolFromSmiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C"), "caffeine", seed)


def test_default_parts_are_capped_and_never_the_whole_molecule(records):
    for r in records:
        sp = r.get("structure_parts")
        if not sp or not sp["parts"]:
            continue
        assert len(sp["parts"]) <= 3
        mol = Chem.MolFromSmiles(S.drawn_smiles(r))
        heavy = {a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum() > 1 and a.GetDegree() > 0}
        for p in sp["parts"]:
            assert not set(p["atoms"]) >= heavy or p["confidence"] == "from_source", (r["slug"], p["id"])


def test_an_unproven_drawing_is_recorded_so_no_machine_tries_again(by_slug):
    for slug in UNPROVEN:
        sp = by_slug[slug]["structure_parts"]
        assert sp["parts"] == [] and sp["unread"] and sp["key"]


# ── Pairs ────────────────────────────────────────────────────────────────────────────────────
def _glyphs(svg: str, n: int) -> dict[int, list[tuple[float, float]]]:
    out: dict[int, list[tuple[float, float]]] = {}
    for p in G.parse_svg(svg):
        if p.cls and p.cls.startswith("atom-") and "Q" in p.commands:
            i = int(p.cls.split()[0][5:])
            if i < n:
                out.setdefault(i, []).extend(pt for sp in p.subpaths for pt in sp)
    return out


def test_every_aligned_pair_puts_the_core_on_the_same_pixels(by_slug, pairs):
    """Read back from the two drawings' own bytes, with no estimate: a skeleton carbon is where its
    lines meet in each SVG; a heteroatom's label is the same glyphs at the same place."""
    n_pairs = checked = core_total = 0
    for slug, p in pairs["pairs"].items():
        if p["mode"] != "aligned":
            continue
        a, b = by_slug[p["a"]], by_slug[p["b"]]
        ma, mb = Chem.MolFromSmiles(S.drawn_smiles(a)), Chem.MolFromSmiles(S.drawn_smiles(b))
        ea = G.exact_points(a["structure_svg"], G.drawing_mol(ma, a["structure_svg"]))
        eb = G.exact_points(p["b_svg"], G.drawing_mol(mb, p["b_svg"]))
        ga, gb = _glyphs(a["structure_svg"], ma.GetNumAtoms()), _glyphs(p["b_svg"], mb.GetNumAtoms())
        for i, j in p["core_map"]:
            core_total += 1
            if i in ea and j in eb:
                assert math.dist(ea[i], eb[j]) <= D.ALIGN_TOLERANCE_PX, (slug, i, j)
                checked += 1
            elif i in ga and j in gb and len(ga[i]) == len(gb[j]):
                assert max(math.dist(u, v) for u, v in zip(ga[i], gb[j])) <= D.ALIGN_TOLERANCE_PX, (slug, i, j)
                checked += 1
        n_pairs += 1
    assert n_pairs == 74   # phase 5A's 75, less isotretinoin vs tretinoin, now its shipped drawings (5B)
    assert checked >= 0.9 * core_total, (checked, core_total)


def test_caffeine_and_theobromine_one_methyl_apart(by_slug, pairs):
    p = pairs["pairs"]["caffeine-vs-theobromine"]
    assert (p["mode"], p["highlight"], p["core"], p["caption"]) == ("aligned", True, 13, "One methyl group apart.")
    caf = Chem.MolFromSmiles(by_slug["caffeine"]["isomeric_smiles"])
    theo = Chem.MolFromSmiles(by_slug["theobromine"]["isomeric_smiles"])
    assert sorted(caf.GetAtomWithIdx(i).GetSymbol() for i in p["a_atoms"]) == ["C", "N"]
    assert [theo.GetAtomWithIdx(j).GetSymbol() for j in p["b_atoms"]] == ["N"]
    assert theo.GetAtomWithIdx(p["b_atoms"][0]).GetTotalNumHs() == 1
    core = dict(map(tuple, p["core_map"]))
    assert all(caf.GetAtomWithIdx(i).IsInRing() == theo.GetAtomWithIdx(j).IsInRing() for i, j in core.items())
    assert sum(caf.GetAtomWithIdx(i).IsInRing() for i in core) == 9   # both ring systems, superimposed
    assert p["frame"] is None


def test_the_pair_counts(pairs):
    modes = {}
    for p in pairs["pairs"].values():
        k = p["mode"] + ("+highlight" if p["highlight"] else "")
        modes[k] = modes.get(k, 0) + 1
    assert len(pairs["pairs"]) == 147
    # phase 5A: 24 highlighted, 51 aligned; phase 5B adds the seven three-dimensional marks, one of
    # them (isotretinoin vs tretinoin) on the two shipped drawings
    # phase 3A (2026-11-14): allulose and fructose drawn as their rings; erythritol vs allulose goes from
    # aligned+highlight to shipped (a ring shares 2 atoms with a 4-carbon chain), sucrose vs fructose from
    # shipped to aligned (fructose's ring is sucrose's own fructose unit)
    assert modes == {"aligned+highlight": 29, "aligned": 45, "shipped": 72, "shipped+highlight": 1}
    assert sum(1 for p in pairs["pairs"].values() if p.get("stereo")) == 7


def test_a_caption_needs_a_highlighted_pair(records):
    comps = json.loads((SNAP / "comparisons.json").read_text())
    one = {"ethanol-vs-methanol": comps["ethanol-vs-methanol"]}
    with pytest.raises(D.DrawingSeedError, match="caption"):
        D.compile_compare_drawings(records, one, seed={"captions": {"ethanol-vs-methanol": "One carbon apart."}})


# ── Repeat units ─────────────────────────────────────────────────────────────────────────────
def _glucosyl_units(by_slug):
    """The alpha-glucosyl unit, cut from the catalog's own maltose (PubChem's 4-O-alpha-D-
    glucopyranosyl-D-glucose) with the next ring's carbon as any atom, as a chiral pattern; and
    its inverse at the anomeric carbon, the beta unit. A CIP label cannot be the test: a `*` end
    and the neighbouring ring both move the priorities."""
    m = Chem.MolFromSmiles(by_slug["maltose"]["isomeric_smiles"])
    acetal = [a for a in m.GetAtoms() if a.GetSymbol() == "C" and a.IsInRing()
              and sum(n.GetSymbol() == "O" for n in a.GetNeighbors()) == 2]
    link = next(a for a in acetal if all(n.GetDegree() == 2 for n in a.GetNeighbors()
                                     if n.GetSymbol() == "O"))
    ring = next(set(r) for r in m.GetRingInfo().AtomRings() if link.GetIdx() in r)
    other = next(set(r) for r in m.GetRingInfo().AtomRings() if link.GetIdx() not in r)
    o1 = next(n for n in link.GetNeighbors() if n.GetIdx() not in ring)
    c4 = next(n for n in o1.GetNeighbors() if n.GetIdx() != link.GetIdx())
    unit = set(ring) | {o1.GetIdx(), c4.GetIdx()}
    for i in list(ring):
        for n in m.GetAtomWithIdx(i).GetNeighbors():
            if n.GetIdx() not in other:
                unit.add(n.GetIdx())
                unit |= {x.GetIdx() for x in n.GetNeighbors() if x.GetSymbol() == "O"}
    rw = Chem.RWMol(m)
    rw.GetAtomWithIdx(c4.GetIdx()).SetAtomicNum(0)          # the next ring's carbon: any atom
    rw.GetAtomWithIdx(c4.GetIdx()).SetNoImplicit(True)
    rw.GetAtomWithIdx(c4.GetIdx()).SetNumExplicitHs(0)
    alpha = Chem.MolFragmentToSmiles(rw, atomsToUse=sorted(unit), isomericSmiles=True)
    inv = Chem.RWMol(Chem.MolFromSmiles(alpha))
    next(a for a in inv.GetAtoms() if a.GetSymbol() == "C" and a.IsInRing()
     and sum(n.GetSymbol() == "O" for n in a.GetNeighbors()) == 2).InvertChirality()
    return Chem.MolFromSmarts(alpha), Chem.MolFromSmarts(Chem.MolToSmiles(inv))


def _count(smiles, q):
    return len(Chem.MolFromSmiles(smiles).GetSubstructMatches(q, useChirality=True))


def test_starch_is_alpha_and_cellulose_beta_and_nothing_else_differs(by_slug):
    alpha, beta = _glucosyl_units(by_slug)
    st, ce = (by_slug[s]["structure_repeat_unit"] for s in ("starch", "cellulose"))
    assert (_count(st["smiles"], alpha), _count(st["smiles"], beta)) == (2, 0)
    assert (_count(ce["smiles"], alpha), _count(ce["smiles"], beta)) == (0, 2)
    assert (st["linkage"], ce["linkage"]) == ("alpha-1,4", "beta-1,4")
    # amylose is drawn as exactly starch's unit (brief PASTED-1, 2026-12-20; its PubChem model, alpha-1,4 with methyl
    # ends, agreed with the pattern before it was replaced): the pattern matches it twice
    assert by_slug["amylose"]["structure_repeat_unit"]["smiles"] == st["smiles"]
    assert _count(by_slug["amylose"]["structure_repeat_unit"]["smiles"], alpha) == 2
    flat = [Chem.MolToSmiles(Chem.MolFromSmiles(u["smiles"]), isomericSmiles=False) for u in (st, ce)]
    assert flat[0] == flat[1]
    for u in (st, ce):
        assert u["label"] == "Two units of the chain" and u["units"] == 2
        mol = Chem.MolFromSmiles(u["smiles"])
        assert sorted(mol.GetAtomWithIdx(i).GetSymbol() for i in u["linkage_atoms"]) == ["C", "C", "O"]
        assert u["layer"].startswith("<path class='mf-linkage'")
    assert not by_slug["starch"].get("structure_svg") and not by_slug["cellulose"].get("structure_svg")
    # one layout: every skeleton atom on the same pixel, so side by side only the linkage differs
    ex = [G.exact_points(u["svg"], G.drawing_mol(Chem.MolFromSmiles(u["smiles"]), u["svg"])) for u in (st, ce)]
    assert len(ex[0].keys() & ex[1].keys()) >= 10
    assert all(math.dist(ex[0][i], ex[1][i]) <= 0.1 for i in ex[0].keys() & ex[1].keys())


def test_the_starch_unit_is_the_catalogs_own_maltose(by_slug):
    """Starch's fragment with hydrogen for `*` is maltose, stereo included (its reducing end set)."""
    st = by_slug["starch"]["structure_repeat_unit"]["smiles"]
    mine = Chem.MolFromSmiles(st.replace("*", "[H]"))
    maltose = Chem.MolFromSmiles(by_slug["maltose"]["isomeric_smiles"])
    assert mine.HasSubstructMatch(maltose, useChirality=True)


# ── Colours ──────────────────────────────────────────────────────────────────────────────────
ALLOWED = {h.upper() for h in S.CPK_HEX.values()} | {S.FALLBACK_HEX.upper(), D.AMBER.upper()}


def _colours(svg: str) -> set[str]:
    return {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", svg)}


def test_no_black_and_only_band_colours_plus_the_amber(records, pairs):
    outputs = []
    for r in records:
        outputs += [p["layer"] for p in (r.get("structure_parts") or {}).get("parts") or []]
        u = r.get("structure_repeat_unit")
        if u:                    # a separate-units unit (ABS, 2026-11-27) has no amber layer
            outputs += [u["svg"]] + ([u["layer"]] if u.get("layer") else [])
    for p in pairs["pairs"].values():
        outputs += [x for x in (p.get("b_svg"), p.get("a_layer"), p.get("b_layer")) if x]
    assert len(outputs) > 1500
    for out in outputs:
        found = _colours(out)
        assert "#000000" not in found and found <= ALLOWED, found - ALLOWED
        assert all(S.in_band(h) for h in found - {D.AMBER.upper()})


# ── Keys, carry-forward, repaint: the two-machine proof ──────────────────────────────────────
def test_a_run_with_current_keys_never_reads_lays_out_or_draws(records, pairs, monkeypatch):
    """What Monday's Linux run does: every key current, so every output carried byte for byte and
    no platform-dependent call made (no reading, no layout, no drawing, no common-core search)."""
    def boom(*a, **k):
        raise AssertionError("a carried output was made again")
    monkeypatch.setattr(G, "read_positions", boom)
    monkeypatch.setattr(S, "draw", boom)
    monkeypatch.setattr(D, "_core", boom)
    monkeypatch.setattr(D, "draw_repeat_unit", boom)
    import rdkit.Chem.rdDepictor as dep
    monkeypatch.setattr(dep, "Compute2DCoords", boom)
    D._READINGS.clear()
    prior = {r["cid"]: r for r in records}
    fresh = [{k: v for k, v in r.items() if k not in ("structure_parts", "structure_repeat_unit")}
             for r in records]
    D.attach_structure_parts(fresh, prior)
    D.attach_repeat_units(fresh, prior)
    for a, b in zip(fresh, records):
        assert a.get("structure_parts") == b.get("structure_parts"), a["slug"]
        assert a.get("structure_repeat_unit") == b.get("structure_repeat_unit"), a["slug"]
    comps = json.loads((SNAP / "comparisons.json").read_text())
    again = D.compile_compare_drawings(records, comps, prior=pairs)
    assert json.dumps(again, ensure_ascii=False) == json.dumps(pairs, ensure_ascii=False)


def test_a_palette_change_repaints_the_new_drawings_and_moves_nothing(records, pairs, by_slug):
    """sodium bicarbonate vs sodium carbonate draws sodium; pretend it was drawn in trust run 6's
    palette (Jmol's untuned Na, recipe 2026-10-25.1): the carry repaints it, coordinates untouched."""
    slug = "sodium-bicarbonate-vs-sodium-carbonate"
    old = copy.deepcopy(pairs)
    entry = old["pairs"][slug]
    now = S.CPK_HEX[11].upper()
    assert now in entry["b_svg"]
    entry["b_svg"] = entry["b_svg"].replace(now, "#AB5CF2")
    entry["palette"] = "2026-10-25.1"
    comps = json.loads((SNAP / "comparisons.json").read_text())
    again = D.compile_compare_drawings(records, {slug: comps[slug]}, prior=old)
    assert again["pairs"][slug] == pairs["pairs"][slug]


def test_a_layer_rests_on_the_drawing_geometry_not_its_colours(by_slug):
    caf = by_slug["caffeine"]
    repainted = caf["structure_svg"].replace(S.CPK_HEX[8].upper(), "#123456")
    assert D.geometry_sha(repainted) == D.geometry_sha(caf["structure_svg"])
    moved = caf["structure_svg"].replace("363.7,207.0", "363.8,207.0")
    assert D.geometry_sha(moved) != D.geometry_sha(caf["structure_svg"])


def test_no_shipped_drawing_moved_without_its_own_key(records):
    """The manifest of every structure_svg as shipped before phase 5A (key, sha256). A drawing may
    change only when its key does (a new recipe or a new SMILES), never as a side effect."""
    manifest = json.loads(MANIFEST.read_text())
    for r in records:
        if r["slug"] in manifest and r.get("structure_svg"):
            key, sha = manifest[r["slug"]]
            if r["structure_svg_key"] == key:
                assert hashlib.sha256(r["structure_svg"].encode()).hexdigest() == sha, r["slug"]


def test_making_from_scratch_is_deterministic(records):
    """The recipes, run twice from nothing on one machine, give the same bytes (the pinned build's
    own check, twice byte-identical, rests on this)."""
    sample = [r for r in records if r["slug"] in {"caffeine", "aspirin", "testosterone", "glucose"}]
    outs = []
    for _ in range(2):
        D._READINGS.clear()
        fresh = [{k: v for k, v in r.items() if k != "structure_parts"} for r in sample]
        D.attach_structure_parts(fresh, {})
        outs.append(json.dumps([r["structure_parts"] for r in fresh]))
    assert outs[0] == outs[1]
    assert json.loads(outs[0]) == [r["structure_parts"] for r in sample]


# ── Phase 5B (2026-11-12): the text, the corrected rules, the captions, the 3D marks ──────────
STOPS = {  # doors.json: each stop's molecule, and the paired molecules of the two-molecule stops
    "caffeine", "adenosine", "theobromine", "acetaminophen", "ibuprofen", "dextromethorphan",
    "doxylamine", "menthol", "camphor", "ethanol", "maltol", "furaneol", "sucrose", "aspartame",
    "sucralose", "stevioside", "xylitol", "erythritol", "sodium-bicarbonate", "sodium-carbonate",
    "ascorbic-acid", "citric-acid", "limonene"}
# One or two atoms, or ions that are never lit; or no single structure (starch and cellulose
# show their repeat unit). They carry no parts on purpose.
STOPS_WITHOUT_PARTS = {"ammonia", "hydrogen-peroxide", "sodium-hypochlorite", "sodium-hydroxide",
                       "starch", "cellulose", "gluten"}


def _parts(r):
    return (r.get("structure_parts") or {}).get("parts") or []


def test_every_part_shown_has_a_label_a_sentence_and_its_basis(records):
    shown = 0
    for r in records:
        for p in _parts(r):
            assert p["label"] and p["sentence"] and p["from"], (r["slug"], p["id"])
            shown += 1
    assert shown > 1500
    seed = D.load_parts_seed()
    assert all(s["label"] and s["sentence"] and s["from"] for s in seed["defaults"])


def test_the_drawing_text_keeps_the_house_rules():
    assert D.text_problems() == []
    bad = [("default.x.sentence", "It is safe \u2014 and every molecule in it."),
           ("caption.a-vs-b", "No full stop")]
    assert len(D.text_problems(bad)) == 5   # dash, advice, completeness; length, full stop


def test_every_door_stop_molecule_has_curated_parts(by_slug):
    doors = json.loads((SNAP / "doors.json").read_text())["doors"]
    leads = {(s["molecule"] or {}).get("slug") if isinstance(s["molecule"], dict) else s["molecule"]
             for d in doors for s in d["stops"] if s.get("molecule")}
    assert leads <= STOPS | STOPS_WITHOUT_PARTS
    for slug in STOPS:
        parts = _parts(by_slug[slug])
        assert parts and all(p["confidence"] == "from_source" for p in parts), slug
    for slug in STOPS_WITHOUT_PARTS:
        assert not _parts(by_slug[slug]), slug


def _ids(by_slug, slug):
    return [p["id"] for p in _parts(by_slug[slug])]


def test_the_rules_the_contact_sheet_read_wrongly(by_slug, records):
    # scopolamine's three-membered ring reads as an epoxide, never an ether. Since Garrett's ruling of
    # 2026-11-14 the epoxide ranks above both amine rules, so it is one of scopolamine's three parts
    # again (ester, epoxide, tertiary amine); the uncapped reading below still proves epoxide, not ether.
    assert "ether" not in _ids(by_slug, "scopolamine")
    assert _ids(by_slug, "scopolamine") == ["ester", "epoxide", "tertiary-amine"]
    uncapped = {**D.load_parts_seed(), "max_parts": 99}
    scop = [p["id"] for p in D.find_parts(
        Chem.MolFromSmiles(by_slug["scopolamine"]["isomeric_smiles"]), "scopolamine", uncapped)]
    assert "epoxide" in scop and "ether" not in scop
    for s in ("pentobarbital", "phenobarbital"):          # amobarbital left the catalog (release A, 2026-12-13)
        assert _ids(by_slug, s)[0] == "barbiturate-ring" and "amide" not in _ids(by_slug, s)
    assert "carbamate" in _ids(by_slug, "meprobamate") and "ester" not in _ids(by_slug, "meprobamate")
    assert "sulfonamide" in _ids(by_slug, "celecoxib") and "amine" not in _ids(by_slug, "celecoxib")
    assert "phenol" not in _ids(by_slug, "maltol")
    assert "aldehyde" not in _ids(by_slug, "formic-acid")
    # the ring system never simply repeats a benzene ring part: no benzene ring part shares an
    # atom with the ring system part
    for r in records:
        parts = {p["id"]: set(p["atoms"]) for p in _parts(r)}
        if "benzene-ring" in parts and "ring-system" in parts:
            assert not parts["benzene-ring"] & parts["ring-system"], r["slug"]


def test_every_highlighted_pair_has_a_caption_and_the_rule_wrote_all_but_the_curated(by_slug, pairs):
    seed = D.load_compare_seed()
    curated = seed.get("curated") or {}
    for slug, p in pairs["pairs"].items():
        assert bool(p["caption"]) == bool(p["highlight"]), slug
        if not p["highlight"]:
            continue
        rule = D.caption_rule(by_slug[p["a"]], by_slug[p["b"]], p)
        if slug in curated:
            assert rule != p["caption"], f"{slug}: the rule now says it; drop it from curated"
        else:
            assert rule == p["caption"], (slug, rule, p["caption"])
    assert len(curated) == 11          # phase 3A: erythritol vs allulose's caption left with its highlight


def test_a_pair_that_differs_only_in_space_is_marked_on_both(by_slug, pairs):
    """Every aligned pair whose atoms all match is either one of the two salt pairs (the ions
    differ, not an arrangement) or carries a three-dimensional mark, which lights the same atoms
    on both sides, where the two molecules' stereo really differs."""
    salts = {"calcium-carbonate-vs-sodium-bicarbonate", "sodium-bicarbonate-vs-sodium-carbonate"}
    found = set()
    for slug, p in pairs["pairs"].items():
        if p.get("stereo"):
            found.add(slug)
            core = dict(map(tuple, p["core_map"]))
            assert [core[i] for i in p["a_atoms"]] == p["b_atoms"]
            ma = Chem.MolFromSmiles(by_slug[p["a"]]["isomeric_smiles"])
            mb = Chem.MolFromSmiles(by_slug[p["b"]]["isomeric_smiles"])
            def stereo_of(mol, i):
                at = mol.GetAtomWithIdx(i)
                bonds = [str(b.GetStereo()) for b in at.GetBonds()]
                return (str(at.GetChiralTag()), sorted(bonds))
            assert any(stereo_of(ma, i) != stereo_of(mb, core[i]) for i in p["a_atoms"]), slug
        elif p["mode"] == "aligned" and p["reason"].startswith("aligned; 0 atoms differ"):
            assert slug in salts, slug
    assert found == set(D.load_compare_seed()["stereo"])
    assert "betamethasone-vs-dexamethasone" in found


def test_vitamin_c_says_apes_and_monkeys(by_slug):
    rec = by_slug["ascorbic-acid"]
    assert "humans, apes, monkeys and guinea pigs cannot" in rec["why_it_matters"]["text"]
    assert "other primates" not in json.dumps(rec) and rec["title"] == "Vitamin C"
    assert 100 <= len(rec["description"]) <= 200


def test_a_layout_that_would_flip_a_double_bond_is_refused(by_slug, pairs):
    """In a flat drawing the coordinates are the cis or trans geometry, so the second molecule laid
    out on the first's core can draw a double bond the wrong way round: tretinoin (all trans) laid out
    on isotretinoin (13-cis) came out cis. That pair now shows its two shipped drawings, each marked
    from its own reading; the build refuses such a layout for any pair."""
    from rdkit.Chem import rdDepictor
    iso, tre = (Chem.MolFromSmiles(by_slug[s]["isomeric_smiles"]) for s in ("isotretinoin", "tretinoin"))
    own = Chem.Mol(tre)
    rdDepictor.Compute2DCoords(own)
    assert D._double_bonds_kept(tre, own)
    iso2 = Chem.Mol(iso)
    rdDepictor.Compute2DCoords(iso2)
    pinned = Chem.Mol(tre)
    pinned.RemoveAllConformers()
    pinned.AddConformer(Chem.Conformer(iso2.GetConformer()), assignId=True)
    assert not D._double_bonds_kept(tre, pinned)
    p = pairs["pairs"]["isotretinoin-vs-tretinoin"]
    assert (p["mode"], p["highlight"], p["stereo"], p["b_svg"]) == ("shipped", True, True, None)
    for side, slug in (("a", "isotretinoin"), ("b", "tretinoin")):
        composed = D.compose(by_slug[slug]["structure_svg"], p[f"{side}_layer"])
        assert D.strip(composed, p[f"{side}_layer"]) == by_slug[slug]["structure_svg"]


# ── Phase 8 (2026-11-13): the tertiary amine rule ────────────────────────────────────────────
# Garrett's ruling, queued at the phase 5 deploy: the amine rule covers a nitrogen with one or two
# hydrogens only, so diphenhydramine's and amitriptyline's nitrogen was never offered as a part.
def _rule(rule_id: str) -> dict:
    return next(s for s in D.load_parts_seed()["defaults"] if s["id"] == rule_id)


def _tertiary(smiles: str) -> list[int]:
    return D._match(Chem.MolFromSmiles(smiles), _rule("tertiary-amine"))[0]


def test_the_tertiary_amine_rule_sits_after_amine_and_lights_the_nitrogen_alone():
    ids = [s["id"] for s in D.load_parts_seed()["defaults"]]
    assert ids.index("tertiary-amine") == ids.index("amine") + 1
    rule = _rule("tertiary-amine")
    assert "light" not in rule and rule.get("bonds", "within") == "within"   # as the amine rule
    atoms, bonds, n = D._match(Chem.MolFromSmiles("CN(C)CCOC(c1ccccc1)c1ccccc1"), rule)
    assert (atoms, bonds, n) == ([1], [], 1)


@pytest.mark.parametrize("smiles, n", [
    ("CN(C)C", 1),                     # trimethylamine
    ("CCN(CC)CC", 1),                  # triethylamine
    ("CN1CCCCC1", 1),                  # N-methylpiperidine
    ("C1CN2CCC1CC2", 1),               # quinuclidine (quinine's nitrogen)
    ("OC(=O)CN(CC(=O)O)CCN(CC(=O)O)CC(=O)O", 2),   # EDTA: both nitrogens
    ("CN(C)C(=O)c1ccccc1N(C)CC", 0),   # an amide nitrogen; an aniline nitrogen
])
def test_the_tertiary_amine_rule_takes_a_nitrogen_on_three_saturated_carbons(smiles, n):
    assert len(_tertiary(smiles)) == n


@pytest.mark.parametrize("what, smiles", [
    ("amide", "CC(=O)N(C)C"),
    ("lactam", "CN1CCCC1=O"),
    ("sulfonamide", "CS(=O)(=O)N(C)C"),
    ("carbamate", "COC(=O)N(C)C"),
    ("urea", "CN(C)C(=O)N(C)C"),
    ("imide", "CC(=O)N(C)C(C)=O"),
    ("guanidine", "CN(C)C(=N)N(C)C"),
    ("amidine", "CC(=NC)N(C)C"),
    ("cyanamide", "CN(C)C#N"),
    ("thioamide", "CC(=S)N(C)C"),
    ("pyridine", "c1ccncc1"),
    ("caffeine", "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"),
    ("N-methylpyrrole", "Cn1cccc1"),
    ("quaternary ammonium", "C[N+](C)(C)C"),
    ("protonated amine", "C[NH+](C)C"),
    ("nitro", "C[N+](=O)[O-]"),
    ("N-oxide", "C[N+](C)(C)[O-]"),
    ("hydrazine", "CN(C)N(C)C"),
    ("hydroxylamine", "CN(C)OC"),
    ("aniline", "CN(C)c1ccccc1"),
    ("enamine", "CN(C)C=C"),
    ("phenothiazine ring nitrogen", "CN1c2ccccc2Sc2ccccc21"),
    ("secondary amine (the amine rule's)", "CNC"),
])
def test_the_tertiary_amine_rule_never_takes_a_nitrogen_that_is_not_a_base_of_its_kind(what, smiles):
    assert _tertiary(smiles) == [], what


def test_diphenhydramine_and_amitriptyline_show_their_tertiary_amine(by_slug):
    for slug in ("diphenhydramine", "amitriptyline"):
        rec = by_slug[slug]
        parts = {p["id"]: p for p in _parts(rec)}
        assert _ids(by_slug, slug)[0] == "tertiary-amine", slug
        p = parts["tertiary-amine"]
        mol = Chem.MolFromSmiles(rec["isomeric_smiles"])
        assert [mol.GetAtomWithIdx(i).GetSymbol() for i in p["atoms"]] == ["N"] and p["bonds"] == []
        assert p["label"] == "The tertiary amine group" and p["layer"]
        composed = D.compose(rec["structure_svg"], p["layer"])
        assert D.strip(composed, p["layer"]) == rec["structure_svg"]
    # trimethylamine had no part before the rule; now it has this one
    assert _ids(by_slug, "trimethylamine") == ["tertiary-amine"]


def test_the_tertiary_amine_sentence_is_true_of_every_nitrogen_it_lights(records):
    """"A nitrogen bonded to three carbons, with no hydrogen of its own ... a tertiary amine is a
    base": every lit atom is a neutral, non-aromatic nitrogen with no hydrogen whose three
    neighbours are all saturated carbons (none a C=O, C=N, C=S or ring carbon of an aromatic ring)."""
    lit = 0
    for r in records:
        for p in _parts(r):
            if p["id"] != "tertiary-amine":
                continue
            mol = Chem.MolFromSmiles(r["isomeric_smiles"])
            for i in p["atoms"]:
                a = mol.GetAtomWithIdx(i)
                assert a.GetSymbol() == "N" and a.GetFormalCharge() == 0, r["slug"]
                assert not a.GetIsAromatic() and a.GetTotalNumHs() == 0, r["slug"]
                nbrs = a.GetNeighbors()
                assert len(nbrs) == 3, r["slug"]
                for c in nbrs:
                    assert c.GetSymbol() == "C" and not c.GetIsAromatic(), r["slug"]
                    assert str(c.GetHybridization()) == "SP3", (r["slug"], c.GetIdx())
                lit += 1
    assert lit >= 100


def test_the_tertiary_amine_text_keeps_the_house_rules_and_makes_no_claim():
    from moleculefinder_etl.transform import claims
    mine = [(k, v) for k, v in D.strings() if k.startswith("default.tertiary-amine.")]
    assert [k for k, _ in mine] == ["default.tertiary-amine.label", "default.tertiary-amine.sentence",
                                    "default.tertiary-amine.from"]
    assert D.text_problems(mine) == []
    assert not any(claims.CLAIM_RE.search(v) for _, v in mine)


# ── Phase 8, Garrett's rulings on the review page (2026-11-14) ──────────────────────────────────
def test_the_epoxide_ranks_above_both_amine_rules():
    ids = [s["id"] for s in D.load_parts_seed()["defaults"]]
    assert ids.index("epoxide") < ids.index("amine") < ids.index("tertiary-amine")
    assert ids.index("epoxide") == ids.index("amine") - 1


def _amine(smiles: str) -> list[int]:
    return D._match(Chem.MolFromSmiles(smiles), _rule("amine"))[0]


@pytest.mark.parametrize("smiles, n", [
    ("CN", 1),                         # methylamine
    ("CNC", 1),                        # dimethylamine
    ("NCCc1ccc(O)c(O)c1", 1),          # dopamine: the NH2 on a saturated carbon
    ("CC(N)Cc1ccccc1", 1),             # amphetamine
    ("NCCCCC(N)C(=O)O", 2),            # lysine: both nitrogens
])
def test_the_amine_rule_takes_a_nitrogen_on_saturated_carbons(smiles, n):
    assert len(_amine(smiles)) == n


@pytest.mark.parametrize("what, smiles", [
    ("aniline", "Nc1ccccc1"),
    ("adenine's ring amino group", "Nc1ncnc2[nH]cnc12"),
    ("cytosine's ring amino group", "Nc1cc[nH]c(=O)n1"),
    ("diclofenac's diarylamine", "OC(=O)Cc1ccccc1Nc1c(Cl)cccc1Cl"),
    ("nifedipine's ring N-H (on a C=C)", "COC(=O)C1=C(C)NC(C)=C(C(=O)OC)C1c1ccccc1[N+](=O)[O-]"),
    ("an enamine", "CNC=C"),
    ("hydralazine's hydrazine", "NNc1nncc2ccccc12"),
    ("cyclophosphamide's P-NH", "ClCCN(CCCl)P1(=O)NCCCO1"),
    ("a hydroxylamine", "CNO"),
    ("an amide (as before)", "CC(=O)NC"),
    ("a sulfonamide (as before)", "CS(=O)(=O)N"),
])
def test_the_amine_rule_leaves_out_a_nitrogen_whose_pair_is_shared(what, smiles):
    assert _amine(smiles) == [], what


def test_the_amine_sentence_is_true_of_every_nitrogen_it_lights(records):
    """"A nitrogen carrying one or two hydrogens ... so an amine is a base": every lit atom is a
    neutral, non-aromatic nitrogen with one or two hydrogens whose every neighbour is a saturated
    (sp3) carbon, so its spare pair is its own (Garrett, 2026-11-14)."""
    lit = 0
    for r in records:
        for p in _parts(r):
            if p["id"] != "amine":
                continue
            mol = Chem.MolFromSmiles(r["isomeric_smiles"])
            for i in p["atoms"]:
                a = mol.GetAtomWithIdx(i)
                assert a.GetSymbol() == "N" and a.GetFormalCharge() == 0 and not a.GetIsAromatic(), r["slug"]
                assert a.GetTotalNumHs() in (1, 2), r["slug"]
                for c in a.GetNeighbors():
                    assert c.GetSymbol() == "C" and str(c.GetHybridization()) == "SP3", (r["slug"], c.GetIdx())
                lit += 1
    assert lit >= 100


def test_the_rulings_parts_on_the_named_molecules(by_slug):
    for slug in ("adenine", "cytosine", "diclofenac", "nifedipine", "hydralazine", "lamotrigine"):
        assert "amine" not in _ids(by_slug, slug), slug
    assert _ids(by_slug, "meldonium") == []        # its one amine nitrogen is bonded to a nitrogen
    assert "epoxide" in _ids(by_slug, "mupirocin") and "epoxide" in _ids(by_slug, "natamycin")
