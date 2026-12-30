"""Orchestrates the five ETL stages. Each is idempotent and resumable.

Stages hand off through files under ``data/seed`` so any stage can run alone and
a failed run resumes cheaply:

    seed      → data/seed/canon.parquet          (canon rows, ranked)
    fetch     → data/seed/fetched.json           (PubChem props + synonyms per CID;
                                                   PUG-View Tox/GHS warmed into raw_cache)
    transform → data/seed/molecules.json         (assembled records, filter-4 applied)
                data/seed/deferred.json          (orphans demoted by filter-4)
    load      → Supabase (idempotent upserts; skipped if creds absent). Runs the
                export's refusal checks first (``_preflight``), so a run the export
                would refuse never writes to the database
    export    → data/snapshots/                  (per-molecule JSON + index + boards +
                                                  featured.json, the molecule of the week)
"""
from __future__ import annotations
import json
import logging
import os
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from .config import (Settings, SEED_DIR, RAW_CACHE, CURATED_DIR, PUBCHEM_BATCH, SNAPSHOTS,
                     SYNONYMS_CACHE_TTL_DAYS, UNII_CACHE_TTL_DAYS, summary_path, weekly_run)
from .transform import canon as canon_stage
from .transform import toxicity, ghs, assemble, leaderboards, relationships, featured, products, products_hold, findings
from .transform import presence, claims, doors, drawings, drawing_guard, hold_shapes
from .transform import wikidata_age, ld50_hold, medicine_status, names_ledger, title_hold, renames, name_hold
from .sources import cache, fda_unii, pubchem
from .load import supabase_loader, snapshot_export, snapshot_guard
from . import freshness, inputs

import yaml

log = logging.getLogger("mfetl")

FETCHED = SEED_DIR / "fetched.json"
MOLECULES = SEED_DIR / "molecules.json"
DEFERRED = SEED_DIR / "deferred.json"
# What's in it (run C1): the products that passed the gate, handed from transform to export
# (gitignored, like molecules.json), and the gate's report (committed: every seeded product
# that failed, and why).
PRODUCTS_STAGED = SEED_DIR / "products.json"
PRODUCTS_GATE = SEED_DIR / "products_gate.json"
# The status rule's run record (2026-11-27): every medicine's line, the unsettled, the labels that did not count.
MEDICINE_STATUS_REPORT = SEED_DIR / "medicine_status.json"
# Product comparisons (SEO run 2): the pairs whose two products both passed the gate, staged by
# transform for export the same way, so the two files always come from one run.
PRODUCT_PAIRS_STAGED = SEED_DIR / "product_pairs.json"
NEXT_TRANCHE_QUEUE = SEED_DIR / "next_tranche_queue.csv"
# Trust run 3: every UNII that reaches a molecule, and how (committed; tests/test_unii_index.py
# holds products.json to it in both directions).
UNII_INDEX = SEED_DIR / "unii_index.json"
# Wikidata ingredient rows a refresh added with no presence mark (2026-11-09): exported unmarked,
# listed here (committed; [] when every row is marked) and in the run summary, never a failure.
PRESENCE_UNMARKED = SEED_DIR / "presence_unmarked.json"


def _require(path: Path, prior: str) -> None:
    if not path.exists():
        raise SystemExit(f"missing {path.name}; run `mfetl {prior}` first")


def _load_curated() -> dict[int, dict]:
    out: dict[int, dict] = {}
    for path in sorted(CURATED_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        if data.get("cid"):
            out[int(data["cid"])] = data
    return out


# ── Stage 0: canon ───────────────────────────────────────────────────────────
def stage_seed(settings: Settings) -> list[dict]:
    # Scope B everyday-core build: when scope_b_core.csv is present the canon IS the curated
    # 489 (each stamped with its bucket), not a demand-ranked slice — so the notability net and
    # the --target cap are bypassed. Falls back to the open notability build if the CSV is absent.
    if canon_stage.SCOPE_B_CSV.exists():
        log.info("stage 0: canon = Scope B everyday core (%s)", canon_stage.SCOPE_B_CSV.name)
        held: list[dict] = []
        rows = canon_stage.build_scope_b_canon(held=held)
        _report_held(held)
    else:
        log.info("stage 0: canon selection (target=%d)", settings.canon_target)
        rows = canon_stage.build_canon(settings.canon_target)
    canon_stage.write_parquet(rows)
    marquee = sum(r["tier"] == "marquee" for r in rows)
    hand = sum(bool(r.get("hand_model")) for r in rows)
    log.info("  canon: %d molecules (%d marquee, %d canon, %d hand-model)",
             len(rows), marquee, len(rows) - marquee, hand)
    return rows


def _report_held(held: list[dict]) -> None:
    """Wikidata changes held back this run (trust run 8, ``transform/wikidata_age.py``): one line
    each in the log, in the committed ``data/seed/wikidata_held.json``, and on GitHub Actions as a
    notice and a line of the run's summary, so a held change is visible rather than silent. The
    workflow reads the file's length into the summaries of the all-clear and alarm jobs."""
    if held:
        slugs = {cid: rec.get("slug") for cid, rec in _prior_snapshot().items()}
        for h in held:
            h["slug"] = slugs.get(h["cid"])
    wikidata_age.write_held(held)
    log.info("  wikidata: %d change(s) held until %d days old", len(held), wikidata_age.AGE_DAYS)
    lines = [wikidata_age.report_line(h) for h in held]
    for line in lines:
        log.info("  held: %s", line)
    if weekly_run():
        for line in lines:
            print(f"::notice title=Wikidata change held::{line}", flush=True)
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### Wikidata changes held ({len(held)})\n\n"
                        f"A changed Wikidata value ships once it is {wikidata_age.AGE_DAYS} days old.\n\n")
                f.writelines(f"- {line}\n" for line in lines)
                f.write("\n")


