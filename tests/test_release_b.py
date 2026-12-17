"""Release B, the freeze release part B (2026-12-13; brief ../RELEASE-B-HUBS-AND-GROUPS-PROMPT.md).

Each ruled move, named molecule by named molecule, on the snapshot the build writes; the salts rule; the one seed of
conventional formulas (its atoms must be the record's); BHA's one isomer; the description padding rule; fluorine as F2;
the one- and two-atom records kept out of the similarity edges. The full list of moves is ../RELEASE-B-CHANGES.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.transform import assemble, similarity
from moleculefinder_etl.transform.categories import functional_groups

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
SNAPSHOT = MOLECULES.exists()
snap = pytest.mark.skipif(not SNAPSHOT, reason="no snapshot")


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


def groups(slug: str) -> set[str]:
    return {c["slug"] for c in rec(slug).get("categories", []) if c.get("kind") == "functional_group"}


def families(slug: str) -> set[str]:
    r = rec(slug)
    return ({c["slug"] for c in r.get("categories", []) if c.get("kind") == "family"}
            | {g["slug"] for g in r.get("groups_unlinked") or [] if g.get("kind") == "family"})


# Ruling 1, amines: the freeze file's 24 that leave (an amidine, guanidine, sulfonamide, hydrazine or amide nitrogen
# is not an amine; four of them stay through a tertiary amine elsewhere in the molecule), and tertiary amines join.
AMINES_OUT = ("acetazolamide", "agaritine", "celecoxib", "chlorhexidine", "cimetidine", "clonidine", "creatine",
              "cyclamate", "famotidine", "guanfacine", "hydralazine", "lenacapavir", "lugduname", "meldonium",
              "metformin", "oxymetazoline", "phosphocreatine", "rilmenidine", "tizanidine", "topiramate")
AMINES_STAY = ("sumatriptan", "naratriptan", "rifampicin")
AMINES_IN = ("amitriptyline", "fentanyl", "codeine", "diphenhydramine", "cetirizine", "trimethylamine", "lidocaine")
PHENOLS_OUT = ("creatinine", "ethyl-maltol", "kojic-acid", "maltol", "pyridoxal-phosphate", "pyridoxine")
HALOGENATED_OUT = ("sodium-chloride", "potassium-iodide", "sodium-fluoride", "calcium-chloride", "fluorine",
                   "iodine", "sodium-hypochlorite", "hypochlorous-acid", "stannous-fluoride", "cisplatin")


# Release C (2026-12-16, brief line 1): agaritine is back in Amines through its glutamyl alpha-amino group (the
# zwitterion's NH3+), never through its hydrazide nitrogens; for it the test asks exactly that, atom by atom.
RELEASE_C_AMINES_BACK = ("agaritine",)
_NOT_AN_AMINE_N = "[#7;$(*-C=[O,S,N]),$(*-S(=O)=O),$(*-[#7,#8])]"


@snap
@pytest.mark.parametrize("slug", AMINES_OUT)
def test_an_amidine_guanidine_sulfonamide_or_hydrazine_is_not_an_amine(slug):
    from rdkit import Chem

    from moleculefinder_etl.transform.categories import FUNCTIONAL_GROUPS
    mol = Chem.MolFromSmiles(rec(slug)["isomeric_smiles"])
    amine_n = {m[0] for m in mol.GetSubstructMatches(Chem.MolFromSmarts(FUNCTIONAL_GROUPS["amines"]))}
    excluded = {m[0] for m in mol.GetSubstructMatches(Chem.MolFromSmarts(_NOT_AN_AMINE_N))}
    assert excluded and not amine_n & excluded, slug
    if slug in RELEASE_C_AMINES_BACK:
        assert "amines" in groups(slug)
    else:
        assert "amines" not in groups(slug)


@snap
@pytest.mark.parametrize("slug", AMINES_STAY + AMINES_IN)
def test_a_tertiary_amine_is_an_amine(slug):
    assert "amines" in groups(slug)


@snap
def test_a_quaternary_ammonium_is_not_an_amine():
    assert "amines" not in groups("choline")
    assert "quaternary-ammonium" in families("choline")


@snap
@pytest.mark.parametrize("slug", PHENOLS_OUT)
def test_a_hydroxy_pyrone_or_pyridine_is_not_a_phenol(slug):
    assert "phenols" not in groups(slug)


@snap
@pytest.mark.parametrize("slug", HALOGENATED_OUT)
def test_halogenated_means_a_halogen_on_carbon(slug):
    assert "halogenated" not in groups(slug)


@snap
def test_benfotiamine_and_formic_acid_are_not_aldehydes():
    assert "aldehydes" not in groups("benfotiamine") and "aldehydes" not in groups("formic-acid")
    assert {"amides", "thioesters"} <= groups("benfotiamine")


@snap
def test_fosfomycin_is_a_phosphonic_acid_and_an_epoxide():
    g = groups("fosfomycin")
    assert "epoxides" in g and "phosphates" not in g and "ethers" not in g
    unlinked = {x["slug"] for x in rec("fosfomycin").get("groups_unlinked") or []}
    assert "phosphonic-acids" in unlinked            # two members: named, no hub


@snap
def test_the_ruled_families():
    assert "sterol" in families("cholesterol")
    assert "steroid" in families("androstenone")
    assert "polysaccharide" in families("chitin") and rec("chitin")["scope_bucket"] != "nutrient-vitamin"
    assert "amino-sugar" in families("glucosamine")


@snap
def test_a_thin_ruled_group_is_named_without_a_hub():
    hubs = {c["slug"] for p in MOLECULES.glob("*.json") for c in json.loads(p.read_text()).get("categories", [])}
    for slug in ("cholesterol", "choline", "glucosamine", "fosfomycin"):
        for g in rec(slug).get("groups_unlinked") or []:
            assert g["slug"] not in hubs and g["name"]


SALTS = ("calcium-acetate", "calcium-citrate", "potassium-sorbate", "sodium-acetate", "sodium-benzoate",
         "trisodium-citrate", "magnesium-citrate", "calcium-gluconate")


@snap
@pytest.mark.parametrize("slug", SALTS)
def test_an_organic_acid_salt_is_filed_with_the_salts(slug):
    assert "organic-acid-salt" in families(slug)
    assert "organic-acid" not in families(slug)


def test_the_salts_rule():
    salt = {"isomeric_smiles": "CC(=O)[O-].[Na+]"}
    assert assemble.ruled_family(salt, "organic-acid") == "organic-acid-salt"
    assert assemble.ruled_family({"isomeric_smiles": "CCC(=O)[O-]"}, "organic-acid") == "organic-acid"   # lone anion
    assert assemble.ruled_family({"isomeric_smiles": "CC(=O)O"}, "organic-acid") == "organic-acid"
    # Release C line 7 (2026-12-16): a carboxylate salt filed under "other" is a salt too; any other family keeps its own.
    assert assemble.ruled_family(salt, "other") == "organic-acid-salt"
    assert assemble.ruled_family(salt, "amine") == "amine"


def test_the_new_patterns():
    assert "epoxides" in functional_groups("C1CO1")
    assert "phosphonic-acids" in functional_groups("CP(=O)(O)O")
    assert "thioesters" in functional_groups("CC(=O)SC")
    assert "phosphates" not in functional_groups("CP(=O)(O)O")


# Ruling 5: one seed of conventional formulas; each must hold exactly the record's atoms.
SEED = yaml.safe_load((ROOT / "moleculefinder_etl" / "sources" / "seeds" / "conventional_formulas.yaml").read_text())


@snap
def test_every_conventional_formula_holds_the_records_atoms():
    for slug, shown in (SEED.get("molecules") or {}).items():
        path = MOLECULES / f"{slug}.json"
        if not path.exists():
            continue
        r = json.loads(path.read_text())
        assert assemble._formula_atoms(shown) == assemble._formula_atoms(r["molecular_formula"]), slug
        assert r.get("formula_conventional") == shown, slug


def test_the_formula_reader():
    assert assemble._formula_atoms("Ca3(PO4)2") == ({"Ca": 3, "P": 2, "O": 8}, "")
    assert assemble._formula_atoms("HCO3-") == ({"H": 1, "C": 1, "O": 3}, "-")
    assert assemble._formula_atoms("NaHCO3") == assemble._formula_atoms("CHNaO3")
    assert assemble._formula_atoms("Pt(NH3)2Cl2") == assemble._formula_atoms("Cl2H6N2Pt")


def test_a_conventional_formula_with_other_atoms_stops_the_build(monkeypatch):
    monkeypatch.setattr(assemble, "_conventional_seed", lambda: {"x": "NaHCO3"})
    with pytest.raises(SystemExit):
        assemble.conventional_formula_for("x", "CH2NaO3")
    assert assemble.conventional_formula_for("x", "CHNaO3") == "NaHCO3"


@snap
def test_the_record_keeps_pubchems_formula():
    r = rec("sodium-bicarbonate")
    assert r["formula_conventional"] == "NaHCO3" and r["molecular_formula"] == "CHNaO3"


@snap
def test_bha_shows_one_isomer():
    r = rec("butylated-hydroxyanisole")
    assert (r["molecular_formula"], r["molecular_weight"]) == ("C11H16O2", 180.24)
    assert "one isomer" in r["structure_note"]["line"]


# The padding rule at its root: never "an over-the-counter medicine sold over the counter", never "is a compound" as
# the only fact, never a Hill formula where the seed gives a conventional one.
@snap
def test_no_description_is_padded():
    conv = SEED.get("molecules") or {}
    for p in MOLECULES.glob("*.json"):
        r = json.loads(p.read_text())
        d = r.get("description") or ""
        assert "over-the-counter medicine sold over the counter" not in d, p.stem
        assert not d.rstrip(".").endswith(" is a compound"), p.stem
        if p.stem in conv and r.get("molecular_formula") and r["molecular_formula"] != conv[p.stem]:
            assert f"({r['molecular_formula']}," not in d and f"formula {r['molecular_formula']} " not in d, p.stem


@snap
def test_fluorine_is_f2_and_takes_no_similarity_edge():
    r = rec("fluorine")
    assert r["molecular_formula"] == "F2" and r["wikidata_qid"] == "Q1963030"
    assert not r.get("edges")
    for p in MOLECULES.glob("*.json"):
        for e in json.loads(p.read_text()).get("edges") or []:
            assert e["neighbor_slug"] not in ("fluorine", "potassium-iodide", "sodium-chloride"), p.stem


def test_atom_count():
    assert similarity.atom_count("FF") == 2
    assert similarity.atom_count("[K+].[I-]") == 2
    assert similarity.atom_count("O") == 3
    assert similarity.atom_count(None) == 0
