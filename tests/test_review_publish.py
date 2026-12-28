"""The publish gate (moleculefinder_etl/review/publish.py; AUTOMATION-1 section A and the proofs of section D).

Every HELD and BLOCKED reason has a test here, and each one fails on a gate that lacks the rule: the candidate is
otherwise publishable, so a gate without the rule would push it (the tests look at the stand-in GitHub, a local bare
repository, and see that it did not). The git work is real throughout (clones, merges, pushes, reverts, against local
bare repositories); only the slow or outside steps are stand-ins (the builds and checks, Vercel's deployment, the deploy
smoke, the alarm, the clock).
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from moleculefinder_etl.review import fix, publish

ROOT = Path(__file__).resolve().parents[1]
ET = publish.ET
ID = ("Trommsdorff", "291580674+Trommsdorff@users.noreply.github.com")
T0 = dt.datetime(2026, 12, 15, 15, 0, tzinfo=ET)          # a Tuesday afternoon, clear of every news slot
MOL = {"title": "Caffeine", "summary": "A stimulant.", "structure_svg": "<svg>caffeine</svg>", "structure_parts": None}
HOLDS = """holds:
  - id: freeze-titles
    review: facts
    match: '^title / '
    reason: "frozen"
    until: 2026-12-22
"""
FROZEN = {"index": {"title": "MoleculeFinder", "description": "The molecules in everyday things."},
          "m/caffeine": {"title": "Caffeine", "description": "What caffeine is.", "h1": "Caffeine"}}
PAGES = {"/", "/m/caffeine"}
# The pages the stand-in build writes (``.next/server/app``), read by the gate's spelling check (rule 8, brief PASTED-1
# line 8, 2026-12-20): American throughout.
BUILT = {"index.html": "<html><body><main><h1>MoleculeFinder</h1><p>The color of everyday chemistry.</p></main></body></html>",
         "m/caffeine.html": "<html><body><main><h1>Caffeine</h1><p>A stimulant, flavor and all.</p></main></body></html>"}


@pytest.fixture(autouse=True)
def _identity(monkeypatch):
    monkeypatch.setattr(fix, "git_identity", lambda: ID)


def _env(author=ID) -> dict:
    return {**os.environ, "GIT_AUTHOR_NAME": author[0], "GIT_AUTHOR_EMAIL": author[1], "GIT_COMMITTER_NAME": author[0],
            "GIT_COMMITTER_EMAIL": author[1], "GIT_CONFIG_NOSYSTEM": "1"}


def git(repo: Path, *a: str, author=ID) -> str:
    r = subprocess.run(["git", "-c", "commit.gpgsign=false", *a], cwd=repo, capture_output=True, text=True,
                       env=_env(author), check=False)
    assert r.returncode == 0, f"git {a}: {r.stderr}"
    return r.stdout.strip()


def write(repo: Path, files: dict) -> None:
    for rel, text in files.items():
        f = repo / rel
        if text is None:
            f.unlink()
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)


def snapshot(mol: dict | None = None) -> dict:
    return {"data/snapshots/molecules/caffeine.json": json.dumps(mol or MOL), "data/snapshots/index.json": "[]\n"}


def origins(tmp: Path) -> dict:
    """The stand-in GitHub: a bare ETL and web repository, each with one commit on main."""
    files = {
        "etl": {**snapshot(), "moleculefinder_etl/review/fix_holds.yaml": HOLDS, "moleculefinder_etl/sources/registry.py": "X = 1\n",
                "tests/test_a.py": "def test_a():\n    pass\n", "README.md": "etl\n"},
        "web": {**snapshot(), ".gitignore": ".next/\n", "vercel.json": "{}\n", "app/legal/privacy/page.tsx": "privacy\n",
                "app/page.tsx": "hello\n",
                "scripts/deploy-smoke.mjs": "check\n", "scripts/deploy-smoke.config.mjs": "export const PAGES = [];\n",
                "scripts/frozen-text.mjs": "export function extract() { return {}; }\n", "lib/a.test.ts": "test\n"},
    }
    out = {}
    for repo, fl in files.items():
        seed = tmp / f"seed-{repo}"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        write(seed, fl)
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "main")
        bare = tmp / f"{repo}.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(bare)], check=True)
        out[repo] = bare
    return out


def candidate(tmp: Path, urls: dict, etl: dict | None = None, web: dict | None = None, name: str = "test-brief",
              author=ID, message: str = "brief: a wording change", kind: str = "brief", header: dict | None = None,
              changes: str = "", brief: str = "# the brief\n") -> dict:
    """A session's finished branch pair: its own clones of the stand-in GitHub, one commit on ``brief-<name>``."""
    work = tmp / "session"
    cand = {"kind": kind, "name": name, "branch": f"brief-{name}", "header": header or {"titles_limit": 0, "pages": []},
            "changes": changes, "brief": brief, "session_says": "STATUS: READY"}
    for repo, files in (("etl", etl), ("web", web)):
        dest = work / f"moleculefinder-{repo}"
        if not dest.exists():
            fix.clone(str(urls[repo]), None, dest, f"brief-{name}")
        if files:
            write(dest, files)
            git(dest, "add", "-A")
            git(dest, "commit", "-q", "-m", message, author=author)
            cand[repo] = {"src": str(dest), "ref": f"brief-{name}"}
    return cand


class Stand(publish.Ops):
    """The stand-ins for everything slow or outside: every check passes, production is ``PAGES``, the deployment goes
    live and the smoke passes, unless a test says otherwise."""

    def __init__(self, tmp: Path):
        super().__init__(state_dir=tmp / "state", log_dir=tmp / "logs", log=lambda *_: None)
        self.t = T0
        self.etl = {"passed": True, "failed": [], "held": [], "steps": []}
        self.web_failed: list[str] = []
        self.dry = {"passed": True, "failed": [], "log": "dry.log"}
        self.frozen_main, self.frozen_branch = FROZEN, FROZEN
        self.sitemap_branch, self.prod = set(PAGES), set(PAGES)
        self.built = dict(BUILT)             # the branch build's pages, written where next build writes them
        self.plan: list[str] = []            # the smoke on each new commit, in order: pass, fail, none, not started
        self.deploy_plan: list[str] = []
        self.seen: list[str] = []
        self.alarms: list[tuple[str, str]] = []
        self.calls: list[str] = []
        self.extra_quiet = None

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=s)

    def quiet(self, now, briefs, own):
        extra = self.extra_quiet(now) if self.extra_quiet else []
        return extra + publish.quiet_reasons(now, self.state_dir, briefs, own, issues=lambda repo: "[]", levels=[],
                                             sessions=[])

    def etl_checks(self, etl, base):
        self.calls.append("etl_checks")
        return self.etl

    def web_prepare(self, web, base, tools):
        self.calls.append("web_prepare")

    def _build(self, tools: Path, label: str, frozen: dict, sitemap: set) -> dict:
        f = tools / f"frozen-{label}.json"
        f.write_text(json.dumps(frozen))
        return {"passed": True, "failed": [], "steps": [], "frozen": str(f), "sitemap": sorted(sitemap)}

    def web_main(self, web, tools):
        self.calls.append("web_main")
        return self._build(tools, "main", self.frozen_main, self.prod)

    def web_checks(self, web, tools):
        self.calls.append("web_checks")
        if self.web_failed:
            return {"passed": False, "failed": self.web_failed, "steps": []}
        app = web / ".next" / "server" / "app"
        for rel, html in self.built.items():
            (app / rel).parent.mkdir(parents=True, exist_ok=True)
            (app / rel).write_text(html)
        return self._build(tools, "branch", self.frozen_branch, self.sitemap_branch)

    def dry_run(self, etl, name):
        self.calls.append("dry_run")
        return self.dry

    def production_sitemap(self):
        return self.prod

    def _n(self, sha):
        if sha not in self.seen:
            self.seen.append(sha)
        return self.seen.index(sha)

    def deployment(self, sha):
        n = self._n(sha)
        return self.deploy_plan[n] if n < len(self.deploy_plan) else "success"

    def smoke(self, sha):
        n = self._n(sha)
        st = self.plan[n] if n < len(self.plan) else "pass"
        if st == "pass":
            return {"state": "pass", "run": 100 + n}
        if st == "fail":
            return {"state": "fail", "run": 100 + n, "conclusion": "failure"}
        if st == "not started":
            return {"state": "not started", "run": 100 + n, "conclusion": "startup_failure"}
        return {"state": "none"}

    def alarm(self, title, body):
        self.alarms.append((title, body))
        return "the stand-in alarm"


