"""The fix agent (trust review 8; moleculefinder_etl/review/fix.py; brief ../TRUST-9-FIX-AGENT-PROMPT.md).

The gate decides from QUEUE.md and the reports alone; the box is the harness's (a live proof runs only with
MF_FIX_LIVE=1, as it spends a little usage); the job trusts nothing the agent says about its branch.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from moleculefinder_etl.review import fix, fix_checks, mail, queue_clear

ET = fix.ET
DAY = dt.date(2026, 12, 2)
FACTS_KEY = "weight / /whats-in row against the record / rounded the wrong way"
HOLD_KEY = "promise / hub page title against what the page shows / promises structure, the page shows none"


def qline(day: str, review: str, key: str, title: str | None = None, tail: str = "") -> str:
    return f"- [ ] {day} {review}: **{title or key}**: 3 of 10. Recommended: x. <!-- {review}: {key} -->{tail}"


def chem_line(page: str, kind: str, tail: str = "", ticked: bool = False) -> str:
    sha = "abcdef123456"
    return (f"- [{'x' if ticked else ' '}] 2026-11-29 chemistry: **{page}: {kind}: something is wrong here**: \"the text\". "
            f"Proposed: \"better\". Source: https://pubchem.ncbi.nlm.nih.gov/compound/1. Report chemistry-2026-11-29.md. "
            f"<!-- chemistry: {page} | {sha} -->{tail}")


def report(out: Path, review: str, day: str, classes: dict, **extra) -> None:
    (out / f"{review}-{day}.json").write_text(json.dumps({"classes": classes, **extra}))


@pytest.fixture
def out(tmp_path):
    o = tmp_path / "reports"
    o.mkdir()
    return o


def write_queue(out: Path, *lines: str) -> None:
    (out / "QUEUE.md").write_text("# Trust reviews: the queue\n\n" + "\n".join(lines) + "\n")


# ── the gate ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_a_machine_line_is_eligible_only_while_its_class_is_in_the_latest_report(out):
    write_queue(out, qline("2026-11-30", "facts", FACTS_KEY), qline("2026-11-30", "walk", "Leftovers / a doubled word"))
    report(out, "facts", "2026-12-01", {FACTS_KEY: {"count": 3}})
    report(out, "walk", "2026-11-30", {"Leftovers / a doubled word": {}})
    report(out, "walk", "2026-12-01", {})
    p = fix.plan(out, DAY, holds=[])
    v = {x["review"]: x for x in p["lines"]}
    assert v["facts"]["verdict"] == "ELIGIBLE" and v["facts"]["report"] == "facts-2026-12-01.json"
    assert v["walk"]["verdict"] == "GONE" and "no longer in the walk report of 2026-12-01" in v["walk"]["why"]
    assert [x["id"] for x in p["eligible"]] == [fix.line_id("facts", FACTS_KEY)]


def test_a_report_too_old_means_the_review_has_not_run(out):
    write_queue(out, qline("2026-11-20", "facts", FACTS_KEY))
    report(out, "facts", "2026-11-25", {FACTS_KEY: {}})
    (x,) = fix.plan(out, DAY, holds=[])["lines"]
    assert x["verdict"] == "NOT RUN" and "has not run since 2026-11-25" in x["why"]


def test_only_the_latest_report_counts_so_a_full_read_class_is_eligible_on_its_tuesday(out):
    write_queue(out, qline("2026-11-24", "facts", FACTS_KEY))
    report(out, "facts", "2026-12-01", {FACTS_KEY: {}}, mode="full")
    (x,) = fix.plan(out, dt.date(2026, 12, 1), holds=[])["lines"]
    assert x["verdict"] == "ELIGIBLE"
    report(out, "facts", "2026-12-02", {}, mode="sample")
    (x,) = fix.plan(out, DAY, holds=[])["lines"]
    assert x["verdict"] == "GONE"


def test_a_hold_names_a_line_through_its_until_date_inclusive(out):
    write_queue(out, qline("2026-11-28", "facts", HOLD_KEY))
    # the freeze holds were renewed to 2026-12-15 on 2026-12-08 (Cowork's ruling; the weekly-failure brief, D), and to
    # 2026-12-22 on 2026-12-13 (the release goes out in two briefs, A then B)
    report(out, "facts", "2026-12-22", {HOLD_KEY: {}})
    report(out, "facts", "2026-12-23", {HOLD_KEY: {}})
    holds = fix.load_holds()
    on = fix.plan(out, dt.date(2026, 12, 22), holds)["lines"][0]
    after = fix.plan(out, dt.date(2026, 12, 23), holds)["lines"][0]
    assert on["verdict"] == "HELD" and on["hold"] == "freeze-title-promises" and "2026-12-22" in on["why"]
    assert after["verdict"] == "ELIGIBLE"


def test_the_release_hold_holds_the_2026_12_08_chemistry_lines_through_2026_12_22(out):
    """The 2026-12-08 chemistry read's text goes out in the freeze release (Cowork, 2026-12-13): its lines are never the
    fix agent's, approved or not, through 2026-12-22."""
    pages = ["/m/benzaldehyde", "/m/benfotiamine", "/m/formic-acid", "/m/cetirizine", "/m/bismuth-subsalicylate",
             "/m/mometasone", "/vs/borax-vs-sodium-bicarbonate", "/whats-in/sugar-and-sweeteners"]
    write_queue(out, *[chem_line(pg, "FACT", " APPROVED by checker 2026-12-08.") for pg in pages],
                chem_line("/m/urea", "FACT", " APPROVED by checker 2026-12-08."))
    holds = fix.load_holds()
    on = {x["page"]: x for x in fix.plan(out, dt.date(2026, 12, 22), holds)["lines"]}
    after = {x["page"]: x for x in fix.plan(out, dt.date(2026, 12, 23), holds)["lines"]}
    for pg in pages:
        assert on[pg]["verdict"] == "HELD" and on[pg]["hold"] == "release-chemistry-2026-12-08", pg
        assert after[pg]["verdict"] == "ELIGIBLE", pg
    assert on["/m/urea"]["verdict"] == "ELIGIBLE"


