"""THE PUBLISH GATE (`mfetl review publish`; brief ../AUTOMATION-1-BRIEF-RUNNER-PROMPT.md section A; runbook
docs/MAC-BRIEFS-AND-PUBLISHING.md).

Garrett, 2026-12-13: briefs and fixes publish themselves, "Max 1 per day for now". No agent session ever holds the right
to push. A session builds on a branch in its own boxed copy (the fix agent's box); THIS code, with no agent, decides,
publishes, watches the deploy smoke and reverts. The session's own word that a check passed counts for nothing.

THE CANDIDATE: a finished branch pair (ETL, web) from a boxed session, with its report and changes file, and for a brief
the brief's header (the titles and descriptions it may change, the pages it adds or removes with their ruling dates).
The gate fetches the branches into fresh clones of GitHub's main (its own folder, never the real repositories), merges
each one ``--no-ff`` onto main, and checks THE MERGE, which is exactly what it would push.

IT PUBLISHES ONLY WHEN EVERY LINE HOLDS. Otherwise the verdict is HELD (a person rules) or BLOCKED (something is
broken), with every reason:
1. It reruns, on the merged tips: the ETL suite; ruff at main's count; the pinned ``sync-inputs`` and ``mfetl all``
   twice byte-identical, the build leaving the commit clean, no PubChem request; the weekly dry run to
   ``DRY RUN complete``; the web CI sequence the way CI runs it; the web's snapshot equal to the ETL's. A red one:
   BLOCKED (``ops.etl_checks``, ``ops.web_checks``, ``ops.dry_run``).
2. The drawing guard against main lists nothing. Any new or changed drawing, part layer, pair or repeat unit: HELD.
3. Every frozen string (titles and descriptions above all) that differs from main's build is in the changes file with
   the brief line behind it, and the titles and descriptions changed are within the header's limit. One unexplained
   change: HELD (``frozen_problems``).
4. Pages added or removed (the built sitemap against production's) are exactly those the header declares, each with
   the date of the ruling that allows it. Anything else: HELD (``page_problems``).
5. No protected path changed (``PROTECTED``: this gate and the runner; the fix agent's box, checks and instructions;
   the weekly guards; the smoke's checking code, never its table of expected answers; the source-licence rule;
   migrations and anything that reaches the database; workflows; ``vercel.json``; the legal pages; the dependency
   locks), no hold removed or shortened in ``fix_holds.yaml`` (adding or extending one is allowed), no test deleted.
   Any of these: HELD, unless the brief's header declares the file (``protected:``) and, for the files that hold a
   safety check, a legal page, the database, a drawing or the dataset, records Garrett's yes (``approvals:``). The
   classes are ``CLASSES``; keys and ``.env*`` are never opened by any header (PASTED-9, 2026-12-28).
6. Quiet (``quiet_reasons``): no weekly refresh, news job, review, checker, agent or Claude Code session in the
   MoleculeFinder folder running; not within 15 minutes of a news slot; not from Sunday 23:00 Eastern until Monday's
   refresh has published; no open "FAILED" alarm issue; both of the Mac's mains level with GitHub. Otherwise it
   WAITS (never forces), up to ``max_wait_s``; still not quiet then: HELD, with why.
7. ``PUBLISHES_A_DAY`` (three) unattended publishes per calendar day (Eastern), briefs and fixes together, never two at
   once: the ledger ``briefs/publish-ledger.json``, written BEFORE the push. The next waits for tomorrow, and a publish
   that was reverted ends the day. ``briefs/STOP`` halts the runner, this gate and the fix agent's publishing until a
   person removes it.
8. American spelling (brief PASTED-1 line 8, 2026-12-20): every page the merge built (``.next/server/app``) is read the
   way the reader walk reads a page, and a British form of the word list tests/test_american_spelling.py reads
   (moleculefinder_etl/spelling.py, one list) outside the keep rules (review/spelling.py) is HELD, naming the page, the
   word and the words around it. No built page read: BLOCKED.

PUBLISHING: ETL main first (a fast-forward push of the merge, confirmed on GitHub), then web main when the web changed
(a deploy). The gate waits for Vercel's production deployment and the deploy smoke on that commit. The smoke FAILED,
or DID NOT START, or the deployment failed: the gate pushes a revert of its own merges (new commits, never a
force-push; web first, then the ETL so Monday's refresh does not ship it again), waits for the revert's deploy and
smoke, opens the alarm issue (mac-alarm.yml, label ``publish-failure``) and writes ``briefs/STOP`` itself, so nothing
publishes unattended until a person removes it. This is the rollback, armed, with no Vercel token.
The gate commits as the global identity (Trommsdorff), never with a co-author trailer; it never runs ``mfetl migrate``
and never holds a database key (every step's keys are blank).

``--no-push`` (a rehearsal) runs every check and says each publishing step it WOULD take; it pushes, writes and
sends nothing.

THE GATE THAT JUDGES IS MAIN'S (PASTED-9, 2026-12-28): this process runs the code of GitHub's main (trust-review.sh checks
it out before the job starts) and imports nothing from the candidate, so a brief that changes the gate, the runner or
the box is checked, published and, if need be, reverted by the code from before it.

A MIGRATION IS NEVER RUN HERE. A brief that carries one is published only as a site that works without it (every check
and the smoke run with it not yet applied), and the record, the report and the email say it is still to run.

A RENAME (an address added to ``slug_renames.yaml``) IS ONE RECORD THAT MOVED (PASTED-9): the drawing check and the frozen
strings compare the page main has under the old address with the branch's under the new one. The header still declares
both addresses (rule 4).

A CHANGED LAUNCHD FILE (``scripts/mac/*.plist``) is installed and reloaded after a green publish, only for labels
``com.137finder.moleculefinder.*``; a reload that fails puts the old file back (review/launchd.py).

A REFRESH REPAIR (a brief whose header says ``repairs_refresh: true``; brief refresh-repair-2026-12, Garrett 2026-12-28): the
one kind that may publish before Monday's refresh has succeeded, because it is what lets the refresh succeed. It is BLOCKED
unless this week's refresh is recorded as stopped on a failed check and its alarm issue is open (``refresh_repair``, asked
at the start and again before the push). For it alone the gate sets aside exactly two of rule 6's reasons, "Sunday 23:00
until Monday's refresh" and that one issue; everything else holds it as ever. In exchange it may change less
(``repair_limits``): the failing test files and the files its header lists with a ``why`` that names the failed check, never
data, a page, a title, a description or a drawing (``repair_pages``), and every test that runs on main must still run and
pass (``tests_lost``). And because it goes out before the data it is for, the web's CI sequence runs twice: on main's
snapshot, and on the stopped data branch's, put in the clone and never committed. The gate never merges the data pull
request and never starts the refresh: the refresh's own next start does both.

RESUBMITTING A FINISHED BRIEF (``--resubmit <name>``, HOUSEKEEPING-1 line 10, 2026-12-17): a brief the runner finished
HELD or BLOCKED whose bundles are in ``briefs/done/`` goes through this same gate again, by a person's command or by an
inbox file that names it (``resubmit:``, PASTED-9), once what stopped it is fixed on ``main``: the brief, its header and its changes file as they were
written, the bundles as the candidate's branches, merged onto TODAY's main and every rule rerun. Its report gets the
new verdict on top (the earlier one kept beneath), and the runner's emails go out. A brief already published, or one
with no bundle, is refused.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import fix, launchd
from . import spelling as spelling_check
from .fix_checks import (
    drawing_changes,
    new_renames,
    pytest_summary,
    rekey_renamed,
    tree_hash,
)

NAME = "publish"
ET = fix.ET
MF = fix.MF
REAL_ETL, REAL_WEB = fix.REAL_ETL, fix.REAL_WEB
BRIEFS = MF / "briefs"
STOP_NAME = "STOP"
LEDGER_NAME = "publish-ledger.json"
DEFAULT_STATE = fix.DEFAULT_STATE
DEFAULT_LOGS = fix.DEFAULT_LOGS
ETL_GH, WEB_GH = "Trommsdorff/moleculefinder-etl", "Trommsdorff/moleculefinder-web"
SITE = "https://moleculefinder.com"
GH = fix.GH
LOCK = "publish.lock"

SLOT_CLEAR_S = fix.SLOT_CLEAR_S               # 15 minutes either side of a news slot
DRY_RUN_NEED_S = 55 * 60                      # the weekly dry run (37 min measured 2026-12-13) must end before a slot
DRY_RUN_MAX_WAIT_S = 8 * 3600                 # how long the gate waits for a window for it (then HELD)
PUBLISH_NEED_S = 3 * 3600                     # a publish's worst case: deploy, smoke, revert, the revert's deploy and smoke
MAX_WAIT_S = 8 * 3600                         # how long the gate waits for quiet before it says HELD
POLL_S = 60
DEPLOY_WAIT_S = 30 * 60
SMOKE_APPEAR_S = 15 * 60
SMOKE_FINISH_S = 30 * 60
SUNDAY_CUTOFF = dt.time(23, 0)
PUBLISHES_A_DAY = 3                           # unattended publishes per Eastern day, briefs and fixes (Garrett, 2026-12-27)
ALARM_LABEL = "publish-failure"
ALARM_TITLE = "MoleculeFinder unattended publish FAILED"
UA = "MoleculeFinder-publish-gate/1 (+https://moleculefinder.com/about)"

#: THE PROTECTED PATHS (rule 5). A change to any of them is HELD: a person rules. The smoke's table of expected answers
#: (web scripts/deploy-smoke.config.mjs) may change; its checking code may not. fix_holds.yaml is read separately: a
#: hold added or extended is allowed, one removed or shortened is not.
PROTECTED = {
    "etl": [
        # this gate and the runner, the fix agent's box, checks and instructions, the trust reviews (the checks) and
        # their allowlists (a ruling each), and their tests
        "moleculefinder_etl/review/*.py", "moleculefinder_etl/review/walk_probe.js", "moleculefinder_etl/review/pitched/**",
        "moleculefinder_etl/review/drawings_rulings.yaml", "moleculefinder_etl/review/facts_differences.yaml",
        "moleculefinder_etl/review/walk_rules.yaml", "moleculefinder_etl/review/pitched_numbers.yaml", "prompts/**",
        "tests/test_review_publish.py", "tests/test_briefs.py", "tests/test_review_fix.py", "tests/test_background_lane.py",
        # the moved clock and its guard (HOUSEKEEPING-1): a date-pinned test must fail on the day it is written
        "tests/conftest.py", "tests/test_moved_clock.py",
        # the weekly guards (and the Mac jobs, which run them)
        "scripts/mac/**", "moleculefinder_etl/transform/drawing_guard.py", "moleculefinder_etl/load/snapshot_guard.py",
        "moleculefinder_etl/transform/title_hold.py", "moleculefinder_etl/transform/products_hold.py",
        "moleculefinder_etl/transform/wikidata_age.py", "moleculefinder_etl/transform/ld50_hold.py",
        "moleculefinder_etl/transform/doors.py", "moleculefinder_etl/transform/presence.py",
        "moleculefinder_etl/transform/claims.py", "moleculefinder_etl/inputs.py",
        # the word list rule 8 holds a publish on (brief PASTED-1 line 8, 2026-12-20): a keep added is a person's call
        "moleculefinder_etl/spelling.py",
        # the source-licence rule
        "moleculefinder_etl/sources/registry.py", "moleculefinder_etl/sources/seeds/licences*.yaml",
        "moleculefinder_etl/transform/licence_gate.py",
        # the dataset (a raised release publishes to Zenodo on Monday)
        "moleculefinder_etl/dataset.py", "moleculefinder_etl/sources/seeds/dataset_published.yaml",
        # migrations and anything that reaches the database
        "supabase/**", "moleculefinder_etl/migrate.py", "moleculefinder_etl/load/**", "moleculefinder_etl/news.py",
        # workflows; the environment the box and the builds run in
        ".github/**", "uv.lock", "pyproject.toml",
    ],
    "web": [
        # workflows and the deploy itself; the smoke's checking code (its table, scripts/deploy-smoke.config.mjs, may
        # change) and IndexNow, which run after every deploy
        ".github/**", "vercel.json", "scripts/deploy-smoke.mjs", "lib/deploy-smoke.test.ts",
        "lib/deploy-smoke-workflow.test.ts", "scripts/indexnow*", "lib/*indexnow*.test.ts",
        # the legal pages; what reaches the database (the event endpoint, the dashboard, the news feed); the licence test
        "app/legal/**", "app/api/**", "app/dashboard/**", "lib/news.ts", "lib/sources.test.ts",
        # the environment the builds run in
        "package.json", "package-lock.json",
    ],
}
#: THE CLASSES of the protected paths (Garrett's ruling of 2026-12-27; brief ../PASTED-9-BACKGROUND-LANE-PROMPT.md, A2).
#: ``declare``: the header's ``protected:`` names the file, and that is enough. Every other class also needs an
#: ``approvals:`` entry of that kind, Garrett's yes, naming the file. A file in two classes takes the stricter (every
#: approval it asks for; ``declare`` counts only when it is alone). A protected path in no class opens for nobody.
CLASSES = {
    "etl": {
        # the gate, the runner, the box, the fix agent, their tests and the moved clock; the weekly guards' code; the Mac
        # jobs (a hold removed or shortened and a test deleted are ``safety`` too: holds_weakened, tests_deleted)
        "safety": [
            "moleculefinder_etl/review/publish.py", "moleculefinder_etl/review/briefs.py", "moleculefinder_etl/review/fix.py",
            "moleculefinder_etl/review/fix_checks.py", "moleculefinder_etl/review/launchd.py", "prompts/**",
            "tests/test_review_publish.py", "tests/test_briefs.py", "tests/test_review_fix.py", "tests/test_background_lane.py",
            "tests/conftest.py", "tests/test_moved_clock.py", "scripts/mac/**",
            "moleculefinder_etl/transform/drawing_guard.py", "moleculefinder_etl/load/snapshot_guard.py",
            "moleculefinder_etl/transform/title_hold.py", "moleculefinder_etl/transform/products_hold.py",
            "moleculefinder_etl/transform/wikidata_age.py", "moleculefinder_etl/transform/ld50_hold.py",
            "moleculefinder_etl/transform/doors.py", "moleculefinder_etl/transform/presence.py",
            "moleculefinder_etl/transform/claims.py", "moleculefinder_etl/inputs.py",
            "moleculefinder_etl/transform/licence_gate.py",
        ],
        "database": ["supabase/**", "moleculefinder_etl/migrate.py", "moleculefinder_etl/load/**", "moleculefinder_etl/news.py"],
        "dataset": ["moleculefinder_etl/dataset.py", "moleculefinder_etl/sources/seeds/dataset_published.yaml"],
        "declare": [
            "moleculefinder_etl/review/*.py", "moleculefinder_etl/review/walk_probe.js", "moleculefinder_etl/review/pitched/**",
            "moleculefinder_etl/review/drawings_rulings.yaml", "moleculefinder_etl/review/facts_differences.yaml",
            "moleculefinder_etl/review/walk_rules.yaml", "moleculefinder_etl/review/pitched_numbers.yaml",
            "moleculefinder_etl/spelling.py", "moleculefinder_etl/sources/registry.py",
            "moleculefinder_etl/sources/seeds/licences*.yaml", ".github/**", "uv.lock", "pyproject.toml",
        ],
    },
    "web": {
        "safety": ["scripts/deploy-smoke.mjs", "vercel.json"],          # vercel.json stops a deploy on a failing test
        "legal": ["app/legal/**"],
        "database": ["app/api/**", "app/dashboard/**", "lib/news.ts"],
        "declare": [".github/**", "lib/deploy-smoke.test.ts", "lib/deploy-smoke-workflow.test.ts", "scripts/indexnow*",
                    "lib/*indexnow*.test.ts", "lib/sources.test.ts", "package.json", "package-lock.json"],
    },
}
APPROVAL_KINDS = ("safety", "legal", "database", "drawing", "dataset")
#: No header opens these, whoever approved it: keys and environment files (and nothing outside the two repositories).
NEVER = (".env*", "*/.env*", "*.pem", "*.p8", "*.p12", "*.key", ".git/*", "*/.git/*")
#: Rulings, ledgers and the guards' and reviews' other tests, which a brief changes without a declaration (as before
#: PASTED-9): a header may list one, and nothing is held when it does not.
LISTED_FREELY = {
    "etl": ["tests/**", "moleculefinder_etl/review/fix_holds.yaml", "moleculefinder_etl/sources/seeds/claims_allowed.yaml",
            "moleculefinder_etl/sources/seeds/names_ledger.yaml", "moleculefinder_etl/sources/seeds/approvals.yaml",
            "moleculefinder_etl/sources/seeds/deferred_rows.csv", "moleculefinder_etl/sources/seeds/synonym_do_not_use.yaml",
            "moleculefinder_etl/sources/seeds/title_changes.yaml", "moleculefinder_etl/sources/seeds/slug_renames.yaml",
            "data/seed/*.json"],
    "web": ["lib/*.test.ts", "scripts/*.test.*", "scripts/frozen-text*", "scripts/deploy-smoke.config.mjs", "lib/gone.ts"],
}
REPO_PREFIX = {"moleculefinder-etl/": "etl", "moleculefinder-web/": "web"}
HOLDS_PATH = "moleculefinder_etl/review/fix_holds.yaml"
TEST_FILE = re.compile(r"(^tests/.+\.py$|\.test\.(ts|tsx|mjs|js)$)")
TITLE_FIELDS = ("title", "og:title")
DESCRIPTION_FIELDS = ("description", "og:description", "twitter:description")
CHANGE_LINE = re.compile(r"^\s*[-*]\s+(?P<page>/\S*)\s+(?P<kind>title|description|h1|faq|visible_faq|answer|dataset_line)\b"
                         r"[^\n]*?\(brief line (?P<n>\d+)\)", re.MULTILINE)


def _now() -> dt.datetime:
    return dt.datetime.now(ET)


def _short(text, n: int) -> str:
    return fix._short(text, n)


def _read_json(path: Path, default=None):
    return fix._read_json(path, default)


# ═══ THE RULES, AS PURE FUNCTIONS (each is tested alone: tests/test_review_publish.py) ═══════════════════════════════
def _match(path: str, globs) -> bool:
    return any(fnmatch.fnmatch(path, g) for g in globs)


def path_classes(repo: str, path: str) -> tuple[str, ...]:
    """What a change to ``path`` needs: () for a file that is not protected, ("declare",) for one the header only has to
    name, the approval kinds for the rest (the stricter wins), ("never",) for one no header opens."""
    if _match(path, NEVER) or (_match(path, PROTECTED[repo]) and not any(_match(path, g) for g in CLASSES[repo].values())):
        return ("never",)
    if not _match(path, PROTECTED[repo]):
        return ()
    got = [c for c, globs in CLASSES[repo].items() if _match(path, globs)]
    return tuple(c for c in got if c != "declare") or ("declare",)


def split_repo(text: str) -> tuple[str | None, str]:
    """A header's path: (its repository when it begins with one's folder name, the path inside it)."""
    for prefix, repo in REPO_PREFIX.items():
        if text.startswith(prefix):
            return repo, text[len(prefix):]
    return None, text


def bad_path(text) -> str | None:
    """Why a header's path is refused before it is even looked up (outside the repositories, or a key)."""
    if not isinstance(text, str) or not text.strip() or text != text.strip():
        return "is not a path"
    if text.startswith(("/", "~")) or "\\" in text or ".." in text.split("/"):
        return "is outside the two repositories"
    if _match(split_repo(text)[1], NEVER):
        return "is a key or an environment file, which no header opens"
    return None


