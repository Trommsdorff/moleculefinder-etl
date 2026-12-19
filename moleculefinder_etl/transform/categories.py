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
#                 Ruled at release C (below): the hub now uses the part's rule.
#   ethers        the oxygen is not in a three-membered ring (an epoxide is its own group): fosfomycin, scopolamine
#                 and hyoscine butylbromide left.
#   epoxides, phosphonic-acids, thioesters   NEW (fosfomycin is a phosphonic acid and an epoxide; benfotiamine an
#                 amide and a thioester). A group with fewer than three members gets no hub: the molecule's page names it
#                 without a link (assemble.NAMED_WITHOUT_HUB).
# ── Release C (2026-12-16, ../BRIEF.md; the patterns release B listed and did not change) ─────────────────────────────
#   amines        line 1: a PROTONATED primary, secondary or tertiary amine counts (agaritine's glutamyl alpha-amino group
#                 is drawn as the zwitterion's NH3+, a four-connected nitrogen the three-connected arms never saw). The
#                 protonated arms carry the neutral arms' exclusions (no nitrogen on a C=O, C=S or C=N carbon, on a
#                 sulfonyl, or on N or O); a protonated tertiary amine has three saturated carbons, as the neutral one does.
#                 NH4+ (no carbon) and a quaternary nitrogen (no hydrogen) are never amines.
#   phosphates    line 2: a phosphorus bonded to four oxygens, the drawing part `phosphate`'s rule character for character:
#                 a P-N (phosphocreatine, remdesivir: phosphoramidates) and a P-F (sodium monofluorophosphate) leave.
#   esters, carbamates  line 3: an oxygen and a nitrogen on the same C=O carbon is a carbamate, not an ester; the
#                 carbamates leave Esters (unless they also carry a true ester) and form the group "Carbamates", the part
#                 `carbamate`'s rule character for character. A carbonate (two oxygens) stays as it was (the brief: list
#                 it and leave it).
#   ethers        line 4: an oxygen on a carbon that carries another oxygen (an acetal, ketal or hemiacetal oxygen, a
#                 glycoside link, a methylenedioxy bridge) is not an ether: the part `ether`'s rule character for character.
_AMINE_H = "[NX3;H2,H1;!$(N-C=[O,S,N]);!$(N-S(=O)=O);!$(N-[#7,#8]);!a]"
_AMINE_TERTIARY = "[NX3;H0;+0;$(N([CX4])([CX4])[CX4])]"
_AMINE_H_PROTONATED = "[NX4+;H3,H2;!$(N-C=[O,S,N]);!$(N-S(=O)=O);!$(N-[#7,#8])]"
_AMINE_TERTIARY_PROTONATED = "[NX4+;H1;$(N([CX4])([CX4])[CX4])]"
# Release D (the carboxylates): any metal atom (the alkali and alkaline-earth metals, the transition metals, the
# lanthanides, and aluminium, gallium, indium, tin, thallium, lead and bismuth), and a positive ion that is no nitro
# group's or N-oxide's N+ (assemble._CATION's exclusions).
_METAL = ("[Li,Na,K,Rb,Cs,Be,Mg,Ca,Sr,Ba,Sc,Ti,V,Cr,Mn,Fe,Co,Ni,Cu,Zn,Y,Zr,Nb,Mo,Tc,Ru,Rh,Pd,Ag,Cd,"
          "La,Ce,Pr,Nd,Pm,Sm,Eu,Gd,Tb,Dy,Ho,Er,Tm,Yb,Lu,Hf,Ta,W,Re,Os,Ir,Pt,Au,Hg,Al,Ga,In,Sn,Tl,Pb,Bi]")
_CATION = "[+,+2,+3,+4;!$([N+](=O)[O-]);!$([#7+][O-])]"

