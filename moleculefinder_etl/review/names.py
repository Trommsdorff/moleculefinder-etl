"""The names batch of the weekly chemistry read (TRUST-8C section 2, Garrett's word, 2026-11-30).

A name appears on a molecule's "Also called" line only after a read has kept it (transform/names_ledger.py). A name
that arrives later (a new molecule, a new Wikidata alias, a PubChem synonym) WAITS: it is not shown. Once a week the
chemistry read (review/chemistry.py) gives up to ``WEEKLY_CAP`` waiting names, in catalog order, to a second short
session in the same box, asked the 2026-11-30 audit's question (is this a name of THIS substance?). The rest are
carried to next week and counted.

Its verdicts never reach the ledger silently: they are written as a PROPOSED ledger change,
``<out>/names-ledger-proposed-<date>.yaml``, in the ledger's own format; Cowork checks it, and a session commits it to
``sources/seeds/names_ledger.yaml`` (a reviewed commit). The morning email says every day how many names wait for the
read and how many the read has judged that still wait for Cowork's check (``status``).
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

from ..transform import names_ledger as NL

WEEKLY_CAP = 150             # waiting names a week; the rest carry over, counted
BATCH = 60                   # molecules a batch file
SESSION_TURNS = 40
SESSION_LIMIT_S = 20 * 60
PROPOSAL = "names-ledger-proposed-{day}.yaml"
VERDICTS = ("different substance", "class", "mixture", "brand or product", "misspelling", "foreign-language form")

PROMPT = """You are checking the "Also called" line of a chemistry reference site, MoleculeFinder. You have only the
files in this folder. Read MANIFEST.md first, then each batch file it names, in order.

Each batch file lists molecules. For each one you get the page's title, the record's formula, PubChem CID, InChIKey,
IUPAC name, the names already on its line (kept: context only) and the NEW names waiting to go on it.

For EVERY waiting name, ask one question: is this a name of THIS substance?
- KEEP it if it names this substance: a synonym, a systematic or trade-style chemical name, an abbreviation chemists use
  for it, an older name, a brand name of a medicine whose active ingredient is this molecule, or a salt, hydrate or
  ion form name commonly used for the same substance.
- DROP it if it is one of: "different substance" (a different compound, isomer, epimer or salt that is not this record),
  "class" (a class or family of compounds), "mixture" (a mixture or material that contains it), "brand or product" (a
  retail product, cosmetic or food product that contains it, not a medicine brand of this molecule), "misspelling" (a
  misspelt or garbled form of a kept name), "foreign-language form" (the same name in another language, e.g. Spanish,
  German, Latin pharmacopoeia forms).
Judge chemistry from what you know and from the record shown; never guess. SURE means you would stake the site's name on
it; CHECK means it looks wrong but a person should look.

Write results ONLY by editing result.jsonl: replace its END-OF-RESULTS line with your new lines followed by
END-OF-RESULTS, after each batch file. One JSON object per line:
- each name to DROP: {"batch": "<file name>", "slug": "<slug>", "name": "<the name exactly as printed>",
  "verdict": "<one of the six words above>", "why": "<one plain sentence>", "sureness": "SURE" or "CHECK"}
- then one line closing the batch: {"batch": "<file name>", "done": true, "molecules": <how many molecules in the file>,
  "names_judged": <how many waiting names you judged in the file>}