def _report_products_held(held: list[dict], removed: list[dict]) -> None:
    """Products held live this run, and products removed from the seed on purpose (gate hold,
    2026-11-09, ``transform/products_hold.py``): one line each in the log, the held ones in the
    committed ``data/seed/products_held.json``, and on GitHub Actions a notice and a section of
    the run's summary, so a page never leaves the site silently. The workflow reads the file's
    length into the summaries of the all-clear and alarm jobs."""
    products_hold.write_held(held)
    log.info("  products: %d live product page(s) held, %d removed from products.yaml",
             len(held), len(removed))
    held_lines = [products_hold.report_line(h) for h in held]
    removed_lines = [products_hold.removed_line(r) for r in removed]
    for line in held_lines:
        log.info("  held: %s", line)
    for line in removed_lines:
        log.warning("  removed: %s", line)
    if weekly_run():
        for line in held_lines:
            print(f"::notice title=Product page held::{line}", flush=True)
        for line in removed_lines:
            print(f"::warning title=Product page removed::{line}", flush=True)
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### Product pages held ({len(held)})\n\n"
                        "A live /whats-in/ page this run would have dropped keeps its shipped data "
                        "until a person fixes or removes its row in products.yaml.\n\n")
                f.writelines(f"- {line}\n" for line in held_lines)
                if removed_lines:
                    f.write(f"\n### Product pages removed on purpose ({len(removed)})\n\n")
                    f.writelines(f"- {line}\n" for line in removed_lines)
                f.write("\n")


def _report_ld50_held(events: list[dict]) -> None:
    """LD50s held, released or back this run (``transform/ld50_hold.py``, 2026-11-21): one line each
    in the log, the held ones in the committed ``data/seed/ld50_held.json``, and a section of the run
    summary, so an LD50 never leaves a page silently and never stops the run by leaving."""
    ld50_hold.write_held(events)
    held = [e for e in events if e["kind"] == ld50_hold.HELD]
    lines = [ld50_hold.report_line(e) for e in sorted(events, key=lambda e: (e.get("slug") or "", e["cid"]))]
    log.info("  ld50: %d held, %d released, %d back", len(held),
             sum(e["kind"] == ld50_hold.RELEASED for e in events), sum(e["kind"] == ld50_hold.BACK for e in events))
    for line in lines:
        log.info("  ld50: %s", line)
    if weekly_run():
        for line in lines:
            print(f"::notice title=LD50 held or released::{line}", flush=True)
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### LD50 values held ({len(held)})\n\n"
                        f"An LD50 a live PubChem answer stops reporting keeps its shipped value until the "
                        f"removal is seen again on a live fetch at least {ld50_hold.DAYS} days later; then "
                        f"it is released and the page shows none.\n\n")
                f.writelines(f"- {line}\n" for line in lines)
                f.write("\n")


def _findings_shipped(found: dict | None) -> dict[str, str | None]:
    """Each finding's file as the snapshot holds it before this export writes (None: not there)."""
    out: dict[str, str | None] = {}
    for name in (found or {}):
        f = SNAPSHOTS / "findings" / f"{name}.json"
        out[name] = f.read_text() if f.exists() else None
    return out


def _report_findings(found: dict | None, before: dict[str, str | None]) -> None:
    """Each finding rebuilt this run (2026-11-21): one log line and a section of the run summary,
    saying whether its file changed from what shipped, its headline count and any familiar label the
    page no longer names (``findings.examples``). Words only: a finding never stops a run."""
    if not found:
        return
    lines: list[str] = []
    for name, f in sorted(found.items()):
        path = SNAPSHOTS / "findings" / f"{name}.json"
        now = path.read_text() if path.exists() else None
        state = "new" if before.get(name) is None else ("changed" if now != before[name] else "unchanged")
        lines += findings.summary_lines(name, f, state)
    for line in lines:
        log.info("  findings: %s", line)
    if weekly_run():
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"### Findings ({len(found)})\n\n"
                         "Each findings page's file, recomputed from the labels this run publishes "
                         "(transform/findings.py).\n\n")
                fh.writelines(f"- {line}\n" for line in lines)
                fh.write("\n")


def _report_labels_ending(published: list[dict], in_findings: set[str]) -> None:
    """The live labels whose every package has a marketing end date, and when the last one ends (2026-11-28, brief
    ../TRUST-5B-SOURCE-FINDINGS-PROMPT.md section 4: Xanax, Jantoven and Lyrica, in the findings, ending 2026-12-31 were
    first seen by a review). A log line each, and a section of every Monday's summary, "none" included. Words only."""
    ending, unread = products.ending_labels(published)
    lines = [f"/whats-in/{e['slug']} ({e['name']}){' (in the findings)' if e['slug'] in in_findings else ''}: every package "
             f"has an end date; the last ends {e['last']}" + (f" (the first {e['first']})" if e["first"] != e["last"] else "")
             for e in sorted(ending, key=lambda e: (e["last"], e["slug"]))]
    log.info("  labels ending: %d live label(s) with an end date on every package; %d label(s) whose end dates are not read",
             len(ending), len(unread))
    for line in lines:
        log.info("  ending: %s", line)
    if weekly_run():
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### Labels ending ({len(ending)})\n\n"
                        "Live /whats-in/ pages whose DailyMed label has a marketing end date on every package (still "
                        "marketed until then): find the successor label before the last date "
                        "(the source review's runbook, docs/MAC-TRUST-REVIEWS.md section 7).\n\n")
                f.writelines(f"- {line}\n" for line in lines)
                if not lines:
                    f.write("- None.\n")
                if unread:
                    f.write(f"- End dates not read for {len(unread)} label(s): {', '.join(unread[:20])}"
                            f"{', ...' if len(unread) > 20 else ''}.\n")
                f.write("\n")


def _report_presence_unmarked(unmarked: list[dict]) -> None:
    """Wikidata ingredient rows with no presence mark (build plan everyday chemistry, phase 1): one log
    line each, the committed ``data/seed/presence_unmarked.json``, and on GitHub Actions a notice and a
    section of the run's summary. Never a failure: an outside edit to Wikidata must not break Monday."""
    presence.write_unmarked(unmarked, PRESENCE_UNMARKED)
    lines = [presence.unmarked_line(u) for u in unmarked]
    log.info("  presence: %d Wikidata ingredient row(s) exported unmarked", len(unmarked))
    for line in lines:
        log.info("  unmarked: %s", line)
    if unmarked and weekly_run():
        for line in lines:
            print(f"::notice title=Ingredient row with no presence mark::{line}", flush=True)
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### Ingredient rows with no presence mark ({len(unmarked)})\n\n"
                        "A Wikidata row new this run is shown unmarked until a person marks it in "
                        "sources/seeds/presence_wikidata.yaml.\n\n")
                f.writelines(f"- {line}\n" for line in lines)
                f.write("\n")


