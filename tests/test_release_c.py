"""Release C, the group patterns release B listed but did not change (2026-12-16; the brief ../BRIEF.md, Cowork on
Garrett's rulings; the moves are listed in ../CHANGES.md).

One rule per group, shared by the hubs and the drawing parts (transform/categories.py; tests/test_categories.py holds
each part to its hub's rule). Here every move is named, molecule by molecule, on the snapshot the build writes: each
group's rule before (release B's, written out below) and after is run over every record's structures, and the
molecules that joined or left must be exactly the ones named. A new molecule that would join or leave fails here until
it is named, so no group changes unseen.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from moleculefinder_etl.transform import assemble, categories
from moleculefinder_etl.transform.categories import FUNCTIONAL_GROUPS, functional_groups

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
SNAPSHOT = MOLECULES.exists()
snap = pytest.mark.skipif(not SNAPSHOT, reason="no snapshot")

# Release B's rules, as they shipped (2026-12-13), so the moves can be read off the snapshot.
BEFORE = {
    "amines": f"[$({categories._AMINE_H}),$({categories._AMINE_TERTIARY})]",
    "phosphates": "[PX4;!$(P[#6])](=[OX1])([OX2,OX1-])[OX2,OX1-]",
    "esters": "[CX3](=[OX1])[OX2H0][#6]",
    "ethers": "[OD2;!r3]([#6;!$([#6]=[OX1])])[#6;!$([#6]=[OX1])]",
    "carbamates": None,                       # a new group
}

# Brief line 1: agaritine's glutamyl alpha-amino group is the zwitterion's NH3+. The only molecule that joins (the
# brief's limit is 25); none leaves.
AMINES_JOIN = {"agaritine"}
# Brief line 2: a P-N (phosphoramidates) and a P-F leave; none joins.
PHOSPHATES_LEAVE = {"phosphocreatine", "remdesivir", "sodium-monofluorophosphate"}
# Brief line 3: the 13 carbamates (release B counted 13) leave Esters and are the whole Carbamates group. None of them
# carries a true ester as well, so each leaves.
CARBAMATES = {"albendazole", "carisoprodol", "cefuroxime", "chitosan", "eszopiclone", "linezolid", "loratadine",
              "meprobamate", "methocarbamol", "ritonavir", "rivaroxaban", "solifenacin", "zopiclone"}
# Release D line 10: chitosan's structure still carries the carbamate (its drawing is unchanged), but its groups are ruled.
RULED_OUT_OF_CARBAMATES = {"chitosan"}
# Brief PASTED-1 (2026-12-20): chitosan is drawn as its glucosamine unit, which has no carbamate, so the rule reads its
# structure (now the unit) as neither an ester nor a carbamate and it no longer moves; amylose is drawn as starch's unit,
# whose glycoside oxygens are not ethers, so it leaves the ethers with the rest (its record's methyl caps were ethers).
DRAWN_AS_UNITS = {"chitosan"}
# Brief line 3: "A carbonate is not an ester either; if any molecule is one, list it and leave it." The records with an
# organic carbonate (two oxygens on the C=O carbon, each on a carbon), left as they were.
CARBONATE = "[#6][OX2][CX3](=[OX1])[OX2][#6]"
CARBONATES: set[str] = set()
# Brief line 4: an oxygen on a carbon that carries another oxygen is not an ether; these 45 have no true ether oxygen
# and leave (release B counted about 40 sugars and glycosides). None joins.
ETHERS_LEAVE = {
    "amygdalin", "amylopectin", "amylose", "artemisinin", "betanin", "budesonide", "chitin", "chitosan", "deoxyribose", "digoxin",
    "galactose",
    "glucosamine", "glucose", "glycogen", "glycyrrhizin", "hyaluronic-acid", "inulin", "isomalt", "lactose", "lactulose",
    "lugduname", "maltitol", "maltodextrin", "maltose", "mogroside-v", "n-acetylglucosamine", "natamycin", "nystatin",
    "oleuropein", "piperine", "piperonal", "rebaudioside-a", "ribose", "rutin", "safrole", "salicin", "solanine",
    "stevioside", "sucralfate", "sucralose", "sucrose", "tadalafil", "tannic-acid", "topiramate", "trehalose",
    "triamcinolone-acetonide",
}


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


def groups(slug: str) -> set[str]:
    return {c["slug"] for c in rec(slug).get("categories", []) if c.get("kind") == "functional_group"}


def families(slug: str) -> set[str]:
    r = rec(slug)
    return ({c["slug"] for c in r.get("categories", []) if c.get("kind") == "family"}
            | {g["slug"] for g in r.get("groups_unlinked") or [] if g.get("kind") == "family"})


def _structures(slug: str, r: dict) -> list[str]:
    """Every structure a record's groups are matched on: its own SMILES and, for a unit with `hubs: repeat-unit`
    (assemble.unit_hub_categories), the repeat unit's."""
    from moleculefinder_etl.transform.drawings import load_repeat_seed
    out = [r["isomeric_smiles"]] if r.get("isomeric_smiles") else []
    spec = load_repeat_seed().get(slug) or {}
    if spec.get("hubs") == assemble.UNIT_HUBS:
        out.append(spec["smiles"])
    return out