@pytest.fixture
def g(tmp_path):
    """One gate world: the stand-in GitHub, the stand-in ops, and a function that runs the gate on a candidate."""
    urls = origins(tmp_path)
    ops = Stand(tmp_path)

    def gate(cand, **kw):
        kw.setdefault("max_wait_s", 600)
        return publish.run(cand, ops=ops, out=tmp_path / "out", briefs=tmp_path / "briefs", state_dir=tmp_path / "state",
                           urls={k: str(v) for k, v in urls.items()}, work_root=tmp_path / "gate-work", log=lambda *_: None,
                           **kw)

    class W:
        pass
    w = W()
    w.tmp, w.urls, w.ops, w.gate = tmp_path, urls, ops, gate
    w.main = lambda repo: subprocess.run(["git", "--git-dir", str(urls[repo]), "rev-parse", "main"], capture_output=True,
                                         text=True, check=True).stdout.strip()
    w.cand = lambda **kw: candidate(tmp_path, urls, **kw)
    (tmp_path / "briefs").mkdir()
    return w


def _unpublished(w, before: dict) -> None:
    """Nothing reached the stand-in GitHub, and no publish was counted."""
    assert w.main("etl") == before["etl"] and w.main("web") == before["web"]
    assert publish.ledger_today(w.tmp / "briefs", T0.date()) is None


def _before(w) -> dict:
    return {"etl": w.main("etl"), "web": w.main("web")}


WORDING = {"app/page.tsx": "hello, reader\n"}                # a body-copy change: no frozen string, no page


# ═══ PUBLISHED: the control every HELD or BLOCKED test is measured against ═════════════════════════════════════════
def test_a_clean_branch_pair_is_merged_pushed_and_deployed_once_the_smoke_passes(g):
    before = _before(g)
    cand = g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING)
    r = g.gate(cand)
    assert r["verdict"] == "DEPLOYED", r["reasons"] + r["held"] + r["blocked"]
    for repo in ("etl", "web"):
        tip = g.main(repo)
        assert tip != before[repo] and tip == r["repos"][repo]["tip"]
        parents = subprocess.run(["git", "--git-dir", str(g.urls[repo]), "log", "-1", "--format=%P%n%an <%ae>%n%B", tip],
                                 capture_output=True, text=True, check=True).stdout.splitlines()
        assert len(parents[0].split()) == 2                                        # a --no-ff merge
        assert parents[1] == f"{ID[0]} <{ID[1]}>"                                  # the global identity
        assert "co-authored-by" not in "\n".join(parents).lower()
    e = publish.ledger_today(g.tmp / "briefs", T0.date())
    assert e["state"] == "deployed" and e["name"] == "test-brief"
    assert g.ops.calls.count("dry_run") == 1 and "web_checks" in g.ops.calls       # the gate ran the checks itself
    assert (g.tmp / "out" / "test-brief-GATE.md").read_text().startswith("GATE: DEPLOYED")


def test_an_etl_only_branch_is_pushed_and_nothing_waits_for_a_deploy(g):
    before = _before(g)
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}))
    assert r["verdict"] == "DEPLOYED" and g.main("etl") != before["etl"] and g.main("web") == before["web"]
    assert not g.ops.seen                                                          # no deployment or smoke was asked for
    assert "web_checks" not in g.ops.calls


def test_a_rehearsal_runs_every_check_and_pushes_writes_and_counts_nothing(g):
    before = _before(g)
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY"
    assert any(x.startswith("would push etl main") for x in r["publish"]) and any("would push web" in x for x in r["publish"])
    assert {"etl_checks", "web_main", "web_checks", "dry_run"} <= set(g.ops.calls)
    _unpublished(g, before)
    assert not (g.tmp / "state" / publish.LOCK).exists()


