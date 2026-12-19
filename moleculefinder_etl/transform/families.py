"""Type slug → family key (Color System Brief §2b).

A molecule's "family" is its primary kind:"type" membership, collapsed onto the brief
families that each own a hue. Several type slugs fold into one family
(nsaid+analgesic → analgesic; steroid+hormone → hormone).
The web mirrors this exact map in `lib/families.ts` (key → CSS var / hex); keep the
two in sync. Terpenes / pure hydrocarbons have no type and get no family (None) —
their all-carbon structure is the signal (brief §2b).

Release D (2026-12-18, Garrett's ruling 2026-12-16): a nucleoside and a nucleotide are not nucleobases. Each is its
own family with its own hue, and the three nucleic families own their hue outright: a record filed under one of them
(its scope family, the Scope B CSV) wears that family's hue when no type of its own gives it one, so xanthine, adenosine
and the nucleotides are colored by the family the site files them under.
"""
from __future__ import annotations

FAMILY_OF_TYPE: dict[str, str] = {
    "stimulant": "stimulant",
    "depressant": "depressant",
    "analgesic": "analgesic",
    "nsaid": "analgesic",
    "opioid": "opioid",
    "neurotransmitter": "neuro",
    "hormone": "hormone",
    "steroid": "hormone",
    "vitamin": "vitamin",
    "nucleobase": "nucleobase",
    "nucleoside": "nucleoside",
    "nucleotide": "nucleotide",
    "amino-acid": "amino",
    "amino_acid": "amino",
}

# Scope families that own a hue (release D): the record's filing decides its color when no type does.
FAMILY_OF_SCOPE_FAMILY: dict[str, str] = {
    "nucleobase": "nucleobase",
    "nucleoside": "nucleoside",
    "nucleotide": "nucleotide",
}


def family_of(categories: list[dict] | None, scope_family: str | None = None) -> str | None:
    """Primary family key from a record's categories (first kind:type that maps), else from its scope family when that
    family owns a hue (FAMILY_OF_SCOPE_FAMILY), else None."""
    for c in categories or []:
        if c.get("kind") == "type":
            fam = FAMILY_OF_TYPE.get((c.get("slug") or "").lower())
            if fam:
                return fam
    return FAMILY_OF_SCOPE_FAMILY.get((scope_family or "").strip().lower())
