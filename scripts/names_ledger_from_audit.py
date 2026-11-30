#!/usr/bin/env python3
"""Write sources/seeds/names_ledger.yaml from the 2026-11-30 "Also called" audit and Cowork's rulings (TRUST-8C section 1,
Garrett's word, 2026-11-30). One-off: kept for the record of how the first ledger was made. It refuses to overwrite.

Every name on every line the audit read (the snapshot the audit read, rebuilt the same way: scripts/also_called_audit.py
also_called) is "kept, 2026-11-30 audit", except the 247 the audit listed, which are dropped with its verdict and reason,
less the seven Cowork kept. A name on one of the hand lines (other_names.yaml) is "kept, by hand".

    ./.venv/bin/python3 scripts/names_ledger_from_audit.py ../trust-reports/also-called-audit-2026-11-30.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from also_called_audit import also_called

from moleculefinder_etl.transform import names_ledger as NL

AUDIT = "2026-11-30 audit"
#: Cowork's rulings: names of the substance, kept although the audit listed them.
KEEP = {("methyl-salicylate", "Oil of wintergreen"), ("coenzyme-q10", "Ubiquinone"), ("coenzyme-q10", "CoQ"),
        ("sucrose", "sugar"), ("estradiol-medication", "oestradiol"), ("isoamyl-acetate", "banana oil"),
        ("allyl-isothiocyanate", "oil of mustard"), ("carmine", "crimson lake")}
#: Replacements, each by a hand line in other_names.yaml (potassium nitrate's "saltpeter" is already its first name).
REPLACED = {("potassium-nitrate", "Salt peter"): "saltpeter, its correct spelling, is already the line's first name",
            ("isotretinoin", "cis-RA"): "replaced by 13-cis-retinoic acid",
            ("isotretinoin", "cis-retinoic acid"): "replaced by 13-cis-retinoic acid",
            ("guaiacol", "Methoxyphenol"): "replaced by 2-methoxyphenol"}
HAND = {"ethylene": "TRUST-8B finding 3", "glucosamine": "TRUST-8B finding 6", "kojic-acid": "TRUST-8B finding 8",
        "isoamyl-alcohol": "TRUST-8B finding 19"}
NEW_HAND = {"isotretinoin": ["13-cis-retinoic acid"], "guaiacol": ["2-methoxyphenol"]}


def main(audit_path: str) -> int:
    if NL.LEDGER.exists():
        print(f"{NL.LEDGER} exists: refusing to overwrite it")
        return 2
    audit = json.loads(Path(audit_path).read_text())
    drops = {(d["slug"], d["name"]): d for d in audit["drops"]}
    snap = ROOT / "data" / "snapshots" / "molecules"
    ledger: dict[str, dict] = {}
    n_names = 0
    for f in sorted(snap.glob("*.json")):
        m = json.loads(f.read_text())
        line = also_called(m)
        if not line:
            continue
        n_names += len(line)
        row: dict = {}
        for name in line:
            k = (m["slug"], name)
            if NL.key(name) in {NL.key(x) for x in row}:
                continue                    # "Mogroside  cento" and "Mogroside cento": one name, judged once
            if k in drops and k not in KEEP:
                d = drops[k]
                why = f"{d['verdict']} ({d['sureness']}): {d['why']}"
                if k in REPLACED:
                    why += f" {REPLACED[k][0].upper()}{REPLACED[k][1:]}."
                row[name] = {"dropped": AUDIT, "why": why,
                             "search": "no" if d["verdict"] in NL.SEARCH_DROP_VERDICTS else "keep"}
            elif m["slug"] in HAND:
                row[name] = f"kept, by hand ({HAND[m['slug']]})"
            elif k in KEEP:
                row[name] = f"kept, {AUDIT} (listed {drops[k]['sureness']}, kept on Cowork's ruling: a name of the substance)"
            else:
                row[name] = f"kept, {AUDIT}"
        for name in NEW_HAND.get(m["slug"], []):
            row[name] = "kept, by hand (TRUST-8C, Cowork's ruling: the correct form of a dropped name)"
        ledger[m["slug"]] = row
    seen = {(s, NL.key(n)) for s, row in ledger.items() for n in row}
    missing = [k for k in drops if (k[0], NL.key(k[1])) not in seen]
    if missing or len(drops) != 247 or n_names != audit["names"]:
        print(f"refusing: {len(missing)} audit names not on a line ({missing[:5]}), {len(drops)} drops, "
              f"{n_names} names (the audit read {audit['names']})")
        return 2
    head = (
        "# The names ledger (TRUST-8C, Garrett's word, 2026-11-30): a name appears on a molecule's \"Also called\" line\n"
        "# only after a read has kept it. transform/names_ledger.py reads it; its docstring is the rule.\n"
        "#\n"
        "#   <name>: kept, <by what>                           read and kept (\"kept, 2026-11-30 audit\", \"kept, by hand (...)\")\n"
        "#   <name>: {dropped: <by what>, why: ..., search: no|keep}\n"
        "#                                                     this molecule's do-not-use entry; \"search: no\" also takes\n"
        "#                                                     the name out of the record's search names\n"
        "#\n"
        "# A name with no entry is WAITING: not shown, counted by the weekly run, read by the weekly chemistry read, whose\n"
        "# verdicts come here only by a reviewed commit (trust-reports/names-ledger-proposed-<date>.yaml).\n"
        "# Made by scripts/names_ledger_from_audit.py from trust-reports/also-called-audit-2026-11-30.json.\n")
    NL.LEDGER.write_text(head + yaml.safe_dump(ledger, sort_keys=False, allow_unicode=True, width=200))
    c = NL.Ledger(yaml.safe_load(NL.LEDGER.read_text())).counts()
    print(f"wrote {NL.LEDGER.name}: {len(ledger)} molecules; {c}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
