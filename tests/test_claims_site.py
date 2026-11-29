"""Trust 6B (2026-11-28): the claim rule on the site's own words, one file for the site and its checker.

The web's built-page check (lib/claims-built.test.ts) and the reader walk both read snapshots/claims_allowed.json, which
the export writes from claims_allowed.yaml (transform/claims.export_allowed). These hold the file's `site:` entries
and `classes:` to their shape, the export to the yaml, the brief's rulings and rewrites, and the name-break seed.
"""
from __future__ import annotations

import json

import pytest
import yaml

from moleculefinder_etl.config import SNAPSHOTS
from moleculefinder_etl.transform import claims, name_breaks

SEEDS = claims.SEEDS_DIR


def test_the_site_entries_and_classes_are_well_formed():
    assert claims.site_problems() == []
    site, classes = claims.load_site()
    assert set(classes) == {"legal", "label_quote"}
    assert classes["label_quote"]["marker"] == 'data-quote="label"'
    assert classes["legal"]["pages"] == ["/legal/*"]
    assert all(e["ruled"] == "2026-11-28" for e in site.values())


@pytest.mark.parametrize("entry, problem", [
    ({"text": "Only us.", "pages": ["/a"], "words": ["only"], "basis": "rule", "ruled": "2026-11-28", "why": "x"},
     "must name the test or standing rule"),
    ({"text": "Only us.", "pages": ["/a"], "words": ["only"], "basis": "vibes", "ruled": "2026-11-28", "why": "x"},
     "is not one of"),
    ({"text": "Only us.", "pages": ["/a"], "words": ["most"], "basis": "practice", "ruled": "2026-11-28", "why": "x"},
     "entry lists"),
    ({"text": "Only us.", "pages": ["a"], "words": ["only"], "basis": "practice", "ruled": "2026-11-28", "why": "x"},
     "`pages` must list"),
    ({"text": "Only us.", "pages": ["/a"], "words": ["only"], "basis": "practice", "ruled": "soon", "why": "x"},
     "`ruled` must be"),
    ({"text": "Plain words.", "pages": ["/a"], "words": [], "basis": "practice", "ruled": "2026-11-28", "why": "x"},
     "needs no entry"),
])
def test_a_malformed_site_entry_fails(entry, problem):
    out = claims.site_problems({"x": entry}, {})
    assert any(problem in p for p in out), out


def test_a_slot_is_not_a_word():
    e = {"text": "Only on {product}'s label", "pages": ["/whats-in/*"], "words": ["only"], "basis": "computed",
         "ruled": "2026-11-28", "why": "x"}
    assert claims.site_problems({"x": e}, {}) == []


def test_the_export_is_the_yaml_with_its_lines():
    out = claims.export_allowed()
    allowed = claims.load_allowed()
    assert len(out["lines"]) == sum(1 for k, key, t in claims.corpus() if (k, key) in allowed and claims.words_in(t))
    assert all("{ld50:" not in x["text"] and "](" not in x["text"] for x in out["lines"])
    site, classes = claims.load_site()
    assert [e["key"] for e in out["site"]] == sorted(site)
    assert out["classes"] == {k: classes[k] for k in sorted(classes)}
    assert out["words"] == list(claims.CLAIM_WORDS)
    assert json.loads(json.dumps(out)) == out                                   # plain JSON, deterministic


def test_the_snapshot_carries_the_export():
    f = SNAPSHOTS / "claims_allowed.json"
    if not f.exists():
        pytest.skip("no snapshot here")
    assert json.loads(f.read_text()) == claims.export_allowed()
    assert json.loads((SNAPSHOTS / "name_breaks.json").read_text()) == name_breaks.compiled()


def test_the_two_rewritten_sentences():
    cmp = yaml.safe_load((SEEDS / "comparisons.yaml").read_text())
    soda = claims.normalise(cmp["sodium-bicarbonate/sodium-carbonate"]["text"])
    assert ("Sodium bicarbonate is mildly alkaline and is a food ingredient, which is why it leavens cake and is "
            "sold as an antacid.") in soda
    assert "safe to eat" not in soda and "settles indigestion" not in soda
    mel = claims.normalise(cmp["meloxicam/ibuprofen"]["text"])
    assert mel.endswith("and neither selectivity nor how long it acts removes those.")
    assert "dosing schedule" not in mel


def test_the_reworded_hooks():
    hooks = {w["week"]: w["hook"] for w in yaml.safe_load((SEEDS / "featured.yaml").read_text())["weeks"]}
    assert hooks[44] == ("Trick-or-treat week: candy corn, caramel and chocolate are built on sucrose, the table sugar "
                         "every other sweetener is measured against.")
    assert hooks[16] == ("Earth Day week: high in the sky ozone absorbs the sun's harshest ultraviolet light, while at "
                         "ground level the same molecule is part of smog.")


def test_the_name_breaks_seed():
    assert name_breaks.problems() == []
    words = name_breaks.load()
    assert words["ethylenediaminetetraacetic"] == "ethylene-diamine-tetra-acetic"
    assert name_breaks.compiled()["words"]["ethylenediaminetetraacetic"] == [8, 15, 20]
    assert name_breaks.problems({"Abc": "a-bc"}) and name_breaks.problems({"abcdef": "abx-def"})
    assert name_breaks.problems({"abcdef": "ab-cdef"})                          # a part under three letters
    # every piece of 17 letters or more in the catalog's titles has its line (written 2026-11-28)
    import re
    titles = [json.loads(f.read_text()).get("title") or "" for f in (SNAPSHOTS / "molecules").glob("*.json")]
    if not titles:
        pytest.skip("no snapshot here")
    long = {p.lower() for t in titles for w in t.split() for p in re.split(r"(?<=[-‐])", w)
            if len(re.sub(r"[^A-Za-z]", "", p)) >= 17 and re.fullmatch(r"[A-Za-z]+", p)}
    assert long <= set(words), sorted(long - set(words))