def _inside(text: str, globs) -> bool:
    """Every path the header's ``text`` can match is one the list names: its own wildcards fall inside a listed ``*``."""
    return _match(text, globs)


def header_protected(items, repair: bool = False) -> tuple[list[dict], list[str]]:
    """The header's ``protected:`` lines, checked: ([{"repo", "path", "why"}], what is wrong). ``repair``: a refresh
    repair's lines, which name EVERY file it changes besides the failing tests, protected or not: each a whole path (no
    wildcard), begun with its repository's folder where the lists do not say which one, and never the data."""
    if not isinstance(items, list):
        return [], ["protected: a list of '- path: <a path or glob>' with 'why: <why>'"]
    out, errs = [], []
    for p in items:
        if not isinstance(p, dict) or set(p) - {"path", "why"} or not p.get("path"):
            errs.append(f"protected: each line has a path and a why ({p})")
            continue
        text = p["path"]
        why = bad_path(text)
        if why:
            errs.append(f"protected: {text} {why}")
            continue
        if not str(p.get("why") or "").strip():
            errs.append(f"protected: {text}: no why")
        named, rel = split_repo(text)
        repos = [r for r in ([named] if named else ("etl", "web")) if _inside(rel, PROTECTED[r]) or _inside(rel, LISTED_FREELY[r])]
        if repair and re.search(r"[*?]", rel):
            errs.append(f"protected: {text}: a refresh repair names each file, never a wildcard")
            continue
        if repair and rel.startswith(REPAIR_DATA):
            errs.append(f"protected: {text}: a refresh repair changes no data (the refresh builds it)")
            continue
        if repair and not repos:
            if not named:
                errs.append(f"protected: {text}: begin it with moleculefinder-etl/ or moleculefinder-web/")
                continue
            repos = [named]
        if not repos:
            errs.append(f"protected: {text} is not on the protected list, so there is nothing to declare")
        elif len(repos) > 1:
            errs.append(f"protected: {text} is in both repositories: begin it with moleculefinder-etl/ or moleculefinder-web/")
        else:
            out.append({"repo": repos[0], "path": rel, "why": str(p.get("why") or "").strip()})
    return out, errs


def header_approvals(items, today: dt.date) -> tuple[list[dict], list[str]]:
    """The header's ``approvals:`` lines, checked: ([{"kind", "what": [...], "date", "words"}], what is wrong)."""
    if not isinstance(items, list):
        return [], ["approvals: a list of '- kind, what, date, words' lines"]
    out, errs = [], []
    for a in items:
        if not isinstance(a, dict) or set(a) - {"kind", "what", "date", "words"}:
            errs.append(f"approvals: each line has kind, what, date and words ({a})")
            continue
        kind = str(a.get("kind") or "")
        if kind not in APPROVAL_KINDS:
            errs.append(f"approvals: kind {kind or '(none)'} is not one of {', '.join(APPROVAL_KINDS)}")
        what = a.get("what")
        what = [x.strip() for x in what.split(",")] if isinstance(what, str) else what
        what = [str(x).strip() for x in what if str(x).strip()] if isinstance(what, list) else []
        if not what:
            errs.append(f"approvals: {kind or '(no kind)'}: no what (the files, or for a drawing the molecules, it covers)")
        for w in what:
            why = bad_path(w)
            if why:
                errs.append(f"approvals: {w} {why}")
            elif re.search(r"[*?\[]", w) and (kind == "drawing" or not any(
                    _inside(split_repo(w)[1], PROTECTED[r]) for r in ("etl", "web"))):
                errs.append(f"approvals: {w} covers more than it names: a glob stays inside the protected list, and a "
                            "drawing approval names each molecule")
        words = a.get("words")
        if not isinstance(words, str) or not words.strip():
            errs.append(f"approvals: {kind or '(no kind)'}: no words (Garrett's own words)")
        d = a.get("date")
        try:
            day = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
            if day > today:
                errs.append(f"approvals: {kind}: the date {day} is in the future")
        except ValueError:
            errs.append(f"approvals: {kind or '(no kind)'}: no date (date: YYYY-MM-DD)")
            continue
        out.append({"kind": kind, "what": what, "date": day.isoformat(), "words": str(words or "").strip()})
    return out, errs


class Permits:
    """What one brief's header allows of the protected list, and what each approval turned out to cover. A candidate that
    is not a brief (the fix agent's branch) has none, whatever its header says."""

    def __init__(self, cand: dict | None = None):
        h = ((cand or {}).get("header") or {}) if (cand or {}).get("kind") == "brief" else {}
        self.declared = list(h.get("protected") or [])
        self.approvals = [{**a, "covered": []} for a in h.get("approvals") or []]
        self.used: list[str] = []

    def is_declared(self, repo: str, path: str) -> bool:
        return any(d["repo"] == repo and fnmatch.fnmatch(path, d["path"]) for d in self.declared)

    def approved(self, kind: str, names: list[str], label: str, repo: str | None = None) -> bool:
        """An approval of ``kind`` whose ``what`` names one of ``names``; what it covered is kept beside it."""
        for a in self.approvals:
            if a["kind"] != kind:
                continue
            for w in a["what"]:
                r, rel = split_repo(w)
                if (r is None or repo is None or r == repo) and any(fnmatch.fnmatch(n.lower(), rel.lower()) for n in names):
                    if label not in a["covered"]:
                        a["covered"].append(label)
                    return True
        return False

    def file_problem(self, repo: str, path: str) -> str | None:
        """None when the change is allowed; else what it still needs."""
        kinds = path_classes(repo, path)
        if not kinds:
            return None
        if kinds == ("never",):
            return "no header opens this file"
        if not self.is_declared(repo, path):
            return "the header does not declare it"
        missing = [k for k in kinds if k != "declare" and not self.approved(k, [path], f"{repo} {path}", repo)]
        if missing:
            return f"declared, with no approval of the kind {' and '.join(missing)} that names it"
        self.used.append(f"{repo} {path}")
        return None

    def opened(self, repo: str, path: str) -> bool:
        """The box: the session may write this protected file (declared, and approved where its class asks for it)."""
        return bool(path_classes(repo, path)) and Permits.file_problem(_Quiet(self), repo, path) is None

    def drawing_covered(self, line: str) -> bool:
        """One line of the drawing check (``fix_checks.drawing_changes``): the approval names its molecule; a pair's, the
        pair itself or both of its molecules. A line that names no molecule is covered by nothing."""
        m = re.search(r"molecules/([a-z0-9-]+)\.json: ", line)
        p = re.search(r"the pair drawings moved: ([a-z0-9-]+)$", line)
        named = lambda slug: self.approved("drawing", [slug, slug.replace("-", " ")], line)
        if m:
            return named(m.group(1))
        if p:
            pair = p.group(1)
            a, _, b = pair.partition("-vs-")
            return named(pair) or bool(b and self.names("drawing", a) and self.names("drawing", b) and named(a) and named(b))
        return False

    def names(self, kind: str, slug: str) -> bool:
        return any(a["kind"] == kind and {slug, slug.replace("-", " ")} & {w.lower() for w in a["what"]} for a in self.approvals)

    def notes(self) -> list[str]:
        """Each approval beside what it covered, and the declared files that changed: the record, the report, the email."""
        out = []
        for a in self.approvals:
            head = f"Garrett's yes ({a['kind']}, {a['date']}: \"{_short(a['words'], 160)}\") for {', '.join(a['what'])}"
            out.append(head + (f" covered: {'; '.join(a['covered'])}" if a["covered"] else ": nothing in this branch used it"))
        only = [u for u in self.used if not any(u in a["covered"] for a in self.approvals)]
        if only:
            out.append("protected files changed as the header declares: " + "; ".join(only))
        return out


class _Quiet:
    """A look at a ``Permits`` that records nothing (the box asks before anything has changed)."""

    def __init__(self, p: Permits):
        self.p, self.used = p, []
        self.is_declared = p.is_declared

    def approved(self, kind: str, names: list[str], label: str, repo: str | None = None) -> bool:
        q = Permits()
        q.approvals = [{**a, "covered": []} for a in self.p.approvals]
        return q.approved(kind, names, label, repo)


class _ProofPermits(Permits):
    """The brief session's proof of its box: one declared file opened, everything else on the list refused."""

    def __init__(self):
        super().__init__()
        self.declared = [{"repo": "etl", "path": "prompts/proof-declared.md", "why": "the proof"}]

    def opened(self, repo: str, path: str) -> bool:
        return self.is_declared(repo, path)


PROOF_PERMITS = _ProofPermits()


def header_warnings(header: dict) -> list[str]:
    """What a valid header will still be HELD for: a declared file whose class asks for an approval it does not carry."""
    p = Permits({"kind": "brief", "header": header})
    out = []
    for d in p.declared:
        for k in path_classes(d["repo"], d["path"]):
            if k in APPROVAL_KINDS and not _Quiet(p).approved(k, [d["path"]], "", d["repo"]):
                out.append(f"{d['path']} needs an approval of the kind {k}: without it the gate HOLDS the brief")
    return out


def protected_changes(repo: str, files: list[dict], permits: Permits | None = None) -> list[str]:
    """Rule 5: every changed file (``{"status", "path"}``) that a protected pattern names and the header does not open."""
    out = []
    for f in files:
        for p in (f["path"], f.get("old_path")):
            why = (permits or Permits()).file_problem(repo, p) if p else None
            if why:
                out.append(f"a protected file changed ({repo}): {p}" + (f" ({why})" if permits and permits.declared else ""))
                break
    return out


def tests_deleted(repo: str, files: list[dict], permits: Permits | None = None) -> list[str]:
    return [f"a test was deleted ({repo}): {f['path']}" for f in files
            if f["status"].startswith("D") and TEST_FILE.search(f["path"])
            and not (permits and permits.approved("safety", [f["path"]], f"{repo} {f['path']} (deleted)", repo))]


def holds_weakened(base_text: str | None, tip_text: str | None, permits: Permits | None = None) -> list[str]:
    """Rule 5, ``fix_holds.yaml``: a hold may be added or extended; one removed, shortened, or with its match or review
    changed is a hold weakened (HELD without an approval of the kind ``safety`` that names the hold or the file)."""
    import yaml

    def holds(text):
        data = yaml.safe_load(text or "") or {}
        res = {}
        for h in data.get("holds") or []:
            until = h.get("until")
            until = until if isinstance(until, dt.date) else dt.date.fromisoformat(str(until))
            res[str(h.get("id"))] = {"until": until, "match": h.get("match"), "review": h.get("review")}
        return res

    try:
        before, after = holds(base_text), holds(tip_text)
    except Exception as e:                                   # noqa: BLE001 (an unreadable holds file is not a pass)
        return [f"fix_holds.yaml could not be read on the branch ({type(e).__name__}: {_short(e, 120)})"]
    out = []
    for hid, b in before.items():
        a = after.get(hid)
        if a is None:
            why = f"a hold was removed from fix_holds.yaml: {hid}"
        elif a["until"] < b["until"]:
            why = f"a hold was shortened in fix_holds.yaml: {hid} ({b['until']} to {a['until']})"
        elif a["match"] != b["match"] or a["review"] != b["review"]:
            why = f"a hold's match or review changed in fix_holds.yaml: {hid}"
        else:
            continue
        if not (permits and permits.approved("safety", [hid, HOLDS_PATH], why, "etl")):
            out.append(why)
    return out


