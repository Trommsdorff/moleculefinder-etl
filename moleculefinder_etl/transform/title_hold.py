"""A refresh never changes a molecule page's title unseen (the weekly-failure brief of 2026-12-08, section A).

THE INCIDENT. Monday 2026-12-07's refresh would have changed four frozen titles: cannabidiol "(CBD)", dihydrotestosterone
"(DHT)", lenacapavir "(Sunlenca)" and pembrolizumab "(Keytruda)" lost their parenthetical, because Wikidata editors had
removed those aliases on 2026-11-25 (aged past the 7-day rule by the 12-07 run, so they shipped, as that rule intends).
Nothing in the run looked at titles: the data PR stopped only because a web test happened to pin orforglipron's names
answer. Titles are frozen character for character through the redesign's Search Console read (moleculefinder/CLAUDE.md),
and an upstream edit must not move one.

THE RULE. ``data/seed/titles_shipped.json`` holds, per molecule slug, the two record fields a page title is made from,
``title`` (also the H1) and ``title_synonym`` (the parenthetical; web lib/titles.ts moleculeTitle), as published. It was
written on 2026-12-08 from the live site's snapshot (web main 199b7fe), not from the ETL's own last snapshot, because the
ETL commits a refresh before the web has published it (on 2026-12-08 the ETL's main carried the unpublished 12-07 data).
Each run, after the names ledger has chosen the parenthetical:

* a molecule whose ``title`` and ``title_synonym`` equal its entry (the parenthetical compared as the page prints it, its
  first ASCII letter raised) is unchanged;
* a CHANGE ships only when a person decided it: the shipped parenthetical is a name a seed has ruled out (the do-not-use
  list, ``synonym_do_not_use.yaml``, or a name the names ledger DROPPED: at the freeze release (2026-12-13) Ceftin and
  Mothballs left their titles this way), or ``sources/seeds/title_changes.yaml`` lists the slug with
  exactly the new title and parenthetical and who ruled it;
* any other change is HELD: the record keeps the published title and parenthetical, the log says so, the run summary has
  a section "Titles held", and ``data/seed/titles_held.json`` lists each. Never a stop: an outside edit must not break
  Monday, and the page keeps its title until a person decides. The held parenthetical also goes back FIRST on the two
  name lines the page prints under its title (first is where the title's name always stands): the line under the H1
  (``display_synonyms``, at most four names; the web's verify-snapshot check 11 requires the parenthetical on it, which
  stopped the first catch-up of 2026-12-08) and "Also called" (``also_called``, when the names ledger keeps the name);
* a molecule new to the catalog takes its computed title, and joins the file.

An entry is never removed (a molecule leaving the catalog keeps its line; the file only grows), and an allowed change
updates the entry, so the file is always the titles the site publishes.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import yaml

from ..config import SEED_DIR, SEEDS_DIR
from . import renames

log = logging.getLogger("mfetl")

SHIPPED_FILE = SEED_DIR / "titles_shipped.json"
HELD_FILE = SEED_DIR / "titles_held.json"
CHANGES_FILE = SEEDS_DIR / "title_changes.yaml"
FIELDS = ("title", "title_synonym")


def _cap(s):
    """As the page prints a parenthetical (web lib/titles.ts capitalise): only an ASCII first letter is raised."""
    if not s:
        return None
    return s[0].upper() + s[1:] if "a" <= s[0] <= "z" else s


def visible(rec: dict) -> tuple:
    return (rec.get("title"), _cap(rec.get("title_synonym")))


def read_shipped(path: Path | None = None) -> dict[str, dict]:
    try:
        data = json.loads((path or SHIPPED_FILE).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_changes(path: Path | None = None) -> dict[str, dict]:
    try:
        data = yaml.safe_load((path or CHANGES_FILE).read_text()) or {}
    except OSError:
        return {}
    if not isinstance(data, dict):
        raise SystemExit(f"{CHANGES_FILE.name}: expected a map of slug to {{title, title_synonym, ruled}}")
    for slug, e in data.items():
        if not isinstance(e, dict) or "title" not in e or "title_synonym" not in e or not e.get("ruled"):
            raise SystemExit(f"{CHANGES_FILE.name}: {slug}: each entry needs title, title_synonym and ruled")
    return data


def ruled_out(slug: str, name, ledger=None, do_not_use=None) -> bool:
    """True when a seed has decided the shipped parenthetical may not be shown: the do-not-use list or a ledger drop."""
    if not name:
        return False
    from . import assemble, names_ledger
    skip = assemble.synonym_do_not_use() if do_not_use is None else do_not_use
    if name.casefold() in skip:
        return True
    ledger = ledger if ledger is not None else names_ledger.load()
    return ledger.status(slug, name) == names_ledger.DROPPED


def _first(names, name: str, cap: int | None = None) -> list[str]:
    """``name`` first on a line, an existing entry of it (compared case-insensitively) taken off, the line cut to ``cap``."""
    rest = [n for n in (names or []) if str(n).casefold() != name.casefold()]
    out = [name, *rest]
    return out[:cap] if cap else out


def _keep_on_lines(rec: dict, ledger=None) -> None:
    """A held parenthetical stays on the page's name lines, as published (see THE RULE)."""
    name = rec.get("title_synonym")
    if not name:
        return
    from . import assemble, names_ledger
    rec["display_synonyms"] = _first(rec.get("display_synonyms"), name, assemble.DISPLAY_SYNONYMS_MAX)
    ledger = ledger if ledger is not None else names_ledger.load()
    if isinstance(rec.get("also_called"), list) and ledger.kept(rec["slug"], name):
        rec["also_called"] = _first(rec["also_called"], name)


