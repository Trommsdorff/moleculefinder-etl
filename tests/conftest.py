"""THE MOVED CLOCK (HOUSEKEEPING-1, 2026-12-17): run any of the suite as if it were another day.

    MFETL_TEST_CLOCK=tomorrow     ./.venv/bin/python3 -m pytest      # this time tomorrow
    MFETL_TEST_CLOCK=+40d         ./.venv/bin/python3 -m pytest      # 40 days on
    MFETL_TEST_CLOCK=monday-0330  ./.venv/bin/python3 -m pytest      # the next Monday at least a day away, 03:30 Eastern
    MFETL_TEST_CLOCK=2027-01-04T03:30:00-05:00 ...                  # any moment (ISO 8601 with an offset)

Unset (the normal run), this file does nothing. Set, the whole process runs on the moved clock (``time_machine``,
ticking: ``datetime.now``, ``date.today``, ``time.time`` and the rest), and a file the run writes looks written on the
moved clock too: ``os.stat`` adds the same offset to the times of any file modified since the run began, unless a test
set that file's times itself (``os.utime`` with explicit times: those stand as set). Files older than the run (the
repository, the committed snapshot) keep their real times. Child processes (git, bash) keep the real clock.

Why: on 2026-12-16 a test of the brief runner's note to Cowork (tests/test_briefs.py) passed on the day it was written
and failed on every day after, because it dated three files by the clock and asserted "on 2026-12-15". That turned
``main`` red and blocked the first folder brief. ``tests/test_moved_clock.py`` runs the brief, gate and fix tests under
three moved clocks inside the ordinary suite, so a test like that fails on the day it is written.
"""
from __future__ import annotations

import datetime as dt
import os
import re
from zoneinfo import ZoneInfo

import pytest

ENV = "MFETL_TEST_CLOCK"
ET = ZoneInfo("America/New_York")


def destination(spec: str, now: dt.datetime) -> dt.datetime:
    """The moved clock for ``spec`` (see the docstring), from the real ``now`` (aware)."""
    spec = spec.strip().lower()
    if spec == "tomorrow":
        return now + dt.timedelta(days=1)
    m = re.fullmatch(r"\+(\d+)d", spec)
    if m:
        return now + dt.timedelta(days=int(m.group(1)))
    if spec == "monday-0330":
        local = now.astimezone(ET)
        ahead = (7 - local.weekday()) % 7 or 7                  # the NEXT Monday, never today
        day = (local + dt.timedelta(days=ahead)).date()
        t = dt.datetime.combine(day, dt.time(3, 30), ET)
        # ... and never within a day: on a Sunday the next Monday's 03:30 is hours away, which the guard's own check (every
        # clock at least a day on, tests/test_moved_clock.py) refused, so the suite was red every Sunday from 07:30 and the
        # 20:07 brief runner, which runs main's suite first, could not start (found by brief PASTED-1, 2026-12-20)
        return t if t - local >= dt.timedelta(days=1) else t + dt.timedelta(days=7)
    t = dt.datetime.fromisoformat(spec.upper() if "t" in spec else spec)
    if t.tzinfo is None:
        raise ValueError(f"{ENV}={spec!r}: give an offset (e.g. -05:00)")
    return t


def _install(spec: str) -> dict:
    import time_machine

    real_start = dt.datetime.now(dt.UTC)
    real_start_ns = int(real_start.timestamp() * 1e9) - 2 * 10**9
    dest = destination(spec, real_start)
    off_ns = int((dest - real_start).total_seconds() * 1e9)
    time_machine.travel(dest, tick=True).start()

    real_stat, real_lstat, real_utime = os.stat, os.lstat, os.utime
    explicit: dict[tuple[int, int], int] = {}                  # (dev, inode) -> the mtime a test set on purpose
    visible = {"st_mode", "st_ino", "st_dev", "st_nlink", "st_uid", "st_gid", "st_size"}

    def shifted(st):
        if st.st_mtime_ns < real_start_ns or explicit.get((st.st_dev, st.st_ino)) == st.st_mtime_ns:
            return st
        extra = {n: getattr(st, n) for n in dir(st) if n.startswith("st_") and n not in visible}
        for f in ("atime", "mtime", "ctime", "birthtime"):
            if f"st_{f}" in extra:
                extra[f"st_{f}"] += off_ns / 1e9
            if f"st_{f}_ns" in extra:
                extra[f"st_{f}_ns"] += off_ns
        seq = list(st[:10])
        for i, f in ((7, "atime"), (8, "mtime"), (9, "ctime")):
            seq[i] = int(extra[f"st_{f}"])
        return os.stat_result(tuple(seq), extra)

    def stat(path, *a, **kw):
        return shifted(real_stat(path, *a, **kw))

    def lstat(path, *a, **kw):
        return shifted(real_lstat(path, *a, **kw))

    def utime(path, times=None, *a, ns=None, **kw):
        if ns is not None:
            kw["ns"] = ns
        real_utime(path, times, *a, **kw)
        if times is not None or ns is not None:            # set on purpose: it stands as set
            fkw = {k: v for k, v in kw.items() if k in ("dir_fd", "follow_symlinks")}
            st = real_stat(path, **fkw)
            explicit[(st.st_dev, st.st_ino)] = st.st_mtime_ns

    os.stat, os.lstat, os.utime = stat, lstat, utime
    os.environ[ENV + "_AT"] = f"{real_start.isoformat()} {dest.isoformat()}"     # for the guard's own check
    return {"spec": spec, "real": real_start, "moved": dest}