def page_path(page: str) -> str:
    return "/" if page in ("index", "") else "/" + page.lstrip("/")


def field_kind(field: str) -> str:
    if field in TITLE_FIELDS:
        return "title"
    if field in DESCRIPTION_FIELDS:
        return "description"
    return field


def frozen_diff(main: dict, branch: dict) -> list[dict]:
    """Every frozen field that differs between main's build and the branch's (pages on both; a page added or removed is
    rule 4's), one entry per page and kind (a title counts its og:title; a description its OpenGraph and Twitter
    copies)."""
    seen: dict = {}
    for page in sorted(set(main) & set(branch)):
        a, b = main[page] or {}, branch[page] or {}
        for field in sorted(set(a) | set(b)):
            if json.dumps(a.get(field), sort_keys=True) == json.dumps(b.get(field), sort_keys=True):
                continue
            key = (page_path(page), field_kind(field))
            e = seen.setdefault(key, {"page": key[0], "kind": key[1], "fields": [], "before": a.get(field),
                                      "after": b.get(field)})
            e["fields"].append(field)
    return list(seen.values())


def parse_changes(text: str | None) -> list[dict]:
    """The changes file's frozen-text lines: ``- <page> <kind> ... (brief line N)``."""
    return [{"page": m.group("page"), "kind": m.group("kind"), "line": int(m.group("n"))}
            for m in CHANGE_LINE.finditer(text or "")]


def frozen_problems(diffs: list[dict], changes_text: str | None, brief_text: str | None, limit: int) -> list[str]:
    """Rule 3: each difference listed with a brief line that exists, and titles plus descriptions within the limit."""
    listed = {}
    brief_lines = (brief_text or "").splitlines()
    for c in parse_changes(changes_text):
        listed.setdefault((c["page"], c["kind"]), c["line"])
    out = []
    for d in diffs:
        n = listed.get((d["page"], d["kind"]))
        if n is None:
            out.append(f"an unexplained frozen change: {d['page']} {d['kind']} ({_short(json.dumps(d['before']), 90)} to "
                       f"{_short(json.dumps(d['after']), 90)}) is not in the changes file")
        elif not (1 <= n <= len(brief_lines)) or not brief_lines[n - 1].strip():
            out.append(f"{d['page']} {d['kind']}: the changes file cites brief line {n}, which is not a line of the brief")
    td = [d for d in diffs if d["kind"] in ("title", "description")]
    if len(td) > limit:
        out.append(f"{len(td)} titles and descriptions changed; the brief's header allows {limit}")
    return out


def sitemap_paths(xml: str) -> set[str]:
    out = set()
    for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml or ""):
        p = re.sub(r"^https?://[^/]+", "", loc) or "/"
        out.add(p if p == "/" else p.rstrip("/"))
    return out


def page_problems(added: set[str], removed: set[str], declared: list[dict], today: dt.date) -> list[str]:
    """Rule 4: the pages added and removed are exactly those declared, each with a ruling date on or before today."""
    want = {}
    out = []
    for d in declared or []:
        act = "add" if d.get("add") else "remove" if d.get("remove") else None
        path = d.get("add") or d.get("remove")
        if not act or not isinstance(path, str):
            out.append(f"a header page line names no page to add or remove: {d}")
            continue
        try:
            ruling = dt.date.fromisoformat(str(d.get("ruling")))
        except ValueError:
            out.append(f"{act} {path}: no ruling date in the header")
            continue
        if ruling > today:
            out.append(f"{act} {path}: the ruling date {ruling} is in the future")
        want[(act, path.rstrip("/") or "/")] = ruling
    for p in sorted(added):
        if ("add", p) not in want:
            out.append(f"a page was added that the header does not declare: {p}")
    for p in sorted(removed):
        if ("remove", p) not in want:
            out.append(f"a page was removed that the header does not declare: {p}")
    for (act, p) in sorted(want):
        if (act == "add" and p not in added) or (act == "remove" and p not in removed):
            out.append(f"the header declares {act} {p}, which the build does not do")
    return out


# ── the ledger and the stop file (rule 7) ───────────────────────────────────────────────────────────────────────────
COUNTED = ("publishing", "deployed", "reverted", "pushed")


def stop_reason(briefs: Path) -> str | None:
    f = briefs / STOP_NAME
    if not f.exists():
        return None
    try:
        why = _short(f.read_text().strip().splitlines()[0], 200) if f.read_text().strip() else ""
    except OSError:
        why = ""
    return "briefs/STOP is present: unattended publishing is halted until a person removes it" + (f" ({why})" if why else "")


def ledger_read(briefs: Path) -> list[dict]:
    d = _read_json(briefs / LEDGER_NAME, [])
    return d if isinstance(d, list) else []


def ledger_today(briefs: Path, day: dt.date) -> dict | None:
    for e in ledger_read(briefs):
        if e.get("day") == day.isoformat() and e.get("state") in COUNTED:
            return e
    return None


def ledger_counted(briefs: Path, day: dt.date) -> list[dict]:
    """Every unattended publish counted on ``day`` (one that reached GitHub, or is on its way there)."""
    return [e for e in ledger_read(briefs) if e.get("day") == day.isoformat() and e.get("state") in COUNTED]


#: How every "the day's publishes are used up" reason begins (the runner's start does not wait for this one).
LEDGER_FULL = "unattended publishing is done for today"


def ledger_reason(briefs: Path, day: dt.date) -> str | None:
    """Rule 7: ``PUBLISHES_A_DAY``, and a reverted publish ends the day (even once a person has removed STOP)."""
    led = ledger_counted(briefs, day)
    names = ", ".join(f"{e.get('kind')} {e.get('name')} {str(e.get('time', ''))[11:16]}" for e in led)
    if any(e.get("state") == "reverted" for e in led):
        return f"{LEDGER_FULL}: one was reverted ({names}); the next waits for tomorrow"
    if len(led) >= PUBLISHES_A_DAY:
        return f"{LEDGER_FULL}: {len(led)} went out ({names}), {PUBLISHES_A_DAY} a day; the next waits for tomorrow"
    return None


def ledger_write(briefs: Path, entry: dict) -> None:
    led = [e for e in ledger_read(briefs) if e.get("id") != entry.get("id")] + [entry]
    briefs.mkdir(parents=True, exist_ok=True)
    tmp = briefs / (LEDGER_NAME + ".tmp")
    tmp.write_text(json.dumps(led[-400:], indent=1, ensure_ascii=False) + "\n")
    tmp.replace(briefs / LEDGER_NAME)


# ── quiet (rule 6) ───────────────────────────────────────────────────────────────────────────────────────────────────
def slot_reason(now: dt.datetime) -> str | None:
    for d in (-1, 0, 1):
        day = (now + dt.timedelta(days=d)).date()
        for h, m in fix.NEWS_SLOTS:
            t = dt.datetime.combine(day, dt.time(h, m), ET)
            if abs((now - t).total_seconds()) <= SLOT_CLEAR_S:
                return f"within 15 minutes of the {t:%H:%M} news slot"
    return None


def fits_before_slot(now: dt.datetime, need_s: float) -> bool:
    """A step of ``need_s`` ends at least SLOT_CLEAR_S before the next news slot, and starts outside a slot's quiet."""
    if slot_reason(now):
        return False
    return now + dt.timedelta(seconds=need_s) <= fix.next_slot(now) - dt.timedelta(seconds=SLOT_CLEAR_S)


def dry_run_reasons(now: dt.datetime, state_dir: Path, repair: bool = False) -> list[str]:
    """The weekly dry run holds the weekly lock for about 40 minutes (the news job steps aside while it is held), so
    it starts only when it ends before the next news slot, never from Sunday 23:00 to Monday's publish (a refresh repair
    alone excepted: the same rule its quiet sets aside), and never while the weekly refresh or the news job runs."""
    out = [] if fits_before_slot(now, DRY_RUN_NEED_S) else [f"the dry run needs {DRY_RUN_NEED_S // 60} min clear of a news slot"]
    w = None if repair else weekly_reason(state_dir, now)
    out += [w] if w else []
    for lock, what in (("running.lock", "the weekly refresh"), ("news.lock", "the news job")):
        if fix.chem_pid_alive(state_dir / lock / "pid"):
            out.append(f"{what} is running")
    return out


def weekly_reason(state_dir: Path, now: dt.datetime) -> str | None:
    """From Sunday 23:00 Eastern until Monday's refresh has published (its week's state says success)."""
    if now.weekday() == 6 and now.time() >= SUNDAY_CUTOFF:
        return "Sunday after 23:00: the Monday refresh comes first"
    if now.weekday() == 0:
        return fix.weekly_pending(state_dir, now)
    return None


def lock_reasons(state_dir: Path, own: tuple[str, ...] = ()) -> list[str]:
    """Every MoleculeFinder job holding its lock with a live process (the caller's own locks excepted)."""
    out = []
    names = [("running.lock", "the weekly refresh"), ("news.lock", "the news job"), (LOCK, "another publish gate"),
             ("brief-runner.lock", "the brief runner")]
    names += [(f"trust-{r}.lock", f"the {r} review") for r in
              ("drawings", "facts", "findings", "sources", "walk", "mail", "chemistry", "checker", "fix")]
    for lock, what in names:
        if lock in own:
            continue
        # a runner that only waits for quiet is not at work: it lets the fix agent go first (PASTED-9)
        if fix.runner_working(state_dir) if lock == "brief-runner.lock" else fix.chem_pid_alive(state_dir / lock / "pid"):
            out.append(f"{what} is running")
    return out


# ── an open Claude Code session: working or idle (brief PASTED-1 line 6, 2026-12-20) ───────────────────────────────
#: How long nothing may have been written in the folder before an open session with no child process counts as idle.
SESSION_IDLE_S = 2 * 3600
#: The words every "a session is working" reason starts with (the runner finds them in rule 6's list by these words).
SESSION_WORKING = "a Claude Code session is working in "
#: Children Claude Code keeps for the whole life of a session, idle or not: they are not work. Seen on this Mac on
#: 2026-12-20 (``ps -o pid,ppid,command -A``): a session idle for 13 hours and one idle for a day had no child but
#: git's file watcher (``git ... fsmonitor--daemon run``, under a ``/bin/sh -c exec 3<&0; ...`` wrapper), one per
#: repository it had looked at. A session at work had, besides those, a ``caffeinate -i -t 300`` (it keeps the Mac
#: awake while a turn runs) and a ``/bin/zsh -c source ~/.claude/shell-snapshots/...`` for each command it was running.
SESSION_HELPERS = ("fsmonitor--daemon",)
#: Not read for writes: every ``.git`` folder (the gate's own quiet check fetches GitHub's main into both real
#: repositories every minute, which writes FETCH_HEAD there, and Claude Code's file watcher writes its cookies there; a
#: session's real work shows in the files it changes); ``briefs/`` and ``trust-reports/`` at the top of the folder
#: (written by the scheduled jobs, this gate, the runner and Cowork, never a sign that a session is at work); and
#: Finder's ``.DS_Store`` (written when a person only looks at a folder). Everything else counts, ``node_modules`` and
#: ``.next`` included: a write there is a write.
SESSION_SKIP_DIRS = (".git",)
SESSION_SKIP_TOP = ("briefs", "trust-reports")
SESSION_SKIP_FILES = (".DS_Store",)
SESSION_SCAN_S = 30                           # a folder read that takes longer is not finished: the session counts as working


def session_children(table: list[tuple[int, int, str]], pid: int) -> list[tuple[int, str]]:
    """The children of ``pid`` that are work: every direct child but Claude Code's own long-lived helpers
    (``SESSION_HELPERS``). A helper's own children are the helper's. ``table`` is ``ps``'s (pid, ppid, command) rows.

    Why "child" means this (brief PASTED-1 line 6, 2026-12-20): a session runs every shell command it is given, in the
    foreground or the background, as its own child process, and keeps ``caffeinate`` running while a turn is in
    progress; when the turn ends and nothing it started is still running, only the helpers are left. An unknown
    child counts as work (the safe way: the brief waits and the 22:00 email names the child's command, so a new kind
    of helper is seen and can be added here by a ruling)."""
    out = []
    for c, p, cmd in table:
        if p != pid or any(h in cmd for h in SESSION_HELPERS):
            continue
        if "/.claude/shell-snapshots/" in cmd:          # the shell a command runs in: name the command, not the shell
            inner, at = None, c
            for _ in range(5):                          # a pipe or a subshell nests the shell: look a few levels down
                g = next(((g, gcmd) for g, gp, gcmd in table if gp == at), None)
                if g is None:
                    break
                at, inner = g
                if "/.claude/shell-snapshots/" not in inner:
                    break
            cmd = (f"a shell running {inner}" if inner and "/.claude/shell-snapshots/" not in inner
                   else "a shell command it started")
        out.append((c, cmd))
    return out


def _ps_table() -> list[tuple[int, int, str]]:
    r = subprocess.run(["ps", "-o", "pid=,ppid=,command=", "-A"], capture_output=True, text=True, check=False, timeout=20)
    rows = []
    for ln in r.stdout.splitlines():
        parts = ln.split(None, 2)
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            rows.append((int(parts[0]), int(parts[1]), parts[2] if len(parts) > 2 else ""))
    return rows


def last_write(folder: Path, since: float, limit_s: float | None = None) -> tuple[float, str] | None:
    """The newest write under ``folder`` after ``since`` (a POSIX time): (its time, the path inside the folder), or None
    when nothing was written since then. Files and folders both count (a file deleted changes its folder's time);
    ``SESSION_SKIP_*`` are not read; links are not followed. Times come through ``os.lstat``, so the moved clock
    (tests/conftest.py) moves a file written during a test run. A read that takes over ``limit_s`` seconds raises
    TimeoutError (the caller counts the session as working)."""
    limit_s = SESSION_SCAN_S if limit_s is None else limit_s
    deadline = time.monotonic() + limit_s
    best: tuple[float, str] | None = None
    try:                                        # the folder itself: a file added or removed at its top
        t = os.lstat(folder).st_mtime
        best = (t, ".") if t > since else None
    except OSError:
        pass
    stack = [folder]
    while stack:
        d = stack.pop()
        if time.monotonic() > deadline:
            raise TimeoutError(f"reading the folder took over {limit_s:.0f} s")
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if e.name in SESSION_SKIP_FILES:
                continue
            is_dir = e.is_dir(follow_symlinks=False)
            if is_dir and (e.name in SESSION_SKIP_DIRS or (d == folder and e.name in SESSION_SKIP_TOP)):
                continue
            try:
                t = os.lstat(e.path).st_mtime
            except OSError:
                continue
            if t > since and (best is None or t > best[0]):
                best = (t, os.path.relpath(e.path, folder))
            if is_dir:
                stack.append(Path(e.path))
    return best


