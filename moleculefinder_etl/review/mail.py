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
from . import queue_clear, refresh_wait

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


# ── said once, then counted (TRUST-11A A4) ────────────────────────────────────────────────────────────────────────
#: Every class the email has said, with the day it was first and last seen. A class is "new today" only the first time:
#: the source check's daily sample is drawn by date, so a class it finds on some pages flickers in and out of the
#: reports ("an approval's basis / ... no basis" for secobarbital, said new on 2026-12-05 and on earlier days). An
#: entry not seen for FORGET_DAYS is forgotten, so a class that truly comes back is said again.
SEEN_FILE = "mail-seen.json"
FORGET_DAYS = 14


def load_seen(out: Path, day: dt.date) -> dict:
    """The ledger; with none yet, it starts from every class in the reports of the last FORGET_DAYS days (so the first
    day of the ledger does not call every open class new)."""
    led = _read_json(out / SEEN_FILE)
    if isinstance(led, dict):
        led.setdefault("classes", {})
        led.setdefault("labels", {})
        return led
    led = {"classes": {}, "labels": {}}
    for name, _, _ in REVIEWS:
        for f in out.glob(f"{name}-*.json"):
            m = re.fullmatch(rf"{name}-({DAY_RE})\.json", f.name)
            if not m or not (0 < (day - dt.date.fromisoformat(m.group(1))).days <= FORGET_DAYS):
                continue
            for k in _classes(_read_json(f) or {}):
                e = led["classes"].setdefault(f"{name}|{k}", {"first": m.group(1), "last": m.group(1)})
                e["first"], e["last"] = min(e["first"], m.group(1)), max(e["last"], m.group(1))
    return led


def update_seen(led: dict, g: dict) -> dict:
    """Today's classes and labels into the ledger; entries unseen for FORGET_DAYS dropped. Written by ``run``."""
    day = g["day"].isoformat()
    for s in g["steps"]:
        if s["kind"] == "review" and s["state"] == "ran":
            for k in _classes(s["data"]):
                e = led["classes"].setdefault(f"{s['key']}|{k}", {"first": day})
                e["last"] = day
    for lab in (g.get("weekly") or {}).get("ending_items") or []:
        e = led["labels"].setdefault(lab, {"first": day})
        e["last"] = day
    for part in ("classes", "labels"):
        led[part] = {k: v for k, v in led[part].items()
                     if (g["day"] - dt.date.fromisoformat(v.get("last", v["first"]))).days <= FORGET_DAYS}
    return led


def _hold_for(name: str, key: str, day: dt.date, holds: list[dict] | None):
    if not holds:
        return None
    from . import fix
    return fix.hold_for({"review": name, "key": key, "title": key}, holds, day)


def new_classes(out: Path, name: str, day: dt.date, data: dict, seen: dict | None = None,
                holds: list[dict] | None = None) -> tuple[list[dict], dt.date | None]:
    """Classes in today's report that are new: never said before (the ledger ``seen``; without one, not in the last
    earlier report) and not held (a held class is never new: /in/thiols, 2026-12-02). The date compared with (None:
    no earlier report and no ledger entry for this review)."""
    prev = previous_report(out, name, day)
    if seen is not None:
        said = {k.split("|", 1)[1] for k in seen.get("classes", {}) if k.startswith(name + "|")}
        if prev is None and not said:
            return [], None
        compared = prev[0] if prev else day
    else:
        if prev is None:
            return [], None
        said, compared = set(_classes(prev[1])), prev[0]
    return [{"name": k, **v} for k, v in _classes(data).items()
            if k not in said and not _hold_for(name, k, day, holds) and not refresh_wait.is_waiting(v)], compared


def smoke_runs(run=None, limit: int = 20) -> list[dict]:
    """The web repo's latest ``smoke`` runs for PRODUCTION, newest first (read only, through ``gh``). A run GitHub lists
    as "skipped" is a PREVIEW deploy's (the weekly data PR's branch, 2026-11-30 08:26): the workflow's own filter skipped
    it. So is any run of a branch other than ``main``, whatever its conclusion: on 2026-12-07 a preview of the data PR's
    commit 219f88c (a build that failed and never went live) gave a run that failed to START (``startup_failure``, no
    job), which the "skipped" test let through, so the email said "smoke FAILED" and the chemistry read and the checker
    took 219f88c as the live commit. Production is built from ``main`` alone. Raises when they cannot be read."""
    cmd = ["gh", "run", "list", "--repo", WEB_REPO, "--workflow", "smoke.yml", "--limit", str(limit), "--json",
           "conclusion,status,headSha,createdAt,databaseId,event,headBranch"]
    runs = json.loads((run or _gh)(cmd))
    return [r for r in runs if r.get("conclusion") != "skipped" and r.get("headBranch") in (None, "main")]


