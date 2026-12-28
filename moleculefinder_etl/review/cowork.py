"""The one file Cowork reads: ``trust-reports/COWORK-TODAY.md`` (TRUST-11A, brief ../TRUST-11A-AUTOMATION-PROMPT.md B).

Garrett's inbox filled with review emails and Cowork read every report by hand every day. Now the Mac reads and checks,
and Cowork is woken only by this file, which says ``STATUS: NOTHING`` on a clear day. It is written by the morning email
(``mail.py``) and rewritten by every later step that can change it (the chemistry checker, ``checker.py``; the fix gate,
``fix.py``). Each writer recomputes the whole file from the reports folder with ``collect`` (so the three always agree)
and calls ``write``.

THE FORMAT (Cowork's daily task parses it; a test holds every line):

    STATUS: NOTHING                         or   STATUS: <n> items
    Still open from earlier days, unchanged: <m>
    Written 2026-12-08 12:31 Eastern by the fix gate.
    (then one block per item, nothing else:)
    1. <what, one line>
       Report: <the file in trust-reports/ to open>
       Cowork rules: <what Cowork is asked to rule>

An ITEM exists only for (``collect``):
- a review, the email, the chemistry read, the checker or the fix agent that did not run or failed (with the reason);
- a chemistry finding the checker did not approve (both views), and the week's CHECK and UNCLEAR findings (one item);
- a machine finding class the fix agent may not fix (a drawing) that no hold covers, so nothing would ever act on it;
  and the two alarm classes (a pitched number moved, a source gone), which a standing hold keeps from the agent
  precisely because Cowork must look the same day;
- a hold in ``fix_holds.yaml`` that ends within ``HOLD_WARN_DAYS`` days, or has ended, with queue lines still under it;
- a fix branch discarded, or waiting for Garrett more than ``BRANCH_WAIT_DAYS`` days; a line the fix agent took and
  could not fix without a ruling (the agent "failed" on it);
- an alarm issue open on GitHub (a "FAILED" issue opened by github-actions);
- code (not records) on the Mac's main not on GitHub for over a day; names the chemistry read judged, waiting for
  Cowork's check (both were "needs a person" lines in the email; they have no other reader);
- (AUTOMATION-1, ``brief_items``) ``briefs/STOP`` present; a brief the runner finished as DEPLOYED, HELD, BLOCKED or
  REVERTED in the last ``BRIEF_DAYS`` days (a DEPLOYED one so Cowork knows the next may go in); a brief waiting in the
  inbox over ``BRIEF_WAIT_DAYS`` days; the runner not able to run or start (a Claude Code session still working at
  22:00 is named with its pid and folder: brief PASTED-1 line 7, 2026-12-20).
NOT items: a held finding, a finding the fix agent will take, a records-only commit, and anything already listed on an
earlier day and unchanged (``STATE``: an item's key and a fingerprint of its words; unchanged ones are counted on line 2).
The last ``KEEP_DAYS`` days are kept as ``COWORK-<date>.md``.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
FILE = "COWORK-TODAY.md"
STATE = "cowork-state.json"
KEEP_DAYS = 14
HOLD_WARN_DAYS = 3
BRANCH_WAIT_DAYS = 3
BRIEF_DAYS = 2                         # a finished brief's report is an item for this many days (once: then carried)
BRIEF_WAIT_DAYS = 2
REPOS_GH = ("Trommsdorff/moleculefinder-etl", "Trommsdorff/moleculefinder-web")
GH = "/opt/homebrew/bin/gh"

#: The daily machine reviews, with the time each must have ended by (Eastern): judged only after that time.
REVIEW_DUE = {"drawings": dt.time(7, 0), "facts": dt.time(7, 45), "findings": dt.time(7, 25), "walk": dt.time(7, 35),
              "sources": dt.time(8, 45)}
REVIEW_DUE_TUESDAY = {"facts": dt.time(8, 0), "walk": dt.time(10, 0), "sources": dt.time(9, 0)}
MAIL_DUE, MAIL_DUE_TUESDAY = dt.time(9, 15), dt.time(10, 20)
CHEMISTRY_DUE = dt.time(12, 15)        # Tuesdays: the 10:30 read, its waits and its 45 minutes, ended
FIX_DUE = dt.time(13, 0)               # the 12:30 gate has run
ALARM_CLASSES = ("a pitched number moved", "a live page rests on a label that has ended or gone",
                 "no current authorisation anywhere")
CHECKER_MARK = re.compile(r"<!-- checker (\d{4}-\d\d-\d\d): (AGREE|DISAGREE|UNSURE|NOT CHECKED)\b(.*?) -->")
APPROVED = re.compile(r"\bAPPROVED by (?:Cowork|checker) (\d{4}-\d\d-\d\d)\b")


def _read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def _short(text, n: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n - 3].rstrip() + "..."


def _day(iso) -> dt.date | None:
    try:
        return dt.datetime.fromisoformat(str(iso)).astimezone(ET).date()
    except (TypeError, ValueError):
        return None


def item(key: str, what: str, report: str, ask: str) -> dict:
    """One item. ``key`` is stable from day to day; the fingerprint is over the words, so a changed item is shown again."""
    sig = hashlib.sha256(f"{what}|{report}|{ask}".encode()).hexdigest()[:12]
    return {"key": key, "sig": sig, "what": _short(what, 300), "report": report, "ask": _short(ask, 300)}


# ── the rules ────────────────────────────────────────────────────────────────────────────────────────────────────
def review_items(out: Path, day: dt.date, now: dt.datetime, state_dir: Path | None = None) -> list[dict]:
    """A machine review that did not run or failed today (judged only once it should have ended; a running one is not)."""
    from .mail import REVIEWS, pid_alive
    res = []
    tue = day.weekday() == 1
    for name, label, _ in REVIEWS:
        due = (REVIEW_DUE_TUESDAY.get(name) if tue else None) or REVIEW_DUE[name]
        if now.date() == day and now.time() < due:
            continue
        if state_dir and pid_alive(state_dir / f"trust-{name}.lock" / "pid"):
            continue
        hb = _read_json(out / f"{name}-last-run.json") or {}
        if _day(hb.get("time")) != day:
            last = _day(hb.get("time"))
            why = f"no run recorded today (the last was {last.isoformat() if last else 'never'})"
        elif hb.get("state") != "ran":
            why = f"{hb.get('state')}: {hb.get('reason') or hb.get('verdict') or 'no reason recorded'}"
        elif not (out / f"{name}-{day.isoformat()}.json").exists():
            why = f"its heartbeat says it ran, but {name}-{day.isoformat()}.json is missing"
        else:
            continue
        res.append(item(f"not-run:{name}:{day}", f"The {label} review did not run today: {_short(why, 200)}",
                        f"{name}-last-run.json and the log ~/Library/Logs/MoleculeFinder/trust-{name}-*.log",
                        "why it did not run, and whether it needs a fix or Garrett's hands"))
    return res


def mail_items(out: Path, day: dt.date, now: dt.datetime) -> list[dict]:
    due = MAIL_DUE_TUESDAY if day.weekday() == 1 else MAIL_DUE
    if now.date() == day and now.time() < due:
        return []
    hb = _read_json(out / "mail-last-run.json") or {}
    if _day(hb.get("time")) == day and str(hb.get("state")) == "sent":
        return []
    why = (hb.get("verdict") or hb.get("reason") or "no reason recorded") if _day(hb.get("time")) == day else "no run recorded today"
    return [item(f"not-run:mail:{day}", f"The morning email was not sent today: {_short(why, 200)}",
                 f"mail-last-run.json and mail-{day.isoformat()}.txt", "why, and whether it needs Garrett's hands (the mail key)")]


def _last_tuesday(day: dt.date, now: dt.datetime) -> dt.date:
    back = (day.weekday() - 1) % 7
    t = day - dt.timedelta(days=back)
    if back == 0 and now.date() == day and now.time() < CHEMISTRY_DUE:
        t -= dt.timedelta(days=7)          # this Tuesday's read is not due yet: judge last week's
    return t


def chemistry_items(out: Path, day: dt.date, now: dt.datetime) -> list[dict]:
    """The weekly chemistry read: did the latest Tuesday's run, and what did it leave for Cowork (CHECK and UNCLEAR)."""
    res = []
    t = _last_tuesday(day, now)
    hb = _read_json(out / "chemistry-last-run.json") or {}
    hb_day = _day(hb.get("time"))
    if hb_day is None or hb_day < t:
        res.append(item(f"not-run:chemistry:{t}", f"The weekly chemistry read did not run on Tuesday {t.isoformat()} "
                        f"(the last run: {hb_day.isoformat() if hb_day else 'never'})", "chemistry-last-run.json",
                        "why it did not run; it runs again next Tuesday"))
    elif hb.get("state") != "ran":
        res.append(item(f"not-run:chemistry:{hb_day}", f"The weekly chemistry read of {hb_day.isoformat()} did not run: "
                        f"{_short(hb.get('reason') or hb.get('verdict'), 200)}", "chemistry-last-run.json",
                        "why, and whether it needs a fix or Garrett's hands"))
    rep = _read_json(out / f"chemistry-{hb_day.isoformat()}.json") if hb_day else None
    if isinstance(rep, dict) and hb_day and hb_day >= t:
        c = rep.get("counts") or {}
        n_check = sum((c.get("CHECK") or {}).values())
        if n_check:
            kinds = ", ".join(f"{k} {v}" for k, v in sorted((c.get("CHECK") or {}).items()))
            res.append(item(f"chemistry-check:{hb_day}", f"The chemistry read of {hb_day.isoformat()} was not sure of "
                            f"{n_check} finding{'s' if n_check != 1 else ''} ({kinds}); none is queued",
                            f"chemistry-{hb_day.isoformat()}.md (the CHECK findings)",
                            "which, if any, to queue with a rewrite, or to leave"))
        if rep.get("failures"):
            res.append(item(f"chemistry-failures:{hb_day}", f"The chemistry read of {hb_day.isoformat()} had "
                            f"{len(rep['failures'])} agent failures (findings not passed on)",
                            f"chemistry-{hb_day.isoformat()}.md (Agent failures)", "whether the prompt needs a change"))
    return res


