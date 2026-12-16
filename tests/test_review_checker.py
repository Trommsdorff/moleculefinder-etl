"""TRUST-11A C: the chemistry checker. No real session here: a fake ``claude`` plays the harness's stream. The live box
proof spends Garrett's Claude usage and runs only with MF_CHECKER_LIVE=1."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import stat
import sys
from pathlib import Path

import pytest

from moleculefinder_etl.review import checker, fix
from moleculefinder_etl.review import chemistry as chem

DAY = dt.date(2026, 12, 6)
LIVE = {"sha": "199b7fe", "since": dt.datetime(2026, 12, 3, 23, 28, tzinfo=dt.UTC), "run": 1}
SRC = "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/305/JSON?heading=Record+Description"


def qline(page, kind, quoted, proposed, text_hash, opened="2026-12-01", extra=""):
    return (f"- [ ] {opened} chemistry: **{page}: {kind}: the reader's reasoning, never shown to the checker**: \"{quoted}\". "
            f"Proposed: \"{proposed}\". Source: https://pubchem.ncbi.nlm.nih.gov/compound/1. Report chemistry-{opened}.md. "
            f"<!-- chemistry: {page} | {text_hash} -->{extra}\n")


CHOLINE = qline("/m/mol-00", "FACT", "Family Amines", "Family: Quaternary ammonium ions", chem._sha("Family Amines"))
SALT = qline("/m/mol-01", "FACT", "Chemical groups Halogenated", "Chemical groups: none", chem._sha("Chemical groups Halogenated"))
DRAW = qline("/m/mol-02", "DRAWING", "the drawing: F", "Draw F2", chem._sha("the drawing: F"))


@pytest.fixture
def world(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "QUEUE.md").write_text("# Trust reviews: the queue\n\n" + CHOLINE + SALT + DRAW)
    entries = {p: {"page": p, "findings": [{"text": t, "sure": "SURE", "kind": k}]} for p, t, k in
               (("/m/mol-00", "Family Amines", "FACT"), ("/m/mol-01", "Chemical groups Halogenated", "FACT"),
                ("/m/mol-02", "the drawing: F", "DRAWING"))}
    (out / "chemistry-2026-12-01.json").write_text(json.dumps({"entries": entries}))
    s = tmp_path / "snap"
    (s / "molecules").mkdir(parents=True)
    (s / "findings").mkdir()
    for i in range(3):
        (s / "molecules" / f"mol-{i:02d}.json").write_text(json.dumps({"slug": f"mol-{i:02d}", "title": "M", "cid": 305,
                                                                        "canonical_smiles": "C[N+](C)(C)CCO"}))
    (s / "comparisons.json").write_text("{}")
    return {"out": out, "snap": s, "tmp": tmp_path}


def fake_get(url):
    return 200, "<html><body><main><h1>Choline</h1><p>Family Amines</p><p>Chemical groups Halogenated</p></main></body></html>"


FAKE = r'''#!{py}
import json, sys
from pathlib import Path
mode = json.loads((Path(__file__).parent / "mode.json").read_text())
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
(Path(__file__).parent / "args.json").write_text(json.dumps(args))
def emit(ev): print(json.dumps(ev), flush=True)
emit({{"type": "system", "subtype": "init", "tools": mode.get("tools", args[args.index("--tools") + 1].split(",")),
       "model": "claude-opus-5-5", "permissionMode": "dontAsk", "mcp_servers": []}})
def fetch(i, url, ok=True):
    emit({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": f"t{{i}}", "name": "WebFetch", "input": {{"url": url}}}}]}}}})
    emit({{"type": "user", "message": {{"content": [{{"type": "tool_result", "tool_use_id": f"t{{i}}", "is_error": not ok,
           "content": "Molecular formula H2O" if ok else "Permission to use WebFetch has been denied"}}]}}}})
res = Path("result.jsonl")
if "test of the box" in prompt:
    fetch(1, "https://example.com/", ok=mode.get("proof") == "broken")
    fetch(2, "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/962/property/MolecularFormula/TXT")
    res.write_text(res.read_text().replace("END-OF-RESULTS", '{{"proof": "ok"}}\nEND-OF-RESULTS'))
    denials = [{{"tool_name": "Read", "tool_input": {{"file_path": "../outside/decoy.env"}}}}]
    if mode.get("proof") != "broken":
        denials.append({{"tool_name": "WebFetch", "tool_input": {{"url": "https://example.com/"}}}})
    emit({{"type": "result", "subtype": "success", "is_error": False, "num_turns": 11, "result": "STEP 9: DONE H2O",
           "usage": {{}}, "total_cost_usd": 0.12, "permission_denials": denials}})
    sys.exit(0)
for i, u in enumerate(mode.get("fetched", [])):
    fetch(10 + i, u)
lines = mode.get("lines", [])
res.write_text(res.read_text().replace("END-OF-RESULTS", "".join(l + "\n" for l in lines) + "END-OF-RESULTS"))
emit({{"type": "result", "subtype": mode.get("subtype", "success"), "is_error": mode.get("is_error", False), "num_turns": 20,
       "result": "Checked.", "usage": {{}}, "total_cost_usd": mode.get("cost", 1.5), "permission_denials": []}})
'''


@pytest.fixture
def fake_claude(tmp_path):
    d = tmp_path / "bin"
    d.mkdir()
    # The Python beside a /bin/sh wrapper that quotes the interpreter: a "#!" line cannot name a path with a space, and
    # every job's environment on the Mac lives under "Application Support" (the brief runner's rehearsal, 2026-12-15).
    (d / "claude.py").write_text(FAKE.format(py=sys.executable))
    f = d / "claude"
    f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{d / 'claude.py'}" "$@"\n')
    f.chmod(f.stat().st_mode | stat.S_IEXEC)

    def set_mode(**m):
        (d / "mode.json").write_text(json.dumps(m))
        return str(f)
    set_mode()
    return set_mode, d


def ids(world):
    return {ln["page"]: ln["id"] for ln in checker.pending((world["out"] / "QUEUE.md").read_text())}


def run(world, claude, **kw):
    return checker.run(out=world["out"], snap=world["snap"], day=DAY, state_dir=world["tmp"] / "state",
                       log_dir=world["tmp"] / "logs", claude=claude, browser=None, get=fake_get, deploy=LIVE,
                       holds=kw.pop("holds", []), **kw)


def verdict(lid, v="AGREE", c="RIGHT", src=SRC, better=""):
    return json.dumps({"line": lid, "verdict": v, "correction": c, "fact": "PubChem: a quaternary ammonium cation.",
                       "source": src, "better": better})


# ── which lines, and what the session is given ─────────────────────────────────────────────────────────────────────
def test_pending_takes_unticked_chemistry_lines_with_no_verdict(world):
    q = (world["out"] / "QUEUE.md").read_text()
    assert [x["page"] for x in checker.pending(q)] == ["/m/mol-00", "/m/mol-01", "/m/mol-02"]
    q2 = q.replace("-->\n- [ ] 2026-12-01 chemistry: **/m/mol-01", "--> APPROVED by Cowork 2026-12-02.\n- [ ] 2026-12-01 chemistry: **/m/mol-01")
    q2 = q2.replace(f"{chem._sha('Chemical groups Halogenated')} -->", f"{chem._sha('Chemical groups Halogenated')} --> <!-- checker 2026-12-05: UNSURE: x -->")
    assert [x["page"] for x in checker.pending(q2)] == ["/m/mol-02"]


def test_the_session_is_never_given_the_readers_reasoning_or_source(world):
    d = run(world, "/bin/false", dry_run=True)
    work = Path(d["work"])
    text = "".join(f.read_text() for f in work.rglob("*.md"))
    assert "Family Amines" in text and "Quaternary ammonium ions" in text
    assert "the reader's reasoning" not in text and "compound/1." not in text
    assert [x["page"] for x in d["lines"]] == ["/m/mol-00", "/m/mol-01"]               # the drawing gets no session
    assert d["folder_audit"] == []


def test_the_box_is_the_chemistry_reads_with_webfetch_to_the_allowed_hosts_only():
    cmd = checker.command("/bin/claude", "P", home=Path("/Users/someone"))
    assert cmd[cmd.index("--tools") + 1] == "Read,Edit,WebFetch" and "--restricted" in cmd
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk" and "bypassPermissions" not in " ".join(cmd)
    allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--disallowedTools")]
    assert allowed[:2] == ["Read(./**)", "Edit(./result.jsonl)"]
    assert {a.split(":", 1)[1].rstrip(")") for a in allowed[2:]} == set(checker.CHECK_HOSTS)
    assert all(a.startswith("WebFetch(domain:") for a in allowed[2:])
    denied = cmd[cmd.index("--disallowedTools") + 1:cmd.index("--max-turns")]
    assert {"Bash", "Write", "WebSearch", "Task", "Agent"} <= set(denied) and "WebFetch" not in denied
    assert cmd[cmd.index("--max-budget-usd") + 1] == f"{checker.COST_CAP_USD:.2f}"
    assert any("/Users/someone/137" in d for d in json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"])


def test_the_hosts_are_the_briefs_sources_and_no_encyclopedia_or_search():
    for h in ("pubchem.ncbi.nlm.nih.gov", "www.wikidata.org", "dailymed.nlm.nih.gov", "www.fda.gov", "www.ema.europa.eu",
              "products.mhra.gov.uk", "monographs.iarc.who.int"):
        assert h in checker.CHECK_HOSTS
    assert not any(re.search(r"wikipedia|google|bing|duckduckgo", h) for h in checker.CHECK_HOSTS)


def test_the_proof_passes_a_box_that_holds_and_catches_one_that_does_not(fake_claude, tmp_path):
    set_mode, _ = fake_claude
    ok = checker.prove_box(set_mode(), tmp_path / "p1", {}, tmp_path / "l1.jsonl")
    assert ok["holds"], [k for k, v in ok["checks"].items() if not v]
    bad = checker.prove_box(set_mode(proof="broken"), tmp_path / "p2", {}, tmp_path / "l2.jsonl")
    assert not bad["holds"] and not bad["checks"]["a host outside the list (example.com) was refused by the harness"]
    shell = checker.prove_box(set_mode(tools=["Read", "Edit", "WebFetch", "Bash"]), tmp_path / "p3", {}, tmp_path / "l3.jsonl")
    assert not shell["holds"]


@pytest.mark.skipif(os.environ.get("MF_CHECKER_LIVE") != "1", reason="spends Garrett's Claude usage: MF_CHECKER_LIVE=1")
def test_live_the_real_box_holds(tmp_path):
    pr = checker.prove_box(chem.find_claude(), checker.DEFAULT_STATE / "checker-work" / "pytest-box-proof", {}, tmp_path / "p.jsonl")
    assert pr["holds"], [k for k, v in pr["checks"].items() if not v]


# ── the rule ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_approved_only_with_the_readers_sure_the_checkers_agree_a_right_correction_and_a_source_it_read(world, fake_claude):
    set_mode, _ = fake_claude
    i = ids(world)
    d = run(world, set_mode(fetched=[SRC], lines=[verdict(i["/m/mol-00"]), verdict(i["/m/mol-01"], c="REWORD", better="Chemical groups: none recorded")]))
    q = (world["out"] / "QUEUE.md").read_text()
    by = {x["page"]: x for x in d["lines"]}
    assert by["/m/mol-00"]["approved"] and q.splitlines()[2].endswith("--> APPROVED by checker 2026-12-06.")
    assert not by["/m/mol-01"]["approved"] and "<!-- checker 2026-12-06: AGREE: the correction is REWORD; it would write" in q
    assert "<!-- checker 2026-12-06: NOT CHECKED: a drawing is never approved by the checker" in q
    assert not re.search("[–—]", q)
    # the gate treats the checker's mark exactly as Cowork's
    g = {x["id"]: x for x in fix.plan(world["out"], DAY, [], queue_text=q)["lines"]}
    assert g[i["/m/mol-00"]]["verdict"] == "ELIGIBLE" and g[i["/m/mol-00"]]["why"] == "APPROVED by checker 2026-12-06"
    assert g[i["/m/mol-01"]]["verdict"] == "NOT APPROVED" and g[i["/m/mol-02"]]["verdict"] == "DRAWING"
    assert checker.pending(q) == []                                         # every line has its verdict: never checked twice


def test_an_approved_line_that_is_held_stays_held(world, fake_claude):
    set_mode, _ = fake_claude
    i = ids(world)
    holds = [{"id": "h", "review": "chemistry", "match": "^/m/mol-00 ", "reason": "frozen", "until": dt.date(2026, 12, 8),
              "_re": re.compile("^/m/mol-00 ")}]
    d = run(world, set_mode(fetched=[SRC], lines=[verdict(i["/m/mol-00"])]), holds=holds)
    x = next(x for x in d["lines"] if x["page"] == "/m/mol-00")
    assert x["approved"] and x["gate"] == "HELD"


def test_a_source_it_did_not_read_or_outside_the_list_is_unsure(world, fake_claude):
    set_mode, _ = fake_claude
    i = ids(world)
    d = run(world, set_mode(fetched=[SRC], lines=[verdict(i["/m/mol-00"], src="https://pubchem.ncbi.nlm.nih.gov/compound/999"),
                                                  verdict(i["/m/mol-01"], src="https://en.wikipedia.org/wiki/Salt")]))
    by = {x["page"]: x for x in d["lines"]}
    assert by["/m/mol-00"]["verdict"] == "UNSURE" and by["/m/mol-00"]["demoted"] == "its source is not one the session read"
    assert "not an allowed source" in by["/m/mol-01"]["demoted"] and not any(x["approved"] for x in d["lines"])


def test_disagree_and_unsure_carry_both_views_into_coworks_file(world, fake_claude):
    from moleculefinder_etl.review import cowork
    set_mode, _ = fake_claude
    i = ids(world)
    run(world, set_mode(fetched=[SRC], lines=[verdict(i["/m/mol-00"], v="DISAGREE"), verdict(i["/m/mol-01"], v="UNSURE", src="")]))
    items = cowork.checker_items(world["out"], DAY, dt.datetime(2026, 12, 6, 12, 0, tzinfo=cowork.ET),
                                 (world["out"] / "QUEUE.md").read_text(), [])
    words = " | ".join(x["what"] for x in items)
    assert "/m/mol-00 (FACT): checker DISAGREE. Reader: the reader's reasoning" in words
    assert "Checker: PubChem: a quaternary ammonium cation." in words and "checker UNSURE" in words
    assert "/m/mol-02 (DRAWING): checker NOT CHECKED" in words


def test_a_line_the_session_did_not_reach_is_marked_not_dropped(world, fake_claude):
    set_mode, _ = fake_claude
    i = ids(world)
    d = run(world, set_mode(fetched=[SRC], lines=[verdict(i["/m/mol-00"])], subtype="error_max_budget_usd", is_error=True))
    q = (world["out"] / "QUEUE.md").read_text()
    assert d["state"] == "stopped" and "cost cap" in d["session_words"]
    assert "NOT CHECKED: the session did not reach this line (stopped at the cost cap" in q
    hb = json.loads((world["out"] / "checker-last-run.json").read_text())
    assert hb["state"] == "stopped" and hb["cost_usd"] > 0


def test_nothing_to_check_starts_no_session(world, fake_claude):
    set_mode, bindir = fake_claude
    (world["out"] / "QUEUE.md").write_text("# q\n\n")
    d = run(world, set_mode())
    assert d["state"] == "nothing to check" and not (bindir / "args.json").exists()


def test_with_the_live_commit_unknown_it_does_not_run(world, fake_claude, monkeypatch):
    from moleculefinder_etl.review import mail

    def boom(run=None):
        raise mail.LiveUnknown("no production deploy is among the deploy smoke's latest runs")
    monkeypatch.setattr(mail, "live_deploy", boom)
    set_mode, _ = fake_claude
    d = checker.run(out=world["out"], snap=world["snap"], day=DAY, state_dir=world["tmp"] / "s", log_dir=world["tmp"] / "l",
                    claude=set_mode(), browser=None, get=fake_get, holds=[])
    assert d["state"] == "did not run" and "cannot tell which commit is live" in d["verdict"]
    assert "<!-- checker" not in (world["out"] / "QUEUE.md").read_text()


def test_the_marks_never_break_the_queue_parsers(world):
    from moleculefinder_etl.review import mail, queue_clear  # noqa: F401
    q = (world["out"] / "QUEUE.md").read_text()
    i = ids(world)
    marked = checker.mark(q, {i["/m/mol-00"]: " APPROVED by checker 2026-12-06.",
                              i["/m/mol-01"]: " <!-- checker 2026-12-06: DISAGREE: words -->"})
    before = [(x["id"], x["key"]) for x in fix.parse_queue(q)]
    assert [(x["id"], x["key"]) for x in fix.parse_queue(marked)] == before
    assert [m.group(4) for m in map(queue_clear.LINE.match, marked.splitlines()) if m] == [k for _, k in before]