def _report_titles_held(held: list[dict], shipped: dict) -> None:
    """Titles the run kept as published (``transform/title_hold.py``, 2026-12-08): one line each in the log, the
    committed ``data/seed/titles_held.json``, and on the weekly run a section of its summary, "none" included. Never a
    stop: a person decides each (``sources/seeds/title_changes.yaml``)."""
    title_hold.write(held, shipped)
    lines = [title_hold.report_line(h) for h in held]
    log.info("  titles: %d title(s) held as published", len(held))
    for line in lines:
        log.info("  titles held: %s", line)
    summary = summary_path()
    if summary and weekly_run():
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### Titles held ({len(held)})\n\n"
                    "A page title changes only by a person's decision (a seed that rules the name out, or "
                    "sources/seeds/title_changes.yaml). This run would have changed these; each keeps its published "
                    "title (transform/title_hold.py). Never a stop.\n\n")
            f.writelines(f"- {line}\n" for line in lines)
            if not lines:
                f.write("- none\n")
            f.write("\n")


def _report_names_held(seed: str, held: list[dict]) -> None:
    """Names chosen by hand that the source no longer gives, kept on their pages (``transform/name_hold.py``): one line
    each in the log, the committed ``data/seed/names_held.json`` with the date each was first missed, and on the weekly
    run a notice each and a section of its summary, "none" included. Never a stop."""
    today = inputs.refreshed_date(SNAPSHOTS / snapshot_export.META) or datetime.now(UTC).date().isoformat()
    lines = [name_hold.report_line(h) for h in name_hold.record(seed, held, today)]
    log.info("  names: %d name(s) chosen by hand in %s held", len(lines), seed)
    for line in lines:
        log.info("  names held: %s", line)
    if weekly_run():
        for line in lines:
            print(f"::notice title=Name held::{line}", flush=True)
        summary = summary_path()
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### {name_hold.HEADINGS[seed]} ({len(lines)})\n\n"
                        f"A name chosen by hand ({seed}) that the source stops giving stays on the page it was already "
                        "on. Nothing to do for the site; a person may choose another name. Never a stop.\n\n")
                f.writelines(f"- {line}\n" for line in lines)
                if not lines:
                    f.write("- none\n")
                f.write("\n")


def _report_names(n: dict, records: list[dict]) -> None:
    """The names ledger's counts (transform/names_ledger.py): the log, and on the weekly run a section of its summary.
    Waiting names never stop a run: they are counted here and read by the weekly chemistry read."""
    log.info("  names: %d Also called lines, %d names shown; %d waiting on %d molecule(s); %d dropped by the ledger; "
             "%d foreign form(s) set aside", n["lines"], n["names shown"], n["waiting"], n["waiting molecules"],
             n["dropped"], n["foreign"])
    for t in n["titles held"]:
        log.info("  names: title parenthetical held for 2026-12-08: %s", t)
    for t in n["titles changed"]:
        log.info("  names: title parenthetical chosen again from kept names: %s", t)
    log.info("  names: %d dropped name(s) taken out of search", len(n["search removed"]))
    summary = summary_path()
    if summary and weekly_run():
        wait = names_ledger.waiting(records)
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### Names waiting for a read ({len(wait)})\n\n"
                    "A name new to a molecule's \"Also called\" line is not shown until the weekly chemistry read has "
                    "judged it and Cowork has checked the proposed ledger change (sources/seeds/names_ledger.yaml). "
                    "Never a stop.\n\n")
            f.writelines(f"- {w['slug']}: {w['name']}\n" for w in wait[:40])
            if len(wait) > 40:
                f.write(f"- and {len(wait) - 40} more\n")
            if n["titles changed"]:
                f.write("\nTitle parentheticals chosen again from kept names: " + "; ".join(n["titles changed"]) + "\n")
            f.write("\n")


# The drawing guard's report for the workflow (2026-11-13): the weekly run sets this to a file outside
# the repository, and a later step reads it into the all-clear and alarm summaries.
DRAWINGS_REPORT_ENV = "MFETL_DRAWINGS_REPORT"


def _report_drawings(verdict: drawing_guard.Verdict, *, summary: bool) -> None:
    """The drawing guard's verdict (2026-11-13, ``transform/drawing_guard.py``): the four count lines
    in the log; the plain block in ``$MFETL_DRAWINGS_REPORT`` when it is set (the weekly workflow reads
    it into the all-clear and alarm summaries and the alarm issue); and, with ``summary``, every
    drawing made or remade in the log and on GitHub Actions a notice each and the Drawings section of
    the run's summary page. A stop is reported in full whatever ``summary`` says, before the refusal."""
    for line in verdict.lines:
        log.info("  drawings: %s", line)
    path = os.getenv(DRAWINGS_REPORT_ENV)
    if path:
        Path(path).write_text(json.dumps({"stopped": verdict.stopped, "text": verdict.text()},
                                         ensure_ascii=False) + "\n")
    if not (summary or verdict.stopped):
        return
    for line in verdict.made:
        log.info("  drawing made: %s", line)
    for line in verdict.stops:
        log.error("  drawing STOPPED: %s", line)
    if weekly_run():
        for line in verdict.stops:
            print(f"::error title=Drawing changed with nothing to explain it::{line}", flush=True)
        for line in verdict.made:
            print(f"::notice title=Drawing made or remade::{line}", flush=True)
        step_summary = summary_path()
        if step_summary:
            with open(step_summary, "a", encoding="utf-8") as f:
                f.write(verdict.markdown())


