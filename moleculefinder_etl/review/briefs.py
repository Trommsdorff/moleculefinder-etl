"""THE BRIEF RUNNER (`mfetl review briefs`; launchd com.137finder.moleculefinder.brief-runner, daily 20:07 Eastern, through
scripts/mac/trust-review.sh briefs; brief ../AUTOMATION-1-BRIEF-RUNNER-PROMPT.md section B; runbook
docs/MAC-BRIEFS-AND-PUBLISHING.md).

Garrett, 2026-12-13: he does not want to carry prompts into Claude Code and reports back out. Cowork writes ONE file into
``~/137/moleculefinder/briefs/inbox/``; nothing else starts a brief. This job takes the oldest, when the Mac is quiet
(the publish gate's rule 6) and no brief has started today, and starts ONE boxed session on it: the fix agent's box and
Claude login, its own clones and branches (``brief-<name>``), no push, no merge to main, no deploy, no database, no
dataset, no key, no network; 3 hours and the header's spend cap (default $25 API-equivalent, ``--max-budget-usd``).
Over either: BLOCKED.

THE HEADER (YAML between two ``---`` lines at the very top of the file; ``parse_header``):

    ---
    name: release-c-2026-12              # a-z, 0-9 and hyphens; the branch is brief-<name>
    model: opus                          # opus (default), sonnet, haiku, fable, or a claude-... id
    effort: high                         # optional: low, medium, high, xhigh, max
    titles_descriptions_limit: 12        # how many titles and descriptions it may change (0 if none)
    pages:                               # pages it adds or removes, each with the date of the ruling that allows it
      - add: /in/carbamates
        ruling: 2026-12-14
    spend_cap_usd: 25                    # optional (default 25)
    ---

THE SESSION writes ``REPORT.md`` (first line ``STATUS: READY``, ``STATUS: NEEDS A RULING`` or ``STATUS: BLOCKED``) and
``CHANGES.md`` in its folder; the job copies them to ``briefs/done/<name>-REPORT.md`` and ``<name>-CHANGES.md``. READY
goes to the publish gate (review/publish.py). The job then rewrites the report's first line to what happened:
``DEPLOYED``, ``HELD``, ``BLOCKED`` or ``REVERTED`` (``WOULD DEPLOY`` in a rehearsal), with the gate's reasons beneath,
and rewrites ``trust-reports/COWORK-TODAY.md``. A held or blocked branch is kept as bundles beside the report with
``<name>-ACCEPT.md``, which Garrett can paste to publish it by hand.

MAIN FIRST (HOUSEKEEPING-1 line 4, 2026-12-17): before a session starts, the job runs the ETL suite on a fresh clone of
GitHub's ``main`` (``main_suite``). Red (or not checkable): no session, the failing tests' full output is kept in
trust-reports/main-suite-<date>.txt, which the heartbeat, the email and COWORK-TODAY.md name (PASTED-7); the brief stays
in the inbox, the day's one start is NOT used, and the ACTION email names the failing tests (the first folder brief, 2026-12-16, ran three hours on a red
``main`` and could only end BLOCKED). When a brief ends, the work folder's build output (``.next``, ``out``,
``.lighthouseci``, wherever a build left them) is deleted: the boxed session may not delete anything (the disk rule).

EMAIL (the morning email's sender, Resend): "MoleculeFinder brief: started <name>" and "MoleculeFinder brief: DEPLOYED
<name>" (two plain lines each); HELD, BLOCKED and REVERTED go out as "MoleculeFinder ACTION <date>: brief <name> <what>"
with the reason and what is asked of him in one sentence. ``--no-mail`` writes them to the log and
``done/<name>-EMAILS.txt`` instead.

A SESSION STILL WORKING AT 22:00 (brief PASTED-1 lines 6 and 7, 2026-12-20): an open Claude Code session in the folder
stops the start only while it is working (``publish.session_reasons``: a child process that is work, or a write in the
folder within 2 hours); an idle, finished one does not. When the wait reaches ``LAST_START`` with a working session
among the reasons, the brief stays in the inbox and "MoleculeFinder ACTION <date>: brief <name> did not start" names
the session's pid and folder and what keeps it counted; the heartbeat carries the same ("sessions"), and
COWORK-TODAY.md says so (``cowork.brief_items``). Any other reason at 22:00 is as before: the heartbeat only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

from . import chemistry as chem
from . import cowork, fix, mail, publish

NAME = "briefs"
ET = fix.ET
ROOT = fix.ROOT
PROMPT_FILE = ROOT / "prompts" / "brief-session.md"
BRIEFS = publish.BRIEFS
DEFAULT_OUT = fix.DEFAULT_OUT
DEFAULT_STATE = fix.DEFAULT_STATE
DEFAULT_LOGS = fix.DEFAULT_LOGS
MF = fix.MF
LOCK = "brief-runner.lock"
OWN_LOCKS = (LOCK, "trust-briefs.lock")
STATE_FILE = "runner-state.json"

# ── the config (Garrett rules on any change: it moves his usage and what reaches his site) ────────────────────────────
TIME_LIMIT_S = 3 * 3600            # the session's hard wall-clock limit
MAX_TURNS = 800
DEFAULT_CAP_USD = 25.0
MAX_CAP_USD = 100.0
PROOF_CAP_USD = 2.0
LAST_START = dt.time(22, 0)        # the job fires 20:07 (after the 19:50 news slot); no session starts after this
JOB_LIMIT_S = 79200                # trust-review.sh's briefs LIMIT_SECONDS (22 h): the gate starts nothing it cannot end by then
JOB_STARTED = dt.datetime.now(dt.UTC)
MODELS = ("opus", "sonnet", "haiku", "fable")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
HEADER_KEYS = {"name", "model", "effort", "titles_descriptions_limit", "pages", "spend_cap_usd"}
BRANCH = "brief-{name}"
STATUSES = ("READY", "NEEDS A RULING", "BLOCKED")


def _now() -> dt.datetime:
    return dt.datetime.now(ET)


def _short(t, n: int) -> str:
    return fix._short(t, n)


# ═══ THE HEADER ═════════════════════════════════════════════════════════════════════════════════════════════════════
class HeaderError(ValueError):
    pass


def parse_header(text: str, today: dt.date | None = None) -> dict:
    """The brief's header, checked: every problem raises ``HeaderError`` with all of them."""
    m = re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(\n|\Z)", text or "", re.DOTALL)
    if not m:
        raise HeaderError("the file does not begin with a header between two --- lines")
    try:
        h = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        raise HeaderError(f"the header is not YAML ({_short(e, 160)})") from e
    if not isinstance(h, dict):
        raise HeaderError("the header is not a set of name: value lines")
    errs = []
    extra = set(h) - HEADER_KEYS
    if extra:
        errs.append(f"unknown header lines: {', '.join(sorted(extra))}")
    name = str(h.get("name") or "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,59}", name):
        errs.append("name: 3 to 60 characters, a-z, 0-9 and hyphens")
    model = str(h.get("model") or "opus")
    if model not in MODELS and not re.fullmatch(r"claude-[a-z0-9.-]+", model):
        errs.append(f"model: one of {', '.join(MODELS)} or a claude-... model id")
    effort = h.get("effort")
    if effort is not None and str(effort) not in EFFORTS:
        errs.append(f"effort: one of {', '.join(EFFORTS)}")
    lim = h.get("titles_descriptions_limit")
    if not isinstance(lim, int) or isinstance(lim, bool) or lim < 0:
        errs.append("titles_descriptions_limit: a whole number, 0 or more (required)")
    cap = h.get("spend_cap_usd", DEFAULT_CAP_USD)
    if not isinstance(cap, (int, float)) or isinstance(cap, bool) or not (1 <= float(cap) <= MAX_CAP_USD):
        errs.append(f"spend_cap_usd: a number from 1 to {MAX_CAP_USD:.0f}")
    pages = h.get("pages") or []
    if not isinstance(pages, list):
        errs.append("pages: a list of '- add: /path' or '- remove: /path' with 'ruling: YYYY-MM-DD'")
        pages = []
    today = today or _now().date()
    clean = []
    for p in pages:
        if not isinstance(p, dict) or len([k for k in ("add", "remove") if p.get(k)]) != 1:
            errs.append(f"pages: each line names one page to add or remove ({p})")
            continue
        path = p.get("add") or p.get("remove")
        if not isinstance(path, str) or not path.startswith("/"):
            errs.append(f"pages: {path!r} is not a site path")
        r = p.get("ruling")
        try:
            rd = r if isinstance(r, dt.date) else dt.date.fromisoformat(str(r))
            if rd > today:
                errs.append(f"pages: {path}: the ruling date {rd} is in the future")
        except ValueError:
            errs.append(f"pages: {path}: no ruling date (ruling: YYYY-MM-DD)")
            continue
        clean.append({("add" if p.get("add") else "remove"): path, "ruling": rd.isoformat()})
    if errs:
        raise HeaderError("; ".join(errs))
    return {"name": name, "model": model, "effort": str(effort) if effort else None, "titles_limit": lim,
            "pages": clean, "spend_cap_usd": float(cap)}