MOVED = _install(os.environ[ENV]) if os.environ.get(ENV) else None


def pytest_report_header(config):
    if MOVED:
        return (f"THE MOVED CLOCK ({ENV}={MOVED['spec']}): {MOVED['moved'].astimezone(ET):%Y-%m-%d %H:%M %Z} "
                f"(really {MOVED['real'].astimezone(ET):%Y-%m-%d %H:%M %Z})")
    return None


# ── THE PINNED INPUTS (brief PASTED-7, 2026-12-27) ───────────────────────────────────────────────────────────────────
# A cache entry expires on the real clock (labels and the FDA table after 6 days, ``config.*_TTL_DAYS``) unless the run is
# pinned. A test that reads this machine's real ``data/raw_cache`` with that expiry passes while the week's inputs are
# young and finds NOTHING from the sixth day after the Monday refresh: tests/test_pasted_4.py passed on Saturday
# 2026-12-26 and turned main red on Sunday 2026-12-27, with no code or data changed.
AGELESS_DAYS = 3650                   # a read that allows ten years or more does not depend on today's date


@pytest.fixture
def pinned_inputs(monkeypatch):
    """For a test that reads the real input cache: the inputs main was built from, whatever their age (as `mfetl all`)."""
    monkeypatch.setenv("MFETL_INPUTS", "pinned")


@pytest.fixture(autouse=True)
def _no_test_reads_the_real_inputs_by_their_age(monkeypatch):
    """Fails, on the day it is written, a test that reads the real input cache through an expiry (``cache.read_json``).
    The fix is in the test: take ``pinned_inputs``, or point the module at a folder of its own.

    It also puts ``MFETL_INPUTS`` back after every test: ``cli.main`` sets it for its whole process, and a test that calls
    it left every later test pinned (or refreshing), so what a cache read returned depended on the order of the files."""
    before = os.environ.get("MFETL_INPUTS")
    yield from _guarded_reads(monkeypatch)
    if before is None:
        os.environ.pop("MFETL_INPUTS", None)
    else:
        os.environ["MFETL_INPUTS"] = before


def _guarded_reads(monkeypatch):
    try:
        from moleculefinder_etl.config import RAW_CACHE
        from moleculefinder_etl.sources import cache
    except ImportError:               # migrations.yml runs one test with pytest and nothing else installed
        yield
        return
    real, root = cache.read_json, os.path.abspath(RAW_CACHE)

    def read_json(path, max_age_days, at=None):
        if (os.environ.get("MFETL_INPUTS") != "pinned" and at is None and max_age_days < AGELESS_DAYS
                and os.path.abspath(path).startswith(root + os.sep)):
            pytest.fail(f"this test reads the real input cache ({os.path.relpath(path, root)}) with a {max_age_days:g}-day "
                        "expiry, so its result depends on today's date: use the pinned_inputs fixture (tests/conftest.py)")
        return real(path, max_age_days, at)
    monkeypatch.setattr(cache, "read_json", read_json)
    yield


@pytest.fixture
def mac_env(tmp_path):
    """The environment for a test that starts a script of ``scripts/mac/`` (PASTED-6, 2026-12-26): nothing of the real Mac
    reaches it. Built from nothing, so no ``MF_*`` or key of the shell leaks in; the home folder and each script's one state
    override (its locks, heartbeats and week files), log and report folders are the test's own."""
    state, logs = str(tmp_path / "state"), str(tmp_path / "logs")
    home = tmp_path / "home"
    home.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "MF_NEWS_GH": "/usr/bin/false", "MF_TRUST_OUT": str(tmp_path / "out")}
    for job in ("NEWS", "TRUST", "WEEKLY"):
        env[f"MF_{job}_STATE_DIR"], env[f"MF_{job}_LOG_DIR"] = state, logs
    return env
