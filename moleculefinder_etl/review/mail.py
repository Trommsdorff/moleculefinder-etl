"""Trust review step 4 (../TRUST-REVIEWS-PLAN.md; brief ../TRUST-7-MORNING-EMAIL-PROMPT.md): the one morning email.

Six reviews write reports into a folder nobody opens. Garrett's rule for his jobs is that a skipped step must be as
visible as a failed one, so every morning ONE plain email says, for every step, whether it ran and what it found: the
last deploy's smoke, on Mondays the weekly refresh, then drawings, facts, findings, the reader walk and the source
check, and on the day after it runs (Wednesday) the weekly chemistry read (review 7), whose SURE findings are listed under
what needs a person. It reads the heartbeats (``<review>-last-run.json``) and today's reports (``<review>-<date>.json``) in the
reports folder, ``QUEUE.md``, the weekly job's state and summary files, and (read only, through ``gh``) the web repo's
latest ``smoke`` run. It writes only ``mail-last-run.json`` and ``mail-<date>.txt`` into the reports folder.

The email: a subject that says the state at a glance (worst state wins: a pitched number moved, a failed smoke or
weekly refresh, a gone source, a review that DID NOT RUN, a smoke that could not be read, new findings, all clear);
first what needs a person today, most serious first; then one line per step, always all of them, each with its time
and verdict or DID NOT RUN and the reason (never a blank, never a zero standing in for "not read"); then what is new
today (finding classes not in the last earlier report), what is still open (``QUEUE.md`` lines not ticked, with the
days each has been open) and a count of what waits for the freeze release. Plain text and a simple HTML part, no dash
of either kind, no tracking pixel, no link at all.

When it goes: 08:45 Eastern; on Tuesdays 09:50, after the reader walk's larger read (09:00, about 37 minutes) and the
source check's full read (08:15, about 10). A review still running at send time is reported "still running", and ONE
short second email follows when it ends, ONLY if it found a class that was not in the last earlier report.

Sending: Resend's HTTP API, the relay GravityFinder, ThePatentFinder and TheFiscalFinder use. The key
(``RESEND_API_KEY``) and the recipient (``TRUST_REVIEW_MAIL_TO``) are read from the ETL's gitignored ``.env`` by this
step alone (``scripts/set_resend_key_from_clipboard.py`` puts the key there; it never appears in a terminal, a log or a
commit). Senders are tried in order, moving on only when Resend answers 403 for a domain it has not verified
(``SENDERS``: moleculefinder.com first, then the network's verified sender); the email says which one it went from.
No key, no recipient, or Resend refuses: ``mail-last-run.json`` says NOT SENT and why, the email it would have sent is
saved as ``mail-<date>.txt``, and the exit is 0. It never retries in a loop, and it never blocks, stops or changes any
other job. No database key, no PubChem request.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from . import names as names_mod
from . import queue_clear

NAME = "mail"
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT.parent / "trust-reports"
DEFAULT_STATE = Path.home() / "Library" / "Application Support" / "MoleculeFinder"
DEFAULT_LOGS = Path.home() / "Library" / "Logs" / "MoleculeFinder"
ET = ZoneInfo("America/New_York")

RESEND = "https://api.resend.com/emails"
KEY_NAME = "RESEND_API_KEY"
TO_NAME = "TRUST_REVIEW_MAIL_TO"
SENDERS = [
    "MoleculeFinder reviews <reviews@moleculefinder.com>",
    "MoleculeFinder reviews <alerts@thepatentfinder.com>",     # the domain the network's Resend account has verified
]
WEB_REPO = "Trommsdorff/moleculefinder-web"
FREEZE_FILE = "FREEZE-RELEASE-2026-12-08.md"
FREEZE_DATE = "2026-12-08"
LOG_NAME = "MoleculeFinder reviews"

# The reviews in the order the email lists them (the brief's), with their scheduled start.
REVIEWS = [("drawings", "drawings", "06:30"), ("facts", "facts", "06:45"), ("findings", "findings", "06:55"),
           ("walk", "reader walk", "07:05"), ("sources", "sources", "08:15")]

# What each state is worth in the subject (higher wins) and what the subject says.
RANK_CLEAR, RANK_NEW, RANK_SMOKE_UNREAD, RANK_NOT_RUN, RANK_GONE_SOURCE, RANK_FAILED, RANK_PITCHED = range(7)
SEND_DAILY = dt.time(8, 45)
SEND_TUESDAY = dt.time(9, 50)       # the walk's larger read (09:00 + about 37 min) and the full source read end by 09:40
FOLLOW_UP_MAX_S = 3600
FOLLOW_UP_POLL_S = 60
ALARM_SOURCES = ("a live page rests on a label that has ended or gone", "no current authorisation anywhere")
PITCHED_MOVED = "a pitched number moved"
DASHES = re.compile("[–—]")
DAY_RE = r"\d{4}-\d\d-\d\d"


def send_time(day: dt.date) -> dt.time:
    """When the email goes on ``day`` (Eastern): 08:45, and Tuesdays 09:50 so the two big Tuesday reads have ended."""
    return SEND_TUESDAY if day.weekday() == 1 else SEND_DAILY


# ── reading ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _read_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _hhmm(iso: str | None) -> str:
    try:
        return dt.datetime.fromisoformat(iso).astimezone(ET).strftime("%H:%M")
    except (TypeError, ValueError):
        return "?"


def _iso_day(iso: str | None) -> dt.date | None:
    try:
        return dt.datetime.fromisoformat(iso).astimezone(ET).date()
    except (TypeError, ValueError):
        return None


def pid_alive(path: Path) -> bool:
    """True when ``path`` (a lock's pid file) names a live process."""
    try:
        pid = int(path.read_text().strip())
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def _short(text: str, n: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 3].rstrip() + "..."


def _verdict(text: str) -> str:
    """A review's verdict line, shortened for a phone: no "VERDICT:" and no driver or browser version."""
    t = re.sub(r"^VERDICT:\s*", "", text.strip())
    t = re.sub(r"pixels checked \(.*?Playwright [\d.]+\)", "pixels checked", t)   # the browser's name and driver version
    t = re.sub(r"(events and analytics sent: \d+) \([^)]*\)", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).replace(" ;", ";").replace(" .", ".").strip()
    return t.rstrip(".")


def previous_report(out: Path, name: str, day: dt.date) -> tuple[dt.date, dict] | None:
    """The newest ``<name>-<date>.json`` dated before ``day`` (the files with a suffix are one-off copies: never read)."""
    best = None
    for f in out.glob(f"{name}-*.json"):
        m = re.fullmatch(rf"{name}-({DAY_RE})\.json", f.name)
        if m and dt.date.fromisoformat(m.group(1)) < day and (best is None or m.group(1) > best[0]):
            best = (m.group(1), f)
    if best is None:
        return None
    data = _read_json(best[1])
    return (dt.date.fromisoformat(best[0]), data) if isinstance(data, dict) else None


def step_state(out: Path, state_dir: Path, name: str, day: dt.date) -> dict:
    """What one review did today, from its lock, heartbeat and report: ``state`` is ran, still running or did not run."""
    hb = _read_json(out / f"{name}-last-run.json")
    if pid_alive(state_dir / f"trust-{name}.lock" / "pid"):
        return {"state": "still running", "time": _hhmm(hb["time"]) if isinstance(hb, dict) and _iso_day(hb.get("time")) == day else None,
                "reason": "it has not finished at send time"}
    if not isinstance(hb, dict):
        return {"state": "did not run", "reason": f"no heartbeat file ({name}-last-run.json) was ever written", "time": None}
    when, hb_day = _hhmm(hb.get("time")), _iso_day(hb.get("time"))
    if hb_day != day:
        return {"state": "did not run", "time": None,
                "reason": f"no run recorded today; the last one was {hb_day.isoformat() if hb_day else 'at an unreadable time'}"}
    if hb.get("state") != "ran":
        why = hb.get("reason") or hb.get("verdict") or "no reason recorded"
        return {"state": "did not run", "time": when, "reason": f"{hb.get('state', 'unknown')}: {_short(why, 160)}"}
    data = _read_json(out / f"{name}-{day.isoformat()}.json")
    if not isinstance(data, dict):
        return {"state": "did not run", "time": when,
                "reason": f"its heartbeat says it ran at {when}, but its report {name}-{day.isoformat()}.json cannot be read"}
    return {"state": "ran", "time": _hhmm(data.get("time")) if data.get("time") else when, "data": data, "verdict": _verdict(data.get("verdict") or hb.get("verdict") or "")}


def ran_yesterday(out: Path, name: str, day: dt.date) -> bool:
    return (out / f"{name}-{(day - dt.timedelta(days=1)).isoformat()}.json").exists()


def _classes(data: dict) -> dict:
    c = data.get("classes")
    return c if isinstance(c, dict) else {}


def _denominator(c: dict) -> str:
    of = c.get("of")
    if isinstance(of, dict):
        of = max(of.values()) if of else None
    return f"{c.get('count', '?')} of {of:,}" if isinstance(of, int) else f"{c.get('count', '?')}"


def _address(c: dict) -> str:
    for key in ("addresses", "pages", "records"):
        v = c.get(key)
        if isinstance(v, list) and v:
            return str(v[0]).split(" (")[0]
    return ""


def new_classes(out: Path, name: str, day: dt.date, data: dict) -> tuple[list[dict], dt.date | None]:
    """Classes in today's report that the last earlier report did not have; the date compared with (None: no earlier report)."""
    prev = previous_report(out, name, day)
    if prev is None:
        return [], None
    before = _classes(prev[1])
    return [{"name": k, **v} for k, v in _classes(data).items() if k not in before], prev[0]


def smoke_line(run=None) -> dict:
    """The web repo's latest ``smoke`` run, read through ``gh`` (read only). ``run(cmd)`` returns stdout (a test's fake)."""
    cmd = ["gh", "run", "list", "--repo", WEB_REPO, "--workflow", "smoke.yml", "--limit", "1", "--json",
           "conclusion,status,headSha,createdAt,databaseId"]
    try:
        raw = (run or _gh)(cmd)
        runs = json.loads(raw)
        r = runs[0]
    except Exception as e:                                         # noqa: BLE001 (say why it could not be read)
        return {"state": "unread", "reason": _short(f"{type(e).__name__}: {e}", 140)}
    when = dt.datetime.fromisoformat(r["createdAt"]).astimezone(ET).strftime("%Y-%m-%d %H:%M")
    sha = (r.get("headSha") or "")[:7]
    if r.get("status") != "completed":
        return {"state": "running", "text": f"still running: commit {sha}, started {when} ET (run {r.get('databaseId')})"}
    ok = r.get("conclusion") == "success"
    return {"state": "pass" if ok else "fail",
            "text": f"{'PASS' if ok else 'FAILED (' + str(r.get('conclusion')) + ')'}: commit {sha}, {when} ET (run {r.get('databaseId')})"}


def _gh(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False,
                       env={**os.environ, "GH_PROMPT_DISABLED": "1", "NO_COLOR": "1"})
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[0] if (r.stderr or r.stdout).strip() else f"gh exited {r.returncode}")
    return r.stdout


