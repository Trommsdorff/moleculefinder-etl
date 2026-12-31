"""The fix agent's checks (trust review 8; ``fix.py`` copies this file into the agent's folder as ``tools/fix_checks.py``
and writes ``checks.sh`` to run it; the agent may run them and may not edit them). Standard library only: it runs
with ``python -I`` inside the sandbox, the job's environment and the agent's alike.

    ./checks.sh help
    ./checks.sh etl        the ETL suite; ruff at main's count; the pinned build twice, byte-identical, with no network;
                           the built snapshot committed; no drawing, part layer, pair or repeat unit changed against main
    ./checks.sh web        the web's snapshot equals the ETL's; the CI sequence the way CI runs it (rm -rf .next,
                           verify-snapshot, typecheck, the tests with no build, the build, the tests on the build: the
                           built-pages claim check is among them); American spelling on every built page (the gate's
                           rule 8, brief PASTED-1 line 8); the frozen text identical to main's build
    ./checks.sh reviews    the reviews of the eligible lines against the local build (served on localhost), compared
                           with the same reviews on main's build (made by the job before the session)
    ./checks.sh all        etl, web and reviews, in that order, on the branches' tips: the run the report rests on
    ./checks.sh serve start|stop   the local build on http://127.0.0.1:<port> (the only server the agent may start).
                           start refuses a port that is taken and a build that is not this clone's; stop says "stopped" only
                           when the server is gone and the port is silent, else it names the pid and fails
    ./checks.sh baseline   the job's, before the session: main's build, its frozen text, the reviews on it

A BRIEF SESSION (AUTOMATION-1, config ``"mode": "brief"``) runs the same checks with two differences: a frozen string
that differs from main's build does not fail ``web``; every difference is written to ``checks/frozen-diff.md`` in the
changes file's line format, for the session to copy into CHANGES.md with the brief line behind each (the publish gate
holds any difference CHANGES.md does not list); and a drawing that would change does not fail ``etl``; it is listed as
what the gate will HOLD.

Each run writes ``checks/<what>-<stamp>.json`` in the agent's folder (the tips it ran on, every step and its result) and
prints a short summary. Database keys are blank in every step.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CFG: dict = {}
BLANK = {"SUPABASE_URL": "", "SUPABASE_SERVICE_KEY": "", "SUPABASE_DB_URL": "", "NEXT_TELEMETRY_DISABLED": "1",
         "PYTHONDONTWRITEBYTECODE": "1"}
DRAWING_KEYS = ("structure_svg", "structure_parts", "structure_repeat_unit", "structure_svg_key", "structure_display")
REVIEW_ARGS = {"facts": ["--full"], "findings": [], "walk": [], "drawings": ["--no-live"]}
SITE_REVIEWS = ("facts", "findings", "walk")
#: Tests that cannot pass inside the agent's box, found by running the suite there (the rehearsal, 2026-11-30): two
#: that read DailyMed over the network, the reader walk's tests that start a browser, and the chemistry read's tests that
#: start and signal process groups. The box's run leaves out exactly these and says so; the ACCEPT session runs the whole
#: suite outside the box before anything merges. A new test that fails only in the box is added here by a person.
SANDBOX_DESELECT = (
    "tests/test_products.py::test_warm_asks_pubchem_for_the_parent_of_each_unclaimed_label_unii_once",
    "tests/test_unii_matching.py::test_warm_asks_parents_by_the_fda_cid_when_it_has_one_and_by_synonym_otherwise",
    "tests/test_review_chemistry.py::test_the_proof_passes_a_box_that_holds_and_catches_one_that_does_not",
    "tests/test_review_chemistry.py::test_the_time_limit_ends_the_session",
    "tests/test_review_chemistry.py::test_a_whole_run_reports_queues_and_advances_only_what_finished",
    "tests/test_review_chemistry.py::test_a_usage_limit_stops_it_reports_what_finished_and_never_retries",
    "tests/test_review_chemistry.py::test_a_broken_box_means_no_session",
    # These start a stand-in `claude` (they came with TRUST-11A, after this list). In the box they failed in the brief
    # runner's rehearsal (2026-12-15): their stand-in named an interpreter under "Application Support" on its "#!" line,
    # which a space breaks (fixed in the tests), and the box may refuse the stand-in too. The publish gate runs them,
    # outside the box, on every candidate.
    "tests/test_review_chemistry.py::test_when_the_live_commit_cannot_be_told_the_read_does_not_run",
    *(f"tests/test_review_checker.py::{t}" for t in (
        "test_the_session_is_never_given_the_readers_reasoning_or_source",
        "test_the_proof_passes_a_box_that_holds_and_catches_one_that_does_not",
        "test_approved_only_with_the_readers_sure_the_checkers_agree_a_right_correction_and_a_source_it_read",
        "test_an_approved_line_that_is_held_stays_held", "test_a_source_it_did_not_read_or_outside_the_list_is_unsure",
        "test_disagree_and_unsure_carry_both_views_into_coworks_file",
        "test_a_line_the_session_did_not_reach_is_marked_not_dropped")),
    *(f"tests/test_review_walk.py::{t}" for t in (
        "test_it_walked_every_page_at_both_widths_and_checked_pixels", "test_1_overflow", "test_2_drawings_and_part_chips",
        "test_3_model", "test_4_machinery", "test_5_things_that_work", "test_6_leftovers",
        "test_7_a_break_at_a_declared_soft_hyphen_is_fine_and_any_other_is_a_finding", "test_7_cut_off",
        "test_8_copy_rules_and_names_are_not_claims", "test_no_event_and_no_analytics_request_reaches_the_server",
        "test_screenshots_and_strip_labels", "test_the_page_text_is_saved_beside_the_strips_at_1280",
        # PASTED-4 (2026-12-22): they start a browser and kill it; the publish gate runs them, outside the box
        "test_a_stalled_browser_is_replaced_and_costs_one_page_at_most", "test_a_stall_is_said_in_the_report",
        "test_the_driver_that_would_be_killed_is_found")),
)


def P(key: str) -> Path:
    return Path(CFG[key])


def work() -> Path:
    return P("work")


def env() -> dict:
    e = dict(os.environ)
    e.update(BLANK)
    return e


def sh(cmd: list[str], cwd: Path, timeout: float = 3600) -> dict:
    t = time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=str(cwd), env=env(), check=False, capture_output=True, text=True, timeout=timeout)
        rc, outp = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        rc, outp = 124, f"timed out after {timeout} s: {e}"
    tail = "\n".join(outp.strip().splitlines()[-25:])
    return {"cmd": " ".join(cmd), "rc": rc, "seconds": round(time.monotonic() - t, 1), "tail": tail, "_out": outp}


def tip(repo: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=False, capture_output=True, text=True).stdout.strip()


def tips() -> dict:
    return {"etl": tip(P("etl")), "web": tip(P("web"))}


def tree_hash(d: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in d.rglob("*") if p.is_file()):
        h.update(str(f.relative_to(d)).encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def write(what: str, data: dict) -> Path:
    d = work() / "checks"
    d.mkdir(exist_ok=True)
    f = d / f"{what}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    def strip(x):
        if isinstance(x, dict):
            x.pop("_out", None)
            for v in x.values():
                strip(v)
        elif isinstance(x, list):
            for v in x:
                strip(v)
    strip(data)
    f.write_text(json.dumps(data, indent=1) + "\n")
    print(f"{what.upper()}: {'PASSED' if data.get('passed') else 'FAILED'}" +
          (": " + "; ".join(data.get("failed") or []) if data.get("failed") else "") + f"  ({f.name})")
    return f


# ── the ETL ──────────────────────────────────────────────────────────────────────────────────────────────────────────
RENAME_PREFIX = {"molecules": "m/", "hubs": "in/", "pairs": "vs/"}


def _show(repo: Path, rev: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=repo, check=False, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def new_renames(etl: Path, base: str) -> dict[str, dict[str, str]]:
    """The addresses this branch moves, {kind: {old: new}}: in the branch's ``renames.json`` (what the build writes from
    ``slug_renames.yaml``) and not in main's (PASTED-9 line 10). An address main already moved is not new."""
    def load(rev: str) -> dict:
        try:
            d = json.loads(_show(etl, rev, "data/snapshots/renames.json") or "{}")
        except ValueError:
            d = {}
        return {k: dict(d.get(k) or {}) for k in RENAME_PREFIX}
    a, b = load(base), load("HEAD")
    return {k: {o: n for o, n in b[k].items() if a[k].get(o) != n} for k in RENAME_PREFIX}


