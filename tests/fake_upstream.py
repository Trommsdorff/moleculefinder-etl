"""Stand-ins for an upstream server, for the tests of the sources (brief queue-text-b-2026-12 item 1, 2026-12-26).

Every upstream read goes through ``sources/upstream.fetch``, which sends it on one session, so a test replaces that
session's ``request`` and nothing else. The answers are real ``requests.Response`` objects, so the code under test
reads a status, a header and a body as it would live. The real failures (a cut, a reset, a stall) are tested against a
real local server in tests/test_upstream.py.
"""
from __future__ import annotations

import json

import requests

from moleculefinder_etl.sources import upstream


def answer(body=None, status: int = 200, headers: dict | None = None, url: str = "https://upstream.test/") -> requests.Response:
    """A whole answer: ``body`` as JSON, or as it is when it is bytes."""
    r = requests.Response()
    r.status_code = status
    r.url = url
    r._content = body if isinstance(body, bytes) else json.dumps(body).encode()
    r.headers.update(headers or {})
    return r


def install(monkeypatch, get=None, post=None) -> None:
    """Send every upstream read to ``get(url, params, headers, timeout)`` or ``post(url, data, headers, timeout)``; a
    method with no stand-in fails the test. No retry waits."""
    def request(method, url, params=None, data=None, headers=None, timeout=None):
        if method == "GET" and get is not None:
            return get(url, params=params, headers=headers, timeout=timeout)
        if method == "POST" and post is not None:
            return post(url, data=data, headers=headers, timeout=timeout)
        raise AssertionError(f"an upstream {method} this test does not expect: {url}")

    monkeypatch.setattr(upstream._session, "request", request)
    monkeypatch.setattr(upstream, "_sleep", lambda seconds: None)
