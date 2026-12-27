"""THE ONE PLACE EVERY UPSTREAM READ GOES THROUGH (brief queue-text-b-2026-12 item 1, 2026-12-26).

Wikidata (the query service and the API), PubChem (PUG-REST and PUG-View), DailyMed, Drugs@FDA, the FDA's UNII table,
the EMA's medicines file and Wikipedia's page views are read with ``fetch`` and nothing else (tests/test_upstream.py
fails a module that calls ``requests`` or ``urllib`` for one of them on its own). Until now each source had its own
rule: PubChem and the UNII table retried a few statuses, DailyMed tried three times, Wikidata and the two registers
not at all, and none of them retried an answer cut off in the middle, so one dropped connection could fail a Monday.

THE RULE. A read is tried again, at most ``RETRIES`` (3) times, only when the failure is one that passes by itself:

* the answer was cut off: fewer bytes than the server announced, or a body that does not read as the JSON, XML or zip
  it should be (the query service answers 200 and then stops in the middle of the JSON when it runs out of time);
* the connection was reset or dropped, or could not be opened;
* the server went quiet (a timeout, before or in the middle of the answer);
* HTTP 429 (asked too often) or any 5xx.

Before each retry it waits ``BACKOFF_S`` (5, 20, then 60 seconds), or what the server asks in ``Retry-After`` when that
is longer, up to ``RETRY_AFTER_MAX_S`` (5 minutes). Each retry is one WARNING in the log naming the read. Anything else
(a 4xx, a certificate that does not verify, a bad address) fails at once, and a fourth failure of the first kind fails
too, with the error the last try gave: the caller's run stops, as before. A partial answer is never returned.

``missing`` names the statuses that are an answer and not a failure (PubChem's 404, "no such annotation"): the read then
returns None.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import io
import json
import logging
import time
import xml.etree.ElementTree as ET
import zipfile

import requests

from ..config import USER_AGENT

log = logging.getLogger("mfetl.upstream")

RETRIES = 3                                  # so at most four tries
BACKOFF_S = (5.0, 20.0, 60.0)                # before the first, second and third retry
RETRY_AFTER_MAX_S = 300.0                    # a server that asks for longer gets this long

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT
_sleep = time.sleep                          # the tests replace it


class CutOff(requests.RequestException):
    """The answer stopped before its end (or does not read as what it should be)."""


# ── how an answer is read whole ───────────────────────────────────────────────────────────────────────────────────────
# A reader raises ValueError, ET.ParseError or zipfile.BadZipFile on a body that is not whole; ``fetch`` calls that a cut.
def as_json(r: requests.Response):
    return r.json()


def as_xml_bytes(r: requests.Response) -> bytes:
    """The document's bytes, once it has parsed to its last tag."""
    ET.fromstring(r.content)
    return r.content


def as_json_bytes(r: requests.Response) -> bytes:
    json.loads(r.content)
    return r.content


def as_zip_bytes(r: requests.Response) -> bytes:
    """The archive's bytes, once its directory (the last thing in the file) reads."""
    with zipfile.ZipFile(io.BytesIO(r.content)):
        return r.content


_NOT_WHOLE = (ValueError, ET.ParseError, zipfile.BadZipFile)


# ── what is tried again ───────────────────────────────────────────────────────────────────────────────────────────────
def _passes_by_itself(exc: BaseException) -> bool:
    """A failure of the connection that another try may not meet."""
    if isinstance(exc, requests.exceptions.SSLError):
        return "CERTIFICATE_VERIFY_FAILED" not in str(exc)       # a dropped TLS connection, not a bad certificate
    return isinstance(exc, (CutOff, requests.exceptions.ConnectionError, requests.exceptions.Timeout,
                            requests.exceptions.ChunkedEncodingError, requests.exceptions.ContentDecodingError))


def _busy(status: int) -> bool:
    return status == 429 or 500 <= status <= 599


def _retry_after(r: requests.Response) -> float:
    """``Retry-After`` in seconds (a number, or a date), 0 when absent or unreadable, at most RETRY_AFTER_MAX_S."""
    text = str(r.headers.get("Retry-After") or "").strip()
    if not text:
        return 0.0
    if text.isdigit():
        asked = float(text)
    else:
        try:
            when = email.utils.parsedate_to_datetime(text)
        except (TypeError, ValueError):
            return 0.0
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.UTC)
        asked = (when - dt.datetime.now(dt.UTC)).total_seconds()
    return min(max(asked, 0.0), RETRY_AFTER_MAX_S)


def _short_body(r: requests.Response) -> str | None:
    """Why the body is not all there, by the server's own count, or None. (urllib3 raises on most of these itself; this
    holds whatever version is installed. A compressed body's announced length is not its decoded one, so it is left to
    urllib3 and to the reader.)"""
    said = str(r.headers.get("Content-Length") or "")
    if said.isdigit() and not r.headers.get("Content-Encoding") and len(r.content) < int(said):
        return f"{len(r.content)} of {said} bytes arrived"
    return None


# ── the read ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def fetch(name: str, url: str, *, read=as_json, timeout: float, method: str = "GET", params: dict | None = None,
          data=None, headers: dict | None = None, missing: tuple[int, ...] = (), before=None, answered=None):
    """One upstream read, whole or not at all (THE RULE, above). ``name`` is what the log calls it ("wikidata
    descriptions", "dailymed label <set id>"). ``read`` turns a good answer into the value returned. ``before()`` runs
    before every try (a source's own pacing) and ``answered(response, started)`` after every answer, good or not
    (PubChem's throttle log)."""
    for attempt in range(RETRIES + 1):
        if before is not None:
            before()
        started = time.monotonic()
        asked = 0.0
        try:
            r = _session.request(method, url, params=params, data=data, headers=headers, timeout=timeout)
            if answered is not None:
                answered(r, started)
            if r.status_code in missing:
                return None
            if _busy(r.status_code):
                asked = _retry_after(r)
                r.raise_for_status()
            r.raise_for_status()                                 # a 4xx: not tried again
            short = _short_body(r)
            if short:
                raise CutOff(f"the answer was cut off: {short}", response=r)
            try:
                return read(r)
            except _NOT_WHOLE as exc:
                raise CutOff(f"the answer was cut off or is not what it should be ({type(exc).__name__}: {exc})",
                             response=r) from exc
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else 0
            again = _busy(status) or _passes_by_itself(exc)
            if not again or attempt == RETRIES:
                if again:
                    log.error("upstream %s: failed %d times, giving up (%s: %s)", name, attempt + 1,
                              type(exc).__name__, exc)
                raise
            wait = max(BACKOFF_S[attempt], asked)
            log.warning("upstream %s: %s: %s. Retrying in %.0f s (retry %d of %d)", name, type(exc).__name__, exc,
                        wait, attempt + 1, RETRIES)
            _sleep(wait)
    raise AssertionError("unreachable: the last try returns or raises")
