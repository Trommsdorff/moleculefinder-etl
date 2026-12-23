"""Trust review 6, the reader walk (moleculefinder_etl/review/walk.py; brief ../TRUST-6-READER-WALK-PROMPT.md).

Local fixture pages (tests/fixtures/walk/), one per check, each carrying the problem that check must find, and a clean
page that must give none; served by a local server that counts every request it receives, so the event and analytics
block is proved against a real network: none of those requests may reach it. The browser tests need Playwright (the
optional extra `walk`) and a Chromium browser on the machine (walk.BROWSERS); without them they skip, and the text-only
path ("pixels not checked") is tested on its own. ON THE MAC A SKIP IS A FAILURE (PASTED-4, 2026-12-22):
``test_on_the_mac_the_browser_tests_run`` fails a run whose Python has no Playwright or that finds no browser, whoever
starts it (a session, the brief runner, the publish gate, the fix agent).
"""
from __future__ import annotations

import datetime as dt
import http.server
import json
import os
import sys
import threading
from collections import Counter
from pathlib import Path
from typing import ClassVar

import pytest

from moleculefinder_etl.review import walk

FIX = Path(__file__).parent / "fixtures" / "walk"
DAY = dt.date(2026, 11, 28)


def _have_browser() -> bool:
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return walk.find_browser() is not None


BROWSER = _have_browser()
needs_browser = pytest.mark.skipif(not BROWSER, reason="Playwright or a Chromium browser is not installed here")


def test_on_the_mac_the_browser_tests_run():
    """The one suite command (``./.venv/bin/python3 -m pytest``) runs the browser tests on the Mac, or it is red."""
    if sys.platform != "darwin" or os.environ.get("GITHUB_ACTIONS"):
        pytest.skip("not the Mac: the browser tests may skip here")
    assert BROWSER, ("the reader walk's browser tests would skip, and a skip is not a pass on the Mac. Install Playwright "
                     "with `uv sync --frozen --extra dev --extra walk`; the browser is the first of " + ", ".join(walk.BROWSERS))


class _Handler(http.server.BaseHTTPRequestHandler):
    hits: ClassVar[Counter] = Counter()

    def log_message(self, *a):  # quiet
        pass

    def _serve(self, body: bool) -> None:
        path = self.path.split("?")[0]
        type(self).hits[(self.command, path)] += 1
        if path == "/stuck-once" and type(self).hits[(self.command, path)] > 1:
            path = "/clean"                                          # the browser stalls on the first read only
        elif path == "/stuck-once":
            path = "/stuck"
        name = "index.html" if path == "/" else walk.shot_name(path) + (".html" if "." not in path.rsplit("/", 1)[-1] else "")
        f = FIX / name
        if not f.is_file():
            self.send_response(404)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            if body:
                self.wfile.write(b"<!doctype html><title>404</title><main><h1>Not found</h1></main>")
            return
        data = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/png" if f.suffix == ".png" else "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if body:
            self.wfile.write(data)

    def do_GET(self):
        self._serve(True)

    def do_HEAD(self):
        self._serve(False)

    def do_POST(self):
        type(self).hits[("POST", self.path.split("?")[0])] += 1
        self.send_response(204)
        self.end_headers()


@pytest.fixture(scope="module")
def server():
    _Handler.hits = Counter()
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", _Handler
    httpd.shutdown()


def _snapshot(tmp: Path) -> Path:
    snap = tmp / "snap"
    (snap / "molecules").mkdir(parents=True)
    recs = {
        "drawn": {"structure_svg": "<svg/>", "has_3d": True},
        "nomodel": {"structure_svg": "<svg/>", "has_3d": True},
        "panel": {"structure_svg": None, "structure_none": {"line": "a lattice."}},
    }
    for slug, extra in recs.items():
        (snap / "molecules" / f"{slug}.json").write_text(json.dumps({"slug": slug, "title": slug.title(), **extra}))
    (snap / "meta.json").write_text(json.dumps({"refreshed": "2026-11-23"}))
    (snap / "products.json").write_text(json.dumps({"first-response": {"name": "First Response"}}))
    (snap / "name_breaks.json").write_text(json.dumps({"words": {"ethylenediaminetetraacetic": [8, 15, 20]}}))
    return snap


PAGES = ["/", "/clean", "/overflow", "/m/drawn", "/m/panel", "/m/nomodel", "/machinery", "/blank", "/works",
         "/leftovers", "/cutoff", "/copy", "/basics", "/dates", "/block", "/soft"]
