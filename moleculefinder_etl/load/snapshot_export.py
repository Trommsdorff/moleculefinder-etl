"""Export the static snapshot the Next.js build consumes (no live DB at build)."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from ..config import SNAPSHOTS
from ..sources import registry
from ..transform import claims, licence_gate, name_breaks, products_hold, renames, roam_layout, relationships
from . import snapshot_guard

# The snapshot's own date, for the "Data refreshed" line on every molecule page (feedback
# triage MF-9, 2026-09-12). One small file beside index.json rather than a field on each
# record, and it moves ONLY when the exported content moves: a date stamped on every run would
# change a committed file every week, and that is the churn run 3 removed (a data PR, a Vercel
# build and a deploy for nothing). A run with no content change leaves it byte-identical.
#
# Since 2026-09-23 the content includes featured.json (molecule of the week), which names the
# ISO week of this very date, so a run in a NEW week always changes the snapshot and moves the
# date: every Monday run now opens a data PR. A second run in the same week with no data change
# still leaves everything byte-identical, which is what the workflow's heartbeat path is for.
META = "meta.json"
FEATURED = "featured.json"
# What's in it (growth plan run C1): the products that passed the gate, for /whats-in.
PRODUCTS = "products.json"
# Product comparisons (SEO run 2): the pairs for /whats-in/<a>-vs-<b>, built from products.json.
PRODUCT_PAIRS = "product_pairs.json"
DOORS = "doors.json"
COMPARE_DRAWINGS = "compare_drawings.json"
FINDINGS = "findings"                # a folder: one <name>.json per finding (findings run, 2026-11-21)
# Gate hold (2026-11-09): every /whats-in/ product and pair slug ever published (never shrinks).
PUBLISHED = products_hold.PUBLISHED
# The source registry with each source's licence class and attribution (2026-10-23), so the site
# names a value's source and prints the attribution its class asks for from one definition.
SOURCES = "sources.json"
# The copy rules the web's built-page check and the reader walk read (trust 6B, 2026-11-28): the claim rule's allowed
# lines (transform/claims.export_allowed) and the declared break points of long names (transform/name_breaks).
CLAIMS_ALLOWED = "claims_allowed.json"
NAME_BREAKS = "name_breaks.json"
# Renamed page addresses (brief PASTED-1, 2026-12-20; transform/renames.py): the web's 308s and IndexNow read it.
RENAMES = renames.SNAPSHOT_FILE


def _prune(directory: Path, keep: set[str]) -> None:
    """Delete stale *.json so the snapshot mirrors the current data set: a dropped
    leaderboard or a removed molecule leaves no orphan file behind for the web build."""
    for f in directory.glob("*.json"):
        if f.name not in keep:
            f.unlink()


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text()
    except OSError:
        return None


def _prior_refreshed(path: Path) -> str | None:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    value = data.get("refreshed") if isinstance(data, dict) else None
    return value if isinstance(value, str) and value else None


def export(molecules: list[dict], leaderboards: dict[str, dict],
           comparisons: dict[str, dict] | None = None, *,
           featured: Callable[[str], dict] | None = None, today: str | None = None,
           products: list[dict] | None = None, product_pairs: list[dict] | None = None,
           published: dict[str, list[str]] | None = None, doors: dict | None = None,
           compare_drawings: dict | None = None, findings: dict[str, dict] | None = None) -> Path:
    """Write per-molecule JSON + a compact search index + leaderboard files + meta.json.

    Each leaderboard file is a self-describing board (metadata + enriched
    entries); `leaderboards/index.json` lists the boards for the /best index.

    ``comparisons`` is compiled by the caller, not here: validating the curated pairs
    needs the whole catalog, and export is a projection of whatever it is handed.

    Nothing is written until ``snapshot_guard`` has compared the records against the
    snapshot already on disk. This is the only place the snapshot is written, so it is the
    only place the check has to be: a run that would walk a summary, an LD50 or a QID
    backwards on the strength of a cache hit stops here with the whole previous snapshot
    still intact, rather than half-overwriting it.

    ``meta.json`` carries ``refreshed``, the UTC date the content last changed. Every output
    is rendered before anything is written so it can be compared with what is on disk: a
    difference in any file, or a file that is about to be pruned, stamps ``today`` (default:
    the current UTC date); otherwise the previous date is kept.

    ``featured`` builds featured.json for a given refreshed date (``featured.build_featured``,
    already compiled against this catalog by the caller). It is rendered for ``today`` and
    compared like everything else, which keeps it keyed to the date meta.json ends up with: a
    new ISO week always differs, so the date moves to ``today``; an unchanged file means the
    stored date is already in today's week. None means there is no seed, and a featured.json
    left from an earlier run is removed.

    ``products`` (``transform/products.compile_products``) becomes products.json, the /whats-in
    pages; None means there is no product seed, and a products.json left from an earlier run is
    removed, like featured.json. ``product_pairs`` (``products.compile_pairs``) becomes
    product_pairs.json, the /whats-in/<a>-vs-<b> pages, on the same terms. ``published``
    (``transform/products_hold.published``, gate hold 2026-11-09) becomes products_published.json,
    the ledger of every /whats-in/ slug ever published; None leaves any existing ledger as it is
    (a ledger is never deleted: the web's 410 test reads it).

    ``doors`` (``transform/doors.compile_doors``, everyday chemistry phase 4) becomes doors.json, the
    six door chains the web renders from phase 7; None (no seeds) removes a doors.json left behind.

    ``compare_drawings`` (``transform/drawings.compile_compare_drawings``, phase 5A) becomes
    compare_drawings.json, the two drawings of every /vs pair; kept apart from comparisons.json so
    that file stays small. None removes one left behind.

    ``findings`` (``transform/findings``, findings run 2026-11-21) is {name: finding}: each becomes
    ``findings/<name>.json``, a fact MoleculeFinder computes from its own data for a /findings page.
    None (no products) removes the folder's files.
    """
    snapshot_guard.check(molecules, SNAPSHOTS)
    # The source-licence rule: nothing is written if any value cites a source that is not in
    # the registry or may not be displayed (transform/licence_gate.py).
    licence_gate.enforce(molecules, products, comparisons)
    mol_dir = SNAPSHOTS / "molecules"
    lb_dir = SNAPSHOTS / "leaderboards"
    outputs: dict[Path, str] = {}

    index = []
    for m in molecules:
        outputs[mol_dir / f"{m['slug']}.json"] = json.dumps(m, ensure_ascii=False)
        # Fold brand names into the index so a search for "Advil" finds ibuprofen (the search
        # ranks over title + synonyms). Brands lead so they aren't truncated by the slice.
        index.append({"slug": m["slug"], "title": m["title"],
                      "formula": m.get("molecular_formula"),
                      "synonyms": ((m.get("brands") or []) + m.get("synonyms", []))[:10]})
    outputs[SNAPSHOTS / "index.json"] = json.dumps(index, ensure_ascii=False)
    # Roam constellation: baked node positions for the static /roam map (§5).
    outputs[SNAPSHOTS / "roam.json"] = json.dumps(roam_layout.build_roam(molecules), ensure_ascii=False)
    # Everyday Worlds: the 10 curated worlds (index + per-world detail) for /roam (spec §4/§5).
    outputs[SNAPSHOTS / "worlds.json"] = json.dumps(relationships.build_worlds(molecules), ensure_ascii=False)
    # Written comparisons for /vs/<a>-vs-<b> (build plan phase 5). The two records are read
    # straight from the molecule files by the page; only the prose needs curating, so only
    # the prose is exported. Which pairs get a page is the web's lib/compare-pairs.ts.
    outputs[SNAPSHOTS / "comparisons.json"] = json.dumps(comparisons or {}, ensure_ascii=False)
    outputs[SNAPSHOTS / SOURCES] = json.dumps({"sources": registry.public_registry()}, ensure_ascii=False)
    outputs[SNAPSHOTS / CLAIMS_ALLOWED] = json.dumps(claims.export_allowed(), ensure_ascii=False, indent=1) + "\n"
    outputs[SNAPSHOTS / NAME_BREAKS] = json.dumps(name_breaks.compiled(), ensure_ascii=False, indent=1) + "\n"
    outputs[SNAPSHOTS / RENAMES] = json.dumps(renames.snapshot(), ensure_ascii=False, indent=1) + "\n"

    lb_index = []
    for slug, board in leaderboards.items():
        outputs[lb_dir / f"{slug}.json"] = json.dumps(board, ensure_ascii=False)
        entries = board["entries"]
        lb_index.append({
            "slug": slug,
            "title": board["title"],
            "unit": board["unit"],
            "value_label": board["value_label"],
            "description": board["description"],
            "count": len(entries),
            "top": entries[0] if entries else None,
        })
    outputs[lb_dir / "index.json"] = json.dumps(lb_index, ensure_ascii=False)

    candidate = today or datetime.now(timezone.utc).date().isoformat()
    featured_path = SNAPSHOTS / FEATURED
    if featured is not None:
        outputs[featured_path] = json.dumps(featured(candidate), ensure_ascii=False)

    products_path = SNAPSHOTS / PRODUCTS
    if products is not None:
        outputs[products_path] = json.dumps({"products": products}, ensure_ascii=False)
    pairs_path = SNAPSHOTS / PRODUCT_PAIRS
    if product_pairs is not None:
        outputs[pairs_path] = json.dumps({"pairs": product_pairs}, ensure_ascii=False)

    compare_path = SNAPSHOTS / COMPARE_DRAWINGS
    if compare_drawings is not None:
        outputs[compare_path] = json.dumps(compare_drawings, ensure_ascii=False)
    doors_path = SNAPSHOTS / DOORS
    if doors is not None and doors.get("doors"):
        outputs[doors_path] = json.dumps(doors, ensure_ascii=False)

    findings_dir = SNAPSHOTS / FINDINGS
    for name, finding in (findings or {}).items():
        outputs[findings_dir / f"{name}.json"] = json.dumps(finding, ensure_ascii=False, indent=1) + "\n"

    if published is not None:
        outputs[SNAPSHOTS / PUBLISHED] = json.dumps(published, ensure_ascii=False, indent=1) + "\n"

    stale = [f for d in (mol_dir, lb_dir, findings_dir) if d.is_dir() for f in d.glob("*.json") if f not in outputs]
    if featured is None and featured_path.exists():
        stale.append(featured_path)
    if products is None and products_path.exists():
        stale.append(products_path)
    if product_pairs is None and pairs_path.exists():
        stale.append(pairs_path)
    if doors_path not in outputs and doors_path.exists():
        stale.append(doors_path)
    if compare_path not in outputs and compare_path.exists():
        stale.append(compare_path)
    changed = bool(stale) or any(_read_text(path) != text for path, text in outputs.items())
    meta_path = SNAPSHOTS / META
    refreshed = _prior_refreshed(meta_path)
    if changed or refreshed is None:
        refreshed = candidate
    outputs[meta_path] = json.dumps({"refreshed": refreshed}, ensure_ascii=False)

    mol_dir.mkdir(parents=True, exist_ok=True)
    lb_dir.mkdir(parents=True, exist_ok=True)
    if findings:
        findings_dir.mkdir(parents=True, exist_ok=True)
    for path, text in outputs.items():
        path.write_text(text)
    if findings_dir.is_dir():
        _prune(findings_dir, {f"{name}.json" for name in (findings or {})})
        if not any(findings_dir.iterdir()):
            findings_dir.rmdir()
    _prune(mol_dir, {f"{m['slug']}.json" for m in molecules})
    _prune(lb_dir, {f"{slug}.json" for slug in leaderboards} | {"index.json"})
    if featured is None and featured_path.exists():
        featured_path.unlink()
    if products is None and products_path.exists():
        products_path.unlink()
    if product_pairs is None and pairs_path.exists():
        pairs_path.unlink()
    if doors_path not in outputs and doors_path.exists():
        doors_path.unlink()
    if compare_path not in outputs and compare_path.exists():
        compare_path.unlink()
    return SNAPSHOTS
