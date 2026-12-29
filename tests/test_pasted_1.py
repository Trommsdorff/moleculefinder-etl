"""Brief PASTED-1 (Cowork, 2026-12-20): American page addresses, and four drawings.

Part A: twelve addresses moved to their American spelling (seeds/slug_renames.yaml, transform/renames.py). Each guard
that keys what shipped by slug must see a renamed record as the record that shipped, and must still hold or stop on
anything else; each is proved here on a shipped record under its OLD address.
Part C line 9: the British words the spelling brief could not reach. Part D: amylose, amylopectin and chitosan drawn
as their repeat units; isomalt and citral kept as drawn with a note; bismuth subsalicylate's and borax's notes.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl.config import SEEDS_DIR
from moleculefinder_etl.transform import drawing_guard as DG
from moleculefinder_etl.transform import drawings, products_hold, renames, title_hold
from moleculefinder_etl.transform.assemble import element_hub_slug

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots"
MOL = SNAP / "molecules"

BRIEF = {
    "molecules": {
        "aluminium": "aluminum", "aluminium-hydroxide": "aluminum-hydroxide", "aluminium-oxide": "aluminum-oxide",
        "caesium": "cesium", "aciclovir": "acyclovir", "valaciclovir": "valacyclovir",
        "chlorphenamine": "chlorpheniramine", "ciclosporin": "cyclosporine", "pethidine": "meperidine",
    },
    "hubs": {"anaesthetic": "anesthetic", "element-aluminium": "element-aluminum"},
    "pairs": {"aciclovir-vs-valaciclovir": "acyclovir-vs-valacyclovir"},
}


def rec(slug: str) -> dict:
    return json.loads((MOL / f"{slug}.json").read_text())


# Added since: brief us-addresses-2026-12 (tests/test_us_addresses.py). The list never shrinks, and nothing joins it
# that no brief named.
LATER = {
    "indometacin": "indomethacin", "cefalexin": "cephalexin", "clomifene": "clomiphene",
    "dicycloverine": "dicyclomine", "rifampicin": "rifampin", "norethisterone": "norethindrone",
    "ursodeoxycholic-acid": "ursodiol", "l-dopa": "levodopa", "simeticone": "simethicone", "thiomersal": "thimerosal",
}
LISTED = {**BRIEF, "molecules": {**BRIEF["molecules"], **LATER}}


# ── Part A, line 1: the list is the brief's twelve, and the build carries only the new addresses ─────────────────────
def test_the_rename_list_is_the_briefs_twelve():
    assert renames.load() == LISTED
    assert json.loads((SNAP / renames.SNAPSHOT_FILE).read_text()) == {**renames.snapshot()}
    assert {k: v for k, v in renames.snapshot().items() if k != "ruled"} == LISTED


def test_the_snapshot_has_every_new_address_and_no_old_one():
    for old, new in BRIEF["molecules"].items():
        assert (MOL / f"{new}.json").exists() and not (MOL / f"{old}.json").exists(), new
        assert rec(new)["slug"] == new
    hubs = {c["slug"] for p in MOL.glob("*.json") for c in json.loads(p.read_text()).get("categories") or []}
    for old, new in BRIEF["hubs"].items():
        assert new in hubs and old not in hubs, new
    pairs = json.loads((SNAP / "compare_drawings.json").read_text())["pairs"]
    assert "acyclovir-vs-valacyclovir" in pairs and "aciclovir-vs-valaciclovir" not in pairs
    assert element_hub_slug("Al") == "element-aluminum"
    # the family key moved with its address: only the address used it (no page prints the key)
    families = yaml.safe_load((SEEDS_DIR / "description_phrases.yaml").read_text())["families"]
    assert "anesthetic" in families and "anaesthetic" not in families


def test_the_build_refuses_an_old_address_still_built():
    with pytest.raises(renames.RenameError, match="/m/caesium is still built"):
        renames.check([{"slug": "caesium"}, {"slug": "cesium"}])
    with pytest.raises(renames.RenameError, match="/in/anaesthetic is still built"):
        renames.check([{"slug": "lidocaine", "categories": [{"slug": "anaesthetic"}]}])
    with pytest.raises(renames.RenameError, match="aciclovir-vs-valaciclovir is still built"):
        renames.check_pairs(["aciclovir-vs-valaciclovir"])
    renames.check([rec(s) for s in BRIEF["molecules"].values()])
    renames.check_pairs(["acyclovir-vs-valacyclovir"])


def test_a_pair_rename_must_follow_its_molecules():
    bad = {**BRIEF, "pairs": {"aciclovir-vs-valaciclovir": "acyclovir-vs-valaciclovir"}}
    with pytest.raises(renames.RenameError, match="does not follow"):
        renames.check([], bad)


def test_the_list_refuses_a_chain_or_two_onto_one(tmp_path):
    p = tmp_path / "r.yaml"
    p.write_text("molecules:\n  a: b\n  b: c\n")
    with pytest.raises(renames.RenameError, match="both old and new"):
        renames.load(p)
    p.write_text("molecules:\n  a: c\n  b: c\n")
    with pytest.raises(renames.RenameError, match="two old addresses"):
        renames.load(p)


# ── Part A, line 3: every key that named an old slug moved ───────────────────────────────────────────────────────────
KEYED_SEEDS = ["names_ledger.yaml", "other_names.yaml", "title_changes.yaml", "why_it_matters.yaml", "licences.yaml"]


def test_no_seed_or_curated_file_is_keyed_by_an_old_address():
    old = set(BRIEF["molecules"])
    for name in KEYED_SEEDS:
        data = yaml.safe_load((SEEDS_DIR / name).read_text())
        keys = set(data) | {k for v in data.values() if isinstance(v, dict) for k in v}
        assert not keys & old, (name, sorted(keys & old))
    curated = SEEDS_DIR.parent / "curated"
    for o, n in BRIEF["molecules"].items():
        assert not (curated / f"{o}.yaml").exists()
        assert yaml.safe_load((curated / f"{n}.yaml").read_text())["slug"] == n
    comparisons = yaml.safe_load((SEEDS_DIR / "comparisons.yaml").read_text())
    assert "acyclovir/valacyclovir" in json.dumps(comparisons) and "aciclovir/" not in json.dumps(comparisons)
    shipped = json.loads((ROOT / "data" / "seed" / "titles_shipped.json").read_text())
    assert not set(shipped) & old and set(BRIEF["molecules"].values()) <= set(shipped)


def test_the_allowlisted_otc_name_follows_the_title():
    # matched against slug, title and synonyms (relationships.attach_otc_uses): the hub stayed on the page
    assert "heartburn-and-digestion" in {c["slug"] for c in rec("aluminum-hydroxide")["categories"]}


# ── Part A, line 3: each guard sees the renamed record as the record that shipped ────────────────────────────────────
def test_the_title_hold_reads_the_title_published_under_the_old_address():
    shipped = {"caesium": {"title": "Cesium", "title_synonym": None}}
    same = [{"slug": "cesium", "title": "Cesium", "title_synonym": None}]
    held, _ = title_hold.hold(same, shipped=dict(shipped), changes={}, ledger={}, do_not_use={})
    assert held == []
    moved = [{"slug": "cesium", "title": "Caesium", "title_synonym": None}]
    held, _out = title_hold.hold(moved, shipped=dict(shipped), changes={}, ledger={}, do_not_use={})
    assert [h["slug"] for h in held] == ["cesium"] and moved[0]["title"] == "Cesium"      # held, not let through


def test_the_products_hold_follows_a_held_product_to_its_molecules_new_addresses():
    shipped = [{"slug": "cold-tablet", "name": "Cold tablet", "kind": "medicine",
                "molecules": [{"slug": "chlorphenamine"}, {"slug": "caffeine"}, {"slug": "paracetamol"}]}]
    records = [{"slug": "chlorpheniramine", "title": "Chlorpheniramine"}, {"slug": "caffeine", "title": "Caffeine"},
               {"slug": "paracetamol", "title": "Paracetamol"}]
    seed = [{"slug": "cold-tablet", "name": "Cold tablet", "kind": "medicine"}]
    out, held, removed = products_hold.hold([], {"failures": []}, seed, shipped, records, since="2026-12-20")
    assert [h["slug"] for h in held] == ["cold-tablet"] and removed == []
    assert [m["slug"] for m in out[0]["molecules"]] == ["chlorpheniramine", "caffeine", "paracetamol"]
    assert "molecules_left_catalog" not in held[0]


def test_the_snapshot_guard_compares_a_renamed_record_with_its_shipped_self(tmp_path, monkeypatch):
    from moleculefinder_etl.load import snapshot_guard as SG
    (tmp_path / "molecules").mkdir()
    was = rec("cesium") | {"slug": "caesium"}
    (tmp_path / "molecules" / "caesium.json").write_text(json.dumps(was))
    prior = SG._prior(tmp_path)
    assert prior["cesium"] is prior["caesium"]
    # and a regression under the new address is still refused
    monkeypatch.delenv(SG.OVERRIDE_ENV, raising=False)
    now = rec("cesium") | {"summary": "chemical compound"}
    if was.get("summary") and was["summary"] != "chemical compound":
        with pytest.raises(SG.SnapshotRegression):
            SG.check([now], tmp_path, fresh={})


def _shipped_before_the_rename(tmp_path: Path) -> Path:
    """This snapshot as it shipped before the rename: the two molecules and their pair under the old addresses."""
    out = tmp_path / "snap"
    shutil.copytree(SNAP, out)
    for new, old in (("acyclovir", "aciclovir"), ("valacyclovir", "valaciclovir")):
        r = json.loads((out / "molecules" / f"{new}.json").read_text())
        (out / "molecules" / f"{new}.json").unlink()
        (out / "molecules" / f"{old}.json").write_text(json.dumps(r | {"slug": old}))
    cd = json.loads((out / "compare_drawings.json").read_text())
    p = cd["pairs"].pop("acyclovir-vs-valacyclovir")
    seed = drawings.load_compare_seed()
    a, b = rec("acyclovir"), rec("valacyclovir")
    slug = "acyclovir-vs-valacyclovir"
    key = drawings.pair_key({**a, "slug": "aciclovir"}, {**b, "slug": "valaciclovir"},
                            (seed.get("captions") or {}).get(slug), (seed.get("shipped") or {}).get(slug),
                            (seed.get("stereo") or {}).get(slug))
    cd["pairs"]["aciclovir-vs-valaciclovir"] = p | {"a": "aciclovir", "b": "valaciclovir", "key": key}
    (out / "compare_drawings.json").write_text(json.dumps(cd))
    return out


def test_the_drawing_guard_carries_the_renamed_pair_and_stops_on_a_changed_one(tmp_path):
    old = _shipped_before_the_rename(tmp_path)
    now = json.loads((SNAP / "compare_drawings.json").read_text())
    by_cid, _ = DG.shipped(SNAP)
    records = [by_cid[c] for c in sorted(by_cid)]
    v = DG.check(records, now, old, allow_seeds=False)
    assert v.stops == [] and v.made == []
    assert "147 carried (1 under a renamed address)" in v.lines[2]
    changed = json.loads(json.dumps(now))
    changed["pairs"]["acyclovir-vs-valacyclovir"]["b_svg"] += " "
    v = DG.check(records, changed, old, allow_seeds=False)
    assert v.stopped and any("acyclovir-vs-valacyclovir" in s for s in v.stops)


def test_the_compare_recipe_carries_the_renamed_pair_without_drawing(tmp_path, monkeypatch):
    old = _shipped_before_the_rename(tmp_path)
    monkeypatch.setattr(drawings, "draw_pair", lambda *a, **k: (_ for _ in ()).throw(AssertionError("drew")))
    records = [json.loads(p.read_text()) for p in sorted(MOL.glob("*.json"))]
    prior = json.loads((old / "compare_drawings.json").read_text())
    out = drawings.compile_compare_drawings(records, json.loads((SNAP / "comparisons.json").read_text()),
                                            prior=prior)
    assert out["pairs"]["acyclovir-vs-valacyclovir"] == \
        json.loads((SNAP / "compare_drawings.json").read_text())["pairs"]["acyclovir-vs-valacyclovir"]


# ── Part C, line 9: the British words the spelling brief could not reach ─────────────────────────────────────────────
def test_the_part_words_and_the_cas_line_are_american():
    parts = (SEEDS_DIR / "structure_parts.yaml").read_text()
    assert "oxidised" not in parts and "vapour" not in parts
    assert "easily oxidized" in parts and "straight to vapor" in parts
    reg = (SEEDS_DIR.parent / "registry.py").read_text()
    assert "requires a CAS licence" not in reg and "requires a CAS license" in reg
    # the licence summaries /about/methodology prints are ours, not a quotation: the spelling check found "authorised"
    from moleculefinder_etl.sources import registry
    printed = [str(v.get("license") or "") for v in registry.SOURCES.values()] + [str(m) for *_, m in registry.LICENCE_CLASSES.values()]
    assert not [s for s in printed if "authorised" in s]
    for slug in ("vanillin", "benzaldehyde", "camphor"):
        assert "oxidised" not in json.dumps(rec(slug)) and "vapour" not in json.dumps(rec(slug)), slug


# ── Part D, lines 10 to 12: three polymers drawn as their repeat units ──────────────────────────────────────────────
UNITS = {
    "amylose": ("Two units of the chain", "alpha-1,4", 2,
                ("Amylose is the unbranched part of starch: a chain of glucose units joined alpha-1,4, which coils into "
                "a helix. The drawing shows two units.")),
    "amylopectin": ("Three units of the chain, one a branch", "alpha-1,4", 3,
                    ("Amylopectin is the branched part of starch: glucose joined alpha-1,4, with an alpha-1,6 branch "
                    "about every 24 to 30 units, far less often than glycogen. The drawing shows three units, one a "
                    "branch.")),
    "chitosan": ("Two units of the chain", "beta-1,4", 2,
                 ("Chitosan is chitin with most of its acetyl groups removed: a chain of glucosamine units joined "
                 "beta-1,4. Commercial grades keep a share of acetylated units. The drawing shows two units.")),
}


REPLACES = {
    "amylose": "PubChem's record of it, CID 53477771, is two glucose units with methyl caps, not the polymer.",
    "amylopectin": "PubChem's record of it, CID 439207, is a piece of five glucose units with one branch, not the polymer.",
    "chitosan": "PubChem's record of it, CID 71853, is a nine-unit piece capped with a methyl carbamate, not the polymer.",
}


@pytest.mark.parametrize("slug", sorted(UNITS))
def test_each_polymer_is_drawn_as_its_unit_and_says_so(slug):
    label, linkage, units, line = UNITS[slug]
    r = rec(slug)
    u = r["structure_repeat_unit"]
    assert (u["label"], u["linkage"], u["units"]) == (label, linkage, units)
    assert "<svg" in u["svg"] and u["layer"].startswith("<path class='mf-linkage'")
    assert not r.get("structure_svg") and not (r.get("structure_parts") or {}).get("parts")
    assert line in json.dumps(r, ensure_ascii=False)
    assert u["replaces"] == REPLACES[slug]          # the brief's "Replaces:" line (glycogen's and chitin's pattern)
    # its hubs are matched on the unit (repeat_units.yaml `hubs: repeat-unit`): no ether from a fragment's methyl caps
    assert "ethers" not in {c["slug"] for c in r["categories"]}


def test_amylose_is_starchs_unit_and_amylopectin_is_glycogens():
    assert rec("amylose")["structure_repeat_unit"]["smiles"] == rec("starch")["structure_repeat_unit"]["smiles"]
    ap, gl = rec("amylopectin")["structure_repeat_unit"], rec("glycogen")["structure_repeat_unit"]
    assert ap["smiles"] == gl["smiles"] and ap.get("also") == gl.get("also")
    assert "alpha-1,6" in json.dumps(ap.get("also"))


def test_chitosan_is_chitins_unit_with_its_acetyl_groups_removed():
    smiles = "*O[C@@H]1O[C@H](CO)[C@@H](O[C@@H]2O[C@H](CO)[C@@H](O*)[C@H](O)[C@H]2N)[C@H](O)[C@H]1N"
    u = rec("chitosan")["structure_repeat_unit"]
    assert u["smiles"] == smiles
    # chitin's unit, written the same way, with each acetamide's acetyl taken off: every stereo mark as it was
    assert rec("chitin")["structure_repeat_unit"]["smiles"].replace("NC(C)=O", "N") == smiles
    groups = {c["slug"] for c in rec("chitosan")["categories"] if c.get("kind") == "functional_group"}
    assert groups == {"alcohols", "amines"}


# ── Part D, lines 13 to 16: notes on four records ───────────────────────────────────────────────────────────────────
def _hexitol(m, Chem) -> str:
    """The open-chain half of a glucosyl hexitol: cut at the anomeric carbon's exocyclic oxygen (the hexitol keeps it)."""
    anomeric = next(a for a in m.GetAtoms() if a.GetSymbol() == "C" and a.IsInRing()
                    and sum(n.GetSymbol() == "O" for n in a.GetNeighbors()) == 2)
    link = next(n for n in anomeric.GetNeighbors() if n.GetSymbol() == "O" and not n.IsInRing())
    bond = m.GetBondBetweenAtoms(anomeric.GetIdx(), link.GetIdx()).GetIdx()
    pieces = Chem.GetMolFrags(Chem.FragmentOnBonds(m, [bond], addDummies=False), asMols=True)
    chain = next(p for p in pieces if not p.GetRingInfo().NumRings())
    return Chem.MolToSmiles(chain)