def _moves(group: str) -> tuple[set[str], set[str]]:
    """(joined, left) for one group: release B's rule against today's, on every snapshot record."""
    from rdkit import Chem
    before = Chem.MolFromSmarts(BEFORE[group]) if BEFORE[group] else None
    after = Chem.MolFromSmarts(FUNCTIONAL_GROUPS[group])
    joined, left = set(), set()
    for p in sorted(MOLECULES.glob("*.json")):
        mols = [m for m in (Chem.MolFromSmiles(s) for s in _structures(p.stem, json.loads(p.read_text()))) if m]
        was = bool(before) and any(m.HasSubstructMatch(before) for m in mols)
        now = any(m.HasSubstructMatch(after) for m in mols)
        if now and not was:
            joined.add(p.stem)
        if was and not now:
            left.add(p.stem)
    return joined, left


@snap
def test_line_1_the_amines_that_join():
    joined, left = _moves("amines")
    assert joined == AMINES_JOIN and not left
    assert len(joined) <= 25                     # the brief's limit
    for slug in AMINES_JOIN:
        assert "amines" in groups(slug)


@snap
def test_line_1_a_quaternary_ion_or_an_n_oxide_is_still_no_amine():
    for slug in ("choline", "choline-chloride", "trimethylamine-n-oxide"):
        assert "amines" not in groups(slug), slug


@snap
def test_line_2_a_phosphoramidate_and_a_fluorophosphate_leave_the_phosphates():
    joined, left = _moves("phosphates")
    assert left == PHOSPHATES_LEAVE and not joined
    for slug in PHOSPHATES_LEAVE:
        assert "phosphates" not in groups(slug)


@snap
def test_line_3_the_carbamates_leave_the_esters_and_are_their_own_group():
    joined, left = _moves("esters")
    assert left == CARBAMATES - DRAWN_AS_UNITS and not joined
    members = {p.stem for p in MOLECULES.glob("*.json")
               if "carbamates" in {c["slug"] for c in json.loads(p.read_text()).get("categories", [])}}
    # Release D line 10 (2026-12-18): chitosan's groups are read from its glucosamine unit by a ruling
    # (seeds/group_rulings.yaml), so it leaves the group its PubChem record's carbamate end put it in; 12 remain.
    assert members == CARBAMATES - RULED_OUT_OF_CARBAMATES
    joined, left = _moves("carbamates")
    assert joined == CARBAMATES - DRAWN_AS_UNITS
    for slug in CARBAMATES:
        assert "esters" not in groups(slug), slug
        assert ("carbamates" in groups(slug)) == (slug not in RULED_OUT_OF_CARBAMATES), slug
        if slug in RULED_OUT_OF_CARBAMATES:
            continue
        name = next(c["name"] for c in rec(slug)["categories"] if c["slug"] == "carbamates")
        assert name == "Carbamates"


@snap
def test_line_3_a_carbonate_is_listed_and_left_as_it_was():
    from rdkit import Chem
    pat = Chem.MolFromSmarts(CARBONATE)
    found = {p.stem for p in MOLECULES.glob("*.json")
             if any(m and m.HasSubstructMatch(pat)
                    for m in (Chem.MolFromSmiles(s) for s in _structures(p.stem, json.loads(p.read_text()))))}
    assert found == CARBONATES


@snap
def test_line_4_an_acetal_or_glycoside_oxygen_is_not_an_ether():
    joined, left = _moves("ethers")
    assert left == ETHERS_LEAVE and not joined
    for slug in ETHERS_LEAVE:
        assert "ethers" not in groups(slug), slug
    # Molecules with a true ether beside their acetal stay (the brief: "unless they also have a true ether oxygen").
    for slug in ("methocarbamol", "melatonin"):
        assert "ethers" in groups(slug), slug