def weekly_line(state_dir: Path, log_dir: Path, day: dt.date) -> dict:
    """Mondays: the weekly refresh, from its state file ``week-<ISO week>``, its summary file and its lock."""
    year, week, _ = day.isocalendar()
    f = state_dir / f"week-{year}-W{week:02d}"
    running = pid_alive(state_dir / "running.lock" / "pid")
    try:
        lines = f.read_text().splitlines()
    except OSError:
        lines = []
    attempts = [ln for ln in lines if ln.startswith("attempt ")]
    success = next((ln for ln in lines if ln.startswith("success ")), None)
    if success:
        _, ts, text = (success.split(" ", 2) + ["", ""])[:3]
        at = _hhmm(ts)
        text = re.sub(r"^published:\s*", "", text)
        out = {"state": "published", "text": f"ran, published at {at}: {_short(text, 150)}"}
    elif running:
        return {"state": "running", "text": "still running at send time (it started 03:10 or at a retry)"}
    elif attempts:
        n = len(attempts)
        return {"state": "failed", "text": f"NOT PUBLISHED: {n} attempt{'s' if n != 1 else ''} this week, no success recorded; "
                                           f"a retry runs every two hours until 18:10"}
    else:
        return {"state": "did not run", "text": "DID NOT RUN: no attempt is recorded this week (it starts 03:10 Eastern)"}
    out["ending"] = labels_ending(log_dir, attempts[-1].split(" ", 2)[2] if attempts and len(attempts[-1].split(" ", 2)) > 2 else "")
    return out