# ── Stage 1: fetch ───────────────────────────────────────────────────────────
def _fetch_cached(cids: list[int], prefix: str, fetch_missing,
                  max_age_days: float | None = None) -> dict[int, object]:
    """Per-CID disk cache under raw_cache/pubchem; fetch only the misses in bulk.

    With no ``max_age_days`` an entry is bare JSON and a hit forever: the property cache, since
    a CID's formula is what the CID is. With one, entries are dated and expire through
    ``sources.cache``: the synonym cache since 2026-09-12. An entry written before that has no
    date, which is unknown age and never fresh, so the first run after the change fetches every
    list once.
    """
    cache_dir = RAW_CACHE / "pubchem"
    cache_dir.mkdir(parents=True, exist_ok=True)
    out: dict[int, object] = {}
    missing = []
    for c in cids:
        p = cache_dir / f"{prefix}-{c}.json"
        if max_age_days is None:
            if p.exists():
                out[c] = json.loads(p.read_text())
                continue
        else:
            hit = cache.read_json(p, max_age_days)
            if hit is not None:
                out[c] = hit.value
                continue
        missing.append(c)
    if missing:
        log.info("  %s: %d of %d not cached or expired, fetching", prefix, len(missing), len(cids))
        for i in range(0, len(missing), PUBCHEM_BATCH):
            chunk = missing[i:i + PUBCHEM_BATCH]
            fetched = fetch_missing(chunk)
            for c in chunk:
                val = fetched.get(c)
                p = cache_dir / f"{prefix}-{c}.json"
                if max_age_days is None:
                    p.write_text(json.dumps(val))
                else:
                    cache.write_json(p, val)
                out[c] = val
            log.info("  %s: cached %d/%d", prefix, len(out), len(cids))
    return out


def _report_throttle() -> None:
    """The throttle summary, in the log and, on GitHub Actions, as a notice on the run page,
    where it is visible without opening the step's log."""
    line = pubchem.throttle_summary()
    log.info("  %s", line)
    if weekly_run():
        print(f"::notice title=PubChem throttle::{line}", flush=True)


def _warm_annotations(cids: list[int]) -> tuple[int, int]:
    """Fetch (or read) each CID's PUG-View Toxicity and GHS answers into the cache, and record in
    the freshness map which Toxicity answers came off the network in this run.

    The record is what lets ``stage_transform`` tell the export guard the truth (2026-11-21): it
    reads these same files back, which is a cache hit by construction, and ``freshness.carried``
    marks it live again only when this stage fetched exactly that entry live. A molecule whose
    LD50 is held (``transform/ld50_hold.py``) is asked again every run, whatever the cache's age,
    so the hold is decided on a live answer. Returns (Toxicity answers, GHS answers) found."""
    held = ld50_hold.read_held()
    tox: dict[int, object] = {}
    tox_hits = ghs_hits = 0
    for i, cid in enumerate(cids, 1):
        e = pubchem.pug_view_dated(cid, "Toxicity", max_age_days=0 if cid in held else None)
        tox[cid] = e
        if e.value:
            tox_hits += 1
        if pubchem.pug_view(cid, "GHS Classification"):
            ghs_hits += 1
        if i % 25 == 0:
            log.info("  annotations: %d/%d CIDs", i, len(cids))
    freshness.merge({freshness.TOXICITY: freshness.from_entries(tox)})
    live = sum(1 for e in tox.values() if e.live)
    log.info("  toxicity: %d of %d answers fetched live this run (%d held LD50s asked again)",
             live, len(tox), sum(1 for c in cids if c in held))
    return tox_hits, ghs_hits


def stage_fetch(settings: Settings) -> None:
    """Pull PubChem properties/synonyms/annotations for the canon (all cached)."""
    _require(SEED_DIR / "canon.parquet", "seed")
    canon = canon_stage.read_parquet()
    # Hand-modeled macromolecules have a synthetic CID and no PubChem compound — skip them.
    cids = [int(r["cid"]) for r in canon if not r.get("hand_model")]
    n_hand = sum(1 for r in canon if r.get("hand_model"))
    log.info("stage 1: fetch — %d CIDs (PubChem properties + synonyms + PUG-View Tox/GHS); "
             "%d hand-modeled molecules skip PubChem", len(cids), n_hand)

    pubchem.posts.clear()
    props = _fetch_cached(cids, "props", lambda miss: {int(p["CID"]): p for p in pubchem.properties(miss)})
    # Cache prefix is "syn60", not "syn": the old entries hold a 20-name window and reusing
    # them would keep the starvation the deeper window exists to remove. Renaming the prefix
    # re-fetches once and leaves the stale files to be evicted. The lists expire after
    # SYNONYMS_CACHE_TTL_DAYS, so the weekly run's cache cannot keep an old list forever.
    syns = _fetch_cached(cids, "syn60", lambda miss: pubchem.synonyms(miss), SYNONYMS_CACHE_TTL_DAYS)
    _report_throttle()

    # Warm the PUG-View caches (Toxicity + GHS) so transform parses offline.
    tox_hits, ghs_hits = _warm_annotations(cids)

    # What's in it (run C1): the seeded products' labels and Wikidata parts, and every
    # molecule's UNII codes, into raw_cache like everything else. After the synonym POSTs, so
    # the throttle line above covers the PubChem ones; the UNII POSTs log their own lines.
    seed = products.load_seed()
    if seed:
        products.warm(seed, cids,
                      lambda c: _fetch_cached(c, products.UNII_PREFIX, pubchem.uniis, UNII_CACHE_TTL_DAYS),
                      lambda c: _fetch_cached(c, "props",
                                              lambda miss: {int(p["CID"]): p for p in pubchem.properties(miss)}))

    FETCHED.parent.mkdir(parents=True, exist_ok=True)
    FETCHED.write_text(json.dumps([{"cid": c, "props": props.get(c) or {}, "synonyms": syns.get(c) or []}
                                   for c in cids]))
    log.info("  fetched %d CIDs (%d with toxicity, %d with GHS) -> %s", len(cids), tox_hits, ghs_hits, FETCHED.name)


def _prior_snapshot() -> dict[int, dict]:
    """The last exported snapshot, keyed by CID, for fields that are carried forward.

    Two fields use it. ``structure_svg`` (see ``assemble._carried_svg``): RDKit draws ~7% of
    the catalog differently on macOS than on Linux, so re-rendering on whichever machine
    happens to run the pipeline rewrote 53 files a week with no visible change. Reading the
    previous export makes the drawing a stored artifact. And ``summary``, only when Wikidata
    edits the same item down to the placeholder (``assemble._carried_summary``, 2026-09-28).
    An absent or unreadable snapshot is not an error: everything simply redraws and takes
    the row's summary, which is what a first run does anyway.
    """
    out: dict[int, dict] = {}
    molecules = SNAPSHOTS / "molecules"
    if not molecules.is_dir():
        return out
    for path in sorted(molecules.glob("*.json")):
        try:
            rec = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(rec, dict) and rec.get("cid") is not None:
            out[int(rec["cid"])] = rec
    log.info("  carry-forward: read %d prior record(s) from %s", len(out), molecules)
    return out