def checker_items(out: Path, day: dt.date, now: dt.datetime, queue_text: str | None, holds: list[dict] | None = None) -> list[dict]:
    """The checker failing; a chemistry line it did not approve (both views); a line no verdict has reached in a day.
    A held line is not an item (it is counted under its hold, which becomes an item as it ends)."""
    from . import fix
    res = []
    hb = _read_json(out / "checker-last-run.json") or {}
    hb_day = _day(hb.get("time"))
    if hb_day and (day - hb_day).days <= 1 and hb.get("state") in ("did not run", "could not run", "stopped"):
        res.append(item(f"not-run:checker:{hb_day}", f"The chemistry checker did not finish on {hb_day.isoformat()}: "
                        f"{_short(hb.get('reason') or hb.get('verdict'), 200)}", "checker-last-run.json",
                        "why, and whether it needs a fix or Garrett's hands"))
    if queue_text is None:
        return res
    verdicts = {}
    for r in sorted(out.glob("checker-*.json")):
        d = _read_json(r)
        if isinstance(d, dict):
            for x in d.get("lines") or []:
                verdicts[x.get("id")] = (x, r.name.replace(".json", ".md"))
    for ln in fix.parse_queue(queue_text):
        if ln["ticked"] or ln["review"] != "chemistry" or APPROVED.search(ln["text"]) or fix.hold_for(ln, holds or [], day):
            continue
        m = CHECKER_MARK.search(ln["text"])
        if not m:
            opened = dt.date.fromisoformat(ln["opened"])
            if (day - opened).days >= 1:
                res.append(item(f"unchecked:{ln['id']}", f"{ln['page']} ({ln.get('kind') or '?'}): no checker verdict "
                                f"after {(day - opened).days} days", "QUEUE.md",
                                "why the checker has not ruled (a failed run?)"))
            continue
        x, rep = verdicts.get(ln["id"], ({}, f"checker-{m.group(1)}.md"))
        reader = _short(ln["title"].split(": ", 2)[-1], 160)
        checker = _short(x.get("fact") or m.group(3).strip(" :"), 160)
        better = f" It would write: \"{_short(x.get('better'), 140)}\"." if x.get("better") else ""
        res.append(item(f"checker:{ln['id']}", f"{ln['page']} ({ln.get('kind') or '?'}): checker {m.group(2)}. "
                        f"Reader: {reader} Checker: {checker}.{better}", rep,
                        "approve the line (APPROVED by Cowork <date>.), hold it, or drop it"))
    return res