# ═══ BLOCKED: something is broken ═══════════════════════════════════════════════════════════════════════════════════
def test_a_red_etl_check_the_session_called_green_is_blocked(g):
    before = _before(g)
    g.ops.etl = {"passed": False, "failed": ["the ETL suite: 1 failed, 2415 passed"], "held": [], "steps": []}
    cand = g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING)
    assert cand["session_says"] == "STATUS: READY"
    r = g.gate(cand)
    assert r["verdict"] == "BLOCKED"
    assert any("the ETL suite: 1 failed" in x for x in r["reasons"])
    assert any("the session's report said STATUS: READY" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_red_web_check_is_blocked(g):
    before = _before(g)
    g.ops.web_failed = ["typecheck: app/page.tsx(1,1): error"]
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "BLOCKED" and any("typecheck" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_dry_run_that_does_not_complete_is_blocked(g):
    before = _before(g)
    g.ops.dry = {"passed": False, "failed": ["the weekly dry run did not complete: FAILED at the export"]}
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}))
    assert r["verdict"] == "BLOCKED" and any("dry run did not complete" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_web_snapshot_that_is_not_the_etl_s_is_blocked(g):
    before = _before(g)
    changed = {**MOL, "summary": "A stimulant found in coffee."}
    r = g.gate(g.cand(etl=snapshot(changed), web=WORDING))                         # sync-data never committed in the web
    assert r["verdict"] == "BLOCKED" and any("snapshot differs" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_commit_by_another_author_or_with_a_co_author_trailer_is_blocked(g):
    before = _before(g)
    r = g.gate(g.cand(web=WORDING, author=("someone", "someone@example.com")))
    assert r["verdict"] == "BLOCKED" and any("authored by someone" in x for x in r["reasons"])
    _unpublished(g, before)
    w2 = g.tmp / "second"
    w2.mkdir()
    urls = {k: str(v) for k, v in g.urls.items()}
    cand = candidate(w2, urls, web=WORDING, message="brief: wording\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
    r = g.gate(cand)
    assert r["verdict"] == "BLOCKED" and any("co-author trailer" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_branch_that_does_not_merge_cleanly_is_blocked(g):
    before = _before(g)
    cand = g.cand(web={"app/page.tsx": "the session's words\n"})
    other = g.tmp / "other"
    subprocess.run(["git", "clone", "-q", str(g.urls["web"]), str(other)], check=True)
    write(other, {"app/page.tsx": "someone else's words\n"})
    git(other, "commit", "-qam", "meanwhile on main")
    git(other, "push", "-q", "origin", "main")
    r = g.gate(cand)
    assert r["verdict"] == "BLOCKED" and any("does not merge cleanly" in x for x in r["reasons"])
    assert g.main("etl") == before["etl"]


def test_main_moving_while_the_gate_waits_blocks_the_push(g):
    before = _before(g)
    other = g.tmp / "other"
    subprocess.run(["git", "clone", "-q", str(g.urls["web"]), str(other)], check=True)

    def move_main(now):
        if not g.ops.alarms and not (other / "moved").exists():
            write(other, {"lib/b.ts": "moved\n", "moved": ""})
            git(other, "add", "lib/b.ts")
            git(other, "commit", "-qm", "someone pushed")
            git(other, "push", "-q", "origin", "main")
        return []
    g.ops.extra_quiet = move_main
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "BLOCKED" and any("main moved during the gate" in x for x in r["reasons"])
    assert g.main("web") != before["web"]                                          # only the other push landed
    assert publish.ledger_today(g.tmp / "briefs", T0.date()) is None


def test_a_candidate_with_no_commit_is_blocked(g):
    r = g.gate({"kind": "brief", "name": "empty", "branch": "brief-empty", "header": {"titles_limit": 0, "pages": []}})
    assert r["verdict"] == "BLOCKED" and "no commit" in r["reasons"][0]


# ═══ HELD: a person rules ═══════════════════════════════════════════════════════════════════════════════════════════
def test_a_changed_drawing_is_held(g):
    before = _before(g)
    drawn = {**MOL, "structure_svg": "<svg>caffeine, redrawn</svg>"}
    r = g.gate(g.cand(etl=snapshot(drawn), web=snapshot(drawn)))
    assert r["verdict"] == "HELD"
    assert any("a drawing would change" in x and "structure_svg" in x for x in r["reasons"])
    _unpublished(g, before)


def test_a_new_molecule_is_a_drawing_added_and_held(g):
    before = _before(g)
    new = {"data/snapshots/molecules/theobromine.json": json.dumps({**MOL, "title": "Theobromine"})}
    r = g.gate(g.cand(etl=new, web=new))
    assert r["verdict"] == "HELD" and any("a new molecule" in x for x in r["reasons"])
    _unpublished(g, before)


def test_an_unexplained_title_change_is_held(g):
    before = _before(g)
    g.ops.frozen_branch = {**FROZEN, "m/caffeine": {**FROZEN["m/caffeine"], "title": "Caffeine, the stimulant"}}
    r = g.gate(g.cand(web=WORDING, header={"titles_limit": 5, "pages": []}))
    assert r["verdict"] == "HELD" and any("unexplained frozen change: /m/caffeine title" in x for x in r["reasons"])
    _unpublished(g, before)


def test_an_explained_title_change_within_the_limit_publishes_and_over_it_is_held(g):
    g.ops.frozen_branch = {**FROZEN, "m/caffeine": {**FROZEN["m/caffeine"], "title": "Caffeine, the stimulant"}}
    brief = "# the brief\n\nRetitle caffeine: \"Caffeine, the stimulant\".\n"
    changes = '- /m/caffeine title (brief line 3): "Caffeine" -> "Caffeine, the stimulant"\n'
    r = g.gate(g.cand(web=WORDING, header={"titles_limit": 1, "pages": []}, changes=changes, brief=brief), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY", r["held"]
    r = g.gate(g.cand(web={"app/page.tsx": "again\n"}, header={"titles_limit": 0, "pages": []}, changes=changes, brief=brief),
               no_push=True)
    assert r["verdict"] == "HELD" and any("the brief's header allows 0" in x for x in r["reasons"])


def test_an_undeclared_page_is_held_and_a_declared_one_with_its_ruling_publishes(g):
    before = _before(g)
    g.ops.sitemap_branch = PAGES | {"/in/carbamates"}
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "HELD" and any("a page was added that the header does not declare: /in/carbamates" in x
                                          for x in r["reasons"])
    _unpublished(g, before)
    header = {"titles_limit": 0, "pages": [{"add": "/in/carbamates", "ruling": "2026-12-14"}]}
    r = g.gate(g.cand(web={"app/page.tsx": "again\n"}, header=header), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY", r["held"]


def test_a_removed_page_is_held_unless_declared(g):
    g.ops.sitemap_branch = {"/"}
    r = g.gate(g.cand(web=WORDING), no_push=True)
    assert r["verdict"] == "HELD" and any("removed that the header does not declare: /m/caffeine" in x for x in r["reasons"])


# ── rule 8, American spelling on the built pages (brief PASTED-1 line 8, 2026-12-20) ──────────────────────────────────
BRITISH = "<html><body><main><h1>Caffeine</h1><p>Its colour is white; it is easily oxidised.</p></main></body></html>"


def test_a_british_spelling_on_a_built_page_is_held(g):
    before = _before(g)
    g.ops.built["m/caffeine.html"] = BRITISH
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "HELD"
    held = [x for x in r["reasons"] if x.startswith("a British spelling on a built page")]
    assert held == [('a British spelling on a built page (brief PASTED-1 line 8): /m/caffeine: "colour", "oxidised" '
                     '(in "Its colour is white; it is easily oxidised.")')]
    assert r["spelling"]["pages"] == 2 and {f["word"] for f in r["spelling"]["findings"]} == {"colour", "oxidised"}
    _unpublished(g, before)


def test_without_rule_8_the_same_candidate_would_publish(g, monkeypatch):
    # The knock-out: the candidate above is otherwise publishable, so the rule is what holds it.
    g.ops.built["m/caffeine.html"] = BRITISH
    monkeypatch.setattr(publish.spelling_check, "held_reasons", lambda found: [])
    r = g.gate(g.cand(web=WORDING), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY", r["held"]


def test_the_keep_rules_hold_on_a_built_page_and_it_publishes(g):
    g.ops.built["m/caffeine.html"] = (
        "<html><body><main><h1>Caffeine</h1><p class=\"meet__aka\">Also called Aluminium hydroxide and colourless "
        "caffeine.</p><p>The label says \"colour added\".</p><p>Contains public sector information licensed under the "
        "Open Government Licence v3.0.</p><p>Source: EFSA Panel on Food Additives and Flavourings.</p>"
        "<p data-quote=\"label\">Artificial flavour</p></main></body></html>")
    r = g.gate(g.cand(web=WORDING), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY", r["held"]
    assert r["spelling"] == {"pages": 2, "findings": []}


def test_a_build_with_no_page_for_the_spelling_check_is_blocked(g):
    before = _before(g)
    g.ops.built = {}
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "BLOCKED" and "the spelling check read no built page (.next/server/app)" in r["reasons"]
    _unpublished(g, before)


def test_a_test_deleted_is_held(g):
    before = _before(g)
    r = g.gate(g.cand(etl={"tests/test_a.py": None, "README.md": "etl, reworded\n"}))
    assert r["verdict"] == "HELD" and any("a test was deleted (etl): tests/test_a.py" in x for x in r["reasons"])
    _unpublished(g, before)


@pytest.mark.parametrize("repo,path", [("web", "vercel.json"), ("web", "app/legal/privacy/page.tsx"),
                                       ("web", "scripts/deploy-smoke.mjs"),
                                       ("etl", "moleculefinder_etl/sources/registry.py")])
def test_a_protected_file_changed_is_held(g, repo, path):
    before = _before(g)
    r = g.gate(g.cand(**{repo: {path: "changed\n"}}))
    assert r["verdict"] == "HELD" and any(f"a protected file changed ({repo}): {path}" in x for x in r["reasons"])
    _unpublished(g, before)


def test_the_smoke_s_table_of_answers_may_change(g):
    r = g.gate(g.cand(web={"scripts/deploy-smoke.config.mjs": "export const PAGES = ['/'];\n"}), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY", r["held"]


def test_a_hold_removed_or_shortened_is_held_and_one_added_or_extended_is_not(g):
    before = _before(g)
    f = "moleculefinder_etl/review/fix_holds.yaml"
    r = g.gate(g.cand(etl={f: HOLDS.replace("2026-12-22", "2026-12-16")}))
    assert r["verdict"] == "HELD" and any("a hold was shortened" in x for x in r["reasons"])
    _unpublished(g, before)
    assert publish.holds_weakened(HOLDS, "holds: []\n") == ["a hold was removed from fix_holds.yaml: freeze-titles"]
    longer = HOLDS.replace("2026-12-22", "2027-01-05")
    added = longer + "  - id: another\n    review: '*'\n    match: 'x'\n    reason: r\n    until: 2026-12-30\n"
    assert publish.holds_weakened(HOLDS, added) == []
    assert publish.holds_weakened(HOLDS, HOLDS.replace("'^title / '", "'^nothing'"))[0].startswith("a hold's match")


# ── rule 5, every protected path (the brief's list, each one) ──────────────────────────────────────────────────────
def _example(glob: str) -> str:
    return glob.replace("**", "a/b.txt").replace("*", "x")


@pytest.mark.parametrize("repo,glob", [(r, g) for r, gl in publish.PROTECTED.items() for g in gl])
def test_every_protected_pattern_holds_a_change_to_a_file_it_names(repo, glob):
    path = _example(glob)
    assert publish.protected_changes(repo, [{"status": "M", "path": path}]) == [f"a protected file changed ({repo}): {path}"]
    # a rename away from a protected file is a change to it
    assert publish.protected_changes(repo, [{"status": "R100", "path": "elsewhere.txt", "old_path": path}])


def test_the_protected_list_covers_every_thing_the_brief_names():
    named = {
        "etl": ["moleculefinder_etl/review/publish.py", "moleculefinder_etl/review/briefs.py",      # the gate and the runner
                "moleculefinder_etl/review/fix.py", "moleculefinder_etl/review/fix_checks.py",      # the fix agent's box, checks
                "prompts/trust-fix.md", "prompts/brief-session.md",                                 # and instructions
                "moleculefinder_etl/transform/drawing_guard.py", "moleculefinder_etl/load/snapshot_guard.py",   # weekly guards
                "moleculefinder_etl/transform/title_hold.py", "moleculefinder_etl/transform/products_hold.py",
                "moleculefinder_etl/transform/wikidata_age.py", "moleculefinder_etl/transform/ld50_hold.py",
                "scripts/mac/weekly-refresh.sh",
                "moleculefinder_etl/sources/registry.py", "moleculefinder_etl/sources/seeds/licences.yaml",  # licences
                "moleculefinder_etl/transform/licence_gate.py",
                "supabase/migrations/20261215_x.sql", "moleculefinder_etl/migrate.py",               # the database
                "moleculefinder_etl/load/supabase_load.py",
                ".github/workflows/etl.yml", "moleculefinder_etl/sources/seeds/dataset_published.yaml",
                "moleculefinder_etl/spelling.py", "moleculefinder_etl/review/spelling.py"],     # rule 8's list and check
        "web": [".github/workflows/smoke.yml", "vercel.json", "scripts/deploy-smoke.mjs", "app/legal/privacy/page.tsx",
                "app/legal/dmca/page.tsx", "app/api/e/route.ts"],
    }
    for repo, paths in named.items():
        for p in paths:
            assert any(fnmatch.fnmatch(p, gl) for gl in publish.PROTECTED[repo]), p
    assert not any(fnmatch.fnmatch("scripts/deploy-smoke.config.mjs", gl) for gl in publish.PROTECTED["web"])
    assert not any(fnmatch.fnmatch("moleculefinder_etl/review/fix_holds.yaml", gl) for gl in publish.PROTECTED["etl"])


# ═══ rule 6 and 7: quiet, three a day, STOP ═════════════════════════════════════════════════════════════════════════
def _published(g, *names, state="deployed"):
    for n in names:
        publish.ledger_write(g.tmp / "briefs", {"id": n, "day": T0.date().isoformat(), "time": T0.isoformat(),
                                                "kind": "fix", "name": n, "state": state})


def test_a_fourth_publish_the_same_day_waits_for_tomorrow(g):
    """One a day until PASTED-9 (Garrett, 2026-12-27: up to three)."""
    _published(g, "one", "two")
    first = g.gate(g.cand(web=WORDING))
    assert first["verdict"] == "DEPLOYED"                                          # the third goes out
    tip = g.main("web")
    w2 = g.tmp / "second"
    w2.mkdir()
    cand = candidate(w2, {k: str(v) for k, v in g.urls.items()}, web={"app/page.tsx": "hello, again\n"}, name="second")
    r = g.gate(cand, max_wait_s=1800)
    assert r["verdict"] == "HELD" and any("3 a day; the next waits for tomorrow" in x for x in r["reasons"])
    assert g.main("web") == tip                                                    # the fourth was never pushed
    assert g.ops.t >= T0 + dt.timedelta(seconds=1800)                              # it waited, then said HELD


def test_the_fourth_of_the_day_publishes_after_midnight_when_its_wait_reaches_tomorrow(g):
    _published(g, "one", "two", "fix-2026-12-15")
    g.ops.t = dt.datetime(2026, 12, 15, 23, 30, tzinfo=ET)
    r = g.gate(g.cand(web=WORDING), max_wait_s=3 * 3600)
    assert r["verdict"] == "DEPLOYED"
    assert publish.ledger_today(g.tmp / "briefs", dt.date(2026, 12, 16))["name"] == "test-brief"


def test_the_stop_file_halts_the_gate_before_anything_is_built(g):
    before = _before(g)
    (g.tmp / "briefs" / "STOP").write_text("stopped by a person\n")
    r = g.gate(g.cand(web=WORDING))
    assert r["verdict"] == "HELD" and "briefs/STOP is present" in r["reasons"][0]
    assert not g.ops.calls                                                         # nothing was even checked
    _unpublished(g, before)


def test_the_stop_file_written_while_the_gate_waits_stops_the_publish(g):
    before = _before(g)

    def stop_now(now):
        (g.tmp / "briefs" / "STOP").write_text("a person stopped it\n")
        return []
    g.ops.extra_quiet = stop_now
    r = g.gate(g.cand(web=WORDING), max_wait_s=120)
    assert r["verdict"] == "HELD" and any("briefs/STOP is present" in x for x in r["reasons"])
    _unpublished(g, before)


def test_quiet_names_every_reason_the_gate_may_not_publish(tmp_path):
    state, briefs = tmp_path / "state", tmp_path / "briefs"
    briefs.mkdir()
    q = lambda now, **kw: publish.quiet_reasons(now, state, briefs, **{"issues": lambda r: "[]", "levels": [],
                                                                       "sessions": [], **kw})
    assert q(T0) == []
    assert any("19:50 news slot" in x for x in q(dt.datetime(2026, 12, 15, 19, 40, tzinfo=ET)))
    assert any("19:50 news slot" in x for x in q(dt.datetime(2026, 12, 15, 20, 5, tzinfo=ET)))
    assert q(dt.datetime(2026, 12, 15, 20, 6, tzinfo=ET)) == []
    assert any("Sunday after 23:00" in x for x in q(dt.datetime(2026, 12, 20, 23, 1, tzinfo=ET)))
    monday = dt.datetime(2026, 12, 21, 10, 0, tzinfo=ET)
    assert any("Monday's weekly refresh has not succeeded" in x for x in q(monday))
    state.mkdir()
    (state / "week-2026-W52").write_text("success 2026-12-21\n")
    assert q(monday) == []
    for lock, words in (("running.lock", "the weekly refresh"), ("news.lock", "the news job"),
                        ("trust-checker.lock", "the checker review"), ("trust-fix.lock", "the fix review"),
                        ("brief-runner.lock", "the brief runner")):
        (state / lock).mkdir()
        (state / lock / "pid").write_text(str(os.getpid()))
        assert any(words in x for x in q(T0)), lock
        assert not any(words in x for x in publish.quiet_reasons(T0, state, briefs, (lock,), issues=lambda r: "[]",
                                                                 levels=[], sessions=[])), lock
        (state / lock / "pid").unlink()
        (state / lock).rmdir()
    issue = json.dumps([{"number": 7, "title": "MoleculeFinder deploy smoke FAILED", "author": {"login": "app/github-actions"}}])
    assert any("alarm issue is open" in x for x in q(T0, issues=lambda r: issue))
    assert any("could not be read" in x for x in q(T0, issues=lambda r: (_ for _ in ()).throw(RuntimeError("no gh"))))
    ahead = [{"state": "ahead", "text": "web main on the Mac: 1 commit not on GitHub"}]
    assert any("not on GitHub" in x for x in q(T0, levels=ahead))
    assert q(T0, sessions=["a Claude Code session is open in the MoleculeFinder folder (pid 1)"])
    (briefs / "STOP").write_text("x\n")
    assert any("briefs/STOP" in x for x in q(T0))


def test_a_claude_code_session_in_the_folder_is_found_and_one_elsewhere_is_not(tmp_path):
    folder = tmp_path / "moleculefinder"
    cwd = {1: str(folder / "moleculefinder-web"), 2: str(tmp_path / "politifinder"), 3: str(folder) + "-other"}
    def busy(pid):                                                              # every one is working
        return [(900 + pid, "caffeinate -i -t 300")]
    found = publish.session_reasons(folder, pids=lambda: [1, 2, 3], cwd_of=cwd.get, now=T0, children=busy,
                                    written=lambda since: None)
    assert found == [(f"a Claude Code session is working in {folder / 'moleculefinder-web'} (pid 1): it has a child "
                      "process (pid 901: caffeinate -i -t 300)")]


# ═══ an open session: working or idle (brief PASTED-1 line 6, 2026-12-20) ════════════════════════════════════════════
# Every test sets the time it asserts (``now=T0`` and file times set with os.utime): they pass under any moved clock.
def _aged(path: Path, when: dt.datetime) -> None:
    os.utime(path, (when.timestamp(), when.timestamp()))


def _folder(tmp_path: Path, written: dt.datetime) -> Path:
    """A MoleculeFinder folder whose every file and folder was last written at ``written``."""
    folder = tmp_path / "moleculefinder"
    for rel in ("HISTORY.md", "moleculefinder-etl/README.md", "moleculefinder-web/app/page.tsx"):
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text("x\n")
    for p in sorted(folder.rglob("*"), reverse=True) + [folder]:
        _aged(p, written)
    return folder


def _sessions(folder: Path, now=T0, children=lambda pid: []):
    return publish.session_reasons(folder, pids=lambda: [4242], cwd_of=lambda pid: str(folder), now=now,
                                   children=children)


def test_an_idle_finished_session_is_not_a_reason_to_wait(tmp_path):
    folder = _folder(tmp_path, T0 - dt.timedelta(hours=3))
    assert publish.last_write(folder, (T0 - dt.timedelta(hours=2)).timestamp()) is None
    assert _sessions(folder) == []
    q = publish.quiet_reasons(T0, tmp_path / "state", tmp_path / "briefs", issues=lambda r: "[]", levels=[],
                              sessions=_sessions(folder))
    assert q == []


def test_a_session_with_a_child_process_is_a_reason_however_long_ago_it_wrote(tmp_path):
    folder = _folder(tmp_path, T0 - dt.timedelta(days=3))
    found = _sessions(folder, children=lambda pid: [(5074, "caffeinate -i -t 300")])
    assert found == [(f"a Claude Code session is working in {folder} (pid 4242): it has a child process "
                      "(pid 5074: caffeinate -i -t 300)")]
    assert publish.parse_session_reason(found[0]) == {"folder": str(folder), "pid": 4242,
                                                      "why": "it has a child process (pid 5074: caffeinate -i -t 300)"}


def test_a_session_that_wrote_within_two_hours_is_a_reason_and_says_when_and_what(tmp_path):
    folder = _folder(tmp_path, T0 - dt.timedelta(hours=3))
    f = folder / "moleculefinder-web" / "app" / "page.tsx"
    _aged(f, T0 - dt.timedelta(hours=1, minutes=59))
    found = _sessions(folder)
    assert len(found) == 1 and found[0].startswith(f"a Claude Code session is working in {folder} (pid 4242): ")
    assert ("something in the folder was written at 2026-12-15 13:01 Eastern (moleculefinder-web/app/page.tsx), "
            "less than 2 hours ago") in found[0]


@pytest.mark.parametrize("ago,working", [
    (dt.timedelta(hours=2), False),                           # exactly 2 hours: idle
    (dt.timedelta(hours=2, seconds=1), False),
    (dt.timedelta(hours=1, minutes=59, seconds=59), True),    # a second inside: working
    (dt.timedelta(0), True),
    (-dt.timedelta(minutes=5), True),                         # a time ahead of the clock is not old
])
def test_the_two_hour_boundary(tmp_path, ago, working):
    assert publish.SESSION_IDLE_S == 2 * 3600
    folder = _folder(tmp_path, T0 - dt.timedelta(hours=5))
    _aged(folder / "HISTORY.md", T0 - ago)
    assert bool(_sessions(folder)) is working


def test_a_file_deleted_within_two_hours_is_a_write_its_folder_shows(tmp_path):
    folder = _folder(tmp_path, T0 - dt.timedelta(hours=3))
    _aged(folder / "moleculefinder-etl", T0 - dt.timedelta(minutes=30))   # what a deletion inside it leaves
    assert "(moleculefinder-etl)" in _sessions(folder)[0]


def test_writes_by_the_jobs_git_and_finder_are_not_a_session_s_but_node_modules_and_next_are(tmp_path):
    old, recent = T0 - dt.timedelta(hours=3), T0 - dt.timedelta(minutes=10)
    for rel, counts in (("moleculefinder-etl/.git/FETCH_HEAD", False), ("briefs/inbox/new.md", False),
                        ("trust-reports/COWORK-TODAY.md", False), ("moleculefinder-web/.DS_Store", False),
                        ("moleculefinder-web/node_modules/x/index.js", True),
                        ("moleculefinder-web/.next/server/page.js", True),
                        ("moleculefinder-etl/data/briefs/x.json", True)):    # a "briefs" folder below the top counts
        folder = _folder(tmp_path / rel.replace("/", "_"), old)
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n")
        for q in [*folder.rglob("*"), folder]:
            _aged(q, old)
        _aged(p, recent)                                   # only the file itself is new
        found = _sessions(folder)
        assert bool(found) is counts, rel
        assert not counts or f"({rel})" in found[0], rel


def test_a_folder_too_slow_to_read_counts_as_working(tmp_path, monkeypatch):
    folder = _folder(tmp_path, T0 - dt.timedelta(hours=3))
    with pytest.raises(TimeoutError):
        publish.last_write(folder, 0, limit_s=-1)
    monkeypatch.setattr(publish, "SESSION_SCAN_S", -1)
    found = _sessions(folder)
    assert found and "the folder could not be read for its last write (reading " in found[0]


def test_claude_code_s_own_helpers_are_not_a_child_but_a_command_or_caffeinate_is():
    wrap = ("/bin/sh -c exec 3<&0; \"$@\" & watcher=$!; (read -r _ <&3; kill 0) & stopper=$!; wait $watcher; kill $stopper "
            "sh /opt/homebrew/bin/git -c core.fsmonitor= fsmonitor--daemon run")
    shell = "/bin/zsh -c source /Users/garrettpoe/.claude/shell-snapshots/snapshot-zsh-abc.sh 2>/dev/null || true && eval 'x'"
    table = [(30098, 30036, wrap), (30100, 30098, "/opt/homebrew/bin/git -c core.fsmonitor= fsmonitor--daemon run"),
             (30101, 30098, wrap)]                                          # an idle session of 13 hours, as seen
    assert publish.session_children(table, 30036) == []
    table += [(4314, 30036, shell), (4315, 4314, shell), (4318, 4315, "tail -30"), (4092, 30036, "caffeinate -i -t 300"),
              (4400, 30036, shell), (7, 1, "caffeinate -i -t 300")]
    assert publish.session_children(table, 30036) == [(4314, "a shell running tail -30"), (4092, "caffeinate -i -t 300"),
                                                      (4400, "a shell command it started")]
    found = publish.session_reasons(Path("/mf"), pids=lambda: [30036], cwd_of=lambda pid: "/mf", now=T0,
                                    children=lambda pid: publish.session_children(table, pid))
    assert found == [("a Claude Code session is working in /mf (pid 30036): it has a child process "
                      "(pid 4314: a shell running tail -30) and 2 more")]


def test_the_session_check_reads_the_gate_s_clock_which_the_moved_clock_moves(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(publish, "_now", lambda: T0)
    publish.session_reasons(tmp_path, pids=lambda: [1], cwd_of=lambda pid: str(tmp_path), children=lambda pid: [],
                            written=lambda since: asked.append(since))
    assert asked == [T0.timestamp() - 2 * 3600]
    seen = {}
    monkeypatch.setattr(publish, "session_reasons", lambda **kw: seen.update(kw) or [])
    publish.quiet_reasons(T0, tmp_path / "state", tmp_path / "briefs", issues=lambda r: "[]", levels=[])
    assert seen == {"now": T0}


def test_a_file_written_now_is_recent_on_whatever_clock_the_suite_runs(tmp_path):
    """Under MFETL_TEST_CLOCK the clock and a file written during the run move together (tests/conftest.py): the
    check reads both through the same clock, so a write a moment ago is recent and one set 3 hours back is not."""
    folder = tmp_path / "moleculefinder"
    folder.mkdir()
    (folder / "now.md").write_text("x\n")
    found = publish.session_reasons(folder, pids=lambda: [1], cwd_of=lambda pid: str(folder), children=lambda pid: [])
    assert found and "something in the folder was written at " in found[0]
    old = publish._now() - dt.timedelta(hours=3)
    for p in (folder / "now.md", folder):
        _aged(p, old)
    assert publish.session_reasons(folder, pids=lambda: [1], cwd_of=lambda pid: str(folder), children=lambda pid: []) == []


def test_the_dry_run_waits_for_a_window_clear_of_the_news_slots_and_the_weekly_run(g):
    g.ops.t = dt.datetime(2026, 12, 15, 19, 0, tzinfo=ET)                         # 55 min do not fit before 19:50
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}))
    assert r["verdict"] == "DEPLOYED"
    started = next(s["time"] for s in r["steps"] if s["msg"].startswith("the weekly dry run"))
    assert started >= "20:05"
    assert not publish.fits_before_slot(dt.datetime(2026, 12, 15, 12, 56, tzinfo=ET), publish.DRY_RUN_NEED_S)
    assert publish.fits_before_slot(dt.datetime(2026, 12, 15, 12, 39, tzinfo=ET), publish.DRY_RUN_NEED_S)


def test_the_gate_starts_no_wait_it_could_not_finish_before_its_job_ends(g):
    before = _before(g)
    g.ops.t = dt.datetime(2026, 12, 15, 19, 0, tzinfo=ET)
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}), hard_end=dt.datetime(2026, 12, 15, 21, 0, tzinfo=ET))
    assert r["verdict"] == "HELD" and any("time limit" in x for x in r["reasons"])
    _unpublished(g, before)


# ═══ the rollback, armed: a failed smoke and a smoke that never starts ══════════════════════════════════════════════
def _reverted(g, before, r):
    assert r["verdict"] == "REVERTED", r
    for repo in ("etl", "web"):
        tip = g.main(repo)
        merge = r["repos"][repo]["tip"]
        gd = ["git", "--git-dir", str(g.urls[repo])]
        # a new commit on top of the merge (never a force-push), whose tree is main's tree before the publish
        assert subprocess.run([*gd, "merge-base", "--is-ancestor", merge, tip], check=False).returncode == 0
        assert tip != merge
        def tree(c, gd=gd):
            return subprocess.run([*gd, "rev-parse", f"{c}^{{tree}}"], capture_output=True, text=True, check=True).stdout.strip()
        assert tree(tip) == tree(before[repo])
        msg = subprocess.run([*gd, "log", "-1", "--format=%an <%ae>%n%B", tip], capture_output=True, text=True,
                             check=True).stdout
        assert msg.startswith(f"{ID[0]} <{ID[1]}>") and "co-authored-by" not in msg.lower()
    stop = g.tmp / "briefs" / "STOP"
    assert stop.exists() and "reverted brief test-brief" in stop.read_text()
    assert len(g.ops.alarms) == 1 and g.ops.alarms[0][0] == publish.ALARM_TITLE
    assert "briefs/STOP" in g.ops.alarms[0][1]
    assert publish.ledger_today(g.tmp / "briefs", T0.date())["state"] == "reverted"
    assert any("the revert's deploy smoke: pass" in x for x in r["revert"])
    # and nothing publishes after it until a person removes STOP
    w2 = g.tmp / "next"
    w2.mkdir()
    nxt = g.gate(candidate(w2, {k: str(v) for k, v in g.urls.items()}, web={"app/page.tsx": "next\n"}, name="next"))
    assert nxt["verdict"] == "HELD" and "briefs/STOP" in nxt["reasons"][0]


def test_a_failed_smoke_is_reverted_with_a_new_commit_the_alarm_and_stop(g):
    before = _before(g)
    g.ops.plan = ["fail", "pass"]
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING))
    _reverted(g, before, r)
    assert "FAILED" in r["reasons"][0]


def test_a_smoke_that_never_starts_is_reverted(g):
    before = _before(g)
    g.ops.plan = ["none", "pass"]
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING))
    _reverted(g, before, r)
    assert "no deploy smoke run started" in r["reasons"][0]