# ── Stage 2: transform ───────────────────────────────────────────────────────
def stage_transform(settings: Settings) -> list[dict]:
    _require(SEED_DIR / "canon.parquet", "seed")
    _require(FETCHED, "fetch")
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")           # silence per-molecule SMILES parse noise

    log.info("stage 2: transform (names, fingerprints, similarity, tox, hooks)")
    # The hand presence marks (2026-11-09), read and checked first: a curated entry with no mark or
    # a malformed one stops the build here, before any work, naming every problem.
    marks = presence.load_marks()
    # The claim rule (copy sweep, 2026-11): a curated line carrying "only", "first", "most" and the rest
    # needs its basis in claims_allowed.yaml, pinned to the line's exact text, or the build stops here.
    claims.check_lines()
    # The drawing seeds' text (phase 5B): part labels and sentences, pair captions, the house rules.
    drawings.check_text()
    canon = canon_stage.read_parquet()
    fetched_by_cid = {f["cid"]: f for f in json.loads(FETCHED.read_text())}
    curated_by_cid = _load_curated()
    seed_by_cid = {m["cid"]: m for m in canon_stage.household_seed()}
    prior_by_cid = _prior_snapshot()

    taken: set[str] = set()
    records: list[dict] = []
    tox_freshness: dict[int, object] = {}
    # What the fetch stage fetched live (freshness.carried), and last run's held LD50s.
    fetched_fresh = freshness.load()
    ld50_previous = ld50_hold.read_held()
    ld50_events: list[dict] = []
    for row in canon:
        cid = int(row["cid"])
        if row.get("hand_model"):                          # structureless macromolecule variant
            # Meta prefers the hand-authored YAML seed; the canon row (Scope B CSV) backfills
            # it so a hand-model row present only in the CSV still gets its bucket/family.
            meta = seed_by_cid.get(cid) or {
                "name": row.get("enwiki_title"), "bucket": row.get("scope_bucket"),
                "family": row.get("scope_family"), "is_otc": row.get("is_otc"),
                "dual_use": row.get("dual_use"),
            }
            records.append(assemble.assemble_handmodel(row, meta, taken))
            continue
        f = fetched_by_cid.get(cid, {})
        # Dated: the LD50 the export guard protects is parsed out of this annotation, so
        # the guard has to know whether the annotation came off the network or off the disk.
        tox_entry = freshness.carried(fetched_fresh, freshness.TOXICITY, cid,
                                      pubchem.pug_view_dated(cid, "Toxicity"))
        tox_freshness[cid] = tox_entry
        # An LD50 a live answer stopped reporting is held 7 days, then released (ld50_hold.py).
        tox_rows, ld50_event = ld50_hold.decide(
            cid, toxicity.parse_ld50(tox_entry.value), prior_by_cid.get(cid),
            live=tox_entry.live, fetched_at=tox_entry.fetched_at, previous=ld50_previous.get(cid))
        if ld50_event:
            ld50_events.append(ld50_event)
        fetched = {
            "props": f.get("props") or {},
            "synonyms": f.get("synonyms") or [],
            "curated": curated_by_cid.get(cid),
            "toxicity": tox_rows,
            "ghs": ghs.parse_ghs(pubchem.pug_view(cid, "GHS Classification")),
        }
        rec = assemble.assemble_record(row, fetched, taken, prior=prior_by_cid.get(cid))
        seed = seed_by_cid.get(cid)                         # carry Scope B bucket onto add-core seeds
        if seed:
            assemble.apply_scope_bucket(rec, seed.get("bucket"), seed.get("family"))
        records.append(rec)

    assemble.attach_edges(records)
    kept, deferred = assemble.apply_filter4(records)

    # Everyday Worlds + Trails (spec §2): attach each molecule's curated found_in/affects/
    # becomes edges. Validates every world + relationship slug against the kept set and
    # fails the build on a dangling reference. resembles = the computed `edges` above.
    relationships.attach_trails(kept)
    # Curated plain-language "why it matters" (follow-up #1): shown in the world SELECTED panel
    # instead of PubChem's generic description. Fails the build on an unknown curated slug.
    relationships.attach_why_it_matters(kept)
    # "What it does" (everyday chemistry phase 4, 2026-11): curated mechanism sentences, each a pinned
    # reference to a comparison paragraph (what_it_does.yaml). No page renders it until phase 8.
    log.info("  what it does: %d molecules", doors.attach_what_it_does(kept, relationships.load_comparisons()))
    # Curated commercial/brand names (Advil, Benadryl...) for the "Also sold as" line + search.
    relationships.attach_brands(kept)
    # Licence basis for medicines admitted under a ruling (approvals.yaml, 2026-10-18).
    relationships.attach_approvals(kept)
    # Licence records read from the regulators' own registers (licences.yaml, run B2); the hand
    # rulings above win. Reads the committed file only: no request.
    relationships.attach_licences(kept)
    log.info("  licences: discontinued in Drugs@FDA, kept and marked: %s", ", ".join(relationships.attach_discontinued(kept)) or "none")
    # Odor detection thresholds for the "Most pungent" (stinkiest) leaderboard.
    relationships.attach_odor_thresholds(kept)
    # Relative sweetness, every value with a named source (sweetness.yaml, SEO run 1). Before the
    # descriptions, which read it.
    relationships.attach_sweetness(kept)
    # kind:"use" hubs from the hand-maintained OTC allowlist (what a medicine is taken
    # FOR), the one grouping a person browsing a pharmacy shelf actually thinks in.
    relationships.attach_otc_uses(kept)
    # Curated food-hub membership, so /in/coffee is a real page and not one molecule.
    relationships.attach_food_hubs(kept)
    # Curated non-food sources (phase 6): the household cleaner, the first aid kit, the
    # pharmacy shelf. "Where you will find it" promised foods OR products from the start
    # and only ever had the foods.
    relationships.attach_product_hubs(kept)
    # Element / GHS-hazard / size-band hubs, then prune every derived hub too thin to be
    # a page. Both run after all the curated overlays, so the prune counts the real
    # membership and never drops a curated hub.
    assemble.attach_derived_categories(kept)
    assemble.unify_category_kinds(kept)
    assemble.prune_thin_categories(kept)
    # How each molecule comes to be in each curated food and product list (2026-11-09). After the
    # prune, so it marks exactly the categories that ship; a curated one with no mark stops the build.
    log.info("  presence: %d curated food and product memberships marked", presence.mark_categories(kept, marks))
    # The page description (phase 1). LAST of the attach passes on purpose: it composes
    # from the curated why_it_matters line, the foods, the odor threshold and everything
    # assembled above, so it has to see all of them. Raises on a duplicate or a
    # sub-100-character description rather than shipping one.
    assemble.attach_descriptions(kept)
    # Phase 3A (Garrett, 2026-11-15): a one-element record's "Also called" line from Wikidata's names
    # only (plus a name its own text uses), and the eleven symbols' source names. After the
    # descriptions (which never read the line), before the title's parenthetical (which does).
    log.info("  names: %d one-element line(s) narrowed to Wikidata's names", assemble.apply_one_element_names(kept))
    log.info("  names: %d element symbol origin(s)", assemble.attach_symbol_origins(kept))
    # Brief queue-text-b-2026-12 item 2: the nine amino acids the body cannot make say so.
    log.info("  essential amino acids: %s", ", ".join(assemble.attach_essential_amino_acids(kept)) or "none")
    # The chemistry findings (2026-11-30): four "Also called" lines chosen by hand from the record's own names.
    # A name the source dropped that the page showed last week stays, held (transform/name_hold.py).
    names_held: list[dict] = []
    shipped_by_slug = {r["slug"]: r for r in prior_by_cid.values() if r.get("slug")}
    log.info("  names: other names chosen by hand for %s",
             ", ".join(assemble.attach_other_names(kept, shipped_by_slug, names_held)) or "none")
    _report_names_held(name_hold.OTHER_NAMES, names_held)
    # The title's parenthetical: the Wikidata label where it differs from the title, else a
    # name on the synonym line that the description itself uses. After the description.
    labels = {int(r["cid"]): r.get("wikidata_label") for r in canon}
    assemble.attach_title_synonyms(kept, labels)
    # The names ledger (TRUST-8C, 2026-11-30): a name is shown on "Also called" only after a read has kept it. A name
    # with no entry waits (counted, never a stop); a shown name with no keeping read stops the build.
    _report_names(names_ledger.apply(kept, labels), kept)
    # The title hold (the weekly-failure brief, 2026-12-08): a page title moves only by a person's decision (a seed that
    # rules the parenthetical out, or title_changes.yaml); any other change keeps the published title, reported.
    _report_titles_held(*title_hold.hold(kept))
    # 2026-11-28: a number a record carries as its CID that is not a PubChem compound (pembrolizumab's is a substance
    # id): the page links no PubChem compound (sources/seeds/pubchem_not_compound.yaml).
    log.info("  pubchem: no compound link for %s", ", ".join(relationships.attach_pubchem_not_compound(kept)) or "none")
    # Phase 5A (2026-11-12): the parts of each molecule as amber layers under its ONE shipped
    # drawing, placed at atom positions read from that drawing, and the repeat units of starch and
    # cellulose. Carried forward by key; nothing redraws a shipped structure (transform/drawings.py).
    drawings.clear_replaced_drawings(kept)          # phase 3B: carboxymethyl cellulose drawn as its repeat unit
    drawings.attach_structure_parts(kept, prior_by_cid)
    drawings.attach_repeat_units(kept, prior_by_cid)

    # Hand the PUG-View fetch dates to the export guard. Written here rather than carried
    # on the records: a per-record timestamp would move every run and put all 788 molecule
    # files into every weekly diff, which is the churn run 3 existed to remove.
    freshness.merge({freshness.TOXICITY: freshness.from_entries(tox_freshness)})
    _report_ld50_held(ld50_events)

    # What's in it (run C1): the products whose source lists 3+ molecules this catalog holds,
    # and on each of those molecules the products it is in. Offline: the cache only. Last, so
    # a product line can read every field assembled above; nothing above reads it.
    seed = products.load_seed()
    if seed:
        passed, report = products.compile_products(kept, seed)
        # Gate hold (2026-11-09): a product the shipped snapshot has, whose row is still seeded,
        # keeps its shipped page when this run would drop it; only removing the row removes it.
        passed, held, removed = products_hold.hold(
            passed, report, seed, products_hold.read_shipped(), kept,
            since=inputs.refreshed_date(SNAPSHOTS / snapshot_export.META) or datetime.now(UTC).date().isoformat(),
            previous=products_hold.read_held(), min_molecules=products.MIN_MOLECULES)
        _report_products_held(held, removed)
        # Every product row's presence mark (2026-11-09), before the reverse is written onto the
        # molecules, so both directions carry the one mark. Held pages are marked from the seeds too.
        _report_presence_unmarked(presence.mark_products(passed, marks))
        products.attach_products(kept, passed)
        PRODUCTS_STAGED.write_text(json.dumps(passed, ensure_ascii=False))
        # The next tranche's queue, every label ingredient MF lacks, is its own committed CSV.
        products.write_queue(report.pop("next_tranche_queue"), NEXT_TRANCHE_QUEUE)
        # The UNII index, every code that reaches a molecule and how, is its own committed file.
        products.write_unii_index(report.pop("unii_index_entries"), UNII_INDEX, products.fda_unii.cached())
        # Product comparisons (SEO run 2): built from the products that passed, skipped otherwise.
        pairs_seed = products.load_pairs()
        pairs, skipped = products.compile_pairs(pairs_seed, passed, seed)
        PRODUCT_PAIRS_STAGED.write_text(json.dumps(pairs, ensure_ascii=False))
        report["product_pairs"] = {"seeded": len(pairs_seed), "built": len(pairs), "skipped": skipped}
        PRODUCTS_GATE.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
        log.info("  products: %d of %d seeded pass the %d-molecule gate %s; %d fail (see %s), %d of them "
                 "held live; %d of %d product comparisons built",
                 report["passed"], report["seeded"], products.MIN_MOLECULES,
                 report["by_kind"], report["failed"], PRODUCTS_GATE.name, report["held"], len(pairs), len(pairs_seed))
    else:
        passed = []
        PRODUCTS_STAGED.unlink(missing_ok=True)
        PRODUCT_PAIRS_STAGED.unlink(missing_ok=True)

    # One rule for "over the counter", "prescription" or both (2026-11-27): every medicine's line and the evidence for
    # each side, from its licence record, the labels above (each label's marketing category read from DailyMed) and
    # status_bases.yaml. After the products, which it reads; refuses the build on an OTC-list entry with no basis.
    listed, uses_only = relationships.otc_listed(kept)
    status_report = medicine_status.attach(kept, passed, products.marketing_for, listed, uses_only)
    MEDICINE_STATUS_REPORT.write_text(json.dumps(status_report, ensure_ascii=False, indent=1, sort_keys=True) + "\n")

    MOLECULES.write_text(json.dumps(kept, ensure_ascii=False))
    DEFERRED.write_text(json.dumps([{"cid": r["cid"], "slug": r["slug"], "title": r["title"]} for r in deferred],
                                   ensure_ascii=False))
    edges = sum(len(r["edges"]) for r in kept)
    hooks = sum(len(r["hooks"]) for r in kept)
    trails = sum(len(r["trails"]["affects"]) + len(r["trails"]["becomes"]) + len(r["trails"]["found_in"])
                 for r in kept)
    log.info("  assembled %d molecules (%d edges, %d hooks, %d trail edges); filter-4 demoted %d orphan(s)",
             len(kept), edges, hooks, trails, len(deferred))
    return kept


