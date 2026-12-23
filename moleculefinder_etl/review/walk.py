"""The reader walk: trust review 6 (`mfetl review walk`; brief ../TRUST-6-READER-WALK-PROMPT.md, 2026-11-28).

The other reviews read facts and data. None of them opens a page the way a reader does: on a phone, in a browser, with
scripts running. A page can be right in every fact and still be broken to the person looking at it: a table wider than
the screen, a drawing that does not paint, a search box that finds nothing, an unreplaced placeholder, a name cut off
mid-word (magnesium glycinate's "Magnesium diglyci." was live until 2026-11-27 and a person found it). And the copy
rules are tested at build time on source text, not on what the browser finally shows. This review opens LIVE pages
(https://moleculefinder.com) in a headless browser at 375 px (a phone) and 1280 px (a laptop) and looks.

READ-ONLY, AND IT ADDS NOTHING TO GARRETT'S NUMBERS. Every request the browser makes passes through the walk's router
(Playwright ``context.route("**/*")``). A request to the site's event beacon ``/api/e`` (the pageview every page sends,
a share, a part chosen), to Vercel's analytics (``/_vercel/...`` and the randomised first-party path its script is served
from, ``/<16 hex>/...``, which is where moleculefinder.com's Vercel Analytics script lives today), any beacon ("ping")
and any request that is not a GET or HEAD is ANSWERED INSIDE THE BROWSER (an empty 204, or an empty script) and never
continued: it never leaves the Mac. Each such request is recorded (the event's name from its payload, so the share
check can see the share event the page built); the report counts them and counts the requests to those addresses that
were continued, which must be 0 (``BLOCK`` and ``blocked_reason``; tests/test_review_walk.py proves it against a local
server that counts every hit). Service workers are blocked. No database key, no PubChem request of its own (a 3D model
the page itself loads from PubChem and jsdelivr, as a reader's browser would, is the page's), nothing written but its
report (``<out>/walk-<date>.md`` and ``.json``), the heartbeat ``<out>/walk-last-run.json``, lines in
``<out>/QUEUE.md`` and the screenshots (``<out>/walk-shots/<date>/``, kept ``SHOTS_KEEP_DAYS`` days: each run deletes
the date folders older than that, and nothing else). It never blocks, stops or changes the weekly refresh, the news job
or a deploy. Exit 0 when it ran, whatever it found.

THE BROWSER. Brave, already on this Mac (``BROWSERS``: the first that exists), driven by Playwright for Python (pinned
in uv.lock, the optional extra ``walk``; Playwright's own browser download is not used). Two browsers, one per width,
side by side; one page at a time each, a fresh tab per page. A 375 px read is a phone (mobile viewport, touch); 1280 px
a laptop. If no browser can run (Playwright missing, no browser, a launch that fails), the review still reads the served
HTML of every page and runs the text checks on it, and the verdict says in plain words that PIXELS WERE NOT CHECKED.

WHICH PAGES. A pinned set (``PINNED``: one or more of every page family and every variant, each with its written reason,
listed in every report) plus ``SAMPLE_DAILY`` sitemap addresses spread across the families (two of each family that has
two, the rest by the family's size), drawn by a seed made from the date (``moleculefinder-walk-<date>``: the same all
day, others tomorrow). **On Tuesdays, from 08:30 Eastern, the larger read** (the Mac job's 09:00 start): the pinned set
plus ``SAMPLE_FULL`` addresses, sized to end politely inside an hour (measured; the report says what share of the
sitemap that is). The 07:05 start on a Tuesday is the daily read. A page it could not load is "not read", never fine.

THE CHECKS (the brief's numbering; each finding goes in a named CLASS, the check and the shape, at each width):
 1. overflow      the document's scroll width against the viewport, and every element reaching past the viewport that
                  no scrolling or clipping box holds (the innermost one, named by a selector a person can find).
 2. drawings      a page that should show a drawing (the record has one) shows an inline SVG with a real size, inside
                  its panel, not clipped (at 1280 px the molecule page turns to its 3D model by itself once it loads, so
                  the model in the drawing's place passes there; at 375 px the 2D drawing must show); a "No single
                  structure" page shows its panel and no drawing; a repeat-unit page shows its figure, and its linkage
                  layer where the unit has one; /vs pages show both sides' drawings; pinned pages: each part chip, when
                  pressed, lights its own part of the drawing.
 3. 3D model      pinned pages: where the record has a model the control is there, pressing it (375 px) loads the model
                  with no error and the 2D drawing shows until then; at 1280 px the model that starts by itself loads;
                  where the record has none, no control.
 4. machinery     no console error and no uncaught script error; no request for one of the site's own files (script,
                  style, image, font, data) answering 4xx or 5xx or failing; no page that is blank until scripts run
                  (the served HTML's main text against what the browser shows).
 5. works         pinned pages: typing a common name in the search box finds that molecule; the findings tables' filter
                  narrows the rows and the "Showing N of M" count, and the two agree; a comparison shows both sides;
                  the share control builds a share event (seen in the browser, answered before it is sent); the embed
                  script draws a card on a blank page.
 6. leftovers     "undefined", "NaN", "null", "[object Object]", an unreplaced token ("{ld50:", "${", "{{"), a doubled
                  word (but a ruled one: ``walk_rules.yaml`` ``doubles``), a space before a full stop, an empty heading, an empty table cell where the column promises a
                  value, a heading or "N more" that says it has N items over a list that shows another number.
 7. cut-off       a word broken across two lines (its pieces on two line boxes: the "diglyci." shape; a break after a
                  hyphen or slash is not one, nor one at a soft hyphen the snapshot's name_breaks.json declares; a break
                  at any other soft hyphen is its own finding, and a zero-width space excuses nothing: trust 6B), an
                  ellipsis the layout added
                  over text the reader cannot reach (text-overflow or a line clamp that cuts), a name shown with "..."
                  or "…" where the record's name is longer.
 8. copy rules    on the text the browser shows, every page: no em or en dash; no advice and no dosing (``walk_rules.yaml``
                  ``phrases``, each with the rule it breaks; an excuse only by an entry naming the page, the words and
                  the ruling); a claim word only where claims_allowed.yaml has an entry for the line; the completeness
                  rule; no safest or deadliest ranking; no personal dose calculator (an input asking for the reader's
                  weight, age or a dose). NAMES AND QUOTES ARE NOT CLAIMS: the probe marks every word inside a link to a
                  molecule or label page, a formula, ``q``, ``cite``, ``blockquote`` or ``code``, and the text between
                  quotation marks; and every name the snapshot carries that itself holds a claim word (a molecule's
                  title, preferred name, brands, Wikidata names; a label's product name and brand) is masked before
                  the words are matched, and so are words the page marks as a label's own (``[data-quote='label']``).
                  The allowed lines are the SAME file the web's built-page claim check reads, the snapshot's
                  claims_allowed.json (trust 6B): a claim word is covered when the words around it (its sentence,
                  letters only; or the 15 letters either side) are part of a curated line with an entry, or a `site:`
                  entry for that page matches it; the legal pages are excused as a class (their claim words and
                  advice phrases are the terms of use; the dash rule still holds). One that is not is
                  said to come from a record's description (Wikidata's, not under the build's claim check) or from the
                  site's own text.
                  AMERICAN SPELLING (brief PASTED-1 line 8, 2026-12-20): on the page's served HTML, read by
                  ``html_probe`` with the text a reader opens by hand (a part's sentence behind its chip), the text the
                  publish gate reads on a built page, every British form of the word list
                  tests/test_american_spelling.py reads (moleculefinder_etl/spelling.py, one list) is a finding,
                  class "a British spelling ("<word>")", once a page, with the keep rules of review/spelling.py (quoted
                  words, the "Also called" and "Also sold as" lines, the snapshot's names and brands, the registry's
                  source titles, a record's Wikidata description). The legal pages are NOT excused from it. The publish
                  gate runs the same check on every built page and HOLDS on one.
 9. basics        exactly one H1; every image has alt text (an svg with role img has a name); no link with empty text;
                  no link on a pinned page to an address answering 404 or 410 (each address asked once, HEAD).
10. dates         a relative phrase ("3 days ago", "yesterday") baked into the server's HTML; a "refreshed" date label
                  that differs from the home page's.

SCREENSHOTS. Every page walked, at both widths: a full-page screenshot (JPEG) and the page cut into strips
``STRIP_H`` px tall, each with a bar burned into its top naming the address, the width and the strip number, and the
same in its file name (``<page>__<width>px__strip-NN-of-MM.jpg``). A visual finding names its strip. A page taller than
``MAX_STRIPS`` strips is shot to that height and the report says so. These are what the weekly chemistry read (review 7)
and Cowork look at. At 1280 px the page's text is saved beside them (``<page>__1280px__text.json``: the visible text
inside <main>, and the notes lines the served HTML holds that a reader opens by hand), kept as long as the strips: the
chemistry read takes a page's words from there.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from ..transform import claims as claims_mod
from . import drawings as shared
from . import spelling as spelling_check
from .facts import Node, family_of, parse_html, sitemap_paths

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SNAP = ROOT / "data" / "snapshots"
DEFAULT_OUT = ROOT.parent / "trust-reports"
RULES = HERE / "walk_rules.yaml"
PROBE = (HERE / "walk_probe.js").read_text()
SITE = "https://moleculefinder.com"
NAME = "walk"
UA_TAG = "MoleculeFinder-trust-review/1 (reader walk; +https://moleculefinder.com/about)"
WIDTHS = (375, 1280)
VIEW_H = {375: 812, 1280: 900}
SAMPLE_DAILY = 60
SAMPLE_FULL = 1100                 # the Tuesday larger read: 2.3 s a page a width measured 2026-11-28, so about 45 min (HISTORY.md)
FULL_READ_WEEKDAY = 1              # Tuesday (Monday is 0), the day after the weekly refresh
FULL_READ_FROM = dt.time(8, 30)    # a Tuesday run started from 08:30 Eastern is the larger read (the 09:00 start)
DAILY_BUDGET_S = 25 * 60           # the 07:05 read must end before 07:35 (the 07:50 news slot): it takes about 6 min
LARGER_BUDGET_S = 50 * 60          # the Tuesday read, started 09:00, must end inside the hour: it stops starting pages here
SHOTS_KEEP_DAYS = 8
STRIP_H = 1200
LABEL_H = 34                       # the label bar, one line; LABEL_LINE more for each further line
LABEL_LINE = 20
MAX_STRIPS = 30
TEXT_WIDTH = 1280                  # the width whose page text is saved beside the strips (review 7 reads it)
CHUNK_H = 8000                     # a tall page is shot in pieces this tall (the browser's own limit is near 16,384)
NAV_TIMEOUT_MS = 45_000
ACTION_TIMEOUT_MS = 30_000         # Playwright's own limit on a screenshot, a click, a wait. It does NOT cover evaluate,
                                   # a response's text, a new page or a close: those wait for ever (PAGE_LIMIT_S does)
PAGE_LIMIT_S = 120                 # one page, everything on it: past this the browser is killed and replaced, and the page
                                   # read once more (PASTED-4, 2026-12-22). The slowest of 16,774 reads took 19 s
JOIN_GRACE_S = 5 * 60              # after the read's time is up, a width still busy this long is left (its pages "not read")
IDLE_TIMEOUT_MS = 8_000
SETTLE_MS = 500
MODEL_WAIT_MS = 20_000
LINK_WORKERS = 4
TIMEOUT = 30
SHOWN = 10
BROWSERS = ("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium")
NOT_FOUND = "/m/no-such-molecule-reader-walk"
EMBED_HOST = "embed.js on a blank page"

# The pinned set: one or more of every page family and every variant, each with its written reason.
PINNED: dict[str, str] = {
    "/": "Home: the molecule of the week's 3D model, the door cards, the search box (typed into), the data date.",
    "/m/caffeine": "A plain drawn molecule with a 3D model, three part chips (each pressed), the share control (pressed).",
    "/m/glucose": "A display structure: a sugar drawn as its ring, with its own 3D model (a second compound).",
    "/m/cyanocobalamin": "A metal drawn with its bonds (metal_bonds): a drawing and no 3D model, so no control.",
    "/m/silicon-dioxide": "A \"No single structure\" panel: the panel shows and no drawing does.",
    "/m/shellac": "The stand-in panel: no formula, no weight, no drawing, no model.",
    "/m/glycogen": "A repeat unit with two kinds of joint: the figure and its amber linkage layer.",
    "/m/acrylonitrile-butadiene-styrene": "A separate-units page (ABS): three units, no joint, no linkage layer.",
    "/m/ivermectin": "A true drawing with a structure note (a mixture of two components).",
    "/m/aluminum-zirconium-tetrachlorohydrex-gly": "The longest name in the catalog (40 characters): the title on a phone.",
    "/m/calcium-beta-hydroxy-beta-methylbutyrate": "The longest single word in a name (a salt title, the phone's mid-word break).",
    "/m/magnesium-glycinate": "Where \"Magnesium diglyci.\" was cut off until 2026-11-27.",
    "/vs/caffeine-vs-theobromine": "A comparison: both sides' drawings and figures.",
    "/vs/glucose-vs-glycogen": "A comparison with a repeat-unit side.",
    "/whats-in/advil": "A DailyMed label page (over the counter): its rows and its source line.",
    "/whats-in/coffee": "A door page: its photograph, its cards and its rows.",
    "/whats-in/medicine-cabinet": "A door page of groups (the medicine cabinet).",
    "/whats-in/xanax": "A label page repointed to its Viatris label (2026-11-28).",
    "/whats-in": "The labels index: the longest list of product names on one page.",
    "/best": "The boards index: every board's card, its title and its line.",
    "/best/biggest": "A weight board with very large numbers and long names.",
    "/in/alcohols": "A functional-group hub (a count in its heading over its list).",
    "/in/prescription-medicine": "The largest hub (a long list on a phone).",
    "/explore": "Every group with its count, the site's longest page of links.",
    "/roam": "The worlds index: each world's card and its molecule count.",
    "/roam/all": "Every molecule on one map: the most names on one page.",
    "/roam/morning-coffee": "A world page: its trail of molecules and their cards.",
    "/classroom": "Lessons, embed cards and the dataset's DOI.",
    "/embed": "The embed docs page and its server-drawn example card.",
    EMBED_HOST: "One embed card as a stranger's page shows it: embed.js and /embed/caffeine.json on a blank page.",
    "/about": "The about page: the network paragraph and how values are labelled.",
    "/about/methodology": "Sources, the data date, citations.",
    "/about/labeling": "The labeling page: each kind of value and its register.",
    "/findings": "The findings index: both findings' cards and headlines.",
    "/findings/dyes-in-medicines": "A finding with a chart and a 300-row table (its filter used).",
    "/findings/dyes-in-medicines/red-40": "A dye sub-page: its two lists and its count.",
    "/findings/dyes-in-medicines/none-listed": "The none-listed sub-page: the labels with no color.",
    "/findings/inactive-ingredients": "The second finding (its filter used).",
    "/findings/inactive-ingredients/lactose": "An ingredient sub-page: its forms and its labels.",
    "/molecule-of-the-week": "Every week's molecule, its formula and its week.",
    "/tools/scoville": "The one tool page (inputs: never a personal dose calculator).",
    "/legal/terms": "A legal page: long paragraphs of the site's own words.",
    NOT_FOUND: "The not-found page (it must answer 404, and read as a page).",
}
# What a pinned page is also made to do, and at which width.
ACTIONS: dict[str, dict[str, tuple[int, ...]]] = {
    "/": {"search": (1280, 375)},
    "/m/caffeine": {"share": (375,), "parts": (1280, 375), "model": (375, 1280)},
    "/m/glucose": {"model": (375, 1280)},
    "/m/cyanocobalamin": {"model": (375,)},
    "/m/silicon-dioxide": {"model": (375,)},
    "/findings/dyes-in-medicines": {"filter": (1280,)},
    "/findings/inactive-ingredients": {"filter": (1280,)},
    EMBED_HOST: {"embed": (1280,)},
}
SEARCH_FOR = ("caffeine", "/m/caffeine")
EXPECT_STATUS = {NOT_FOUND: 404}

CHECKS = {
    "overflow": (1, "Sideways overflow", ("Let the element wrap or scroll inside its own box (overflow-x: auto on its "
                                         "wrapper, min-width: 0 on a flex or grid child, overflow-wrap on a long word).")),
    "drawing": (2, "Drawings paint", ("Check the record's drawing reaches the page (lib/drawings.ts, the panel's size) "
                                    "and the part layer's CSS (globals.css .parts__stage[data-on]).")),
    "model": (3, "The 3D model", "Check components/StructureViewer.tsx and the record's has_3d against PubChem's conformer."),
    "machinery": (4, "The page's own machinery", ("Fix the script error or restore the missing file; a page blank "
                                                  "without scripts needs its text rendered on the server.")),
    "works": (5, "Things that work for a reader", ("Make the control do what it says (search index, filter, share, "
                                                   "embed); a test of the built page should hold it.")),
    "leftover": (6, "Leftovers in visible text", ("Fix the template that printed it (a missing field shows nothing, "
                                                  "never a word like undefined); a count comes from the list it counts.")),
    "cutoff": (7, "Cut-off text", ("Let the name wrap at a word boundary (no overflow-wrap: anywhere on titles; a "
                                  "soft hyphen or <wbr> in a long chemical word); never cut a name to fit.")),
    "copy": (8, "Copy rules on what the browser shows", ("Rewrite the line (house rules: no dash, no advice or dosing, "
                                                         "the claim and completeness rules, American spelling), or rule "
                                                         "an excuse in walk_rules.yaml with its reason; a British form "
                                                         "that is a name or a source's title goes on the keep rules of "
                                                         "moleculefinder_etl/spelling.py or review/spelling.py.")),
    "basics": (9, "A reader's basics", ("One H1 per page, alt text on every image, a name on every link, no link to a "
                                       "missing page.")),
    "dates": (10, "Dates and counts as shown", ("Print dates from meta.json at build time in words that do not age; "
                                               "every page the same date.")),
}
ORDER = {k: i for i, k in enumerate(CHECKS)}
VISUAL = {"overflow", "drawing", "model", "cutoff"}   # a finding of these names its screenshot strip

# ── which requests never leave the browser ──────────────────────────────────────────────────────────────────────────
_HEX_BASE = re.compile(r"^/[0-9a-f]{16}(?:/|$)")


def blocked_reason(method: str, resource_type: str, url: str, site: str = SITE) -> str | None:
    """Why the walk answers this request inside the browser instead of sending it (None: it is sent). The event beacon
    and Vercel's analytics, wherever they are served from; any beacon; anything that is not a GET or HEAD."""
    u = urllib.parse.urlsplit(url)
    if u.path.startswith("/api/e"):
        return "event beacon (/api/e)"
    if u.path.startswith("/_vercel/") or u.netloc.endswith("vercel-scripts.com") or u.netloc.endswith("vercel-insights.com"):
        return "Vercel analytics"
    if _HEX_BASE.match(u.path) and (u.netloc == urllib.parse.urlsplit(site).netloc or u.netloc.startswith(("127.0.0.1", "localhost"))):
        return "Vercel analytics (the site's first-party analytics path)"
    if resource_type == "ping":
        return "a beacon"
    if method.upper() not in ("GET", "HEAD"):
        return f"a {method.upper()} request"
    return None