def test_a_smoke_that_could_not_start_and_a_failed_deployment_are_reverted(g):
    before = _before(g)
    g.ops.plan = ["not started", "pass"]
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING))
    _reverted(g, before, r)
    assert "DID NOT START" in r["reasons"][0]


def test_a_failed_production_deployment_is_reverted(g):
    before = _before(g)
    g.ops.deploy_plan = ["failure", "success"]
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING))
    _reverted(g, before, r)
    assert "deployment" in r["reasons"][0]


def test_the_alarm_label_is_one_mac_alarm_accepts():
    wf = (ROOT / ".github" / "workflows" / "mac-alarm.yml").read_text()
    assert f"            {publish.ALARM_LABEL}) desc=" in wf
    assert "FAILED" in publish.ALARM_TITLE                                         # the open issue then holds every publish


# ═══ the rules as plain functions ════════════════════════════════════════════════════════════════════════════════════
def test_a_title_counts_its_og_title_once_and_a_description_its_copies():
    a = {"m/x": {"title": "A", "og:title": "A", "description": "d", "og:description": "d", "twitter:description": "d"}}
    b = {"m/x": {"title": "B", "og:title": "B", "description": "e", "og:description": "e", "twitter:description": "e"}}
    d = publish.frozen_diff(a, b)
    assert sorted((x["page"], x["kind"]) for x in d) == [("/m/x", "description"), ("/m/x", "title")]
    assert publish.frozen_diff({"index": {"title": "A"}}, {"index": {"title": "B"}})[0]["page"] == "/"