def smoke_line(run=None) -> dict:
    """The latest production ``smoke`` run. ``run(cmd)`` returns stdout (a test's fake)."""
    try:
        r = smoke_runs(run)[0]
    except Exception as e:                                         # noqa: BLE001 (say why it could not be read)
        return {"state": "unread", "reason": _short(f"{type(e).__name__}: {e}", 140)}
    when = dt.datetime.fromisoformat(r["createdAt"]).astimezone(ET).strftime("%Y-%m-%d %H:%M")
    sha = (r.get("headSha") or "")[:7]
    if r.get("status") != "completed":
        return {"state": "running", "text": f"still running: commit {sha}, started {when} ET (run {r.get('databaseId')})"}
    if r.get("conclusion") == "startup_failure":         # no job ran: it checked nothing, so it neither passed nor failed
        return {"state": "not started", "run": r.get("databaseId"),
                "text": (f"DID NOT START (startup_failure): commit {sha}, {when} ET (run {r.get('databaseId')}); the live "
                         "commit stays the last production deploy whose smoke passed")}
    ok = r.get("conclusion") == "success"
    return {"state": "pass" if ok else "fail",
            "text": f"{'PASS' if ok else 'FAILED (' + str(r.get('conclusion')) + ')'}: commit {sha}, {when} ET (run {r.get('databaseId')})"}


class LiveUnknown(RuntimeError):
    """Which commit is live cannot be told: an agent review must not read pages it cannot date (TRUST-11A D1)."""


def live_deploy(run=None) -> dict:
    """The commit readers are served now, and since when: the newest production deploy whose smoke PASSED, its commit
    and the smoke's start time (the smoke starts when Vercel reports the production deploy live, so any page read at or
    after ``since`` is that commit's page). A smoke that failed, was cancelled or never started proves nothing live
    (2026-12-07: a preview's run that never started made 219f88c "live"). Raises ``LiveUnknown`` when it cannot be
    told."""
    try:
        runs = smoke_runs(run)
    except Exception as e:
        raise LiveUnknown(f"the deploy smoke's runs could not be read ({_short(f'{type(e).__name__}: {e}', 120)})") from e
    deployed = [r for r in runs if r.get("event") in (None, "deployment_status") and r.get("headSha") and r.get("createdAt")
                and r.get("conclusion") == "success"]
    if not deployed:
        raise LiveUnknown("no production deploy whose smoke passed is among the deploy smoke's latest runs")
    r = deployed[0]
    return {"sha": r["headSha"], "since": dt.datetime.fromisoformat(r["createdAt"]),
            "run": r.get("databaseId"), "smoke": r.get("conclusion") or r.get("status")}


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


def labels_once(line: str, said: set[str]) -> tuple[str, list[str]]:
    """The Labels ending line with the labels said on an earlier Monday counted, not repeated (TRUST-11A A4).
    Returns (the line, every label on it as "<slug> <date>")."""
    m = re.match(r"Labels ending \((\d+)\): (.*?)(?: and (\d+) more)?$", line)
    if not m:
        return line, []
    items = [x.strip() for x in m.group(2).split(", ") if x.strip()]
    fresh = [x for x in items if x not in said]
    before = len(items) - len(fresh)
    if not fresh:
        return f"Labels ending ({m.group(1)}): none new (all said before)", items
    return (f"Labels ending ({m.group(1)}): new: {', '.join(fresh)}" + (f"; {before} said before" if before else "")
            + (f"; and {m.group(3)} more" if m.group(3) else "")), items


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
MF = Path.home() / "137" / "moleculefinder"
UNPUSHED_STALE = dt.timedelta(days=1)
#: Files a records-only commit touches (it rides the next push: an action for nobody, TRUST-11A A3).
RECORD_FILES = ("HISTORY.md", "CLAUDE.md")


def repo_paths() -> tuple[tuple[str, Path], ...]:
    """The REAL repositories on the Mac, whatever checkout this code runs from. Until TRUST-11A this was the code's own
    folder and its sibling, so the Mac job compared its own clone of origin/main (always "1 commit from 2026-11-27"
    wrong, and the web line "could not be compared ... cannot change to ...", 2026-12-01 to 12-06)."""
    return (("ETL", MF / "moleculefinder-etl"), ("web", MF / "moleculefinder-web"))


