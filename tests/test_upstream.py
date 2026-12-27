"""Every upstream read goes through one place, and a dropped one is tried again (brief queue-text-b-2026-12 item 1).

A real server on this machine cuts an answer in the middle, resets the connection, goes quiet, and answers 429 then
200; ``sources/upstream.fetch`` meets each over a real socket. Only the waiting between tries is replaced.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import http.server
import io
import json
import logging
import re
import socket
import struct
import threading
import zipfile
from pathlib import Path

import pytest
import requests

from moleculefinder_etl import licences
from moleculefinder_etl.sources import (
    dailymed,
    fda_unii,
    pageviews,
    pubchem,
    upstream,
    wikidata,
)

PACKAGE = Path(upstream.__file__).resolve().parents[1]
WHOLE = {"name": "caffeine", "names": ["guaranine", "theine"]}


class Server:
    """Answers each request with the next step of ``script``: a function of the request handler."""

    def __init__(self):
        self.script: list = []
        self.seen: list[str] = []
        self.quiet = threading.Event()                       # set when the test is over: a stalled answer ends then
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def _go(self):
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                outer.seen.append(f"{self.command} {self.path}")
                self.close_connection = True
                outer.script.pop(0)(self)

            do_GET = do_POST = _go

            def log_message(self, *a):
                pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.httpd.handle_error = lambda *a: None            # a connection the test broke on purpose
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/read"
        threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.quiet.set()
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def server():
    s = Server()
    yield s
    s.close()


@pytest.fixture
def waits(monkeypatch):
    out: list[float] = []
    monkeypatch.setattr(upstream, "_sleep", out.append)
    return out


# ── what the server does ──────────────────────────────────────────────────────────────────────────────────────────────
def whole(h, body: bytes = json.dumps(WHOLE).encode()):
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body)


def cut(h):
    """Says how long the answer is, sends half of it and hangs up."""
    body = json.dumps(WHOLE).encode()
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body[:len(body) // 2])


def cut_unannounced(h):
    """The query service's way: 200, no length, and the JSON stops in the middle."""
    h.send_response(200)
    h.end_headers()
    h.wfile.write(json.dumps(WHOLE).encode()[:20])


def reset(h):
    """Closes with a TCP reset and no answer."""
    h.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    h.connection.close()


def status(code: int, retry_after: str | None = None):
    def step(h):
        h.send_response(code)
        if retry_after is not None:
            h.send_header("Retry-After", retry_after)
        h.send_header("Content-Length", "0")
        h.end_headers()
    return step


def fetch(server, **kw):
    return upstream.fetch("test read", server.url, **{"timeout": 5, **kw})


# ── the rule ──────────────────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("failure", [cut, cut_unannounced, reset, status(429), status(500), status(502), status(503),
                                     status(504), status(520)],
                         ids=["cut", "cut-unannounced", "reset", "429", "500", "502", "503", "504", "520"])
def test_one_failure_that_passes_by_itself_is_retried_and_the_whole_answer_returned(server, waits, failure, caplog):
    server.script = [failure, whole]
    with caplog.at_level(logging.WARNING, logger="mfetl"):
        assert fetch(server) == WHOLE
    assert len(server.seen) == 2 and waits == [upstream.BACKOFF_S[0]]
    lines = [r.getMessage() for r in caplog.records]
    assert len(lines) == 1 and lines[0].startswith("upstream test read: ") and "retry 1 of 3" in lines[0]


def test_a_server_that_goes_quiet_is_a_timeout_and_is_retried(server, waits):
    def quiet(h):
        server.quiet.wait(10)

    def quiet_in_the_middle(h):
        h.send_response(200)
        h.send_header("Content-Length", "500")
        h.end_headers()
        h.wfile.write(b'{"name": "caf')
        h.wfile.flush()
        server.quiet.wait(10)

    server.script = [quiet, quiet_in_the_middle, whole]
    assert fetch(server, timeout=0.3) == WHOLE
    assert len(server.seen) == 3 and waits == list(upstream.BACKOFF_S[:2])


