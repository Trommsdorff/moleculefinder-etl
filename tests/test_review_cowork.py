"""TRUST-11A (brief ../TRUST-11A-AUTOMATION-PROMPT.md): whose move it is, and the one file Cowork reads.

A: every condition that could put a line under the email's old "NEEDS A PERSON" is sorted, by rule, into Garrett (an
ACTION subject, with the line to type), Cowork (an item in COWORK-TODAY.md) or neither; one test per rule. The three
root causes of 2026-12-01 each have a test that fails on the old code.
B: the format of COWORK-TODAY.md, each item rule, the carry-over, the 14 days kept; a clear day is STATUS: NOTHING.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from moleculefinder_etl.review import cowork, fix, mail

ET = mail.ET
WED = dt.date(2026, 12, 2)
NOON = dt.datetime(2026, 12, 2, 13, 30, tzinfo=ET)
ALL = [n for n, _, _ in mail.REVIEWS]


def _ts(day, hhmm="06:31"):
    h, m = map(int, hhmm.split(":"))
    return dt.datetime(day.year, day.month, day.day, h, m, tzinfo=ET).isoformat()


def hb(out, name, day, state="ran", at="06:31", **extra):
    (out / f"{name}-last-run.json").write_text(json.dumps({"time": _ts(day, at), "state": state, "verdict": f"VERDICT: {state}", **extra}))


def rep(out, name, day, classes=None, **extra):
    (out / f"{name}-{day.isoformat()}.json").write_text(json.dumps({"date": day.isoformat(), "time": _ts(day),
                                                                   "verdict": "VERDICT: x", "classes": classes or {}, **extra}))


HOLD = {"id": "freeze-x", "review": "facts", "match": "^held / ", "reason": "frozen", "until": dt.date(2026, 12, 8)}


def holds(*extra):
    import re
    return [{**h, "_re": re.compile(h["match"])} for h in (HOLD, *extra)]


@pytest.fixture
def clear(tmp_path):
    """A clear Wednesday: every step ran, nothing found, the queue empty, no issue, both repos level."""
    out = tmp_path / "trust-reports"
    out.mkdir()
    for n in ALL:
        rep(out, n, WED)
        rep(out, n, WED - dt.timedelta(days=1))
        hb(out, n, WED)
    hb(out, "mail", WED, state="sent", at="08:45")
    hb(out, "chemistry", WED - dt.timedelta(days=1), at="10:45")
    (out / "chemistry-2026-12-01.json").write_text(json.dumps({"counts": {"SURE": {}, "CHECK": {}}, "failures": []}))
    hb(out, "fix", WED, state="nothing to fix", at="12:30")
    (out / "QUEUE.md").write_text("# q\n\n")
    return out


def items(out, now=NOON, **kw):
    kw.setdefault("holds", holds())
    kw.setdefault("issues", [])
    return cowork.collect(out, now.date(), now, **kw)


# ── B: the file ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_a_clear_day_is_status_nothing_and_the_format_is_exact(clear):
    assert items(clear) == []
    r = cowork.write(clear, WED, NOON, "the fix gate", [])
    lines = (clear / "COWORK-TODAY.md").read_text().splitlines()
    assert lines == ["STATUS: NOTHING", "Still open from earlier days, unchanged: 0",
                     "Written 2026-12-02 13:30 Eastern by the fix gate."]
    assert (clear / "COWORK-2026-12-02.md").read_text() == (clear / "COWORK-TODAY.md").read_text() == r["text"]


def test_an_item_has_its_block_and_is_carried_silently_the_next_day(clear):
    x = cowork.item("k1", "The facts review did not run today: x", "facts-last-run.json", "why")
    cowork.write(clear, WED, NOON, "the morning email", [x])
    t = (clear / "COWORK-TODAY.md").read_text().splitlines()
    assert t[0] == "STATUS: 1 items" and t[4:] == ["1. The facts review did not run today: x", "   Report: facts-last-run.json",
                                                    "   Cowork rules: why"]
    # the same day, a later writer still shows it (it was first listed today)
    assert cowork.write(clear, WED, NOON, "the fix gate", [x])["shown"] == [x]
    nxt = WED + dt.timedelta(days=1)
    r = cowork.write(clear, nxt, NOON + dt.timedelta(days=1), "the morning email", [x])
    assert r["shown"] == [] and r["carried"] == 1 and r["text"].startswith("STATUS: NOTHING\nStill open from earlier days, unchanged: 1\n")
    changed = cowork.item("k1", "The facts review did not run today: y", "facts-last-run.json", "why")
    assert cowork.write(clear, nxt, NOON + dt.timedelta(days=1), "x", [changed])["shown"] == [changed]   # changed: shown again


def test_fourteen_days_are_kept(clear):
    for d in range(20):
        day = WED - dt.timedelta(days=d)
        (clear / f"COWORK-{day.isoformat()}.md").write_text("STATUS: NOTHING\n")
    cowork.write(clear, WED, NOON, "x", [])
    kept = sorted(f.name for f in clear.glob("COWORK-2*.md"))
    assert len(kept) == cowork.KEEP_DAYS and kept[-1] == "COWORK-2026-12-02.md"


def test_no_dash_of_either_kind_in_the_file(clear):
    t = cowork.render([cowork.item("k", "a — b – c", "r", "a")], 0, NOON, "x")
    assert "—" not in t and "–" not in t


# ── B: each item rule ────────────────────────────────────────────────────────────────────────────────────────────
def test_rule_a_review_that_did_not_run_is_an_item_with_its_reason(clear):
    hb(clear, "walk", WED, state="did not run", reason="the news job still running after 60 min")
    got = items(clear)
    assert [x["key"] for x in got] == ["not-run:walk:2026-12-02"] and "the news job still running" in got[0]["what"]


def test_rule_a_review_not_yet_due_or_still_running_is_not_an_item(clear, tmp_path):
    hb(clear, "walk", WED - dt.timedelta(days=1))
    early = dt.datetime(2026, 12, 2, 7, 10, tzinfo=ET)
    assert not [x for x in items(clear, early) if "walk" in x["key"]]          # 07:05 read not due until 07:35
    state = tmp_path / "state"
    (state / "trust-walk.lock").mkdir(parents=True)
    import os
    (state / "trust-walk.lock" / "pid").write_text(str(os.getpid()))
    assert not [x for x in items(clear, state_dir=state) if "walk" in x["key"]]


def test_rule_the_email_not_sent_is_an_item(clear):
    hb(clear, "mail", WED, state="not sent", verdict="NOT SENT: Resend answered HTTP 500")
    assert [x["key"] for x in items(clear)] == ["not-run:mail:2026-12-02"]


def test_rule_the_chemistry_read_that_did_not_run_and_its_check_findings(clear):
    (clear / "chemistry-last-run.json").unlink()
    assert [x["key"] for x in items(clear)] == ["not-run:chemistry:2026-12-01"]
    hb(clear, "chemistry", WED - dt.timedelta(days=1), at="10:45")
    (clear / "chemistry-2026-12-01.json").write_text(json.dumps({"counts": {"SURE": {"FACT": 2}, "CHECK": {"FACT": 3, "UNCLEAR": 1}},
                                                                 "failures": []}))
    got = items(clear)
    assert [x["key"] for x in got] == ["chemistry-check:2026-12-01"] and "4 findings (FACT 3, UNCLEAR 1)" in got[0]["what"]


CHEM = ('- [ ] 2026-12-01 chemistry: **/m/choline: FACT: Choline is a quaternary ammonium ion, not an amine**: "Family Amines". '
        'Proposed: "Family: Quaternary ammonium ions". Source: https://pubchem.ncbi.nlm.nih.gov/compound/305. Report '
        'chemistry-2026-12-01.md. <!-- chemistry: /m/choline | 02af7f2874ee -->')


def test_rule_a_line_the_checker_did_not_approve_is_an_item_with_both_views(clear):
    (clear / "QUEUE.md").write_text("# q\n\n" + CHEM + " <!-- checker 2026-12-01: DISAGREE: choline is drawn as the cation -->\n")
    got = items(clear)
    assert len(got) == 1 and got[0]["key"].startswith("checker:")
    assert "Reader: Choline is a quaternary" in got[0]["what"] and "Checker: choline is drawn as the cation" in got[0]["what"]


def test_rule_an_approved_line_is_not_an_item_and_an_unchecked_one_is_after_a_day(clear):
    (clear / "QUEUE.md").write_text("# q\n\n" + CHEM + " APPROVED by checker 2026-12-01.\n")
    assert items(clear) == []
    (clear / "QUEUE.md").write_text("# q\n\n" + CHEM + "\n")
    assert [x["key"].split(":")[0] for x in items(clear)] == ["unchecked"]


def test_rule_a_drawing_class_no_hold_covers_is_an_item_a_held_or_fixable_one_is_not(clear):
    rep(clear, "drawings", WED, {"overlap / structure drawing / x": {"count": 1}})
    rep(clear, "facts", WED, {"held / a / b": {"count": 1}, "weight / board row / c": {"count": 2}})
    got = items(clear)
    assert [x["key"] for x in got] == ["drawing:drawings:overlap / structure drawing / x"]
    hold = {"id": "ins", "review": "drawings", "match": "^overlap / ", "reason": "r", "until": dt.date(2027, 3, 31)}
    assert items(clear, holds=holds(hold)) == []


def test_rule_an_alarm_class_is_an_item_even_under_its_standing_hold(clear):
    rep(clear, "findings", WED, {"a pitched number moved / headline": {"count": 1}})
    real = fix.load_holds()
    assert fix.hold_for({"review": "findings", "key": "a pitched number moved / headline", "title": ""}, real, WED)
    assert [x["key"] for x in items(clear, holds=real)] == ["alarm:findings:a pitched number moved / headline"]


def test_rule_a_hold_ending_within_three_days_with_lines_under_it(clear):
    (clear / "QUEUE.md").write_text("# q\n\n- [ ] 2026-11-28 facts: **held / a / b**: x. <!-- facts: held / a / b -->\n")
    far = dt.datetime(2026, 12, 2, 13, 0, tzinfo=ET)
    assert [x["key"] for x in items(clear, far)] == []                    # 6 days left
    d = dt.datetime(2026, 12, 5, 13, 0, tzinfo=ET)
    for n in ALL:
        rep(clear, n, d.date())
        hb(clear, n, d.date())
    hb(clear, "mail", d.date(), state="sent")
    hb(clear, "fix", d.date(), state="nothing to fix")
    got = items(clear, d)
    assert [x["key"] for x in got] == ["hold:freeze-x:2026-12-08"] and "ends 2026-12-08 (3 days): 1 queue line" in got[0]["what"]
    after = dt.datetime(2026, 12, 9, 13, 0, tzinfo=ET)
    for n in ALL:
        rep(clear, n, after.date())
        hb(clear, n, after.date())
    hb(clear, "mail", after.date(), state="sent")
    hb(clear, "fix", after.date(), state="nothing to fix")
    hb(clear, "chemistry", dt.date(2026, 12, 8), at="10:45")
    got = items(clear, after)
    assert [x["key"] for x in got] == ["hold:freeze-x:2026-12-08"] and "ENDED 2026-12-08 with its work undone" in got[0]["what"]


def test_rule_a_fix_branch_discarded_or_waiting_over_three_days(clear):
    (clear / "fix-branch.json").write_text(json.dumps({"date": "2026-11-28", "state": "waiting"}))
    assert [x["key"] for x in items(clear)] == ["branch-waiting:2026-11-28"]
    (clear / "fix-branch.json").write_text(json.dumps({"date": "2026-11-30", "state": "waiting"}))
    assert items(clear) == []                                             # 2 days: Garrett's ACTION, not yet Cowork's
    (clear / "fix-branch.json").write_text(json.dumps({"date": "2026-11-30", "state": "discarded", "reason": "no",
                                                       "discarded_at": _ts(WED)}))
    assert [x["key"] for x in items(clear)] == ["branch-discarded:2026-11-30"]


def test_rule_an_alarm_issue_open_on_github(clear):
    iss = [{"number": 21, "title": "MoleculeFinder ETL FAILED", "author": {"login": "app/github-actions"}, "createdAt": _ts(WED),
            "repo": "Trommsdorff/moleculefinder-etl"},
           {"number": 3, "title": "a question", "author": {"login": "someone"}, "createdAt": _ts(WED), "repo": "x/y"}]
    assert [x["key"] for x in items(clear, issues=iss)] == ["issue:Trommsdorff/moleculefinder-etl#21"]
    assert [x["key"] for x in items(clear, issues="RuntimeError: offline")] == ["gh-unread"]


def test_rule_the_fix_gate_that_could_not_run(clear):
    hb(clear, "fix", WED, state="could not run", reason="the warm build did not reproduce main")
    assert [x["key"] for x in items(clear)] == ["not-run:fix:2026-12-02"]


def test_rule_a_checker_that_did_not_finish(clear):
    hb(clear, "checker", WED, state="stopped", reason="stopped at the cap ($3.00)")
    assert [x["key"] for x in items(clear)] == ["not-run:checker:2026-12-02"]


# ── A3: whose move, by rule ──────────────────────────────────────────────────────────────────────────────────────
def _repo(records: bool, stale=True):
    return {"label": "ETL", "state": "ahead", "stale": stale, "records_only": records, "oldest": "2026-11-27",
            "files": ["HISTORY.md"] if records else ["moleculefinder_etl/x.py"], "text": "ETL main on the Mac: 1 commit not on GitHub"}


def test_whose_a_records_only_commit_is_nobodys(clear):
    """The 2026-12-06 email read "all clear" and "NEEDS A PERSON TODAY" at once for a records commit (c64158f)."""
    assert items(clear, repos=[_repo(True)]) == []
    assert [x["key"].split(":")[0] for x in items(clear, repos=[_repo(False)])] == ["unpushed"]


def test_records_only_is_read_from_the_files_the_commits_touch():
    old = (dt.datetime.now(ET) - dt.timedelta(days=2)).isoformat()

    def git(files):
        def g(path, *args):
            if args[0] == "rev-list":
                return "1\n" if args[-1] == "origin/main..main" else "0\n"
            if args[0] == "log":
                return old + "\n"
            if args[0] == "diff":
                return "\n".join(files) + "\n"
            return ""
        return g
    now = dt.datetime.now(ET)
    r = mail.repo_level("ETL", Path("/x"), now, git(["HISTORY.md"]))
    assert r["records_only"] and "records only: they ride the next push" in r["text"]
    mixed = mail.repo_level("ETL", Path("/x"), now, git(["HISTORY.md", "moleculefinder_etl/review/mail.py"]))
    assert not mixed["records_only"] and mixed["code_stale"]


def test_old_records_and_new_code_is_not_code_over_a_day_old():
    """2026-12-06: a 12-03 records commit under today's code commits read as "code over a day old"."""
    now = dt.datetime.now(ET)
    old, new = (now - dt.timedelta(days=3)).isoformat(), (now - dt.timedelta(hours=2)).isoformat()

    def g(path, *args):
        if args[0] == "rev-list":
            return "3\n" if args[-1] == "origin/main..main" else "0\n"
        if args[0] == "log":
            return f"{new}\n" if "--" in args else f"{new}\n{new}\n{old}\n"     # code commits only: today's
        if args[0] == "diff":
            return "HISTORY.md\nmoleculefinder_etl/review/mail.py\n"
        return ""
    r = mail.repo_level("ETL", Path("/x"), now, g)
    assert r["stale"] and not r["code_stale"] and cowork.repo_items([r]) == []