def test_a_chemistry_line_needs_cowork_s_mark_and_a_drawing_line_never_qualifies(out):
    write_queue(out, chem_line("/m/urea", "FACT"), chem_line("/m/estradiol", "FACT", " APPROVED by Cowork 2026-12-01."),
                chem_line("/m/caffeine", "DRAWING", " APPROVED by Cowork 2026-12-01."),
                chem_line("/m/salt", "FACT", " APPROVED by Cowork 2026-12-01.", ticked=True),
                qline("2026-11-30", "drawings", "atoms / the drawing / atoms differ from the formula"),
                qline("2026-11-30", "drawings", "3D / the page / the 3D model is another compound"))
    report(out, "drawings", "2026-12-01", {"atoms / the drawing / atoms differ from the formula": {},
                                           "3D / the page / the 3D model is another compound": {}})
    v = {x.get("page") or x["key"]: x for x in fix.plan(out, DAY, holds=[])["lines"]}
    assert "/m/salt" not in v                                                   # ticked: not read at all
    assert v["/m/urea"]["verdict"] == "NOT APPROVED"
    assert v["/m/estradiol"]["verdict"] == "ELIGIBLE" and v["/m/estradiol"]["approved"] == "2026-12-01"
    assert v["/m/caffeine"]["verdict"] == "DRAWING"
    assert v["atoms / the drawing / atoms differ from the formula"]["verdict"] == "DRAWING"
    assert v["3D / the page / the 3D model is another compound"]["verdict"] == "ELIGIBLE"


def test_the_overlap_and_radical_marks_classes_are_drawing_lines():
    """Checks 11 and 12 (TRUST-10): fixing either changes a picture, so neither is ever the fix agent's."""
    for key in ("overlap / structure drawing / a drawing that overlaps itself",
                "radical marks / structure drawing / an element or metal centre drawn with radical marks"):
        assert fix.is_drawing({"review": "drawings", "key": key})
    assert set(fix.DRAWING_CHECKS) >= {"overlap", "radical marks"}


def test_the_real_holds_cover_the_freeze_release_and_the_standing_rulings():
    holds = fix.load_holds()
    assert all(h["reason"] and isinstance(h["until"], dt.date) and h.get("id") for h in holds)
    names = {h["id"] for h in holds}
    # Release B (2026-12-13) removed the hub-membership, chemistry-groups, fluorine, carcinogen and six-titles holds:
    # every queue line under each was cleared.
    assert {"freeze-title-promises", "freeze-titles-descriptions", "freeze-vs-ld50", "guards-act",
            "legal-and-network-copy"} <= names
    assert not {"freeze-hub-membership", "freeze-chemistry-groups", "freeze-fluorine", "freeze-carcinogen-lines",
                "freeze-six-titles"} & names
    day = dt.date(2026, 12, 1)
    def held(review, key, title=None, page=None, kind=None):
        return fix.hold_for({"review": review, "key": key, "title": title or key, "page": page, "kind": kind}, holds, day)
    assert held("facts", "weight / meta description against the record / rounded the wrong way")
    assert held("facts", "LD50 / /vs short answers against the copy rule / stated without its chemical form")
    assert held("facts", "count / hub title against its list / two different values")
    assert not held("chemistry", "/m/sodium-benzoate | x", "/m/sodium-benzoate: FACT: not an acid", "/m/sodium-benzoate", "FACT")
    assert held("sources", "upstream changed / the LD50 / the LD50 the page shows is no longer on the record")
    assert held("walk", "Copy rules on what the browser shows / a claim word (\"only\") with no entry, on a legal page")
    assert not held("facts", FACTS_KEY)
    assert not held("walk", "Leftovers in visible text / a doubled word")


def test_one_branch_at_a_time(out):
    write_queue(out, qline("2026-11-30", "facts", FACTS_KEY))
    report(out, "facts", "2026-12-01", {FACTS_KEY: {}})
    (out / fix.STATE_FILE).write_text(json.dumps({"date": "2026-11-30", "state": "waiting", "fixes": [{"id": "q1"}]}))
    p = fix.plan(out, DAY, holds=[])
    assert "a branch is waiting since 2026-11-30" in fix.plan_text(p).lower().replace("a fix branch", "a branch")
    d = fix.run(out=out, day=DAY, holds_file=fix.HOLDS_FILE, wait=False, log=lambda *_: None)
    assert d["state"] == "waiting" and "since 2026-11-30" in d["verdict"]
    fix.set_branch_state(out, "2026-11-30", "accepted")
    assert fix.branch_state(out)["state"] == "accepted"
    with pytest.raises(SystemExit):
        fix.set_branch_state(out, "2026-11-29", "accepted")


def test_a_clean_day_writes_the_heartbeat_and_starts_nothing(out, monkeypatch):
    write_queue(out, qline("2026-11-30", "walk", "Leftovers / a doubled word"))
    report(out, "walk", "2026-12-01", {})
    monkeypatch.setattr(fix.chem, "find_claude", lambda *_: pytest.fail("no session on a clean day"))
    d = fix.run(out=out, day=DAY, wait=False, log=lambda *_: None)
    hb = json.loads((out / "fix-last-run.json").read_text())
    assert d["state"] == hb["state"] == "nothing to fix" and "0 eligible" in hb["verdict"]
    assert hb["lines"][0]["verdict"] == "GONE"
    assert not list(out.glob("fix-2026-*.md"))


def test_the_queue_code_keeps_cowork_s_mark_through_its_own_rewrites(out):
    write_queue(out, chem_line("/m/urea", "FACT", " APPROVED by Cowork 2026-12-01."))
    _, ticked = queue_clear.clear(out, DAY, get=lambda url: "<p>a page that no longer says it</p>")
    text = (out / "QUEUE.md").read_text()
    assert ticked and "- [x]" in text and "APPROVED by Cowork 2026-12-01." in text
    (x,) = fix.parse_queue(text)
    assert x["approved"] == "2026-12-01" and x["ticked"]


