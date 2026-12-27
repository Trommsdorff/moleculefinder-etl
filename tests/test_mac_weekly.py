"""The Mac mini's weekly refresh (scripts/mac/weekly-refresh.sh and its launchd file, 2026-11).

The job replaces etl.yml's Monday cron. These pin what it promises: it never sets a guard's release valve,
never sources the .env, runs at the time the plist says and only while the ISO week has not succeeded,
writes the commit subjects the network watchdog counts, and hands the build only the two database keys,
without ever printing them. The whole job is proved by its dry run (docs/MAC-WEEKLY-REFRESH.md).
"""
from __future__ import annotations

import importlib.util
import os
import plistlib
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "mac" / "weekly-refresh.sh"
PLIST = ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.weekly-refresh.plist"
WITH_KEYS = ROOT / "scripts" / "mac" / "with_keys.py"
ET = ZoneInfo("America/New_York")

_spec = importlib.util.spec_from_file_location("network_freshness", ROOT / ".github" / "watchdog" / "network_freshness.py")
nf = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("network_freshness", nf)
_spec.loader.exec_module(nf)


def _code(text: str) -> str:
    """The script without its comments, so a rule stated in a comment is not mistaken for code."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


# ── the guards' release valves are never set, the .env is never sourced ──────────────────────
def test_the_job_never_sets_a_guards_release_valve():
    code = _code(SCRIPT.read_text())
    for valve in ("MFETL_DRAWING_SEEDS_CHANGED", "MFETL_ALLOW_REGRESSION", "MFETL_ALLOW_STALE_WIKIDATA"):
        assert valve not in code, valve
    # and it clears every MFETL_ / SUPABASE_ / GITHUB_ variable a session's shell could leak in
    assert re.search(r"case \"\$v\" in MFETL_\*\|SUPABASE_\*\|GITHUB_\*\) unset", code)


def test_the_job_never_sources_the_env_file_and_reads_the_keys_only_through_with_keys():
    code = _code(SCRIPT.read_text())
    assert not re.search(r"(^|[;&|]\s*)(source|\.)\s+\S*(ENV_FILE|\.env)", code, re.MULTILINE)
    uses = [line for line in code.splitlines() if "$ENV_FILE" in line]
    # the database keys through with_keys.py; and since 2026-11-20 the dataset step's one line, which hands the
    # file's PATH to `mfetl zenodo`, where python-dotenv reads ZENODO_TOKEN alone (tests/test_mac_dataset_step.py);
    # and the mirrors step's two lines (a dry run and the real one), which hand the same PATH to `mfetl mirrors`,
    # where python-dotenv reads the Hugging Face and Kaggle logins alone (tests/test_mac_mirrors_step.py)
    others = [line for line in uses if "with_keys.py" not in line]
    assert uses and [line.strip() for line in others if not line.strip().startswith("mir ")] == [
        'zen --release --env-file "$ENV_FILE" \\']
    assert sorted(line.strip().split(" || ")[0].split(" \\")[0] for line in others if line.strip().startswith("mir ")) == [
        'mir --dry-run --env-file "$ENV_FILE"', 'mir --env-file "$ENV_FILE"']


def test_a_dry_run_blanks_the_keys_and_a_real_run_never_does():
    code = _code(SCRIPT.read_text())
    dry, real = code.split('if [ "$DRY" = 1 ]; then\n  say "dry run: the database keys are BLANKED', 1)[1].split("else", 1)
    assert "SUPABASE_URL= SUPABASE_SERVICE_KEY=" in dry
    assert "with_keys.py" in real.split("fi", 1)[0]


def test_the_build_is_the_weekly_runs_build():
    code = _code(SCRIPT.read_text())
    assert "moleculefinder_etl.cli all --target 10000" in code
    assert "MFETL_INPUTS=refresh MFETL_WEEKLY=1" in code
    assert "uv sync --quiet --frozen --no-dev" in code          # uv.lock, exactly
    assert '"Python 3.12."*' in code


def test_the_merge_takes_only_the_verified_commit():
    code = _code(SCRIPT.read_text())
    merge = next(line for line in code.splitlines() if "pr merge" in line)
    assert "--squash" in merge and '--match-head-commit "$SHA"' in merge
    assert 'select(.name == "verify")' in code and 'select(.workflowName == "ci")' in code


# ── the commit subjects the watchdog counts ───────────────────────────────────────────────────
def test_the_jobs_commit_subjects_are_the_ones_the_watchdog_counts():
    code = _code(SCRIPT.read_text())
    pattern = re.compile(nf.MF_COMMIT_SUBJECT)
    assert 'MSG="etl: refresh $TODAY"' in code and 'MSG="etl: no changes $TODAY [heartbeat]"' in code
    assert pattern.search("etl: refresh 2026-11-23") and pattern.search("etl: no changes 2026-11-23 [heartbeat]")
    assert "etl: run failed $(date -u +%F) [heartbeat]" in code
    assert not pattern.search("etl: run failed 2026-11-23 [heartbeat]")
    # every commit the job pushes to the ETL's main touches data/LAST_CHECK, the path the watchdog asks about
    target = next(t for t in nf.TARGETS if t.repo == "moleculefinder-etl")
    assert "data/LAST_CHECK" in target.commit_paths and "date -u +%FT%TZ > data/LAST_CHECK" in code


# ── when it runs ──────────────────────────────────────────────────────────────────────────────
def _plist() -> dict:
    return plistlib.loads(PLIST.read_bytes())


def test_the_plist_starts_monday_0310_eastern_retries_monday_and_catches_up_daily():
    slots = [(s["Weekday"], s["Hour"], s["Minute"]) for s in _plist()["StartCalendarInterval"]]
    assert slots[0] == (1, 3, 10)
    monday = sorted(h for d, h, m in slots if d == 1)
    assert monday == [3, 6, 8, 10, 12, 14, 16, 18]
    assert sorted(d for d, h, m in slots if d != 1) == [0, 2, 3, 4, 5, 6]
    assert all((h, m) == (3, 10) for d, h, m in slots if d != 1)
    assert all(m == 10 for d, h, m in slots)
    assert len(slots) == 14


def test_the_plist_runs_origin_mains_script_and_never_prompts():
    p = _plist()
    assert p["Label"] == "com.137finder.moleculefinder.weekly-refresh"
    cmd = p["ProgramArguments"][2]
    assert "show origin/main:scripts/mac/weekly-refresh.sh" in cmd
    assert "credential.helper=!/opt/homebrew/bin/gh auth git-credential" in cmd and "-c credential.helper=" in cmd
    assert "GIT_TERMINAL_PROMPT=0" in cmd and "alarm 120" in cmd
    assert p["ExitTimeOut"] == 90


def test_every_git_call_in_the_script_uses_gh_credentials():
    code = _code(SCRIPT.read_text())
    assert 'GIT_CONFIG_VALUE_1="!/opt/homebrew/bin/gh auth git-credential"' in code
    assert 'GIT_CONFIG_KEY_0="credential.helper" GIT_CONFIG_VALUE_0=""' in code
    assert "GIT_TERMINAL_PROMPT=0" in code and "GH_PROMPT_DISABLED=1" in code


needs_bash = pytest.mark.skipif(not (shutil.which("bash") and sys.platform == "darwin"),
                                reason="the script runs on the Mac mini (BSD date)")


def _check(when: datetime, state: Path) -> str:
    epoch = str(int(when.timestamp()))
    out = subprocess.run(["/bin/bash", str(SCRIPT), "--schedule-check", epoch, str(state)],
                         capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": str(state.parent)}, check=True)
    return out.stdout.strip()


@needs_bash
@pytest.mark.parametrize("when, week", [
    (datetime(2026, 11, 16, 3, 10, tzinfo=ET), "2026-W47"),      # winter: 08:10 UTC Monday
    (datetime(2026, 7, 6, 3, 10, tzinfo=ET), "2026-W28"),        # summer: 07:10 UTC Monday
    (datetime(2026, 11, 22, 3, 10, tzinfo=ET), "2026-W47"),      # Sunday's catch-up: still the same week
])
def test_the_first_start_of_a_week_runs_in_that_weeks_iso_week(tmp_path, when, week):
    out = _check(when, tmp_path)
    assert f"week={week}" in out and "run=yes" in out


@needs_bash
def test_a_week_that_succeeded_or_ran_out_of_tries_does_not_run_again(tmp_path):
    when = datetime(2026, 11, 16, 6, 10, tzinfo=ET)
    (tmp_path / "week-2026-W47").write_text("attempt 2026-11-16T08:10:01Z x\nsuccess 2026-11-16T08:31:00Z done\n")
    assert "run=no reason=this week already succeeded" in _check(when, tmp_path)
    (tmp_path / "week-2026-W47").write_text("attempt x\n" * 8)
    assert "run=no reason=8 tries this week" in _check(when, tmp_path)
    (tmp_path / "week-2026-W47").write_text("attempt x\n" * 7)
    assert "run=yes" in _check(when, tmp_path)


# ── the keys ──────────────────────────────────────────────────────────────────────────────────
SECRET = "eyJhbGciOiJIUzI1NiJ9.this-is-a-test-value-never-a-real-key"


def _env_file(tmp_path: Path) -> Path:
    env = tmp_path / ".env"
    env.write_text(f"SUPABASE_URL=https://example.invalid\nSUPABASE_SERVICE_KEY={SECRET}\n"
                   "SUPABASE_DB_URL=postgresql://u:p@ss w0rd@host/db\nMFETL_CANON_TARGET=200\n")
    return env


def test_with_keys_check_never_prints_a_value(tmp_path):
    out = subprocess.run([sys.executable, str(WITH_KEYS), str(_env_file(tmp_path)), "--check"],
                         capture_output=True, text=True, check=False)
    assert out.returncode == 0 and SECRET not in out.stdout + out.stderr and "values not shown" in out.stdout


def test_with_keys_passes_only_the_two_keys(tmp_path):
    probe = ("import os; print(sorted(k for k in os.environ if k.startswith(('SUPABASE', 'MFETL_CANON')))); "
             f"print(os.environ['SUPABASE_SERVICE_KEY'] == {SECRET!r})")
    out = subprocess.run([sys.executable, str(WITH_KEYS), str(_env_file(tmp_path)), "--", sys.executable, "-c", probe],
                         capture_output=True, text=True, check=False,
                         env={k: v for k, v in os.environ.items() if not k.startswith(("SUPABASE", "MFETL_"))} | {"SUPABASE_DB_URL": "x"})
    assert out.returncode == 0, out.stderr
    assert out.stdout.splitlines() == ["['SUPABASE_SERVICE_KEY', 'SUPABASE_URL']", "True"]


def test_with_keys_refuses_a_file_missing_a_key(tmp_path):
    env = tmp_path / ".env"
    env.write_text("SUPABASE_URL=https://example.invalid\n")
    out = subprocess.run([sys.executable, str(WITH_KEYS), str(env), "--check"], capture_output=True, text=True,
                         check=False)
    assert out.returncode == 3 and "SUPABASE_SERVICE_KEY" in out.stderr


# ── the alarm reaches Garrett by email ──────────────────────────────────────────────────────────
def test_the_alarm_is_relayed_through_github_so_it_emails():
    code = _code(SCRIPT.read_text())
    alarm = code.split("alarm() {", 1)[1].split("failed_heartbeat() {", 1)[0]
    assert alarm.index("tgh workflow run mac-alarm.yml") < alarm.index("tgh issue create")   # relay first
    assert 'title="MoleculeFinder ETL FAILED"' in alarm and "--label refresh-failure" in alarm
    assert "close and reopen" in alarm                                   # etl.yml's warning about re-running a check
    import yaml
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "mac-alarm.yml").read_text())
    on = wf.get("on", wf.get(True))
    assert set(on) == {"workflow_dispatch"}                              # never a schedule
    run = wf["jobs"]["alarm"]["steps"][0]["run"]
    assert "${{" not in run and run.rstrip().endswith("exit 1")          # inputs via env; fails so GitHub emails


# ── the alarm names what broke on the website's check (2026-11-16) ─────────────────────────────
# Lines shaped exactly as `gh run view --log-failed` gave them for ci run 43886653443 (PR #15): job, "UNKNOWN
# STEP", a timestamp, colour codes written as literal "^[" text, and the post-job cleanup after the step's end.
_FAILED_LOG = "\n".join(f"verify\tUNKNOWN STEP\t2026-11-16T14:32:26.{i:07d}Z {line}" for i, line in enumerate([
    "^[[32m ✓^[[39m lib/dates.test.ts ^[[2m(^[[22m^[[2m5 tests^[[22m^[[2m)^[[22m^[[32m 4^[[2mms^[[22m^[[39m",
    "^[[31m   ^[[31m×^[[31m presence marks > has exactly the ETL's closed formed_when list^[[39m^[[32m 3^[[2mms^[[22m^[[39m",
    "^[[31m^[[1m^[[7m FAIL ^[[27m^[[22m^[[39m lib/presence.test.ts^[[2m > ^[[22mpresence marks^[[2m > ^[[22mhas exactly the ETL's closed formed_when list",
    "^[[2m      Tests ^[[22m ^[[1m^[[31m1 failed^[[39m^[[22m^[[2m | ^[[22m^[[1m^[[32m339 passed^[[39m^[[22m (413)",
    "\x1b[31mError\x1b[39m: ENOENT: no such file or directory, open '/home/runner/work/x/presence.py'",
    "##[error]Process completed with exit code 1.",
    "Post job cleanup.",
    "[command]/usr/bin/git version",
]))


def _ci_functions() -> str:
    text = SCRIPT.read_text()
    keep = [line for line in text.splitlines()
            if re.match(r"^(GH_SECONDS|WEB_GH|CI_LOG_LINES)=", line)
            or re.match(r"^(say|tilde|ci_log_clean)\(\) \{", line)]
    body = text.split("\nci_failure_detail() {", 1)[1].split("\n}\n", 1)[0]
    return "\n".join(keep) + "\nci_failure_detail() {" + body + "\n}\n"


def test_a_red_ci_check_names_the_failed_step_and_the_broken_test(tmp_path):
    (tmp_path / "log.txt").write_text(_FAILED_LOG + "\n")
    fake = f"""