def test_isomalts_unspecified_carbon_is_where_gpm_and_gps_differ():
    Chem = pytest.importorskip("rdkit.Chem")
    m = Chem.MolFromSmiles(rec("isomalt")["isomeric_smiles"])
    free = [c for c, tag in Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False)
            if tag == "?"]
    assert len(free) == 1 and not m.GetAtomWithIdx(free[0]).IsInRing()
    sorbitol = Chem.MolToSmiles(Chem.MolFromSmiles("OC[C@H](O)[C@@H](O)[C@H](O)[C@H](O)CO"))     # D-glucitol, CID 5780
    mannitol = Chem.MolToSmiles(Chem.MolFromSmiles("OC[C@@H](O)[C@@H](O)[C@H](O)[C@H](O)CO"))    # D-mannitol, CID 6251
    found = set()
    for tag in (Chem.ChiralType.CHI_TETRAHEDRAL_CW, Chem.ChiralType.CHI_TETRAHEDRAL_CCW):
        rw = Chem.RWMol(m)
        rw.GetAtomWithIdx(free[0]).SetChiralTag(tag)
        h = _hexitol(Chem.MolFromSmiles(Chem.MolToSmiles(rw)), Chem)
        found.add({sorbitol: "GPS (sorbitol)", mannitol: "GPM (mannitol)"}.get(h, h))
    assert found == {"GPS (sorbitol)", "GPM (mannitol)"}