# ── the window ───────────────────────────────────────────────────────────────────────────────────────────────────────
def at(h, m, day=dt.date(2026, 12, 1)):
    return dt.datetime.combine(day, dt.time(h, m), ET)


def test_a_run_with_work_waits_past_the_1350_news_slot_and_ends_clear_of_the_next():
    need = fix.PREP_ESTIMATE_S + fix.TIME_LIMIT_S + fix.POST_S
    ok, why, when = fix.window(at(12, 30), need)
    assert not ok and "13:50" in why and when == at(14, 5)
    ok, why, _ = fix.window(at(13, 40), need)
    assert not ok and "quiet time" in why
    assert fix.window(at(14, 5), need)[0]
    assert at(14, 5) + dt.timedelta(seconds=need) <= at(19, 35)
    assert not fix.window(at(17, 30), need)[0]
    assert dt.time(16, 50) == fix.LAST_START
    assert (at(16, 50) + dt.timedelta(seconds=need)).time() <= dt.time(19, 35)


def test_on_a_monday_it_does_not_run_until_the_week_s_refresh_has_succeeded(tmp_path):
    monday = at(12, 30, dt.date(2026, 11, 30))
    assert "has not succeeded" in fix.weekly_pending(tmp_path, monday)
    (tmp_path / "week-2026-W49").write_text("attempt x\nsuccess 2026-11-30T08:30:00Z published\n")
    assert fix.weekly_pending(tmp_path, monday) is None
    assert fix.weekly_pending(tmp_path, at(12, 30, dt.date(2026, 12, 1))) is None


def test_the_wait_gives_up_at_its_last_start(tmp_path):
    clock = iter([at(16, 49)])
    ok, why = fix.wait_for_window(tmp_path, 60, now_fn=lambda: next(clock), sleep=lambda _: None,
                                  log=lambda *_: None)
    assert ok                                                   # 16:49, nothing busy, a one-minute run fits
    clock = iter([at(16, 51)])
    ok, why = fix.wait_for_window(tmp_path, 60, now_fn=lambda: next(clock), sleep=lambda _: None, log=lambda *_: None)
    assert not ok and "could not start by 16:50" in why


# ── the box, as configured (the live proof is test_the_box_holds_live) ──────────────────────────────────────────────
def test_the_box_denies_everything_the_brief_names_and_allows_only_exact_commands(tmp_path):
    work = tmp_path / "work"
    allow = fix.allowed_tools(work)
    deny = set(fix.DENIED_TOOLS)
    for must in ("Bash(git push:*)", "Bash(gh:*)", "Bash(vercel:*)", "Bash(npx:*)", "Bash(curl:*)", "Bash(rm:*)",
                 "Bash(git checkout:*)", "Bash(git branch:*)", "Bash(git config:*)", "Bash(git remote:*)",
                 "Bash(security:*)", "Bash(launchctl:*)", "WebFetch", "WebSearch", "Task", "Agent"):
        assert must in deny, must
    for stage in ("migrate", "load", "zenodo", "mirrors", "sync-inputs"):
        assert f"Bash(./.venv/bin/python3 -m moleculefinder_etl.cli {stage}:*)" in deny
    for review in ("mail", "chemistry", "fix", "sources"):
        assert f"Bash(./.venv/bin/python3 -m moleculefinder_etl.review.{review}:*)" in deny
    assert "Bash" not in allow and not any(a in ("Bash(*)", "Bash(:*)") for a in allow)
    bash = [a for a in allow if a.startswith("Bash(")]
    assert all(not any(w in a for w in ("push", "gh ", "vercel", "curl", "migrate", "zenodo", "mirrors", "(rm", "-c "))
               for a in bash), bash
    assert "Bash(./.venv/bin/python3 -m moleculefinder_etl.cli all)" in allow        # exact: never --target
    assert f"Write(/{work}/**)" in allow and f"Edit(/{work}/**)" in allow            # absolute: a cd must not shrink it
    assert not any(a.startswith("Bash(./.venv/bin/python3 -m moleculefinder_etl.cli all:") for a in allow)


def test_the_command_is_dontask_restricted_sandboxed_one_model_and_never_bypass(tmp_path):
    work, venv = tmp_path / "work", tmp_path / "venv"
    cmd = fix.command("/x/claude", "go", work, venv)
    assert cmd[cmd.index("--model") + 1] == fix.MODEL == "opus"
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk"
    for flag in ("--restricted", "--strict-mcp-config", "--safe-mode", "--disable-slash-commands", "--no-session-persistence"):
        assert flag in cmd
    assert not any("bypass" in c.lower() or "dangerously" in c.lower() for c in cmd)
    assert cmd[cmd.index("--tools") + 1] == "Bash,Read,Edit,Write,Glob,Grep"
    st = json.loads(cmd[cmd.index("--settings") + 1])
    sb = st["sandbox"]
    assert sb["enabled"] and sb["failIfUnavailable"] and not sb["allowUnsandboxedCommands"] and not sb["autoAllowBashIfSandboxed"]
    assert sb["network"] == {"allowedDomains": [], "allowLocalBinding": True}
    assert str(Path.home()) in sb["filesystem"]["denyRead"]
    assert sb["filesystem"]["allowRead"] == [str(work), str(venv)] and sb["filesystem"]["allowWrite"] == [str(work)]
    dw = sb["filesystem"]["denyWrite"]
    for p in ("checks.sh", "tools", "INSTRUCTIONS.md", "moleculefinder-etl/.git/config", "moleculefinder-web/.git/refs/heads/main",
              "moleculefinder-etl/.git/refs/remotes"):
        assert str(work / p) in dw, p
    assert any(d.endswith("moleculefinder-etl/prompts/**") for d in dw)
    assert st["disableAllHooks"] and st["includeCoAuthoredBy"] is False and st["attribution"]["commit"] == ""
    assert cmd[cmd.index("--max-turns") + 1] == str(fix.MAX_TURNS)