def test_the_changes_line_must_cite_a_real_line_of_the_brief():
    d = [{"page": "/m/x", "kind": "title", "before": "A", "after": "B"}]
    brief = "# b\n\nRetitle x.\n"
    assert publish.frozen_problems(d, "- /m/x title (brief line 3): A -> B", brief, 1) == []
    assert "not a line of the brief" in publish.frozen_problems(d, "- /m/x title (brief line 2): A -> B", brief, 1)[0]
    assert "not a line of the brief" in publish.frozen_problems(d, "- /m/x title (brief line 9): A -> B", brief, 1)[0]
    assert "unexplained" in publish.frozen_problems(d, "- /m/x description (brief line 3): A -> B", brief, 1)[0]
    assert "allows 0" in publish.frozen_problems(d, "- /m/x title (brief line 3): A -> B", brief, 0)[0]


def test_a_page_s_ruling_date_must_be_written_and_not_in_the_future():
    today = dt.date(2026, 12, 15)
    assert publish.page_problems({"/in/x"}, set(), [{"add": "/in/x", "ruling": "2026-12-14"}], today) == []
    assert "no ruling date" in publish.page_problems({"/in/x"}, set(), [{"add": "/in/x"}], today)[0]
    assert "in the future" in publish.page_problems({"/in/x"}, set(), [{"add": "/in/x", "ruling": "2026-12-16"}], today)[0]
    assert "which the build does not do" in publish.page_problems(set(), set(), [{"remove": "/m/y", "ruling": "2026-12-14"}],
                                                                   today)[0]