def class_items(out: Path, day: dt.date, holds: list[dict]) -> list[dict]:
    """A machine class today that the fix agent may not fix (a drawing) and no hold covers; and the alarm classes."""
    from . import fix
    from .mail import REVIEWS
    res = []
    for name, label, _ in REVIEWS:
        data = _read_json(out / f"{name}-{day.isoformat()}.json")
        if not isinstance(data, dict):
            continue
        for key in (data.get("classes") or {}):
            line = {"review": name, "key": key, "title": key}
            alarm = any(a in key.lower() for a in ALARM_CLASSES)
            if alarm:
                res.append(item(f"alarm:{name}:{key}", f"ALARM, {label}: {key}", f"{name}-{day.isoformat()}.md",
                                "look today: told to people outside, or a page rests on something gone (Garrett rules)"))
            elif fix.is_drawing(line) and not fix.hold_for(line, holds, day):
                res.append(item(f"drawing:{name}:{key}", f"{label}: {key} (a drawing: the fix agent never fixes one, and "
                                f"no hold covers it)", f"{name}-{day.isoformat()}.md",
                                "brief a drawing fix, or a hold or an allowlist ruling"))
    return res


def waiting_items(out: Path, day: dt.date) -> list[dict]:
    """ONE line for every class waiting on the weekly refresh today (review/refresh_wait.py): never one item each."""
    from . import refresh_wait
    from .mail import REVIEWS
    n, names = 0, []
    for name, label, _ in REVIEWS:
        k = len(refresh_wait.waiting_keys(_read_json(out / f"{name}-{day.isoformat()}.json") or {}))
        if k:
            n += k
            names.append(f"{label} {k}")
    if not n:
        return []
    return [item(f"waiting-refresh:{day}", f"{n} class{'es' if n != 1 else ''} {refresh_wait.WORDS} ({', '.join(names)}): "
                 "the live site is on older data than main's", "the facts and findings reports (waiting_on_refresh)",
                 "nothing for these; if the refresh has not published, the refresh-failure issue says why")]