# ── Export preflight: every refusal, before anything is written anywhere ─────
def _preflight(molecules: list[dict], *, guard: bool = True) -> tuple[dict, dict, object, dict, dict]:
    """Run every check that can refuse this snapshot, and write nothing.

    The load used to run before the export, and the export is where the snapshot guard
    lived, so a refused run had already written to production: on 2026-09-28 the guard
    refused dicalcium phosphate's placeholder summary in stage 4 after stage 3 had put
    it in Supabase. Called by ``stage_load`` before it opens a connection, so a run the
    export would refuse never reaches the database, and by ``stage_export`` for the
    compiled outputs it writes. Read-only: the guard compares with the snapshot on disk.

    The checks, in the order a failure is cheapest to read: the leaderboards, the
    written comparisons and the molecule-of-the-week seed (each compiled against the
    catalog, each raises on a bad reference), then ``snapshot_guard.check`` (a
    placeholder summary, a nulled LD50 or a swapped Wikidata QID). ``stage_export`` passes
    ``guard=False`` only because ``snapshot_export.export`` runs the same guard itself.

    The drawing guard (2026-11-13, ``transform/drawing_guard.py``) runs in both calls, after the
    pairs are compiled: every structure drawing, part layer, compare pair and repeat unit against the
    shipped snapshot. The export's call (``guard=False``) also writes the Drawings section of the
    run's summary page; the load's call reports only a stop.
    """
    boards = {slug: leaderboards.rank(slug, molecules) for slug in leaderboards.BOARDS}
    # A line whose claim rests on our own data (claims_allowed.yaml, basis data) must still be true of
    # this catalog: resiniferatoxin still first on Spiciest, ethanethiol still atop Most pungent, ...
    claims.check_data_claims(molecules, boards)
    # Compiled here, against the whole catalog, so a curated pair naming a molecule that is
    # not in it fails the run instead of quietly exporting one fewer page.
    comparisons = relationships.build_comparisons(molecules)
    # Molecule of the week, validated against the same catalog; a bad seed stops the run here.
    queue = featured.compile_queue(molecules)
    # The six doors (everyday chemistry phase 4): every reference resolves and every `requires:`
    # holds against this catalog, its comparisons, its boards and the product pages the transform
    # staged, or the run stops here, naming the door and the fact, before the load and the export.
    staged = json.loads(PRODUCTS_STAGED.read_text()) if PRODUCTS_STAGED.exists() else None
    pairs = json.loads(PRODUCT_PAIRS_STAGED.read_text()) if PRODUCT_PAIRS_STAGED.exists() else None
    door_data = doors.compile_doors(molecules, comparisons, boards, staged, pairs)
    # The two drawings of every /vs pair (phase 5A), carried by key from the shipped
    # compare_drawings.json; a caption on a pair that is not highlighted stops the run here.
    prior_pairs = SNAPSHOTS / snapshot_export.COMPARE_DRAWINGS
    compare = drawings.compile_compare_drawings(
        molecules, comparisons, json.loads(prior_pairs.read_text()) if prior_pairs.exists() else None)
    # Every drawing output against what shipped: a change under an unchanged key, or a key that moved
    # with no input moving, stops the run here, naming each entry, before the load and the export.
    # Renamed addresses (brief PASTED-1): no record, hub or pair is still built at an old address, and every new one is.
    renames.check(molecules)
    renames.check_pairs((compare or {}).get("pairs") or {})
    verdict = drawing_guard.check(molecules, compare, SNAPSHOTS)
    _report_drawings(verdict, summary=not guard)
    drawing_guard.enforce(verdict)
    if guard:
        snapshot_guard.check(molecules, SNAPSHOTS)
    return boards, comparisons, queue, door_data, compare