def event_name(post_data: str | None) -> str | None:
    try:
        return (json.loads(post_data or "") or {}).get("name")
    except (ValueError, AttributeError):
        return None


# ── the pages ────────────────────────────────────────────────────────────────────────────────────────────────────────
def is_larger_read(now: dt.datetime) -> bool:
    return now.weekday() == FULL_READ_WEEKDAY and now.time() >= FULL_READ_FROM


def sample_paths(paths: list[str], pinned: set[str], day: dt.date, k: int) -> list[str]:
    """``k`` sitemap addresses outside the pinned set, spread across the families (two of each family that has two,
    the rest in proportion to its size), drawn by a seed made from the date (the facts review's rule, its own seed)."""
    seed = int(hashlib.sha256(f"moleculefinder-walk-{day.isoformat()}".encode()).hexdigest()[:16], 16)
    rng = random.Random(seed)
    pools: dict[str, list[str]] = defaultdict(list)
    for p in sorted(set(paths) - pinned):
        if not p.endswith((".json", ".xml", ".csv", ".txt")):
            pools[family_of(p)].append(p)
    fams = sorted(pools)
    take = {f: min(2, len(pools[f])) for f in fams}
    left = k - sum(take.values())
    total = sum(len(pools[f]) - take[f] for f in fams)
    if left > 0 and total:
        shares = {f: left * (len(pools[f]) - take[f]) / total for f in fams}
        extra = {f: int(shares[f]) for f in fams}
        for f in sorted(fams, key=lambda f: (-(shares[f] - extra[f]), f))[:left - sum(extra.values())]:
            extra[f] += 1
        for f in fams:
            take[f] = min(len(pools[f]), take[f] + extra[f])
    elif left < 0:                                 # fewer than two a family fit: the biggest families first
        keep = sorted(fams, key=lambda f: (-len(pools[f]), f))
        take = {f: 0 for f in fams}
        for f in keep[:k]:
            take[f] = 1
    out = []
    for f in fams:
        out += rng.sample(pools[f], take[f])
    return sorted(out)


def shot_name(path: str) -> str:
    s = "home" if path == "/" else path.strip("/").replace("/", "_")
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s)[:120]


# ── the snapshot: what each page should show, and the names that are not claims ─────────────────────────────────────
class Truth:
    def __init__(self, snap: Path):
        self.recs: dict[str, dict] = {}
        for f in sorted((snap / "molecules").glob("*.json")):
            r = json.loads(f.read_text())
            self.recs[r["slug"]] = r
        self.meta = json.loads((snap / "meta.json").read_text()) if (snap / "meta.json").exists() else {}
        prods = json.loads((snap / "products.json").read_text()) if (snap / "products.json").exists() else {}
        self.products = prods.get("products", prods) if isinstance(prods, dict) else {}
        names: set[str] = set()
        for r in self.recs.values():
            names |= {r.get("title") or "", r.get("preferred_name") or ""}
            names |= {str(b) for b in (r.get("brands") or [])}
            names |= {str(n.get("name") if isinstance(n, dict) else n) for n in (r.get("wikidata_names") or [])}
            names |= {str(c.get("name") or "") for c in (r.get("categories") or []) if isinstance(c, dict)}
        if isinstance(self.products, dict):
            for p in self.products.values():
                if isinstance(p, dict):
                    names |= {str(p.get("name") or ""), str(p.get("brand") or ""), str(p.get("title") or "")}
        # only a name that itself holds a claim word matters to the claim check; longest first, so it is masked whole
        self.claim_names = sorted({n for n in names if n and claims_mod.CLAIM_RE.search(n)}, key=lambda n: (-len(n), n))
        self.names = names
        # the descriptions, so a claim word found in one is said to come from it
        self.description_skels = {skel(t) for r in self.recs.values() for t in (r.get("description"), r.get("summary"))
                                  if isinstance(t, str) and t}
        # the spelling check's keep rules from the snapshot and the registry (brief PASTED-1 line 8, 2026-12-20)
        prod_list = self.products.values() if isinstance(self.products, dict) else self.products or []
        self.spelling = spelling_check.Keep.from_records(self.recs.values(), [p for p in prod_list if isinstance(p, dict)])

    def expect(self, path: str) -> str | None:
        """What a molecule page's top shows: "drawing", "repeat unit" or "panel"; None for other pages."""
        if not path.startswith("/m/"):
            return None
        r = self.recs.get(path[3:])
        if r is None:
            return None
        if r.get("structure_svg"):
            return "drawing"
        if r.get("structure_repeat_unit"):
            return "repeat unit"
        return "panel"


def skel(text: str) -> str:
    """Letters only, lower case: the shape of a sentence, whatever its spacing, quotes or figures."""
    return re.sub(r"[^a-z]", "", (text or "").lower())


CLAIMS_FILE = "claims_allowed.json"        # the ETL export writes it (transform/claims.export_allowed); the web reads it too
NAME_BREAKS_FILE = "name_breaks.json"      # the ETL export writes it (transform/name_breaks); the web renders it


def claim_file(snap: Path = SNAP) -> dict:
    """The claim rule's allowed lines, the site's own entries and the classes: the SAME file the web's built-page claim
    check reads (snapshots/claims_allowed.json, trust 6B), so the site and its checker cannot disagree. A snapshot
    written before 6B has none: then the curated lines come from the corpus and there are no site entries."""
    f = snap / CLAIMS_FILE
    if f.exists():
        return json.loads(f.read_text())
    allowed = claims_mod.load_allowed()
    lines = [{"kind": k, "key": key, "text": claims_mod.rendered(t)} for k, key, t in claims_mod.corpus()
             if (k, key) in allowed and claims_mod.words_in(t)]
    return {"lines": lines, "site": [], "classes": {}}


def allowed_claim_lines(snap: Path = SNAP) -> list[str]:
    """The skeleton of every curated line that carries a claim word and has an entry in claims_allowed.yaml."""
    return [skel(x["text"]) for x in claim_file(snap)["lines"]]


