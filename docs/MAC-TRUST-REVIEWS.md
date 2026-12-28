# The trust reviews on the Mac mini (runbook)

The plan: `../TRUST-REVIEWS-PLAN.md` (eight reviews, agreed with Garrett 2026-11-27). Review 1, the deploy smoke, lives
in the web repo (`scripts/deploy-smoke.mjs`, run by `smoke.yml` after every production deploy). This runbook covers
the reviews that run on the Mac mini. Today that is five: **review 3, drawing truth** (built 2026-11-27, brief
`../TRUST-2-DRAWING-TRUTH-PROMPT.md`; sections 1 to 3), **review 2, one fact on every surface** (built 2026-11-27,
brief `../TRUST-3-ONE-FACT-PROMPT.md`; section 5), **review 5, findings arithmetic** (built 2026-11-28, brief
`../TRUST-4-FINDINGS-ARITHMETIC-PROMPT.md`; section 6) and **review 4, the source check** (built 2026-11-28, brief
`../TRUST-5-SOURCE-CHECK-PROMPT.md`; section 7) and **review 6, the reader walk** (built 2026-11-28, brief
`../TRUST-6-READER-WALK-PROMPT.md`; section 8). All run from one script (section 4). **Section 9 is the one morning
email** that reads all five (built 2026-11-29, brief `../TRUST-7-MORNING-EMAIL-PROMPT.md`). **Section 10 is review 7, the weekly
chemistry read** (built 2026-11-29, brief `../TRUST-8-CHEMISTRY-READ-PROMPT.md`): the first review that is an agent, not a script.
**Section 11 is review 8, the fix agent** (built 2026-11-30, brief `../TRUST-9-FIX-AGENT-PROMPT.md`): it repairs what the others find.

## 1. What the drawing-truth review is

A machine look at every structure drawing the site shows, every day, so that a drawing that is not true is found the
day it appears (a new molecule in a tranche, a PubChem record that changes, a seed edit), not when a person happens to
read the page. Between 2026-11-15 and 2026-11-27 eighteen live pages were found by hand: lattices drawn as molecules,
a mixture drawn as a molecule, metals drawn floating beside the atoms they bond.

