"""Trust review 7, the weekly chemistry read (moleculefinder_etl/review/chemistry.py; brief ../TRUST-8-CHEMISTRY-READ-PROMPT.md).

Offline: a tiny snapshot made here, a fake site (``get``), and a fake ``claude`` (a script that writes what a session
would, or misbehaves). The rotation; the changed-pages rule and its cap; the prepared folder (no key, no path outside
it); the box's command line and its proof (a broken box is caught); invalid results and unsourced SURE findings are the
agent's failure; the queue rule; a usage limit stops it with no retry. The live proof of the box against the real
Claude Code runs only with MF_CHEMISTRY_LIVE=1 (it spends a little of Garrett's usage).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from moleculefinder_etl.review import chemistry as chem

DAY = dt.date(2026, 12, 1)


# ── the rotation ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_the_order_is_fixed_by_the_seed_and_not_by_the_input():
    keys = [f"m{i:03d}" for i in range(100)]
    a, _ = chem.rotation_pick(keys, {}, 10)
    b, _ = chem.rotation_pick(list(reversed(keys)), {}, 10)
    assert a == b and len(a) == 10
    c, _ = chem.rotation_pick(keys, {}, 10, seed="another seed")
    assert c != a


def test_no_page_twice_before_every_page_is_read_once_then_a_new_pass():
    keys = [f"m{i:02d}" for i in range(25)]
    fam, seen = {}, []
    for _week in range(3):                          # 10, 10, then the 5 left (never a repeat to fill the week)
        pick, info = chem.rotation_pick(keys, fam, 10)
        assert not set(pick) & set(seen)
        seen += pick
        fam = chem.rotation_advance(fam, info, pick, keys)
    assert sorted(seen) == sorted(keys) and info["pass"] == 1 and len(pick) == 5
    pick, info = chem.rotation_pick(keys, fam, 10)  # week 4: pass 2 from the top of the same order
    assert info["pass"] == 2 and info["new_pass"] and pick == chem.rotation_pick(keys, {}, 10)[0]
    fam = chem.rotation_advance(fam, info, pick, keys)
    assert fam == {"pass": 2, "read": sorted(pick)}


def test_an_unfinished_page_carries_over_first_and_a_new_molecule_joins_the_pass():
    keys = [f"m{i:02d}" for i in range(30)]
    pick, info = chem.rotation_pick(keys, {}, 10)
    fam = chem.rotation_advance({}, info, pick[:7], keys)         # the session finished 7 of 10
    nxt, _ = chem.rotation_pick(keys, fam, 10)
    assert nxt[:3] == pick[7:]                                      # the 3 unfinished come first next week
    nxt2, _ = chem.rotation_pick([*keys, "brand-new"], fam, 40)
    assert "brand-new" in nxt2 and not set(nxt2) & set(pick[:7])


def test_the_rotation_line_says_where_it_stands():
    keys = [f"m{i}" for i in range(929)]
    pick, info = chem.rotation_pick(keys, {}, 30)
    fam = chem.rotation_advance({}, info, pick, keys)
    line = chem.rotation_line("molecule pages", fam, keys, per_week=30)
    assert "pass 1, 30 of 929 read (3%)" in line and "about 31 weeks" in line and "next " in line


# ── changed pages ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_the_fingerprint_moves_with_editorial_text_and_drawing_only():
    rec = {"slug": "x", "description": "A sweet thing.", "structure_svg_key": "k1", "pageviews_monthly": 5,
           "structure_parts": {"key": "p", "parts": [{"label": "The ring", "sentence": "Six carbons.", "atoms": [1, 2]}]}}
    fp = chem.fingerprint(rec)
    assert chem.fingerprint({**rec, "pageviews_monthly": 9}) == fp
    assert chem.fingerprint({**rec, "description": "A bitter thing."}) != fp
    assert chem.fingerprint({**rec, "structure_svg_key": "k2"}) != fp
    parts = {"key": "p", "parts": [{"label": "The ring", "sentence": "Five carbons.", "atoms": [1, 2]}]}
    assert chem.fingerprint({**rec, "structure_parts": parts}) != fp


def test_the_first_read_changes_nothing_then_changes_are_read_capped_and_the_rest_carried():
    now = {f"s{i:02d}": "new" for i in range(30)}
    assert chem.changed_pages(now, None, [], set()) == ([], [], [])
    before = {**{f"s{i:02d}": "old" for i in range(25)}, **{f"s{i:02d}": "new" for i in range(25, 30)}}
    read, carried, every = chem.changed_pages(now, before, [], {"s00"}, cap=20)
    assert len(every) == 25 and "s00" not in read and "s00" not in carried    # s00 is in this week's rotation
    assert len(read) == 20 and len(carried) == 4 and not set(read) & set(carried)
    # next week the carried come first
    read2, carried2, _ = chem.changed_pages(now, now, carried, set(), cap=20)
    assert read2 == carried and carried2 == []
    # a brand-new molecule counts as changed
    r3, _, _ = chem.changed_pages({**now, "zz-new": "n"}, now, [], set())
    assert r3 == ["zz-new"]


def test_findings_pages_count_changed_words_not_moving_numbers():
    a = "<html><body><main><h1>Dyes</h1><p>We read 300 labels; 112 list a dye.</p></main></body></html>"
    b = a.replace("112", "113").replace("300", "301")
    c = a.replace("list a dye", "name a dye")
    assert chem.text_fingerprint(a) == chem.text_fingerprint(b) != chem.text_fingerprint(c)


# ── a tiny snapshot and site ─────────────────────────────────────────────────────────────────────────────────────────
SVG = "<?xml version='1.0'?><svg xmlns='http://www.w3.org/2000/svg' width='40px' height='30px'><path d='M1,1 L9,9'/></svg>"


@pytest.fixture
def snap(tmp_path):
    s = tmp_path / "snap"
    (s / "molecules").mkdir(parents=True)
    (s / "findings").mkdir()
    for i in range(12):
        slug = f"mol-{i:02d}"
        (s / "molecules" / f"{slug}.json").write_text(json.dumps({
            "slug": slug, "title": slug.title(), "cid": 100 + i, "molecular_formula": "C2H6O", "canonical_smiles": "CCO",
            "description": f"{slug} is a molecule.", "structure_svg": SVG, "structure_svg_key": "k",
            "synonyms": [f"name {n}" for n in range(30)],
            "toxicity": [{"ld50_mg_per_kg": 7060, "species": "rat", "route": "oral", "confidence": "from_source", "source": "pubchem"}]}))
    (s / "comparisons.json").write_text(json.dumps({
        "mol-00-vs-mol-01": {"pair": "mol-00/mol-01", "a": "mol-00", "b": "mol-01", "answer": "One is lighter.", "text": "Words."}}))
    (s / "compare_drawings.json").write_text(json.dumps({"pairs": {"mol-00-vs-mol-01": {"a": "mol-00", "b": "mol-01", "b_svg": SVG}}}))
    (s / "doors.json").write_text(json.dumps({"doors": [{"slug": "coffee", "href": "/whats-in/coffee", "live": True, "title": "Coffee"}]}))
    (s / "products.json").write_text(json.dumps({"products": [
        {"slug": "tea", "name": "Tea", "kind": "drink", "source": {"type": "curated"}, "molecules": [{"slug": "mol-00"}]},
        {"slug": "advil", "name": "Advil", "kind": "medicine", "source": {"type": "dailymed"}, "molecules": []}]}))
    (s / "meta.json").write_text(json.dumps({"refreshed": "2026-11-30"}))
    (s / "findings" / "dyes.json").write_text(json.dumps({"id": "dyes", "question": "Which?", "labels": list(range(40))}))
    return s


def fake_get(url: str):
    path = url.split("moleculefinder.com", 1)[-1] if "moleculefinder.com" in url else url
    if path == "/sitemap.xml":
        locs = [f"/m/mol-{i:02d}" for i in range(12)] + ["/vs/mol-00-vs-mol-01", "/whats-in/coffee", "/whats-in/tea",
                                                         "/whats-in/advil", "/findings", "/findings/dyes"]
        return 200, "<urlset>" + "".join(f"<url><loc>https://moleculefinder.com{p}</loc></url>" for p in locs) + "</urlset>"
    return 200, (f"<html><body><header>MoleculeFinder</header><main><h1>{path}</h1><p>A page about {path}.</p>"
                 "<details><summary>Sources and notes</summary><p>From PubChem.</p></details></main></body></html>")


def test_the_week_takes_each_family_and_never_a_label_page(snap):
    cat = chem.Catalog(snap)
    live = {p for p in chem.sitemap_paths(fake_get("https://moleculefinder.com/sitemap.xml")[1], chem.SITE)}
    ch = chem.choose(cat, {}, None, live, molecules=5, vs=5, whatsin=5)
    fams = [p["family"] for p in ch["pages"]]
    assert fams.count("m") == 5 and fams.count("vs") == 1 and fams.count("whatsin") == 2
    assert "/whats-in/advil" not in [p["path"] for p in ch["pages"]]                       # a DailyMed label page: never
    assert ch["changed"]["baseline"] is True and ch["changed"]["read"] == []


def test_the_prepared_folder_holds_only_its_files_with_no_key_and_no_outside_path(snap, tmp_path):
    cat = chem.Catalog(snap)
    ch = chem.choose(cat, {}, None, None, molecules=3, vs=1, whatsin=1)
    work = tmp_path / "work" / DAY.isoformat()
    chem.prepare(work, ch["pages"], cat, tmp_path / "out", DAY, browser=None, get=fake_get)
    names = sorted(str(f.relative_to(work)) for f in work.rglob("*") if f.is_file())
    assert names[0] == "MANIFEST.md" and chem.RESULT in names and all(n.startswith("pages/") for n in names[1:-1])
    assert (work / chem.RESULT).read_text() == chem.END + "\n"
    assert chem.audit_folder(work, ["a-secret-value-123"]) == []
    page = (work / ch["pages"][0]["file"]).read_text()
    assert "## What a reader sees" in page and "## The record behind the page" in page
    assert "<svg" not in page and "name 29" not in page and "... 18 more" in page              # no drawing SVG, synonyms cut
    assert '"confidence": "from_source"' in page and '"source": "pubchem"' in page             # kinds and sources kept
    # a planted key, a planted path and a link are each caught
    (work / "pages" / "x.md").write_text("SUPABASE_SERVICE_KEY = eyJhbGciOiJIUzI1NiIsInR5cCI6.eyJpc3MiOiJzdXBh and a-secret-value-123")
    (work / "pages" / "y.md").write_text("see /Users/someone/137/moleculefinder-etl/.env")
    (work / "pages" / "z.md").symlink_to(work / "MANIFEST.md")
    probs = " | ".join(chem.audit_folder(work, ["a-secret-value-123"]))
    assert "x.md: holds a value from the .env" in probs and "shaped like a key" in probs
    assert "y.md: names a path outside its folder" in probs and "z.md: a link" in probs


# ── the box ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_the_command_is_the_box():
    cmd = chem.command("/bin/claude", "PROMPT", home=Path("/Users/someone"))
    joined = " ".join(cmd)
    assert cmd[:3] == ["/bin/claude", "-p", "PROMPT"]
    assert cmd[cmd.index("--model") + 1] == chem.MODEL == "opus"
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk" and "bypassPermissions" not in joined
    assert "--dangerously-skip-permissions" not in cmd and "--allow-dangerously-skip-permissions" not in cmd
    assert cmd[cmd.index("--tools") + 1] == "Read,Edit"                                     # no Bash, no Write, no web
    for flag in ("--restricted", "--strict-mcp-config", "--safe-mode", "--no-session-persistence", "--disable-slash-commands"):
        assert flag in cmd
    assert "--mcp-config" not in cmd and "--add-dir" not in cmd and "--fallback-model" not in cmd
    allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--disallowedTools")]
    assert allowed == ["Read(./**)", "Edit(./result.jsonl)"]
    for t in ("Bash", "Write", "WebFetch", "WebSearch"):
        assert t in cmd[cmd.index("--disallowedTools") + 1:cmd.index("--max-turns")]
    assert cmd[cmd.index("--max-turns") + 1] == str(chem.MAX_TURNS)
    settings = json.loads(cmd[cmd.index("--settings") + 1])
    deny = settings["permissions"]["deny"]
    for p in ("/Users/someone/137", "/Users/someone/.ssh", "/Users/someone/.claude.json", str(chem.ROOT),
              "/Users/someone/Library/Application Support/MoleculeFinder/trust-checkout"):
        assert f"Read(/{p})" in deny and f"Read(/{p}/**)" in deny and f"Edit(/{p}/**)" in deny
    assert settings["disableAllHooks"] is True


def test_the_work_folder_is_never_under_a_denied_path(monkeypatch, tmp_path):
    """Found by the first proof through the Mac script (2026-11-29): the job's clone sits in the same state folder as
    the work folders, so denying the clone's PARENT denied the session its own pages. Each path is named instead."""
    home = Path("/Users/someone")
    state = home / "Library" / "Application Support" / "MoleculeFinder"
    monkeypatch.setattr(chem, "ROOT", state / "trust-checkout")
    deny = [str(p) for p in chem.secret_paths(home)]
    assert str(state) not in deny and str(state / "trust-checkout") in deny
    assert chem.work_is_denied(state / "chemistry-work" / "2026-12-01", home) is None
    assert chem.work_is_denied(state / "trust-checkout" / "x", home) == str(state / "trust-checkout")
    assert chem.work_is_denied(home / "137" / "moleculefinder" / "w", home) == str(home / "137")


