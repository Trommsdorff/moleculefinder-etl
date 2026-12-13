"""The names ledger (TRUST-8C, Garrett's word, 2026-11-30): a name appears on "Also called" only after a read kept it."""
from __future__ import annotations

import datetime as dt
import json

import pytest
import yaml

from moleculefinder_etl.config import SEEDS_DIR
from moleculefinder_etl.review import names as names_mod
from moleculefinder_etl.transform import names_ledger as NL

SNAP = SEEDS_DIR.parents[2] / "data" / "snapshots" / "molecules"


def ledger(data):
    return NL.Ledger(data)


def rec(slug="x", title="Xene", wd=None, ds=None, ts=None, other=None, syn=None):
    r = {"slug": slug, "title": title, "wikidata_names": wd or [], "display_synonyms": ds or [], "title_synonym": ts,
         "synonyms": syn or [], "cid": 1, "description": "", "why_it_matters": None}
    if other:
        r["other_names"] = other
    return r


L = {"x": {"Alpha": "kept, 2026-11-30 audit", "Beta": {"dropped": "2026-11-30 audit", "why": "class (SURE): a class.",
                                                        "search": "no"},
           "Gamma": {"dropped": "2026-11-30 audit", "why": "misspelling (SURE): garbled.", "search": "keep"},
           "Hand": "kept, by hand (test)"}}


def test_a_kept_name_is_shown_a_waiting_one_is_not():
    r = rec(wd=["Alpha", "Delta"])
    NL.apply([r], ledger=ledger(L))
    assert r["also_called"] == ["Alpha"]
    assert NL.waiting([r], ledger(L)) == [{"slug": "x", "title": "Xene", "name": "Delta"}]


def test_a_dropped_name_never_returns_and_search_follows_its_mark():
    r = rec(wd=["Beta", "Gamma", "Alpha"], syn=["Xene", "Beta", "Gamma"])
    NL.apply([r], ledger=ledger(L))
    assert r["also_called"] == ["Alpha"]
    assert r["synonyms"] == ["Xene", "Gamma"]          # a class leaves search; a misspelling a person might type stays
    assert NL.waiting([r], ledger(L)) == []


def test_a_line_with_no_kept_name_is_empty_not_a_stub():
    r = rec(wd=["Beta"])
    NL.apply([r], ledger=ledger(L))
    assert r["also_called"] == []


def test_a_hand_line_name_without_a_ledger_entry_stops_the_build():
    with pytest.raises(SystemExit, match="no ledger entry"):
        NL.apply([rec(other=["Hand", "Unread"])], ledger=ledger(L))
    r = rec(other=["Hand", "Alpha"])
    NL.apply([r], ledger=ledger(L))
    assert r["also_called"] == ["Hand", "Alpha"]


def test_a_shown_name_with_no_keeping_read_stops_the_build():
    r = rec(wd=["Alpha"])
    r["also_called"] = ["Alpha", "Delta"]
    with pytest.raises(SystemExit, match="not kept"):
        NL.check([r], ledger(L))


def test_a_dropped_title_name_is_chosen_again_from_kept_names():
    r = rec(slug="sucralose", title="Sucralose", ds=["Splenda", "E955"], ts="Splenda")
    data = {"sucralose": {"Splenda": {"dropped": "a", "why": "product (SURE): x", "search": "keep"},
                          "E955": "kept, test"}}
    NL.apply([r], ledger=ledger(data))
    assert r["title_synonym"] is None and r["also_called"] == ["E955"]   # E955 is not in the description