def session_reasons(folder: Path = MF, pids=None, cwd_of=None, *, now: dt.datetime | None = None, children=None,
                    written=None) -> list[str]:
    """A Claude Code session open in the MoleculeFinder folder that is still WORKING (someone may be mid-change in the
    real repositories). The boxed sessions run in the state folder, never here, and are covered by their jobs' locks.

    Brief PASTED-1 line 6 (2026-12-20): an open session is a reason to wait only while it is working: it has a child
    process that is work (``session_children``), or something under the folder was written less than
    ``SESSION_IDLE_S`` (2 hours) before ``now`` (``last_write``). A session that is idle and finished (no such child,
    nothing written for 2 hours) is not a reason: a session left open overnight no longer stops every brief. ``now``
    is the gate's clock (``_now``, which the moved clock moves). Stand-ins for the tests: ``pids()``, ``cwd_of(pid)``,
    ``children(pid)`` (a list of (pid, command)) and ``written(since)`` (``last_write``'s answer)."""
    def _pids():
        r = subprocess.run(["pgrep", "-x", "claude"], capture_output=True, text=True, check=False, timeout=20)
        return [int(x) for x in r.stdout.split()]

    def _cwd(pid):
        r = subprocess.run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], capture_output=True, text=True,
                           check=False, timeout=20)
        return next((ln[1:] for ln in r.stdout.splitlines() if ln.startswith("n")), "")

    try:
        open_ = []
        for pid in (pids or _pids)():
            if pid == os.getpid():
                continue
            cwd = (cwd_of or _cwd)(pid)
            if cwd and (cwd == str(folder) or cwd.startswith(str(folder) + "/")):
                open_.append((pid, cwd))
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    if not open_:
        return []
    now = now or _now()
    since = now.timestamp() - SESSION_IDLE_S
    if children is None:
        try:
            table = _ps_table()
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            table = f"{type(e).__name__}"
    wrote = None
    found = []
    for pid, cwd in open_:
        if children is None and isinstance(table, str):          # unread is not idle: it counts as working
            found.append(f"{SESSION_WORKING}{cwd} (pid {pid}): its child processes could not be listed ({table})")
            continue
        kids = children(pid) if children is not None else session_children(table, pid)
        if kids:
            c, cmd = kids[0]
            more = f" and {len(kids) - 1} more" if len(kids) > 1 else ""
            why = f"it has a child process (pid {c}: {_short(cmd, 90)}){more}"
        else:
            if wrote is None:
                try:
                    w = (written or (lambda s: last_write(folder, s)))(since)
                    wrote = ("written", w)
                except (OSError, TimeoutError) as e:
                    wrote = ("unread", _short(e, 120))
            if wrote[0] == "unread":
                why = f"the folder could not be read for its last write ({wrote[1]})"
            elif wrote[1] is None:
                continue                                                      # idle and finished: not a reason
            else:
                t, rel = wrote[1]
                when = dt.datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d %H:%M")
                why = (f"something in the folder was written at {when} Eastern ({_short(rel, 90)}), "
                       f"less than {SESSION_IDLE_S // 3600} hours ago")
        found.append(f"{SESSION_WORKING}{cwd} (pid {pid}): {why}")
    return found


def parse_session_reason(text: str) -> dict | None:
    """A "session is working" reason read back: {"folder", "pid", "why"} (the runner's 22:00 email), else None."""
    m = re.match(re.escape(SESSION_WORKING) + r"(?P<folder>.+?) \(pid (?P<pid>\d+)\): (?P<why>.+)\Z", text or "", re.DOTALL)
    return {"folder": m.group("folder"), "pid": int(m.group("pid")), "why": m.group("why")} if m else None


def open_issues(repo: str, gh_json=None) -> list[dict]:
    raw = gh_json(repo) if gh_json else subprocess.run(
        [GH, "issue", "list", "--repo", repo, "--state", "open", "--limit", "50", "--json", "number,title,author,labels"],
        capture_output=True, text=True, timeout=60, check=True, env=fix.job_env({"GH_PROMPT_DISABLED": "1"})).stdout
    return json.loads(raw or "[]")


# ── a refresh repair (brief refresh-repair-2026-12, Garrett 2026-12-28): is there a stopped refresh to repair? ─────────
#: The weekly refresh's own alarm (scripts/mac/weekly-refresh.sh ``alarm``, filed by mac-alarm.yml).
REFRESH_ALARM_LABEL, REFRESH_ALARM_TITLE = "refresh-failure", "MoleculeFinder ETL FAILED"
#: What the refresh writes into its week's state when the website's own check rejects the data or the code.
STOPPED_LINE = re.compile(r"^stopped (?P<time>\S+) check (?P<etl>etl=\S+) (?P<web>web=\S+) ?(?P<check>.*)$")
#: vitest's FAIL line in the log the refresh kept (``ci_failure_detail``) and in the state's ``stopped`` line.
FAILING_FILE = re.compile(r"^\s*(?:FAIL\s+)?(?:\|[^|]*\|\s*)?(\S+\.test\.(?:ts|tsx|mjs|js))(?=\s|$)")
#: The check's steps that name no test file: a ``why`` then names the step.
CHECK_STEPS = ("verify-snapshot", "typecheck", "npm test")
#: Where the stopped data branch is fetched to in a clone, and what every data pull request's branch begins with.
REPAIR_REF, DATA_BRANCH = "refs/repair/data", "data/snapshot-"
#: Never in a refresh repair, listed or not: the refresh builds the data.
REPAIR_DATA = "data/"


class NotRepairing(Exception):
    """A refresh repair with no stopped refresh to repair (or none any more): BLOCKED, with why."""


def saved_check(log: Path) -> str:
    """What the refresh's log kept of the website's failed check: the run, the failed step, the failing tests and the last
    lines of the step ("" when the log or that part of it cannot be read)."""
    try:
        lines = log.read_text(errors="replace").splitlines()
    except OSError:
        return ""
    at = [i for i, ln in enumerate(lines) if ln.endswith("what broke on the website's check:")]
    if not at:
        return ""
    end = next((i for i in range(at[-1], len(lines)) if "] a FAILED CHECK (" in lines[i]), len(lines))
    return "\n".join(lines[at[-1] + 1:end]).strip() + "\n"


def refresh_stop(state_dir: Path, now: dt.datetime) -> tuple[dict | None, str | None]:
    """(what stopped this week's refresh, None), or (None, why there is nothing to repair). The week is the refresh's own
    (ISO, UTC). A try the running refresh has just written down does not hide the stop: the refresh takes its line back
    when it steps aside, and while it runs its lock holds the gate."""
    week = now.astimezone(dt.UTC).strftime("%G-W%V")
    try:
        lines = (state_dir / f"week-{week}").read_text().splitlines()
    except OSError:
        return None, f"this week's refresh ({week}) has not run, so it is not stopped on a failed check"
    if any(ln.startswith("success") for ln in lines):
        return None, f"this week's refresh ({week}) has succeeded"
    tries = [ln for ln in lines if ln.startswith(("attempt", "stopped"))]
    if tries and tries[-1].startswith("attempt") and fix.chem_pid_alive(state_dir / "running.lock" / "pid"):
        tries.pop()
    m = STOPPED_LINE.match(tries[-1]) if tries else None
    if not m:
        return None, (f"this week's refresh ({week}) is not recorded as stopped on a failed check "
                      f"(its last line: {_short(tries[-1], 120) if tries else 'none'})")
    log = next((ln.split(None, 2)[2] for ln in reversed(tries[:-1]) if ln.startswith("attempt") and len(ln.split(None, 2)) == 3), "")
    output = saved_check(Path(log)) if log else ""
    found = [FAILING_FILE.match(ln) for ln in [m["check"], *(x for x in output.splitlines() if re.match(r"\s*FAIL\s", x))]]
    files = list(dict.fromkeys(f.group(1) for f in found if f))
    return {"week": week, "time": m["time"], "check": m["check"].strip(), "log": log, "output": output, "files": files,
            "names": [n for f in files for n in (f, Path(f).name)] or [s for s in CHECK_STEPS if s in m["check"]]}, None


def refresh_repair(state_dir: Path, now: dt.datetime, gh_json=None) -> dict:
    """What a refresh repair stands on, now: {"stop", "issue", "problem", "unread"}. ``problem``: why it is not valid (it is
    BLOCKED). ``unread``: GitHub did not answer, so nothing is set aside yet and the caller waits. ``issue``: the ONE issue
    that is set aside, the newest open one with the refresh's own label and title (the one mac-alarm.yml comments on)."""
    stop, why = refresh_stop(state_dir, now)
    r = {"stop": stop, "issue": None, "problem": why, "unread": None}
    if why:
        return r
    try:
        mine = [i["number"] for i in open_issues(ETL_GH, gh_json) if i.get("title") == REFRESH_ALARM_TITLE
                and any(x.get("name") == REFRESH_ALARM_LABEL for x in i.get("labels") or [])]
    except Exception as e:                                   # noqa: BLE001 (unread is neither open nor closed)
        r["unread"] = f"the refresh's alarm issue could not be read ({type(e).__name__})"
        return r
    if mine:
        r["issue"] = max(mine)
    else:
        r["problem"] = f"the refresh's alarm issue ({REFRESH_ALARM_LABEL}) is not open on {ETL_GH}"
    return r


def names_check(why: str, stop: dict) -> bool:
    """A header line's ``why`` names the failed check: a failing test's file, or the failed step when no test is named."""
    return any(n in why for n in stop["names"])


def repair_listed(header: dict, stop: dict) -> set[tuple[str, str]]:
    """The files the header opens to a repair, by their exact paths."""
    return {(d["repo"], d["path"]) for d in header.get("protected") or [] if names_check(d["why"], stop)}


def repair_unnamed(header: dict, stop: dict) -> list[str]:
    """Each file the header lists with a ``why`` that does not name the failed check."""
    return [f"moleculefinder-{d['repo']}/{d['path']}" for d in header.get("protected") or [] if not names_check(d["why"], stop)]


def repair_limits(repo: str, files: list[dict], header: dict, stop: dict) -> list[str]:
    """A repair changes only what the failed check needs: a failing test file, or one the header lists for it."""
    listed, out = repair_listed(header, stop), []
    for f in files:
        for p in (f["path"], f.get("old_path")):
            if p and (p.startswith(REPAIR_DATA) or not ((repo == "web" and p in stop["files"]) or (repo, p) in listed)):
                out.append(f"a refresh repair changes only what the failed check needs: {repo} {p} is neither a failing test "
                           "file nor listed in the header with a why that names the check")
                break
    return out


#: The home page's news row (the web's components/home/NewsRow.tsx): each build fetches the live feed for it.
NEWS_ROW = re.compile(r'<section\b[^>]*\bid="in-the-news"[^>]*>.*?</section>', re.DOTALL)


def page_prints(app: Path) -> dict[str, str]:
    """What each built page shows, as one fingerprint a page: its words, as the reader walk reads them, and its drawings.
    (Not the file: a build's script names move with any code change. Not the news row: the feed may move, or not answer,
    between main's build and the merge's, and that is no change of the brief's.)"""
    from .walk import html_probe
    out = {}
    for f in sorted(app.rglob("*.html")) if app.is_dir() else []:
        raw = NEWS_ROW.sub("", f.read_text(errors="replace"))
        shown = [[b["text"] for b in html_probe(raw, openable=True)["blocks"]], re.findall(r"<svg\b.*?</svg>", raw, re.DOTALL)]
        out[spelling_check.page_of(app, f)] = hashlib.sha256(json.dumps(shown).encode()).hexdigest()
    return out


def repair_pages(main: dict[str, str], tip: dict[str, str], frozen: list[dict], shown: int = 10) -> list[str]:
    """A repair changes no page, title, description or drawing: every page both builds hold must show the same."""
    moved = sorted({p for p in set(main) & set(tip) if main[p] != tip[p]} | {d["page"] for d in frozen})
    return [f"a refresh repair changes no page: {p} does not read as on main" for p in moved[:shown]] + (
        [f"a refresh repair changes no page: {len(moved) - shown} more changed"] if len(moved) > shown else [])


def tests_lost(repo: str, main: dict[str, list], tip: dict[str, list], shown: int = 10) -> list[str]:
    """A repair deletes and skips no test: each test that ran on main (passed or failed) ran and passed on the branch, as
    many times. A test renamed reads as one lost: a person looks."""
    lost = [t for t, (passed, failed, _) in sorted(main.items()) if tip.get(t, [0, 0, 0])[0] < passed + failed]
    return [f"a refresh repair deletes or skips no test ({repo}): {_short(t, 200)} ran on main and did not run and pass here"
            for t in lost[:shown]] + ([f"a refresh repair deletes or skips no test ({repo}): {len(lost) - shown} more"]
                                      if len(lost) > shown else [])


def read_vitest(report: Path, web: Path) -> dict[str, list]:
    """vitest's JSON report as {file > test: [passed, failed, skipped]}."""
    out: dict[str, list] = {}
    for f in json.loads(report.read_text())["testResults"]:
        rel = os.path.relpath(os.path.realpath(f["name"]), os.path.realpath(web))
        for a in f["assertionResults"]:
            n = out.setdefault(f"{rel} > {a['fullName']}", [0, 0, 0])
            n[{"passed": 0, "failed": 1}.get(a["status"], 2)] += 1
    return out


def read_junit(report: Path) -> dict[str, list]:
    """pytest's JUnit report as {module::test: [passed, failed, skipped]}."""
    import xml.etree.ElementTree as ET_
    out: dict[str, list] = {}
    for c in ET_.parse(report).getroot().iter("testcase"):
        n = out.setdefault(f"{c.get('classname')}::{c.get('name')}", [0, 0, 0])
        kinds = {k.tag for k in c}
        n[1 if kinds & {"failure", "error"} else 2 if "skipped" in kinds else 0] += 1
    return out


def fetch_data(web: Path, url: str, data: dict) -> None:
    """The stopped data branch, read only, into a clone's own ``REPAIR_REF`` (never a branch, never pushed)."""
    _g(web, "fetch", "--quiet", "--no-tags", url, f"+refs/heads/{data['branch']}:{REPAIR_REF}", timeout=900)
    if _g(web, "rev-parse", REPAIR_REF) != data["sha"]:
        raise GateError(f"the data branch {data['branch']} moved while it was read")


def unpack_data(web: Path, dest: Path) -> None:
    """The data branch's ``data/snapshots``, as files under ``dest``."""
    shutil.rmtree(dest / "data" / "snapshots", ignore_errors=True)
    arc = subprocess.run(["git", "archive", REPAIR_REF, "data/snapshots"], cwd=str(web), capture_output=True, check=True, timeout=300)
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=arc.stdout, check=True, timeout=300)


def issue_reasons(gh_json=None, aside: int | None = None) -> list[str]:
    """An open alarm issue: a "FAILED" issue opened by github-actions on either repository. ``aside``: the number of the
    one issue on the ETL's repository a refresh repair sets aside."""
    out = []
    for repo in (ETL_GH, WEB_GH):
        try:
            for i in open_issues(repo, gh_json):
                if aside is not None and repo == ETL_GH and i.get("number") == aside:
                    continue
                if "github-actions" in str((i.get("author") or {}).get("login")) and "FAILED" in str(i.get("title")):
                    out.append(f"an alarm issue is open: {repo} #{i.get('number')} \"{_short(i.get('title'), 80)}\"")
        except Exception as e:                               # noqa: BLE001 (unread is not quiet)
            out.append(f"the open issues of {repo} could not be read ({type(e).__name__})")
    return out