def rekey_renamed(main: dict, branch: dict, renames: dict) -> tuple[dict, list[tuple[str, str]]]:
    """Main's frozen pages with each moved page under its new address, so it is compared with itself: only a page main has
    and the branch does not, whose new address the branch has and main does not. (the pages, [(old, new)])"""
    out, moved = dict(main), []
    for kind, prefix in RENAME_PREFIX.items():
        for old, new in ((renames or {}).get(kind) or {}).items():
            o, n = prefix + old, prefix + new
            if o in main and o not in branch and n in branch and n not in main:
                out[n] = out.pop(o)
                moved.append((o, n))
    return out, moved


def _pair_changes(name: str, old: str, new: str, renames: dict) -> list[str]:
    """Each pair whose drawings differ, by its address; a moved pair (its own address and its molecules' are new, so its
    key is) is compared with itself."""
    try:
        a, b = json.loads(old), json.loads(new)
        pa, pb = dict(a.get("pairs") or {}), dict(b.get("pairs") or {})
    except (ValueError, AttributeError):
        return [f"{name}: the pair drawings moved"]
    mol = renames.get("molecules") or {}
    for o, n in (renames.get("pairs") or {}).items():
        if o in pa and n not in pa and o not in pb and n in pb:
            e = dict(pa.pop(o))
            for side in ("a", "b"):
                e[side] = mol.get(e.get(side), e.get(side))
            pa[n] = {**e, "key": pb[n].get("key")}
    out = [f"{name}: the pair drawings moved: {s}" for s in sorted(set(pa) | set(pb)) if pa.get(s) != pb.get(s)]
    if {k: v for k, v in a.items() if k != "pairs"} != {k: v for k, v in b.items() if k != "pairs"}:
        out.append(f"{name}: the pair drawings moved (their recipe)")
    return out


