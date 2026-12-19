"""Every functional-group SMARTS, pinned with molecules it must and must not match.

Each pattern becomes an /in/<slug> hub, which is a published claim about what a molecule's
structure contains. Until 2026-09-12 the carboxylic-acids pattern matched a carbonyl carbon
bonded only to oxygens, so bicarbonate and three of its salts were listed as carboxylic acids
(feedback triage MF-3). These cases are the regression net for every pattern in the table,
not only that one: a new group added to FUNCTIONAL_GROUPS fails here until it has cases.
"""
from __future__ import annotations

import pytest

from moleculefinder_etl.transform.categories import FUNCTIONAL_GROUPS, functional_groups

# slug -> ({name: SMILES that must match}, {name: SMILES that must not match})
CASES: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "alcohols": (
        {"ethanol": "CCO", "glycerol": "OCC(O)CO", "menthol": "CC(C)C1CCC(C)CC1O"},
        {"phenol": "Oc1ccccc1", "acetic acid": "CC(=O)O", "dimethyl ether": "COC",
         "acetone": "CC(C)=O"},
    ),
    "carboxylic-acids": (
        {"formic acid": "OC=O", "acetic acid": "CC(=O)O", "benzoic acid": "OC(=O)c1ccccc1",
         "ibuprofen": "CC(C)Cc1ccc(cc1)C(C)C(=O)O"},
        # The first four are the snapshot's own SMILES for the molecules that left the hub.
        {"bicarbonate": "C(=O)(O)[O-]", "sodium bicarbonate": "C(=O)(O)[O-].[Na+]",
         "potassium bicarbonate": "C(=O)(O)[O-].[K+]",
         "ammonium bicarbonate": "C(=O)(O)[O-].[NH4+]",
         "carbonic acid": "OC(=O)O", "carbamic acid": "NC(=O)O", "urea": "NC(N)=O",
         "methocarbamol": "COc1ccccc1OCC(O)COC(N)=O"},
    ),
    "amines": (
        {"methylamine": "CN", "dopamine": "NCCc1ccc(O)c(O)c1", "amphetamine": "CC(N)Cc1ccccc1",
         "trimethylamine": "CN(C)C", "diphenhydramine": "CN(C)CCOC(c1ccccc1)c1ccccc1",
         # Release C line 1: a protonated primary, secondary or tertiary amine (agaritine is the snapshot's own SMILES).
         "agaritine": "C1=CC(=CC=C1CO)NNC(=O)CC[C@@H](C(=O)[O-])[NH3+]",
         "dimethylammonium": "C[NH2+]C", "trimethylammonium": "C[NH+](C)C"},
        # Release B: an aliphatic tertiary amine counts (trimethylamine and diphenhydramine are in the positives
        # below); a quaternary ammonium ion, a sulfonamide, a guanidine and a hydrazine do not.
        {"acetamide": "CC(N)=O", "urea": "NC(N)=O",
         "caffeine": "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "choline": "C[N+](C)(C)CCO",
         "celecoxib": "CC1=CC=C(C=C1)C2=CC(=NN2C3=CC=C(C=C3)S(=O)(=O)N)C(F)(F)F",
         "creatine": "CN(CC(=O)O)C(=N)N", "hydralazine": "C1=CC=C2C(=C1)C=NN=C2NN",
         # Release C line 1: never NH4+, a quaternary nitrogen, or a protonated nitrogen on a C=O, C=S or C=N carbon,
         # on a sulfonyl, or on N or O.
         "ammonium chloride": "[NH4+].[Cl-]", "protonated amide": "CC(=O)[NH3+]",
         "protonated thioamide": "CC(=S)[NH3+]", "protonated guanidine": "NC(=N)[NH3+]",
         "protonated sulfonamide": "CS(=O)(=O)[NH3+]", "hydrazinium": "C[NH2+]N",
         "hydroxylammonium": "[NH3+]O", "trimethylamine N-oxide": "C[N+](C)(C)[O-]"},
    ),
    "aromatics": (
        {"benzene": "c1ccccc1", "toluene": "Cc1ccccc1", "aspirin": "CC(=O)Oc1ccccc1C(=O)O"},
        {"cyclohexane": "C1CCCCC1", "pyridine": "c1ccncc1", "ethanol": "CCO"},
    ),
    "ketones": (
        {"acetone": "CC(C)=O", "raspberry ketone": "CC(=O)CCc1ccc(O)cc1",
         "camphor": "CC1(C)C2CCC1(C)C(=O)C2"},
        {"acetaldehyde": "CC=O", "acetic acid": "CC(=O)O", "ethyl acetate": "CCOC(C)=O",
         "acetamide": "CC(N)=O"},
    ),
    "aldehydes": (
        {"formaldehyde": "C=O", "acetaldehyde": "CC=O", "vanillin": "COc1cc(C=O)ccc1O"},
        {"acetone": "CC(C)=O", "acetic acid": "CC(=O)O", "benzoic acid": "OC(=O)c1ccccc1",
         "ethyl acetate": "CCOC(C)=O", "formic acid": "C(=O)O", "N-methylformamide": "CNC=O"},
    ),
    "esters": (
        {"ethyl acetate": "CCOC(C)=O", "methyl salicylate": "COC(=O)c1ccccc1O",
         "aspirin": "CC(=O)Oc1ccccc1C(=O)O"},
        {"acetic acid": "CC(=O)O", "diethyl ether": "CCOCC", "acetone": "CC(C)=O",
         "acetamide": "CC(N)=O",
         # Release C line 3: a carbamate is not an ester.
         "meprobamate": "CCCC(C)(COC(=O)N)COC(=O)N", "methocarbamol": "COc1ccccc1OCC(O)COC(N)=O"},
    ),
    "carbamates": (
        {"meprobamate": "CCCC(C)(COC(=O)N)COC(=O)N", "methocarbamol": "COc1ccccc1OCC(O)COC(N)=O",
         "methyl carbamate": "COC(N)=O"},
        {"ethyl acetate": "CCOC(C)=O", "urea": "NC(N)=O", "carbamic acid": "NC(=O)O", "acetamide": "CC(N)=O",
         "dimethyl carbonate": "COC(=O)OC"},
    ),
    # Release D lines 7 and 8: a carboxylate salt (O- with a separate positive ion or metal, or O bonded to a metal);
    # never the acid, a carbonate, a lone anion, or a zwitterion (the positive charge on the same molecule).
    "carboxylates": (
        {"magnesium glycinate": "C(C(=O)[O-])N.C(C(=O)[O-])N.[Mg+2]", "sodium benzoate": "C1=CC=C(C=C1)C(=O)[O-].[Na+]",
         "sodium formate": "C(=O)[O-].[Na+]", "ammonium acetate": "CC(=O)[O-].[NH4+]",
         "zinc acetate, bonded": "CC(=O)O[Zn]OC(C)=O",
         "choline bitartrate": "C[N+](C)(C)CCO.C(C(C(=O)O)O)(C(=O)[O-])O"},
        {"acetic acid": "CC(=O)O", "propionate anion": "CCC(=O)[O-]",
         "sodium carbonate": "C(=O)([O-])[O-].[Na+].[Na+]", "sodium bicarbonate": "C(=O)(O)[O-].[Na+]",
         "glycine zwitterion": "C(C(=O)[O-])[NH3+]", "betaine": "C[N+](C)(C)CC(=O)[O-]",
         "ethyl acetate": "CCOC(C)=O", "nitro anion beside its own N+": "[O-][N+](=O)CC(=O)[O-]"},
    ),
    "amides": (
        {"acetamide": "CC(N)=O", "acetaminophen": "CC(=O)Nc1ccc(O)cc1",
         "capsaicin": "COc1cc(CNC(=O)CCCC/C=C/C(C)C)ccc1O", "N-methylformamide": "CNC=O"},
        {"urea": "NC(N)=O", "carbamic acid": "NC(=O)O", "methylamine": "CN",
         "acetic acid": "CC(=O)O"},
    ),
    "phenols": (
        {"phenol": "Oc1ccccc1", "acetaminophen": "CC(=O)Nc1ccc(O)cc1",
         "vanillin": "COc1cc(C=O)ccc1O"},
        {"benzyl alcohol": "OCc1ccccc1", "anisole": "COc1ccccc1",
         "benzoic acid": "OC(=O)c1ccccc1", "kojic acid": "C1=C(OC=C(C1=O)O)CO",
         "pyridoxine": "CC1=NC=C(C(=C1O)CO)CO"},
    ),
    "thiols": (
        {"methanethiol": "CS", "ethanethiol": "CCS", "cysteine": "NC(CS)C(=O)O"},
        {"dimethyl sulfide": "CSC", "methionine": "CSCCC(N)C(=O)O",
         "taurine": "NCCS(=O)(=O)O"},
    ),
    "ethers": (
        {"diethyl ether": "CCOCC", "anisole": "COc1ccccc1", "tetrahydrofuran": "C1CCOC1"},
        {"ethyl acetate": "CCOC(C)=O", "ethanol": "CCO", "acetic acid": "CC(=O)O", "water": "O",
         "ethylene oxide": "C1CO1",
         # Release C line 4: an acetal, ketal or hemiacetal oxygen, a glycoside link, a methylenedioxy bridge.
         "glucose (ring)": "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O", "sucrose": (
             "C([C@@H]1[C@H]([C@@H]([C@H]([C@H](O1)O[C@]2([C@H]([C@@H]([C@H](O2)CO)O)O)CO)O)O)O)O"),
         "safrole": "C=CCc1ccc2c(c1)OCO2", "acetone dimethyl ketal": "COC(C)(C)OC"},
    ),
    "halogenated": (
        {"chloroform": "ClC(Cl)Cl", "iodoform": "IC(I)I",
         "fluoxetine": "CNCCC(Oc1ccc(cc1)C(F)(F)F)c1ccccc1"},
        {"ethanol": "CCO", "benzene": "c1ccccc1", "glucose": "OCC1OC(O)C(O)C(O)C1O",
         "potassium iodide": "[K+].[I-]", "sodium hypochlorite": "[O-]Cl.[Na+]", "fluorine": "FF"},
    ),
    "phosphates": (
        {"phosphoric acid": "OP(=O)(O)O", "dimethyl phosphate": "COP(=O)(O)OC",
         "dihydrogen phosphate": "OP(=O)(O)[O-]"},
        {"triphenylphosphine": "c1ccc(cc1)P(c1ccccc1)c1ccccc1", "sulfuric acid": "OS(=O)(=O)O",
         "ethanol": "CCO", "fosfomycin": "C[C@H]1[C@H](O1)P(=O)(O)O",
         # Release C line 2: a P-N (a phosphoramidate) and a P-F are not phosphates.
         "phosphocreatine": "CN(CC(=O)O)C(=N)NP(=O)(O)O", "sodium monofluorophosphate": "[O-]P(=O)([O-])F.[Na+].[Na+]"},
    ),
    "epoxides": (
        {"ethylene oxide": "C1CO1", "fosfomycin": "C[C@H]1[C@H](O1)P(=O)(O)O"},
        {"diethyl ether": "CCOCC", "tetrahydrofuran": "C1CCOC1"},
    ),
    "phosphonic-acids": (
        {"fosfomycin": "C[C@H]1[C@H](O1)P(=O)(O)O", "glyphosate": "C(C(=O)O)NCP(=O)(O)O"},
        {"phosphoric acid": "OP(=O)(O)O", "dimethyl phosphate": "COP(=O)(O)OC"},
    ),
    "thioesters": (
        {"S-methyl thioacetate": "CC(=O)SC", "fluticasone propionate fragment": "CCC(=O)OC1CCCC1C(=O)SCF"},
        {"ethyl acetate": "CCOC(C)=O", "dimethyl sulfide": "CSC", "methanethiol": "CS"},
    ),
}