def level_reasons(levels=None) -> list[str]:
    """Both of the Mac's mains level with GitHub (no commit on the Mac that GitHub lacks)."""
    from . import mail
    now = _now()
    res = levels if levels is not None else [mail.repo_level(label, path, now) for label, path in mail.repo_paths()]
    out = []
    for r in res:
        if r.get("state") == "ahead":
            out.append(f"{r['text']} (a session's work is not on GitHub)")
        elif r.get("state") == "unread":
            out.append(r["text"])
    return out


def quiet_reasons(now: dt.datetime, state_dir: Path, briefs: Path, own_locks: tuple[str, ...] = (), *,
                  issues=None, levels=None, sessions=None, repair: dict | None = None) -> list[str]:
    """Rule 6 and 7 together: every reason the gate may not publish now (an empty list: it may). ``repair``: a refresh
    repair's ``refresh_repair``; only when it is valid are exactly two reasons set aside, the Monday rule and its issue."""
    aside = repair["issue"] if repair and not repair["problem"] and not repair["unread"] else None
    out = []
    s = stop_reason(briefs)
    if s:
        out.append(s)
    r = ledger_reason(briefs, now.date())
    if r:
        out.append(r)
    r = slot_reason(now)
    if r:
        out.append(r)
    r = weekly_reason(state_dir, now)
    if r and aside is None:
        out.append(r)
    out += lock_reasons(state_dir, own_locks)
    out += sessions if sessions is not None else session_reasons(now=now)      # PASTED-1 line 6: idle is not a reason
    out += issue_reasons(issues, aside)
    out += level_reasons(levels)
    return out


# ═══ THE OPERATIONS THE GATE CALLS (the real ones run commands; the tests give stand-ins) ═════════════════════════
class Ops:
    """Everything slow or outside the Mac's own git: builds, checks, the dry run, GitHub's deployments, the smoke, the
    alarm, the clock. The gate's git work (clones, merges, pushes, reverts) is real in every case (the tests point it
    at local bare repositories)."""

    def __init__(self, state_dir: Path = DEFAULT_STATE, log_dir: Path = DEFAULT_LOGS, log=print):
        self.state_dir, self.log_dir, self.log = state_dir, log_dir, log

    # ── the clock ──
    def now(self) -> dt.datetime:
        return _now()

    def sleep(self, s: float) -> None:
        time.sleep(s)

    def quiet(self, now: dt.datetime, briefs: Path, own: tuple[str, ...], repair: dict | None = None) -> list[str]:
        return quiet_reasons(now, self.state_dir, briefs, own, repair=repair)

    # ── a refresh repair ──
    def repair(self, now: dt.datetime) -> dict:
        return refresh_repair(self.state_dir, now)

    def data_branch(self) -> dict | None:
        """The stopped refresh's data pull request, found as the refresh finds it (the lowest open ``data/snapshot-*``)."""
        prs = json.loads(_gh(["pr", "list", "--repo", WEB_GH, "--state", "open", "--limit", "50", "--json",
                              "number,headRefName,headRefOid"]) or "[]")
        prs = sorted((p for p in prs if p["headRefName"].startswith(DATA_BRANCH)), key=lambda p: p["number"])
        return {"number": prs[0]["number"], "branch": prs[0]["headRefName"], "sha": prs[0]["headRefOid"]} if prs else None

    def web_data_checks(self, web: Path, tools: Path) -> dict:
        """The CI sequence again, on the clone as it stands: the stopped data branch's snapshot is in it."""
        return web_build(web, tools, "data", ci=True, log=self.log)

    def tests_ran(self, repo: str, clone: Path, tools: Path, label: str) -> dict[str, list]:
        """Every test of the clone as it stands, by name: {test: [passed, failed, skipped]}. A red suite is ``rule 1``'s."""
        report = tools / f"tests-{repo}-{label}"
        self.log(f"── the {repo}'s tests by name ({label})")
        if repo == "web":
            s = _sh(["npm", "test", "--", "--reporter=json", f"--outputFile={report}"], clone, 3600)
        else:
            s = _sh([str(clone / ".venv" / "bin" / "python3"), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                     f"--junitxml={report}"], clone, 3600)
        if not report.exists():
            raise GateError(f"the {repo}'s tests could not be listed ({label}): {_short(s['tail'], 200)}")
        ran = read_vitest(report, clone) if repo == "web" else read_junit(report)
        if not ran:
            raise GateError(f"the {repo}'s tests could not be listed ({label}): none ran")
        return ran

    # ── the checks (rule 1) ──
    def etl_checks(self, etl: Path, base: str) -> dict:
        return etl_checks(etl, base, self.state_dir / "gate-venv", self.log)

    def web_prepare(self, web: Path, base: str, tools: Path) -> None:
        """Main's own frozen-text extract (a branch cannot change what is compared), and the web's packages."""
        main_tools(web, base, tools)
        node_modules(web, self.log)

    def web_main(self, web: Path, tools: Path) -> dict:
        return web_build(web, tools, "main", ci=False, log=self.log)

    def web_checks(self, web: Path, tools: Path) -> dict:
        return web_build(web, tools, "branch", ci=True, log=self.log)

    def dry_run(self, etl: Path, name: str) -> dict:
        return dry_run(etl, name, self.log_dir, self.log)

    def production_sitemap(self) -> set[str] | None:
        try:
            req = urllib.request.Request(f"{SITE}/sitemap.xml?gate={int(time.time())}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return sitemap_paths(r.read().decode("utf-8", "replace"))
        except Exception:                                    # noqa: BLE001
            return None

    # ── after a push ──
    def deployment(self, sha: str) -> str:
        """Vercel's production deployment of ``sha`` on GitHub: success, failure, error, pending or none."""
        try:
            dep = _gh(["api", f"repos/{WEB_GH}/deployments?sha={sha}&environment=Production&per_page=5", "--jq",
                       ".[0].id // empty"]).strip()
            if not dep:
                return "none"
            st = _gh(["api", f"repos/{WEB_GH}/deployments/{dep}/statuses?per_page=1", "--jq", ".[0].state // empty"]).strip()
            return st or "pending"
        except Exception:                                    # noqa: BLE001
            return "unread"

    def smoke(self, sha: str) -> dict:
        """The deploy smoke's production run for ``sha``: {"state": none|running|pass|fail|not started, "run": id}."""
        try:
            runs = json.loads(_gh(["run", "list", "--repo", WEB_GH, "--workflow", "smoke.yml", "--commit", sha, "--limit",
                                   "10", "--json", "databaseId,status,conclusion,event,headBranch"]) or "[]")
        except Exception:                                    # noqa: BLE001
            return {"state": "unread"}
        runs = [r for r in runs if r.get("event") == "deployment_status" and r.get("conclusion") != "skipped"
                and r.get("headBranch") in (None, "main")]
        if not runs:
            return {"state": "none"}
        r = max(runs, key=lambda x: x.get("databaseId") or 0)
        if r.get("status") != "completed":
            return {"state": "running", "run": r.get("databaseId")}
        c = r.get("conclusion")
        st = "pass" if c == "success" else "not started" if c == "startup_failure" else "fail"
        return {"state": st, "run": r.get("databaseId"), "conclusion": c}

    def reload_job(self, plist: Path) -> dict:
        """One changed launchd file, installed and reloaded (review/launchd.py)."""
        return launchd.install(plist, self.state_dir, self.log)

    def alarm(self, title: str, body: str) -> str:
        """The relay first (mac-alarm.yml files the issue as github-actions[bot], so GitHub emails); else the Mac files it."""
        payload = json.dumps({"title": title, "body": body[:60000], "label": ALARM_LABEL})
        r = subprocess.run([GH, "workflow", "run", "mac-alarm.yml", "--repo", ETL_GH, "--ref", "main", "--json"],
                           input=payload, capture_output=True, text=True, timeout=120, check=False,
                           env=fix.job_env({"GH_PROMPT_DISABLED": "1"}))
        if r.returncode == 0:
            return "dispatched mac-alarm.yml (label publish-failure)"
        r = subprocess.run([GH, "issue", "create", "--repo", ETL_GH, "--title", title, "--body", body[:60000]],
                           capture_output=True, text=True, timeout=120, check=False,
                           env=fix.job_env({"GH_PROMPT_DISABLED": "1"}))
        return "filed the issue from the Mac" if r.returncode == 0 else f"the alarm could not be filed: {_short(r.stderr, 160)}"


def _gh(args: list[str]) -> str:
    r = subprocess.run([GH, *args], capture_output=True, text=True, timeout=90, check=False,
                       env=fix.job_env({"GH_PROMPT_DISABLED": "1", "NO_COLOR": "1"}))
    if r.returncode != 0:
        raise RuntimeError(_short(r.stderr or r.stdout, 200))
    return r.stdout


def _sh(cmd: list[str], cwd: Path, timeout: float = 3600, env: dict | None = None) -> dict:
    t = time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=str(cwd), env=env or fix.job_env(), check=False, capture_output=True, text=True,
                           timeout=timeout)
        rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        rc, out = 124, f"timed out after {timeout} s: {e}"
    return {"cmd": " ".join(cmd)[:200], "rc": rc, "seconds": round(time.monotonic() - t, 1),
            "tail": "\n".join(out.strip().splitlines()[-20:]), "_out": out}


def last_line(s: dict, n: int) -> str:
    """A refused command's own words: its last line (``sync-inputs`` names there the files that differ), without the
    log lines above it, which used to fill the space."""
    return _short(next((x for x in reversed(s["tail"].splitlines()) if x.strip()), "no output"), n)


def _step(steps: list, name: str, s: dict, ok: bool, summary: str = "") -> bool:
    steps.append({"step": name, "ok": ok, "rc": s.get("rc"), "seconds": s.get("seconds"), "summary": summary or
                  ("passed" if ok else _short(s.get("tail"), 400))})
    return ok


# ── the ETL (rule 1) ─────────────────────────────────────────────────────────────────────────────────────────────────
POSTS = re.compile(r"pubchem throttle: (\d+) POSTs")


def etl_checks(etl: Path, base: str, venv: Path, log=print) -> dict:
    """On the merged tip: sync-inputs, the suite, ruff against main's count, the pinned build twice (byte-identical, the
    commit left clean, no PubChem POST). Database keys blank throughout. (The drawing guard is ``run``'s own.)"""
    steps, failed, held = [], [], []
    log("── the ETL: environment")
    fix.ensure_venv(etl, venv, log)
    link = etl / ".venv"
    if not link.exists():
        link.symlink_to(venv)
    with open(etl / ".git" / "info" / "exclude", "a") as fh:
        fh.write("\n.venv\n")
    py = str(venv / "bin" / "python3")
    head = fix.git(etl, "rev-parse", "HEAD")
    fix.git(etl, "checkout", "--quiet", "--detach", base)
    ruff_base = fix.ruff_count(etl, Path(py))
    fix.git(etl, "checkout", "--quiet", "-")
    if fix.git(etl, "rev-parse", "HEAD") != head:
        raise RuntimeError("the clone did not return to the merge after counting main's ruff")
    log("── sync-inputs (the inputs the merge names)")
    s = _sh([py, "-m", "moleculefinder_etl.cli", "sync-inputs"], etl, 1800)
    if not _step(steps, "sync-inputs", s, s["rc"] == 0):
        failed.append(f"sync-inputs: {last_line(s, 600)}")
        return {"passed": False, "failed": failed, "held": held, "steps": steps}
    log("── the ETL suite (all of it, outside any box)")
    s = _sh([py, "-m", "pytest", "-q", "-p", "no:cacheprovider"], etl, 3600)
    summ = pytest_summary(s["_out"])
    if not _step(steps, "the ETL suite", s, s["rc"] == 0 and " passed" in s["_out"], summ):
        failed.append(f"the ETL suite: {summ}")
    ruff = fix.ruff_count(etl, Path(py))
    ok = ruff is not None and ruff_base is not None and ruff <= ruff_base
    steps.append({"step": "ruff", "ok": ok, "summary": f"ruff {ruff} (main {ruff_base})"})
    if not ok:
        failed.append(f"ruff: {ruff} errors, main has {ruff_base}")
    log("── the pinned build: mfetl all, twice")
    hashes = []
    for i in (1, 2):
        s = _sh([py, "-m", "moleculefinder_etl.cli", "all"], etl, 3600)
        posts = [int(x) for x in POSTS.findall(s["_out"])]
        ok = s["rc"] == 0
        _step(steps, f"the pinned build, run {i}", s, ok, f"PubChem POSTs {posts or 'not reported'}" if ok else "")
        if not ok:
            failed.append(f"the pinned build run {i} failed: {_short(s['tail'], 300)}")
            break
        if any(posts):
            failed.append(f"the pinned build run {i} sent {sum(posts)} PubChem POSTs (a pinned build sends none)")
        hashes.append(tree_hash(etl / "data" / "snapshots"))
    if len(hashes) == 2 and hashes[0] != hashes[1]:
        failed.append("the two pinned builds differ (not byte-identical)")
    steps.append({"step": "byte-identical", "ok": len(hashes) == 2 and hashes[0] == hashes[1], "summary": str(hashes)})
    dirty = fix.git(etl, "status", "--porcelain", "--untracked-files=no", check=False)
    steps.append({"step": "the build left the commit clean", "ok": not dirty, "summary": _short(dirty, 300) or "clean"})
    if dirty:
        failed.append(f"the build does not reproduce the committed snapshot ({len(dirty.splitlines())} paths differ, "
                      f"e.g. {dirty.splitlines()[0][3:]})")
    return {"passed": not failed, "failed": failed, "held": held, "steps": steps, "ruff": [ruff_base, ruff]}


# ── the web (rule 1, and the builds rules 3 and 4 read) ──────────────────────────────────────────────────────────────
def main_tools(web: Path, base: str, tools: Path) -> None:
    """Main's ``scripts`` and ``lib`` into ``tools/main``: ``frozen-text.mjs`` and what it imports. PASTED-1 made it import
    ``../lib/renamed-addresses.mjs``; with ``scripts`` alone no extract ran, and every web publish was BLOCKED as "main's
    web build failed" (2026-12-22)."""
    (tools / "main").mkdir(exist_ok=True)
    arc = subprocess.run(["git", "archive", base, "scripts", "lib"], cwd=str(web), capture_output=True, check=True, timeout=300)
    subprocess.run(["tar", "-x", "-C", str(tools / "main")], input=arc.stdout, check=True, timeout=300)


FROZEN_DRIVER = r"""
import fs from "node:fs";
const mod = await import(process.env.FT_MOD);
const res = mod.extract(process.env.FT_APP);
const n = Object.keys(res).length;
if (!n) { console.log("FAIL: no page extracted"); process.exit(1); }
fs.writeFileSync(process.env.FT_OUT, JSON.stringify(res));
console.log(`${n} pages extracted`);
"""


def _built_sitemap(web: Path) -> set[str] | None:
    for rel in (".next/server/app/sitemap.xml.body", ".next/server/app/sitemap.xml"):
        f = web / rel
        if f.exists():
            return sitemap_paths(f.read_text(errors="replace"))
    return None