def smoke_items(smoke: dict | None) -> list[dict]:
    """A production deploy smoke that did not START (no job ran: it checked nothing): once, keyed by its run, so it is
    said the day it happens and carried after (C2, 2026-12-08). A smoke that ran and FAILED is the email's own alarm."""
    if not smoke or smoke.get("state") != "not started":
        return []
    return [item(f"smoke-not-started:{smoke.get('run')}", f"The deploy smoke {smoke.get('text')}",
                 f"gh run view {smoke.get('run')} --repo Trommsdorff/moleculefinder-web",
                 "whether that production deploy is live and needs its smoke run by hand (workflow_dispatch); nothing "
                 "treats it as live until a smoke passes")]


def hold_items(day: dt.date, holds: list[dict], queue_text: str | None) -> list[dict]:
    """A hold ending within HOLD_WARN_DAYS, or already ended, that still has unticked queue lines under it."""
    from . import fix
    if queue_text is None:
        return []
    lines = [ln for ln in fix.parse_queue(queue_text) if not ln["ticked"]]
    res = []
    for h in holds:
        left = (h["until"] - day).days
        if left > HOLD_WARN_DAYS:
            continue
        far = {**h, "until": dt.date.max}
        under = [ln for ln in lines if fix.hold_for(ln, [far], day)]
        if not under:
            continue
        words = (f"ends {h['until'].isoformat()} ({left} day{'s' if left != 1 else ''})" if left >= 0
                 else f"ENDED {h['until'].isoformat()} with its work undone")
        res.append(item(f"hold:{h['id']}:{h['until']}", f"Hold {h['id']} {words}: {len(under)} queue line"
                        f"{'s' if len(under) != 1 else ''} under it", "QUEUE.md and moleculefinder_etl/review/fix_holds.yaml",
                        "renew it with a new date and reason, or let it end (the lines become the fix agent's)"))
    return res


