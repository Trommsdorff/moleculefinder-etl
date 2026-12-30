"""A name chosen by hand that the source stops giving is held, not a stop (brief hand-names-hold-2026-12).

Fixed inputs only: the records, the seeds and last week's snapshot are all written here.
"""
from __future__ import annotations

import inspect
import json

import pytest
import yaml

from moleculefinder_etl import pipeline
from moleculefinder_etl.transform import (
    assemble,
    name_hold,
    names_ledger,
    relationships,
    renames,
)


@pytest.fixture
def hand(tmp_path, monkeypatch):
    """Write a hand seed of "Also called" names; the do-not-use list is fixed too."""
    def write(names: dict[str, list[str]], skip=()):
        seed = tmp_path / "other_names.yaml"
        seed.write_text(yaml.safe_dump({s: {"names": n, "why": "test"} for s, n in names.items()}))
        monkeypatch.setattr(assemble, "OTHER_NAMES", seed)
        monkeypatch.setattr(assemble, "synonym_do_not_use", lambda: frozenset(skip))
    return write


def _ethylene(*synonyms) -> dict:
    return {"slug": "ethylene", "title": "Ethylene", "synonyms": list(synonyms), "wikidata_names": [],
            "display_synonyms": []}


# ── the "Also called" line (brief items 1 and 2) ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("line", ["other_names", "also_called"])
def test_a_hand_name_that_shipped_and_the_source_dropped_is_held_and_stays(hand, line):
    hand({"ethylene": ["ethene", "olefiant gas"]})
    rec, held = _ethylene("ethene"), []
    shipped = {"ethylene": {"slug": "ethylene", line: ["ethene", "Olefiant gas"]}}
    assert assemble.attach_other_names([rec], shipped, held) == ["ethylene"]
    assert rec["other_names"] == ["ethene", "olefiant gas"]
    assert held == [{"page": "/m/ethylene", "slug": "ethylene", "name": "olefiant gas"}]


def test_the_held_name_is_still_on_the_line_the_page_prints(hand):
    hand({"ethylene": ["ethene", "olefiant gas"]})
    rec = _ethylene("ethene")
    assemble.attach_other_names([rec], {"ethylene": {"other_names": ["ethene", "olefiant gas"]}}, [])
    ledger = names_ledger.Ledger({"ethylene": {"ethene": "kept, by hand", "olefiant gas": "kept, by hand"}})
    assert names_ledger.judge(rec, ledger)["shown"] == ["ethene", "olefiant gas"]


@pytest.mark.parametrize("shipped", [None, {}, {"ethylene": {"other_names": ["ethene"], "also_called": ["ethene"]}}])
def test_a_hand_name_that_never_shipped_still_stops_the_build(hand, shipped):
    hand({"ethylene": ["ethene", "olefient gas"]})          # our typing mistake
    with pytest.raises(SystemExit, match="'olefient gas' is not a name the record carries, and it has not shipped"):
        assemble.attach_other_names([_ethylene("ethene", "olefiant gas")], shipped, [])


def test_a_name_shipped_under_the_old_address_of_a_renamed_record_is_held(hand, monkeypatch):
    monkeypatch.setattr(renames, "old_slug", lambda slug, r=None: "aluminium" if slug == "aluminum" else None)
    hand({"aluminum": ["Aluminium"]})
    held = []
    assemble.attach_other_names([{"slug": "aluminum", "synonyms": []}], {"aluminium": {"also_called": ["Aluminium"]}}, held)
    assert [h["name"] for h in held] == ["Aluminium"]


def test_our_own_do_not_use_list_still_stops_a_name_that_shipped(hand):
    hand({"ethylene": ["ethene"]}, skip={"ethene"})
    with pytest.raises(SystemExit, match="do-not-use"):
        assemble.attach_other_names([_ethylene()], {"ethylene": {"other_names": ["ethene"]}}, [])


# ── the name in a /vs title (brief item 3: the same case) ────────────────────────────────────────────────────────────
ANSWER = "Tramadol and oxycodone, sold as Oxycontin, are both opioids."
TEXT = ("Both are opioids and both are prescription painkillers, but tramadol is the odder molecule of the two. "
        "It binds the mu-opioid receptor weakly and also blocks the reuptake of serotonin and norepinephrine. "
        "Oxycodone is a plain opioid, close in its action to morphine, and does none of that. "
        "The two are drawn side by side above, where the shared ring system is easier to see in one of them.")
PUBLISHED = {"tramadol-vs-oxycodone": {"names": {"oxycodone": "Oxycontin"}}}


@pytest.fixture
def pair(monkeypatch):
    def write(name="Oxycontin", answer=ANSWER):
        monkeypatch.setattr(relationships, "load_comparisons", lambda: {
            "tramadol/oxycodone": {"answer": answer, "text": TEXT, "names": {"oxycodone": name}}})
    write()
    return write


def _opioids(*oxycodone_synonyms) -> list[dict]:
    return [{"slug": "tramadol", "title": "Tramadol"},
            {"slug": "oxycodone", "title": "Oxycodone", "synonyms": list(oxycodone_synonyms)}]


