"""Declared break points for long chemical names (trust 6B, 2026-11-28; seeds/name_breaks.yaml says why).

The export writes them to ``snapshots/name_breaks.json`` ({word: [break offsets]}); the web renders each as a soft
hyphen in a row's name (lib/name-breaks.ts) and the reader walk reads the same file to tell a declared break from a
word broken anywhere else.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

SEED = Path(__file__).resolve().parent.parent / "sources" / "seeds" / "name_breaks.yaml"
MIN_PART = 3


class NameBreakError(SystemExit):
    """A malformed line in name_breaks.yaml."""


def load(path: Path = SEED) -> dict[str, str]:
    if not path.exists():
        return {}
    return {str(k): str(v) for k, v in ((yaml.safe_load(path.read_text()) or {}).get("words") or {}).items()}


def problems(words: dict[str, str] | None = None) -> list[str]:
    words = load() if words is None else words
    out = []
    for w, br in sorted(words.items()):
        if w != w.lower() or not re.fullmatch(r"[a-z]+", w):
            out.append(f"{w}: the word must be lower case letters only")
        if br.replace("-", "") != w:
            out.append(f"{w}: {br!r} without its hyphens is not the word")
        if "-" not in br:
            out.append(f"{w}: no break point declared")
        if any(len(p) < MIN_PART for p in br.split("-")):
            out.append(f"{w}: every part must be at least {MIN_PART} letters ({br})")
    return out


def compiled(words: dict[str, str] | None = None) -> dict:
    """{word: [offsets]}: the letter offsets a break may fall before (sorted, deterministic)."""
    words = load() if words is None else words
    bad = problems(words)
    if bad:
        raise NameBreakError("name_breaks.yaml:\n  " + "\n  ".join(bad))
    out = {}
    for w in sorted(words):
        offs, n = [], 0
        for part in words[w].split("-")[:-1]:
            n += len(part)
            offs.append(n)
        out[w] = offs
    return {"about": ("Declared break points for long chemical names (moleculefinder-etl sources/seeds/"
                      "name_breaks.yaml): a row may break a name only before one of these letter offsets, shown "
                      "as a hyphen."), "words": out}