ACTIONS = {"/m/drawn": {"parts": (375,)}, "/m/nomodel": {"model": (375,)},
           "/works": {"search": (1280,), "filter": (1280,), "share": (375,)}, "/block": {"share": (375,)}}


@pytest.fixture(scope="module")
def walked(server, tmp_path_factory):
    if not BROWSER:
        pytest.skip("Playwright or a Chromium browser is not installed here")
    site, handler = server
    tmp = tmp_path_factory.mktemp("walk")
    data = walk.run(out=tmp / "out", snap=_snapshot(tmp), day=DAY, site=site, larger=False,
                    sitemap_xml="<urlset/>", pinned={p: "fixture" for p in PAGES}, sample_size=0, actions=ACTIONS,
                    expect={})
    return data, handler, tmp


def _shapes(data: dict, path: str) -> set[str]:
    return {f"{c['check']}: {c['shape']}" for c in data["classes"].values() for f in c["cases"] if f["path"] == path}


# ── the browser checks: each found on its fixture ────────────────────────────────────────────────────────────────────
@needs_browser
def test_it_walked_every_page_at_both_widths_and_checked_pixels(walked):
    data, _, _ = walked
    assert data["pixels"] is True
    assert data["walked"] == {"375": len(PAGES), "1280": len(PAGES)}
    assert data["not_read"] == []
    assert "pixels checked" in data["verdict"] and "NOT CHECKED" not in data["verdict"]


@needs_browser
def test_a_clean_page_gives_no_finding(walked):
    data, _, _ = walked
    assert _shapes(data, "/clean") == set()


@needs_browser
def test_1_overflow(walked):
    s = _shapes(walked[0], "/overflow")
    assert "overflow: the page scrolls sideways" in s
    assert "overflow: an element wider than the viewport" in s
    cases = [f for c in walked[0]["classes"].values() for f in c["cases"] if f["path"] == "/overflow" and f["check"] == "overflow"]
    assert any("too-wide" in f["where"] for f in cases)
    assert not any("scrolls" in f["where"] for f in cases)          # a table inside a scrolling box is fine


@needs_browser
def test_2_drawings_and_part_chips(walked):
    s = _shapes(walked[0], "/m/drawn")
    assert "drawing: the drawing has no real size or is hidden" in s
    assert "drawing: a part chip, pressed, does not light its own part" in s
    assert not {x for x in _shapes(walked[0], "/m/panel") if x.startswith("drawing")}


@needs_browser
def test_3_model(walked):
    assert "model: a molecule with a 3D model shows no 3D control" in _shapes(walked[0], "/m/nomodel")


@needs_browser
def test_4_machinery(walked):
    s = _shapes(walked[0], "/machinery")
    assert "machinery: a console error" in s
    assert "machinery: one of the site's own files answers 404" in s
    assert "machinery: the page is blank until scripts run" in _shapes(walked[0], "/blank")


@needs_browser
def test_5_things_that_work(walked):
    s = _shapes(walked[0], "/works")
    assert "works: the search box does not find a common molecule" in s
    assert "works: the findings table's filter does not narrow the rows and the count together" in s
    assert "works: the share control builds no share event" in s
    assert "works: the share control builds no share event" not in _shapes(walked[0], "/block")


@needs_browser
def test_6_leftovers(walked):
    s = _shapes(walked[0], "/leftovers")
    for shape in ("the word \"undefined\"", "the word \"NaN\"", "an unreplaced token", "a doubled word",
                  "a space before a full stop", "an empty heading",
                  "an empty table cell where the column promises a value",
                  "a count over a list that shows another number"):
        assert f"leftover: {shape}" in s, shape
    counts = [f for c in walked[0]["classes"].values() for f in c["cases"]
              if f["path"] == "/leftovers" and f["shape"] == "a count over a list that shows another number"]
    assert {"'3 molecules' says 3, the list shows 2", "'2 more' says 2, the list shows 1"} <= {f["detail"] for f in counts if f["width"] == 375}


@needs_browser
def test_7_a_break_at_a_declared_soft_hyphen_is_fine_and_any_other_is_a_finding(walked):
    # trust 6B: ethylene-diamine-tetra-acetic is declared (name_breaks.json); "Ethylenedi-aminetetra-acetic" is not
    cases = [f for c in walked[0]["classes"].values() for f in c["cases"] if f["path"] == "/soft" and f["check"] == "cutoff"]
    shown = [(f["width"], f["shape"], f["detail"], f["where"]) for f in cases]
    assert cases and all(f["shape"] == "a word broken at a soft hyphen nothing declares" for f in cases), shown
    assert all("Ethylenediaminetetraacetic" in f["detail"] and "#undeclared" in f["where"] for f in cases)


