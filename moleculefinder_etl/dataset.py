"""The MoleculeFinder dataset, for Zenodo and Kaggle (growth plan run D, the teacher kit).

`mfetl dataset` rebuilds `data/dataset/` from the committed snapshot: MoleculeFinder's
structured fields only, from public-domain and CC0 sources, released under CC0 1.0. Garrett
uploads it by hand; nothing here talks to Zenodo or Kaggle. The next tranche republishes by
running it again (the version is the snapshot's year and month unless `--version` says;
`--doi` records the new version's own DOI once Zenodo mints it).

What goes in, and why, is decided field by field (README "What is not in the dataset"):

* PubChem's own computed identity and properties (formula, weight, SMILES, InChI, XLogP and
  the other descriptors) are NCBI's computations, public domain. Wikidata's
  description, label and aliases are CC0, and so are Wikimedia page views. MoleculeFinder's
  curated lines, groups, hubs, product lists, worlds and relationships are released CC0 here
  by their owner.
* PubChem is not uniformly public domain: its annotations carry each depositor's terms. So an
  LD50 is included only when a US government source (HSDB, ChemIDplus, the EPA, the FDA, NIOSH,
  NTP...) reports that exact value, species and route in the PUG-View record main was built
  from (`ld50_sources` names them). The rest are withheld, with their count.
* Left out: the GHS hazard classification and the hazard hubs built from it (ECHA's reuse terms
  ask for acknowledgement; NITE, Safe Work Australia and EUR-Lex carry their own), licence
  records from the MHRA (OGL v3), the EMA (source acknowledged) and the national registers
  (AIFA, Latvia's SAM), CAS Registry Numbers (a registry of the American Chemical Society),
  PubChem's depositor synonyms, serving sizes (dosing), and prose that is not a structured field
  (comparisons, short answers). Drugs@FDA records are US government works and stay.

The build verifies the inputs are the ones main was built from (`inputs.verify`), so the LD50
trace reads the same PUG-View records the snapshot did, and it checks every table's row count
against the snapshot before it writes anything.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import DATA, RAW_CACHE, SNAPSHOTS
from .sources import cache as rawcache
from .sources import registry
from .transform.toxicity import QUALIFIERS as QUALIFIER_WORDS
from .transform.toxicity import parse_ld50

log = logging.getLogger("mfetl.dataset")

OUT = DATA / "dataset"
SITE = "https://moleculefinder.com"
TITLE = "MoleculeFinder: the molecules in everyday foods, drinks and products"
PUBLISHED = Path(__file__).resolve().parent / "sources" / "seeds" / "dataset_published.yaml"
_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_ZENODO_DOI = re.compile(r"^10\.5281/zenodo\.(\d+)$")
_RELEASE = re.compile(r"^20\d\d\.(0[1-9]|1[0-2])(\.\d+)?$")


class Unpublished(RuntimeError):
    """The published-record fields (sources/seeds/dataset_published.yaml) are missing or empty."""


def published(path: Path = PUBLISHED) -> dict[str, Any]:
    """Where the dataset is published: the concept DOI, the Zenodo record, the Kaggle id and each
    version's DOI. Raises `Unpublished` when any of them is empty or not a DOI, so `mfetl dataset`
    cannot write a package that does not carry them (Garrett, 2026-10-23)."""
    import yaml
    try:
        p = yaml.safe_load(path.read_text()) or {}
    except OSError as e:
        raise Unpublished(f"{path} is missing: {e}") from e
    problems = []
    if not _DOI.match(str(p.get("concept_doi") or "")):
        problems.append("concept_doi is empty or not a DOI")
    if not str(p.get("zenodo_record") or "").startswith("https://zenodo.org/records/"):
        problems.append("zenodo_record is empty")
    if not str(p.get("kaggle") or "").count("/") == 1:
        problems.append("kaggle is empty (owner/slug)")
    versions = p.get("versions") or {}
    if not versions:
        problems.append("versions is empty")
    problems += [f"versions.{v} is empty or not a DOI" for v, d in versions.items() if not _DOI.match(str(d or ""))]
    # The file lists versions oldest first; the last is the latest, and zenodo_record is its page.
    if versions and not problems:
        latest_record = _zenodo_record(str(list(versions.values())[-1]))
        if latest_record and p.get("zenodo_record") != latest_record:
            problems.append(f"zenodo_record is not the latest version's record ({latest_record})")
    # The Hugging Face dataset repo (owner/name) is optional: empty until Garrett creates it (the
    # links kit, 2026-10-29); once set, the README, CITATION.cff, zenodo.json and the card link it.
    hf = str(p.get("huggingface") or "").strip()
    if hf and (hf.count("/") != 1 or hf.startswith("/") or hf.endswith("/")):
        problems.append("huggingface is not owner/name")
    # The version the dataset should be at (2026-11-20): `mfetl zenodo --release` publishes it when it is newer
    # than Zenodo's latest. Optional; empty means the latest recorded version.
    release = str(p.get("release") or "").strip()
    if release and not _RELEASE.match(release):
        problems.append(f"release {release!r} is not a version (YYYY.MM or YYYY.MM.N)")
    if problems:
        raise Unpublished(f"{path.name}: " + "; ".join(problems))
    vs = {str(v): str(d) for v, d in versions.items()}
    return {"concept_doi": str(p["concept_doi"]), "zenodo_record": p["zenodo_record"],
            "kaggle": p["kaggle"], "versions": vs, "huggingface": hf,
            "release": release or list(vs)[-1]}


def _zenodo_record(doi: str) -> str | None:
    m = _ZENODO_DOI.match(doi)
    return f"https://zenodo.org/records/{m.group(1)}" if m else None


def record_version(version: str, doi: str, path: Path = PUBLISHED) -> bool:
    """Add a newly published version's own DOI to the published record (`mfetl dataset --version V
    --doi D`): appended as the latest version, and zenodo_record moves to its page. True when the
    file changed; False when it already says exactly this. Raises `Unpublished` for a DOI that is
    not a Zenodo DOI, one already used, or a version already recorded with another DOI."""
    m = _ZENODO_DOI.match(doi)
    if not m:
        raise Unpublished(f"--doi {doi!r} is not a Zenodo DOI (10.5281/zenodo.<number>)")
    p = published(path)
    if p["versions"].get(version) == doi:
        return False
    if version in p["versions"]:
        raise Unpublished(f"version {version} is already recorded with {p['versions'][version]}")
    if doi == p["concept_doi"] or doi in p["versions"].values():
        raise Unpublished(f"{doi} is already the concept DOI or another version's DOI")
    text = path.read_text()
    text = re.sub(r"^zenodo_record:\s*\S+", f"zenodo_record: {_zenodo_record(doi)}", text, count=1, flags=re.MULTILINE)
    path.write_text(text.rstrip("\n") + f'\n  "{version}": {doi}\n')
    published(path)  # the edited file must read back complete
    return True


LICENSE_ID = "CC0-1.0"

# PUG-View reference sources whose content is public domain (a US federal government work, 17
# U.S.C. 105). An LD50 is kept only when one of these reports it. Since 2026-10-23 the list is
# READ from the source registry (sources/registry.py: the public-domain and CC0 classes), the
# same registry the site's source-licence rule reads, so the two cannot drift. The dataset rule
# is stricter than the site's: a CC0 release cannot carry an attribution term it does not own,
# so attribution-class sources (ECHA, Safe Work Australia, EUR-Lex) stay out of it.
PUBLIC_DOMAIN_TOX_SOURCES = frozenset(
    name for s in registry.SOURCES.values() if s["licence_class"] in ("public_domain", "cc0")
    for name in s.get("pugview_names", ()))

# The licence classes a CC0 release can carry (SEO run 2, 2026-10-28; Garrett's ruling of
# 2026-10-28 that credit-required sweetness values stay out of the dataset, now in code): public
# domain, CC0, MoleculeFinder's own curation (released CC0 here) and computed outputs. A record
# field that names its own source (`<field>_source`, a registry key) is copied only when that
# source's class is one of these; the site shows the value with its attribution, the dataset
# leaves the cell blank. Fails closed: no source, or an unknown one, is not in a dataset class.
DATASET_CLASSES = frozenset({"public_domain", "cc0", "own", "computed"})
# column -> the record field naming the source of that value.
SOURCED_FIELDS = {"relative_sweetness": "relative_sweetness_source"}


def in_dataset_class(source_key: str | None) -> bool:
    return registry.licence_class(source_key) in DATASET_CLASSES


def withheld_fields(m: dict) -> list[str]:
    """The sourced fields of a record whose value the dataset leaves blank for its source's terms."""
    return [col for col, src in SOURCED_FIELDS.items()
            if m.get(col) is not None and not in_dataset_class(m.get(src))]

# Category kinds left out: `poison` hubs are built from the GHS classification.
EXCLUDED_CATEGORY_KINDS = frozenset({"poison"})
# Licence records kept: the FDA's (Drugs@FDA, a US government work).
FDA = "US Food and Drug Administration"


# ── the tables ──────────────────────────────────────────────────────────────
MOLECULE_COLUMNS: list[tuple[str, str, str, str]] = [
    # (column, type, description, provenance)
    ("slug", "string", "MoleculeFinder's identifier; the page is https://moleculefinder.com/m/<slug>.", "MoleculeFinder"),
    ("name", "string", "The name MoleculeFinder uses (its page title).", "MoleculeFinder, from PubChem and Wikidata"),
    ("pubchem_cid", "integer", "PubChem Compound ID. Blank for the 18 hand-modelled biopolymers and mixtures, which have no single PubChem compound.", "PubChem"),
    ("wikidata_qid", "string", "Wikidata item.", "Wikidata (CC0)"),
    ("wikipedia_title", "string", "English Wikipedia article title (the title only, no Wikipedia text).", "Wikidata sitelink (CC0)"),
    ("molecular_formula", "string", "Molecular formula (Hill order).", "PubChem (computed)"),
    ("molecular_weight", "number", "Molecular weight, g/mol.", "PubChem (computed)"),
    ("canonical_smiles", "string", "SMILES without stereochemistry (PubChem ConnectivitySMILES).", "PubChem (computed)"),
    ("isomeric_smiles", "string", "SMILES with stereochemistry.", "PubChem (computed)"),
    ("inchi", "string", "Standard InChI.", "PubChem (computed)"),
    ("inchikey", "string", "Standard InChIKey.", "PubChem (computed)"),
    ("xlogp", "number", "XLogP3 partition coefficient.", "PubChem (computed)"),
    ("tpsa", "number", "Topological polar surface area, square angstroms.", "PubChem (computed)"),
    ("h_bond_donors", "integer", "Hydrogen bond donor count.", "PubChem (computed)"),
    ("h_bond_acceptors", "integer", "Hydrogen bond acceptor count.", "PubChem (computed)"),
    ("rotatable_bonds", "integer", "Rotatable bond count.", "PubChem (computed)"),
    ("complexity", "number", "Bertz/Hendrickson complexity.", "PubChem (computed)"),
    ("formal_charge", "integer", "Formal charge.", "PubChem (computed)"),
    ("wikidata_description", "string", "Wikidata's short English description.", "Wikidata (CC0)"),
    ("other_names", "string", "Up to four other names, the Wikidata label then aliases, separated by ' | '.", "Wikidata (CC0), filtered by MoleculeFinder"),
    ("brand_names", "string", "Curated brand names, separated by ' | '.", "MoleculeFinder curated"),
    ("description", "string", "MoleculeFinder's one-line description of the molecule (the page's own).", "MoleculeFinder curated (CC0 in this dataset)"),
    ("why_it_matters", "string", "MoleculeFinder's curated line on why the molecule matters in everyday life.", "MoleculeFinder curated (CC0 in this dataset)"),
    ("group", "string", "MoleculeFinder's everyday group (food-flavor, sweetener, prescription-medicine...).", "MoleculeFinder curated"),
    ("family", "string", "Chemical or drug family (alkaloid, ssri, terpenoid...).", "MoleculeFinder curated"),
    ("is_otc", "boolean", "Sold over the counter in the US (MoleculeFinder's allowlist).", "MoleculeFinder curated"),
    ("dual_use", "boolean", "Also has a common use outside medicine or food.", "MoleculeFinder curated"),
    ("macromolecule", "boolean", "A biopolymer or mixture with no single structure drawing.", "MoleculeFinder"),
    ("ld50_mg_per_kg", "number", "The molecule page's one LD50 (oral rat, then oral mouse, then any oral, then any route), mg/kg. An animal study measurement, not a dose for a person. Blank when no US government source reports it (see ld50_sources).", "US government sources via PubChem"),
    ("ld50_qualifier", "string", "Usually blank: then ld50_mg_per_kg is the LD50 itself. 'more than' means the source gives only a lower limit: 'more than' with 10000 says the LD50 is above 10,000 mg/kg, not at it. 'less than' (an upper limit) and 'about' (an approximate figure) read the same way.", "US government sources via PubChem"),
    ("ld50_species", "string", "Species of that LD50.", "US government sources via PubChem"),
    ("ld50_route", "string", "Route of that LD50 (oral, dermal, inhalation, iv, other).", "US government sources via PubChem"),
    ("ld50_sources", "string", "The US government sources reporting that LD50, separated by ' | '.", "PubChem PUG-View references"),
    ("half_life_hours", "number", "Elimination half-life in people, hours (8 molecules).", "MoleculeFinder curated"),
    ("relative_sweetness", "number", "Sweetness relative to sucrose = 1, from a public-domain source named on the molecule's page (the FDA, HSDB, MeSH). Blank where the site's value comes from a source that asks for attribution.", "FDA, HSDB, MeSH via MoleculeFinder's sweetness seed"),
    ("scoville_shu", "number", "Pungency of the pure compound, Scoville heat units.", "MoleculeFinder curated"),
    ("odor_threshold_ng_m3", "number", "Odor detection threshold, ng per cubic metre of air.", "MoleculeFinder curated"),
    ("pageviews_monthly", "integer", "English Wikipedia page views per month, the demand signal MoleculeFinder ranks by.", "Wikimedia Pageviews (CC0)"),
    ("catalog_batch", "string", "The tranche that added the molecule (blank: the original everyday core).", "MoleculeFinder"),
    ("url", "string", "The molecule's MoleculeFinder page.", "MoleculeFinder"),
]

TABLES: dict[str, list[tuple[str, str, str, str]]] = {
    "molecules": MOLECULE_COLUMNS,
    "products": [
        ("slug", "string", "MoleculeFinder's identifier; the page is https://moleculefinder.com/whats-in/<slug>.", "MoleculeFinder"),
        ("name", "string", "Product, food or drink name, used only to name it.", "DailyMed label, Wikidata or MoleculeFinder"),
        ("kind", "string", "food, drink, medicine, cosmetic, household, chemistry (a class such as PFAS) or moment (an everyday world).", "MoleculeFinder"),
        ("source_type", "string", "Where the ingredient list comes from: dailymed, wikidata, world, curated or class.", "MoleculeFinder"),
        ("source_id", "string", "The DailyMed set id, Wikidata QID, world slug, curated hub or class slug.", "DailyMed / Wikidata / MoleculeFinder"),
        ("source_url", "string", "The label or item the list was read from.", "DailyMed / Wikidata / MoleculeFinder"),
        ("also_from", "string", "Further sources a food or drink combines, as type:id, separated by ' | '.", "MoleculeFinder"),
        ("labeler", "string", "The label's labeler (DailyMed products).", "DailyMed (US public domain)"),
        ("document_type", "string", "The label's document type (DailyMed products).", "DailyMed (US public domain)"),
        ("label_effective", "string", "The label version's effective date, YYYYMMDD (DailyMed products).", "DailyMed (US public domain)"),
        ("ingredients_listed", "integer", "Ingredients the source lists.", "DailyMed / Wikidata / MoleculeFinder"),
        ("molecules_in_dataset", "integer", "Of those, the molecules in this dataset (rows in product_molecules.csv).", "MoleculeFinder"),
        ("url", "string", "The product's MoleculeFinder page.", "MoleculeFinder"),
    ],
    "product_molecules": [
        ("product_slug", "string", "products.slug", "MoleculeFinder"),
        ("molecule_slug", "string", "molecules.slug", "MoleculeFinder"),
        ("role", "string", "active, inactive (label ingredients), part (Wikidata), curated, world or class.", "DailyMed / Wikidata / MoleculeFinder"),
        ("listed_as", "string", "The ingredient's name on the label, where it differs in form (sertraline hydrochloride).", "DailyMed (US public domain)"),
        ("purpose", "string", "The label's own purpose line for an active ingredient.", "DailyMed (US public domain)"),
        ("matched_by", "string", "How the ingredient was matched to the molecule: unii, moiety, parent, skeleton or alias (labels); qid, curated, world or class otherwise. Never by name.", "MoleculeFinder"),
    ],
    "categories": [
        ("slug", "string", "MoleculeFinder's identifier; the hub is https://moleculefinder.com/in/<slug>.", "MoleculeFinder"),
        ("name", "string", "Category name.", "MoleculeFinder"),
        ("kind", "string", "bucket, family, food, product, use, type, functional_group (RDKit SMARTS), element or size.", "MoleculeFinder (curated, or computed from PubChem and RDKit)"),
        ("molecules", "integer", "Members (rows in molecule_categories.csv).", "MoleculeFinder"),
    ],
    "molecule_categories": [
        ("molecule_slug", "string", "molecules.slug", "MoleculeFinder"),
        ("category_slug", "string", "categories.slug", "MoleculeFinder"),
        ("note", "string", "The curated note, where there is one (caffeine in coffee: ~95 mg per 8 oz cup).", "MoleculeFinder curated"),
    ],
    "relationships": [
        ("from_slug", "string", "molecules.slug", "MoleculeFinder curated"),
        ("relation", "string", "becomes (a metabolite or product) or affects (acts on).", "MoleculeFinder curated"),
        ("to_slug", "string", "molecules.slug", "MoleculeFinder curated"),
        ("note", "string", "What the relation is (major metabolite, receptor antagonist).", "MoleculeFinder curated"),
        ("confidence", "string", "from_source or inferred, as the site labels it.", "MoleculeFinder curated"),
    ],
    "similarity": [
        ("molecule_slug", "string", "molecules.slug", "MoleculeFinder"),
        ("neighbor_slug", "string", "molecules.slug of a structural neighbour.", "MoleculeFinder"),
        ("tanimoto", "number", "Tanimoto similarity of Morgan fingerprints (radius 2, 2048 bits).", "Computed with RDKit from PubChem SMILES"),
    ],
    "worlds": [
        ("slug", "string", "MoleculeFinder's identifier; the page is https://moleculefinder.com/roam/<slug>.", "MoleculeFinder"),
        ("title", "string", "The everyday world (Morning coffee, After the rain...).", "MoleculeFinder curated"),
        ("blurb", "string", "One line about it.", "MoleculeFinder curated (CC0 in this dataset)"),
    ],
    "world_molecules": [
        ("world_slug", "string", "worlds.slug", "MoleculeFinder curated"),
        ("molecule_slug", "string", "molecules.slug", "MoleculeFinder curated"),
    ],
    "licences": [
        ("molecule_slug", "string", "molecules.slug", "MoleculeFinder"),
        ("regulator", "string", "US Food and Drug Administration.", "Drugs@FDA (US public domain)"),
        ("application", "string", "The application (NDA, ANDA or BLA number).", "Drugs@FDA (US public domain)"),
        ("product", "string", "A product marketed under it.", "Drugs@FDA (US public domain)"),
        ("authorised", "string", "Original approval date, YYYY-MM-DD.", "Drugs@FDA (US public domain)"),
        ("holder", "string", "The application holder.", "Drugs@FDA (US public domain)"),
        ("combination_only", "boolean", "Marketed only in combination with another active ingredient.", "Drugs@FDA (US public domain)"),
        ("source_url", "string", "The application's Drugs@FDA page.", "Drugs@FDA (US public domain)"),
    ],
}


@dataclass
class Build:
    tables: dict[str, list[dict[str, Any]]]
    version: str
    refreshed: str
    snapshot_sha: str
    inputs: str | None
    withheld: dict[str, Any] = field(default_factory=dict)
    # Where the dataset is published (`published()`); read at write time when left empty.
    published: dict[str, Any] = field(default_factory=dict)


# ── reading ─────────────────────────────────────────────────────────────────
def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_snapshot(root: Path = SNAPSHOTS) -> dict[str, Any]:
    files = sorted((root / "molecules").glob("*.json"))
    h = hashlib.sha256()
    for name in ["meta.json", "products.json", "worlds.json"]:
        p = root / name
        if p.exists():
            h.update(name.encode() + b"\0" + p.read_bytes())
    for f in files:
        h.update(f.name.encode() + b"\0" + f.read_bytes())
    meta = _read(root / "meta.json") if (root / "meta.json").exists() else {}
    return {
        "molecules": [_read(f) for f in files],
        "products": (_read(root / "products.json") if (root / "products.json").exists() else {}).get("products", []),
        "worlds": (_read(root / "worlds.json") if (root / "worlds.json").exists() else {}).get("worlds", []),
        "refreshed": meta.get("refreshed"),
        "sha": h.hexdigest(),
    }


def pug_view_toxicity(cid: int | None, cache_root: Path = RAW_CACHE) -> dict | None:
    """The PUG-View Toxicity record main was built from, or None."""
    if not cid or cid < 0:
        return None
    p = cache_root / "pubchem" / f"{cid}-Toxicity.json"
    if not p.exists():
        return None
    return rawcache.unwrap(_read(p)).value


def ld50_sources(record: dict | None, value: float, species: str | None, route: str | None,
                 qualifier: str | None = None) -> list[str]:
    """Every PUG-View reference source whose own text yields this exact LD50 row.

    Each Information item names its reference; the item is parsed with the same parser the
    snapshot used (`toxicity.parse_ld50`), so a source counts only when its string says this value,
    species and route, and the same qualifier ("> 10,000" is not "10,000", toxicity.py)."""
    if not record:
        return []
    rec = record.get("Record", record)
    names = {r.get("ReferenceNumber"): r.get("SourceName") for r in rec.get("Reference", []) or []}
    found: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for info in node.get("Information", []) or []:
                for row in parse_ld50({"Information": [info]}, gate=False):
                    if (abs(row["value_num"] - value) < 1e-9 and row.get("species") == species
                            and row.get("route") == route and row.get("qualifier") == qualifier):
                        src = names.get(info.get("ReferenceNumber"))
                        if src:
                            found.add(src)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(rec.get("Section", []))
    return sorted(found)


# ── building ────────────────────────────────────────────────────────────────
def _join(items: list[str] | None) -> str | None:
    items = [str(x) for x in (items or []) if x not in (None, "")]
    return " | ".join(items) if items else None


def _kept_wikidata_names(m: dict) -> list[str]:
    """The record's Wikidata names that its "Also called" line shows (the names ledger, TRUST-8C); a snapshot from
    before the ledger (no ``also_called``) keeps them all."""
    if "also_called" not in m:
        return list(m.get("wikidata_names") or [])
    shown = {" ".join(str(n).split()).casefold() for n in m.get("also_called") or []}
    return [n for n in m.get("wikidata_names") or [] if " ".join(str(n).split()).casefold() in shown]


def _prop(m: dict, key: str) -> Any:
    for p in m.get("properties") or []:
        if p.get("key") == key:
            return p.get("value_num") if p.get("value_num") is not None else p.get("value_text")
    return None


def molecule_row(m: dict, tox_sources: list[str]) -> dict[str, Any]:
    d = m.get("descriptors") or {}
    has_ld50 = m.get("ld50_mg_per_kg") is not None and bool(tox_sources)
    cid = m.get("cid")
    return {
        "slug": m["slug"],
        "name": m["title"],
        "pubchem_cid": cid if isinstance(cid, int) and cid > 0 and m.get("pubchem_compound") is not False else None,
        "wikidata_qid": m.get("wikidata_qid"),
        "wikipedia_title": m.get("wikipedia_title"),
        "molecular_formula": m.get("molecular_formula"),
        "molecular_weight": m.get("molecular_weight"),
        "canonical_smiles": m.get("canonical_smiles"),
        "isomeric_smiles": m.get("isomeric_smiles"),
        "inchi": m.get("inchi"),
        "inchikey": m.get("inchikey"),
        "xlogp": d.get("xlogp"),
        "tpsa": d.get("tpsa"),
        "h_bond_donors": d.get("h_bond_donors"),
        "h_bond_acceptors": d.get("h_bond_acceptors"),
        "rotatable_bonds": d.get("rotatable_bonds"),
        "complexity": d.get("complexity"),
        "formal_charge": d.get("formal_charge"),
        "wikidata_description": m.get("summary") if m.get("summary_source") == "wikidata" else None,
        # The names ledger (TRUST-8C): only the Wikidata names a read has kept (the ones on the page's line).
        "other_names": _join(_kept_wikidata_names(m)),
        "brand_names": _join(m.get("brands")),
        "description": m.get("description"),
        "why_it_matters": (m.get("why_it_matters") or {}).get("text"),
        "group": m.get("scope_bucket"),
        "family": m.get("scope_family") or m.get("family"),
        "is_otc": bool(m.get("is_otc")),
        "dual_use": bool(m.get("dual_use")),
        "macromolecule": bool(m.get("macromolecule")),
        "ld50_mg_per_kg": m.get("ld50_mg_per_kg") if has_ld50 else None,
        "ld50_qualifier": QUALIFIER_WORDS.get(m.get("ld50_qualifier") or "") if has_ld50 else None,
        "ld50_species": m.get("ld50_species") if has_ld50 else None,
        "ld50_route": m.get("ld50_route") if has_ld50 else None,
        "ld50_sources": _join(tox_sources) if has_ld50 else None,
        "half_life_hours": m.get("half_life_hours"),
        # Only from a source in a dataset class (DATASET_CLASSES); the eight CC BY and EFSA values
        # the site shows with their credit are left blank here.
        "relative_sweetness": None if "relative_sweetness" in withheld_fields(m) else m.get("relative_sweetness"),
        "scoville_shu": m.get("scoville_shu"),
        "odor_threshold_ng_m3": m.get("odor_threshold"),
        "pageviews_monthly": m.get("pageviews_monthly"),
        "catalog_batch": m.get("batch"),
        "url": f"{SITE}/m/{m['slug']}",
    }


def _source_id(src: dict) -> tuple[str | None, str | None]:
    t = src.get("type")
    sid = {"dailymed": "setid", "wikidata": "qid", "world": "slug", "curated": "hub", "class": "slug"}.get(t)
    ident = src.get(sid) if sid else None
    if ident is None:
        ident = src.get("slug") or src.get("hub") or src.get("qid") or src.get("setid")
    url = src.get("url")
    if not url and t == "wikidata" and ident:
        url = f"https://www.wikidata.org/wiki/{ident}"
    if not url and t == "world" and ident:
        url = f"{SITE}/roam/{ident}"
    if not url and t == "curated" and ident:
        url = f"{SITE}/in/{ident}"
    return ident, url


def _matched_by(src_type: str, entry: dict) -> str:
    if entry.get("match"):
        return entry["match"]
    return {"wikidata": "qid", "world": "world", "curated": "curated", "class": "class"}.get(src_type, src_type)


def build(snapshot: dict[str, Any], *, version: str, inputs: str | None,
          tox: Any = pug_view_toxicity) -> Build:
    mols = snapshot["molecules"]
    slugs = {m["slug"] for m in mols}
    withheld_ld50: list[str] = []
    rows = []
    for m in mols:
        srcs: list[str] = []
        if m.get("ld50_mg_per_kg") is not None:
            every = ld50_sources(tox(m.get("cid")), m["ld50_mg_per_kg"], m.get("ld50_species"), m.get("ld50_route"),
                                 m.get("ld50_qualifier"))
            srcs = [s for s in every if s in PUBLIC_DOMAIN_TOX_SOURCES]
            if not srcs:
                withheld_ld50.append(m["slug"])
        rows.append(molecule_row(m, srcs))

    products, pm = [], []
    for p in snapshot["products"]:
        src = p.get("source") or {}
        sid, url = _source_id(src)
        also = [f"{a.get('type')}:{_source_id(a)[0]}" for a in p.get("also") or []]
        entries = [e for e in p.get("molecules") or [] if e.get("slug") in slugs]
        products.append({
            "slug": p["slug"], "name": p["name"], "kind": p["kind"], "source_type": src.get("type"),
            "source_id": sid, "source_url": url, "also_from": _join(also),
            "labeler": src.get("labeler"), "document_type": src.get("doc_type"),
            "label_effective": src.get("effective"), "ingredients_listed": p.get("listed"),
            "molecules_in_dataset": len(entries), "url": f"{SITE}/whats-in/{p['slug']}",
        })
        for e in entries:
            pm.append({
                "product_slug": p["slug"], "molecule_slug": e["slug"], "role": e.get("role"),
                "listed_as": e.get("listed_as"), "purpose": e.get("purpose"),
                "matched_by": _matched_by(src.get("type") or "", e),
            })

    cats: dict[str, dict[str, Any]] = {}
    mc: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    excluded_hubs: set[str] = set()
    for m in mols:
        for c in m.get("categories") or []:
            if c.get("kind") in EXCLUDED_CATEGORY_KINDS:
                excluded_hubs.add(c["slug"])
                continue
            key = (m["slug"], c["slug"])
            if key in seen:
                continue
            seen.add(key)
            cats.setdefault(c["slug"], {"slug": c["slug"], "name": c["name"], "kind": c["kind"], "molecules": 0})
            cats[c["slug"]]["molecules"] += 1
            mc.append({"molecule_slug": m["slug"], "category_slug": c["slug"], "note": c.get("note")})

    rel, sim, wm = [], [], []
    for m in mols:
        trails = m.get("trails") or {}
        for relation in ("becomes", "affects"):
            for t in trails.get(relation) or []:
                if t.get("kind") == "molecule" and t.get("to") in slugs:
                    rel.append({"from_slug": m["slug"], "relation": relation, "to_slug": t["to"],
                                "note": t.get("note"), "confidence": t.get("confidence")})
        for t in trails.get("found_in") or []:
            if t.get("kind") == "world":
                wm.append({"world_slug": t["to"], "molecule_slug": m["slug"]})
        for e in m.get("edges") or []:
            if e.get("neighbor_slug") in slugs:
                sim.append({"molecule_slug": m["slug"], "neighbor_slug": e["neighbor_slug"], "tanimoto": e.get("tanimoto")})
    worlds = [{"slug": w["slug"], "title": w["title"], "blurb": w.get("blurb")} for w in snapshot["worlds"]]

    lic, withheld_lic = [], []
    for m in mols:
        a = m.get("approval")
        if not isinstance(a, dict):
            continue
        if a.get("regulator") == FDA and str(a.get("source", "")).startswith("https://www.accessdata.fda.gov/"):
            lic.append({"molecule_slug": m["slug"], "regulator": a["regulator"], "application": a.get("application"),
                        "product": a.get("product"), "authorised": a.get("authorised"), "holder": a.get("holder"),
                        "combination_only": bool(a.get("combination")), "source_url": a.get("source")})
        else:
            withheld_lic.append({"molecule_slug": m["slug"], "regulator": a.get("regulator"), "register": a.get("register")})

    ghs_count = sum(1 for m in mols if m.get("ghs"))
    tables = {
        "molecules": rows, "products": products, "product_molecules": pm,
        "categories": sorted(cats.values(), key=lambda c: c["slug"]), "molecule_categories": mc,
        "relationships": rel, "similarity": sim, "worlds": worlds, "world_molecules": wm, "licences": lic,
    }
    withheld = {
        "ld50": withheld_ld50,
        "ghs_molecules": ghs_count,
        "ghs_hubs": sorted(excluded_hubs),
        "licences": withheld_lic,
        "cas_numbers": sum(1 for m in mols if m.get("cas")),
        # Sourced fields whose source is outside the dataset's classes (SEO run 2): by molecule.
        "sweetness": [m["slug"] for m in mols if "relative_sweetness" in withheld_fields(m)],
    }
    return Build(tables, version, snapshot.get("refreshed") or "", snapshot["sha"], inputs, withheld)


def check_counts(b: Build, snapshot: dict[str, Any]) -> list[str]:
    """Each table's rows against the snapshot it came from. Empty when they agree."""
    mols, products = snapshot["molecules"], snapshot["products"]
    slugs = {m["slug"] for m in mols}
    want = {
        "molecules": len(mols),
        "products": len(products),
        "product_molecules": sum(len([e for e in p.get("molecules") or [] if e.get("slug") in slugs]) for p in products),
        "worlds": len(snapshot["worlds"]),
        "licences": sum(1 for m in mols if isinstance(m.get("approval"), dict)) - len(b.withheld["licences"]),
    }
    problems = [f"{t}: {len(b.tables[t])} rows, the snapshot has {n}" for t, n in want.items() if len(b.tables[t]) != n]
    for p in products:
        if len(p.get("molecules") or []) != sum(1 for r in b.tables["product_molecules"] if r["product_slug"] == p["slug"]):
            problems.append(f"product {p['slug']}: molecule count differs")
    for w in snapshot["worlds"]:
        if w.get("count") is not None and w["count"] != sum(1 for r in b.tables["world_molecules"] if r["world_slug"] == w["slug"]):
            problems.append(f"world {w['slug']}: {w['count']} molecules on the site")
    for t, cols in TABLES.items():
        names = [c[0] for c in cols]
        for r in b.tables[t]:
            if list(r) != names:
                problems.append(f"{t}: columns {list(r)}")
                break
    return problems


# ── writing ─────────────────────────────────────────────────────────────────
def _cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return repr(v)
    return str(v)


def csv_text(rows: list[dict[str, Any]], columns: list[str]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(columns)
    for r in rows:
        w.writerow([_cell(r[c]) for c in columns])
    return buf.getvalue()


# The Hugging Face dataset card (links kit, 2026-10-29): written beside the package, outside its
# manifest, because on the Hub it is the repo's README.md and it is not a file of the Zenodo or
# Kaggle record. Garrett uploads it himself; nothing here talks to the Hub.
CARD = "huggingface/README.md"


def withheld_counts(w: dict[str, Any]) -> dict[str, int]:
    """The manifest's `withheld` block: one count per kind. A build holds the lists (the slugs
    withheld); a card rewritten from a manifest holds the counts already."""
    n = lambda v: len(v) if isinstance(v, (list, tuple, dict)) else int(v or 0)
    return {"ld50": n(w.get("ld50", [])), "ghs_molecules": n(w.get("ghs_molecules", 0)),
            "ghs_hubs": n(w.get("ghs_hubs", [])), "licences": n(w.get("licences", [])),
            "cas_numbers": n(w.get("cas_numbers", 0)), "sweetness": n(w.get("sweetness", []))}


def write(b: Build, out: Path = OUT) -> dict[str, Any]:
    """Write the package into ``out`` (replacing what is there) and return the manifest."""
    tmp = out.with_name(out.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    files: dict[str, str] = {}
    for name, cols in TABLES.items():
        files[f"{name}.csv"] = csv_text(b.tables[name], [c[0] for c in cols])
    files["moleculefinder.json"] = json.dumps({
        "title": TITLE, "version": b.version, "license": LICENSE_ID, "snapshot": b.refreshed,
        "homepage": SITE, "tables": b.tables,
    }, ensure_ascii=False, indent=1, sort_keys=False) + "\n"
    counts = {name: len(b.tables[name]) for name in TABLES}
    from . import dataset_docs  # the README, LICENSE and metadata texts
    if not b.published:
        b.published = published()
    files.update(dataset_docs.render(b, counts))
    manifest = {
        "title": TITLE, "version": b.version, "license": LICENSE_ID, "snapshot_refreshed": b.refreshed,
        "snapshot_sha256": b.snapshot_sha, "inputs_fingerprint": b.inputs, "rows": counts,
        "withheld": withheld_counts(b.withheld),
        "files": {},
    }
    for name, text in sorted(files.items()):
        data = text.encode("utf-8")
        (tmp / name).write_bytes(data)
        manifest["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    (tmp / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    card = tmp / CARD
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text(dataset_docs.huggingface_card(b, counts), encoding="utf-8")
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    return manifest


def write_card(out: Path = OUT) -> Path:
    """`mfetl dataset --card`: rewrite only the Hugging Face card for the package in ``out``, from
    its MANIFEST.json and the published record. The card can then follow a new Hugging Face id or
    a wording change without rebuilding the data, which needs the pinned inputs and would move a
    package that is already published. Returns the card's path."""
    from . import dataset_docs
    manifest_path = out / "MANIFEST.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"{manifest_path} is missing; run `mfetl dataset` first")
    m = _read(manifest_path)
    b = Build(tables={}, version=m["version"], refreshed=m["snapshot_refreshed"],
              snapshot_sha=m["snapshot_sha256"], inputs=m.get("inputs_fingerprint"),
              withheld=dict(m["withheld"]), published=published())
    path = out / CARD
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dataset_docs.huggingface_card(b, dict(m["rows"])), encoding="utf-8")
    return path


def run(version: str | None = None, out: Path = OUT, doi: str | None = None, card: bool = False) -> int:
    """`mfetl dataset`: verify the pinned inputs, build, check the counts, write. Exit code.

    `doi` is a new version's own DOI, which Zenodo mints at upload (or reserves before it): given
    with an explicit `version`, it is recorded in the published record once the build checks out,
    so the package names it as this version's DOI (`mfetl zenodo` passes the DOI it reserved).
    `card` writes only the Hugging Face card for the package already in ``out`` (`write_card`)."""
    from . import inputs
    if card:
        if version or doi:
            log.error("dataset: --card rewrites the card for the package as built; it takes no --version or --doi; refused")
            return 1
        try:
            path = write_card(out)
        except (FileNotFoundError, Unpublished) as e:
            log.error("dataset: %s; refused, nothing written", e)
            return 1
        log.info("dataset: wrote %s", path)
        return 0
    if doi and not version:
        log.error("dataset: --doi needs --version (the version that DOI was minted for); refused, nothing written")
        return 1
    try:
        pub = published()
        if doi and not _ZENODO_DOI.match(doi):
            raise Unpublished(f"--doi {doi!r} is not a Zenodo DOI (10.5281/zenodo.<number>)")
    except Unpublished as e:
        log.error("dataset: %s; refused, nothing written", e)
        return 1
    fp = inputs.verify()
    snap = load_snapshot()
    v = version or (snap["refreshed"] or "")[:7].replace("-", ".")
    b = build(snap, version=v, inputs=fp)
    b.published = pub
    problems = check_counts(b, snap)
    if problems:
        for p in problems:
            log.error("dataset: %s", p)
        log.error("dataset: refused, nothing written")
        return 1
    if doi:
        try:
            if record_version(v, doi):
                log.info("dataset: recorded version %s, %s, in %s", v, doi, PUBLISHED.name)
            b.published = published()
        except Unpublished as e:
            log.error("dataset: %s; refused, nothing written", e)
            return 1
    elif v not in b.published["versions"]:
        log.info("dataset: version %s has no DOI yet; after Zenodo mints it, rebuild with "
                 "`mfetl dataset --version %s --doi <its DOI>`", v, v)
    manifest = write(b, out)
    log.info("dataset %s from snapshot %s (inputs %s): %s", v, snap["refreshed"], fp[:16],
             ", ".join(f"{k} {n}" for k, n in manifest["rows"].items()))
    log.info("dataset: withheld %s", manifest["withheld"])
    return 0