POSITIVE = [(slug, name, smi) for slug, (pos, _) in CASES.items() for name, smi in pos.items()]
NEGATIVE = [(slug, name, smi) for slug, (_, neg) in CASES.items() for name, smi in neg.items()]


def test_every_group_in_the_table_has_cases_and_no_case_names_an_unknown_group():
    assert set(CASES) == set(FUNCTIONAL_GROUPS)


@pytest.mark.parametrize("slug", sorted(FUNCTIONAL_GROUPS))
def test_at_least_two_positives_and_two_negatives(slug):
    positives, negatives = CASES[slug]
    assert len(positives) >= 2 and len(negatives) >= 2


@pytest.mark.parametrize("slug,name,smiles", POSITIVE, ids=[f"{s}+{n}" for s, n, _ in POSITIVE])
def test_the_group_matches(slug, name, smiles):
    assert slug in functional_groups(smiles), f"{name} ({smiles}) should be in {slug}"


@pytest.mark.parametrize("slug,name,smiles", NEGATIVE, ids=[f"{s}-{n}" for s, n, _ in NEGATIVE])
def test_the_group_does_not_match(slug, name, smiles):
    assert slug not in functional_groups(smiles), f"{name} ({smiles}) must not be in {slug}"


def test_the_replaced_pattern_really_did_let_these_in():
    """A guard on the reasoning: the old carboxylic-acids SMARTS matched the carbonates and the
    carbamate, so the negative cases above are load-bearing and not vacuously true."""
    from rdkit import Chem
    old = Chem.MolFromSmarts("[CX3](=O)[OX2H1]")
    for smiles in ("C(=O)(O)[O-].[Na+]", "C(=O)(O)[O-]", "OC(=O)O", "NC(=O)O"):
        assert Chem.MolFromSmiles(smiles).HasSubstructMatch(old)


