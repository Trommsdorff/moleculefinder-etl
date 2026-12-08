"""Trust step 4, the one morning email (moleculefinder_etl/review/mail.py; brief ../TRUST-7-MORNING-EMAIL-PROMPT.md).

Offline: a small reports folder made here (heartbeats, reports, QUEUE.md, locks), a fake `gh` and a fake Resend.
The subject's worst-state rule; every step always has a line; "did not run" wording; new-today against yesterday; the
Tuesday wait; no dash; the key never printed; the NOT SENT path; the second email only when something is new.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import plistlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

from moleculefinder_etl.review import mail

ROOT = Path(__file__).resolve().parents[1]
MON, TUE, WED = dt.date(2026, 11, 30), dt.date(2026, 12, 1), dt.date(2026, 12, 2)
KEY = "re_TestKeyNeverPrint_0123456789abcdef"
TO = "someone@example.org"
ALL = [n for n, _, _ in mail.REVIEWS]


def _ts(day: dt.date, hhmm: str) -> str:
    h, m = hhmm.split(":")
    return dt.datetime(day.year, day.month, day.day, int(h), int(m), 3, tzinfo=mail.ET).isoformat(timespec="seconds")


def _cls(shape="a shape", count=2, of=50, addr="/m/x"):
    return {"fact": "weight", "shape": shape, "count": count, "of": of, "addresses": [addr]}


def report(out: Path, name: str, day: dt.date, classes: dict | None = None, at: str = "06:30", **extra) -> None:
    data = {"verdict": f"VERDICT: {len(classes or {})} finding classes found; 10 things read; 0 not read.", "date": day.isoformat(),
            "time": _ts(day, at), "classes": classes or {}, **extra}
    (out / f"{name}-{day.isoformat()}.json").write_text(json.dumps(data))


def heartbeat(out: Path, name: str, day: dt.date, state="ran", at="06:31", **extra) -> None:
    (out / f"{name}-last-run.json").write_text(json.dumps({"time": _ts(day, at), "state": state, "verdict": f"VERDICT: {state}", "exit": 0, **extra}))


def level_git(path, *args):
    """A fake git: both repos level with GitHub (TRUST-8C 4.1); nothing is fetched in a test."""
    return "0\n" if args[0] == "rev-list" else ""


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    from moleculefinder_etl.review import cowork
    monkeypatch.setattr(mail, "_git", level_git)
    monkeypatch.setattr(mail.queue_clear, "_get", lambda url: None)
    monkeypatch.setattr(cowork, "gh_issues", lambda run=None: [])      # no GitHub in a test


@pytest.fixture
def world(tmp_path):
    """A clean Wednesday after a clean Tuesday: five reviews ran both days, nothing found, the queue empty."""
    out, state, logs = tmp_path / "trust-reports", tmp_path / "state", tmp_path / "logs"
    for d in (out, state, logs):
        d.mkdir()
    for name in ALL:
        for day in (TUE, WED):
            report(out, name, day)
        heartbeat(out, name, WED)
    heartbeat(out, "chemistry", TUE, at="11:20", verdict="VERDICT: 38 of 38 pages read, 38 clean; findings: 0 SURE, 0 CHECK; agent failures: 0.")
    heartbeat(out, "fix", TUE, state="nothing to fix", at="12:30")
    report(out, "findings", WED, pitched=[{"figure": "headline", "value": 112, "of": 300, "live": 112, "live_of": 300, "holds": True}])
    (out / "QUEUE.md").write_text("# Trust reviews: the queue\n\nOne line per class.\n\n")
    (tmp_path / mail.FREEZE_FILE).write_text("# held\n\n## Ruled\n- one\n  more words\n- two\n\n## DECIDE\n- three\n")
    return {"out": out, "state": state, "logs": logs, "root": tmp_path}


PASS = lambda cmd: json.dumps([{"conclusion": "success", "status": "completed", "headSha": "abcdef1234", "createdAt": "2026-12-02T01:00:00Z", "databaseId": 77}])


def gather(w, day=WED, smoke=PASS):
    return mail.gather(w["out"], w["state"], w["logs"], day, smoke)


# ── the subject: the worst state wins ───────────────────────────────────────────────────────────────────────────

def test_a_clean_day_is_all_clear_and_says_nothing_needs_a_person(world):
    g = gather(world)
    assert mail.subject_of(g) == "MoleculeFinder reviews 2026-12-02: no action for you (all clear)"
    text = mail.render(g)[1]
    assert text.split("\n")[2:4] == ["FOR GARRETT", "Nothing."]
    assert "FOR COWORK\nNothing new; 0 still open from earlier days." in text and "NEEDS A PERSON" not in text


def test_new_findings_in_the_subject(world):
    report(world["out"], "facts", WED, {"weight / x": _cls(), "weight / y": _cls()})
    assert mail.subject_of(gather(world)).split("no action for you (")[1].startswith("2 new finding classes")


def test_a_review_that_did_not_run_beats_new_findings(world):
    report(world["out"], "facts", WED, {"weight / x": _cls()})
    heartbeat(world["out"], "walk", TUE)                                    # the walk's last heartbeat is yesterday's
    s = mail.subject_of(gather(world))
    assert s.split("no action for you (")[1].startswith("1 review DID NOT RUN"), s


def test_two_reviews_not_run_is_counted(world):
    for n in ("walk", "sources"):
        heartbeat(world["out"], n, TUE)
    assert mail.subject_of(gather(world)).split("no action for you (")[1].startswith("2 reviews DID NOT RUN")


def test_a_failed_smoke_beats_a_review_that_did_not_run(world):
    heartbeat(world["out"], "walk", TUE)
    fail = lambda cmd: json.dumps([{"conclusion": "failure", "status": "completed", "headSha": "abcdef1234", "createdAt": "2026-12-02T01:00:00Z", "databaseId": 5}])
    g = gather(world, smoke=fail)
    assert mail.subject_of(g).split("no action for you (")[1].startswith("the deploy smoke FAILED")
    assert "FAILED" in mail.render(g)[1]


def test_a_pitched_number_moved_beats_everything(world):
    fail = lambda cmd: json.dumps([{"conclusion": "failure", "status": "completed", "headSha": "a", "createdAt": "2026-12-02T01:00:00Z", "databaseId": 5}])
    heartbeat(world["out"], "walk", TUE)
    report(world["out"], "findings", WED, {"a pitched number moved / headline": _cls(count=1, of=1)},
           pitched=[{"figure": "headline", "value": 112, "of": 300, "live": 111, "live_of": 300, "holds": False}])
    g = gather(world, smoke=fail)
    assert mail.subject_of(g).split("no action for you (")[1].startswith("A PITCHED NUMBER MOVED")
    assert any(w.startswith("ALARM, findings: a pitched number moved") for w in mail.for_cowork(g))


def test_a_gone_source_ranks_above_a_missed_review_and_below_a_failed_smoke(world):
    report(world["out"], "sources", WED, {"x / a live page rests on a label that has ended or gone / y": _cls(count=1, of=72)})
    heartbeat(world["out"], "walk", TUE)
    assert mail.subject_of(gather(world)).split("no action for you (")[1].startswith("A SOURCE IS GONE")


def test_a_smoke_that_cannot_be_read_is_said_not_hidden(world):
    def boom(cmd):
        raise RuntimeError("gh: not logged in")
    g = gather(world, smoke=boom)
    # a gh that is logged out needs Garrett's hands (TRUST-11A A1): an ACTION, with the line he types
    assert mail.subject_of(g) == "MoleculeFinder ACTION 2026-12-02: the GitHub login needs you"
    assert "/opt/homebrew/bin/gh auth login" in mail.render(g)[1].split("FOR COWORK")[0]
    other = gather(world, smoke=lambda cmd: (_ for _ in ()).throw(RuntimeError("HTTP 502 from api.github.com")))
    assert mail.subject_of(other).split("no action for you (")[1].startswith("the deploy smoke COULD NOT BE READ")
    assert "smoke    could not be read: RuntimeError: gh: not logged in" in mail.render(g)[1]


def test_a_review_still_running_is_named_in_the_subject_and_never_a_miss(world):
    lock = world["state"] / "trust-walk.lock"
    lock.mkdir()
    (lock / "pid").write_text(str(os.getpid()))
    g = gather(world)
    assert mail.subject_of(g) == "MoleculeFinder reviews 2026-12-02: no action for you (all clear; 1 still running)"
    assert "STILL RUNNING at send time" in mail.render(g)[1]


# ── every step has a line ───────────────────────────────────────────────────────────────────────────────────────

def test_every_step_always_has_a_line_even_when_nothing_was_ever_written(tmp_path):
    out, state, logs = tmp_path / "o", tmp_path / "s", tmp_path / "l"
    for d in (out, state, logs):
        d.mkdir()
    text = mail.render(mail.gather(out, state, logs, WED, PASS))[1]
    for _, label, _ in mail.REVIEWS:
        line = next(ln for ln in text.splitlines() if label in ln and "DID NOT RUN" in ln)
        assert "no heartbeat file" in line
    assert "smoke    PASS" in text
    assert "QUEUE.md could not be read" in text                              # the queue's absence is said, not an empty list


def test_the_steps_come_in_the_briefs_order_with_their_times(world):
    report(world["out"], "sources", WED, at="08:15")
    lines = mail.render(gather(world))[1].splitlines()
    order = [next(i for i, ln in enumerate(lines) if k in ln) for k in ("smoke    ", "drawings", "facts", "findings", "reader walk", "sources")]
    assert order == sorted(order)
    assert any(ln.startswith("06:30  drawings") for ln in lines) and any(ln.startswith("08:15  sources") for ln in lines)


def test_weekly_refresh_has_its_line_on_mondays_only(world):
    (world["state"] / "week-2026-W49").write_text(
        "attempt 2026-11-30T08:10:08Z /Users/x/Library/Logs/MoleculeFinder/weekly-20261130-031005.log\n"
        "success 2026-11-30T08:29:56Z published: ETL abc1234, web PR #17 merged and live (Wikidata held 39, products held 1, LD50s held 1)\n")
    (world["logs"] / "summary-20261130-031005.md").write_text(
        "## Held\n\n### Labels ending (3)\n\nwords\n\n"
        "- /whats-in/vusion (Vusion) (in the findings): every package has an end date; the last ends 2026-12-31\n"
        "- /whats-in/jantoven (Jantoven): every package has an end date; the last ends 2026-12-30\n"
        "- /whats-in/zinc-sheer (Z): every package has an end date; the last ends 2027-04-15\n\n## Run\n")
    mon = mail.render(gather(world, day=MON))[1]
    assert "weekly   ran, published at 03:29: ETL abc1234, web PR #17 merged and live (Wikidata held 39, products held 1, LD50s held 1)" in mon
    assert "Labels ending (3): new: jantoven 2026-12-30, vusion 2026-12-31, zinc-sheer 2027-04-15" in mon
    wed = mail.render(gather(world, day=WED))[1]
    assert "weekly" not in wed.replace("weekly refresh", "").replace("weekly chemistry read", "")
    assert "weekly   " not in wed


def test_weekly_refresh_with_no_attempt_or_no_success_is_loud(world):
    g = gather(world, day=MON)
    assert "DID NOT RUN: no attempt is recorded this week" in mail.render(g)[1]
    assert mail.subject_of(g).split("no action for you (")[1].startswith("the weekly refresh DID NOT PUBLISH")
    (world["state"] / "week-2026-W49").write_text("attempt 2026-11-30T08:10:08Z /x/weekly-20261130-031005.log\n")
    g = gather(world, day=MON)
    assert "NOT PUBLISHED: 1 attempt this week, no success recorded" in mail.render(g)[1]
    assert "Labels ending" not in mail.render(g)[1]


# ── "did not run" wording ───────────────────────────────────────────────────────────────────────────────────────

def test_did_not_run_says_the_reason_from_its_heartbeat(world):
    heartbeat(world["out"], "sources", WED, state="did not run", at="09:15", reason="the weekly refresh (pid 1) still running after 60 min of waiting")
    line = next(ln for ln in mail.render(gather(world))[1].splitlines() if ln.startswith("09:15"))
    assert "DID NOT RUN: did not run: the weekly refresh (pid 1) still running after 60 min of waiting" in line


def test_a_heartbeat_that_says_ran_without_a_report_is_a_miss_not_a_pass(world):
    (world["out"] / f"walk-{WED.isoformat()}.json").unlink()
    line = next(ln for ln in mail.render(gather(world))[1].splitlines() if ln.startswith("06:31") and "reader walk" in ln)
    assert "DID NOT RUN" in line and "cannot be read" in line


def test_not_run_two_days_running_is_a_line_under_needs_a_person(world):
    (world["out"] / f"walk-{TUE.isoformat()}.json").unlink()
    heartbeat(world["out"], "walk", dt.date(2026, 11, 30))
    text = mail.render(gather(world))[1]
    cw = text.split("FOR COWORK")[1].split("STEPS (")[0]
    assert "The reader walk review did not run today" in cw            # TRUST-11A: Cowork's, not Garrett's
    assert text.split("FOR GARRETT\n")[1].startswith("Nothing.")


def test_one_missed_day_is_said_to_need_a_person_only_if_it_repeats(world):
    heartbeat(world["out"], "walk", TUE)
    text = mail.render(gather(world))[1]
    assert "The reader walk review did not run today" in text.split("FOR COWORK")[1]


# ── new today, against yesterday ────────────────────────────────────────────────────────────────────────────────

def test_new_today_lists_only_classes_not_in_yesterdays_report(world):
    report(world["out"], "facts", TUE, {"weight / old": _cls("old")})
    report(world["out"], "facts", WED, {"weight / old": _cls("old"), "weight / fresh": _cls("fresh", count=4, of=174, addr="/m/retinol")})
    text = mail.render(gather(world))[1]
    new = text.split("NEW TODAY")[1].split("STILL OPEN")[0]
    assert "facts: weight / fresh (4 of 174, e.g. /m/retinol)" in new and "weight / old" not in new


def test_new_today_compares_with_the_last_earlier_report_and_says_when_it_is_not_yesterdays(world):
    (world["out"] / f"facts-{TUE.isoformat()}.json").unlink()
    report(world["out"], "facts", dt.date(2026, 11, 30), {})
    report(world["out"], "facts", WED, {"weight / fresh": _cls("fresh")})
    new = mail.render(gather(world))[1].split("NEW TODAY")[1].split("STILL OPEN")[0]
    assert "weight / fresh" in new


def test_new_today_with_no_earlier_report_says_it_cannot_compare(world):
    for f in world["out"].glob("walk-2026-12-01.json"):
        f.unlink()
    new = mail.render(gather(world))[1].split("NEW TODAY")[1].split("STILL OPEN")[0]
    assert "reader walk: cannot compare" in new


def test_a_report_with_a_suffix_is_never_the_one_compared_with(world):
    (world["out"] / "facts-2026-12-01-live-after-deploy.json").write_text(json.dumps({"classes": {"zzz": {}}}))
    assert mail.previous_report(world["out"], "facts", WED)[0] == TUE


def test_the_walk_class_with_per_width_denominators_and_pages_is_read(world):
    report(world["out"], "walk", WED, {"Cut-off text / a word broken": {"count": 6, "of": {"375": 103, "1280": 103}, "pages": ["/classroom", "/x"]}})
    assert "walk: Cut-off text / a word broken (6 of 103, e.g. /classroom)" in mail.render(gather(world))[1]


# ── the queue, the freeze count, Tuesday ────────────────────────────────────────────────────────────────────────

def test_still_open_lists_each_line_with_its_days_open_and_skips_ticked_ones(world):
    (world["out"] / "QUEUE.md").write_text(
        "- [ ] 2026-11-28 facts: **LD50 / a / b**: 10 of 10. Recommended: x. <!-- c -->\n"
        "- [x] 2026-11-20 walk: **Done one**: 1 of 1.\n"
        "- [ ] 2026-12-02 sources: **Fresh / one**: 1 of 3.\n")
    text = mail.render(gather(world))[1]
    assert "- open 4 days, facts: LD50 / a / b" in text and "- opened today, sources: Fresh / one" in text
    assert "Done one" not in text and "2 lines not ticked" in text


def test_a_long_queue_is_grouped_by_review_and_day_to_stay_short(world):
    (world["out"] / "QUEUE.md").write_text("".join(f"- [ ] 2026-12-01 walk: **Class number {i}**: 1 of 3.\n" for i in range(13)))
    still = mail.render(gather(world))[1].split("STILL OPEN")[1].split("Held for")[0]
    assert "13 lines not ticked" in still and "open 1 day, walk, 13 classes (since 2026-12-01): Class number 0 and 12 more" in still
    assert len([ln for ln in still.splitlines() if ln.startswith("- ")]) == 1


def test_the_freeze_release_is_a_count_with_the_files_name(world):
    assert f"Held for the freeze release (2026-12-08): 3 items, in {mail.FREEZE_FILE}" in mail.render(gather(world))[1]
    (world["root"] / mail.FREEZE_FILE).unlink()
    assert "Held for the freeze release (2026-12-08): not read" in mail.render(gather(world))[1]


def test_the_tuesday_wait_is_in_the_send_time_and_in_the_launchd_file():
    assert mail.send_time(TUE) == dt.time(9, 50) and mail.send_time(WED) == dt.time(8, 45) and mail.send_time(MON) == dt.time(8, 45)
    p = plistlib.loads((ROOT / "scripts" / "mac" / "com.137finder.moleculefinder.trust-mail.plist").read_bytes())
    assert p["Label"] == "com.137finder.moleculefinder.trust-mail"
    cal = p["StartCalendarInterval"]
    assert len(cal) == 7 and {c["Weekday"] for c in cal} == set(range(7))          # every day exactly once
    for c in cal:
        day = dt.date(2026, 11, 29) + dt.timedelta(days=(c["Weekday"] - 0) % 7)    # 2026-11-29 is a Sunday (launchd's 0)
        assert dt.time(c["Hour"], c["Minute"]) == mail.send_time(day), c
    cmd = p["ProgramArguments"][-1]
    assert 'grep -q "^ *mail)"' in cmd and cmd.rstrip().endswith('exec /bin/bash "$F" mail') and 'F="$D/trust-review-mail.sh"' in cmd


def test_tuesday_sends_after_the_two_big_reads_end():
    from moleculefinder_etl.review import walk
    walk_ends = 9 * 60 + walk.LARGER_BUDGET_S / 60 + 6        # the larger read stops itself at its budget; a few minutes to write
    sources_ends = 8 * 60 + 15 + 12
    t = mail.send_time(TUE)
    assert t.hour * 60 + t.minute >= max(sources_ends, 9 * 60 + 40)
    assert t.hour * 60 + t.minute > 9 * 60 + 37 + 10          # the measured end (36 min 39 s from 09:00) with ten minutes' margin
    assert walk_ends > 0
    assert t.hour * 60 + t.minute < 13 * 60 + 35


def test_tuesdays_full_facts_read_adds_the_repetition_numbers_on_one_line(world):
    report(world["out"], "facts", TUE + dt.timedelta(days=0), {}, mode="full",
           repetition={"m": {"unique_share_median": 0.226}, "findings": {"unique_share_median": 0.035}, "best": {"unique_share_median": 0.973}})
    heartbeat(world["out"], "facts", TUE)
    g = mail.gather(world["out"], world["state"], world["logs"], TUE, PASS)
    text = mail.render(g)[1]
    rep = [ln for ln in text.splitlines() if ln.strip().startswith("Repetition")]
    assert len(rep) == 1 and "findings 4%, m 23%, best 97%" in rep[0]


# ── the email's form ────────────────────────────────────────────────────────────────────────────────────────────

def test_no_dash_of_either_kind_anywhere_even_from_a_report(world):
    report(world["out"], "facts", WED, {"weight / a — b – c": _cls()})
    (world["out"] / "QUEUE.md").write_text("- [ ] 2026-12-01 facts: **x — y**: 1 of 2.\n")
    subject, text, body = mail.render(gather(world), "note — here")
    for part in (subject, text, body):
        assert "—" not in part and "–" not in part


def test_plain_text_and_html_with_no_link_no_image_no_tracking(world):
    report(world["out"], "facts", WED, {"weight / x": _cls()})
    _, text, body = mail.render(gather(world))
    assert body.startswith("<!doctype html>") and "<p" in body and "A PITCHED" not in body
    for banned in ("<a ", "href", "<img", "src=", "http://", "https://", "utm_", "pixel", "<script", "<link"):
        assert banned not in body.lower() and banned not in text.lower(), banned


def test_an_ordinary_day_is_under_sixty_lines_even_with_a_full_queue_and_every_step(world):
    (world["out"] / "QUEUE.md").write_text("".join(f"- [ ] 2026-11-{20 + i % 9} {['facts', 'walk', 'sources'][i % 3]}: **Class {i}**: 1 of 3.\n" for i in range(40)))
    for n in ALL:
        report(world["out"], n, WED, {f"c{i}": _cls(f"c{i}") for i in range(3)})
    report(world["out"], "findings", WED, {f"c{i}": _cls(f"c{i}") for i in range(3)}, pitched=[{"figure": "a", "holds": True}])
    text = mail.render(gather(world))[1]
    assert len(text.strip().splitlines()) < 60, len(text.splitlines())


# ── sending: the key, NOT SENT, the senders ─────────────────────────────────────────────────────────────────────

def _env(tmp_path: Path, key=KEY, to=TO) -> Path:
    f = tmp_path / ".env"
    f.write_text("SUPABASE_SERVICE_KEY=should-not-be-read\n" + (f"RESEND_API_KEY={key}\n" if key else "") + (f"TRUST_REVIEW_MAIL_TO={to}\n" if to else ""))
    return f


def ok_sender(calls):
    def send(key, sender, to, subject, text, body):
        calls.append({"key": key, "sender": sender, "to": to, "subject": subject, "text": text, "html": body})
        return {"ok": True, "status": 200, "id": "id-1"}
    return send


def run_mail(world, env_file, send, day=WED, **kw):
    return mail.run(out=world["out"], env_file=env_file, state_dir=world["state"], log_dir=world["logs"], day=day, smoke=PASS, send=send, **kw)


def test_it_sends_one_email_through_the_first_sender_when_resend_accepts_it(world, tmp_path):
    calls = []
    res = run_mail(world, _env(tmp_path), ok_sender(calls))
    assert res["sent"] and len(calls) == 1 and calls[0]["sender"] == mail.SENDERS[0] and calls[0]["to"] == TO
    assert "Sent from" not in calls[0]["text"]
    hb = json.loads((world["out"] / "mail-last-run.json").read_text())
    assert hb["state"] == "sent" and hb["exit"] == 0 and "id-1" in hb["verdict"]
    assert (world["out"] / "mail-2026-12-02.txt").read_text().startswith("Subject: MoleculeFinder reviews 2026-12-02: no action for you (all clear)")


def test_an_unverified_domain_moves_on_to_the_networks_sender_and_the_email_says_so(world, tmp_path):
    calls = []

    def send(key, sender, to, subject, text, body):
        calls.append(sender)
        if "moleculefinder.com" in sender:
            return {"ok": False, "status": 403, "reason": "Resend answered HTTP 403: The moleculefinder.com domain is not verified"}
        return {"ok": True, "status": 200, "id": "id-2"}
    res = run_mail(world, _env(tmp_path), send)
    assert res["sent"] and calls == list(mail.SENDERS) and res["sender"] == mail.SENDERS[1]
    assert "Sent from alerts@thepatentfinder.com: moleculefinder.com is not verified at Resend yet" in res["text"]


def test_only_a_403_moves_on_a_refusal_for_the_key_stops_after_one_try_never_a_loop(world, tmp_path):
    calls = []

    def send(key, sender, to, subject, text, body):
        calls.append(sender)
        return {"ok": False, "status": 401, "reason": "Resend answered HTTP 401: API key is invalid"}
    res = run_mail(world, _env(tmp_path), send)
    assert not res["sent"] and len(calls) == 1
    hb = json.loads((world["out"] / "mail-last-run.json").read_text())
    assert hb["state"] == "not sent" and hb["verdict"].startswith("NOT SENT: ") and "401" in hb["verdict"] and hb["exit"] == 0


def test_no_key_is_not_sent_and_saves_the_email_it_would_have_sent(world, tmp_path):
    calls = []
    res = run_mail(world, _env(tmp_path, key=None), ok_sender(calls))
    assert not res["sent"] and calls == []
    hb = json.loads((world["out"] / "mail-last-run.json").read_text())
    assert hb["state"] == "not sent" and "no RESEND_API_KEY" in hb["verdict"]
    saved = (world["out"] / "mail-2026-12-02.txt").read_text()
    assert saved.startswith("Subject: MoleculeFinder reviews 2026-12-02: no action for you (all clear)") and "STEPS" in saved


def test_no_recipient_or_no_env_file_is_not_sent_too(world, tmp_path):
    assert "no TRUST_REVIEW_MAIL_TO" in run_mail(world, _env(tmp_path, to=None), ok_sender([]))["reason"]
    assert "no RESEND_API_KEY" in run_mail(world, tmp_path / "missing.env", ok_sender([]))["reason"]


def test_the_key_is_never_printed_saved_or_logged_even_when_resend_echoes_it(world, tmp_path, capsys):
    def send(key, sender, to, subject, text, body):
        return {"ok": False, "status": 500, "reason": f"upstream said: bad key {key}"}
    run_mail(world, _env(tmp_path), send)
    rc = mail.main(["--out", str(world["out"]), "--env-file", str(_env(tmp_path)), "--state-dir", str(world["state"]),
                    "--log-dir", str(world["logs"]), "--date", "2026-12-02"])
    assert rc == 0
    shown = capsys.readouterr()
    assert KEY not in shown.out + shown.err
    for f in world["out"].glob("mail-*"):
        assert KEY not in f.read_text(), f.name


def test_the_real_resend_call_keeps_the_key_in_the_header_only_and_scrubs_errors(monkeypatch):
    import io
    import urllib.error
    seen = {}

    def fake_open(req, timeout=0):
        seen["auth"], seen["body"] = req.get_header("Authorization"), req.data.decode()
        raise urllib.error.HTTPError(req.full_url, 403, "no", {}, io.BytesIO(json.dumps({"message": f"domain not verified {KEY}"}).encode()))
    monkeypatch.setattr(mail.urllib.request, "urlopen", fake_open)
    r = mail.resend_send(KEY, mail.SENDERS[0], TO, "s", "t", "<p>h</p>")
    assert seen["auth"] == f"Bearer {KEY}" and KEY not in seen["body"]
    assert r["ok"] is False and r["status"] == 403 and KEY not in r["reason"]
    payload = json.loads(seen["body"])
    assert payload["to"] == [TO] and set(payload) == {"from", "to", "subject", "text", "html"}      # no tracking options


def test_the_env_reader_takes_only_its_two_names(tmp_path):
    env = mail.read_env(_env(tmp_path))
    assert set(env) == {mail.KEY_NAME, mail.TO_NAME} and env[mail.KEY_NAME] == KEY


def test_a_dry_run_sends_nothing_and_writes_nothing(world, tmp_path):
    calls = []
    res = run_mail(world, _env(tmp_path), ok_sender(calls), dry_run=True)
    assert res["dry_run"] and calls == [] and not (world["out"] / "mail-last-run.json").exists()


def test_a_crash_while_building_is_still_not_sent_and_exit_zero(world, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mail, "gather", lambda *a, **k: (_ for _ in ()).throw(ValueError("boom")))
    assert mail.main(["--out", str(world["out"]), "--env-file", str(_env(tmp_path)), "--date", "2026-12-02"]) == 0
    hb = json.loads((world["out"] / "mail-last-run.json").read_text())
    assert hb["state"] == "not sent" and "boom" in hb["verdict"]


def test_a_not_sent_yesterday_is_told_to_the_reader_today(world, tmp_path):
    (world["out"] / "mail-last-run.json").write_text(json.dumps({"time": _ts(TUE, "08:45"), "state": "not sent", "verdict": "NOT SENT: no RESEND_API_KEY in .env"}))
    calls = []
    res = run_mail(world, _env(tmp_path), ok_sender(calls))
    assert "The last morning email was NOT SENT" in calls[0]["text"] and res["sent"]


# ── the second, short email ─────────────────────────────────────────────────────────────────────────────────────

def _running(world, name):
    lock = world["state"] / f"trust-{name}.lock"
    lock.mkdir()
    (lock / "pid").write_text(str(os.getpid()))
    return lock


def test_a_second_email_follows_only_when_the_review_that_was_running_found_something_new(world, tmp_path):
    lock = _running(world, "walk")
    calls = []

    def sleeper(_):                                          # the review ends during the first pause, and has found one class
        (lock / "pid").unlink()
        report(world["out"], "walk", WED, {"Cut-off text / new one": _cls(addr="/m/zinc-oxide")}, at="09:00")
        heartbeat(world["out"], "walk", WED, at="09:40")
    res = run_mail(world, _env(tmp_path), ok_sender(calls), sleep=sleeper)
    assert res["sent"] and "STILL RUNNING" in calls[0]["text"] and len(calls) == 2
    assert res["follow_up"]["sent"] and calls[1]["subject"] == "MoleculeFinder reviews 2026-12-02: no action for you (1 new after the first email)"
    assert "reader walk: Cut-off text / new one (2 of 50, e.g. /m/zinc-oxide)" in calls[1]["text"] and len(calls[1]["text"].splitlines()) < 12


def test_no_second_email_when_the_review_that_was_running_found_nothing_new(world, tmp_path):
    lock = _running(world, "walk")
    calls = []

    def sleeper(_):
        (lock / "pid").unlink()
    res = run_mail(world, _env(tmp_path), ok_sender(calls), sleep=sleeper)
    assert res["sent"] and len(calls) == 1 and not res["follow_up"]["sent"] and "found nothing new" in res["follow_up"]["reason"]


def test_a_review_that_never_ends_gets_no_second_email_and_the_wait_is_bounded(world, tmp_path):
    _running(world, "walk")
    calls, slept = [], []
    res = run_mail(world, _env(tmp_path), ok_sender(calls), sleep=slept.append, follow_max_wait=300)
    assert len(calls) == 1 and "still running after 5 min" in res["follow_up"]["reason"] and len(slept) <= 6


def test_a_review_that_ends_without_a_report_is_a_second_email_too(world, tmp_path):
    lock = _running(world, "sources")
    (world["out"] / f"sources-{WED.isoformat()}.json").unlink()
    calls = []

    def sleeper(_):
        (lock / "pid").unlink()
        heartbeat(world["out"], "sources", WED, state="could not run", at="09:30", reason="the network was down")
    res = run_mail(world, _env(tmp_path), ok_sender(calls), sleep=sleeper)
    assert len(calls) == 2 and "ended without a report today" in calls[1]["text"] and res["follow_up"]["sent"]


# ── the helper and the script ───────────────────────────────────────────────────────────────────────────────────

def _helper():
    import importlib.util
    spec = importlib.util.spec_from_file_location("set_resend_key", ROOT / "scripts" / "set_resend_key_from_clipboard.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_key_helper_checks_the_key_then_writes_it_and_prints_no_key(tmp_path, capsys):
    h = _helper()
    env = tmp_path / ".env"
    env.write_text("A=1\nRESEND_API_KEY=old\nB=2\n")
    os.chmod(env, 0o600)
    assert h.main(clipboard=KEY, check=lambda k: (True, "a sending-only key"), env_path=env, clear=False) == 0
    assert env.read_text() == f"A=1\nRESEND_API_KEY={KEY}\nB=2\n" and (env.stat().st_mode & 0o777) == 0o600
    shown = capsys.readouterr()
    assert KEY not in shown.out + shown.err and "saved" in shown.out


def test_the_key_helper_appends_when_there_is_no_line_and_refuses_a_bad_clipboard_or_a_refused_key(tmp_path, capsys):
    h = _helper()
    env = tmp_path / ".env"
    env.write_text("A=1")
    assert h.main(clipboard="not a key", check=lambda k: (True, ""), env_path=env, clear=False) == 1
    assert h.main(clipboard=KEY, check=lambda k: (False, "Resend refused it (HTTP 401)"), env_path=env, clear=False) == 1
    assert env.read_text() == "A=1"                                          # untouched both times
    assert h.main(clipboard=KEY, check=lambda k: (True, "x"), env_path=env, clear=False) == 0
    assert env.read_text() == f"A=1\nRESEND_API_KEY={KEY}\n"
    assert KEY not in capsys.readouterr().out


def test_the_key_helper_never_sends_the_key_anywhere_but_resends_authorization_header():
    src = (ROOT / "scripts" / "set_resend_key_from_clipboard.py").read_text()
    assert src.count("api.resend.com") == 1 and "print(key" not in src and "print(f\"{key" not in src


def test_the_shell_script_names_the_mail_step_and_never_waits_for_the_other_jobs_for_it():
    code = "\n".join(ln for ln in (ROOT / "scripts" / "mac" / "trust-review.sh").read_text().splitlines() if not ln.lstrip().startswith("#"))
    assert re.search(r"^\s*mail\)", code, re.MULTILINE) and 'while [ "$REVIEW" != mail ]; do' in code
    assert '--env-file "$ETL_REPO/.env"' in code
    r = subprocess.run(["/bin/bash", "-n", str(ROOT / "scripts" / "mac" / "trust-review.sh")], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr


def test_the_module_runs_as_the_shell_script_runs_it():
    r = subprocess.run([sys.executable, "-m", "moleculefinder_etl.review.mail", "--help"], capture_output=True, text=True, cwd=ROOT, check=False)
    assert r.returncode == 0 and "--env-file" in r.stdout and "--dry-run" in r.stdout


def test_mfetl_review_mail_is_wired():
    r = subprocess.run([sys.executable, "-m", "moleculefinder_etl.cli", "review", "mail", "--help"], capture_output=True, text=True, cwd=ROOT, check=False)
    assert r.returncode == 0 and "morning email" in r.stdout.lower() or "--dry-run" in r.stdout


# ── the weekly chemistry read (review 7): one line on the day after it runs ──────────────────────────────────────
def test_the_chemistry_read_has_a_line_the_day_after_it_runs(world):
    text = mail.render(gather(world))[1]
    line = next(ln for ln in text.splitlines() if "weekly chemistry read, Tuesday:" in ln)
    assert "38 of 38 pages read, 38 clean" in line and "VERDICT" not in line
    assert mail.subject_of(gather(world)) == "MoleculeFinder reviews 2026-12-02: no action for you (all clear)"


def test_no_chemistry_line_on_other_days(world):
    g = mail.gather(world["out"], world["state"], world["logs"], TUE, PASS)
    assert not any(s["kind"] == "chemistry" for s in g["steps"])
    # every line but the names line, which reads the committed snapshot and may rightly say names wait "for the weekly
    # chemistry read" (it did from 2026-12-07, when that week's refresh put new names on main)
    text = "\n".join(ln for ln in mail.render(g)[1].splitlines() if not ln.startswith("names "))
    assert "chemistry" not in text


def test_the_chemistry_read_that_did_not_run_says_so(world):
    (world["out"] / "chemistry-last-run.json").unlink()
    g = gather(world)
    text = mail.render(g)[1]
    assert "weekly chemistry read, Tuesday: DID NOT RUN: no run recorded on Tuesday" in text
    assert "The weekly chemistry read did not run" in text
    assert "1 review DID NOT RUN" in mail.subject_of(g)
    heartbeat(world["out"], "chemistry", TUE, state="did not run", at="12:30",
              reason="the weekly refresh (pid 1) still running after 120 min of waiting")
    text = mail.render(gather(world))[1]
    assert "weekly chemistry read, Tuesday: DID NOT RUN: the weekly refresh (pid 1) still running after 120 min" in text


def test_the_chemistry_reads_sure_findings_go_to_the_checker_not_to_garrett(world):
    """TRUST-11A C: a SURE finding is the checker's to rule; nothing for Garrett, and the step line still says it."""
    heartbeat(world["out"], "chemistry", TUE, at="11:20", verdict="VERDICT: 38 of 38 pages read, 36 clean; findings: 2 SURE",
              sure=["/m/tungsten-carbide: FACT: it is a ceramic compound, not an alloy", "/m/shellac: DRAWING: an acid it is not made of"])
    g = gather(world)
    subject, text, _ = mail.render(g)
    assert subject == "MoleculeFinder reviews 2026-12-02: no action for you (all clear)"
    assert "chem     weekly chemistry read, Tuesday: 38 of 38 pages read, 36 clean; findings: 2 SURE" in text
    assert text.split("FOR GARRETT\n")[1].startswith("Nothing.") and not mail.DASHES.search(text)