def test_the_gate_never_holds_a_database_key_and_never_migrates():
    code = (ROOT / "moleculefinder_etl" / "review" / "publish.py").read_text()
    assert '"migrate"' not in code and "cli migrate" not in code
    e = fix.job_env()
    assert e["SUPABASE_URL"] == e["SUPABASE_SERVICE_KEY"] == e["SUPABASE_DB_URL"] == ""
    assert "--force-with-lease" not in code and '"-f"' not in code and ":refs/heads/main\"" in code   # pushes fast-forward only
    assert "+{" not in code.split("def publish(")[1]                                  # no forced refspec in publishing


def test_the_sitemap_paths_are_read_as_site_paths():
    xml = ("<urlset><url><loc>https://moleculefinder.com/</loc></url><url><loc>https://moleculefinder.com/m/caffeine</loc>"
           "</url><url><loc> https://moleculefinder.com/in/protein/ </loc></url></urlset>")
    assert publish.sitemap_paths(xml) == {"/", "/m/caffeine", "/in/protein"}


def test_a_rehearsal_still_waits_for_the_dry_run_s_window(g):
    g.ops.t = dt.datetime(2026, 12, 15, 19, 30, tzinfo=ET)
    r = g.gate(g.cand(etl={"README.md": "etl, reworded\n"}), no_push=True)
    assert r["verdict"] == "WOULD DEPLOY"
    assert next(s["time"] for s in r["steps"] if s["msg"].startswith("the weekly dry run")) >= "20:05"


