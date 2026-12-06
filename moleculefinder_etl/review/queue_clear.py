"""Clearing QUEUE.md (TRUST-8C section 4.2): the queue never cleared, so the morning email's "Still open" went stale (on
2026-11-30 it listed 13 reader-walk classes a day after they were fixed).

The morning email runs this every day before it reads the queue (``mail.gather``):
- a review's class line (``<!-- <review>: <class> -->``) is ticked once the class has been ABSENT from that review's
  report on two consecutive runs after it was last seen, with "<today> cleared: not seen since <last seen>". A class
  last seen on a Tuesday full read (facts ``mode: full``, sources ``full``, the walk's ``larger`` read) needs two full
  reads without it, because the daily reads do not cover every page;
- a chemistry line of kind FACT or COPY RULE (``<!-- chemistry: <page> | <sha> -->``) is ticked when its quoted sentence
  no longer appears on the live page (a DRAWING line quotes the picture, not page text, and waits for a person), with "<today> cleared: its sentence no longer appears on the live page". A page that cannot be read is
  left as it is.
Only unticked lines are touched; nothing else in the file changes. A dry run computes the same and writes nothing.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import urllib.request
from pathlib import Path

SITE = "https://moleculefinder.com"
UA = "MoleculeFinder-trust-review/1 (morning email, queue; +https://moleculefinder.com/about)"
DAY_RE = r"\d{4}-\d\d-\d\d"
LINE = re.compile(rf"^- \[ \] ({DAY_RE}) (\w+): .*<!-- (\w+): (.+?) -->")
SENTENCE = re.compile(r'\*\*: "(.*?)"\. Proposed:')
KIND = re.compile(r"chemistry: \*\*/\S+: ([A-Z ]+): ")
#: The chemistry kinds whose quoted text is a sentence on the page. A DRAWING finding quotes what the picture shows, which
#: is no page text, so it is never cleared by its absence (fluorine's, 2026-11-30, held for the freeze release).
SENTENCE_KINDS = ("FACT", "COPY RULE")


def _full(name: str, data: dict) -> bool:
    """True for a Tuesday full read, which covers pages the daily reads do not."""
    return {"facts": data.get("mode") == "full", "sources": bool(data.get("full")),
            "walk": bool(data.get("larger"))}.get(name, False)


def reports(out: Path, name: str) -> list[tuple[dt.date, dict]]:
    """A review's dated reports (``<name>-<date>.json``; a file with a suffix is a one-off copy, never read), oldest first."""
    found = []
    for f in out.glob(f"{name}-*.json"):
        m = re.fullmatch(rf"{name}-({DAY_RE})\.json", f.name)
        if not m:
            continue
        try:
            data = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            found.append((dt.date.fromisoformat(m.group(1)), data))
    return sorted(found, key=lambda x: x[0])


def class_cleared(reps: list[tuple[dt.date, dict]], name: str, cls: str, opened: dt.date) -> tuple[bool, dt.date]:
    """(absent on two consecutive covering runs since it was last seen, the date it was last seen)."""
    seen = [(d, data) for d, data in reps if cls in (data.get("classes") or {})]
    last, last_data = seen[-1] if seen else (opened, {})
    need_full = _full(name, last_data)
    after = [d for d, data in reps if d > last and (not need_full or _full(name, data))]
    return len(after) >= 2, last


def page_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return _norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(s.split())


def _words(s: str) -> str:
    """Words only, in order (case, punctuation and spacing ignored). A page renders a list as one element per item, so its
    text reads "Alcohols , Aromatics" where the quoted sentence reads "Alcohols, Aromatics": compared as they were, the
    sentence looked gone and two real findings (ipratropium bromide, fosfomycin) were ticked on 2026-12-02 (TRUST-11A)."""
    return " " + " ".join(re.findall(r"[0-9a-z]+", _norm(s).lower())) + " "


def _get(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace") if r.status == 200 else None
    except Exception:                                   # noqa: BLE001 (a page not read is left as it is)
        return None


def clear(out: Path, day: dt.date, get=None, write: bool = True, site: str = SITE) -> tuple[str | None, list[str]]:
    """Tick what has cleared. Returns (the queue's text after, the lines ticked in words)."""
    q = out / "QUEUE.md"
    try:
        text = q.read_text()
    except OSError:
        return None, []
    get = get or _get
    cache: dict[str, list] = {}
    pages: dict[str, str | None] = {}
    lines, ticked = text.split("\n"), []
    for i, ln in enumerate(lines):
        m = LINE.match(ln)
        if not m:
            continue
        opened, review, key = dt.date.fromisoformat(m.group(1)), m.group(3), m.group(4)
        note = None
        if review == "chemistry":
            s = SENTENCE.search(ln)
            k = KIND.search(ln)
            page = key.split(" | ")[0]
            if not s or not page.startswith("/") or not k or k.group(1) not in SENTENCE_KINDS:
                continue
            if page not in pages:
                raw = get(site + page)
                pages[page] = page_text(raw) if raw else None
            if pages[page] is not None and _words(s.group(1)) not in _words(pages[page]):
                note = f"{day.isoformat()} cleared: its sentence no longer appears on the live page."
        else:
            if review not in cache:
                cache[review] = reports(out, review)
            done, last = class_cleared(cache[review], review, key, opened)
            if done:
                note = f"{day.isoformat()} cleared: not seen since {last.isoformat()}."
        if note:
            lines[i] = ln.replace("- [ ] ", "- [x] ", 1) + " " + note
            ticked.append(f"{review}: {key} ({note})")
    new = "\n".join(lines)
    if ticked and write:
        q.write_text(new)
    return new, ticked
