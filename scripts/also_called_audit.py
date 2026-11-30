#!/usr/bin/env python3
"""The one-off "Also called" audit (TRUST-8B section B, Cowork's ruling, 2026-11-30). Read-only: it changes nothing.

Three of the first chemistry read's eight SURE findings were bad names on a molecule's "Also called" line (a class, a
different sugar, retail products), taken from Wikidata aliases or PubChem depositor synonyms. This gives EVERY
molecule's line, as the page prints it (web lib/molecule-page.ts alsoCalled), to the chemistry read's own boxed agent
(review/chemistry.py: the same box, the same proof before it, the same model) with the record's name, formula and
identifiers, and asks one question per name: is this a name of THIS substance (keep), or a name of a different
substance, a class or mixture, a brand or product, a misspelling or a foreign-language form of a kept name (drop)? It
returns only the names to drop, with the reason and its sureness, and a count of the names it judged per batch so a
batch it skipped is seen.

    ./.venv/bin/python3 scripts/also_called_audit.py            # prove the box, then the sessions
    ./.venv/bin/python3 scripts/also_called_audit.py --dry-run  # prepare the folder and stop

Report: ../trust-reports/also-called-audit-<date>.md and .json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moleculefinder_etl.review import chemistry as C  # noqa: E402

BATCH = 60                 # molecules a batch file
FILES_PER_SESSION = 4      # batch files a session reads (about 240 molecules)
SESSION_TURNS = 40
SESSION_LIMIT_S = 30 * 60
VERDICTS = ("different substance", "class", "mixture", "brand or product", "misspelling", "foreign-language form")

PROMPT = """You are auditing the "Also called" line of a chemistry reference site, MoleculeFinder. You have only the
files in this folder. Read MANIFEST.md first, then each batch file it names, in order.

Each batch file lists molecules. For each one you get the page's title, the record's formula, PubChem CID, InChIKey,
IUPAC name, and the record's other names for context, then the ALSO CALLED line exactly as the page prints it.

For EVERY name on every ALSO CALLED line, ask one question: is this a name of THIS substance?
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
  "names_judged": <how many names you judged in the file>}
