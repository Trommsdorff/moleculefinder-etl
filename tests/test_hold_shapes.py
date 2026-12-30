"""The 3D shapes of the web's /hold page (transform/hold_shapes.py; brief hold-a-molecule-2026-12, section C): each
committed file is still that record's molecule, with no two atoms too close."""
import json

import pytest

from moleculefinder_etl.config import SNAPSHOTS
from moleculefinder_etl.transform import hold_shapes

Chem = pytest.importorskip("rdkit.Chem")

FOLDER = SNAPSHOTS / hold_shapes.FOLDER
#: The one record whose structure leaves a center open: its shape holds one of the two forms.
UNSPECIFIED = {"allicin": "R"}


def record(slug: str) -> dict:
    return json.loads((SNAPSHOTS / "molecules" / f"{slug}.json").read_text())


def sdf(slug: str) -> str:
    return (FOLDER / f"{slug}.sdf").read_text()


def test_the_folder_holds_the_twelve_and_nothing_else():
    assert len(set(hold_shapes.SLUGS)) == 12
    assert sorted(p.name for p in FOLDER.iterdir()) == sorted(f"{s}.sdf" for s in hold_shapes.SLUGS)


@pytest.mark.parametrize("slug", hold_shapes.SLUGS)
def test_the_shape_is_the_records_own_molecule(slug):
    """The atoms, bonds and coordinates alone give back the record's InChIKey. It fails when the record's structure
    changes: delete the file and run `mfetl hold-shapes` (or `mfetl all`), then look at the new shape."""
    rec, mol = record(slug), hold_shapes.read(sdf(slug))
    key = Chem.MolToInchiKey(mol)
    if slug in UNSPECIFIED:
        assert key[:14] == rec["inchikey"][:14] and key != rec["inchikey"]
        for a in mol.GetAtoms():
            a.SetChiralTag(Chem.ChiralType.CHI_UNSPECIFIED)
        flat = Chem.MolFromSmiles(Chem.MolToSmiles(Chem.RemoveHs(mol), isomericSmiles=False))
        assert Chem.MolToInchiKey(flat) == rec["inchikey"]
        assert hold_shapes.sulfur_form(mol) == UNSPECIFIED[slug]
    else:
        assert key == rec["inchikey"]
    assert hold_shapes.field(sdf(slug), "isomeric_smiles") == rec["isomeric_smiles"]


@pytest.mark.parametrize("slug", hold_shapes.SLUGS)
def test_no_two_atoms_are_closer_than_bonding_allows(slug):
    """Bonded pairs sit near the sum of their covalent radii; every other pair stays clear of it."""
    mol = hold_shapes.read(sdf(slug))
    radius = Chem.GetPeriodicTable().GetRcovalent
    at = mol.GetConformer()
    assert at.Is3D() and mol.GetNumAtoms() == Chem.AddHs(Chem.MolFromSmiles(record(slug)["isomeric_smiles"])).GetNumAtoms()
    for i in range(mol.GetNumAtoms()):
        for j in range(i):
            d = (at.GetAtomPosition(i) - at.GetAtomPosition(j)).Length()
            touch = radius(mol.GetAtomWithIdx(i).GetAtomicNum()) + radius(mol.GetAtomWithIdx(j).GetAtomicNum())
            if mol.GetBondBetweenAtoms(i, j) is not None:
                assert 0.8 * touch < d < 1.15 * touch, (slug, i, j, d)
            else:
                assert d > 1.2 * touch, (slug, i, j, d)


@pytest.mark.parametrize("slug", hold_shapes.SLUGS)
def test_the_credit_is_ours_and_never_pubchems_conformer(slug):
    assert hold_shapes.field(sdf(slug), "credit") == "3D shape computed by RDKit from the PubChem structure"
    assert "conformer of" not in sdf(slug) and "PubChem 3D" not in sdf(slug)


def test_a_chain_lies_open():
    """Capsaicin's tail runs out from its ring: end to end it is near its full length, not curled over."""
    mol = Chem.RemoveHs(hold_shapes.read(sdf("capsaicin")))
    at = mol.GetConformer()
    n = mol.GetNumAtoms()
    assert max((at.GetAtomPosition(i) - at.GetAtomPosition(j)).Length() for i in range(n) for j in range(i)) > 14


def test_a_published_shape_is_carried_and_only_a_missing_one_is_made(tmp_path):
    (tmp_path / "vanillin.sdf").write_text("published")
    recs = [record("vanillin"), record("theobromine"), {"slug": "water", "isomeric_smiles": "O"}]
    assert hold_shapes.write_missing(recs, tmp_path) == ["theobromine"]
    assert (tmp_path / "vanillin.sdf").read_text() == "published"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["theobromine.sdf", "vanillin.sdf"]
    assert (tmp_path / "theobromine.sdf").read_text() == sdf("theobromine")      # the same shape on every run
    assert hold_shapes.write_missing(recs, tmp_path) == []