#: GitHub's credentials from ``gh``, as the weekly job reads them (scripts/mac/weekly-refresh.sh): the web repository is
#: private, and the trust wrapper blanks git's credential helper (its other fetches are of the public ETL), so before
#: 2026-12-08 the web line said "could not read Username for 'https://github.com'". No keychain, never a prompt.
GH_BIN = "/opt/homebrew/bin/gh"
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1", "GIT_CONFIG_COUNT": "2",
           "GIT_CONFIG_KEY_0": "credential.helper", "GIT_CONFIG_VALUE_0": "",
           "GIT_CONFIG_KEY_1": "credential.helper", "GIT_CONFIG_VALUE_1": f"!{GH_BIN} auth git-credential"}


def _git(path: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=90, check=False,
                       env={**os.environ, **GIT_ENV})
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
    try:
        files = sorted({f for f in git(path, "diff", "--name-only", "origin/main...main").split() if f})
    except Exception:                                              # noqa: BLE001 (unknown files: treated as code)
        files = ["(could not be listed)"]
    records = bool(files) and all(Path(f).name in RECORD_FILES for f in files)
    code_stale = False
    if not records:                                                # the oldest commit that touches code, not records
        try:
            excl = [f":(exclude,glob)**/{n}" for n in RECORD_FILES]
            cs = [x for x in git(path, "log", "--format=%cI", "origin/main..main", "--", ".", *excl).split() if x]
            code_stale = bool(cs) and now - min(dt.datetime.fromisoformat(x) for x in cs) > UNPUSHED_STALE
        except Exception:                                          # noqa: BLE001 (unknown: as old as the oldest)
            code_stale = now - oldest > UNPUSHED_STALE
    return {"label": label, "state": "ahead", "n": ahead, "oldest": when, "stale": now - oldest > UNPUSHED_STALE,
            "records_only": records, "code_stale": code_stale, "files": files,
            "text": f"{label} main on the Mac: {ahead} commit{'s' if ahead != 1 else ''} not on GitHub, oldest from {when}"
                    + (" (records only: they ride the next push)" if records else "")}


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
           dry_run: bool = False, holds: list[dict] | None = None, issues=None, now: dt.datetime | None = None) -> dict:
    """Everything the email says, as data (no wording yet). ``holds`` and ``issues`` are a test's fakes."""
    if holds is None:
        try:
            from . import fix
            holds = fix.load_holds()
        except Exception:                                          # noqa: BLE001 (no holds read: nothing filtered)
            holds = []
    seen = load_seen(out, day)
    steps = []
    smoke_r = smoke_line(smoke)
    steps.append({"key": "smoke", "label": "deploy smoke", "kind": "smoke", **smoke_r})
    weekly = None
    if day.weekday() == 0:
        weekly = weekly_line(state_dir, log_dir, day)
        if weekly.get("ending"):
            weekly["ending"], weekly["ending_items"] = labels_once(weekly["ending"], set(seen.get("labels", {})))
        steps.append({"key": "weekly", "label": "weekly refresh", "kind": "weekly", **weekly})
    for name, label, at in REVIEWS:
        s = step_state(out, state_dir, name, day)
        s.update({"key": name, "label": label, "kind": "review", "scheduled": at})
        if s["state"] == "ran":
            data = s["data"]
            s["new"], s["compared_with"] = new_classes(out, name, day, data, seen, holds)
            s["classes_n"] = len(_classes(data))
            s["waiting"] = refresh_wait.waiting_keys(data)
            s["held_n"] = sum(1 for k in _classes(data) if _hold_for(name, k, day, holds))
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
    steps.append({"key": "checker", "label": "chemistry checker", "kind": "checker", **checker_line(out, day)})
    steps.append({"key": "fix", "label": "fix agent", "kind": "fix", **fix_line(out, day)})
    try:
        qtext, cleared = queue_clear.clear(out, day, get=queue_get, write=not dry_run)
    except Exception as e:                                         # noqa: BLE001 (clearing never blocks the email)
        qtext, cleared = None, [f"not cleared ({type(e).__name__}: {_short(str(e), 100)})"]
    queue, queue_err = queue_items(out, day, qtext)
    now = now or dt.datetime.now(ET)
    repos = [repo_level(label, path, now, git) for label, path in repo_paths()]
    g = {"day": day, "now": now, "steps": steps, "smoke": smoke_r, "weekly": weekly, "queue": queue, "queue_err": queue_err,
         "held": held_count(out.parent), "cleared": cleared, "repos": repos, "names": names_status(out),
         "fix_branch": fix_branch(out, day), "seen": seen, "holds": holds}
    try:
        from . import cowork
        g["cowork_items"] = cowork.collect(out, day, now, state_dir, holds, issues, repos, g["names"], skip=("mail",),
                                           smoke=smoke_r)
        g["cowork_shown"], carried = cowork.split(g["cowork_items"], _read_json(out / cowork.STATE) or {}, day)
        g["cowork_carried"] = len(carried)
    except Exception as e:                                         # noqa: BLE001 (the email still goes)
        g["cowork_items"], g["cowork_shown"], g["cowork_carried"] = [], [], 0
        g["cowork_error"] = f"{type(e).__name__}: {_short(str(e), 120)}"
    return g