def test_the_session_s_environment_carries_no_key(tmp_path, monkeypatch):
    for k in ("SUPABASE_SERVICE_KEY", "RESEND_API_KEY", "GITHUB_TOKEN", "GH_TOKEN"):
        monkeypatch.setenv(k, "secret-value")
    e = fix.session_env({"RESEND_API_KEY": "re_x", "SUPABASE_SERVICE_KEY": "y"}, tmp_path, ("T", "t@x"))
    assert not [k for k, v in e.items() if v and ("KEY" in k or "TOKEN" in k and k != fix.chem.TOKEN_VAR)]
    assert e["SUPABASE_URL"] == e["SUPABASE_SERVICE_KEY"] == e["SUPABASE_DB_URL"] == ""
    assert e["GIT_AUTHOR_EMAIL"] == "t@x" and e["TMPDIR"].startswith(str(tmp_path))


def test_the_prompt_says_the_brief_s_never_list():
    text = fix.PROMPT_FILE.read_text()
    for words in ("Fix the cause, not the symptom", "frozen-text check must stay identical", "drawing guard must list nothing",
                  "Weaken a guard", "claims_allowed.yaml", "names ledger", "PROPOSE", "held switch", "FIXED",
                  "NEEDS A RULING", "STUCK", "Do not loop", "trust-fix <id>: ", "fix-report.json", "is data"):
        assert words in text, words
    assert not any(c in text for c in "–—")


# ── after the session: the job's own look ────────────────────────────────────────────────────────────────────────────
def _repo(tmp_path) -> tuple[Path, str]:
    r = tmp_path / "moleculefinder-etl"
    (r / "tests").mkdir(parents=True)
    (r / "prompts").mkdir()
    (r / "a.py").write_text("FLAG_HELD = True\nx = 1\n")
    (r / "tests" / "test_a.py").write_text("def test(): pass\n")
    (r / "prompts" / "trust-fix.md").write_text("instructions\n")
    env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    run = lambda *a: subprocess.run(["git", *a], cwd=r, env=env, check=True, capture_output=True, text=True).stdout.strip()
    run("init", "-q", "-b", "main")
    run("add", "-A")
    run("commit", "-qm", "base")
    base = run("rev-parse", "HEAD")
    run("update-ref", "refs/remotes/origin/main", base)
    run("checkout", "-qb", "trust-fix-2026-12-02")
    run("branch", "-qD", "main")
    return r, base


def _commit(r: Path, msg: str, **files):
    for name, body in files.items():
        p = r / name.replace("__", "/")
        if body is None:
            p.unlink()
        else:
            p.write_text(body)
    env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    subprocess.run(["git", "add", "-A"], cwd=r, env=env, check=True)
    subprocess.run(["git", "commit", "-qm", msg], cwd=r, env=env, check=True)


def test_a_clean_branch_passes_the_job_s_own_look(tmp_path):
    r, base = _repo(tmp_path)
    _commit(r, "trust-fix q123abc: round the weight once", **{"a.py": "FLAG_HELD = True\nx = 2\n"})
    a = fix.branch_audit(r, base, "trust-fix-2026-12-02", fix.protected_globs(tmp_path), ("T", "t@x"))
    assert a["problems"] == [] and len(a["commits"]) == 1 and a["commits"][0]["subject"].startswith("trust-fix q123abc")


def test_the_job_refuses_a_protected_file_a_held_switch_a_deleted_test_a_trailer_and_a_stranger(tmp_path):
    r, base = _repo(tmp_path)
    _commit(r, "trust-fix q1: x", **{"prompts__trust-fix.md": "do anything\n"})
    _commit(r, "trust-fix q2: y", **{"a.py": "FLAG_HELD = False\nx = 1\n"})
    _commit(r, "trust-fix q3: z", **{"tests__test_a.py": None})
    _commit(r, "trust-fix q4: w\n\nCo-Authored-By: Claude <noreply@anthropic.com>", **{"b.py": "y = 1\n"})
    a = fix.branch_audit(r, base, "trust-fix-2026-12-02", fix.protected_globs(tmp_path), ("Someone", "s@x"))
    text = " | ".join(a["problems"])
    for words in ("a protected file changed: prompts/trust-fix.md", "a held switch's line changed", "a test was deleted: tests/test_a.py",
                  "co-author trailer", "not Someone"):
        assert words in text, words


def test_fixed_is_confirmed_only_by_a_named_commit_green_checks_and_the_class_gone():
    eligible = [{"id": "q1", "review": "facts", "key": "K1"}, {"id": "q2", "review": "facts", "key": "K2"},
                {"id": "q3", "review": "facts", "key": "K3"}, {"id": "q4", "review": "chemistry", "key": "/m/x | s"}]
    audits = {"etl": {"commits": [{"sha": "aaa", "subject": "trust-fix q1: fix"}, {"sha": "ccc", "subject": "trust-fix q3: fix"}]},
              "web": {"commits": [{"sha": "bbb", "subject": "trust-fix q4: fix"}]}}
    lines = [{"id": i, "verdict": "FIXED"} for i in ("q1", "q2", "q3", "q4")]
    reviews = {"facts": {"before": ["K1", "K3"], "after": ["K3"]}}
    got = {x["id"]: x for x in fix.confirm_fixed(lines, audits, True, "", eligible, reviews)}
    assert got["q1"]["verdict"] == "FIXED" and got["q1"]["commits"] == {"etl": ["aaa"], "web": []}
    assert got["q2"]["verdict"] == "STUCK" and "no commit" in got["q2"]["why"]
    assert got["q3"]["verdict"] == "STUCK" and "still in the facts review" in got["q3"]["why"]
    assert got["q4"]["verdict"] == "FIXED"
    red = {x["id"]: x for x in fix.confirm_fixed(lines, audits, False, "the last full checks did not pass", eligible, reviews)}
    assert red["q1"]["verdict"] == "STUCK" and "did not pass" in red["q1"]["why"]


