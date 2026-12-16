"""The Mac mini's trust-review jobs (scripts/mac/trust-review.sh and its launchd files; drawing truth 2026-11-27,
one fact on every surface 2026-11-27, which made the drawing job's script the shared one).

They must never get in another job's way: each its own lock only, the review run as a module that the weekly refresh's
"another build?" check cannot mistake for a build, a wait (never a step on) while the weekly refresh or the news job
runs, and "did not run" recorded when the wait runs out. They write nothing but the report folder, and hold no key.
"""
from __future__ import annotations

import json
import os
import plistlib
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "mac" / "trust-review.sh"
WEEKLY = ROOT / "scripts" / "mac" / "weekly-refresh.sh"
JOBS = {"drawings": {"Hour": 6, "Minute": 30}, "facts": {"Hour": 6, "Minute": 45}, "findings": {"Hour": 6, "Minute": 55},
        "sources": {"Hour": 8, "Minute": 15},
        "walk": [{"Hour": 7, "Minute": 5}, {"Weekday": 2, "Hour": 9, "Minute": 0}],
        "chemistry": [{"Weekday": 2, "Hour": 10, "Minute": 30}],
        "checker": {"Hour": 11, "Minute": 50}, "fix": {"Hour": 12, "Minute": 30}}


def _code(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


CODE = _code(SCRIPT.read_text())


@pytest.mark.parametrize("review", sorted(JOBS))
def test_each_job_starts_daily_from_main_and_runs_the_shared_script(review):
    p = plistlib.loads((ROOT / "scripts" / "mac" / f"com.137finder.moleculefinder.trust-{review}.plist").read_bytes())
    assert p["Label"] == f"com.137finder.moleculefinder.trust-{review}"
    assert p["StartCalendarInterval"] == JOBS[review]
    cmd = p["ProgramArguments"][-1]
    assert "origin/main:$S" in cmd and 'show main:$S' in cmd and "S=scripts/mac/trust-review.sh" in cmd
    assert f'F="$D/trust-review-{review}.sh"' in cmd                   # each job its own copy of the script
    assert cmd.rstrip().endswith(f'exec /bin/bash "$F" {review}')
    assert p["StandardOutPath"].endswith(f"launchd-trust-{review}.log")


def test_the_facts_job_is_clear_of_the_news_slot_and_after_the_drawing_job():
    assert (JOBS["facts"]["Hour"], JOBS["facts"]["Minute"]) > (JOBS["drawings"]["Hour"], JOBS["drawings"]["Minute"])
    assert JOBS["facts"]["Hour"] * 60 + JOBS["facts"]["Minute"] <= 7 * 60 + 50 - 60   # an hour before 07:50


def test_the_findings_job_takes_origin_mains_script_only_once_it_names_the_review():
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-findings.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *findings)"' in cmd                         # origin/main's copy predates the review until the push


def test_the_findings_job_follows_the_facts_job_and_is_clear_of_the_news_slot():
    at = lambda r: JOBS[r]["Hour"] * 60 + JOBS[r]["Minute"]
    assert at("findings") > at("facts") + 5                       # the facts review's Tuesday full read: about 5.3 min
    assert at("findings") <= 7 * 60 + 50 - 30                     # half an hour before 07:50 (it takes about half a minute)


def test_the_source_job_runs_after_the_news_job_and_takes_origin_mains_script_only_once_it_names_it():
    at = JOBS["sources"]["Hour"] * 60 + JOBS["sources"]["Minute"]
    assert 7 * 60 + 50 + 15 <= at < 9 * 60                        # clear of the 07:50 news slot by 15 minutes or more
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-sources.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *sources)"' in cmd
    assert 'CACHE_ARG=(--cache "$STATE_DIR/trust-sources-cache")' in CODE and "raw_cache" not in CODE


def test_the_review_runs_as_a_module_the_weekly_build_check_never_matches():
    m = re.search(r"pgrep -f '([^']+)'", WEEKLY.read_text())
    assert m, "the weekly refresh's check for another build moved"
    run = next(line for line in CODE.splitlines() if '" -m "moleculefinder_etl.review.' in line)
    assert run.lstrip().startswith('"$PY" -m') and 'PY="$VENV/bin/python"' in CODE and 'PY="$WALK_VENV/bin/python"' in CODE
    assert '-m "moleculefinder_etl.review.$REVIEW"' in run
    for review in JOBS:
        assert not re.search(m.group(1), run.replace("$REVIEW", review))
    assert "mfetl" not in CODE and "moleculefinder_etl.cli" not in CODE