def web_build(web: Path, tools: Path, label: str, ci: bool, log=print) -> dict:
    """Build the web clone as it stands: ``ci`` runs the CI sequence the way CI runs it (rm -rf .next, verify-snapshot,
    typecheck, the tests with no build, the build, the tests on the build); otherwise only the build (main's, for the
    comparison). Then the frozen strings (main's own extract, ``tools/main/scripts/frozen-text.mjs``) and the built sitemap."""
    steps, failed = [], []
    shutil.rmtree(web / ".next", ignore_errors=True)
    seq = ([("verify-snapshot", ["npm", "run", "verify-snapshot"]), ("typecheck", ["npm", "run", "typecheck"]),
            ("the tests with no build", ["npm", "test"])] if ci else []) + [("the build", ["npm", "run", "build"])] + \
        ([("the tests on the build", ["npm", "test"])] if ci else [])
    for name, cmd in seq:
        log(f"── the web ({label}): {name}")
        s = _sh(cmd, web, 3600)
        t = re.findall(r"Tests\s+(.*)", s["_out"])
        if not _step(steps, name, s, s["rc"] == 0, (t[-1].strip() if t else "") if s["rc"] == 0 else ""):
            failed.append(f"{name}: {_short(s['tail'], 300)}")
            return {"passed": False, "failed": failed, "steps": steps}
    out = tools / f"frozen-{label}.json"
    env = {**fix.job_env(), "FT_MOD": (tools / "main" / "scripts" / "frozen-text.mjs").as_uri(), "FT_APP": str(web / ".next" / "server" / "app"),
           "FT_OUT": str(out)}
    s = _sh(["node", "--input-type=module", "-e", FROZEN_DRIVER], web, 900, env=env)
    if not _step(steps, "the frozen strings extracted", s, s["rc"] == 0, s["tail"][-100:]):
        failed.append(f"the frozen strings could not be extracted: {_short(s['tail'], 200)}")
    sm = _built_sitemap(web)
    steps.append({"step": "the built sitemap", "ok": sm is not None, "summary": f"{len(sm or [])} addresses"})
    if sm is None:
        failed.append("the build wrote no sitemap")
    return {"passed": not failed, "failed": failed, "steps": steps, "frozen": str(out) if out.exists() else None,
            "sitemap": sorted(sm or [])}


# ── the weekly dry run (rule 1) ──────────────────────────────────────────────────────────────────────────────────────
def dry_run(etl: Path, name: str, log_dir: Path, log=print) -> dict:
    """``scripts/mac/weekly-refresh.sh --dry-run --ref <the merge>`` (the merge's own copy of the script; the commit is
    fetched into the real ETL repository under refs/gate/, which the script checks out as a worktree, and removed
    after). Passes only on its own words ``DRY RUN complete``."""
    ref = f"refs/gate/{name}"
    sha = fix.git(etl, "rev-parse", "HEAD")
    started = time.time()
    try:
        fix._run(["git", "-C", str(REAL_ETL), "fetch", "--quiet", "--no-tags", str(etl), f"+{sha}:{ref}"], timeout=600)
        env = {k: v for k, v in fix.job_env().items() if not k.startswith(("GIT_CONFIG_", "MFETL_"))}
        s = _sh(["/bin/bash", str(etl / "scripts" / "mac" / "weekly-refresh.sh"), "--dry-run", "--ref", ref], etl,
                timeout=90 * 60, env=env)
    finally:
        subprocess.run(["git", "-C", str(REAL_ETL), "update-ref", "-d", ref], capture_output=True, check=False)
    logs = sorted((f for f in log_dir.glob("weekly-*-dry-run.log") if f.stat().st_mtime >= started - 5),
                  key=lambda f: f.stat().st_mtime)
    text = logs[-1].read_text(errors="replace") if logs else ""
    ok = s["rc"] == 0 and "DRY RUN complete" in text
    last = next((ln for ln in reversed(text.splitlines()) if "DONE:" in ln or "FAILED" in ln), "")
    return {"passed": ok, "rc": s["rc"], "log": str(logs[-1]) if logs else None, "summary": _short(last, 300),
            "failed": [] if ok else [f"the weekly dry run did not complete: {_short(last or s['tail'], 300)}"]}


# ═══ THE GATE ═══════════════════════════════════════════════════════════════════════════════════════════════════════
class GateError(Exception):
    pass


def _git_env() -> dict:
    name, email = fix.git_identity()
    return fix.job_env({"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name,
                        "GIT_COMMITTER_EMAIL": email})


def _g(repo: Path, *args: str, check: bool = True, timeout: float = 600) -> str:
    r = subprocess.run(["git", *args], cwd=str(repo), env=_git_env(), check=False, capture_output=True, text=True,
                       timeout=timeout)
    if check and r.returncode != 0:
        raise GateError(f"git {' '.join(args[:3])} failed: {_short(r.stderr or r.stdout, 300)}")
    return r.stdout.strip()


def changed_files(repo: Path, base: str, cand: str) -> list[dict]:
    rows = _g(repo, "diff", "--name-status", "-M", f"{base}...{cand}").splitlines()
    out = []
    for row in rows:
        p = row.split("\t")
        out.append({"status": p[0], "path": p[-1], **({"old_path": p[1]} if len(p) == 3 else {})})
    return out


