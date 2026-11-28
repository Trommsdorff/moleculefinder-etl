"""The weekly summary says which live labels have an end date on every package (2026-11-28, brief
../TRUST-5B-SOURCE-FINDINGS-PROMPT.md section 4: Xanax, Jantoven and Lyrica, in the findings, ending 2026-12-31, were first
seen by the source review). The marketing reading carries each product's end date; the weekly run reads again, once, a
label whose reading predates it; a pinned build never does."""
from __future__ import annotations

import json

from moleculefinder_etl import pipeline
from moleculefinder_etl.sources import cache, dailymed
from moleculefinder_etl.transform import products

SPL = b"""<document xmlns="urn:hl7-org:v3"><versionNumber value="30"/><component><structuredBody>
  <subject><manufacturedProduct><manufacturedProduct><name>Xanax</name></manufacturedProduct>
    <subjectOf><approval><id extension="NDA018276"/><code code="C73594" displayName="NDA"/></approval></subjectOf>
    <subjectOf><marketingAct><statusCode code="completed"/><effectiveTime><low value="19811016"/><high value="20261231"/></effectiveTime></marketingAct></subjectOf>
  </manufacturedProduct></subject>
  <subject><manufacturedProduct><manufacturedProduct><name>Xanax</name></manufacturedProduct>
    <subjectOf><approval><id extension="NDA018276"/><code code="C73594" displayName="NDA"/></approval></subjectOf>
    <subjectOf><marketingAct><statusCode code="completed"/><effectiveTime><low value="19811016"/><high value="20261031"/></effectiveTime></marketingAct></subjectOf>
  </manufacturedProduct></subject>
</structuredBody></component></document>"""

A, B, C = ("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "cccccccc-cccc-cccc-cccc-cccccccccccc")


def test_the_marketing_reading_carries_each_products_end_date():
    got = dailymed.parse_marketing(SPL)
    assert [x["end"] for x in got] == ["20261231", "20261031"]


def _write(tmp_path, monkeypatch, setid, value):
    monkeypatch.setattr(products, "DAILYMED_DIR", tmp_path)
    cache.write_json(products._marketing_path(setid), value)


def test_the_ending_labels_and_the_unread(tmp_path, monkeypatch):
    monkeypatch.setattr(products, "DAILYMED_DIR", tmp_path)
    cache.write_json(products._marketing_path(A), {"version": 30, "products": dailymed.parse_marketing(SPL), "ends": True})
    cache.write_json(products._marketing_path(B), {"version": 3, "ends": True, "products": [
        {"status": "completed", "end": "20270101"}, {"status": "active", "end": ""}]})
    cache.write_json(products._marketing_path(C), {"version": 3, "products": [{"status": "active"}]})   # read before the ends
    prods = [{"slug": "xanax", "name": "Xanax", "source": {"type": "dailymed", "setid": A}},
             {"slug": "live", "name": "Live", "source": {"type": "dailymed", "setid": B}},
             {"slug": "old", "name": "Old", "source": {"type": "dailymed", "setid": C}},
             {"slug": "list", "name": "List", "source": {"type": "curated"}}]
    ending, unread = products.ending_labels(prods)
    assert ending == [{"slug": "xanax", "name": "Xanax", "setid": A, "first": "2026-10-31", "last": "2026-12-31"}]
    assert unread == ["old"]


def test_the_weekly_summary_names_them_every_monday(tmp_path, monkeypatch):
    monkeypatch.setattr(products, "DAILYMED_DIR", tmp_path / "dm")
    cache.write_json(products._marketing_path(A), {"version": 30, "products": dailymed.parse_marketing(SPL), "ends": True})
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("MFETL_WEEKLY", "1")
    monkeypatch.setenv("MFETL_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(pipeline, "summary_path", lambda: str(summary))
    pipeline._report_labels_ending([{"slug": "xanax", "name": "Xanax", "source": {"type": "dailymed", "setid": A}}], {"xanax"})
    text = summary.read_text()
    assert "### Labels ending (1)" in text
    assert "/whats-in/xanax (Xanax) (in the findings): every package has an end date; the last ends 2026-12-31" in text
    summary.unlink()
    pipeline._report_labels_ending([], set())
    assert "### Labels ending (0)" in summary.read_text() and "- None." in summary.read_text()


def test_the_weekly_run_reads_again_a_reading_with_no_end_dates_and_a_pinned_build_does_not(tmp_path, monkeypatch):
    monkeypatch.setattr(products, "DAILYMED_DIR", tmp_path)
    seed = [{"slug": "xanax", "source": "dailymed", "item": A, "kind": "medicine"}]
    cache.write_json(products._spl_path(A), {"version": 30, "doc_type": "HUMAN PRESCRIPTION DRUG LABEL", "ingredients": []})
    cache.write_json(products._route_path(A), {"version": 30, "routes": ["ORAL"]})
    cache.write_json(products._marketing_path(A), {"version": 30, "products": [{"status": "completed"}]})
    asked = []

    def fetch(setid):
        asked.append(setid)
        return {"version": 30, "products": dailymed.parse_marketing(SPL), "ends": True}
    kw = {"fetch_uniis": lambda c: {}, "fetch_props": lambda c: {}, "fetch_parents": lambda u: {}, "fetch_table": lambda: None,
          "fetch_cid_parents": lambda u: {}, "fetch_routes": lambda s: None, "fetch_marketing": fetch}
    monkeypatch.setattr(products.wikidata, "parts_for_qids", lambda q: {})
    products.warm(seed, [], read_ends=False, **kw)
    assert asked == []
    products.warm(seed, [], read_ends=True, **kw)
    assert asked == [A]
    products.warm(seed, [], read_ends=True, **kw)                  # read once: the reading now carries them
    assert asked == [A]
    assert json.loads(products._marketing_path(A).read_text())  # written