@needs_browser
def test_6_a_ruled_double_is_not_a_finding_and_any_other_is(walked):
    doubles = [f for c in walked[0]["classes"].values() for f in c["cases"]
               if f["path"] == "/soft" and f["shape"] == "a doubled word"]
    assert doubles and all("The the" in f["detail"] for f in doubles)


@needs_browser
def test_7_cut_off(walked):
    s = _shapes(walked[0], "/cutoff")
    assert "cutoff: a word broken across two lines" in s
    assert "cutoff: an ellipsis over text the reader cannot reach" in s


@needs_browser
def test_8_copy_rules_and_names_are_not_claims(walked):
    data = walked[0]
    s = _shapes(data, "/copy")
    assert "copy: an em or en dash" in s
    assert "copy: advice: \"you-should\"" in s
    assert "copy: dosing: \"take-amount\"" in s and "copy: dosing: \"amount-a-day\"" in s
    assert "copy: the completeness rule" in s
    assert "copy: ranking: \"safest-deadliest\"" in s
    assert "copy: a personal dose calculator (an input asking for weight, age or a dose)" in s
    claims = [f for c in data["classes"].values() for f in c["cases"] if f["path"] == "/copy" and "claim word" in f["shape"]]
    assert any("most famous" in f["detail"] for f in claims)
    # a linked product name and a quoted title carry claim words; neither is a claim
    assert not any("First Response" in f["detail"] or "only guide" in f["detail"] for f in claims)
    # the clean page quotes "The most famous molecule" in a q element: not a claim
    assert not any("claim" in x for x in _shapes(data, "/clean"))


@needs_browser
def test_9_basics_and_links(walked):
    s = _shapes(walked[0], "/basics")
    assert "basics: not exactly one H1" in s
    assert "basics: an image with no alt text" in s
    assert "basics: a link with no text" in s
    assert "basics: a link to an address that answers 404" in s


@needs_browser
def test_10_dates(walked):
    s = _shapes(walked[0], "/dates")
    assert "dates: a relative date baked into the server's HTML" in s
    assert "dates: a data date that differs from the home page's" in s
    assert not {x for x in _shapes(walked[0], "/") if x.startswith("dates")}


# ── the event and analytics block, against a server that counts every hit ────────────────────────────────────────────
@needs_browser
def test_no_event_and_no_analytics_request_reaches_the_server(walked):
    data, handler, _ = walked
    hits = handler.hits
    for key in [("POST", "/api/e"), ("GET", "/api/e"), ("GET", "/_vercel/insights/script.js"),
                ("GET", "/0123456789abcdef/script.js"), ("POST", "/0123456789abcdef/view"), ("POST", "/anything")]:
        assert hits[key] == 0, key
    assert not [k for k in hits if k[0] == "POST"]                   # nothing at all was posted
    b = data["blocked"]
    assert b["sent"] == 0
    assert b["answered"] >= 2 * 5                                     # block.html's five, at both widths
    reasons = set(b["by_reason"])
    assert {"event beacon (/api/e)", "Vercel analytics", "Vercel analytics (the site's first-party analytics path)",
            "a POST request"} <= reasons
    assert b["events"].get("share", 0) >= 1 and b["events"].get("pageview", 0) >= 2
    assert "events and analytics sent: 0" in data["verdict"]
    # the pages themselves were read: the block is not a blanket refusal
    assert hits[("GET", "/block")] >= 2


def test_blocked_reason_rules():
    s = "https://moleculefinder.com"
    assert walk.blocked_reason("POST", "ping", s + "/api/e", s) == "event beacon (/api/e)"
    assert walk.blocked_reason("GET", "script", s + "/_vercel/insights/script.js", s) == "Vercel analytics"
    assert walk.blocked_reason("GET", "script", s + "/d17b6903a403b2a1/script.js", s).startswith("Vercel analytics")
    assert walk.blocked_reason("GET", "ping", s + "/x", s) == "a beacon"
    assert walk.blocked_reason("POST", "fetch", s + "/x", s) == "a POST request"
    for ok in ("/m/caffeine", "/_next/static/chunks/a.js", "/search-index.json", "/embed/caffeine.json"):
        assert walk.blocked_reason("GET", "script", s + ok, s) is None, ok
    assert walk.blocked_reason("GET", "fetch", "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/2519/record/SDF", s) is None


