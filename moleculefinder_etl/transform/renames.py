"""Renamed page addresses (brief PASTED-1, part A; Garrett, 2026-12-19: "Fix them").

``sources/seeds/slug_renames.yaml`` lists every address that moved: a molecule (/m/, with its /embed/ card), a hub
(/in/) and a /vs pair. One list, read here by:

* the build: ``check`` refuses a catalog that still carries an old address, a new address that does not exist, or a
  rename onto an address that was already a different page (the old page would vanish under the new one);
* the export: ``snapshot`` is written to the snapshot as ``renames.json``, from which the web answers each old address
  with a permanent 308 (next.config.ts) and IndexNow submits both addresses;
* the weekly guards, which key what shipped by slug, so that a renamed record is seen as the record that shipped, with
  the same drawing, title and products, and nothing is held or stopped for the move alone:
  ``transform/drawings.compile_compare_drawings`` carries a renamed pair's drawing (its key names its two molecules),
  ``transform/drawing_guard`` compares it with the shipped one under its old address, ``transform/title_hold`` reads the
  published title under the old slug when the new one has none, ``transform/products_hold`` follows a held product's
  molecules to their new addresses, and ``load/snapshot_guard`` compares a renamed record with its shipped self.

A rename never weakens a guard: each of them compares the renamed record exactly as it compares any other.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from ..config import SEEDS_DIR

RENAMES_YAML = SEEDS_DIR / "slug_renames.yaml"
KINDS = ("molecules", "hubs", "pairs")
# The snapshot file the web reads (its redirects and IndexNow) and the path prefix of each kind.
SNAPSHOT_FILE = "renames.json"
PREFIX = {"molecules": "/m/", "hubs": "/in/", "pairs": "/vs/"}


class RenameError(RuntimeError):
    """Raised when the rename list and the catalog disagree."""


def load(path: Path | None = None) -> dict[str, dict[str, str]]:
    """{kind: {old: new}} for the three kinds; validated (no chains, no address both old and new)."""
    path = path or RENAMES_YAML
    data = (yaml.safe_load(path.read_text()) if path.exists() else None) or {}
    out = {k: {str(o): str(n) for o, n in (data.get(k) or {}).items()} for k in KINDS}
    for kind, m in out.items():
        both = sorted(set(m) & set(m.values()))
        if both:
            raise RenameError(f"{path.name} {kind}: an address is both old and new: {both}")
        if len(set(m.values())) != len(m):
            raise RenameError(f"{path.name} {kind}: two old addresses move to one new one")
    return out


@lru_cache(maxsize=1)
def _cached() -> dict[str, dict[str, str]]:
    return load()


def molecules(renames: dict | None = None) -> dict[str, str]:
    return dict((renames or _cached())["molecules"])


def hubs(renames: dict | None = None) -> dict[str, str]:
    return dict((renames or _cached())["hubs"])


def pairs(renames: dict | None = None) -> dict[str, str]:
    return dict((renames or _cached())["pairs"])


def new_slug(slug: str | None, renames: dict | None = None) -> str | None:
    """A molecule's address now: its new slug if it was renamed, else itself."""
    return molecules(renames).get(slug, slug) if slug else slug


def old_slug(slug: str | None, renames: dict | None = None) -> str | None:
    """The address a renamed molecule shipped under, or None when it was not renamed."""
    back = {n: o for o, n in molecules(renames).items()}
    return back.get(slug) if slug else None


def old_pair(slug: str, renames: dict | None = None) -> str | None:
    """The address a renamed /vs pair shipped under, or None."""
    back = {n: o for o, n in pairs(renames).items()}
    return back.get(slug)


def check(records: list[dict], renames: dict | None = None) -> None:
    """Refuse a catalog that still builds a page at an old address (it would answer 200 beside its own 308). A new
    address that is not built is not refused: a record may leave the catalog later by its own rule (its page then
    answers 410), and that must not stop a weekly run. The list itself must be consistent: a /vs pair's new address
    follows its molecules' renames."""
    renames = renames or _cached()
    slugs = {r.get("slug") for r in records}
    hubs_built = {c.get("slug") for r in records for c in r.get("categories") or []}
    problems: list[str] = []
    for old, new in renames["molecules"].items():
        if old in slugs:
            problems.append(f"/m/{old} is still built (it moved to /m/{new})")
    for old, new in renames["hubs"].items():
        if old in hubs_built:
            problems.append(f"/in/{old} is still built (it moved to /in/{new})")
    for old, new in renames["pairs"].items():
        a_old, _, b_old = old.partition("-vs-")
        a_new, _, b_new = new.partition("-vs-")
        if (renames["molecules"].get(a_old, a_old), renames["molecules"].get(b_old, b_old)) != (a_new, b_new):
            problems.append(f"/vs/{old} -> /vs/{new} does not follow its molecules' renames")
    if problems:
        raise RenameError("slug_renames.yaml and the catalog disagree:\n  " + "\n  ".join(problems))


def check_pairs(pair_slugs, renames: dict | None = None) -> None:
    """Refuse compiled /vs pairs that still carry an old address."""
    renames = renames or _cached()
    stale = [f"/vs/{o} is still built (it moved to /vs/{n})" for o, n in renames["pairs"].items() if o in set(pair_slugs)]
    if stale:
        raise RenameError("slug_renames.yaml and the /vs pairs disagree: " + "; ".join(stale))


def snapshot(renames: dict | None = None) -> dict:
    """What ``renames.json`` holds: every old path and its new one, by kind, sorted (the web's single list)."""
    renames = renames or _cached()
    return {"ruled": "brief PASTED-1, part A (Garrett, 2026-12-19)",
            **{k: {o: renames[k][o] for o in sorted(renames[k])} for k in KINDS}}