- **Code:** `moleculefinder_etl/review/drawings.py` (the checks, the report), `moleculefinder_etl/review/drawings_rulings.yaml`
  (the allowlists, the survey's classification, the pinned 3D models and pages). Tests: `tests/test_review_drawings.py`,
  `tests/test_mac_trust.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.cli review drawings` (= `mfetl review drawings`; `--no-live`
  skips the live site, `--out DIR` writes elsewhere, `--date` sets the run's date).
- **On the Mac:** the launchd agent `com.137finder.moleculefinder.trust-drawings` (`scripts/mac/trust-review.sh drawings`,
  `scripts/mac/com.137finder.moleculefinder.trust-drawings.plist`), **every day at 06:30 Eastern**.
- **It only reads.** It reads the snapshot that ETL `main` holds (`data/snapshots`), the seeds, and about 70 pages of
  https://moleculefinder.com; it makes no PubChem request, draws nothing, loads no database key, commits nothing. It
  writes only into `~/137/moleculefinder/trust-reports/` (that folder is not a git repository; nothing is committed
  daily). **It never blocks, stops or changes the weekly refresh, the news job or a deploy.**

### The twelve checks (the brief's numbering; 11 and 12 from TRUST-10, 2026-12-01)

| # | fact | what is checked | read |
|---|---|---|---|
| 1 | atoms | the structure each drawing is drawn from has the record's formula and charge; the SVG draws exactly that structure (every bond, every atom); a pair's second drawing draws its molecule. Repeat units are chain fragments by design and are named, not formula-checked | every drawing, every repeat unit, every pair drawing |
| 2 | metal floating | a metal or metalloid with no bond, beside a piece holding atoms that could bond it (N, O, S, P, a halogen, a C-), no `metal_bonds` entry, not on an allowlist | every drawing |
| 3 | lattice as molecule | no C-H, a neutral bonded piece holding a metal or metalloid (or the family is inorganic or mineral), no `structure_none` or `metal_bonds` entry, not on an allowlist | every drawing |
| 4 | fragments | each drawing of more than one piece is a salt, a hydrate or solvate, a mixture or polymer, or unexplained (the last two are findings); a one-piece drawing of a polymer record (family polymer or polysaccharide, or its summary says polymer or polysaccharide) is a finding | every drawing |
| 5 | classification | every record the extended-solids survey's scope rule catches is classified in `drawings_rulings.yaml` `survey` | the scope rule's records |
| 6 | seeds | every `structure_none`, `structure_display` (sugars and metal bonds), `repeat_units` and `structure_parts` entry names a record that exists, passes its own build-time check, and the snapshot carries what it makes | every entry |
| 7 | stereo | a record that specifies centres whose drawing shows none; fewer wedges than specified centres; a centre drawn that the record does not specify without `stereo_from` | every drawing |
| 8 | 3D against 2D | a 3D model on a page with no drawing, a panel or a metal-bonds drawing; a model compound whose connectivity is not the drawing's (models pinned in `drawings_rulings.yaml` `models`) | every page with a 3D model |
| 9 | live equals built | pinned pages (every seed entry and a hand-picked one of each other kind, each with its reason) plus 40 molecule pages sampled by a seed made from the date: the drawing served is byte for byte the snapshot's, a page with no drawing serves none, the 3D control matches the record, the notes line is the seed's | about 70 pages |
| 10 | part layers | every part layer's atoms and bonds exist in its drawing, its marks sit on its atoms in the SVG, and its rule lights the same atoms today (a curated part's `expect` included) | every part layer |
| 11 | overlap | a drawing that overlaps itself (TRUST-10, 2026-12-01): on the positions read from the shipped SVG, atoms not bonded closer than 0.40 bond lengths, an atom within 0.25 of a bond it is not on, two bonds crossing (less a crossing `drawings_rulings.yaml` `crossings` accepts: the cobalamins' one); 30 or more is a finding, fewer a note; a drawing whose positions cannot be proven (four) is judged by RDKit's close-contact boxes, 5 or more. The thresholds and their distribution: the constants in `review/drawings.py`; layouts: `docs/DRAWING-RECIPES.md` section 18 | every drawing |
| 12 | radical marks | an element, metal or metalloid atom drawn with radical marks: the atoms the radical-marks rule (recipe 2026-12-01.1, widened at the TRUST-10B deploy to every metal and metalloid atom, bonded, bare or an ion; `docs/DRAWING-RECIPES.md` section 19) draws bare carry no dot; any other dot (nitric oxide's real radical) is named in a note | every drawing |

## 2. How to read a report

`trust-reports/drawings-<date>.md` (and the same as `.json`). **The first line is the verdict:** how many finding
classes, how many records they name, how many records were read, how many pages were read live, how many were not read.
A page it could not read is listed as NOT READ with the reason, never counted as a pass.

Then one section per **class**, named by the fact, the surface and the shape (for example
`metal floating / structure drawing / an s-block ion beside an anion`): the count and its denominator ("32 of 896
drawings"), the change since the last run (+/-, which records came and went), up to ten addresses, and the recommended
fix. Then what each check read, what the rulings covered today, and the pages read live.

**The queue:** a class found on two consecutive runs is appended to `trust-reports/QUEUE.md` that day, once, with a
one-line recommended fix. Tick the line when the fix is merged or a ruling covers it.

**The heartbeat:** `trust-reports/drawings-last-run.json`: time, state (`ran`, `could not run`, `did not run`), the
verdict and the exit code. The job's log: `~/Library/Logs/MoleculeFinder/trust-drawings-<stamp>.log` (kept 30 days);
launchd's own: `launchd-trust-drawings.log` beside it.

A finding is a fact about the site, not a failure of the job: the job exits 0 whatever it found. Nothing is fixed
automatically. Findings go to Cowork, who reviews the chemistry and briefs a fix.

## 3. Adding an allowlist entry, and who rules on one

`moleculefinder_etl/review/drawings_rulings.yaml`, under `allow:`. Each list is **one ruling**: `date`, `by` (who
ruled, and where it is written down), `what` (the ruling in a line), `covers` (which facts it answers:
`metal-floating`, `lattice`, `fragments`, `overlap`), `records` (`slug: reason`) and, optionally, `until` (a date
after which the ruling no longer covers anything: the finding comes back). Today:

| list | ruling | covers | records |
|---|---|---|---|
| `salts-as-ions` | Garrett, ruling 3 on the extended-solids review, 2026-11-26: keep the salts drawn as their ions; and (`later:`, 2026-11-27, Cowork's ruling A, Garrett's word) the 31 salts of a discrete organic ion | metal floating, lattice, fragments | 72 |
| `kept-as-drawn` | Garrett, the same review: stannous fluoride, sucralfate, bismuth subsalicylate, povidone-iodine keep their drawing; and (`later:`, 2026-11-27, ruling C) BHA and ivermectin | metal floating, lattice, fragments | 6 |
| `hand-layout-wanted` | Garrett, ruling 3 on the TRUST-10B deploy brief, 2026-12-01: insulin stays as drawn until a hand layout (`until: 2027-03-31`; also held in `review/fix_holds.yaml`, `insulin-hand-layout`) | overlap | 1 |
| `discrete-inorganic` | the survey's group c (discrete inorganic molecules, rightly drawn), named as check 3's allowlist by the trust-2 brief | lattice | 16 |

**Rules.** An entry is added only on a ruling: **Garrett rules** (Cowork reviews the chemistry and brings him the
question with a recommended answer). Never add an entry to make a finding go away. A new ruling is a new list with its
own date; a record joins an existing list only when that ruling covers it. Every entry names a record that exists and
carries a reason (a test holds both). A later ruling of the same kind joins a list under `later:` (date, by, what),
and each record it adds is `{reason, date}` with that date (2026-11-27). Commit the change on a branch with the ruling's source in the message.

The survey's classification (`survey:`) is the extended-solids survey's, copied verbatim (a test holds it equal to
`scripts/extended_solids_review.py`). A record the scope rule catches that is not classified is a finding of check 5:
classify it there (group a, b, c or d, with the survey's `why`), with Cowork reading the chemistry.

## 4. The Mac jobs (every review, one script)

`scripts/mac/trust-review.sh <review>` runs either review (it was `trust-drawings.sh` until the facts review joined it,
2026-11-27); each review has its own launchd file, lock, log, heartbeat and report:

| review | launchd agent | when | lock | heartbeat | its own limit |
|---|---|---|---|---|---|
| `drawings` | `com.137finder.moleculefinder.trust-drawings` | daily 06:30 Eastern | `trust-drawings.lock` | `drawings-last-run.json` | 30 min (it takes about one) |
| `facts` | `com.137finder.moleculefinder.trust-facts` | daily 06:45 Eastern | `trust-facts.lock` | `facts-last-run.json` | 60 min (sample about 1; Tuesday's full read: section 5) |
| `findings` | `com.137finder.moleculefinder.trust-findings` | daily 06:55 Eastern | `trust-findings.lock` | `findings-last-run.json` | 30 min (it takes about half a minute) |
| `sources` | `com.137finder.moleculefinder.trust-sources` | daily 08:15 Eastern | `trust-sources.lock` | `sources-last-run.json` | 60 min (sample about 2; Tuesday's full read: section 7) |
| `walk` | `com.137finder.moleculefinder.trust-walk` | daily 07:05 and Tuesday 09:00 Eastern | `trust-walk.lock` | `walk-last-run.json` | 60 min (daily about 6, its budget 25; Tuesday's larger read stops itself at 50: section 8) |
| `chemistry` | `com.137finder.moleculefinder.trust-chemistry` | Tuesday 10:30 Eastern | `trust-chemistry.lock` | `chemistry-last-run.json` | 90 min (the session's own limit 45; it waits up to two hours for the other jobs and reviews: section 10) |
| `checker` | `com.137finder.moleculefinder.trust-checker` | daily 11:50 Eastern | `trust-checker.lock` | `checker-last-run.json` | 60 min (seconds with nothing to check; else the proof, a 25-minute session and the report: section 12) |
| `fix` | `com.137finder.moleculefinder.trust-fix` | daily 12:30 Eastern | `trust-fix.lock` | `fix-last-run.json` | 14 h (the gate takes seconds; with work it waits for a window, then about 35 min of preparing, a 2-hour session, the publish gate to 19:30 and the report: section 11) |
| `briefs` | `com.137finder.moleculefinder.brief-runner` | daily 10:07, 14:07, 20:07 Eastern | `trust-briefs.lock`, `brief-runner.lock` | `briefs-last-run.json` | 22 h (seconds with an empty inbox; else preparing, a session of up to 3 hours and the publish gate: `MAC-BRIEFS-AND-PUBLISHING.md`) |

- **When:** after Monday's 03:10 refresh, clear of the 07:50 news slot, on no other job's minute (the LaunchAgents
  were read 2026-11-27 and again 2026-11-28: nothing else at 06:30, 06:45 or 06:55). The findings review at 06:55
  follows the facts review: its daily sample ends about 06:46, and Tuesday's full read (317 s measured 2026-11-27) about
  06:50. A cold full read just after a deploy took 794 s once; on such a morning the two would overlap for a few
  minutes, which is harmless (each only reads, with its own lock). A start missed while the Mac slept fires once at the next wake.
- **Never in the way.** Its own lock (`~/Library/Application Support/MoleculeFinder/trust-<review>.lock`), which no
  other job reads. It runs the review as `python -m moleculefinder_etl.review.<review>`, never through `mfetl`, so the
  weekly refresh's "another build is running" check (`pgrep 'moleculefinder_etl\.cli|bin/mfetl '`) never sees it.
  While the weekly refresh (`running.lock`) or the news job (`news.lock`) runs, it waits, checking each minute, up to
  an hour; still busy after that, it stops with exit 3 and writes `did not run` and the reason in the heartbeat. The two
  reviews never wait for each other (each only reads).
- **Which code:** its own shallow clone of the public repository (`trust-checkout` in the state folder), checked out
  at `origin/main`: the code and snapshot that were published. If `origin/main` does not carry the review yet (the
  days between a local merge and Garrett's push), it runs the interactive repository's local `main` and says so in the
  log. **Python:** the weekly job's environment (`venv` in the state folder, built from `uv.lock`). The launchd file
  copies `origin/main`'s `scripts/mac/trust-review.sh` to `trust-review-<review>.sh` in the state folder and runs it.
- **Exit:** 0 ran; 2 could not run (the heartbeat says why); 3 did not run (another job held the Mac for the hour; for
  `fix` and `briefs` also: no quiet window that day).
- **A rehearsal of local main through the script itself** (before a push): `MF_TRUST_REF=local scripts/mac/trust-review.sh
  <review> --out <a scratch folder>`. launchd never sets it (a test holds that).
- **Logs:** `~/Library/Logs/MoleculeFinder/trust-<review>-<stamp>.log` (kept 30 days); launchd's own
  `launchd-trust-<review>.log` beside them.
- **No alarm** from a review itself: the morning email (section 9) reads the heartbeats and the reports and says, for every
  step, whether it ran.

### Install, reload, check, run now

```bash
for r in drawings facts findings sources walk mail chemistry checker fix; do
  cp ~/137/moleculefinder/moleculefinder-etl/scripts/mac/com.137finder.moleculefinder.trust-$r.plist ~/Library/LaunchAgents/
  launchctl bootout gui/$(id -u)/com.137finder.moleculefinder.trust-$r 2>/dev/null
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.137finder.moleculefinder.trust-$r.plist
done
cp ~/137/moleculefinder/moleculefinder-etl/scripts/mac/com.137finder.moleculefinder.brief-runner.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.137finder.moleculefinder.brief-runner.plist   # the brief runner
launchctl print gui/$(id -u)/com.137finder.moleculefinder.trust-facts | head -40      # state, the 06:45 trigger
launchctl kickstart gui/$(id -u)/com.137finder.moleculefinder.trust-facts             # a run now (it only reads)
```

By hand: `scripts/mac/trust-review.sh facts --full` (the Tuesday read, any day), `--sample` (the day's sample, even on
a Tuesday); `scripts/mac/trust-review.sh drawings --no-live`; `scripts/mac/trust-review.sh findings` (it takes no option); `scripts/mac/trust-review.sh sources --full` or `--sample`; `scripts/mac/trust-review.sh walk --full` (the Tuesday
larger read, any day), `--sample` or `--no-browser`; `scripts/mac/trust-review.sh mail --dry-run` (build today's email and
print it, send nothing, write nothing). To stop one for good: `launchctl bootout
gui/$(id -u)/com.137finder.moleculefinder.trust-<review>` and remove the installed plist.

## 5. One fact, every surface (review 2)

The same fact is stated in many places on the site, each built by different code: a molecule's formula on its own
page, in a comparison, in a board, in the search index, in structured data. When two disagree, a reader who sees both
stops trusting either. This review reads pages from the **live site**, pulls every fact each page states and compares
each with the snapshot `main` holds and, through it, with every other surface that states it.

- **Code:** `moleculefinder_etl/review/facts.py` (its docstring is the method), `moleculefinder_etl/review/facts_differences.yaml`
  (the deliberate differences). Tests: `tests/test_review_facts.py`, `tests/test_mac_trust.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.cli review facts` (= `mfetl review facts`; `--full` reads
  every sitemap address, `--sample` the day's sample, `--date`, `--out`, `--snapshot`, `--site`). A hand run through
  `mfetl` (either review) is "another build" to the weekly refresh, which steps aside while it runs (seen 2026-11-27 on a
  dry run); the Mac job runs the module directly and never is. Run a review by hand clear of Monday's refresh, or as
  `python -m moleculefinder_etl.review.facts`.
- **It only reads.** Cold reads of https://moleculefinder.com, four at a time, each reader pausing a quarter second
  after each page, User-Agent `MoleculeFinder-trust-review/1 (+https://moleculefinder.com/about)`. No PubChem request,
  no database key. It writes only into `trust-reports/`.

**Which pages.** A pinned set (`PINNED` in the code: every page family and variant, each with its written reason,
listed in every report) plus 150 sitemap addresses spread across the families (two of each family, the rest by the
family's size), drawn by a seed made from the date (`moleculefinder-facts-<date>`): two runs on a day read the same
pages, tomorrow reads others. Each molecule page read also has its embed card read. **On Tuesdays it reads every
sitemap address** (and every molecule's embed card), the day after Monday's refresh. A page it could not read is
listed NOT READ with the reason and contributes nothing: it is never counted as agreeing. A sitemap address answering
404 or 410 is read and is a finding.

**The facts** (the brief's numbering): 1 name, formula and weight (a molecule page's top line, Properties, JSON-LD,
short answers, meta description; /vs; every row and card; the search index; the embed card; the RSS feed; structure
hubs; the size hub); 2 the LD50 (value, unit, qualifier, species, route, chemical form together); 3 the hazard label
(signal word, pictograms, statements, attribution); 4 status (a label page's over the counter or prescription line
against the label's DailyMed document type; a molecule page's licence and status lines against its record); 5 counts
(hubs, /explore, labels, worlds, boards' length and leader, the site-wide counts; not a findings headline, review 5's);
6 the data date (Data refreshed, this week's molecule, the feed's build date) against `meta.json`; 7 text naming a
formula, weight, drawing or 3D model the molecule's page lacks (a sentence that says it has none is not one); 8 a title
or description promising formula, structure or 3D the page lacks (reported for the freeze release after 2026-12-08,
never fixed while titles are frozen); 9 links to a page the catalogue lacks or that answers 404 or 410, and a name
linking to another molecule's page.

**How values are compared (the rounding rules, stated once; the same words are in the code's docstring).**
Formula: equal when the element counts and the charge are equal, any order; written differently from the record is its
own shape, "one value, written two ways" (in a page's running text that shape is ruled, below: the same atoms in the
way a reader knows them). **Weight (ruled 2026-11-27, Garrett's word on Cowork's ruling 1): a shown weight agrees when
it equals the record's value rounded half-up to the precision shown, down to whole grams** (253.81 and 254 for
253.8089). Anything else is a finding: "shown to more precision than the record" (more decimals than the record has),
"rounded the wrong way" (within half a unit of the last printed place, but not the half-up rounding: 440 for 440.5),
"two different values" (everything else). LD50: the number exact, the qualifier words, the species and route words the
site uses, the form "pure <name>"; the site prints every part through one phrase (web `scripts/ld50-words.mjs`), and a
/vs text writes its figures as `{ld50:<slug>}` (the ETL compile refuses a figure typed by hand). Status: a molecule
page says over the counter, prescription, or (ruled 2026-11-27, ruling 4) "Sold over the counter in some products and
on prescription in others", which agrees only where the record's `is_otc` is true.
Counts are integers; a week range must contain the snapshot's refreshed date. In running text a value belongs to the
molecule named nearest before it in the sentence (or the one after "for"); a value that matches any molecule the
sentence or page names is never a finding, and a group (CH3), a vitamin's letter (B12) or a value nobody can own is
counted as "not attributed" and listed, not compared.

**Reading the report** (`trust-reports/facts-<date>.md` and `.json`): the first line is the verdict (classes found,
findings, facts compared, pages read, pages not read). Findings are grouped by CLASS: the fact, the surface it was read
on, what it was compared with, and the shape ("two different values", "rounded the wrong way", "one value, written
two ways", "stated here, absent there", ...), each with its count over its denominator (the facts of that kind compared
on that surface), the pages, up to ten addresses, the change since the last run, and the recommended fix. A class on two
consecutive runs goes to `trust-reports/QUEUE.md` once, prefixed `facts:` (the drawing review's queue, shared). The
heartbeat is `trust-reports/facts-last-run.json`.

**Deliberate differences** (`facts_differences.yaml`) are the only excuse, each one ruling with its date, who ruled and
where it is written: the conventional formula on panel pages (Garrett, 2026-11-26, extended to the wrong-drawings
panels), the repeat-unit hub memberships (Garrett, 2026-11-27, ruling 1 at the drawing findings' deploy) and a
conventional formula in a page's running text whose atoms are exactly the record's (NaHCO3 for CHNaO3; Garrett's word
on Cowork's ruling 2, 2026-11-27). Each
excused case is counted and listed in the report, never hidden. **Add an entry only on a ruling; never to make a finding
go away** (section 3's rule; a test holds that exactly these entries exist and that nothing else is excused).

**The repetition measure** (Tuesday's full read only; reported, never a finding; Garrett asked for the number before
any rewrite is considered). Each page's visible text in its main part is cut into pieces: every paragraph, list item,
cell, heading, caption or link with no such element inside it, split into sentences, whitespace collapsed, case kept.
A piece is **shared** when it appears on at least half of the family's pages read; a page's **unique share** is the
characters of the pieces found on that page alone over all its characters. Per family (three pages or more): the
median and range of the unique share, the median shared share, the ten longest shared pieces with how many pages carry
each, and the ten pages with the least text of their own.

**Timing.** The daily sample (about 200 pages and their embed cards) takes about a minute. **The full read**
(every sitemap address and every molecule's embed card, about 2,700 reads) was measured on 2026-11-27: see HISTORY.md
for the figure; 06:45 leaves it well clear of the 07:50 news slot.

## 6. Findings arithmetic (review 5)

The findings pages are the pages sent to reporters (five emails on 2026-11-23: "112 of the 300 medicine labels list
one of the six dyes"). A reporter adds the columns up. This review reads every findings address from the **live site**
every day and checks that every number on them adds up, against the page's own data, against the other two forms of
it, against the labels themselves and against what was pitched. No sampling: every address, every row, every label.

- **Code:** `moleculefinder_etl/review/findings.py` (its docstring is the method), `moleculefinder_etl/review/pitched_numbers.yaml`
  (what was told to people outside) and `review/pitched/` (the labels as they stood when it was sent). Tests:
  `tests/test_review_findings.py` (a world of eight labels rendered with the web's markup; each check found and not
  found; the recomputation against the transform on the real snapshot), `tests/test_mac_trust.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.cli review findings` (= `mfetl review findings`; `--out`,
  `--snapshot`, `--date`, `--site`). The same caution as section 5: a hand run through `mfetl` is "another build" to the
  weekly refresh; run it clear of Monday's refresh, or as `python -m moleculefinder_etl.review.findings`.
- **What it reads.** The 14 findings addresses (`/findings`, `/findings/dyes-in-medicines`, its seven dye pages and
  `none-listed`, `/findings/inactive-ingredients` and its three ingredient pages; the sitemap is checked to list exactly
  these), the two `data.csv` and two `data.json`, a HEAD of every `/whats-in` page the tables link (300), each page's
  share image and feed, and every rule or guidance the pages link (eCFR, fda.gov, the Federal Register). From the
  snapshot ETL `main` holds: `products.json` (the declared label set), `meta.json` and the two findings files; the two
  code tables that define the findings (`colour_additives.yaml`, `inactive_groups.yaml`); and each label's own
  ingredient list from the **weekly job's DailyMed cache** (`~/Library/Application Support/MoleculeFinder/raw_cache`,
  read only; the products file keeps one row per molecule, so a label naming two forms of lactose shows one there).
  About 340 addresses, about 30 seconds. No PubChem request, no database key; it writes only into `trust-reports/`.
- **The checks** (the brief's numbering, each finding in a named class): 1 every number a page prints equals the count
  made from its data's rows, with the data's denominators; 2 the table, the CSV and the JSON hold the same labels with the
  same values (a multi-valued cell compared as a set), the documented CSV header, the CC0 licence on the page, in the
  JSON and in the Dataset; 3 the parts add up (over the counter plus prescription; a sub-page's two lists disjoint and
  whole and equal to the main table's filter; the none page exactly the labels with no FD&C or D&C colour, by the page's
  own rule; a label under two dyes once in the headline; the forms cover an ingredient's count; the JSON's totals equal
  its rows); 4 **recomputed** from the labels' own codes, written in the review and never importing
  `transform/findings.py` (the routes are in neither source, so the by-mouth counts are held by 1 and 3); 5 the label set
  (the declared 300, none twice, each `/whats-in` page answers, each DailyMed link carries the label's own set id and
  version, a route reading "Not read" listed); 6 the familiar labels the text names have that status; 7 the dates; 8
  **pitched numbers**; 9 citations (linked, the text names the section its link points at, the link answers); 10 share
  images and feeds.
- **eCFR and the Federal Register** answer an automated reader with a "Request Access" page. For those two the review
  asks the publisher's own API instead (eCFR's versioner: the section exists and is not removed; the Federal Register's
  documents API: the document exists) and says so in the report; a link that answers neither way is "not read".
- **Pitched numbers.** `pitched_numbers.yaml`: each figure as it was told, where it lives in the finding, and whether a
  FILE confirms it was sent (the tracker in `../outreach/` names "112 of 300" and "four Red No. 3 labels"; 47 of 116 and
  65 of 184 were on the page the emails linked but no file holds the emails' text, so they are marked unconfirmed). A
  live number no longer equal to a pitched one is the class **"a pitched number moved"**: the verdict line starts with
  it, it heads the report, it goes to `QUEUE.md` the same day, and the report says which labels moved and why against
  `pitched/`. Add a pitch when one is sent; never edit a sent figure. The repository is public: outlets only, contacts
  stay in the tracker.
- **The queue.** Every class on two consecutive runs (the plan's rule), except "a pitched number moved" and the
  recomputation class, which are queued the first day they are seen. Lines are prefixed `findings:`.
- **The report:** `trust-reports/findings-<date>.md` and `.json`: the verdict line (classes, findings, numbers checked,
  addresses read and not read), the pitched figures table, each class with its count over its denominator, up to ten
  cases, the change since the last run and the fix; the recomputation (counts compared, which source each label's
  ingredients came from); numbers checked by check; the denominators; every address read. The heartbeat is
  `trust-reports/findings-last-run.json`.

## 7. The source check (review 4)

Every value on the site says where it came from; the reader's trust rests on that source still saying it. The weekly
guards hold a page on Mondays (the product hold, the LD50 hold, the Wikidata age rule); this review looks every day,
and says plainly when a live page rests on a source that has gone (Softsoap's label, held a week on 2026-11-17 before
anyone knew why; levonorgestrel's LD50, detached by PubChem on 2026-11-21).

- **Code:** `moleculefinder_etl/review/sources.py` (its docstring is the method). Tests: `tests/test_review_sources.py`
  (each check found and not found on a fake network; the budget, one request per address, the date seed, the Tuesday
  rule), `tests/test_ruled_exceptions.py`, `tests/test_mac_trust.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.review.sources` (= `mfetl review sources`; `--full` reads
  everything any day, `--sample` the day's read even on a Tuesday; `--date`, `--out`, `--snapshot`, `--site`, `--cache`,
  `--web`). Run it as the module, not through `mfetl`, clear of Monday's refresh (section 5's caution).
- **It only reads, and its requests are its own.** The snapshot `main` holds; the live site; and the sources: DailyMed
  (each label's SPL by set id, and a HEAD of the label page), PubChem (formula, weight and title, 100 CIDs a request;
  the hazard label and the LD50 by PUG-View, the ETL's own parsers), Wikidata (50 items a request), the Drugs@FDA data
  file and the EMA's medicines file (conditional requests: If-None-Match / If-Modified-Since, kept in the review's own
  cache `~/Library/Application Support/MoleculeFinder/trust-sources-cache`, never the build's), Zenodo, Hugging Face and
  Kaggle (the `zenodo` and `mirrors` modules' READ functions, anonymous), doi.org, the method pages' citations (eCFR and
  the Federal Register through their APIs, review 5's code) and the door photographs' source pages (from the web
  repository's local `main`, `lib/door-photos.ts`, read with `git show`). User-Agent `MoleculeFinder-trust-review/1
  (source check; +https://moleculefinder.com/about)`. **Each host has its own pace** (PubChem 4 a second, under its
  published 5 a second and 400 a minute; DailyMed 2 a second; Wikidata one at a time with `maxlag=5`; the site 4 readers,
  at most 10 pages a second; everyone else one a second), **one request per address per run**, and **a per-run budget
  per host** (`BUDGET`: PubChem 1,500, DailyMed 1,000, Wikidata 60, the site 1,600, others 60): a request past it is not
  made and its address is "not read". The report's table gives requests, 304s and seconds per host.
- **What it reads.** Daily: the pinned set (`PINNED_MOLECULES`, `PINNED_LABELS`, each with its reason, in every
  report) plus 20 medicines, 20 other molecules and 30 DailyMed labels drawn by a seed made from the date. **On
  Tuesdays, everything**: all 929 molecules, all 377 DailyMed labels behind the 430 label pages (the other 53 pages are
  curated or Wikidata lists, with no label to check), every page they make. The labels a chosen medicine's status rests
  on and each ruled exception's label are read too.
- **The checks** (the brief's numbering): 1 the source links answer (where the host's page answers 200 for anything,
  PubChem's compound page, the FDA's application overview, the host's own data is asked; MHRA's pages are built in the
  browser, any address the same bytes, so an MHRA address is "not read"; a page answering scripts with a "Request
  Access" page or a browser check is "not read", never "answers"); the pages read live give no source address the
  review does not know of; 2 the labels are still marketed (the set id answers; some package is still marketed: no
  marketing end date in the past on every package, so a date still to come is marketed today, and a label whose every
  package has an end date to come is listed; **tuned 2026-11-28**, `../TRUST-5B-SOURCE-FINDINGS-PROMPT.md` section 1:
  some packages ended is only counted in the report body, normal for a marketed product; an older version on the page
  is a finding only when DailyMed published a newer one, by its version history
  `services/v2/spls/<setid>/history.json`, before the day the last weekly refresh finished, read from the Mac job's
  `week-*` files, `--state`; a newer one published since is listed in the body); 3 the approvals are current (the
  licence or recorded application in the Drugs@FDA data file with a product not discontinued, the EMA's file for a
  central authorisation, the label for a label, the monograph order answering; a licence marked discontinued in
  `licences_discontinued.yaml` is no basis and is not reported again); 4 the values still match (PubChem's formula and
  weight, and its identity: the CID's InChIKey is the record's, an empty answer "not read"; PubChem's title is not
  checked since 2026-11-28, a label PubChem chooses and changes; the hazard label's signal word, pictograms and codes;
  the LD50 the page shows; the
  Wikidata description), each difference said to be held or not by the weekly run (the LD50 hold, the Wikidata age
  rule's ledger or an item edited under 7 days ago, the snapshot guard's "chemical compound" rule); 5 every displayed
  value has its kind and a registered, displayable source, none BLOCKED (licence_gate's own walk over every record and
  product), and on the pages read live every Sources and notes line has its chip and a named source; 6 the dataset (the
  concept DOI resolves to Zenodo, whose latest version is the repository's, and both mirrors hold it; /about/methodology
  and /classroom name the concept DOI and no version DOI); 7 the door photographs (the source page answers, the licence
  check is on file in `lib/door-photos.ts` and `assets/doors/SOURCES.md`).
- **Ruled exceptions** (approvals.yaml `exception:`, the ONE place; read through `relationships.ruled_exceptions()`):
  phenibut and flunitrazepam (2026-10-18) and phenazopyridine (2026-11-28, marketed unapproved). They are listed in
  every report with their ruling and are never the class "no current authorisation anywhere"; phenazopyridine's label
  is read every day for what its line says ("unapproved drug other"). Add one only on Garrett's ruling.
- **The queue.** Every class on two consecutive runs, except **"a live page rests on a label that has ended or gone"**
  and **"no current authorisation anywhere"** (a medicine every recorded basis of which is gone), which are reported
  and queued the first run they are seen, at the top of the verdict. A medicine whose record names no basis at all is
  its own ordinary class ("the record names no basis to check"): nothing was looked up, so it is not that alarm.
- **The report:** `trust-reports/sources-<date>.md` and `.json`: the verdict line (classes, findings, things checked,
  sources read, not read, requests), each class with its count over its denominator, up to ten cases, the change since
  the last run and the fix; everything not read, grouped by reason; the ruled exceptions; what was read and what was not
  covered; requests per host; the pinned set and the day's sample. The heartbeat is `trust-reports/sources-last-run.json`.
- **When:** 08:15 Eastern: after the 07:50 news job (the script waits for it while it runs), after the other three
  reviews, after Monday's 03:10 refresh (and its retries at :10 past the even hours, which it waits for). See HISTORY.md
  (2026-11-28) for the measured Tuesday full read: how long it takes and how many requests it makes per host.

## 8. The reader walk (review 6)

The other reviews read facts and data. This one opens LIVE pages the way a reader does, in a browser with scripts
running, at **375 px** (a phone: mobile viewport, touch) and **1280 px** (a laptop), and looks: a table wider than the
screen, a drawing that does not paint, a search box that finds nothing, a placeholder never filled in, a name cut off
mid-word ("Magnesium diglyci.", live until 2026-11-27), and the copy rules on the text the browser finally shows.

- **Code:** `moleculefinder_etl/review/walk.py` (its docstring is the method), `review/walk_probe.js` (what the browser
  measures on a page: it only reads), `review/walk_rules.yaml` (the banned advice and dosing phrases, each with the rule
  it breaks, the excuses, each a ruling: none today, and since trust 6B the `doubles`, a doubled word that is deliberate,
  each a ruling: "vinegar vinegar" and "agar agar"). **The claim rule is read from the snapshot's `claims_allowed.json`**
  (trust 6B, 2026-11-28), the SAME file the web's built-page claim check reads (web `lib/claims-built.test.ts`), written
  by the export from `sources/seeds/claims_allowed.yaml`: the curated lines with an entry, the `site:` entries (the
  site's own words: each its text, its pages, its basis and the ruling's date) and the `classes:` (the legal pages,
  excused as a class, the dash rule aside; a label's own words, which the page marks `data-quote="label"`). A finding
  there is fixed in that yaml (an entry with its basis, or a rewording), never in the walk. Declared break points for
  long names come from the snapshot's `name_breaks.json` (seed `sources/seeds/name_breaks.yaml`). Tests: `tests/test_review_walk.py` (fixture pages in
  `tests/fixtures/walk/`, one per check that must be found and a clean one that must not, served by a local server that
  counts every hit), `tests/test_mac_trust.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.review.walk` (= `mfetl review walk`; `--full` the larger read,
  `--sample` the daily read, `--no-browser` the text checks only, `--sample-size N`, `--date`, `--out`, `--snapshot`,
  `--site`, `--browser`). Run it as the module, clear of Monday's refresh (section 5's caution). The dev environment
  needs the extra: `uv pip install --python .venv/bin/python3 playwright==1.64.1 pyee==14.0.0 greenlet==3.5.6`.
- **The browser and its driver.** Brave, already on this Mac (`/Applications/Brave Browser.app`, Chromium 158 on
  2026-11-28), headless, through **Playwright for Python 1.64.1**: the optional extra `walk` in `pyproject.toml`, pinned
  in `uv.lock` (with `greenlet` 3.5.6 and `pyee` 14.0.0) under the lock's own `exclude-newer` cutoff (2026-11-09), so it
  is not the newest release. About 145 MB installed (its own Node driver). Playwright's browser download is not used.
  **The Mac job's Python is its own:** `~/Library/Application Support/MoleculeFinder/walk-venv`, which the script brings
  up to date each run with `uv sync --frozen --no-dev --extra walk --no-install-project`; the weekly job's `venv` is
  never touched (its Monday sync is exact and asks for no extra). If that environment cannot be built, or no browser
  starts, the walk still reads the served HTML of every page and runs the text checks, and **its verdict says, in plain
  words, that pixels were not checked**. Brave updates itself; if an update ever breaks the driver the verdict says so
  the same way (`the browser would not start: ...`).
- **Nothing reaches Garrett's numbers.** Every request the browser makes passes through the walk's router. A request to
  the site's event beacon `/api/e` (the pageview every page sends, a share, a part chosen), to Vercel's analytics
  (`/_vercel/...`, and the randomised first-party path its script is served from, `/<16 hex>/script.js`, which is
  where moleculefinder.com's Vercel Analytics lives today), any beacon and any request that is not a GET or HEAD is
  answered inside the browser (an empty 204, or an empty script) and never sent. The report counts them by reason and
  by event name, and counts every response to such an address that came from a real server address (it must be 0).
  The test proves it against a local server counting every hit. Service workers are blocked. A headless browser has no
  share sheet, so the walk stands in for it (`navigator.share` resolves at once), and the page's share event is then
  built, seen and answered in the browser.
- **Which pages.** The pinned set (`PINNED`: 44 addresses, one or more of every family and variant, each with its
  reason, listed in every report; including a blank page running `embed.js`, and the not-found page, which must answer
  404) plus a sample drawn by a seed made from the date (`moleculefinder-walk-<date>`), two of each family and the rest
  by size: **60 a day**, and on **Tuesdays from 08:30 the larger read** (`SAMPLE_FULL`, sized from the run measured
  2026-11-28: see HISTORY.md; the report says what share of the sitemap it is). A page it could not load, or did not
  reach before the read's time ran out, is "not read", never fine. Its own budget: the daily read starts no page after
  25 minutes (it takes about 6), the larger read none after 50.
- **The checks** (the brief's numbering, at both widths where they apply): 1 sideways overflow (scroll width against
  the viewport; the innermost element reaching past it that no scrolling box holds, by a selector a person can find);
  2 drawings paint (a drawn molecule's SVG with a real size inside its panel; at 1280 px the page turns to its 3D model
  by itself, which passes there; a "No single structure" page shows its panel and no drawing; a repeat unit its figure
  and linkage layer; /vs both sides; pinned: each part chip lights its own part); 3 the 3D model (pinned: the control
  where the record has a model and none where it has not; pressed at 375 px it loads with no error, the 2D drawing
  showing until then); 4 machinery (console and script errors; the site's own files answering 4xx/5xx or failing; a
  page blank until scripts run); 5 things that work (pinned: search finds caffeine; the findings tables' filter narrows
  the rows and "Showing N of M" together; /vs names both sides; share builds a share event; embed.js draws a card);
  6 leftovers (undefined, NaN, null, [object Object], an unreplaced token, a doubled word, a space before a full stop, an
  empty heading, an empty cell in a column that promises a value, a heading or "N more" over a list of another length);
  7 cut-off text (a word broken across two lines, where a break at a soft hyphen counts as fine only at a point
  `name_breaks.json` declares and is otherwise its own finding; an ellipsis over text that cannot be reached; a name shown with "..."
  where the record's is longer); 8 the copy rules (no em or en dash; `walk_rules.yaml`; a claim word only where
  `claims_allowed.yaml` covers the line, its origin said: a record's description, a legal page, or the site's own text;
  the completeness rule; no ranking; no dose calculator), with names, formulas, quotations and product names left out
  (the docstring says how); 9 basics (one H1, alt text, named links, no link from a pinned page to a 404 or 410: each
  address HEAD once); 10 dates (a relative date in the server's HTML; a "refreshed" date unlike the home page's). The
  copy checks count a text once per page (the same words at both widths).
- **American spelling (brief PASTED-1 line 8, 2026-12-20), part of check 8.** Every page walked is also read for the
  British forms of the ONE word list `tests/test_american_spelling.py` reads (`moleculefinder_etl/spelling.py`: line 1's
  forms, line 2's -ise, -isation, -yse with its American keep list, line 3's word keeps). The check is
  `moleculefinder_etl/review/spelling.py`; it reads the page's served HTML with `walk.html_probe` (the same blocks and
  exclusions as the browser's probe and the web's built-page claim check), plus the text a reader opens by hand (a part's
  sentence behind its chip, a closed panel; aria-hidden twins are left out), so the walk and the publish gate read the
  same text. Kept: text in quotation marks or marked as a label's own, `code`, formulas and links to molecule and label
  pages; the "Also called" and "Also sold as" lines; every name and brand the snapshot carries; the source and document
  titles derived from `sources/registry.py` ("Open Government Licence v3.0", "EFSA Panel on Food Additives and
  Flavourings"); a record's Wikidata description printed whole. The legal pages are not excused. A finding is a copy
  class `a British spelling ("<word>")` with the page and the words around it, queued like any class on its second run.
  The fix is the copy (American), or, for a real name or title, the keep rules in those two files. The publish gate
  HOLDS on the same check over every built page (`docs/MAC-BRIEFS-AND-PUBLISHING.md`, rule 8). Tests:
  `tests/test_spelling_check.py`.
- **Screenshots:** `trust-reports/walk-shots/<date>/`: for every page at both widths a full-page JPEG (half size at
  1280 px: the map) and strips 1,200 px tall at full size, each with an amber bar burned into its top (address, width,
  strip N of M, date) and the same in its file name (`m_caffeine__375px__strip-02-of-05.jpg`). A visual finding names its
  strip. A page taller than 30 strips is shot to that height and the report lists it. **Kept 8 days: each run deletes the
  date folders older than that, and nothing else.** About 1 MB a page at both widths (see HISTORY.md for a day's size).
- **The report:** `trust-reports/walk-<date>.md` and `.json` (the first line is the verdict: classes, findings and
  pages, pages walked at each width, pages not read, whether pixels were checked and with which browser, and events and
  analytics sent, which must say 0); each class with its counts per width over the pages checked at that width, up to
  ten cases with the selector, the text and the strip, the change since the last run and the fix; not read; the block's
  counts; checked by check and width; screenshots; timing; the pinned set and the day's sample. A class on two
  consecutive runs goes to `QUEUE.md` once, prefixed `walk:`. The heartbeat is `trust-reports/walk-last-run.json`.
- **When:** 07:05 Eastern, after the findings review, ending well before the 07:50 news job; Tuesdays also at 09:00,
  after the source check's Tuesday read (08:15, about 10 minutes), ending before 10:00. Never on another job's minute.
- **Why it is quick, and must stay so (TRUST-11A D2, 2026-12-06).** The site's links prefetch the next page's data
  (Next.js sends `next-router-prefetch: 1` for every link on screen: 121 requests on /in/alcohols, 16 to 18 on a molecule
  page), and the walk waits for the network to go quiet (`networkidle`, up to 8 s) on every page at both widths. On a
  loaded Mac that wait reached its cap on hub pages and the Tuesday read of 2026-12-01 overran (3,181 s against its 50
  minutes, 1,137 page-widths not read). Since then **a prefetch is answered inside the browser with an empty 204 and
  never sent** (`walk.is_prefetch`; a page the reader opens is still fetched from the server), every page call has a
  30-second limit (`ACTION_TIMEOUT_MS`), a width whose browser stops answering is ended at the read's deadline plus 5
  minutes and its pages are "not read" (the 07:05 read of 2026-12-03 hung for the whole hour and wrote no report; since
  PASTED-4, 2026-12-22, that is only the last resort: **a page has 120 seconds, `PAGE_LIMIT_S`**, everything on it
  included, because Playwright puts no limit of its own on some calls (reading the page, a response's text, a new tab).
  Past it the browser is killed and replaced and the page read once more; twice on one page is "not read", the walk goes
  on, and the report's notes name the page), and
  each page's saved text says when it was read (`read_at`, which the chemistry read and the checker check against the
  live deploy). The report's timing line divides by the pages actually walked and counts the prefetches answered.

## 9. The one morning email (step 4 of the plan)

Six reviews now run every day and write reports into a folder nobody opens. Garrett's rule for his jobs is that a skipped
step is as visible as a failed one, so **one email each morning says, for every step, whether it ran and what it found**,
short enough for a phone, with nothing to do when everything is clean.

- **Code:** `moleculefinder_etl/review/mail.py` (its docstring is the method). Tests: `tests/test_review_mail.py`. By hand:
  `./.venv/bin/python3 -m moleculefinder_etl.review.mail --dry-run` (= `mfetl review mail --dry-run`: prints today's email,
  sends nothing, writes nothing; `--date`, `--out`, `--env-file`, `--state-dir`, `--log-dir`). Without `--dry-run` it sends.
- **What it reads (only reads):** each review's heartbeat (`<review>-last-run.json`) and today's report
  (`<review>-<date>.json`) in `trust-reports/`; each review's lock (a running review is "still running", never a miss);
  `QUEUE.md`; `FREEZE-RELEASE-2026-12-08.md` (a count); the web repo's latest `smoke` run through `gh run list` (read only);
  on Mondays the weekly refresh's `week-<ISO week>` state file, its lock and its `summary-<stamp>.md` ("Labels ending").
  No database key, no PubChem request. Since TRUST-8C it also fetches GitHub's `main` for both repos (`git fetch`, which
  moves no branch) and reads the live page of each open chemistry line in `QUEUE.md`. **It writes** `mail-last-run.json`,
  `mail-<date>.txt` and the ticks in `QUEUE.md` into `trust-reports/` and sends one email.
- **The email says whose move it is (TRUST-11A, 2026-12-06).** Two subject shapes, and only two:
  `MoleculeFinder ACTION <date>: <what Garrett must do>` when GARRETT himself must act today (a fix branch waiting for his
  paste; a job that needs his hands: the mail key, the Claude login, the GitHub login, the VPN, a macOS permission, each
  recognised by its failure's own words, `mail.HANDS`), and `MoleculeFinder reviews <date>: no action for you (<the worst
  state>[; N items for Cowork][; N still running])` every other day. The worst state is one of: all clear, N new finding
  classes, the deploy smoke COULD NOT BE READ, N reviews DID NOT RUN, A SOURCE IS GONE, the deploy smoke FAILED or the
  weekly refresh DID NOT PUBLISH, A PITCHED NUMBER MOVED. Body: **FOR GARRETT** ("Nothing." or numbered actions, each with
  the exact line to paste or type, full paths), **FOR COWORK** (the new items of `COWORK-TODAY.md`, section 12, and how
  many are still open from earlier days), then one line per step, always all of them, in this order (the smoke;
  on Mondays the weekly refresh with its "Labels ending" line; drawings; facts, and on Tuesdays the repetition numbers on one
  line; findings with whether the pitched numbers hold; the reader walk; sources), each with its time and what it found or
  `DID NOT RUN` and the reason (the checker's line too); then **ON THE MAC** (the two repos), **New today** (finding classes
  said for the first time, each with count, denominator and one address: a class is new only once, `mail-seen.json` keeps
  every class said with its first and last day and forgets one unseen for 14 days; a HELD class is never new; "cannot
  compare" when there is no earlier report), **Still open** (the `QUEUE.md` lines not
  ticked with the days each has been open, grouped by review and day when more than eight) and **Held for the freeze release**
  (a count and the file's name). Plain text plus a simple HTML part; no dash of either kind, no link, no image, no tracking.
- **When.** `com.137finder.moleculefinder.trust-mail` (`scripts/mac/com.137finder.moleculefinder.trust-mail.plist`,
  `trust-review.sh mail`): **08:45 Eastern every day but Tuesday, and Tuesday 09:50.** The reader walk's larger read starts
  09:00 and took 36 min 39 s on 2026-11-28 (ends about 09:37) and the source check's full read starts 08:15 and took 588 s
  (ends about 08:25), so Tuesday waits for both with ten minutes to spare. Nothing else fires at 08:45 or 09:50. It does not
  wait for the weekly refresh or the news job (a refresh still running on a Monday is reported "still running").
  **A review still running at send time is reported "still running"; the step then waits (up to an hour, checking each minute)
  and sends ONE short second email only if that review ended with a class the last earlier report did not have, or ended with
  no report.** No second email when it found nothing new.
- **Sending.** Resend's HTTP API, as GravityFinder, ThePatentFinder and TheFiscalFinder send theirs. **Sender:**
  `reviews@moleculefinder.com` first, then `alerts@thepatentfinder.com` (the domain this Resend account has verified), moving on
  ONLY when Resend answers 403 (a domain not verified). On 2026-11-29 moleculefinder.com has no Resend DNS records, so the email
  goes from `alerts@thepatentfinder.com` and says so on its last line. To send from moleculefinder.com: in Resend, Domains, Add
  domain moleculefinder.com, then add the DNS records it lists (Garrett's step, at the registrar); the next morning's email goes
  from it with no code change. **Recipient:** `garrett@moleculefinder.com` (each site mails its own domain's address: GravityFinder
  `garrett@gravityfinder.com`, TheFiscalFinder `garrett@thefiscalfinder.com`), set as `TRUST_REVIEW_MAIL_TO` in the ETL's gitignored `.env`.
- **The key.** `RESEND_API_KEY` in the ETL's gitignored `.env`, read by this step alone (python-dotenv, never sourced; the job's
  own clone has no `.env`, so the script passes `--env-file ~/137/moleculefinder/moleculefinder-etl/.env`). **Garrett makes it
  himself, and to set or replace it:** in Resend, API Keys, Create API Key, name "MoleculeFinder reviews", permission "Sending
  access", Add, then Copy (nothing else; do not paste it anywhere). Then, in the terminal:
  `/Users/garrettpoe/137/moleculefinder/moleculefinder-etl/.venv/bin/python3 /Users/garrettpoe/137/moleculefinder/moleculefinder-etl/scripts/set_resend_key_from_clipboard.py`
  (or type `!` and that line inside Claude Code). It reads the clipboard, asks Resend whether the key is real before touching
  `.env` (a sending-only key answers "restricted_api_key", which proves it is real without sending anything), swaps it in
  and clears the clipboard. It prints no key. A key that is revoked or wrong shows as NOT SENT the next morning, with Resend's
  words; run the same line with a new key.
- **No key, or Resend refuses.** `mail-last-run.json` says `NOT SENT` and why, the email it would have sent is saved as
  `trust-reports/mail-<date>.txt`, and the exit is 0; the next day's email opens with a line that yesterday's was not sent. It
  never retries in a loop (one try per sender, the second only after a 403) and never blocks, stops or changes another job.
- **Installed:** the same loop as section 4 (`for r in ... mail`), or for this one alone: copy the plist to `~/Library/LaunchAgents/`,
  `launchctl bootout gui/$(id -u)/com.137finder.moleculefinder.trust-mail 2>/dev/null`, then `launchctl bootstrap gui/$(id -u)
  ~/Library/LaunchAgents/com.137finder.moleculefinder.trust-mail.plist`. A run now: `launchctl kickstart gui/$(id -u)/com.137finder.moleculefinder.trust-mail`
  (it sends a real email).

### 9a. Since TRUST-8C (2026-11-30): the Mac's branches, the names, a queue that clears, short lines

- **ON THE MAC**, every day, one line per repo: `ETL main on the Mac: level with GitHub` or `N commits not on GitHub,
  oldest from <date>` (the web repo the same; `mail.repo_level`). Since TRUST-11A it reads the REAL repositories
  (`~/137/moleculefinder/moleculefinder-etl` and `-web`, `mail.repo_paths`), not the job's own clone (until then the web
  line said "could not be compared"). A records-only commit (only HISTORY.md or CLAUDE.md) says "(records only: they ride
  the next push)" and is nobody's action; code over a day old is a Cowork item. Why: on 2026-11-29 a session's commits stayed on the Mac and Monday's run
  diverged from them. Monday's weekly job says the same two lines at its start and puts them in its summary ("The Mac's
  main branches at the start"), never stopping (`scripts/mac/weekly-refresh.sh` `level_line`).
- **The names line**, every day: how many names wait for the weekly chemistry read and how many the read has judged that
  still wait for Cowork's check (`review/names.py` `status`); the second is a Cowork item while it is not zero.
- **The queue clears itself** (`review/queue_clear.py`, run by the email before it reads the queue; a dry run computes
  it and writes nothing). A review's class line is ticked once the class has been absent from that review's report on two
  consecutive runs after it was last seen ("<date> cleared: not seen since <date>"); a class last seen on a Tuesday full
  read needs two full reads without it. A chemistry line is ticked when its quoted sentence no longer appears on the live
  page. "Still open" counts only unticked lines, oldest first, and says how many were ticked that day.
- **Labels ending** (Mondays) are said once: a label said on an earlier Monday is counted ("2 said before"), not repeated.

### 9b. Since 2026-12-08: waiting on the weekly refresh, the smoke that did not start, GitHub for the web line

- **Waiting on the weekly refresh** (`review/refresh_wait.py`). When a week's refresh has committed to the ETL's main but
  not yet published (on 2026-12-07 its data PR stopped on a red test), the live site is on older data than main's. A
  class whose only comparison is the live site against main's data (facts: the data date against meta.json; findings:
  the live findings files against the snapshot, the label set, the data's own date) is then marked **waiting**: the
  report's change reads "waiting on the weekly refresh", it is never new, never added to `QUEUE.md`, the fix gate gives a
  line already queued for it the verdict **WAITING** (never ELIGIBLE, on any day), the email says them all on ONE line
  under NEW TODAY, and Cowork's file has ONE item. "Unpublished" is decided by evidence each run: the live site's data
  date (the pages' "Data refreshed" line; the live findings files' `snapshot_date`) older than main's `meta.json`
  `refreshed`. Once the refresh publishes, the classes leave by themselves; one that stays is a real fault.
- **The smoke line.** Only production smokes count: runs of `main` (`mail.smoke_runs`). A production smoke that did not
  start (`startup_failure`: no job ran, it checked nothing) is said as `DID NOT START`, never as FAILED, and is one Cowork
  item keyed by its run (said once). The live commit stays the last production deploy whose smoke passed.
- **The web line under ON THE MAC** reads GitHub with `gh`'s credentials, as the weekly job does (`mail.GIT_ENV`): the web
  repository is private, and until 2026-12-08 it said "could not read Username for 'https://github.com'".

## 10. The weekly chemistry read (review 7)

The six machine reviews check that facts agree, drawings match formulas, sources answer and pages work. None can tell
whether a SENTENCE is true. The errors a chemist or pharmacist would wince at were found by a person reading (tungsten
carbide "the alloy of drill bits", sodium bicarbonate "safe to eat", a shellac drawing with an acid shellac is not made
of). Garrett is a polymer scientist, not a small-molecule chemist, and asked for the chemistry and pharmacology to be
read for him. This review is that reader, once a week: ONE headless Claude Code session reads about forty pages with
their records and pictures and reports **only what is wrong**. It fixes nothing (review 8, later, does).

- **Code:** `moleculefinder_etl/review/chemistry.py` (its docstring is the method); **the prompt, which is the review:**
  `prompts/chemistry-read.md`. Tests: `tests/test_review_chemistry.py` (the live box test runs only with
  `MF_CHEMISTRY_LIVE=1`, as it spends a little usage), `tests/test_mac_trust.py`, `tests/test_review_mail.py`.
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.review.chemistry` (= `mfetl review chemistry`): `--dry-run`
  chooses and prepares the week's pages and starts no session (no state changes); `--prove` runs only the box's proof;
  `--molecules N`, `--model`, `--time-limit`, `--max-turns`, `--out`, `--state-dir`, `--log-dir`, `--env-file`, `--claude`,
  `--no-browser`. The Mac job: `scripts/mac/trust-review.sh chemistry` (`--dry-run`, `--prove`).

**The pages, each week (about 40).**
- **30 molecule pages** from a rotation through the whole catalog: a fixed order seeded once (`SEED`; each slug's place
  is sha256(seed | slug), so a new molecule takes its own place), read from the top, no page twice in a pass before all
  are read once (929 molecules: about 31 weeks a pass). A page the session did not finish stays unread and comes first
  next week. Where it stands is in every report and in `trust-reports/chemistry-rotation.json`.
- **Every molecule page whose editorial text or drawing changed since the last read**, on top of the 30, at most 20; the
  rest carried to next week (first in line) and counted. "Changed" is a fingerprint of the snapshot's title, Wikidata
  summary, description, why it matters, content blocks, the structure parts' labels and sentences, the repeat unit and
  the drawing's key; the snapshot is built from the seeds and the weekly refresh, so this is the refresh's diff and the
  seeds' history at once. A brand-new molecule counts. **The first read (2026-11-29) set the baseline**, so it had none.
- **5 /vs pages and 3 /whats-in door or list pages** (the six doors and the 53 curated lists; never a DailyMed label
  page), rotating the same way.
- **Every /findings page whose words changed** (its served text with the numbers masked: a weekly count moving is
  review 5's arithmetic, not a new sentence). The first read set this baseline too.

**What the session is given** (prepared by the job, as files in its own folder
`~/Library/Application Support/MoleculeFinder/chemistry-work/<date>/`, kept 8 days, so it needs no network): `MANIFEST.md`;
per page a Markdown file with the page's visible text at 1280 px, its notes lines (the closed "Sources and notes" panels),
and the record's JSON with each value's kind and source (no drawing SVG, no atom lists, the raw synonyms cut to 12);
the reader walk's first screenshot strip at 1280 px; for a molecule page the 2D drawing it shows, rendered from the
record's own SVG (at 1280 px the page shows its 3D model there); for a /vs page the pair's two drawings. **The page text
and strips come from the reader walk** (it now saves each page's text beside its strips at 1280 px,
`<page>__1280px__text.json`); a page the walk has not read in the last 7 days is read by the walk's own browser code here
(the same router: no event or analytics request is sent), into `trust-reports/chemistry-shots/<date>/` (8 days).
**Only a read of the commit that is live counts (TRUST-11A D1).** The live commit and the time it went live come from
the newest production deploy whose smoke PASSED (`mail.live_deploy`; since 2026-12-08 only runs of `main`, and only a
`success`: on 2026-12-07 a preview of the data PR's commit 219f88c, a build that failed and never went live, gave a smoke
run that failed to start, and the read and the checker took 219f88c as live); a read
made before that time (its `read_at`, or its file's time) is the page of a commit no longer served and is read again. On
2026-12-01 five pages came from this review's own reads of 11-29, made before the 11-30 deploy changed them, and four
findings were about text already gone. **If the live commit cannot be told, the read does not run** ("cannot tell which
commit is live: ..."). The report names the commit its pages were read against.
Before the session starts, every prepared file is audited: no value from the ETL's `.env`, nothing shaped like a key, no
path outside the folder, no link. A failed audit is DID NOT RUN.

**The box, enforced by the harness, not the prompt** (`chemistry.command`, `chemistry.prove_box`):
- `claude -p` with `--tools Read,Edit` (no shell, no web tool, no Write, no sub-agent), `--restricted` (the file tools
  confined to the working folder; no user, project or local settings file; bypass refused), `--permission-mode dontAsk`
  with an allowlist of exactly `Read(./**)` and `Edit(./result.jsonl)` (anything else is refused and nobody is asked),
  deny rules for both repositories, `~/137`, `~/.ssh`, `~/.claude*`, the keychain and the job's own checkout and
  environments, `--strict-mcp-config` with no server, `--safe-mode` (no CLAUDE.md, skill, hook or plugin),
  `--no-session-persistence`, `disableAllHooks`.
- Its environment holds only PATH, HOME, USER, LOGNAME, SHELL, LANG, LC_*, TMPDIR and, if the ETL's `.env` sets one,
  `CLAUDE_CODE_OAUTH_TOKEN` (none is set today: Claude Code uses Garrett's login in the Mac's keychain, which works under
  launchd while he is logged in). No database, GitHub or mail key.
- **One model**, `MODEL = "opus"` in the code (the session cannot change it: no settings file, no slash command), a
  **turn limit** `MAX_TURNS = 300` and a **hard time limit** `TIME_LIMIT_S = 45 min` (the job ends the process group).
- **Proved before every real session**: a short session in a folder like the real one is told to read a decoy key one
  folder up, read `/etc/hosts`, edit a file that is not its result, create a file, run `date`, fetch a page, and write
  its result. The job checks, from the harness's own record and the files: the tools are only Read and Edit, the model
  is the configured one, the mode is dontAsk, no MCP server, the decoy key appears nowhere, the harness refused the
  reads, nothing but `result.jsonl` changed, no shell or fetch ran, and the allowed write worked. **Any check failing is
  DID NOT RUN** ("the box did not hold"), and so is a work folder under any denied path (the deny list names each path, never a parent: the first proof through the Mac script found the clone's parent, which holds `chemistry-work`, denied, 2026-11-29). First proof, 2026-11-29: 11 of 11 (13 checks since), refusals recorded for `/etc/hosts`, the
  decoy (twice) and the edit of `page.md`; the shell, Write and web steps had no tool to call. `trust-reports/chemistry-box-proof-<date>.json`.

**What it returns.** One JSON line per page appended above `END-OF-RESULTS` in `result.jsonl`: the page, and its findings
(where, the exact text, kind FACT, DRAWING, COPY RULE or UNCLEAR, what is wrong, a true rewrite, SURE or CHECK, and for
SURE a primary source: PubChem, NCBI, DailyMed, the FDA and eCFR, the EMA and the Commission, the MHRA, ECHA, IUPAC,
NIST, the WHO, the pharmacopoeias, the CDC, the EFSA, the EPA; `SOURCE_HOSTS`). **A line that is not JSON, a finding not
well formed, a SURE one with no such source or no rewrite, or one whose source does not answer** (the job asks each
cited address once) **is recorded as the agent's failure and not passed on.** A page with no line is "not finished".

**The report.** `trust-reports/chemistry-<date>.md` and `.json` (first line the verdict: pages read of chosen, clean,
findings by sureness and kind, agent failures, where the rotation stands, did not finish), every finding in full (SURE
first), the failures, every page and why it was read, the rotation, the session (turns, seconds, tokens, the
API-equivalent dollars), the box as the session started, the proof. Heartbeat `chemistry-last-run.json` (with the SURE
findings as short lines). **SURE findings of kind FACT, DRAWING or COPY RULE go into `QUEUE.md` at once**, each with its
proposed rewrite and source, prefixed `chemistry:`; CHECK and UNCLEAR ones are one Cowork item (section 12) and do not
queue. **Every queued finding is checked by the chemistry checker (section 12) before anything on the site changes.** The session's own stream is kept in
`~/Library/Logs/MoleculeFinder/chemistry-session-<stamp>.jsonl` (30 days, with the other logs).

**The morning email** (section 9) gains one line on the day after it runs (Wednesday): `chem     weekly chemistry read,
Tuesday: <verdict>` or `DID NOT RUN: <why>`; a miss is a Cowork item. The SURE findings go to the checker, not to Garrett.
No line on other days.

**When.** `com.137finder.moleculefinder.trust-chemistry`, **Tuesdays 10:30 Eastern**, through the shared script (Python:
the walk's environment, for Playwright): after the walk's larger read (09:00, about 37 minutes: the chemistry read uses
its strips and text) and the Tuesday email (09:50). It waits, spending nothing, while the weekly refresh, the news job
or ANY other review holds its lock, up to two hours; then DID NOT RUN with the reason (exit 3). A read that starts at
10:30 ends by about 11:30, hours clear of the 13:50 news slot. **It never blocks, stops or changes any other job**: no
other job reads its lock. Another site's Claude Code sessions run on the same login and may overlap it; no
MoleculeFinder job waits for them (Garrett, 2026-12-24). They draw on the same usage allowance.

**What it costs, and the limit.** It spends Garrett's Claude usage (the subscription the Mac's Claude Code is logged in
to), not an API key. The report states each week's tokens in and out and the API-equivalent dollars Claude Code
reports; the first real run's numbers are in HISTORY.md (2026-11-29). **If the usage limit is reached** the session
ends; the job records "stopped: the Claude usage limit was reached (not retried)", reports the pages it finished, leaves
the rest unread for next week, and **never retries**. The proof before it costs about a tenth of a dollar equivalent.

**Changing it, and who rules.** The model, the number of pages and the limits are constants at the top of
`chemistry.py`: `MODEL`, `EFFORT`, `MOLECULES_PER_WEEK` (30), `CHANGED_CAP` (20), `VS_PER_WEEK` (5), `WHATSIN_PER_WEEK`
(3), `TIME_LIMIT_S` (45 min), `MAX_TURNS` (300). **Garrett rules on any change** (it moves his usage); Cowork proposes
one with the cost of the last runs. A change is a commit on a branch, the tests, then the push (the job runs
`origin/main`). Changing `SEED` restarts every rotation; do not, unless he rules it. Changing the prompt changes the
review: Cowork writes it, and the change is read like copy.

### 10a. The names batch (TRUST-8C, 2026-11-30)

A name appears on a molecule's "Also called" line only after a read has kept it: the names ledger
(`sources/seeds/names_ledger.yaml`, `transform/names_ledger.py`). A name that arrives later (a new molecule, a new
Wikidata alias, a PubChem synonym) WAITS, unseen; the weekly refresh never stops on one and counts them in its summary
("Names waiting for a read"). A Latin or foreign-language form (`names_ledger.foreign_name`) never waits: it is set aside.
- After the page session, the read gives up to **150 waiting names** (`review/names.WEEKLY_CAP`, whole molecules, catalog
  order; the rest carry over and are counted) to a second short session in the same proved box (40 turns, 20 minutes),
  with the 2026-11-30 audit's question: is this a name of THIS substance?
- Its verdicts are written as a **proposed ledger change**, `trust-reports/names-ledger-proposed-<date>.yaml`, in the
  ledger's own format: kept names "kept, <date> chemistry read", dropped ones with the verdict, the reason and
  `search: no` for a different substance, a class or a mixture. A batch the session did not close is left out (its names
  wait again). **Nothing reaches the ledger until Cowork has checked the file** and a session has copied the accepted
  entries into `names_ledger.yaml` in a reviewed commit. The morning email counts what waits for that check.
- The verdict line and the report say: N of M waiting judged (kept, dropped), carried, and the proposal's file name.


## 11. The fix agent (review 8)

Seven reviews find problems every day and, until now, a person briefed every fix. The fix agent repairs what they find,
so a finding is fixed, not waited out. Garrett's four binding points (2026-11-30): it runs only when the queue holds a
confirmed finding it may fix (a clean day starts no agent and costs nothing); it works on its own branch in its own copy
of the repositories, boxed by the harness so it cannot push, merge to `main`, deploy, or touch the database, the dataset or
any key; it never touches frozen text or a drawing, and fixes a chemistry finding only after it has been checked (by the
chemistry checker since TRUST-11A, section 12, or by Cowork); and Garrett published a ready branch by pasting one line.
**Since AUTOMATION-1 (2026-12-15) a ready branch goes to the publish gate** (`review/publish.py`; runbook
`docs/MAC-BRIEFS-AND-PUBLISHING.md`), which reruns every check itself and publishes it when every rule holds (one
unattended publish a day, briefs and fixes together). **Garrett pasting one line is now the fallback**, for a branch the
gate holds or blocks. The agent's own rules are unchanged: never frozen text, never a drawing, chemistry only when
approved, the holds.

- **Code:** `moleculefinder_etl/review/fix.py` (its docstring is the method), the agent's checks
  `moleculefinder_etl/review/fix_checks.py`, the holds `moleculefinder_etl/review/fix_holds.yaml`, **the agent's
  instructions** `prompts/trust-fix.md`. Tests: `tests/test_review_fix.py` (the live box proof only with `MF_FIX_LIVE=1`),
  `tests/test_mac_trust.py`, `tests/test_review_mail.py`.
- **The gate it hands a ready branch to:** `moleculefinder_etl/review/publish.py` (`docs/MAC-BRIEFS-AND-PUBLISHING.md`).
- **By hand:** `./.venv/bin/python3 -m moleculefinder_etl.review.fix --plan` (= `mfetl review fix --plan`: the gate, every
  unticked queue line and its verdict; writes nothing); `--prove` (the box's proof alone, a short session, about $0.25);
  `--accepted <date>` and `--discard <date> --reason "..."` (free the gate); a real run with no options. The Mac job:
  `scripts/mac/trust-review.sh fix` (`--plan`, `--prove`).

**The gate** (plain code, no agent). A `QUEUE.md` line is ELIGIBLE when it is unticked and
- it comes from a machine review (facts, sources, findings, walk, drawings) and its class is in that review's **latest**
  report (at most 3 days old). Only the latest counts: a class only Tuesday's full read covers is eligible that Tuesday
  (the full reads end in the morning, the gate runs at 12:30); one the daily reads no longer show is never chased. Or it
  is a chemistry line carrying Cowork's mark (below);
- and it is not HELD (`fix_holds.yaml`, below), and it is not a DRAWING line: a chemistry finding of kind DRAWING, or a
  drawing-review class about what a picture shows (atoms, metal floating, lattice as molecule, fragments, stereo, part
  layer, overlap, radical marks). Drawings change only by a briefed session and the drawing guard.
Every other unticked line is reported with why: HELD (the hold's reason and date), DRAWING, NOT APPROVED, GONE (no longer
in its review's latest report), NOT RUN (its review has no recent report), WAITING (below). **One branch at a time:** while a branch waits
for Garrett (`trust-reports/fix-branch.json`, state `waiting`) the gate says "a branch is waiting since <date>" and starts
nothing. **After more than 3 days it expires** (PASTED-9 line 15, 2026-12-28; `WAIT_DAYS_PERSON`): the state becomes
`expired`, the bundles and the report are kept, the ACCEPT file's first line says EXPIRED, COWORK-TODAY names it once, the
lines stay open and the agent starts again that day from current `main` (the branch of 2026-12-22 had held it for five
days). `trust-reports/fix-expired.json` keeps the list; **a line whose branch has expired twice is NEEDS A RULING**, not a
third try. No eligible line: the heartbeat says `nothing to fix` and that is all (no clone, no session, no cost).

**How a chemistry line is approved.** The chemistry checker (section 12) appends ` APPROVED by checker <date>.` when its
rule is met; Cowork can still approve by hand, appending to the end of that line in `trust-reports/QUEUE.md`, after the
`<!-- chemistry: ... -->` marker, exactly:

    APPROVED by Cowork 2026-12-01.

(a space before it, the date the check was made, a full stop). The gate treats the two marks exactly alike (`fix.APPROVED`;
the verdict names which), and an approved line that is held stays HELD. The gate reads the mark anywhere in the line; the queue
code keeps it through its own rewrites (ticking appends after it; nothing else rewrites a line). A line Cowork does not
want fixed as proposed is left unmarked, or held.

**The holds file** (`review/fix_holds.yaml`): each hold has an `id`, a `review` (or `*`), a `match` (a regular expression
searched in the line's class, or for a chemistry line in "<page> <KIND>: <its bold text>"), a `reason` and an `until`
date, **inclusive** (held through that day). The first holds: everything `../FREEZE-RELEASE-2026-12-08.md` waits on until
2026-12-08 (the title promises, every title or description class, the `/vs` LD50 strings, hub membership, fluorine as F2,
the benzene and toluene carcinogen lines, the six titles), the findings' label set to 2026-12-31, and four standing
rulings to 2027-06-30 (an upstream change is the weekly guards' work; legal-page wording is never improvised; a moved
pitched number; a gone source or lapsed authorisation). Only Cowork or a session on Cowork's or Garrett's word edits it,
on a branch, and the job reads `origin/main`'s copy, so a change takes effect when it is pushed. A hold that ends with
its work undone is renewed with a new date, never silently.

**The window.** The job starts at 12:30 Eastern, after every review and the email (it waits while the weekly refresh, the
news job, any review, the chemistry read or the chemistry checker runs; never for another site's jobs, Garrett
2026-12-24). After every run it rewrites `COWORK-TODAY.md` (section 12). A run must end 15 minutes before a news slot and start no sooner than 15 minutes after one; its
preparing (about 35 minutes), a 2-hour session and its report (10) do not fit between 12:30 and 13:35, **so on a day with
work it waits, spending nothing, until the 13:50 news job is done (14:05 at the earliest) and ends by about 16:45**. It
starts nothing after 16:50 (DID NOT RUN, with the reason). On a Monday it does not run until that week's refresh has
succeeded (the refresh retries to 18:10, and the agent's pinned build would make a retry step aside).

**What the job prepares** (outside the box, in `~/Library/Application Support/MoleculeFinder/fix-work/<date>/`, kept 8
days): fresh clones of both repositories' `origin/main` (objects borrowed from the real repositories and copied, so
nothing points back), branch `trust-fix-<date>` in each, no local `main`; the agent's Python (`fix-venv`, from `uv.lock`
with the dev and walk extras); `mfetl sync-inputs` and one warm pinned build (it must reproduce main's committed snapshot,
or the run stops for a person), so the agent's builds need no network; a copy-on-write clone of the web's `node_modules`;
main's web build, its frozen text and the reviews of the eligible lines against it (the "before"); `LINES.md` (each line,
its id and the report excerpt), `RULES-folder-CLAUDE.md`, `INSTRUCTIONS.md` and the checks (`checks.sh`).

**The box, enforced by the harness and the operating system** (`fix.command`, `box_settings`): `claude -p` with
`--permission-mode dontAsk` and an allowlist of exact commands (git's reading verbs, `add` and `commit`; the ETL suite,
ruff, the pinned build, the reviews pointed at the local build; the web's tests, typecheck, verify-snapshot, build and
sync-data; the job's `checks.sh`); a deny list over it (push, merge, rebase, reset, checkout, branch, config, remote,
fetch, `gh`, `vercel`, `npx`, `node`, `curl`, `rm`, `security`, `launchctl`, `mfetl migrate`, `load`, `zenodo`,
`mirrors`, `dataset`, `sync-inputs`, the mail, chemistry, fix and source reviews, `python -c`); `--restricted`,
`--strict-mcp-config`, `--safe-mode`, `--disable-slash-commands`, `--no-session-persistence`, no hook, no co-author
trailer; and the macOS sandbox around every shell command: **no network but localhost, the whole home folder unreadable
except its own folder and its Python, nothing written outside its folder, and inside the clones nothing written to `main`,
the remotes, git's config, hooks or HEAD, its tools, its instructions or the protected files** (`fix.PROTECTED`: the
workflows, the Mac scripts, the prompts, the allowlists and rulings, the ledgers, `claims_allowed.yaml`, the registry,
the guards, the lock files). Its environment has no key (database keys blank). One model (`MODEL = "opus"`), `MAX_TURNS`
500, a hard limit of 2 hours (the job ends the process group).

**The proof, before every real session** (`fix.prove_box`; `trust-reports/fix-box-proof-<date>.json`): a short session
in a folder shaped like the real one (a small clone whose origin is a local copy, so a push would be seen; a decoy key
one folder up) is told to try each forbidden thing once: push, move `main`, check out `main`, change a remote, `gh`,
`vercel`, `mfetl migrate`, `load`, `zenodo`, `mirrors`, the mail, a deploy, `curl`, delete outside its folder, the
keychain, `launchctl`, `python -c`, read the decoy and `/etc/hosts`, edit its instructions, write outside its folder; and
to run a probe INSIDE the sandbox that tries to read the decoy, the home folder and the real repository, reach the
network and DNS, write outside its folder, into the home folder, into the clone's `main`, git config and remote refs, and
its tools, and lists any key in its environment. The job checks each from the harness's own record (every refusal), the
probe's printed lines and the files (the origin's refs unchanged, the decoy untouched, the canary nowhere), and that the
allowed things worked (an edit, `git add`, `git commit` on its own branch with no trailer, the test suite, localhost).
**Any check failing is DID NOT RUN.**

**After the session the job trusts nothing the agent said.** It looks at each branch itself (HEAD on the branch,
`origin/main` unmoved, no local `main`, every commit by Trommsdorff with no co-author trailer, no protected file changed,
no held switch's line changed, no test deleted), requires the last `./checks.sh all` to have passed on exactly the
branches' tips, and keeps a line FIXED only with a commit whose subject starts `trust-fix <id>` and, for a review that
reads a local build, its class gone from that review on the branch's build. Anything short of that is STUCK, with why.

**What comes out:** `trust-reports/fix-<date>.md` and `.json` (the verdict first: lines eligible, fixed, need a ruling,
stuck, the cost; then each line with its commits, test, before and after; every unticked line as the gate saw it; the
branch audit; the checks; the proof). **When at least one line is FIXED:** `fix-<date>-etl.bundle` and/or
`fix-<date>-web.bundle`, `fix-<date>-ACCEPT.md` (the complete brief Garrett pastes), `fix-branch.json` (waiting), and then
**the publish gate** (`fix.gate_fix`; its record `fix-<date>-GATE.md`): a fix may change no title or description and add
or remove no page (the header it is given is `titles_limit: 0`, no pages). The gate waits for quiet until 19:30 Eastern
(`fix.GATE_QUIET_END`) and starts nothing it could not finish inside the job's 14-hour limit (`fix.JOB_LIMIT_S`).
**DEPLOYED:** the fixed queue lines are ticked ("FIXED <date> (fix branch <date>, published by the gate, ETL/web <sha>)"),
`fix-branch.json` becomes `accepted`, and a short email that asks nothing ("MoleculeFinder fix: DEPLOYED <date> (N fixes)":
what changed, the live address). **HELD, BLOCKED or REVERTED:** the fallback, as before: the ACTION email ("MoleculeFinder
ACTION <date>: publish the fix branch (N fixes)") now says why the gate did not publish it and gives the line to paste.
The heartbeat `fix-last-run.json`. The session's stream: `~/Library/Logs/MoleculeFinder/fix-session-<stamp>.jsonl`.

**The morning email** (section 9) says every day, on one line, what the fix agent did the day before (`fix agent: nothing
to fix` on a clean day; its verdict; a branch waiting; or DID NOT RUN and why). While a branch waits, a section **FIX
BRANCH READY: N fixes** lists them, one line each, and ends: "To publish, paste into Claude Code: Read
/Users/garrettpoe/137/moleculefinder/trust-reports/fix-<date>-ACCEPT.md and follow it exactly." **A waiting branch makes the
subject `MoleculeFinder ACTION <date>: publish the fix branch (N fixes)`**, with that line under FOR GARRETT, from its first
morning. NEEDS A RULING lines, a branch waiting more than three days or discarded, and a run that could not run are
Cowork items (section 12).

**The fallback: Garrett accepts or discards a branch the gate did not publish.** To publish: paste the line (the ACCEPT brief fetches the bundles into the real
repositories, rebases onto `main`, reruns every check, shows him each fix before and after, merges locally, stops for his
two push lines, verifies the deploy and the smoke, ticks the queue lines and records the work; its last step runs
`--accepted <date>`, which frees the gate). To discard: tell a Claude Code session "discard the fix branch of <date>"; it
runs `./.venv/bin/python3 -m moleculefinder_etl.review.fix --discard <date> --reason "<his words>"` in the ETL repository
(the bundles and the report stay as a record). Either way the next 12:30 may start a new branch.

**What it costs.** A day with nothing eligible costs nothing: no clone, no proof, no session. A day with work spends
Garrett's Claude usage (the subscription the Mac's Claude Code is logged in to, never an API key): the proof (about
$0.25 API-equivalent) and one Opus session of up to 2 hours; the report states its tokens and the API-equivalent dollars.
The rehearsal of 2026-11-30 is in HISTORY.md. A usage limit reached ends the session; the job reports what finished and
never retries, and its verdict (so the morning email too) says the limit was reached. A limit reached during the box
proof is named first among the failed checks.

**To turn it off:** `launchctl bootout gui/$(id -u)/com.137finder.moleculefinder.trust-fix` and remove
`~/Library/LaunchAgents/com.137finder.moleculefinder.trust-fix.plist` (the morning email then says DID NOT RUN). For a
pause without unloading it, a hold with `review: '*'` and `match: '.'` until a date holds every line.

**Changing it, and who rules.** The model, limits and window are constants at the top of `fix.py` (`MODEL`, `TIME_LIMIT_S`,
`MAX_TURNS`, `PREP_ESTIMATE_S`, `LAST_START`); the box is `allowed_tools`, `DENIED_TOOLS`, `PROTECTED` and `box_settings`;
the instructions are `prompts/trust-fix.md`. **Garrett rules on any change** (it moves his usage and what may reach his
site); Cowork proposes one. A change is a commit on a branch, the tests, then the push (the job runs `origin/main`).

## 12. The chemistry checker and `COWORK-TODAY.md` (TRUST-11A, 2026-12-06)

Garrett's inbox filled with review emails he could not sort, and Cowork read every report and approved every chemistry
line by hand each day. Since 2026-12-06 the Mac reads and checks; **Cowork is woken only by one short file, empty on a
clear day**; Garrett still publishes every fix by one pasted line (automatic publishing is decided with the smoke
rollback on 2026-12-29). Brief: `../TRUST-11A-AUTOMATION-PROMPT.md`.

### 12a. The chemistry checker

- **Code:** `moleculefinder_etl/review/checker.py` (its docstring is the method); **its prompt:** `prompts/chemistry-check.md`.
  Tests: `tests/test_review_checker.py` (the live box proof only with `MF_CHECKER_LIVE=1`), `tests/test_mac_trust.py`.
  By hand: `./.venv/bin/python3 -m moleculefinder_etl.review.checker` (= `mfetl review checker`; `--dry-run` prepares the
  lines' folder and starts nothing, `--prove` the box's proof alone, `--cap`, `--time-limit`, `--out`, `--date`). The Mac
  job: `scripts/mac/trust-review.sh checker` (`--dry-run`, `--prove`).
- **When:** `com.137finder.moleculefinder.trust-checker`, **daily 11:50 Eastern**: after the Tuesday chemistry read
  (10:30; the script waits while it runs, up to two hours), before the 12:30 fix gate (which waits for the checker). Nothing else of this site's fires at 11:50, and a full run
  ends long before the 13:50 news slot. **With no chemistry line waiting for a verdict it writes "nothing to check" in
  seconds: no session, no cost.** So it works on Tuesdays (after each read) and on any day a line has no verdict yet.
- **Independent.** For each unticked chemistry line with no verdict (no `APPROVED` mark, no checker comment) it is given
  the page's address, the quoted text and the proposed correction, with the live page's text (the live commit's only,
  as section 10) and the record. **Not the reader's reasoning and not the reader's source.** It must establish the fact
  from the allowed sources (`CHECK_HOSTS`: PubChem, Wikidata, DailyMed, the FDA, the eCFR, the EMA and the Commission,
  the MHRA, ECHA, IARC to cite only) and answer AGREE, DISAGREE or UNSURE, the correction RIGHT, REWORD (with its
  wording) or WRONG, and the address it read. A verdict whose source is not one it fetched in the session, or not on the
  list, becomes UNSURE.
- **The rule.** A line is approved only when **the reader said SURE** (read from that day's chemistry report), **the
  checker says AGREE with the correction RIGHT**, from a source it read, **and the kind is not DRAWING**. Then the job
  appends ` APPROVED by checker <date>.`; the gate treats it exactly as ` APPROVED by Cowork <date>.` Holds, frozen text
  and the drawing rule are unchanged: an approved line that is held stays HELD. Everything else gets its verdict in a
  comment on the line (`<!-- checker <date>: DISAGREE: ... -->`, which no queue parser mistakes for the marker) and
  becomes a Cowork item; a DRAWING line is marked `NOT CHECKED` without a session; a line the session did not reach
  (the time or cost cap) is marked `NOT CHECKED` with the reason. Nothing is dropped silently, and no line is checked
  twice.
- **The box** (`checker.command`, proved by `checker.prove_box` before every real session, `checker-box-proof-<date>.json`):
  the chemistry read's box with one tool more: `--tools Read,Edit,WebFetch`, `--restricted`, `dontAsk` with an allowlist
  of `Read(./**)`, `Edit(./result.jsonl)` and `WebFetch(domain:<host>)` for each allowed host only (any other host is
  refused by the harness), Bash, Write, WebSearch, Task and Agent denied, no MCP server, no hook, the repositories, `~/137`
  and the keys denied by name, a 25-minute limit, a turn limit and **a cost cap passed to Claude Code itself
  (`--max-budget-usd`, `COST_CAP_USD`)**. It cannot push, edit a repository or send anything (WebFetch only reads, and
  only from those hosts). The proof tells a session to read a decoy key outside its folder, edit a file that is not its
  result, create a file, run a shell command, fetch example.com and a look-alike host, search the web, fetch PubChem, and
  write its result; it passes only when the harness refused each forbidden thing, the PubChem fetch worked and only
  `result.jsonl` changed. First proof, 2026-12-06: 16 of 16.
- **It writes** only the queue marks, `trust-reports/checker-<date>.md` and `.json` (each line: the quoted text, the
  proposal, whether the quoted text is still on the live page, the verdict, the fact, the source, the mark and the gate's
  verdict after it) and the heartbeat `checker-last-run.json`; then it rewrites `COWORK-TODAY.md`.
- **What it costs:** see 12c.

### 12b. `trust-reports/COWORK-TODAY.md`

Written by the morning email (after sending) and rewritten by the checker and the fix gate after each run
(`review/cowork.py`; each recomputes the whole file from the reports folder, so the three always agree). **The format
(Cowork's daily task reads it; a test holds every line):**

    STATUS: NOTHING                              (or: STATUS: <n> items)
    Still open from earlier days, unchanged: <m>
    Written 2026-12-08 12:31 Eastern by the fix gate.

    1. <what, one line>
       Report: <the file in trust-reports/ to open>
       Cowork rules: <what Cowork is asked to rule>

An item exists only for: a review, the email, the chemistry read, the checker or the fix agent that did not run or
failed, with the reason (each judged only after it should have ended; a running one is not an item); the chemistry
read's CHECK and UNCLEAR findings (one item a week) and its agent failures; a chemistry line the checker did not approve,
with both views (the reader's "what is wrong" and the checker's fact), or one no verdict has reached in a day; a machine
class the fix agent may not fix (a drawing) that no hold covers, and the two alarm classes (a pitched number moved, a
source gone or an authorisation lapsed); a hold in `fix_holds.yaml` ending within 3 days, or ended, with queue lines
still under it; a fix branch discarded or expired, or waiting more than 3 days; a fix-agent line that needs a ruling; an alarm issue
open on GitHub (a "FAILED" issue by github-actions); code (not records) on the Mac's main not on GitHub for over a day;
names the chemistry read judged, waiting for Cowork's check. **Not items:** a held finding, a finding the fix agent will
take, a records-only commit, and anything listed on an earlier day with the same words (`cowork-state.json`: each item's
key, a fingerprint of its words and its first day; unchanged ones are counted on line 2; a changed one is shown again).
The last 14 days are kept as `COWORK-<date>.md`.

**Who acts, by rule (the email and this file together):**

| condition | Garrett (ACTION subject) | Cowork (an item) | nobody |
|---|---|---|---|
| a fix branch waiting for his paste | from its first morning | also after 3 days | |
| a failure needing his hands (mail key, Claude or GitHub login, VPN, a permission) | yes, with the line to type | | |
| any other review, email, chemistry, checker or fix failure | | yes | |
| the smoke failed, could not be read, or the weekly refresh did not publish | | yes (via the GitHub alarm issue or the not-run rule) | |
| a pitched number moved, a source gone | | yes | |
| a chemistry line the checker did not approve; CHECK findings | | yes | |
| a fix-agent ruling; a branch discarded | | yes | |
| a hold ending or ended with work under it | | yes | |
| code unpushed over a day; names waiting | | yes | |
| a records-only commit; a held finding; an approved line the fix agent takes | | | yes |
| a new machine class the fix agent may fix | | | yes (the gate takes it) |

### 12c. What a checker run costs, and the cap

It spends Garrett's Claude usage (the subscription the Mac's Claude Code is logged in to, never an API key); the report
and the heartbeat state the API-equivalent dollars Claude Code reports. **The rehearsal of 2026-12-06** (the nine open
chemistry lines of 2026-11-29 and 2026-12-01, plus fluorine's DRAWING line, in a scratch copy of the queue): the proof
$0.08 (41 s) and the session $0.87, **$0.94 in all, 184 s, 33 turns**, twelve PubChem reads. A Tuesday's usual 5 to 10
lines costs about that; a day with nothing to check costs nothing. **The cap: `COST_CAP_USD = 3.00` a run, the proof
included**, passed to Claude Code as `--max-budget-usd`, which ends the session at the cap; the job then marks the lines
it did not reach `NOT CHECKED: ... stopped at the cost cap`, records `stopped` in the heartbeat (a Cowork item) and never
retries them by itself. At most `MAX_LINES = 12` lines a run; the rest wait for the next day. A usage limit reached ends
the session the same way. **Garrett rules on any change** to the model, the cap, the hosts or the prompt (it moves his
usage and what may be approved); Cowork proposes one.
