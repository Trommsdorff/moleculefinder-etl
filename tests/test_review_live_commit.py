"""Which commit is live, and the smoke line (the weekly-failure brief of 2026-12-08, section C2). On 2026-12-07 the data
PR's commit 219f88c had a PREVIEW build that failed; its smoke run failed to START (startup_failure, no job), and the
email said "smoke FAILED: commit 219f88c" while the chemistry read and the checker took 219f88c as the live commit.
Production was 199b7fe, whose smoke passed on 2026-12-03. "Live" is the last production deploy whose smoke PASSED."""
from __future__ import annotations

import json

import pytest

from moleculefinder_etl.review import cowork, mail

# the real list of 2026-12-08 (gh run list --workflow smoke.yml), newest first, trimmed
RUNS_1208 = [
    {"conclusion": "skipped", "status": "completed", "headSha": "687e113f" + "0" * 32, "createdAt": "2026-12-07T23:13:00Z",
     "databaseId": 47942100000, "event": "deployment_status", "headBranch": "data/snapshot-2026-12-07"},
    {"conclusion": "startup_failure", "status": "completed", "headSha": "219f88c46bc0739fb950c2b7184b05a985c184a6",
     "createdAt": "2026-12-07T19:14:00Z", "databaseId": 47899738330, "event": "deployment_status",
     "headBranch": "data/snapshot-2026-12-07"},
    {"conclusion": "success", "status": "completed", "headSha": "199b7fed" + "0" * 32, "createdAt": "2026-12-03T23:28:00Z",
     "databaseId": 47227715377, "event": "deployment_status", "headBranch": "main"},
]


def fake(runs):
    return lambda cmd: json.dumps(runs)


def test_a_previews_run_that_never_started_is_neither_the_smoke_line_nor_the_live_commit():
    line = mail.smoke_line(fake(RUNS_1208))
    assert line["state"] == "pass" and "199b7fe" in line["text"] and "219f88c" not in line["text"]
    live = mail.live_deploy(fake(RUNS_1208))
    assert live["sha"].startswith("199b7fed") and live["run"] == 47227715377


def test_a_production_smoke_that_did_not_start_is_said_as_that_and_live_stays_the_last_pass():
    runs = [{**RUNS_1208[1], "headBranch": "main"}, RUNS_1208[2]]
    line = mail.smoke_line(fake(runs))
    assert line["state"] == "not started" and line["text"].startswith("DID NOT START (startup_failure): commit 219f88c")
    assert mail.live_deploy(fake(runs))["sha"].startswith("199b7fed")
    items = cowork.smoke_items(line)
    assert len(items) == 1 and items[0]["key"] == "smoke-not-started:47899738330"
    assert cowork.smoke_items(mail.smoke_line(fake(RUNS_1208))) == []


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "action_required"])
def test_a_smoke_that_did_not_pass_never_makes_its_commit_live(conclusion):
    runs = [{**RUNS_1208[2], "headSha": "abcdef1" + "0" * 33, "conclusion": conclusion, "databaseId": 1}, RUNS_1208[2]]
    assert mail.live_deploy(fake(runs))["sha"].startswith("199b7fed")
    if conclusion == "failure":
        assert mail.smoke_line(fake(runs))["state"] == "fail"


def test_no_passed_production_smoke_means_the_live_commit_is_unknown():
    with pytest.raises(mail.LiveUnknown, match="whose smoke passed"):
        mail.live_deploy(fake(RUNS_1208[:2]))


def test_the_run_list_asks_for_the_branch():
    seen = {}

    def run(cmd):
        seen["cmd"] = cmd
        return "[]"
    mail.smoke_runs(run)
    assert "headBranch" in seen["cmd"][seen["cmd"].index("--json") + 1]