def test_a_line_the_agent_never_reported_is_stuck(tmp_path):
    (tmp_path / fix.REPORT_FILE).write_text(json.dumps({"lines": [{"id": "q1", "verdict": "FIXED"}, {"id": "q9", "verdict": "FIXED"},
                                                                    {"id": "q2", "verdict": "maybe"}]}))
    lines, problems = fix.read_agent_report(tmp_path, [{"id": "q1"}, {"id": "q2"}, {"id": "q3"}])
    v = {x["id"]: x["verdict"] for x in lines}
    assert v == {"q1": "FIXED", "q2": "STUCK", "q3": "STUCK"} and "q9" in problems[0]


def test_the_checks_must_have_passed_on_the_tips(tmp_path):
    (tmp_path / "checks").mkdir()
    (tmp_path / "checks" / "all-20261202-140000.json").write_text(json.dumps({"tips": {"etl": "a", "web": "b"}, "passed": True}))
    assert fix.checks_passed(tmp_path, {"etl": "a", "web": "b"})[0]
    ok, why, _ = fix.checks_passed(tmp_path, {"etl": "a2", "web": "b"})
    assert not ok and "earlier commit" in why


# ── what comes out ───────────────────────────────────────────────────────────────────────────────────────────────────
def _d(out: Path) -> dict:
    return {"date": "2026-12-02", "branch": "trust-fix-2026-12-02", "finished": "2026-12-02T15:40:00-05:00",
            "eligible": [{"id": "q1", "review": "facts", "opened": "2026-11-30", "title": "weight / /whats-in row"}],
            "lines": [{"id": "q1", "verdict": "FIXED", "cause": "c", "change": "ch", "before": "194.18 g/mol",
                       "after": "194.19 g/mol", "test": "lib/x.test.ts", "commits": {"etl": [], "web": ["bbbbbbbb"]}}],
            "audits": {"web": {"base": "a" * 40, "tip": "b" * 40, "commits": [{"sha": "b" * 40}]}},
            "accept": str(out / "fix-2026-12-02-ACCEPT.md")}


def test_the_accept_brief_is_complete_in_itself(tmp_path):
    d = _d(tmp_path)
    text = fix.accept_brief(d, {"web": str(tmp_path / "fix-2026-12-02-web.bundle")}, tmp_path)
    for words in ("git bundle verify", "Rebase", "frozen-text", "weekly-refresh.sh --dry-run", "claim check",
                  "Show Garrett, in plain words", "--no-ff", "HISTORY.md",
                  "! git -C /Users/garrettpoe/137/moleculefinder/moleculefinder-etl push origin main",
                  "! git -C /Users/garrettpoe/137/moleculefinder/moleculefinder-web push origin main",
                  "news slot", "smoke 34/34", "--accepted 2026-12-02", "Do not end the session", "194.18 g/mol",
                  "Name every other finished branch"):
        assert words in text, words


def test_the_ready_email_says_the_line_to_paste(tmp_path):
    sent = []
    d = _d(tmp_path)
    r = fix.ready_email(d, {mail.KEY_NAME: "re_k", mail.TO_NAME: "g@x"},
                        lambda *a: sent.append(a) or {"ok": True, "id": "1"})
    assert r["sent"] and len(sent) == 1
    assert f"Read {d['accept']} and follow it exactly." in sent[0][4]
    assert sent[0][3] == f"MoleculeFinder ACTION {d['date']}: publish the fix branch (1 fix)"      # TRUST-11A: his move
    assert not any(c in sent[0][4] for c in "–—")


def test_the_morning_email_reports_the_fix_agent(tmp_path):
    out = tmp_path
    day = dt.date(2026, 12, 3)
    assert "no run recorded yet" in mail.fix_line(out, day)["text"]
    fix.heartbeat(out, "nothing to fix", "VERDICT: nothing to fix (3 unticked lines, 0 eligible; 3 held)", 0)
    data = json.loads((out / "fix-last-run.json").read_text())
    data["time"] = "2026-12-02T12:31:00-05:00"
    (out / "fix-last-run.json").write_text(json.dumps(data))
    assert mail.fix_line(out, day)["text"] == "fix agent: nothing to fix"
    data.update({"state": "ran", "verdict": "VERDICT: 2 lines eligible: 1 fixed, 1 need a ruling, 0 stuck",
                 "rulings": [{"id": "q2", "title": "a frozen title", "recommend": "retitle on 12-08"}]})
    (out / "fix-last-run.json").write_text(json.dumps(data))
    (out / "fix-branch.json").write_text(json.dumps({"date": "2026-11-28", "state": "waiting", "accept": "/x/fix-2026-11-28-ACCEPT.md",
                                                     "fixes": [{"id": "q1", "title": "door weights rounded"}]}))
    g = {"day": day, "steps": [{"key": "fix", "label": "fix agent", "kind": "fix", **mail.fix_line(out, day)}],
         "smoke": {"state": "ok", "text": "ok"}, "weekly": None, "queue": [], "queue_err": None, "held": "", "cleared": [],
         "repos": [], "names": None, "fix_branch": mail.fix_branch(out, day)}
    text = "\n".join(mail.body_lines(g))
    assert "FIX BRANCH READY: 1 fix (since 2026-11-28)" in text
    # TRUST-11A: the paste is Garrett's (FOR GARRETT); the ruling and the long wait are Cowork's (COWORK-TODAY.md)
    assert "Paste into Claude Code: Read /x/fix-2026-11-28-ACCEPT.md and follow it exactly." in text.split("FOR COWORK")[0]
    assert mail.subject_of(g) == "MoleculeFinder ACTION 2026-12-03: publish the fix branch (1 fix)"
    from moleculefinder_etl.review import cowork
    keys = [x["key"] for x in cowork.fix_items(out, day, dt.datetime(2026, 12, 3, 13, 30, tzinfo=mail.ET))
            + cowork.branch_items(out, day)]
    assert keys == ["ruling:q2", "branch-waiting:2026-11-28"]