def drawing_changes(etl: Path, base: str) -> list[str]:
    """Every drawing, part layer, pair drawing and repeat unit in the committed snapshot against main's: none may move.
    A molecule whose address this branch moves (``new_renames``) is compared with itself under its old address."""
    snap = "data/snapshots"
    renames = new_renames(etl, base)
    was, gone = {}, set()
    for o, n in renames["molecules"].items():
        old_f, new_f = f"{snap}/molecules/{o}.json", f"{snap}/molecules/{n}.json"
        if (_show(etl, base, old_f) is not None and _show(etl, "HEAD", old_f) is None
                and _show(etl, base, new_f) is None and _show(etl, "HEAD", new_f) is not None):
            was[new_f] = old_f
            gone.add(old_f)
    names = subprocess.run(["git", "diff", "--name-only", f"{base}..HEAD", "--", snap], cwd=etl, check=False, capture_output=True,
                           text=True).stdout.split()
    bad = []
    for n in names:
        if n in gone:
            continue
        old = subprocess.run(["git", "show", f"{base}:{was.get(n, n)}"], cwd=etl, check=False, capture_output=True, text=True)
        new = subprocess.run(["git", "show", f"HEAD:{n}"], cwd=etl, check=False, capture_output=True, text=True)
        if n.endswith("compare_drawings.json"):
            if old.stdout != new.stdout:
                bad += _pair_changes(n, old.stdout, new.stdout, renames)
            continue
        if not n.endswith(".json") or old.returncode != 0 or new.returncode != 0:
            if old.returncode != 0 and new.returncode == 0 and "/molecules/" in n:
                bad.append(f"{n}: a new molecule (a drawing added)")
            elif new.returncode != 0 and "/molecules/" in n:
                bad.append(f"{n}: a molecule removed (a drawing removed)")
            continue
        try:
            a, b = json.loads(old.stdout), json.loads(new.stdout)
        except ValueError:
            continue
        if isinstance(a, dict) and isinstance(b, dict):
            for k in DRAWING_KEYS:
                if a.get(k) != b.get(k):
                    bad.append(f"{n}: {k}")
    return bad


def pytest_summary(out: str, most: int = 8) -> str:
    """pytest -q's last word: its counts line ("1 failed, 814 passed in 51s", with or without "=" around it), then the
    failing tests by name. (Its "short test summary info" header is not a summary: the gate's record said only that in
    the brief runner's rehearsal, 2026-12-15.)"""
    lines = [ln.strip() for ln in (out or "").strip().splitlines()]
    counts = next((ln.strip("= ") for ln in reversed(lines)
                   if re.search(r"\b\d+ (passed|failed|errors?|skipped|deselected)\b", ln)), None)
    bad = [ln.split(" - ")[0].split(" ", 1)[1] for ln in lines if ln.startswith(("FAILED ", "ERROR ")) and " " in ln]
    text = counts or (lines[-1][:200] if lines else "no output")
    if bad:
        text += ": " + "; ".join(bad[:most]) + (f"; and {len(bad) - most} more" if len(bad) > most else "")
    return text