def labels_ending(log_dir: Path, log_path: str) -> str:
    """The run summary's "Labels ending (N)" section as one line (soonest first), from the summary beside the run's log."""
    m = re.search(r"weekly-(\d{8}-\d{6})\.log", log_path)
    if not m:
        return "Labels ending: not read (the run's log name is not in the state file)"
    summary = log_dir / f"summary-{m.group(1)}.md"
    try:
        text = summary.read_text()
    except OSError:
        return f"Labels ending: not read ({summary.name} is not in the log folder)"
    sec = re.search(r"^### Labels ending \((\d+)\)\s*\n(.*?)(?=^#{2,3} |\Z)", text, re.MULTILINE | re.DOTALL)
    if not sec:
        return "Labels ending: not read (the summary has no such section)"
    items = []
    for ln in sec.group(2).splitlines():
        b = re.match(r"- /whats-in/([\w-]+) .*?(?:the last ends|ends) (\d{4}-\d\d-\d\d)", ln)
        if b:
            items.append((b.group(2), b.group(1)))
    n = int(sec.group(1))
    if n == 0:
        return "Labels ending: none"
    items.sort()
    shown = ", ".join(f"{s} {d}" for d, s in items[:4])
    return f"Labels ending ({n}): {shown}" + (f" and {n - 4} more" if n > 4 else "")


CHEMISTRY_DAY = 1                   # the weekly chemistry read (review 7) runs Tuesdays 10:30, after the 09:50 email
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def chemistry_line(out: Path, day: dt.date) -> dict | None:
    """The weekly chemistry read, on the day after it runs (Wednesday): its verdict and its SURE findings, or DID NOT RUN
    and why. None on the other days (no line). A read run by hand on another day is reported the next morning too."""
    y = day - dt.timedelta(days=1)
    hb = _read_json(out / "chemistry-last-run.json")
    hb_day = _iso_day(hb.get("time")) if isinstance(hb, dict) else None
    when = WEEKDAYS[y.weekday()]
    if hb_day == y:
        if hb.get("state") == "ran":
            sure = [str(x) for x in hb.get("sure") or []]
            return {"state": "ran", "text": f"weekly chemistry read, {when}: {_verdict(hb.get('verdict') or '')}", "sure": sure}
        why = hb.get("reason") or hb.get("verdict") or "no reason recorded"
        return {"state": "did not run", "text": f"weekly chemistry read, {when}: DID NOT RUN: {_short(why, 200)}", "sure": []}
    if y.weekday() != CHEMISTRY_DAY:
        return None
    last = f"the last one was {hb_day.isoformat()}" if hb_day else "no heartbeat file (chemistry-last-run.json) was ever written"
    return {"state": "did not run", "text": f"weekly chemistry read, Tuesday: DID NOT RUN: no run recorded on Tuesday; {last}", "sure": []}


FIX_STATE = "fix-branch.json"        # the fix agent's one open branch (review/fix.py)
FIX_WAIT_DAYS = 3                    # a branch waiting longer is a "needs a person" line


def fix_line(out: Path, day: dt.date) -> dict:
    """The fix agent (review 8, daily 12:30): what its last run did, reported the morning after (or the same day, when it
    ran before the email). One line; "nothing to fix" on a clean day. A run that could not prepare or start is DID NOT RUN."""
    hb = _read_json(out / "fix-last-run.json")
    hb_day = _iso_day(hb.get("time")) if isinstance(hb, dict) else None
    if hb_day is None:
        return {"state": "did not run", "text": "fix agent: no run recorded yet (fix-last-run.json was never written)",
                "rulings": [], "first": True}
    when = "today" if hb_day == day else WEEKDAYS[hb_day.weekday()]
    if (day - hb_day).days > 1:
        return {"state": "did not run", "text": f"fix agent: DID NOT RUN: no run since {hb_day.isoformat()}", "rulings": []}
    st = hb.get("state")
    if st == "nothing to fix":
        return {"state": "ran", "text": "fix agent: nothing to fix", "rulings": []}
    if st == "waiting":
        return {"state": "ran", "text": f"fix agent, {when}: a branch is waiting since {hb.get('waiting_since')}; nothing started",
                "rulings": []}
    if st == "ran":
        short = re.sub(r"\s*\(session \$.*?out\)", "", _verdict(hb.get("verdict") or ""))   # the tokens stay in the report
        return {"state": "ran", "text": f"fix agent, {when}: {short}",
                "rulings": [r for r in hb.get("rulings") or [] if isinstance(r, dict)]}
    why = hb.get("reason") or hb.get("verdict") or "no reason recorded"
    return {"state": "did not run", "text": f"fix agent, {when}: DID NOT RUN: {_short(why, 200)}", "rulings": [],
            "error": st == "could not run"}


def fix_branch(out: Path, day: dt.date) -> dict | None:
    """The fix branch waiting for Garrett, if one is: its fixes, the line to paste, how long it has waited."""
    b = _read_json(out / FIX_STATE)
    if not isinstance(b, dict) or b.get("state") != "waiting":
        return None
    try:
        days = (day - dt.date.fromisoformat(str(b.get("date")))).days
    except ValueError:
        days = 0
    return {"date": b.get("date"), "accept": b.get("accept"), "fixes": b.get("fixes") or [], "days": days}


def queue_items(out: Path, day: dt.date, text: str | None = None) -> tuple[list[dict], str | None]:
    """The lines of QUEUE.md not ticked: opened date, review, title, days open. (items, why it could not be read)
    ``text`` is the queue as clearing left it (queue_clear), when it was read there."""
    try:
        text = text if text is not None else (out / "QUEUE.md").read_text()
    except OSError as e:
        return [], f"QUEUE.md could not be read ({type(e).__name__})"
    items = []
    for ln in text.splitlines():
        m = re.match(rf"- \[ \] ({DAY_RE}) (\w+): \*\*(.+?)\*\*", ln)
        if m:
            opened = dt.date.fromisoformat(m.group(1))
            items.append({"opened": opened, "review": m.group(2), "title": m.group(3), "days": (day - opened).days})
    return items, None


