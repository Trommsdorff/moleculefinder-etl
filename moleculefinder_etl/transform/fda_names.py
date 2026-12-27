"""Every medicine page's title beside the FDA's preferred substance name (brief queue-text-b-2026-12 item 9).

Garrett's rule (2026-12-15 and 12-19): a medicine is titled by its US name. The FDA's UNII table holds one preferred name
per substance, and the build already writes which of its codes are which page, and how, to ``data/seed/unii_index.json``
(``products.unii_index``), so the two are compared without a request. A page is joined to the FDA's names by code, never by
name, and only by the codes that ARE its molecule (``products.DIRECT_HOWS``): a salt or a hydrate reaches a page by the
parent rule, and its name is set aside.

This only LISTS. A title moves by a person's ruling (``seeds/title_changes.yaml``), never because this found a difference.
"""
from __future__ import annotations

import re

from .medicine_status import MEDICINE_BUCKETS
from .products import DIRECT_HOWS

# Words that say which form of the substance a row is (the salt, the water). Set aside on both sides, so "Theophylline" and
# "THEOPHYLLINE ANHYDROUS" are the same name.
FORM_WORDS = frozenset({
    "anhydrous", "monohydrate", "dihydrate", "trihydrate", "hemihydrate", "hydrate", "hydrochloride", "dihydrochloride",
    "hydrobromide", "sodium", "disodium", "potassium", "calcium", "magnesium", "sulfate", "phosphate", "maleate", "tartrate",
    "bitartrate", "citrate", "acetate", "mesylate", "besylate", "tosylate", "fumarate", "succinate", "unspecified", "form"})


def _words(name: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", name.replace("\u03b1", "alpha").replace("\u03b2", "beta").casefold())


def same_name(a: str, b: str) -> bool:
    """The same name but for letter case, punctuation and the words that only say which form it is."""
    wa, wb = _words(a), _words(b)
    if wa == wb:
        return True
    ca, cb = ([w for w in ws if w not in FORM_WORDS] for ws in (wa, wb))
    return bool(ca) and ca == cb


def is_medicine(rec: dict) -> bool:
    """A page in one of the two medicine categories, or one filed elsewhere that carries a medicine's licence record or
    status line or is an active ingredient on a label here (adrenaline is filed under the body's own molecules)."""
    return (rec.get("scope_bucket") in MEDICINE_BUCKETS or bool(rec.get("approval")) or bool(rec.get("medicine_status"))
            or any(p.get("role") == "active" for p in rec.get("products") or []))


def compare(records: list[dict], uniis: dict[str, dict]) -> tuple[dict[str, list], list[str]]:
    """({slug: [title, [the FDA's names]]} for each medicine page none of whose FDA names is its title, [the medicine
    pages the FDA's table has no row of their own for]). ``uniis`` is ``unii_index.json``'s map of code to
    {slug, how, name}."""
    names: dict[str, set[str]] = {}
    for e in uniis.values():
        if e["how"] in DIRECT_HOWS and e.get("name"):
            names.setdefault(e["slug"], set()).add(e["name"])
    medicines = sorted((r for r in records if is_medicine(r)), key=lambda r: r["slug"])
    differs = {r["slug"]: [r["title"], sorted(names[r["slug"]])] for r in medicines
               if r["slug"] in names and not any(same_name(r["title"], n) for n in names[r["slug"]])}
    return differs, [r["slug"] for r in medicines if r["slug"] not in names]