def branch_items(out: Path, day: dt.date) -> list[dict]:
    b = _read_json(out / "fix-branch.json") or {}
    if not b:
        return []
    if b.get("state") == "discarded":
        when = _day(b.get("discarded_at"))
        if when and (day - when).days <= 7:
            return [item(f"branch-discarded:{b.get('date')}", f"The fix branch of {b.get('date')} was discarded: "
                         f"{_short(b.get('reason'), 160)}", f"fix-{b.get('date')}.md",
                         "whether its lines need a ruling or a brief")]
    if b.get("state") == "waiting":
        try:
            waited = (day - dt.date.fromisoformat(str(b.get("date")))).days
        except ValueError:
            waited = 0
        if waited > BRANCH_WAIT_DAYS:
            return [item(f"branch-waiting:{b.get('date')}", f"The fix branch of {b.get('date')} has waited {waited} days "
                         f"for Garrett's paste; no other fix starts", f"fix-{b.get('date')}-ACCEPT.md",
                         "remind Garrett, or recommend discarding it")]
    return []


def expired_items(out: Path, day: dt.date, queue_text: str | None) -> list[dict]:
    """PASTED-9 line 15: a fix branch that waited too long and expired, said once; and a line whose branch has expired
    twice, which is a ruling now (the fix agent does not try a third time)."""
    from . import fix
    res = []
    for x in fix.expired_branches(out):
        try:
            ago = (day - dt.date.fromisoformat(str(x.get("expired")))).days
        except ValueError:
            continue
        if 0 <= ago < BRIEF_DAYS:
            res.append(item(f"branch-expired:{x.get('date')}", f"The fix branch of {x.get('date')} expired after {x.get('days')} "
                            f"days unpublished ({', '.join(x.get('ids') or [])}); its lines are open and the fix agent starts "
                            "again from current main", f"fix-{x.get('date')}.md",
                            "nothing, unless one of its lines needs a brief instead"))
    twice = {i for i, n in fix.expired_counts(out).items() if n >= fix.EXPIRES_TWICE}
    for ln in fix.parse_queue(queue_text or "") if twice else []:
        if ln["id"] in twice and not ln["ticked"]:
            res.append(item(f"ruling:{ln['id']}", f"NEEDS A RULING: {_short(ln['title'], 160)}: its fix branch has expired twice "
                            "unpublished", "QUEUE.md", "a brief that fixes it, a hold, or dropping the line"))
    return res


def launchd_items(out: Path, day: dt.date) -> list[dict]:
    """A changed launchd file that did not load after its publish (review/launchd.py)."""
    from .launchd import RESULT
    last = {}
    for r in _read_json(out / RESULT, []) or []:
        if isinstance(r, dict):
            last[r.get("label")] = r
    return [item(f"launchd:{label}:{_day(r.get('time'))}", f"The Mac job {label} was not reloaded after its publish: "
                 f"{_short(r.get('words'), 200)}", RESULT, "what is wrong with the file (the old one is back in place)")
            for label, r in last.items() if not r.get("ok") and _day(r.get("time")) and (day - _day(r.get("time"))).days < BRIEF_DAYS]


def fix_items(out: Path, day: dt.date, now: dt.datetime) -> list[dict]:
    hb = _read_json(out / "fix-last-run.json") or {}
    hb_day = _day(hb.get("time"))
    if hb_day is None or ((day - hb_day).days > 1 and now.time() >= FIX_DUE) or (day - hb_day).days > 2:
        return [item(f"not-run:fix:{day}", f"The fix gate has not run since {hb_day.isoformat() if hb_day else 'ever'}",
                     "fix-last-run.json", "why, and whether it needs a fix or Garrett's hands")]
    if hb.get("state") in ("could not run", "did not run") and (day - hb_day).days <= 1:
        return [item(f"not-run:fix:{hb_day}", f"The fix agent did not run on {hb_day.isoformat()}: "
                     f"{_short(hb.get('reason') or hb.get('verdict'), 200)}", "fix-last-run.json",
                     "why, and whether it needs a fix or Garrett's hands")]
    # a line the agent took but could not fix without a ruling: nothing acts on it until someone rules
    return [item(f"ruling:{r.get('id')}", f"The fix agent needs a ruling: {_short(r.get('title'), 120)}. It recommends: "
                 f"{_short(r.get('recommend') or r.get('choice'), 140)}", f"fix-{hb_day.isoformat()}.md",
                 "the ruling (a hold, an allowlist entry or a brief)")
            for r in (hb.get("rulings") or []) if (day - hb_day).days <= 1]