def test_a_title_name_that_shipped_and_the_source_dropped_is_held_and_stays(pair):
    out = relationships.build_comparisons(_opioids(), PUBLISHED)
    assert out["tramadol-vs-oxycodone"]["names"] == {"oxycodone": "Oxycontin"}
    assert relationships.held_pair_names(_opioids(), PUBLISHED) == [
        {"page": "/vs/tramadol-vs-oxycodone", "slug": "oxycodone", "name": "Oxycontin"}]


def test_a_title_name_the_source_still_gives_is_not_held(pair):
    assert relationships.held_pair_names(_opioids("OxyContin"), PUBLISHED) == []


@pytest.mark.parametrize("published", [{}, {"tramadol-vs-oxycodone": {}},
                                       {"tramadol-vs-oxycodone": {"names": {"oxycodone": "Roxicodone"}}}])
def test_a_title_name_that_never_shipped_still_stops_the_build(pair, published):
    with pytest.raises(SystemExit, match="Oxycontin.*has not shown it before"):
        relationships.build_comparisons(_opioids(), published)
    assert relationships.held_pair_names(_opioids(), published) == []


def test_a_held_title_name_the_answer_line_no_longer_uses_still_stops(pair):
    pair(answer="Tramadol and oxycodone are both opioids.")
    with pytest.raises(SystemExit, match="the answer line does not use"):
        relationships.build_comparisons(_opioids(), PUBLISHED)


def test_the_published_names_are_read_from_the_snapshot_when_not_given(pair, tmp_path, monkeypatch):
    monkeypatch.setattr(relationships, "SNAPSHOTS", tmp_path)
    with pytest.raises(SystemExit, match="Oxycontin"):
        relationships.build_comparisons(_opioids())                  # no comparisons.json: nothing has shipped
    (tmp_path / "comparisons.json").write_text(json.dumps(PUBLISHED))
    assert relationships.build_comparisons(_opioids())["tramadol-vs-oxycodone"]["names"] == {"oxycodone": "Oxycontin"}
    assert [h["name"] for h in relationships.held_pair_names(_opioids())] == ["Oxycontin"]


# ── the record of what is held, and the weekly summary (brief item 1) ────────────────────────────────────────────────
ETHYLENE = {"page": "/m/ethylene", "slug": "ethylene", "name": "olefiant gas"}
OXY = {"page": "/vs/tramadol-vs-oxycodone", "slug": "oxycodone", "name": "Oxycontin"}


def test_the_first_missed_date_is_kept_until_the_source_gives_the_name_again(tmp_path):
    path = tmp_path / "names_held.json"
    name_hold.record(name_hold.OTHER_NAMES, [ETHYLENE], "2027-01-04", path)
    name_hold.record(name_hold.PAIR_NAMES, [OXY], "2027-01-04", path)
    [again] = name_hold.record(name_hold.OTHER_NAMES, [ETHYLENE], "2027-01-11", path)
    assert again["since"] == "2027-01-04"
    assert [(h["name"], h["since"]) for h in name_hold.read(path)] == [("Oxycontin", "2027-01-04"),
                                                                      ("olefiant gas", "2027-01-04")]
    assert name_hold.record(name_hold.OTHER_NAMES, [], "2027-01-18", path) == []      # it came back
    assert [h["name"] for h in name_hold.read(path)] == ["Oxycontin"]                 # the other seed's row stands
    [back] = name_hold.record(name_hold.OTHER_NAMES, [ETHYLENE], "2027-01-25", path)
    assert back["since"] == "2027-01-25"


def test_the_weekly_summary_names_the_molecule_the_name_and_the_date(tmp_path, monkeypatch):
    summary = tmp_path / "summary.md"
    monkeypatch.setattr(name_hold, "HELD_FILE", tmp_path / "names_held.json")
    monkeypatch.setattr(pipeline, "weekly_run", lambda: True)
    monkeypatch.setattr(pipeline, "summary_path", lambda: summary)
    monkeypatch.setattr(pipeline.inputs, "refreshed_date", lambda path: "2027-01-04")
    pipeline._report_names_held(name_hold.OTHER_NAMES, [dict(ETHYLENE)])
    pipeline._report_names_held(name_hold.PAIR_NAMES, [])
    page = summary.read_text()
    assert "### Also called names held (1)" in page
    assert ('- ethylene: "olefiant gas" on /m/ethylene, chosen by hand (other_names.yaml), first missed 2027-01-04.'
            in page)
    assert "### Compare title names held (0)" in page and "- none" in page


def test_the_pipeline_gives_both_checks_what_shipped_and_reports_what_it_held():
    transform = inspect.getsource(pipeline.stage_transform)
    assert "assemble.attach_other_names(kept, shipped_by_slug, names_held)" in transform
    assert "_report_names_held(name_hold.OTHER_NAMES, names_held)" in transform
    export = inspect.getsource(pipeline.stage_export)
    assert "_report_names_held(name_hold.PAIR_NAMES, relationships.held_pair_names(molecules))" in export
