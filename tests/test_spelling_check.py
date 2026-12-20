"""The copy check for American spelling on printed pages (brief PASTED-1 line 8, 2026-12-20).

moleculefinder_etl/review/spelling.py reads the printed text of a page (the walk's blocks) and reports every British
form of the ONE word list (moleculefinder_etl/spelling.py, the list tests/test_american_spelling.py reads) outside the
keep rules. It runs in the reader walk (a copy finding) and in the publish gate (HELD; the gate's own tests are in
tests/test_review_publish.py, rule 8, with the knock-out). Every page here is a fixture: none depends on today's site.
Every date a test asserts is set by the test (tests/test_moved_clock.py).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

from moleculefinder_etl import spelling
from moleculefinder_etl.review import fix_checks, walk
from moleculefinder_etl.review import spelling as check
from tests import test_american_spelling as seed_test

ROOT = Path(__file__).resolve().parents[1]
DAY = dt.date(2026, 12, 21)


def _blocks(*texts: str) -> list[dict]:
    return [{"sel": "p", "text": t, "free": t} for t in texts]


def _keep(recs=(), products=()) -> check.Keep:
    return check.Keep.from_records(list(recs), list(products))


def _words(path: str, blocks: list[dict], keep: check.Keep | None = None) -> list[str]:
    return [f["word"] for f in check.block_findings(path, blocks, keep or _keep())]


# ── one word list, not two ───────────────────────────────────────────────────────────────────────────────────────────
def test_the_seed_test_and_the_page_check_read_the_same_word_list():
    assert seed_test._british is spelling.british                       # the seed test calls the shared function
    assert seed_test.spelling is spelling and check.words is spelling   # and the page check reads the same module
    assert walk.spelling_check is check
    # no second copy of the list anywhere in the package or the tests
    defs = re.compile(r"^(?:LINE_1|LINE_2|LINE_2_KEEP|KEEP_NAMES|ON_PURPOSE)\s*=", re.MULTILINE)
    homes = sorted(str(f.relative_to(ROOT)) for d in ("moleculefinder_etl", "tests") for f in (ROOT / d).rglob("*.py")
                   if defs.search(f.read_text(encoding="utf-8")))
    assert homes == ["moleculefinder_etl/spelling.py"], homes


def test_the_spans_are_the_words_the_seed_test_finds_at_their_places():
    text = 'Its colour, "flavour" here, called paracetamol outside the US; it oxidises.'
    spans = spelling.british_spans(text)
    assert [w for _, _, w in spans] == spelling.british(text) == ["colour", "oxidises"]
    assert all(text[s:e] == w for s, e, w in spans)


# ── the check finds a British form in printed text ───────────────────────────────────────────────────────────────────
def test_a_british_form_in_printed_text_is_a_finding_with_its_page_and_context():
    found = check.block_findings("/m/camphor", _blocks("A waxy solid that slowly turns straight to vapour at room "
                                                       "temperature."), _keep())
    assert len(found) == 1
    f = found[0]
    assert f["page"] == "/m/camphor" and f["word"] == "vapour" and "straight to vapour at room" in f["context"]
    for text in ("It is easily oxidised to a carboxylic acid.", "publication requires a CAS licence.",
                 "Its colour is white.", "hydrolysed in water"):
        assert _words("/x", _blocks(text)), text


# ── each keep rule ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_quoted_source_words_are_kept():
    assert _words("/x", _blocks('The label says "artificial colour added".', "The label says “colour”.")) == []
    raw = ('<html><body><main><p>The label: <span data-quote="label">natural flavour</span>.</p>'
           "<blockquote>A colour additive.</blockquote><q>odour</q><code>sulphate</code></main></body></html>")
    assert _words("/x", walk.html_probe(raw, openable=True)["blocks"]) == []


def test_the_also_called_and_also_sold_as_lines_are_kept():
    assert _words("/m/x", _blocks("Also called Aluminium hydroxide and colourless alumina.",
                                  "Also sold as Colourfast and Haemoclear.")) == []
    assert _words("/m/x", _blocks("It is called aluminium hydroxide.")) == ["aluminium"]     # not the names line


def test_names_and_brands_the_snapshot_carries_are_kept_where_they_print():
    recs = [{"slug": "a", "title": "Aluminum hydroxide", "preferred_name": "Aluminium hydroxide",
             "brands": ["Colourfast"], "wikidata_names": [{"name": "Caesium"}], "other_names": ["oestradiol"]}]
    products = [{"name": "Flavour Drops", "brand": "Mouldaway"}]
    keep = _keep(recs, products)
    assert _words("/m/a", _blocks("Aluminium hydroxide, sold as Colourfast, near Caesium and oestradiol.",
                                  "Flavour Drops by Mouldaway"), keep) == []
    assert _words("/m/a", _blocks("Its colour is white."), keep) == ["colour"]                # the site's own words


def test_the_source_titles_are_kept_and_come_from_the_registry():
    titles = check.source_titles()
    assert "Open Government Licence v3.0" in titles and "EFSA Panel on Food Additives and Flavourings" in titles
    assert _words("/about/methodology", _blocks(
        "Contains public sector information licensed under the Open Government Licence v3.0.",
        "Source: EFSA Panel on Food Additives and Flavourings, EFSA Journal.")) == []
    # a lower-case licence sentence is not a title: it is read
    assert _words("/about/methodology", _blocks("CAS Registry: publication requires a CAS licence.")) == ["licence"]


def test_a_wikidata_description_printed_whole_is_the_source_s_words():
    keep = _keep([{"slug": "geosmin", "title": "Geosmin",
                   "summary": "chemical compound responsible for the characteristic odour of earth"}])
    assert _words("/m/geosmin", _blocks("Chemical compound responsible for the characteristic odour of earth."), keep) == []
    assert _words("/m/geosmin", _blocks("It has the odour of earth."), keep) == ["odour"]


# ── the built pages, read the way the walk reads a page ──────────────────────────────────────────────────────────────
CAMPHOR = ('<html><head><title>Camphor colour</title></head><body><main><h1>Camphor</h1>'
           '<p class="meet__aka">Also called 2-bornanone.</p>'
           '<span class="meet__formula"><span aria-hidden="true">colour twin</span></span>'
           '<div class="part__say"><div><p>A C=O inside the cage.</p></div>'
           '<div hidden=""><p>Camphor slowly turns straight to vapour at room temperature.</p></div></div>'
           '<script>self.__next_f.push("colour")</script></main></body></html>')


def _app(tmp_path: Path, pages: dict[str, str]) -> Path:
    app = tmp_path / "web" / ".next" / "server" / "app"
    for rel, html in pages.items():
        (app / rel).parent.mkdir(parents=True, exist_ok=True)
        (app / rel).write_text(html)
    return app


def _snap(tmp_path: Path) -> Path:
    snap = tmp_path / "snap"
    (snap / "molecules").mkdir(parents=True, exist_ok=True)
    (snap / "molecules" / "camphor.json").write_text(json.dumps({"slug": "camphor", "title": "Camphor"}))
    (snap / "meta.json").write_text(json.dumps({"refreshed": "2026-12-14"}))
    return snap


def test_built_pages_are_read_with_the_text_a_reader_opens_and_named_by_address(tmp_path):
    app = _app(tmp_path, {"index.html": "<html><body><main><p>The color of things.</p></main></body></html>",
                          "m/camphor.html": CAMPHOR, "about/index.html": "<html><body><p>About.</p></body></html>"})
    n, found = check.built_findings(app, _snap(tmp_path))
    assert n == 3
    # the part sentence behind its chip (hidden) is read; the title, the aria-hidden twin and the scripts are not
    assert [(f["page"], f["word"]) for f in found] == [("/m/camphor", "vapour")]
    assert check.page_of(app, app / "about" / "index.html") == "/about" and check.page_of(app, app / "index.html") == "/"


def test_the_command_says_what_it_found_and_exits_by_it(tmp_path, capsys):
    snap = _snap(tmp_path)
    app = _app(tmp_path, {"m/camphor.html": CAMPHOR})
    out = tmp_path / "spelling.json"
    assert check.main(["--app", str(app), "--snapshot", str(snap), "--json", str(out)]) == 1
    assert '/m/camphor: "vapour" in' in capsys.readouterr().out
    assert json.loads(out.read_text())["findings"][0]["word"] == "vapour"
    clean = _app(tmp_path / "clean", {"index.html": "<html><body><p>The color.</p></body></html>"})
    assert check.main(["--app", str(clean), "--snapshot", str(snap)]) == 0
    assert check.main(["--app", str(tmp_path / "none"), "--snapshot", str(snap)]) == 2


def test_the_held_reasons_name_each_page_its_words_and_count_the_rest():
    found = [{"page": f"/m/p{i}", "word": "colour", "context": "its colour"} for i in range(12)]
    found.append({"page": "/m/p0", "word": "Vapour", "context": "Vapour pressure"})
    reasons = check.held_reasons(found)
    assert reasons[0] == 'a British spelling on a built page (brief PASTED-1 line 8): /m/p0: "colour", "Vapour" (in "its colour")'
    assert len(reasons) == check.SHOWN_PAGES + 1 and reasons[-1].startswith("a British spelling on 2 more built page(s)")
    assert check.held_reasons([]) == []


# ── the walk reports it like its other findings, and queues it on the second run ─────────────────────────────────────
def _walk(tmp_path: Path, day: dt.date) -> dict:
    site = "https://walk.test"
    pages = {"/m/camphor": CAMPHOR, "/clean": "<html><body><main><h1>Clean</h1><p>The color.</p></main></body></html>"}
    return walk.run(out=tmp_path / "out", snap=_snap(tmp_path), day=day, site=site, larger=False, browser=None,
                    sitemap_xml="<urlset/>", pinned={p: "fixture" for p in pages}, sample_size=0, expect={},
                    get=lambda url: (200, pages[url[len(site):]]), head=lambda url: 200)


def test_the_walk_reports_a_british_form_as_a_copy_finding_and_queues_it(tmp_path):
    data = _walk(tmp_path, DAY)
    key = 'Copy rules on what the browser shows / a British spelling ("vapour")'
    assert key in data["classes"], sorted(data["classes"])
    c = data["classes"][key]
    assert c["pages"] == ["/m/camphor"] and c["count"] == 1 and "straight to vapour at room" in c["cases"][0]["detail"]
    assert not any(f["path"] == "/clean" for cl in data["classes"].values() for f in cl["cases"])
    md = (tmp_path / "out" / f"walk-{DAY.isoformat()}.md").read_text()
    assert f"### 8. {key}" in md
    # the walk's own rule: a class seen on two consecutive runs goes to QUEUE.md (then Cowork's file)
    later = _walk(tmp_path, DAY + dt.timedelta(days=1))
    assert key in later["queued_today"]
    assert f"walk: **{key}**" in (tmp_path / "out" / "QUEUE.md").read_text()


# ── the fix agent's and the brief runner's checks (checks.sh web) ────────────────────────────────────────────────────
def test_the_box_s_web_check_fails_on_a_british_form_on_the_build(tmp_path, monkeypatch):
    web, etl, work = tmp_path / "web", tmp_path / "etl", tmp_path / "work"
    for d in (web, etl, work / "baseline"):
        d.mkdir(parents=True)
    (work / "baseline" / "frozen-main.json").write_text("{}")
    snap = _snap(tmp_path)
    monkeypatch.setattr(fix_checks, "CFG", {"work": str(work), "etl": str(etl), "web": str(web), "mode": "brief"})
    ran = []

    def sh(cmd, cwd, timeout=3600):
        ran.append(cmd)
        if cmd[0] == "./.venv/bin/python3":                  # the spelling check, for real, on this checkout
            (web / "data").mkdir(exist_ok=True)
            if not (web / "data" / "snapshots").exists():
                (web / "data" / "snapshots").symlink_to(snap)
            r = subprocess.run([sys.executable, *cmd[1:]], cwd=ROOT, capture_output=True, text=True, check=False)
            out = r.stdout + r.stderr
            return {"cmd": " ".join(cmd), "rc": r.returncode, "seconds": 0, "tail": out, "_out": out}
        if cmd[:2] == ["npm", "run"] and cmd[2] == "build":   # the build: one page, British
            _app(tmp_path, {"m/camphor.html": CAMPHOR})
        return {"cmd": " ".join(cmd), "rc": 0, "seconds": 0, "tail": "", "_out": "Tests 1 passed"}

    monkeypatch.setattr(fix_checks, "sh", sh)
    def frozen_js(web, cmd, a, b):                            # the frozen-text extract: an empty one
        Path(b).write_text("{}")
        return {"rc": 0, "tail": "", "_out": ""}

    monkeypatch.setattr(fix_checks, "frozen_js", frozen_js)
    monkeypatch.setattr(fix_checks, "tips", dict)
    monkeypatch.setattr(fix_checks, "tip", lambda repo: "abc")
    res = fix_checks.check_web()
    assert any(c[:3] == ["./.venv/bin/python3", "-m", "moleculefinder_etl.review.spelling"] for c in ran)
    assert not res["passed"]
    assert any(f.startswith("British spelling on the built pages") and "/m/camphor" in f for f in res["failed"])
    assert json.loads((work / "checks" / "spelling.json").read_text())["findings"][0]["page"] == "/m/camphor"