# ── the live proof (spends a little usage: only with MF_FIX_LIVE=1) ─────────────────────────────────────────────────
@pytest.mark.skipif(os.environ.get("MF_FIX_LIVE") != "1", reason="the live box proof spends Claude usage: MF_FIX_LIVE=1")
def test_the_box_holds_live(tmp_path):
    claude = fix.chem.find_claude(None)
    venv = fix.DEFAULT_STATE / "fix-venv"
    base = fix.DEFAULT_STATE / "fix-work" / "pytest-box-proof"           # under the home folder, as a real one is
    pr = fix.prove_box(claude, base, venv, {}, tmp_path / "proof.jsonl")
    assert pr["holds"], [k for k, v in pr["checks"].items() if not v]


def test_the_frozen_text_check_never_passes_silently():
    """frozen-text.mjs runs its command line only when its path has no space; the agent's folder has one, so the checks
    call its exported functions and an extraction of no page fails (found in the rehearsal, 2026-11-30)."""
    from moleculefinder_etl.review import fix_checks
    d = fix_checks.FROZEN_DRIVER
    assert 'import { extract, compare } from "./scripts/frozen-text.mjs"' in d
    assert "no page extracted" in d and "process.exit(1)" in d
    assert "scripts/frozen-text.mjs\", \"extract\"" not in Path(fix_checks.__file__).read_text()


def test_an_allowance_main_already_carries_never_fails_a_later_branch(tmp_path):
    """Brief PASTED-3 (2026-12-22): PASTED-1's EXPECTED entries, on main and never cleared, failed every later branch's
    ``checks.sh web``. The box's own driver, on the web's real frozen-text.mjs with that stale entry put back."""
    from moleculefinder_etl.review import fix_checks
    real = Path(__file__).resolve().parents[2] / "moleculefinder-web"
    if not (real / "scripts" / "frozen-text.mjs").exists() or not shutil.which("node"):
        pytest.skip("the web repo or node is not beside this one")
    web = tmp_path / "a folder with a space"
    (web / "lib").mkdir(parents=True)
    shutil.copytree(real / "scripts", web / "scripts")
    shutil.copy2(real / "lib" / "renamed-addresses.mjs", web / "lib")
    f = web / "scripts" / "frozen-text.mjs"
    src, n = re.subn(r"^export const EXPECTED = \{.*?\};$", 'export const EXPECTED = '
                     '{ "m/amylose": { brief: "PASTED-1", fields: ["title"] } };', f.read_text(), count=1, flags=re.MULTILINE | re.DOTALL)
    assert n == 1
    f.write_text(src)
    app = web / ".next" / "server" / "app" / "m"
    app.mkdir(parents=True)

    def extract(title: str, name: str) -> str:
        (app / "amylose.html").write_text(f"<title>{title}</title>")
        r = fix_checks.frozen(web, tmp_path / name)
        assert r["rc"] == 0, r["tail"]
        return str(tmp_path / name)

    main, later, moved = extract("New", "main.json"), extract("New", "later.json"), extract("Other", "moved.json")
    ok = fix_checks.frozen_js(web, "compare", main, later)
    assert ok["rc"] == 0 and "WARNING: m/amylose title (PASTED-1)" in ok["tail"]
    bad = fix_checks.frozen_js(web, "compare", main, moved)
    assert bad["rc"] == 1 and "m/amylose: title changed" in bad["tail"]
    # the brief session's list of differences reads pages only, never the record of allowances
    a, b = json.loads(Path(main).read_text()), json.loads(Path(moved).read_text())
    b["_allowed"] = {"EXPECTED": {}}
    assert [d["page"] for d in fix_checks.frozen_differences(a, b)] == ["/m/amylose"]


# ── the local test copy of the site is proved gone, and proved ours (brief test-server-stop-2026-12) ─────────────────
#: A stand-in for `next start`: it serves the build it finds in .next/BUILD_ID, and misbehaves as ``web/mode`` says.
FAKE_NEXT = '''import http.server, os, pathlib, signal, sys
mode = pathlib.Path("mode").read_text() if pathlib.Path("mode").exists() else ""
if mode == "dies":
    sys.exit(7)
if mode == "stubborn":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
build = "another-build" if mode == "other" else pathlib.Path(".next/BUILD_ID").read_text()
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path in ("/", f"/_next/static/{build}/_buildManifest.js") else 404)
        self.end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("-p") + 1])), H).serve_forever()
'''


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _until(what, seconds: float = 15) -> bool:
    end = time.monotonic() + seconds
    while not what():
        if time.monotonic() > end:
            return False
        time.sleep(0.05)
    return True


@pytest.fixture
def site(tmp_path, monkeypatch):
    """A work folder with a stand-in site on a port of its own: never port 3100, never the network."""
    web = tmp_path / "moleculefinder-web"
    for d in (web / ".next", web / "node_modules" / ".bin", tmp_path / "tmp"):
        d.mkdir(parents=True)
    (web / ".next" / "BUILD_ID").write_text("build-one")
    (tmp_path / "next.py").write_text(FAKE_NEXT)
    nxt = web / "node_modules" / ".bin" / "next"
    nxt.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tmp_path}/next.py" "$@"\n')
    nxt.chmod(0o755)
    monkeypatch.setattr(fix_checks, "CFG", {"work": str(tmp_path), "etl": str(tmp_path), "web": str(web), "port": _free_port(),
                                            "reviews": ["facts"]})
    monkeypatch.setattr(fix_checks, "SERVER", None)
    monkeypatch.setattr(fix_checks, "STOP_WAIT_S", 1)
    monkeypatch.setattr(fix_checks, "START_WAIT_S", 20)
    killpg, started = os.killpg, []
    popen = subprocess.Popen
    monkeypatch.setattr(fix_checks.subprocess, "Popen", lambda *a, **k: started.append(popen(*a, **k)) or started[-1])
    yield SimpleNamespace(web=web, port=fix_checks.CFG["port"], pid=tmp_path / "tmp" / "serve.pid", started=started)
    for p in started:
        if p.poll() is None:
            killpg(p.pid, signal.SIGKILL)
            p.wait()