def test_citrals_double_bond_by_the_aldehyde_is_unspecified():
    Chem = pytest.importorskip("rdkit.Chem")
    m = Chem.MolFromSmiles(rec("citral")["isomeric_smiles"])
    ald = m.GetSubstructMatch(Chem.MolFromSmarts("[CX3H1](=O)[CX3]=[CX3]"))
    bond = m.GetBondBetweenAtoms(ald[2], ald[3])
    assert bond.GetStereo() == Chem.BondStereo.STEREONONE


NOTES = ("isomalt", "citral", "bismuth-subsalicylate", "borax")


def test_the_four_notes_are_on_their_pages_and_two_are_kept_as_drawn():
    notes = yaml.safe_load((SEEDS_DIR / "structure_notes.yaml").read_text())
    flat = json.dumps(notes, ensure_ascii=False)
    for slug in NOTES:
        assert slug in flat, slug
    rulings = yaml.safe_load((ROOT / "moleculefinder_etl" / "review" / "drawings_rulings.yaml").read_text())
    kept = rulings["allow"]["kept-as-drawn"]["records"]
    assert {"isomalt", "citral"} <= set(kept)
    # bismuth subsalicylate: the note alone; its record is C7H6BiO4, so no conventional C7H5BiO4 (the weight's source
    # would have to change)
    assert "bismuth-subsalicylate" not in (yaml.safe_load((SEEDS_DIR / "conventional_formulas.yaml").read_text()) or {})
    assert rec("bismuth-subsalicylate")["molecular_formula"] == "C7H6BiO4"