def hold(records: list[dict], shipped: dict[str, dict] | None = None, changes: dict[str, dict] | None = None,
         ledger=None, do_not_use=None) -> tuple[list[dict], dict[str, dict]]:
    """Apply the rule in place. Returns (held, the new shipped map); each held item is
    {"slug", "shipped": [title, synonym], "computed": [title, synonym]}."""
    shipped = dict(read_shipped() if shipped is None else shipped)
    changes = load_changes() if changes is None else changes
    held: list[dict] = []
    for rec in records:
        slug = rec.get("slug")
        if not slug:
            continue
        old = shipped.get(slug)
        if old is None and renames.old_slug(slug) in shipped:
            # A renamed record (brief PASTED-1, 2026-12-20; seeds/slug_renames.yaml): the title it published under its
            # old address is its published title, held exactly as any other.
            old = shipped[renames.old_slug(slug)]
        if old is None:
            shipped[slug] = {f: rec.get(f) for f in FIELDS}
            continue
        if visible(rec) == visible(old):
            continue
        ch = changes.get(slug)
        allowed = (ch is not None and ch.get("title") == rec.get("title")
                   and _cap(ch.get("title_synonym")) == _cap(rec.get("title_synonym")))
        if not allowed and rec.get("title") == old.get("title"):
            allowed = ruled_out(slug, old.get("title_synonym"), ledger, do_not_use)
        if allowed:
            log.info("  titles: %s changed as ruled: %r -> %r", slug, visible(old), visible(rec))
            shipped[slug] = {f: rec.get(f) for f in FIELDS}
            continue
        held.append({"slug": slug, "shipped": [old.get("title"), old.get("title_synonym")],
                     "computed": [rec.get("title"), rec.get("title_synonym")]})
        for f in FIELDS:
            rec[f] = old.get(f)
        _keep_on_lines(rec, ledger)
    held.sort(key=lambda h: h["slug"])
    return held, shipped


def write(held: list[dict], shipped: dict[str, dict], held_path: Path | None = None,
          shipped_path: Path | None = None) -> None:
    (held_path or HELD_FILE).write_text(json.dumps(held, ensure_ascii=False, indent=1) + "\n")
    (shipped_path or SHIPPED_FILE).write_text(
        json.dumps({k: shipped[k] for k in sorted(shipped)}, ensure_ascii=False, indent=1) + "\n")


def report_line(h: dict) -> str:
    def t(pair):
        title, syn = pair
        return f"{title} ({_cap(syn)})" if syn else f"{title}"
    return f"{h['slug']}: kept \"{t(h['shipped'])}\"; this run would have made it \"{t(h['computed'])}\""