def held_count(root: Path) -> str:
    """What waits for the freeze release: how many top-level bullets the file holds, with its name."""
    try:
        text = (root / FREEZE_FILE).read_text()
    except OSError:
        return f"Held for the freeze release ({FREEZE_DATE}): not read ({FREEZE_FILE} is not beside the reports folder)"
    n = len(re.findall(r"^- ", text, re.MULTILINE))
    return f"Held for the freeze release ({FREEZE_DATE}): {n} items, in {FREEZE_FILE}"


def repetition_line(data: dict) -> str | None:
    """Tuesday's full facts read: each family's median share of a page's text that is its own, on one line."""
    rep = data.get("repetition")
    if data.get("mode") != "full" or not isinstance(rep, dict) or not rep:
        return None
    parts = [f"{fam} {round(v['unique_share_median'] * 100)}%" for fam, v in sorted(rep.items(), key=lambda kv: kv[1].get("unique_share_median", 0))
             if isinstance(v, dict) and "unique_share_median" in v]
    return ("Repetition (median share of a page's text that is its own, per page family, least first): " + ", ".join(parts)) if parts else None


def pitched_line(data: dict) -> tuple[str, list[str]]:
    """The findings review's pitched numbers: a line for the step, and the figures that moved."""
    rows = data.get("pitched")
    if not isinstance(rows, list) or not rows:
        return "pitched numbers: not read (the report has none)", []
    moved = [f"{r.get('figure')}: pitched {r.get('value')} of {r.get('of')}, live {r.get('live')} of {r.get('live_of')}"
             for r in rows if r.get("holds") is False]
    held = sum(1 for r in rows if r.get("holds") is True)
    if moved:
        return f"A PITCHED NUMBER MOVED ({len(moved)} of {len(rows)}): " + "; ".join(moved), moved
    return f"pitched numbers: all {held} of {len(rows)} hold" + ("" if held == len(rows) else f" (the other {len(rows) - held} not checked)"), []


# ── the Mac's own state: unpushed commits (TRUST-8C 4.1) and the names ledger (TRUST-8C 2) ─────────────────────────────
REPOS = (("ETL", ROOT), ("web", ROOT.parent / "moleculefinder-web"))
UNPUSHED_STALE = dt.timedelta(days=1)