FUNCTIONAL_GROUPS = {
    "alcohols": "[CX4][OX2H]",
    # The carboxyl carbon must carry a carbon or a single hydrogen (formic acid). The bare
    # [CX3](=O)[OX2H1] also matched a carbonyl carbon bonded only to oxygen or nitrogen, so
    # bicarbonate and its sodium, potassium and ammonium salts sat in /in/carboxylic-acids
    # until 2026-09-12 (feedback triage MF-3); carbonic and carbamic acid would have joined
    # them. tests/test_categories.py pins every pattern in this table.
    "carboxylic-acids": "[CX3;$([CX3H1]),$([CX3][#6])](=O)[OX2H1]",
    "amines": f"[$({_AMINE_H}),$({_AMINE_TERTIARY}),$({_AMINE_H_PROTONATED}),$({_AMINE_TERTIARY_PROTONATED})]",
    "aromatics": "c1ccccc1",
    "ketones": "[#6][CX3](=O)[#6]",
    # H1 or H2 on the carbonyl carbon (formaldehyde counts), and no O or N on it (release B).
    "aldehydes": "[CX3;H1,H2;!$(C[O,N;!$(*=*)])]=[OX1]",
    # Release C line 3: no nitrogen on the C=O carbon (that is a carbamate, below).
    "esters": "[CX3;!$(C(=O)[NX3])](=[OX1])[OX2H0][#6]",
    "amides": "[NX3][CX3;$([CX3][#6]),$([CX3H1])](=[OX1])",
    # An O-H on a benzene ring. Distinct from "alcohols", which is the aliphatic case.
    "phenols": "[OX2H][c;$(c1ccccc1)]",
    "thiols": "[#16X2H]",
    # Both oxygen neighbors must be non-carbonyl carbons, or every ester would also
    # read as an ether (the ester oxygen does bridge two carbons); not in a three-membered ring (release B); neither
    # carbon carries a second oxygen (release C line 4: an acetal, ketal, hemiacetal or methylenedioxy oxygen).
    "ethers": "[OD2;!r3]([#6;!$([#6]=[OX1]);!$([CX4]([OX2])[OX2])])[#6;!$([#6]=[OX1]);!$([CX4]([OX2])[OX2])]",
    "halogenated": "[F,Cl,Br,I;$(*[#6])]",
    # Release C line 2: all four of the phosphorus's neighbours are oxygens (no P-C, no P-N, no P-F).
    "phosphates": "[PX4](=[OX1])([OX2,OX1-])([OX2,OX1-])[OX2,OX1-]",
    "epoxides": "[#6;r3]1[OX2;r3][#6;r3]1",
    "phosphonic-acids": "[PX4](=[OX1])([#6])([OX2H1,OX1-])[OX2H1,OX1-]",
    "thioesters": "[#6][CX3](=[OX1])[SX2][#6]",
    # Release C line 3 (Garrett's ruling, 2026-12-14: its own hub, /in/carbamates). Last in the table, so no record's
    # other groups change their order.
    "carbamates": "[NX3][CX3](=[OX1])[OX2][#6]",
    # Release D line 7 (Garrett's ruling, 2026-12-16: its own hub, /in/carboxylates). The carboxylic acid's carbon (bonded
    # to carbon or hydrogen, the same arms as "carboxylic-acids"), its single-bonded oxygen carrying a negative charge or
    # bonded to a metal. The pattern finds the group; SALT_ONLY below adds the record-level half of the rule: the record
    # is a salt (line 8: a zwitterion, whose positive charge is on the same molecule, is not). After "carbamates", so no
    # record's other groups change their order.
    "carboxylates": "[CX3;$([CX3H1]),$([CX3][#6])](=[OX1])[$([OX1-]),$([OX2]" + _METAL + ")]",
}

# Groups whose pattern alone is not the whole rule: the match must also sit in a salt (is_carboxylate_salt).
SALT_ONLY = frozenset({"carboxylates"})


def is_carboxylate_salt(mol) -> bool:
    """Release D lines 7 and 8: a carboxylate group (FUNCTIONAL_GROUPS["carboxylates"]) in a record that has a separate
    positive ion or metal. A match counts when its oxygen is bonded to a metal, or when some positive ion or metal atom
    sits in a different fragment of the record (a separate ion, ``.`` in the SMILES). A zwitterion, an amino acid drawn
    as NH3+ and COO- in one molecule with no ion beside it, is not a salt. A nitro group's or an N-oxide's N+ is no
    positive ion (the same exclusions as assemble._CATION)."""
    from rdkit import Chem
    matches = mol.GetSubstructMatches(Chem.MolFromSmarts(FUNCTIONAL_GROUPS["carboxylates"]))
    if not matches:
        return False
    metal = Chem.MolFromSmarts(_METAL)
    metals = {m[0] for m in mol.GetSubstructMatches(metal)}
    cations = {m[0] for m in mol.GetSubstructMatches(Chem.MolFromSmarts(_CATION))} | metals
    frag_of = {a: i for i, frag in enumerate(Chem.GetMolFrags(mol)) for a in frag}
    for match in matches:
        oxygen = match[2]
        if any(n.GetIdx() in metals for n in mol.GetAtomWithIdx(oxygen).GetNeighbors()):
            return True
        if any(frag_of[c] != frag_of[oxygen] for c in cations):
            return True
    return False


def functional_groups(smiles: str) -> list[str]:
    """Return functional-group category slugs that match the molecule."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return []
    return [slug for slug, sm in FUNCTIONAL_GROUPS.items()
            if mol.HasSubstructMatch(Chem.MolFromSmarts(sm))
            and (slug not in SALT_ONLY or is_carboxylate_salt(mol))]
