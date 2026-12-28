"""Brief PASTED-7 (2026-12-27): no test reads this machine's real input cache through an expiry date.

tests/test_pasted_4.py read the cached DailyMed labels with their ordinary 6-day expiry. The labels came with the Monday
refresh of 2026-12-21, so the test passed until Saturday and on Sunday 2026-12-27 read every label as absent: main went
red with no code or data changed, and the 20:07 brief was BLOCKED. The guard is in tests/conftest.py."""
from __future__ import annotations

import json
import os

import pytest

from moleculefinder_etl.config import RAW_CACHE
from moleculefinder_etl.sources import cache
from moleculefinder_etl.transform import products

OLD = "2020-01-01T00:00:00Z"


def test_a_read_of_the_real_inputs_by_their_age_fails_the_test_that_makes_it(monkeypatch):
    monkeypatch.delenv("MFETL_INPUTS", raising=False)
    with pytest.raises(pytest.fail.Exception, match="pinned_inputs"):              # whether or not the file is here
        products.spl_cached("no-such-label")
    with pytest.raises(pytest.fail.Exception, match="6-day expiry"):
        cache.read_json(RAW_CACHE / "fda" / "anything.json", 6)


def test_a_pinned_read_a_read_of_any_age_and_a_folder_of_the_tests_own_are_allowed(monkeypatch, tmp_path):
    monkeypatch.delenv("MFETL_INPUTS", raising=False)
    assert cache.read_json(RAW_CACHE / "no-such-file.json", 10**6) is None
    (tmp_path / "x.json").write_text(json.dumps(cache.wrap(1, OLD)))
    assert cache.read_json(tmp_path / "x.json", 6) is None                          # the expiry itself is as it was
    monkeypatch.setenv("MFETL_INPUTS", "pinned")
    assert products.spl_cached("no-such-label") is None
    assert cache.read_json(tmp_path / "x.json", 6).value == 1


def test_a_test_that_sets_the_inputs_mode_and_leaves_it():
    """As ``cli.main`` does. The next test must not see it (in this order; the fixture puts it back)."""
    os.environ["MFETL_INPUTS"] = "pinned"


def test_the_inputs_mode_a_test_left_is_put_back():
    assert os.environ.get("MFETL_INPUTS") is None


@pytest.mark.skipif(not (RAW_CACHE / "dailymed").is_dir(), reason="the label cache is not here (mfetl sync-inputs)")
def test_the_pinned_inputs_hold_the_labels_whatever_their_age(pinned_inputs):
    """Runs under the moved clocks too (tests/test_moved_clock.py): 40 days on, every label is still read."""
    labels = [p for p in products.load_seed() if p["source"] == "dailymed"]
    read = [p for p in labels if (products.spl_cached(p["item"]) or {}).get("ingredients")]
    assert len(labels) > 300 and len(read) >= 0.95 * len(labels)