def _git(path: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=90, check=False,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode != 0:
        raise RuntimeError(((r.stderr or r.stdout).strip().splitlines() or [f"git exited {r.returncode}"])[0])
    return r.stdout


def repo_level(label: str, path: Path, now: dt.datetime, git=None) -> dict:
    """``<label> main on the Mac``: level with GitHub, or N commits not on GitHub and the oldest's date (TRUST-8C: on
    2026-11-29 a session's commits stayed on the Mac and Monday's run diverged from them). ``stale`` once the oldest
    unpushed commit is over a day old. GitHub's main is fetched first (read only: it moves no branch)."""
    git = git or _git
    try:
        git(path, "fetch", "--quiet", "origin", "main")
        ahead = int(git(path, "rev-list", "--count", "origin/main..main").strip() or 0)
        behind = int(git(path, "rev-list", "--count", "main..origin/main").strip() or 0)
        stamps = git(path, "log", "--format=%cI", "origin/main..main").split()
    except Exception as e:                                         # noqa: BLE001 (say why it could not be read)
        return {"label": label, "state": "unread", "stale": False,
                "text": f"{label} main on the Mac: could not be compared with GitHub ({_short(f'{type(e).__name__}: {e}', 120)})"}
    if not ahead:
        tail = f" (GitHub has {behind} newer commit{'s' if behind != 1 else ''}, which is how the weekly run publishes)" if behind else ""
        return {"label": label, "state": "level", "stale": False, "text": f"{label} main on the Mac: level with GitHub{tail}"}
    oldest = min(dt.datetime.fromisoformat(x) for x in stamps)
    when = oldest.astimezone(ET).date().isoformat()
    return {"label": label, "state": "ahead", "n": ahead, "oldest": when, "stale": now - oldest > UNPUSHED_STALE,
            "text": f"{label} main on the Mac: {ahead} commit{'s' if ahead != 1 else ''} not on GitHub, oldest from {when}"}


def names_status(out: Path) -> dict:
    """The names ledger's waiting names and the proposals waiting for Cowork's check (review/names.py)."""
    try:
        recs = [json.loads(f.read_text()) for f in sorted((ROOT / "data" / "snapshots" / "molecules").glob("*.json"))]
        st = names_mod.status(out, recs)
        return {**st, "text": "names    " + names_mod.line(st)}
    except Exception as e:                                         # noqa: BLE001
        return {"waiting": None, "pending_check": 0, "files": [],
                "text": f"names    could not be counted ({_short(f'{type(e).__name__}: {e}', 120)})"}


def chemistry_short(x: str) -> str:
    """One SURE chemistry finding as one plain line (TRUST-8C 4.3): the page, the kind and at most twelve words on what
    is wrong, cut at its first clause; the rest is in the report."""
    parts = str(x).split(": ", 2)
    if len(parts) < 3:
        return " ".join(str(x).split()[:12])
    page, kind, wrong = parts
    clause = re.split(r"(?<=[a-z0-9)])[:;.](?:\s|$)", " ".join(wrong.split()), maxsplit=1)[0]
    words = clause.split()
    return f"{page}, {kind.lower()}: {' '.join(words[:12])}" + ("" if len(words) <= 12 else " ...")


# ── composing ────────────────────────────────────────────────────────────────────────────────────────────────────

def gather(out: Path, state_dir: Path, log_dir: Path, day: dt.date, smoke=None, git=None, queue_get=None,
           dry_run: bool = False) -> dict:
    """Everything the email says, as data (no wording yet)."""
    steps = []
    smoke_r = smoke_line(smoke)
    steps.append({"key": "smoke", "label": "deploy smoke", "kind": "smoke", **smoke_r})
    weekly = None
    if day.weekday() == 0:
        weekly = weekly_line(state_dir, log_dir, day)
        steps.append({"key": "weekly", "label": "weekly refresh", "kind": "weekly", **weekly})
    for name, label, at in REVIEWS:
        s = step_state(out, state_dir, name, day)
        s.update({"key": name, "label": label, "kind": "review", "scheduled": at})
        if s["state"] == "ran":
            data = s["data"]
            s["new"], s["compared_with"] = new_classes(out, name, day, data)
            s["classes_n"] = len(_classes(data))
            if name == "findings":
                s["pitched"], s["moved"] = pitched_line(data)
            if name == "facts":
                s["repetition"] = repetition_line(data)
            s["alarms"] = [k for k in _classes(data) if name == "sources" and any(a in k.lower() for a in ALARM_SOURCES)]
            s["moved_class"] = [k for k in _classes(data) if name == "findings" and PITCHED_MOVED in k.lower()]
        elif s["state"] == "did not run":
            s["twice"] = not ran_yesterday(out, name, day)
        steps.append(s)
    chem = chemistry_line(out, day)
    if chem is not None:
        steps.append({"key": "chemistry", "label": "weekly chemistry read", "kind": "chemistry", **chem})
    steps.append({"key": "fix", "label": "fix agent", "kind": "fix", **fix_line(out, day)})
    try:
        qtext, cleared = queue_clear.clear(out, day, get=queue_get, write=not dry_run)
    except Exception as e:                                         # noqa: BLE001 (clearing never blocks the email)
        qtext, cleared = None, [f"not cleared ({type(e).__name__}: {_short(str(e), 100)})"]
    queue, queue_err = queue_items(out, day, qtext)
    now = dt.datetime.now(ET)
    repos = [repo_level(label, path, now, git) for label, path in REPOS]
    return {"day": day, "steps": steps, "smoke": smoke_r, "weekly": weekly, "queue": queue, "queue_err": queue_err,
            "held": held_count(out.parent), "cleared": cleared, "repos": repos, "names": names_status(out),
            "fix_branch": fix_branch(out, day)}


def needs_person(g: dict) -> list[tuple[int, str]]:
    """(rank, words) for what needs a person today, most serious first."""
    out: list[tuple[int, str]] = []
    for s in g["steps"]:
        if s["kind"] == "review" and s["state"] == "ran":
            moved = s.get("moved") or []
            if moved or s.get("moved_class"):
                out.append((RANK_PITCHED, "A pitched number moved: " + ("; ".join(moved) if moved else "see the findings report")
                            + ". It was told to people outside; Cowork needs to look today."))
            for a in s.get("alarms", []):
                out.append((RANK_GONE_SOURCE, f"A source is gone: {_short(a, 120)}. A live page may rest on something that no longer exists."))
    for s in g["steps"]:
        if s["kind"] == "chemistry" and s["state"] == "ran" and s.get("sure"):
            sure = s["sure"]
            out += [(RANK_NEW, f"Chemistry read, SURE: {chemistry_short(x)}") for x in sure[:6]]
            out.append((RANK_NEW, (f"Chemistry read: {len(sure) - 6} more SURE findings. Each" if len(sure) > 6 else "Chemistry read: each")
                        + " is in the chemistry report and QUEUE.md; Cowork checks it before anything changes"))
        if s["kind"] == "chemistry" and s["state"] == "did not run":
            why = _short(s["text"].split("DID NOT RUN: ", 1)[-1], 160)
            out.append((RANK_NOT_RUN, f"The weekly chemistry read did not run ({why}). It runs again next Tuesday."))
    for s in g["steps"]:
        if s["kind"] != "fix":
            continue
        for r in s.get("rulings") or []:
            out.append((RANK_NEW, (f"Fix agent needs a ruling: {_short(r.get('title'), 90)}. It recommends: "
                                  f"{_short(r.get('recommend') or r.get('choice'), 120)}")))
        if s.get("error"):
            out.append((RANK_NOT_RUN, f"The fix agent could not run ({_short(s['text'].split('DID NOT RUN: ', 1)[-1], 160)})."))
    fb = g.get("fix_branch")
    if fb and fb["days"] > FIX_WAIT_DAYS:
        out.append((RANK_NEW, (f"The fix branch of {fb['date']} has waited {fb['days']} days: publish it (the line under FIX "
                              f"BRANCH READY) or say discard. No other fix starts while it waits.")))
    if g["smoke"]["state"] == "fail":
        out.append((RANK_FAILED, f"The last deploy's smoke FAILED: {g['smoke']['text']}. The site may be serving something wrong."))
    if g["weekly"] and g["weekly"]["state"] in ("failed", "did not run"):
        out.append((RANK_FAILED, f"The weekly refresh did not publish: {g['weekly']['text']}"))
    for s in g["steps"]:
        if s["kind"] == "review" and s["state"] == "did not run":
            if s.get("twice"):
                out.append((RANK_NOT_RUN, f"The {s['label']} review has not run two days running ({s['reason']}). It needs a person."))
            else:
                out.append((RANK_NOT_RUN, f"The {s['label']} review did not run today ({s['reason']}). It needs a person if it misses tomorrow too."))
    if g["smoke"]["state"] == "unread":
        out.append((RANK_SMOKE_UNREAD, f"The last deploy's smoke could not be read ({g['smoke']['reason']}). Check it on GitHub."))
    new = sum(len(s.get("new", [])) for s in g["steps"])
    if new:
        out.append((RANK_NEW, f"{new} new finding class{'es' if new != 1 else ''} today (below); Cowork reads them and briefs a fix."))
    for r in g.get("repos") or []:
        if r.get("stale"):
            out.append((RANK_NEW, f"{r['text']}: over a day old. Push them, or say they stay."))
    nm = g.get("names") or {}
    if nm.get("pending_check"):
        out.append((RANK_NEW, (f"{nm['pending_check']} name{'s' if nm['pending_check'] != 1 else ''} judged by the "
                               f"chemistry read wait for Cowork's check ({', '.join(nm['files'])})")))
    if g.get("previous_mail_not_sent"):
        out.append((RANK_NEW, g["previous_mail_not_sent"]))
    return sorted(out, key=lambda x: -x[0])


def worst_state(g: dict) -> tuple[int, str]:
    """(rank, the words the subject carries): the worst state wins."""
    np = needs_person(g)
    n_not_run = sum(1 for s in g["steps"] if s["kind"] in ("review", "chemistry") and s["state"] == "did not run")
    states = {r for r, _ in np}
    if RANK_PITCHED in states:
        return RANK_PITCHED, "A PITCHED NUMBER MOVED"
    if g["smoke"]["state"] == "fail":
        return RANK_FAILED, "the deploy smoke FAILED"
    if g["weekly"] and g["weekly"]["state"] in ("failed", "did not run"):
        return RANK_FAILED, "the weekly refresh DID NOT PUBLISH"
    if RANK_GONE_SOURCE in states:
        return RANK_GONE_SOURCE, "A SOURCE IS GONE"
    if n_not_run:
        return RANK_NOT_RUN, f"{n_not_run} review{'s' if n_not_run != 1 else ''} DID NOT RUN"
    if g["smoke"]["state"] == "unread":
        return RANK_SMOKE_UNREAD, "the deploy smoke COULD NOT BE READ"
    new = sum(len(s.get("new", [])) for s in g["steps"])
    chem = sum(len(s.get("sure") or []) for s in g["steps"] if s["kind"] == "chemistry" and s["state"] == "ran")
    words = []
    if new:
        words.append(f"{new} new finding class{'es' if new != 1 else ''}")
    if chem:
        words.append(f"{chem} SURE chemistry finding{'s' if chem != 1 else ''}")
    if g.get("fix_branch"):
        words.append("a fix branch is ready")
    if words:
        return RANK_NEW, " and ".join(words)
    return RANK_CLEAR, "all clear"


def subject_of(g: dict) -> str:
    _, words = worst_state(g)
    running = [s["label"] for s in g["steps"] if s["state"] == "still running"]
    tail = f" ({len(running)} still running)" if running else ""
    return f"MoleculeFinder reviews {g['day'].isoformat()}: {words}{tail}"


def _step_line(s: dict) -> str:
    when = s.get("time") or s.get("scheduled") or ""
    lead = f"{when:>5}  " if when else "       "
    if s["kind"] == "smoke":
        return "smoke    " + ("could not be read: " + s["reason"] if s["state"] == "unread" else s["text"])
    if s["kind"] == "weekly":
        return "weekly   " + s["text"]
    if s["kind"] == "chemistry":
        return "chem     " + s["text"]
    if s["kind"] == "fix":
        return "fix      " + s["text"]
    label = f"{s['label']:<12}"
    if s["state"] == "ran":
        extra = ""
        if s["key"] == "findings":
            extra = ". " + s["pitched"]
        return f"{lead}{label}ran: {s['verdict']}{extra}"
    if s["state"] == "still running":
        return f"{lead}{label}STILL RUNNING at send time (a short second email follows if it finds something new)"
    return f"{lead}{label}DID NOT RUN: {s['reason']}"


def body_lines(g: dict) -> list[str]:
    """The email's lines, in order. Hard wrapping is left to the reader's mail client (a phone wraps its own)."""
    day = g["day"]
    L: list[str] = [f"MoleculeFinder trust reviews, {day.isoformat()}", ""]
    np = needs_person(g)
    L.append("NEEDS A PERSON TODAY" if np else "Nothing needs a person today.")
    for i, (_, words) in enumerate(np, 1):
        L.append(f"{i}. {words}")
    fb = g.get("fix_branch")
    if fb:
        n = len(fb["fixes"])
        L += ["", f"FIX BRANCH READY: {n} fix{'es' if n != 1 else ''} (since {fb['date']})"]
        L += [f"- {_short(f.get('title'), 110)}" for f in fb["fixes"]]
        L.append(f"To publish, paste into Claude Code: Read {fb['accept']} and follow it exactly.")
    L += ["", "STEPS (time, then what it found)"]
    for s in g["steps"]:
        L.append(_step_line(s))
        if s["kind"] == "weekly" and s.get("ending"):
            L.append("       " + s["ending"])
        if s.get("repetition"):
            L.append("       " + s["repetition"])
    L += ["", "ON THE MAC"] + [r["text"] for r in g.get("repos") or []]
    if g.get("names"):
        L.append(g["names"]["text"])
    L += ["", "NEW TODAY"]
    any_new = False
    for s in g["steps"]:
        if s["kind"] != "review" or s["state"] != "ran":
            continue
        if s["compared_with"] is None:
            L.append(f"- {s['label']}: cannot compare (no earlier report to compare today's with)")
            any_new = True
            continue
        for c in s["new"]:
            any_new = True
            addr = _address(c)
            L.append(f"- {s['label']}: {_short(c['name'], 110)} ({_denominator(c)}{', e.g. ' + addr if addr else ''})")
        if s["compared_with"] != day - dt.timedelta(days=1) and s["new"]:
            L.append(f"  (compared with the {s['compared_with'].isoformat()} report: yesterday's was not written)")
    if not any_new:
        L.append("- No finding class that was not in yesterday's report.")
    L += ["", f"STILL OPEN (QUEUE.md, {len(g['queue'])} line{'s' if len(g['queue']) != 1 else ''} not ticked, oldest first)"]
    if g.get("cleared"):
        L.append(f"- Ticked today, gone from two runs in a row or from the live page: {len(g['cleared'])}")
    if g["queue_err"]:
        L.append(f"- not read: {g['queue_err']}")
    elif not g["queue"]:
        L.append("- Nothing open.")
    elif len(g["queue"]) <= 8:
        for q in sorted(g["queue"], key=lambda q: -q["days"]):
            L.append(f"- {_days(q['days'])}, {q['review']}: {_short(q['title'], 100)}")
    else:
        groups: dict[tuple, list] = {}
        for q in g["queue"]:
            groups.setdefault((q["opened"], q["review"]), []).append(q)
        for (opened, review), qs in sorted(groups.items(), key=lambda kv: kv[0][0]):
            n = len(qs)
            L.append(f"- {_days((day - opened).days)}, {review}, {n} class{'es' if n != 1 else ''} (since {opened.isoformat()}): "
                     f"{_short(qs[0]['title'], 70)}" + (f" and {n - 1} more" if n > 1 else ""))
    L += ["", g["held"], "", "The full reports and QUEUE.md are in ~/137/moleculefinder/trust-reports on the Mac mini."]
    return L


def _days(n: int) -> str:
    return "opened today" if n <= 0 else f"open {n} day{'s' if n != 1 else ''}"


def render(g: dict, sender_note: str | None = None) -> tuple[str, str, str]:
    """(subject, plain text, html). No dash of either kind, no link, no image."""
    subject = subject_of(g)
    lines = body_lines(g) + ([sender_note] if sender_note else [])
    text = DASHES.sub("-", "\n".join(lines)) + "\n"
    subject = DASHES.sub("-", subject)
    return subject, text, to_html(DASHES.sub("-", "\n".join(lines)), subject)


HEADINGS = ("NEEDS A PERSON TODAY", "FIX BRANCH READY", "STEPS (", "NEW TODAY", "STILL OPEN (")


def to_html(text: str, title: str) -> str:
    head = ('<!doctype html><html><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)}</title></head>"
            '<body style="font-family:-apple-system,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.45;color:#1a2233;'
            'max-width:640px;margin:0;padding:12px">')
    out = [head]
    for ln in text.split("\n"):
        if not ln.strip():
            continue
        e = html.escape(ln)
        e = re.sub(r"(DID NOT RUN|STILL RUNNING|FAILED|NOT PUBLISHED|A PITCHED NUMBER MOVED|NOT SENT)", r"<b>\1</b>", e)
        if ln.startswith(HEADINGS):
            out.append(f'<p style="margin:16px 0 4px;font-weight:700">{e}</p>')
        elif ln.startswith("MoleculeFinder trust reviews"):
            out.append(f'<p style="margin:0 0 8px;font-size:17px;font-weight:700">{e}</p>')
        else:
            out.append(f'<p style="margin:2px 0;{"padding-left:14px;" if ln.startswith(" ") else ""}">{e}</p>')
    out.append("</body></html>")
    return "".join(out)


# ── sending ──────────────────────────────────────────────────────────────────────────────────────────────────────

def read_env(env_file: Path) -> dict:
    """Only the two names this step uses, read with python-dotenv (the file is never sourced in a shell)."""
    from dotenv import dotenv_values
    try:
        vals = dotenv_values(env_file)
    except OSError:
        return {}
    return {k: (vals.get(k) or "").strip().strip('"').strip("'") for k in (KEY_NAME, TO_NAME)}


def _scrub(text: str, secrets: list[str]) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "<key>")
    return text