@pytest.mark.parametrize("out,want", [
    (("....F\n=========================== short test summary info ============================\n"
      "FAILED tests/test_a.py::test_x - assert 1 == 2\nFAILED tests/test_b.py::test_y\n1 failed, 814 passed, 1 skipped in 50.91s\n"),
     "1 failed, 814 passed, 1 skipped in 50.91s: tests/test_a.py::test_x; tests/test_b.py::test_y"),
    ("......\n2551 passed, 4 skipped in 131.49s (0:02:11)\n", "2551 passed, 4 skipped in 131.49s (0:02:11)"),
    ("E\n==== ERRORS ====\nERROR tests/test_c.py - ImportError\n========= 1 error in 0.2s =========\n",
     "1 error in 0.2s: tests/test_c.py"),
])
def test_a_red_suite_is_summarised_by_its_counts_and_failing_tests_never_a_header(out, want):
    """The second rehearsal (2026-12-15): the gate's record said only "short test summary info"."""
    assert publish.pytest_summary(out) == want


# ═══ RESUBMITTING A FINISHED BRIEF (HOUSEKEEPING-1 line 10, 2026-12-17) ═══════════════════════════════════════════════
RESUB_HEADER = """---
name: test-brief
model: opus
titles_descriptions_limit: 0
---
# Brief: a wording change

1. The home page's last line says "hello, reader".
"""