def test_the_repo_check_reads_the_real_repositories_not_the_jobs_clone(monkeypatch):
    """Root cause 1 (2026-12-01 to 12-06): run from the job's clone, the check compared the clone itself and a sibling
    that does not exist ("cannot change to .../moleculefinder-we..."). It must name the real repositories."""
    monkeypatch.setattr(mail, "ROOT", Path.home() / "Library" / "Application Support" / "MoleculeFinder" / "trust-checkout")
    paths = dict(mail.repo_paths())
    assert paths == {"ETL": Path.home() / "137" / "moleculefinder" / "moleculefinder-etl",
                     "web": Path.home() / "137" / "moleculefinder" / "moleculefinder-web"}


def _g(**kw):
    g = {"day": WED, "steps": [{"kind": "smoke", "state": "pass", "text": "PASS"}], "smoke": {"state": "pass"}, "weekly": None,
         "fix_branch": None, "cowork_shown": []}
    g.update(kw)
    return g


def test_whose_a_waiting_fix_branch_is_garretts_from_day_one_with_the_paste_line():
    fb = {"date": "2026-12-02", "accept": "/Users/garrettpoe/137/moleculefinder/trust-reports/fix-2026-12-02-ACCEPT.md",
          "fixes": [{"title": "a"}], "days": 0}
    g = _g(fix_branch=fb)
    assert mail.subject_of(g) == "MoleculeFinder ACTION 2026-12-02: publish the fix branch (1 fix)"
    assert "Paste into Claude Code: Read /Users/garrettpoe/137/moleculefinder/trust-reports/fix-2026-12-02-ACCEPT.md" in mail.for_garrett(g)[0]["text"]