tgh() {{
  case "$*" in
    *--json\\ jobs*) echo 'verify / Run npm test' ;;
    *--log-failed*) cat "{tmp_path}/log.txt" ;;
  esac
}}
"""
    script = _ci_functions() + fake + f"""
STATE_DIR="{tmp_path}"; RUN_DIR="{tmp_path}"
ci_failure_detail 43886653443
printf '%s\\n' "STEPS=$CI_FAILED_STEPS"; printf '%s\\n' "$CI_DETAIL"
"""
    out = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
    text = out.stdout
    assert "STEPS=verify / Run npm test" in text
    assert "Failed step: verify / Run npm test" in text
    assert re.search(r"FAIL +lib/presence\.test\.ts > presence marks > has exactly the ETL's closed formed_when list", text)
    assert "1 failed" in text and "ENOENT" in text
    assert "Post job cleanup" not in text and "git version" not in text      # cut at the step's own end
    assert "^[" not in text and "\x1b" not in text and "2026-11-16T14:32" not in text
    assert (tmp_path / "ci-failed.txt").read_text().strip() == text.split("\n", 1)[1].strip()


def test_the_red_ci_check_detail_reaches_the_alarm_and_the_failure_line():
    code = _code(SCRIPT.read_text())
    wait = code.split('STEP="waiting for \'ci / verify\'', 1)[1].split("squash-merge the data PR", 1)[0]
    assert wait.index('ci_failure_detail "$id"') < wait.index("concluded '$con' at: ${CI_FAILED_STEPS")
    alarm = code.split("alarm() {", 1)[1].split("failed_heartbeat() {", 1)[0]
    assert "${CI_DETAIL:+" in alarm and "$ci_text" in alarm
    assert "redacted" in alarm.split("ci_text=", 1)[1].split("tail_text=", 1)[0]   # keys redacted there too


# ── a failed check is not retried; a transient fault is (the weekly-failure brief, 2026-12-08) ──────────────────────
# 2026-12-07 ran the same red web test (lib/answers.test.ts) eight times, two hours apart, each time with a new ETL
# commit and the same alarm. A failed `verify` (the data or the code is wrong) now stops the week until a fix reaches
# main; a network fault, a 429 or a 5xx is retried as before.
def _kind_functions() -> str:
    text = SCRIPT.read_text()
    keep = [line for line in text.splitlines() if re.match(r"^(CI_CHECK_STEPS|CI_TRANSIENT)=", line)]
    body = text.split("\nci_failure_kind() {", 1)[1].split("\n}\n", 1)[0]
    return "\n".join(keep) + "\nci_failure_kind() {" + body + "\n}\n"


def _kind(tmp_path: Path, conclusion: str, steps: str, log: str) -> tuple[str, str]:
    (tmp_path / "ci-failed.txt").write_text(log)
    script = _kind_functions() + f"""