def check_etl() -> dict:
    etl, py = P("etl"), "./.venv/bin/python3"
    steps, failed = [], []
    desel = [a for t in SANDBOX_DESELECT for a in ("--deselect", t)]
    s = sh([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", *desel], etl, 1800)
    m = re.search(r"(\d+) passed", s["_out"])
    s["summary"] = pytest_summary(s["_out"])
    s["left_out_in_the_box"] = len(SANDBOX_DESELECT)
    steps.append({"step": f"the ETL suite (all but the {len(SANDBOX_DESELECT)} tests that cannot run in the box)", **s})
    if s["rc"] != 0 or not m:
        failed.append(f"the ETL suite: {s['summary']}")
    s = sh(["./.venv/bin/ruff", "check", "."], etl, 600)
    n = re.search(r"Found (\d+) error", s["_out"])
    count = int(n.group(1)) if n else (0 if s["rc"] == 0 else None)
    s["summary"] = f"ruff {count} (main {CFG.get('ruff_base')})"
    steps.append({"step": "ruff", **s})
    if count is None or (CFG.get("ruff_base") is not None and count > CFG["ruff_base"]):
        failed.append(f"ruff: {count} errors, main has {CFG.get('ruff_base')}")
    hashes = []
    for i in (1, 2):
        s = sh([py, "-m", "moleculefinder_etl.cli", "all"], etl, 3600)
        s["summary"] = "; ".join(ln.strip() for ln in s["_out"].splitlines()
                                 if re.search(r"structure drawings:|structure parts:|compare drawings:|repeat units:|DrawingChanged|STOPPED", ln))[:600]
        steps.append({"step": f"the pinned build, run {i} (no network)", **s})
        if s["rc"] != 0:
            failed.append(f"the pinned build run {i} failed: {s['tail'][-300:]}")
            break
        hashes.append(tree_hash(etl / "data" / "snapshots"))
    if len(hashes) == 2 and hashes[0] != hashes[1]:
        failed.append("the two pinned builds differ (not byte-identical)")
    steps.append({"step": "byte-identical", "hashes": hashes})
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=etl, check=False, capture_output=True, text=True).stdout.strip()
    steps.append({"step": "the built snapshot is the committed one", "dirty": dirty.splitlines()[:30]})
    if dirty:
        failed.append(f"the build left {len(dirty.splitlines())} paths differing from the commit (commit the rebuilt "
                      f"snapshot, or the build is not what the branch says): {dirty.splitlines()[0]}")
    changed = subprocess.run(["git", "diff", "--name-only", f"{CFG['etl_base']}..HEAD", "--", "data/snapshots"], cwd=etl,
                             check=False, capture_output=True, text=True).stdout.split()
    steps.append({"step": "snapshot files changed against main", "files": changed[:200], "count": len(changed)})
    bad = drawing_changes(etl, CFG["etl_base"])
    steps.append({"step": "the drawing guard against main (nothing may be listed)", "listed": bad})
    held = []
    if bad and CFG.get("mode") == "brief":
        said = ("the publish gate will HOLD this branch, unless the header carries an approval of the kind drawing that "
                f"names each molecule: {len(bad)} drawing entries change: {', '.join(bad[:5])}")
        held = [said]
        print(said)
    elif bad:
        failed.append(f"{len(bad)} drawing entries changed: {', '.join(bad[:5])}")
    return {"what": "etl", "tips": tips(), "passed": not failed, "failed": failed, "held": held, "steps": steps}


# ── the web ──────────────────────────────────────────────────────────────────────────────────────────────────────────
#: scripts/frozen-text.mjs runs its command line only when import.meta.url equals "file://" + its path, which is never
#: true under a folder whose name has a space ("Application Support"): it would exit 0 having written nothing. So its
#: exported extract and compare are called through this driver, and an extraction of no page is a failure.
FROZEN_DRIVER = r"""
import fs from "node:fs";
import { extract, compare } from "./scripts/frozen-text.mjs";
const [cmd, a, b] = [process.env.FT_CMD, process.env.FT_A, process.env.FT_B];
if (cmd === "extract") {
  const res = extract(a);
  const n = Object.keys(res).length;
  if (!n) { console.log("FAIL: no page extracted"); process.exit(1); }
  fs.writeFileSync(b, JSON.stringify(res, null, 0));
  console.log(`${n} pages extracted`);
} else {
  const { problems, seen, warnings } = compare(JSON.parse(fs.readFileSync(a, "utf8")), JSON.parse(fs.readFileSync(b, "utf8")));
  console.log(`expected differences seen: ${seen.length}`);
  // an allowance main already carries allows nothing (brief PASTED-3): named, never a failure
  for (const w of (warnings ?? []).slice(0, 10)) console.log(`WARNING: ${w}`);
  if (problems.length) { console.log(`FAIL, ${problems.length} unexpected:\n  ${problems.slice(0, 40).join("\n  ")}`); process.exit(1); }
  console.log("OK: every frozen string identical to main's build");
}
"""


def frozen_js(web: Path, cmd: str, a: str, b: str) -> dict:
    os.environ.update({"FT_CMD": cmd, "FT_A": a, "FT_B": b})
    try:
        return sh(["node", "--input-type=module", "-e", FROZEN_DRIVER], web, 900)
    finally:
        for k in ("FT_CMD", "FT_A", "FT_B"):
            os.environ.pop(k, None)


TITLE_FIELDS = ("title", "og:title")
DESCRIPTION_FIELDS = ("description", "og:description", "twitter:description")


def frozen_differences(main: dict, branch: dict) -> list[dict]:
    """The same grouping as the publish gate's ``frozen_diff``: one entry per page and kind (a title with its og:title,
    a description with its OpenGraph and Twitter copies), pages on both builds only. ``_allowed`` is not a page: it is
    where an extract keeps the allowances its own tree listed (web scripts/frozen-text.mjs, brief PASTED-3)."""
    seen: dict = {}
    for page in sorted((set(main) & set(branch)) - {"_allowed"}):
        a, b = main[page] or {}, branch[page] or {}
        for field in sorted(set(a) | set(b)):
            if json.dumps(a.get(field), sort_keys=True) == json.dumps(b.get(field), sort_keys=True):
                continue
            kind = "title" if field in TITLE_FIELDS else "description" if field in DESCRIPTION_FIELDS else field
            path = "/" if page in ("index", "") else "/" + page
            seen.setdefault((path, kind), {"page": path, "kind": kind, "before": a.get(field), "after": b.get(field)})
    return list(seen.values())


def frozen(web: Path, out_json: Path) -> dict:
    return frozen_js(web, "extract", ".next/server/app", str(out_json))


def check_web() -> dict:
    web, etl = P("web"), P("etl")
    steps, failed = [], []
    same = sh(["diff", "-rq", str(etl / "data" / "snapshots"), str(web / "data" / "snapshots")], web, 300)
    steps.append({"step": "the web's snapshot is the ETL's", **same})
    if same["rc"] != 0:
        failed.append("the web's data/snapshots differs from the ETL's (npm run sync-data, then commit it)")
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=web, check=False, capture_output=True,
                           text=True).stdout.strip()
    if dirty:
        failed.append(f"uncommitted changes in the web clone: {dirty.splitlines()[0]}")
    shutil.rmtree(web / ".next", ignore_errors=True)
    seq = [("verify-snapshot", ["npm", "run", "verify-snapshot"]), ("typecheck", ["npm", "run", "typecheck"]),
           ("the tests with no build", ["npm", "test"]), ("the build", ["npm", "run", "build"]),
           ("the tests on the build (the built-pages claim check among them)", ["npm", "test"])]
    for name, cmd in seq:
        s = sh(cmd, web, 3600)
        t = re.findall(r"Tests\s+(.*)", s["_out"])
        s["summary"] = t[-1].strip() if t else s["tail"][-200:]
        steps.append({"step": name, **s})
        if s["rc"] != 0:
            failed.append(f"{name}: {s['summary'][:300]}")
            break
    else:
        # American spelling on every built page (brief PASTED-1 line 8, 2026-12-20): the publish gate's rule 8, the same
        # check (moleculefinder_etl/review/spelling.py, run from the branch's ETL); a British form fails ``web`` here, so
        # the session sees what the gate would HOLD. Every finding: checks/spelling.json.
        (work() / "checks").mkdir(exist_ok=True)
        sp = sh(["./.venv/bin/python3", "-m", "moleculefinder_etl.review.spelling", "--app",
                 str(web / ".next" / "server" / "app"), "--snapshot", str(web / "data" / "snapshots"), "--json",
                 str(work() / "checks" / "spelling.json")], etl, 900)
        sp["summary"] = sp["tail"][-400:]
        steps.append({"step": "American spelling on the built pages (the gate's rule 8)", **sp})
        if sp["rc"] != 0:
            failed.append(f"British spelling on the built pages (the gate would HOLD; checks/spelling.json): "
                          f"{sp['tail'][-300:]}")
        branch_json = work() / "checks" / "frozen-branch.json"
        branch_json.parent.mkdir(exist_ok=True)
        s = frozen(web, branch_json)
        steps.append({"step": "frozen text: extract from the branch's build", **s})
        if CFG.get("mode") == "brief":
            diffs = []
            if s["rc"] == 0:
                tip_pages = json.loads(branch_json.read_text())
                main_pages, _moved = rekey_renamed(json.loads((work() / "baseline" / "frozen-main.json").read_text()), tip_pages,
                                                   new_renames(etl, CFG["etl_base"]) if CFG.get("etl_base") else {})
                diffs = frozen_differences(main_pages, tip_pages)
            md = work() / "checks" / "frozen-diff.md"
            md.write_text("\n".join(f"- {d['page']} {d['kind']} (brief line ?): {json.dumps(d['before'])[:160]} -> "
                                     f"{json.dumps(d['after'])[:160]}" for d in diffs) + "\n")
            steps.append({"step": "frozen text against main's build (a brief: every difference listed in "
                                  "checks/frozen-diff.md, to copy into CHANGES.md with its brief line)", "count": len(diffs)})
            print(f"FROZEN: {len(diffs)} differences from main's build, listed in checks/frozen-diff.md")
            if s["rc"] != 0:
                failed.append(f"the frozen strings could not be extracted: {s['tail'][-300:]}")
        else:
            c = frozen_js(web, "compare", str(work() / "baseline" / "frozen-main.json"), str(branch_json))
            c["summary"] = c["tail"][-400:]
            steps.append({"step": "frozen text against main's build (must be identical)", **c})
            if s["rc"] != 0 or c["rc"] != 0:
                failed.append(f"the frozen-text check: {c['tail'][-300:]}")
        (work() / "checks" / "web-built-tip").write_text(tip(web))
    return {"what": "web", "tips": tips(), "passed": not failed, "failed": failed, "steps": steps}


