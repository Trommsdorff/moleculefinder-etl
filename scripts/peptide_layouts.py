"""Stored layouts for the large peptides (TRUST-10, 2026-12-01; brief ../TRUST-10-OVERLAPPING-DRAWINGS-PROMPT.md).

NOT RUN BY THE BUILD. Run once on this Mac to write each peptide's layout; the coordinates then live in
``structure_display.yaml`` ``layouts`` (CXSMILES), so no machine lays the molecule out again and the weekly refresh
carries the drawing byte for byte (docs/DRAWING-RECIPES.md section 18).

How a layout is made (the same steps for every peptide, nothing by hand):

1. The backbone: every N-CA-C(=O) unit (``[#7][CX4][CX3]~[#8]``, so an iminol C(O)=N unit counts too), each joined
   to the unit whose N its C bonds; a chain runs from the unit no other unit points to (the N-terminus) to the unit
   that points to none (the C-terminus). The longest chain is the main chain.
2. A serpentine template: the main chain's backbone atoms N, CA, C on a zig-zag of 1.5-unit bonds, ``per_row``
   residues to a row, rows joined by ``turn`` residues running down, alternate rows reading back (boustrophedon, the
   way a long chain is printed).
3. RDKit's CoordGen lays the whole molecule out with that template as its constraint map (``CoordGenParams.
   SetCoordMap``; CoordGen treats it as a guide, not a pin, and places every side chain, the fatty acids included).
4. Every ``per_row`` in PER_ROW and ``turn`` in TURN is tried, and the two engines with no template (RDKit's own
   depictor and CoordGen alone; ``per_row`` None, ``turn`` the engine); a layout is kept only when no bond crosses another, no
   bond is stretched past ``LONGEST`` bond lengths, two atoms not bonded are at least ``ATOM_ATOM`` bond lengths
   apart and an atom at least ``ATOM_BOND`` from a bond it is not part of. Of those kept, the one with the fewest
   atom labels touching another label or a bond (``review.drawings.label_collisions`` on the 400 x 300 drawing)
   wins, then the one drawn largest (its bond in pixels); ties go to the first tried.
5. Mirrored, if need be, so the N-terminus sits in the drawing's left half and top half (a mirror image in the plane draws
   the same molecule: RDKit derives the wedges from the coordinates and the record's own centres at draw time).
6. Written in canonical SMILES order with three decimals; the stereo check (every centre and double bond the
   record specifies, read back from the drawing's coordinates and wedges) must hold.

Usage: ./.venv/bin/python3 scripts/peptide_layouts.py <slug> [<slug> ...] > out.json
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

UNIT = "[#7][CX4][CX3]~[#8]"
PER_ROW = (4, 5, 6, 7, 8, 10, 12)
TURN = (1, 2, 3)
ATOM_ATOM = 0.65
ATOM_BOND = 0.50
LONGEST = 1.25
SCALE = 50 / 1.5           # CoordGen's own units for a 1.5 bond (CoordGenParams.coordgenScaling is 50)


def chains(m) -> list[list[tuple[int, int, int]]]:
    """Every chain of backbone units (N, CA, C), N-terminus first, the longest first."""
    from rdkit import Chem

    units = [(n, ca, c) for n, ca, c, _ in m.GetSubstructMatches(Chem.MolFromSmarts(UNIT))]
    by_n = {u[0]: u for u in units}
    nxt = {}
    for u in units:
        for nb in m.GetAtomWithIdx(u[2]).GetNeighbors():
            v = by_n.get(nb.GetIdx())
            if v is not None and v != u:
                nxt[u] = v
    pointed = set(nxt.values())
    out = []
    for u in units:
        if u in pointed:
            continue
        ch = [u]
        while ch[-1] in nxt and nxt[ch[-1]] not in ch:
            ch.append(nxt[ch[-1]])
        out.append(ch)
    return sorted(out, key=lambda c: (-len(c), c[0]))


def serpentine(atoms: list[int], per_row: int, turn: int, b: float = 1.5) -> dict[int, tuple[float, float]]:
    s, a = b * math.cos(math.radians(30)), b * 0.25
    pos, x, y, i, d, k = {}, 0.0, 0.0, 0, 1, 0
    while i < len(atoms):
        for _ in range(per_row * 3):
            if i >= len(atoms):
                break
            x += s * d if i else 0.0
            pos[atoms[i]] = (x, y + (a if k % 2 == 0 else -a))
            i, k = i + 1, k + 1
        for _ in range(turn * 3):
            if i >= len(atoms):
                break
            y -= s
            pos[atoms[i]] = (x + (a if k % 2 == 0 else -a) * d, y)
            i, k = i + 1, k + 1
        d = -d
    return pos


def _seg(p, a, b):
    (ax, ay), (bx, by), (px, py) = a, b, p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def numbers(m) -> dict:
    """The layout's own numbers, in bond lengths (the median bond is 1)."""
    c = m.GetConformer()
    pos = [(c.GetAtomPosition(i).x, c.GetAtomPosition(i).y) for i in range(m.GetNumAtoms())]
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in m.GetBonds()]
    L = sorted(math.dist(pos[i], pos[j]) for i, j in bonds)[len(bonds) // 2]
    aa = min(math.dist(pos[i], pos[j]) for i, j in itertools.combinations(range(len(pos)), 2)
             if m.GetBondBetweenAtoms(i, j) is None) / L
    ab = min(_seg(pos[k], pos[i], pos[j]) for k in range(len(pos)) for i, j in bonds if k not in (i, j)) / L
    crossed = sum(1 for (i, j), (k, l) in itertools.combinations(bonds, 2)
                  if len({i, j, k, l}) == 4 and _cross(pos[i], pos[j], pos[k], pos[l]))
    xs, ys = [p[0] for p in pos], [p[1] for p in pos]
    return {"atom_atom": round(aa, 3), "atom_bond": round(ab, 3), "crossings": crossed,
            "longest": round(max(math.dist(pos[i], pos[j]) for i, j in bonds) / L, 3),
            "width": round((max(xs) - min(xs)) / L, 1), "height": round((max(ys) - min(ys)) / L, 1)}


def drawn(m) -> dict:
    """The drawing's bond length in pixels on the 400 x 300 canvas, and how many atom labels touch another label or
    a bond they are not on (RDKit keeps a smallest font, so on a dense drawing the labels outgrow the bonds)."""
    from moleculefinder_etl.review.drawings import label_collisions
    from moleculefinder_etl.transform import structures

    svg, d = structures.draw(m)
    p = [(d.GetDrawCoords(i).x, d.GetDrawCoords(i).y) for i in range(m.GetNumAtoms())]
    ls = sorted(math.dist(p[b.GetBeginAtomIdx()], p[b.GetEndAtomIdx()]) for b in m.GetBonds())
    ll, lb = label_collisions(svg)
    return {"bond_px": round(ls[len(ls) // 2], 2), "label_label": ll, "label_bond": lb}


def coordgen(m, template: dict[int, tuple[float, float]]):
    from rdkit import Chem
    from rdkit.Chem import rdCoordGen
    from rdkit.Geometry import Point2D

    p = rdCoordGen.CoordGenParams()
    p.SetCoordMap({i: Point2D(x * SCALE, y * SCALE) for i, (x, y) in template.items()})
    out = Chem.Mol(m)
    rdCoordGen.AddCoords(out, p)
    return out


def bridges(m, a: list, b: list) -> list[tuple[int, int]]:
    """(residue index in chain a, residue index in chain b) for every disulfide joining the two chains: the two
    residues whose CA atoms a CA-CB-S-S-CB-CA path joins."""
    from rdkit import Chem

    out = []
    for ca1, cb1, s1, s2, cb2, ca2 in m.GetSubstructMatches(Chem.MolFromSmarts("[CX4][CH2][SX2][SX2][CH2][CX4]")):
        for x, y in ((ca1, ca2), (ca2, ca1)):
            ia = next((i for i, u in enumerate(a) if u[1] == x), None)
            ib = next((i for i, u in enumerate(b) if u[1] == y), None)
            if ia is not None and ib is not None:
                out.append((ia, ib))
    return sorted(set(out))


def two_rows(m, gap: float, b: float = 1.5) -> dict[int, tuple[float, float]]:
    """A template for two chains joined by disulfides (insulin): the longer chain on one row, N to C, the shorter
    on a row ``gap`` above it, N to C, spaced so the first and the last bridge between them stand upright."""
    a, c = chains(m)[:2]
    br = bridges(m, a, c)
    if len(br) < 2:
        raise ValueError("two chains need two bridges to align")
    (a0, c0), (a1, c1) = br[0], br[-1]
    s, h = b * math.cos(math.radians(30)), b * 0.25
    pos = {}
    for i, u in enumerate(a):
        for k, atom in enumerate(u):
            j = 3 * i + k
            pos[atom] = (j * s, h if j % 2 == 0 else -h)
    step = (3 * (a1 - a0) * s) / (3 * (c1 - c0))          # the shorter row's spacing, so both bridges stand upright
    x0 = 3 * a0 * s + 1 * s - 3 * c0 * step - 1 * step      # the CA of c0 above the CA of a0
    for i, u in enumerate(c):
        for k, atom in enumerate(u):
            j = 3 * i + k
            pos[atom] = (x0 + j * step, gap + (h if j % 2 == 0 else -h))
    return pos


def plain(m, engine: str):
    """The molecule laid out with no template: RDKit's own depictor, or CoordGen."""
    from rdkit import Chem
    from rdkit.Chem import rdCoordGen, rdDepictor

    out = Chem.Mol(m)
    if engine == "coordgen":
        rdCoordGen.AddCoords(out)
    else:
        rdDepictor.SetPreferCoordGen(False)
        rdDepictor.Compute2DCoords(out)
    return out


def mirrored(m, ch):
    """Mirror so the N-terminus sits in the left half and the top half of the drawing (RDKit's y runs up)."""
    from rdkit import Chem
    from rdkit.Geometry import Point3D

    out = Chem.Mol(m)
    c = out.GetConformer()
    xs = [c.GetAtomPosition(i).x for i in range(out.GetNumAtoms())]
    ys = [c.GetAtomPosition(i).y for i in range(out.GetNumAtoms())]
    n = c.GetAtomPosition(ch[0][0])
    fx = -1.0 if n.x > (min(xs) + max(xs)) / 2 else 1.0
    fy = -1.0 if n.y < (min(ys) + max(ys)) / 2 else 1.0
    for i in range(out.GetNumAtoms()):
        p = c.GetAtomPosition(i)
        c.SetAtomPosition(i, Point3D(fx * p.x, fy * p.y, 0.0))
    return out, {"x": fx < 0, "y": fy < 0}


def cxsmiles(m) -> str:
    """Canonical SMILES with the coordinates, three decimals, in the SMILES's own atom order."""
    from rdkit import Chem

    smi = Chem.MolToSmiles(m)
    order = json.loads(m.GetProp("_smilesAtomOutputOrder").replace(",]", "]"))
    c = m.GetConformer()
    xy = ";".join(f"{c.GetAtomPosition(i).x + 0.0:.3f},{c.GetAtomPosition(i).y + 0.0:.3f}," for i in order)
    return f"{smi} |({xy})|"


def stereo_problems(display: str, record: str) -> list[str]:
    """Every centre and double bond the record specifies, read back from the drawing's own coordinates: the bonds
    RDKit wedges for this layout (``WedgeMolBonds``, what the drawer shows) give back each centre's CIP label, centre
    by centre, and each double bond's E/Z from the coordinates. [] when every one agrees."""
    from rdkit import Chem

    d = Chem.MolFromSmiles(display)
    rec = Chem.MolFromSmiles(record)
    if d is None or rec is None or d.GetNumConformers() != 1:
        return ["no drawing with coordinates"]
    if Chem.MolToSmiles(d) != Chem.MolToSmiles(rec):
        return ["not the record's molecule"]
    w = Chem.RWMol(d)
    Chem.WedgeMolBonds(w, w.GetConformer())
    wedged = {b.GetIdx(): b.GetBondDir() for b in w.GetBonds()
              if b.GetBondDir() in (Chem.BondDir.BEGINWEDGE, Chem.BondDir.BEGINDASH)}
    blind = Chem.RWMol(w)
    for a in blind.GetAtoms():
        a.SetChiralTag(Chem.ChiralType.CHI_UNSPECIFIED)
    for b in blind.GetBonds():
        if b.GetBondType() == Chem.BondType.DOUBLE:
            b.SetStereo(Chem.BondStereo.STEREONONE)
    Chem.AssignChiralTypesFromBondDirs(blind, blind.GetConformer().GetId())
    Chem.DetectBondStereochemistry(blind, blind.GetConformer().GetId())
    Chem.AssignStereochemistry(blind, cleanIt=True, force=True)
    Chem.AssignStereochemistry(d, cleanIt=True, force=True)
    problems = []
    want = dict(Chem.FindMolChiralCenters(d, includeUnassigned=False, useLegacyImplementation=False))
    got = dict(Chem.FindMolChiralCenters(blind, includeUnassigned=False, useLegacyImplementation=False))
    for i, lab in sorted(want.items()):
        if got.get(i) != lab:
            problems.append(f"atom {i}: the record's {lab}, the drawing's {got.get(i)}")
    extra = sorted(set(got) - set(want))
    if extra:
        problems.append(f"centres the record does not specify: {extra}")
    for b in d.GetBonds():
        if b.GetBondType() == Chem.BondType.DOUBLE and b.GetStereo() != Chem.BondStereo.STEREONONE:
            bb = blind.GetBondWithIdx(b.GetIdx())
            if (b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOTRANS)) != \
                    (bb.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOTRANS)):
                problems.append(f"double bond {b.GetIdx()}: {b.GetStereo()} drawn {bb.GetStereo()}")
    if len(want) and not wedged:
        problems.append("no wedge drawn")
    return problems


def best_layout(record: str) -> dict:
    from rdkit import Chem

    m = Chem.MolFromSmiles(record)
    ch = chains(m)[0]
    atoms = [a for u in ch for a in u]
    tried, layouts = [], {}
    for per_row, turn in [(None, "rdkit"), (None, "coordgen"), *itertools.product(PER_ROW, TURN)]:
        lay = plain(m, turn) if per_row is None else coordgen(m, serpentine(atoms, per_row, turn))
        k = numbers(lay)
        ok = (k["crossings"] == 0 and k["longest"] <= LONGEST and k["atom_atom"] >= ATOM_ATOM
              and k["atom_bond"] >= ATOM_BOND)
        tried.append({"per_row": per_row, "turn": turn, **k, **(drawn(lay) if ok else {}), "kept": ok})
        layouts[(per_row, turn)] = lay
    kept = [t for t in tried if t["kept"]]
    if kept:
        # The fewest labels touching (a label over a label or a bond reads as a smudge), then the largest drawing.
        best = min(kept, key=lambda t: (t["label_label"] + t["label_bond"], -t["bond_px"]))
        best["chosen"] = True
        chosen = layouts[(best["per_row"], best["turn"])]
    pick = next((t for t in tried if t.get("chosen")), None)
    if pick is None:
        return {"chosen": None, "tried": tried}
    lay, flips = mirrored(chosen, ch)
    smi = cxsmiles(lay)
    back = Chem.MolFromSmiles(smi)
    return {"chosen": {"per_row": pick["per_row"], "turn": pick["turn"], "mirrored": flips, **numbers(back),
                       **drawn(back), "residues": len(ch)},
            "smiles": smi, "stereo": stereo_problems(smi, record), "tried": tried}


def main(argv: list[str]) -> int:
    snap = ROOT / "data" / "snapshots" / "molecules"
    out = {}
    for slug in argv:
        rec = json.loads((snap / f"{slug}.json").read_text())
        out[slug] = best_layout(rec["isomeric_smiles"])
        c = out[slug]["chosen"]
        print(f"{slug}: {c}", file=sys.stderr, flush=True)
    json.dump(out, sys.stdout, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