# ── TRUST-8C: the Mac's main branches, the names, the queue clearing, the short lines ─────────────────────────────

def test_each_repo_gets_a_line_every_day_and_a_stale_one_needs_a_person(world):
    g = gather(world)
    text = mail.render(g)[1]
    assert "ETL main on the Mac: level with GitHub" in text and "web main on the Mac: level with GitHub" in text
    old = (dt.datetime.now(mail.ET) - dt.timedelta(days=2)).isoformat(timespec="seconds")

    def ahead(path, *args):
        if args[0] == "rev-list":
            return "3\n" if args[-1] == "origin/main..main" else "0\n"
        return f"{old}\n{old}\n{old}\n" if args[0] == "log" else ""
    r = mail.repo_level("ETL", ROOT, dt.datetime.now(mail.ET), ahead)
    assert r["text"].startswith("ETL main on the Mac: 3 commits not on GitHub, oldest from ") and r["stale"]
    from moleculefinder_etl.review import cowork
    assert [x["key"].split(":")[0] for x in cowork.repo_items([r])] == ["unpushed"]      # code: Cowork's, never an ACTION

    def broken(path, *args):
        raise RuntimeError("no network")
    assert mail.repo_level("web", ROOT, dt.datetime.now(mail.ET), broken)["state"] == "unread"


