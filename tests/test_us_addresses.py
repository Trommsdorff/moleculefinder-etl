"""Brief us-addresses-2026-12 (Cowork, 2026-12-28): ten medicine pages move to their US addresses.

The list is seeds/slug_renames.yaml (tests/test_pasted_1.py holds it whole). Here: the build carries the new addresses
only; every key that named an old one moved; a rename changes no title, drawing or other value; and the names line 6
copies into the ledger.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.config import CURATED_DIR, SEEDS_DIR
from moleculefinder_etl.transform import assemble, drawings, names_ledger, renames

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots"
MOL = SNAP / "molecules"

# Line 1: old address, new address, the record's CID and its title and parenthetical as they were.
TEN = {
    "indometacin": ("indomethacin", 3715, "Indomethacin", None),
    "cefalexin": ("cephalexin", 27447, "Cephalexin", None),
    "clomifene": ("clomiphene", 2800, "Clomiphene", None),
    "dicycloverine": ("dicyclomine", 3042, "Dicyclomine", "dicycloverine"),
    "rifampicin": ("rifampin", 5381226, "Rifampin", None),
    # titled by the US name since brief embed-credit-us-names-b-2026-12 item 6
    "norethisterone": ("norethindrone", 6230, "Norethindrone", "norethisterone"),
    "ursodeoxycholic-acid": ("ursodiol", 31401, "Ursodiol", None),
    "l-dopa": ("levodopa", 6047, "Levodopa", None),
    "simeticone": ("simethicone", 6433516, "Simethicone", None),
    "thiomersal": ("thimerosal", 5908, "Thimerosal", None),
}
NEW = {v[0] for v in TEN.values()}
ADDRESS_ONLY = ("norethindrone", "ursodiol", "levodopa", "simethicone", "thimerosal")   # no curated value but the title


def rec(slug: str) -> dict:
    return json.loads((MOL / f"{slug}.json").read_text())


@pytest.mark.parametrize("old", sorted(TEN))
def test_each_moved_and_is_the_same_record(old):
    new, cid, title, synonym = TEN[old]
    assert renames.load()["molecules"][old] == new
    assert not (MOL / f"{old}.json").exists()
    r = rec(new)
    assert (r["slug"], r["cid"], r["title"], r.get("title_synonym")) == (new, cid, title, synonym)


def test_the_build_refuses_each_old_address():
    for old, (new, *_) in TEN.items():
        with pytest.raises(renames.RenameError, match=f"/m/{old} is still built"):
            renames.check([{"slug": old}, {"slug": new}])


def test_none_of_the_ten_is_in_a_compare_pair():
    for slug in [*TEN, *NEW]:
        for pair in json.loads((SNAP / "comparisons.json").read_text()):
            a, _, b = pair.partition("-vs-")
            assert slug not in (a, b), pair


# ── Line 3: every key that named an old address moved ────────────────────────────────────────────────────────────────
def _keys(node) -> set[str]:
    if isinstance(node, dict):
        return {str(k) for k in node} | set().union(*map(_keys, node.values()), set())
    if isinstance(node, list):
        return set().union(*map(_keys, node), set())
    return set()


def test_no_seed_ruling_or_shipped_state_is_keyed_by_an_old_address():
    old = set(TEN)
    files = [p for p in SEEDS_DIR.rglob("*.yaml") if p.name != "slug_renames.yaml"]
    files.append(ROOT / "moleculefinder_etl" / "review" / "drawings_rulings.yaml")
    files += sorted((ROOT / "data" / "seed").glob("*.json"))
    for f in files:
        data = json.loads(f.read_text()) if f.suffix == ".json" else yaml.safe_load(f.read_text())
        assert not _keys(data) & old, (f.name, sorted(_keys(data) & old))
    shipped = json.loads((ROOT / "data" / "seed" / "titles_shipped.json").read_text())
    assert NEW <= set(shipped)


def test_each_curated_file_is_named_and_keyed_by_the_new_address():
    for old, (new, cid, *_) in TEN.items():
        assert not (CURATED_DIR / f"{old}.yaml").exists()
        data = yaml.safe_load((CURATED_DIR / f"{new}.yaml").read_text())
        assert (data["slug"], data["cid"]) == (new, cid)


@pytest.mark.parametrize("slug", ADDRESS_ONLY)
def test_an_address_only_overlay_adds_nothing_to_the_record(slug):
    # Since brief embed-credit-us-names-b-2026-12 item 6 the overlay also gives the US title, and nothing else.
    overlay = yaml.safe_load((CURATED_DIR / f"{slug}.yaml").read_text())
    assert set(overlay) == {"cid", "slug", "display_name"}
    assert rec(slug)["title"] == overlay["display_name"]


def test_a_unit_that_moves_address_keeps_its_key_and_a_changed_one_does_not():
    spec = drawings.load_repeat_seed()["simethicone"]
    key = rec("simethicone")["structure_repeat_unit"]["key"]
    # the key the unit shipped with under /m/simeticone: made from that address, so the move redraws nothing
    drawn = {k: v for k, v in spec.items() if k not in drawings.NOT_DRAWN}
    assert key == drawings._sha(drawings.REPEAT_RECIPE, "simeticone", json.dumps(drawn, sort_keys=True, ensure_ascii=False))
    assert drawings.repeat_key("simethicone", spec) == key
    assert drawings.repeat_key("simethicone", {**spec, "label": "Another label here"}) != key


def test_the_thimerosal_display_structure_and_the_rulings_followed():
    assert rec("thimerosal")["structure_display"]["metal"] == "Hg"
    assert assemble.structure_display_for("thimerosal", rec("thimerosal")["isomeric_smiles"])
    rulings = yaml.safe_load((ROOT / "moleculefinder_etl" / "review" / "drawings_rulings.yaml").read_text())
    assert {"simethicone", "thimerosal"} <= set(rulings["survey"])


# ── Line 6: the names the 12-22 chemistry read judged ────────────────────────────────────────────────────────────────
KEPT = {
    "aldosterone": ["electrocortin"],
    "amoxicillin": ["p-hydroxyampicillin"],
    "azithromycin": ["Azasite", "Azenil", "Azitrocin"],
    "cortisone": ["Adrenalex", "Cortivite", "Kendall's compound E", "Reichstein's substance FA"],
    "dimenhydrinate": ["Gravol"],
    "disulfiram": ["Abstinyl", "Alcophobin", "Antabus"],
    "ethyl-acetate": ["acetoxyethane", "vinegar naphtha"],
    "glutamine": ["L-glutamic acid γ-amide"],
    "indomethacin": ["Indocid"],
    "ipratropium-bromide": ["Itrop"],
    "tretinoin": ["beta-retinoic acid", "all-trans-retinoic acid"],
}
DROPPED = {"amoxicillin": ["AX"], "ipratropium-bromide": ["Bromure d'ipratropium", "Bromuro de ipratropio"],
           "tretinoin": ["retionic acid"]}


def test_the_judged_names_are_in_the_ledger_and_on_their_pages():
    ledger = names_ledger.load()
    for slug, names in KEPT.items():
        r = rec(slug)
        for name in names:
            assert ledger.kept(slug, name), (slug, name)
            assert name in r["also_called"], (slug, name)
    for slug, names in DROPPED.items():
        r = rec(slug)
        for name in names:
            assert ledger.status(slug, name) == names_ledger.DROPPED, (slug, name)
            assert ledger.entry(slug, name)["search"] == "keep", (slug, name)
            assert name not in r["also_called"], (slug, name)