def test_it_names_only_the_known_reviews():
    for review in JOBS:
        assert re.search(rf"^\s*{review}\)", CODE, re.MULTILINE), review
    r = subprocess.run(["/bin/bash", str(SCRIPT), "everything"], capture_output=True, text=True, timeout=30,
                       check=False)
    assert r.returncode == 2 and "usage" in r.stderr


def test_it_takes_only_its_own_lock_and_waits_for_the_others():
    assert 'LOCK="$STATE_DIR/trust-$REVIEW.lock"' in CODE
    assert re.search(r'mkdir "\$LOCK"', CODE)
    for other in ("WEEKLY_LOCK", "NEWS_LOCK"):
        assert f'cat "${other}/pid"' in CODE
        assert not re.search(rf'(mkdir|rm -rf|>) *"?\${other}', CODE), f"it must never take or clear {other}"
    assert 'WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-3600}"' in CODE


def test_it_reads_only():
    for word in ("git push", "git commit", "gh ", "with_keys.py", "osascript", "curl ", "raw_cache"):
        assert word not in CODE, word
    assert "SUPABASE_URL= SUPABASE_SERVICE_KEY= SUPABASE_DB_URL=" in CODE


@pytest.mark.parametrize("review", sorted(JOBS))
def test_a_job_that_holds_the_mac_past_the_wait_means_did_not_run(tmp_path, review):
    state, out, logs = tmp_path / "state", tmp_path / "out", tmp_path / "logs"
    (state / "running.lock").mkdir(parents=True)
    (state / "running.lock" / "pid").write_text(str(os.getpid()))       # a live pid: the weekly refresh "runs"
    env = {**os.environ, "MF_TRUST_STATE_DIR": str(state), "MF_TRUST_OUT": str(out), "MF_TRUST_LOG_DIR": str(logs),
           "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1"}
    r = subprocess.run(["/bin/bash", str(SCRIPT), review], env=env, capture_output=True, text=True, timeout=60,
                       check=False)
    assert r.returncode == 3
    hb = json.loads((out / f"{review}-last-run.json").read_text())
    assert hb["state"] == "did not run" and hb["exit"] == 3 and "the weekly refresh" in hb["reason"]
    assert (state / "running.lock" / "pid").exists()                     # the other job's lock untouched
    assert not (state / f"trust-{review}.lock").exists()                 # its own released
    assert not (state / "trust-checkout").exists()                       # it fetched nothing
    log = next(logs.glob(f"trust-{review}-*.log")).read_text()
    assert "DID NOT RUN" in log


def test_the_walk_runs_daily_before_the_news_slot_and_its_tuesday_read_inside_the_hour():
    from moleculefinder_etl.review import walk
    daily, tuesday = JOBS["walk"]
    at = daily["Hour"] * 60 + daily["Minute"]
    assert at > JOBS["findings"]["Hour"] * 60 + JOBS["findings"]["Minute"]            # after the findings review
    assert at + walk.DAILY_BUDGET_S / 60 + 5 <= 7 * 60 + 35                            # it ends before 07:35
    t = tuesday["Hour"] * 60 + tuesday["Minute"]
    assert tuesday["Weekday"] == 2 and t >= JOBS["sources"]["Hour"] * 60 + JOBS["sources"]["Minute"] + 30
    assert t + walk.LARGER_BUDGET_S / 60 + 10 <= 13 * 60 + 50 - 15                    # far from the 13:50 news slot
    assert walk.LARGER_BUDGET_S + 6 * 60 <= 3600                                       # the script's hour, with room
    assert walk.FULL_READ_FROM.hour * 60 + walk.FULL_READ_FROM.minute < t             # the 09:00 start is the larger read
    assert at < walk.FULL_READ_FROM.hour * 60 + walk.FULL_READ_FROM.minute           # the 07:05 start is the daily one
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-walk.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *walk)"' in cmd


def test_the_walk_has_its_own_environment_never_the_weekly_jobs():
    assert 'WALK_VENV="$STATE_DIR/walk-venv"' in CODE
    sync = next(line for line in CODE.splitlines() if "uv sync" in line)
    assert "--frozen" in sync and "--extra walk" in sync and "--no-dev" in sync
    assert 'UV_PROJECT_ENVIRONMENT="$WALK_VENV"' in "\n".join(CODE.splitlines()[CODE.splitlines().index(sync) - 1:CODE.splitlines().index(sync) + 1])
    assert 'UV_PROJECT_ENVIRONMENT="$VENV"' not in CODE                               # the weekly job's, never touched
    weekly_sync = next(line for line in WEEKLY.read_text().splitlines() if "uv sync" in line)
    assert "--extra" not in weekly_sync                                               # Monday installs no browser driver


