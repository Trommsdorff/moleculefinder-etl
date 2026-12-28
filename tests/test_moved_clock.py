"""THE MOVED-CLOCK GUARD (HOUSEKEEPING-1 line 3, 2026-12-17).

On 2026-12-16 ``tests/test_briefs.py::test_cowork_is_told_of_stop_and_of_every_brief_the_runner_finished`` failed on
every day after the one it was written on (it dated three report files by the clock and asserted "on 2026-12-15"):
``main`` went red and the publish gate blocked the first folder brief. This guard runs the brief runner's, the publish
gate's and the fix agent's tests (and the Mac jobs' table) again inside the ordinary suite under three moved clocks
(tests/conftest.py): tomorrow, 40 days on, and the next Monday at 03:30 Eastern, the weekly run's hour. A test that
only passes on the day it was written fails here on that same day.

A test it catches is fixed in the test (set the time it asserts: ``now=``, ``day=``, ``os.utime``), never by loosening a
check and never by taking a file off this list.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARDED = ("tests/test_briefs.py", "tests/test_review_publish.py", "tests/test_review_fix.py", "tests/test_mac_trust.py",
           "tests/test_mac_news.py", "tests/test_mac_weekly.py", "tests/test_moved_clock.py", "tests/test_background_lane.py",
           "tests/test_pasted_4.py", "tests/test_pasted_7.py")          # they read the real input cache (PASTED-7)
CLOCKS = ("tomorrow", "+40d", "monday-0330")


def test_the_brief_gate_and_fix_tests_pass_under_three_moved_clocks(tmp_path):
    if os.environ.get("MFETL_TEST_CLOCK"):
        pytest.skip("already under a moved clock (this is one of the guard's own runs)")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SUPABASE_", "MFETL_"))}
    env.update({"SUPABASE_URL": "", "SUPABASE_SERVICE_KEY": "", "SUPABASE_DB_URL": "", "PYTHONDONTWRITEBYTECODE": "1"})
    runs = {c: subprocess.Popen([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", "-rsfE",
                                 # each run its own temporary folder: pytest prunes old ones in the shared folder,
                                 # which would delete the outer run's (2026-12-17, found in the whole suite)
                                 f"--basetemp={tmp_path / c.replace('+', 'plus')}", *GUARDED],
                                cwd=ROOT, env={**env, "MFETL_TEST_CLOCK": c}, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
            for c in CLOCKS}
    bad = []
    for c, p in runs.items():
        out, _ = p.communicate(timeout=900)
        # the clock's own check (the last test below) must have run, not skipped: the moved clock was in force
        if p.returncode != 0 or " passed" not in out or "only under a moved clock" in out:
            tail = "\n".join(out.strip().splitlines()[-25:])
            bad.append(f"MFETL_TEST_CLOCK={c} (exit {p.returncode}):\n{tail}")
    assert not bad, "a test that depends on today's date (set the time it asserts):\n\n" + "\n\n".join(bad)


def test_under_a_moved_clock_the_clock_and_new_files_move_and_old_files_and_set_times_do_not(tmp_path):
    """Run only inside the guard's moved runs: proves the moved clock is in force for what the guarded tests read."""
    if not os.environ.get("MFETL_TEST_CLOCK"):
        pytest.skip("only under a moved clock (MFETL_TEST_CLOCK)")
    import datetime as dt

    real, moved = (dt.datetime.fromisoformat(x) for x in os.environ["MFETL_TEST_CLOCK_AT"].split())
    MOVED = {"real": real, "moved": moved}
    now = dt.datetime.now(dt.UTC)
    assert MOVED and abs((now - MOVED["moved"]).total_seconds()) < 3600
    assert (now - MOVED["real"]).total_seconds() > 20 * 3600                 # every clock is at least a day on
    f = tmp_path / "written.md"
    f.write_text("x")
    assert abs(f.stat().st_mtime - now.timestamp()) < 3600                   # a file written now looks written now
    assert os.path.getmtime(f) == f.stat().st_mtime
    old = ROOT / "pyproject.toml"                                            # the repository keeps its real times
    assert os.stat(old).st_mtime < MOVED["real"].timestamp()
    set_at = dt.datetime(2026, 12, 15, 21, 30, tzinfo=dt.UTC).timestamp()   # a time a test sets stands as set
    os.utime(f, (set_at, set_at))
    assert f.stat().st_mtime == set_at


def test_the_monday_clock_is_the_next_monday_at_least_a_day_away():
    """Brief PASTED-1 (2026-12-20): on a Sunday the next Monday's 03:30 is under a day away, which the check above refuses
    (every clock at least a day on), so the suite went red every Sunday from 07:30. The clock skips such a Monday."""
    import datetime as dt
    from zoneinfo import ZoneInfo

    # the conftest pytest already loaded (its module name depends on how pytest was started; loading it again would
    # install a second moved clock)
    destination = next(m.destination for name, m in list(sys.modules.items())
                       if name.rsplit(".", 1)[-1] == "conftest" and hasattr(m, "destination"))
    et = ZoneInfo("America/New_York")
    at = lambda *a: dt.datetime(*a, tzinfo=et)
    assert destination("monday-0330", at(2026, 12, 20, 10, 55)) == at(2026, 12, 28, 3, 30)   # Sunday midday: a week on
    assert destination("monday-0330", at(2026, 12, 20, 2, 0)) == at(2026, 12, 21, 3, 30)     # Sunday 02:00: 25.5 h
    assert destination("monday-0330", at(2026, 12, 19, 12, 0)) == at(2026, 12, 21, 3, 30)    # Saturday
    assert destination("monday-0330", at(2026, 12, 21, 3, 0)) == at(2026, 12, 28, 3, 30)     # Monday: never today
    for h in range(0, 24 * 7, 5):
        now = at(2026, 12, 14, 0, 0) + dt.timedelta(hours=h)
        t = destination("monday-0330", now)
        assert t.weekday() == 0 and (t.hour, t.minute) == (3, 30) and dt.timedelta(days=1) <= t - now <= dt.timedelta(days=8)
