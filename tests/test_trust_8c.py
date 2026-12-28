"""TRUST-8C (2026-11-30): calcitonin's record and layout, IARC as a cite-and-link source, the weekly job's level lines."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl import dataset
from moleculefinder_etl.config import SEEDS_DIR
from moleculefinder_etl.sources import registry
from moleculefinder_etl.transform import assemble, canon, relationships, structures

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots"


# ── calcitonin ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_calcitonin_is_the_hormone_with_its_disulfide_and_keeps_its_wikidata_item():
    m = json.loads((SNAP / "molecules" / "calcitonin.json").read_text())
    assert m["cid"] == 45055432 and m["molecular_formula"] == "C151H226N40O45S3" and m["molecular_weight"] == 3417.9
    assert m["wikidata_qid"] == "Q315860" and m["summary"]
    hand = yaml.safe_load((SEEDS_DIR / "other_names.yaml").read_text())["calcitonin"]["names"]
    assert hand == ["human calcitonin", "CT"] and m["other_names"] == hand         # the line chosen by hand (our seed)
    assert m["also_called"] == m["other_names"]                                    # is the line the page prints
    assert not any("miacalcic" in s.casefold() or "fortical" in s.casefold() for s in m["synonyms"] + m["also_called"])
    assert "S" in m["isomeric_smiles"] and "SS" in m["isomeric_smiles"].replace("[", "").replace("]", "")
    assert canon.wikidata_pins() == {45055432: "Q315860"}
    assert m["structure_display"]["kind"] == "layout" and m["structure_display"]["has_3d"] == m["has_3d"]
    assert "thiols" not in {c["slug"] for c in m["categories"]}            # no free SH group any more


def test_the_stored_layout_is_the_record_itself_and_crosses_nothing():
    m = json.loads((SNAP / "molecules" / "calcitonin.json").read_text())
    smiles = m["structure_display"]["smiles"]
    assert structures.layout_problems(smiles, m["isomeric_smiles"]) == []
    assert structures.layout_problems(m["isomeric_smiles"], m["isomeric_smiles"])[0].startswith("no coordinates")
    assert "not the record's own" in structures.layout_problems(smiles, "CCO")[0]
    bad = "C1CCCC1 |(0,0,;1,1,;0,1,;1,0,;0.5,-0.5,)|"                       # a pentagon drawn as a bow tie
    assert structures.layout_problems(bad, "C1CCCC1") == ["1 bond(s) drawn across another"] or \
        structures.layout_problems(bad, "C1CCCC1")[0].endswith("drawn across another")


def test_a_layout_entry_that_is_not_the_record_stops_the_build(monkeypatch):
    monkeypatch.setattr(assemble, "_layouts_seed", lambda: {"x": {"smiles": "CCO |(0,0,;1,0,;2,0,)|", "line": "A line.",
                                                                   "from": "f", "basis": "b"}})
    with pytest.raises(SystemExit, match="not the record's own"):
        assemble.layout_for("x", "CCN")
    assert assemble.layout_for("x", "CCO")["kind"] == "layout"


# ── IARC: cite and link only ─────────────────────────────────────────────────────────────────────────────────────────
def test_iarc_is_registered_cite_and_link_only_and_never_in_the_dataset():
    assert registry.licence_class("iarc") == "cite_and_link" and registry.may_display("iarc")
    assert registry.SOURCES["iarc"]["license_url"] == "https://publications.iarc.who.int/Terms-Of-Use"
    assert registry.SOURCES["iarc"]["facts"] == ("classification group", "monograph volume")
    assert "cite_and_link" not in dataset.DATASET_CLASSES and not dataset.in_dataset_class("iarc")


def test_the_formaldehyde_page_cites_the_three_classifications():
    c = json.loads((SNAP / "comparisons.json").read_text())["formaldehyde-vs-acetaldehyde"]
    got = {(x["agent"], x["group"], x["volume"], x["url"]) for x in c["cites"]}
    assert got == {("formaldehyde", "1", "100F", "https://publications.iarc.who.int/123"),
                   ("acetaldehyde", "2B", "71", "https://publications.iarc.who.int/89"),
                   ("acetaldehyde associated with the consumption of alcoholic beverages", "1", "100E",
                    "https://publications.iarc.who.int/122")}


@pytest.mark.parametrize("cite, words", [
    ({"source": "iarc", "agent": "a", "group": "2C", "volume": "1", "url": "https://publications.iarc.who.int/1"}, "not one of"),
    ({"source": "iarc", "agent": "a", "group": "1", "volume": "1", "url": "https://example.org/1"}, "IARC's own pages"),
    ({"source": "iarc", "agent": "a", "group": "2A", "volume": "1", "url": "https://publications.iarc.who.int/1"}, "Group 2A"),
    ({"source": "t3db", "agent": "a", "group": "1", "volume": "1", "url": "https://publications.iarc.who.int/1"}, "may be displayed"),
])
def test_a_bad_citation_stops_the_compile(cite, words):
    errors = relationships._cite_errors([cite], "It is carcinogenic to humans (Group 1).")
    assert any(words in e for e in errors), errors


def test_the_dataset_takes_no_comparison_prose():
    assert "comparisons" not in dataset.TABLES


# ── the weekly job says whether main is level, never stopping ─────────────────────────────────────────────────────────
def test_the_weekly_job_says_both_repos_level_lines_at_its_start_and_in_its_summary():
    sh = (ROOT / "scripts" / "mac" / "weekly-refresh.sh").read_text()
    i = sh.index("level_line()")
    block = sh[i:sh.index('say "$LEVEL_ETL"', i)]
    assert "fail" not in block and "return 0" in block
    assert 'LEVEL_ETL=$(level_line ETL "$ETL_REPO"); LEVEL_WEB=$(level_line web "$WEB_REPO")' in sh
    assert "main branches at the start" in sh and '"$LEVEL_ETL" "$LEVEL_WEB" >> "$SUMMARY"' in sh


def test_the_display_seed_has_no_slug_twice():
    seed = yaml.safe_load((SEEDS_DIR / "structure_display.yaml").read_text())
    slugs = [s for k in ("molecules", "metal_bonds", "salts", "layouts") for s in (seed.get(k) or {})]
    assert len(slugs) == len(set(slugs))