def brief_title(text: str) -> str:
    m = re.search(r"^# (.+)$", text, re.MULTILINE)
    return _short(m.group(1), 160) if m else "(no title line)"


# ═══ THE FOLDER, THE ONE A DAY, THE STOP ════════════════════════════════════════════════════════════════════════════
def ensure(briefs: Path) -> None:
    for d in ("inbox", "running", "done"):
        (briefs / d).mkdir(parents=True, exist_ok=True)


def oldest(briefs: Path) -> Path | None:
    files = [f for f in (briefs / "inbox").iterdir() if f.is_file() and not f.name.startswith(".")]
    return min(files, key=lambda f: (f.stat().st_mtime, f.name)) if files else None


def runner_state(briefs: Path) -> dict:
    return fix._read_json(briefs / STATE_FILE, {}) or {}


def started_today(briefs: Path, day: dt.date) -> dict | None:
    s = runner_state(briefs).get("started") or {}
    return s if s.get("day") == day.isoformat() else None


def record_start(briefs: Path, day: dt.date, name: str, when: dt.datetime) -> None:
    st = runner_state(briefs)
    st["started"] = {"day": day.isoformat(), "name": name, "time": when.isoformat(timespec="seconds")}
    st.setdefault("history", []).append(st["started"])
    st["history"] = st["history"][-200:]
    (briefs / STATE_FILE).write_text(json.dumps(st, indent=1) + "\n")


BUILD_OUTPUT = (".next", ".lighthouseci")      # anywhere under the work folder; ``out`` only beside a Next config


def clear_build_output(work: Path) -> list[str]:
    """The disk rule for a brief's work folder: every web build's output goes when the brief ends (HOUSEKEEPING-1 line
    5; the session of 2026-12-16 could not delete its ``.next``). Returns what was deleted (relative paths)."""
    gone = []
    if not work.is_dir():
        return gone
    for dirpath, dirnames, _files in os.walk(work):
        here = Path(dirpath)
        next_root = any((here / f"next.config{ext}").exists() for ext in (".ts", ".js", ".mjs"))
        for d in list(dirnames):
            if d in BUILD_OUTPUT or (d == "out" and next_root) or d == "node_modules" or d == ".git":
                dirnames.remove(d)                     # never walk into these
                if d in BUILD_OUTPUT or d == "out":
                    shutil.rmtree(here / d, ignore_errors=True)
                    gone.append(str((here / d).relative_to(work)))
    return sorted(gone)


