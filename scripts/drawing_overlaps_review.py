"""Write the TRUST-10 review page (moleculefinder-web/docs/design/drawing-overlaps-review-2026-12.html) and its pictures
beside it (docs/design/drawing-overlaps-review-2026-12/*.jpg).

    ./.venv/bin/python3 scripts/drawing_overlaps_review.py <shots-dir> <facts.json>

<shots-dir> holds PNG screenshots of local production builds (keys blanked; Playwright driving headless Brave): the
full page as before-<slug>-<w>.png (a build of main) and after-<slug>-<w>.png (this branch), w = 1440 or 390, and the
drawing's stage at 390 px as <tag>-<slug>-stage-390.png. <facts.json> holds the session's check results (tips, the
guard's list, the Drawings lines, the check list). Everything else is computed here from the committed snapshot, the
seed and `git show main:` (the drawings before). Drawings are rendered to JPEG with macOS Quick Look (qlmanage).
Brief: ../TRUST-10-OVERLAPPING-DRAWINGS-PROMPT.md.
"""
from __future__ import annotations

import html
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from PIL import Image
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[1]
from moleculefinder_etl.review import drawings as D
from moleculefinder_etl.transform import drawings, structures

SNAP = ROOT / "data" / "snapshots"
SEEDS = ROOT / "moleculefinder_etl" / "sources" / "seeds"
WEB = ROOT.parent / "moleculefinder-web"
NAME = "drawing-overlaps-review-2026-12"
OUT = WEB / "docs" / "design" / f"{NAME}.html"
PICS = WEB / "docs" / "design" / NAME
PEPTIDES = ["semaglutide", "tirzepatide", "glucagon", "vasoactive-intestinal-peptide", "cholecystokinin", "ghrelin",
            "tesamorelin", "leptin"]
BASES = ["cytosine", "guanine"]
ELEMENTS = ["barium", "gold", "copper", "indium", "rhodium", "aluminium", "carbon", "sodium", "magnesium", "tin"]
CENTRES = ["chlorophyll-a", "magnesium-glycinate"]
STAGE_390 = min(358 / 400, 221 / 300)      # the molecule page's drawing stage at 390 px: 358 x 221 CSS px
NAVY = "<rect width='100%' height='100%' fill='#0e2233'/>"

# Cowork's brief asked for each nucleobase and nucleoside: which tautomer is drawn and whether it is the biological one.
NUCLEO = [
    ("cytosine", "N3-H amino-oxo (PubChem's one-line structure)", "no: DNA's is N1-H", "fixed: drawn as 4-aminopyrimidin-2(1H)-one"),
    ("guanine", "3H,7H amino-oxo", "no: DNA's is 1H,9H (N1-H pairs with cytosine, N9 carries the sugar)", "fixed: drawn as 2-amino-1,9-dihydro-6H-purin-6-one"),
    ("thymine", "2,4-dioxo, N1-H and N3-H", "yes", "unchanged"),
    ("uracil", "2,4-dioxo, N1-H and N3-H", "yes", "unchanged"),
    ("adenine", "7H-amino", "no: DNA's base is attached at N9 (9H)", "listed, not changed (the brief fixes only guanine, thymine and uracil)"),
    ("guanosine triphosphate", "its guanine with the ring hydrogen on N3", "no: N1-H", "listed, not changed"),
    ("adenosine, AMP, ADP, ATP, cAMP, SAM, NAD, FAD", "adenine attached at N9, amino", "yes", "unchanged"),
    ("zidovudine", "thymine, 2,4-dioxo, attached at N1", "yes", "unchanged"),
    ("disodium inosinate", "hypoxanthine, 6-oxo with N1-H, attached at N9", "yes", "unchanged"),
]


