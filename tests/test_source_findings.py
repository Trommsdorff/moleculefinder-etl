"""What the first source check found, fixed (2026-11-28, brief ../TRUST-5B-SOURCE-FINDINGS-PROMPT.md).

Pembrolizumab's PubChem number is a substance id, not a compound: the page links no PubChem compound
(pubchem_not_compound.yaml). Ivermectin's and sulfamethoxazole's Drugs@FDA applications are discontinued: kept, marked,
never counted as a current basis (licences_discontinued.yaml); both keep their labels."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from moleculefinder_etl import dataset
from moleculefinder_etl.transform import medicine_status, relationships

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshots" / "molecules"


def _rec(slug):
    return json.loads((SNAP / f"{slug}.json").read_text())


# ── pembrolizumab ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_a_number_that_is_no_compound_is_marked_and_a_stale_entry_stops_the_build(tmp_path):
    seed = tmp_path / "x.yaml"
    seed.write_text("pembrolizumab: {number: 254741536, is: a substance id, how: Wikidata, link: none, read: '2026-11-28'}\n")
    recs = [{"slug": "pembrolizumab", "cid": 254741536}, {"slug": "caffeine", "cid": 2519}]
    assert relationships.attach_pubchem_not_compound(recs, seed) == ["pembrolizumab"]
    assert recs[0]["pubchem_compound"] is False and "pubchem_compound" not in recs[1]
    with pytest.raises(SystemExit, match="read it again"):
        relationships.attach_pubchem_not_compound([{"slug": "pembrolizumab", "cid": 1}], seed)
    seed.write_text("nobody: {number: 1, is: x, how: x, link: x, read: '2026-11-28'}\n")
    with pytest.raises(SystemExit, match="unknown slug"):
        relationships.attach_pubchem_not_compound(recs, seed)


def test_pembrolizumab_links_no_pubchem_compound_in_the_snapshot_and_the_dataset():
    r = _rec("pembrolizumab")
    assert r["cid"] == 254741536 and r["pubchem_compound"] is False
    assert dataset.molecule_row(r, [])["pubchem_cid"] is None
    # every other record is left without the field
    assert sum(1 for p in SNAP.glob("*.json") if "pubchem_compound" in json.loads(p.read_text())) == 1


# ── the discontinued applications ────────────────────────────────────────────────────────────────────────────────────
def test_a_discontinued_application_is_kept_marked_and_never_a_current_basis(tmp_path):
    seed = tmp_path / "d.yaml"
    seed.write_text("ivermectin: {application: NDA 050742, products: both Discontinued, read: '2026-11-28', "
                    "source: 'https://www.fda.gov/media/89850/download'}\n")
    appr = {"regulator": "US Food and Drug Administration", "register": "Drugs@FDA", "application": "NDA 050742",
            "basis": "Marketed today (prescription) under NDA 050742 in the Drugs@FDA data files."}
    assert medicine_status.licence_side(appr)[0] == "prescription"
    recs = [{"slug": "ivermectin", "approval": dict(appr)}]
    assert relationships.attach_discontinued(recs, seed) == ["ivermectin"]
    assert recs[0]["approval"]["discontinued"]["read"] == "2026-11-28"
    assert medicine_status.licence_side(recs[0]["approval"]) == (None, None)
    with pytest.raises(SystemExit, match="read it again"):
        relationships.attach_discontinued([{"slug": "ivermectin", "approval": {**appr, "application": "ANDA 123456"}}], seed)


@pytest.mark.parametrize("slug,application,label", [("ivermectin", "NDA 050742", "stromectol"),
                                                    ("sulfamethoxazole", "NDA 017377", "bactrim-ds")])
def test_both_keep_their_labels_and_lose_only_the_discontinued_application(slug, application, label):
    r = _rec(slug)
    assert r["approval"]["application"] == application and r["approval"]["discontinued"]["read"] == "2026-11-28"
    st = r["medicine_status"]
    assert st["status"] == "prescription" and not st.get("unsettled")
    assert not any(e.get("kind") == "licence" for e in st["prescription"])
    assert any(e.get("kind") == "label" and e.get("slug") == label for e in st["prescription"])


# ── the nine and phenibut (section 3) ────────────────────────────────────────────────────────────────────────────────
RECORDED = {"bromazepam": ("French medicines agency (ANSM)", "CIS 66796142"),
            "cortisone": ("Italian Medicines Agency (AIFA)", "AIC 004561015"),
            "metamizole": ("Italian Medicines Agency (AIFA)", "AIC 008679033"),
            "rilmenidine": ("French medicines agency (ANSM)", "CIS 67541600"),
            "tianeptine": ("French medicines agency (ANSM)", "CIS 65411280"),
            "trimetazidine": ("French medicines agency (ANSM)", "CIS 62611660")}
REMOVED = ("amobarbital", "secobarbital", "oxymetholone")      # no current authorisation found: removed (Garrett, 2026-11-28)


@pytest.mark.parametrize("slug", sorted(RECORDED))
def test_each_authorisation_is_recorded_from_the_regulators_own_register(slug):
    a = _rec(slug)["approval"]
    regulator, number = RECORDED[slug]
    assert a["regulator"] == regulator and a["application"].startswith(number)
    assert relationships.is_regulator_url(a["source"]) and "2026-11-28" in a["basis"] and "prescription" in a["basis"].lower()
    assert "—" not in a["basis"] and "–" not in a["basis"]


@pytest.mark.parametrize("slug", REMOVED)
def test_the_three_with_no_authorisation_found_are_removed(slug):
    """Garrett's ruling (2026-11-28), carried out at the freeze release (2026-12-13): out of the canon, held in
    deferred_rows.csv, and no molecule file (the web answers 410)."""
    import csv

    from moleculefinder_etl.transform import canon
    with canon.SCOPE_B_CSV.open(newline="", encoding="utf-8") as f:
        assert slug not in {r["molecule"].strip().lower() for r in csv.DictReader(f)}
    with (canon.SEEDS_DIR / "deferred_rows.csv").open(newline="", encoding="utf-8") as f:
        held = {r["molecule"].strip().lower() for r in csv.DictReader(x for x in f if not x.startswith("#"))}
    assert slug in held
    assert not (SNAP / f"{slug}.json").exists()


def test_phenibut_says_only_what_its_latvian_record_supports():
    r = _rec("phenibut")
    st = r["medicine_status"]
    assert st["status"] == medicine_status.NATIONAL and not st["otc"] and not st["prescription"]
    assert (st["national"]["country"], st["national"]["supply"]) == ("Latvia", "prescription")
    assert st["national"]["licence"]["application"].startswith("registration 98-0294")
    assert st["national"]["licence"]["source"] == "https://dati.zva.gov.lv/zalu-registrs/info/98-0294"
    assert "sold as a supplement in some countries" in r["description"]          # the frozen description is untouched


def test_a_national_exception_must_name_its_country_supply_and_register(tmp_path, monkeypatch):
    seed = tmp_path / "approvals.yaml"
    seed.write_text("x:\n  regulator: R\n  basis: b\n  exception: {ruled: '2026-10-18', by: G, why: w, marketed: national, "
                    "country: Latvia, supply: sometimes}\n")
    monkeypatch.setattr(relationships, "APPROVALS_YAML", seed)
    with pytest.raises(SystemExit) as e:
        relationships.ruled_exceptions()
    assert "names its country and its supply" in str(e.value) and "register address" in str(e.value)