BRIEF_ASK = {
    "DEPLOYED": "nothing to rule: it is live; the next brief may go into briefs/inbox/",
    "HELD": "the ruling the gate asks for, put to Garrett in plain words with a recommended answer (or a new brief)",
    "BLOCKED": "what went wrong; fix the brief and write it into briefs/inbox/ again, or say what needs a session",
    "REVERTED": "what failed in the deploy; when it is understood, Garrett removes briefs/STOP",
    "WOULD DEPLOY": "nothing: a rehearsal",
}


def brief_items(briefs: Path, day: dt.date, now: dt.datetime, out: Path | None = None) -> list[dict]:
    """The brief runner and the publish gate (AUTOMATION-1)."""
    res = []
    stop = briefs / "STOP"
    if stop.exists():
        try:
            why = stop.read_text().strip().splitlines()[0]
        except (OSError, IndexError):
            why = ""
        res.append(item("briefs-stop", "Unattended publishing is STOPPED (briefs/STOP): " + (_short(why, 200) or "no reason written"),
                        "briefs/STOP", "what stopped it; when it is understood and fixed, Garrett (or a session on his word) "
                        "removes the file"))
    done = briefs / "done"
    if done.is_dir():
        for f in sorted(done.glob("*-REPORT.md")):
            try:
                when = dt.datetime.fromtimestamp(f.stat().st_mtime, ET).date()
                lines = f.read_text().splitlines()
            except OSError:
                continue
            m = re.match(r"STATUS: (DEPLOYED|HELD|BLOCKED|REVERTED|WOULD DEPLOY)\b", lines[0] if lines else "")
            if not m or (day - when).days > BRIEF_DAYS or m.group(1) == "WOULD DEPLOY":
                continue
            name = f.name[: -len("-REPORT.md")]
            why = next((ln[len("Gate: "):] for ln in lines[1:] if ln.startswith("Gate: ")), "")
            res.append(item(f"brief:{name}:{m.group(1)}", f"The brief {name} was {m.group(1)} on {when.isoformat()}"
                            + (f": {_short(why, 200)}" if why else ""), f"briefs/done/{f.name}", BRIEF_ASK[m.group(1)]))
    inbox = briefs / "inbox"
    if inbox.is_dir():
        for f in sorted(inbox.iterdir()):
            if f.is_file() and not f.name.startswith("."):
                age = (day - dt.datetime.fromtimestamp(f.stat().st_mtime, ET).date()).days
                if age > BRIEF_WAIT_DAYS:
                    res.append(item(f"brief-waiting:{f.name}", f"The brief {f.name} has waited {age} days in the inbox",
                                    "trust-reports/briefs-last-run.json", "why the runner has not taken it (quiet, STOP, three a day, the day's $60)"))
    hb = _read_json((out or briefs) / "briefs-last-run.json") or {}
    recent = _day(hb.get("time")) and (day - _day(hb.get("time"))).days <= 1
    if hb.get("day_spend") and _day(hb.get("time")) == day:
        m = hb["day_spend"]
        res.append(item(f"briefs-day-spend:{day}", f"The brief {hb.get('name')} waits for tomorrow: today's brief sessions have "
                        f"spent ${float(m.get('spent_usd') or 0):.2f} of the ${float(m.get('cap_usd') or 0):.0f} a day allows",
                        "trust-reports/briefs-last-run.json", "nothing: it starts tomorrow by itself"))
    if hb.get("state") == "did not start" and hb.get("sessions") and recent:
        # brief PASTED-1 line 7 (2026-12-20): a Claude Code session still working at 22:00 kept the brief from starting
        s = [x for x in hb["sessions"] if isinstance(x, dict)]
        named = "; ".join(f"pid {x.get('pid')} in {x.get('folder')}, {x.get('why')}" for x in s) or "(not named)"
        res.append(item(f"briefs-not-run:{_day(hb.get('time'))}",
                        f"The brief {hb.get('name') or '(unnamed)'} did not start: a Claude Code session was still "
                        f"working at 22:00 ({_short(named, 190)})", "trust-reports/briefs-last-run.json",
                        "whether that session is finished; if it is, Garrett closes it and the brief starts on the next "
                        "quiet evening on its own (the ACTION email asked him the same)"))
    elif hb.get("state") in ("could not run", "did not start") and recent:
        res.append(item(f"briefs-not-run:{_day(hb.get('time'))}", f"The brief runner {hb.get('state')}: "
                        f"{_short(hb.get('reason') or hb.get('verdict'), 200)}",
                        # main red: the failing tests' full output (brief PASTED-7), so Cowork can find the cause alone
                        (hb.get("main") or {}).get("output_file") or "trust-reports/briefs-last-run.json",
                        "why, and whether it needs a fix or Garrett's hands"))
    return res