@pytest.mark.parametrize("reason,who", [
    ("Resend answered HTTP 401: API key is invalid", "the mail key"),
    ("the session did not start (Claude Code could not run or could not log in): Please run /login", "the Claude login"),
    ("RuntimeError: gh: not logged in", "the GitHub login"),
    ("Zenodo refused the upload under the VPN", "the VPN"),
    ("Operation not permitted: ~/Library/Mail", "a macOS permission"),
])
def test_whose_a_failure_that_needs_his_hands_is_garretts(reason, who):
    g = _g(steps=[{"kind": "review", "label": "facts", "state": "did not run", "reason": reason}])
    acts = mail.for_garrett(g)
    assert len(acts) == 1 and acts[0]["short"] == f"{who} needs you" and mail.subject_of(g).startswith("MoleculeFinder ACTION")


@pytest.mark.parametrize("step", [
    {"kind": "review", "label": "facts", "state": "did not run", "reason": "the news job (pid 9) still running after 60 min"},
    {"kind": "chemistry", "label": "weekly chemistry read", "state": "did not run", "text": "DID NOT RUN: the box did not hold"},
    {"kind": "fix", "label": "fix agent", "state": "did not run", "text": "DID NOT RUN: the warm build did not reproduce main"},
    {"kind": "smoke", "label": "deploy smoke", "state": "unread", "reason": "HTTP 502"},
    {"kind": "weekly", "label": "weekly refresh", "state": "failed", "text": "NOT PUBLISHED: 2 attempts"},
])
def test_whose_any_other_failure_is_cowork_s_and_never_an_action(step):
    g = _g(steps=[step], smoke={"state": step["state"] if step["kind"] == "smoke" else "pass", "reason": step.get("reason")},
           weekly=step if step["kind"] == "weekly" else None)
    assert mail.for_garrett(g) == [] and "no action for you" in mail.subject_of(g)