def resend_send(key: str, sender: str, to: str, subject: str, text: str, body_html: str, timeout: int = 30) -> dict:
    """One POST to Resend. Returns {"ok": True, "id": ...} or {"ok": False, "status": N, "reason": words}. Never raises,
    never prints; the key goes only in the Authorization header and is scrubbed from anything returned."""
    body = json.dumps({"from": sender, "to": [to], "subject": subject, "text": text, "html": body_html}).encode()
    req = urllib.request.Request(RESEND, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "moleculefinder-trust-review/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"ok": True, "status": r.status, "id": (json.loads(r.read() or b"{}").get("id") or "")}
    except urllib.error.HTTPError as e:
        try:
            msg = (json.loads(e.read() or b"{}").get("message") or "")
        except ValueError:
            msg = ""
        return {"ok": False, "status": e.code, "reason": _scrub(f"Resend answered HTTP {e.code}" + (f": {_short(msg, 160)}" if msg else ""), [key])}
    except Exception as e:                                         # noqa: BLE001
        return {"ok": False, "status": None, "reason": _scrub(f"{type(e).__name__}: {_short(str(e), 120)}", [key])}


def send_email(g: dict, env: dict, send=resend_send) -> dict:
    """Try the senders in order, moving on only when Resend answers 403 (a domain it has not verified). One try each."""
    key, to = env.get(KEY_NAME, ""), env.get(TO_NAME, "")
    subject, text, body = render(g, None)
    if not key:
        return {"sent": False, "subject": subject, "text": text, "html": body,
                "reason": f"no {KEY_NAME} in .env (Garrett makes the key; scripts/set_resend_key_from_clipboard.py puts it there)"}
    if not to:
        return {"sent": False, "subject": subject, "text": text, "html": body, "reason": f"no {TO_NAME} in .env"}
    refused = []
    for i, sender in enumerate(SENDERS):
        note = (f"Sent from {sender.split('<')[1].rstrip('>')}: {SENDERS[0].split('<')[1].split('@')[1].rstrip('>')} is not verified "
                f"at Resend yet, so this goes from the network's verified sender.") if i else None
        subject, text, body = render(g, note)
        r = send(key, sender, to, subject, text, body)
        r = {**r, "reason": _scrub(r.get("reason", ""), [key])} if "reason" in r else r
        if r["ok"]:
            return {"sent": True, "sender": sender, "id": r.get("id", ""), "refused_first": refused, "subject": subject,
                    "text": text, "html": body}
        refused.append(f"{sender.split('<')[1].rstrip('>')}: {r['reason']}")
        if r.get("status") != 403:
            break
    return {"sent": False, "reason": "; ".join(refused), "subject": subject, "text": text, "html": body}


def write_heartbeat(out: Path, state: str, verdict: str, report: Path | None, reason: str | None = None) -> None:
    hb = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "state": state, "verdict": verdict, "exit": 0}
    if report:
        hb["report"] = str(report)
    if reason:
        hb["reason"] = reason
    (out / f"{NAME}-last-run.json").write_text(json.dumps(hb, indent=2) + "\n")


