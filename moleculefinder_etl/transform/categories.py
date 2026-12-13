"""Categories & memberships: functional groups (SMARTS), curated foods/classes."""
from __future__ import annotations

# Functional-group SMARTS. Each one becomes a computed kind:"functional_group"
# membership and therefore its own /in/<slug> hub, so the set is chosen for what a
# reader would recognize, not for exhaustive coverage of organic chemistry.
#
# The first five shipped from M1. The rest were added 2026-09 (build plan phase 3):
# they are the groups that most often name a smell, a taste or a hazard, and they
# cost nothing but a substructure match over data already in the snapshot.
# ── The release B audit (2026-12-13, ../RELEASE-B-HUBS-AND-GROUPS-PROMPT.md section 2): ONE rule per group ────────────
# Each pattern below is the one definition of its group: the /in hub and the molecule's "Chemical groups" line read it,
# and a drawing part for the same group (seeds/structure_parts.yaml) either names it (`group:`) or is a NARROWER rule
# whose every match lies inside this one (tests/test_categories.py sweeps the snapshot: a part can never light a group
# its molecule is not filed under). What the audit ruled, and why:
#   amines        Garrett's ruling 6: no nitrogen on a C=O, C=S or C=N carbon (amide, thioamide, guanidine, amidine),
#                 on a sulfonyl (sulfonamide), on N or O (hydrazine, hydroxylamine), and no ring aromatic nitrogen (24
#                 left the H1/H2 test, celecoxib among them); PLUS the aliphatic tertiary amines, a nitrogen with no
#                 hydrogen bonded to three saturated carbons (the drawing part `tertiary-amine`'s rule; 98 joined the
#                 test, 94 of them new to the hub). A quaternary ammonium ion (four carbons, a permanent charge: choline,
#                 ipratropium) is never an amine: every arm asks for a three-connected, uncharged nitrogen.
#   phenols       an O-H on a benzene ring (the part `phenol`'s rule): six left (kojic acid, maltol, ethyl maltol on a
#                 pyranone; creatinine; pyridoxine and pyridoxal phosphate on a pyridine).
#   halogenated   a halogen bonded to carbon (the part `halogen`'s rule): every halide salt, hypochlorite, a halide
#                 ligand on a metal, a P-F and elemental halogen left.
#   aldehydes     the C=O carbon carries no O or N (the part `aldehyde`'s rule, fix-2026-12-12.md q1fbb58): formic acid
#                 and benfotiamine's formamide left.
#   amides        a formamide (N-CHO) is an amide: benfotiamine joined.
#   phosphates    the phosphorus is bonded to no carbon (fosfomycin and glyphosate are phosphonic acids). Narrower than
#                 the part `phosphate` (all four neighbours oxygens), which also leaves out a P-N and a P-F: not ruled,
#                 so the hub keeps phosphocreatine, remdesivir and sodium monofluorophosphate (RELEASE-B-REPORT.md).
#   ethers        the oxygen is not in a three-membered ring (an epoxide is its own group): fosfomycin, scopolamine
#                 and hyoscine butylbromide left.
#   epoxides, phosphonic-acids, thioesters   NEW (fosfomycin is a phosphonic acid and an epoxide; benfotiamine an
#                 amide and a thioester). A group with fewer than three members gets no hub: the molecule's page names it
#                 without a link (assemble.NAMED_WITHOUT_HUB).
_AMINE_H = "[NX3;H2,H1;!$(N-C=[O,S,N]);!$(N-S(=O)=O);!$(N-[#7,#8]);!a]"
_AMINE_TERTIARY = "[NX3;H0;+0;$(N([CX4])([CX4])[CX4])]"

FUNCTIONAL_GROUPS = {
    "alcohols": "[CX4][OX2H]",
    # The carboxyl carbon must carry a carbon or a single hydrogen (formic acid). The bare
    # [CX3](=O)[OX2H1] also matched a carbonyl carbon bonded only to oxygen or nitrogen, so
    # bicarbonate and its sodium, potassium and ammonium salts sat in /in/carboxylic-acids
    # until 2026-09-12 (feedback triage MF-3); carbonic and carbamic acid would have joined
    # them. tests/test_categories.py pins every pattern in this table.
    "carboxylic-acids": "[CX3;$([CX3H1]),$([CX3][#6])](=O)[OX2H1]",
    "amines": f"[$({_AMINE_H}),$({_AMINE_TERTIARY})]",
    "aromatics": "c1ccccc1",
    "ketones": "[#6][CX3](=O)[#6]",
    # H1 or H2 on the carbonyl carbon (formaldehyde counts), and no O or N on it (release B).
    "aldehydes": "[CX3;H1,H2;!$(C[O,N;!$(*=*)])]=[OX1]",
    "esters": "[CX3](=[OX1])[OX2H0][#6]",
    "amides": "[NX3][CX3;$([CX3][#6]),$([CX3H1])](=[OX1])",
    # An O-H on a benzene ring. Distinct from "alcohols", which is the aliphatic case.
    "phenols": "[OX2H][c;$(c1ccccc1)]",
    "thiols": "[#16X2H]",
    # Both oxygen neighbors must be non-carbonyl carbons, or every ester would also
    # read as an ether (the ester oxygen does bridge two carbons); not in a three-membered ring (release B).
    "ethers": "[OD2;!r3]([#6;!$([#6]=[OX1])])[#6;!$([#6]=[OX1])]",
    "halogenated": "[F,Cl,Br,I;$(*[#6])]",
    "phosphates": "[PX4;!$(P[#6])](=[OX1])([OX2,OX1-])[OX2,OX1-]",
    "epoxides": "[#6;r3]1[OX2;r3][#6;r3]1",
    "phosphonic-acids": "[PX4](=[OX1])([#6])([OX2H1,OX1-])[OX2H1,OX1-]",
    "thioesters": "[#6][CX3](=[OX1])[SX2][#6]",
}


def functional_groups(smiles: str) -> list[str]:
    """Return functional-group category slugs that match the molecule."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return []
    return [slug for slug, sm in FUNCTIONAL_GROUPS.items()
            if mol.HasSubstructMatch(Chem.MolFromSmarts(sm))]