def test_event_name():
    assert walk.event_name('{"name": "share", "meta": {}}') == "share"
    assert walk.event_name("not json") is None and walk.event_name(None) is None


# ── a browser that stops answering (PASTED-4, 2026-12-22) ──────────────────────────────────────────────────────────
@needs_browser
def test_a_stalled_browser_is_replaced_and_costs_one_page_at_most(server, tmp_path):
    """2026-12-22 20:10: the 1280 px browser never answered on one page; the walk waited 30 minutes, lost every page after
    it and turned main red. The stuck fixture's script never yields, so the probe (which has no timeout) never returns."""
    site, handler = server
    results, state, before = [], {}, handler.hits.copy()
    walk.walk_width(1280, ["/clean", "/stuck-once", "/stuck", "/block"], site, walk.find_browser(), None, DAY, results,
                    threading.Lock(), state, actions={}, expect={}, page_limit_s=4)
    why = {r["path"]: r.get("why") for r in results}
    assert [r["path"] for r in results] == ["/clean", "/stuck-once", "/stuck", "/block"]          # each page once
    assert why["/clean"] is None and why["/stuck-once"] is None and why["/block"] is None
    assert why["/stuck"] == "not read: the browser stopped answering on this page twice (4 s each)"
    assert state[1280]["stalled"] == ["/stuck-once", "/stuck", "/stuck"]
    assert state[1280]["blocked"] and not state[1280]["leaked"]                                     # still the same router
    assert not [k for k in handler.hits - before if k[0] == "POST"]


@needs_browser
def test_a_stall_is_said_in_the_report(server, tmp_path, monkeypatch):
    site, handler = server
    monkeypatch.setattr(walk, "WIDTHS", (1280,))
    monkeypatch.setattr(walk.walk_width, "__defaults__", (*walk.walk_width.__defaults__[:-1], 4))
    handler.hits.pop(("GET", "/stuck-once"), None)
    data = walk.run(out=tmp_path / "out", snap=_snapshot(tmp_path), day=DAY, site=site, larger=False,
                    sitemap_xml="<urlset/>", pinned={"/stuck-once": "fixture"}, sample_size=0, actions={}, expect={})
    assert data["not_read"] == [] and data["walked"] == {"1280": 1} and data["pixels"] is True
    assert data["notes"] == ["the browser at 1280 px stopped answering on /stuck-once and was replaced; the page was read again"]


@needs_browser
def test_the_driver_that_would_be_killed_is_found(server):
    wk = walk.Walker(1280, server[0], walk.find_browser())
    try:
        assert isinstance(wk.driver_pid, int) and wk.driver_pid != os.getpid()
    finally:
        wk.close()


# ── screenshots ──────────────────────────────────────────────────────────────────────────────────────────────────────
@needs_browser
def test_screenshots_and_strip_labels(walked):
    data, _, tmp = walked
    folder = tmp / "out" / "walk-shots" / DAY.isoformat()
    names = {p.name for p in folder.glob("*.jpg")}
    for page in PAGES:
        for w in walk.WIDTHS:
            assert f"{walk.shot_name(page)}__{w}px__full.jpg" in names
            assert f"{walk.shot_name(page)}__{w}px__strip-01-of-01.jpg" in names or \
                any(n.startswith(f"{walk.shot_name(page)}__{w}px__strip-01-of-") for n in names)
    # a visual finding names the strip it is on
    over = next(f for c in data["classes"].values() for f in c["cases"] if f["path"] == "/overflow" and f["check"] == "overflow")
    assert over["strip"] and over["strip"].startswith("overflow__")


@needs_browser
def test_the_page_text_is_saved_beside_the_strips_at_1280(walked):
    """Review 7 (the chemistry read) takes a page's words from the walk: each page walked at 1280 px leaves its text."""
    _, _, tmp = walked
    folder = tmp / "out" / "walk-shots" / DAY.isoformat()
    for page in PAGES:
        if page == walk.EMBED_HOST:
            continue
        f = folder / walk.text_name(page)
        assert f.exists(), page
        d = json.loads(f.read_text())
        assert d["address"] == page and d["width"] == 1280 and isinstance(d["visible"], list)
    assert not list(folder.glob("*__375px__text.json"))