# ── the local build, served ──────────────────────────────────────────────────────────────────────────────────────────
def pidfile() -> Path:
    return work() / "tmp" / "serve.pid"


#: The local test copy is proved gone, and proved to be ours (brief test-server-stop-2026-12, Garrett 2026-12-30): on
#: 2026-12-29 ``serve stop`` said "stopped" over a server that was still running, and ``serve start`` took any 200 on the port.
STOP_WAIT_S = 10                   # after SIGTERM, then again after SIGKILL
START_WAIT_S = 120
SERVER: subprocess.Popen | None = None      # the server this process started (its own child, which it must also reap)


def port_answers(port: int) -> bool:
    """Something takes a connection on the port. Only a refused connection is silence: anything unclear counts as an answer."""
    try:
        socket.create_connection(("127.0.0.1", port), timeout=2).close()
    except ConnectionRefusedError:
        return False
    except OSError:
        return True
    return True


def port_held(port: int) -> str | None:
    """Why no server of ours can have the port (it answers, or another process holds it without answering), else None."""
    if port_answers(port):
        return "another process already has it"
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)      # a connection just closed does not hold it
        try:
            s.bind(("127.0.0.1", port))
        except OSError as e:
            return f"another process holds it ({e.strerror})"
    return None


def group_gone(pid: int) -> bool:
    """No process of the server's group is left. "Not permitted" is not gone."""
    if SERVER is not None and SERVER.pid == pid:
        SERVER.poll()
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except OSError:
        return False
    return False