Do not list names you keep. Do not write anything else, anywhere. When every batch file in MANIFEST.md is closed, stop.
"""


def pick(records: list[dict], cap: int = WEEKLY_CAP, ledger: NL.Ledger | None = None) -> tuple[list[dict], int]:
    """(this week's waiting names, how many carry over): the first ``cap`` in catalog order, never splitting a molecule
    across weeks unless one molecule alone has more than ``cap``."""
    wait = NL.waiting(records, ledger)
    chosen: list[dict] = []
    for slug in dict.fromkeys(w["slug"] for w in wait):
        mine = [w for w in wait if w["slug"] == slug]
        if chosen and len(chosen) + len(mine) > cap:
            break
        chosen += mine[:cap]
    return chosen, len(wait) - len(chosen)


def batch_md(name: str, rows: list[dict]) -> str:
    parts = [f"# {name}: {len(rows)} molecules\n"]
    for r in rows:
        parts.append(f"## {r['slug']}\n- title: {r['title']}\n- formula: {r.get('formula')}; PubChem CID {r.get('cid')}; "
                     f"InChIKey {r.get('inchikey')}\n- IUPAC name: {r.get('iupac') or 'none on record'}\n"
                     f"- already on its line (kept; context only): {'; '.join(r['kept']) or 'none'}\n"
                     f"- WAITING (judge each): " + " | ".join(r["waiting"]) + "\n")
    return "\n".join(parts)


def prepare(work: Path, chosen: list[dict], mols: dict[str, dict], result_name: str,
            end: str) -> tuple[list[tuple[str, int, int]], dict[str, str]]:
    """The session's folder: MANIFEST.md, the batch files and an empty result file. Returns the files as (file,
    molecules, names) and which file each molecule is in."""
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for slug in dict.fromkeys(w["slug"] for w in chosen):
        m = mols.get(slug) or {}
        rows.append({"slug": slug, "title": m.get("title"), "formula": m.get("molecular_formula"), "cid": m.get("cid"),
                     "inchikey": m.get("inchikey"), "iupac": (m.get("iupac_name") or "")[:200],
                     "kept": list(m.get("also_called") or []),
                     "waiting": [w["name"] for w in chosen if w["slug"] == slug]})
    files, where = [], {}
    for i in range(0, len(rows), BATCH):
        fn = f"names-{i // BATCH + 1:02d}.md"
        part = rows[i:i + BATCH]
        (work / fn).write_text(batch_md(fn, part))
        files.append((fn, len(part), sum(len(r["waiting"]) for r in part)))
        where.update({r["slug"]: fn for r in part})
    (work / "MANIFEST.md").write_text("# Batch files, in order\n\n" + "\n".join(f"- {f}" for f, _, _ in files) + "\n")
    (work / result_name).write_text(end + "\n")
    return files, where


def parse(text: str, end: str, chosen: list[dict], files: list[tuple[str, int, int]]) -> dict:
    """The session's lines: drops it may have (a waiting name, a known verdict), batches closed, and what it got wrong."""
    want = {(w["slug"], NL.key(w["name"])): w for w in chosen}
    drops, closes, bad = [], {}, []
    for ln in text.split(end)[0].splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except ValueError:
            bad.append(ln[:200])
            continue
        if d.get("done"):
            closes[d.get("batch")] = d
        elif (d.get("slug"), NL.key(d.get("name"))) in want and d.get("verdict") in VERDICTS and d.get("sureness") in ("SURE", "CHECK"):
            drops.append(d)
        else:
            bad.append(json.dumps(d, ensure_ascii=False)[:200])
    return {"drops": drops, "closes": closes, "bad": bad, "unclosed": [f for f, _, _ in files if f not in closes]}


def proposal(day: dt.date, chosen: list[dict], parsed: dict, rows_in: dict[str, str]) -> dict:
    """The proposed ledger change: every waiting name in a CLOSED batch, kept unless dropped. A name in a batch the
    session did not close is left out (it waits again next week)."""
    by = f"{day.isoformat()} chemistry read"
    closed = set(parsed["closes"])
    dropped = {(d["slug"], NL.key(d["name"])): d for d in parsed["drops"]}
    out: dict[str, dict] = {}
    for w in chosen:
        if rows_in.get(w["slug"]) not in closed:
            continue
        d = dropped.get((w["slug"], NL.key(w["name"])))
        if d:
            out.setdefault(w["slug"], {})[w["name"]] = {
                "dropped": by, "why": f"{d['verdict']} ({d['sureness']}): {' '.join(str(d.get('why') or '').split())}",
                "search": "no" if d["verdict"] in NL.SEARCH_DROP_VERDICTS else "keep"}
        else:
            out.setdefault(w["slug"], {})[w["name"]] = f"kept, {by}"
    return out


def write_proposal(out_dir: Path, day: dt.date, change: dict, carried: int) -> Path:
    p = out_dir / PROPOSAL.format(day=day.isoformat())
    n = sum(len(v) for v in change.values())
    head = (f"# Proposed names ledger change, the weekly chemistry read of {day.isoformat()} (review/names.py).\n"
            f"# {n} name(s) judged; {carried} still waiting, carried to next week. NOT APPLIED: Cowork checks each line,\n"
            "# then a session copies the accepted entries into moleculefinder-etl sources/seeds/names_ledger.yaml in a\n"
            "# reviewed commit. Until then these names stay off the site.\n")
    p.write_text(head + yaml.safe_dump(change, sort_keys=False, allow_unicode=True, width=200))
    return p


def status(out_dir: Path, records: list[dict], ledger: NL.Ledger | None = None) -> dict:
    """For the morning email: names waiting for the read, and names the read judged that still wait for Cowork's check
    (in proposals whose names have no ledger entry yet), with the newest proposal's file name."""
    ledger = ledger or NL.load()
    waiting = len(NL.waiting(records, ledger))
    pending, files = 0, []
    for f in sorted(out_dir.glob("names-ledger-proposed-*.yaml")):
        if not re.fullmatch(r"names-ledger-proposed-\d{4}-\d\d-\d\d\.yaml", f.name):
            continue
        try:
            data = yaml.safe_load(f.read_text()) or {}
        except (OSError, yaml.YAMLError):
            continue
        n = sum(1 for slug, names in data.items() for name in (names or {}) if ledger.status(slug, name) is None)
        if n:
            pending += n
            files.append(f.name)
    return {"waiting": waiting, "pending_check": pending, "files": files}


def line(st: dict) -> str:
    """The email's line for the names: always printed."""
    s = (f"{st['waiting']} waiting for the weekly chemistry read" if st["waiting"] else "none waiting for the read")
    if st["pending_check"]:
        s += f"; {st['pending_check']} judged by the read, waiting for Cowork's check ({', '.join(st['files'])})"
    else:
        s += "; none waiting for Cowork's check"
    return s