def test_the_freeze_release_ruling_on_the_six_titles():
    """Garrett's ruling 1 (2026-12-06), applied at the freeze release: four product names the page is about are kept by
    hand; Ceftin and Mothballs stay dropped, so those two titles lose their parenthetical."""
    led = NL.load()
    for slug, name in [("isopropyl-alcohol", "Rubbing Alcohol"), ("magnesium-hydroxide", "milk of magnesia"),
                       ("sodium-hypochlorite", "bleach"), ("sucralose", "Splenda")]:
        assert led.kept(slug, name) and "by hand: a product name the page is about" in led.entry(slug, name)
    assert led.status("cefuroxime", "Ceftin") == NL.DROPPED and led.status("naphthalene", "Mothballs") == NL.DROPPED
    assert not hasattr(NL, "TITLE_SYNONYMS_HELD") and not hasattr(NL, "HELD_TITLE_SYNONYMS")


def test_a_waiting_title_name_is_not_shown_in_the_title():
    r = rec(title="Newone", ds=["Fresh"], ts="Fresh")
    NL.apply([r], ledger=ledger({}))
    assert r["title_synonym"] is None and r["also_called"] == []


def test_the_ledger_refuses_a_bad_entry():
    with pytest.raises(SystemExit):
        NL.Ledger({"x": {"A": "maybe"}})
    with pytest.raises(SystemExit):
        NL.Ledger({"x": {"A": {"dropped": "a", "search": "no"}}})       # no why
    assert NL.Ledger({"x": {"A": {"dropped": "a", "why": "w", "search": False}}}).status("x", "a") == NL.DROPPED


# ── the committed seed and snapshot ─────────────────────────────────────────────────────────────────────────────────
def test_the_seed_holds_the_audit_and_the_rulings():
    led = NL.load()
    c = led.counts()
    assert c["dropped"] >= 238 and c["kept"] >= 1957
    for slug, name in [("methyl-salicylate", "Oil of wintergreen"), ("coenzyme-q10", "Ubiquinone"), ("coenzyme-q10", "CoQ"),
                       ("sucrose", "sugar"), ("estradiol-medication", "oestradiol"), ("isoamyl-acetate", "banana oil"),
                       ("allyl-isothiocyanate", "oil of mustard"), ("carmine", "crimson lake")]:
        assert led.kept(slug, name), (slug, name)
    for slug, name in [("leucine", "leucovorin"), ("levofloxacin", "Floxin"), ("sodium-nitrate", "Niter"),
                       ("furosemide", "dihydroflumethiazide"), ("potassium-nitrate", "Salt peter"),
                       ("isotretinoin", "cis-RA"), ("guaiacol", "Methoxyphenol"), ("calcitonin", "Miacalcic")]:
        assert led.status(slug, name) == NL.DROPPED, (slug, name)
    assert led.kept("isotretinoin", "13-cis-retinoic acid") and led.kept("guaiacol", "2-methoxyphenol")


def test_every_hand_line_name_is_kept_by_hand():
    seed = yaml.safe_load((SEEDS_DIR / "other_names.yaml").read_text())
    led = NL.load()
    for slug, e in seed.items():
        for n in e["names"]:
            assert led.kept(slug, n), (slug, n)


def test_the_committed_snapshot_shows_only_kept_names():
    led = NL.load()
    assert len(list(SNAP.glob("*.json"))) > 900
    for f in sorted(SNAP.glob("*.json")):
        m = json.loads(f.read_text())
        assert "also_called" in m, m["slug"]
        for n in m["also_called"]:
            assert led.kept(m["slug"], n), (m["slug"], n)
        ts = m.get("title_synonym")
        assert not ts or led.kept(m["slug"], ts), (m["slug"], ts)
        for s in m.get("synonyms") or []:
            e = led.entry(m["slug"], s)
            assert not (isinstance(e, dict) and e.get("search") == "no"), (m["slug"], s)


