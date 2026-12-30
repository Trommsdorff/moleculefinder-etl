"""A name we chose by hand that the source stops giving is held, not a stop (brief hand-names-hold-2026-12).

THE INCIDENT. Two seeds hold a name we picked from what PubChem or Wikidata gave: the "Also called" line
(``sources/seeds/other_names.yaml``) and the name in a /vs title (``comparisons.yaml``, ``names:``). Each was checked
against this week's answer, and a name no longer in it stopped the build. PubChem and Wikidata move names every week
with no commit of ours (2026-12-28), so an outside edit could stop Monday's refresh.

THE RULE, for a hand-chosen name the record no longer carries:

* it SHIPPED last week (that page showed it): the build goes on and keeps showing it, and it is HELD: a line in the log,
  a section of the weekly summary, and a row in the committed ``data/seed/names_held.json`` with the date it was first
  missed. It leaves the file when the source gives it again or the seed no longer chooses it.
* it did NOT ship before: it STOPS the build, because it is a typing mistake of ours.

Every other check on these names still stops (the do-not-use list, a dash, a name no read kept): those are our own
decisions, not an outside edit.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..config import SEED_DIR

HELD_FILE = SEED_DIR / "names_held.json"
OTHER_NAMES, PAIR_NAMES = "other_names.yaml", "comparisons.yaml"
HEADINGS = {OTHER_NAMES: "Also called names held", PAIR_NAMES: "Compare title names held"}


def read(path: Path | None = None) -> list[dict]:
    """The names held by the last run; empty when none or unreadable."""
    try:
        data = json.loads((path or HELD_FILE).read_text())
    except (OSError, ValueError):
        return []
    return [h for h in data if isinstance(h, dict)] if isinstance(data, list) else []


def _key(h: dict) -> tuple:
    return (h.get("seed"), h.get("page"), h.get("slug"), str(h.get("name")).casefold())


def record(seed: str, held: list[dict], today: str, path: Path | None = None) -> list[dict]:
    """Write ``seed``'s held names into the committed file, the other seed's rows left as they are, and return them.
    ``held`` items are {"page", "slug", "name"}; ``since`` is the date the name was first missed: the one already on
    file, else ``today``."""
    path = path or HELD_FILE
    before = read(path)
    since = {_key(h): h.get("since") for h in before}
    mine = [{"seed": seed, **h} for h in held]
    for h in mine:
        h["since"] = since.get(_key(h)) or today
    rows = sorted([h for h in before if h.get("seed") != seed] + mine, key=lambda h: tuple(str(k) for k in _key(h)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    return sorted(mine, key=lambda h: (h["page"], h["slug"], h["name"]))


def report_line(h: dict) -> str:
    """One held name, as the log and the run summary print it."""
    return (f"{h['slug']}: \"{h['name']}\" on {h['page']}, chosen by hand ({h['seed']}), first missed {h['since']}. "
            "The source no longer gives it; the page keeps showing it.")