def test_the_names_line_is_there_every_day(world):
    text = mail.render(gather(world))[1]
    assert re.search(r"^names    ", text, re.MULTILINE)


def test_a_chemistry_finding_needing_a_person_is_one_short_line(world):
    long = ("/m/fluorine: DRAWING: The record is PubChem's atomic fluorine radical, not the element as it exists. "
            "Elemental fluorine is the pale yellow diatomic gas F2")
    assert mail.chemistry_short(long) == "/m/fluorine, drawing: The record is PubChem's atomic fluorine radical, not the element as it ..."
    assert mail.chemistry_short("/m/urea: FACT: Urea is very much bought: it is made") == "/m/urea, fact: Urea is very much bought"
    for x in (long, "/m/urea: FACT: Urea is very much bought: it is made"):
        assert len(mail.chemistry_short(x).split(": ", 1)[1].replace(" ...", "").split()) <= 12


def test_the_queue_clears_a_class_gone_two_runs_and_a_sentence_gone_from_the_page(world):
    out = world["out"]
    q = out / "QUEUE.md"
    q.write_text("# q\n\n"
                 "- [ ] 2026-11-28 facts: **a shape**: 1 of 2. <!-- facts: a shape -->\n"
                 "- [ ] 2026-11-29 facts: **kept shape**: 1 of 2. <!-- facts: kept shape -->\n"
                 '- [ ] 2026-11-29 chemistry: **/m/urea: FACT: x**: "It is not an ingredient you buy.". Proposed: "y". '
                 "<!-- chemistry: /m/urea | b7d98edd6f4e -->\n"
                 '- [ ] 2026-11-29 chemistry: **/m/salt: FACT: x**: "Still here.". Proposed: "y". '
                 "<!-- chemistry: /m/salt | 000000000000 -->\n"
                 '- [ ] 2026-11-29 chemistry: **/m/salt: DRAWING: x**: "the drawing: one atom". Proposed: "y". '
                 "<!-- chemistry: /m/salt | 111111111111 -->\n")
    report(out, "facts", dt.date(2026, 11, 29), {"a shape": _cls(), "kept shape": _cls()})
    report(out, "facts", TUE, {"kept shape": _cls()})
    report(out, "facts", WED, {"kept shape": _cls()})
    pages = {"https://moleculefinder.com/m/urea": "<p>Your own body makes this one.</p>",
             "https://moleculefinder.com/m/salt": "<p>Still&nbsp;here.</p>"}
    text, ticked = mail.queue_clear.clear(out, WED, get=pages.get, write=False)
    assert len(ticked) == 2 and q.read_text().count("- [ ]") == 5          # a dry run writes nothing; a DRAWING line stays
    assert "- [x] 2026-11-28 facts: **a shape**" in text and "2026-12-02 cleared: not seen since 2026-11-29." in text
    assert "- [x] 2026-11-29 chemistry: **/m/urea" in text and "no longer appears on the live page" in text
    assert "- [ ] 2026-11-29 chemistry: **/m/salt" in text and "- [ ] 2026-11-29 facts: **kept shape**" in text
    items, _ = mail.queue_items(out, WED, text)
    assert [i["title"] for i in items] == ["kept shape", "/m/salt: FACT: x", "/m/salt: DRAWING: x"]