@pytest.mark.parametrize("failure, error", [
    (cut, requests.RequestException), (cut_unannounced, upstream.CutOff), (reset, requests.exceptions.ConnectionError),
    (status(429), requests.HTTPError), (status(503), requests.HTTPError)],
    ids=["cut", "cut-unannounced", "reset", "429", "503"])
def test_a_fourth_failure_fails_loudly_and_no_partial_answer_comes_back(server, waits, failure, error, caplog):
    server.script = [failure] * 4 + [whole]
    with caplog.at_level(logging.WARNING, logger="mfetl"), pytest.raises(error):
        fetch(server)
    assert len(server.seen) == 4 and waits == list(upstream.BACKOFF_S)
    assert [r.levelname for r in caplog.records] == ["WARNING"] * 3 + ["ERROR"]
    assert all("test read" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("code", [400, 401, 403, 404, 414])
def test_anything_else_fails_at_once(server, waits, code):
    server.script = [status(code), whole]
    with pytest.raises(requests.HTTPError):
        fetch(server)
    assert len(server.seen) == 1 and waits == []


def test_a_status_that_is_an_answer_is_none_and_not_a_failure(server, waits):
    server.script = [status(404), whole]
    assert fetch(server, missing=(404,)) is None
    assert len(server.seen) == 1 and waits == []


def test_a_bad_certificate_is_not_retried_and_a_dropped_tls_connection_is():
    ssl = requests.exceptions.SSLError
    assert not upstream._passes_by_itself(ssl("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed"))
    assert upstream._passes_by_itself(ssl("[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred"))
    assert not upstream._passes_by_itself(requests.exceptions.InvalidURL("x"))


# ── Retry-After ───────────────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("asked, waited", [("2", 5.0), ("90", 90.0), ("300", 300.0), ("3600", 300.0), ("soon", 5.0)])
def test_retry_after_is_honored_up_to_five_minutes(server, waits, asked, waited):
    server.script = [status(429, asked), whole]
    assert fetch(server) == WHOLE
    assert waits == [waited]


def test_retry_after_may_be_a_date(server, waits):
    when = dt.datetime.now(dt.UTC) + dt.timedelta(seconds=120)
    server.script = [status(503, email.utils.format_datetime(when, usegmt=True)), whole]
    assert fetch(server) == WHOLE
    assert 100 < waits[0] <= 120


# ── each source, through the same place ───────────────────────────────────────────────────────────────────────────────
SETID = "00000000-0000-0000-0000-000000000000"


def _zip_of(name: str, text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, text)
    return buf.getvalue()


@pytest.fixture
def pointed(server, waits, monkeypatch, tmp_path):
    """Every source's address points at the local server; no source waits for its own pacing."""
    for mod, names in ((wikidata, ("WDQS_ENDPOINT", "WIKIDATA_API")), (pubchem, ("PUBCHEM_REST", "PUBCHEM_VIEW")),
                       (pageviews, ("WIKIMEDIA_PAGEVIEWS",)), (licences, ("FDA_ZIP_URL", "EMA_JSON_URL"))):
        for n in names:
            monkeypatch.setattr(mod, n, server.url)
    monkeypatch.setattr(dailymed, "SPL_URL", server.url + "/{setid}.xml")
    monkeypatch.setattr(dailymed, "_MIN_INTERVAL", 0)
    monkeypatch.setattr(pubchem, "_throttle", lambda: None)
    monkeypatch.setattr(pubchem, "posts", [])
    monkeypatch.setattr(pubchem, "RAW_CACHE", tmp_path)
    monkeypatch.delenv("MFETL_INPUTS", raising=False)
    return server


def _json(body) -> callable:
    return lambda h: whole(h, json.dumps(body).encode())


XML = b'<document xmlns="urn:hl7-org:v3"><title>Example</title></document>'
ZIP = _zip_of("UNII_Records_1Jan2026.txt", "UNII\n")

SOURCES = {
    "wikidata query service": (lambda s: wikidata.sparql("SELECT", method="POST"),
                               _json({"results": {"bindings": [{"cid": {"value": "2519"}}]}}), [{"cid": "2519"}]),
    "wikidata names": (lambda s: wikidata.names_for_qids(["Q1"]),
                       _json({"entities": {"Q1": {"labels": {"en": {"value": "x"}}}}}),
                       {"Q1": {"label": "x", "aliases": []}}),
    "pubchem properties": (lambda s: pubchem.properties([2519]),
                           _json({"PropertyTable": {"Properties": [{"CID": 2519}]}}), [{"CID": 2519}]),
    "pubchem Toxicity": (lambda s: pubchem.pug_view(2519, "Toxicity"), _json({"Record": {}}), {"Record": {}}),
    "dailymed label": (lambda s: dailymed._get_xml(SETID), lambda h: whole(h, XML), XML),
    "FDA UNII table": (lambda s: fda_unii.download(s.url), lambda h: whole(h, ZIP), ZIP),
    "wikipedia page views": (lambda s: pageviews.monthly_average("Caffeine"),
                             _json({"items": [{"views": 10}, {"views": 20}]}), 15),
}


@pytest.mark.parametrize("name", SOURCES)
def test_each_source_retries_a_cut_answer_and_logs_its_own_name(pointed, waits, name, caplog):
    read, good, value = SOURCES[name]

    def half(h):                                             # the good answer, cut with no length announced
        sent = io.BytesIO()
        real, h.wfile = h.wfile, sent
        good(h)
        h.wfile = real
        head, body = sent.getvalue().split(b"\r\n\r\n", 1)
        head = re.sub(rb"\r\nContent-Length: \d+", b"", head)
        h.wfile.write(head + b"\r\n\r\n" + body[:len(body) - 8])

    pointed.script = [half, status(429), good]
    with caplog.at_level(logging.WARNING, logger="mfetl"):
        assert read(pointed) == value
    lines = [r.getMessage() for r in caplog.records]
    assert len(lines) == 2 and all(name in ln for ln in lines) and waits == list(upstream.BACKOFF_S[:2])


def test_the_two_registers_are_read_whole_or_not_at_all(pointed, waits, tmp_path):
    register, ema = _zip_of("Products.txt", "x" * 500), b'{"data": []}'
    pointed.script = [lambda h: whole(h, register[:300]), lambda h: whole(h, register),
                      lambda h: whole(h, ema[:6]), lambda h: whole(h, ema)]
    a, b = licences.download(tmp_path / "regulators")
    assert a.read_bytes() == register and b.read_bytes() == ema and len(pointed.seen) == 4


def test_a_label_that_keeps_failing_raises_dailymeds_own_error(pointed, waits):
    pointed.script = [status(503)] * 4
    with pytest.raises(dailymed.DailyMedError, match=SETID):
        dailymed.fetch(SETID)


def test_a_failed_page_view_read_is_not_written_down_as_zero(pointed, waits, monkeypatch, tmp_path):
    from moleculefinder_etl.transform import canon
    monkeypatch.setattr(canon, "RAW_CACHE", tmp_path)
    pointed.script = [status(503)] * 4
    with pytest.raises(requests.HTTPError):
        canon._pageviews_cached("Caffeine")
    assert not list((tmp_path / "pageviews").glob("*.json"))


# ── and nothing reads an upstream any other way ───────────────────────────────────────────────────────────────────────
# What may call the network itself: the shared read; the publishers (Zenodo, the mirrors), which write; the build's own
# inputs archive on GitHub; the news job and the loader (protected, their own rules); the reviews (their own checkers).
OWN_NETWORK = {"sources/upstream.py", "zenodo.py", "mirrors.py", "inputs.py", "news.py"}
CALL = re.compile(r"requests\.(?:get|post|put|head|request|Session)\b|urlopen\(|httpx\.(?:get|post|Client)\b"
                  r"|http\.client|from requests import (?!RequestException\b)")


def test_no_module_reads_an_upstream_on_its_own():
    found = []
    for p in sorted(PACKAGE.rglob("*.py")):
        rel = p.relative_to(PACKAGE).as_posix()
        if rel in OWN_NETWORK or rel.startswith(("review/", "load/")):
            continue
        found += [f"{rel}: {ln.strip()}" for ln in p.read_text().splitlines()
                  if CALL.search(ln) and not ln.lstrip().startswith("#")]
    assert not found, "an upstream read outside sources/upstream.py:\n" + "\n".join(found)