def checker_line(out: Path, day: dt.date) -> dict:
    """The chemistry checker (TRUST-11A C), on the morning after a run: what it ruled. Nothing to check is one short line."""
    hb = _read_json(out / "checker-last-run.json")
    hb_day = _iso_day(hb.get("time")) if isinstance(hb, dict) else None
    if hb_day is None:
        return {"state": "ran", "text": "checker  no run recorded yet"}
    when = "today" if hb_day == day else WEEKDAYS[hb_day.weekday()]
    if hb.get("state") in ("ran", "nothing to check"):
        return {"state": "ran", "text": f"checker  {when}: {_short(_verdict(hb.get('verdict') or ''), 200)}"}
    return {"state": "did not run", "text": f"checker  {when}: DID NOT RUN: {_short(hb.get('reason') or hb.get('verdict'), 200)}"}


# ── whose move it is (TRUST-11A A) ───────────────────────────────────────────────────────────────────────────────────
#: A failure only Garrett's own hands can clear, by what its reason says, and the exact thing he types or does.
HANDS = (
    ("the mail key", re.compile(r"RESEND_API_KEY|Resend answered HTTP 401|restricted_api_key|API key is invalid|mail key", re.IGNORECASE),
     ("In Resend, API Keys, Create API Key, \"MoleculeFinder reviews\", Sending access, Copy. Then type in Terminal: "
      "/Users/garrettpoe/137/moleculefinder/moleculefinder-etl/.venv/bin/python3 "
      "/Users/garrettpoe/137/moleculefinder/moleculefinder-etl/scripts/set_resend_key_from_clipboard.py")),
    ("the GitHub login", re.compile(r"gh: not logged in|gh auth login|Bad credentials|HTTP 401|not logged into any GitHub", re.IGNORECASE),
     "In Terminal type: /opt/homebrew/bin/gh auth login and sign in as Trommsdorff."),
    ("the Claude login", re.compile(r"could not log in|not logged in|please run /login|authentication_error|OAuth token|invalid x-api-key", re.IGNORECASE),
     "In Terminal type: /Users/garrettpoe/.local/bin/claude and then /login, and sign in as before."),
    ("the VPN", re.compile(r"\bVPN\b"), "Turn the VPN off on the Mac mini."),
    ("a macOS permission", re.compile(r"Operation not permitted|Full Disk Access|not authorized to send Apple events", re.IGNORECASE),
     "Open System Settings, Privacy & Security, and allow what the reason names; Cowork will say which if unsure."),
)


def hands(reason: str) -> tuple[str, str] | None:
    for what, rx, line in HANDS:
        if rx.search(reason or ""):
            return what, line
    return None


def _reasons(g: dict) -> list[tuple[str, str]]:
    """(the step, its reason) for every step that failed or could not be read."""
    out = []
    for s in g["steps"]:
        if s["kind"] == "review" and s["state"] == "did not run":
            out.append((f"the {s['label']} review", s.get("reason", "")))
        elif s["kind"] in ("chemistry", "checker", "fix") and s["state"] == "did not run":
            out.append((f"the {s['label']}", s.get("text", "")))
        elif s["kind"] == "smoke" and s["state"] == "unread":
            out.append(("the deploy smoke's reading", s.get("reason", "")))
        elif s["kind"] == "weekly" and s["state"] in ("failed", "did not run"):
            out.append(("the weekly refresh", s.get("text", "")))
    if g.get("previous_mail_not_sent"):
        out.append(("yesterday's email", g["previous_mail_not_sent"]))
    return out


