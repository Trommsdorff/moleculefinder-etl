"""The 3D shapes behind the web's /hold page (brief hold-a-molecule-2026-12, section C).

Twelve molecules, one small SDF file each in ``data/snapshots/hold/<slug>.sdf``. Molecule pages show PubChem's own 3D
conformer, fetched by the reader's browser; /hold ships its shapes itself, so a burst of visitors depends on nobody else.
They are NOT PubChem's conformers and the page never calls them that: it says ``CREDIT``.

HOW A SHAPE IS MADE, from the record's ``isomeric_smiles`` and nothing else: hydrogens added, ``CONFORMERS`` starting
shapes by RDKit's ETKDG with a fixed seed, each relaxed with the MMFF94 force field; of those within ``WINDOW_KCAL`` of the
lowest in energy, the most spread out (largest radius of gyration), so a chain lies open instead of curled up.

A SHAPE IS MADE ONCE AND THEN CARRIED. ``write_missing`` writes only a file that is not there: a new RDKit, or the weekly
run, never moves a published shape by itself. A record whose structure changes does not redraw it silently either:
tests/test_hold_shapes.py (and the web's lib/hold.test.ts) fail until a person deletes the file and rebuilds
(``mfetl hold-shapes``, offline, or any ``mfetl all``).

Allicin's record leaves its sulfur unspecified (the plant makes both mirror forms); the file holds one of the two, and
``sulfur_form`` says which.
"""
from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger("mfetl.hold")

#: The page's twelve molecules (the web's lib/hold-things.json; its test holds the two lists together).
SLUGS = ("capsaicin", "menthol", "caffeine", "geosmin", "isoamyl-acetate", "allicin", "theobromine", "vanillin",
         "cinnamaldehyde", "piperine", "eugenol", "aspirin")
FOLDER = "hold"
CREDIT = "3D shape computed by RDKit from the PubChem structure"
SEED = 137
CONFORMERS = 400
WINDOW_KCAL = 3.0


def compute(smiles: str):
    """The molecule with hydrogens and the one chosen conformer (module docstring)."""
    from rdkit import Chem
    from rdkit.Chem import AllChem, rdMolDescriptors

    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    params.numThreads = 1                          # one thread: the same shape on every run
    ids = list(AllChem.EmbedMultipleConfs(mol, numConfs=CONFORMERS, params=params))
    if not ids:
        raise ValueError(f"no 3D shape for {smiles}")
    relaxed = AllChem.MMFFOptimizeMoleculeConfs(mol, numThreads=1, maxIters=20000, mmffVariant="MMFF94")
    settled = [(i, e) for i, (left, e) in zip(ids, relaxed, strict=True) if left == 0]
    if not settled:
        raise ValueError(f"no relaxed 3D shape for {smiles}")
    lowest = min(e for _, e in settled)
    near = [i for i, e in settled if e - lowest <= WINDOW_KCAL]
    # Rounded, so two copies of one shape tie and the first wins, not the last decimal.
    best = max(near, key=lambda i: (round(rdMolDescriptors.CalcRadiusOfGyration(mol, confId=i), 3), -i))
    keep = Chem.Conformer(mol.GetConformer(best))
    mol.RemoveAllConformers()
    mol.AddConformer(keep, assignId=True)
    return mol


def to_sdf(mol, slug: str, smiles: str) -> str:
    from rdkit import Chem

    mol.SetProp("_Name", slug)
    return (Chem.MolToMolBlock(mol) + f"> <isomeric_smiles>\n{smiles}\n\n> <credit>\n{CREDIT}\n\n"
            f"> <method>\nETKDGv3, {CONFORMERS} conformers, seed {SEED}, MMFF94; the most spread out within "
            f"{WINDOW_KCAL:g} kcal/mol of the lowest\n\n$$$$\n")


def field(sdf: str, name: str) -> str | None:
    """A data field of the file: the SMILES it was computed from, the credit."""
    lines = sdf.splitlines()
    tag = f"> <{name}>"
    return lines[lines.index(tag) + 1] if tag in lines else None


def read(sdf: str):
    """The file back as a molecule, every hydrogen kept and its stereo read from the coordinates alone."""
    from rdkit import Chem

    mol = Chem.MolFromMolBlock(sdf, removeHs=False)
    Chem.AssignStereochemistryFrom3D(mol)
    return mol


def sulfur_form(mol) -> str | None:
    """"R" or "S": which mirror form a sulfoxide's sulfur has in this shape (allicin)."""
    return next((a.GetProp("_CIPCode") for a in mol.GetAtoms() if a.GetSymbol() == "S" and a.HasProp("_CIPCode")), None)


def write_missing(molecules: list[dict], folder: Path) -> list[str]:
    """Write the shape of each of the twelve that has no file yet; returns the slugs written."""
    made = []
    for m in molecules:
        slug, smiles = m.get("slug"), m.get("isomeric_smiles")
        if slug not in SLUGS or not smiles or (folder / f"{slug}.sdf").exists():
            continue
        mol = compute(smiles)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{slug}.sdf").write_text(to_sdf(mol, slug, smiles))
        made.append(slug)
        log.info("  3D shape for /hold: %s, %d atoms", slug, mol.GetNumAtoms())
    return made