def flat(text: str) -> str:
    """Lower case words separated by single spaces: the shape a `site:` entry is matched in (web lib/claim-check.ts)."""
    t = re.sub(r"[’']", " ", (text or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]+", " ", t)).strip()


def site_entries(cf: dict) -> list[dict]:
    """Each `site:` entry with its pattern: the text's words, a {name} standing for one or more words."""
    out = []
    for e in cf.get("site") or []:
        parts = [re.escape(flat(p)) for p in re.split(r"\{[a-z_]+\}", e["text"])]
        out.append({**e, "rx": re.compile(r"(?:^| )" + r"(?: ?[a-z ]+? ?)".join(parts) + r"(?: |$)"),
                    "skel": skel(re.sub(r"\{[a-z_]+\}", " ", e["text"]))})
    return out


def page_matches(path: str, patterns) -> bool:
    return any(path.startswith(p[:-1]) if p.endswith("*") else path == p for p in patterns or [])


def load_rules(path: Path = RULES, snap: Path = SNAP) -> dict:
    d = yaml.safe_load(path.read_text()) or {}
    phrases = {k: {**v, "rx": re.compile(v["re"], re.IGNORECASE)} for k, v in (d.get("phrases") or {}).items()}
    cf = claim_file(snap)
    breaks = snap / NAME_BREAKS_FILE
    return {"phrases": phrases, "excused": d.get("excused") or [],
            "doubles": {flat(x["words"]): x for x in d.get("doubles") or []},
            "site": site_entries(cf), "classes": cf.get("classes") or {},
            "name_breaks": (json.loads(breaks.read_text()).get("words") or {}) if breaks.exists() else {}}


# ── the browser ──────────────────────────────────────────────────────────────────────────────────────────────────────
def find_browser() -> str | None:
    return next((b for b in BROWSERS if Path(b).exists()), None)


class Blocker:
    """The router every request of a browser context passes through. It answers the blocked ones in the browser and
    records them; it continues everything else and counts any continued request a blocked address would have matched
    (``leaked``: must stay 0)."""

    def __init__(self, site: str):
        self.site = site
        self.lock = threading.Lock()
        self.blocked: list[dict] = []
        self.leaked: list[str] = []
        self.page = None                       # the address being read, for the record
        self.cache: dict[str, tuple] = {}      # immutable files, fetched once a run (routing turns the HTTP cache off)
        self.cache_hits = 0
        self.prefetches = 0                    # link prefetches answered in the browser (``is_prefetch``)

    def __call__(self, route) -> None:
        req = route.request
        if is_prefetch(req):
            # Next.js prefetches every link in view once a page has loaded (16 to 121 requests a page, measured
            # 2026-12-06): nothing the walk checks reads them, and waiting for them to end made "network idle" half of
            # every page's time and up to its 8-second cap on 2026-12-01 (TRUST-11A). Answered empty in the browser,
            # as a reader's browser that had them cached would; a click (no prefetch header) still goes to the server.
            with self.lock:
                self.prefetches += 1
            route.fulfill(status=204, body="")
            return
        why = blocked_reason(req.method, req.resource_type, req.url, self.site)
        if why is None:
            if req.method == "GET" and req.resource_type in CACHED_TYPES and IMMUTABLE.search(req.url):
                self._cached(route, req.url)
            else:
                route.continue_()
            return
        rec = {"page": self.page, "url": req.url[:200], "method": req.method, "type": req.resource_type, "why": why}
        if req.url.split("?")[0].endswith("/api/e") or "/api/e" in urllib.parse.urlsplit(req.url).path:
            rec["event"] = event_name(req.post_data)
        with self.lock:
            self.blocked.append(rec)
        if req.resource_type == "script":
            route.fulfill(status=200, body="", content_type="application/javascript")
        else:
            route.fulfill(status=204, body="")


    def _cached(self, route, url: str) -> None:
        """A versioned file (Next's hashed /_next/static, a pinned jsdelivr package, an image or a font) is asked
        for once a run and answered from memory after that, as a reader's browser cache would: a page that asks
        for it again is shown the same bytes, and the server is not asked again."""
        hit = self.cache.get(url)
        if hit is not None:
            self.cache_hits += 1
            route.fulfill(status=hit[0], headers=hit[1], body=hit[2])
            return
        try:
            resp = route.fetch()
            body = resp.body()
        except Exception:                          # noqa: BLE001 (the browser asks for it itself, and sees the error)
            route.continue_()
            return
        headers = {k: v for k, v in resp.headers.items() if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")}
        if resp.status == 200:
            self.cache[url] = (resp.status, headers, body)
        route.fulfill(status=resp.status, headers=headers, body=body)


IMMUTABLE = re.compile(r"^https://cdn\.jsdelivr\.net/npm/[^/]+@\d|/_next/static/|\.(?:avif|webp|png|jpe?g|gif|svg|woff2?|ico)(?:\?|$)")
CACHED_TYPES = ("script", "stylesheet", "image", "font")


def is_prefetch(req) -> bool:
    """A Next.js router prefetch (the ``Next-Router-Prefetch: 1`` header on an RSC fetch), never a page the reader opened."""
    try:
        return (req.headers or {}).get("next-router-prefetch") == "1"
    except Exception:                              # noqa: BLE001
        return False


def driver_pid(pw) -> int | None:
    """The process id of the Playwright driver this thread started (Playwright does not publish it; a test holds that
    it is found, so an upgrade that moves it fails the suite and not a morning's walk)."""
    try:
        return int(pw._impl_obj._connection._transport._proc.pid)
    except Exception:                              # noqa: BLE001
        return None


class Walker:
    """One browser at one width (its own thread: Playwright's sync API is one instance per thread)."""

    def __init__(self, width: int, site: str, executable: str | None = None, shots: Path | None = None,
                 day: dt.date | None = None, blocker: Blocker | None = None, limit_s: float = PAGE_LIMIT_S):
        from playwright.sync_api import sync_playwright  # the optional extra `walk`
        self.width, self.site, self.shots, self.day = width, site, shots, day or dt.date.today()
        self.killed = False
        self._pw = sync_playwright().start()
        self.driver_pid = driver_pid(self._pw)
        with self.limit(limit_s):
            self._open(executable, blocker)

    def _open(self, executable: str | None, blocker: Blocker | None) -> None:
        width, site = self.width, self.site
        try:
            self.browser = self._pw.chromium.launch(executable_path=executable, headless=True,
                                                    args=["--disable-features=Translate", "--no-first-run",
                                                          "--no-default-browser-check", "--mute-audio"])
        except Exception:
            self._pw.stop()
            raise
        self.version = self.browser.version
        mobile = width < 700
        self.blocker = blocker or Blocker(site)    # a replaced browser keeps the first one's counts and its files
        base_ua = None
        try:
            tmp = self.browser.new_context()
            pg = tmp.new_page()
            base_ua = pg.evaluate("navigator.userAgent")
            tmp.close()
        except Exception:                          # noqa: BLE001, S110
            pass
        self.ctx = self.browser.new_context(
            viewport={"width": width, "height": VIEW_H.get(width, 900)}, is_mobile=mobile, has_touch=mobile,
            device_scale_factor=1, service_workers="block", locale="en-US", timezone_id="America/New_York",
            user_agent=f"{base_ua} {UA_TAG}" if base_ua else None)
        self.ctx.route("**/*", self.blocker)
        # A headless browser offers navigator.share but has no share sheet, so its promise never settles and the page's
        # share event (sent after it) never fires. A reader's phone settles it when the sheet closes: this stands in for
        # the sheet, resolving at once and recording what was shared.
        self.ctx.add_init_script(SHARE_SHEET)
        try:
            self.ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=site)
        except Exception:                          # noqa: BLE001, S110 (the share falls back to the clipboard; not needed)
            pass

    def close(self) -> None:
        for f in (self.ctx.close, self.browser.close, self._pw.stop):
            try:
                f()
            except Exception:                      # noqa: BLE001, S110
                pass

    @contextlib.contextmanager
    def limit(self, seconds: float):
        """THE HARD LIMIT (PASTED-4, 2026-12-22). A Playwright call with no timeout of its own that never returns
        cannot be interrupted from inside; ending the driver and its browser makes it raise at once."""
        t = threading.Timer(seconds, self.kill)
        t.daemon = True
        t.start()
        try:
            yield
        finally:
            t.cancel()

    def kill(self) -> None:
        """End this browser from another thread: Playwright's driver and the browser it started, nothing else."""
        self.killed = True
        if self.driver_pid is None:
            return
        kids = subprocess.run(["pgrep", "-P", str(self.driver_pid)], check=False, capture_output=True, text=True).stdout.split()
        for pid in [*map(int, kids), self.driver_pid]:
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGKILL)

    # one page
    def read(self, path: str, actions: tuple[str, ...] = (), expect_status: int = 200) -> dict:
        self.blocker.page = path
        page = self.ctx.new_page()
        page.set_default_timeout(ACTION_TIMEOUT_MS)    # a call that would hang (2026-12-03: an hour, no report) fails instead
        console, errors, failed = [], [], []
        site_host = urllib.parse.urlsplit(self.site).netloc
        page.on("console", lambda m: console.append({"type": m.type, "text": m.text[:300],
                                                     "url": (m.location or {}).get("url", "")}) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)[:300]))

        def on_response(resp):
            try:
                req = resp.request
                if blocked_reason(req.method, req.resource_type, resp.url, self.site) is not None and resp.server_addr():
                    with self.blocker.lock:            # a blocked address answered by a real server: it was SENT
                        self.blocker.leaked.append(resp.url[:200])
                if urllib.parse.urlsplit(resp.url).netloc == site_host and resp.status >= 400 \
                        and req.resource_type != "document" and blocked_reason(req.method, req.resource_type, resp.url, self.site) is None:
                    failed.append({"url": resp.url[:200], "status": resp.status, "type": req.resource_type})
            except Exception:                      # noqa: BLE001, S110
                pass

        def on_failed(req):
            if urllib.parse.urlsplit(req.url).netloc == site_host and blocked_reason(req.method, req.resource_type, req.url, self.site) is None:
                f = req.failure or ""
                if "ERR_ABORTED" not in f:       # a navigation or prefetch the page itself cancelled
                    failed.append({"url": req.url[:200], "status": f"failed ({f})", "type": req.resource_type})

        page.on("response", on_response)
        page.on("requestfailed", on_failed)
        started = time.monotonic()
        out: dict = {"path": path, "width": self.width}
        try:
            if path == EMBED_HOST:
                resp = None
                page.goto("about:blank")
                page.set_content(f'<!doctype html><meta name="viewport" content="width=device-width"><body>'
                                 f'<p>A page somewhere else.</p><script src="{self.site}/embed.js" data-molecule="caffeine"></script></body>')
                page.wait_for_timeout(2500)
                out["status"] = 200
                out["served"] = ""
            else:
                resp = page.goto(self.site + path, wait_until="load", timeout=NAV_TIMEOUT_MS)
                out["status"] = resp.status if resp else None
                try:
                    out["served"] = resp.text() if resp else ""
                except Exception:                  # noqa: BLE001
                    out["served"] = ""
                try:
                    page.wait_for_load_state("networkidle", timeout=IDLE_TIMEOUT_MS)
                except Exception:                  # noqa: BLE001, S110 (a page that keeps a request open is still read)
                    pass
                page.wait_for_timeout(SETTLE_MS)
            if out["status"] != expect_status:
                out["why"] = f"HTTP {out['status']}" + (f" (expected {expect_status})" if expect_status != 200 else "")
                return out
            if "model" in actions and self.width >= 700:
                try:                               # the molecule page turns to its model by itself at this width
                    page.wait_for_selector(".v3.is-3d, .v3__msg:not(:empty)", timeout=MODEL_WAIT_MS)
                except Exception:                  # noqa: BLE001, S110
                    pass
            out["probe"] = page.evaluate(PROBE)
            if path == EMBED_HOST:
                out["probe"]["embed"] = page.evaluate("""() => { const h = document.querySelector('[data-molecule], script + *')
                    || [...document.body.children].find(e => e.shadowRoot); const host = [...document.body.querySelectorAll('*')].find(e => e.shadowRoot);
                    if (!host) return null; const r = host.getBoundingClientRect(); const sr = host.shadowRoot;
                    return { w: Math.round(r.width), h: Math.round(r.height), text: [...sr.querySelectorAll('*')].filter(e => e.tagName !== 'STYLE' && !e.children.length).map(e => e.textContent).join(' ').replace(/\\s+/g, ' ').trim().slice(0, 200),
                             svg: !!sr.querySelector('svg'), img: !!sr.querySelector('img'), html: sr.innerHTML.length, link: (sr.querySelector('a') || {}).href || null }; }""")
            if self.shots is not None:
                out["shots"] = self.screenshot(page, path)
                if self.width == TEXT_WIDTH and path != EMBED_HOST:
                    out["text_file"] = save_text(self.shots / self.day.isoformat(), path, self.width, self.day,
                                                 out["probe"], out.get("served") or "")
            out["actions"] = self.act(page, path, actions)
        except Exception as e:                     # noqa: BLE001 (a page it could not read is "not read", never fine)
            out["why"] = f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"
        finally:
            out["console"] = console
            out["errors"] = errors
            out["failed"] = failed
            out["seconds"] = round(time.monotonic() - started, 2)
            try:
                page.close()
            except Exception:                      # noqa: BLE001, S110
                pass
        return out

    def screenshot(self, page, path: str) -> dict:
        from PIL import Image
        folder = self.shots / self.day.isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        h = int(page.evaluate("Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0)"))
        w = self.width
        cap = min(h, STRIP_H * MAX_STRIPS)
        pieces = []
        if cap <= CHUNK_H:
            pieces.append(page.screenshot(full_page=True, type="png", clip={"x": 0, "y": 0, "width": w, "height": cap}))
        else:
            for y in range(0, cap, CHUNK_H):
                pieces.append(page.screenshot(full_page=True, type="png",
                                              clip={"x": 0, "y": y, "width": w, "height": min(CHUNK_H, cap - y)}))
        import io
        imgs = [Image.open(io.BytesIO(b)).convert("RGB") for b in pieces]
        full = Image.new("RGB", (imgs[0].width, sum(i.height for i in imgs)), (14, 34, 51))
        y = 0
        for i in imgs:
            full.paste(i, (0, y))
            y += i.height
        base = shot_name(path)
        full_name = f"{base}__{w}px__full.jpg"
        # the full page is the map (half size at a laptop's width); the strips, at full size, are for reading
        overview = full if w < 700 else full.resize((full.width // 2, max(1, full.height // 2)))
        overview.save(folder / full_name, "JPEG", quality=65, optimize=True)
        n = max(1, -(-full.height // STRIP_H))
        strips = []
        for k in range(n):
            part = full.crop((0, k * STRIP_H, full.width, min(full.height, (k + 1) * STRIP_H)))
            name = strip_name(path, w, k + 1, n)
            label_strip(part, f"{urllib.parse.urlsplit(self.site).netloc}{path if path.startswith('/') else ' ' + path}",
                        w, k + 1, n, self.day).save(folder / name, "JPEG", quality=75, optimize=True)
            strips.append(name)
        return {"full": full_name, "strips": strips, "height": h, "shot_height": full.height, "cut": h > cap}

    def act(self, page, path: str, actions: tuple[str, ...]) -> dict:
        """The pinned pages' controls, pressed the way a reader would."""
        res: dict = {}
        if "search" in actions:
            res["search"] = self._search(page)
        if "parts" in actions:
            res["parts"] = self._parts(page)
        if "model" in actions:
            res["model"] = self._model(page)
        if "filter" in actions:
            res["filter"] = self._filter(page)
        if "share" in actions:
            res["share"] = self._share(page)
        if "embed" in actions:
            res["embed"] = "read"
        return res

    def _search(self, page) -> dict:
        word, want = SEARCH_FOR
        inp = page.locator("input.search__input:visible, input.hsearch__input:visible").first
        if inp.count() == 0:
            return {"ok": None, "why": "no search box visible at this width"}
        inp.click()
        inp.fill(word)
        try:
            page.wait_for_selector(f".dd a[href='{want}'], .hsearch__results a[href='{want}']", timeout=6000)
            return {"ok": True}
        except Exception:                          # noqa: BLE001
            shown = page.evaluate("[...document.querySelectorAll('.dd a, .hsearch__results a')].slice(0,6).map(a => a.getAttribute('href'))")
            return {"ok": False, "why": f"typing {word!r} showed {shown or 'nothing'}"}

    def _parts(self, page) -> dict:
        btns = page.locator(".parts__btns button.part")
        n = btns.count()
        out = []
        for i in range(n):
            btns.nth(i).click()
            page.wait_for_timeout(150)
            lit = page.evaluate("""() => [...document.querySelectorAll('.parts__stage .mf-part')]
                .filter(p => getComputedStyle(p).display !== 'none').map(p => p.getAttribute('data-part'))""")
            out.append({"part": btns.nth(i).inner_text().strip(), "index": i, "lit": lit})
        return {"buttons": n, "pressed": out}

    def _model(self, page) -> dict:
        if not page.locator(".v3").count():
            return {"control": False, "viewer": False}
        ctl = page.locator(".ctrls button.ctrl", has_text="3D")
        before = page.evaluate("""() => { const s = document.querySelector('.v3__2d svg'); if (!s) return null;
            const r = s.getBoundingClientRect(); return {w: r.width, h: r.height, shown: s.checkVisibility()}; }""")
        state = {"control": ctl.count() > 0, "viewer": True, "drawing_before": before}
        if ctl.count() and self.width < 700:
            ctl.first.click()
        if ctl.count():
            try:
                page.wait_for_selector(".v3.is-3d, .v3__msg:not(:empty)", timeout=MODEL_WAIT_MS)
            except Exception:                      # noqa: BLE001, S110
                pass
            state.update(page.evaluate("""() => ({ is3d: !!document.querySelector('.v3.is-3d'),
                canvas: !!document.querySelector('.v3__gl canvas'),
                msg: (document.querySelector('.v3__msg') || {}).innerText || '' })"""))
        return state

    def _filter(self, page) -> dict:
        box = page.locator("main input[type=search][placeholder='Name']").first
        if box.count() == 0:
            return {"ok": False, "why": "no filter box"}
        count = page.locator(".fd-controls__n")
        before = count.inner_text() if count.count() else ""
        first = page.evaluate("""() => { const c = document.querySelector('main table tbody tr td, main table tbody tr th');
            return c ? c.innerText.trim().split(/\\s+/)[0] : null; }""")
        if not first:
            return {"ok": False, "why": "the table has no rows"}
        box.fill(first)
        page.wait_for_timeout(400)
        after = count.inner_text() if count.count() else ""
        rows = page.evaluate("[...document.querySelectorAll('main table tbody tr')].filter(r => r.checkVisibility()).length")
        m0 = re.search(r"Showing ([\d,]+) of ([\d,]+)", before)
        m1 = re.search(r"Showing ([\d,]+) of ([\d,]+)", after)
        res = {"typed": first, "before": before, "after": after, "rows": rows}
        if not (m0 and m1):
            res.update(ok=False, why="no \"Showing N of M\" line")
        else:
            n0, n1, tot = (int(x.replace(",", "")) for x in (m0.group(1), m1.group(1), m1.group(2)))
            res.update(ok=0 < n1 < n0 and n1 == rows, shown=n1, of=tot, why=None if 0 < n1 < n0 and n1 == rows else
                       f"typing {first!r}: {before!r} became {after!r}, {rows} rows showing")
        box.fill("")
        return res

    def _share(self, page) -> dict:
        btn = page.locator("button.share").first
        if btn.count() == 0:
            return {"ok": False, "why": "no share control"}
        with self.blocker.lock:
            n0 = len(self.blocker.blocked)
        btn.click()
        page.wait_for_timeout(800)
        with self.blocker.lock:
            new = [b for b in self.blocker.blocked[n0:] if b.get("event") == "share"]
        return {"ok": bool(new), "events": len(new), "why": None if new else "pressing Share built no share event"}


SHARE_SHEET = """(() => { if (!('share' in navigator)) return; window.__mfWalkShared = [];
  Object.defineProperty(navigator, 'share', { configurable: true, value: (d) => { window.__mfWalkShared.push(d || {});
    return Promise.resolve(); } }); })();"""


def text_name(path: str, width: int = 1280) -> str:
    return f"{shot_name(path)}__{width}px__text.json"


def page_text(probe: dict, served: str) -> dict:
    """What a reader sees of the page's own text (the probe's visible blocks inside <main>, in order, the header and
    footer left out) and its notes lines: the text the served HTML holds inside <main> that the browser does not show
    until a reader opens it (the closed "Sources and notes" panels). The weekly chemistry read (review 7) reads both."""
    seen, visible = [], []
    for b in probe.get("blocks") or []:
        t = " ".join((b.get("text") or "").split())
        if not t or b.get("chrome") or not b.get("inMain"):
            continue
        visible.append({"tag": b.get("tag"), "heading": bool(b.get("heading")), "text": t})
        seen.append(t)
    shown = " ".join(seen)
    notes = []
    if served:
        try:
            for b in html_probe(served).get("blocks") or []:
                t = " ".join((b.get("text") or "").split())
                if t and b.get("inMain") and not b.get("chrome") and t not in shown and t not in notes:
                    notes.append(t)
        except Exception:                              # noqa: BLE001, S110 (the visible text still stands)
            pass
    return {"visible": visible, "notes": notes}


def save_text(folder: Path, path: str, width: int, day: dt.date, probe: dict, served: str) -> str:
    """The page's text beside its strips (``<page>__1280px__text.json``), kept as long as the screenshots."""
    folder.mkdir(parents=True, exist_ok=True)
    name = text_name(path, width)
    (folder / name).write_text(json.dumps({"address": path, "width": width, "date": day.isoformat(),
                                           "read_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                                           **page_text(probe, served)}, indent=1, ensure_ascii=False) + "\n")
    return name


def strip_name(path: str, width: int, k: int, n: int) -> str:
    return f"{shot_name(path)}__{width}px__strip-{k:02d}-of-{n:02d}.jpg"


def label_strip(img, address: str, width: int, k: int, n: int, day: dt.date):
    """The strip with a bar burned into its top: the address, the width and the strip's number. On one line where it
    fits; at a phone's width on two (the address, then the width, the strip and the date), so nothing is cut off."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.load_default(size=15)
    except TypeError:                              # an older Pillow: the bitmap font
        font = ImageFont.load_default()
    rest = f"{width} px  |  strip {k} of {n}  |  {day.isoformat()}"
    one = f"{address}  |  {rest}"
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = [one] if probe.textlength(one, font=font) <= img.width - 16 else [address, rest]
    while len(lines[0]) > 8 and probe.textlength(lines[0], font=font) > img.width - 16:
        lines[0] = "..." + lines[0][4:]            # an address longer than the strip keeps its end (the page's name)
    height = LABEL_H + LABEL_LINE * (len(lines) - 1)
    out = Image.new("RGB", (img.width, img.height + height), (233, 162, 59))
    out.paste(img, (0, height))
    d = ImageDraw.Draw(out)
    for i, line in enumerate(lines):
        d.text((8, 8 + i * LABEL_LINE), line, fill=(14, 34, 51), font=font)
    return out


def strip_for(read: dict, y: int | None) -> str | None:
    s = read.get("shots") or {}
    strips = s.get("strips") or []
    if not strips:
        return None
    if y is None or y < 0:
        return strips[0]
    return strips[min(len(strips) - 1, int(y) // STRIP_H)]


# ── the served HTML, read without a browser (the text checks' fallback, and check 4's "blank until scripts run") ─────
BLOCK_TAGS = {"p", "li", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "figcaption", "dt", "dd", "summary", "caption",
              "label", "blockquote", "button", "legend", "div", "section", "article", "header", "footer", "nav", "main",
              "figure", "table", "tr", "ul", "ol", "dl", "details", "aside", "form", "body", "#root"}
EXCLUDE_TAGS = {"q", "cite", "blockquote", "code", "kbd", "samp"}
EXCLUDE_CLASSES = {"mono", "formula", "meet__formula"}


def _excluded(n: Node) -> bool:
    """Inside a name or a quotation: the browser probe's EXCLUDE (walk_probe.js), the same list. The formula classes,
    [translate=no], a label's own words ([data-quote='label']) and an absolute link to a molecule page were added to
    match it (brief PASTED-1 line 8, 2026-12-20: the spelling check reads built pages through this probe)."""
    while n is not None:
        if n.tag in EXCLUDE_TAGS or n.classes & EXCLUDE_CLASSES:
            return True
        if n.attrs.get("translate") == "no" or n.attrs.get("data-quote") == "label":
            return True
        href = n.attrs.get("href") or ""
        if n.tag == "a" and (href.startswith(("/m/", "/whats-in/")) or "moleculefinder.com/m/" in href):
            return True
        n = n.parent
    return False


def _hidden(n: Node, openable: bool = False) -> bool:
    """Not shown. ``openable``: only aria-hidden counts, so the text a reader opens by hand (a part's sentence behind
    its chip, a closed panel: the ``hidden`` attribute, display:none) is read too (brief PASTED-1 line 8, 2026-12-20)."""
    while n is not None:
        if n.attrs.get("aria-hidden") == "true":
            return True
        if not openable and ("hidden" in n.attrs or "display:none" in (n.attrs.get("style") or "").replace(" ", "")):
            return True
        n = n.parent
    return False


def html_probe(raw: str, openable: bool = False) -> dict:
    """The same shape as the browser's probe, from the served HTML: blocks, headings, images, links, tables. The
    pixel fields are None (not measured). ``openable``: the blocks also hold the text a reader opens by hand (the
    spelling check reads it so: review/spelling.py)."""
    root = parse_html(raw)
    blocks: dict[int, dict] = {}
    order: list[int] = []

    def block_of(n: Node) -> Node:
        while n.parent is not None and n.tag not in BLOCK_TAGS:
            n = n.parent
        return n

    def walk(n: Node) -> None:
        for k in n.kids:
            if isinstance(k, str):
                if not k.strip() or n.tag in ("script", "style", "svg", "template", "noscript", "head", "title") or _hidden(n, openable):
                    continue
                b = block_of(n)
                if id(b) not in blocks:
                    anc, chrome, heading, in_main = b, False, False, False
                    while anc is not None:
                        chrome |= anc.tag in ("header", "footer", "nav")
                        heading |= anc.tag in ("h1", "h2", "h3", "h4", "h5", "h6")
                        in_main |= anc.tag == "main"
                        anc = anc.parent
                    blocks[id(b)] = {"sel": b.tag + ("." + ".".join(sorted(b.classes)[:2]) if b.classes else ""), "y": None,
                                     "tag": b.tag, "text": "", "free": "", "chrome": chrome, "inMain": in_main,
                                     "heading": heading, "name": False}
                    order.append(id(b))
                blocks[id(b)]["text"] += k
                blocks[id(b)]["free"] += " ∎ " if _excluded(n) else k
            elif k.tag not in ("script", "style", "template", "head"):
                walk(k)
    walk(root)
    hs = [n for n in root.iter() if n.tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not _hidden(n)]
    out = {
        "vw": None, "scrollWidth": None, "overflow": None, "drawings": None, "panel": None, "model": None,
        "partButtons": [], "brokenWords": None, "ellipsis": None, "inputs": [],
        "blocks": [{**blocks[i], "text": " ".join(blocks[i]["text"].split()), "free": " ".join(blocks[i]["free"].split())} for i in order],
        "h1": [n.text() for n in hs if n.tag == "h1"], "h1Hidden": 0,
        "emptyHeadings": [{"sel": n.tag, "y": None, "level": n.tag.upper()} for n in hs if not n.text()],
        "headings": [{"level": int(n.tag[1]), "text": n.text()} for n in hs],
        "imgsNoAlt": [{"sel": "img", "y": None, "src": n.attrs.get("src", "")[:120]} for n in root.iter() if n.tag == "img" and "alt" not in n.attrs],
        "svgNoName": [],
        "emptyLinks": [{"sel": "a", "y": None, "href": n.attrs.get("href")} for n in root.iter() if n.tag == "a" and n.attrs.get("href")
                       and not n.text() and not n.attrs.get("aria-label") and not n.attrs.get("title")
                       and not any(c.tag == "img" and (c.attrs.get("alt") or "").strip() for c in n.iter())],
        "links": sorted({n.attrs["href"] for n in root.iter() if n.tag == "a" and n.attrs.get("href")}),
        "emptyCells": [], "listCounts": [],
        "mainText": len(next((n.text() for n in root.iter() if n.tag == "main"), "")),
    }
    return out


def served_main_text(raw: str) -> int:
    root = parse_html(raw or "")
    return len(next((n.text() for n in root.iter() if n.tag == "main"), ""))


# ── the checks ───────────────────────────────────────────────────────────────────────────────────────────────────────
class Review:
    def __init__(self):
        self.findings: list[dict] = []
        self.compared: Counter = Counter()          # (check, width) -> pages checked
        self.unread: list[dict] = []
        self.notes: list[str] = []

    def saw(self, check: str, width) -> None:
        self.compared[(check, width)] += 1

    def add(self, check: str, shape: str, path: str, width, where: str = "", detail: str = "", strip: str | None = None):
        self.findings.append({"check": check, "shape": shape, "path": path, "width": width, "where": where,
                              "detail": detail[:240], "strip": strip})


_LEFTOVER = [
    ("the word \"undefined\"", re.compile(r"\bundefined\b")),
    ("the word \"NaN\"", re.compile(r"\bNaN\b")),
    ("the word \"null\"", re.compile(r"\bnull\b")),
    ("\"[object Object]\"", re.compile(r"\[object Object\]")),
    ("an unreplaced token", re.compile(r"\{[a-z0-9_]+:[^}\s]*\}?|\$\{|\{\{|\}\}")),
]
_DOUBLED = re.compile(r"\b([A-Za-z]{2,})\s+\1\b", re.IGNORECASE)
_DOUBLED_OK = {"that", "had", "bora", "is"}       # "that that", "had had": English allows them; still rare, still listed
_SPACE_STOP = re.compile(r"[A-Za-z0-9)\]] \.(?:\s|$)")
_DASH = re.compile(r"[—–]")
_ELLIPSIS = re.compile(r"(\w{2,})(?:…|\.\.\.)")
_QUOTED = re.compile(r"\"[^\"]{1,200}\"|“[^”]{1,200}”")
# a sentence ends at . ! or ? before a capital, with or without a space (two elements' text can meet with none:
# "...tabletop sweetener.Saccharin was the first...")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(“])|(?<=[a-z0-9)][.!?])(?=[A-Z][a-z])")
_RELATIVE = re.compile(r"\b(?:\d+|a|an|one|two|three|four|five|six|seven|few) (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?) ago\b"
                       r"|\byesterday\b|\bjust now\b|\blast (?:week|month)\b", re.IGNORECASE)
_DATE = r"((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4})"
_REFRESHED = re.compile(r"\b(?:[Dd]ata )?refreshed(?: on)? " + _DATE)
_COMPLETE = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in claims_mod.COMPLETENESS) + r")\b"
                       r"|\b(?:every|all (?:of )?the|all)\s+(?:[a-z]+\s+){0,2}?(?:molecules?|chemicals?|compounds?|ingredients?)\s+(?:in|of|that make up|behind)\b",
                       re.IGNORECASE)
_CALC_INPUT = re.compile(r"\b(weight|kg|lbs?|pounds|body|age|dose|mg|how many|cups)\b", re.IGNORECASE)


PAIR_MAX_HEAVY_ATOMS = 120         # web lib/vs-page.ts PAIR_MAX_HEAVY_ATOMS (= lib/molecule-page.ts PARTS_MAX_HEAVY_ATOMS)


def heavy_atoms(formula: str | None) -> int:
    """Every atom but hydrogen in a flat formula (PubChem writes them flat): 0 when there is none."""
    return sum(int(n or 1) for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", formula or "") if el not in ("H", "D", "T"))


def mask_names(free: str, truth: Truth) -> str:
    """Every name the snapshot carries that holds a claim word, matched whatever its case (a list's name is
    lower case in running text: "In first aid kit"), and the text between quotation marks."""
    low = free.lower()
    for n in truth.claim_names:
        if n.lower() in low:
            free = re.sub(re.escape(n), " ∎ ", free, flags=re.IGNORECASE)
            low = free.lower()
    return _QUOTED.sub(" ∎ ", free)


CONTEXT = 15   # letters either side of a claim word that must lie in a curated line (web lib/claim-check.ts, the same)


def in_line(piece: str, allowed: list[str]) -> bool:
    """Is this piece part of a curated line with an entry? Its letters appear in the line; or, where the page runs the
    line together with the text beside it, the 30 letters around each claim word do (the web's check, the same rule)."""
    sk = skel(piece)
    if len(sk) >= 12 and any(sk in line for line in allowed):
        return True
    low = piece.lower()
    for m in claims_mod.CLAIM_RE.finditer(low):
        at, w = len(skel(low[:m.start()])), len(skel(m.group(0)))
        ok = False
        for left, right in ((CONTEXT, CONTEXT), (0, 2 * CONTEXT), (2 * CONTEXT, 0)):
            if at - left < 0 or at + w + right > len(sk):
                continue
            win = sk[at - left:at + w + right]
            if any(win in line for line in allowed):
                ok = True
                break
        if not ok:
            return False
    return bool(claims_mod.CLAIM_RE.search(low))


def check_copy(rv: Review, path: str, width, blocks: list[dict], truth: Truth, rules: dict, allowed: list[str],
               counted: set) -> None:
    """Check 8 on the blocks a reader sees. ``counted`` keeps one finding per (page, text) across the two widths: the
    text is the same, the finding is the page's."""
    rv.saw("copy", width)
    # The legal pages are excused as a class (claims_allowed.yaml `classes: legal`, the brief's ruling 2026-11-28):
    # their claim words and their "do not" are the terms of use, not claims or advice. The dash rule still holds.
    legal = page_matches(path, (rules.get("classes") or {}).get("legal", {}).get("pages"))
    site = [e for e in rules.get("site") or [] if page_matches(path, e.get("pages"))]
    for b in blocks:
        text, free = b["text"], mask_names(b["free"], truth)
        key = (path, b["text"][:200])
        if key in counted:
            continue
        found = []
        for m in _DASH.finditer(text):
            inside = not _DASH.search(free)
            found.append(("a dash in a name or quotation (data)" if inside else "an em or en dash",
                          text[max(0, m.start() - 50):m.end() + 50]))
        for pid, ph in ({} if legal else rules["phrases"]).items():
            for m in ph["rx"].finditer(free):
                if any(e.get("phrase") == pid and e.get("page") == path and e.get("text", "\0") in text for e in rules["excused"]):
                    continue
                found.append((f"{ph['rule']}: \"{pid}\"" + (", on a legal page" if path.startswith("/legal") else ""),
                              free[max(0, m.start() - 60):m.end() + 60]))
        for m in _COMPLETE.finditer(free):
            found.append(("the completeness rule", free[max(0, m.start() - 60):m.end() + 60]))
        flat_text = flat(text)
        for sent in ([] if legal else _SENT.split(free)):
            for m in claims_mod.CLAIM_RE.finditer(sent):
                piece = next((p for p in sent.split("∎") if m.group(0) in p and claims_mod.CLAIM_RE.search(p)), sent)
                sk = skel(piece)
                if in_line(piece, allowed):
                    continue
                word = m.group(0).lower().replace("’", "'")
                if any(word in e["words"] and e["rx"].search(flat_text)
                       and (sk in e["skel"] or e["rx"].search(flat(piece))) for e in site):
                    continue
                origin = ("on a legal page" if path.startswith("/legal") else
                          "in a record's description (Wikidata's; the build's claim check does not read descriptions)"
                          if len(sk) >= 25 and any(sk in d for d in truth.description_skels) else "in the site's own text")
                if any(e.get("phrase") == "claim" and e.get("page") == path and e.get("text", "\0") in text for e in rules["excused"]):
                    continue
                found.append((f"a claim word (\"{m.group(0).lower()}\") with no entry, {origin}", sent.strip()[:220]))
                break
        if found:
            counted.add(key)
        for shape, detail in found:
            rv.add("copy", shape, path, width, b["sel"], detail.strip())


def check_spelling(rv: Review, read: dict, truth: Truth, counted: set) -> None:
    """Check 8's American spelling (brief PASTED-1 line 8, 2026-12-20): the page's served HTML read the way the publish
    gate reads a built page (``html_probe`` with the text a reader opens by hand, review/spelling.py), so the walk and
    the gate read the same text; the browser's blocks only when no served HTML was kept. The served HTML is the same
    at both widths: a finding is the page's, made once."""
    path, width = read["path"], read.get("width")
    if path == EMBED_HOST:                         # the blank host page is the walk's own, not the site's
        return
    served = read.get("served")
    blocks = html_probe(served, openable=True)["blocks"] if served else (read.get("probe") or {}).get("blocks") or []
    for f in spelling_check.block_findings(path, blocks, truth.spelling):
        key = ("spelling", path, f["word"].lower(), f["context"])
        if key in counted:
            continue
        counted.add(key)
        rv.add("copy", f"a British spelling (\"{f['word'].lower()}\")", path, width, f["where"], f["context"])


def soft_break_declared(token: str, at: list[int], breaks: dict) -> bool:
    """A word the probe saw break across lines only at soft hyphens: is each break a declared one? ``at`` counts letters
    from the start of the token (soft hyphens not counted); the token may carry punctuation either side."""
    lead = len(token) - len(token.lstrip("([{\"'“‘"))
    word = re.sub(r"[^A-Za-z]", "", token).lower()
    declared = set(breaks.get(word) or [])
    return bool(declared) and all((a - lead) in declared for a in at)


def check_page(rv: Review, read: dict, truth: Truth, rules: dict, allowed: list[str], home_dates: set[str],
               counted: set, pixels: bool) -> None:
    path, width, pr = read["path"], read["width"], read.get("probe") or {}
    S = lambda y: strip_for(read, y)
    # 1. overflow
    if pixels:
        rv.saw("overflow", width)
        if pr["scrollWidth"] > pr["vw"] + 1:
            rv.add("overflow", "the page scrolls sideways", path, width, "document",
                   f"scroll width {pr['scrollWidth']} px in a {pr['vw']} px viewport", S(0))
        for o in pr["overflow"]:
            rv.add("overflow", "an element wider than the viewport", path, width, o["sel"],
                   f"left {o['left']}, right {o['right']} of {pr['vw']} px: {o['text']!r}", S(o.get("y")))
    # 2. drawings
    if pixels:
        exp = truth.expect(path)
        draws = pr.get("drawings") or []
        if exp:
            rv.saw("drawing", width)
            top = [d for d in draws if d["kind"] in ("drawing", "repeat unit")]
            model = pr.get("model") or {}
            if exp == "drawing":
                d = next((d for d in top if d["kind"] == "drawing"), None)
                if d is None:
                    rv.add("drawing", "a page with a drawing shows none", path, width, ".v3__2d", "no inline SVG", S(0))
                elif not (d["visible"] and d["w"] >= 60 and d["h"] >= 60):
                    if not (width >= 700 and model.get("is3d") and model.get("canvas")):
                        rv.add("drawing", "the drawing has no real size or is hidden", path, width, d["sel"],
                               f"{d['w']} x {d['h']} px, visible {d['visible']}", S(d.get("y")))
                elif not d["inside"]:
                    rv.add("drawing", "the drawing is clipped by its panel", path, width, d["sel"],
                           f"{d['w']} x {d['h']} px", S(d.get("y")))
                if pr.get("panel") and pr["panel"]["shown"]:
                    rv.add("drawing", "a page with a drawing shows the No single structure panel", path, width, ".macro", pr["panel"]["text"], S(0))
            elif exp == "repeat unit":
                d = next((d for d in top if d["kind"] == "repeat unit"), None)
                unit = truth.recs[path[3:]].get("structure_repeat_unit") or {}
                if d is None or not (d["visible"] and d["w"] >= 60 and d["h"] >= 60):
                    rv.add("drawing", "a repeat-unit page shows no figure", path, width, ".meet__unit",
                           f"{d and (d['w'], d['h'])}", S(d and d.get("y")))
                elif unit.get("layer") and not (d["linkage"] and d["linkageShown"]):
                    rv.add("drawing", "the repeat unit's linkage layer does not show", path, width, d["sel"],
                           f"{d['linkage']} linkage marks, shown {d['linkageShown']}", S(d.get("y")))
                elif not d["inside"]:
                    rv.add("drawing", "the drawing is clipped by its panel", path, width, d["sel"], f"{d['w']} x {d['h']} px", S(d.get("y")))
            elif exp == "panel":
                if not (pr.get("panel") and pr["panel"]["shown"]):
                    rv.add("drawing", "a No single structure page shows no panel", path, width, ".macro", "", S(0))
                if top:
                    rv.add("drawing", "a No single structure page shows a drawing", path, width, top[0]["sel"], "", S(top[0].get("y")))
        if path.startswith("/vs/") and "-vs-" in path:
            rv.saw("drawing", width)
            a, b = path[4:].split("-vs-", 1)
            # a pair with a molecule over PAIR_MAX_HEAVY_ATOMS heavy atoms is drawn with nothing (Garrett, 2026-11-14;
            # web lib/vs-page.ts drawsPair): its title, answer line and table open the page
            drawn = all(heavy_atoms(truth.recs.get(s, {}).get("molecular_formula")) <= PAIR_MAX_HEAVY_ATOMS for s in (a, b))
            want = 0 if not drawn else sum(1 for s in (a, b) if s in truth.recs and (
                truth.recs[s].get("structure_svg") or truth.recs[s].get("structure_repeat_unit")))
            got = [d for d in draws if d["kind"] == "pair" and d["visible"] and d["w"] >= 40 and d["h"] >= 40]
            if len(got) < want:
                rv.add("drawing", "a comparison shows fewer drawings than it has", path, width, ".vfig",
                       f"{len(got)} of {want} drawn", S(0))
        acts = read.get("actions") or {}
        if "parts" in acts:
            rv.saw("drawing", width)
            for p in acts["parts"]["pressed"]:
                if p["lit"] != [str(p["index"])]:
                    rv.add("drawing", "a part chip, pressed, does not light its own part", path, width,
                           f".parts__btns button.part:nth-of-type({p['index'] + 1})",
                           f"{p['part']!r} lit {p['lit'] or 'nothing'}", S(0))
        # 3. the model
        if "model" in acts:
            rv.saw("model", width)
            m, rec = acts["model"], truth.recs.get(path[3:]) or {}
            disp = rec.get("structure_display") or {}
            has = rec.get("structure_svg") and rec.get("has_3d") is not False and (disp.get("has_3d", True) if disp else True)
            if has and not m.get("control"):
                rv.add("model", "a molecule with a 3D model shows no 3D control", path, width, ".ctrls", "", S(0))
            elif not has and m.get("control"):
                rv.add("model", "a molecule with no 3D model shows a 3D control", path, width, ".ctrls", "", S(0))
            elif has:
                db = m.get("drawing_before")
                if width < 700 and not (db and db.get("shown") and db.get("w", 0) >= 60):
                    rv.add("model", "the 2D drawing does not show before the model is asked for", path, width, ".v3__2d svg", str(db), S(0))
                if not (m.get("is3d") and m.get("canvas")) or m.get("msg"):
                    rv.add("model", "the 3D model does not load", path, width, ".v3__gl",
                           m.get("msg") or f"is-3d {m.get('is3d')}, canvas {m.get('canvas')}", S(0))
    # 4. machinery
    rv.saw("machinery", width)
    expected = EXPECT_STATUS.get(path, 200)
    for c in read.get("console") or []:
        if expected != 200 and c.get("url", "").split("?")[0].rstrip("/").endswith(path) and str(expected) in c["text"]:
            continue                               # the not-found page's own 404, which is what it should answer
        rv.add("machinery", "a console error", path, width, c.get("url", "")[:120], c["text"])
    for e in read.get("errors") or []:
        rv.add("machinery", "an uncaught script error", path, width, "", e)
    for f in read.get("failed") or []:
        rv.add("machinery", f"one of the site's own files answers {f['status'] if isinstance(f['status'], int) else 'with a failure'}",
               path, width, f["type"], f"{f['url']} ({f['status']})")
    if pixels and read.get("served") is not None and path != EMBED_HOST:
        n_served = served_main_text(read.get("served") or "")
        if n_served < 120 and pr.get("mainText", 0) > 400:
            rv.add("machinery", "the page is blank until scripts run", path, width, "main",
                   f"{n_served} characters of text in the served HTML's main, {pr['mainText']} once scripts ran", S(0))
    # 5. works
    acts = read.get("actions") or {}
    for what in ("search", "filter", "share"):
        if what in acts:
            rv.saw("works", width)
            a = acts[what]
            if a.get("ok") is False:
                rv.add("works", {"search": "the search box does not find a common molecule",
                                 "filter": "the findings table's filter does not narrow the rows and the count together",
                                 "share": "the share control builds no share event"}[what], path, width, what, a.get("why") or "")
    if path.startswith("/vs/") and pixels:
        rv.saw("works", width)
        h1 = " ".join(pr.get("h1") or [])
        a, b = (path[4:].split("-vs-", 1) + [""])[:2]
        names = [truth.recs.get(s, {}).get("title", s) for s in (a, b)]
        if not all(n.lower() in h1.lower() for n in names):
            rv.add("works", "a comparison does not name both sides", path, width, "h1", h1)
    if path == EMBED_HOST and pixels:
        rv.saw("works", width)
        e = pr.get("embed")
        if not e or e["h"] < 100 or not (e["svg"] or e.get("img")) or "Caffeine" not in (e.get("text") or ""):
            rv.add("works", "the embed script draws no card", path, width, "embed.js", json.dumps(e)[:200], S(0))
    # 6. leftovers
    rv.saw("leftover", width)
    blocks = pr.get("blocks") or []
    seen = set()
    for b in blocks:
        t = b["text"]
        for shape, rx in _LEFTOVER:
            for m in rx.finditer(t):
                if (shape, t) not in seen:
                    seen.add((shape, t))
                    rv.add("leftover", shape, path, width, b["sel"], t[max(0, m.start() - 60):m.end() + 60], S(b.get("y")))
        for m in _DOUBLED.finditer(t):
            if m.group(1).lower() in _DOUBLED_OK and m.group(1).lower() != "is":
                continue
            if flat(m.group(0)) in (rules.get("doubles") or {}):      # a ruled double ("agar agar"): walk_rules.yaml
                continue
            rv.add("leftover", "a doubled word", path, width, b["sel"], t[max(0, m.start() - 50):m.end() + 50], S(b.get("y")))
        for m in _SPACE_STOP.finditer(t):
            rv.add("leftover", "a space before a full stop", path, width, b["sel"], t[max(0, m.start() - 50):m.end() + 20], S(b.get("y")))
    for h in pr.get("emptyHeadings") or []:
        rv.add("leftover", "an empty heading", path, width, h["sel"], h["level"], S(h.get("y")))
    for c in pr.get("emptyCells") or []:
        rv.add("leftover", "an empty table cell where the column promises a value", path, width, c["table"],
               f"column {c['column']!r}, row {c['row']!r}", S(c.get("y")))
    for lc in pr.get("listCounts") or []:
        if lc["says"] != lc["shows"]:
            rv.add("leftover", "a count over a list that shows another number", path, width, lc["sel"],
                   f"{lc['what']!r} says {lc['says']}, the list shows {lc['shows']}", S(lc.get("y")))
    # 7. cut-off
    rv.saw("cutoff", width)
    for w in pr.get("brokenWords") or []:
        rv.add("cutoff", "a word broken across two lines", path, width, w["sel"], f"{w['word']!r} in {w['text']!r}", S(w.get("y")))
    # A break at a soft hyphen is fine only at a point name_breaks.json declares (trust 6B): any other is a finding.
    for w in pr.get("softBreaks") or []:
        if not soft_break_declared(w["word"], w["at"], rules.get("name_breaks") or {}):
            rv.add("cutoff", "a word broken at a soft hyphen nothing declares", path, width, w["sel"],
                   f"{w['word']!r} broken before letter {w['at']} in {w['text']!r}", S(w.get("y")))
    for e in pr.get("ellipsis") or []:
        rv.add("cutoff", "an ellipsis over text the reader cannot reach", path, width, e["sel"], e["text"], S(e.get("y")))
    for b in blocks:
        if not (b.get("name") or b.get("heading")):
            continue
        for m in _ELLIPSIS.finditer(b["text"]):
            stem = m.group(1).lower()
            if any(w.lower().startswith(stem) and len(w) > len(stem) + 1 for n in truth.names for w in n.split()):
                rv.add("cutoff", "a name cut short with an ellipsis", path, width, b["sel"], b["text"][:160], S(b.get("y")))
    # 8. copy
    check_copy(rv, path, width, blocks, truth, rules, allowed, counted)
    check_spelling(rv, read, truth, counted)
    for i in pr.get("inputs") or []:
        if i["type"] in ("number", "range", "text") and _CALC_INPUT.search(i["label"] or ""):
            rv.add("copy", "a personal dose calculator (an input asking for weight, age or a dose)", path, width, i["sel"], i["label"])
    # 9. basics
    if path == EMBED_HOST:                         # the blank host page is the walk's own, not the site's
        return
    rv.saw("basics", width)
    if len(pr.get("h1") or []) != 1:
        rv.add("basics", "not exactly one H1", path, width, "h1", f"{len(pr.get('h1') or [])} shown ({'; '.join(pr.get('h1') or [])[:120]})"
               + (f", {pr.get('h1Hidden')} hidden" if pr.get("h1Hidden") else ""))
    for i in pr.get("imgsNoAlt") or []:
        rv.add("basics", "an image with no alt text", path, width, i["sel"], i["src"], S(i.get("y")))
    for s in pr.get("svgNoName") or []:
        rv.add("basics", "a drawing marked as an image with no name", path, width, s["sel"], "")
    for a in pr.get("emptyLinks") or []:
        rv.add("basics", "a link with no text", path, width, a["sel"], a["href"] or "", S(a.get("y")))
    # 10. dates
    rv.saw("dates", width)
    served_text = parse_html(read.get("served") or "").text() if read.get("served") else ""
    for m in _RELATIVE.finditer(served_text):
        rv.add("dates", "a relative date baked into the server's HTML", path, width, "", served_text[max(0, m.start() - 60):m.end() + 40])
    if home_dates:
        for b in blocks:
            for m in _REFRESHED.finditer(b["text"]):
                if m.group(1) not in home_dates:
                    rv.add("dates", "a data date that differs from the home page's", path, width, b["sel"],
                           f"{m.group(1)} (home: {', '.join(sorted(home_dates))})")


def check_links(rv: Review, reads: list[dict], site: str, head=None, pinned=None) -> dict:
    """Check 9's last part: every address the pinned pages link to on the site answers (HEAD, one per address)."""
    head = head or http_head
    host = urllib.parse.urlsplit(site).netloc
    targets: dict[str, set[str]] = defaultdict(set)
    for r in reads:
        if r["path"] not in (PINNED if pinned is None else pinned) or r["path"] == EMBED_HOST:
            continue
        for u in (r.get("probe") or {}).get("links") or []:
            s = urllib.parse.urlsplit(urllib.parse.urljoin(site + "/", u))
            if s.netloc == host and s.scheme in ("http", "https"):
                targets[s.path or "/"].add(r["path"])
    answers = {}
    with cf.ThreadPoolExecutor(max_workers=LINK_WORKERS) as ex:
        for p, st in zip(sorted(targets), ex.map(lambda p: head(site + p), sorted(targets))):
            answers[p] = st
    for p, st in answers.items():
        rv.compared[("basics", "links")] += 1
        if st in (404, 410):
            for src in sorted(targets[p]):
                rv.add("basics", f"a link to an address that answers {st}", src, None, f"a[href='{p}']", p)
        elif not isinstance(st, int):
            rv.unread.append({"path": p, "width": None, "why": f"link check: {st}"})
    return {"addresses": len(answers), "answered": sum(1 for v in answers.values() if isinstance(v, int))}


def http_head(url: str):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA_TAG})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:                          # noqa: BLE001
        return f"{type(e).__name__}: {e}"[:120]


def http_get(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA_TAG, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


# ── the report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def class_key(f: dict) -> str:
    return f"{CHECKS[f['check']][1]} / {f['shape']}"


def summarise(rv: Review, pages_by_width: dict) -> dict[str, dict]:
    classes: dict[str, dict] = {}
    for f in rv.findings:
        k = class_key(f)
        c = classes.setdefault(k, {"check": f["check"], "number": CHECKS[f["check"]][0], "shape": f["shape"],
                                   "count": 0, "pages": [], "by_width": Counter(), "cases": []})
        c["count"] += 1
        if f["path"] not in c["pages"]:
            c["pages"].append(f["path"])
        c["by_width"][str(f["width"]) if f["width"] else "any"] += 1
        c["cases"].append(f)
    for c in classes.values():
        c["by_width"] = dict(c["by_width"])
        c["of"] = {str(w): rv.compared[(c["check"], w)] for w in pages_by_width if rv.compared[(c["check"], w)]}
        pw = defaultdict(set)
        for f in c["cases"]:
            pw[str(f["width"]) if f["width"] else "any"].add(f["path"])
        c["pages_by_width"] = {w: len(v) for w, v in pw.items()}
    return dict(sorted(classes.items(), key=lambda kv: (ORDER[kv[1]["check"]], -kv[1]["count"], kv[0])))


def queue(out: Path, classes: dict, prev: dict | None, day: dt.date) -> list[str]:
    """QUEUE.md, once per class seen on two consecutive runs (the plan's rule), prefixed ``walk:``."""
    if not prev:
        return []
    q = out / "QUEUE.md"
    text = q.read_text() if q.exists() else ("# Trust reviews: the queue\n\nOne line per finding class seen on two "
                                             "consecutive runs, added once, the day it qualifies. Tick it when the "
                                             "fix is merged or a ruling covers it.\n\n")
    added = []
    for k, c in classes.items():
        marker = f"<!-- {NAME}: {k} -->"
        if marker in text or k not in (prev.get("classes") or {}):
            continue
        text += (f"- [ ] {day.isoformat()} {NAME}: **{k}**: {c['count']} on {len(c['pages'])} page(s) "
                 f"({', '.join(c['pages'][:5])}{', ...' if len(c['pages']) > 5 else ''}). "
                 f"Recommended: {CHECKS[c['check']][2]} {marker}\n")
        added.append(k)
    if added:
        q.write_text(text)
    return added


def verdict_line(classes: dict, walked: dict, not_read: int, pixels: bool, engine: str, sent: int, answered: int) -> str:
    n = sum(c["count"] for c in classes.values())
    pages = len({p for c in classes.values() for p in c["pages"]})
    widths = "; ".join(f"{v:,} pages walked at {w} px" for w, v in walked.items())
    px = (f"pixels checked ({engine})" if pixels else
          f"PIXELS WERE NOT CHECKED: no browser could run ({engine}); only the text checks ran, on the served HTML")
    return (f"VERDICT: {len(classes)} finding class{'es' if len(classes) != 1 else ''} found ({n:,} findings on "
            f"{pages:,} pages); {widths}; {not_read:,} not read; {px}; events and analytics sent: {sent} "
            f"({answered:,} answered inside the browser).")


def render_md(d: dict) -> str:
    L = [d["verdict"], "", f"# The reader walk, {d['date']}", ""]
    w = L.append
    w(f"Trust review 6 (`mfetl review walk`, ETL `moleculefinder_etl/review/walk.py`), run {d['time']} against "
      f"{d['site']} (the snapshot ETL `{d['etl_commit']}` holds is read for what each page should show; refreshed "
      f"{d['snapshot_refreshed']}). Read-only: it changed nothing. "
      f"{'THE TUESDAY LARGER READ' if d['larger'] else 'The daily read'}: {d['pages_total']:,} pages "
      f"({len(d['pinned'])} pinned, {len(d['sample'])} sampled; {d['share_of_sitemap']} of the sitemap's "
      f"{d['sitemap']:,}). {d['seconds']:.0f} seconds. Browser: {d['engine']}. Previous run: {d['previous_run'] or 'none (this is the first)'}.")
    w("")
    w("## Findings, class by class")
    w("")
    w("Each class is the check and the shape. Counts are findings, then pages, at each width, over the pages "
      "checked at that width. A visual finding names its screenshot strip (in `walk-shots/" + d["date"] + "/`). "
      "A class is queued on two consecutive runs.")
    w("")
    if not d["classes"]:
        w("None.")
        w("")
    for k, c in d["classes"].items():
        widths = ", ".join(f"{wd} px: {c['by_width'].get(wd, 0)} on {c['pages_by_width'].get(wd, 0)} of {of} pages"
                           for wd, of in c["of"].items()) or ", ".join(f"{wd}: {n}" for wd, n in c["by_width"].items())
        w(f"### {c['number']}. {k}")
        w(f"- **{c['count']:,} findings on {len(c['pages']):,} page(s)** ({widths}); since the last run: {c['change']}"
          + (f" (in: {', '.join(c['added'])})" if c.get("added") else "")
          + (f" (out: {', '.join(c['left'])})" if c.get("left") else "") + ".")
        for f in c["cases"][:SHOWN]:
            w(f"  - {f['path']} at {f['width'] or 'any'}" + (" px" if f["width"] else "") + (f", `{f['where']}`" if f["where"] else "")
              + (f": {f['detail']}" if f["detail"] else "") + (f" (strip `{f['strip']}`)" if f.get("strip") else ""))
        if len(c["cases"]) > SHOWN:
            w(f"  - and {len(c['cases']) - SHOWN:,} more (the JSON lists every one)")
        w(f"- Recommended: {CHECKS[c['check']][2]}")
        w("")
    if d["gone_since_last_run"]:
        w("Classes found last run and not this run: " + "; ".join(d["gone_since_last_run"]) + ".")
        w("")
    if d["queued_today"]:
        w("Added to QUEUE.md today: " + "; ".join(d["queued_today"]) + ".")
        w("")
    w("## Not read (never counted as fine)")
    w("")
    if not d["not_read"]:
        w("Nothing.")
    for u in d["not_read"]:
        w(f"- {u['path']}" + (f" at {u['width']} px" if u.get("width") else "") + f": {u['why']}")
    w("")
    w("## Events and analytics: nothing reached them")
    w("")
    b = d["blocked"]
    w(f"Every request the two browsers made went through the walk's router. **{b['answered']:,}** requests to the "
      f"event beacon or the analytics were answered inside the browser and never sent "
      f"({', '.join(f'{k}: {v:,}' for k, v in b['by_reason'].items()) or 'none'}; events by name: "
      f"{', '.join(f'{k}: {v:,}' for k, v in b['events'].items()) or 'none'}). Requests to those addresses that left "
      f"the browser: **{b['sent']}**.")
    w("")
    w("## Checked, by check and width")
    w("")
    w("| # | check | " + " | ".join(f"{wd} px pages" for wd in d["walked"]) + " | findings |")
    w("|---|---|" + "---|" * len(d["walked"]) + "---|")
    for ck, (num, title, _) in CHECKS.items():
        cells = " | ".join(f"{d['compared'].get(f'{ck}|{wd}', 0):,}" for wd in d["walked"])
        w(f"| {num} | {title} | {cells} | {sum(c['count'] for c in d['classes'].values() if c['check'] == ck):,} |")
    w("")
    w(f"Links on the pinned pages checked (HEAD, once each): {d['links']['addresses']:,} addresses, "
      f"{d['links']['answered']:,} answered.")
    w("")
    w("## Screenshots")
    w("")
    w(f"`{d['shots_dir']}`: {d['shots']['files']:,} files, {d['shots']['megabytes']:.0f} MB (full page and strips "
      f"{STRIP_H} px tall, at both widths). Kept {SHOTS_KEEP_DAYS} days; this run removed {d['shots']['removed'] or 'nothing'}."
      + (f" Shot to {STRIP_H * MAX_STRIPS:,} px only (taller): {', '.join(d['shots']['cut'])}." if d["shots"]["cut"] else ""))
    w("")
    w("## Timing")
    w("")
    for wd, t in d["timing"].items():
        w(f"- {wd} px: {t.get('walked', t['pages']):,} of {t['pages']:,} pages walked in {t['seconds']:.0f} s ({t['per_page']:.1f} s a "
          f"page walked); {t.get('cached_files', 0):,} versioned files fetched once and answered {t.get('cache_hits', 0):,} times "
          f"from memory; {t.get('prefetches_answered', 0):,} link prefetches answered in the browser.")
    w("")
    w("## The pinned set (walked every day)")
    w("")
    for p, why in PINNED.items():
        w(f"- {p}: {why}" + (f" Also: {', '.join(f'{a} at {'/'.join(map(str, ws))} px' for a, ws in ACTIONS[p].items())}." if p in ACTIONS else ""))
    w("")
    w(f"Sampled today (seed `moleculefinder-walk-{d['date']}`): " + ", ".join(d["sample"]) + ".")
    for n in d["notes"]:
        w("")
        w(f"Note: {n}")
    return "\n".join(L).rstrip() + "\n"


# ── the run ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def clear_old_shots(shots: Path, day: dt.date, keep: int = SHOTS_KEEP_DAYS) -> list[str]:
    """Delete the date folders under ``shots`` older than ``keep`` days (today counts as one); nothing else."""
    gone = []
    if not shots.exists():
        return gone
    for p in sorted(shots.iterdir()):
        if p.is_dir() and re.fullmatch(r"\d{4}-\d\d-\d\d", p.name) and \
                dt.date.fromisoformat(p.name) <= day - dt.timedelta(days=keep):
            shutil.rmtree(p, ignore_errors=True)
            gone.append(p.name)
    return gone


def walk_width(width: int, paths: list[str], site: str, executable: str | None, shots: Path | None, day: dt.date,
               results: list, lock: threading.Lock, state: dict, actions: dict | None = None,
               expect: dict | None = None, deadline: float | None = None, page_limit_s: float = PAGE_LIMIT_S) -> None:
    """Every page at one width. A page that passes ``page_limit_s`` has a browser that stopped answering: it is killed,
    a new one started, and the page read once more; twice on one page is "not read" and the walk goes on. Before
    PASTED-4 one such stall cost every page left at that width and held the whole read to its deadline (2026-12-10, and
    the brief runner's suite on 2026-12-22: 30 minutes, four red tests)."""
    actions = ACTIONS if actions is None else actions
    expect = EXPECT_STATUS if expect is None else expect
    started = time.monotonic()
    try:
        wk = Walker(width, site, executable, shots, day, limit_s=page_limit_s)
    except Exception as e:                          # noqa: BLE001
        state[width] = {"error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
        return
    state[width] = {"version": wk.version, "stalled": []}
    blocker = wk.blocker
    try:
        for i, p in enumerate(paths):
            if deadline is not None and time.monotonic() > deadline:
                with lock:                         # the read's time is up: the rest are "not read", never fine
                    results += [{"path": q, "width": width, "why": "not walked: the read's time ran out"} for q in paths[i:]]
                break
            acts = tuple(a for a, ws in actions.get(p, {}).items() if width in ws)
            for again in (True, False):
                with wk.limit(page_limit_s):
                    r = wk.read(p, acts, expect.get(p, 200))
                if not wk.killed:
                    break
                state[width]["stalled"].append(p)
                wk.close()
                try:
                    wk = Walker(width, site, executable, shots, day, blocker, page_limit_s)
                except Exception as e:              # noqa: BLE001
                    why = f"not read: the browser stopped answering on {p} and a new one would not start ({type(e).__name__})"
                    with lock:
                        results += [{"path": q, "width": width, "why": why} for q in paths[i:]]
                    return
                if not r.get("why"):               # it was read; the browser stalled only as the page closed
                    break
                if not again:
                    r["why"] = f"not read: the browser stopped answering on this page twice ({page_limit_s:g} s each)"
            with lock:
                results.append(r)
    finally:
        state[width].update(blocked=blocker.blocked, leaked=blocker.leaked, seconds=time.monotonic() - started,
                            pages=len(paths), walked=sum(1 for r in results if r.get("width") == width and not r.get("why")),
                            cached_files=len(blocker.cache), cache_hits=blocker.cache_hits,
                            prefetches=blocker.prefetches)
        wk.close()


def run(out: Path = DEFAULT_OUT, snap: Path = SNAP, day: dt.date | None = None, site: str = SITE,
        larger: bool | None = None, browser: str | None = "auto", shots: Path | None = None, sitemap_xml: str | None = None,
        pinned: dict | None = None, sample_size: int | None = None, head=None, get=None, actions: dict | None = None,
        expect: dict | None = None, budget_s: float | None = None) -> dict:
    now = dt.datetime.now().astimezone()
    day = day or now.date()
    larger = is_larger_read(now) if larger is None else larger
    started = time.monotonic()
    deadline = started + (budget_s if budget_s is not None else LARGER_BUDGET_S if larger else DAILY_BUDGET_S)
    pinned = PINNED if pinned is None else pinned
    get = get or http_get
    truth = Truth(snap)
    rules = load_rules(snap=snap)
    allowed = allowed_claim_lines(snap)
    out.mkdir(parents=True, exist_ok=True)
    shots = shots or out / "walk-shots"
    removed = clear_old_shots(shots, day)
    rv = Review()
    # the pages
    try:
        st, xml = (200, sitemap_xml) if sitemap_xml is not None else get(site + "/sitemap.xml")
        smap = sitemap_paths(xml, site) if st == 200 else []
    except Exception as e:                          # noqa: BLE001
        smap = []
        rv.notes.append(f"the sitemap could not be read ({type(e).__name__}): the sample is empty today")
    k = sample_size if sample_size is not None else (SAMPLE_FULL if larger else SAMPLE_DAILY)
    sample = sample_paths(smap, set(pinned), day, k) if smap else []
    paths = list(pinned) + sample
    # the browser, or the text checks alone
    executable = find_browser() if browser == "auto" else browser
    engine, pixels = "", False
    results: list[dict] = []
    state: dict = {}
    try:
        from importlib.metadata import version as _v

        import playwright
        pw_version = _v("playwright")
        del playwright
    except Exception as e:                          # noqa: BLE001
        pw_version, engine = None, f"Playwright is not installed: {type(e).__name__}"
    if pw_version and browser is not None:
        lock = threading.Lock()
        threads = [threading.Thread(target=walk_width, args=(w, paths, site, executable, shots, day, results, lock, state,
                                                             actions, expect, deadline), daemon=True) for w in WIDTHS]
        for t in threads:
            t.start()
        for t in threads:                          # a width that hangs past its time cannot hold the report back
            t.join(timeout=max(1.0, deadline - time.monotonic()) + JOIN_GRACE_S)
        hung = [w for w, t in zip(WIDTHS, threads) if t.is_alive()]
        if hung:
            with lock:
                done = {(r["path"], r.get("width")) for r in results}
                results += [{"path": p, "width": w, "why": "not read: the browser at this width stopped answering"}
                            for w in hung for p in paths if (p, w) not in done]
                results = list(results)            # the hung thread's later appends land in the old list, not the report
            rv.notes.append(f"the browser at {', '.join(f'{w} px' for w in hung)} stopped answering; its unread pages are listed")
        for w, s in sorted(state.items()):
            for p, n in Counter(s.get("stalled") or []).items():
                rv.notes.append(f"the browser at {w} px stopped answering on {p}{' twice' if n > 1 else ''} and was replaced"
                                + ("" if n > 1 else "; the page was read again"))
        errs = {w: s["error"] for w, s in state.items() if "error" in s}
        if len(errs) == len(WIDTHS):
            engine = f"the browser would not start: {errs[WIDTHS[0]]}"
        else:
            pixels = True
            ver = next(s["version"] for s in state.values() if "version" in s)
            engine = (f"{Path(executable).name if executable else 'Playwright Chromium'} {ver} (Chromium), headless, "
                      f"driven by Playwright {pw_version}")
            for w, e in errs.items():
                rv.notes.append(f"the {w} px browser would not start ({e}): nothing was read at that width")
    elif browser is None:
        engine = "no browser asked for (--no-browser)"
    if not pixels:
        for p in paths:
            if p == EMBED_HOST:
                continue
            if time.monotonic() > deadline:
                results.append({"path": p, "width": None, "why": "not read: the read's time ran out"})
                continue
            try:
                stt, raw = get(site + p)
            except Exception as e:                  # noqa: BLE001
                results.append({"path": p, "width": None, "why": f"{type(e).__name__}: {e}"[:160]})
                continue
            want = (EXPECT_STATUS if expect is None else expect).get(p, 200)
            r = {"path": p, "width": None, "status": stt, "served": raw}
            if stt != want:
                r["why"] = f"HTTP {stt}" + (f" (expected {want})" if want != 200 else "")
            else:
                r["probe"] = html_probe(raw)
            results.append(r)
    # the checks
    reads = [r for r in results if not r.get("why")]
    for r in results:
        if r.get("why"):
            rv.unread.append({"path": r["path"], "width": r.get("width"), "why": r["why"]})
    home_dates = set()
    for r in reads:
        if r["path"] == "/":
            for b in (r.get("probe") or {}).get("blocks") or []:
                home_dates |= set(_REFRESHED.findall(b["text"]))
    counted: set = set()
    order = {p: i for i, p in enumerate(paths)}
    for r in sorted(reads, key=lambda r: (order.get(r["path"], 1 << 30), r.get("width") or 0)):
        check_page(rv, r, truth, rules, allowed, home_dates, counted, pixels)
    links = check_links(rv, reads, site, head, pinned)
    # the report
    walked = {}
    for w in (WIDTHS if pixels else (None,)):
        walked[str(w) if w else "text only"] = sum(1 for r in reads if r.get("width") == w)
    pages_by_width = list(WIDTHS) if pixels else [None]
    classes = summarise(rv, pages_by_width)
    prev = shared.previous_report(out, day, NAME)
    pc = (prev or {}).get("classes") or {}
    for kk, c in classes.items():
        before = pc.get(kk)
        c["change"] = "first run" if prev is None else "new" if before is None else f"{c['count'] - before['count']:+d}"
        if before:
            c["added"] = sorted(set(c["pages"]) - set(before["pages"]))[:20]
            c["left"] = sorted(set(before["pages"]) - set(c["pages"]))[:20]
    gone = sorted(set(pc) - set(classes)) if prev else []
    blocked = [b for s in state.values() for b in s.get("blocked") or []]
    leaked = [b for s in state.values() for b in s.get("leaked") or []]
    bstats = {"answered": len(blocked), "sent": len(leaked),
              "by_reason": dict(Counter(b["why"] for b in blocked).most_common()),
              "events": dict(Counter(b.get("event") or "?" for b in blocked if b.get("event") is not None or "/api/e" in b["url"]).most_common())}
    not_read = rv.unread
    verdict = verdict_line(classes, walked, len(not_read), pixels, engine, bstats["sent"], bstats["answered"])
    queued = queue(out, classes, prev, day)
    folder = shots / day.isoformat()
    files = list(folder.glob("*.jpg")) if folder.exists() else []
    timing = {str(w): {"pages": s.get("pages", 0), "walked": s.get("walked", s.get("pages", 0)), "seconds": s.get("seconds", 0.0),
                       "cached_files": s.get("cached_files", 0), "cache_hits": s.get("cache_hits", 0),
                       "prefetches_answered": s.get("prefetches", 0),
                       # per page WALKED (2026-12-01 divided 3,000 s by 1,143 pages when 590 were walked: "2.6 s", really 5.1)
                       "per_page": (s.get("seconds", 0.0) / max(1, s.get("walked", s.get("pages", 0)))) if s.get("pages") else 0.0}
              for w, s in sorted(state.items()) if "seconds" in s}
    data = {
        "verdict": verdict, "date": day.isoformat(), "time": now.isoformat(timespec="seconds"), "site": site,
        "etl_commit": shared.etl_commit(), "snapshot_refreshed": truth.meta.get("refreshed"), "larger": larger,
        "seconds": time.monotonic() - started, "engine": engine, "pixels": pixels,
        "pages_total": len(paths), "pinned": list(pinned), "sample": sample, "sitemap": len(smap),
        "share_of_sitemap": f"{100 * len(set(paths) & set(smap)) / len(smap):.0f}%" if smap else "none",
        "walked": walked, "classes": {kk: {**c, "cases": c["cases"]} for kk, c in classes.items()},
        "gone_since_last_run": gone, "previous_run": (prev or {}).get("date"), "not_read": not_read,
        "compared": {f"{ck}|{w}": n for (ck, w), n in rv.compared.items()}, "links": links,
        "blocked": bstats, "blocked_requests": blocked[:500], "queued_today": queued, "notes": rv.notes,
        "timing": timing,
        "shots_dir": str(folder), "shots": {"files": len(files), "megabytes": sum(f.stat().st_size for f in files) / 1e6,
                                            "removed": ", ".join(removed),
                                            "cut": sorted({f"{r['path']} at {r['width']} px" for r in reads if (r.get('shots') or {}).get('cut')})},
        "pages": [{"path": r["path"], "width": r.get("width"), "status": r.get("status"), "seconds": r.get("seconds"),
                   "why": r.get("why"), "shots": r.get("shots")} for r in sorted(results, key=lambda r: (order.get(r["path"], 0), r.get("width") or 0))],
    }
    (out / f"{NAME}-{day.isoformat()}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n")
    (out / f"{NAME}-{day.isoformat()}.md").write_text(render_md(data))
    return data


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mfetl review walk", description=__doc__.split("\n\n")[0])
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="the reports folder (default: ../trust-reports)")
    p.add_argument("--snapshot", type=Path, default=SNAP, help="the snapshot to read (default: this checkout's)")
    p.add_argument("--date", type=dt.date.fromisoformat, default=None, help="the run's date (default: today)")
    p.add_argument("--site", default=SITE, help="the site to walk (default: the live site)")
    p.add_argument("--browser", default="auto", help="the browser to drive (default: the first of BROWSERS that exists)")
    p.add_argument("--no-browser", action="store_true", help="the text checks only, on the served HTML (pixels not checked)")
    p.add_argument("--sample-size", type=int, default=None, help="how many sampled pages (default: the daily or the larger read's)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--full", action="store_true", help="the Tuesday larger read, any day or time")
    g.add_argument("--sample", action="store_true", help="the daily read, even on a Tuesday morning after 08:30")
    a = p.parse_args(argv)
    try:
        a.out.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"review walk: could not run: the reports folder {a.out}: {e}", file=sys.stderr)
        return 2
    try:
        data = run(out=a.out, snap=a.snapshot, day=a.date, site=a.site.rstrip("/"),
                   larger=True if a.full else False if a.sample else None,
                   browser=None if a.no_browser else a.browser, sample_size=a.sample_size)
    except Exception as e:                          # noqa: BLE001 (could not run: say why, exit non-zero)
        why = f"{type(e).__name__}: {e}"
        shared.heartbeat(a.out, "could not run", f"COULD NOT RUN: {why}"[:400], 2, reason=why[:400], name=NAME)
        print(f"review walk: could not run: {why}", file=sys.stderr)
        return 2
    report = str(a.out / f"{NAME}-{data['date']}.md")
    shared.heartbeat(a.out, "ran", data["verdict"], 0, report=report, name=NAME)
    print(data["verdict"])
    print(f"report: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