def test_page_text_visible_and_notes():
    probe = {"blocks": [{"text": "Site name", "chrome": True, "inMain": False},
                        {"tag": "h1", "heading": True, "text": "Caffeine", "chrome": False, "inMain": True},
                        {"tag": "p", "heading": False, "text": "A  bitter\nmolecule.", "chrome": False, "inMain": True}]}
    served = ("<html><body><header>Site name</header><main><h1>Caffeine</h1><p>A bitter molecule.</p>"
              "<details><summary>Sources and notes</summary><p>LD50 from PubChem.</p></details></main></body></html>")
    t = walk.page_text(probe, served)
    assert [b["text"] for b in t["visible"]] == ["Caffeine", "A bitter molecule."]
    assert t["visible"][0]["heading"] is True
    assert "LD50 from PubChem." in t["notes"] and "Caffeine" not in t["notes"]
    assert walk.page_text(probe, "")["notes"] == []


def test_strip_names_and_the_burned_label():
    from PIL import Image
    assert walk.strip_name("/m/caffeine", 375, 2, 5) == "m_caffeine__375px__strip-02-of-05.jpg"
    assert walk.strip_name("/", 1280, 1, 1) == "home__1280px__strip-01-of-01.jpg"
    img = Image.new("RGB", (1280, 100), (255, 255, 255))
    out = walk.label_strip(img, "moleculefinder.com/m/caffeine", 1280, 2, 5, DAY)
    assert out.size == (1280, 100 + walk.LABEL_H)                    # one line at a laptop's width
    phone = walk.label_strip(Image.new("RGB", (375, 100), (255, 255, 255)),
                             "moleculefinder.com/m/aluminum-zirconium-tetrachlorohydrex-gly", 375, 1, 2, DAY)
    assert phone.size == (375, 100 + walk.LABEL_H + walk.LABEL_LINE)  # two lines at a phone's: nothing cut off
    img = Image.new("RGB", (375, 100), (255, 255, 255))
    out = walk.label_strip(img, "moleculefinder.com/m/caffeine", 375, 2, 5, DAY)
    h = out.height - 100
    assert h in (walk.LABEL_H, walk.LABEL_H + walk.LABEL_LINE)
    bar = out.crop((0, 0, 375, h))
    colours = Counter(zip(*[iter(bar.tobytes())] * 3))
    assert colours.most_common(1)[0][0] == (233, 162, 59)             # the amber bar
    assert len(colours) > 2                                            # with the label's text burned into it
    assert out.getpixel((10, h + 10)) == (255, 255, 255)               # the page below, untouched


def test_old_shots_are_cleared_after_eight_days(tmp_path):
    shots = tmp_path / "walk-shots"
    for d in ("2026-11-19", "2026-11-20", "2026-11-21", "2026-11-28", "notes"):
        (shots / d).mkdir(parents=True)
    gone = walk.clear_old_shots(shots, DAY)
    assert gone == ["2026-11-19", "2026-11-20"]
    assert sorted(p.name for p in shots.iterdir()) == ["2026-11-21", "2026-11-28", "notes"]


# ── the pages chosen ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_the_date_seed():
    paths = ["/"] + [f"/m/x{i}" for i in range(300)] + [f"/vs/a{i}-vs-b{i}" for i in range(60)] + \
            [f"/in/h{i}" for i in range(40)] + ["/explore", "/roam", "/sitemap.xml", "/search-index.json"]
    a = walk.sample_paths(paths, {"/"}, DAY, 60)
    assert a == walk.sample_paths(paths, {"/"}, DAY, 60)              # the same all day
    assert a != walk.sample_paths(paths, {"/"}, DAY + dt.timedelta(days=1), 60)   # others tomorrow
    assert len(a) == 60 and "/" not in a
    assert not any(p.endswith((".xml", ".json")) for p in a)          # machine files are not pages
    fams = Counter(walk.family_of(p) for p in a)
    assert fams["explore"] == 1 and fams["roam (index)"] == 1 and fams["vs"] >= 2 and fams["in"] >= 2


def test_the_pinned_set_has_reasons_and_every_family():
    assert all(len(r) > 20 for r in walk.PINNED.values())
    fams = {walk.family_of(p) for p in walk.PINNED if p.startswith("/")}
    for f in ("home", "m", "vs", "whats-in", "whats-in (index)", "best", "best (index)", "in", "explore", "roam",
              "roam (index)", "classroom", "embed", "about (index)", "about", "findings", "findings (index)",
              "molecule-of-the-week", "tools", "legal"):
        assert f in fams, f
    assert walk.EMBED_HOST in walk.PINNED and walk.NOT_FOUND in walk.PINNED
    assert set(walk.ACTIONS) <= set(walk.PINNED)