def get_local(path: str, timeout: float = 5) -> int:
    """The status the local server gives a path; no proxy is ever asked."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{int(CFG['port'])}{path}", timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def server_problem() -> str | None:
    """Why what answers on the port cannot be trusted to be this clone's build, else None: our own process must be alive, and
    it must serve the file Next names after the build (``.next/BUILD_ID``), which a server of any other build does not have."""
    if SERVER is None or SERVER.poll() is not None:
        return "our own server is not running, so whatever answers on the port is not ours"
    try:
        build = (P("web") / ".next" / "BUILD_ID").read_text().strip()
        status = get_local(f"/_next/static/{build}/_buildManifest.js", 30) if build else None
    except (OSError, ValueError, http.client.HTTPException) as e:
        return f"the build it serves could not be read ({e})"
    if status != 200:
        return f"the build it serves is not this clone's ({build or 'no BUILD_ID'}: {status})"
    return None if SERVER.poll() is None else "our own server ended"


def serve_stop() -> int:
    """0 only when the server's processes are gone and the port is silent; else the pid file stays and the words say why."""
    port = int(CFG["port"])
    try:
        pid = int(pidfile().read_text())
        if pid <= 1:                                        # a group number that would mean "every process" or our own
            raise ValueError(pid)
    except FileNotFoundError:
        if port_answers(port):
            print(f"SERVE: NOT STOPPED: port {port} still answers, and no pid file says the server is ours")
            return 2
        print("SERVE: stopped (none of ours was running)")
        return 0
    except (OSError, ValueError) as e:
        print(f"SERVE: NOT STOPPED: {pidfile()} does not name a process ({e})")
        return 2
    refused = None
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if not group_gone(pid):
            try:
                os.killpg(pid, sig)
            except ProcessLookupError:
                pass
            except OSError as e:
                refused = e.strerror
        end = time.monotonic() + STOP_WAIT_S
        while True:
            gone = group_gone(pid)
            if gone and not port_answers(port):
                pidfile().unlink(missing_ok=True)
                print("SERVE: stopped")
                return 0
            if time.monotonic() >= end:
                break
            time.sleep(0.2)
        if gone:                                            # nothing of ours is left to signal
            break
    if gone:
        print(f"SERVE: NOT STOPPED: our server (pid {pid}) is gone, but something else answers on port {port}")
    else:
        print(f"SERVE: NOT STOPPED: the server (pid {pid}) is still running"
              + (f"; the signal was refused ({refused})" if refused else "") + "; the job that started this session stops it")
    return 2