def test_whose_new_classes_pitched_numbers_gone_sources_names_and_rulings_are_never_garretts():
    steps = [{"kind": "review", "key": "findings", "label": "findings", "state": "ran", "new": [{"name": "x"}],
              "moved": ["headline"], "alarms": ["gone"], "verdict": "v", "pitched": "p"}]
    g = _g(steps=steps, names={"pending_check": 3}, cowork_shown=[{"what": "ALARM"}])
    assert mail.for_garrett(g) == []
    assert mail.subject_of(g) == "MoleculeFinder reviews 2026-12-02: no action for you (A PITCHED NUMBER MOVED; 1 item for Cowork)"


# ── A4: the email's root causes ──────────────────────────────────────────────────────────────────────────────────
def test_a_held_class_is_never_new(tmp_path):
    """/in/thiols, 2026-12-02: the count class held by HUB_COUNTS_HELD was told as new."""
    out = tmp_path
    rep(out, "facts", WED - dt.timedelta(days=1), {})
    data = {"classes": {"held / hub title / two values": {"count": 1}, "weight / x / y": {"count": 1}}}
    new, _ = mail.new_classes(out, "facts", WED, data, {"classes": {}, "labels": {}}, holds())
    assert [c["name"] for c in new] == ["weight / x / y"]