def test_the_tuesday_rule():
    tz = dt.timezone(dt.timedelta(hours=-5))
    assert walk.is_larger_read(dt.datetime(2026, 12, 1, 9, 0, tzinfo=tz))           # Tuesday 09:00
    assert not walk.is_larger_read(dt.datetime(2026, 12, 1, 7, 5, tzinfo=tz))       # Tuesday 07:05: the daily read
    assert not walk.is_larger_read(dt.datetime(2026, 12, 2, 9, 0, tzinfo=tz))       # Wednesday


# ── no browser: the text checks still run, and the verdict says pixels were not checked ──────────────────────────────
def test_pixels_not_checked_without_a_browser(server, tmp_path):
    site, _ = server
    data = walk.run(out=tmp_path / "out", snap=_snapshot(tmp_path), day=DAY, site=site, larger=False,
                    sitemap_xml="<urlset/>", pinned={p: "fixture" for p in ("/", "/clean", "/leftovers", "/copy", "/basics", "/dates")},
                    sample_size=0, browser=None, expect={})
    assert data["pixels"] is False
    assert "PIXELS WERE NOT CHECKED" in data["verdict"]
    assert data["walked"] == {"text only": 6}
    assert "leftover: the word \"undefined\"" in _shapes(data, "/leftovers")
    assert "copy: an em or en dash" in _shapes(data, "/copy")
    assert "basics: not exactly one H1" in _shapes(data, "/basics")
    assert "dates: a relative date baked into the server's HTML" in _shapes(data, "/dates")
    assert _shapes(data, "/clean") == set()
    assert not any(c["check"] in walk.VISUAL for c in data["classes"].values())
    md = (tmp_path / "out" / f"walk-{DAY.isoformat()}.md").read_text()
    assert md.splitlines()[0] == data["verdict"]


def test_a_browser_that_will_not_start_is_said(server, tmp_path):
    pytest.importorskip("playwright")
    site, _ = server
    data = walk.run(out=tmp_path / "out", snap=_snapshot(tmp_path), day=DAY, site=site, larger=False,
                    sitemap_xml="<urlset/>", pinned={"/clean": "fixture"}, sample_size=0,
                    browser=str(tmp_path / "no-such-browser"), expect={})
    assert data["pixels"] is False
    assert "PIXELS WERE NOT CHECKED" in data["verdict"] and "would not start" in data["verdict"]


def test_the_report_and_the_heartbeat(server, tmp_path):
    site, _ = server
    out = tmp_path / "out"
    rc = walk.main(["--out", str(out), "--snapshot", str(_snapshot(tmp_path)), "--date", DAY.isoformat(),
                    "--site", site, "--no-browser", "--sample-size", "0"])
    assert rc == 0
    hb = json.loads((out / "walk-last-run.json").read_text())
    assert hb["state"] == "ran" and hb["exit"] == 0 and hb["verdict"].startswith("VERDICT:")
    assert (out / f"walk-{DAY.isoformat()}.json").exists()


def test_queue_on_the_second_run(tmp_path):
    classes = {"Cut-off text / a word broken across two lines": {"check": "cutoff", "count": 2, "pages": ["/m/a"]}}
    assert walk.queue(tmp_path, classes, None, DAY) == []
    prev = {"classes": classes}
    assert walk.queue(tmp_path, classes, prev, DAY) == list(classes)
    assert walk.queue(tmp_path, classes, prev, DAY) == []             # once
    assert "walk: **Cut-off text / a word broken across two lines**" in (tmp_path / "QUEUE.md").read_text()


def test_the_rules_file():
    rules = walk.load_rules()
    assert {v["rule"] for v in rules["phrases"].values()} <= {"advice", "dosing", "safety verdict", "ranking", "calculator"}
    assert all(v.get("why") for v in rules["phrases"].values())
    for e in rules["excused"]:                                           # an excuse names its page, words and ruling
        assert e.get("page") and e.get("text") and e.get("phrase") and e.get("ruled") and e.get("why")
    hit = lambda pid, t: bool(rules["phrases"][pid]["rx"].search(t))
    assert hit("do-not-take", "Do not take with alcohol.") and not hit("do-not-take", "We do not use tracking cookies.")
    assert hit("ask-your-doctor", "Ask your doctor whether it suits you.")
    assert hit("recommended-dose", "the recommended dose is two tablets")
    assert hit("safe-to", "It is safe to take with food.")