def test_line_4_the_rule_on_its_own():
    assert "ethers" not in functional_groups("C1OC2=CC=CC=C2O1")              # a methylenedioxy bridge alone
    assert "ethers" in functional_groups("COc1ccc2OCOc2c1")                   # and with a methoxy beside it
    assert "ethers" not in functional_groups("CC1(C)OCCO1")                   # a ketal
    assert "ethers" not in functional_groups("OC1CCCCO1")                     # a hemiacetal


# Brief lines 5 and 6: the families.
POLYSACCHARIDES = ("amylopectin", "amylose", "chitosan", "glycogen", "inulin")


@snap
@pytest.mark.parametrize("slug", POLYSACCHARIDES)
def test_line_5_a_polysaccharide_is_not_filed_as_a_sugar(slug):
    assert rec(slug)["scope_family"] == "polysaccharide"
    assert "polysaccharide" in families(slug) and "sugar" not in families(slug)


@snap
def test_line_5_n_acetylglucosamine_is_an_amino_sugar_named_without_a_hub():
    r = rec("n-acetylglucosamine")
    assert r["scope_family"] == "amino-sugar" and "sugar" not in families("n-acetylglucosamine")
    assert "amino-sugar" in {g["slug"] for g in r.get("groups_unlinked") or []}
    assert "amino-sugar" not in {c["slug"] for c in r["categories"]}
    members = {p.stem for p in MOLECULES.glob("*.json") if json.loads(p.read_text()).get("scope_family") == "amino-sugar"}
    assert members == {"glucosamine", "n-acetylglucosamine"}        # fewer than three: no page


@snap
def test_line_6_the_amine_family():
    r = rec("choline-chloride")
    assert r["scope_family"] == "quaternary-ammonium"
    assert "quaternary-ammonium" in {g["slug"] for g in r.get("groups_unlinked") or []}
    members = {p.stem for p in MOLECULES.glob("*.json")
               if json.loads(p.read_text()).get("scope_family") == "quaternary-ammonium"}
    assert members == {"choline", "choline-chloride"}                # fewer than three: named, no page
    # No family the site has is plainly supported by either record: both go to "other" (no family).
    for slug in ("trimethylamine-n-oxide", "melatonin"):
        assert rec(slug)["scope_family"] == "other" and "amine" not in families(slug), slug
    assert rec("agmatine")["scope_family"] == "amine" and "amine" in families("agmatine")


# Brief line 7: a carboxylate salt filed under "other" is a salt of an organic acid; a carbonate is not a carboxylate;
# the lone propionate anion stays.
SALTS_FROM_OTHER = ("chromium-iii-picolinate", "lithium-orotate", "magnesium-glycinate", "tartrazine", "thiomersal")
CARBONATES_STAY = ("calcium-carbonate", "magnesium-carbonate", "sodium-bicarbonate", "potassium-bicarbonate",
                   "ammonium-bicarbonate", "ammonium-carbonate")


@snap
@pytest.mark.parametrize("slug", SALTS_FROM_OTHER)
def test_line_7_a_carboxylate_salt_under_other_is_a_salt(slug):
    assert rec(slug)["scope_family"] == "organic-acid-salt" and "organic-acid-salt" in families(slug)


@snap
def test_line_7_carbonates_and_propionate_stay():
    for slug in CARBONATES_STAY:
        assert rec(slug)["scope_family"] == "other", slug
    assert rec("propionate")["scope_family"] == "organic-acid"


@snap
def test_line_7_no_carboxylate_salt_is_left_under_other():
    from rdkit import Chem
    left = [p.stem for p in MOLECULES.glob("*.json")
            if json.loads(p.read_text()).get("scope_family") == "other"
            and assemble.ruled_family(json.loads(p.read_text()), "other") != "other"]
    assert not left
    assert Chem.MolFromSmarts(assemble._CARBOXYLATE)


def test_line_7_the_rule_on_its_own():
    assert assemble.ruled_family({"isomeric_smiles": "C(C(=O)[O-])N.C(C(=O)[O-])N.[Mg+2]"}, "other") == "organic-acid-salt"
    assert assemble.ruled_family({"isomeric_smiles": "C(=O)([O-])[O-].[Ca+2]"}, "other") == "other"
    assert assemble.ruled_family({"isomeric_smiles": "C(=O)(O)[O-].[Na+]"}, "other") == "other"
    assert assemble.ruled_family({"isomeric_smiles": "CCC(=O)[O-]"}, "organic-acid") == "organic-acid"
    assert assemble.ruled_family({"isomeric_smiles": "C(=O)[O-].[Na+]"}, "other") == "organic-acid-salt"   # formate