def prepare(work: Path, cand: dict, urls: dict, log=print) -> dict:
    """Fresh clones of GitHub's main for both repositories, the candidate's branches fetched beside them, each merged
    ``--no-ff`` onto main (a repository the candidate did not change is left at main)."""
    repos = {}
    for repo in ("etl", "web"):
        dest = work / f"moleculefinder-{repo}"
        ref_repo = REAL_ETL if repo == "etl" else REAL_WEB
        cmd = ["git", "clone", "--quiet", "--no-tags", "--single-branch", "--branch", "main"]
        if urls[repo].startswith("https://") and (ref_repo / ".git").exists():
            cmd += ["--reference", str(ref_repo), "--dissociate"]
        fix._run(cmd + [urls[repo], str(dest)], env=fix.job_env(), timeout=900, log=log)
        for k, v in (("gc.auto", "0"), ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")):
            _g(dest, "config", k, v)
        base = _g(dest, "rev-parse", "origin/main")
        src = (cand.get(repo) or {})
        info = {"path": dest, "base": base, "changed": False, "files": [], "commits": []}
        if src.get("src") and src.get("ref"):
            _g(dest, "fetch", "--quiet", "--no-tags", str(src["src"]), f"+{src['ref']}:refs/candidate/{repo}", timeout=900)
            commits = _g(dest, "rev-list", "--reverse", f"{base}..refs/candidate/{repo}").split()
            info["commits"] = [{"sha": c, "subject": _g(dest, "log", "-1", "--format=%s", c),
                                "author": _g(dest, "log", "-1", "--format=%an <%ae>", c),
                                "body": _g(dest, "log", "-1", "--format=%B", c)} for c in commits]
            info["changed"] = bool(commits)
            info["candidate"] = _g(dest, "rev-parse", f"refs/candidate/{repo}")
        _g(dest, "checkout", "--quiet", "-B", "gate", base)
        if info["changed"]:
            info["files"] = changed_files(dest, base, f"refs/candidate/{repo}")
            msg = (f"Publish {cand['kind']} {cand['name']} (the publish gate): merge {cand.get('branch') or 'the branch'}\n\n"
                   f"Merged and checked by moleculefinder_etl/review/publish.py; {len(info['commits'])} commit(s).")
            r = subprocess.run(["git", "merge", "--no-ff", "--no-edit", "-m", msg, f"refs/candidate/{repo}"], cwd=str(dest),
                               env=_git_env(), capture_output=True, text=True, check=False, timeout=600)
            if r.returncode != 0:
                subprocess.run(["git", "merge", "--abort"], cwd=str(dest), capture_output=True, check=False)
                info["conflict"] = _short(r.stdout + r.stderr, 300)
        info["tip"] = _g(dest, "rev-parse", "HEAD")
        repos[repo] = info
    return repos


def audit_commits(repo: str, info: dict, identity: tuple[str, str]) -> list[str]:
    """Every candidate commit by the global identity with no co-author trailer (the job's look, not the session's)."""
    out = []
    want = f"{identity[0]} <{identity[1]}>"
    for c in info["commits"]:
        if c["author"] != want:
            out.append(f"{repo} {c['sha'][:7]} is authored by {c['author']}, not {want}")
        if "co-authored-by" in c["body"].lower():
            out.append(f"{repo} {c['sha'][:7]} carries a co-author trailer")
    return out


def _snapshot_equal(etl: Path, web: Path) -> tuple[bool, str]:
    r = subprocess.run(["diff", "-rq", str(etl / "data" / "snapshots"), str(web / "data" / "snapshots")],
                       capture_output=True, text=True, check=False, timeout=600)
    return r.returncode == 0, _short(r.stdout, 300)


def node_modules(web: Path, log=print) -> None:
    same = (REAL_WEB / "package-lock.json").exists() and \
        (REAL_WEB / "package-lock.json").read_bytes() == (web / "package-lock.json").read_bytes()
    if same and (REAL_WEB / "node_modules").is_dir():
        fix._run(["cp", "-Rc", str(REAL_WEB / "node_modules"), str(web / "node_modules")], timeout=900, log=log)
    else:
        fix._run(["npm", "ci", "--no-audit", "--no-fund"], cwd=web, env=fix.job_env(), timeout=1800, log=log)


def tidy(work: Path) -> None:
    for rel in ("moleculefinder-web/.next", "moleculefinder-web/out", "moleculefinder-web/.lighthouseci",
                "moleculefinder-web/node_modules", "moleculefinder-etl/data/raw_cache"):
        shutil.rmtree(work / rel, ignore_errors=True)


def run(cand: dict, *, ops: Ops | None = None, out: Path, briefs: Path = BRIEFS, state_dir: Path = DEFAULT_STATE,
        no_push: bool = False, max_wait_s: float = MAX_WAIT_S, own_locks: tuple[str, ...] = (),
        urls: dict | None = None, work_root: Path | None = None, keep_work: bool = False,
        hard_end: dt.datetime | None = None, log=print) -> dict:
    """The whole gate for one candidate. ``hard_end``: when the calling job is ended by its own limit; the gate starts
    no wait, dry run or publish it could not finish before then (it says HELD instead). ``cand``: {"kind": "brief"|"fix", "name", "branch", "etl": {"src", "ref"},
    "web": {"src", "ref"}, "header": {"titles_limit", "pages"}, "changes": text, "brief": text, "session_says": ...}.
    Returns the result (also written to ``out/<name>-GATE.md`` and ``.json``)."""
    ops = ops or Ops(state_dir, log=log)
    urls = urls or {"etl": fix.ETL_URL, "web": fix.WEB_URL}
    t0 = ops.now()
    name = cand["name"]
    res = {"name": name, "kind": cand["kind"], "branch": cand.get("branch"), "started": t0.isoformat(timespec="seconds"),
           "no_push": no_push, "held": [], "blocked": [], "steps": [], "publish": [], "verdict": None}
    out.mkdir(parents=True, exist_ok=True)

    def say(msg: str) -> None:
        res["steps"].append({"time": ops.now().strftime("%H:%M:%S"), "msg": msg})
        log(msg)

    permits = Permits(cand)
    header = cand.get("header") or {}
    repairs = cand["kind"] == "brief" and bool(header.get("repairs_refresh"))
    stop: dict = {}                            # a refresh repair's: what stopped the refresh (``refresh_stop``)

    def finish(verdict: str) -> dict:
        res["verdict"] = verdict
        res["notes"] = permits.notes() + migration_notes(res) + res.get("jobs", [])
        res["approvals"] = permits.approvals
        res["finished"] = ops.now().isoformat(timespec="seconds")
        res["reasons"] = res["blocked"] + res["held"] if verdict in ("HELD", "BLOCKED") else res.get("reasons", [])
        write_record(out, res)
        return res

    # rule 7's stop file first: nothing is even built
    s = stop_reason(briefs)
    if s:
        res["held"].append(s)
        say(f"HELD: {s}")
        return finish("HELD")
    # the gate's own lock: one gate at a time
    lock = state_dir / LOCK
    if not no_push:
        state_dir.mkdir(parents=True, exist_ok=True)
        try:
            lock.mkdir()
        except FileExistsError:
            if fix.chem_pid_alive(lock / "pid"):
                res["blocked"].append("another publish gate is running")
                return finish("BLOCKED")
            shutil.rmtree(lock, ignore_errors=True)
            lock.mkdir()
        (lock / "pid").write_text(str(os.getpid()))
    root = work_root or (state_dir / "gate-work")
    work = root / f"{t0:%Y-%m-%d-%H%M%S}-{name}"
    n = 1
    while work.exists():                      # never into an earlier gate's folder
        work, n = root / f"{t0:%Y-%m-%d-%H%M%S}-{name}-{n}", n + 1
    try:
        fix.clear_old(root, t0.date())
        work.mkdir(parents=True, exist_ok=True)
        tools = work / "tools"
        tools.mkdir()
        res["work"] = str(work)
        if repairs:
            now_ = repairing(ops)
            stop = now_["stop"]
            res["repair"] = {**{k: stop[k] for k in ("week", "time", "check", "files")}, "issue": now_["issue"]}
            say(f"a refresh repair: {stop['week']} stopped on {stop['check']}; the alarm issue it sets aside: "
                f"#{now_['issue'] or '(not read yet)'}")
        say("── the clones of GitHub's main, the candidate's branches fetched and merged --no-ff")
        repos = prepare(work, cand, urls, log)
        res["repos"] = {r: {k: (str(v) if isinstance(v, Path) else v) for k, v in i.items() if k != "path"}
                        for r, i in repos.items()}
        if not any(i["changed"] for i in repos.values()):
            res["blocked"].append("the candidate has no commit on either branch")
            return finish("BLOCKED")
        for r, i in repos.items():
            if i.get("conflict"):
                res["blocked"].append(f"the {r} branch does not merge cleanly onto main: {i['conflict']}")
        if res["blocked"]:
            return finish("BLOCKED")
        etl, web = repos["etl"]["path"], repos["web"]["path"]
        # ── the static rules (5, and the commits' authorship) ──
        identity = fix.git_identity()
        for r, i in repos.items():
            # (no approval lets a refresh repair delete a test)
            res["held"] += protected_changes(r, i["files"], permits) + tests_deleted(r, i["files"], None if repairs else permits)
            if repairs:
                res["held"] += repair_limits(r, i["files"], header, stop)
            res["blocked"] += audit_commits(r, i, identity)
        if repos["etl"]["changed"] and any(f["path"] == HOLDS_PATH for f in repos["etl"]["files"]):
            base_t = _g(etl, "show", f"{repos['etl']['base']}:{HOLDS_PATH}", check=False)
            tip_t = _g(etl, "show", f"HEAD:{HOLDS_PATH}", check=False)
            res["held"] += holds_weakened(base_t, tip_t, permits)
        say(f"the static rules: {len(res['held'])} held, {len(res['blocked'])} blocked")
        # ── the ETL (rule 1 and 2) ──
        if repos["etl"]["changed"]:
            e = ops.etl_checks(etl, repos["etl"]["base"])
            res["etl"] = e
            res["blocked"] += e.get("failed") or []
            res["held"] += e.get("held") or []
            say("the ETL checks: " + ("passed" if e.get("passed") else "FAILED: " + "; ".join(e.get("failed") or ["(no reason recorded)"])))
            # rule 2: the drawing guard against main, on the merge's committed snapshot (nothing may be listed)
            bad = drawing_changes(etl, repos["etl"]["base"])
            res["drawings"] = bad
            renames = new_renames(etl, repos["etl"]["base"])
            res["renames"] = {k: v for k, v in renames.items() if v}
            uncovered = [b for b in bad if not permits.drawing_covered(b)]
            res["held"] += [f"a drawing would change: {b}" for b in uncovered]
            say(f"the drawing guard against main: {len(bad)} listed" + (f", {len(bad) - len(uncovered)} of them approved" if bad else ""))
            if repairs and e.get("passed"):
                tip_ran = ops.tests_ran("etl", etl, tools, "branch")
                _g(etl, "checkout", "--quiet", "--force", "--detach", repos["etl"]["base"])
                main_ran = ops.tests_ran("etl", etl, tools, "main")
                _g(etl, "checkout", "--quiet", "--force", "gate")
                res["held"] += tests_lost("etl", main_ran, tip_ran)
        else:
            res["etl"] = {"passed": True, "note": "the ETL is unchanged (main)"}
        # (a refresh repair goes out before its data: main's web holds last week's snapshot and the ETL this week's, so the
        # snapshot held to the ETL's is the stopped data branch's, below, and the web's own may not change: repair_limits)
        if not repairs:
            ok, diff = _snapshot_equal(etl, web)
            res["snapshot_equal"] = ok
            if not ok:
                res["blocked"].append(f"the web's snapshot differs from the ETL's (sync-data was not committed): {diff}")
        # ── the web (rule 1, 3 and 4) ──
        if repos["web"]["changed"] or repairs:
            shows, ran, app = {}, {}, web / ".next" / "server" / "app"
            ops.web_prepare(web, repos["web"]["base"], tools)
            _g(web, "checkout", "--quiet", "--detach", repos["web"]["base"])
            m = ops.web_main(web, tools)
            if repairs and m.get("passed"):
                shows["main"], ran["main"] = page_prints(app), ops.tests_ran("web", web, tools, "main")
            _g(web, "checkout", "--quiet", "--force", "gate")
            w = ops.web_checks(web, tools) if m.get("passed") else {"passed": False, "failed": ["not run: main's build failed"]}
            res["web"] = {"main": m, "branch": w}
            if repairs and w.get("passed"):
                shows["branch"], ran["branch"] = page_prints(app), ops.tests_ran("web", web, tools, "branch")
                res["held"] += tests_lost("web", ran["main"], ran["branch"])
            if not m.get("passed"):
                res["blocked"].append("main's web build failed: " + "; ".join(m.get("failed") or [])[:300])
            res["blocked"] += w.get("failed") or []
            if m.get("passed") and w.get("passed"):
                f_main, f_tip = _read_json(Path(m["frozen"]), {}), _read_json(Path(w["frozen"]), {})
                f_main, moved = rekey_renamed(f_main, f_tip, res.get("renames") or {})
                diffs = frozen_diff(f_main, f_tip)
                res["frozen"] = diffs
                res["held"] += frozen_problems(diffs, cand.get("changes"), cand.get("brief"),
                                               int((cand.get("header") or {}).get("titles_limit") or 0))
                if repairs:
                    res["held"] += repair_pages(shows["main"], shows["branch"], diffs)
                prod = ops.production_sitemap()
                if prod is None:
                    res["blocked"].append("production's sitemap could not be read")
                else:
                    tip = set(w["sitemap"])
                    added, removed = tip - prod, prod - tip
                    res["pages"] = {"added": sorted(added), "removed": sorted(removed),
                                    "moved": [f"{page_path(o)} to {page_path(n)}" for o, n in moved]}
                    res["held"] += page_problems(added, removed, (cand.get("header") or {}).get("pages") or [], t0.date())
                # rule 8 (brief PASTED-1 line 8, 2026-12-20): American spelling on every page the merge built
                n_read, found = spelling_check.built_findings(web / ".next" / "server" / "app", web / "data" / "snapshots")
                res["spelling"] = {"pages": n_read, "findings": found}
                if not n_read:
                    res["blocked"].append("the spelling check read no built page (.next/server/app)")
                res["held"] += spelling_check.held_reasons(found)
                say(f"the spelling check: {len(found)} British form(s) on "
                    f"{len({f['page'] for f in found})} of {n_read} built pages")
                if repairs:
                    d = on_stopped_data(ops, etl, web, tools, urls["web"], res)
                    res["web"]["data"] = d
                    res["blocked"] += [f"on the stopped data branch's snapshot: {x}" for x in d.get("failed") or []]
                    say("the web checks on the stopped data branch's snapshot: " + (
                        "passed" if d.get("passed") else "FAILED: " + "; ".join(d.get("failed") or ["(no reason recorded)"])))
            say("the web checks: " + ("passed" if w.get("passed") else "FAILED: " + "; ".join(w.get("failed") or ["(no reason recorded)"])))
        else:
            res["web"] = {"note": "the web is unchanged (main)"}
        # ── the weekly dry run (rule 1), clear of the news slots and the Monday run (it holds the weekly lock) ──
        if repos["etl"]["changed"] and not res["blocked"]:
            cap = _cap(ops, DRY_RUN_MAX_WAIT_S, hard_end, DRY_RUN_NEED_S + PUBLISH_NEED_S)
            # a real wait even in a rehearsal: the dry run holds the weekly lock, and the news job steps aside for it
            waited = _wait(ops, lambda now: dry_run_reasons(now, state_dir, repairs), cap, False, say)
            if waited:
                res["held"].append("the weekly dry run found no quiet window in "
                                   f"{DRY_RUN_MAX_WAIT_S // 3600} h: " + "; ".join(waited))
            else:
                d = ops.dry_run(etl, name)
                res["dry_run"] = d
                res["blocked"] += d.get("failed") or []
                say(f"the weekly dry run: {'DRY RUN complete' if d.get('passed') else 'FAILED'} ({d.get('log')})")
        elif not repos["etl"]["changed"]:
            res["dry_run"] = {"passed": True, "note": "not needed: the ETL is unchanged"}
        if cand.get("session_says"):
            res["session_says"] = cand["session_says"]
        if res["blocked"] and cand.get("session_says"):
            res["blocked"].append(f"(the session's report said {cand['session_says']}; the gate's own checks decide)")
        if res["blocked"]:
            return finish("BLOCKED")
        if res["held"]:
            return finish("HELD")
        # ── every check holds: quiet (rule 6), the ledger (rule 7), then publish ──
        return publish(res, repos, cand, ops, briefs, state_dir, no_push, _cap(ops, max_wait_s, hard_end, PUBLISH_NEED_S),
                       own_locks + (LOCK,), say, finish)
    except NotRepairing as e:
        res["blocked"].append(str(e))
        return finish("BLOCKED")
    except (GateError, fix.PrepError, subprocess.SubprocessError, OSError, RuntimeError) as e:
        res["blocked"].append(f"the gate could not finish: {type(e).__name__}: {_short(e, 300)}")
        return finish("BLOCKED")
    finally:
        if not no_push:
            shutil.rmtree(lock, ignore_errors=True)
        if not keep_work:
            tidy(work)


def repairing(ops: Ops) -> dict:
    """The stopped refresh this repair is for, as it stands now; ``NotRepairing`` (BLOCKED) when there is none any more."""
    r = ops.repair(ops.now())
    if r["problem"]:
        raise NotRepairing(f"not a refresh repair now: {r['problem']}")
    return r


def on_stopped_data(ops: Ops, etl: Path, web: Path, tools: Path, url: str, res: dict) -> dict:
    """The web's CI sequence on the merge with the stopped data branch's snapshot in place of main's, then main's put back:
    nothing is committed. That snapshot must be the one the ETL holds, or it is not what the refresh will ship."""
    data = ops.data_branch()
    if not data:
        return {"passed": False, "failed": [f"no open data pull request ({DATA_BRANCH}...) to read it from"]}
    res["repair"]["data"] = data
    fetch_data(web, url, data)
    try:
        unpack_data(web, web)
        same, diff = _snapshot_equal(etl, web)
        if not same:
            return {"passed": False, "failed": [f"{data['branch']} does not hold the ETL's snapshot: {diff}"]}
        return ops.web_data_checks(web, tools)
    finally:
        shutil.rmtree(web / "data" / "snapshots", ignore_errors=True)
        _g(web, "checkout", "--quiet", "HEAD", "--", "data/snapshots")


def migration_notes(res: dict) -> list[str]:
    """Said wherever the verdict is read: the gate never runs a migration."""
    files = [f["path"] for f in ((res.get("repos") or {}).get("etl") or {}).get("files") or []
             if f["path"].startswith("supabase/migrations/") and not f["status"].startswith("D")]
    said = (f"A MIGRATION IS STILL TO RUN ({', '.join(files)}): the gate never runs one. A session runs "
            "`mfetl migrate`, then `mfetl migrate --apply`, from this Mac")
    return [said] if files else []


def reload_jobs(res: dict, repos: dict, ops: Ops, no_push: bool, say) -> None:
    """PASTED-9 line 11: after a green publish, each launchd file the brief changed is installed and its job reloaded."""
    i = repos["etl"]
    for f in i["files"] if i["changed"] else []:
        if not fnmatch.fnmatch(f["path"], "scripts/mac/*.plist"):
            continue
        name = Path(f["path"]).name
        if f["status"].startswith("D"):
            msg = f"launchd: {name} was removed from the repository; its installed job is left as it is (a person removes it)"
        elif no_push:
            msg = f"launchd: would install {name} and reload its job after a green publish"
        else:
            _g(i["path"], "checkout", "--quiet", "--force", "--detach", i["tip"])
            r = ops.reload_job(i["path"] / f["path"])
            msg = f"launchd: {name}: {r['words']}"
        res.setdefault("jobs", []).append(msg)
        say(msg)


def _cap(ops: Ops, wait_s: float, hard_end: dt.datetime | None, need_s: float) -> float:
    """How long a wait may last so that what follows it (``need_s``) still ends before the job's hard end."""
    if hard_end is None:
        return wait_s
    return max(-1.0, min(wait_s, (hard_end - ops.now()).total_seconds() - need_s))


def _wait(ops: Ops, reasons_fn, max_wait_s: float, no_push: bool, say) -> list[str]:
    """Wait, polling each minute, until ``reasons_fn(now)`` is empty; [] when clear, else the last reasons. A rehearsal
    (``no_push``) never waits: it says what it would wait for."""
    deadline = ops.now() + dt.timedelta(seconds=max_wait_s)
    said = None
    while True:
        now = ops.now()
        why = [w for w in reasons_fn(now) if w]
        if not why:
            return []
        if no_push:
            say("would wait: " + "; ".join(why))
            return []
        if max_wait_s < 0:
            return ["the job's own time limit leaves no room for what follows"]
        if now >= deadline:
            return why
        if why != said:
            say("waiting: " + "; ".join(why))
            said = why
        ops.sleep(POLL_S)


def publish(res: dict, repos: dict, cand: dict, ops: Ops, briefs: Path, state_dir: Path, no_push: bool,
            max_wait_s: float, own: tuple[str, ...], say, finish) -> dict:
    def quiet(now: dt.datetime) -> list[str]:
        if "repair" not in res:
            return ops.quiet(now, briefs, own)
        r = repairing(ops)                                   # asked again at every look: no repair once the stop is over
        if r["stop"]["time"] != res["repair"]["time"]:
            raise NotRepairing(f"not a refresh repair now: the refresh has stopped again ({r['stop']['time']}, "
                               f"{r['stop']['check']}) since these checks began")
        res["repair"]["issue"] = r["issue"]
        return ops.quiet(now, briefs, own, repair=r) + ([r["unread"]] if r["unread"] else [])

    why = _wait(ops, lambda now: quiet(now) + (
        ["the job's own time limit leaves no room to publish and watch the smoke"] if max_wait_s < 0 else []),
        max(max_wait_s, 0), no_push, say)
    if why:
        res["held"].append(f"not quiet after waiting {max(max_wait_s, 0) / 3600:.1f} h: " + "; ".join(why))
        return finish("HELD")
    if "repair" in res:
        say(f"set aside for this refresh repair, and nothing else: the Monday rule and the alarm issue #{res['repair']['issue']}")
    pushed = {r: i for r, i in repos.items() if i["changed"]}
    entry = {"id": f"{ops.now():%Y%m%d-%H%M%S}-{cand['name']}", "day": ops.now().date().isoformat(),
             "time": ops.now().isoformat(timespec="seconds"), "kind": cand["kind"], "name": cand["name"],
             "state": "publishing", "tips": {r: i["tip"] for r, i in pushed.items()}}
    if no_push:
        for r, i in pushed.items():
            res["publish"].append(f"would push {r} main {i['base'][:7]} to {i['tip'][:7]} (fast-forward, the merge)")
        res["publish"].insert(0, f"would write the ledger entry for {entry['day']} before the push")
        if "web" in pushed:
            res["publish"].append("would wait for Vercel's production deployment of the web merge, then the deploy smoke "
                                  "on that commit; a failure or a smoke that does not start: revert both merges, "
                                  "wait for the revert's smoke, open the alarm issue, write briefs/STOP")
        for p in res["publish"]:
            say(p)
        reload_jobs(res, repos, ops, True, say)
        return finish("WOULD DEPLOY")
    # main moved since the checks: nothing is pushed (the checked merge is not what would land)
    for r, i in pushed.items():
        _g(i["path"], "fetch", "--quiet", "origin", "main", timeout=300)
        now_main = _g(i["path"], "rev-parse", "origin/main")
        if now_main != i["base"]:
            res["blocked"].append(f"{r} main moved during the gate ({i['base'][:7]} to {now_main[:7]}): nothing pushed")
            return finish("BLOCKED")
    ledger_write(briefs, entry)
    say(f"ledger: {entry['day']} {cand['kind']} {cand['name']} (written before the push)")
    done = {}
    for r in ("etl", "web"):
        if r not in pushed:
            continue
        i = pushed[r]
        rr = subprocess.run(["git", "push", "--quiet", "origin", f"{i['tip']}:refs/heads/main"], cwd=str(i["path"]),
                            env=_git_env(), capture_output=True, text=True, check=False, timeout=600)
        remote = _g(i["path"], "ls-remote", "origin", "refs/heads/main", check=False).split("\t")[0]
        if rr.returncode != 0 or remote != i["tip"]:
            res["publish"].append(f"{r}: the push was refused or not confirmed ({_short(rr.stderr, 200)})")
            entry["state"] = "pushed" if done else "not pushed"
            ledger_write(briefs, entry)
            if done:                                       # the ETL went, the web did not: undo the ETL
                return revert(res, done, cand, ops, briefs, f"the {r} push failed after the ETL's", say, finish, entry)
            res["blocked"].append(f"the {r} push was refused: nothing was published")
            return finish("BLOCKED")
        done[r] = i
        res["publish"].append(f"{r}: pushed main {i['base'][:7]} to {i['tip'][:7]}, confirmed on GitHub")
        say(res["publish"][-1])
    entry["state"] = "pushed"
    ledger_write(briefs, entry)
    if "web" not in done:
        entry["state"] = "deployed"
        ledger_write(briefs, entry)
        res["reasons"] = ["the ETL alone changed: nothing on the site changes until a web deploy carries it"]
        reload_jobs(res, repos, ops, False, say)
        return finish("DEPLOYED")
    state = watch(ops, done["web"]["tip"], say)
    res["smoke"] = state
    if state.get("state") == "pass":
        entry["state"] = "deployed"
        ledger_write(briefs, entry)
        res["reasons"] = [f"the deploy smoke passed on {done['web']['tip'][:7]} (run {state.get('run')})"]
        reload_jobs(res, repos, ops, False, say)
        return finish("DEPLOYED")
    return revert(res, done, cand, ops, briefs, state.get("why") or "the deploy smoke failed", say, finish, entry)


def watch(ops: Ops, sha: str, say) -> dict:
    """Vercel's production deployment of ``sha``, then the deploy smoke on it: pass, fail or not started, with why."""
    t0 = ops.now()
    while True:
        st = ops.deployment(sha)
        if st == "success":
            break
        if st in ("failure", "error"):
            return {"state": "fail", "why": f"Vercel's production deployment of {sha[:7]} ended '{st}'"}
        if (ops.now() - t0).total_seconds() > DEPLOY_WAIT_S:
            return {"state": "not started", "why": f"no production deployment of {sha[:7]} went live in "
                                                   f"{DEPLOY_WAIT_S // 60} min (last state {st})"}
        ops.sleep(30)
    say(f"Vercel's production deployment of {sha[:7]}: success")
    t1 = ops.now()
    while True:
        s = ops.smoke(sha)
        if s.get("state") in ("pass", "fail", "not started"):
            s = dict(s)
            if s["state"] == "fail":
                s["why"] = f"the deploy smoke FAILED on {sha[:7]} (run {s.get('run')}, {s.get('conclusion')})"
            elif s["state"] == "not started":
                s["why"] = f"the deploy smoke DID NOT START on {sha[:7]} (run {s.get('run')})"
            say(f"the deploy smoke: {s['state']} (run {s.get('run')})")
            return s
        waited = (ops.now() - t1).total_seconds()
        if s.get("state") in ("none", "unread") and waited > SMOKE_APPEAR_S:
            return {"state": "not started", "why": f"no deploy smoke run started for {sha[:7]} in {SMOKE_APPEAR_S // 60} min"}
        if waited > SMOKE_APPEAR_S + SMOKE_FINISH_S:
            return {"state": "fail", "why": f"the deploy smoke on {sha[:7]} did not finish in {SMOKE_FINISH_S // 60} min"}
        ops.sleep(30)


def revert(res: dict, done: dict, cand: dict, ops: Ops, briefs: Path, why: str, say, finish, entry: dict) -> dict:
    """The rollback, armed: a revert of the gate's own merges (new commits, never a force-push), web first; the
    revert's deploy and smoke; the alarm issue; briefs/STOP."""
    say(f"REVERTING: {why}")
    res["revert"] = []
    for r in ("web", "etl"):
        if r not in done:
            continue
        i = done[r]
        p = i["path"]
        _g(p, "fetch", "--quiet", "origin", "main", timeout=300)
        _g(p, "checkout", "--quiet", "-B", "revert", "origin/main")
        rv = subprocess.run(["git", "revert", "--no-commit", "-m", "1", i["tip"]], cwd=str(p), env=_git_env(),
                            capture_output=True, text=True, check=False, timeout=600)
        if rv.returncode != 0:
            res["revert"].append(f"{r}: the revert of {i['tip'][:7]} did not apply: {_short(rv.stderr, 200)}")
            continue
        _g(p, "commit", "--quiet", "-m", f"Revert the publish gate's merge of {cand['kind']} {cand['name']}: {why}",
           "-m", f"Reverts {i['tip']} (the gate's own merge). Unattended publishing is stopped (briefs/STOP).")
        sha = _g(p, "rev-parse", "HEAD")
        rr = subprocess.run(["git", "push", "--quiet", "origin", f"{sha}:refs/heads/main"], cwd=str(p), env=_git_env(),
                            capture_output=True, text=True, check=False, timeout=600)
        remote = _g(p, "ls-remote", "origin", "refs/heads/main", check=False).split("\t")[0]
        ok = rr.returncode == 0 and remote == sha
        res["revert"].append(f"{r}: revert {sha[:7]} pushed{' and confirmed on GitHub' if ok else ' FAILED: ' + _short(rr.stderr, 160)}")
        i["revert"] = sha if ok else None
        say(res["revert"][-1])
    if done.get("web", {}).get("revert"):
        s = watch(ops, done["web"]["revert"], say)
        res["revert_smoke"] = s
        res["revert"].append(f"the revert's deploy smoke: {s.get('state')}" + (f" ({s.get('why')})" if s.get("why") else ""))
    body = "\n".join([f"The publish gate published {cand['kind']} {cand['name']} and then reverted it: {why}.", "",
                      *[f"- {x}" for x in res.get("publish", []) + res["revert"]], "",
                      ("Unattended publishing is STOPPED: the gate wrote briefs/STOP on the Mac mini. Nothing publishes by "
                       "itself until a person has read what failed and removed that file."),
                      f"The gate's record: briefs/done/{cand['name']}-GATE.md (or trust-reports/ for a fix)."])
    res["alarm"] = ops.alarm(ALARM_TITLE, body)
    (briefs / STOP_NAME).write_text(f"{ops.now():%Y-%m-%d %H:%M} the publish gate reverted {cand['kind']} {cand['name']}: "
                                    f"{why}. Remove this file once a person has looked.\n")
    entry["state"] = "reverted"
    ledger_write(briefs, entry)
    res["reasons"] = [why] + res["revert"]
    return finish("REVERTED")


# ═══ THE RECORD ═════════════════════════════════════════════════════════════════════════════════════════════════════
def render_md(res: dict) -> str:
    L = [f"GATE: {res['verdict']}", "", f"# The publish gate: {res['kind']} {res['name']}", "",
         f"Started {res.get('started')}, finished {res.get('finished')}." + (" A rehearsal: --no-push." if res.get("no_push") else ""),
         ""]
    if res.get("repair"):
        L += [f"A refresh repair: {res['repair']['week']} stopped on {res['repair']['check']} (alarm issue #{res['repair']['issue']}).", ""]
    if res.get("reasons"):
        L += ["## Why", ""] + [f"- {x}" for x in res["reasons"]] + [""]
    if res.get("notes"):
        L += ["## Protected work, approvals, migrations and Mac jobs", ""] + [f"- {x}" for x in res["notes"]] + [""]
    for r, i in (res.get("repos") or {}).items():
        L.append(f"- {r}: main {str(i.get('base'))[:7]}, " + (f"{len(i.get('commits') or [])} commit(s), merge {str(i.get('tip'))[:7]}"
                                                               if i.get("changed") else "unchanged"))
    L += ["", "## Every step", ""] + [f"- {s['time']} {s['msg']}" for s in res["steps"]]
    for part in ("etl",):
        for s in (res.get(part) or {}).get("steps") or []:
            L.append(f"- the ETL: {s['step']}: {'ok' if s.get('ok') else 'FAILED'} {_short(s.get('summary'), 200)}")
    for part in ("main", "branch", "data"):
        for s in ((res.get("web") or {}).get(part) or {}).get("steps") or []:
            L.append(f"- the web ({part}): {s['step']}: {'ok' if s.get('ok') else 'FAILED'} {_short(s.get('summary'), 200)}")
    if res.get("dry_run"):
        d = res["dry_run"]
        L.append(f"- the weekly dry run: {'DRY RUN complete' if d.get('passed') else 'FAILED'} {d.get('note') or d.get('log') or ''}")
    if res.get("frozen") is not None:
        L += ["", f"## Frozen strings that differ from main's build ({len(res['frozen'])})", ""]
        L += [f"- {d['page']} {d['kind']}: {_short(json.dumps(d['before']), 140)} to {_short(json.dumps(d['after']), 140)}"
              for d in res["frozen"][:200]]
    if res.get("pages"):
        L += ["", "## Pages against production's sitemap", "", f"- added: {', '.join(res['pages']['added']) or 'none'}",
              f"- removed: {', '.join(res['pages']['removed']) or 'none'}"]
        if res["pages"].get("moved"):
            L.append(f"- moved (one record, a new address): {', '.join(res['pages']['moved'])}")
    if res.get("publish"):
        L += ["", "## Publishing", ""] + [f"- {x}" for x in res["publish"]]
    if res.get("revert"):
        L += ["", "## The revert", ""] + [f"- {x}" for x in res["revert"]] + [f"- alarm: {res.get('alarm')}"]
    return re.sub("[\u2013\u2014]", "-", "\n".join(L)) + "\n"


def write_record(out: Path, res: dict) -> None:
    js = {k: v for k, v in res.items()}
    (out / f"{res['name']}-GATE.json").write_text(json.dumps(js, indent=1, ensure_ascii=False, default=str) + "\n")
    (out / f"{res['name']}-GATE.md").write_text(render_md(res))


# ═══ RESUBMITTING A FINISHED BRIEF ═════════════════════════════════════════════════════════════════════════════════
class ResubmitError(ValueError):
    pass


def resubmit_candidate(briefs: Path, name: str, today: dt.date) -> dict:
    """The candidate for a finished brief in ``briefs/done/`` (its brief, header, changes file and bundles), or
    ``ResubmitError`` with why it may not go to the gate again."""
    from . import briefs as runner
    done = (briefs / "done").resolve()          # absolute: the gate fetches the bundles from inside its own clones
    brief = done / f"{name}.md"
    if not brief.exists():
        raise ResubmitError(f"no finished brief {name} in {done}")
    text = brief.read_text(errors="replace")
    try:
        header = runner.parse_header(text, today)
    except runner.HeaderError as e:
        raise ResubmitError(f"its header is not valid today: {e}") from e
    if header["name"] != name:
        raise ResubmitError(f"the brief's header names {header['name']}, not {name}")
    gate = _read_json(done / f"{name}-GATE.json", {}) or {}
    if gate.get("verdict") == "DEPLOYED" or any(e.get("name") == name and e.get("kind") == "brief" and
                                                  e.get("state") in COUNTED for e in ledger_read(briefs)):
        raise ResubmitError(f"{name} was already published (its gate record or the publish ledger)")
    branch = runner.BRANCH.format(name=name)
    cand = {"kind": "brief", "name": name, "branch": branch, "header": header, "brief": text,
            "changes": (done / f"{name}-CHANGES.md").read_text(errors="replace") if (done / f"{name}-CHANGES.md").exists() else "",
            "resubmitted": today.isoformat()}
    report = (done / f"{name}-REPORT.md").read_text(errors="replace") if (done / f"{name}-REPORT.md").exists() else ""
    said = runner.report_field(report, "Session said")
    if said:
        cand["session_says"] = said
    for repo in ("etl", "web"):
        b = done / f"{name}-{repo}.bundle"
        if b.exists():
            cand[repo] = {"src": str(b), "ref": branch}
    if not any(cand.get(r) for r in ("etl", "web")):
        raise ResubmitError(f"no bundle for {name} in {done} (nothing to publish)")
    return cand


def resubmit_report(old: str, verdict: str, reasons: list[str], day: dt.date) -> str:
    """The brief's report as Cowork reads it after a resubmission: the new verdict on top, the earlier one beneath."""
    head = [f"STATUS: {verdict}",
            f"Gate: resubmitted to the publish gate by hand on {day.isoformat()} (the earlier verdict is beneath)"]
    head += [f"Gate: {r}" for r in reasons]
    return "\n".join(head) + "\n\n## The earlier verdict\n\n" + (old or "(no report)").rstrip() + "\n"


def resubmit(name: str, briefs: Path = BRIEFS, state_dir: Path = DEFAULT_STATE, out_reports: Path | None = None,
             no_push: bool = False, mail_now: bool = True, env: dict | None = None, send=None, ops: Ops | None = None,
             urls: dict | None = None, run_fn=None, own_locks: tuple[str, ...] = (), hard_end: dt.datetime | None = None,
             log=print) -> dict:
    """``--resubmit``: one finished brief through the gate (``run``), then its report, the runner's emails and Cowork's
    file. Returns the gate's result (``verdict`` "REFUSED" with ``reasons`` when it may not go). ``own_locks`` and
    ``hard_end``: the brief runner's, when an inbox file asked for it (PASTED-9 line 9)."""
    from . import briefs as runner
    from . import cowork
    day = _now().date()
    try:
        cand = resubmit_candidate(briefs, name, day)
    except ResubmitError as e:
        log(f"REFUSED: {e}")
        return {"verdict": "REFUSED", "reasons": [str(e)]}
    done = briefs / "done"
    more = {k: v for k, v in (("own_locks", own_locks), ("hard_end", hard_end)) if v}
    res = (run_fn or run)(cand, ops=ops, out=done, briefs=briefs, state_dir=state_dir, no_push=no_push,
                          urls=urls, log=log, **more)
    verdict, reasons = res.get("verdict") or "BLOCKED", list(res.get("reasons") or [])
    notes = list(res.get("notes") or [])
    if no_push:
        log(f"VERDICT (a rehearsal; the report is not rewritten): {verdict}")
        return res
    rep = done / f"{name}-REPORT.md"
    old = rep.read_text(errors="replace") if rep.exists() else ""
    rep.write_text(resubmit_report(old, verdict, reasons + notes, day))
    kind = verdict if verdict in ("DEPLOYED", "HELD", "BLOCKED", "REVERTED") else "BLOCKED"
    accept = str(done / f"{name}-ACCEPT.md") if (done / f"{name}-ACCEPT.md").exists() else None
    report_text = old.split("Session said: ", 1)[-1] if "Session said: " in old else old
    subj, body = runner.emails_for(kind, name, day, title=runner.brief_title(cand["brief"]), report=report_text,
                                   reasons=reasons, accept=accept, notes=notes)
    res["email"] = runner.send_email(subj, body, env or {}, send, log, done / f"{name}-EMAILS.txt", mail_now)
    if out_reports is not None:
        r = cowork.refresh(out_reports, "the publish gate (a resubmitted brief)", state_dir=state_dir)
        if r.get("error"):
            log(f"COWORK-TODAY.md was not written ({r['error']})")
    log(f"VERDICT: {verdict} {name}" + (f": {_short('; '.join(reasons), 300)}" if reasons else ""))
    return res


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mfetl review publish", description=__doc__.split("\n\n")[0])
    p.add_argument("--quiet-now", action="store_true", help="print every reason the gate may not publish now, and stop")
    p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    p.add_argument("--briefs", type=Path, default=BRIEFS)
    p.add_argument("--resubmit", metavar="NAME", default=None,
                   help="send a finished brief (its bundles in briefs/done/) through the gate again, onto today's main")
    p.add_argument("--no-push", action="store_true", help="with --resubmit: a rehearsal (every check, nothing pushed)")
    p.add_argument("--no-mail", action="store_true", help="with --resubmit: the emails to done/<name>-EMAILS.txt only")
    p.add_argument("--out", type=Path, default=fix.DEFAULT_OUT, help="the trust reports folder (COWORK-TODAY.md)")
    p.add_argument("--env-file", type=Path, default=fix.ROOT / ".env", help="the ETL's .env (the mail key only)")
    a = p.parse_args(argv)
    if a.resubmit:
        from . import chemistry as chem
        res = resubmit(a.resubmit, briefs=a.briefs, state_dir=a.state_dir, out_reports=a.out, no_push=a.no_push,
                       mail_now=not a.no_mail, env=chem.read_env(a.env_file))
        return 0 if res.get("verdict") in ("DEPLOYED", "WOULD DEPLOY") else 2
    if a.quiet_now:
        why = quiet_reasons(_now(), a.state_dir, a.briefs)
        print("\n".join(why) if why else "quiet: the gate may publish now")
        return 0
    print("the gate is run by the brief runner (review.briefs) and the fix agent; --quiet-now shows rule 6 and 7 now; "
          "--resubmit <name> sends a finished brief through it again")
    return 0


if __name__ == "__main__":
    sys.exit(main())