def serve_start() -> int:
    global SERVER
    web, port = P("web"), int(CFG["port"])
    if not (web / ".next" / "BUILD_ID").exists():
        print("SERVE: no build (run ./checks.sh web first)")
        return 2
    if pidfile().exists() and serve_stop() != 0:
        print("SERVE: NOT STARTED: the earlier server could not be stopped")
        return 2
    held = port_held(port)
    if held:
        print(f"SERVE: NOT STARTED: port {port} is taken: {held}")
        return 2
    with open(work() / "tmp" / "serve.log", "w") as log:
        SERVER = subprocess.Popen([str(web / "node_modules" / ".bin" / "next"), "start", "-p", str(port), "-H", "127.0.0.1"],
                                  cwd=str(web), env=env(), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    pidfile().write_text(str(SERVER.pid))
    wrong, end = f"the server did not answer in {START_WAIT_S} s", time.monotonic() + START_WAIT_S
    while time.monotonic() < end:
        if SERVER.poll() is not None:
            wrong = f"our own server ended (exit {SERVER.returncode}; tmp/serve.log)"
            break
        try:
            up = get_local("/") == 200
        except (OSError, ValueError, http.client.HTTPException):
            up = False
        if up:
            wrong = server_problem()
            break
        time.sleep(0.5)
    if wrong is None:
        print(f"SERVE: http://127.0.0.1:{port}/ (pid {SERVER.pid})")
        return 0
    print(f"SERVE: NOT STARTED: {wrong}")
    serve_stop()
    return 2


def serve(action: str) -> int:
    if action not in ("start", "stop"):
        print(f"SERVE: unknown: {action} (start or stop)")
        return 2
    return serve_stop() if action == "stop" else serve_start()


def reviews_served(dest: Path, names: list[str]) -> tuple[dict | None, list[str]]:
    """The reviews on the local build, with every reason they may not count (line 4 of the brief): the server never started
    as ours, was not ours or not this build when they ended, or could not be stopped. (None, reasons) when none ran."""
    if serve("start") != 0:
        return None, ["the local build could not be served"]
    try:
        got = run_reviews(dest, names)
        wrong = server_problem()
    finally:
        stopped = serve("stop")
    return got, ([f"the reviews did not read this clone's build to the end: {wrong}"] if wrong else []) + (
        ["the local server could not be stopped"] if stopped != 0 else [])


def run_reviews(dest: Path, names: list[str]) -> dict:
    etl = P("etl")
    site = f"http://127.0.0.1:{CFG['port']}"
    got = {}
    for r in names:
        out = dest / r
        out.mkdir(parents=True, exist_ok=True)
        cmd = ["./.venv/bin/python3", "-m", f"moleculefinder_etl.review.{r}", "--out", str(out), "--date", CFG["day"],
               *REVIEW_ARGS.get(r, [])] + (["--site", site] if r in SITE_REVIEWS else [])
        s = sh(cmd, etl, 3600)
        rep = out / f"{r}-{CFG['day']}.json"
        data = json.loads(rep.read_text()) if rep.exists() else None
        got[r] = {"rc": s["rc"], "seconds": s["seconds"], "verdict": (data or {}).get("verdict"),
                  "classes": sorted((data or {}).get("classes") or {}), "ran": data is not None, "tail": s["tail"][-600:]}
    return got


def check_reviews() -> dict:
    names = list(CFG.get("reviews") or [])
    failed, res = [], {}
    if not names:
        return {"what": "reviews", "tips": tips(), "passed": True, "failed": [], "reviews": {},
                "note": "no eligible line comes from a review that can read a local build"}
    built = (work() / "checks" / "web-built-tip")
    if not built.exists() or built.read_text().strip() != tip(P("web")):
        return {"what": "reviews", "tips": tips(), "passed": False,
                "failed": ["the local build is not of the web tip (run ./checks.sh web first)"], "reviews": {}}
    after, failed = reviews_served(work() / "checks" / f"reviews-{time.strftime('%Y%m%d-%H%M%S')}", names)
    if after is None:
        return {"what": "reviews", "tips": tips(), "passed": False, "failed": failed, "reviews": {}}
    before = json.loads((work() / "baseline" / "reviews-before.json").read_text())
    for r in names:
        b, a = before.get(r) or {}, after[r]
        if not a["ran"]:
            failed.append(f"the {r} review did not run on the branch's build: {a['tail'][-200:]}")
            continue
        new = sorted(set(a["classes"]) - set(b.get("classes") or []))
        gone = sorted(set(b.get("classes") or []) - set(a["classes"]))
        res[r] = {"before": b.get("classes"), "after": a["classes"], "gone": gone, "new": new, "verdict": a["verdict"]}
        if new:
            failed.append(f"{r}: new on the branch: {'; '.join(new)[:300]}")
    return {"what": "reviews", "tips": tips(), "passed": not failed, "failed": failed, "reviews": res}


def baseline() -> int:
    """The job's, before the session: main's web build, its frozen text, the reviews on it; then the build is removed."""
    web = P("web")
    b = work() / "baseline"
    b.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(web / ".next", ignore_errors=True)
    s = sh(["npm", "run", "build"], web, 3600)
    if s["rc"] != 0:
        print(f"BASELINE: main's build failed: {s['tail'][-300:]}")
        return 2
    f = frozen(web, b / "frozen-main.json")
    if f["rc"] != 0:
        print(f"BASELINE: the frozen text could not be extracted: {f['tail'][-300:]}")
        return 2
    names = list(CFG.get("reviews") or [])
    before = {}
    if names:
        before, wrong = reviews_served(b / "reviews-before", names)
        if wrong:
            print(f"BASELINE: {'; '.join(wrong)}")
            return 2
    (b / "reviews-before.json").write_text(json.dumps(before, indent=1) + "\n")
    shutil.rmtree(web / ".next", ignore_errors=True)
    print("BASELINE: main's build, its frozen text" + (f", the reviews before ({', '.join(names)})" if names else ""))
    return 0 if all(v.get("ran") for v in before.values()) else 2


def main(argv=None) -> int:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--config", required=True)
    p.add_argument("what", nargs="?", default="help")
    p.add_argument("arg", nargs="?")
    a = p.parse_args(argv)
    CFG.update(json.loads(Path(a.config).read_text()))
    if a.what == "help":
        print(__doc__)
        return 0
    if a.what == "serve":
        return serve(a.arg or "start")
    if a.what == "baseline":
        return baseline()
    if a.what in ("etl", "web", "reviews"):
        d = {"etl": check_etl, "web": check_web, "reviews": check_reviews}[a.what]()
        write(a.what, d)
        return 0 if d["passed"] else 1
    if a.what == "all":
        start = tips()
        parts = {"etl": check_etl()}
        parts["web"] = check_web() if parts["etl"]["passed"] else {"passed": False, "failed": ["not run: the ETL failed"]}
        parts["reviews"] = check_reviews() if parts["web"]["passed"] else {"passed": False, "failed": ["not run: the web failed"]}
        failed = [f"{k}: {x}" for k, v in parts.items() for x in v.get("failed") or []]
        if tips() != start:
            failed.append("a commit landed while the checks ran: run them again")
        d = {"what": "all", "tips": start, "passed": not failed, "failed": failed,
             "summary": {k: v.get("passed") for k, v in parts.items()},
             "reviews": (parts["reviews"].get("reviews") or {}), "parts": parts}
        write("all", d)
        return 0 if d["passed"] else 1
    print(f"unknown: {a.what} (./checks.sh help)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
