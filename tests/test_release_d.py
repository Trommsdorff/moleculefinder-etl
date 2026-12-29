"""Release D (2026-12-18; Cowork's brief on Garrett's rulings of 2026-12-16, the folder's BRIEF.md; the moves are listed
in its CHANGES.md): nucleotides and nucleosides are not nucleobases; a Carboxylates group; chitosan out of Carbamates.

Each rule is held here on the snapshot the build writes, molecule by molecule, so a molecule that would join or leave
a family or a group fails here until it is named.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from moleculefinder_etl.transform import assemble, categories, families
from moleculefinder_etl.transform.categories import FUNCTIONAL_GROUPS, functional_groups

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
SNAPSHOT = MOLECULES.exists()
snap = pytest.mark.skipif(not SNAPSHOT, reason="no snapshot")


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


def records() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted(MOLECULES.glob("*.json"))}


def hub_kinds(r: dict) -> dict[str, str]:
    return {c["slug"]: c.get("kind") for c in r.get("categories") or []}


def unlinked(r: dict) -> set[str]:
    return {g["slug"] for g in r.get("groups_unlinked") or []}


def members(scope_family: str) -> set[str]:
    return {s for s, r in records().items() if r.get("scope_family") == scope_family}


# ── Brief lines 1 to 5: the nucleic families ──────────────────────────────────────────────────────────────────────────
NUCLEOBASES = {"adenine", "guanine", "cytosine", "thymine", "uracil", "xanthine"}
NUCLEOSIDES = {"adenosine"}
NUCLEOTIDES = {"adenosine-monophosphate", "adenosine-diphosphate", "adenosine-triphosphate", "guanosine-triphosphate",
               "disodium-inosinate", "nicotinamide-adenine-dinucleotide", "flavin-adenine-dinucleotide",
               "nicotinamide-mononucleotide"}


@snap
def test_line_1_the_nucleobase_family_is_the_six_bases_and_nothing_else():
    assert members("nucleobase") == NUCLEOBASES
    hub = {s for s, r in records().items() if hub_kinds(r).get("nucleobase") == "family"}
    assert hub == NUCLEOBASES                                   # /in/nucleobase keeps its address, six rows


@snap
def test_line_2_adenosine_is_the_one_nucleoside_named_without_a_hub():
    assert members("nucleoside") == NUCLEOSIDES
    r = rec("adenosine")
    assert "nucleoside" in unlinked(r) and "nucleoside" not in hub_kinds(r)
    assert "nucleobase" not in hub_kinds(r)
    assert ("family", "nucleoside") in assemble.NAMED_WITHOUT_HUB


@snap
def test_line_3_the_nucleotide_family_and_its_hub():
    assert members("nucleotide") == NUCLEOTIDES
    hub = {s for s, r in records().items() if hub_kinds(r).get("nucleotide") == "family"}
    assert hub == NUCLEOTIDES                                   # /in/nucleotide, eight rows
    name = {c["name"] for r in records().values() for c in r["categories"] if c["slug"] == "nucleotide"}
    assert name == {"Nucleotides"}
    for slug in NUCLEOTIDES:
        assert "nucleobase" not in hub_kinds(rec(slug)), slug


@snap
def test_line_4_purine_is_the_parent_ring_and_has_no_family():
    r = rec("purine")
    assert r["scope_family"] == "other" and r["family"] is None
    assert not any(c.get("kind") == "family" for c in r["categories"]) and not unlinked(r)


def test_line_5_each_family_owns_a_color_and_a_phrase():
    phrases = assemble._phrases()["families"]
    assert phrases["nucleoside"] == {"article": "a", "phrase": "nucleoside", "hub": "Nucleosides"}
    assert phrases["nucleotide"] == {"article": "a", "phrase": "nucleotide", "hub": "Nucleotides"}
    assert families.FAMILY_OF_TYPE["nucleoside"] == "nucleoside"
    assert families.FAMILY_OF_TYPE["nucleotide"] == "nucleotide"
    assert families.family_of([], "nucleotide") == "nucleotide"
    assert families.family_of([], "nucleoside") == "nucleoside"
    assert families.family_of([], "other") is None
    # A type still decides first (adenine's curated type).
    assert families.family_of([{"kind": "type", "slug": "vitamin"}], "nucleotide") == "vitamin"


@snap
def test_line_5_the_records_wear_their_family_color():
    for slug in NUCLEOBASES:
        assert rec(slug)["family"] == "nucleobase", slug
    assert rec("adenosine")["family"] == "nucleoside"
    for slug in NUCLEOTIDES:
        assert rec(slug)["family"] == "nucleotide", slug


@snap
def test_line_5_and_6_the_padded_sentence_names_the_right_family():
    assert rec("adenosine")["description"].endswith(
        "Adenosine (C10H13N5O4, 267 g/mol) is a nucleoside that occurs naturally in the human body.")
    assert rec("adenosine-triphosphate")["description"].endswith(
        "Adenosine triphosphate (C10H16N5O13P3, 507 g/mol) is a nucleotide that occurs naturally in the human body.")
    assert rec("adenosine-diphosphate")["description"].endswith(
        "Adenosine diphosphate (C10H15N5O10P2, 427 g/mol) is a nucleotide that occurs naturally in the human body.")


@snap
def test_line_6_no_record_but_a_base_is_called_a_nucleobase():
    called = {s for s, r in records().items() if "is a nucleobase" in (r.get("description") or "")}
    assert called <= NUCLEOBASES
    for slug in NUCLEOSIDES | NUCLEOTIDES | {"purine"}:
        r = rec(slug)
        assert "nucleobase" not in (r.get("description") or "").lower(), slug
        assert "nucleobase" not in hub_kinds(r), slug


# ── Brief lines 7 to 9: Carboxylates ──────────────────────────────────────────────────────────────────────────────────
CARBOXYLATES = {
    "bismuth-subsalicylate", "calcium-acetate", "calcium-beta-hydroxy-beta-methylbutyrate", "calcium-citrate",
    "calcium-gluconate", "calcium-oxalate", "chromium-iii-picolinate", "lithium-orotate", "magnesium-citrate",
    "magnesium-glycinate", "magnesium-l-threonate", "magnesium-stearate", "monosodium-glutamate",
    "potassium-bitartrate", "potassium-citrate", "potassium-sodium-tartrate", "potassium-sorbate", "sodium-acetate",
    "sodium-benzoate", "tartrazine", "thimerosal", "trisodium-citrate",
}
# Line 8: a carboxylate group whose positive charge is on the same molecule (a zwitterion), no separate ion: not a
# carboxylate salt. Listed with the groups each has, unchanged by this release (the brief: leave its groups as they are).
ZWITTERIONS: dict[str, set[str]] = {
    "acetylcarnitine": {"esters"},
    "agaritine": {"alcohols", "amides", "amines", "aromatics"},
    "arginine": {"amines"},
    "betanin": {"alcohols", "amines", "aromatics", "carboxylic-acids", "phenols"},
    "carnitine": {"alcohols"},
    "ceftazidime": {"amides", "amines", "carboxylic-acids"},
    "ergothioneine": set(),
    "meldonium": set(),
    "s-adenosyl-methionine": {"alcohols", "amines", "ethers"},
    "trimethylglycine": set(),
}


def _groups(r: dict) -> set[str]:
    return {c["slug"] for c in r.get("categories") or [] if c.get("kind") == "functional_group"} | \
           {g["slug"] for g in r.get("groups_unlinked") or [] if g.get("kind") == "functional_group"}


@snap
def test_line_7_the_carboxylates_are_exactly_these():
    have = {s for s, r in records().items() if "carboxylates" in _groups(r)}
    assert have == CARBOXYLATES
    assert len(have) >= 3                                       # a hub, /in/carboxylates
    for slug in CARBOXYLATES:
        c = next(c for c in rec(slug)["categories"] if c["slug"] == "carboxylates")
        assert c["kind"] == "functional_group" and c["name"] == "Carboxylates"


@snap
def test_line_7_the_carboxylic_acid_rule_does_not_change():
    assert FUNCTIONAL_GROUPS["carboxylic-acids"] == "[CX3;$([CX3H1]),$([CX3][#6])](=O)[OX2H1]"
    assert list(FUNCTIONAL_GROUPS).index("carboxylates") == len(FUNCTIONAL_GROUPS) - 1   # after the others: no reorder


@snap
def test_line_8_zwitterions_are_not_carboxylate_salts_and_keep_their_groups():
    from rdkit import Chem
    pat = Chem.MolFromSmarts(FUNCTIONAL_GROUPS["carboxylates"])
    found = {}
    for s, r in records().items():
        smi = r.get("isomeric_smiles")
        mol = Chem.MolFromSmiles(smi) if smi else None
        if mol is None or not mol.HasSubstructMatch(pat) or categories.is_carboxylate_salt(mol):
            continue
        if any(a.GetFormalCharge() > 0 for a in mol.GetAtoms()):
            found[s] = _groups(r)
    assert found == ZWITTERIONS


def test_line_8_the_rule_on_its_own():
    assert "carboxylates" not in functional_groups("C(C(=O)[O-])[NH3+]")                     # glycine, zwitterion
    assert "carboxylates" not in functional_groups("C[N+](C)(C)CC(=O)[O-]")                  # betaine
    assert "carboxylates" in functional_groups("C(C(=O)[O-])[NH3+].[Na+].[Cl-]")              # with a separate ion
    assert "carboxylates" in functional_groups("C(C(=O)[O-])N.C(C(=O)[O-])N.[Mg+2]")          # magnesium glycinate


@snap
def test_line_9_magnesium_glycinate_and_magnesium_citrate_share_the_group():
    assert "carboxylates" in _groups(rec("magnesium-glycinate")) & _groups(rec("magnesium-citrate"))


# ── Brief line 10: chitosan ───────────────────────────────────────────────────────────────────────────────────────────
CARBAMATES = {"albendazole", "carisoprodol", "cefuroxime", "eszopiclone", "linezolid", "loratadine", "meprobamate",
              "methocarbamol", "ritonavir", "rivaroxaban", "solifenacin", "zopiclone"}


@snap
def test_line_10_chitosan_takes_its_groups_from_its_glucosamine_unit():
    r = rec("chitosan")
    fgs = [c for c in r["categories"] if c.get("kind") == "functional_group"]
    assert {c["slug"] for c in fgs} == {"alcohols", "amines"}
    # Brief PASTED-1 (2026-12-20): the drawing is now the glucosamine repeat unit (the ruling's own SMILES), which has no
    # carbamate; PubChem's nine-unit record with its methyl carbamate end is no longer drawn. The groups stay as ruled,
    # and since brief queue-text-b-2026-12 item 5 they are marked as every other polymer's are: matched on that unit.
    assert all(c.get("from") == "repeat_unit" for c in fgs)
    from rdkit import Chem
    unit = r["structure_repeat_unit"]
    assert unit and not r.get("structure_svg") and not r.get("isomeric_smiles")
    assert not Chem.MolFromSmiles(unit["smiles"]).HasSubstructMatch(Chem.MolFromSmarts(FUNCTIONAL_GROUPS["carbamates"]))


@snap
def test_line_10_twelve_carbamates_remain():
    have = {s for s, r in records().items() if "carbamates" in _groups(r)}
    assert have == CARBAMATES and len(have) == 12


def test_line_10_the_ruling_has_its_reason_and_reads_as_glucosamine():
    import yaml
    seed = yaml.safe_load(assemble.GROUP_RULINGS.read_text())["groups_from"]
    assert set(seed) == {"chitosan"}
    assert "carbamate" in seed["chitosan"]["reason"]
    smiles = assemble.group_ruling_smiles("chitosan")
    assert set(functional_groups(smiles)) == {"alcohols", "amines"}
    assert assemble.group_ruling_smiles("chitin") is None