# ── Stage 3: load ────────────────────────────────────────────────────────────
def stage_load(settings: Settings) -> None:
    _require(MOLECULES, "transform")
    molecules = json.loads(MOLECULES.read_text())
    if not settings.has_supabase:
        log.info("stage 3: load — SUPABASE_URL/SERVICE_KEY not set; skipping DB upserts "
                 "(the static snapshot in stage 4 does not need a DB). %d molecules staged.", len(molecules))
        return
    # Before the client exists: a refusal here leaves the database exactly as it was,
    # not even a failed ingest_run row.
    _preflight(molecules)
    log.info("stage 3: load (idempotent upserts + ingest_run) — %d molecules", len(molecules))
    client = supabase_loader.get_client(settings)
    try:
        counts = supabase_loader.load_all(client, molecules)
        supabase_loader.record_run(client, "load", "ok", sum(counts.values()), notes=json.dumps(counts))
        log.info("  loaded: %s", counts)
    except Exception as e:                      # record the failure, then re-raise
        try:
            supabase_loader.record_run(client, "load", "failed", 0, notes=str(e)[:500])
        except Exception:
            pass
        raise


# ── Stage 4: export ──────────────────────────────────────────────────────────
def stage_export(settings: Settings) -> Path:
    _require(MOLECULES, "transform")
    molecules = json.loads(MOLECULES.read_text())
    boards, comparisons, queue, door_data, compare = _preflight(molecules, guard=False)
    # A pinned build exports only from the inputs main was built from, and keeps its date.
    inputs.before_export()
    # The /vs title names held because the source dropped them (the preflight let them through).
    _report_names_held(name_hold.PAIR_NAMES, relationships.held_pair_names(molecules))
    # The featured builder runs inside export, for the date meta.json gets.
    builder = partial(featured.build_featured, queue, molecules) if queue is not None else None
    # Products staged by transform, the other half of every record's `products` field. Records
    # that list products with no staged file means the two came from different runs: refuse
    # rather than export molecule pages pointing at product pages that would not exist.
    staged = json.loads(PRODUCTS_STAGED.read_text()) if PRODUCTS_STAGED.exists() else None
    if staged is None and any(m.get("products") for m in molecules):
        raise SystemExit(f"molecules.json lists products but there is no {PRODUCTS_STAGED.name}; "
                         f"run `mfetl transform` again")
    # The product comparisons staged beside them (SEO run 2); none without products.
    pairs = (json.loads(PRODUCT_PAIRS_STAGED.read_text())
             if staged is not None and PRODUCT_PAIRS_STAGED.exists() else None)
    # The ledger of every /whats-in/ slug ever published (gate hold, 2026-11-09): never shrinks.
    published = (products_hold.published(products_hold.read_published(), staged, pairs, door_data)
                 if staged is not None else None)
    # Findings (2026-11-21): facts computed from the products this run publishes, one file each in
    # snapshots/findings/. Offline (the label cache), so the weekly refresh keeps them current.
    # The second (2026-11-22): the inactive ingredients the same labels list, grouped by FDA code; a code
    # in no seeded group is named from the FDA's UNII table the products stage already holds.
    if staged is not None:
        unii_table = fda_unii.cached()
        found = {findings.DYES_FINDING: findings.compile_dyes(staged, spl=products.spl_cached,
                                                              routes=products.routes_cached),
                 findings.INACTIVE_FINDING: findings.compile_inactive(
                     staged, spl=products.spl_cached, routes=products.routes_cached,
                     fda_name=unii_table.name if unii_table is not None else None)}
    else:
        found = None
    before = _findings_shipped(found)
    path = snapshot_export.export(molecules, boards, comparisons, featured=builder,
                                  today=inputs.refreshed_date(SNAPSHOTS / snapshot_export.META),
                                  products=staged, product_pairs=pairs, published=published,
                                  doors=door_data, compare_drawings=compare, findings=found)
    non_empty = {k: len(v["entries"]) for k, v in boards.items() if v["entries"]}
    log.info("stage 4: export — %d molecules + %d leaderboards -> %s", len(molecules), len(non_empty), path)
    log.info("  boards: %s", non_empty)
    if door_data and door_data.get("doors"):
        log.info("  doors: %s", ", ".join(f"{d['slug']} ({len(d['stops'])} stops, {'live' if d['live'] else 'dark'})"
                                          for d in door_data["doors"]))
    _log_featured()
    _report_findings(found, before)
    if staged is not None:
        in_findings = {lb.get("slug") for lb in ((found or {}).get(findings.DYES_FINDING) or {}).get("labels") or []
                       if isinstance(lb, dict)}
        _report_labels_ending(staged, in_findings)
    # The 3D shapes of the web's /hold page: only a missing file is made, a published one is carried as it is.
    hold_shapes.write_missing(molecules, SNAPSHOTS / hold_shapes.FOLDER)
    inputs.after_export()                       # last: the record is taken after the run's last read or write of the cache
    return path


