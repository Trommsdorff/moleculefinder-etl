"""The review page's "At the deploy (TRUST-10B)" section (brief ../TRUST-10B-DRAWINGS-DEPLOY-PROMPT.md, 2026-12-01).

Adds to `moleculefinder-web/docs/design/drawing-overlaps-review-2026-12.html` (written by drawing_overlaps_review.py)
the drawings Garrett's rulings changed, before (main's snapshot, live today) and after (this checkout's), plus
leptin's panel, the full-size link, and what is held. Run by hand from the ETL root, after the build:

    ./.venv/bin/python3 scripts/drawing_overlaps_review_10b.py [<a 375 px screenshot of a page with the link>]

The section sits between two markers and is replaced on each run, so the script can be run again.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("review_page", ROOT / "scripts" / "drawing_overlaps_review.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
e, render, img = R.e, R.render, R.img

START, END = "<!-- TRUST-10B: at the deploy -->", "<!-- /TRUST-10B -->"
METALS = {"bismuth-subsalicylate": "Bi, 1 dot", "stannous-fluoride": "Sn, 2 dots", "copper-ii-sulfate": "Cu2+, 1 dot",
          "sucralfate": "nine Al, 19 dots"}
TAUTOMERS = {"adenine": "7H (PubChem's) to 9H, the form in DNA and RNA",
             "guanosine-triphosphate": "its guanine N3-H (PubChem's) to N1-H, as guanine's page"}


def before(slug: str) -> dict:
    out = subprocess.run(["git", "show", f"main:data/snapshots/molecules/{slug}.json"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def now(slug: str) -> dict:
    return json.loads((R.SNAP / "molecules" / f"{slug}.json").read_text())


def main() -> None:
    phone = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    h: list[str] = [START, "<h2>At the deploy (TRUST-10B, Garrett's rulings of 2026-12-01)</h2>",
                    ("<p>Added after the review above, at the deploy. Before is main's snapshot (live today); after is "
                     "the drawing that ships.</p>")]
    w = h.append

    w("<h3>Ruling 1: every metal and metalloid atom without radical marks</h3><p>The rule now covers every metal and "
      "metalloid atom, bonded, bare or an ion. Four drawings the build had listed and left lose their dots; each is "
      "the shipped drawing less its dots, byte for byte. Nitric oxide keeps its dot (a real radical).</p>")
    for s, what in METALS.items():
        b, a = before(s), now(s)
        w(f"<div class='two'>{img(render(b['structure_svg'], f'10b-{s}-before', 600), b['title'] + ', before (' + what + ')')}"
          f"{img(render(a['structure_svg'], f'10b-{s}-after', 600), a['title'] + ', after')}</div>")

    w("<h3>Ruling 2: two more tautomers</h3><p>Each by the same tautomer entry and its check, with the same kind of "
      "notes line; neither keeps a 3D model (PubChem's conformer is of the other tautomer).</p>")
    for s, what in TAUTOMERS.items():
        b, a = before(s), now(s)
        line = a["structure_display"]["line"]
        w(f"<div class='two'>{img(render(b['structure_svg'], f'10b-{s}-before', 600), b['title'] + ', before')}"
          f"{img(render(a['structure_svg'], f'10b-{s}-after', 600), a['title'] + ', after: ' + what)}</div>"
          f"<p><b>Notes line:</b> {e(line)}</p>")
    w("<p>Every other nucleoside and nucleotide, re-checked: thymine and uracil 2,4-dioxo; adenosine, AMP, ADP, ATP, "
      "cAMP, SAM, NAD, FAD, coenzyme A and acetyl-CoA adenine 9-substituted, the amino form; citicoline's cytosine "
      "N1-substituted, amino-oxo; zidovudine's thymine N1-substituted, N3-H; disodium inosinate's hypoxanthine N1-H; "
      "aciclovir and valaciclovir guanine N1-H. Purine itself stays 7H (no sugar fixes its tautomer).</p>")

    b = before("leptin")
    w("<h3>Ruling 4: leptin has no drawing</h3><p>Leptin's record, PubChem CID 157010069 (\"Leptin (human) 146\", "
      "C87H138N22O28S2, 2,004.3 g/mol), is the hormone's last 18 amino acids, LQGSLQDMLWQLDLSPGC, written in the "
      "iminol form: a fragment, not the hormone. It now takes the no-drawing panel, as shellac does, and loses what "
      "PubChem computed from the fragment (formula, weight, identifiers, properties, 3D model, groups). The stored "
      "layout above does not ship. The leptin vs ghrelin pair already drew neither side (both are over 120 heavy "
      "atoms), so it does not change; its FAQ keeps its frozen weight question until 2026-12-08 "
      "(<code>LEPTIN_VS_FAQ_HELD</code>).</p>")
    line = now("leptin")["structure_none"]["line"]
    w(f"<div class='two'>{img(render(b['structure_svg'], '10b-leptin-before', 600), 'Leptin, live today (the fragment)')}"
      f"<figure><figcaption>Leptin, after</figcaption><p><b>No single structure.</b> Leptin is {e(line)}</p></figure></div>")
    w("<p>Every other protein and large peptide's record is the whole molecule. Insulin's is CID 118984375, \"Insulin "
      "Human\", C257H383N65O77S6, 5,807.6 g/mol: both chains with their three disulfides. Albumin, casein, collagen, "
      "fibrin, gelatin, gluten, hemoglobin and keratin have no PubChem record; they are modelled by hand with no "
      "drawing.</p>")

    w("<h3>Ruling 3: insulin stays as drawn</h3><p>Held for a hand layout until 2027-03-31: allow ruling "
      "<code>hand-layout-wanted</code> in <code>drawings_rulings.yaml</code> and hold <code>insulin-hand-layout</code> "
      "in <code>review/fix_holds.yaml</code>, so the overlap check does not raise it every day.</p>")

    w("<h3>Ruling 5: the full-size link</h3><p>Under any drawing of more than 120 heavy atoms (twelve today: calcitonin, "
      "cholecystokinin, ghrelin, glucagon, insulin, ivermectin, liraglutide, semaglutide, tannic acid, tesamorelin, "
      "tirzepatide, VIP), a plain link, \"Open the drawing full size\", to <code>/m/&lt;slug&gt;/structure.svg</code>: "
      "the same drawing on the panel's navy, titled \"&lt;name&gt; structure · MoleculeFinder\". Smaller molecules get "
      "no link. The deploy smoke's check 15 opens semaglutide's. The one-letter sequence for peptides is noted for "
      "later, not built.</p>")
    if phone and phone.exists():
        R.PICS.mkdir(parents=True, exist_ok=True)
        shutil.copy(phone, R.PICS / "10b-semaglutide-375.jpg")
        w(img(f"{R.NAME}/10b-semaglutide-375.jpg", "Semaglutide at 375 px, the link under the drawing"))
    w("<h3>The drawing guard at the deploy</h3><p>85 entries against main: the 75 above, plus 4 drawings and 2 part "
      "layers (ruling 1: the four drawings; bismuth subsalicylate's and sucralfate's parts) and 2 drawings and 2 part "
      "layers (ruling 2: adenine and GTP). Leptin's 3 entries change meaning: its drawing removed, its parts dropped, "
      "its pair's entry remade. Drawings lines on every later run: structure drawings 887 carried, 42 with no "
      "drawing; parts 714 carried; compare drawings 147; repeat units 11.</p>")
    w(END)

    page = R.OUT.read_text()
    if START in page:
        page = page[:page.index(START)] + page[page.index(END) + len(END):]
    section = "\n".join(h)
    for bad in ("—", "–"):
        assert bad not in section, "a dash on the review page"
    page = page.replace("</main>", section + "\n</main>", 1)
    R.OUT.write_text(page)
    print(f"wrote {R.OUT} ({R.OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