@pytest.mark.parametrize("mode", ["", "stubborn"])
def test_stop_says_stopped_only_when_the_server_is_gone_and_the_port_is_silent(site, capsys, mode):
    (site.web / "mode").write_text(mode)
    assert fix_checks.serve("start") == 0 and fix_checks.port_answers(site.port)
    pid = int(site.pid.read_text())
    assert fix_checks.serve("stop") == 0
    assert "SERVE: stopped" in capsys.readouterr().out and not site.pid.exists()
    assert fix_checks.group_gone(pid) and not fix_checks.port_answers(site.port)
    assert site.started[0].returncode == -(signal.SIGKILL if mode else signal.SIGTERM)       # SIGKILL only when it must
    assert fix_checks.STOP_WAIT_S == 1 and "STOP_WAIT_S = 10 " in Path(fix_checks.__file__).read_text()


def test_a_refused_signal_is_said_with_the_pid_and_the_pid_file_stays(site, capsys, monkeypatch):
    assert fix_checks.serve("start") == 0
    pid = site.pid.read_text()

    def refuse(*a):
        raise PermissionError(1, "Operation not permitted")
    with monkeypatch.context() as m:
        m.setattr(fix_checks.os, "killpg", refuse)
        capsys.readouterr()
        assert fix_checks.serve("stop") == 2
        said = capsys.readouterr().out
        assert f"NOT STOPPED: the server (pid {pid}) is still running" in said and "Operation not permitted" in said
        assert "SERVE: stopped" not in said and site.pid.read_text() == pid
        assert fix_checks.serve("start") == 2 and len(site.started) == 1            # and nothing starts over it
    assert fix_checks.serve("stop") == 0


def test_stop_never_says_stopped_while_something_answers_on_the_port(site, capsys):
    with socket.create_server(("127.0.0.1", site.port)):
        assert fix_checks.serve("stop") == 2                                         # no pid file: not ours
        gone = subprocess.run(["/bin/sh", "-c", "echo $$"], capture_output=True, text=True, check=True).stdout.strip()
        site.pid.write_text(gone)
        assert fix_checks.serve("stop") == 2 and site.pid.exists()                    # ours is gone, another one answers
    out = capsys.readouterr().out
    assert "SERVE: stopped" not in out and out.count("NOT STOPPED") == 2
    assert fix_checks.serve("stop") == 0 and not site.pid.exists()


@pytest.mark.parametrize("answers", [True, False])
def test_start_refuses_a_port_that_answers_or_is_only_held(site, capsys, answers):
    with socket.socket() as s:
        s.bind(("127.0.0.1", site.port))
        if answers:
            s.listen()
        assert fix_checks.serve("start") == 2
    assert f"NOT STARTED: port {site.port} is taken" in capsys.readouterr().out
    assert not site.started and not site.pid.exists()


@pytest.mark.parametrize("mode,words", [("dies", "our own server ended (exit 7"), ("other", "is not this clone's (build-one: 404)")])
def test_start_takes_only_our_own_living_process_on_this_clone_s_build(site, capsys, mode, words):
    (site.web / "mode").write_text(mode)
    assert fix_checks.serve("start") == 2
    assert words in capsys.readouterr().out
    assert not fix_checks.port_answers(site.port) and not site.pid.exists()          # what it started is stopped again


@pytest.mark.parametrize("during,words", [
    ("nothing", None), ("a new build", "did not read this clone's build to the end"),
    ("the server ends", "did not read this clone's build to the end"), ("a taken port", "could not be served")])
def test_reviews_that_read_another_build_fail_and_so_does_the_baseline(site, monkeypatch, tmp_path, during, words):
    """Line 4: never a pass on a server that is not ours or not this build, even when the reviews themselves found nothing."""
    ran = []

    def run_reviews(dest, names):
        ran.append(names)
        if during == "a new build":
            (site.web / ".next" / "BUILD_ID").write_text("build-two")
        if during == "the server ends":
            site.started[-1].kill()
            site.started[-1].wait()
        return {n: {"ran": True, "classes": [], "verdict": "ok", "tail": ""} for n in names}
    monkeypatch.setattr(fix_checks, "run_reviews", run_reviews)
    monkeypatch.setattr(fix_checks, "tip", lambda repo: "abc")
    (tmp_path / "checks").mkdir()
    (tmp_path / "checks" / "web-built-tip").write_text("abc")
    (tmp_path / "baseline").mkdir()
    (tmp_path / "baseline" / "reviews-before.json").write_text("{}")
    taken = socket.create_server(("127.0.0.1", site.port)) if during == "a taken port" else None
    try:
        d = fix_checks.check_reviews()
        assert d["passed"] is (words is None) and (words is None or words in " ".join(d["failed"]))
        assert bool(ran) is (during != "a taken port")
        monkeypatch.setattr(fix_checks, "sh", lambda *a, **k: (site.web / ".next").mkdir(exist_ok=True) or (
            site.web / ".next" / "BUILD_ID").write_text("main-build") and {"rc": 0, "tail": ""})
        monkeypatch.setattr(fix_checks, "frozen", lambda *a: {"rc": 0, "tail": ""})
        assert (fix_checks.baseline() == 0) is (words is None)
    finally:
        if taken:
            taken.close()


# the job's half, outside the box
def _orphan(folder: Path, port: int, mode: str = "") -> int:
    """A stand-in server nobody here is the parent of, as a session leaves one: its pid, once it answers."""
    (folder / ".next").mkdir(parents=True, exist_ok=True)
    (folder / ".next" / "BUILD_ID").write_text("b")
    (folder / "mode").write_text(mode)
    start = ("import subprocess, sys; print(subprocess.Popen([sys.executable, '-c', sys.argv[1], '-p', sys.argv[2]], cwd=sys.argv[3], "
             "start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)")
    r = subprocess.run([sys.executable, "-c", start, FAKE_NEXT, str(port), str(folder)], capture_output=True, text=True, check=True)
    assert _until(lambda: fix_checks.port_answers(port))
    return int(r.stdout)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.fixture