def _log_featured() -> None:
    path = SNAPSHOTS / snapshot_export.FEATURED
    if not path.exists():
        log.info("  molecule of the week: no featured.yaml, so no featured.json")
        return
    data = json.loads(path.read_text())
    cur = data["current"]
    log.info("  molecule of the week: %s (Monday %s) %s; archive %d week(s) from %s",
             cur["week"], cur["monday"], cur["slug"], len(data["weeks"]), data["start"])


def stage_featured(settings: Settings) -> Path:
    """Rebuild featured.json from the snapshot already on disk, offline, and nothing else.

    For editing the seed and previewing the result without a full run. It compiles the seed
    against the exported molecule files and keys the file to meta.json's `refreshed` date, the
    same rule export follows, so the next export in the same ISO week finds it byte-identical.
    It never moves meta.json: only a real export decides the snapshot changed.
    """
    molecules_dir = SNAPSHOTS / "molecules"
    meta = SNAPSHOTS / snapshot_export.META
    if not molecules_dir.is_dir() or not meta.exists():
        raise SystemExit("no exported snapshot with a meta.json; run `mfetl export` first")
    molecules = [json.loads(p.read_text()) for p in sorted(molecules_dir.glob("*.json"))]
    refreshed = json.loads(meta.read_text())["refreshed"]
    queue = featured.compile_queue(molecules)
    if queue is None:
        raise SystemExit(f"no {featured.FEATURED_YAML.name}; nothing to build")
    out = SNAPSHOTS / snapshot_export.FEATURED
    out.write_text(json.dumps(featured.build_featured(queue, molecules, refreshed), ensure_ascii=False))
    log.info("featured: rebuilt from %d exported molecules for refreshed %s", len(molecules), refreshed)
    _log_featured()
    return out


def stage_hold_shapes(settings: Settings) -> Path:
    """Make any missing 3D shape of the web's /hold page from the snapshot already on disk, offline, and nothing else.
    To redo one (its record's structure changed), delete its file first (transform/hold_shapes.py)."""
    files = [SNAPSHOTS / "molecules" / f"{slug}.json" for slug in hold_shapes.SLUGS]
    molecules = [json.loads(p.read_text()) for p in files if p.exists()]
    made = hold_shapes.write_missing(molecules, SNAPSHOTS / hold_shapes.FOLDER)
    log.info("hold shapes: %d made (%s)", len(made), ", ".join(made) or "none missing")
    return SNAPSHOTS / hold_shapes.FOLDER


def run_all(settings: Settings) -> None:
    inputs.before_run()
    stage_seed(settings)
    stage_fetch(settings)
    stage_transform(settings)
    stage_load(settings)
    stage_export(settings)