def main_suite(dest: Path, url: str, venv: Path, log=print) -> dict:
    """The ETL suite on a fresh clone of GitHub's ``main`` (outside the box, keys blank): {"passed", "sha", "failed":
    [test ids], "summary", "error", "output"}. ``passed`` False with ``error`` set means it could not be checked;
    ``output`` is everything the failing step printed (``save_main_output`` keeps it)."""
    from .fix_checks import pytest_summary
    res = {"passed": False, "sha": None, "failed": [], "summary": "", "error": None, "output": ""}
    try:
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        res["sha"] = fix.clone(url, fix.REAL_ETL, dest, "main-suite", log)
        fix.ensure_venv(dest, venv, log)
        (dest / ".venv").symlink_to(venv)
        py = str(venv / "bin" / "python3")
        s = publish._sh([py, "-m", "moleculefinder_etl.cli", "sync-inputs"], dest, 1800)
        if s["rc"] != 0:
            res["error"] = "sync-inputs failed on main: " + publish.last_line(s, 600)
            res["output"] = s["_out"]
            return res
        log("── the ETL suite on GitHub's main, before any session")
        s = publish._sh([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE"], dest, 3600)
        out = res["output"] = s["_out"]
        res["failed"] = sorted({m for m in re.findall(r"^(?:FAILED|ERROR) (\S+)", out, re.MULTILINE)})
        res["summary"] = pytest_summary(out)
        res["passed"] = s["rc"] == 0 and " passed" in out and not res["failed"]
        if not res["passed"] and not res["failed"]:
            res["error"] = "the suite did not finish: " + _short(s["tail"], 200)
    except (fix.PrepError, subprocess.SubprocessError, OSError) as e:
        res["error"] = f"main could not be checked: {_short(e, 300)}"
    finally:
        shutil.rmtree(dest / "data" / "raw_cache", ignore_errors=True)
    return res


MAIN_OUTPUT_LINES = 200               # the end of the output, always kept
MAIN_FAILURES_LINES = 3000            # the failing tests' own sections, before it


def main_output_text(suite: dict, now: dt.datetime) -> str:
    """What Cowork reads to find out why main is red: which commit, which tests, pytest's ERRORS and FAILURES sections
    (every assertion message, whole) and the last 200 lines of the run."""
    lines = (suite.get("output") or "").splitlines()
    head = [f"GitHub's main, checked by the brief runner {now:%Y-%m-%d %H:%M} Eastern: "
            + ("RED" if suite.get("failed") else "COULD NOT BE CHECKED"),
            f"Commit: {suite.get('sha') or '(not read)'}", f"Summary: {suite.get('summary') or '(none)'}",
            f"Error: {suite.get('error') or '(none)'}", "Failing tests:"]
    head += [f"  {t}" for t in suite.get("failed") or []] or ["  (none named)"]
    marks = [i for i, ln in enumerate(lines) if re.fullmatch(r"=+ (ERRORS|FAILURES) =+", ln)]
    if marks:
        end = next((i for i, ln in enumerate(lines) if i > marks[0] and re.match(r"=+ short test summary info =+", ln)),
                   len(lines))
        body = lines[marks[0]:end]
        if len(body) > MAIN_FAILURES_LINES:
            body = body[:MAIN_FAILURES_LINES] + [f"... {len(body) - MAIN_FAILURES_LINES} more lines not kept ..."]
        head += ["", "──── the failing tests, in full ────", *body]
    tail = lines[-MAIN_OUTPUT_LINES:] or ["(the step printed nothing)"]
    return "\n".join([*head, "", f"──── the last {len(tail)} lines of the output ────", *tail]) + "\n"


def save_main_output(suite: dict, out: Path, now: dt.datetime) -> str | None:
    """``trust-reports/main-suite-<date>.txt`` (brief PASTED-7, 2026-12-27: the heartbeat cut each failure to one line, so
    Cowork could not see why main was red). Returns the name to show, or None when it could not be written: a full disk
    must not stop the BLOCKED email."""
    f = out / f"main-suite-{now.date().isoformat()}.txt"
    try:
        out.mkdir(parents=True, exist_ok=True)
        f.write_text(main_output_text(suite, now), errors="replace")
    except OSError:
        return None
    return f"trust-reports/{f.name}"


def main_red_words(suite: dict) -> str:
    if suite.get("error") and not suite.get("failed"):
        return f"GitHub's main could not be checked before the session ({suite['error']})"
    names = ", ".join(suite.get("failed") or []) or "(see the summary)"
    return (f"GitHub's main is red: the ETL suite fails there ({_short(suite.get('summary'), 120)}); "
            f"the failing tests: {_short(names, 800)}")       # the email keeps 1,200 characters, the file's name last


def start_reasons(now: dt.datetime, state_dir: Path, briefs: Path, **kw) -> list[str]:
    """Rule 6 at the start (the gate's own words); the one-a-day publish ledger is the gate's, not the start's."""
    return [r for r in publish.quiet_reasons(now, state_dir, briefs, OWN_LOCKS, **kw)
            if not r.startswith("an unattended publish already went out today")]


# ═══ THE REPORT'S FIRST LINE, THE ACCEPT FILE, THE EMAILS ═══════════════════════════════════════════════════════════
def session_status(report_text: str | None) -> str | None:
    first = (report_text or "").lstrip().splitlines()[:1]
    m = re.match(r"^STATUS:\s*(READY|NEEDS A RULING|BLOCKED)\b", first[0].strip()) if first else None
    return m.group(1) if m else None


def rewrite_status(report_text: str | None, verdict: str, reasons: list[str]) -> str:
    """The report as Cowork reads it: the first line says what happened, the gate's reasons beneath, then what the
    session wrote (its own first line kept as "Session said: ...")."""
    body = (report_text or "").lstrip()
    first, _, rest = body.partition("\n")
    head = [f"STATUS: {verdict}"] + [f"Gate: {r}" for r in reasons]
    said = [f"Session said: {first.strip()}"] if first.strip() else ["Session said: (no REPORT.md was written)"]
    return "\n".join(head + said + ([rest] if rest else [])).rstrip() + "\n"


def report_field(report_text: str | None, field: str) -> str | None:
    m = re.search(rf"^{field}:\s*(.+)$", report_text or "", re.MULTILINE)
    return m.group(1).strip() if m else None


FIELD_LINE = re.compile(r"^(STATUS|Changed|Look at|Why|Session said|Gate):", re.IGNORECASE)


def session_why(report_text: str | None, limit: int = 400) -> str:
    """The session's own reason for NEEDS A RULING or BLOCKED, in its words: its `Why:` line; else the first paragraph
    under a heading that says "why"; else its first plain paragraph. Never the Changed: or Look at: lines (the
    rehearsal of 2026-12-15 quoted those as the reason)."""
    why = report_field(report_text, "Why")
    if why:
        return _short(why, limit)
    lines = (report_text or "").splitlines()[1:]
    start = next((i + 1 for i, ln in enumerate(lines) if ln.lstrip().startswith("#") and "why" in ln.lower()), 0)
    para: list[str] = []
    for ln in lines[start:]:
        t = ln.strip()
        if not t or t.startswith("#") or FIELD_LINE.match(t):
            if para:
                break
            continue
        para.append(t)
    return _short(" ".join(para), limit) if para else "it gave no reason (read its report)"


ASK = {
    "HELD": "Read the reasons in the report; to publish it as it stands, paste into Claude Code: Read {accept} and follow it exactly.",
    "BLOCKED": "Nothing was published and the site is unchanged; Cowork reads the report and writes the brief again, so nothing is needed from you unless Cowork asks.",
    "REVERTED": "The site is back as it was and unattended publishing is stopped; once Cowork has said what failed, remove the file /Users/garrettpoe/137/moleculefinder/briefs/STOP (or tell a Claude Code session to).",
    "MAIN RED": "Nothing was started and the site is unchanged; main's failing tests need a fix first (Cowork briefs it), and the brief stays in the inbox and starts on the first evening main is green.",
    # brief PASTED-1 line 7 (2026-12-20): a session still working at 22:00
    "DID NOT START": "If that Claude Code session is finished, close it (type /exit in it, or close its Terminal window) and the brief, which stays in the inbox, starts on the next quiet evening on its own; if it is still working, nothing is needed.",
}


def emails_for(kind: str, name: str, day: dt.date, *, title: str = "", report: str | None = None,
               reasons: list[str] | None = None, accept: str | None = None, at: dt.time = LAST_START) -> tuple[str, str]:
    """(subject, text) for each email the runner sends. Plain text, no dash of either kind."""
    if kind == "started":
        subject = f"MoleculeFinder brief: started {name}"
        text = [f"Started: {title}", f"The report, when it ends: briefs/done/{name}-REPORT.md on the Mac mini."]
    elif kind in ("DEPLOYED", "WOULD DEPLOY"):
        subject = f"MoleculeFinder brief: {kind} {name}" + (" (a rehearsal, nothing pushed)" if kind == "WOULD DEPLOY" else "")
        text = [f"Changed: {report_field(report, 'Changed') or title}",
                f"Look at: {report_field(report, 'Look at') or publish.SITE + '/'}"]
    elif kind == "DID NOT START":
        # brief PASTED-1 line 7 (2026-12-20): ``reasons`` are rule 6's at 22:00; each working session is named by its
        # pid and folder, with what keeps it counted as working
        subject = f"MoleculeFinder ACTION {day.isoformat()}: brief {name} did not start"
        sessions = [s for s in (publish.parse_session_reason(r) for r in reasons or []) if s]
        others = [r for r in reasons or [] if not publish.parse_session_reason(r)]
        text = [(f"Why: at {at:%H:%M} a Claude Code session was still working in the MoleculeFinder folder, "
                 "so the brief was not started.")]
        text += [f"The session: pid {s['pid']}, open in {s['folder']}; it counts as working because {_short(s['why'], 300)}."
                 for s in sessions]
        if others:
            text.append(f"Also not quiet: {_short('; '.join(others), 400)}.")
        text += ["Asked of you: " + ASK[kind], "The heartbeat: trust-reports/briefs-last-run.json on the Mac mini."]
    else:
        subject = f"MoleculeFinder ACTION {day.isoformat()}: brief {name} " + ("BLOCKED (main is red)" if kind == "MAIN RED" else kind)
        text = [f"Why: {_short('; '.join(reasons or []) or 'see the report', 1200 if kind == 'MAIN RED' else 600)}",
                "Asked of you: " + ASK[kind].format(accept=accept or f"/Users/garrettpoe/137/moleculefinder/briefs/done/{name}-ACCEPT.md"),
                ("The heartbeat: trust-reports/briefs-last-run.json on the Mac mini." if kind == "MAIN RED" else
                 f"The report: briefs/done/{name}-REPORT.md on the Mac mini.")]
    return subject, mail.DASHES.sub("-", "\n".join(text)) + "\n"


def send_email(subject: str, text: str, env: dict, send=None, log=print, sink: Path | None = None,
               mail_now: bool = True) -> dict:
    """Through the morning email's sender (Resend; the senders in order, the next only after a 403). ``mail_now`` False:
    to the log and ``sink`` only."""
    if sink:
        with open(sink, "a") as fh:
            fh.write(f"Subject: {subject}\n\n{text}\n{'-' * 60}\n")
    if not mail_now:
        log(f"(email not sent: a rehearsal) Subject: {subject}\n{text}")
        return {"sent": False, "reason": "not sent: --no-mail", "subject": subject}
    send = send or mail.resend_send
    key, to = env.get(mail.KEY_NAME, ""), env.get(mail.TO_NAME, "")
    if not key or not to:
        return {"sent": False, "reason": "no mail key or recipient in .env", "subject": subject}
    for sender in mail.SENDERS:
        r = send(key, sender, to, subject, text, mail.to_html(text, subject))
        if r.get("ok"):
            return {"sent": True, "sender": sender, "subject": subject}
        if r.get("status") != 403:
            return {"sent": False, "reason": r.get("reason"), "subject": subject}
    return {"sent": False, "reason": "every sender refused", "subject": subject}


def accept_brief(name: str, branch: str, made: dict, bases: dict, verdict: str, reasons: list[str], done: Path) -> str:
    """The brief Garrett pastes to publish a held (or blocked) brief branch by hand: complete in itself."""
    etl, web = str(fix.REAL_ETL), str(fix.REAL_WEB)
    L = [f"# MoleculeFinder: publish the brief branch {branch} by hand ({verdict} by the publish gate)", "",
         ("Garrett pasted the line that points here. Read `/Users/garrettpoe/137/moleculefinder/CLAUDE.md`, each repo's "
          f"CLAUDE.md, the brief `{done / (name + '.md')}`, its report `{done / (name + '-REPORT.md')}`, its changes file "
          f"`{done / (name + '-CHANGES.md')}` and the gate's record `{done / (name + '-GATE.md')}`. Every standing rule "
          "applies. Use `./.venv/bin/python3`, never `uv run`. Keys blanked on every local build, test and server; stop only "
          "what this session starts; the disk rule with `df -h /` before and after."), "",
         f"## Why the gate did not publish it ({verdict})", ""] + [f"- {r}" for r in reasons or ["(see the report)"]] + [
         "", "## The bundles", ""]
    for repo, path in made.items():
        L.append(f"- {repo}: `{path}` (branch `{branch}`, base `{bases.get(repo, '')[:7]}`)")
    L += ["", "## Steps", "",
          ("1. **Look first.** In each real repo: `git status` (clean), `git fetch origin`, local `main` level with "
           "`origin/main`. **Name every other finished branch waiting to merge** and ask whether it goes in the same "
           "publish (the standing rule). Check `briefs/STOP`: if it exists, say why it was written."),
          (f"2. **Fetch the bundles** (only the repos listed): `git bundle verify <bundle>`, then `git fetch <bundle> "
           f"{branch}:{branch}` in the matching repo."),
          (f"3. **Rebase** `{branch}` onto current `main` in each repo. A conflict in frozen text, a drawing, a seed's ruling "
           "or a test: stop and tell Garrett in plain words."),
          ("4. **Rerun every check on the rebased branches** (keys blanked): ETL `./.venv/bin/python3 -m pytest` green and "
           "`./.venv/bin/ruff check .` at main's count; `sync-inputs`, then `mfetl all` twice, byte-identical, no PubChem "
           f"POST; the drawing guard; `{etl}/scripts/mac/weekly-refresh.sh --dry-run --ref <the ETL tip>` to `DRY RUN "
           "complete`. Web: `npm run sync-data` if the ETL snapshot moved (commit it), then the CI sequence the way CI runs "
           "it, and the frozen strings against a build of `main`: every difference listed in the changes file. Delete "
           "`.next`, `out`, `.lighthouseci` after."),
          ("5. **Show Garrett, in plain words, each reason the gate held it and what the branch changes** (pages, the "
           "before and after), and ask for his OK. He may rule some parts out: drop those commits, then rerun step 4."),
          ("6. **Merge locally**, `--no-ff`, ETL first then web, as Trommsdorff (the global identity), no "
           "`Co-Authored-By` trailer. Records at the top of the ETL, web and folder `HISTORY.md`."),
          "7. **Stop for the push.** Give Garrett the two lines, each typed with `!`, ETL first:",
          f"   `! git -C {etl} push origin main` and `! git -C {web} push origin main`.",
          ("   Not while `news.sh` runs, not within 15 minutes of a news slot (01:50, 07:50, 13:50, 19:50 Eastern), and on "
           "a Monday not before the weekly refresh has published. A push to web `main` is a deploy."),
          ("8. **Verify**: both pushes on GitHub; Vercel's production deployment of the web tip; the deploy smoke green; "
           "IndexNow's run; the changed pages live."),
          ("9. **Do not end the session until the pushes are confirmed on GitHub, or Garrett has said he will not push "
           "now; say plainly at the end which it is.**"), ""]
    return "\n".join(L)


# ═══ PREPARING THE SESSION (outside the box) ════════════════════════════════════════════════════════════════════════
def manifest(work: Path, name: str, header: dict, info: dict, deadline: dt.datetime) -> str:
    return "\n".join([
        f"# The brief session's folder: {name}", "",
        (f"Your hard stop is {deadline:%H:%M} Eastern ({deadline.isoformat(timespec='minutes')}); the job ends the session "
        f"then. Your spend cap is ${header['spend_cap_usd']:.0f} API-equivalent."), "",
        ("- `INSTRUCTIONS.md`: your instructions (read first, all of it). `BRIEF.md`: the brief (its header says what the "
        "gate allows: titles and descriptions it may change, pages it adds or removes)."),
        "- `RULES-folder-CLAUDE.md`: the standing rules for both repositories (each clone has its own CLAUDE.md too).",
        (f"- `moleculefinder-etl/` on branch `{info['branch']}` from GitHub's main {info['etl_base'][:7]}; "
        f"`moleculefinder-web/` on the same branch from {info['web_base'][:7]}."),
        "- `checks.sh`: your checks (`./checks.sh help`). `baseline/`: main's frozen strings.",
        "- What you write at the end: `REPORT.md` and `CHANGES.md` (INSTRUCTIONS.md says their shape).", "",
        f"Titles and descriptions the header allows: {header['titles_limit']}. Pages: "
        + (", ".join(f"{'add' if p.get('add') else 'remove'} {p.get('add') or p.get('remove')} (ruled {p['ruling']})"
                     for p in header["pages"]) or "none") + ".", ""])


def prepare(work: Path, name: str, header: dict, brief_text: str, venv: Path, etl_url: str, web_url: str,
            log=print) -> dict:
    """The job's half, outside the box: fresh clones of GitHub's main on ``brief-<name>``, the environments, the synced
    inputs and a warm pinned build (no network needed in the box), main's web build and frozen strings, the tools."""
    branch = BRANCH.format(name=name)
    if work.exists():
        shutil.rmtree(work)
    (work / "tmp").mkdir(parents=True)
    etl, web = work / "moleculefinder-etl", work / "moleculefinder-web"
    log("── the clones")
    etl_base = fix.clone(etl_url, fix.REAL_ETL, etl, branch, log)
    web_base = fix.clone(web_url, fix.REAL_WEB, web, branch, log)
    env = fix.job_env()
    log("── the ETL environment (uv.lock, dev and walk extras)")
    fix.ensure_venv(etl, venv, log)
    (etl / ".venv").symlink_to(venv)
    py = etl / ".venv" / "bin" / "python3"
    log("── the inputs and a warm pinned build")
    fix._run([str(py), "-m", "moleculefinder_etl.cli", "sync-inputs"], cwd=etl, env=env, timeout=900, log=log)
    fix._run([str(py), "-m", "moleculefinder_etl.cli", "all"], cwd=etl, env=env, timeout=3600, log=log)
    dirty = fix.git(etl, "status", "--porcelain")
    if dirty:
        raise fix.PrepError(f"main's pinned build does not reproduce its committed snapshot ({len(dirty.splitlines())} "
                            f"paths differ, e.g. {dirty.splitlines()[0][3:]}): a person looks first")
    ruff = fix.ruff_count(etl, py)
    log("── the web's packages")
    publish.node_modules(web, log)
    identity = fix.git_identity()
    info = {"day": _now().date().isoformat(), "branch": branch, "etl": str(etl), "web": str(web), "work": str(work),
            "etl_base": etl_base, "web_base": web_base, "ruff_base": ruff, "port": fix.SERVE_PORT, "venv": str(venv),
            "reviews": [], "identity": identity, "line_ids": [], "mode": "brief", "brief": name}
    fix.write_tools(work, venv, info)
    log("── main's web build and its frozen strings")
    r = fix._run([str(work / "checks.sh"), "baseline"], cwd=work, env=fix.session_env({}, work, identity), timeout=3600,
                 log=log, check=False)
    if r.returncode != 0:
        raise fix.PrepError("the baseline (main's build, its frozen strings) failed: "
                            + _short((r.stdout + r.stderr).strip().splitlines()[-1:] or "no output", 300))
    shutil.copy2(PROMPT_FILE, work / "INSTRUCTIONS.md")
    (work / "BRIEF.md").write_text(brief_text)
    rules = MF / "CLAUDE.md"
    if rules.exists():
        (work / "RULES-folder-CLAUDE.md").write_text(rules.read_text())
    return info


# ═══ THE RUN ════════════════════════════════════════════════════════════════════════════════════════════════════════
class Hooks:
    """The heavy and outside parts, replaceable in the tests: preparing, the proof, the session, the gate."""

    def __init__(self, claude: str | None, env: dict, state_dir: Path, log_dir: Path, etl_url: str = fix.ETL_URL,
                 web_url: str = fix.WEB_URL, log=print):
        self.claude, self.env, self.state_dir, self.log_dir = claude, env, state_dir, log_dir
        self.etl_url, self.web_url, self.log = etl_url, web_url, log

    def prepare(self, work: Path, name: str, header: dict, text: str) -> dict:
        return prepare(work, name, header, text, self.state_dir / "brief-venv", self.etl_url, self.web_url, self.log)

    def main_suite(self, dest: Path) -> dict:
        return main_suite(dest, self.etl_url, self.state_dir / "brief-venv", self.log)

    def prove(self, base: Path, header: dict, stamp: str) -> dict:
        return fix.prove_box(self.claude, base, self.state_dir / "brief-venv", self.env,
                             self.log_dir / f"brief-proof-{stamp}.jsonl", header["model"],
                             protected=publish.PROTECTED, budget_usd=PROOF_CAP_USD)

    def session(self, work: Path, info: dict, header: dict, limit_s: float, slog: Path) -> dict:
        deadline = _now() + dt.timedelta(seconds=limit_s)
        (work / "MANIFEST.md").write_text(manifest(work, header["name"], header, info, deadline))
        prompt = (PROMPT_FILE.read_text() + f"\n\nYour folder is {work}. Your hard stop is {deadline:%H:%M} Eastern. "
                  "Start with MANIFEST.md, then BRIEF.md.\n")
        cmd = fix.command(self.claude, prompt, work, Path(info["venv"]), header["model"], MAX_TURNS, header.get("effort"),
                          protected=publish.PROTECTED, budget_usd=header["spend_cap_usd"])
        return chem.run_session(cmd, work, fix.session_env(self.env, work, info["identity"]), slog, limit_s)

    def gate(self, cand: dict, out: Path, briefs: Path, no_push: bool) -> dict:
        return publish.run(cand, out=out, briefs=briefs, state_dir=self.state_dir, no_push=no_push,
                           own_locks=OWN_LOCKS, ops=publish.Ops(self.state_dir, self.log_dir, self.log),
                           urls={"etl": self.etl_url, "web": self.web_url},
                           hard_end=(JOB_STARTED + dt.timedelta(seconds=JOB_LIMIT_S - 600)).astimezone(ET), log=self.log)


def session_words(s: dict, limit_s: float, cap: float) -> tuple[str, str]:
    st, words = chem.session_state(s, limit_s)
    if s.get("started") and not s.get("timed_out") and (
            "budget" in str(s.get("subtype") or "").lower() or float(s.get("cost_usd") or 0) >= cap):
        return "stopped", f"stopped at the spend cap (${cap:.0f}; spent ${float(s.get('cost_usd') or 0):.2f})"
    return st, words


def heartbeat(out: Path, state: str, verdict: str, rc: int, extra: dict | None = None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    d = {"time": _now().isoformat(timespec="seconds"), "state": state, "verdict": verdict, "exit": rc, **(extra or {})}
    (out / f"{NAME}-last-run.json").write_text(json.dumps(d, indent=1, ensure_ascii=False, default=str) + "\n")


def finalize(briefs: Path, name: str, verdict: str, reasons: list[str], report_text: str | None) -> Path:
    done = briefs / "done"
    rep = done / f"{name}-REPORT.md"
    rep.write_text(rewrite_status(report_text, verdict, reasons))
    return rep


def run(briefs: Path = BRIEFS, out: Path = DEFAULT_OUT, state_dir: Path = DEFAULT_STATE, log_dir: Path = DEFAULT_LOGS,
        hooks: Hooks | None = None, env: dict | None = None, wait: bool = True, no_push: bool = False,
        mail_now: bool = True, send=None, now_fn=_now, sleep=time.sleep, last_start: dt.time = LAST_START,
        time_limit: float = TIME_LIMIT_S, quiet_fn=None, work_root: Path | None = None, cowork_refresh: bool = True,
        log=print) -> dict:
    """One firing of the job. Returns what it did (also in the heartbeat ``trust-reports/briefs-last-run.json``)."""
    ensure(briefs)
    env = env or {}
    now = now_fn()
    day = now.date()
    quiet_fn = quiet_fn or (lambda t: start_reasons(t, state_dir, briefs))

    def stop(state: str, verdict: str, rc: int = 0, extra: dict | None = None) -> dict:
        heartbeat(out, state, verdict, rc, extra)
        log(verdict)
        return {"state": state, "verdict": verdict, **(extra or {})}

    s = publish.stop_reason(briefs)
    if s:
        return stop("stopped", f"VERDICT: nothing started: {s}")
    lock = state_dir / LOCK
    state_dir.mkdir(parents=True, exist_ok=True)
    try:
        lock.mkdir()
    except FileExistsError:
        if fix.chem_pid_alive(lock / "pid"):
            return stop("busy", "VERDICT: nothing started: another brief runner is running")
        shutil.rmtree(lock, ignore_errors=True)
        lock.mkdir()
    (lock / "pid").write_text(str(os.getpid()))
    try:
        # a brief left in running/ by a runner that died (the Mac restarted): it is finished as BLOCKED, never resumed
        for f in sorted((briefs / "running").glob("*.md")):
            name = f.stem
            finalize(briefs, name, "BLOCKED", [("the runner stopped mid-run (the Mac restarted or the job was ended); "
                                               "nothing was published by it")], None)
            shutil.move(str(f), str(briefs / "done" / f.name))
        f = oldest(briefs)
        if not f:
            return stop("nothing", "VERDICT: nothing to run (the inbox is empty)")
        st = started_today(briefs, day)
        if st:
            return stop("waiting", f"VERDICT: nothing started: a brief already started today ({st['name']}, "
                                   f"{st['time'][11:16]}); {f.name} waits for tomorrow", extra={"next": f.name})
        text = f.read_text(errors="replace")
        try:
            header = parse_header(text, day)
        except HeaderError as e:
            name = re.sub(r"[^a-z0-9-]+", "-", f.stem.lower()).strip("-")[:60] or "unnamed"
            shutil.move(str(f), str(briefs / "done" / f"{name}.md"))
            finalize(briefs, name, "BLOCKED", [f"the header is not valid: {e}"], None)
            subj, body = emails_for("BLOCKED", name, day, reasons=[f"the header is not valid: {e}"])
            send_email(subj, body, env, send, log, briefs / "done" / f"{name}-EMAILS.txt", mail_now)
            return stop("blocked", f"VERDICT: BLOCKED {name}: the header is not valid: {e}")
        name = header["name"]
        if (briefs / "done" / f"{name}-REPORT.md").exists():
            shutil.move(str(f), str(briefs / "done" / f"{name}-{now:%H%M%S}-duplicate.md"))
            return stop("blocked", f"VERDICT: BLOCKED {name}: a brief of that name already ran (its report is in done/); "
                                   "the file was moved aside")
        # rule 6 at the start; wait (spending nothing) until LAST_START
        said = None
        while True:
            t = now_fn()
            why = quiet_fn(t)
            if not why:
                break
            if not wait:
                log("not quiet (a rehearsal goes on): " + "; ".join(why))
                break
            if t.time() > last_start:
                verdict = (f"VERDICT: nothing started: not quiet by {last_start:%H:%M} ({'; '.join(why)}); "
                           f"{f.name} stays in the inbox")
                sessions = [r for r in why if publish.parse_session_reason(r)]
                if not sessions:
                    return stop("did not start", verdict, 3)
                # brief PASTED-1 line 7 (2026-12-20): a session still counted as working at LAST_START is named to
                # Garrett (an ACTION email: its pid and folder, and what keeps it counted) and to Cowork (the
                # heartbeat's "sessions", which cowork.brief_items reads into COWORK-TODAY.md)
                subj, body = emails_for("DID NOT START", name, day, reasons=why, at=last_start)
                sent = send_email(subj, body, env, send, log, None, mail_now)
                return stop("did not start", verdict, 3,
                            {"name": name, "reason": f"a Claude Code session was still working at {last_start:%H:%M}: "
                                                     + "; ".join(sessions),
                             "sessions": [publish.parse_session_reason(r) for r in sessions], "emails": [sent]})
            if why != said:
                log("waiting: " + "; ".join(why))
                said = why
            sleep(publish.POLL_S)
        # main first (HOUSEKEEPING-1 line 4): a red main starts nothing and does not use the day's one start
        root = work_root or (state_dir / "brief-work")
        hooks = hooks or Hooks(chem.find_claude(None), env, state_dir, log_dir, log=log)
        suite = hooks.main_suite(root / f"{day.isoformat()}-main-suite")
        if not suite.get("passed"):
            saved = save_main_output(suite, out, now_fn())
            why = main_red_words(suite) + (f"; the full output: {saved}" if saved else "")
            subj, body = emails_for("MAIN RED", name, day, reasons=[why])
            sent = send_email(subj, body, env, send, log, None, mail_now)
            return stop("did not start", f"VERDICT: BLOCKED {name}, nothing started: {why}; {f.name} stays in the inbox "
                                         "and today's start is not used", 3,
                        {"name": name, "main": {**{k: suite.get(k) for k in ("sha", "failed", "summary", "error")}, "output_file": saved},
                         "emails": [sent], "reason": why})
        started = now_fn()
        record_start(briefs, day, name, started)
        running = briefs / "running" / f"{name}.md"
        shutil.move(str(f), str(running))
        sink = briefs / "done" / f"{name}-EMAILS.txt"
        subj, body = emails_for("started", name, day, title=brief_title(text))
        sent = [send_email(subj, body, env, send, log, sink, mail_now)]
        stamp = started.strftime("%Y%m%d-%H%M%S")
        fix.clear_old(root, day)
        work = root / f"{day.isoformat()}-{name}"
        verdict, reasons, report_text, changes_text, extra = "BLOCKED", [], None, None, {}
        try:
            info = hooks.prepare(work, name, header, text)
            proof = hooks.prove(root / f"{day.isoformat()}-{name}-box-proof", header, stamp)
            (briefs / "done" / f"{name}-box-proof.json").write_text(json.dumps(proof, indent=1, default=str) + "\n")
            extra["proof"] = {"holds": proof.get("holds"), "failed": [k for k, v in (proof.get("checks") or {}).items() if not v],
                              "cost_usd": proof.get("cost_usd")}
            if not proof.get("holds"):
                raise fix.PrepError("the box did not hold, so the session was not started: "
                                    + "; ".join(extra["proof"]["failed"][:5]))
            slog = log_dir / f"brief-session-{stamp}.jsonl"
            s = hooks.session(work, info, header, time_limit, slog)
            s_state, words = session_words(s, time_limit, header["spend_cap_usd"])
            extra.update({"session": words, "cost_usd": round(float(s.get("cost_usd") or 0) + float(proof.get("cost_usd") or 0), 2),
                          "turns": s.get("turns"), "log": str(slog),
                          "refused": [_short(f"{d.get('tool_name')} {json.dumps(d.get('tool_input'))}", 160)
                                      for d in s.get("denials") or []][:30]})
            report_text = (work / "REPORT.md").read_text(errors="replace") if (work / "REPORT.md").exists() else None
            changes_text = (work / "CHANGES.md").read_text(errors="replace") if (work / "CHANGES.md").exists() else ""
            (briefs / "done" / f"{name}-CHANGES.md").write_text(changes_text)
            globs = fix.protected_globs(work, publish.PROTECTED)
            audits = {repo: fix.branch_audit(work / f"moleculefinder-{repo}", info[f"{repo}_base"], info["branch"], globs,
                                             info["identity"]) for repo in ("etl", "web")}
            extra["audits"] = {r: {"commits": len(a["commits"]), "problems": a["problems"], "tip": a["tip"]} for r, a in audits.items()}
            breach = [f"{r}: {p}" for r, a in audits.items() for p in a["problems"]
                      if not p.startswith("a protected file changed")]
            status = session_status(report_text)
            if s_state != "finished":                       # over its time or spend cap: BLOCKED, whatever it wrote
                reasons = [f"the session {words}"]
            elif breach:
                reasons = ["the job's own look at the branches found: " + "; ".join(breach)[:400]]
            elif status is None:
                reasons = ["the session wrote no REPORT.md whose first line is a STATUS"]
            elif status == "NEEDS A RULING":
                verdict, reasons = "HELD", ["the session needs a ruling: " + session_why(report_text)]
            elif status == "BLOCKED":
                reasons = ["the session reported BLOCKED: " + session_why(report_text)]
            elif not any(a["commits"] for a in audits.values()):
                reasons = ["the session said READY but committed nothing"]
            else:
                cand = {"kind": "brief", "name": name, "branch": info["branch"], "header": header,
                        "changes": changes_text, "brief": text, "session_says": f"STATUS: {status}"}
                for repo in ("etl", "web"):
                    if audits[repo]["commits"]:
                        cand[repo] = {"src": str(work / f"moleculefinder-{repo}"), "ref": info["branch"]}
                g = hooks.gate(cand, briefs / "done", briefs, no_push)
                verdict, reasons = g["verdict"], list(g.get("reasons") or [])
                extra["gate"] = {"verdict": verdict, "record": str(briefs / "done" / f"{name}-GATE.md")}
            if verdict in ("HELD", "BLOCKED") and any(a["commits"] for a in audits.values()):
                made = {}
                for repo, a in audits.items():
                    if a["commits"]:
                        dest = briefs / "done" / f"{name}-{repo}.bundle"
                        fix._run(["git", "bundle", "create", str(dest), f"{a['base']}..{info['branch']}"],
                                 cwd=work / f"moleculefinder-{repo}")
                        made[repo] = str(dest)
                acc = briefs / "done" / f"{name}-ACCEPT.md"
                acc.write_text(accept_brief(name, info["branch"], made, {r: a["base"] for r, a in audits.items()},
                                            verdict, reasons, briefs / "done"))
                extra["accept"] = str(acc)
        except (fix.PrepError, subprocess.SubprocessError, OSError, publish.GateError) as e:
            verdict, reasons = "BLOCKED", [f"preparing or running the session failed: {_short(e, 400)}"]
        finally:
            if work.exists():
                extra["build_output_deleted"] = clear_build_output(work)
                fix.tidy(work)
        rep = finalize(briefs, name, verdict, reasons, report_text)
        if extra.get("refused"):
            with open(rep, "a") as fh:
                fh.write("\n## What the harness refused the session (its own record)\n\n"
                         + "\n".join(f"- {x}" for x in extra["refused"]) + "\n")
        shutil.move(str(running), str(briefs / "done" / f"{name}.md"))
        kind = verdict if verdict in ("DEPLOYED", "WOULD DEPLOY", "HELD", "BLOCKED", "REVERTED") else "BLOCKED"
        subj, body = emails_for(kind, name, day, title=brief_title(text), report=report_text, reasons=reasons,
                                accept=extra.get("accept"))
        sent.append(send_email(subj, body, env, send, log, sink, mail_now))
        res = stop("ran", f"VERDICT: {verdict} {name}" + (f": {_short('; '.join(reasons), 300)}" if reasons else ""),
                   0, {"name": name, "report": str(rep), "emails": sent, **{k: v for k, v in extra.items() if k != "refused"}})
        return res
    finally:
        shutil.rmtree(lock, ignore_errors=True)
        if cowork_refresh:
            r = cowork.refresh(out, "the brief runner", state_dir=state_dir)
            if r.get("error"):
                log(f"COWORK-TODAY.md was not written ({r['error']})")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mfetl review briefs", description=__doc__.split("\n\n")[0])
    p.add_argument("--briefs", type=Path, default=BRIEFS, help="the briefs folder (inbox/, running/, done/, STOP)")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="the trust reports folder (COWORK-TODAY.md, the heartbeat)")
    p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    p.add_argument("--log-dir", type=Path, default=DEFAULT_LOGS)
    p.add_argument("--env-file", type=Path, default=None, help="the ETL's .env (the mail key; a login token if set)")
    p.add_argument("--claude", default=None)
    p.add_argument("--prove", action="store_true", help="only prove the brief session's box (a short session)")
    p.add_argument("--check-header", type=Path, default=None, help="read one brief's header and say whether it is valid")
    p.add_argument("--no-wait", action="store_true", help="start now: no wait for quiet (a rehearsal)")
    p.add_argument("--no-push", action="store_true", help="the gate pushes nothing: it says each step it would take")
    p.add_argument("--no-mail", action="store_true", help="emails to the log and done/<name>-EMAILS.txt, never sent")
    p.add_argument("--no-cowork", action="store_true", help="do not rewrite COWORK-TODAY.md (a rehearsal)")
    p.add_argument("--time-limit", type=float, default=TIME_LIMIT_S)
    p.add_argument("--etl-url", default=fix.ETL_URL)
    p.add_argument("--web-url", default=fix.WEB_URL)
    a = p.parse_args(argv)
    if a.check_header:
        try:
            print(json.dumps(parse_header(a.check_header.read_text()), indent=1))
            return 0
        except HeaderError as e:
            print(f"NOT VALID: {e}")
            return 2
    env = chem.read_env(a.env_file)
    claude = chem.find_claude(a.claude)
    if a.prove:
        if not claude:
            print("THE BOX COULD NOT BE PROVED: Claude Code is not installed where the job looks")
            return 2
        venv = a.state_dir / "brief-venv"
        if not (venv / "bin" / "python3").exists():
            fix.ensure_venv(ROOT, venv, print)
        stamp = _now().strftime("%Y%m%d-%H%M%S")
        h = Hooks(claude, env, a.state_dir, a.log_dir)
        pr = h.prove(a.state_dir / "brief-work" / f"{_now().date().isoformat()}-box-proof", {"model": "opus"}, stamp)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / f"briefs-box-proof-{_now().date().isoformat()}.json").write_text(json.dumps(pr, indent=1, default=str) + "\n")
        for k, v in pr["checks"].items():
            print(f"{'PASS' if v else 'FAIL'}  {k}")
        print(f"cost ${pr.get('cost_usd') or 0:.2f}, {pr.get('turns')} turns, {pr.get('seconds')} s")
        print("THE BOX HOLDS" if pr["holds"] else "THE BOX DID NOT HOLD")
        return 0 if pr["holds"] else 2
    if not claude:
        heartbeat(a.out, "could not run", "VERDICT: COULD NOT RUN: Claude Code (claude) is not installed where the job looks", 2)
        return 2
    hooks = Hooks(claude, env, a.state_dir, a.log_dir, a.etl_url, a.web_url)
    d = run(briefs=a.briefs, out=a.out, state_dir=a.state_dir, log_dir=a.log_dir, hooks=hooks, env=env, wait=not a.no_wait,
            no_push=a.no_push, mail_now=not a.no_mail, time_limit=a.time_limit, cowork_refresh=not a.no_cowork)
    return {"did not start": 3, "could not run": 2}.get(d.get("state"), 0)


if __name__ == "__main__":
    sys.exit(main())
