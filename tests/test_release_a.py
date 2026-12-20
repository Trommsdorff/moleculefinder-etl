"""Release A of the freeze release (2026-12-13; brief ../RELEASE-A-TEXT-AND-SWITCHES-PROMPT.md).

What the release decided, held in place: the IARC classifications benzene's line states are cited and linked; a record
whose own substance cannot be the form an LD50 was measured on shows a value only with its source's form; mometasone's
page is titled for what its record is; the walk reads a flat stroked linkage layer as painted.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from moleculefinder_etl.transform import relationships, toxicity

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots" / "molecules"


def _rec(slug):
    return json.loads((SNAP / f"{slug}.json").read_text())


# ── IARC: cite and link only ───────────────────────────────────────────────────────────────────────────────────────────
def test_benzene_s_line_carries_iarc_s_group_cited_and_linked():
    cites = {k: v for k, v in relationships.load_why_cites().items() if v[0]["source"] == "iarc"}   # KI's: a label
    assert cites == {"benzene": [{"source": "iarc", "agent": "benzene", "group": "1", "volume": "120",
                                  "url": "https://publications.iarc.who.int/576"}]}
    w = _rec("benzene")["why_it_matters"]
    assert "IARC classifies it as carcinogenic to humans (Group 1)" in w["text"] and w["cites"] == cites["benzene"]
    assert "carcinogen" not in _rec("toluene")["why_it_matters"]["text"]


def test_a_why_cite_must_be_stated_in_its_line(monkeypatch, tmp_path):
    f = tmp_path / "why_cites.yaml"
    f.write_text('benzene:\n  - {source: iarc, agent: benzene, group: "2B", volume: "120", '
                 'url: "https://publications.iarc.who.int/576"}\n')
    monkeypatch.setattr(relationships, "WHY_CITES_YAML", f)
    recs = [{"slug": "benzene"}]
    monkeypatch.setattr(relationships, "load_why_it_matters", lambda: {"benzene": "IARC says Group 1 here."})
    with pytest.raises(SystemExit, match="does not state Group 2B"):
        relationships.attach_why_it_matters(recs)


def test_the_benzene_toluene_pair_s_longer_text_says_only_iarc_s_classes():
    # The answer line the brief gave (200 characters, two sentences) breaks the answer rule (one sentence under 160):
    # stopped on that line and reported (release A); the longer text and its cites ship.
    comps = json.loads((ROOT / "data" / "snapshots" / "comparisons.json").read_text())
    c = comps["benzene-vs-toluene"]
    assert {(x["agent"], x["group"]) for x in c["cites"]} == {("benzene", "1"), ("toluene", "3")}
    text = c["text"]
    assert "known human carcinogen" not in text and "leukaemia" not in text
    assert "carcinogenic to humans (Group 1)" in text and "(Group 3)" in text


# ── an LD50's form is its source's ─────────────────────────────────────────────────────────────────────────────────────
ROW = {"endpoint": "LD50", "species": "mouse", "route": "other", "value_num": 1700.0, "unit": "mg/kg"}


def test_a_record_that_is_not_the_form_dosed_shows_only_a_source_named_form():
    assert set(toxicity.not_pure_slugs()) == {"cesium", "sodium-hypochlorite"}
    assert toxicity.apply_forms("cesium", [dict(ROW)]) == []
    assert toxicity.apply_forms("cesium", [dict(ROW, form="caesium chloride")]) == [dict(ROW, form="caesium chloride")]
    assert toxicity.apply_forms("caffeine", [dict(ROW)]) == [dict(ROW)]


@pytest.mark.parametrize("slug", ["cesium", "sodium-hypochlorite"])  # /m/cesium since brief PASTED-1
def test_caesium_and_hypochlorite_show_no_ld50_with_a_form_no_source_gave(slug):
    r = _rec(slug)
    assert r.get("ld50_mg_per_kg") is None and not r.get("toxicity")


# ── mometasone furoate ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_mometasone_is_titled_for_its_record_and_keeps_its_address():
    r = _rec("mometasone")
    assert r["slug"] == "mometasone" and r["title"] == "Mometasone furoate"
    assert r["molecular_formula"] == "C27H30Cl2O6"
    assert r["structure_note"]["line"] == ("Mometasone itself is the free 17-alcohol, C22H28Cl2O4; the medicine is its "
                                           "furoate ester.")


# ── the walk reads a flat stroked linkage as painted (PMMA) ────────────────────────────────────────────────────────────
def test_the_walk_reads_a_stroked_linkage_by_its_stroke():
    js = (ROOT / "moleculefinder_etl" / "review" / "walk_probe.js").read_text()
    assert 'linkageShown: [...s.querySelectorAll(".mf-linkage")].some((x) => stroked(x))' in js
    assert "parseFloat(cs.strokeWidth)" in js