def for_garrett(g: dict) -> list[dict]:
    """What GARRETT himself must do today, each with the exact line. Only two kinds earn it: a fix branch waiting for his
    paste, and a job that needs his hands (a login, a key, the VPN, a permission). Everything else is Cowork's or
    nobody's (``for_cowork``; a records-only commit rides the next push and is said under ON THE MAC only)."""
    acts = []
    fb = g.get("fix_branch")
    if fb:
        n = len(fb["fixes"])
        acts.append({"short": f"publish the fix branch ({n} fix{'es' if n != 1 else ''})",
                     "text": f"A fix branch is ready: {n} fix{'es' if n != 1 else ''}, waiting since {fb['date']}. Paste into "
                             f"Claude Code: Read {fb['accept']} and follow it exactly."})
    done = set()
    for step, why in _reasons(g):
        h = hands(why)
        if h and h[0] not in done:
            done.add(h[0])
            acts.append({"short": f"{h[0]} needs you", "text": f"{step[0].upper() + step[1:]} needs {h[0]} ({_short(why, 120)}). {h[1]}"})
    return acts


def for_cowork(g: dict) -> list[str]:
    """The items COWORK-TODAY.md shows today (new or changed), one line each; the unchanged ones are counted."""
    return [x["what"] for x in g.get("cowork_shown") or []]


def worst_state(g: dict) -> tuple[int, str]:
    """(rank, words): the state of the reviews at a glance; the worst wins."""
    n_not_run = sum(1 for s in g["steps"] if s["kind"] in ("review", "chemistry") and s["state"] == "did not run")
    pitched = any(s.get("moved") or s.get("moved_class") for s in g["steps"] if s["kind"] == "review")
    if pitched:
        return RANK_PITCHED, "A PITCHED NUMBER MOVED"
    if g["smoke"]["state"] == "fail":
        return RANK_FAILED, "the deploy smoke FAILED"
    if g["weekly"] and g["weekly"]["state"] in ("failed", "did not run"):
        return RANK_FAILED, "the weekly refresh DID NOT PUBLISH"
    if any(s.get("alarms") for s in g["steps"]):
        return RANK_GONE_SOURCE, "A SOURCE IS GONE"
    if n_not_run:
        return RANK_NOT_RUN, f"{n_not_run} review{'s' if n_not_run != 1 else ''} DID NOT RUN"
    if g["smoke"]["state"] == "unread":
        return RANK_SMOKE_UNREAD, "the deploy smoke COULD NOT BE READ"
    new = sum(len(s.get("new", [])) for s in g["steps"])
    if new:
        return RANK_NEW, f"{new} new finding class{'es' if new != 1 else ''}"
    return RANK_CLEAR, "all clear"


def subject_of(g: dict) -> str:
    """Two shapes only (TRUST-11A A1): ``ACTION <date>: <what Garrett must do>`` when he must act today, else
    ``reviews <date>: no action for you (<one clause>)``."""
    day = g["day"].isoformat()
    acts = for_garrett(g)
    if acts:
        more = f" and {len(acts) - 1} more" if len(acts) > 1 else ""
        return f"MoleculeFinder ACTION {day}: {acts[0]['short']}{more}"
    _, words = worst_state(g)
    n = len(for_cowork(g))
    if n:
        words = (words if words != "all clear" else "nothing new") + f"; {n} item{'s' if n != 1 else ''} for Cowork"
    running = [s["label"] for s in g["steps"] if s["state"] == "still running"]
    if running:
        words += f"; {len(running)} still running"
    return f"MoleculeFinder reviews {day}: no action for you ({words})"


def _step_line(s: dict) -> str:
    when = s.get("time") or s.get("scheduled") or ""
    lead = f"{when:>5}  " if when else "       "
    if s["kind"] == "smoke":
        return "smoke    " + ("could not be read: " + s["reason"] if s["state"] == "unread" else s["text"])
    if s["kind"] == "weekly":
        return "weekly   " + s["text"]
    if s["kind"] == "chemistry":
        return "chem     " + s["text"]
    if s["kind"] in ("fix", "checker"):
        return ("fix      " if s["kind"] == "fix" else "") + s["text"]
    label = f"{s['label']:<12}"
    if s["state"] == "ran":
        extra = ""
        if s["key"] == "findings":
            extra = ". " + s["pitched"]
        return f"{lead}{label}ran: {s['verdict']}{extra}"
    if s["state"] == "still running":
        return f"{lead}{label}STILL RUNNING at send time (a short second email follows if it finds something new)"
    return f"{lead}{label}DID NOT RUN: {s['reason']}"