# ── corrections after the first real runs (2026-11-28) ─────────────────────────────────────────────────────────────
def _read(path: str, **probe) -> dict:
    base = {"vw": 375, "scrollWidth": 375, "overflow": [], "drawings": [], "panel": None, "model": None, "blocks": [],
            "h1": ["A page"], "emptyHeadings": [], "imgsNoAlt": [], "svgNoName": [], "emptyLinks": [], "emptyCells": [],
            "listCounts": [], "brokenWords": [], "ellipsis": [], "inputs": [], "mainText": 0}
    return {"path": path, "width": 375, "probe": {**base, **probe}, "served": None}


def test_a_comparison_of_a_molecule_over_120_heavy_atoms_has_no_drawings_by_ruling(tmp_path):
    snap = _snapshot(tmp_path)
    for slug, f in (("big", "C187H291N45O59"), ("small", "C4H11N5")):
        (snap / "molecules" / f"{slug}.json").write_text(json.dumps({"slug": slug, "title": slug.title(),
                                                                       "structure_svg": "<svg/>", "molecular_formula": f}))
    truth, rules = walk.Truth(snap), walk.load_rules()
    assert walk.heavy_atoms("C187H291N45O59") == 291 and walk.heavy_atoms(None) == 0
    rv = walk.Review()
    walk.check_page(rv, _read("/vs/big-vs-small"), truth, rules, [], set(), set(), True)
    assert not [f for f in rv.findings if f["check"] == "drawing"]          # Garrett's 2026-11-14 ruling: none drawn
    rv = walk.Review()
    walk.check_page(rv, _read("/vs/small-vs-drawn"), truth, rules, [], set(), set(), True)
    assert [f["shape"] for f in rv.findings if f["check"] == "drawing"] == ["a comparison shows fewer drawings than it has"]


def test_claims_split_where_two_elements_meet_and_names_match_in_any_case(tmp_path):
    snap = _snapshot(tmp_path)
    (snap / "molecules" / "kit.json").write_text(json.dumps({"slug": "kit", "title": "Kit",
                                                              "categories": [{"slug": "first-aid-kit", "name": "First aid kit"}]}))
    truth, rules = walk.Truth(snap), walk.load_rules()
    blocks = [{"sel": "h1", "text": "In first aid kit", "free": "In first aid kit"},
              {"sel": "p", "text": "Found in soda.Saccharin was the first artificial sweetener.",
               "free": "Found in soda.Saccharin was the first artificial sweetener."}]
    line = walk.skel("Saccharin was the first artificial sweetener, discovered by accident in 1879.")
    rv = walk.Review()
    walk.check_copy(rv, "/m/kit", 375, blocks, truth, rules, [line], set())
    assert rv.findings == []                    # a list's name in lower case; a covered line after a joined sentence


# ── trust 6B (2026-11-28): one claim file, the legal class, ruled doubles, declared breaks ───────────────────────────
def _claims_snap(tmp_path) -> Path:
    snap = _snapshot(tmp_path)
    (snap / walk.CLAIMS_FILE).write_text(json.dumps({
        "lines": [{"kind": "answer", "key": "a/b", "text": "Hydrogen peroxide breaks down into only water and oxygen."}],
        "site": [{"key": "only-on", "text": "Only on {product}'s label", "pages": ["/whats-in/*"], "words": ["only"],
                  "basis": "computed", "ruled": "2026-11-28", "why": "computed"}],
        "classes": {"legal": {"pages": ["/legal/*"], "ruled": "2026-11-28", "why": "legal text"}}}))
    return snap


def _copy(snap, path, text):
    truth, rules = walk.Truth(snap), walk.load_rules(snap=snap)
    rv = walk.Review()
    walk.check_copy(rv, path, 375, [{"sel": "p", "text": text, "free": text}], truth, rules,
                    walk.allowed_claim_lines(snap), set())
    return [f["shape"] for f in rv.findings]


