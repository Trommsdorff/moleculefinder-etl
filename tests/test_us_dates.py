"""Brief us-dates-2026-12 and -b: the curated text a page prints writes its dates in American order."""

import re
from pathlib import Path

import yaml

SEEDS = Path(__file__).resolve().parents[1] / "moleculefinder_etl" / "sources" / "seeds"
MONTH = "(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DAY_FIRST = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?(?: of)?\s+{MONTH}\b")
# a full date whose sentence goes on with a word: the year takes a comma after it
NO_COMMA = re.compile(rf"{MONTH} \d{{1,2}}, \d{{4}} [A-Za-z]")


def test_orforglipron_s_approval_date_is_month_first():
    text = (SEEDS / "why_it_matters.yaml").read_text()
    assert "approved by the FDA on April 1, 2026, for chronic weight management" in text


def test_no_why_it_matters_line_writes_a_date_day_first():
    assert DAY_FIRST.findall((SEEDS / "why_it_matters.yaml").read_text()) == []


def test_our_own_sentences_about_the_fda_put_a_comma_after_the_year():
    """`says` is ours; `quote` is the source's own words and is never touched."""
    said = [s["says"] for s in yaml.safe_load((SEEDS / "findings_dyes.yaml").read_text())["statements"]]
    assert len(said) >= 7
    assert [m for s in said for m in NO_COMMA.findall(s)] == []
    assert [m for s in said for m in DAY_FIRST.findall(s)] == []