def test_no_structure_is_no_groups():
    assert functional_groups("") == []
    assert functional_groups("not a smiles") == []


# ── Release B (2026-12-13): ONE rule per group. A drawing part either names the hub's group (`group:`) or is a narrower
# rule whose every match lies inside it, so a part can never light a group the molecule's hub line does not list.
PART_HUB = {"amine": "amines", "tertiary-amine": "amines", "amide": "amides", "ester": "esters", "lactone": "esters"}


def _parts_defaults():
    import yaml

    from moleculefinder_etl.transform.drawings import PARTS_YAML as PARTS_SEED
    return {d["id"]: d for d in (yaml.safe_load(PARTS_SEED.read_text()) or {}).get("defaults") or []}


# Release C (2026-12-16, brief lines 2 to 4): the carbamate, ether and phosphate parts moved from PART_HUB (narrower
# than the hub) to here (the hub's rule, character for character): the hubs now use the parts' own rules.
SHARED = {"aldehyde": "aldehydes", "phenol": "phenols", "epoxide": "epoxides", "halogen": "halogenated",
          "carboxylic-acid": "carboxylic-acids", "ketone": "ketones", "thiol": "thiols", "alcohol": "alcohols",
          "carbamate": "carbamates", "ether": "ethers", "phosphate": "phosphates"}