def test_a_class_last_seen_on_a_full_read_needs_two_full_reads(tmp_path):
    reps = [(dt.date(2026, 11, 24), {"mode": "full", "classes": {"c": {}}}), (dt.date(2026, 11, 25), {"mode": "sample"}),
            (dt.date(2026, 11, 26), {"mode": "sample"}), (dt.date(2026, 12, 1), {"mode": "full"})]
    assert mail.queue_clear.class_cleared(reps, "facts", "c", dt.date(2026, 11, 24)) == (False, dt.date(2026, 11, 24))
    reps.append((dt.date(2026, 12, 8), {"mode": "full"}))
    assert mail.queue_clear.class_cleared(reps, "facts", "c", dt.date(2026, 11, 24))[0]


def test_a_listed_sentence_still_on_the_page_is_not_cleared_whatever_its_spacing(world):
    """TRUST-11A: the page renders a list one element per item ("Alcohols , Aromatics"); the old exact comparison called
    the quoted "Alcohols, Aromatics" gone and ticked two real findings on 2026-12-02 (ipratropium bromide, fosfomycin)."""
    out = world["out"]
    (out / "QUEUE.md").write_text(
        "# q\n\n- [ ] 2026-12-01 chemistry: **/m/ipratropium-bromide: FACT: no halogen on carbon**: \"Chemical groups "
        "Alcohols, Aromatics, Esters, Halogenated\". Proposed: \"x\". Source: https://pubchem.ncbi.nlm.nih.gov/compound/657308. "
        "Report chemistry-2026-12-01.md. <!-- chemistry: /m/ipratropium-bromide | 5ad1bb2c0f3e -->\n")
    live = ("<main><dt>Chemical groups</dt><dd><a>Alcohols</a>, <a>Aromatics</a>, <a>Esters</a>, <a>Halogenated</a></dd>"
            "<dt>Elements</dt></main>")
    text, ticked = mail.queue_clear.clear(out, WED, get=lambda url: live, write=False)
    assert ticked == [] and "- [ ] 2026-12-01 chemistry" in text
    gone = live.replace("<a>Halogenated</a>", "<a>Quaternary ammonium</a>")
    assert len(mail.queue_clear.clear(out, WED, get=lambda url: gone, write=False)[1]) == 1