def test_a_class_is_said_once_then_counted_even_when_it_flickers(tmp_path):
    """The source check's sample is drawn by date: secobarbital's no-basis class came and went and was new each time."""
    out = tmp_path
    k = "an approval's basis / a medicine page's basis / the record names no basis to check"
    rep(out, "sources", dt.date(2026, 11, 30), {k: {"count": 1}})
    rep(out, "sources", dt.date(2026, 12, 1), {})
    led = mail.load_seen(out, WED)                         # no ledger yet: it starts from the last 14 days of reports
    new, _ = mail.new_classes(out, "sources", WED, {"classes": {k: {"count": 1}}}, led, [])
    assert new == []                                       # the old code compared with yesterday only: "new" again
    fresh = "an approval's basis / x / y"
    new, _ = mail.new_classes(out, "sources", WED, {"classes": {fresh: {"count": 1}}}, led, [])
    assert [c["name"] for c in new] == [fresh]


def test_labels_ending_are_said_once_then_counted():
    line = "Labels ending (3): jantoven 2026-12-30, vusion 2026-12-31, zinc-sheer 2027-04-15"
    assert mail.labels_once(line, set())[0] == "Labels ending (3): new: jantoven 2026-12-30, vusion 2026-12-31, zinc-sheer 2027-04-15"
    said = {"jantoven 2026-12-30", "vusion 2026-12-31"}
    assert mail.labels_once(line, said)[0] == "Labels ending (3): new: zinc-sheer 2027-04-15; 2 said before"
    assert mail.labels_once(line, said | {"zinc-sheer 2027-04-15"})[0] == "Labels ending (3): none new (all said before)"
