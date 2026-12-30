"""Brief embed-credit-us-names-b-2026-12 item 6: five medicines titled by their US names, the old name on "Also called"."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.config import CURATED_DIR, SEEDS_DIR
from moleculefinder_etl.transform import names_ledger, relationships

ROOT = Path(__file__).resolve().parents[1]
MOLECULES = ROOT / "data" / "snapshots" / "molecules"
snap = pytest.mark.skipif(not MOLECULES.exists(), reason="no built snapshot")


def rec(slug: str) -> dict:
    return json.loads((MOLECULES / f"{slug}.json").read_text())


FIVE = {"norethindrone": ("Norethisterone", "Norethindrone"), "ursodiol": ("Ursodeoxycholic acid", "Ursodiol"),
        "levodopa": ("L-DOPA", "Levodopa"), "simethicone": ("Simeticone", "Simethicone"),
        "thimerosal": ("Thiomersal", "Thimerosal")}


def test_the_five_titles_are_curated_ruled_and_the_old_name_is_kept_by_hand():
    changes = yaml.safe_load((SEEDS_DIR / "title_changes.yaml").read_text())
    ledger = names_ledger.load()
    for slug, (old, new) in FIVE.items():
        curated = yaml.safe_load((CURATED_DIR / f"{slug}.yaml").read_text())
        assert (curated["slug"], curated["display_name"]) == (slug, new)
        assert changes[slug]["title"] == new and "Garrett" in changes[slug]["ruled"]
        assert "by hand (brief embed-credit-us-names-b-2026-12 item 6" in ledger.entry(slug, old), slug


@snap
def test_the_five_pages_are_titled_by_the_us_name_and_still_carry_the_old_one():
    for slug, (old, new) in FIVE.items():
        r = rec(slug)
        assert (r["slug"], r["title"]) == (slug, new)
        assert r["also_called"][0].casefold() == old.casefold(), slug


@snap
def test_no_row_or_sentence_prints_an_old_title():
    """Every row built from a title follows it, and no hand line uses an old name but the two that say what the medicine
    is called outside the United States."""
    old = {o.casefold() for o, _ in FIVE.values()}

    def walk(node, where):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("title", "name", "neighbor_title", "molecule") and isinstance(v, str) and v.casefold() in old:
                    yield f"{where}.{k}: {v}"
                yield from walk(v, f"{where}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk(v, f"{where}[{i}]")

    found = []
    for p in sorted((ROOT / "data" / "snapshots").rglob("*.json")):
        found += walk(json.loads(p.read_text()), p.stem)
    assert not found, found[:20]
    lines = {s: t for s, t in relationships.load_why_it_matters().items() if any(o in t.casefold() for o in old)}
    assert set(lines) == {"norethindrone", "thimerosal"}
    assert lines["norethindrone"].endswith("It is called norethisterone outside the United States.")
    assert lines["thimerosal"].endswith("known as thiomersal outside the United States.")


@pytest.mark.parametrize("name", ["comparisons.yaml", "repeat_units.yaml"])
def test_the_hand_written_sentences_follow_the_titles(name):
    data = yaml.safe_load((SEEDS_DIR / name).read_text())
    text = json.dumps(data, ensure_ascii=False)
    assert "L-DOPA" not in text and "L-dopa" not in text and "Simeticone is" not in text