def test_the_lock_pins_the_walks_driver_as_an_extra_only():
    lock = (ROOT / "uv.lock").read_text()
    assert 'exclude-newer = "2026-11-09T14:51:00Z"' in lock                          # the lock's cutoff kept
    assert re.search(r'name = "playwright"\nversion = "1\.64\.1"', lock)
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert 'walk = ["playwright==1.64.1"]' in pyproject
    deps = pyproject.split("dependencies = [", 1)[1].split("]", 1)[0]
    assert "playwright" not in deps                                                   # never a main dependency


# ── the weekly chemistry read (review 7, 2026-11-29) ─────────────────────────────────────────────────────────────
def test_the_chemistry_read_runs_tuesday_after_the_walks_larger_read_and_the_email_and_ends_before_the_news_slot():
    from moleculefinder_etl.review import chemistry, mail, walk
    (when,) = JOBS["chemistry"]
    at = when["Hour"] * 60 + when["Minute"]
    assert when["Weekday"] == 2                                                          # Tuesday, the day after the refresh
    assert at >= 9 * 60 + walk.LARGER_BUDGET_S / 60 + 10                                 # after the walk's larger read
    assert at > mail.SEND_TUESDAY.hour * 60 + mail.SEND_TUESDAY.minute                    # after the Tuesday email
    assert at + chemistry.TIME_LIMIT_S / 60 + 15 <= 13 * 60 + 50 - 15                     # its session ends long before 13:50
    assert chemistry.TIME_LIMIT_S + 15 * 60 <= 5400                                       # the script's limit holds it all
    assert re.search(r"^\s*chemistry\) NEXT_START=\"next Tuesday 10:30\"; LIMIT_SECONDS=5400", CODE, re.MULTILINE)
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-chemistry.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *chemistry)"' in cmd


def test_the_chemistry_read_waits_two_hours_and_for_every_other_review_too():
    assert 'WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-7200}"' in CODE
    assert 'others="drawings facts findings sources walk mail"' in CODE and "for other in $others; do" in CODE
    assert 'CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")' in CODE
    assert 'if [ "$REVIEW" = walk ] || [ "$REVIEW" = chemistry ] || [ "$REVIEW" = checker ]; then' in CODE   # the walk's Python (Playwright)


def test_the_chemistry_read_waits_while_another_review_runs_then_did_not_run(tmp_path):
    state, out, logs = tmp_path / "state", tmp_path / "out", tmp_path / "logs"
    (state / "trust-walk.lock").mkdir(parents=True)
    (state / "trust-walk.lock" / "pid").write_text(str(os.getpid()))    # the walk "runs"
    env = {**os.environ, "MF_TRUST_STATE_DIR": str(state), "MF_TRUST_OUT": str(out), "MF_TRUST_LOG_DIR": str(logs),
           "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1"}
    r = subprocess.run(["/bin/bash", str(SCRIPT), "chemistry"], env=env, capture_output=True, text=True, timeout=60, check=False)
    assert r.returncode == 3
    hb = json.loads((out / "chemistry-last-run.json").read_text())
    assert hb["state"] == "did not run" and "the walk review" in hb["reason"] and "next Tuesday 10:30" in hb["reason"]
    assert (state / "trust-walk.lock" / "pid").exists()
    # the other reviews never wait for it: only the two agents (the chemistry read, the fix agent) read the other reviews' locks
    assert ('if [ "$REVIEW" = chemistry ] || [ "$REVIEW" = checker ] || [ "$REVIEW" = fix ] || [ "$REVIEW" = briefs ]; then'
            in CODE)                                                       # the brief runner too (AUTOMATION-1)
    assert "trust-chemistry.lock" not in CODE


def test_the_fix_agent_runs_daily_after_the_reviews_the_email_and_thepatentfinders_agent():
    from moleculefinder_etl.review import fix, mail
    at = JOBS["fix"]["Hour"] * 60 + JOBS["fix"]["Minute"]
    assert at > mail.SEND_TUESDAY.hour * 60 + mail.SEND_TUESDAY.minute                  # after every morning email
    assert at > 11 * 60                                                                   # after ThePatentFinder's 11:00 agent
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-fix.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *fix)"' in cmd
    assert re.search(r'^\s*fix\)\s+NEXT_START="12:30 tomorrow"; LIMIT_SECONDS=50400', CODE, re.MULTILINE)
    assert fix.JOB_LIMIT_S == 50400                                    # the gate's hard end is the script's own limit
    # the script's own limit holds the longest day: waiting to 16:50, then preparing, 2 hours and the report, then the
    # publish gate (AUTOMATION-1 C), which starts no wait it could not end before the limit
    assert (16 * 60 + 50 - at) * 60 + fix.PREP_ESTIMATE_S + fix.TIME_LIMIT_S + fix.POST_S + 3 * 3600 <= 50400