def follow_up(out: Path, state_dir: Path, day: dt.date, waiting: list[str], env: dict, sender: str, send=resend_send,
              sleep=time.sleep, max_wait: int = FOLLOW_UP_MAX_S, poll: int = FOLLOW_UP_POLL_S) -> dict:
    """After the main email, when reviews were still running: wait (cheaply, up to ``max_wait``) for each to end, and send
    ONE short second email only if one of them found a class the last earlier report did not have."""
    waited = 0
    pending = list(waiting)
    while pending and waited <= max_wait:
        pending = [n for n in pending if pid_alive(state_dir / f"trust-{n}.lock" / "pid")]
        if not pending:
            break
        sleep(poll)
        waited += poll
    if pending:
        return {"sent": False, "reason": f"still running after {max_wait // 60} min: {', '.join(pending)}; no second email"}
    lines, found = [], 0
    for name, label, _ in REVIEWS:
        if name not in waiting:
            continue
        data = _read_json(out / f"{name}-{day.isoformat()}.json")
        hb = _read_json(out / f"{name}-last-run.json")
        if not isinstance(data, dict) or _iso_day((hb or {}).get("time")) != day:
            lines.append(f"- {label}: ended without a report today ({_short((hb or {}).get('reason') or (hb or {}).get('verdict') or 'no reason recorded', 120)})")
            found += 1
            continue
        new, _ = new_classes(out, name, day, data)
        for c in new:
            found += 1
            addr = _address(c)
            lines.append(f"- {label}: {_short(c['name'], 110)} ({_denominator(c)}{', e.g. ' + addr if addr else ''})")
    if not found:
        return {"sent": False, "reason": "the reviews that were still running found nothing new; no second email"}
    key, to = env.get(KEY_NAME, ""), env.get(TO_NAME, "")
    subject = DASHES.sub("-", f"MoleculeFinder reviews {day.isoformat()}: {found} new after the first email")
    text = DASHES.sub("-", "\n".join(["These reviews were still running when this morning's email went. Now they have ended, and found:", ""]
                                     + lines + ["", "Everything else is in this morning's email."])) + "\n"
    r = send(key, sender, to, subject, text, to_html(text, subject))
    return {"sent": r["ok"], "reason": r.get("reason", ""), "id": r.get("id", ""), "found": found}