def gh_issues(run=None) -> list[dict] | str:
    """Open issues on both repositories (read only, through ``gh``), or the words why they could not be read."""
    found = []
    for repo in REPOS_GH:
        cmd = [GH if Path(GH).exists() else "gh", "issue", "list", "--repo", repo, "--state", "open", "--limit", "50",
               "--json", "number,title,author,createdAt"]
        try:
            raw = run(cmd) if run else subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True,
                                                      env={**os.environ, "GH_PROMPT_DISABLED": "1"}).stdout
            for i in json.loads(raw):
                found.append({**i, "repo": repo})
        except Exception as e:                     # noqa: BLE001
            return f"{type(e).__name__}: {_short(str(e), 100)}"
    return found


def issue_items(issues) -> list[dict]:
    if isinstance(issues, str):
        return [item("gh-unread", f"The open alarm issues on GitHub could not be read ({issues})", "the gh login on the Mac",
                     "whether gh needs Garrett to log in again")]
    res = []
    for i in issues or []:
        author = str((i.get("author") or {}).get("login") or "")
        if "github-actions" in author and "FAILED" in str(i.get("title")):
            res.append(item(f"issue:{i['repo']}#{i['number']}", f"An alarm issue is open on GitHub: {i['repo']} #{i['number']} "
                            f"\"{_short(i.get('title'), 120)}\" (since {_day(i.get('createdAt'))})",
                            f"https://github.com/{i['repo']}/issues/{i['number']}",
                            "what failed, and whether it is fixed (then close the issue)"))
    return res


def repo_items(repos: list[dict] | None) -> list[dict]:
    """Code (not records) on the Mac's main that GitHub does not have, over a day old. Records ride the next push."""
    res = []
    for r in repos or []:
        if r.get("stale") and not r.get("records_only") and r.get("code_stale", True):
            res.append(item(f"unpushed:{r['label']}:{r.get('oldest')}", f"{r['text']}: code, not only records, over a day "
                            f"old ({', '.join(r.get('files') or [])[:120]})", f"git log origin/main..main in the {r['label']} repo",
                            "whether a session's push was missed; hand Garrett the push line in a brief if so"))
    return res


def names_items(names: dict | None) -> list[dict]:
    n = (names or {}).get("pending_check") or 0
    if not n:
        return []
    return [item(f"names:{','.join((names or {}).get('files') or [])}", f"{n} name{'s' if n != 1 else ''} judged by the "
                 f"chemistry read wait for your check", ", ".join((names or {}).get("files") or []),
                 "which to copy into names_ledger.yaml (a session does it on your word)")]


