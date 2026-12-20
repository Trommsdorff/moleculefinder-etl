"""American spelling: THE word list (brief spelling-us-2026-12, lines 1, 2 and 3), kept in one place.

Moved here from tests/test_american_spelling.py by brief PASTED-1 line 8 (2026-12-20): "Share one word list with
tests/test_american_spelling.py; do not keep two." Two things read it:
  - tests/test_american_spelling.py, on every string of the hand-written seeds and curated files;
  - the copy check on the printed text of every page (moleculefinder_etl/review/spelling.py), which runs in the reader
    walk and in the publish gate.

It lives at the top of the package, not under review/, so the seed test imports the word list alone and never depends
on the review code (which pulls in the HTML reader, the snapshot and the source registry). Standard library only.

What is here: the line 1 forms (every inflected form of aluminium, colour, centre, licence, haem-, anaesth- ...), the
line 2 rule (-ise, -isation, -yse) with the words that are spelled that way in American English too, and the line 3
keep rules that are about the words themselves (a few proper names, the on-purpose sentences, text between quotation
marks). Which strings are read at all (seed files and keys, or which parts of a page) is each reader's own business.
"""
from __future__ import annotations

import re

# ── line 1: the word list, every inflected form ────────────────────────────────────────────────────────────────────
LINE_1 = re.compile(
    r"\b(?:aluminium\w*|caesium\w*|\w*sulph\w*|\w*colour\w*|\w*flavour\w*|\w*odour\w*|\w*vapour\w*|\w*behaviour\w*"
    r"|fibres?|\w*centres?|\w*litres?|\w*metres?|grey\w*|mould\w*|liquorice|jeweller\w*|petrol|tyres?|crisps"
    r"|programmes?|\w*tonnes?|licences?|defence\w*|haem\w*|\w*aemi(?:a|as|c)|oestr\w*|\w*anaesth\w*|paediatric\w*"
    r"|oedema\w*|diarrhoea\w*|\w*glycaemic\w*)\b",
    re.IGNORECASE,
)

# ── line 2: -ise, -isation, -yse ───────────────────────────────────────────────────────────────────────────────────
LINE_2 = re.compile(r"\b\w+(?:is(?:e|es|ed|ing|ation|ations)|ys(?:e|ed|ing))\b", re.IGNORECASE)
LINE_2_KEEP = {
    # the brief's own list (line 2)
    "exercise", "otherwise", "promise", "raise", "rise", "surprise", "advertise", "advise", "revise", "comprise",
    "bruise", "anise", "mayonnaise", "precise", "noise",
    # words that are spelled -ise in American English too, or are not -ise verbs at all
    "arise", "praise", "poise", "wise", "likewise", "clockwise", "premise", "expertise", "franchise", "merchandise",
    "enterprise", "concise", "demise", "paradise", "cruise", "disguise", "devise", "supervise", "improvise",
    "televise", "excise", "incise", "treatise", "despise", "compromise", "crises", "chemise", "imprecise", "turquoise",
    "porpoise", "tortoise", "valise", "reprise", "apprise", "chastise", "guise", "elise", "louise", "denise",
}

# ── line 3: names and proper names kept as they are ───────────────────────────────────────────────────────────────
KEEP_NAMES = {
    "oestroglandol", "fibrex", "haematococcus",
}

# A line said on purpose in the source's own spelling (line 6: "the on-purpose sentences turn round").
ON_PURPOSE = (
    "called paracetamol outside the US",
    "known outside the US as chlorphenamine",
    "known as pethidine outside the United States",
)

# Text between quotation marks is a source's own words (line 3: quoted label, regulator and register words).
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")


def kept_ise(word: str) -> bool:
    """A word of the line 2 keep list in any inflected form: rises, raised, surprising."""
    w = word.casefold()
    forms = {w}
    if w.endswith("ing"):
        forms.add(w[:-3] + "e")
    if w.endswith(("s", "d")):
        forms.add(w[:-1])
    return bool(forms & LINE_2_KEEP)


def _blank(text: str, start: int, end: int) -> str:
    return text[:start] + " " * (end - start) + text[end:]


def british_spans(text: str) -> list[tuple[int, int, str]]:
    """Every line 1 and line 2 form in ``text`` as (start, end, word), after the line 3 exceptions are taken out.
    The exceptions are blanked in place (the same length), so each position is the word's place in ``text`` itself
    and the copy check can quote the words around it (brief PASTED-1 line 8, 2026-12-20)."""
    for m in QUOTED.finditer(text):
        text = _blank(text, m.start(), m.end())
    for keep in ON_PURPOSE:
        at = text.find(keep)
        while at >= 0:
            text = _blank(text, at, at + len(keep))
            at = text.find(keep, at + len(keep))
    found = [(m.start(), m.end(), m.group(0)) for m in LINE_1.finditer(text)]
    found += [(m.start(), m.end(), m.group(0)) for m in LINE_2.finditer(text) if not kept_ise(m.group(0))]
    return [f for f in found if f[2].casefold() not in KEEP_NAMES]


def british(text: str) -> list[str]:
    """The line 1 and line 2 forms in a copy string, after the line 3 exceptions are taken out."""
    return [w for _, _, w in british_spans(text)]
