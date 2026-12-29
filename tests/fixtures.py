"""Compact PUG-View-shaped fixtures + assembly helpers for offline tests.

The string shapes here mirror what PubChem actually returns (verified against
live records for caffeine/ethanol/capsaicin/glucose while building M1), so the
parser tests exercise real-world formatting without any network.
"""
from __future__ import annotations


def tox_record(strings: list[str], source: str | None = "Hazardous Substances Data Bank (HSDB)") -> dict:
    """A PUG-View 'Toxicity' record whose String leaves are `strings`, each Information item
    citing reference 1, `source` (a PUG-View SourceName; None for no reference)."""
    ref = {"ReferenceNumber": 1} if source else {}
    rec = {"Section": [{"TOCHeading": "Non-Human Toxicity Values", "Information": [
        {**ref, "Value": {"StringWithMarkup": [{"String": s}]}} for s in strings]}]}
    if source:
        rec["Reference"] = [{"ReferenceNumber": 1, "SourceName": source}]
    return {"Record": rec}


def ghs_record(strings: list[str], picto_urls: list[str] | None = None,
               source: str | None = "European Chemicals Agency (ECHA)") -> dict:
    """A PUG-View 'GHS Classification' record with String leaves + pictogram Markup URLs, every
    item citing reference 1, `source`."""
    ref = {"ReferenceNumber": 1} if source else {}
    info = [{**ref, "Value": {"StringWithMarkup": [{"String": s}]}} for s in strings]
    if picto_urls:
        info.append({**ref, "Value": {"StringWithMarkup": [
            {"String": "Pictogram(s)", "Markup": [{"URL": u, "Type": "Icon"} for u in picto_urls]}]}})
    rec = {"Section": [{"TOCHeading": "GHS Classification", "Information": info}]}
    if source:
        rec["Reference"] = [{"ReferenceNumber": 1, "SourceName": source}]
    return {"Record": rec}


# Property blocks in the *current* PubChem field naming (SMILES/ConnectivitySMILES).
CAFFEINE_PROPS = {
    "CID": 2519, "MolecularFormula": "C8H10N4O2", "MolecularWeight": "194.19",
    "SMILES": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "ConnectivitySMILES": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
    "InChI": "InChI=1S/C8H10N4O2", "InChIKey": "RYYVLZVUVIJVGH-UHFFFAOYSA-N",
    "XLogP": -0.1, "TPSA": 58.4, "HBondDonorCount": 0, "HBondAcceptorCount": 3,
    "RotatableBondCount": 0, "Complexity": 293, "Charge": 0,
}
THEOBROMINE_PROPS = {
    "CID": 5429, "MolecularFormula": "C7H8N4O2", "MolecularWeight": "180.16",
    "SMILES": "CN1C=NC2=C1C(=O)NC(=O)N2C", "ConnectivitySMILES": "CN1C=NC2=C1C(=O)NC(=O)N2C",
    "InChIKey": "YAPQBXQYLJRXSA-UHFFFAOYSA-N", "XLogP": -0.8, "TPSA": 67.2,
    "HBondDonorCount": 1, "HBondAcceptorCount": 3, "RotatableBondCount": 0, "Complexity": 289, "Charge": 0,
}
ETHANOL_PROPS = {
    "CID": 702, "MolecularFormula": "C2H6O", "MolecularWeight": "46.07",
    "SMILES": "CCO", "ConnectivitySMILES": "CCO", "InChIKey": "LFQSCWFLJHTTHZ-UHFFFAOYSA-N",
    "XLogP": -0.1, "TPSA": 20.2, "HBondDonorCount": 1, "HBondAcceptorCount": 1,
    "RotatableBondCount": 0, "Complexity": 2.8, "Charge": 0,
}


def canon_row(cid, title, **kw):
    row = {"cid": cid, "enwiki_title": title, "wikidata_qid": kw.get("qid"),
           "tier": kw.get("tier", "canon"), "summary": kw.get("summary"),
           "pageviews": kw.get("pageviews", 0)}
    return row


def fetched(props, **kw):
    # A parsed toxicity row names its sources (the source-licence rule); a test row that does
    # not say otherwise is HSDB's, as parse_ld50 would have stamped it.
    tox = [r if "sources" in r else {**r, "sources": ["hsdb"]} for r in kw.get("toxicity", [])]
    return {"props": props, "synonyms": kw.get("synonyms", []), "curated": kw.get("curated"),
            "toxicity": tox, "ghs": kw.get("ghs")}


def sourced(rec: dict) -> dict:
    """A hand-built test record made to cite its sources the way an assembled one does, so the
    export's licence gate (transform/licence_gate.py) passes it: a summary cites Wikidata, and
    an LD50 is a toxicity row HSDB reports."""
    rec = dict(rec)
    if rec.get("summary") and "summary_source" not in rec:
        rec["summary_source"] = "wikidata"
    if rec.get("ld50_mg_per_kg") is not None and not rec.get("toxicity"):
        rec.setdefault("ld50_species", "rat")
        rec.setdefault("ld50_route", "oral")
        rec["toxicity"] = [{"endpoint": "LD50", "species": rec["ld50_species"], "route": rec["ld50_route"],
                            "value_num": rec["ld50_mg_per_kg"], "unit": "mg/kg",
                            "confidence": "from_source", "sources": ["hsdb"]}]
    return rec


def built_names(title: str, wikidata=(), pubchem=(), props: dict | None = None, slug: str | None = None) -> dict:
    """The record the build makes when Wikidata and PubChem give these names: ``synonyms`` (search), ``display_synonyms``,
    ``wikidata_names`` and ``also_called`` (the line the page prints, through the real names ledger).

    For a test of a name rule (brief PASTED-10, 2026-12-28). The names a source gave on the day a rule was written are the
    test's own input, so its answer is exact and stays exact; the committed snapshot's lists move with every weekly read
    and no test may demand one whole (tests/test_moving_names.py).

    ``slug``: the record's address where it is not the title's own (the ledger is keyed by address)."""
    from moleculefinder_etl.transform import assemble, names_ledger
    row = {**canon_row(1, title), "wikidata_label": None, "wikidata_aliases": list(wikidata)}
    rec = assemble.assemble_record(row, fetched(props or {"SMILES": "C", "MolecularFormula": "CH4"}, synonyms=list(pubchem)), set())
    if slug:
        rec["slug"] = slug
    rec["also_called"] = names_ledger.judge(rec, names_ledger.load())["shown"]
    return rec