def collect(out: Path, day: dt.date, now: dt.datetime, state_dir: Path | None = None, holds: list[dict] | None = None,
            issues=None, repos: list[dict] | None = None, names: dict | None = None, skip: tuple[str, ...] = (),
            smoke: dict | None = None, briefs: Path | None = None) -> list[dict]:
    """Every item, from the files in the reports folder (and GitHub's issues). ``skip`` leaves out a writer's own step
    while it is still running (the email does not report itself unsent before it has sent)."""
    from . import fix
    holds = fix.load_holds() if holds is None else holds
    try:
        qtext = (out / "QUEUE.md").read_text()
    except OSError:
        qtext = None
    res = review_items(out, day, now, state_dir)
    if "mail" not in skip:
        res += mail_items(out, day, now)
    res += chemistry_items(out, day, now) + checker_items(out, day, now, qtext, holds) + class_items(out, day, holds)
    res += waiting_items(out, day) + smoke_items(smoke)
    res += hold_items(day, holds, qtext) + branch_items(out, day) + expired_items(out, day, qtext) + launchd_items(out, day)
    if "fix" not in skip:
        res += fix_items(out, day, now)
    res += issue_items(gh_issues() if issues is None else issues) + repo_items(repos) + names_items(names)
    res += brief_items(briefs or out.parent / "briefs", day, now, out)
    seen, uniq = set(), []
    for x in res:
        if x["key"] not in seen:
            seen.add(x["key"])
            uniq.append(x)
    return uniq


# ── the file ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def split(items: list[dict], state: dict, day: dt.date) -> tuple[list[dict], list[dict]]:
    """(shown today, carried silently): an item first listed on an earlier day with the same words is carried."""
    shown, carried = [], []
    for x in items:
        s = state.get(x["key"])
        if s and s.get("sig") == x["sig"] and s.get("first", "") < day.isoformat():
            carried.append(x)
        else:
            shown.append(x)
    return shown, carried


def render(shown: list[dict], carried: int, now: dt.datetime, writer: str) -> str:
    L = ["STATUS: NOTHING" if not shown else f"STATUS: {len(shown)} items",
         f"Still open from earlier days, unchanged: {carried}",
         f"Written {now.astimezone(ET).strftime('%Y-%m-%d %H:%M')} Eastern by {writer}."]
    for i, x in enumerate(shown, 1):
        L += ["", f"{i}. {x['what']}", f"   Report: {x['report']}", f"   Cowork rules: {x['ask']}"]
    return re.sub("[–—]", "-", "\n".join(L)) + "\n"


def write(out: Path, day: dt.date, now: dt.datetime, writer: str, items: list[dict]) -> dict:
    """Write COWORK-TODAY.md and COWORK-<date>.md, update the state, keep KEEP_DAYS days. Returns what was written."""
    state = _read_json(out / STATE, {}) or {}
    shown, carried = split(items, state, day)
    new_state = {}
    for x in items:
        s = state.get(x["key"])
        keep = s and s.get("sig") == x["sig"]
        new_state[x["key"]] = {"sig": x["sig"], "first": s["first"] if keep else day.isoformat(),
                               "what": x["what"][:120]}
    text = render(shown, len(carried), now, writer)
    (out / FILE).write_text(text)
    (out / f"COWORK-{day.isoformat()}.md").write_text(text)
    (out / STATE).write_text(json.dumps(new_state, indent=1, ensure_ascii=False) + "\n")
    for f in out.glob("COWORK-*.md"):
        m = re.fullmatch(r"COWORK-(\d{4}-\d\d-\d\d)\.md", f.name)
        if m and (day - dt.date.fromisoformat(m.group(1))).days >= KEEP_DAYS:
            f.unlink()
    return {"shown": shown, "carried": len(carried), "text": text}


def refresh(out: Path, writer: str, day: dt.date | None = None, now: dt.datetime | None = None, **kw) -> dict:
    """Recompute and rewrite the file (the checker and the fix gate call this). Never raises: a failure is returned."""
    now = now or dt.datetime.now(ET)
    day = day or now.date()
    try:
        from . import mail
        if kw.get("repos") is None:                # the email's own two lines, so a later writer keeps its items
            kw["repos"] = [mail.repo_level(label, path, now) for label, path in mail.repo_paths()]
        if kw.get("names") is None:
            kw["names"] = mail.names_status(out)
        if kw.get("smoke") is None:                # the email's smoke line, so a later writer keeps its item
            kw["smoke"] = mail.smoke_line()
        return write(out, day, now, writer, collect(out, day, now, **kw))
    except Exception as e:                         # noqa: BLE001 (the step it rides on must never fail for this)
        return {"error": f"{type(e).__name__}: {_short(str(e), 200)}"}