def test_the_fix_agent_waits_for_every_review_the_chemistry_read_and_thepatentfinders_agent():
    assert '[ "$REVIEW" = fix ] && others="$others chemistry checker briefs"' in CODE
    assert "pgrep -f 'scripts/daily_fix\\.py'" in CODE
    assert '[ "$REVIEW" = fix ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")' in CODE
    assert re.search(r'3\) \{ \[ "\$REVIEW" = fix \] \|\| \[ "\$REVIEW" = briefs \]; \}', CODE)       # its "did not run" is exit 3


def test_the_fix_agent_waits_while_the_chemistry_read_runs_then_did_not_run(tmp_path):
    state, out, logs = tmp_path / "state", tmp_path / "out", tmp_path / "logs"
    (state / "trust-chemistry.lock").mkdir(parents=True)
    (state / "trust-chemistry.lock" / "pid").write_text(str(os.getpid()))
    env = {**os.environ, "MF_TRUST_STATE_DIR": str(state), "MF_TRUST_OUT": str(out), "MF_TRUST_LOG_DIR": str(logs),
           "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1"}
    r = subprocess.run(["/bin/bash", str(SCRIPT), "fix"], env=env, capture_output=True, text=True, timeout=60, check=False)
    assert r.returncode == 3
    hb = json.loads((out / "fix-last-run.json").read_text())
    assert hb["state"] == "did not run" and "the chemistry review" in hb["reason"] and "12:30 tomorrow" in hb["reason"]


# ── the chemistry checker (TRUST-11A, 2026-12-06) ─────────────────────────────────────────────────────────────────
def test_the_checker_runs_after_the_chemistry_read_and_before_the_fix_gate_clear_of_the_news_slots():
    from moleculefinder_etl.review import checker
    at = lambda r: (JOBS[r][0] if isinstance(JOBS[r], list) else JOBS[r])["Hour"] * 60 + (JOBS[r][0] if isinstance(JOBS[r], list) else JOBS[r])["Minute"]
    assert at("chemistry") < at("checker") < at("fix") and at("checker") > 11 * 60          # after ThePatentFinder's 11:00 agent
    assert at("checker") >= 7 * 60 + 50 + 15 and at("checker") + checker.TIME_LIMIT_S / 60 + 10 <= 13 * 60 + 50 - 15
    assert re.search(r'^\s*checker\)\s+NEXT_START="11:50 tomorrow"; LIMIT_SECONDS=3600', CODE, re.MULTILINE)
    assert checker.TIME_LIMIT_S + 2 * checker.PROOF_TIME_S <= 3600
    cmd = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-checker.plist").read_bytes())["ProgramArguments"][-1]
    assert 'grep -q "^ *checker)"' in cmd
    assert '[ "$REVIEW" = checker ] && others="$others chemistry"' in CODE
    assert '{ [ "$REVIEW" = fix ] || [ "$REVIEW" = checker ] || [ "$REVIEW" = briefs ]; } && pgrep' in CODE


def test_the_checker_waits_while_the_chemistry_read_runs_and_the_fix_gate_waits_for_the_checker(tmp_path):
    for review, lock, words in (("checker", "trust-chemistry.lock", "the chemistry review"), ("fix", "trust-checker.lock", "the checker review")):
        state, out, logs = tmp_path / review / "state", tmp_path / review / "out", tmp_path / review / "logs"
        (state / lock).mkdir(parents=True)
        (state / lock / "pid").write_text(str(os.getpid()))
        env = {**os.environ, "MF_TRUST_STATE_DIR": str(state), "MF_TRUST_OUT": str(out), "MF_TRUST_LOG_DIR": str(logs),
               "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1"}
        r = subprocess.run(["/bin/bash", str(SCRIPT), review], env=env, capture_output=True, text=True, timeout=60, check=False)
        assert r.returncode == 3
        hb = json.loads((out / f"{review}-last-run.json").read_text())
        assert hb["state"] == "did not run" and words in hb["reason"]


def test_a_rehearsal_can_run_local_main_through_the_script_and_launchd_never_asks_for_it():
    assert 'if [ "${MF_TRUST_REF:-}" = local ] ||' in CODE
    for f in (ROOT / "scripts" / "mac").glob("com.137finder.moleculefinder.trust-*.plist"):
        assert "MF_TRUST_REF" not in f.read_text()