def e(s) -> str:
    return html.escape(str(s), quote=True)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def layouts_script():
    spec = importlib.util.spec_from_file_location("peptide_layouts", ROOT / "scripts" / "peptide_layouts.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def render(svg: str | None, name: str, width: int) -> str | None:
    """The 400 x 300 drawing on the panel's navy as a JPEG ``width`` px wide (Quick Look renders the SVG)."""
    if not svg:
        return None
    PICS.mkdir(parents=True, exist_ok=True)
    svg = svg.replace("<!-- END OF HEADER -->", "<!-- END OF HEADER -->\n" + NAVY, 1)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / f"{name}.svg"
        src.write_text(svg)
        subprocess.run(["qlmanage", "-t", "-s", str(width), "-o", td, str(src)], capture_output=True, check=True)
        im = Image.open(Path(td) / f"{name}.svg.png").convert("RGB")
        im = im.crop((0, 0, width, round(width * 0.75)))
        im.save(PICS / f"{name}.jpg", "JPEG", quality=86, optimize=True, progressive=True)
    return f"{NAME}/{name}.jpg"


def layer(svg: str, lay: str, name: str) -> str:
    return render(drawings.compose(svg, lay), name, 600)


def shot(shots: Path, name: str, top: int | None = None, width: int = 720) -> str | None:
    p = shots / f"{name}.png"
    if not p.exists():
        return None
    PICS.mkdir(parents=True, exist_ok=True)
    im = Image.open(p).convert("RGB")
    suffix = ""
    if top:
        im, suffix = im.crop((0, 0, im.width, min(round(top * im.width / (1440 if im.width > 1000 else 390)),
                                                      im.height))), "-top"
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(PICS / f"{name}{suffix}.jpg", "JPEG", quality=66 if not suffix and "stage" not in name else 78,
            optimize=True, progressive=True)
    return f"{NAME}/{name}{suffix}.jpg"


def fig(shots: Path, name: str, cap: str, top: int) -> str:
    width = 720 if "-1440" in name else 390           # a phone page at its own CSS width (captured at 2x)
    full, src = shot(shots, name, width=width), shot(shots, name, top, width=width)
    if not src:
        return f'<figure><figcaption>{e(cap)}</figcaption><p class="muted">(missing: {e(name)})</p></figure>'
    return (f'<figure><figcaption>{e(cap)} <a href="{e(full)}">(full page)</a></figcaption><a href="{e(full)}">'
            f'<img loading="lazy" alt="{e(cap)}" src="{e(src)}"></a></figure>')


def img(src: str | None, cap: str, cls: str = "") -> str:
    if not src:
        return f'<figure><figcaption>{e(cap)}</figcaption><p class="muted">(no drawing)</p></figure>'
    return (f'<figure class="{cls}"><figcaption>{e(cap)}</figcaption><a href="{e(src)}"><img loading="lazy" '
            f'alt="{e(cap)}" src="{e(src)}"></a></figure>')


def numbers(svg: str, smiles: str, accepted=None) -> dict:
    k = D.overlap_numbers(svg, Chem.MolFromSmiles(smiles), accepted)
    k["labels"] = D.label_collisions(svg)
    return k


def num_cells(k: dict) -> str:
    if not k.get("method"):
        return (f"<td colspan='5'>positions not provable from the SVG; RDKit's close-contact boxes "
                f"{k['contact_flags']}</td>")
    return (f"<td><b>{k['instances']}</b></td><td>{len(k['pairs'])} / {len(k['near'])} / {len(k['crossings'])}</td>"
            f"<td>{k['atom_atom']:.2f} / {k['atom_bond']:.2f}</td><td>{k['contact_flags']}</td>"
            f"<td>{k['bond_px']:.1f} px</td>")


def stereo_count(iso: str) -> tuple[int, int]:
    m = Chem.MolFromSmiles(iso)
    centres = Chem.FindMolChiralCenters(m, includeUnassigned=False, useLegacyImplementation=False)
    db = sum(1 for b in m.GetBonds() if b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ))
    return len(centres), db