# ── the foreign-language filter ──────────────────────────────────────────────────────────────────────────────────────
def test_the_foreign_filter_catches_the_audits_foreign_forms_and_no_kept_name():
    led = NL.load()
    titles = {}
    for f in SNAP.glob("*.json"):
        m = json.loads(f.read_text())
        titles[m["slug"]] = m["title"]
    caught = total = 0
    for slug, row in led.by_slug.items():
        kept = [led.names[(slug, k)] for k, (st, _) in row.items() if st == NL.KEPT]
        for k, (st, e) in row.items():
            name = led.names[(slug, k)]
            if st == NL.DROPPED and str(e.get("why", "")).startswith("foreign-language form"):
                total += 1
                caught += NL.foreign_name(name, [titles.get(slug)] + kept)
            if st == NL.KEPT:
                others = [titles.get(slug)] + [x for x in kept if x != name]
                assert not NL.foreign_name(name, others), (slug, name)
    assert total >= 75 and caught >= 48


@pytest.mark.parametrize("name", ["Tomoxetinum", "ipratropii bromidum", "Mefenaminsaeure", "Acide tannique",
                                  "Acido yohimbico", "Natriumsulfit", "Azotyn sodowy"])
def test_foreign_shapes(name):
    assert NL.foreign_name(name, ["Something"])


@pytest.mark.parametrize("name", ["aluminum", "platinum", "Allergina", "Dormicum", "Carborundum", "petrolatum", "Claritin"])
def test_english_and_brand_shapes_are_not_foreign(name):
    assert not NL.foreign_name(name, ["Loratadine"])


def test_a_foreign_form_is_set_aside_not_waiting():
    r = rec(slug="y", title="Arginine", wd=["L-Arginin", "Argininum", "R"])
    NL.apply([r], ledger=ledger({}))
    assert [w["name"] for w in NL.waiting([r], ledger({}))] == ["R"]


# ── the weekly read's names batch ───────────────────────────────────────────────────────────────────────────────────
def test_the_weekly_batch_caps_and_carries():
    recs = [rec(slug=f"m{i:03d}", title=f"T{i}", wd=["Aa", "Bb"]) for i in range(100)]
    chosen, carried = names_mod.pick(recs, cap=150, ledger=ledger({}))
    assert len(chosen) == 150 and carried == 50
    assert len({w["slug"] for w in chosen}) == 75                   # a molecule is never split


def test_the_proposal_keeps_what_the_read_did_not_drop_and_only_closed_batches(tmp_path):
    recs = [rec(slug="a", title="A", wd=["N1", "N2"]), rec(slug="b", title="B", wd=["N3"])]
    for r in recs:
        r["also_called"] = []
    chosen, _ = names_mod.pick(recs, ledger=ledger({}))
    files, where = names_mod.prepare(tmp_path, chosen, {r["slug"]: r for r in recs}, "result.jsonl", "END")
    text = "\n".join([json.dumps({"batch": "names-01.md", "slug": "a", "name": "N2", "verdict": "class", "why": "a class",
                                  "sureness": "SURE"}),
                      json.dumps({"batch": "names-01.md", "slug": "a", "name": "nope", "verdict": "class", "why": "x",
                                  "sureness": "SURE"}),
                      json.dumps({"batch": "names-01.md", "done": True, "molecules": 2, "names_judged": 3}), "END"])
    parsed = names_mod.parse(text, "END", chosen, files)
    change = names_mod.proposal(dt.date(2026, 12, 8), chosen, parsed, where)
    assert change == {"a": {"N1": "kept, 2026-12-08 chemistry read",
                            "N2": {"dropped": "2026-12-08 chemistry read", "why": "class (SURE): a class", "search": "no"}},
                      "b": {"N3": "kept, 2026-12-08 chemistry read"}}
    assert len(parsed["bad"]) == 1
    p = names_mod.write_proposal(tmp_path, dt.date(2026, 12, 8), change, 0)
    st = names_mod.status(tmp_path, recs, ledger({}))
    assert st == {"waiting": 3, "pending_check": 3, "files": [p.name]}
    assert "waiting for Cowork's check" in names_mod.line(st)
    unclosed = names_mod.parse("END", "END", chosen, files)
    assert names_mod.proposal(dt.date(2026, 12, 8), chosen, unclosed, where) == {}
