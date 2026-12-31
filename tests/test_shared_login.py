"""Two Claude Code sessions run at once on one login (Garrett's ruling, 2026-12-24; brief ../PASTED-5-WAIT-ON-OTHER-SITE-PROMPT.md).

No MoleculeFinder job waits for another site's process. What the two share is the usage allowance, so a limit reached in
any session, the box's proof included, ends that job as a failed session does, with the reason said.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from moleculefinder_etl.review import checker, fix, mail
from moleculefinder_etl.review import chemistry as chem
from tests.test_review_fix import DAY, FACTS_KEY, qline, report, write_queue

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "mac" / "trust-review.sh"
#: a limit as Claude Code reports it: the API's own words, and the subscription's
LIMITS = [{"is_error": True, "subtype": "error_during_execution", "result_text": "Claude AI usage limit reached|1764000000"},
          {"is_error": True, "subtype": "success", "result_text": "You've hit your session limit · resets 9pm"},
          {"is_error": True, "subtype": "success", "result_text": "You've hit your weekly limit"}]
LIMIT_SAID = "the Claude usage limit was reached"


@pytest.fixture
def other_sites_agent(tmp_path):
    """A live process whose command line names scripts/daily_fix.py, as ThePatentFinder's does (and as any of its
    sessions does whose instructions mention the file). Stopped by its own id."""
    script = tmp_path / "other-site" / "scripts" / "daily_fix.py"
    script.parent.mkdir(parents=True)
    script.write_text("import time\ntime.sleep(120)\n")
    proc = subprocess.Popen([sys.executable, str(script)])
    yield proc
    proc.terminate()
    proc.wait(timeout=30)


def _stub_job(tmp_path: Path, review: str) -> dict:
    """The job's own checkout and Python as stand-ins (no network): the review is a module that only says it started."""
    state, out, logs, origin = (tmp_path / n for n in ("state", "out", "logs", "origin"))
    package = origin / "moleculefinder_etl" / "review"
    package.mkdir(parents=True)
    (origin / "moleculefinder_etl" / "__init__.py").write_text("")
    (package / "__init__.py").write_text("")
    (package / f"{review}.py").write_text(
        "import sys\nfrom pathlib import Path\n(Path(sys.argv[sys.argv.index('--out') + 1]) / 'started').write_text('yes')\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null",
           "-c", "commit.gpgsign=false"]
    for c in (["init", "--quiet", "-b", "main"], ["add", "-A"], ["commit", "--quiet", "-m", "stub"]):
        subprocess.run(git + c, cwd=origin, check=True, capture_output=True)
    state.mkdir()
    subprocess.run(["git", "clone", "--quiet", str(origin), str(state / ("briefs-checkout" if review == "briefs" else "trust-checkout"))], check=True, capture_output=True)
    py = state / "venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    return {**os.environ, "MF_TRUST_STATE_DIR": str(state), "MF_TRUST_OUT": str(out), "MF_TRUST_LOG_DIR": str(logs),
            "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1"}


@pytest.mark.parametrize("review", ["checker", "fix", "briefs"])
def test_the_step_starts_while_another_site_s_agent_runs(tmp_path, other_sites_agent, review):
    env = _stub_job(tmp_path, review)
    r = subprocess.run(["/bin/bash", str(SCRIPT), review], env=env, capture_output=True, text=True, timeout=180, check=False)
    logged = "".join(p.read_text() for p in (tmp_path / "logs").glob("*.log"))
    assert other_sites_agent.poll() is None                                    # it was running the whole time
    assert r.returncode == 0, logged
    assert (tmp_path / "out" / "started").exists() and "waiting:" not in logged


def test_another_site_s_process_is_not_one_of_the_jobs_holding_the_mac(tmp_path, other_sites_agent):
    assert fix.busy(tmp_path) is None
    (tmp_path / "news.lock").mkdir()                                           # MoleculeFinder's own still count
    (tmp_path / "news.lock" / "pid").write_text(str(os.getpid()))
    assert fix.busy(tmp_path) == "the news job"


@pytest.mark.parametrize("limit", LIMITS)
def test_a_usage_limit_is_said_as_a_usage_limit(limit):
    assert chem.session_state({"started": True, **limit}, 60) == ("stopped", f"stopped: {LIMIT_SAID} (not retried)")


@pytest.mark.parametrize("limit", LIMITS)
@pytest.mark.parametrize("which", ["fix", "chemistry", "checker"])
def test_a_usage_limit_during_the_box_proof_is_the_first_thing_the_failed_proof_says(tmp_path, monkeypatch, which, limit):
    monkeypatch.setattr(chem, "run_session", lambda *a, **k: {"started": True, **limit})
    venv = tmp_path / "venv"
    venv.mkdir()
    base, log = tmp_path / "proof", tmp_path / "proof.jsonl"
    if which == "fix":
        pr = fix.prove_box("claude", base, venv, {}, log)
    elif which == "chemistry":
        pr = chem.prove_box("claude", base, {}, log)
    else:
        pr = checker.prove_box("claude", base, {}, log)
    failed = [k for k, v in pr["checks"].items() if not v]
    assert not pr["holds"] and LIMIT_SAID in failed[0]                         # every caller names the first failed checks


def test_a_proof_that_was_not_limited_says_nothing_of_a_limit():
    assert chem.limit_first({"is_error": False, "result_text": "STEP 1: DONE"}, {"a": True}) == {"a": True}


def test_a_fix_session_the_usage_limit_stops_says_so_in_its_report_and_the_morning_email(tmp_path, monkeypatch):
    out = tmp_path / "reports"
    out.mkdir()
    write_queue(out, qline("2026-11-30", "facts", FACTS_KEY))
    report(out, "facts", "2026-12-01", {FACTS_KEY: {}})
    info = {"branch": "trust-fix-x", "etl_base": "a" * 7, "web_base": "b" * 7, "identity": ("t", "t@example.invalid")}

    def prepare(work, *a, **k):
        work.mkdir(parents=True)
        return info

    monkeypatch.setattr(fix.chem, "find_claude", lambda *_: "claude")
    monkeypatch.setattr(fix, "prepare", prepare)
    monkeypatch.setattr(fix, "clear_port", lambda *a, **k: {"stopped": [], "problem": None})     # never the Mac's real port
    monkeypatch.setattr(fix, "prove_box", lambda *a, **k: {"holds": True, "checks": {}, "cost_usd": 0.05})
    monkeypatch.setattr(fix, "manifest", lambda *a, **k: "")
    monkeypatch.setattr(fix.chem, "run_session", lambda *a, **k: {"started": True, **LIMITS[0]})
    monkeypatch.setattr(fix, "protected_globs", lambda *a, **k: [])
    monkeypatch.setattr(fix, "branch_audit",
                        lambda repo, base, *a: {"base": base, "tip": base, "commits": [], "problems": []})
    d = fix.run(out=out, day=DAY, state_dir=tmp_path / "state", log_dir=tmp_path / "logs", wait=False,
                log=lambda *_: None)
    assert LIMIT_SAID in d["verdict"]
    assert LIMIT_SAID in (out / f"fix-{DAY.isoformat()}.md").read_text()
    hb = json.loads((out / "fix-last-run.json").read_text())
    assert hb["state"] == "ran" and LIMIT_SAID in hb["reason"]
    line = mail.fix_line(out, dt.date.fromisoformat(hb["time"][:10]))
    assert LIMIT_SAID in line["text"]