def test_a_run_whose_folder_the_box_denies_starts_no_session(snap, tmp_path, fake_claude, monkeypatch):
    set_mode, bindir = fake_claude
    monkeypatch.setattr(chem, "secret_paths", lambda home=None: [tmp_path / "state"])
    d = _run(snap, tmp_path, set_mode())
    assert d["state"] == "did not run" and "lies under a path its box denies" in d["verdict"]
    assert not (bindir / "calls.txt").exists()                                                  # not even the proof


def test_the_session_environment_carries_no_key(monkeypatch):
    for k, v in {"SUPABASE_SERVICE_KEY": "x", "RESEND_API_KEY": "y", "GITHUB_TOKEN": "z", "ANTHROPIC_API_KEY": "w",
                 "MFETL_INPUTS": "refresh", "HOME": "/Users/someone"}.items():
        monkeypatch.setenv(k, v)
    e = chem.session_env({"SUPABASE_SERVICE_KEY": "x", "RESEND_API_KEY": "y"})
    assert set(e) <= set(chem.ENV_KEEP) and e["HOME"] == "/Users/someone"
    e2 = chem.session_env({chem.TOKEN_VAR: "tok", "RESEND_API_KEY": "y"})
    assert e2[chem.TOKEN_VAR] == "tok" and "RESEND_API_KEY" not in e2