def test_a_shared_part_is_the_hub_rule_character_for_character():
    d = _parts_defaults()
    for part, hub in SHARED.items():
        rule = d[part].get("smarts") or FUNCTIONAL_GROUPS[d[part]["group"]]
        assert d[part].get("group", hub) == hub and rule == FUNCTIONAL_GROUPS[hub], part


def test_a_narrower_part_matches_only_inside_its_hub_group_on_every_snapshot_molecule():
    import glob
    import json
    from pathlib import Path

    from rdkit import Chem
    d = _parts_defaults()
    assert set(PART_HUB) <= set(d)
    files = sorted(glob.glob(str(Path(__file__).resolve().parents[1] / "data" / "snapshots" / "molecules" / "*.json")))
    if not files:
        pytest.skip("no snapshot")
    bad = []
    for f in files:
        smi = json.loads(Path(f).read_text()).get("isomeric_smiles")
        mol = Chem.MolFromSmiles(smi) if smi else None
        if mol is None:
            continue
        hubs = set(functional_groups(smi))
        for part, hub in PART_HUB.items():
            if mol.HasSubstructMatch(Chem.MolFromSmarts(d[part]["smarts"])) and hub not in hubs:
                bad.append(f"{Path(f).stem}: part {part} without hub {hub}")
    assert not bad, bad