def main() -> None:
    shots, facts = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    P = layouts_script()
    slugs = PEPTIDES + BASES + ELEMENTS + CENTRES + ["insulin"]
    now = {s: json.loads((SNAP / "molecules" / f"{s}.json").read_text()) for s in slugs}
    was = {s: json.loads(git("show", f"main:data/snapshots/molecules/{s}.json")) for s in slugs}
    seed = yaml.safe_load((SEEDS / "structure_display.yaml").read_text())
    title = {s: now[s]["title"] for s in slugs}

    h: list[str] = []
    w = h.append
    w("""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Drawings that overlap, radical dots, tautomers: review</title><style>
:root { --bg:#0e2233; --panel:#132c40; --ink:#e6f0f7; --muted:#9db3c4; --accent:#7fc4e8; --amber:#e9a23b; --line:#24445c; }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif; }
main { max-width:1480px; margin:0 auto; padding:24px 16px 80px; }
h1 { font:700 30px/1.2 ui-monospace,Menlo,monospace; margin:8px 0 4px; }
h2 { margin:44px 0 10px; padding-top:14px; border-top:1px solid var(--line); font-size:22px; }
h3 { margin:26px 0 6px; font-size:18px; } code { font:13px ui-monospace,Menlo,monospace; color:var(--muted); word-break:break-all; }
.box { background:var(--panel); border:1px solid var(--line); border-left:4px solid var(--amber); border-radius:6px; padding:14px 18px; margin:14px 0; }
.box h3 { margin-top:6px; } .rec { color:var(--accent); font-weight:600; }
table { border-collapse:collapse; width:100%; font-size:14px; margin:8px 0; } td,th { border-bottom:1px solid var(--line); padding:6px 8px; text-align:left; vertical-align:top; }
th { color:var(--muted); font-weight:600; }
.two { display:grid; grid-template-columns:1fr 1fr; gap:14px; align-items:start; margin:10px 0; }
.five { display:grid; grid-template-columns:repeat(5, 1fr); gap:10px; margin:8px 0; }
figure { margin:0; } figcaption { font-size:13px; color:var(--muted); margin-bottom:4px; }
img { width:100%; height:auto; border:1px solid var(--line); border-radius:4px; display:block; }
.wide { overflow-x:auto; margin:10px 0; } .wide .pair { display:flex; gap:16px; width:max-content; }
.wide figure { width:1400px; } .wide img { width:1400px; }
.stage img { width:358px; } .muted { color:var(--muted); } ul { padding-left:20px; } li { margin:4px 0; } .scroll { overflow-x:auto; }
pre { white-space:pre-wrap; font:13px/1.5 ui-monospace,Menlo,monospace; background:var(--panel); border:1px solid var(--line); border-radius:6px; padding:10px 12px; }
@media (max-width:800px) { .two { grid-template-columns:1fr; } .five { grid-template-columns:1fr 1fr; } }
</style></head><body><main>""")
    w(f"<p><code>moleculefinder-web/docs/design/{NAME}.html</code> · built 2026-12-01 on <code>drawing-overlaps-2026-12"
      f"</code> in both repos (ETL <code>{e(facts['etl_tip'])}</code>, web <code>{e(facts['web_tip'])}</code>) · "
      f"<b>built, not merged, not pushed, not deployed</b>.</p>")
    w("<h1>Drawings that overlap, radical dots, and cytosine's tautomer</h1>")
    w("<p>Brief <code>TRUST-10-OVERLAPPING-DRAWINGS-PROMPT.md</code> (Cowork, 2026-12-01). Three things change: eight "
      "large peptides are drawn from stored layouts so nothing sits on top of anything else; 47 element pages and the "
      "magnesium of chlorophyll a and magnesium glycinate lose RDKit's radical dots; cytosine and guanine are drawn as "
      "the tautomer found in DNA. Every title, description and H1 is unchanged (frozen text identical on all 1,749 "
      "pages). The drawing review learned two checks that find the first two problems by themselves.</p>")

    # ── decisions ──
    w("<h2>Needs you</h2>")
    w('<div class="box"><h3>1. The eight peptide drawings</h3><p>Each is below, before and after side by side at '
      '1,400 px each (scroll sideways), with its overlap numbers, its part layers and its page at 1440 and 390.</p>'
      '<p class="rec">Recommended: approve, then a deploy brief.</p></div>')
    w('<div class="box"><h3>2. Insulin is left as it is</h3><p>Two chains joined by three disulfides. Three layouts '
      'were tried (below, "Left unfixed"); none draws it with no bond crossing another, so the brief\'s rule leaves '
      'the live drawing alone. It stays a finding of the review\'s new check 11 every day until it is ruled on.</p>'
      '<p class="rec">Recommended: a hand layout in its own brief (the A chain above the B chain, each disulfide '
      'drawn upright, a cobalamins-style layout test), or a ruling that accepts its crowding for now.</p></div>')
    w('<div class="box"><h3>3. At 390 px no peptide\'s atom letters can be read</h3><p>RDKit keeps its labels at its '
      'smallest font however long the bonds, so on a phone every letter is about 3 CSS px high (the shape, the '
      'rings and the side chains do read). A proposal, not built: under the drawing on a phone, for a structure of '
      'more than about 120 heavy atoms, a plain link "Open the drawing full size" to the same static SVG at its own '
      'address (for example <code>/m/semaglutide/structure.svg</code>), which a phone opens full screen and lets the '
      'reader pinch to zoom; and for a peptide, its sequence in one-letter code under the drawing (from a curated '
      'seed, read from the record\'s residues). The site stays static; no script redraws anything.</p>'
      '<p class="rec">Recommended: the full-size link first (one component, every large molecule); the sequence line '
      'after, in its own brief.</p></div>')
    w('<div class="box"><h3>4. Cytosine and guanine lose their 3D model</h3><p>PubChem files every tautomer under one '
      'CID, and its 3D conformer is the record\'s tautomer, not the one now drawn, so the pages drop the 3D control '
      '(as the salt drawn as its ions did). The alternative is to keep the model with a line saying it shows '
      'PubChem\'s tautomer.</p><p class="rec">Recommended: as built (no 3D on these two).</p></div>')
    w('<div class="box"><h3>5. Listed, not changed (each needs a ruling)</h3><ul>'
      '<li><b>Adenine</b> is drawn as 7H-adenine (PubChem\'s record); in DNA the base is attached at N9.</li>'
      '<li><b>Guanosine triphosphate</b>: its guanine is drawn with the ring hydrogen on N3, not N1.</li>'
      '<li><b>Leptin</b> (CID 157010069, an 18-residue fragment) is written by PubChem entirely as the iminol tautomer '
      '(C(O)=N at every peptide bond), not the amide a chemist draws; its new layout keeps the record\'s structure.</li>'
      '<li>Radical dots outside the rule, kept: bismuth subsalicylate\'s Bi (1), stannous fluoride\'s Sn (2), '
      'copper(II) sulfate\'s Cu2+ (1), sucralfate\'s nine Al. Nitric oxide\'s N keeps its dot: a real radical.</li>'
      '<li>62 drawings overlap themselves below check 11\'s line (a note each day, never a finding): the morphinans\' '
      'bridged rings, dextromethorphan 21, buprenorphine 12, rifampicin 10, artemisinin 10, huperzine A\'s two '
      'coinciding atoms.</li></ul></div>')

    # ── check 11 ──
    o_main = {s: numbers(was[s]["structure_svg"], structures.drawn_smiles(was[s])) for s in PEPTIDES + ["insulin"]}
    o_now = {s: numbers(now[s]["structure_svg"], structures.drawn_smiles(now[s])) for s in PEPTIDES + ["insulin"]}
    w("<h2>Check 11: a drawing that overlaps itself</h2>")
    w("<p>Measured on the shipped SVG: the atom positions are read from it (<code>svg_geometry.read_positions</code>, "
      "each reading proven by a redraw), then per instance, in bond lengths: two atoms not bonded closer than "
      f"<b>{D.OVERLAP_ATOM_ATOM}</b>; an atom closer than <b>{D.OVERLAP_ATOM_BOND}</b> to a bond it is not on; any "
      "two bonds that cross (less the cobalamins' one, accepted by a ruling in <code>drawings_rulings.yaml</code> "
      f"<code>crossings</code>). <b>{D.OVERLAP_FINDING} or more</b> is a finding; where no reading is proven, "
      f"<b>{D.CONTACT_FINDING} or more</b> of RDKit's close-contact boxes.</p>")
    w("<p><b>How the line was chosen</b>, on main's 888 drawings (835 whose positions the SVG gives; 49 more, the dotted "
      "elements and two Mg centres, read once their dots are gone; 4 never: aldosterone, chitosan, insulin, sodium "
      "iodide):</p><div class='scroll'><table><tr><th>Overlaps in one drawing</th><th>Drawings</th><th>Which</th></tr>"
      "<tr><td>0</td><td>765</td><td>ordinary small molecules</td></tr>"
      "<tr><td>1 to 9</td><td>58</td><td>a steroid's close methyls (0.33 to 0.45), camphor, eucalyptol, the morphinans</td></tr>"
      "<tr><td>10 to 21</td><td>4</td><td>dextromethorphan 21, buprenorphine 12, artemisinin 10, rifampicin 10</td></tr>"
      "<tr><td>22 to 70</td><td>0</td><td><b>the gap: the line is 30</b></td></tr>"
      "<tr><td>71 to 667</td><td>8</td><td>tirzepatide 71, leptin 107, semaglutide 235, tesamorelin 276, ghrelin 312, "
      "cholecystokinin 319, VIP 465, glucagon 667</td></tr></table></div>"
      "<p>RDKit's close-contact boxes split the same way: 7 to 51 on those eight and insulin (19), at most 2 anywhere "
      "else (ivermectin 2, huperzine A 1, liraglutide 1). <b>Found on main: 9</b> (the seven named, leptin, insulin). "
      "<b>On the branch: 1</b> (insulin, left).</p>")
    w("<div class='scroll'><table><tr><th>Drawing</th><th></th><th>Overlaps</th><th>pairs / near a bond / crossings"
      "</th><th>closest atoms / atom to bond (bond lengths)</th><th>close-contact boxes</th><th>bond on the 400 px "
      "drawing</th></tr>")
    for s in sorted(PEPTIDES + ["insulin"], key=lambda x: -(o_main[x]["instances"] or 0)):
        w(f"<tr><td rowspan='2'><b>{e(title[s])}</b></td><td>before</td>{num_cells(o_main[s])}</tr>"
          f"<tr><td>after</td>{num_cells(o_now[s])}</tr>")
    w("</table></div>")

    # ── how laid out ──
    w("<h2>How the eight were laid out</h2><p><code>scripts/peptide_layouts.py</code>, run once by hand, one rule for "
      "all eight (<code>docs/DRAWING-RECIPES.md</code> section 18): the backbone (each residue's N, CA, C) drawn as a "
      "serpentine guide, rows of residues alternating direction; CoordGen lays the whole molecule out around that guide "
      "as a soft template; every row length and turn is tried, and the two engines with no guide; a layout is kept only "
      "with no crossing, no long bond, closest atoms at least 0.65 and atom to bond 0.50; of those, the fewest labels "
      "touching, then the largest drawing; mirrored, if need be, so the N-terminus is on the left. The coordinates are "
      "stored in <code>structure_display.yaml</code> <code>layouts</code> with the record's own SMILES, so every machine "
      "draws them byte for byte; the build checks each one is the record's own molecule and crosses no bond.</p>")
    w("<div class='scroll'><table><tr><th>Drawing</th><th>Layout</th><th>Stereo, read back from the wedges</th>"
      "<th>Labels touching</th><th>Part layers (atoms lit, before = after)</th><th>390 px</th></tr>")
    px = {}
    for s in PEPTIDES:
        ent = seed["layouts"][s]
        how = ent["from"].split(": ", 1)[1].split(", the one of")[0]
        mir = "; mirrored" if "mirrored" in ent["from"] else ""
        c, db = stereo_count(now[s]["isomeric_smiles"])
        probs = P.stereo_problems(ent["smiles"], now[s]["isomeric_smiles"])
        st = f"{c} centres{f' and {db} double bonds' if db else ''}: " + ("every one agrees" if not probs else "; ".join(probs))
        ll, lb = o_now[s]["labels"]
        parts = ", ".join(f"{p['label']} {len(p['atoms'])}" for p in now[s]["structure_parts"]["parts"])
        b390 = o_now[s]["bond_px"] * STAGE_390
        px[s] = b390
        w(f"<tr><td><b>{e(title[s])}</b></td><td>{e(how)}{e(mir)}</td><td>{e(st)}</td><td>{ll} on a label, {lb} on a "
          f"bond</td><td>{e(parts)}</td><td>bond {b390:.1f} px, letters about 3 px</td></tr>")
    w("</table></div><p class='muted'>Before, the same eight had 4 to 23 labels on a label and 20 to 109 on a bond. "
      "The part layers were remade from the new drawings and light the same atoms, matched atom for atom through the "
      "structure (the layout's SMILES numbers them differently).</p>")

    # ── each peptide ──
    for s in PEPTIDES:
        d = now[s]["structure_display"]
        w(f"<h2>{e(title[s])}</h2>")
        w(f"<p><b>The new line under the drawing</b> (Sources and notes): &ldquo;{e(d['line'])}&rdquo;</p>")
        b = render(was[s]["structure_svg"], f"{s}-before", 1400)
        a = render(now[s]["structure_svg"], f"{s}-after", 1400)
        w(f"<div class='wide'><div class='pair'>{img(b, 'Before (live today), 1,400 px')}"
          f"{img(a, 'After, 1,400 px')}</div></div>")
        w(f"<p><b>At 390 px</b>: the drawing's stage is 358 x 221 CSS px; the bonds are {px[s]:.1f} px and the letters "
          "about 3 px. The chain's path, the rings and the side chains read; the letters need a pinch to zoom (the "
          "drawing is vector, so they sharpen). The stage before and after, at its real size:</p>")
        w(f"<div class='two stage'>{img(shot(shots, f'before-{s}-stage-390', width=716), 'Before, 390 px')}"
          f"{img(shot(shots, f'after-{s}-stage-390', width=716), 'After, 390 px')}</div>")
        w("<h3>Part layers, before and after</h3>")
        for pa, pb in zip(was[s]["structure_parts"]["parts"], now[s]["structure_parts"]["parts"], strict=True):
            w(f"<div class='two'>{img(layer(was[s]['structure_svg'], pa['layer'], f'part-{s}-{pa['id']}-before'), f'{pa['label']} ({len(pa['atoms'])} atoms), before')}"
              f"{img(layer(now[s]['structure_svg'], pb['layer'], f'part-{s}-{pb['id']}-after'), f'{pb['label']} ({len(pb['atoms'])} atoms), after')}</div>")
        for width, top in ((1440, 1300), (390, 1500)):
            w(f"<div class='two'>{fig(shots, f'before-{s}-{width}', f'{title[s]} at {width}, before', top)}"
              f"{fig(shots, f'after-{s}-{width}', f'{title[s]} at {width}, after', top)}</div>")

    # ── nucleobases ──
    w("<h2>Cytosine and guanine, drawn as the tautomer found in DNA</h2>")
    w("<p>A new, fifth kind of display entry, <code>structure_display.yaml</code> <code>tautomers</code>. Its build "
      "check stops the build unless the drawing has the record's formula, charge and pieces, the same heavy-atom "
      "skeleton and stereo, is not the record's own structure, and differs only by the stated number of hydrogens "
      "(on N, O or S) with the double bonds moved to suit. Cytosine: 1 hydrogen (N3 to N1). Guanine: 2 (N3 to N1, N7 "
      "to N9). Their ring-system part layers were remade (the same 6 and 9 atoms). No pair drawing has either.</p>")
    for s in BASES:
        d = now[s]["structure_display"]
        w(f"<h3>{e(title[s])}</h3><p>&ldquo;{e(d['line'])}&rdquo;</p>")
        w(f"<div class='wide'><div class='pair'>{img(render(was[s]['structure_svg'], f'{s}-before', 1400), 'Before: ' + structures.drawn_smiles(was[s]))}"
          f"{img(render(now[s]['structure_svg'], f'{s}-after', 1400), 'After: ' + d['smiles'])}</div></div>")
        for width, top in ((1440, 1300), (390, 1500)):
            w(f"<div class='two'>{fig(shots, f'before-{s}-{width}', f'{title[s]} at {width}, before', top)}"
              f"{fig(shots, f'after-{s}-{width}', f'{title[s]} at {width}, after', top)}</div>")
    w("<h3>The other nucleobases, nucleosides and nucleotides</h3><div class='scroll'><table><tr><th>Record</th><th>Drawn as</th>"
      "<th>The biological form?</th><th>What this branch did</th></tr>" + "".join(
          f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td></tr>" for a, b, c, d in NUCLEO)
      + "</table></div>")

    # ── elements ──
    w("<h2>Elements and metal centres without radical dots</h2>")
    w("<p>Recipe 2026-12-01.1 (<code>docs/DRAWING-RECIPES.md</code> section 19): <b>a bare element atom, and a metal "
      "centre in a display structure, is drawn as its symbol with no radical marks.</b> Of the 70 element pages, 47 "
      "showed dots; they and the Mg of chlorophyll a and magnesium glycinate are the shipped drawing less its dot "
      "paths, byte for byte, nothing else moved. The review's check 12 now finds any such dot (empty today). Ten "
      "elements and the two Mg centres, before and after:</p><div class='five'>")
    for s in ELEMENTS:
        w(img(render(was[s]["structure_svg"], f"{s}-before", 400), f"{title[s]}, before ({sum(structures.radical_dots(was[s]['structure_svg']).values())} dots)"))
        w(img(render(now[s]["structure_svg"], f"{s}-after", 400), f"{title[s]}, after"))
    w("</div><div class='two'>")
    for s in CENTRES:
        w(f"<div class='two'>{img(render(was[s]['structure_svg'], f'{s}-before', 600), title[s] + ', before')}"
          f"{img(render(now[s]['structure_svg'], f'{s}-after', 600), title[s] + ', after')}</div>")
    w("</div><p>The 47: aluminium 3, americium 1, antimony 3, arsenic 3, astatine 1, barium 2, beryllium 2, bismuth 3, "
      "boron 3, caesium 1, calcium 2, carbon 4, cobalt 1, copper 1, fluorine 1, francium 1, gallium 3, germanium 4, "
      "gold 1, indium 3, iridium 1, lanthanum 1, lead 4, lithium 1, magnesium 2, manganese 1, niobium 1, phosphorus 3, "
      "polonium 2, potassium 1, protactinium 1, radium 2, rhodium 1, scandium 1, selenium 2, silicon 4, silver 1, "
      "sodium 1, strontium 2, sulfur 2, tantalum 1, technetium 1, tellurium 2, thallium 1, tin 4, vanadium 1, "
      "yttrium 1 (dots each). Chlorophyll a's three part layers were remade (their key covers the drawing) and light "
      "the same atoms. Real radicals in the catalog: nitric oxide only, kept.</p>")
    for s in ("barium", "gold"):
        w(f"<div class='two'>{fig(shots, f'before-{s}-390', f'{title[s]} at 390, before', 1000)}"
          f"{fig(shots, f'after-{s}-390', f'{title[s]} at 390, after', 1000)}</div>")

    # ── left ──
    w("<h2>Left unfixed</h2><h3>Insulin</h3><p>Two chains (30 and 21 residues) and three disulfides, two of them "
      "between the chains. The live drawing's positions cannot be proven from its SVG; it carries 19 of RDKit's "
      "close-contact boxes. Three attempts, none kept (each needs no crossing):</p><div class='scroll'><table><tr><th>Attempt</th>"
      "<th>Crossings</th><th>Closest atoms / atom to bond</th><th>Longest bond</th></tr>")
    m = Chem.MolFromSmiles(now["insulin"]["isomeric_smiles"])
    cg = P.plain(m, "coordgen")
    tries = [("CoordGen alone", cg), ("RDKit's own depictor", P.plain(m, "rdkit"))]
    best_two = min((P.coordgen(m, P.two_rows(m, g)) for g in (6, 8, 10, 12, 15, 18, 22)),
                   key=lambda x: P.numbers(x)["crossings"])
    tries.append(("CoordGen on a two-row guide (A chain above B, the bridges upright; best of 7 gaps)", best_two))
    for label, lay in tries:
        k = P.numbers(lay)
        w(f"<tr><td>{e(label)}</td><td>{k['crossings']}</td><td>{k['atom_atom']:.2f} / {k['atom_bond']:.2f}</td>"
          f"<td>{k['longest']:.1f} bond lengths</td></tr>")
    w("</table></div><p>The best attempt (CoordGen alone, 3 crossings) beside the live drawing:</p>")
    w(f"<div class='wide'><div class='pair'>{img(render(now['insulin']['structure_svg'], 'insulin-live', 1400), 'Live today (unchanged)')}"
      f"{img(render(structures.svg_for(P.cxsmiles(cg)), 'insulin-best-attempt', 1400), 'Best attempt, not shipped')}</div></div>")

    # ── guard and checks ──
    w("<h2>The drawing guard's list (exactly this pass)</h2>")
    w(f"<pre>{e(facts['guard'])}</pre>")
    w(f"<p><b>Drawings lines</b>, main's last run:</p><pre>{e(facts['drawings_before'])}</pre>"
      f"<p>The first build on the branch:</p><pre>{e(facts['drawings_first'])}</pre>"
      f"<p>Every later run (and the weekly dry run):</p><pre>{e(facts['drawings_after'])}</pre>")
    w("<h2>Checks</h2><ul>" + "".join(f"<li>{e(c)}</li>" for c in facts["check_list"]) + "</ul>")
    w("</main></body></html>")
    page = "\n".join(h)
    for bad in ("—", "–"):
        assert bad not in page, "a dash on the review page"
    OUT.write_text(page)
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB); pictures {sum(p.stat().st_size for p in PICS.glob('*')) // 1024} KB")


if __name__ == "__main__":
    main()
