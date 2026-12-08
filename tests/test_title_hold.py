"""The title hold (transform/title_hold.py; the weekly-failure brief of 2026-12-08, section A): a refresh never changes
a page title unseen. Monday 2026-12-07 would have dropped four parentheticals (CBD, DHT, Sunlenca, Keytruda) after
Wikidata removed those aliases; nothing in the run looked at titles."""
import inspect
import json

from moleculefinder_etl import pipeline
from moleculefinder_etl.config import SEED_DIR
from moleculefinder_etl.transform import names_ledger, title_hold


class _Ledger:
    def __init__(self, dropped=()):
        self.dropped = {(s, n.casefold()) for s, n in dropped}

    def status(self, slug, name):
        return names_ledger.DROPPED if (slug, name.casefold()) in self.dropped else names_ledger.KEPT


def _go(records, shipped, changes=None, dropped=(), skip=frozenset()):
    return title_hold.hold(records, shipped=shipped, changes=changes or {}, ledger=_Ledger(dropped), do_not_use=skip)


SHIPPED = {"cannabidiol": {"title": "Cannabidiol", "title_synonym": "CBD"},
           "norethisterone": {"title": "Norethisterone", "title_synonym": "Norethindrone"}}


def test_an_upstream_loss_of_the_parenthetical_is_held_with_the_published_title():
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": None}]
    held, shipped = _go(recs, SHIPPED)
    assert recs[0]["title_synonym"] == "CBD"
    assert held == [{"slug": "cannabidiol", "shipped": ["Cannabidiol", "CBD"], "computed": ["Cannabidiol", None]}]
    assert shipped["cannabidiol"] == {"title": "Cannabidiol", "title_synonym": "CBD"}
    assert "kept \"Cannabidiol (CBD)\"" in title_hold.report_line(held[0])


def test_a_changed_title_itself_is_held_too():
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol (drug)", "title_synonym": "CBD"}]
    held, _ = _go(recs, SHIPPED)
    assert recs[0]["title"] == "Cannabidiol" and len(held) == 1


def test_a_case_change_the_page_prints_the_same_is_not_a_change():
    recs = [{"slug": "norethisterone", "title": "Norethisterone", "title_synonym": "norethindrone"}]
    held, _ = _go(recs, SHIPPED)
    assert held == [] and recs[0]["title_synonym"] == "norethindrone"


def test_a_change_a_seed_decided_ships_and_updates_the_published_titles():
    # the do-not-use list
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": None}]
    held, shipped = _go(recs, SHIPPED, skip=frozenset({"cbd"}))
    assert held == [] and recs[0]["title_synonym"] is None and shipped["cannabidiol"]["title_synonym"] is None
    # a name the names ledger dropped (the freeze release's six, once TITLE_SYNONYMS_HELD is off)
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": None}]
    held, _ = _go(recs, SHIPPED, dropped=[("cannabidiol", "CBD")])
    assert held == [] and recs[0]["title_synonym"] is None


def test_a_ruled_change_ships_only_with_exactly_the_ruled_values():
    ruled = {"cannabidiol": {"title": "Cannabidiol", "title_synonym": "Epidiolex", "ruled": "Garrett, test"}}
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": "Epidiolex"}]
    held, shipped = _go(recs, SHIPPED, changes=ruled)
    assert held == [] and shipped["cannabidiol"]["title_synonym"] == "Epidiolex"
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": None}]
    held, _ = _go(recs, SHIPPED, changes=ruled)
    assert len(held) == 1 and recs[0]["title_synonym"] == "CBD"


def test_a_new_molecule_takes_its_title_and_joins_the_file(tmp_path):
    recs = [{"slug": "newone", "title": "Newone", "title_synonym": "N1"}]
    held, shipped = _go(recs, SHIPPED)
    assert held == [] and shipped["newone"] == {"title": "Newone", "title_synonym": "N1"}
    assert set(SHIPPED) <= set(shipped)                       # an entry is never removed
    title_hold.write(held, shipped, tmp_path / "h.json", tmp_path / "s.json")
    assert list(json.loads((tmp_path / "s.json").read_text())) == sorted(shipped)
    assert json.loads((tmp_path / "h.json").read_text()) == []


def test_the_pipeline_holds_titles_after_the_names_ledger_and_reports_them():
    src = inspect.getsource(pipeline)
    assert src.index("names_ledger.apply(kept, labels)") < src.index("title_hold.hold(kept)")
    rep = inspect.getsource(pipeline._report_titles_held)
    assert "title_hold.write(" in rep and "Titles held" in rep


def test_the_published_titles_cover_the_four_the_12_07_refresh_would_have_changed():
    shipped = json.loads((SEED_DIR / "titles_shipped.json").read_text())
    assert shipped["cannabidiol"]["title_synonym"] == "CBD"
    assert shipped["dihydrotestosterone"]["title_synonym"] == "DHT"
    assert shipped["lenacapavir"]["title_synonym"] == "Sunlenca"
    assert shipped["pembrolizumab"]["title_synonym"] == "Keytruda"
    assert shipped["orforglipron"] == {"title": "Orforglipron", "title_synonym": "Foundayo"}


def test_the_ruled_changes_file_loads():
    assert isinstance(title_hold.load_changes(), dict)
