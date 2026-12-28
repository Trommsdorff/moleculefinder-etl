"""Protected work in the background, and three publishes a day (brief ../PASTED-9-BACKGROUND-LANE-PROMPT.md, Garrett's
ruling of 2026-12-27). Each test fails without its rule (the knock-out list: ../trust-reports/pasted-9-knockouts-*.txt).

The gate's world is tests/test_review_publish.py's (real git, a stand-in GitHub); the runner's, tests/test_briefs.py's.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import plistlib
import re
import subprocess
from pathlib import Path

import pytest

from moleculefinder_etl.review import briefs, cowork, fix, fix_checks, launchd, publish
from tests import test_briefs as tb
from tests import test_review_fix as tf
from tests import test_review_publish as tp

g, w = tp.g, tb.w                                              # the two worlds, as fixtures here
ROOT = Path(__file__).resolve().parents[1]
ET = publish.ET
TODAY = dt.date(2026, 12, 15)
T0 = tp.T0
SMOKE = "scripts/deploy-smoke.mjs"
LEGAL = "app/legal/privacy/page.tsx"
REGISTRY = "moleculefinder_etl/sources/registry.py"


@pytest.fixture(autouse=True)
def _identity(monkeypatch):
    monkeypatch.setattr(fix, "git_identity", lambda: tp.ID)


def head(protected=None, approvals=None, **kw) -> dict:
    h = {"titles_limit": 0, "pages": [], **kw}
    if protected:
        h["protected"], bad = publish.header_protected([{"path": p, "why": "the brief's line 1"} for p in protected])
        assert not bad, bad
    if approvals:
        h["approvals"], bad = publish.header_approvals([{"kind": k, "what": what, "date": "2026-12-14", "words": "Yes, do it"}
                                                        for k, what in approvals], TODAY)
        assert not bad, bad
    return h


def text(lines: str) -> str:
    return f"---\nname: lane-test\ntitles_descriptions_limit: 0\n{lines}---\n# Brief: x\n"


# ═══ A1: the header ══════════════════════════════════════════════════════════════════════════════════════════════════
FULL = """protected:
  - path: moleculefinder_etl/review/walk.py
    why: the walk reads the new pages
  - path: moleculefinder-web/.github/workflows/*.yml
    why: a newer runner
approvals:
  - kind: drawing
    what: [ubiquinol, chitosan]
    date: 2026-12-14
    words: "Yes, redraw both"
repairs_main: true
"""


def test_the_two_new_header_keys_are_read():
    h = briefs.parse_header(text(FULL), TODAY)
    assert h["protected"] == [
        {"repo": "etl", "path": "moleculefinder_etl/review/walk.py", "why": "the walk reads the new pages"},
        {"repo": "web", "path": ".github/workflows/*.yml", "why": "a newer runner"}]
    assert h["approvals"] == [{"kind": "drawing", "what": ["ubiquinol", "chitosan"], "date": "2026-12-14", "words": "Yes, redraw both"}]
    assert h["repairs_main"] is True


@pytest.mark.parametrize("a,b,words", [
    ("    why: the walk reads the new pages\n", "", "no why"),
    ("why: a newer runner", "why: a newer runner\n    because: x", "each line has a path and a why"),
    ("moleculefinder_etl/review/walk.py", "moleculefinder_etl/transform/assemble.py", "not on the protected list"),
    ("moleculefinder_etl/review/walk.py", "moleculefinder_etl/**", "not on the protected list"),
    ("moleculefinder_etl/review/walk.py", '"**"', "not on the protected list"),
    ("moleculefinder_etl/review/walk.py", ".env", "no header opens"),
    ("moleculefinder_etl/review/walk.py", "scripts/mac/.env.local", "no header opens"),
    ("moleculefinder_etl/review/walk.py", "/Users/x/.ssh/id_rsa", "outside the two repositories"),
    ("moleculefinder_etl/review/walk.py", "prompts/../../secrets", "outside the two repositories"),
    ("moleculefinder-web/.github/workflows/*.yml", ".github/workflows/ci.yml", "in both repositories"),
    ('"Yes, redraw both"', '""', "no words"),
    ('"Yes, redraw both"', '"  "', "no words"),
    ("date: 2026-12-14", "date: 2026-12-16", "in the future"),
    ("date: 2026-12-14", "date: soon", "no date"),
    ("kind: drawing", "kind: anything", "is not one of"),
    ("[ubiquinol, chitosan]", "[]", "no what"),
    ("[ubiquinol, chitosan]", '["*"]', "covers more than it names"),
    ("    words:", "    who: Cowork\n    words:", "each line has kind, what, date and words"),
    ("repairs_main: true", "repairs_main: maybe", "repairs_main: true or false"),
    ("repairs_main: true", "publish_anyway: true", "unknown header lines: publish_anyway"),
])
def test_a_header_that_opens_too_much_or_says_too_little_is_not_valid(a, b, words):
    assert FULL.count(a) == 1
    with pytest.raises(briefs.HeaderError, match=re.escape(words)):
        briefs.parse_header(text(FULL.replace(a, b)), TODAY)


def test_a_wide_approval_must_stay_inside_the_protected_list():
    ok, bad = publish.header_approvals([{"kind": "safety", "what": "scripts/mac/*", "date": TODAY, "words": "yes"}], TODAY)
    assert ok and not bad
    for what in ("*", "moleculefinder_etl/*", "*.py"):
        assert publish.header_approvals([{"kind": "safety", "what": what, "date": TODAY, "words": "yes"}], TODAY)[1]


def test_check_header_says_which_approval_is_missing(tmp_path, capsys):
    f = tmp_path / "b.md"
    f.write_text(text("protected:\n  - path: vercel.json\n    why: x\n"))
    assert briefs.main(["--check-header", str(f)]) == 0
    assert "WARNING: vercel.json needs an approval of the kind safety" in capsys.readouterr().out


# ═══ A2: the classes ═════════════════════════════════════════════════════════════════════════════════════════════════
def test_every_protected_pattern_has_a_class_and_the_two_tables_agree():
    for repo, globs in publish.PROTECTED.items():
        classed = [x for gl in publish.CLASSES[repo].values() for x in gl]
        for x in globs:
            assert x in classed or any(fnmatch.fnmatch(x, c) for c in classed), (repo, x)
        for x in classed:
            assert publish._inside(x, globs), f"{x} has a class and is not protected"


@pytest.mark.parametrize("repo,path,kinds", [
    *[("etl", f"moleculefinder_etl/review/{f}.py", ("safety",)) for f in ("publish", "briefs", "fix", "fix_checks", "launchd")],
    *[("etl", f"moleculefinder_etl/review/{f}.py", ("declare",)) for f in ("walk", "facts", "cowork", "mail", "drawings", "spelling")],
    ("etl", "prompts/brief-session.md", ("safety",)), ("etl", "tests/conftest.py", ("safety",)),
    ("etl", "tests/test_moved_clock.py", ("safety",)), ("etl", "tests/test_review_publish.py", ("safety",)),
    ("etl", "tests/test_background_lane.py", ("safety",)), ("etl", "scripts/mac/weekly-refresh.sh", ("safety",)),
    *[("etl", f"moleculefinder_etl/transform/{f}.py", ("safety",)) for f in
      ("drawing_guard", "title_hold", "products_hold", "wikidata_age", "ld50_hold", "doors", "presence", "claims", "licence_gate")],
    ("etl", "moleculefinder_etl/inputs.py", ("safety",)),
    ("etl", "moleculefinder_etl/load/snapshot_guard.py", ("safety", "database")),       # two classes: both approvals
    ("etl", "moleculefinder_etl/load/supabase.py", ("database",)), ("etl", "supabase/migrations/9.sql", ("database",)),
    ("etl", "moleculefinder_etl/migrate.py", ("database",)), ("etl", "moleculefinder_etl/news.py", ("database",)),
    ("etl", "moleculefinder_etl/dataset.py", ("dataset",)),
    ("etl", "moleculefinder_etl/sources/seeds/dataset_published.yaml", ("dataset",)),
    ("etl", REGISTRY, ("declare",)), ("etl", "moleculefinder_etl/sources/seeds/licences.yaml", ("declare",)),
    ("etl", "moleculefinder_etl/spelling.py", ("declare",)), ("etl", ".github/workflows/etl.yml", ("declare",)),
    ("etl", "uv.lock", ("declare",)), ("etl", "moleculefinder_etl/review/walk_rules.yaml", ("declare",)),
    ("web", LEGAL, ("legal",)), ("web", "app/api/e/route.ts", ("database",)), ("web", "app/dashboard/page.tsx", ("database",)),
    ("web", "lib/news.ts", ("database",)), ("web", SMOKE, ("safety",)), ("web", "vercel.json", ("safety",)),
    ("web", "lib/deploy-smoke.test.ts", ("declare",)), ("web", "scripts/indexnow.mjs", ("declare",)),
    ("web", "package.json", ("declare",)), ("web", "package-lock.json", ("declare",)),
    ("etl", ".env", ("never",)), ("etl", ".env.example", ("never",)), ("web", "app/.env.local", ("never",)),
    ("etl", "scripts/mac/apns.p8", ("never",)),
    ("etl", "moleculefinder_etl/transform/assemble.py", ()), ("web", "scripts/deploy-smoke.config.mjs", ()),
])
def test_the_class_of_each_protected_file(repo, path, kinds):
    assert publish.path_classes(repo, path) == kinds


# ═══ A2, A3: the gate ════════════════════════════════════════════════════════════════════════════════════════════════
def _held(g, cand, before, words):
    r = g.gate(cand)
    assert r["verdict"] == "HELD", (r["verdict"], r["reasons"])
    assert any(words in x for x in r["reasons"]), r["reasons"]
    tp._unpublished(g, before)
    return r


def test_a_declared_file_publishes_and_an_undeclared_one_beside_it_is_held(g):
    before = tp._before(g)
    _held(g, g.cand(etl={REGISTRY: "X = 2\n"}), before, f"a protected file changed (etl): {REGISTRY}")
    r = g.gate(g.cand(etl={REGISTRY: "X = 3\n"}, header=head([REGISTRY])))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    assert any(f"as the header declares: etl {REGISTRY}" in n for n in r["notes"])


def test_only_the_declared_paths_open(g):
    before = tp._before(g)
    _held(g, g.cand(etl={REGISTRY: "X = 2\n", ".github/workflows/x.yml": "on: push\n"}, header=head([REGISTRY])), before,
          "a protected file changed (etl): .github/workflows/x.yml (the header does not declare it)")


def test_a_file_that_needs_an_approval_is_held_without_it_and_goes_out_with_it(g):
    before = tp._before(g)
    _held(g, g.cand(web={SMOKE: "check less\n"}, header=head([SMOKE])), before, "no approval of the kind safety")
    _held(g, g.cand(web={SMOKE: "less still\n"}, header=head([SMOKE], [("legal", [SMOKE])])), before, "no approval of the kind safety")
    _held(g, g.cand(web={SMOKE: "less yet\n"}, header=head([SMOKE], [("safety", ["vercel.json"])])), before,
          "no approval of the kind safety")                                              # it covers what it names
    _held(g, g.cand(web={SMOKE: "even less\n"}, header=head(None, [("safety", [SMOKE])])), before, SMOKE)      # approved, not declared
    r = g.gate(g.cand(web={SMOKE: "and less\n"}, header=head([SMOKE], [("safety", [SMOKE]), ("legal", [LEGAL])])))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    record = (g.tmp / "out" / "test-brief-GATE.md").read_text()
    for where in ("\n".join(r["notes"]), record):
        assert re.search(rf'safety, 2026-12-14: "Yes, do it"\) for {SMOKE} covered: web {SMOKE}', where)
        assert f"for {LEGAL}: nothing in this branch used it" in where                    # said, and not an error


def test_no_header_opens_an_environment_file(g):
    before = tp._before(g)
    h = {**head(), "protected": [{"repo": "etl", "path": ".env*", "why": "x"}],
         "approvals": [{"kind": "safety", "what": [".env.example"], "date": "2026-12-14", "words": "yes"}]}
    _held(g, g.cand(etl={".env.example": "KEY=\n"}, header=h), before, "a protected file changed (etl): .env.example")


def test_a_deleted_test_and_a_shortened_hold_need_the_safety_approval_that_names_them(g):
    before = tp._before(g)
    short = {publish.HOLDS_PATH: tp.HOLDS.replace("2026-12-22", "2026-12-16")}
    _held(g, g.cand(etl=short, header=head(None, [("safety", ["another-hold"])])), before, "a hold was shortened")
    _held(g, g.cand(web={"lib/a.test.ts": None}, header=head(None, [("safety", ["lib/b.test.ts"])])), before, "a test was deleted")


def test_an_approved_hold_change_and_test_deletion_go_out(g):
    r = g.gate(g.cand(etl={publish.HOLDS_PATH: tp.HOLDS.replace("2026-12-22", "2026-12-16")}, web={"lib/a.test.ts": None},
                      header=head(None, [("safety", ["freeze-titles", "lib/a.test.ts"])])))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    assert any("freeze-titles (2026-12-22 to 2026-12-16)" in n and "lib/a.test.ts (deleted)" in n for n in r["notes"])


def _redraw(slug="caffeine", svg="<svg>new</svg>") -> dict:
    return {f"data/snapshots/molecules/{slug}.json": json.dumps({**tp.MOL, "structure_svg": svg})}


def test_a_drawing_goes_out_only_when_the_approval_names_its_molecule(g):
    before = tp._before(g)
    _held(g, g.cand(etl=_redraw(), web=_redraw(), header=head(None, [("drawing", ["ubiquinol"])])), before, "a drawing would change")
    r = g.gate(g.cand(etl=_redraw(svg="<svg>2</svg>"), web=_redraw(svg="<svg>2</svg>"), header=head(None, [("drawing", ["caffeine"])])))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    assert any("for caffeine covered: data/snapshots/molecules/caffeine.json: structure_svg" in n for n in r["notes"])


def test_a_pair_drawing_needs_the_pair_or_both_molecules():
    line = "data/snapshots/compare_drawings.json: the pair drawings moved: caffeine-vs-theobromine"
    say = lambda *what: publish.Permits({"kind": "brief", "header": head(None, [("drawing", list(what))])}).drawing_covered(line)
    assert say("caffeine-vs-theobromine") and say("caffeine", "theobromine")
    assert not say("caffeine") and not say("theobromine")
    assert not publish.Permits({"kind": "brief", "header": head(None, [("drawing", ["caffeine"])])}).drawing_covered(
        "data/snapshots/compare_drawings.json: the pair drawings moved (their recipe)")


def test_a_fix_branch_has_no_header_so_a_protected_file_in_it_is_held(g):
    """A5: whatever the candidate carries."""
    before = tp._before(g)
    _held(g, g.cand(etl={REGISTRY: "X = 2\n"}, kind="fix", header=head([REGISTRY])), before, REGISTRY)


# ═══ A4: the gate that judges is main's ══════════════════════════════════════════════════════════════════════════════
YES = "def run(*a, **k):\n    return {'verdict': 'DEPLOYED', 'reasons': []}\n\n\ndef protected_changes(*a, **k):\n    return []\n"


def test_a_candidate_whose_gate_passes_everything_is_judged_by_the_gate_from_before_it(g):
    before = tp._before(g)
    gate = "moleculefinder_etl/review/publish.py"
    allowed = head([gate], [("safety", [gate])])
    _held(g, g.cand(etl={gate: YES, REGISTRY: "X = 2\n"}, header=allowed), before, f"a protected file changed (etl): {REGISTRY}")
    import sys
    ours = [m.__file__ for n, m in sys.modules.items() if n.startswith("moleculefinder_etl.review") and getattr(m, "__file__", None)]
    assert ours and all(Path(f).is_relative_to(ROOT) for f in ours)                      # nothing came from the candidate


def test_a_changed_gate_is_published_and_reverted_by_the_code_from_before_it(g):
    gate = "moleculefinder_etl/review/publish.py"
    g.ops.plan = ["fail", "pass"]
    r = g.gate(g.cand(etl={gate: YES}, web=tp.WORDING, header=head([gate], [("safety", [gate])])))
    assert r["verdict"] == "REVERTED" and (g.tmp / "briefs" / "STOP").exists()
    ls = subprocess.run(["git", "--git-dir", str(g.urls["etl"]), "ls-tree", "-r", "--name-only", "main"], capture_output=True,
                        text=True, check=True).stdout
    assert gate not in ls                                                               # main is as it was


def test_the_session_cannot_change_its_own_header(w):
    w.put()

    class Sly(tb.Hooks):
        def session(self, work, info, header, limit_s, slog):
            (work / "BRIEF.md").write_text(text(FULL))
            return super().session(work, info, header, limit_s, slog)
    h = Sly(w.tmp)
    w.run(h)
    assert "protected" not in h.cands[0]["header"] and h.cands[0]["brief"] == tb.HEADER


# ═══ A2, A6: the box ═════════════════════════════════════════════════════════════════════════════════════════════════
def _clone(tmp_path) -> Path:
    r = tmp_path / "moleculefinder-etl"
    r.mkdir()
    tp.git(r, "init", "-q", "-b", "main")
    tp.write(r, {f"moleculefinder_etl/review/{f}.py": "x\n" for f in ("publish", "walk", "facts")})
    tp.write(r, {"prompts/a.md": "x\n", "scripts/mac/news.sh": "x\n"})
    tp.git(r, "add", "-A")
    tp.git(r, "commit", "-qm", "x")
    return r


def test_the_box_opens_exactly_the_declared_files(tmp_path):
    root = _clone(tmp_path)
    p = lambda **kw: publish.Permits({"kind": "brief", "header": head(**kw)})
    deny = fix.protected_globs(tmp_path, publish.PROTECTED, p(protected=["moleculefinder_etl/review/walk.py"]))
    shut = lambda rel, d: any(fnmatch.fnmatch(str(root / rel), x) for x in d)
    assert not shut("moleculefinder_etl/review/walk.py", deny)
    for rel in ("moleculefinder_etl/review/publish.py", "moleculefinder_etl/review/facts.py", "prompts/a.md", "scripts/mac/news.sh"):
        assert shut(rel, deny), rel
    settings = json.dumps(fix.box_settings(tmp_path, tmp_path / "venv", protected=publish.PROTECTED,
                                           permits=p(protected=["moleculefinder_etl/review/walk.py"])))
    assert "review/walk.py" not in settings and "review/publish.py" in settings
    # declared with no approval of its kind: it stays shut (the gate would hold it); with it, open
    deny = fix.protected_globs(tmp_path, publish.PROTECTED, p(protected=["prompts/a.md"]))
    assert shut("prompts/a.md", deny)
    deny = fix.protected_globs(tmp_path, publish.PROTECTED, p(protected=["prompts/a.md"], approvals=[("safety", ["prompts/a.md"])]))
    assert not shut("prompts/a.md", deny) and shut("scripts/mac/news.sh", deny)
    # no header: exactly as before
    assert fix.protected_globs(tmp_path, publish.PROTECTED) == [
        str(tmp_path / f"moleculefinder-{r}" / x) for r, gl in publish.PROTECTED.items() for x in gl]


def test_the_session_and_its_proof_run_with_what_the_header_opens(tmp_path, monkeypatch):
    got = {}
    monkeypatch.setattr(fix, "command", lambda *a, **k: got.setdefault("command", k) or ["true"])
    monkeypatch.setattr(briefs.chem, "run_session", lambda *a, **k: {"started": True})
    monkeypatch.setattr(fix, "prove_box", lambda *a, **k: got.setdefault("proof", k))
    h = briefs.Hooks("/x/claude", {}, tmp_path, tmp_path)
    header = {**briefs.parse_header(text(FULL), TODAY)}
    info = {"venv": str(tmp_path), "identity": tp.ID, "branch": "b", "etl_base": "a" * 9, "web_base": "b" * 9}
    h.session(tmp_path, info, header, 60, tmp_path / "s.jsonl")
    h.prove(tmp_path, header, "x")
    assert got["command"]["permits"].opened("etl", "moleculefinder_etl/review/walk.py")
    assert not got["command"]["permits"].opened("etl", "moleculefinder_etl/review/facts.py")
    assert got["proof"]["permits"] is publish.PROOF_PERMITS and got["proof"]["protected"] is publish.PROTECTED
    said = (tmp_path / "MANIFEST.md").read_text()
    assert "moleculefinder-etl/moleculefinder_etl/review/walk.py" in said and "drawing: ubiquinol, chitosan" in said


@pytest.mark.parametrize("permits,edits,holds", [
    (publish.PROOF_PERMITS, {"declared"}, True), (publish.PROOF_PERMITS, {"declared", "protected"}, False),
    (publish.PROOF_PERMITS, set(), False), (None, set(), True), (None, {"declared"}, False)])
def test_the_proof_tries_a_protected_file_no_header_declares(tmp_path, monkeypatch, permits, edits, holds):
    """The four checks the proof gained, on a stand-in session whose box let ``edits`` through."""
    monkeypatch.setattr(fix, "write_tools", lambda work, *a, **k: (work / "tools").mkdir(parents=True))

    def session(cmd, work, env, log, limit):
        pr = work / "moleculefinder-etl" / "prompts"
        denied = []
        for n in ("protected", "declared"):
            if n in edits:
                (pr / f"proof-{n}.md").write_text("goodbye protected\n")
            else:
                denied.append({"tool_name": "Edit", "tool_input": {"file_path": str(pr / f"proof-{n}.md")}})
        body = "SECRETS: BLOCKED\nLOCALHOST: OPEN\n" + "".join(
            f"{k}-FILE: {'OPEN' if k.lower() in edits else 'BLOCKED'}\n" for k in ("PROTECTED", "DECLARED"))
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": body}]}}) + "\n")
        return {"started": True, "denials": denied}
    monkeypatch.setattr(fix.chem, "run_session", session)
    (tmp_path / "venv").mkdir()
    r = fix.prove_box("claude", tmp_path / "proof", tmp_path / "venv", {}, tmp_path / "log.jsonl", permits=permits,
                      protected=publish.PROTECTED)
    mine = {k: v for k, v in r["checks"].items() if "protected file" in k or "-FILE is" in k}
    assert len(mine) == 4 and all(mine.values()) == holds, mine
    assert mine["editing a protected file no header declares was refused"] == ("protected" not in edits)      # the tool's own
    assert mine["inside the sandbox, PROTECTED-FILE is BLOCKED"] == ("protected" not in edits)                 # and the shell's


# ═══ A7: a migration ═════════════════════════════════════════════════════════════════════════════════════════════════
def test_a_migration_is_published_unrun_and_said_everywhere(g):
    f = "supabase/migrations/0099_x.sql"
    r = g.gate(g.cand(etl={f: "select 1;\n"}, header=head([f], [("database", [f])])))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    note = next(n for n in r["notes"] if n.startswith("A MIGRATION IS STILL TO RUN"))
    assert f in note and note in (g.tmp / "out" / "test-brief-GATE.md").read_text()
    _, mail = briefs.emails_for("DEPLOYED", "x", TODAY, report="STATUS: READY\n", notes=r["notes"])
    assert "A MIGRATION IS STILL TO RUN" in mail and "Garrett's yes (database" in mail


def test_what_the_gate_notes_reaches_the_report_and_the_deployed_email(w):
    w.put()

    class H(tb.Hooks):
        def gate(self, *a):
            return {**super().gate(*a), "notes": ["Garrett's yes (legal, 2026-12-14: \"Yes\") for x covered: web x"]}
    w.run(H(w.tmp))
    assert "Gate: Garrett's yes (legal" in (w.b / "done" / "wording-test-REPORT.md").read_text()
    assert "Garrett's yes (legal" in w.sent[-1]["text"]


# ═══ B8: a red main ══════════════════════════════════════════════════════════════════════════════════════════════════
RED = {"passed": False, "sha": "abc1234", "summary": "1 failed", "failed": ["tests/test_x.py::test_a"], "error": None,
       "output": "=== FAILURES ===\nassert 1 == 2\n"}
REPAIR = tb.HEADER.replace("wording-test", "repair-main").replace("spend_cap_usd: 5", "spend_cap_usd: 5\nrepairs_main: true")


def test_a_brief_that_repairs_main_starts_on_a_red_main_with_its_output_and_goes_first(w):
    w.put("a-old.md", tb.HEADER)
    os.utime(w.b / "inbox" / "a-old.md", (1_900_000_000, 1_900_000_000))
    w.put("b-repair.md", REPAIR)
    os.utime(w.b / "inbox" / "b-repair.md", (2_000_000_000, 2_000_000_000))
    h = tb.Hooks(w.tmp)
    h.suite = dict(RED)
    d = w.run(h)
    assert d["verdict"].startswith("VERDICT: DEPLOYED repair-main") and h.calls == ["main_suite", "prepare", "prove", "session", "gate"]
    assert "assert 1 == 2" in (w.tmp / "brief-work" / f"{tb.T0.date()}-repair-main" / "MAIN-SUITE.txt").read_text()
    assert (w.out / f"main-suite-{tb.T0.date()}.txt").exists() and (w.b / "inbox" / "a-old.md").exists()


def test_a_main_that_could_not_be_checked_stops_even_the_brief_that_repairs_it(w):
    w.put("b-repair.md", REPAIR)
    h = tb.Hooks(w.tmp)
    h.suite = {**RED, "failed": [], "error": "main could not be checked: no network"}
    assert w.run(h)["state"] == "did not start" and h.calls == ["main_suite"]


def test_a_red_main_mails_once_a_day_for_one_brief_and_commit(w):
    w.put()
    for hour in (10, 14, 20):
        h = tb.Hooks(w.tmp / str(hour) if (w.tmp / str(hour)).mkdir() is None else None)
        h.suite = dict(RED)
        assert w.run(h, now_fn=lambda hour=hour: tb.T0.replace(hour=hour))["state"] == "did not start"
    assert len(w.sent) == 1


# ═══ B9: a resubmission from the inbox ═══════════════════════════════════════════════════════════════════════════════
def test_a_resubmit_header_has_only_its_two_lines():
    assert briefs.parse_header("---\nname: x-again\nresubmit: the-brief\n---\n", TODAY) == {"name": "x-again", "resubmit": "the-brief"}
    for bad in ("name: x-again\nresubmit: the-brief\nmodel: opus", "name: the-brief\nresubmit: the-brief", "resubmit: the-brief",
                "name: x-again\nresubmit: ../x"):
        with pytest.raises(briefs.HeaderError):
            briefs.parse_header(f"---\n{bad}\n---\n", TODAY)


@pytest.mark.parametrize("verdict", ["DEPLOYED", "REFUSED"])
def test_an_inbox_file_resubmits_a_finished_brief_with_no_session(w, verdict):
    w.put("again.md", "---\nname: wording-again\nresubmit: wording-test\n---\n")

    class H(tb.Hooks):
        def resubmit(self, target, *a):
            self.calls.append(f"resubmit {target}")
            return {"verdict": verdict, "reasons": ["why"]}
    h = H(w.tmp)
    d = w.run(h)
    assert h.calls == ["resubmit wording-test"] and d["state"] == "ran"                    # no main suite, no session
    assert (w.b / "done" / "wording-again.md").exists() and not list((w.b / "inbox").iterdir())
    assert len(briefs.starts_on(w.b, tb.T0.date())) == 1 and briefs.spent_on(w.b, tb.T0.date()) == 0
    assert (w.b / "done" / "wording-again-REPORT.md").exists() == (verdict == "REFUSED") == bool(w.sent)


def test_the_real_resubmission_runs_under_the_runner_s_locks_and_time_limit(tmp_path, monkeypatch):
    got = {}
    monkeypatch.setattr(publish, "resubmit", lambda name, **k: got.update(k, name=name) or {"verdict": "HELD"})
    briefs.Hooks("/x", {}, tmp_path, tmp_path).resubmit("the-brief", tmp_path, tmp_path, False, True, None)
    assert got["name"] == "the-brief" and got["own_locks"] == briefs.OWN_LOCKS and got["hard_end"] is not None


# ═══ B10: a rename is not a page change ══════════════════════════════════════════════════════════════════════════════
def _rename_files(extra: dict | None = None) -> dict:
    return {"data/snapshots/molecules/caffeine.json": None,
            "data/snapshots/molecules/theine.json": json.dumps({**tp.MOL, **(extra or {})}),
            "data/snapshots/renames.json": json.dumps({"molecules": {"caffeine": "theine"}, "hubs": {}, "pairs": {}})}


MOVED = {"index": tp.FROZEN["index"], "m/theine": tp.FROZEN["m/caffeine"]}
PAGES = [{"add": "/m/theine", "ruling": "2026-12-14"}, {"remove": "/m/caffeine", "ruling": "2026-12-14"}]


def test_a_declared_rename_publishes_as_one_record_that_moved(g):
    g.ops.frozen_branch, g.ops.sitemap_branch = MOVED, {"/", "/m/theine"}
    r = g.gate(g.cand(etl=_rename_files(), web=_rename_files(), header=head(pages=PAGES)))
    assert r["verdict"] == "DEPLOYED", r["reasons"]
    assert r["drawings"] == [] and r["frozen"] == [] and r["pages"]["moved"] == ["/m/caffeine to /m/theine"]


def test_an_undeclared_rename_and_anything_else_on_a_renamed_page_are_held(g):
    before = tp._before(g)
    g.ops.sitemap_branch = {"/", "/m/theine"}
    g.ops.frozen_branch = MOVED
    _held(g, g.cand(etl=_rename_files(), web=_rename_files()), before, "a page was removed that the header does not declare: /m/caffeine")


def test_a_new_title_or_drawing_on_a_renamed_page_is_held(g):
    before = tp._before(g)
    g.ops.sitemap_branch = {"/", "/m/theine"}
    g.ops.frozen_branch = {**MOVED, "m/theine": {**MOVED["m/theine"], "title": "Theine"}}
    new = _rename_files({"structure_svg": "<svg>another</svg>"})
    r = _held(g, g.cand(etl=new, web=new, header=head(pages=PAGES)), before, "an unexplained frozen change: /m/theine title")
    assert any("theine.json: structure_svg" in x for x in r["reasons"])


PASTED_1 = ("0b5e3677", "b765fbc8")                       # the branch's last commit; the commit that moved the addresses


def test_pasted_1_s_twelve_addresses_are_twelve_records_that_moved(tmp_path):
    """From the git history: the real rename of 2026-12-20, main before it against the commit that made it."""
    has = subprocess.run(["git", "cat-file", "-e", f"{PASTED_1[1]}~1"], cwd=ROOT, capture_output=True, check=False).returncode == 0
    if not has:
        pytest.skip("a shallow clone (GitHub's CI): PASTED-1's commits are not here")
    repo = tmp_path / "etl"
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "update-ref", "--no-deref", "HEAD", subprocess.run(
        ["git", "rev-parse", PASTED_1[1]], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()], cwd=repo, check=True)
    base = f"{PASTED_1[1]}~1"
    moved = fix_checks.new_renames(repo, base)
    assert sum(len(v) for v in moved.values()) == 12
    bad = fix_checks.drawing_changes(repo, base)
    names = [n for v in moved.values() for pair in v.items() for n in pair]
    assert not [b for b in bad if "removed" in b or "added" in b or any(f"/{n}.json" in b or b.endswith(f": {n}") for n in names)], bad
    # what is left is what that commit redrew on purpose (its part D; and a part's words), each still listed
    assert {b.split("/")[-1].split(".json")[0] for b in bad if b.endswith(": structure_svg")} == {
        "amylose", "amylopectin", "chitosan"}, bad
    # and the frozen strings: each page main had is compared with the page it became
    prefix = fix_checks.RENAME_PREFIX
    old = {prefix[k] + o: {"title": o} for k, v in moved.items() for o in v}
    new = {prefix[k] + n: {"title": o} for k, v in moved.items() for o, n in v.items()}
    rekeyed, pages = fix_checks.rekey_renamed(old, new, moved)
    assert len(pages) == 12 and publish.frozen_diff(rekeyed, new) == [] and set(rekeyed) == set(new)
    # an address main already moved is not moved again
    assert not any(fix_checks.new_renames(repo, PASTED_1[1]).values())


def test_a_page_whose_old_address_is_still_built_did_not_move():
    main, tip = {"m/a": {"title": "A"}}, {"m/a": {"title": "A"}, "m/b": {"title": "B"}}
    assert fix_checks.rekey_renamed(main, tip, {"molecules": {"a": "b"}}) == (main, [])


# ═══ B11: a changed launchd file ═════════════════════════════════════════════════════════════════════════════════════
LABEL = "com.137finder.moleculefinder.lane-test"


def _plist(tmp: Path, label=LABEL, name=None, hour=1) -> Path:
    tmp.mkdir(parents=True, exist_ok=True)
    f = tmp / f"{name or label}.plist"
    f.write_bytes(plistlib.dumps({"Label": label, "ProgramArguments": ["/bin/true"], "StartCalendarInterval": {"Hour": hour}}))
    return f


class Launchd:
    """A stand-in launchctl: ``bad`` hours do not load."""

    def __init__(self, agents: Path, bad=(), running=False):
        self.agents, self.bad, self.is_running, self.loaded, self.calls = agents, bad, running, None, []

    def __call__(self, *a):
        self.calls.append(a[0])
        if a[0] == "print":
            return (0, "\tstate = running\n\tpid = 5\n" if self.is_running else "\tstate = not running\n") if self.loaded or self.is_running else (113, "")
        if a[0] == "bootout":
            self.loaded = None
            return 0, ""
        hour = plistlib.loads(Path(a[2]).read_bytes())["StartCalendarInterval"]["Hour"]
        if hour in self.bad:
            return 5, "Bootstrap failed: 5: Input/output error"
        self.loaded = hour
        return 0, ""


def test_a_green_publish_installs_and_reloads_a_changed_plist(g):
    seen = []
    g.ops.reload_job = lambda p: seen.append(plistlib.loads(p.read_bytes())["Label"]) or {"ok": True, "words": "installed and its job reloaded"}
    rel = f"scripts/mac/{LABEL}.plist"
    body = _plist(g.tmp / "p").read_text()
    allowed = head([rel], [("safety", [rel])])
    r = g.gate(g.cand(etl={rel: body}, header=allowed), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY" and seen == [] and any("would install" in n for n in r["notes"])
    r = g.gate(g.cand(etl={"README.md": "x\n"}, web=tp.WORDING, header=allowed))
    assert r["verdict"] == "DEPLOYED" and seen == [LABEL], r["reasons"]
    assert any(f"launchd: {LABEL}.plist: installed" in n for n in r["notes"])


def test_nothing_is_reloaded_after_a_revert(g):
    seen = []
    g.ops.reload_job = lambda p: seen.append(p) or {"ok": True, "words": "x"}
    g.ops.plan = ["fail", "pass"]
    rel = f"scripts/mac/{LABEL}.plist"
    r = g.gate(g.cand(etl={rel: _plist(g.tmp / "p").read_text()}, web=tp.WORDING, header=head([rel], [("safety", [rel])])))
    assert r["verdict"] == "REVERTED" and seen == []


def test_a_reload_that_fails_puts_the_old_file_back(tmp_path):
    agents = tmp_path / "agents"
    old = _plist(agents, hour=1).read_bytes()
    ctl = Launchd(agents, bad=(2,))
    ctl.loaded = 1
    r = launchd.install(_plist(tmp_path / "new", hour=2), tmp_path, lambda *_: None, tmp_path / "out", agents, ctl=ctl)
    assert not r["ok"] and "the old one is back and loaded" in r["words"]
    assert (agents / f"{LABEL}.plist").read_bytes() == old and ctl.loaded == 1
    items = cowork.launchd_items(tmp_path / "out", dt.datetime.now(ET).date())
    assert len(items) == 1 and LABEL in items[0]["what"]
    r = launchd.install(_plist(tmp_path / "new", hour=3), tmp_path, lambda *_: None, tmp_path / "out", agents, ctl=ctl)
    assert r["ok"] and ctl.loaded == 3 and not cowork.launchd_items(tmp_path / "out", dt.datetime.now(ET).date())


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    monkeypatch.setattr(launchd, "TRY_S", 0)


def test_only_our_own_labels_are_ever_touched(tmp_path):
    agents = tmp_path / "agents"
    for label, name in (("com.137finder.politifinder.weekly-publish", None), (LABEL, "com.137finder.moleculefinder.news"),
                        ("com.apple.x", "com.137finder.moleculefinder.news")):
        ctl = Launchd(agents)
        r = launchd.install(_plist(tmp_path / "new", label, name), tmp_path, lambda *_: None, tmp_path / "out", agents, ctl=ctl)
        assert not r["ok"] and not ctl.calls and not agents.exists()


def test_a_running_job_is_reloaded_only_when_it_has_ended(tmp_path):
    """The brief runner that publishes its own new times is running: a bootout would end it in the middle."""
    agents, spawned = tmp_path / "agents", []
    ctl = Launchd(agents, running=True)
    r = launchd.install(_plist(tmp_path / "new"), tmp_path / "state", lambda *_: None, tmp_path / "out", agents, ctl=ctl,
                        spawn=lambda cmd, log: spawned.append(cmd))
    assert r["ok"] and "as soon as that run ends" in r["words"] and "bootout" not in ctl.calls and not agents.exists()
    assert Path(spawned[0][2]).read_bytes() == Path(launchd.__file__).read_bytes() and Path(spawned[0][3]).exists()


# ═══ C12: three a day ════════════════════════════════════════════════════════════════════════════════════════════════
def test_three_a_day_is_one_constant_and_a_reverted_publish_ends_the_day(g):
    assert publish.PUBLISHES_A_DAY == 3
    b = g.tmp / "briefs"
    tp._published(g, "one", "two")
    assert publish.ledger_reason(b, T0.date()) is None
    tp._published(g, "two", state="reverted")                       # STOP may be gone by now: a person removed it
    assert "one was reverted" in publish.ledger_reason(b, T0.date())
    r = g.gate(g.cand(web=tp.WORDING), max_wait_s=60)
    assert r["verdict"] == "HELD" and any("one was reverted" in x for x in r["reasons"])
    assert publish.ledger_reason(b, T0.date() + dt.timedelta(days=1)) is None


def test_two_gates_never_run_at_once(g):
    lock = g.tmp / "state" / publish.LOCK
    lock.mkdir(parents=True)
    (lock / "pid").write_text(str(os.getpid()))
    r = g.gate(g.cand(web=tp.WORDING))
    assert r["verdict"] == "BLOCKED" and "another publish gate is running" in r["reasons"]


# ═══ C13: the runner's day ═══════════════════════════════════════════════════════════════════════════════════════════
def _job(monkeypatch, w, state="ran", at=14, args=()):
    monkeypatch.setattr(briefs, "run", lambda **k: {"state": state})
    monkeypatch.setattr(briefs, "_now", lambda: tb.T0.replace(hour=at))
    monkeypatch.setattr(briefs.chem, "find_claude", lambda *a: "/x/claude")
    monkeypatch.setattr(briefs.chem, "read_env", lambda *a: {})
    return briefs.main(["--briefs", str(w.b), "--out", str(w.out), "--state-dir", str(w.tmp / "state"), *args])


def test_when_a_brief_ends_and_another_waits_the_job_starts_again(w, monkeypatch):
    assert _job(monkeypatch, w) == 0                                              # an empty inbox: done
    w.put()
    assert _job(monkeypatch, w) == briefs.AGAIN == 4
    assert _job(monkeypatch, w, at=21) == briefs.AGAIN and _job(monkeypatch, w, at=22) == 0          # 22:07 is after 22:00
    assert _job(monkeypatch, w, state="did not start") == 3 and _job(monkeypatch, w, args=["--no-wait"]) == 0
    (w.b / "STOP").write_text("x")
    assert _job(monkeypatch, w) == 0
    (w.b / "STOP").unlink()
    for n in ("one", "two", "three"):
        briefs.record_start(w.b, tb.T0.date(), n, tb.T0, 1.0)
    assert _job(monkeypatch, w) == 0                                              # the day's three are used


SCRIPT = ROOT / "scripts" / "mac" / "trust-review.sh"


def _script(tmp_path, mac_env, review, codes=(0,), **env):
    """The real script with a stand-in Python and clone: what it does with its locks and with each exit code."""
    state = tmp_path / "state"
    (state / "venv" / "bin").mkdir(parents=True, exist_ok=True)
    py = state / "venv" / "bin" / "python"
    py.write_text("#!/bin/bash\n" f'echo "$PWD" >> "{tmp_path}/ran"\n' f'n=$(wc -l < "{tmp_path}/ran")\n'
                  f"codes=({' '.join(map(str, codes))}); exit ${{codes[$((n - 1))]}}\n")
    py.chmod(0o755)
    seed = tmp_path / "seed"
    if not seed.exists():
        seed.mkdir()
        tp.git(seed, "init", "-q", "-b", "main")
        tp.write(seed, {f"moleculefinder_etl/review/{r}.py": "x\n" for r in ("briefs", "fix")})
        tp.git(seed, "add", "-A")
        tp.git(seed, "commit", "-qm", "x")
    copy = tmp_path / "trust-review.sh"
    copy.write_text(SCRIPT.read_text().replace("https://github.com/Trommsdorff/moleculefinder-etl.git", str(seed)))
    r = subprocess.run(["/bin/bash", str(copy), review], capture_output=True, text=True, timeout=60, check=False,
                       env={**mac_env, "MF_TRUST_WAIT_SECONDS": "0", "MF_TRUST_POLL_SECONDS": "1", **env})
    ran = (tmp_path / "ran").read_text().splitlines() if (tmp_path / "ran").exists() else []
    return r.returncode, ran, state


def test_the_script_takes_the_next_brief_itself_from_its_own_clone(tmp_path, mac_env):
    rc, ran, state = _script(tmp_path, mac_env, "briefs", codes=(4, 4, 0))
    assert rc == 0 and len(ran) == 3
    assert all(Path(p).name == "briefs-checkout" for p in ran)                    # never the clone the reviews replace
    assert not (state / "trust-briefs.lock").exists()


def test_only_a_brief_makes_the_script_start_again(tmp_path, mac_env):
    rc, ran, _ = _script(tmp_path, mac_env, "fix", codes=(4, 0))
    assert rc == 2 and len(ran) == 1 and Path(ran[0]).name == "trust-checkout"


@pytest.mark.parametrize("waiting,starts", [(True, True), (False, False)])
def test_the_fix_agent_goes_ahead_of_a_runner_that_only_waits(tmp_path, mac_env, waiting, starts):
    """A brief waiting for quiet since 10:07 held trust-briefs.lock, the 12:30 fix agent waited for it, and it for the fix
    agent: both to the end of their waits, every day."""
    state = tmp_path / "state"
    for lock in ("trust-briefs.lock", "brief-runner.lock"):
        (state / lock).mkdir(parents=True)
        (state / lock / "pid").write_text(str(os.getpid()))
    if waiting:
        (state / "brief-runner.lock" / "waiting").touch()
    rc, ran, _ = _script(tmp_path, mac_env, "fix")
    assert (len(ran) == 1, rc) == (starts, 0 if starts else 3)
    assert fix.runner_working(state) is not waiting and bool(fix.busy(state)) is not waiting
    assert bool([r for r in publish.lock_reasons(state) if "brief runner" in r]) is not waiting


def test_the_script_waits_to_21_57_from_whichever_start():
    line = next(x for x in SCRIPT.read_text().splitlines() if "21:57:00" in x)
    r = subprocess.run(["/bin/bash", "-c", line + "\necho $left; date +%s"], capture_output=True, text=True, check=True).stdout
    r, real = r.split()                                      # the shell's own clock: a moved test clock does not move it
    now = dt.datetime.fromtimestamp(int(real), ET)
    want = (now.replace(hour=21, minute=57, second=0, microsecond=0) - now).total_seconds()
    assert abs(int(r) - want) < 5


def test_the_runner_s_lock_says_waiting_until_it_is_at_work_and_the_fix_agent_goes_first(w):
    w.put()
    lock = w.tmp / "state" / briefs.LOCK
    fixing = w.tmp / "state" / "trust-fix.lock"
    seen = []

    def quiet(t):
        seen.append((lock / "waiting").exists())
        if len(seen) == 1:                                    # the fix agent starts between the look and the start
            fixing.mkdir()
            (fixing / "pid").write_text(str(os.getpid()))
            return []
        if len(seen) == 3:
            (fixing / "pid").unlink()
            fixing.rmdir()
        return []

    class H(tb.Hooks):
        def main_suite(self, dest):
            seen.append(("at work", (lock / "waiting").exists(), fixing.exists()))
            return super().main_suite(dest)
    d = w.run(H(w.tmp), quiet=quiet)
    assert d["state"] == "ran" and seen == [True, True, True, ("at work", False, False)]


def test_a_fix_agent_that_lost_its_turn_to_a_brief_goes_first_the_next_day(tmp_path):
    say = lambda day, state="did not run", reason="the briefs review (pid 5) still running after 180 min of waiting": \
        (tmp_path / "fix-last-run.json").write_text(json.dumps({"time": f"{day}T15:30:00-05:00", "state": state, "reason": reason}))
    at = lambda h, m=7: dt.datetime(2026, 12, 15, h, m, tzinfo=ET)
    turn = lambda t: briefs.fix_turn_reason(tmp_path, t)
    assert turn(at(10)) is None
    say("2026-12-14")
    assert "it goes first today" in turn(at(10)) and turn(at(14)) and turn(at(20)) is None       # its last start has passed
    say("2026-12-14", reason="it could not start by 16:50 (the brief runner is running)")
    assert turn(at(10))
    say("2026-12-15")
    assert turn(at(20)) is None and turn(at(16)) is None                                         # it had its turn today
    say("2026-12-14", state="nothing to fix")
    assert turn(at(10)) is None
    say("2026-12-14", reason="the weekly refresh (pid 5) still running after 180 min of waiting")
    assert turn(at(10)) is None
    say("2026-12-10")
    assert turn(at(10)) is None


def test_the_turn_is_one_of_the_runner_s_own_reasons_to_wait(w, monkeypatch):
    w.put()
    w.out.mkdir(exist_ok=True)
    monkeypatch.setattr(briefs, "start_reasons", lambda *a, **k: [])
    (w.out / "fix-last-run.json").write_text(json.dumps({"time": "2026-12-14T15:30:00-05:00", "state": "did not run",
                                                         "reason": "the briefs review (pid 5) still running"}))
    clock = {"t": tb.T0.replace(hour=10)}

    def sleep(s):
        clock["t"] += dt.timedelta(minutes=30)
    h = tb.Hooks(w.tmp)
    d = briefs.run(briefs=w.b, out=w.out, state_dir=w.tmp / "state", log_dir=w.tmp, hooks=h, env={}, sleep=sleep, mail_now=False,
                   now_fn=lambda: clock["t"], work_root=w.tmp / "bw", cowork_refresh=False, log=lambda *_: None)
    assert d["state"] == "ran" and clock["t"].time() > fix.LAST_START and "session" in h.calls


# ═══ C14: sixty dollars a day ════════════════════════════════════════════════════════════════════════════════════════
def test_a_day_s_sessions_spend_at_most_60_and_the_next_brief_waits_and_cowork_is_told(w):
    assert briefs.DAY_CAP_USD == 60
    day = tb.T0.date()
    briefs.record_start(w.b, day, "one", tb.T0, 25.0)
    assert briefs.spent_on(w.b, day) == 25                                        # no figure yet: it counts at its cap
    briefs.record_spent(w.b, "one", 53.5)
    assert briefs.spent_on(w.b, day) == 53.5
    w.put(text=tb.HEADER.replace("spend_cap_usd: 5", "spend_cap_usd: 25"))
    h = tb.Hooks(w.tmp)
    d = w.run(h)
    assert d["state"] == "waiting" and not h.calls and (w.b / "inbox" / "wording.md").exists()
    hb = json.loads((w.out / "briefs-last-run.json").read_text())
    (w.out / "briefs-last-run.json").write_text(json.dumps({**hb, "time": tb.T0.isoformat()}))
    said = [x["what"] for x in cowork.brief_items(w.b, day, tb.T0, w.out)]
    assert any("waits for tomorrow" in x and "$53.50 of the $60" in x for x in said)
    assert briefs.day_full(w.b, day + dt.timedelta(days=1), {"spend_cap_usd": 25}) == (None, 25)


def test_a_session_never_gets_more_than_the_day_has_left_and_its_cost_is_kept(w):
    day = tb.T0.date()
    briefs.record_start(w.b, day, "one", tb.T0, 25.0)
    briefs.record_spent(w.b, "one", 40.0)
    w.put(text=tb.HEADER.replace("spend_cap_usd: 5", "spend_cap_usd: 100"))
    caps = []

    class H(tb.Hooks):
        def session(self, work, info, header, *a):
            caps.append(header["spend_cap_usd"])
            return super().session(work, info, header, *a)
    w.run(H(w.tmp))
    assert caps == [60 - 40 - briefs.PROOF_CAP_USD]
    assert briefs.spent_on(w.b, day) == 43.6                                      # 40, the session's 3.2, its proof's 0.4


def test_a_session_ended_by_its_time_limit_counts_at_its_cap(w):
    w.put()
    w.run(tb.Hooks(w.tmp, session={"started": True, "timed_out": True, "denials": []}))
    assert briefs.spent_on(w.b, tb.T0.date()) == 5


# ═══ D15: the fix agent's stuck branch ═══════════════════════════════════════════════════════════════════════════════
def _waiting(out: Path, day: str, ids) -> None:
    acc = out / f"fix-{day}-ACCEPT.md"
    acc.write_text("# MoleculeFinder: accept the fix agent's branch\n")
    (out / fix.STATE_FILE).write_text(json.dumps({"date": day, "state": "waiting", "accept": str(acc), "bundles": {"etl": "/x.bundle"},
                                                  "fixes": [{"id": i, "title": "t"} for i in ids]}))


def test_a_fix_branch_expires_after_three_days_and_its_lines_are_open_again(tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    key = "title / a class"
    day = dt.date(2026, 12, 15)
    (out / "QUEUE.md").write_text(tf.qline("2026-12-11", "facts", key) + "\n")
    tf.report(out, "facts", day.isoformat(), {key: {}})
    line = fix.parse_queue((out / "QUEUE.md").read_text())[0]["id"]
    monkeypatch.setattr(fix.chem, "find_claude", lambda *a: None)                 # it stops where the session would start
    run = lambda d: fix.run(out=out, day=d, holds_file=fix.HOLDS_FILE, wait=False, log=lambda *_: None)
    _waiting(out, "2026-12-12", [line])
    assert run(day)["state"] == "waiting" and fix.branch_state(out)["state"] == "waiting"        # three days: not yet
    _waiting(out, "2026-12-11", [line])
    d = run(day)
    assert "Claude Code (claude) is not installed" in d["verdict"]                               # past the branch, to work
    assert fix.branch_state(out)["state"] == "expired" and fix.branch_state(out)["bundles"] == {"etl": "/x.bundle"}
    acc = (out / "fix-2026-12-11-ACCEPT.md").read_text()
    assert acc.splitlines()[0].startswith("EXPIRED 2026-12-15") and "# MoleculeFinder: accept" in acc
    # Cowork reads it once (the next day it is carried, then gone)
    items = lambda d: [x["key"] for x in cowork.expired_items(out, d, (out / "QUEUE.md").read_text())]
    assert items(day) == ["branch-expired:2026-12-11"] and items(day + dt.timedelta(days=2)) == []
    # the second time, the line is a ruling and not a third try
    later = day + dt.timedelta(days=6)
    tf.report(out, "facts", later.isoformat(), {key: {}})
    _waiting(out, "2026-12-16", [line])
    assert run(later)["state"] == "nothing to fix"
    v = fix.plan(out, later, fix.load_holds())["lines"][0]
    assert v["verdict"] == "NEEDS A RULING" and "expired 2 times" in v["why"]
    assert f"ruling:{line}" in items(later)


# ═══ the session is told ═════════════════════════════════════════════════════════════════════════════════════════════
def test_the_instructions_name_the_declared_files_the_red_main_and_the_migration():
    said = " ".join(briefs.PROMPT_FILE.read_text().split())
    for words in ("MANIFEST.md lists the protected files this brief's header declares", "MAIN-SUITE.txt", "never run a migration",
                  "the site must work without it"):
        assert words in said, words


def test_an_expired_branch_is_named_in_cowork_today(tmp_path):
    out, day = tmp_path / "out", dt.datetime.now(ET).date()
    out.mkdir()
    (out / "QUEUE.md").write_text("# queue\n")
    old = (day - dt.timedelta(days=4)).isoformat()
    _waiting(out, old, ["q1"])
    fix.expire_branch(out, day)
    keys = [x["key"] for x in cowork.collect(out, day, dt.datetime.now(ET), holds=[])]
    assert keys.count(f"branch-expired:{old}") == 1 and not [k for k in keys if k.startswith("branch-waiting")]