def test_the_walk_reads_the_same_claim_file_as_the_site(tmp_path):
    snap = _claims_snap(tmp_path)
    assert walk.allowed_claim_lines(snap) == [walk.skel("Hydrogen peroxide breaks down into only water and oxygen.")]
    # a site entry, on its own pages only, a name filling its slot
    assert _copy(snap, "/whats-in/advil-vs-aleve", "Only on Advil's label") == []
    assert _copy(snap, "/m/caffeine", "Only on Advil's label") != []
    # a curated line run together with a card's title (no full stop between): the letters around the word decide
    assert _copy(snap, "/vs", "Hydrogen peroxide vs Sodium hypochlorite Hydrogen peroxide breaks down into only water") == []
    assert _copy(snap, "/vs", "The only molecule anyone needs") != []


def test_the_legal_pages_are_excused_as_a_class_but_the_dash_rule_holds(tmp_path):
    snap = _claims_snap(tmp_path)
    assert _copy(snap, "/legal/terms", "It is provided for informational purposes only; do not use it to break the law.") == []
    assert _copy(snap, "/legal/terms", "Terms — the short form.") == ["an em or en dash"]
    assert _copy(snap, "/about", "We only do this.") != []


def test_a_ruled_double_and_any_other(tmp_path):
    snap = _snapshot(tmp_path)
    truth, rules = walk.Truth(snap), walk.load_rules(snap=snap)
    assert set(rules["doubles"]) == {"vinegar vinegar", "agar agar"}
    assert all(d["ruled"] and d["why"] for d in rules["doubles"].values())
    rv = walk.Review()
    text = "The sour molecule that makes vinegar vinegar. Agar, or agar agar, sets. Explore the The smell after rain world."
    walk.check_page(rv, _read("/m/x", blocks=[{"sel": "p", "text": text, "free": text}]), truth, rules, [], set(), set(), True)
    doubles = [f["detail"] for f in rv.findings if f["shape"] == "a doubled word"]
    assert len(doubles) == 1 and "the The smell" in doubles[0]


def test_a_soft_hyphen_break_counts_only_where_declared():
    breaks = {"ethylenediaminetetraacetic": [8, 15, 20]}
    assert walk.soft_break_declared("Ethylenediaminetetraacetic", [8, 20], breaks)
    assert walk.soft_break_declared("(Ethylenediaminetetraacetic", [9], breaks)       # punctuation before the word
    assert not walk.soft_break_declared("Ethylenediaminetetraacetic", [10], breaks)
    assert not walk.soft_break_declared("Perfluorooctanoic", [9], breaks)              # nothing declared for it


def test_the_probe_leaves_out_what_the_page_marks_as_a_label_quote():
    cf = walk.claim_file()
    marker = (cf.get("classes") or {}).get("label_quote", {}).get("marker")
    if marker:                                    # the snapshot carries it once exported (trust 6B)
        name, value = marker.split("=")
        assert f"[{name}='{value.strip(chr(34))}']" in walk.PROBE


# ── TRUST-11A (2026-12-06): the Tuesday read overran because every page waited for Next.js's link prefetches ────────────
class _Req:
    def __init__(self, headers, method="GET", rtype="fetch", url="https://moleculefinder.com/m/caffeine?_rsc=x"):
        self.headers, self.method, self.resource_type, self.url, self.post_data = headers, method, rtype, url, None


class _Route:
    def __init__(self, req):
        self.request, self.fulfilled, self.continued = req, None, False

    def fulfill(self, **kw):
        self.fulfilled = kw

    def continue_(self):
        self.continued = True


def test_a_link_prefetch_is_answered_in_the_browser_and_never_sent():
    b = walk.Blocker("https://moleculefinder.com")
    r = _Route(_Req({"next-router-prefetch": "1", "rsc": "1"}))
    b(r)
    assert r.fulfilled == {"status": 204, "body": ""} and not r.continued
    assert b.prefetches == 1 and not b.blocked          # counted on its own, never mixed with events and analytics


def test_a_page_the_reader_opens_still_goes_to_the_server():
    b = walk.Blocker("https://moleculefinder.com")
    nav = _Route(_Req({"rsc": "1"}))                     # a click's RSC fetch: no prefetch header
    doc = _Route(_Req({}, rtype="document", url="https://moleculefinder.com/m/caffeine"))
    b(nav)
    b(doc)
    assert nav.continued and doc.continued and b.prefetches == 0


def test_the_saved_page_text_says_when_it_was_read(tmp_path):
    name = walk.save_text(tmp_path, "/m/caffeine", 1280, dt.date(2026, 12, 6), {"blocks": []}, "")
    d = json.loads((tmp_path / name).read_text())
    assert dt.datetime.fromisoformat(d["read_at"]).tzinfo is not None   # the chemistry read keeps only reads after the deploy
