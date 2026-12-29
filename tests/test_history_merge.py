"""Two records at the top of HISTORY.md never clash (brief brief-files-2026-12, part B, 2026-12-29).

A finished branch sent to the publish gate again was BLOCKED twice (2026-12-26 and 2026-12-29) only because its record and a
newer one both sat at the top of HISTORY.md. ``.gitattributes`` has git keep both, for that one file. The merges here are the
gate's own (``publish.prepare``), with this repository's own ``.gitattributes`` on main.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from moleculefinder_etl.review import fix, publish

ROOT = Path(__file__).resolve().parents[1]
ID = ("Trommsdorff", "291580674+Trommsdorff@users.noreply.github.com")
TOP = "# history\n\nNew records are added at the top.\n\n"
OLD = "## Brief old: the first record (2026-12-01)\n- **An old line.**\n"
# as two real records are: some of their lines are the same
SHARED = "An unattended brief session. The brief, `CHANGES.md` and `REPORT.md` are in the brief's folder.\n"
ONE = f"## Brief one: a page (2026-12-28; branch `brief-one`)\n{SHARED}- **One changed this.** Its first line.\n- One's last line.\n\n"
TWO = f"## Brief two: a rule (2026-12-29; branch `brief-two`)\n{SHARED}- **Two changed that.** Its first line.\n- Two's last line.\n\n"


def _git(repo: Path, *a: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": ID[0], "GIT_AUTHOR_EMAIL": ID[1], "GIT_COMMITTER_NAME": ID[0], "GIT_COMMITTER_EMAIL": ID[1]}
    r = subprocess.run(["git", "-c", "commit.gpgsign=false", *a], cwd=repo, capture_output=True, text=True, env=env, check=False)
    assert r.returncode == 0, r.stderr
    return r.stdout


def _merged(tmp: Path, monkeypatch, name: str, main: str, one: str, two: str, attributes: str | None = None) -> dict:
    """``name`` holds ``main``; one branch made it ``one`` and is on main already; the other made it ``two`` and comes to the
    gate. What the gate's merge gives (publish.prepare)."""
    monkeypatch.setattr(fix, "git_identity", lambda: ID)
    seed = tmp / "etl"
    seed.mkdir()
    _git(seed, "init", "-q", "-b", "main")
    (seed / ".gitattributes").write_text((ROOT / ".gitattributes").read_text() if attributes is None else attributes)
    (seed / name).write_text(main)
    _git(seed, "add", "-A")
    _git(seed, "commit", "-qm", "main")
    _git(seed, "checkout", "-qb", "brief-two")
    (seed / name).write_text(two)
    _git(seed, "commit", "-qam", "two")
    _git(seed, "checkout", "-q", "main")
    (seed / name).write_text(one)
    _git(seed, "commit", "-qam", "one")
    (tmp / "gate").mkdir()
    cand = {"kind": "brief", "name": "two", "branch": "brief-two", "etl": {"src": str(seed), "ref": "brief-two"}}
    return publish.prepare(tmp / "gate", cand, {"etl": str(seed), "web": str(seed)}, log=lambda *a: None)["etl"]


def test_two_records_at_the_top_of_history_are_both_kept(tmp_path, monkeypatch):
    got = _merged(tmp_path, monkeypatch, "HISTORY.md", TOP + OLD, TOP + ONE + OLD, TOP + TWO + OLD)
    assert "conflict" not in got
    text = (got["path"] / "HISTORY.md").read_text()
    for record in (ONE, TWO, OLD):                               # each whole and in one piece, once
        assert text.count(record.strip()) == 1, text
    assert text.startswith(TOP) and text.endswith(OLD)
    assert not any(mark in text for mark in ("<<<<<<<", "=======", ">>>>>>>"))


def test_without_the_line_the_same_two_records_block_as_they_did(tmp_path, monkeypatch):
    got = _merged(tmp_path, monkeypatch, "HISTORY.md", TOP + OLD, TOP + ONE + OLD, TOP + TWO + OLD, attributes="")
    assert "HISTORY.md" in got["conflict"]


@pytest.mark.parametrize("name", ["CLAUDE.md", "rows.yaml", "code.py", "HISTORY.md.txt"])
def test_a_clash_in_any_other_file_is_still_a_conflict(tmp_path, monkeypatch, name):
    got = _merged(tmp_path, monkeypatch, name, TOP + OLD, TOP + ONE + OLD, TOP + TWO + OLD)
    assert name in got["conflict"]


def test_history_is_the_only_file_git_merges_that_way():
    assert (ROOT / ".gitattributes").read_text() == "HISTORY.md merge=union\n"
    files = [f for f in _git(ROOT, "ls-files", "-z").split("\0") if f]
    assert [f for f in files if f.endswith(".gitattributes") and f != ".gitattributes"] == []
    r = subprocess.run(["git", "check-attr", "-z", "--stdin", "merge"], cwd=ROOT, input="\0".join([*files, "HISTORY.md"]),
                       capture_output=True, text=True, check=True).stdout.split("\0")
    assert {r[i] for i in range(0, len(r) - 2, 3) if r[i + 2] != "unspecified"} == {"HISTORY.md"}