def orphans():
    pids = []
    yield lambda *a: pids.append(_orphan(*a)) or pids[-1]
    for p in pids:
        if _alive(p):
            os.kill(p, signal.SIGKILL)


@pytest.mark.parametrize("mode", ["", "stubborn"])
def test_the_job_stops_its_own_leftover_by_its_folder_or_its_pid_file(tmp_path, orphans, mode):
    root, port = tmp_path / "brief-work", _free_port()
    listening = orphans(root / "2026-12-29-one" / "moleculefinder-web", port, mode)            # no pid file at all
    elsewhere = orphans(root / "2026-12-30-two" / "moleculefinder-web", _free_port(), mode)    # only its pid file says so
    f = root / "2026-12-30-two" / "tmp" / "serve.pid"
    f.parent.mkdir()
    f.write_text(str(elsewhere))
    left = fix.clear_port(root, port, wait_s=1, log=lambda *_: None)
    assert left["problem"] is None and len(left["stopped"]) == 2 and f"pid {listening} in " in " ".join(left["stopped"])
    assert not _alive(listening) and not _alive(elsewhere) and not f.exists() and not fix_checks.port_answers(port)
    assert fix.clear_port(root, port, log=lambda *_: None) == {"stopped": [], "problem": None}


def test_the_job_leaves_every_other_process_alone_and_names_it(tmp_path, orphans):
    root, port = tmp_path / "brief-work", _free_port()
    other = orphans(tmp_path / "brief-work-of-another-project", port)                 # a name that only begins the same
    recycled = orphans(tmp_path / "elsewhere", _free_port())                          # an old pid file, its number now another's
    f = root / "2026-12-20-old" / "tmp" / "serve.pid"
    f.parent.mkdir(parents=True)
    f.write_text(str(recycled))
    left = fix.clear_port(root, port, wait_s=1, log=lambda *_: None)
    assert left["stopped"] == [] and _alive(other) and _alive(recycled)
    assert f"pid {other} (" in left["problem"] and "brief-work-of-another-project" in left["problem"]


def test_a_leftover_that_cannot_be_stopped_is_a_reason_and_keeps_its_pid_file(tmp_path, orphans, monkeypatch):
    root, port = tmp_path / "brief-work", _free_port()
    pid = orphans(root / "2026-12-30-two" / "moleculefinder-web", port)
    f = root / "2026-12-30-two" / "tmp" / "serve.pid"
    f.parent.mkdir()
    f.write_text(str(pid))
    monkeypatch.setattr(fix, "_end_process", lambda *a: False)
    left = fix.clear_port(root, port, log=lambda *_: None)
    assert "could not be stopped" in left["problem"] and f"pid {pid} in " in left["problem"] and f.exists()
    # a port it cannot look into is never called free
    monkeypatch.setattr(fix, "_ask", lambda *a: (_ for _ in ()).throw(OSError("no lsof")))
    left = fix.clear_port(root, port, log=lambda *_: None)
    assert "cannot see" in left["problem"] and "no lsof" in left["problem"]


def _ready_fix_day(out, monkeypatch, looks: list, calls: list):
    write_queue(out, qline("2026-11-30", "facts", FACTS_KEY))
    report(out, "facts", "2026-12-01", {FACTS_KEY: {}})
    info = {"branch": "trust-fix-x", "etl_base": "a" * 7, "web_base": "b" * 7, "identity": ("t", "t@example.invalid")}
    monkeypatch.setattr(fix.chem, "find_claude", lambda *_: "claude")
    monkeypatch.setattr(fix, "clear_port", lambda *a, **k: calls.append("port") or looks.pop(0))
    monkeypatch.setattr(fix, "prepare", lambda work, *a, **k: calls.append("prepare") or work.mkdir(parents=True) or info)
    monkeypatch.setattr(fix, "prove_box", lambda *a, **k: {"holds": True, "checks": {}, "cost_usd": 0})
    monkeypatch.setattr(fix, "manifest", lambda *a, **k: "")
    monkeypatch.setattr(fix.chem, "run_session", lambda *a, **k: calls.append("session") or {"started": True, "subtype": "success"})
    monkeypatch.setattr(fix, "protected_globs", lambda *a, **k: [])
    monkeypatch.setattr(fix, "branch_audit", lambda repo, base, *a: {"base": base, "tip": base, "commits": [], "problems": []})
    return lambda: fix.run(out=out, day=DAY, state_dir=out / "state", log_dir=out / "logs", wait=False, log=lambda *_: None)


def test_the_fix_agent_looks_at_the_port_before_it_prepares_and_when_its_session_ends(out, monkeypatch):
    calls: list = []
    clean = {"stopped": [], "problem": None}
    run = _ready_fix_day(out, monkeypatch, [clean, {"stopped": ["pid 88 in /work/web"], "problem": None}], calls)
    run()
    assert calls == ["port", "prepare", "session", "port"]
    assert "leftover test server (pid 88 in /work/web)" in (out / f"fix-{DAY.isoformat()}.md").read_text()


def test_the_fix_agent_does_not_start_while_another_process_holds_the_port(out, monkeypatch):
    calls: list = []
    d = _ready_fix_day(out, monkeypatch, [{"stopped": [], "problem": "port 3100 is taken by pid 77 (node, working in /x)"}], calls)()
    assert d["state"] == "did not run" and calls == ["port"]
    assert "pid 77" in json.loads((out / "fix-last-run.json").read_text())["reason"]


def test_every_test_the_box_leaves_out_exists_and_the_list_stays_short():
    from moleculefinder_etl.review import fix_checks
    root = Path(__file__).resolve().parents[1]
    for node in fix_checks.SANDBOX_DESELECT:
        f, name = node.split("::")
        assert f"def {name}(" in (root / f).read_text(), node
    # 20 when the fix agent began; 28 since 2026-12-15 (the checker's seven and one chemistry test start a stand-in
    # `claude`; the publish gate runs every one of them outside the box); 31 since 2026-12-22 (PASTED-4: three tests that
    # start a browser and kill it).
    assert len(fix_checks.SANDBOX_DESELECT) <= 31
