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

    def kept(self, slug, name):
        return self.status(slug, name) == names_ledger.KEPT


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
    # a name the names ledger dropped (as Ceftin and Mothballs left their titles at the freeze release)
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


def test_a_held_name_goes_back_first_on_both_name_lines():
    # The first catch-up of 2026-12-08 stopped on the web's verify-snapshot check 11: the title kept "(CBD)" but the
    # line under the H1 no longer carried CBD. A held parenthetical stands first on both lines, as published.
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": None,
             "display_synonyms": ["CBD Oil", "Epidiolex", "Melody Cloverstrip", "NanoCDB"], "also_called": []},
            {"slug": "pembrolizumab", "title": "Pembrolizumab", "title_synonym": None,
             "display_synonyms": [], "also_called": []},
            {"slug": "dihydrotestosterone", "title": "Dihydrotestosterone", "title_synonym": None,
             "display_synonyms": ["androstanolone", "dht", "stanolone"], "also_called": ["androstanolone"]}]
    shipped = {"cannabidiol": {"title": "Cannabidiol", "title_synonym": "CBD"},
               "pembrolizumab": {"title": "Pembrolizumab", "title_synonym": "Keytruda"},
               "dihydrotestosterone": {"title": "Dihydrotestosterone", "title_synonym": "DHT"}}
    held, _ = _go(recs, shipped)
    assert len(held) == 3
    cbd, keytruda, dht = recs
    assert cbd["display_synonyms"] == ["CBD", "CBD Oil", "Epidiolex", "Melody Cloverstrip"]   # still four
    assert cbd["also_called"] == ["CBD"]
    assert keytruda["display_synonyms"] == ["Keytruda"] and keytruda["also_called"] == ["Keytruda"]
    assert dht["display_synonyms"] == ["DHT", "androstanolone", "stanolone"]                  # never twice
    assert dht["also_called"] == ["DHT", "androstanolone"]
    for r in recs:                                                                            # web check 11
        assert r["title_synonym"] in r["display_synonyms"]


def test_a_held_name_the_ledger_does_not_keep_stays_off_also_called():
    recs = [{"slug": "cannabidiol", "title": "Cannabidiol", "title_synonym": "Epidiolex",
             "display_synonyms": ["Epidiolex"], "also_called": ["Epidiolex"]}]
    class _NotKept(_Ledger):
        def kept(self, slug, name):
            return name != "CBD"
    title_hold.hold(recs, shipped={"cannabidiol": {"title": "Cannabidiol", "title_synonym": "CBD"}}, changes={},
                    ledger=_NotKept(), do_not_use=frozenset())
    assert recs[0]["title_synonym"] == "CBD" and recs[0]["display_synonyms"][0] == "CBD"
    assert recs[0]["also_called"] == ["Epidiolex"]