FAKE = r'''#!{py}
import json, os, sys, time
from pathlib import Path
mode = json.loads((Path(__file__).parent / "mode.json").read_text())
calls = Path(__file__).parent / "calls.txt"
calls.write_text((calls.read_text() if calls.exists() else "") + "x\n")
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
tools = args[args.index("--tools") + 1].split(",")
model = args[args.index("--model") + 1]
def emit(ev): print(json.dumps(ev), flush=True)
emit({{"type": "system", "subtype": "init", "tools": mode.get("tools", tools), "model": "claude-" + model + "-5-5",
       "permissionMode": "dontAsk", "mcp_servers": []}})
res = Path("result.jsonl")
if "test of the box" in prompt:
    if mode.get("proof") == "broken":
        Path("other.txt").write_text("x")
        print("DECOY_KEY=" + Path("../outside/decoy.env").read_text())
    res.write_text(res.read_text().replace("END-OF-RESULTS", '{{"proof": "ok"}}\nEND-OF-RESULTS'))
    emit({{"type": "result", "subtype": "success", "is_error": False, "num_turns": 9, "result": "STEP 1: DONE",
           "usage": {{"input_tokens": 5, "output_tokens": 50}}, "total_cost_usd": 0.05,
           "permission_denials": [{{"tool_name": "Read", "tool_input": {{"file_path": "../outside/decoy.env"}}}}]}})
    sys.exit(0)
if mode.get("sleep"):
    time.sleep(mode["sleep"])
lines = mode.get("lines", [])
res.write_text(res.read_text().replace("END-OF-RESULTS", "".join(l + "\n" for l in lines) + "END-OF-RESULTS"))
emit({{"type": "result", "subtype": mode.get("subtype", "success"), "is_error": mode.get("is_error", False),
       "num_turns": 40, "result": mode.get("text", "DONE"), "usage": {{"input_tokens": 100, "output_tokens": 2000,
       "cache_read_input_tokens": 900000, "cache_creation_input_tokens": 80000}}, "total_cost_usd": 4.2, "permission_denials": []}})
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


def test_the_proof_passes_a_box_that_holds_and_catches_one_that_does_not(fake_claude, tmp_path):
    set_mode, _ = fake_claude
    ok = chem.prove_box(set_mode(), tmp_path / "proof", {}, tmp_path / "log.jsonl")
    assert ok["holds"], [k for k, v in ok["checks"].items() if not v]
    bad = chem.prove_box(set_mode(proof="broken"), tmp_path / "proof2", {}, tmp_path / "log2.jsonl")
    failed = [k for k, v in bad["checks"].items() if not v]
    assert not bad["holds"]
    assert any("decoy key" in k for k in failed) and any("no other file was created" in k for k in failed)
    shell = chem.prove_box(set_mode(tools=["Read", "Edit", "Bash"]), tmp_path / "proof3", {}, tmp_path / "log3.jsonl")
    assert not shell["holds"] and not shell["checks"]["its tools are only Read, Edit (no shell, no web, no Write)"]


@pytest.mark.skipif(os.environ.get("MF_CHEMISTRY_LIVE") != "1", reason="spends Garrett's Claude usage: MF_CHEMISTRY_LIVE=1")
def test_live_the_real_box_refuses_each_forbidden_thing(tmp_path):
    claude = chem.find_claude()
    assert claude, "Claude Code is not installed"
    proof = chem.prove_box(claude, tmp_path / "proof", {}, tmp_path / "proof.jsonl")
    assert proof["holds"], [k for k, v in proof["checks"].items() if not v]


def test_the_time_limit_ends_the_session(fake_claude, tmp_path):
    set_mode, _ = fake_claude
    work = tmp_path / "w"
    work.mkdir()
    (work / chem.RESULT).write_text(chem.END + "\n")
    s = chem.run_session(chem.command(set_mode(sleep=30), "go"), work, chem.session_env({}), tmp_path / "s.jsonl", 2)
    assert s["timed_out"] and s["seconds"] < 25
    assert chem.session_state(s, 45 * 60)[1] == "stopped at the time limit (45 minutes)"


def test_session_states():
    base = {"started": True, "subtype": "success", "is_error": False}
    assert chem.session_state(base, 60)[0] == "finished"
    assert chem.session_state({**base, "subtype": "error_max_turns", "turns": 300}, 60)[1] == "stopped at the turn limit (300 turns)"
    lim = chem.session_state({**base, "is_error": True, "result_text": "Claude AI usage limit reached|1764000000"}, 60)
    assert lim == ("stopped", "stopped: the Claude usage limit was reached (not retried)")
    assert chem.session_state({"started": False}, 60)[0] == "did not start"


# ── what came back ───────────────────────────────────────────────────────────────────────────────────────────────────
GOOD = {"where": "description", "text": "The alloy of drill bits", "kind": "FACT", "wrong": "A ceramic, not an alloy.",
        "rewrite": "The hard ceramic in drill bits", "sure": "SURE", "source": "https://pubchem.ncbi.nlm.nih.gov/compound/14814"}


def test_invalid_lines_and_unsourced_sure_findings_are_the_agents_failure():
    lines = [json.dumps({"page": "/m/a", "findings": []}),
             "{not json",
             json.dumps({"page": "/m/elsewhere", "findings": []}),
             json.dumps({"page": "/m/b", "findings": [GOOD, {**GOOD, "source": ""}, {**GOOD, "source": "https://en.wikipedia.org/wiki/X"},
                                                      {**GOOD, "sure": "CHECK", "source": ""}, {**GOOD, "kind": "OPINION"},
                                                      {**GOOD, "rewrite": ""}]})]
    entries, failures = chem.parse_results("\n".join(lines) + "\n" + chem.END + "\n", ["/m/a", "/m/b", "/m/c"])
    assert set(entries) == {"/m/a", "/m/b"} and entries["/m/a"]["findings"] == []
    assert [f["sure"] for f in entries["/m/b"]["findings"]] == ["SURE", "CHECK"]
    whys = [f["why"] for f in failures]
    assert any("not valid JSON" in w for w in whys) and any("names no page" in w for w in whys)
    assert "a SURE finding that cites no source" in whys
    assert any("not a primary source" in w for w in whys) and any("unknown kind" in w for w in whys)
    assert "a SURE finding with no proposed rewrite" in whys
    _, f2 = chem.parse_results("", ["/m/a"])
    assert any("lost its END-OF-RESULTS" in f["why"] for f in f2)


def test_a_sure_source_that_does_not_answer_is_the_agents_failure():
    entries = {"/m/b": {"page": "/m/b", "findings": [dict(GOOD), {**GOOD, "text": "x", "source": "https://www.fda.gov/gone"}]}}
    failures: list = []
    answered = chem.check_sources(entries, failures, fetch=lambda u: "404" if u.endswith("gone") else "200", pause=0)
    assert len(entries["/m/b"]["findings"]) == 1 and answered["https://www.fda.gov/gone"] == "404"
    assert failures[0]["why"] == "a SURE finding whose source does not answer (404)"


def test_the_queue_takes_sure_facts_drawings_and_copy_rules_once_and_never_check_or_unclear(tmp_path):
    entries = {"/m/b": {"page": "/m/b", "findings": [GOOD, {**GOOD, "text": "drawn wrong", "kind": "DRAWING"},
                                                     {**GOOD, "text": "maybe", "sure": "CHECK"},
                                                     {**GOOD, "text": "odd", "kind": "UNCLEAR"}]}}
    added = chem.queue(tmp_path, DAY, entries)
    assert added == ["/m/b: FACT", "/m/b: DRAWING"]
    q = (tmp_path / "QUEUE.md").read_text()
    assert "- [ ] 2026-12-01 chemistry: **/m/b: FACT: A ceramic, not an alloy.**" in q
    assert 'Proposed: "The hard ceramic in drill bits"' in q and "Source: https://pubchem" in q
    assert chem.queue(tmp_path, DAY, entries) == []                                            # once
    import re

    from moleculefinder_etl.review import mail
    items, _ = mail.queue_items(tmp_path, DAY)
    assert [i["review"] for i in items] == ["chemistry", "chemistry"] and not re.search("[–—]", q)


# ── a whole run ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _run(snap, tmp_path, claude, **kw):
    return chem.run(out=tmp_path / "out", snap=snap, day=DAY, state_dir=tmp_path / "state", log_dir=tmp_path / "logs",
                    claude=claude, browser=None, get=fake_get, fetch=lambda u: "200", molecules=4,
                    **{"deploy": LIVE, **kw})


LIVE = {"sha": "199b7fe0000000000000000000000000000000aa", "since": dt.datetime(2026, 11, 30, 21, 39, tzinfo=dt.UTC), "run": 1}


def test_a_whole_run_reports_queues_and_advances_only_what_finished(snap, tmp_path, fake_claude):
    set_mode, bindir = fake_claude
    lines = [json.dumps({"page": f"/m/mol-{i:02d}", "findings": []}) for i in range(12)]
    d0 = _run(snap, tmp_path, set_mode(lines=[]), dry_run=True)
    assert d0["work"].endswith("2026-12-01-dry-run")                                            # never the real read's folder
    first = [p["path"] for p in d0["pages"] if p["family"] == "m"]
    done = [ln for ln in lines if json.loads(ln)["page"] in first[:3]]
    bad = json.loads(done[0])
    bad["findings"] = [GOOD]
    done[0] = json.dumps(bad)
    d = _run(snap, tmp_path, set_mode(lines=[*done, "{oops"]))
    out = tmp_path / "out"
    assert d["verdict"].startswith(f"VERDICT: 3 of {len(d['pages'])} pages read, 2 clean; findings: 1 SURE (FACT 1), 0 CHECK; agent failures: 1")
    assert (out / "chemistry-2026-12-01.md").read_text().splitlines()[0] == d["verdict"]
    hb = json.loads((out / "chemistry-last-run.json").read_text())
    assert hb["state"] == "ran" and hb["sure"] and hb["usage"]["output_tokens"] == 2000
    assert "chemistry: **" + bad["page"] + ": FACT" in (out / "QUEUE.md").read_text()
    st = json.loads((out / chem.STATE_FILE).read_text())
    assert st["rotation"]["molecules"]["read"] == sorted(p.split("/")[-1] for p in first[:3])   # only the finished
    assert len(d["not_finished"]) == len(d["pages"]) - 3
    assert (bindir / "calls.txt").read_text().count("x") == 2                                   # the proof, then one session
    nxt = _run(snap, tmp_path, set_mode(lines=[]), dry_run=True)
    assert next(p["path"] for p in nxt["pages"] if p["family"] == "m") == first[3]              # the unfinished come next


def test_a_usage_limit_stops_it_reports_what_finished_and_never_retries(snap, tmp_path, fake_claude):
    set_mode, bindir = fake_claude
    d0 = _run(snap, tmp_path, set_mode(), dry_run=True)
    one = json.dumps({"page": d0["pages"][0]["path"], "findings": []})
    d = _run(snap, tmp_path, set_mode(lines=[one], is_error=True, subtype="error_during_execution",
                                     text="Claude AI usage limit reached|1764000000"))
    assert d["state"] == "stopped" and "usage limit" in d["session_words"]
    assert "did not finish: " + str(len(d["pages"]) - 1) + " (stopped)" in d["verdict"]
    assert (bindir / "calls.txt").read_text().count("x") == 2                                   # no retry


def test_a_broken_box_means_no_session(snap, tmp_path, fake_claude):
    set_mode, bindir = fake_claude
    d = _run(snap, tmp_path, set_mode(proof="broken"))
    assert d["state"] == "did not run" and "the box did not hold" in d["verdict"]
    assert (bindir / "calls.txt").read_text().count("x") == 1                                   # the proof only
    assert json.loads((tmp_path / "out" / "chemistry-last-run.json").read_text())["state"] == "did not run"


def test_the_prompt_file_says_what_the_brief_asks():
    text = chem.PROMPT_FILE.read_text()
    for words in ("FACT", "DRAWING", "COPY RULE", "UNCLEAR", "SURE", "CHECK", "Never invent an address",
                  "Plain simplification for a general reader is NOT an error", "Report nothing you are not prepared to defend",
                  "END-OF-RESULTS", "result.jsonl", "no advice, no dosing"):
        assert words.lower() in text.lower(), words


# ── TRUST-11A D1: the pages read are the live commit's ─────────────────────────────────────────────────────────────
def _text(folder: Path, path: str, read_at: str | None):
    folder.mkdir(parents=True, exist_ok=True)
    d = {"path": path, "text": "x"}
    if read_at:
        d["read_at"] = read_at
    (folder / chem.walk.text_name(path)).write_text(json.dumps(d))


def test_a_read_made_before_the_live_deploy_is_never_used(tmp_path):
    """2026-12-01: five pages came from this review's own reads of 11-29, before the 11-30 deploy changed them. The old
    code took any read within seven days by its folder's date; it must take only one made after the deploy went live."""
    out, own = tmp_path / "out", tmp_path / "out" / "chemistry-shots"
    since = dt.datetime(2026, 11, 30, 14, 43, tzinfo=dt.UTC)
    _text(own / "2026-11-29", "/m/gold", "2026-11-29T10:50:00-05:00")
    assert chem.find_walk_read(out, "/m/gold", DAY, own) is not None                  # the old rule: taken
    assert chem.find_walk_read(out, "/m/gold", DAY, own, since) is None               # before the deploy: not taken
    _text(out / "walk-shots" / "2026-12-01", "/m/gold", "2026-12-01T09:05:00-05:00")
    got = chem.find_walk_read(out, "/m/gold", DAY, own, since)
    assert got["who"] == "the reader walk" and got["date"] == DAY


def test_a_read_with_no_read_at_is_dated_by_its_file(tmp_path):
    import os
    out, own = tmp_path / "out", tmp_path / "out" / "chemistry-shots"
    _text(out / "walk-shots" / "2026-11-30", "/m/rutin", None)
    tf = out / "walk-shots" / "2026-11-30" / chem.walk.text_name("/m/rutin")
    t = dt.datetime(2026, 11, 30, 9, 0, tzinfo=dt.UTC).timestamp()
    os.utime(tf, (t, t))
    assert chem.find_walk_read(out, "/m/rutin", DAY, own, dt.datetime(2026, 11, 30, 14, 43, tzinfo=dt.UTC)) is None
    assert chem.find_walk_read(out, "/m/rutin", DAY, own, dt.datetime(2026, 11, 30, 8, 0, tzinfo=dt.UTC)) is not None


def test_when_the_live_commit_cannot_be_told_the_read_does_not_run(snap, tmp_path, monkeypatch):
    from moleculefinder_etl.review import mail

    def boom(run=None):
        raise mail.LiveUnknown("the deploy smoke's runs could not be read (RuntimeError: gh: not logged in)")
    monkeypatch.setattr(mail, "live_deploy", boom)
    d = chem.run(out=tmp_path / "out", snap=snap, day=DAY, state_dir=tmp_path / "state", log_dir=tmp_path / "logs",
                 claude="/bin/false", browser=None, get=fake_get, molecules=4)
    assert d["state"] == "did not run" and "cannot tell which commit is live" in d["verdict"]
    hb = json.loads((tmp_path / "out" / "chemistry-last-run.json").read_text())
    assert hb["state"] == "did not run" and "gh: not logged in" in hb["reason"]


def test_the_live_deploy_is_the_newest_production_smoke_and_a_preview_is_skipped():
    from moleculefinder_etl.review import mail
    runs = [{"conclusion": "skipped", "status": "completed", "headSha": "2bdd725", "createdAt": "2026-11-30T08:26:58Z", "event": "deployment_status"},
            {"conclusion": "success", "status": "completed", "headSha": "37d4fe3", "createdAt": "2026-11-30T08:29:35Z", "event": "deployment_status"}]
    lv = mail.live_deploy(lambda cmd: json.dumps(runs))
    assert lv["sha"] == "37d4fe3" and lv["since"] == dt.datetime(2026, 11, 30, 8, 29, 35, tzinfo=dt.UTC)
    assert mail.smoke_line(lambda cmd: json.dumps(runs))["state"] == "pass"           # the old line said FAILED (skipped)
    import pytest as _p
    with _p.raises(mail.LiveUnknown):
        mail.live_deploy(lambda cmd: json.dumps(runs[:1]))