Do not list names you keep. Do not write anything else, anywhere. When every batch file in MANIFEST.md is closed, stop.
"""


def also_called(m: dict) -> list[str]:
    """The line as the page prints it (web lib/molecule-page.ts alsoCalled)."""
    if m.get("other_names"):
        return list(m["other_names"])
    base = (m.get("wikidata_names") or []) or (m.get("display_synonyms") or [])
    out, seen = [], set()
    for n in ([m["title_synonym"]] if m.get("title_synonym") else []) + list(base):
        k = (n or "").lower()
        if not n or k in seen or k == (m.get("title") or "").lower():
            continue
        seen.add(k)
        out.append(n)
    return out


def entries(snap: Path) -> list[dict]:
    out = []
    for f in sorted((snap / "molecules").glob("*.json")):
        m = json.loads(f.read_text())
        line = also_called(m)
        if not line:
            continue
        out.append({"slug": m["slug"], "title": m["title"], "formula": m.get("molecular_formula"), "cid": m.get("cid"),
                    "inchikey": m.get("inchikey"), "iupac": (m.get("iupac_name") or "")[:200],
                    "other_names": [s for s in (m.get("synonyms") or [])[:12] if s not in line], "line": line})
    return out


def batch_md(name: str, rows: list[dict]) -> str:
    parts = [f"# {name}: {len(rows)} molecules\n"]
    for r in rows:
        parts.append(f"## {r['slug']}\n- title: {r['title']}\n- formula: {r['formula']}; PubChem CID {r['cid']}; "
                     f"InChIKey {r['inchikey']}\n- IUPAC name: {r['iupac'] or 'none on record'}\n"
                     f"- the record's other names (context only): {'; '.join(r['other_names']) or 'none'}\n"
                     f"- ALSO CALLED (judge each): " + " | ".join(r["line"]) + "\n")
    return "\n".join(parts)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, default=C.DEFAULT_OUT)
    p.add_argument("--snapshot", type=Path, default=C.SNAP)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    now = C._now()
    day = now.date().isoformat()
    stamp = now.strftime("%Y%m%d-%H%M%S")
    rows = entries(a.snapshot)
    batches = [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]
    sessions = [batches[i:i + FILES_PER_SESSION] for i in range(0, len(batches), FILES_PER_SESSION)]
    root = C.DEFAULT_STATE / "chemistry-work" / f"also-called-{day}"
    if root.exists():
        shutil.rmtree(root)
    works = []
    n = 0
    for si, sess in enumerate(sessions, 1):
        work = root / f"session-{si:02d}"
        work.mkdir(parents=True)
        names = []
        for b in sess:
            n += 1
            fn = f"batch-{n:02d}.md"
            (work / fn).write_text(batch_md(fn, b))
            names.append((fn, len(b), sum(len(r["line"]) for r in b)))
        (work / "MANIFEST.md").write_text("# Batch files, in order\n\n" + "\n".join(f"- {fn}" for fn, _, _ in names) + "\n")
        (work / C.RESULT).write_text(C.END + "\n")
        works.append((work, names))
    env = C.read_env(ROOT / ".env")
    problems = [f"{w.name}: {x}" for w, _ in works for x in C.audit_folder(w, list(env.values()))]
    clash = [str(c) for w, _ in works if (c := C.work_is_denied(w))]
    total_names = sum(len(r["line"]) for r in rows)
    print(f"{len(rows)} molecules with an Also called line, {total_names} names, {len(batches)} batches, "
          f"{len(sessions)} sessions; folder audit: {problems or 'clean'}; denied: {clash or 'none'}")
    if a.dry_run or problems or clash:
        return 0 if a.dry_run and not (problems or clash) else 2
    claude = C.find_claude()
    proof = C.prove_box(claude, root / "box-proof", env, C.DEFAULT_LOGS / f"also-called-proof-{stamp}.jsonl", C.MODEL)
    print("box proof:", "HOLDS" if proof["holds"] else "FAILED", f"({sum(proof['checks'].values())} of {len(proof['checks'])})")
    if not proof["holds"]:
        print(json.dumps(proof["checks"], indent=1))
        return 2
    drops, closes, sess_out = [], [], []
    for si, (work, names) in enumerate(works, 1):
        log = C.DEFAULT_LOGS / f"also-called-session-{si:02d}-{stamp}.jsonl"
        s = C.run_session(C.command(claude, PROMPT, C.MODEL, SESSION_TURNS), work, C.session_env(env), log, SESSION_LIMIT_S)
        state, words = C.session_state(s, SESSION_LIMIT_S)
        text = (work / C.RESULT).read_text()
        body = text.split(C.END)[0]
        bad = []
        for ln in body.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                d = json.loads(ln)
            except ValueError:
                bad.append(ln[:200])
                continue
            (closes if d.get("done") else drops).append(d)
        sess_out.append({"session": si, "state": state, "words": words, "turns": s.get("turns"), "seconds": s.get("seconds"),
                         "cost_usd": s.get("cost_usd"), "usage": s.get("usage"), "batches": [b for b, _, _ in names],
                         "expected": {b: {"molecules": m, "names": k} for b, m, k in names}, "unparsed": bad,
                         "tools_used": s.get("tools_used"), "denials": len(s.get("denials") or [])})
        print(f"session {si}: {words}; {s.get('turns')} turns, {s.get('seconds')} s, ${s.get('cost_usd')}")
    expected = {b: (m, k) for _, names in works for b, m, k in names}
    closed = {c["batch"]: c for c in closes}
    unfinished = [b for b in expected if b not in closed]
    valid = {r["slug"]: r for r in rows}
    checked = []
    for d in drops:
        r = valid.get(d.get("slug"))
        d["on_line"] = bool(r and d.get("name") in r["line"])
        d["verdict_ok"] = d.get("verdict") in VERDICTS and d.get("sureness") in ("SURE", "CHECK")
        checked.append(d)
    cost = sum(s["cost_usd"] or 0 for s in sess_out) + (proof.get("cost_usd") or 0)
    usage = {k: sum((s["usage"] or {}).get(k) or 0 for s in sess_out) for k in
             ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")}
    rep = {"date": day, "molecules": len(rows), "names": total_names, "batches": len(batches), "sessions": sess_out,
           "proof": {"holds": proof["holds"], "checks": proof["checks"], "cost_usd": proof.get("cost_usd")},
           "unfinished_batches": unfinished, "closes": closes, "drops": checked, "cost_usd": cost, "usage": usage,
           "etl_commit": C.shared.etl_commit()}
    (a.out / f"also-called-audit-{day}.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n")
    sure = [d for d in checked if d.get("sureness") == "SURE"]
    lines = [f"VERDICT: {len(checked)} names to drop ({len(sure)} SURE, {len(checked) - len(sure)} CHECK) of {total_names} "
             f"names on {len(rows)} molecules' Also called lines; batches not closed: {len(unfinished)}; "
             f"API-equivalent ${cost:.2f}.", "", f"# The Also called audit, {day}", "",
             "One-off, read-only (TRUST-8B section B). Nothing was changed from it: the list is for Cowork.", "",
             "| # | molecule | name | verdict | sureness | why |", "|---|---|---|---|---|---|"]
    for i, d in enumerate(sorted(checked, key=lambda x: (x.get("sureness") != "SURE", x.get("slug") or "")), 1):
        flag = "" if d["on_line"] and d["verdict_ok"] else " (not on the line as printed, or a bad verdict: the agent's error)"
        lines.append(f"| {i} | {d.get('slug')} | {d.get('name')} | {d.get('verdict')} | {d.get('sureness')} | "
                     f"{(d.get('why') or '').replace('|', '/')}{flag} |")
    lines += ["", "## Batches", ""] + [
        f"- {b}: expected {m} molecules, {k} names; closed: "
        + (f"{closed[b].get('molecules')} molecules, {closed[b].get('names_judged')} names" if b in closed else "NO")
        for b, (m, k) in expected.items()]
    lines += ["", "## Sessions", ""] + [
        f"- session {s['session']}: {s['words']}; {s['turns']} turns; {s['seconds']} s; ${s['cost_usd']}; tools "
        f"{s['tools_used']}; refused {s['denials']}; unparsed lines {len(s['unparsed'])}" for s in sess_out]
    lines += ["", f"Box proof before the sessions: {'HOLDS' if proof['holds'] else 'FAILED'} "
              f"({sum(proof['checks'].values())} of {len(proof['checks'])} checks); tokens {usage}."]
    (a.out / f"also-called-audit-{day}.md").write_text("\n".join(lines) + "\n")
    print(lines[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