def waiting_line(steps: list[dict]) -> str | None:
    """ONE line for every class waiting on the weekly refresh (review/refresh_wait.py), never one each, never new."""
    by: dict[str, int] = {}
    for s in steps:
        if s.get("kind") == "review" and s.get("state") == "ran":
            for _ in s.get("waiting") or []:
                by[s["label"]] = by.get(s["label"], 0) + 1
    n = sum(by.values())
    if not n:
        return None
    return (f"- {refresh_wait.WORDS}: {n} class{'es' if n != 1 else ''} ({', '.join(f'{k} {v}' for k, v in by.items())}) "
            "compare the live site with main's newer data; not new, not for the fix agent; they clear when the refresh "
            "publishes.")


def body_lines(g: dict) -> list[str]:
    """The email's lines, in order. Hard wrapping is left to the reader's mail client (a phone wraps its own)."""
    day = g["day"]
    L: list[str] = [f"MoleculeFinder trust reviews, {day.isoformat()}", "", "FOR GARRETT"]
    acts = for_garrett(g)
    L += [f"{i}. {a['text']}" for i, a in enumerate(acts, 1)] or ["Nothing."]
    L += ["", "FOR COWORK"]
    cw = for_cowork(g)
    if g.get("cowork_error"):
        L.append(f"- the list could not be made ({g['cowork_error']})")
    L += [f"- {_short(w, 160)}" for w in cw]
    L.append(f"{'Nothing new' if not cw else 'In COWORK-TODAY.md'}; {g.get('cowork_carried', 0)} still open from earlier days.")
    fb = g.get("fix_branch")
    if fb:
        n = len(fb["fixes"])
        L += ["", f"FIX BRANCH READY: {n} fix{'es' if n != 1 else ''} (since {fb['date']})"]
        L += [f"- {_short(f.get('title'), 110)}" for f in fb["fixes"]]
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
    wl = waiting_line(g["steps"])
    if wl:
        L.append(wl)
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
    if not any_new:
        L.append("- No finding class said for the first time today (held ones and ones said before are never new).")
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


HEADINGS = ("FOR GARRETT", "FOR COWORK", "FIX BRANCH READY", "STEPS (", "ON THE MAC", "NEW TODAY", "STILL OPEN (")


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
        try:
            from . import fix
            holds = fix.load_holds()
        except Exception:                                          # noqa: BLE001
            holds = []
        new, _ = new_classes(out, name, day, data, load_seen(out, day), holds)
        for c in new:
            found += 1
            addr = _address(c)
            lines.append(f"- {label}: {_short(c['name'], 110)} ({_denominator(c)}{', e.g. ' + addr if addr else ''})")
    if not found:
        return {"sent": False, "reason": "the reviews that were still running found nothing new; no second email"}
    key, to = env.get(KEY_NAME, ""), env.get(TO_NAME, "")
    subject = DASHES.sub("-", f"MoleculeFinder reviews {day.isoformat()}: no action for you ({found} new after the first email)")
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
        g["previous_mail_not_sent"] = f"The last morning email was NOT SENT ({_short(prev.get('verdict', ''), 120)})."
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
    _after(out, g, state_dir)
    res["g"] = g
    return res


def _after(out: Path, g: dict, state_dir: Path) -> None:
    """Once the email has gone (or not): today's classes into the said-once ledger, and COWORK-TODAY.md written with
    the email's own state known. Neither may stop the step."""
    try:
        (out / SEEN_FILE).write_text(json.dumps(update_seen(g["seen"], g), indent=1, ensure_ascii=False) + "\n")
    except Exception as e:                                         # noqa: BLE001
        print(f"review mail: the said-once ledger was not written ({type(e).__name__}: {e})", file=sys.stderr)
    from . import cowork
    r = cowork.refresh(out, "the morning email", g["day"], dt.datetime.now(ET), state_dir=state_dir, holds=g.get("holds"),
                       repos=g.get("repos"), names=g.get("names"), smoke=g.get("smoke"))
    if r.get("error"):
        print(f"review mail: COWORK-TODAY.md was not written ({r['error']})", file=sys.stderr)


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
