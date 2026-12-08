"""A class that only compares the live site with main's data, while the week's refresh is unpublished (the
weekly-failure brief of 2026-12-08, section C).

THE INCIDENT. Monday 2026-12-07's refresh committed its data to the ETL's main and then never published (the web's data
PR stopped on a red test). From that Monday the facts and findings reviews, which read main's snapshot as the truth,
compared the live site (still on 2026-11-30's data) with main's (2026-12-07) and reported "new" classes that were no
fault at all: the data date against meta.json, the live findings files against the snapshot, the label versions. Two
were ELIGIBLE for the fix agent on 2026-12-08 (qb9da26, qba17bd), seven more by 12:30. The only guard was the fix job's
Monday check (``fix.weekly_pending``), which knows nothing of classes and nothing of a Tuesday.

THE RULE, on any day. The refresh is UNPUBLISHED when the live site's data date is older than main's ``meta.json``
``refreshed`` (each review reads the live date from what it already fetches: the pages' "Data refreshed" line, the live
findings files' ``snapshot_date``). While it is, each class in ``LAG`` (the classes whose only comparison is the live
site against main's data) is marked ``waiting``: its change reads "waiting on the weekly refresh", never "new"; it is
never added to QUEUE.md; the fix gate gives a line already queued for it the verdict WAITING, never ELIGIBLE; the
morning email says it once, on one line, and never under NEW TODAY; Cowork's file has one line for all of them. Once the
refresh publishes, the live date equals main's and the classes leave the reports by themselves; one that stays is a real
fault and is treated as any other class.
"""
from __future__ import annotations

import datetime as dt

WORDS = "waiting on the weekly refresh"


def _facts(c: dict) -> bool:
    return c.get("fact") == "data date" and c.get("against") == "meta.json"


def _findings(c: dict) -> bool:
    shape = c.get("shape") or ""
    return ((c.get("check") == "recomputed" and shape == "the live file is not the snapshot main holds")
            or (c.get("check") == "labels" and shape.endswith("is not the snapshot's"))
            or (c.get("check") == "date" and shape == "the published data is not the snapshot main holds"))


#: The classes whose only comparison is the live site against main's data, per review.
LAG = {"facts": _facts, "findings": _findings}


def is_lag(review: str, c: dict) -> bool:
    test = LAG.get(review)
    return bool(test and test(c))


def _date(v) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def unpublished(live, main) -> bool:
    """True when the live site's data date is older than main's (both ISO dates; unknown is never unpublished)."""
    lv, mn = _date(live), _date(main)
    return bool(lv and mn and lv < mn)


def mark(review: str, classes: dict, live, main) -> list[str]:
    """Mark each lag class waiting while the refresh is unpublished; the keys marked."""
    if not unpublished(live, main):
        return []
    marked = []
    for k, c in classes.items():
        if is_lag(review, c):
            c["waiting"] = f"{WORDS} (the live site is on data of {_date(live)}, main on {_date(main)})"
            c["change"] = WORDS
            c["queue"] = f"never while {WORDS}"
            marked.append(k)
    return marked


def is_waiting(c: dict | None) -> bool:
    return bool(c and c.get("waiting"))


def waiting_keys(data: dict) -> list[str]:
    return [k for k, c in ((data or {}).get("classes") or {}).items() if isinstance(c, dict) and c.get("waiting")]
