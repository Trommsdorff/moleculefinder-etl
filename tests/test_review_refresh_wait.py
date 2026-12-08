"""While the week's refresh is unpublished, a class that only compares the live site with main's data is "waiting on
the weekly refresh": not new, never queued, never ELIGIBLE, one line for Cowork and the email, on any day
(review/refresh_wait.py; the weekly-failure brief of 2026-12-08, section C). On 2026-12-08, a Tuesday, two such
lines (qb9da26, qba17bd) stood ELIGIBLE for the fix agent, and seven more by 12:30."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from moleculefinder_etl.review import cowork, facts, findings, fix, mail, refresh_wait
from moleculefinder_etl.review import drawings as shared
from tests.test_review_facts import (
    review,
    run_page,
    snap,  # noqa: F401  (a pytest fixture)
)

TUE = dt.date(2026, 12, 8)
DYES_KEY = ("recomputed from the source / the live dyes file against the snapshot / the live file is not the snapshot "
            "main holds")
DATE_KEY = "data date / data refreshed line against meta.json / two different values"
LABEL = {"check": "labels", "surface": "a label row's version", "shape": "the version is not the snapshot's"}
DYES = {"check": "recomputed", "surface": "the live dyes file against the snapshot",
        "shape": "the live file is not the snapshot main holds"}
OTHER = {"check": "pitched", "surface": "a pitched number", "shape": "the number moved"}


def _cls(**c):
    return {"count": 1, "of": 1, "records": ["x"], "noun": "checks", **c}


def test_only_the_lag_classes_are_marked_and_only_while_the_live_data_is_older():
    classes = {"a": _cls(**DYES), "b": _cls(**LABEL), "c": _cls(**OTHER),
               "d": _cls(fact="data date", surface="RSS build date", against="meta.json", shape="two different values"),
               "e": _cls(fact="count", surface="hub title", against="its list", shape="two different values")}
    assert refresh_wait.mark("findings", classes, "2026-12-07", "2026-12-07") == []     # published: nothing waits
    assert refresh_wait.mark("findings", classes, None, "2026-12-07") == []              # unknown: never waiting
    assert refresh_wait.mark("findings", classes, "2026-11-30", "2026-12-07") == ["a", "b"]
    assert refresh_wait.mark("facts", classes, "2026-11-30", "2026-12-07") == ["d"]
    assert classes["a"]["change"] == "waiting on the weekly refresh"
    assert "2026-11-30" in classes["a"]["waiting"] and "2026-12-07" in classes["a"]["waiting"]
    assert not refresh_wait.is_waiting(classes["c"]) and not refresh_wait.is_waiting(classes["e"])


def test_the_facts_review_reads_the_live_date_from_the_pages_and_neither_says_it_new_nor_queues_it(snap, tmp_path):  # noqa: F811
    out = tmp_path / "out"
    out.mkdir()
    # yesterday's report already had the class: without the rule it would be queued today
    (out / "facts-2026-12-07.json").write_text(json.dumps({"date": "2026-12-07", "classes": {DATE_KEY: {"count": 1, "records": ["/about"]}}}))
    rv = review(snap)                                   # main's meta.json says 2026-11-23
    run_page(rv, "/about", '<main><p>Data refreshed <time dateTime="2026-11-16">2026-11-16</time></p>')
    live = {"mode": "sample", "pinned": {}, "sampled": [], "read": ["/about"], "not_read": [], "seed": 1,
            "statuses_not_200": {}}
    data = facts.write_report(out, TUE, rv, live, {"time": "t", "commit": "abc"}, None)
    assert data["live_data_date"] == "2026-11-16" and data["waiting_on_refresh"] == [DATE_KEY]
    assert data["classes"][DATE_KEY]["change"] == "waiting on the weekly refresh"
    assert data["queued_today"] == [] and not (out / "QUEUE.md").exists()
    # once the live page shows main's date, nothing waits and nothing is found
    rv = review(snap)
    run_page(rv, "/about", '<main><p>Data refreshed <time dateTime="2026-11-23">2026-11-23</time></p>')
    data = facts.write_report(out, TUE + dt.timedelta(days=1), rv, live, {"time": "t", "commit": "abc"}, None)
    assert data["waiting_on_refresh"] == [] and DATE_KEY not in data["classes"]


def test_a_waiting_class_is_never_queued_even_one_queued_at_once(tmp_path):
    waiting = _cls(**DYES, waiting="waiting on the weekly refresh (x)")
    assert findings.queue(tmp_path, {DYES_KEY: waiting}, None, TUE) == []
    assert findings.queue(tmp_path, {DYES_KEY: _cls(**DYES)}, None, TUE) == [DYES_KEY]     # the old behaviour, unmarked
    prev = {"classes": {DATE_KEY: {}}}
    c = _cls(fact="data date", surface="data refreshed line", against="meta.json", shape="two different values",
             waiting="waiting on the weekly refresh (x)")
    assert shared.queue_new(tmp_path / "q2", {DATE_KEY: c}, prev, TUE, name="facts", recommend=lambda c: "x") == []


def _qline(key: str, review: str = "findings") -> str:
    return f"- [ ] 2026-12-07 {review}: **{key}**: 1 of 1. Recommended: x. <!-- {review}: {key} -->"


def test_the_fix_gate_never_makes_a_waiting_line_eligible_on_any_day(tmp_path):
    out = tmp_path / "reports"
    out.mkdir()
    (out / "QUEUE.md").write_text("# q\n\n" + _qline(DYES_KEY) + "\n")
    for day in (TUE, TUE + dt.timedelta(days=1), TUE - dt.timedelta(days=1)):          # Tuesday, Wednesday, Monday
        (out / f"findings-{day.isoformat()}.json").write_text(json.dumps(
            {"classes": {DYES_KEY: _cls(**DYES, waiting="waiting on the weekly refresh (live 11-30, main 12-07)")}}))
        p = fix.plan(out, day, holds=[])
        assert [x["verdict"] for x in p["lines"]] == ["WAITING"] and p["eligible"] == []
        assert "clears when the refresh publishes" in p["lines"][0]["why"]
    # the same class, not waiting (the refresh published and it stayed): a real fault, eligible as before
    (out / f"findings-{TUE.isoformat()}.json").write_text(json.dumps({"classes": {DYES_KEY: _cls(**DYES)}}))
    assert [x["verdict"] for x in fix.plan(out, TUE, holds=[])["lines"]] == ["ELIGIBLE"]


def test_the_email_never_calls_a_waiting_class_new_and_says_them_once(tmp_path):
    data = {"classes": {DYES_KEY: _cls(**DYES, waiting="w"), "x / y / z": _cls(**OTHER)}}
    (tmp_path / "findings-2026-12-07.json").write_text(json.dumps({"classes": {}}))
    new, _ = mail.new_classes(tmp_path, "findings", TUE, data, None, [])
    assert [c["name"] for c in new] == ["x / y / z"]
    steps = [{"kind": "review", "state": "ran", "label": "findings", "waiting": [DYES_KEY, "k2"]},
             {"kind": "review", "state": "ran", "label": "facts", "waiting": [DATE_KEY]},
             {"kind": "review", "state": "ran", "label": "sources", "waiting": []}]
    line = mail.waiting_line(steps)
    assert line.startswith("- waiting on the weekly refresh: 3 classes (findings 2, facts 1)")
    assert mail.waiting_line(steps[2:]) is None
    import inspect
    body = inspect.getsource(mail.body_lines)
    assert body.index("waiting_line(g[\"steps\"])") < body.index("for c in s[\"new\"]")


def test_cowork_has_one_line_for_every_waiting_class(tmp_path):
    day = TUE
    (tmp_path / f"findings-{day.isoformat()}.json").write_text(json.dumps(
        {"classes": {DYES_KEY: _cls(**DYES, waiting="w"), "b": _cls(**LABEL, waiting="w"), "c": _cls(**OTHER)}}))
    (tmp_path / f"facts-{day.isoformat()}.json").write_text(json.dumps({"classes": {DATE_KEY: {"waiting": "w"}}}))
    items = cowork.waiting_items(tmp_path, day)
    assert len(items) == 1 and items[0]["what"].startswith("3 classes waiting on the weekly refresh")
    assert cowork.waiting_items(tmp_path, day + dt.timedelta(days=1)) == []


def test_the_reviews_and_the_gate_use_the_one_rule():
    import inspect
    assert "refresh_wait.mark(NAME" in inspect.getsource(facts.write_report)
    assert "refresh_wait.mark(NAME" in inspect.getsource(findings.run)
    assert "refresh_wait.is_waiting" in inspect.getsource(fix.plan)
    assert Path(refresh_wait.__file__).name == "refresh_wait.py"


# ── the email's GitHub comparison (section C): the private web repo needs gh's credentials ─────────────────────────────
def test_the_emails_git_uses_ghs_credentials_like_the_weekly_job(monkeypatch, tmp_path):
    seen = {}

    class R:
        returncode, stdout, stderr = 0, "", ""

    def fake_run(cmd, **kw):
        seen["env"] = kw["env"]
        return R()

    monkeypatch.setattr(mail.subprocess, "run", fake_run)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")                 # what the trust wrapper exports
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "")
    mail._git(tmp_path, "fetch", "--quiet", "origin", "main")
    env = seen["env"]
    assert env["GIT_CONFIG_COUNT"] == "2" and env["GIT_TERMINAL_PROMPT"] == "0"
    assert env["GIT_CONFIG_KEY_1"] == "credential.helper"
    assert env["GIT_CONFIG_VALUE_1"] == "!/opt/homebrew/bin/gh auth git-credential"
    weekly = (Path(__file__).resolve().parents[1] / "scripts" / "mac" / "weekly-refresh.sh").read_text()
    assert 'GIT_CONFIG_VALUE_1="!/opt/homebrew/bin/gh auth git-credential"' in weekly    # the same helper