def _finished(g, report="STATUS: BLOCKED\nGate: the session reported BLOCKED: main was red\nSession said: STATUS: BLOCKED\n"):
    """A brief the runner finished BLOCKED: its brief, changes file, report and bundles in briefs/done/."""
    cand = g.cand(etl={"README.md": "etl, reworded\n"}, web=WORDING)
    done = g.tmp / "briefs" / "done"
    done.mkdir(parents=True, exist_ok=True)
    (done / "test-brief.md").write_text(RESUB_HEADER)
    (done / "test-brief-CHANGES.md").write_text("The home page's last line (brief line 8).\n")
    (done / "test-brief-REPORT.md").write_text(report)
    for repo in ("etl", "web"):
        subprocess.run(["git", "bundle", "create", "-q", str(done / f"test-brief-{repo}.bundle"), "origin/main..brief-test-brief"],
                       cwd=cand[repo]["src"], check=True, capture_output=True)
    return done


def _gate_for(g):
    return lambda cand, **kw: publish.run(cand, ops=g.ops, out=kw["out"], briefs=kw["briefs"], state_dir=g.tmp / "state",
                                          urls={k: str(v) for k, v in g.urls.items()}, work_root=g.tmp / "gate-work",
                                          max_wait_s=600, log=lambda *_: None)


def test_a_finished_brief_is_resubmitted_from_its_bundles_onto_todays_main_and_published(g):
    done = _finished(g)
    # main moves after the brief ended (the fix that unblocks it, on another file): the gate merges onto today's main
    fixer = g.tmp / "fixer"
    fix.clone(str(g.urls["etl"]), None, fixer, "fix-main")
    write(fixer, {"tests/test_a.py": "def test_a():\n    assert True\n"})
    git(fixer, "add", "-A")
    git(fixer, "commit", "-q", "-m", "main: the date test sets its time")
    git(fixer, "push", "-q", "origin", "fix-main:main")
    moved = g.main("etl")
    sent = []
    r = publish.resubmit("test-brief", briefs=g.tmp / "briefs", state_dir=g.tmp / "state", run_fn=_gate_for(g),
                         env={"RESEND_API_KEY": "k", "TRUST_REVIEW_MAIL_TO": "g@x"},
                         send=lambda *a: sent.append(a) or {"ok": True}, log=lambda *_: None)
    assert r["verdict"] == "DEPLOYED", r.get("reasons")
    assert r["repos"]["etl"]["base"] == moved                                   # merged onto the moved main
    assert g.main("etl") == r["repos"]["etl"]["tip"] and g.main("web") == r["repos"]["web"]["tip"]
    rep = (done / "test-brief-REPORT.md").read_text()
    assert rep.startswith("STATUS: DEPLOYED\nGate: resubmitted to the publish gate by hand on ")
    assert "## The earlier verdict\n\nSTATUS: BLOCKED" in rep                    # the earlier verdict is kept
    assert sent and sent[0][3] == "MoleculeFinder brief: DEPLOYED test-brief"
    assert publish.ledger_today(g.tmp / "briefs", T0.date())["name"] == "test-brief"
    # and once published it is refused
    again = publish.resubmit("test-brief", briefs=g.tmp / "briefs", run_fn=_gate_for(g), log=lambda *_: None)
    assert again["verdict"] == "REFUSED" and "already published" in again["reasons"][0]


def test_a_resubmitted_brief_is_checked_like_any_other(g):
    """The resubmission is the gate itself: an unexplained frozen change still holds it."""
    _finished(g)
    g.ops.frozen_branch = {**FROZEN, "index": {**FROZEN["index"], "title": "Another title"}}
    r = publish.resubmit("test-brief", briefs=g.tmp / "briefs", run_fn=_gate_for(g), mail_now=False, log=lambda *_: None)
    assert r["verdict"] == "HELD" and any("unexplained frozen change" in x for x in r["reasons"])
    assert (g.tmp / "briefs" / "done" / "test-brief-REPORT.md").read_text().startswith("STATUS: HELD\n")


@pytest.mark.parametrize("break_it,words", [
    (lambda d: (d / "test-brief.md").unlink(), "no finished brief"),
    (lambda d: [(d / f"test-brief-{r}.bundle").unlink() for r in ("etl", "web")], "no bundle"),
    (lambda d: (d / "test-brief-GATE.json").write_text('{"verdict": "DEPLOYED"}'), "already published"),
    (lambda d: (d / "test-brief.md").write_text(RESUB_HEADER.replace("name: test-brief", "name: other-brief")), "names other-brief"),
])
def test_a_brief_that_may_not_be_resubmitted_is_refused_before_anything_is_built(g, break_it, words):
    done = _finished(g)
    break_it(done)
    calls = []
    r = publish.resubmit("test-brief", briefs=g.tmp / "briefs", run_fn=lambda *a, **k: calls.append(1), log=lambda *_: None)
    assert r["verdict"] == "REFUSED" and words in r["reasons"][0] and not calls


def test_the_bundles_are_named_by_absolute_path_whatever_folder_the_command_is_given(g, monkeypatch):
    """The gate fetches a candidate from inside its own clones: a relative bundle path would point nowhere there."""
    _finished(g)
    monkeypatch.chdir(g.tmp)
    c = publish.resubmit_candidate(Path("briefs"), "test-brief", T0.date())
    assert all(Path(c[r]["src"]).is_absolute() and Path(c[r]["src"]).exists() for r in ("etl", "web"))


def test_the_resubmit_command_is_in_the_gate_s_cli():
    out = subprocess.run([sys.executable, "-m", "moleculefinder_etl.review.publish", "--help"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    assert "--resubmit" in out and "--no-push" in out


def test_mains_frozen_text_runs_from_the_gates_own_copy(tmp_path):
    """The gate copies main's extract out of the web repository and runs it there. On 2026-12-22 the copy lacked a file the
    extract imports, so every web publish was BLOCKED. The real web repo's main, the real copy, the real driver."""
    web = Path(__file__).resolve().parents[2] / "moleculefinder-web"
    if not (web / ".git").exists() or not shutil.which("node"):
        pytest.skip("the web repo or node is not beside this one")
    publish.main_tools(web, "origin/main", tmp_path)
    app = tmp_path / "app" / "m"
    app.mkdir(parents=True)
    (app / "caffeine.html").write_text("<title>Caffeine</title>")
    env = {**os.environ, "FT_MOD": (tmp_path / "main" / "scripts" / "frozen-text.mjs").as_uri(), "FT_APP": str(tmp_path / "app"),
           "FT_OUT": str(tmp_path / "out.json")}
    r = subprocess.run(["node", "--input-type=module", "-e", publish.FROZEN_DRIVER], cwd=web, env=env, capture_output=True, text=True,
                       timeout=60, check=False)
    assert r.returncode == 0, r.stderr[-600:]
    assert json.loads((tmp_path / "out.json").read_text())["m/caffeine"]["title"] == "Caffeine"