# ── the step ─────────────────────────────────────────────────────────────────────────────────────────────────────

def run(out: Path = DEFAULT_OUT, env_file: Path | None = None, state_dir: Path = DEFAULT_STATE, log_dir: Path = DEFAULT_LOGS,
        day: dt.date | None = None, smoke=None, send=resend_send, dry_run: bool = False, sleep=time.sleep,
        follow_max_wait: int = FOLLOW_UP_MAX_S, git=None, queue_get=None) -> dict:
    """Build the email from today's reports and send it (or, with ``dry_run``, only build it). Never raises for a mail
    problem: NOT SENT is the answer, and the exit is 0."""
    day = day or dt.datetime.now(ET).date()
    out.mkdir(parents=True, exist_ok=True)
    g = gather(out, state_dir, log_dir, day, smoke, git=git, queue_get=queue_get, dry_run=dry_run)
    prev = _read_json(out / f"{NAME}-last-run.json")
    if isinstance(prev, dict) and str(prev.get("state", "")).lower() == "not sent" and _iso_day(prev.get("time")) != day:
        g["previous_mail_not_sent"] = f"The last morning email was NOT SENT ({_short(prev.get('verdict', ''), 120)}). Check the mail key."
    if dry_run:
        subject, text, body = render(g, None)
        return {"sent": False, "dry_run": True, "subject": subject, "text": text, "html": body, "g": g}
    env = read_env(env_file or ROOT / ".env")
    res = send_email(g, env, send)
    txt = out / f"{NAME}-{day.isoformat()}.txt"
    txt.write_text(f"Subject: {res['subject']}\n\n{res['text']}")
    if res["sent"]:
        write_heartbeat(out, "sent", f"SENT from {res['sender']} (Resend id {res['id']}): {res['subject']}", txt)
        waiting = [s["key"] for s in g["steps"] if s["state"] == "still running"]
        res["follow_up"] = follow_up(out, state_dir, day, waiting, env, res["sender"], send, sleep, follow_max_wait) if waiting else None
        if res["follow_up"]:
            write_heartbeat(out, "sent", f"SENT from {res['sender']} (Resend id {res['id']}): {res['subject']}; second email: "
                                         f"{'sent' if res['follow_up']['sent'] else res['follow_up']['reason']}", txt)
    else:
        write_heartbeat(out, "not sent", f"NOT SENT: {res['reason']}", txt, reason=res["reason"])
    res["g"] = g
    return res


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mfetl review mail", description=__doc__.split("\n\n")[0])
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="the reports folder (default: ../trust-reports)")
    p.add_argument("--date", type=dt.date.fromisoformat, default=None, help="the email's date (default: today, Eastern)")
    p.add_argument("--env-file", type=Path, default=None, help="where RESEND_API_KEY and TRUST_REVIEW_MAIL_TO are (default: this repo's .env)")
    p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE, help="the Mac jobs' locks and the weekly state files")
    p.add_argument("--log-dir", type=Path, default=DEFAULT_LOGS, help="the weekly run's summary files")
    p.add_argument("--dry-run", action="store_true", help="build the email and print it; send nothing, write nothing")
    a = p.parse_args(argv)
    try:
        res = run(out=a.out, env_file=a.env_file, state_dir=a.state_dir, log_dir=a.log_dir, day=a.date, dry_run=a.dry_run)
    except Exception as e:                                          # noqa: BLE001 (never block anything: say, and exit 0)
        why = f"{type(e).__name__}: {_short(str(e), 200)}"
        try:
            a.out.mkdir(parents=True, exist_ok=True)
            write_heartbeat(a.out, "not sent", f"NOT SENT: the email could not be built ({why})", None, reason=why)
        except OSError:
            pass
        print(f"review mail: NOT SENT: {why}", file=sys.stderr)
        return 0
    if res.get("dry_run"):
        print(f"Subject: {res['subject']}\n\n{res['text']}")
        return 0
    if res["sent"]:
        print(f"SENT from {res['sender']}: {res['subject']}")
        fu = res.get("follow_up")
        if fu:
            print("second email: " + ("sent" if fu["sent"] else fu["reason"]))
    else:
        print(f"NOT SENT: {res['reason']}")
        print(f"the email is saved: {a.out / ('mail-' + (a.date or dt.datetime.now(ET).date()).isoformat() + '.txt')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