RUN_DIR="{tmp_path}"; CI_FAILED_STEPS="{steps}"
ci_failure_kind {conclusion}
printf '%s\\n%s\\n' "$CI_KIND" "$CI_FAILED_TEST"
"""
    out = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, check=True)
    kind, test = (out.stdout.split("\n") + ["", ""])[:2]
    return kind, test


_RED_TEST = """ci run 47942060207: https://github.com/Trommsdorff/moleculefinder-web/actions/runs/47942060207
Failed step: verify / Run npm test
Failed tests:
  × worked examples > iodine: its Wikidata name only 28ms
  FAIL  lib/answers.test.ts > worked examples > iodine: its Wikidata name only, no PubChem trade names
 Test Files  1 failed | 72 passed | 8 skipped (81)
      Tests  1 failed | 504 passed | 137 skipped (729)
"""


@needs_bash
def test_a_red_test_is_a_failed_check_and_names_the_test(tmp_path):
    kind, test = _kind(tmp_path, "failure", "verify / Run npm test", _RED_TEST)
    assert kind == "check"
    assert test == "lib/answers.test.ts > worked examples > iodine: its Wikidata name only, no PubChem trade names"
    assert _kind(tmp_path, "failure", "verify / Run npm run typecheck", "error TS2322")[0] == "check"
    assert _kind(tmp_path, "failure", "verify / Run npm run verify-snapshot, verify / Run npm test", "bad")[0] == "check"


@needs_bash
@pytest.mark.parametrize("conclusion, steps, log", [
    ("failure", "verify / Run npm ci", "npm error code ECONNRESET"),                           # the install
    ("failure", "verify / Run npm test", _RED_TEST + "npm error 504 Gateway Timeout\n"),        # a network fault in a step
    ("failure", "verify / Run npm test", "FAIL x\nError: Request failed with status code 429\n"),
    ("failure", "verify / Run actions/checkout@v6", "fatal: unable to access"),                 # a step outside the checks
    ("failure", "", "gh could not read the jobs"),                                              # no step named
    ("cancelled", "verify / Run npm test", _RED_TEST),
    ("startup_failure", "", ""),
    ("timed_out", "verify / Run npm test", ""),
])
def test_anything_else_is_a_transient_fault_and_is_retried(tmp_path, conclusion, steps, log):
    assert _kind(tmp_path, conclusion, steps, log) == ("transient", "")


def _stop(state: Path, key: str) -> str:
    out = subprocess.run(["/bin/bash", str(SCRIPT), "--stop-check", str(state), key],
                         capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": str(state.parent)}, check=True)
    return out.stdout.strip()


STOPPED = "stopped 2026-12-07T08:21:29Z check etl=47766e6 web=199b7fe lib/answers.test.ts > worked examples > iodine\n"


@needs_bash
def test_a_stopped_week_waits_while_the_code_is_the_same_and_runs_once_it_moved(tmp_path):
    state = tmp_path / "week-2026-W50"
    state.write_text("attempt 2026-12-07T08:10:06Z x\nheartbeat 2026-12-07T08:21:31Z\n" + STOPPED)
    said = _stop(state, "etl=47766e6 web=199b7fe")
    assert said.startswith("stopped on a failed check at 2026-12-07T08:21:29Z (lib/answers.test.ts")
    assert _stop(state, "etl=1234567 web=199b7fe") == ""            # a fix reached the ETL's main
    assert _stop(state, "etl=47766e6 web=abcdef0") == ""            # or the web's
    state.write_text(STOPPED + "attempt 2026-12-08T08:10:00Z y\n")   # a try after the stop: its own outcome rules
    assert _stop(state, "etl=47766e6 web=199b7fe") == ""
    state.write_text("attempt 2026-12-07T08:10:06Z x\n")             # a plain failure: retried as before
    assert _stop(state, "etl=47766e6 web=199b7fe") == ""


@needs_bash
def test_tries_count_afresh_after_a_stop(tmp_path):
    when = datetime(2026, 12, 8, 3, 10, tzinfo=ET)
    (tmp_path / "week-2026-W50").write_text("attempt x\n" * 8 + STOPPED)
    assert "run=yes" in _check(when, tmp_path)
    (tmp_path / "week-2026-W50").write_text("attempt x\n" * 8 + STOPPED + "attempt y\n" * 8)
    assert "run=no reason=8 tries this week" in _check(when, tmp_path)


def test_the_failed_check_writes_the_stop_and_the_start_checks_it_before_building():
    code = _code(SCRIPT.read_text())
    wait = code.split('STEP="waiting for \'ci / verify\'', 1)[1].split("squash-merge the data PR", 1)[0]
    assert wait.index('ci_failure_kind "$con"') < wait.index('echo "stopped ') < wait.index("concluded '$con' at:")
    assert '[ "$DRY" = 0 ] && echo "stopped ' in wait                           # a dry run never writes state
    start = code.split('cp "$STATE" "$RUN_DIR/state-before"', 1)[1]
    assert start.index('echo "attempt ') < start.index('stop_waiting "$RUN_DIR/state-before"') < start.index("worktree add")
    assert 'step_aside "this week $last_stop' in start                         # quiet: no try, no alarm
    alarm = code.split("alarm() {", 1)[1].split("failed_heartbeat() {", 1)[0]
    assert "**Kind:** ${KIND_TEXT}" in alarm and "**Failing test:**" in alarm
    assert "a FAILED CHECK" in alarm and "a TRANSIENT FAULT" in alarm


# ── the inputs copy (brief PASTED-2, 2026-12-22) ─────────────────────────────────────────────
def test_the_inputs_copy_is_checked_before_the_commit_and_again_after_the_push_and_a_bad_one_fails_the_run():
    code = _code(SCRIPT.read_text())
    stage, commit = code.index('inputs stage "$RUN_CACHE" "$STAGED"'), code.index('git commit --quiet -m "$MSG"')
    push, keep = code.index("git push --quiet origin HEAD:main & wait"), code.index('inputs keep "$STAGED" "$MAIN_INPUTS"')
    assert stage < commit < push < keep < code.index('STEP="copy the snapshot into the web"')
    for at in (stage, keep):
        assert code[at:].splitlines()[1].strip().startswith('|| fail "')        # the alarm, never a WARNING
    assert "WARNING: could not keep a copy" not in code and 'cp -cR "$RUN_CACHE"' not in code


def test_a_failed_copy_reaches_the_alarm_with_the_files_name(tmp_path):
    """The script's own lines, run with a stand-in for Python that refuses as inputs.py does."""
    text = SCRIPT.read_text()
    a = text.index('STEP="the inputs copy, checked against inputs.json"')
    block = text[a:text.index("# ── commit the snapshot", a)]
    py = tmp_path / "py"
    py.write_text("#!/bin/bash\necho 'a log line' >&2\necho \"the inputs differ from main's record: pubchem/x.json: extra (y)\" >&2\nexit 1\n")
    py.chmod(0o755)
    r = subprocess.run(["/bin/bash", "-c", 'set -uo pipefail; say() { :; }; tilde() { cat; }; fail() { echo "FAIL $*"; exit 1; }\n'
                        + block + "\necho went on"], capture_output=True, text=True, check=False,
                       env={"PATH": "/usr/bin:/bin", "PY": str(py), "MAIN_INPUTS": str(tmp_path / "m"), "DRY": "0",
                            "RUN_DIR": str(tmp_path), "RUN_CACHE": str(tmp_path / "c")})
    assert r.returncode == 1 and "went on" not in r.stdout
    assert r.stdout.startswith("FAIL ") and "pubchem/x.json: extra" in r.stdout and "a log line" not in r.stdout


def test_the_tidy_can_delete_a_read_only_copy(tmp_path):
    line = next(x for x in SCRIPT.read_text().splitlines() if x.startswith("drop_copy() {"))
    d = tmp_path / "inputs-main.new" / "pubchem"
    d.mkdir(parents=True)
    (d / "a.json").write_text("{}")
    subprocess.run(["chmod", "-R", "a-w", str(d.parent)], check=True)
    subprocess.run(["/bin/bash", "-c", f'{line}\ndrop_copy "$1"; drop_copy "$1"', "x", str(d.parent)], check=True)
    assert not d.parent.exists()
