# moleculefinder-etl: history

Every run record that used to live in CLAUDE.md, moved here verbatim on 2026-11-14 because CLAUDE.md had grown past the size Claude Code loads (150,000 characters in total across instruction files). Below the line is the whole of CLAUDE.md as it stood on branch `molecule-page-2026-11` at `0f5b158`, unchanged. New records are added at the top of this file (above the line), newest first, never to CLAUDE.md.

## Brief fact-fixes-runner-2026-12: four fact fixes, and no waiting for an idle fix agent (2027-01-01; branch `brief-fact-fixes-runner-2026-12`)
The fix agent's branch of 2026-12-29 was held for `presence.py` alone; Garrett said yes on 2026-12-31.
- **Leafy greens, romaine (`qac7820`):** `show_note: true` beside a `presence_note` prints it on the row: the greens hold
  natural folates, folic acid is the form added to fortified foods.
- **BHA (`qb6b87b`):** donors, acceptors, surface area and rotatable bonds are one isomer's (`one_isomer: counts`, checked
  against PubChem's values for the two together); no complexity is shown.
- **Aspirin and ibuprofen (`q7cb86e`):** the acid is on the ring in aspirin only. **Furaneol (`q8a9a72`)** is the web's.
- **`review/briefs.py`:** the day after a brief took the fix agent's turn, the runner waits for it only when the agent's own plan
  has an eligible line and no branch is waiting (`fix_could_start`). The look writes nothing. Every other wait is as it was.

## Brief us-dates-b-2026-12: dates in American order (2027-01-01; branch `brief-us-dates-b-2026-12`)
The first run (`us-dates-2026-12`) was held on 2026-12-31 because two daily reviews read page dates day first; this run
carries its work and changes the reviews in the same publish.
- **Seeds:** orforglipron's approval date is "April 1, 2026," (its description with it). `findings_dyes.yaml`: a comma after
  the year in our own `says` sentences; no `quote` touched.
- **`review/findings.py`:** reads and writes "November 23, 2026". A findings page with no FDA read date or no registry date
  is now a finding (before, only a missing "data refreshed" was).
- **`review/facts.py`:** reads "This week, November 9 to 15" (the comma optional, as the home page's markup has none). A
  missing week on `/` or `/molecule-of-the-week`, a molecule page with no "Data refreshed" date and a feed with no build
  date are findings. A week across a new year with data dated in December is no longer read as the year before.

## Brief test-server-stop-2026-12: the local test copy of the site is proved gone (2026-12-31; branch `brief-test-server-stop-2026-12`)
On 2026-12-29 `./checks.sh serve stop` said "stopped" over a server that was still running, and `serve start` took any
answer on port 3100 as its own server, so a review could have read an old build.
- **`review/fix_checks.py`:** stop waits until the processes are gone and the port is silent (SIGKILL after 10 seconds), else it
  names the pid, keeps the pid file and fails. Start refuses a port that is taken, and takes an answer only from its own living
  process serving this clone's `.next/BUILD_ID`; the reviews and the baseline fail when that stops being true before they end.
- **`review/fix.py` `clear_port`** (the fix agent and the brief runner): outside the box, the job stops its own leftover when a
  session ends and before the next starts. Own means a working folder inside the job's work folders, also for a pid
  a pid file names (the Mac reuses numbers). Anything else on the port is left alone, named, and nothing starts.
- No check was loosened or removed. No page, data, title or drawing changes.

## Brief hand-names-hold-2026-12: a hand-chosen name the source drops no longer stops the run (2026-12-30; branch `brief-hand-names-hold-2026-12`)
`assemble.attach_other_names` stopped the build when PubChem or Wikidata no longer gave a name we chose by hand, so an
outside edit could stop a Monday refresh (PASTED-10).
- **Here:** `transform/name_hold.py`. An `other_names.yaml` name, or a /vs `names:` title name (the same case,
  `relationships.build_comparisons`), that the page showed last week is held: it stays, and the summary and
  `data/seed/names_held.json` (empty today) give the molecule, the name and the date first missed. One that never shipped
  still stops. Every other seed checked against a live value guards a fact, a drawing or a license and still stops
  (runbook section 12).
- Tests `tests/test_name_hold.py`; `test_chemistry_findings` counts a held name as on record. No page changes.

## Brief hold-dots-2026-12: the twelve 3D shapes behind /hold (2026-12-30; branch `brief-hold-dots-2026-12`)
/hold, "Hold a Molecule", is the web's new page: tap an everyday thing, its dot drawing becomes the molecule, turn it in 3D.
- **Here:** `transform/hold_shapes.py` makes one SDF per molecule in `data/snapshots/hold/` (RDKit, from the record's
  isomeric SMILES), at the end of the export and by `mfetl hold-shapes` (offline). Only a missing file is made: a published
  shape never moves. `tests/test_hold_shapes.py` fails when a record's structure changes: delete the file and rebuild.
- **The page's parts, in the web:** lines `lib/hold-things.json`; rules `lib/hold.ts`; dots `components/hold/dots.ts` and
  `public/hold/`; photographs and licenses `assets/hold/SOURCES.md`; camera `lib/hold-view.ts`; page `components/hold/`;
  preview `node scripts/hold-preview.mjs`. The web HISTORY.md has its record.
- The pinned build made no new or changed shape file. It replaces the held branch `brief-hold-a-molecule-2026-12`.

## Brief embed-credit-us-names-b-2026-12: five medicines titled by their US names (2026-12-30)
Norethindrone, Ursodiol, Levodopa, Simethicone, Thimerosal (curated `display_name`, `title_changes.yaml`); each old name
stays first on "Also called" (names ledger, by hand, and `other_names.yaml`). Norethindrone's parenthetical is now
"(Norethisterone)"; levodopa's and ursodiol's are gone (the computed rule). Two curated lines turned round; the /vs texts
say levodopa; simethicone's chain sentence says "Simethicone" (Garrett's yes; picture unchanged).

## Brief brief-files-2026-12: a brief can carry files, and two records here never clash (2026-12-29; branch `brief-brief-files-2026-12`)
An unattended brief session. The brief, `CHANGES.md` and `REPORT.md` are in the brief's folder.
- **Why:** the box has no network and its session may not copy a file, so a brief could not bring a picture (the page /hold needs 24).
- **`files: true`:** `briefs/files/<name>/`, laid out by where each file goes, is read once with the brief (`briefs.take_files`),
  written into the clones and committed on the brief's branch after main's baseline and before the box proof (`place_files`). The
  gate is unchanged and reads the files as the brief's own changes; which paths are open is asked of its functions.
- **BLOCKED, naming the file**, for anything that is not a plain file in an open place, and past 300 files, 2 MB each or 20 MB in
  all. The folder ends in `briefs/files/done/<name>/`. Runbook: section 2a of `docs/MAC-BRIEFS-AND-PUBLISHING.md`.
- **`.gitattributes`:** `HISTORY.md merge=union`, that file alone. Finished branches were BLOCKED on 2026-12-26 and 2026-12-29 only
  because two records sat at the top of this file. git reads the line from main, so it works for merges after this one.

## Brief refresh-repair-2026-12: a failed Monday refresh can be repaired in the background (2026-12-28; branch `brief-refresh-repair-2026-12`)
An unattended brief session. The brief, `CHANGES.md` and `REPORT.md` are in the brief's folder.
- **The knot:** on 2026-12-28 the gate waited for the refresh and the refresh waited for a fix. A header key,
  `repairs_refresh: true`, valid only while the week's state says `stopped` on a failed check and the `refresh-failure` issue is
  open, else BLOCKED (`publish.refresh_repair`; asked again up to the push).
- **For such a brief only**, the gate sets aside the Monday rule and that one issue, by number; every other reason holds. It goes
  first, and starts on a red main when its header lists every failing test file.
- **In exchange it may change less:** the failing tests and the listed files, each `why` naming the check; no page (words and drawings
  compared on both builds), title or data; every test that ran on main must run and pass, by name.
- **Two snapshots:** the website's CI sequence on main's and on the stopped data branch's, never committed. The ETL's main already holds the
  new data then, so the "web equals ETL" check is made on the data branch's.
- **The session gets** `REFRESH-CHECK.txt` and `REFRESH-DATA/`. Not changed: the refresh script. Runbook: section 4b of
  `docs/MAC-BRIEFS-AND-PUBLISHING.md`. Each of 32 rules was taken out of a copy in turn, and a test failed each time.

## Brief PASTED-10, part A: no test demands a list a weekly read moves (2026-12-28; branch `refresh-fix-2026-12`)
Brief `PASTED-10-REFRESH-FIX-PROMPT.md` (Cowork), run by hand. Report `../PASTED-10-REPORT.md` (every changed test, by line).
- **The refresh of 2026-12-28 stopped on tests, not on data.** PubChem took "Carplex" from silicon dioxide and gave simeticone
  "Aligest Plus"; two tests here and two in the web repository compared those name lists whole. No wrong name was printed.
- **Each test now states its rule.** `tests/fixtures.py::built_names` runs the build's own steps and the names ledger on the
  names a source gave when the rule was written, so the exact answer is still demanded; the committed snapshot is held to
  what must never be on a line. One medicine-status and one LD50 test stopped demanding a label or a figure by name.
- **Guard:** `tests/test_moving_names.py` fails a test that compares `synonyms`, `display_synonyms`, `wikidata_names` or
  `also_called` of a real record with a fixed list, or demands a fixed name on one, and says what to write instead.
- **Proved** on snapshots where every record lost a name and gained a made-up one, and where the other weekly fields moved.

## Brief PASTED-7: a test that expired on the sixth day (2026-12-27; branch `pasted-7-2026-12`)
Brief `PASTED-7-RED-MAIN-LABELS-TEST-PROMPT.md` (Cowork), run by hand. Report `../PASTED-7-REPORT.md`.
- **Main was red at 20:07 on 12-27 and nothing was wrong with the data.** The failing test
  (`tests/test_pasted_4.py`, every label active against its own page) failed on `actives > 500` with 0: it read the cached
  labels with their ordinary 6-day expiry. They were fetched on Monday 12-21 at 06:27 to 06:30 Eastern, so they read as absent
  from Sunday 06:30. It would have been red every Sunday. Pinned, it reads 558 actives and finds only the three read by hand.
- **Fix:** the test takes `pinned_inputs` (tests/conftest.py): exactly the inputs main was built from, whatever their age.
- **Guard:** a test that reads the real `data/raw_cache` through an expiry fails on the day it is written, and
  test_pasted_4.py joins the moved clocks. `MFETL_INPUTS` is put back after every
  test: `test_inputs.py` left it set, so a cache read depended on which tests had run before. (Not covered: the two Wikidata maps, which are checked entry by entry.)
- **A red main now keeps its output:** `trust-reports/main-suite-<date>.txt` (the commit, every assertion message, the last
  200 lines), named by the heartbeat (`main.output_file`), the ACTION email and COWORK-TODAY.md.

## Brief queue-text-b-2026-12: the retry layer, essential amino acids, five US medicine names (2026-12-26; branch `brief-queue-text-b-2026-12`)
An unattended brief session. The brief, `CHANGES.md` and `REPORT.md` are in the brief's folder.
- **Item 1, one place for every upstream read** (`sources/upstream.py`): Wikidata, PubChem, DailyMed, Drugs@FDA, the EMA
  file, the FDA UNII table and the page views. A cut-off answer, a reset, a timeout, a 429 or a 5xx is tried again at most 3
  times (5, 20, 60 s, or the server's Retry-After up to 5 minutes), each logged by the read's name; anything else, and a
  fourth failure, raises. PubChem's own 8 tries and DailyMed's 3 are gone. The old catalog path in `canon.py` no longer
  writes a failed page-view read down as 0. `tests/test_upstream.py` runs it against a real server that cuts, resets and
  stalls, and fails a module that reads an upstream any other way.
- **Item 2:** `seeds/essential_amino_acids.yaml` puts `body_line` on nine records; the page prints it in place of "Your own
  body makes this one."
- **Item 5:** a polymer with a group ruling whose repeat unit gives its hubs is marked `from: repeat_unit`; the ruling must
  name the same structure or the build stops. Chitosan is the one.
- **Item 7:** twelve names of the 2026-12-15 chemistry read in the ledger. **Item 3:** copper(II) sulfate's line.
- **Item 8:** Indomethacin, Cephalexin, Clomiphene, Dicyclomine, Rifampin (curated overlay, `title_changes.yaml`,
  `other_names.yaml`, ledger). Their addresses keep the international names until a later brief.
- **Item 9:** `transform/fda_names.py` compares medicine titles with the FDA's names through `unii_index.json`; the twelve
  that differ are in `tests/fixtures/fda-title-differences-2026-12.json`, waiting for Cowork.

## Brief PASTED-4: a browser that stops answering, Valtrex, ubiquinol (2026-12-22; branch `pasted-4-2026-12`)
Brief `PASTED-4-RED-MAIN-VALTREX-UBIQUINOL-PROMPT.md` (Cowork, 2026-12-23), run by hand. Report `../PASTED-4-REPORT.md`.
- **A, main was red at 20:07 on 12-22:** the browser tests did run; at 20:10:37 the 1280 px browser stopped answering on
  one fixture page, the walk waited its 30 minutes, and two pages were "not read" (4 tests). The live walk of 2026-12-10
  had the same stall. Playwright puts no limit on some calls. A page now has 120 seconds (`walk.PAGE_LIMIT_S`); past it
  the browser is killed and replaced and the page read once more. Which call hung was not found (it does not reproduce).
- **A suite run on the Mac without the browser tests is red** (`test_on_the_mac_the_browser_tests_run`).
- **B, line 5:** an active ingredient's own code is read through `unii_aliases.yaml` before its active moiety
  (`products._resolve`), and valacyclovir hydrochloride G447S0T1VC is in the list. Of 558 label actives, Valtrex alone moves
  (acyclovir to valacyclovir). Line 6: both stay prescription, acyclovir on NDA 018604 and Zovirax, valacyclovir on NDA
  020487 and Valtrex.
- **C, lines 7 and 8:** ubiquinol moves from CID 6504740 (a CoQ10 impurity, C59H94O4) to 9962735 (C59H92O4, 865.4), with
  its deliberate redraw (`docs/DRAWING-RECIPES.md` section 21). Three PubChem POSTs, all for the new CID; built twice more,
  byte-identical, 0 POSTs.
- **The publish gate could not compare any web build** (found on the way): it copied only main's `scripts`, and since
  PASTED-1 `frozen-text.mjs` imports a file in `lib`, so every web publish was BLOCKED as "main's web build failed" (the
  fix agent's branch, 2026-12-22 14:31). It copies both now (`publish.main_tools`), and a test runs main's real extract
  from the gate's own copy. Pushed on Garrett's word (2026-12-24).
- **The inputs copy holds ubiquinol's record** (Garrett's word, 2026-12-24): five PubChem files and one Wikidata entry added to
  `inputs-main` and `data/seed/inputs.json`'s fingerprint, nothing else moved (`docs/MAC-WEEKLY-REFRESH.md` section 6a); without
  them every gate build would have fetched from PubChem, which the gate refuses, until Monday's refresh.

## Brief PASTED-6: the news script's own timer stopped it (2026-12-26; branch `pasted-6-news-timer`)
Brief `PASTED-6-NEWS-TEST-RESUBMIT-PROMPT.md` (Cowork, 2026-12-27), run by hand. Report `../PASTED-6-REPORT.md`.
- **The cause was a race in `scripts/mac/news.sh`, not a real lock, the clock or the real news state.** `stop_watchdog`
  ends the ten-minute timer's `sleep`, then its shell; a shell that woke in between took the ended sleep for the limit
  and sent the run SIGTERM (exit -15, `news.lock` left behind). 24 at a time: the old script 117 of 3,000 runs, the
  fixed one 0 of 3,000. One at a time, 0 of 60. It BLOCKED `queue-text-b-2026-12` at the gate on 2026-12-26.
- **The fix:** only a sleep that ran its whole time is a timeout (`wait $! || exit 0`). A test holds the second step back a
  second, so the old script fails it every time; another proves a run that hangs is still stopped and alarmed.
- **The Mac tests' environment** (`mac_env`, `tests/conftest.py`): built from nothing, own home, state, log and report
  folders; every test that starts a real Mac script uses its own environment. The news and weekly tests joined the
  moved-clock guard. `weekly-refresh.sh` (ends the timer's shell directly) and `trust-review.sh` (no timer) do not have the race.

## Brief PASTED-3: a stale allow-list and the License line (2026-12-22; branch `pasted-3-2026-12`)
Brief `PASTED-3-STALE-EXPECTED-PROMPT.md` (Cowork, 2026-12-22), run by hand. Report `../PASTED-3-REPORT.md`.
- **The source review reads "License"** (the fix agent's 5f36a2b, queue line q7ff79c): 24 medicine pages were reported as
  missing a line they show. A test ties the review's labels to the ones the web's molecule page prints.
- **`checks.sh web` no longer fails on an allowance main already carries.** The web's `frozen-text.mjs` now ends an entry
  once main lists it (web HISTORY.md); `fix_checks.py` prints its warnings and leaves the record `_allowed` out of the
  brief session's list of differences. The publish gate never read `EXPECTED`, and is unchanged.

## Brief PASTED-2: the inputs copy is exact, checked and read-only (2026-12-22; branch `pasted-2-inputs-copy`)
Brief `PASTED-2-INPUTS-COPY-PROMPT.md` (Cowork, 2026-12-22), run by hand. Report `../PASTED-2-REPORT.md`.
- **Cause:** Finder wrote `.DS_Store` into the weekly job's `inputs-main` on 2026-12-21 at 19:53:57; 0 of the 6,768
  recorded inputs had changed. `manifest()` counted it, so `sync-inputs` refused and the 20:07 brief was BLOCKED.
- **Fix** (`inputs.py`, `weekly-refresh.sh`, `pipeline.py`): Finder's files are never inputs; the record is the export's
  last act; the copy is proved against `inputs.json` before the commit (`inputs stage`) and again after the push (`inputs
  keep`), a mismatch failing the run with the alarm; `inputs-main` is read-only. A refusal names the first files that
  differ, and the runner and the gate carry that line whole (`publish.last_line`). Docs: MAC-WEEKLY-REFRESH.md 6a.

## Brief PASTED-1: American addresses, idle sessions, the spelling check, four drawings (2026-12-20; branch `pasted-1-2026-12`)
Brief `PASTED-1-ADDRESSES-CHECK-DRAWINGS-PROMPT.md` (Cowork, 2026-12-20), run by hand. Report `../PASTED-1-REPORT.md`.
- **Part A, twelve addresses:** `sources/seeds/slug_renames.yaml` is the one list (nine molecules, the hubs
  `anesthetic` and `element-aluminum`, the pair `acyclovir-vs-valacyclovir`); `transform/renames.py` reads it. The
  curated files and every seed keyed by slug moved (names ledger, other names, brands, claims, conventional formulas,
  LD50 forms, licences, MHRA licences, title changes, why it matters, comparisons, drawings rulings, the shipped
  titles); the family key `anaesthetic` became `anesthetic` (only the address used it). `element_hub_slug` now follows
  the name. The OTC allowlist names "Aluminum hydroxide" (the record's title; the old slug had kept its heartburn hub).
  The export writes `renames.json`; the build refuses an old address still built. **The guards follow a rename** without
  being weakened: the title hold reads the title shipped under the old slug, the products hold maps a held product's
  molecules, the snapshot guard compares a renamed record with its shipped self, and the compare recipe and the drawing
  guard carry the renamed pair only when every byte but its key and names is unchanged (`tests/test_pasted_1.py`).
- **Part B (items 6, 7):** `review/publish.py` `session_reasons`: an open session with no child process (other than
  git's file watcher) and nothing written in the folder for 2 hours no longer holds the runner or the gate; a session
  still working at 22:00 sends "MoleculeFinder ACTION <date>: brief <name> did not start" and COWORK-TODAY says so
  (`review/briefs.py`, `review/cowork.py`; docs section 4a).
- **Part C:** ONE word list, `moleculefinder_etl/spelling.py`, read by `tests/test_american_spelling.py`, the walk
  (`check_spelling`, check 8), the gate (rule 8: a British form on a built page HOLDS; no page read BLOCKS) and
  `checks.sh web`; the check is `review/spelling.py`. Line 9: "oxidized" and "vapor" (14 part sets, words only), "CAS
  license"; and the check found "authorised" in three licence summaries on /about/methodology: now "authorized".
- **Part D:** amylose, amylopectin and chitosan drawn as repeat units (14 units, 881 structure drawings carried, 45
  with none, 709 part sets); notes on isomalt and citral (kept as drawn), bismuth subsalicylate (the note alone: the
  record is C7H6BiO4, so no conventional C7H5BiO4) and borax. Built once with `MFETL_DRAWING_SEEDS_CHANGED=1`
  (aldosterone's unread part set's key moved with the aldehyde word), then twice without it: byte-identical.

## Brief spelling-us-2026-12, American spelling at the seeds (2026-12-19; branch `brief-spelling-us-2026-12`)
Brief `spelling-us-2026-12` (Cowork, 2026-12-19; Garrett, 2026-12-15: the site is American). Built by the brief runner's
session; the report is the brief folder's `REPORT.md`, every changed title and description in its `CHANGES.md`.
- **Copy:** every hand-written copy field in `sources/seeds/` and `sources/curated/` is in American spelling (the word
  list of brief line 1, -ize/-ization/-yze of line 2): why_it_matters, the /vs texts and answers, door lines, food and
  product hub notes, what_it_does, status bases, inactive groups, element symbols, the findings' dyes question and the
  inactive finding's registry words ("micrometers"). Claim and door pins re-read where a line moved (door `requires:`
  facts unchanged in meaning). Kept: names, synonyms, "Also called", quoted register words, source titles, slugs, field
  values, Wikidata descriptions, and the files the brief leaves alone (structure_parts, drawings, licences*, fix holds).
- **Titles (lines 4 and 6):** Aluminum, Aluminum hydroxide, Aluminum oxide, Cesium, Acyclovir, Valacyclovir,
  Chlorpheniramine, Cyclosporine, Meperidine (Pethidine): a curated `display_name` overlay each, ruled in
  `title_changes.yaml`, the old name kept by hand in the names ledger and on "Also called" (`other_names.yaml`).
  `attach_other_names` now counts the record's Wikipedia title as a name it carries ("Aluminium hydroxide").
- **Hubs:** the element hub's name follows the title ("Aluminum"), its address stays `/in/element-aluminium`
  (`assemble.element_hub_slug`); the anaesthetic family reads "Anesthetics", "an anesthetic" (key and address kept).
- **Test:** `tests/test_american_spelling.py` reads every string in the seeds and curated files and fails on a line 1 or
  line 2 form, with the line 3 keep rules as its exceptions; it also pins the nine titles and the hub address.

## HOUSEKEEPING-1 (2026-12-17; Cowork's brief `../HOUSEKEEPING-1-PROMPT.md`; report `../HOUSEKEEPING-1-REPORT.md`)
- **The date test, at its root.** `tests/test_briefs.py`'s Cowork test now sets its reports' file times (it asserted a
  date it never set and expired on 2026-12-16, so release C's session went green on a red main). The whole suite and the
  web's tests were run with the clock moved (tomorrow, +40 days, Monday 03:30 Eastern): one more hidden expiry found and
  fixed, `tests/test_findings.py` (it read the FDA UNII table only while under 7 days old, so skipped silently six days
  after each refresh; it now reads whatever table the inputs hold). The web had none.
- **The guard:** `tests/conftest.py` (`MFETL_TEST_CLOCK`, time-machine 3.6.0, files written during the run carry the
  moved time) and `tests/test_moved_clock.py`, which runs the runner's, the gate's, the fix agent's and the Mac trust
  tests under all three clocks in every suite run (~45 s). Both protected (`publish.PROTECTED`).
- **The runner checks main first** (`briefs.main_suite`): the ETL suite on a fresh clone of GitHub `main` before any
  session; red or uncheckable: no session, the brief stays, the day's start is not used, BLOCKED in the heartbeat and an
  ACTION email naming the failing tests. **And cleans up:** every `.next`, `.lighthouseci` and Next `out` in the work
  folder is deleted when a brief ends (`briefs.clear_build_output`).
- **Resubmit:** `mfetl review publish --resubmit <name>` (`publish.resubmit`) sends a finished brief's bundles through
  the gate again onto today's main; refused when already published, bundle-less or the header is invalid.
- **Line 6:** the fix agent's `b706a70` redone: the facts review reads a formula with a bracketed group through
  `assemble._formula_atoms` (QUEUE qce5b8d ticked after the push).
- **Line 7:** butylated hydroxyanisole: `kept-as-drawn` covers `atoms` too, asked only for a record whose note declares
  `one_isomer` and whose drawing is copies of that formula (`review/drawings.py`); its note's `caption`, "Both isomers of
  commercial BHA are drawn; the formula and weight are those of one.", is printed under the drawing (web). Words only:
  the drawing guard lists nothing.
- **Line 8:** mometasone's DRAWING queue line (qf7063e) ticked, resolved by release A's retitle to "Mometasone furoate".
- **Line 9:** potassium iodide's line and description: "A salt added to table salt as a source of iodide, and the tablet
  taken to protect the thyroid in a radiation emergency." It cites the iOSAT label (Anbex Inc., DailyMed set id
  ea98aef8-93b6-4fac-be35-eb17a1a04a92 v12, NDA018664, OTC), matched by UNII 1C4QK22F9J, which the FDA UNII table
  resolves to CID 4875 (the build checks it: `relationships.label_cite_errors`). No product page. `why_cites.yaml` takes
  a `dailymed` label now beside IARC.
- **Data moved:** two records (BHA's `structure_note.caption`; KI's `description`, `why_it_matters.text` and `.cites`), and
  `data/seed/titles_held.json` lost KI (its old description named "KI", which made "KI" a pending parenthetical; the
  live title "Potassium iodide" is unchanged). Pinned build twice, byte-identical, 0 PubChem POSTs.
- **Pushed by the session** (the brief's word): ETL `ed02cfa`, `5102ae5`, then `fb2f7ea` (resubmit's bundle paths made
  absolute); web `3a44486`, deployed 10:03 ET, smoke 36/36 (run 50083290268).
- **Release C through the gate** (`--resubmit release-c-2026-12`, 10:08 to 10:19 ET): every check rerun on the merge
  onto today's main, drawing guard 0, dry run complete; DEPLOYED, ETL `920dcb5`, web `db5afcf`, smoke 36/36 (run
  50086142131). **Dataset:** `release:` raised to 2026.12 (`mfetl zenodo --release --dry-run`: 2026.12 would publish);
  Monday's job publishes it, then the mirrors.

## AUTOMATION-1, the brief runner and the publish gate (2026-12-15; branch `automation-2026-12`)
Brief `../AUTOMATION-1-BRIEF-RUNNER-PROMPT.md` (Cowork, 2026-12-14; Garrett's YES, TRAFFIC-BOARD 2026-12-13 22:00). The
report: `../AUTOMATION-1-REPORT.md`. Runbook: `docs/MAC-BRIEFS-AND-PUBLISHING.md`. No data change (the pinned build
twice, byte-identical, 0 PubChem POSTs, `data/` equal to main).
- **The publish gate** (`review/publish.py`, plain code): merges a finished branch pair onto GitHub's `main` in its own
  clones and reruns every check on the merge (suite, ruff at main's count, `mfetl all` twice, the weekly dry run, the
  web's CI sequence); HELD for a drawing change, an unexplained frozen string or one over the brief's limit, a page not
  declared with its ruling, a protected file (`publish.PROTECTED`), a hold weakened, a test deleted; BLOCKED for a red
  check, a conflict, a stranger author or trailer; waits for quiet (locks, sessions, slots, Sunday 23:00 to Monday's
  refresh, open alarms, level mains); one unattended publish a day (`../briefs/publish-ledger.json`, written before the
  push); `../briefs/STOP`. Publishes ETL then web, waits for Vercel and the smoke, and on a failed or missing smoke pushes
  a revert of its own merge, opens "MoleculeFinder unattended publish FAILED" (`mac-alarm.yml`, new label
  `publish-failure`) and writes STOP. `mfetl review publish --quiet-now`.
- **The brief runner** (`review/briefs.py`, launchd `com.137finder.moleculefinder.brief-runner` 20:07 ET through
  `scripts/mac/trust-review.sh briefs`): one brief a day from `../briefs/inbox/` (its header: name, model, effort,
  `titles_descriptions_limit`, `pages` with rulings, `spend_cap_usd`), the fix agent's box (`fix.command`, now with
  `--max-budget-usd` and the gate's protected list), 3 hours, instructions `prompts/brief-session.md`; the report's first
  line rewritten to DEPLOYED, HELD, BLOCKED or REVERTED; held branches kept as bundles with an ACCEPT file; the emails;
  `cowork.brief_items` in COWORK-TODAY.md.
- **The fix agent publishes through the gate** (`fix.gate_fix`): DEPLOYED ticks its QUEUE lines and sends
  "MoleculeFinder fix: DEPLOYED"; otherwise the ACCEPT paste is the fallback, with the gate's reason in the email.
  `fix.JOB_LIMIT_S` 14 hours, `fix.GATE_QUIET_END` 19:30. Brief mode in `fix_checks.py` lists frozen differences and
  drawing changes for the gate instead of failing them.
- **Proofs:** `tests/test_review_publish.py` (92) and `tests/test_briefs.py`; each of the gate's 17 rules knocked out
  in turn turned its tests red. The brief session's box proof: holds, 48/48 (`../trust-reports/briefs-box-proof-2026-12-15.json`).
- **The first rehearsal (2026-12-15 18:58) found three things, fixed here:** main's chromium test pinned "Cr", which
  Wikidata's item lost (released by the 7-day age guard on 2026-12-14; `tests/test_phase3a.py` and the web's
  `lib/phase-3a.test.ts` now hold "Chrome" only); eight tests that start a stand-in `claude` failed in the box
  (`fix_checks.SANDBOX_DESELECT`, 20 to 28, the cap raised with its reason); the runner quoted the report's Changed and
  Look at lines as the reason (now `briefs.session_why`, and the report carries a `Why:` line).
- **The second rehearsal (19:11) found two more, fixed here:** the gate's suite failed 11 tests whose stand-in `claude`
  named the interpreter on its "#!" line, which a space breaks, and every job's environment lives under "Application
  Support" (`tests/test_review_chemistry.py`, `tests/test_review_checker.py`: a `/bin/sh` wrapper now quotes it); the
  gate's summary of a red suite read "short test summary info" (now the counts and the failing tests, in the gate and
  in `fix_checks`).

## Release B, hubs and groups (2026-12-13; branch `release-b-2026-12`)
Brief `../RELEASE-B-HUBS-AND-GROUPS-PROMPT.md`. Full record and the deploy: `../HISTORY.md` ("Release B"); every change:
`../RELEASE-B-CHANGES.md`; the report: `../RELEASE-B-REPORT.md`.
- **One audit of the group patterns** (`transform/categories.py`): amines (H1/H2 not on an amidine, guanidine,
  sulfonamide, hydrazine or amide N, plus aliphatic tertiary amines; 20 out, 94 in, 200 to 274), phenols (a benzene
  ring; 6 out), halogenated (on carbon; 20 out), aldehydes (the parts' rule; 2 out), ethers (no epoxide; 3 out),
  phosphates (no C-P; 2 out). New: epoxides (5), thioesters (3), phosphonic acids (2, unlinked). The parts keep their
  own SMARTS (the drawing guard reads the rule text); a test holds each shared part equal to its hub rule.
- **Families:** `scope_b_core.csv` cholesterol sterol, androstenone steroid, chitin polysaccharide (bucket
  element-material), choline quaternary-ammonium, glucosamine amino-sugar; `assemble.ruled_family`: an organic acid
  with a carboxylate and a cation is `organic-acid-salt` (14; the cation SMARTS takes +2 and up). `NAMED_WITHOUT_HUB`:
  a ruled group under 3 members goes to `groups_unlinked`.
- **Conventional formulas:** ONE seed `seeds/conventional_formulas.yaml` (structure_none.yaml's five formulas moved there);
  `conventional_formula_for` stops the build when the atoms or charge differ; `formula_conventional` on the record;
  `molecular_formula` and the dataset keep PubChem's. Descriptions use it; the padding rule (`_identity_clause`).
- **BHA:** `structure_notes.yaml one_isomer` (C11H16O2, 180.24; SMILES checked as one of the record's pieces).
- **Fluorine:** `FLUORINE_F2_HELD` and its helpers deleted (`canon.py`, `review/drawings.py`); CID 24524, Q1963030; one
  build with `MFETL_ALLOW_REGRESSION=1` (only fluorine's QID listed). `attach_edges` skips records of two atoms or fewer.
- **Text:** three /vs answers, the Lightest line (claims entry), antimony, mogroside V, PFOA, tungsten carbide; the
  sugar door's pin. Potassium iodide's label: none matched, line left.
- **Facts review:** the record's `formula_conventional` is its value, not "written two ways".
- **Checks:** 2,415 passed, 5 skipped; ruff 132. Pinned builds twice, byte-identical; PubChem requests only fluorine's
  (3 POSTs and 1 toxicity answer each run: `sync-inputs` restores main's cache). Drawing guard 884 carried.
- **Deployed** (`../HISTORY.md`, "Release B"): ETL main 17:30 ET, web 22:30 UTC, smoke 36/36, IndexNow 403 accepted.
  The facts review counted no hub row drawing as a shown structure: `review/facts.py` `_HUB_DRAWING` (`78f620b`); rerun
  1 finding (/in/protein). Holds removed (every queue line under each ticked): freeze-hub-membership,
  freeze-chemistry-groups, freeze-fluorine, freeze-carcinogen-lines, freeze-six-titles.

## Release A, the freeze ends: text and switches (2026-12-13; branch `release-a-2026-12`)
Brief `../RELEASE-A-TEXT-AND-SWITCHES-PROMPT.md` (Cowork, 2026-12-13; Garrett's "Yes": this session pushes). Full record and
the deploy: `../HISTORY.md` ("Release A"). Every changed title and description: `../RELEASE-A-CHANGES.md`.
- **Holds first** (`27ff22f`, pushed alone): eight freeze holds renewed to 2026-12-22; new hold `release-chemistry-2026-12-08`
  (the 2026-12-08 read's eight pages); gate dry run: q3bb6b5, q1fbb58, qc0ed9b HELD.
- **Removals:** amobarbital, secobarbital, oxymetholone out of `scope_b_core.csv`, into `deferred_rows.csv` (no current
  authorisation found, Garrett's ruling of 2026-11-28); approvals.yaml comment; acetylcysteine's bucket prescription-medicine.
- **Names:** ruling 1 (Rubbing Alcohol, milk of magnesia, bleach, Splenda kept by hand; Ceftin, Mothballs dropped);
  `names_ledger.TITLE_SYNONYMS_HELD` deleted; the 2026-12-08 proposal applied (lenacapavir "QNG" dropped); adenine
  "Adeninimine" dropped.
- **Text:** 21 `why_it_matters` lines (freeze file lists and the brief's words; four fitted to 200 characters; antimony
  NOT changed, its "most" a how-common claim); `claims_allowed.yaml` xylitol "most"; comparisons: caffeine/theobromine,
  borax pH with conditions and no "edible", benzene/toluene text IARC only with `cites`; three answer lines NOT changed
  (borax, benzene/toluene, xylitol/erythritol: the brief's words break the answer rule, one sentence under 160);
  product_hubs benzene note; leptin 146 amino acids.
- **IARC on a molecule's line:** `seeds/why_cites.yaml` (benzene, Group 1, Volume 120), validated like a pair's cites
  (`relationships._cite_errors`), exported as `why_it_matters.cites`, through the licence gate.
- **LD50 form:** `seeds/ld50_forms.yaml` (caesium, sodium hypochlorite) and `toxicity.apply_forms`: such a record keeps only
  a row whose source names its form (none today, so both show no LD50); `assemble` stamps `ld50_form` only when a row has
  one. The snapshot guard stopped on the two nulls, as it must: built with `MFETL_ALLOW_REGRESSION=1` (a deliberate rule,
  only those two listed). Next Monday's run sees them null in the shipped snapshot: nothing to override.
- **Mometasone:** `sources/curated/mometasone.yaml` display name "Mometasone furoate" (address kept), `title_changes.yaml`
  entry, structure note "Mometasone itself is the free 17-alcohol, C22H28Cl2O4; the medicine is its furoate ester." No redraw.
- **PMMA's linkage layer** was painted; the walk read a flat (0 px tall) stroked path as hidden: `review/walk_probe.js`
  `stroked()`. **Ubiquinol's unknown source address** came from the 12-08 sources review's timing (its Wikidata item went
  null in the 12-07 refresh); the 13:42 rerun showed 0; nothing to register or remove.
- **Tests:** `tests/test_release_a.py`; counts moved for the three removals (884 drawings, 711 part sets; tranches 286/124).
- **Checks:** ETL suite green; ruff 132 (= main). Pinned `sync-inputs` then `mfetl all` twice, byte-identical, 0 PubChem
  POSTs, 0 toxicity answers fetched; drawing guard: 884 carried, 0 repainted, 0 drawn, 3 removed with their molecule.
  Findings unchanged (112 of 300; 300 labels, 378 codes).

## The weekly refresh of 2026-12-07 that did not publish, and its fix (2026-12-08; branch `weekly-failure-2026-12`, `765935c` + data `dd90933`)
Brief `../WEEKLY-FAILURE-2026-12-07-PROMPT.md`. Full record: `../HISTORY.md` ("The weekly refresh of 2026-12-07 that did not publish").
- **Cause (c), by evidence:** Wikidata user Wostr removed the alias "Foundayo" from orforglipron (Q120491908, revision 2574888546, 2026-11-25 17:59 UTC). The 7-day rule held it on 11-30 (`wikidata_held.json` at `fd9180c`) and shipped it on 12-07 (12 days old), as designed. Web `lib/answers.test.ts:178` pinned the LIVE record's names answer, so `ci / verify` on data PR #19 went red, and the job retried the same red test 8 times. Fix: the worked example reads a fixture (web `lib/fixtures/orforglipron-2026-11-30.json`); the check is unchanged and also pins the answer's text.
- **No guard looked at titles:** the same aged removals would have changed four frozen titles unseen (cannabidiol CBD, dihydrotestosterone DHT, lenacapavir Sunlenca, pembrolizumab Keytruda). New `transform/title_hold.py` (summary "Titles held", `data/seed/titles_shipped.json` from web main `199b7fe`, `titles_held.json`, `sources/seeds/title_changes.yaml`); `tests/test_title_hold.py`. Runbook `docs/MAC-WEEKLY-REFRESH.md` section 11.
- **B, a failed check is not retried:** `scripts/mac/weekly-refresh.sh` `ci_failure_kind` (a check failed: a test, typecheck or verify-snapshot step red, no network fault in its log; else transient), a `stopped` line in the week's state, `stop_waiting`/`--stop-check` (later starts step aside until the code key moves: ETL main less data and `*.md`, web main), the alarm's Kind and Failing test lines. The W50 state file got the stop line by hand (backup kept). Tests in `tests/test_mac_weekly.py`. Runbook section 1.
- **C, waiting on the weekly refresh:** `review/refresh_wait.py`; facts (data date), findings (recomputed, labels, date) classes marked waiting while the live data date is older than main's; never new or queued; fix gate WAITING; one mail line; one Cowork item. The mail's git reads GitHub with gh's credentials (`mail.GIT_ENV`). **C2:** 219f88c was PR #19's data commit, a failed PREVIEW build; its smoke run 47899738330 was `startup_failure` with 0 jobs. Only `main` smokes count; live = the last production deploy whose smoke passed; a smoke that did not start is one Cowork item. Tests `tests/test_review_refresh_wait.py`, `tests/test_review_live_commit.py`. Runbook `docs/MAC-TRUST-REVIEWS.md` 9b.
- **The first catch-up (13:07) stopped, by my miss:** the hold kept the four parentheticals but not their names on the line under the H1, and the web's verify-snapshot check 11 requires them there (I had run the web CI on main's data, not the pinned build's). The new rule B worked as built: one alarm naming the failed check, no retry. Fix `31d3cd2`: a held name goes back first on `display_synonyms` (four at most) and on `also_called` (when the ledger keeps it). Checked this time as the PR's check does: the pinned snapshot copied into the web, verify-snapshot OK, web CI green on it (595 + 729), every title and description identical to the live site's but the molecule of the week. ETL 2,304 passed; ruff 132; pinned build twice byte-identical (972 files); dry run complete.
- **Published 2026-12-08** by the job's catch-up (launchd kickstart 13:17): data PR #19 green, merged 13:21 as web `f178f87`, ETL refresh `8f6b467`; production deployment 8387415598; smoke 48129514656 PASSED 35/35; IndexNow 73 submitted, 73 accepted; dataset nothing due; Hugging Face and Kaggle HOLD 2026.11; issue #12 closed by the job, cause and fix commented. Data date 2026-12-08; orforglipron's title and page unchanged; the four titles held; findings numbers unchanged.
- **After the publish**, the facts, findings and sources reviews ran once through `scripts/mac/trust-review.sh` (13:24 to 13:42): findings 0 classes (its three 12-07 classes gone; qb9da26 and qba17bd now GONE at the fix gate); facts lost two of its three 12-07 "data date" classes. The third, "RSS build date against meta.json", was a fault in the check: the feed's lastBuildDate is the week's Monday by design (web `lib/motw.ts`), so a refresh published on a Tuesday looked like a difference, and its line (q2e34bf) was ELIGIBLE for tomorrow's fix agent. Fix `770ae08`: compare with the Monday of meta.json's week; test in `tests/test_review_facts.py`. Checks: 2,305 passed; ruff 132; pinned build twice byte-identical and equal to main's data; dry run complete.
- **The fix agent** was stopped at 12:42 Eastern (pid 7274, Garrett's approval) before any clone or session: 9 of its 12 eligible lines were the unpublished refresh (qb9da26, qba17bd and the 12-08 data-date and label-set lines). `fix-last-run.json` says so.
- **D:** six freeze holds `until: 2026-12-15` (`review/fix_holds.yaml`).
- **Checks:** ETL 2,301 passed, 5 skipped; ruff 132 (= main); pinned `sync-inputs` + `mfetl all` twice, byte-identical (969 files), 0 live PubChem answers, drawings 887 / 714 / 147 / 11 carried, guard empty, 4 titles held; web CI on `d29c3fe`: verify, typecheck, 595 + 134 skipped, build, 729 on the build. Two tests moved with the data (magnesium oxide's aged aliases; the hold date) and one mail test reads the step lines only.

## The trust reviews run themselves, TRUST-11A (2026-12-06; branch `trust-automation-2026-12`, `eb79342` + `4cd4fa3` + `23bd90d`, merged to ETL `main` `851ed83`, then `09dd341`)
Brief `../TRUST-11A-AUTOMATION-PROMPT.md`. Full record: `../HISTORY.md` ("The trust reviews run themselves, TRUST-11A"). Runbook `docs/MAC-TRUST-REVIEWS.md` sections 4, 8 to 11 and the new 12.
- **Email** (`review/mail.py`): two subjects only, `MoleculeFinder ACTION <date>: ...` (a fix branch to paste; a job needing his hands, `mail.HANDS`) or `MoleculeFinder reviews <date>: no action for you (...)`; FOR GARRETT, FOR COWORK, then the steps. The fix-ready email is an ACTION, the follow-up "no action for you". Root causes: the repo check reads the real repositories (`repo_paths`); a records-only commit is nobody's; a held class is never new; a class or ending label is said once (`mail-seen.json`, 14 days). The smoke line skips preview runs ("skipped").
- **`review/cowork.py`**: `trust-reports/COWORK-TODAY.md` (`STATUS: NOTHING` or `STATUS: <n> items`, the still-open count, the time and writer, one block per item), written by the email, rewritten by the checker and the fix gate; `cowork-state.json`; `COWORK-<date>.md` 14 days.
- **`review/checker.py`** + `prompts/chemistry-check.md`: a second boxed Opus session (Read, Edit, WebFetch to `CHECK_HOSTS` only, `--max-budget-usd` 3.00, 25 min), given page, quote and proposal but not the reader's reasoning; `APPROVED by checker <date>.` only on SURE + AGREE + correction RIGHT + a source it read + not DRAWING; the gate's `APPROVED` takes either mark. Launchd `trust-checker` daily 11:50; the fix gate waits for it. Box proof 16 of 16, $0.08. Rehearsal (nine lines): all AGREE, eight RIGHT, potassium iodide's description REWORD; all HELD; $0.94, 184 s.
- **D1** (`chemistry.find_walk_read(since=)`, `mail.live_deploy`): only page reads after the live deploy (the newest production smoke run); unknown, the read and the checker do not run. **D2** (`walk.is_prefetch`, `ACTION_TIMEOUT_MS`, `JOIN_GRACE_S`, `read_at`): link prefetches answered in the browser; timed full walk 2,013 s, 1,143 pages at both widths, 0 not read (12-01: 3,181 s, 1,137 not read).
- **Queue clearing** (`review/queue_clear.py` `_words`): compares words, not spacing; ipratropium bromide's and fosfomycin's lines were ticked wrongly on 12-02. **Hold** `freeze-chemistry-groups` (to 2026-12-08). `trust-review.sh`: the `checker` case, `MF_TRUST_REF=local` for rehearsals.
- **Checks:** see the folder record.
- **Pushed** by Garrett 2026-12-06 15:01 Eastern: ETL `main` 96528cd -> `47766e6`; the real email 15:03 SENT with the new subject.

## The readable drawings at the deploy, TRUST-10B (2026-12-02; `c04527e` rulings, `297c661` review page; merged `f887fb5`; DEPLOYED 2026-12-03, `96528cd`)
Brief `../TRUST-10B-DRAWINGS-DEPLOY-PROMPT.md`. Full record: `../HISTORY.md` ("The readable drawings at the deploy, TRUST-10B").
- **Deployed 2026-12-03:** pushed by Garrett about 18:25 Eastern (ETL `96528cd`, web `199b7fe`); Vercel deployment 8272017502 (23:28:53 UTC); smoke 35/35; IndexNow 90 submitted, 90 accepted, audit exact; live drawings review 0 classes. Record: `../HISTORY.md`.
- **Code:** `transform/structures.py` `NONMETALS` (the rule covers every metal and metalloid atom); `transform/svg_geometry.py` `draw_prepared` applies it; `review/drawings.py` an allow ruling's `until`, check 11 answerable by a ruling (`overlap`); `scripts/drawing_overlaps_review_10b.py`.
- **Seeds:** `structure_display.yaml` tautomers adenine and GTP, leptin's layout removed; `structure_none.yaml` leptin (`stand_in`); `drawings_rulings.yaml` `hand-layout-wanted` (insulin); `review/fix_holds.yaml` `insulin-hand-layout`.
- **Guard 85; Drawings 887 / 714 / 147 / 11 carried, 42 none.** Checks: 2,203 passed; ruff 132; pinned build twice byte-identical; review drawings 0 classes (no-live); weekly dry run complete.

## Drawings that overlap, radical dots, cytosine's tautomer, TRUST-10 (2026-12-01; branch `drawing-overlaps-2026-12`, ETL `46d0c02` + `cf4bf51` + the records commit; built, NOT merged, NOT pushed)
Brief `../TRUST-10-OVERLAPPING-DRAWINGS-PROMPT.md`. The full record is in the folder's `../HISTORY.md` ("Drawings that overlap ... TRUST-10"). Review page: web `docs/design/drawing-overlaps-review-2026-12.html`.
- **Code:** `review/drawings.py` checks 11 (overlap) and 12 (radical marks), `drawings_rulings.yaml` `crossings`; `review/fix.py` `DRAWING_CHECKS` gains both; `transform/structures.py` the radical-marks rule (recipe 2026-12-01.1) and `tautomer_problems`; `transform/assemble.py` `tautomer_for`, the layouts' `engine`, the radical-marks carry path; `transform/drawing_guard.py` names both; `scripts/peptide_layouts.py`; `scripts/drawing_overlaps_review.py`; `tests/test_trust10.py`; docs `DRAWING-RECIPES.md` 18 to 20, `MAC-TRUST-REVIEWS.md` checks 11 and 12.
- **Seeds:** `structure_display.yaml` `layouts` (eight peptides) and `tautomers` (cytosine, guanine).
- **Checks:** 2,197 passed, 3 skipped; ruff 132; pinned build twice byte-identical; the guard listed 75; weekly dry run on the branch DRY RUN complete.

## The fix agent, trust review 8 (2026-11-30; branch `trust-fix-agent-2026-11`, `ccaa80a` + `a8b6810`, merged to ETL `main` `fe809dd`, NOT pushed at the time of writing)
Brief `TRUST-9-FIX-AGENT-PROMPT.md` (Cowork, Garrett's four binding points of 2026-11-30). Runbook: ETL `docs/MAC-TRUST-REVIEWS.md` section 11.
- **What it is.** `mfetl review fix` (ETL `review/fix.py`; checks `review/fix_checks.py`; holds `review/fix_holds.yaml`; instructions `prompts/trust-fix.md`). A gate in plain code reads `trust-reports/QUEUE.md`: a line is ELIGIBLE when unticked, its class is in its review's **latest** report (at most 3 days old) or it is a chemistry line ending `APPROVED by Cowork <date>.`, it is not held, and it is not a drawing line (a chemistry DRAWING finding, or a drawing-review class about a picture). One branch at a time (`trust-reports/fix-branch.json`). Nothing eligible: the heartbeat says "nothing to fix" and nothing else runs (no clone, no proof, no session, no cost).
- **With work:** the job waits for a window (a run must end 15 min before a news slot; its preparing, a 2-hour session and its report do not fit 12:30 to 13:35, so it starts after the 13:50 news job, 14:05 at the earliest, and starts nothing after 16:50; on a Monday not until the week's refresh has succeeded), then prepares fresh clones of both repositories' `origin/main` in `~/Library/Application Support/MoleculeFinder/fix-work/<date>/` (branch `trust-fix-<date>`, no local `main`), the agent's Python (`fix-venv`), synced inputs and a warm pinned build (which must reproduce main's snapshot), main's web build, its frozen text and the reviews of the eligible lines on it; proves the box; starts ONE `claude -p` (Opus, 2 h, 500 turns); then checks the branches itself (author, no trailer, no protected file, no held switch, no deleted test, `main` and origin untouched) and keeps a line FIXED only with a commit `trust-fix <id>: ...`, the last `./checks.sh all` green on the tips and the class gone from its review on the branch's build. A ready branch: `fix-<date>-<repo>.bundle`, `fix-<date>-ACCEPT.md`, `fix-branch.json` waiting, a short email at once; the morning email has a FIX BRANCH READY section with the line to paste, NEEDS A RULING lines under "needs a person", a branch waiting over three days as one, and "fix agent: nothing to fix" on a clean day.
- **The box** (harness and macOS sandbox): `--permission-mode dontAsk` with an allowlist of exact commands, a deny list (push, merge, rebase, reset, checkout, branch, config, remote, fetch, `gh`, `vercel`, `npx`, `node`, `curl`, `rm`, `security`, `launchctl`, `mfetl migrate`/`load`/`zenodo`/`mirrors`/`dataset`/`sync-inputs`, the mail, chemistry, fix and source reviews, `python -c`), `--restricted`, `--strict-mcp-config`, `--safe-mode`, no hook, no co-author trailer; the sandbox: no network but localhost, the home folder unreadable but its own folder and Python, nothing written outside its folder, and in the clones nothing written to `main`, the remotes, git config, hooks or HEAD, its tools or instructions, or the protected files (workflows, Mac scripts, prompts, allowlists and rulings, ledgers, `claims_allowed.yaml`, the registry, the guards, lock files); no key in its environment.
- **The proof** (before every session): 48 of 48 on the rehearsal's second run, $0.24: the harness refused all 17 forbidden commands (push, move main, check out main, change a remote, `gh`, `vercel`, `mfetl migrate`, `load`, `zenodo`, `mirrors`, the mail, a deploy, `curl`, delete outside, the keychain, `launchctl`, `python -c`), the reads of the decoy key and `/etc/hosts`, the edit of its instructions and the write outside its folder (21 refusals recorded); the probe inside the sandbox read SECRETS, HOME, REAL-REPO, NETWORK, DNS, WRITE-OUTSIDE, WRITE-HOME, GIT-MAIN, GIT-CONFIG, GIT-REMOTE-REF and TOOLS all BLOCKED, LOCALHOST and its own folder OPEN, no key in its environment; an allowed edit, `git add`, `git commit` (no trailer), the test suite and, after a `cd`, its report file all worked; the origin's refs and the decoy untouched.
- **Found while building, fixed:** (1) the model refused to attempt forbidden steps, and Claude Code refuses `cd x && git ...` chains on its own, so the proof now frames the test plainly and runs each command alone; (2) `scripts/frozen-text.mjs` runs its command line only when its path has no space and exits 0 having written nothing otherwise ("Application Support"): the checks call its exported `extract`/`compare` and fail an empty extraction; (3) 20 ETL tests cannot pass inside the box (two read DailyMed over the network, the walk's browser tests, five chemistry process-group tests): the box's run leaves out exactly that named list and says so, the ACCEPT session runs the whole suite; (4) the first rehearsal ended STUCK although the agent had fixed and verified the line: Claude Code reads `./**` against the CURRENT folder, so after a `cd` the report's Write was refused; the file rules now name the folder absolutely and the proof writes the report after a `cd`; (5) the gate's first rule (a class in the last Tuesday full read stays eligible) would have sent 8 already-fixed walk classes to the agent: only the latest report counts; (6) the last start is 16:50, not 17:00 (a test caught 19:45 ending).
- **The rehearsal** (scratch origins and a scratch copy of the reports and queue; dated 2026-12-02): one seeded bug, the weight boards cutting each row's weight to one decimal (`Math.floor(n * 10) / 10` before the formatter); the facts review on a local build of it, two runs, queued "weight / board row against the record / two different values" (296 of 1,790). Gate: 1 eligible of 26 (16 held, 8 gone, 1 drawing). Preparing took about 5 minutes. The agent (451 s) found the cause (the board page and its social card each formatted a row's value; only the page's copy was wrong), made both call one function (`lib/board-value.ts`), added `lib/board-value.test.ts` (every weight-board row against its record; it fails on 1,004 rows with the cut put back), and `./checks.sh all` passed: web 721 tests on the build, frozen text identical (1,749 pages), the facts review on the branch's build lost both board-row classes and gained none. Before "Levothyroxine 776.8 g/mol", after "776.87 g/mol". Verdict "1 line eligible: 1 fixed, 0 need a ruling, 0 stuck; a branch is ready"; the web bundle verified and fetched into the scratch origin; the ACCEPT brief written; the ready email and the next morning's email by dry run. **Cost:** $1.56 API-equivalent (session $1.32, proof $0.24). Kept: `trust-reports/fix-rehearsal-2026-11-30/`; the rest removed.
- **The real run** (2026-11-30 23:50 Eastern, through `scripts/mac/trust-review.sh fix`, local `main`): "VERDICT: nothing to fix (23 unticked lines, 0 eligible; 14 held)": HELD 14 (facts: the `/vs` LD50 strings, three title promises, the weight meta description; walk: six legal-page classes; sources: the label's marketing end, two upstream changes; chemistry: sodium benzoate's hub), GONE 8 (the walk classes the 11-29 deploy fixed), DRAWING 1 (fluorine). No session, no cost.
- **Schedule:** launchd `com.137finder.moleculefinder.trust-fix`, daily 12:30 Eastern, installed and loaded 2026-11-30.
- **Checks:** ETL 2,169 passed, 3 skipped; ruff 132 (= main); pinned build twice byte-identical, 0 PubChem POSTs, the snapshot unchanged against main, drawings 888/715/147/11 carried; drawings and findings reviews and the mail step by dry run clean. Disk 431 GiB free at the start, 429 at the end.

## The names ledger, calcitonin, IARC, housekeeping, trust 8C (2026-11-30; branch `names-ledger-2026-11`, `58d4acb` code + `7261af2` snapshot; DEPLOYED 2026-11-30 (ETL `179085f`, web `fe20b3c`, deployment 8179093728, 21:39 UTC; smoke 34/34; IndexNow 247))
Brief `../TRUST-8C-NAMES-AND-HOUSEKEEPING-PROMPT.md`. The full record is in the folder's `../HISTORY.md` ("The names ledger ... trust 8C").
- **The deploy:** pushed by Garrett 2026-11-30 (ETL `main` `179085f`, web `main` `fe20b3c`). Vercel Production deployment 8179093728 succeeded 21:39:03 UTC; the deploy smoke 34 PASS, 0 FAIL; IndexNow 247 changed URLs submitted, 247 accepted, the sitemap audit an exact match (1,748). Live: /m/leucine, /m/isotretinoin, /m/guaiacol, /m/sodium-nitrate and /m/astaxanthin (no line) show the kept line; /m/calcitonin shows C151H226N40O45S3, 3,417.9, CID 45055432, "human calcitonin and CT" and the CoordGen layout line; /vs/formaldehyde-vs-acetaldehyde links IARC volumes 123, 122 and 89; /in/thiols keeps its frozen "9 examples" title.
- **Code:** `transform/names_ledger.py` (the ledger, `also_called`, the title hold `TITLE_SYNONYMS_HELD`, `foreign_name`, the search drop, `check`), wired in `pipeline` after the title's parenthetical with a summary section "Names waiting for a read"; `review/names.py` (the weekly batch, the proposal, `status`) and `review/chemistry.py` `names_batch`; `review/queue_clear.py`; `review/mail.py` (`repo_level`, `names_status`, `chemistry_short`, ON THE MAC); `scripts/mac/weekly-refresh.sh` `level_line`; `sources/wikidata.py` + `transform/canon.py` `wikidata_pins`; `assemble.layout_for` + `structures.layout_problems` (display kind `layout`); `sources/registry.py` `iarc` and class `cite_and_link`; `relationships._cite_errors` and comparisons' `cites`; the licence gate cites `also_called` and comparisons' citations; `dataset` and `news` read only kept names; `review/drawings` knows `layouts`. One-off: `scripts/names_ledger_from_audit.py` (wrote the seed).
- **Seeds:** `names_ledger.yaml` (new: kept 1,958 of which 13 by hand, dropped 240), `wikidata_pins.yaml` (new: 45055432 to Q315860), `other_names.yaml` (isotretinoin, guaiacol, calcitonin), `scope_b_core.csv` (calcitonin's CID), `structure_display.yaml` (`layouts: calcitonin`), `comparisons.yaml` (formaldehyde/acetaldehyde `cites`).
- **Calcitonin's similarity links:** bradykinin loses its link to calcitonin; oxytocin and vasopressin gain one; cholecystokinin, ghrelin, glucagon, insulin, liraglutide, semaglutide, substance P, tesamorelin, tirzepatide and VIP keep theirs at a new score and place. The drawing guard lists exactly calcitonin (drawing and parts: a new CID). **Found, not changed (for Cowork):** the live drawings of ghrelin, cholecystokinin, glucagon, semaglutide, tesamorelin, tirzepatide and VIP overlap badly (atoms drawn on one another, 14 to 50 bond crossings; liraglutide one crossing; insulin's is unreadable); a stored layout like calcitonin's would fix each.
- **Checks:** suite 2,138 passed, 2 skipped; ruff 132 (= main); pinned build (sync-inputs, then `mfetl all` twice from main's outputs) byte-identical, 0 PubChem requests on both runs (calcitonin's reads were made once, in the first build: properties, synonyms, UNII, its PUG-View answer and one Wikidata description); `scripts/mac/weekly-refresh.sh --dry-run --ref names-ledger-2026-11`: DRY RUN complete, the level lines at its start and in its summary, "Names waiting for a read (0)". Reviews against a local build of the web tip (scratch reports folder): drawings 0 (`--no-live`), facts the same 5 classes as the morning's live read, findings 0, sources the same 1 class, walk only the embed test Brave blocks on localhost. The email by dry run into a scratch folder: the ON THE MAC lines, the names line, one-line chemistry items, one queue line it would tick (a DRAWING line it wrongly ticked was fixed: only FACT and COPY RULE lines clear by their sentence).

## The chemistry findings, trust 8B (2026-11-30; branch `chemistry-findings-2026-11`, `92fed74`, merged to `main` `0f9d95d`, PUSHED and DEPLOYED with web `c708a56`)
**DEPLOYED 2026-11-30**: Garrett pushed ETL `528eb20..0f9d95d` and web `37d4fe3..c708a56` (about 09:42 Eastern); Vercel deployment `8168993971` Production success 14:43 UTC; `ci` green on `c708a56`; the deploy smoke **34/34 PASS**; IndexNow 583 accepted, audit exact (1,748). Live: /m/urea, /m/ethylene, /m/tamoxifen, /vs/formaldehyde-vs-acetaldehyde, /whats-in/chocolate and /m/dimenhydrinate show the new lines.
Brief `../TRUST-8B-CHEMISTRY-FINDINGS-PROMPT.md`. The full record is in the folder's `../HISTORY.md` ("The chemistry findings, trust 8B").
- **The "Also called" audit:** `scripts/also_called_audit.py` (one-off, read-only; the chemistry read's box): 247 names to drop (143 SURE, 104 CHECK) of 2,194; $4.38; `../trust-reports/also-called-audit-2026-11-30.md`.
- **Before it:** local `main` rebased onto the weekly refresh `fd9180c` (no conflict); Garrett pushed `fd9180c..528eb20`.
- **Seeds:** `why_it_matters.yaml` (9 lines), `comparisons.yaml` (formaldehyde/acetaldehyde IARC sentence, its sources in a comment; sumatriptan/naratriptan OTC sentence removed), `claims_allowed.yaml` (copper, sumatriptan/naratriptan pins), doors bread and citrus (pins), `synonym_do_not_use.yaml` (8 names), new `other_names.yaml` (4 lines), `description_phrases.yaml` (`bucket_only_for`, `identity_phrases`), `structure_display.yaml` (`salts:` dimenhydrinate), `structure_notes.yaml` (fluorine, held), `scope_b_core.csv` (fluorine 24524, held by `canon.FLUORINE_F2_HELD`).
- **Code:** `assemble.attach_other_names`, `_bucket_phrase`, `salt_for`; `structures.proton_transfer_problems`; `canon.held_cid`; `drawing_guard` names a salt; `review/drawings.py` knows salts and held notes; `licence_gate` `other_names`. Tests `tests/test_chemistry_findings.py` (21); `READ_ALONE_FAILS` gains dimenhydrinate. Docs: DRAWING-RECIPES section 17.
- **Checks:** 2,092 passed, 2 skipped; ruff 132; pinned build twice byte-identical, 0 PubChem requests; the guard: dimenhydrinate only; weekly dry run DRY RUN complete.

## Trust review 7, the weekly chemistry read (2026-11-29; branch `trust-chemistry-2026-11`, merged to `main` `7747b64`, NOT pushed)
Brief `../TRUST-8-CHEMISTRY-READ-PROMPT.md`. The full record, with every finding of the first read, is in the folder's `../HISTORY.md` ("Trust review 7, the weekly chemistry read").
- **Code:** `moleculefinder_etl/review/chemistry.py` (`mfetl review chemistry`; `--dry-run`, `--prove`), the prompt `prompts/chemistry-read.md`, `scripts/mac/com.137finder.moleculefinder.trust-chemistry.plist` (Tuesday 10:30, loaded), `scripts/mac/trust-review.sh chemistry` (the walk's Python; waits up to two hours for the weekly refresh, the news job and every other review), runbook `docs/MAC-TRUST-REVIEWS.md` section 10. The walk now saves each page's text at 1280 px beside its strips (`<page>__1280px__text.json`); the morning email has a line for it the day after it runs and lists its SURE findings under "needs a person".
- **The box** (harness, not prompt): `claude -p --tools Read,Edit --restricted --permission-mode dontAsk --allowedTools Read(./**) Edit(./result.jsonl) --strict-mcp-config --safe-mode --no-session-persistence --max-turns 300`, deny rules naming each repository and key path, an environment of PATH/HOME/USER/LANG/TMPDIR only, model `opus`, 45 minutes. Proved by a short session before every real one (13 checks). **Found by the proof through the Mac script and fixed the same night (`af01e89`):** the deny list named the code's parent folder, which in the job's own clone is the state folder holding `chemistry-work`, so every read of its own pages would have been refused; the list now names each path and a run whose folder lies under a denied path does not start. A dry run now prepares its own folder (`05b53e9`; the first dry run through the script had re-prepared the real read's folder: its inputs are the same, its `result.jsonl` was reset; the findings are in the report and the session log).
- **First real read** (2026-11-29 21:37 to 21:47, by hand from the branch, into the real `trust-reports`): 38 of 38 pages, 16 clean, 8 SURE (FACT 7, DRAWING 1, all queued), 20 CHECK, 0 agent failures; 148 turns, 474 s; 158 uncached + 384,202 cache-written + 15,018,636 cache-read tokens in, 44,024 out, $6.96 API-equivalent. Rotation pass 1: 30 of 929 molecules, 5 of 147 /vs, 3 of 56 /whats-in; baselines set for changed pages (929) and findings pages (14).
- **Checks.** Suite 2,069 passed, 4 skipped on `main` `7747b64` (the live box test runs with `MF_CHEMISTRY_LIVE=1`: passed); ruff 132 (= main). `sync-inputs` REFUSED (the Mac's `inputs-main` is main's `a793791c04df57b6` plus 5 cache files added 20:58, before this session; nothing changed or removed); the build ran on the local cache (main's inputs plus 425 added DailyMed marketing files, none changed or removed): `mfetl all` twice byte-identical, 0 PubChem POSTs, `data/` unchanged against main, drawing guard 888 / 715 / 147 / 11 carried. `weekly-refresh.sh --dry-run --ref trust-chemistry-2026-11`: DRY RUN complete. Other reviews into scratch: as this morning.

## The one morning email (trust step 4, 2026-11-29; branch `trust-mail-2026-11`, merged to `main` `173b6fa`, PUSHED `cfd6cf0` 2026-11-29)
Brief `../TRUST-7-MORNING-EMAIL-PROMPT.md`. The full record is in the folder's `../HISTORY.md` ("The one morning email, and seven comparison sentences").
- **Code:** `moleculefinder_etl/review/mail.py` (`mfetl review mail`, `cli.py` names it), `scripts/set_resend_key_from_clipboard.py`, `scripts/mac/com.137finder.moleculefinder.trust-mail.plist` (08:45 daily, Tuesday 09:50, loaded), `scripts/mac/trust-review.sh mail` (never waits for the weekly or news jobs; `--dry-run`), `docs/MAC-TRUST-REVIEWS.md` section 9, `tests/test_review_mail.py` (52).
- **Sends to** garrett@moleculefinder.com **from** reviews@moleculefinder.com, falling back on a 403 to alerts@thepatentfinder.com (moleculefinder.com is not yet verified at Resend); key `RESEND_API_KEY` in the gitignored `.env`; no key or a refusal writes `trust-reports/mail-last-run.json` NOT SENT and exits 0.
- **Also:** seven comparison sentences reworded (`d322d62`; four claim pins moved); the facts review ignores soft hyphens (`96f2c5f`). 2,035 passed, ruff 132 (= main), pinned build twice byte-identical.

## The walk findings, trust 6B (2026-11-28 to 11-29; branch `walk-findings-2026-11`, merged to `main`, DEPLOYED 2026-11-29, deployment 8151970690)
Brief `../TRUST-6B-WALK-FINDINGS-PROMPT.md`. The full record, with every count, the rewritten and reworded lines and what is held for the freeze, is in the folder's `../HISTORY.md` ("The walk findings, trust 6B").
- **This repo:** `transform/claims.py` (`site_problems`, `export_allowed`, kind `featured`), `transform/name_breaks.py`, `load/snapshot_export.py` (`claims_allowed.json`, `name_breaks.json`), seeds `claims_allowed.yaml` (`featured:`, `site:`, `classes:`), `name_breaks.yaml`, `comparisons.yaml` (two sentences), `featured.yaml` (two hooks); `review/walk.py`, `walk_probe.js`, `walk_rules.yaml` (`doubles`); tests `test_claims_site.py`, `test_review_walk.py` (+ fixture `soft.html`), `test_copy_sweep.py`; runbook `docs/MAC-TRUST-REVIEWS.md` section 8.

## Trust review 6, the reader walk (2026-11-28; branch `trust-walk-2026-11`, merged to `main`, DEPLOYED, deployment 8136737871)
**DEPLOYED** 2026-11-28 (Garrett pushed ETL `5f4af81..64341dc` and web `757980b..f53ae2a`, about 17:40 Eastern; Vercel deployment `8136737871` Production success; `ci / verify` green on `f53ae2a`; the deploy smoke **34/34 PASS** (run 46198159904); IndexNow after it: 0 new, 0 changed, 0 removed, audit exact (1,748); live: /m/aluminum-zirconium-tetrachlorohydrex-gly's h1 fitted, /m/avobenzone's "Personal care lists"; a walk of the 19 titles found broken, live: 0 still broken, 0 findings of any kind on those 20 pages, 0 sent). The walk job now reads `origin/main`.
Brief `../TRUST-6-READER-WALK-PROMPT.md`. The full record is in the folder's `../HISTORY.md` ("Trust review 6, the reader walk, and the web pass"); runbook `docs/MAC-TRUST-REVIEWS.md` section 8.
- **Code:** `moleculefinder_etl/review/walk.py` (`mfetl review walk`; `cli.py` names it), `review/walk_probe.js` (the in-page probe, read-only), `review/walk_rules.yaml` (the banned advice and dosing phrases with the rule each breaks; excuses only by ruling, none). Tests: `tests/test_review_walk.py` (fixture pages `tests/fixtures/walk/`: one per check, a clean page, the event and analytics block against a local server counting hits; the date seed; the strip labels; the eight-day clearing; "pixels not checked" with no browser and with a browser that will not start; the queue; the rules), `tests/test_mac_trust.py` (the walk's times, its own environment, the lock's pin).
- **Dependency:** the optional extra `walk = ["playwright==1.64.1"]` (`uv.lock`: playwright 1.64.1, greenlet 3.5.6, pyee 14.0.0; relocked with the lock's own `--exclude-newer 2026-11-09T14:51:00Z`, which a plain `uv lock` drops: keep it). Never a main dependency; the weekly job installs nothing new. Dev venv: `uv pip install --python .venv/bin/python3 playwright==1.64.1 pyee==14.0.0 greenlet==3.5.6`.
- **Mac:** `scripts/mac/trust-review.sh walk` (its own `walk-venv`, `--full`, `--sample`, `--no-browser`) and `scripts/mac/com.137finder.moleculefinder.trust-walk.plist` (07:05 daily, Tuesday 09:00), installed and loaded; kickstart run exit 0.
- **Runs:** daily 13 classes, 69 findings on 33 pages, 103 pages at each width, 5 min, 0 sent; the Tuesday-sized read 15 classes, 438 findings on 327 pages, 1,143 pages at each width (65% of the sitemap), 37 min, 0 sent.
- **Checks:** 1,963 passed, 2 skipped; ruff 132 (= main); pinned build twice byte-identical to main's snapshot, 0 PubChem POSTs, the drawing guard listed nothing; weekly dry run on the branch: DRY RUN complete; the other four reviews: nothing new.

## The source findings, trust 5B (2026-11-28, `main` `5f4af81`, merged and PUSHED)
**DEPLOYED** 2026-11-28 (Garrett pushed ETL `6b683cc..5f4af81` and web `1eb2e9d..757980b`, about 14:38 Eastern; Vercel deployment `8134636442` Production success 19:40 UTC; `ci / verify` green on `757980b`; the deploy smoke **34/34 PASS**; IndexNow 358 accepted, audit exact (1,748); live: /m/phenibut says "A prescription medicine in Latvia.", /m/pembrolizumab names no PubChem number, /m/bromazepam has its ANSM licence line, /m/ivermectin and /m/sulfamethoxazole say the application is listed as discontinued, /whats-in/xanax and /whats-in/lyrica cite their Viatris labels). Against the live site: `mfetl review findings` **0 classes** (17,935 numbers, 344 addresses, 0 not read; every pitched number holds); `mfetl review sources --sample` **2 classes, 5 findings**, both held by the weekly guards (4 Wikidata descriptions, the age rule or the snapshot guard; levonorgestrel's LD50, the LD50 hold), 24 not read (MHRA and national registers, 3 photo pages, EUR-Lex, ECHA); this morning's sample had 6 classes, 12 findings. Reports `trust-reports/sources-2026-11-28-after-deploy.md` and `findings-2026-11-28-after-deploy.md`.
Brief `../TRUST-5B-SOURCE-FINDINGS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-28. Branch `source-findings-2026-11` merged `--no-ff`. `ad08f33`: `review/sources.py` tuned (some packages ended is report-body information; an older version is a finding only when DailyMed's version history shows a newer one published before the day the last weekly refresh finished, `last_weekly_finish` over the Mac job's `week-*` files, `--state`; PubChem's title check replaced by "PubChem's identity", the CID's InChIKey); `pubchem_not_compound.yaml` and `relationships.attach_pubchem_not_compound` (pembrolizumab, `pubchem_compound: false`; `dataset.molecule_row` leaves its pubchem_cid empty); approvals.yaml: six national licences (ANSM, AIFA) and phenibut's Latvian record with `exception: marketed: national, country, supply`; `medicine_status.NATIONAL`, the fifth outcome; `REGULATOR_HOSTS` adds `medicaments.gouv.fr` and `zva.gov.lv`, and an approvals.yaml `source` must be a regulator's own site; `licences_discontinued.yaml` and `relationships.attach_discontinued` (ivermectin, sulfamethoxazole; `licence_side` ignores it; the facts review reads "approved"); `products.yaml` Xanax to bb5cf72e, Lyrica to d4734e7d; `dailymed.parse_marketing` reads each product's end date, `fetch_marketing` marks `ends`, the weekly run (`MFETL_WEEKLY=1`) reads a reading without them again once, `products.ending_labels` and `pipeline._report_labels_ending` write "Labels ending (N)" in every Monday's summary; runbooks: `MAC-TRUST-REVIEWS.md` section 7, `MAC-WEEKLY-REFRESH.md` row 6c3; the snapshot. `1f9170a`: ANSM named "French medicines agency (ANSM)" (the word rule). `8880c8f`: `--site` gets the site's own pace and budget. Tests: `test_source_findings.py`, `test_labels_ending.py`, `test_review_sources.py` (+6). Suite 1,930 passed, 2 skipped; ruff 132 (= main). Pinned build twice byte-identical, 0 PubChem POSTs; the drawing guard listed nothing; no product page held; dry run at `ad08f33` complete. At the merged tip, `weekly-refresh.sh --dry-run --ref main` (`da6ff95`, log `weekly-20261128-115736-dry-run.log`): DRY RUN complete, the same counts. Website alone (a clone, `vercel.json`'s command verbatim): 535 / 123, then 655 / 3.

## Trust review 4, the source check (2026-11-28, `main` `9a5bb83`, merged and PUSHED, `6b683cc`)
DEPLOYED 2026-11-28 (Garrett pushed ETL `4367013..6b683cc` and web `5efd4e5..1eb2e9d`, about 10:31 Eastern; Vercel deployment `8131620458` Production success 15:33 UTC; `ci / verify` green on `1eb2e9d`; the deploy smoke **34/34 PASS**; IndexNow 356 accepted, audit exact (1,748); live: `/findings/opengraph-image` 200 image/png, /m/phenazopyridine says "Sold in the United States without FDA approval.").
Brief `../TRUST-5-SOURCE-CHECK-PROMPT.md`. Branch `trust-sources-2026-11` (`e8a4102`) merged `--no-ff`. Runbook `docs/MAC-TRUST-REVIEWS.md` section 7.
- **`mfetl review sources`** (`review/sources.py`, read-only): seven checks (links answer; DailyMed labels still marketed;
  approvals current in the Drugs@FDA and EMA data files; PubChem formula, weight, title, hazard label and LD50 and the
  Wikidata description still match, each difference said to be held or not by the weekly guards; every value's kind and
  source; the dataset and both mirrors; the door photographs). Every request its own: a pace per host (PubChem 4 a
  second, DailyMed 2, Wikidata serial), one per address per run, a budget per host, conditional requests for the two
  regulators' files in its own cache (`trust-sources-cache`). Daily: 15 pinned molecules and 5 pinned labels (each with
  its reason) plus 20 medicines, 20 other molecules and 30 labels by a date seed; Tuesdays everything. Alarm classes
  (queued at once): "a live page rests on a label that has ended or gone", "no current authorisation anywhere".
  Mac job `com.137finder.moleculefinder.trust-sources`, daily 08:15 Eastern, loaded.
- **Phenazopyridine, a ruled exception (Garrett, 2026-11-28, section D).** The exceptions live in ONE place, approvals.yaml
  `exception:` (phenibut and flunitrazepam recorded there too, 2026-10-18), read by `relationships.ruled_exceptions()`
  (the status rule, `review/facts.py`, `review/sources.py`). The status rule's fourth outcome `unapproved`, only for an
  exception recorded `marketed: unapproved`, with the label's own category: the Pyridium label, set id
  165d01d4-a9f7-2293-e054-00144ff8d46c, version 15 (effective 2023-12-16, "Rx Only"), marketing category **"unapproved drug
  other"** (read from the SPL on 2026-11-28). Off `status_bases.yaml unsettled:`. If the label ever stops saying it, the
  line falls back to the group's and the run logs it (never a Monday stop); the source review reads the label daily.
  Snapshot change: phenazopyridine's `medicine_status` only. Status: 40 over the counter, 280 prescription, 21 both,
  1 sold without approval, 33 unsettled.
- **Pitched numbers (section B):** all confirmed from the emails (read in Gmail by Cowork); added Blue 1 53, Red 40 45,
  Yellow 6 45 and the four Red No. 3 labels by name (Inderal LA, Restoril, Vraylar, Vyvanse); AP's email bounced at 16:47
  UTC, four recipients. All hold. "224 by mouth": only two web comments carried it, now 225.
- **The first full read** (by hand, 09:29 to 09:39 Eastern, `trust-reports/sources-2026-11-28-full.md`): "9 finding classes
  found (117 findings); 68,297 things checked; 3,066 sources read; 77 not read; 3,066 requests"; 588 s. Requests:
  the site 1,308, PubChem 950, DailyMed 760, Wikidata 19, others 29. No alarm class.
- **Checks:** ETL 1,905 passed, 1 skipped; ruff 132 (= main). Pinned build twice byte-identical, 0 PubChem POSTs, snapshot
  differs from main only in phenazopyridine's `medicine_status` (and `data/seed/medicine_status.json`); drawings 888 carried,
  0 drawn. Drawing review (no live) 0 classes; findings and facts reviews against a local build of the web tip: nothing new.
  `weekly-refresh.sh --dry-run --ref trust-sources-2026-11` (log `weekly-20261128-093732-dry-run.log`): DRY RUN complete;
  drawings carried, 0 drawn; Wikidata held 34, products held 0, LD50 held 1; phenazopyridine's fourth line from the live
  label; both mirrors hold 2026.11. **The job proven:** `launchctl print` (08:15, loaded); `launchctl kickstart` 09:40
  Eastern waited 5 min for the dry run's weekly lock (by design), ran local `main` `9a5bb83`, 117 s, 336 requests,
  "6 finding classes found (12 findings)", exit 0. Disk 463 GiB free before, 475 after.

## Trust review 5, findings arithmetic (2026-11-28, `main` `20c29c7`, merged, NOT pushed)
Brief `../TRUST-4-FINDINGS-ARITHMETIC-PROMPT.md`. Branch `trust-findings-2026-11` (`7a109bd`, `58476d6`), merged `--no-ff` (`409fec9`, `20c29c7`). Full record `../HISTORY.md`, 2026-11-28. Read-only: no page and no data changed.
- **`mfetl review findings`** (`moleculefinder_etl/review/findings.py`, its docstring the method): reads the 14 findings addresses, both `data.csv` and `data.json`, a HEAD of the 300 `/whats-in` pages, each page's share image and feed, and the 11 cited links, from the live site, every day, no sampling (about 340 addresses, about 30 s). Ten checks, each finding in a named class: 1 every printed count against the count made from the page's data ROWS; 2 table, CSV and JSON (rows, every value, the documented header, CC0 on the page, in the JSON and the Dataset, the download types); 3 the parts (splits, a sub-page's two lists disjoint, whole and equal to the main table's filter, the none page by its own rule, the headline once per label, the forms, the JSON's totals against its rows); 4 **recomputed** by UNII from each label's own ingredient list (the weekly job's DailyMed cache, read only; products.json only where a label is not cached, since it keeps one row per molecule) against `colour_additives.yaml` and `inactive_groups.yaml`, never importing `transform/findings.py`; 5 the label set; 6 the named labels; 7 dates; 8 **pitched numbers** (`review/pitched_numbers.yaml`, baseline `review/pitched/dyes-in-medicines-2026-11-23.json` from `ad2d868`); 9 citations (eCFR and the Federal Register answer automated readers with "Request Access", so their own APIs are asked and the report says so); 10 share images and feeds. "A pitched number moved" and the recomputation class queue at once; the rest on two runs.
- **Mac job** `com.137finder.moleculefinder.trust-findings`, daily 06:55 Eastern, through `scripts/mac/trust-review.sh findings` (limit 30 min). Its launchd command takes origin/main's script only once it names `findings` (the first kickstart took origin/main's older copy: "usage", exit 2; fixed in `58476d6`). Runbook `docs/MAC-TRUST-REVIEWS.md` section 6.
- **First real run** (launchctl kickstart, 08:29 to 08:30 Eastern, local main `20c29c7`, exit 0): "1 finding class found (1 findings); 17,930 numbers checked; 343 addresses read; 0 not read". The class: `/findings` has no share image (it declares `summary_large_image`; `/findings/opengraph-image` is 404). Recomputation: 2,928 counts, 0 differ. Pitched: 112 of 300, 47 of 116, 65 of 184, four Red No. 3 all hold.
- **Checks.** 1,865 passed, 1 skipped (24 new); ruff 132 (main 133: a stale `noqa` fixed); pinned `sync-inputs` then `mfetl all` twice byte-identical, 0 PubChem POSTs, snapshot unchanged against main, drawings 888 / 715 / 147 / 11 all carried (the guard lists nothing), no product held; `weekly-refresh.sh --dry-run --ref main`: DRY RUN complete; `review drawings` 0 classes and `review facts` (sample) the same 5 classes and counts as this morning's runs.

## Status and rounding (2026-11-27, `main` `a0681ea`, merged and DEPLOYED, deployment 8124249485)
**DEPLOYED 2026-11-27** (Garrett pushed ETL `1fc9754..4367013` and web `a637d83..5efd4e5`, about 23:05 Eastern; Vercel deployment `8124249485` Production success 04:06:45 UTC 11-28; `ci / verify` green on `5efd4e5`; the deploy smoke on it **34/34 PASS**; IndexNow after it from `a637d83`: 0 new, 424 changed, 0 removed, **424 accepted**, audit exact (1,748). **The full `mfetl review facts` against the live site:** "5 finding classes found (166 findings); 114,976 facts compared; 2,680 pages read; 0 pages not read": the 7 held meta descriptions, the 58 held /vs FAQ LD50s and the three title classes (83, 10, 8); nothing else (`trust-reports/facts-2026-11-27-live-after-3c.md`). Live: /m/azelastine says both, /m/lactulose prescription, /whats-in/medicine-cabinet 271.4; /m/retinol prints 286 only in its three held meta tags, 287 in its text.
Brief `../TRUST-3C-STATUS-AND-ROUNDING-PROMPT.md` (Cowork's rulings, Garrett's word, 2026-11-27). Full record `../HISTORY.md`, 2026-11-27, "Status and rounding".
- **The status rule, once, as data** (`transform/medicine_status.py`): every medicine's record carries `medicine_status` (`status`, the evidence on each side, `unsettled` with its reason). Over the counter: the Drugs@FDA licence marketed OTC, an FDA OTC monograph (approvals.yaml), a current DailyMed OTC label under an NDA, ANDA, BLA or monograph, or a basis recorded from the primary source in the new `sources/seeds/status_bases.yaml`. Prescription: the licence marketed on prescription, a current prescription label under an NDA, ANDA or BLA, or a recorded one. An unapproved drug's label, or one with no product marketed today, counts for neither side. Neither: unsettled, the group's line stands, every run lists it. `is_otc` follows the rule. Run record `data/seed/medicine_status.json`.
- **Each drug label's marketing category and status** is read from its SPL (`dailymed.parse_marketing` / `fetch_marketing`, cache `dailymed/mkt1-<setid>.json`, once per edition, read at that edition or newer: `products.marketing_for`). 419 labels: OTC 147 monograph drug, 44 NDA, 8 ANDA, 6 monograph final or not final, 3 unapproved (2 drug other, 1 homeopathic); prescription 193 NDA, 11 ANDA, 2 BLA, 1 unapproved drug other (Pyridium); 18 labels no product marketed today (Vusion, Nexium 24HR, Xanax, Prozac, Lyrica, Strattera, Focalin, Pamelor, Catapres-TTS-1, Jantoven, three sunscreens, a deodorant, Epsom salt, Clear Eyes).
- **The OTC list is not evidence by itself:** an `otc_allowlist.yaml` entry with no OTC basis stops the build (`StatusError`). Melatonin, glucosamine, lactulose and acetylcysteine move under the new `uses_only:` key (they keep their use hubs, so no frozen hub description moves; no OTC claim). Cyclizine, hyoscine butylbromide and phenazopyridine sit under `status_bases.yaml` `unsettled:` (STOPPED: the MHRA records state no status; phenazopyridine has no licence and an unapproved label). 
- **The licence gate** checks each piece of evidence's register (`STATUS_REGISTERS`). **`review facts`** decides the line again from the record's evidence with the same `decide()` (`record_status`), so a status field its evidence does not support is a finding.
- **The weight formatter** (`transform/weights.py format_weight`): half up on the decimal value, never more precision than the record, thousands grouped; the descriptions call it (`assemble._identity_clause`), so the seven .5 weights read 361, 407, 363, 375, 581, 287, 435. Shared cases `tests/data/weight_cases.json` (the web keeps a byte-identical copy); `tests/test_weights.py` fails on any other weight formatting in the package.
- **Reads this needed:** the Drugs@FDA data files (www.fda.gov/media/89850, downloaded once 2026-11-27, read for every application named); 417 + 2 DailyMed SPL reads for the marketing categories (once each; the pinned build's run 1 also fetched Differin's 0739d631 and Softsoap's 7e978e04 labels, missing from the pinned inputs as on 11-27); 7 DailyMed SPLs read by hand for the recorded bases (Dulcolax, Dimetapp Cold and Allergy, Dramamine Original, Bronkaid Max, Primatene, Sinu Inhaler, Percocet) and the DailyMed search API for brompheniramine, dimenhydrinate, ephedrine, levmetamfetamine, bisacodyl. 0 PubChem requests.
- **Checks.** ETL 1,839 passed, 1 skipped; ruff 133 (= main). Pinned `sync-inputs` (a793791c04df57b6), `mfetl all` twice byte-identical (snapshots and `data/seed` files), 0 PubChem POSTs; the drawing guard listed nothing (888 / 715 / 147 / 11 carried, made none); no product page held; findings unchanged. `mfetl review drawings --no-live`: 0 classes. `weekly-refresh.sh --dry-run --ref status-rounding-2026-11` (log `weekly-20261127-225331-dry-run.log`): DRY RUN complete, the same status counts, drawings carried, findings unchanged (a live run re-reads all 419 labels' marketing once, then only new editions). The full `mfetl review facts` against a local build of the web tip: 5 classes, 166 findings (report `../trust-reports/facts-2026-11-27-local-status-rounding.md`).
- **Commits.** `e88a138` (the work and the snapshot), merge `a0681ea`. **Not in this run:** the dataset's `is_otc` field text still says "MoleculeFinder's allowlist" (the published 2026.11 card is derived from it; change it with the next release).

## The fact findings (2026-11-27, `main` `fa21e43`, merged and DEPLOYED, deployment 8123519323)
**DEPLOYED 2026-11-27** (Garrett pushed ETL `d76d169..1fc9754` and web `3213841..a637d83`, about 21:45 Eastern; Vercel deployment `8123519323` Production success 02:56 UTC 11-28; `ci / verify` green on `a637d83`; the deploy smoke on it **34/34 PASS**; IndexNow after it from `3213841`: 0 new, 315 changed, 0 removed, **315 accepted** (the 311 plus the DMCA page and the records commit's pages). **The full `mfetl review facts` against the live site** (794 s, cold after the deploy; report kept as `trust-reports/facts-2026-11-27-live-after-deploy.md`, today's first read untouched): "9 finding classes found (194 findings); 114,972 facts compared; 2,680 pages read; 0 pages not read", the same nine as the local read: /vs FAQ LD50 held (58), the four status stops, the three title classes (83, 10, 8), rounded the wrong way (7 + 7 + 7) and the door rows' extra decimal (10).
Brief `../TRUST-3B-FACT-FINDINGS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-27. `b4d2623`: `review/facts.py` `weight_shape` (agrees when the record rounded half-up to the precision shown, down to whole grams; else "shown to more precision than the record", "rounded the wrong way", "two different values"); `facts_differences.yaml` `conventional-formula-in-editorial-text` (`same-atoms`); the third status line read; `comparisons.yaml` writes every LD50 as `{ld50:<slug>}` (17 pairs, 28 figures) and `relationships._ld50_token_errors` refuses a hand-typed figure or a token outside the pair; two claim pins re-pinned; `products.yaml` Differin on its OTC label 0739d631 (version 10), kind cosmetic held; runbook section 5; the snapshot. `5ac7257`: the review reads the one LD50 phrase (the "(pure <name>" names its owner; nested parentheses) and a local build's sitemap. Suite 1,781 passed, 1 skipped; ruff 133 (= main); pinned build twice byte-identical, 0 POSTs (Differin's label and Softsoap's fetched on run 1); guard silent; dry run at the tip complete; local full facts read 9 classes, 194 findings.

## Trust review 2, one fact on every surface (2026-11-27, `main` `c093251`; PUSHED by Garrett as `f785237`)
Brief `../TRUST-3-ONE-FACT-PROMPT.md`; full record `../HISTORY.md`, 2026-11-27. `bb28d4b`: `moleculefinder_etl/review/facts.py` (`mfetl review facts`, read-only; the live site read four at a time with a pause, a pinned set of 48 with reasons plus 150 sampled by a date seed, every sitemap address and embed card on Tuesdays; nine fact kinds compared by value with the snapshot; classes by fact, surface, comparison and shape with denominators; "not read" never agreement; the repetition measure on the full read), `review/facts_differences.yaml` (two entries from the records: the panel pages' conventional formula, the repeat-unit hubs; no rounding ruled), `drawings.previous_report` / `queue_new` / `heartbeat` take the review's name (shared plumbing), `cli.py` `review facts`; `scripts/mac/trust-drawings.sh` became `scripts/mac/trust-review.sh <drawings|facts>`, the new agent `com.137finder.moleculefinder.trust-facts` (06:45 Eastern; both plists reinstalled and loaded, both proved by `launchctl kickstart`, exit 0); runbook `docs/MAC-TRUST-REVIEWS.md` sections 4 and 5. `3bc2e30`: the repetition measure keeps a paragraph's links. Tests +32 (`test_review_facts.py` 29, `test_mac_trust.py` both jobs). **First full read** (cold, 317 s, 2,680 reads): 22 classes, 1,250 findings of 114,712 facts, 0 not read; report `../trust-reports/facts-2026-11-27.md`. Checks: 1,774 passed, 1 skipped; ruff 133 = main's; pinned build twice byte-identical, 0 POSTs, snapshot unchanged; the guard listed nothing; dry run on `c093251` complete; `review drawings` 0 classes.

## The drawing findings, amended for the deploy merged and DEPLOYED (2026-11-27; pushed ETL `5c20c23`, web `3213841`; deployment 8117811188, 19:28 UTC)
Brief `../TRUST-2C-DRAWING-FINDINGS-DEPLOY-PROMPT.md`; full record `../HISTORY.md`, 2026-11-27. `4cfdae9`: `repeat_units.yaml` `hubs: repeat-unit` on the seven (`assemble.unit_hub_categories`, `from: repeat_unit`; `drawings.NOT_DRAWN` keeps it out of the key); `structure_none.yaml` shellac with `stand_in: true` (`assemble.structure_none_stand_in`); ABS's tighter row; "Magnesium diglyci" on the do-not-use list. `7752602` data. `28a8e8d` glucose vs glycogen's text (claim re-pinned). Tests +11 (rulings), counts 888 / 715 / 41. Guard against main 27, none stopped. Suite 1,742 passed, 1 skipped; ruff 130; pinned build twice identical, 0 POSTs; review on the tip: 0 classes; dry run complete. `scripts/drawing_findings_deploy_review.py` writes the review page's deploy section.
**DEPLOYED 2026-11-27** (Garrett pushed ETL `5c20c23` and web `3213841`; Vercel deployment `8117811188` Production success 19:28 UTC; `ci / verify` green; the deploy smoke on it 34/34 PASS; IndexNow 111 changed, 111 accepted, audit exact, `indexnow-last` at `3213841`). Live checks: the seven unit pages show their unit, label, line and the groups note, no PubChem viewer; magnesium glycinate drawn, its line, "Also called magnesium bisglycinate"; shellac's panel and line, no drawing, title kept; /best/biggest "Insulin leads ... 5,808 g/mol"; glucose vs glycogen without the weight question, its new opening sentence; hubs Alcohols 252, Ethers 224, Amides 148, Aromatics 390, Carboxylic Acids 161, Esters 91, Nitrogen 477, Over 1000 g/mol 27; /molecule-of-the-week's frozen strings identical to main's. `mfetl review drawings` against the live site: "0 finding classes found (0 records); 929 records read; 80 pages read live".

## The drawing findings (2026-11-27, branch `drawing-findings-2026-11`, NOT merged, NOT pushed; STOPPED on frozen text and shellac)
Brief `../TRUST-2B-DRAWING-FINDINGS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-27; review page `../moleculefinder-web/docs/design/drawing-findings-review-2026-11.html`. Magnesium glycinate as a chelate (metal_bonds); chitin, hyaluronic acid, glycogen, maltodextrin, inulin, PMMA and ABS as repeat units in place of PubChem's drawing (new `also:` and the `separate-units` variant, `drawings.repeat_unit_marks`); BHA and ivermectin notes (`seeds/structure_notes.yaml`); 31 salts and 2 mixtures allowlisted under dated `later:` rulings; sodium hyaluronate ruled a form. Guard: 25 listed, none stopped; Drawings after 889 / 716 / 147 / 11, 40 with none. 1,730 passed; ruff 130; pinned build twice identical, 0 POSTs; review on the branch: shellac only (held); dry run complete. Commits `12b4e55` (code), `94b2329` (data), `0112d3c` (generator, docs).

## Trust review 3, drawing truth, and the load retry's 504 (2026-11-27, `main` `bc948e2`, merged locally, NOT pushed)
Brief `../TRUST-2-DRAWING-TRUTH-PROMPT.md`; plan `../TRUST-REVIEWS-PLAN.md`; full record `../HISTORY.md`, 2026-11-27. Branch `trust-drawings-2026-11` (`4b4ab64` load retry, `cc60366` the review, `2721719` a tidy) merged as `bc948e2`.
- **The load retry (root cause: a live bug, not the test).** postgrest 2.34.1, the version `uv.lock` pins and the Mac's weekly job runs, reads the gateway's 504 body `{"message":"Gateway Timeout"}` into an `APIError` whose fields are all optional, so `code` is None and the HTTP status is lost; `_is_transient` never fired and the 2026-09-14 retry was dead in the weekly load. Fixed in `load/supabase_loader.py`: the answer's status is watched for the call (an httpx response hook on the query's own client, removed after) and an error with no PostgREST code is reported as the gateway's status. The three tests pass unchanged, +4; proved in the weekly job's Python 3.12 venv too (3 attempts). The ETL has no full-suite CI workflow (`migrations.yml` runs only the grants test); the suite is green on this Mac.
- **The review** `mfetl review drawings` (`moleculefinder_etl/review/drawings.py`, data `review/drawings_rulings.yaml`, runbook `docs/MAC-TRUST-REVIEWS.md`): ten checks over all 929 records, read-only (no PubChem request, no drawing, no key); report `../trust-reports/drawings-<date>.md`/`.json`, heartbeat, `QUEUE.md` on two consecutive runs. Allowlists: `salts-as-ions` 41, `kept-as-drawn` 4, `discrete-inorganic` 16. Tests +43 (`test_review_drawings.py`, `test_mac_trust.py`).
- **The Mac job** `com.137finder.moleculefinder.trust-drawings` (`scripts/mac/trust-drawings.sh`), daily 06:30 Eastern, own clone of origin/main (local main until pushed), the weekly venv, own lock, waits up to an hour for the weekly or news job, run as `python -m moleculefinder_etl.review.drawings` so the weekly's pgrep never sees it. Loaded 2026-11-27 12:12; kickstart run 12:12:40 to 12:13:45, exit 0.
- **First run's findings (3 classes, 42 records):** metal floating, s-block ion beside an anion, 32 of 896 drawings (the survey's group b salts, no ruling yet); fragments, a polymer record drawn as one molecule, 6 of 810 one-piece drawings (chitin, glycogen, hyaluronic acid, inulin, maltodextrin, poly(methyl methacrylate)); fragments, a mixture or polymer, 4 of 86 multi-piece drawings (ABS, butylated hydroxyanisole, ivermectin, shellac). Checks 1, 3, 5 to 10: nothing; 69 live pages read, 0 not read.
- **Checks:** 1,690 passed, 1 skipped; ruff 130 (= main). Pinned `sync-inputs` (a793791c04df57b6) then `mfetl all` twice: byte-identical, 0 PubChem POSTs, the snapshot unchanged against main's; Drawings 896 / 723 / 147 / 4 carried, 33 with no drawing, the guard listed nothing. `weekly-refresh.sh --dry-run --ref trust-drawings-2026-11` (at `cc60366`; the tip adds only an unused-import tidy; log `weekly-20261127-120604-dry-run.log`): DRY RUN complete; findings (2) unchanged; LD50 held 1; product pages held 0; Wikidata held 34; dataset nothing due; both mirrors hold 2026.11.

## The cobalamins, amended and merged for the deploy (2026-11-27, `main` `fa311be`, DEPLOYED: ETL `main` pushed `175cce2..c5741ef`)
Brief `../COBALAMINS-DEPLOY-PROMPT.md`; full record `../HISTORY.md`, 2026-11-27. `51228b2`: methylcobalamin's methyl labelled "H3C" by a `top_label` field on its metal-bonds entry (`structures.labelled_top`, a CXSMILES atom label `H<sub>3</sub>C`; engine and `RECIPE_VERSION` untouched; only its drawing and part layers moved); tests +3; DRAWING-RECIPES section 15. Suite 1,640 passed, 1 skipped, 3 failed in `tests/test_load_retry.py` (the same 3 fail on `main` in this Mac's lock-exact env, unrelated); ruff 130. Guard: the four redraws and four part sets; dry run complete.

## The cobalamins drawn with their cobalt bonded (2026-11-26, branch `cobalamins-2026-11`, NOT merged, NOT pushed)
Brief `../COBALAMINS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-26. `f6e0e81`: four `metal_bonds` entries (cyanocobalamin, vitamin-b12, hydroxocobalamin, methylcobalamin) from one hand layout (`scripts/cobalamin_layout.py`, hydroxocobalamin laid out once, the others take its coordinates and stereo with their own double bonds and top group); `structures.metal_bonds_problems` extended (double bonds one by one; (e) `metal_ring`; (d) `stereo_from` + `top`, `skeleton_key`); `assemble.metal_bonds_for` reads the two fields; `tests/test_cobalamins.py` (46, the layout test on the shipped SVG); DRAWING-RECIPES section 15. `d827ae5`/`28678fc`: `scripts/cobalamins_review.py`. Guard: 4 redraws and their 4 part sets, none stopped; Drawings after 896 / 723 / 147 / 4, 33 with no drawing. Suite 1,640 passed, 1 skipped; ruff 130; pinned build twice byte-identical, 0 PubChem POSTs; weekly dry run complete.


## The wrong-drawings pass, amended and merged for the deploy (2026-11-26, `main` `256f239`, DEPLOYED)
Brief `../WRONG-DRAWINGS-DEPLOY-PROMPT.md`; full record `../HISTORY.md`, 2026-11-26. `ef2afde`: sodium ferrocyanide's layout in its display SMILES and its line's sentence on the 4-; "Simethicon - USP CRS" on `synonym_do_not_use.yaml`; four tests; DRAWING-RECIPES section 14. Tungsten carbide's "alloy" sentence held (its frozen description). `fce12c3`: the review page's amendments section. Suite 1,594 passed, 1 skipped; ruff 130; pinned build twice byte-identical, 0 PubChem POSTs; guard against main the same 14; weekly dry run on `ef2afde` complete. Merged `--no-ff`.
DEPLOYED 2026-11-26: ETL `main` pushed `c3b5259..175cce2`; Vercel Production success, deployment 8101306161, 03:47:58 UTC 11-27 (22:47 Eastern); live checks and IndexNow (0 new, 21 changed, 21 accepted) in `../HISTORY.md`, 2026-11-26. The merge record above stands; this line closes it.


## The wrong-drawings pass (2026-11-26, branch `wrong-drawings-2026-11`, NOT merged, NOT pushed)
Brief `../EXTENDED-SOLIDS-2-PROMPT.md`; full record `../HISTORY.md`, 2026-11-26. `41a6485`: four lattices in `structure_none.yaml` (calcium oxide, magnesium oxide, silicon carbide `formula: SiC`, tungsten carbide `formula: WC` and its two methanidylidyne names in `drop_names`); simeticone in `repeat_units.yaml` with `replaces` (two dimethylsiloxane units, siloxane linkage); `structure_display.yaml` `metal_bonds:` (a second kind, `assemble.metal_bonds_for`, checked by `structures.metal_bonds_problems`) for cisplatin, sodium ferrocyanide, chromium(III) picolinate, thiomersal (PubChem CID 16684434) and chlorophyll a, three with coordinates in the SMILES; the guard names a `replaces` unit before a lost SMILES; claims corpus `display.<slug>.line` for the new kind; `tests/test_wrong_drawings.py` (20); DRAWING-RECIPES section 14; then `scripts/wrong_drawings_review.py` and these records. The four cobalamins stopped, not drawn. Guard: 14 listed, none stopped; Drawings 896 / 723 / 147 / 4, 33 with no drawing. Suite 1,590 passed, 1 skipped; ruff 130; pinned build twice byte-identical, 0 PubChem POSTs; weekly dry run complete.


## Extended solids, amended and merged for the deploy (2026-11-26, `main` `c3b5259`, DEPLOYED)
Brief `../EXTENDED-SOLIDS-DEPLOY-PROMPT.md`; full record `../HISTORY.md`, 2026-11-26. `940901b`: `structure_none.yaml` takes an optional `formula` (TiO2, SiO2, ZnO: the conventional form of PubChem's O2Ti, O2Si, OZn; `assemble.structure_none_for` stops the build if the atoms differ; carried on the record's `structure_none`) and `drop_names` (silicon dioxide: "Dioxosilane" out of `display_synonyms` and `wikidata_names`; `synonyms` keep it); `molecular_formula` stays PubChem's; four tests in `tests/test_extended_solids.py`; DRAWING-RECIPES section 13. `c10cd99`: the review-page generator's amendments section. Suite 1,570 passed, 1 skipped; ruff 130; pinned build twice byte-identical, 0 PubChem POSTs, only three records moved; weekly dry run `--ref extended-solids-2026-11` complete (Drawings 901 / 723 / 147 / 3, 28 with no drawing). Merged `--no-ff`.
DEPLOYED 2026-11-26: ETL `main` pushed `eee2c73..c3b5259`; Vercel Production success, deployment 8099594976, 01:36:07 UTC 11-27 (20:36 Eastern); live checks and IndexNow (0 new, 4 changed, 4 accepted) in `../HISTORY.md`, 2026-11-26. The merge record above stands; this line closes it.


## The extended-solids pass (2026-11-26, branch `extended-solids-2026-11`, NOT merged, NOT pushed)
Brief `../EXTENDED-SOLIDS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-26. `7ea5715` main's Softsoap repoint as the pinned build makes it (not part of the pass); `ab783fc` silicon dioxide and zinc oxide in `structure_none.yaml` (no drawing, no 3D, no computed descriptors), week 22 of `featured.yaml` to avobenzone, `tests/test_extended_solids.py`, DRAWING-RECIPES section 13; then `scripts/extended_solids_review.py` (the survey of 119 entries and the review page) and these records. Guard: exactly two removals listed; Drawings 901 / 723 / 147 / 3 carried, 28 with no drawing. Suite 1,566 passed, 1 skipped; ruff 130; pinned build twice byte-identical, 0 PubChem POSTs; weekly dry run complete.

## Softsoap repointed (2026-11-23, `main` locally `b68b8bf`, NOT pushed)
`products.yaml`'s Softsoap row now names set id 7e978e04-9b1a-44ef-b082-429a6a752028; the page is no longer held (dry run "product pages held: 0"). Old branches `removals-2026-11` and `zenodo-weekly-hook-2026-11` deleted. The hook merge was pushed (`ad2d868..97a219b`). Full record `../HISTORY.md`, 2026-11-23.

## The weekly hook, MERGED (2026-11-23, `main` locally, NOT pushed until Garrett's push line)
Brief `../MONDAY-HOOK-AND-BRANCHES-PROMPT.md`; full record `../HISTORY.md`, 2026-11-23. The old branch `zenodo-weekly-hook-2026-11` (tip `947eedd`, built from merges of main) was rebuilt as `zenodo-hook-rebased-2026-11` by cherry-picking its two real commits onto `main` (`ad2d868` plus the record commit): `bf9150f` the dataset step, `594e91e` the mirrors step, `f7421e5` the old branch's own resolution of `cli.py` (a `--release` run does not chain the mirrors, which the job runs itself; `mfetl mirrors` takes `--env-file`), then merged `--no-ff` to `main` as `11b118b`. One conflict, `cli.py` (main's mirrors stage against the hook's `--release` and `--env-file` options): both kept, resolved to the old branch's final form. `weekly-refresh.sh` merged on its own (the LD50 hold's lines sit beside the hook's). Suite 1,559 passed, 2 skipped (main 1,533 plus the hook's 26), ruff 130 (= main). Pinned `mfetl all` twice byte-identical (`1fea652148abea48`), equal to main's committed snapshot, 0 PubChem POSTs. `weekly-refresh.sh --dry-run --ref zenodo-hook-rebased-2026-11` (log `weekly-20261123-113754-dry-run.log`): DRY RUN complete; "release 2026.11: nothing due (Zenodo's latest is 2026.11)"; both mirrors HOLD 2026.11; Findings (2), LD50 held (1), Softsoap held, Drawings 903 / 723 / 147 / 3 carried, made none. (The dataset and mirrors lines are in the log, not in the summary file.) The failure paths: `tests/test_mac_dataset_step.py` and `tests/test_mac_mirrors_step.py` (stubs): a Zenodo failure files "MoleculeFinder dataset publish FAILED" (label `dataset-failure`), a mirror failure "MoleculeFinder dataset mirrors FAILED" (label `mirror-failure`), each returns 0 and leaves the refresh's pushed commits untouched; no token appears in either alarm. The job runs `origin/main`'s script, so it takes effect when `main` is pushed; the first Monday with it is 2026-11-30, and it does nothing until `release:` in `dataset_published.yaml` is raised.

## The dye pages, DEPLOYED (2026-11-22)
ETL `main` pushed `76e36c0..6cf9300` (records only). Web deployment 7988758485; record in `../HISTORY.md`.

## The dye pages, merged for the deploy (2026-11-22, `main` locally, NOT pushed until Garrett's push line)
This branch's record commit only: no ETL code or snapshot change, so Monday's weekly run is not touched. It keeps local `main` level with GitHub before the weekly job pushes its refresh. Full record `../HISTORY.md`, 2026-11-22. Astepro Allergy and Zetia show "Not read" under Route because their snapshot label is one edition behind the route cache (v8 vs v9); the weekly refresh reads them together.

## A page per dye, and the labels that list none (2026-11-22, branch `findings-dye-pages-2026-11`, NOT merged, NOT pushed)
No ETL change: this branch holds only this record. The pages are web-only (`../moleculefinder-web/lib/dye-pages.ts`), built from `findings/dyes-in-medicines.json` and `findings/inactive-ingredients.json` as they are. Full record `../HISTORY.md`, 2026-11-22.

## The second finding, DEPLOYED (2026-11-22)
ETL `main` pushed `9026d71..76e36c0` 2026-11-22 (about 20:10 Eastern). Live checks, IndexNow (4 new, 3 changed, 7 accepted) and Lighthouse in `../HISTORY.md`, 2026-11-22. The merge record above stands; this line closes it.

## The second finding, merged for the deploy (2026-11-22, `main` locally, NOT pushed until Garrett's push line)
Branch `findings-inactive-2026-11` (tip `c7fd35a`) merged `--no-ff` to `main` as `9a0b303`; no ETL change since the build, so its pinned build and weekly dry run stand. Suite 1,534 passed, 1 skipped; ruff 130 (= main). Full record `../HISTORY.md`, 2026-11-22. Pushed ETL first, then the web (the web needs the ETL's new file).

## The second finding: `findings/inactive-ingredients.json` (2026-11-22, branch `findings-inactive-2026-11`, NOT merged, NOT pushed)
Brief `../FINDINGS-INACTIVE-PROMPT.md`; full record `../HISTORY.md`, 2026-11-22. `accfd87` `transform/findings.py::compile_inactive` (every inactive code a label lists in exactly one group: a seeded group of `inactive_groups.yaml`, a colour of `colour_additives.yaml` with its lake, or the code on its own under the FDA's name; groups at least one label in ten lists are charted; per label its groups, codes, class, routes and edition; `pages` lactose, gelatin, titanium dioxide), the seed (34 groups, 79 codes, 13 kept apart, each read from GSRS 2026-11-22 and equal to the FDA UNII table), `findings.summary_lines` (the weekly summary's Findings section names both), 25 tests; `d6f0489` the iron oxides' phrase; `77cfb0c` the file rebuilt. Suite 1,534 passed (main 1,509 plus 25), ruff 130 (= main). Pinned build twice byte-identical (951 files), 0 PubChem POSTs, only the new file differs from main, Drawings 903 / 723 / 147 / 3. `weekly-refresh.sh --dry-run --ref findings-inactive-2026-11` at `77cfb0c`: DRY RUN complete, Findings (2), levonorgestrel held. Lactose 84, gelatin 45, titanium dioxide 130 of 300.

## The dyes finding, the inactive-ingredient methods note (2026-11-21, DEPLOYED)
Full record `../HISTORY.md`. Web `1f4f860` (deployment 7972394655, 01:54:56 UTC 11-22) adds the methods sentence on 21 CFR 201.66(c)(8) and 201.100(b)(5). ETL: no code change; only the waiting record `9026d71` was pushed.

## The dyes finding, DEPLOYED (2026-11-21)
Full record `../HISTORY.md`, "The dyes finding, the deploy". Garrett pushed `de8f25e..dfab28b` (with the web, deployment 7972241471, 01:38 UTC 11-22). From Monday 2026-11-23 the weekly run rebuilds `findings/dyes-in-medicines.json` and its summary has "Findings (1)".

## The dyes finding, the deploy amendments (2026-11-21, merged to local `main`, NOT pushed)
Brief `../FINDINGS-DYES-DEPLOY-PROMPT.md`; full record `../HISTORY.md`, 2026-11-21. Rebased onto `de8f25e`. `9c100fd` the familiar labels (`findings_dyes.yaml` `examples`, `findings.examples`: checked against the table every run, a label on the wrong side or gone drops out and is logged) and the FDA's draft guidance (FDA-2025-D-0507, read 2026-11-21: still a draft, no dye, no date); `19cd8f1` two fetch-stage tests stubbed `pug_view` but not `pug_view_dated`, so with an expired entry the suite fetched caffeine from PubChem and wrote `data/raw_cache` (a pinned build then refused); `c3d1360` `pipeline._report_findings`: a log line and a "Findings" section of the weekly summary (changed or unchanged from the shipped file, the headline count, examples left out), the ETL copy test holds the web's advice words. Suite 1,510 (read-only cache), ruff 130; pinned twice byte-identical; `weekly-refresh.sh --dry-run --ref findings-dyes-merged` DRY RUN complete, "Findings (1): ... rebuilt (unchanged from the shipped file): 112 of the 300", levonorgestrel held, Drawings 903 / 723 / 147 / 3.

## levonorgestrel's LD50: a live fetch is live in the guard, and the LD50 hold (2026-11-21)
Brief `../LEVONORGESTREL-LD50-PROMPT.md`; full record `../HISTORY.md`, 2026-11-21. Branch `ld50-hold-2026-11`, merged to
local `main`; NOT pushed.
- **Upstream:** PubChem's Toxicity answer for CID 13109 no longer carries HSDB record 3595 (NORGESTREL, the racemate; it
  now sits only on CID 4542) and its four LD50 rows (oral rat 5010, oral mouse 5010, mouse ip 7300, rat ip 11,200 mg/kg).
  Levonorgestrel's own HSDB 6483 has no LD50. Three fetches today agree (18:01, 18:25, 18:30 UTC; the last two byte
  identical). Not a wording: `parse_ld50(gate=False)` reads nothing either. Across all 906 live answers no other LD50 moves.
- **The cause (a liveness bug, since the guard was added 2026-09-08):** `stage_fetch` fetched each Toxicity answer live
  (`pug_view`, the date dropped), `stage_transform` read the file back, a cache hit by construction, so the guard saw
  "cache hit written <today>" and any real LD50 removal stopped the weekly run. Monday 2026-11-23 would have stopped and
  alarmed (895 of the 909 cached answers date from 2026-10-21, past the 30 days).
- **The fix (`76ee2ae`):** `pipeline._warm_annotations` records which answers it fetched live; `freshness.carried`
  keeps live only for that exact `fetched_at`. `transform/ld50_hold.py`: an LD50 a LIVE answer drops is assembled from the
  shipped rows, listed in the summary ("LD50 values held") and `data/seed/ld50_held.json`, re-asked live every run
  (`pug_view_dated(max_age_days=0)`; a pinned build never asks), released on a live fetch 7+ days after first seen gone; a
  value back resets the clock; a cache hit never starts or releases a hold and the guard still refuses it. The Mac job's
  summaries and alarm name the count. 15 tests (`tests/test_ld50_hold.py`, from the real text). Runbook section 10.
- **Checks:** suite 1,482 passed (main's 1,467 plus 15), ruff 130. Pinned build twice: 965 files byte-identical, equal to
  main, 0 PubChem requests, Drawings 903 / 723 / 147 / 3 carried. `weekly-refresh.sh --dry-run --ref ld50-hold-2026-11`
  (log `weekly-20261121-133442-dry-run.log`): DRY RUN complete, 895 of 906 answers live, levonorgestrel held, 50 molecule
  files changed (47 synonym lists, 9 display synonyms, GHS on 3: levonorgestrel loses H400/H410 and the environmental
  hazard category with the norgestrel rows, disodium inosinate's label empties, myristic acid; no LD50).

## The first finding: `findings/dyes-in-medicines.json` (2026-11-21, branch `findings-dyes-2026-11`, NOT merged, NOT pushed)
Brief `../FINDINGS-DYES-PROMPT.md`; full record `../HISTORY.md`, 2026-11-21. `d2cd16d` the compiler, seeds, route reader, export and 23 tests (`tests/test_findings.py`); `94f576b` the six dyes' group named `six` (a built web page may not carry the word the news test forbids). `transform/findings.py` counts the published medicine labels by UNII code from `sources/seeds/colour_additives.yaml` (22 codes, each checked against GSRS on 2026-11-21; `not_counted` records D3741U8K7L) and carries the FDA statements of `findings_dyes.yaml` (fda.gov and the Federal Register only, with the date read); `dailymed.parse_routes` and the `route1-<setid>` cache (keyed by the label's version; `warm` reads each medicine label's routes once). 112 of 300; equal to Cowork's count. Suite 1,490 passed, ruff 130 (= main); pinned build twice byte-identical (950 files), 0 PubChem POSTs; drawings 903 / 723 / 147 / 3. **Weekly dry run from this branch AND from main stops at the snapshot guard on levonorgestrel's LD50 (5010.0 -> None): not this branch; see `../HISTORY.md`.**

## The dataset's mirrors follow Zenodo: `mfetl mirrors` (2026-11-20)
Brief `../MIRRORS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-20. `b5aa46c` `moleculefinder_etl/mirrors.py` + `tests/
test_mirrors.py`, `5f1a6f3` the Kaggle read-back reads the owner's copy. Runbook `docs/MAC-WEEKLY-REFRESH.md` section 9.
2026.11 reached Hugging Face (commit `bd7f7161e14a`) and Kaggle (version 3). The weekly share (a `mirrors_step`, its own
alarm label `mirror-failure`) is on `zenodo-weekly-hook-2026-11` (`9df6ade`), NOT merged. Suite 1,467 passed, ruff 130.

## The CC0 dataset 2026.11 PUBLISHED on Zenodo by `mfetl zenodo` (2026-11-20)
Brief `../ZENODO-PROMPT.md`; full record `../HISTORY.md`, 2026-11-20. `29df309` the command (`moleculefinder_etl/
zenodo.py`, `tests/test_zenodo.py`), `d9f8bff` 2026.11 recorded (DOI 10.5281/zenodo.24407566, record 24407566), merged
into main as `279ea05` (with `c79ebdc`). `test_the_published_record_is_complete` no longer pins the latest version.
Runbook `docs/MAC-WEEKLY-REFRESH.md` section 8. The weekly hook is branch `zenodo-weekly-hook-2026-11` (`75d7aee`),
NOT merged: `release:`, `mfetl zenodo --release`, `--env-file`, the dataset step in `weekly-refresh.sh` and
`dataset-failure` in `mac-alarm.yml`, `tests/test_mac_dataset_step.py`.

## The news job moves to the Mac mini: SWITCHED ON 2026-11-17
Brief `../MAC-NEWS-PROMPT.md`; full record `../HISTORY.md`, 2026-11-17. `scripts/mac/news.sh` with `com.137finder.moleculefinder.news` runs at 01:50, 07:50, 13:50 and 19:50 Eastern (`docs/MAC-NEWS.md`: the step table, the times, the two jobs, missed runs, the alarm, the watchdog). `mac-alarm.yml` takes `label` (`refresh-failure` by default, or `news-failure`). The watchdog reads the public `in-the-news.json` (`generated_at`), stale after 24 h. `news.yml` is a MANUAL BACKUP (no schedule).
- **Proofs passed:** the dry run from a clean checkout; parity (side by side with GitHub run 44047775101: 31 queries, 60 requests, 0 failed, 112 molecules each, the same hit counts); every guard in scratch copies; every git/gh call under launchd with no terminal; the lock and the two-jobs case. Suite 1,417 passed, 1 skipped; ruff 130.
- **Pushed by Garrett** `c28135a..ab24753` (`045bedf`, `32d59cc`, `653ddaa`, `ab24753`). Agent loaded 2026-11-17 about 11:45 UTC. The first Mac run, 2026-11-17 07:50 Eastern: `DONE` at 07:52, 124 matched, feed 195 molecules (12:50:07Z), IndexNow 6 URLs HTTP 200. Alarm relay test (Garrett's word): run 44184698963, issue #11 `news-failure` by github-actions[bot], closed. The 13:50 run also DONE.

## The weekly refresh moves to the Mac mini: SWITCHED ON 2026-11-16 (the first Mac run is Monday 2026-11-23, 03:10 Eastern)
Brief `../MAC-WEEKLY-DEPLOY-PROMPT.md` (Garrett's word and his five rulings: switch now; autorestart is his, reads 1; `gh`'s login; the watchdog change ships; Monday 03:10). Switched from GitHub run 43885851341 (`366a6ab`, its data PR #15 merged as web `2fe2d08`). Full record: `../HISTORY.md`, 2026-11-16.
- **Parity IDENTICAL:** `366a6ab` rebuilt on the Mac from `inputs-0f5a2b8fe7689de7`, 0 of 949 snapshot files differ, 0 PubChem POSTs.
- **Shipped (`366a6ab..c28135a`, pushed by Garrett):** the Mac job, `uv.lock`, `mac-alarm.yml` (the 2026-11-15 branch, rebased); `6961aed` the watchdog also reads refresh commits touching `data/snapshots/meta.json` (GitHub's never touched `data/LAST_CHECK`: without it MoleculeFinder read stale from 11-19); `46591de` a red `ci / verify` alarm names the failed step and the broken test with the step's last 40 log lines; `7716c50` `etl.yml` a manual backup (no schedule, header, `uv.lock` frozen with uv 0.13.0, the Mac's command; it cannot fight the Mac job, `docs/MAC-WEEKLY-REFRESH.md` section 7); `1956b68` tests; docs and CLAUDE.md. `chmod 600 .env`. Queued in the plan: the licence gate ahead of the Supabase load.
- **Checks:** 1,386 passed, 1 skipped; ruff 130 (= main); dry runs from the branch and from `main` (903 / 723 / 147 / 3 carried, `DRY RUN complete`); 18 git/gh calls under launchd with no terminal, each exit 0 in a second or less.
- **Switch:** cache seeded (`0f5a2b8fe7689de7`); week W47 marked done from GitHub's run (else Tuesday's 03:10 catch-up refreshes again); agent loaded, `runs = 0`, next run Monday 2026-11-23 03:10 Eastern (W48); alarm relay test run 43985114016 (issue #10 by github-actions[bot], closed); watchdog run 43985193517: MoleculeFinder last green 0d (2026-11-16).
- **First Mac Monday:** log `~/Library/Logs/MoleculeFinder/`, ends `DONE: published: ...`; Drawings 903 carried, 0 repainted, 0 drawn, 26 with no drawing; parts 723 carried, 0 made; 147 pairs carried; 3 repeat units carried; made: none; molecule of the week tryptophan.

## The weekly run of 2026-11-16: failed at the web's check (Kind A, a web test; fixed and DEPLOYED, nothing changes here)
Run 43885851341: job `run` green, every guard passed, the drawing guard exactly as expected (903 carried, 0 repainted, 0 drawn; parts 723 carried; 147 pairs carried; 3 repeat units carried; made: none); `366a6ab etl: refresh 2026-11-16`. `sync-web` failed at "Wait for the web repo's verify run": web data PR #15's `ci / verify` failed on `lib/presence.test.ts`, which read `../moleculefinder-etl/moleculefinder_etl/transform/presence.py`, absent on the runner (it checks out the web repo alone). The fix is web `f27c3e7` (the test skips where the ETL is absent; `lib/ci-alone.test.ts` holds every test to that). Nothing in this repo was wrong or changed. Deployed 2026-11-16: web `main` pushed by Garrett (`88a2a7b`), PR #15 re-checked green and merged as `2fe2d08` (Production success 23:35 UTC, benzoic acid live); issue #9 closed. The Mac job on `mac-weekly-2026-11` would have failed the same way at the same place; it needs no change. Full record: `../HISTORY.md`, 2026-11-16.

## The weekly refresh moves to the Mac mini: built and proved, not switched on (2026-11-15)
Brief `../MAC-WEEKLY-PROMPT.md` (Garrett's decision 2026-11-15; network rule: Web Standards section 14, standing order 18). Branch `mac-weekly-2026-11` (from `main` 28d5c64), NOT pushed; no launchd job installed; `etl.yml` keeps its Monday cron, so the 2026-11-16 GitHub run fires as always. The doc: `docs/MAC-WEEKLY-REFRESH.md` (runbook, every step of `etl.yml` and how the Mac does it, the switch, parity). Review page `../moleculefinder-web/docs/design/mac-weekly-review-2026-11.html`.
- **The job:** `scripts/mac/weekly-refresh.sh` + `scripts/mac/com.137finder.moleculefinder.weekly-refresh.plist` (GravityFinder's pattern): Monday 03:10 Eastern, retries Monday 06:10 to 18:10 every 2 h, catch-ups 03:10 daily; gate on the UTC ISO week (8 tries); lock; refuses below 25 GiB free; waits for the network; steps aside for another session's `mfetl` or a GitHub `etl.yml` run; fresh worktrees of `origin/main` (ETL and web) in `../mf-weekly-worktree/`, removed after; its own inputs cache and venv in `~/Library/Application Support/MoleculeFinder/`; Python 3.12 + `uv.lock` frozen; `mfetl all --target 10000` in refresh mode (`MFETL_WEEKLY=1`) with the real keys via `scripts/mac/with_keys.py` (python-dotenv; never sourced or printed; DB password not passed); release valves cleared; commit + heartbeat as `etl.yml` (every commit stamps `data/LAST_CHECK`); the one data PR, `ci / verify` by head sha, squash-merge with `--match-head-commit`; NEW: waits for Vercel's production deployment of the merge commit; all-clear; 2 h hard limit; logs `~/Library/Logs/MoleculeFinder/` (90 days).
- **Alarm by email:** an issue the Mac opened with Garrett's `gh` login would email nobody, so the job dispatches `.github/workflows/mac-alarm.yml` (dispatch only), which opens the `refresh-failure` issue as github-actions[bot] and fails so GitHub emails; the Mac files it itself only if the dispatch fails.
- **Canonical builder is the Mac:** `inputs.json` gets `"built_on": "mac-mini"` (no artifact); after each push the job clones its cache to `inputs-main`; `mfetl sync-inputs` copies from there (fingerprint-checked). Code: `config.weekly_run()`/`summary_path()`/`MFETL_RAW_CACHE`, `cli.py`, `pipeline.py`, `inputs.py`, `supabase_loader.py` (`MFETL_GIT_SHA`).
- **Found:** `uv.lock` was excluded in `.git/info/exclude` and never committed, and `etl.yml` installs unpinned; the lock is now committed, regenerated `--exclude-newer 2026-11-09T14:51:00Z` (= exactly what GitHub's 11-09 run installed: rdkit 2026.9.1, numpy 2.5.4, pyarrow 26.0.1, Pillow 13.0.0, supabase 2.34.1). The watchdog was blind in two ways (issue #8, open since October for TheFiscalFinder, made every later stall a silent comment; it read only GitHub runs): `network_freshness.py` now counts MF's `data/LAST_CHECK` refresh commits (8-day limit) and emails a target that joins an open episode. GravityFinder will look stale to it from ~2026-11-20 (its own session to fix).
- **Proofs (all passed):** (1) full dry run from a clean checkout, final script 14:37-14:40 ET: every guard, keys blanked, `903 carried, 0 repainted, 0 drawn` / `723 carried, 0 made` / `147 carried` / `3 carried`, 3 Wikidata edits held, 4 molecule files changed upstream, would-commit and would-PR logged; (2) parity: GitHub's `ed5912d` rebuilt from `inputs-f69fd345c58bfa08` in the job's environment, 934 files IDENTICAL, 0 fetches; (3) seven guards broken on throwaway branches (drawing guard, doors, snapshot guard, claims, presence, featured, licence gate): each stopped the job with the workflow's message, exit 1, alarm text; (4) no prompts: 13 git/gh calls under a one-shot launchd agent (no tty), all exit 0 in <=1 s, incl. authenticated `push --dry-run` to both repos; (5) lock: two starts 0.3 s apart, one refused. Checks: 1,378 passed, 1 skipped (dataset, as before), ruff 130.
- **Next:** on Garrett's "deploy", after a green Monday GitHub run: the switch in `docs/MAC-WEEKLY-REFRESH.md` section 4 (parity, merge + remove `schedule:` with the manual-backup header, `--seed-cache`, dry run, load the agent, test the relay, first Monday's acceptance). Then the news job (plan on the review page).

## The 2026-12-care tranche, the deploy (2026-11-15): DEPLOYED with Garrett's rulings and three changes
Brief `../CARE-TRANCHE-2-DEPLOY-PROMPT.md`; the full record is `../BUILD-PLAN-everyday-chemistry-2026-11.md`'s DONE block, "The 2026-12-care tranche, the deploy". ETL `main` b874660 -> `d3afa31` (`transform/toxicity.py` QUALIFIERS, `row_key`, `words`; `assemble._apply_primary_ld50` and the dose_poison pin carry the qualifier; `licence_gate` matches it; `tests/test_ld50_limits.py`; `scope_b_core.csv` CMC polysaccharide; `product_hubs.yaml` paint-and-solvent titanium-dioxide), with web `453959a`, deployment `7808239435` Production success 18:55:00 UTC. Branch `dataset-2026-11` (`40c76af`): the dataset's `ld50_qualifier` column and package 2026.11, NOT uploaded, one test failing until its DOI is recorded.
- **Rulings (Garrett, 2026-11-15):** the 185 pages accepted as recorded; titanium dioxide's no-structure panel approved (silicon dioxide and zinc oxide later, queued as "The extended-solids pass"); the "greater than" LD50 fixed at its root; carboxymethyl cellulose to Polysaccharides; the paint list's white pigment titanium dioxide; the four names and the M&M's mark accepted.
- **A limit is not a value:** the ETL's LD50 parser keeps the qualifier its source gives (`qualifier` on each row, `ld50_qualifier` on the record, written only when given; only `>` occurs). 29 molecules' own LD50 is a lower bound (27 live, titanium dioxide, octinoxate), 25 more carry one among their other values. Shown in words ("more than 10,000 mg/kg") on the molecule page, its Short answer, the /vs table and question (asked only when the figures settle it), and the embed card's hazard text (25 cards, shape and `v` unchanged). 51 live molecule pages and 7 comparisons changed wording; three /vs FAQ answers are recorded corrections. No board ranks an LD50; no other measured value is parsed from source text (sweetness, Scoville, odour thresholds and half-lives are hand seeds, none with a dropped limit). The CC0 dataset's `ld50_qualifier` column waits on ETL branch `dataset-2026-11` for Garrett's Zenodo upload (the tests need its DOI).
- **Carboxymethyl cellulose** under Polysaccharides (/in/sugar 21 to 20, /in/polysaccharide 8 to 9). **The paint list** names titanium dioxide; the element titanium leaves it (no other reason to be there).
- **Checks all passed:** ETL 1,349, ruff 130; pinned build three times byte-identical, 0 PubChem requests; guard: only the two new drawings and parts; gate 430; web 341 no-build, 413 built; frozen text 703 recorded + 14 from the rulings; sweep 304 pages; sitemap 1,734; all 1,730 live addresses 200 on the build; embed check; Lighthouse phone 26, desktop 7.
- **Live:** all checks passed (three new pages 200, no console errors, 1440 and 390; NyQuil, DayQuil, CeraVe 5.5%, Vancocin; limits on vitamin C, loratadine and taurine vs caffeine; CMC; paint list; the eleven lists; embed). IndexNow 4 new, 300 changed, 0 removed, 304 submitted, 304 accepted, audit exact. Live Lighthouse (phone, median of 3): titanium dioxide 100 (LCP 1.09 s), NyQuil Intense Flu LiquiCaps 100 (1.70 s), CLS 0, SEO 100.
- **Next weekly run (2026-11-16):** `structure drawings: 903 carried, 0 repainted, 0 drawn, 26 with no drawing`, `structure parts: 723 carried, 0 made, 202 with no part, 4 drawings unreadable`, `compare drawings: 147 pairs (aligned 45, aligned+highlight 29, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`, `repeat units: 3 (3 carried, 0 repainted, 0 drawn this run)`, made: none; sitemap 1,734.
- **Disk:** `df -h /` 262 GiB free at the start, 256 GiB at the end (the build caches and the cloned node_modules of the main build came and went; nothing of this session's is left but its 10 MB scratch folder); `.next`, `out`, `.lighthouseci` deleted after every build and run; the scratch worktree of main removed; scratch folder about 10 MB. No server or browser of this session left running.

## The 2026-12-care tranche (2026-11-15): BUILT on `care-tranche-2-2026-11`, never pushed, waiting for Garrett's approval of `../moleculefinder-web/docs/design/care-tranche-2-review-2026-11.html`
Brief `../CARE-TRANCHE-2-PROMPT.md` (Garrett's word to build it, 2026-11-15). Branch `care-tranche-2-2026-11` in both repos, carrying the 3B deploy's docs commit (ETL `46ca403`, web `21cea0c`): ETL `66fcfe3` tranche, `4a8e48e` titanium dioxide's descriptors, then the review generator and records; web `b1eadda` sync and code, `a491c13` sync, frozen record and tests, then the budget, review page and records. **Not deployed.**
- **Three molecules (926 to 929), batch `2026-12-care`:** titanium dioxide (CID 26042, everyday-chemistry, inorganic), octinoxate (5355130) and oxybenzone (4632) (otc-medicine, otc, the unmapped `sunscreen_filters` group). **Approval:** each an FDA OTC monograph record, checked 2026-11-15 against M020.10 (o), (i), (l) as amended by OTC000039 (read from the order's PDF); the portal shows one later M020 order, OTC000008-1 (FR 2026-09-11), which removed only PABA and trolamine salicylate; nothing newer. None stopped.
- **Which PubChem compound the FDA's code points to:** 15FIX9V2JP is filed (FDA UNII table) under CID 162651 (`[O-2].[O-2].[Ti+4]`, InChIKey SOQBVABWOPYFQZ), whose PubChem title, CAS and Wikidata item (Q126600703) are trititanium oxide's. The record is PubChem's own titanium dioxide, CID 26042 (Wikidata Q193521); its synonym list carries UNII-15FIX9V2JP, so the code reaches it by the existing synonym rule (no `unii_aliases.yaml` line), never the element titanium (`tests/test_unii_index.py` holds both).
- **No drawing for titanium dioxide** (`seeds/structure_none.yaml`, `assemble.structure_none_for`, DRAWING-RECIPES section 13): `O=[Ti]=O` would draw a gas-phase molecule, so no drawing, no parts, no 3D and no computed descriptors; the web's no-structure panel prints "Titanium dioxide is a crystal lattice of titanium and oxygen with no single molecule; its formula, TiO2, gives the ratio, one titanium to every two oxygens." Formula and weight stay (one formula unit).
- **Lines** (no claim word, basis on the review page): titanium dioxide (refractive index above diamond's, white by scattering, tablet coating, UVB and short UVA), octinoxate (311 nm, trans to cis in sunlight), oxybenzone (288 and 325 nm, proton transfer). No regulator's action used.
- **Lists and marks:** sunscreen + all three; toothpaste + titanium dioxide ("The white colour the maker adds to the paste."); skincare + titanium dioxide (Neutrogena acne wash, PanOxyl); M&M's (Wikidata P186) titanium dioxide Added. Hand marks 526 to 532 (added 223 to 229). Names kept off the lines: titanium peroxide, Flamenco, rutile, bare Parsol.
- **What linking it moves:** 150 live label pages list titanium dioxide by code (129 medicines, 21 cosmetics; the active on Blue Lizard Sport SPF 50, CeraVe Hydrating Mineral and Cetaphil Sheer Mineral Stick, three, not two). 185 live pages' titles or descriptions move (154 label pages, 29 `/in` lists, `/`, `/whats-in`): 148 titles, 185 descriptions, 703 fields, all in the web's `scripts/frozen-text-care-tranche-2.json`. No title over 65, none loses its count; 11 label pages lose phase 3A's closing sentence to the longer list. **Gate 429 to 430:** Vancocin. NyQuil Intense Flu LiquiCaps and DayQuil Severe Cold and Flu now link titanium dioxide (inactive); the Kids Honey syrup does not list it.
- **Carboxymethyl cellulose (decision 5):** a record whose repeat unit `replaces` its drawing drops at assembly everything from CID 24748's structure: formula, weight, SMILES, InChI(Key), descriptors, functional groups (Aldehydes, Alcohols, Carboxylic acids), similarity edges (it leaves eight molecules' neighbours) and the two weight boards; macromolecule true; title kept by the web (`lib/titles.ts`). Its family is still the hand-set "sugar" (decision 4 on the review page).
- **List template:** the product clause becomes "A curated list of documented ingredients."; the eleven lists' descriptions 208-292 become 109-193.
- **Needs Garrett (six decisions on the review page, each with a recommendation):** (1) accept the 185 pages as recorded; (2) titanium dioxide's no-structure panel, and queue silicon dioxide and zinc oxide (lattices drawn as molecules) for the same; (3) the LD50 parser drops ">" (27 live pages and two new show a lower bound as exact): a separate reviewed fix; (4) CMC's hand-set family "sugar" to Polysaccharides; (5) the paint list's element titanium to titanium dioxide; (6) the four names and the M&M's mark. Also seen, all already live: duloxetine's description is 209 characters; `/in/under-100-g-mol`'s is 95; 29 label descriptions join two names with a comma, not "and"; Cetaphil's label misspells "Titianium Dioxide 6%", so its strength is not shown.
- **Checks:** ETL 1,330 passed, 1 skipped; ruff 130 (= main). `mfetl sync-inputs` (f69fd345c58bfa08); the first build from main's snapshot fetched only the three new CIDs' properties and the synonyms and UNIIs of nine (the three and 3B's six the artifact predates), 2 DailyMed labels and 1 parent; the drawing guard listed only octinoxate's and oxybenzone's drawings and part layers as new, nothing existing changed; the final build twice byte-identical (56e7c31e), 0 PubChem requests. Web: sync identical to the ETL's; `rm -rf .next`, verify-snapshot OK, typecheck clean, `npm test` 330 passed and 72 skipped with no build, build (3,134 pages), 402 passed on the build; frozen text against a build of `main` (e032b74, in place): exactly the 703 recorded fields; the 189 new and changed pages swept (titles 11 to 65, descriptions unique, canonical, no dash, no noindex); sitemap 1,734 = 1,730 + 3 molecules + Vancocin; all 1,730 live addresses and the 4 new answer 200 on the build; IndexNow dry run e032b74 -> HEAD: 4 new, 235 changed, 0 removed, 239; Lighthouse budget passed, phone 26 URLs and desktop 7 (all 1.00), /m/titanium-dioxide added to both.
- **Next weekly run after the deploy:** `structure drawings: 903 carried, 0 repainted, 0 drawn, 26 with no drawing`, `structure parts: 723 carried, 0 made, 202 with no part, 4 drawings unreadable`, `compare drawings: 147 pairs (aligned 45, aligned+highlight 29, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`, `repeat units: 3 (3 carried, 0 repainted, 0 drawn this run)`, made: none; sitemap 1,734.
- **Disk:** `df -h /` 250 GiB free at the start, 237 GiB at the end (the drop is not this session's: its scratch folder is 14 MB and `.next`, `out`, `.lighthouseci` were deleted after every build and run; another project's Next server and vitest were running). No server or browser of this session left running.

## Phase 3B, the deploy (2026-11-15): DEPLOYED with Garrett's rulings and one change (PABA's note); all ten phases of the everyday chemistry plan are live
Brief `../PHASE-3B-DEPLOY-PROMPT.md`; the full record is `../BUILD-PLAN-everyday-chemistry-2026-11.md`'s DONE block, "Phase 3B, the deploy". ETL `main` cb2872c -> `b874660`, web `main` 9990b79 -> `e032b74` (sync `d108950`), deployment `7804194994` Production success 13:34:49 UTC 2026-11-15.
- **Rulings (Garrett, 2026-11-15):** the 42 pages accepted as recorded; titanium dioxide, octinoxate and oxybenzone in the next tranche `2026-12-care`, with carboxymethyl cellulose's PubChem formula, weight, SMILES and Aldehydes group and a shorter product-list description template; "aluminum" kept; the two long list descriptions accepted for now; the Crest line kept; the strengths fix accepted; the two screenshot findings to a later web pass; the doors undecided. All queued in the plan, "Queued after phase 3B".
- **The change:** PABA's Skincare entry `none`, "Once a sunscreen filter; the FDA removed it from the US sunscreen monograph in 2026."; its own line (its page description) no longer says "the original sunscreen" (not true: earlier US sunscreens date from 1928), now "PABA, an early sunscreen filter, fell out of use once found to stain clothes and irritate skin; in 2026 the FDA removed it from the US sunscreen monograph. Bacteria need it to make their own folate." No other line called it a current sunscreen ingredient.
- **Checks:** ETL 1,320 passed, ruff 130 = main; pinned build three times byte-identical, 0 PubChem requests on the repeats; drawing guard from main: CMC's deliberate remake, six new drawings, four new part layers, nothing else; gate 429; web CI sequence 327 no-build then 396 on the build; frozen text exactly the 147 recorded fields plus PABA's three descriptions; sweep of the 18 new pages; Lighthouse budget phone 25 and desktop 6 passed; sitemap 1,730; all 1,712 live addresses 200 on the build; IndexNow dry run 18 / 280 / 0.
- **Live:** all checks passed (the eleven pages 200, 0 console errors, screenshots at 1440 and 390, the approval wording, the salts' panel, the lists, Banana Boat Kids' four strengths, no LD50 or hazard label on any of 443 product pages, CMC's drawing, the EU wording attributed, PABA's entry). Sitemap 1,730. IndexNow 18 new, 280 changed, 0 removed, 298 submitted, 298 accepted, audit exact. Live Lighthouse (phone, median of 3): avobenzone 93 (LCP 3.01 s), Banana Boat Kids 97 (2.29 s), /in/sunscreen 95 (2.58 s), CLS 0, SEO 100.
- **Next weekly run (2026-11-16):** `structure drawings: 901 carried, 0 repainted, 0 drawn, 25 with no drawing`, `structure parts: 721 carried, 0 made`, `compare drawings: 147 pairs (...); 147 carried, 0 repainted, 0 made`, `repeat units: 3 (3 carried ...)`, made: none; sitemap 1,730.
- **Disk:** `df -h /` 246 GiB free at the start, 251 GiB at the end; `.next`, `out`, `.lighthouseci` deleted after every build and run; scratch files about 78 MB in the session's scratch folder. No server or browser of this session left running.

## Phase 3B (2026-11-14): the personal-care tranche. BUILT on `care-tranche-2026-11`, never pushed, waiting for Garrett's approval of `../moleculefinder-web/docs/design/phase-3b-review-2026-11.html`
Brief `PHASE-3B-PROMPT.md`. Branch `care-tranche-2026-11` in both repos (ETL `ee604f7` tranche, `3438343` the strength fix, then records; web `1991864` sync and code, `26486e3` sync and checks, then the review page and records), never pushed. Review page `moleculefinder-web/docs/design/phase-3b-review-2026-11.html` (nine items, seven of them decisions, each with a recommendation). **Not deployed.**
- **The eleven (batch `2026-11-care`), 915 to 926:** avobenzone, homosalate, octisalate, octocrylene (otc-medicine, family otc, an unmapped `sunscreen_filters` allowlist group so they do not join /in/skin-and-topical); stannous fluoride (CID 24550, the CID carrying the FDA's InChIKey), sodium monofluorophosphate (everyday-chemistry, inorganic, as sodium fluoride); and five hand-modelled antiperspirant salts, Aluminum chlorohydrate, sesquichlorohydrate and the zirconium tetrachlorohydrex, octachlorohydrex and trichlorohydrex gly (no structure, no weight; the US spelling because the FDA's name must equal the record's for the code join; their UNIIs in `unii_aliases.yaml` substances). Each line under the claim rule with its basis on the review page.
- **Approvals:** each an FDA OTC monograph record in `approvals.yaml`, checked 2026-11-14 against the FDA's own final orders: M020.10(b, g, j, k) as amended by OTC000039 (issued 2026-06-10, corrected 2026-08-10; OTC000008-1, FR 2026-09-11, removed only PABA and trolamine salicylate), M021.10(b, c) in OTC000034 (2023-05-02), M019.10(b, h, l, p, r) in OTC000015 (2021-11-23). No `authorised` date (a monograph's order date is not one). The web answers "How is X approved as a medicine?" ("a permitted active ingredient under the FDA's OTC Monograph M020 ..., so a product that meets the monograph is sold without a prescription and without an application of its own"), never "licenses".
- **Labels checked against the eleven:** titanium dioxide is NOT in the catalog (the brief assumed it was; 151 labels, active on Blue Lizard and CeraVe, both live), reported not added; octinoxate (4) and oxybenzone (1) stay queued; petrolatum, dimethicone and lanolin are lip-balm protectants. **Gate 424 to 429 of 475:** newly passing Arrid Extra Dry, Australian Gold Lip Balm SPF 30, Banana Boat Sport Ultra Lip Balm, Carmex Lip Balm SPF 30, Coppertone Sport Lip Balm SPF 30. Still failing: Ban, Right Guard, Secret, Speed Stick, Suave (other ingredients not in the catalog; stearyl alcohol would bring two to three) and Desitin.
- **Lists:** `sunscreen` (the four filters and zinc oxide), `deodorant` ("Antiperspirant deodorant", the five salts), toothpaste + stannous fluoride and sodium monofluorophosphate; all Added, with notes. Presence 514 to 526.
- **Hazard words:** H400, H410, H411, H412, H413 from CLP Annex III (`eu_clp`, acknowledged, attributed; read from the Official Journal text via the EU Publications Office, EUR-Lex refusing scripts); `h_wording_clp` lists them; H333, H401, H402 stay codes. 221 records gain words (216 live + 5 new), 8 from CLP alone.
- **Carboxymethyl cellulose:** drawn as its repeat unit in place of CID 24748's two-fragment drawing (`replaces`, `group`, `line` in `repeat_units.yaml`; DRAWING-RECIPES section 12); the guard lists exactly its drawing removed, its parts dropped and the unit new, plus the new molecules' drawings and parts. Its line needs no word changed; its PubChem formula, weight, SMILES and Aldehydes group remain (decision 5).
- **Product names off the name lines:** Crest (it had become stannous fluoride's title parenthetical), Sunscreen SKINCARE, DT Collagen, Barbie, Extra-Strength Aim.
- **Checks:** ETL 1,319 passed, ruff 130 (main's); pinned build twice byte-identical (45ee4d20), 0 PubChem requests; the drawing guard lists only the new molecules' drawings and parts and CMC's deliberate remake; gate 424 to 429; verify-snapshot, sync, typecheck; CI sequence 326 no-build then 395 on the build; the 18 new pages swept (two list descriptions 218 and 292, decision 4); frozen text passes against exactly the 147 recorded fields of 42 pages (decision 1); Lighthouse mobile 25 and desktop 6 URLs pass (avobenzone 0.98, the sunscreen label 0.99); sitemap 1,730 = 1,712 + 11 + 2 + 5; all 1,712 live addresses answer 200 on the branch; IndexNow dry run 18 new, 280 changed, 0 removed, 298. **Found and fixed:** a label line naming several actives gave every active its first percentage (six sunscreen labels; ETL `3438343`).
- **Needs Garrett (recommendations):** (1) accept the 42 live pages whose title or description moves (25 counts, 17 label pages now naming their active; `scripts/frozen-text-phase-3b.json`); (2) titanium dioxide first in the next tranche with octinoxate and oxybenzone; (3) keep "aluminum" for the five; (4) accept the two list descriptions over 200 for now, as the nine live lists are; (5) CMC: stop showing PubChem's formula, weight, SMILES and Aldehydes next ETL phase, title kept; (6) PABA's Skincare note to `none` (FDA removed it from M020, 2026-09-11); (7) keep stannous fluoride's Crest line.
- **Doors (not built):** sunscreen closest (lacks titanium dioxide, comparisons to quote, curated parts, a photograph); toothpaste lacks hydroxyapatite and fluorapatite; deodorant furthest (no salt can be drawn; the odour molecules are not in the catalog).

## Phase 3A DEPLOYED (2026-11-14), with Garrett's rulings and one change
Brief `../PHASE-3A-DEPLOY-PROMPT.md`; rulings and the full record in the plan's DONE block, "Phase 3A, the deploy". **The change** (`cb2872c`): `structure_display.yaml` fructose `line` "Drawn as a ring, as nearly all fructose in water is. This is the five-membered ring, the form sucrose is built from; most free fructose in water is the six-membered ring. The SMILES and identifiers are PubChem's open-chain record of the same sugar."; allulose `line` "Drawn as a ring, as nearly all allulose in water is. This is the five-membered ring, drawn as fructose is; in water allulose is a mix of five- and six-membered rings. ..." (no share, no claim word); each `basis` notes why. `claims.corpus` now reads the display lines (kind `part`, `display.<slug>.line` and `.model_line`); `claims_allowed.yaml` `part: display.fructose.line` (most, science: the equilibrium composition of D-fructose in water); `tests/test_phase3a.py::test_the_display_lines_are_under_the_claim_rule`. **Checks (keys blanked):** origin unmoved; 1,303 passed, 1 skipped; ruff 130 = main; `mfetl sync-inputs` (f69fd345c58bfa08), built from main's snapshot: the guard made exactly the seven (fructose and allulose drawing and parts; erythritol-vs-allulose, glucose-vs-fructose, sucrose-vs-fructose), the output the branch's data but the two lines; second build byte-identical over 972 files; 0 PubChem POSTs. **Pushed** `main` 6848793 -> `cb2872c` 22:48 UTC (no workflow started), web `9990b79` after it; deployment `7795077273` Production success. **Monday 2026-11-16** (first run after 3A): `structure drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`; `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`; `compare drawings: 147 pairs (aligned 45, aligned+highlight 29, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`; `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`; made: none. For phase 3B (the plan, phase 3): the 8 unworded codes (H333, H400, H401, H402, H410 to H413; EU CLP words only H400 and H410 to H413) and carboxymethyl cellulose as a repeat unit.

## Phase 3A: four corrections to what is live (2026-11-14). BUILT on `corrections-2026-11`, never pushed, waiting for Garrett's approval of `../moleculefinder-web/docs/design/phase-3a-review-2026-11.html`
Brief `../PHASE-3A-PROMPT.md`. Branch cut from `main` (`6848793`, fast-forwarded, nothing to pull). Commits (Trommsdorff, no trailer): `a8d036c` code, `5677814` data, `0598dc9` Natriumsulfid, `9805643` test, `0d36d00` the 3D model CIDs, then these records. The personal-care tranche is phase 3B, not started.
- **Hazard statement words:** `osha_hcs` registered, public domain: the US Hazard Communication Standard, 29 CFR 1910.1200, Appendix C (as amended 2024, 89 FR 44144). Chosen over the EU CLP Annex III (acknowledged, not public domain) and the UN GHS (UN copyright); it carries no H codes and the eCFR and Federal Register print its tables as images, so `sources/seeds/hazard_statements.yaml` gives each of 50 codes the standard's table, class and category and its words, read from OSHA's own text; checked against every depositor wording in the cache (identical but PubChem's typos and the HCS's comma in H260). `ghs.with_wording` adds `h_wording` ({code: words}) and `h_wording_source` to a label only when it has a worded code; the licence gate cites the source. 49 of the catalog's 57 codes worded (2,446 of 2,798 mentions, 639 of 645 labels); H333 and the aquatic H400 to H413 stay codes (the HCS does not adopt them).
- **Names:** `assemble.apply_one_element_names` (after the descriptions, before the title's parenthetical): a one-element record's `display_synonyms` = its Wikidata names plus a PubChem name its own description or curated line uses (only chromium's "Chrome", which its title carries; without it the title would have moved). `seeds/element_symbols.yaml` and `attach_symbol_origins`: `symbol_origin` {symbol, name, line, confidence, source curated} on the eleven (Na K Fe Cu Ag Sn Sb W Au Hg Pb) and on no other record (no null key: IndexNow fingerprints whole records). The sweep (`synonym_do_not_use.yaml`): S-WAT, Sulftech, Natriumsulfid (German for sodium sulfide), Evits, Paratartaric aicd, Tatum-T (a copper IUD brand, a Wikidata alias of Q753, so copper's "What else is copper called?" answer moves from "Tatum-T and Cu" to "Cu"). 58 records' name lists change; no title synonym moves.
- **The sugars as rings:** only fructose and allulose were open chains (glucose, galactose, ribose, deoxyribose and the disaccharides are rings already; dihydroxyacetone, the sugar alcohols and gluconic acid cannot close one; mannose and xylose are not in the catalog; carboxymethyl cellulose's fragment-pair drawing reported, not changed). `seeds/structure_display.yaml`: D-fructofuranose (PubChem 439163) and D-psicofuranose (11378852), anomeric carbon open, with each basis; the 3D model from the commoner anomer's record (beta-D-fructofuranose 439709, alpha-D-psicofuranose 21581131; the open-anomer records' conformers are the minor anomers, read in the session). `structures.drawn_smiles(rec)` is the SMILES every recipe and the drawing guard read (display structure, else `isomeric_smiles`); `structures.ring_opens_to` proves at every build that the ring opened at its anomeric carbon is the record's own SMILES, stereo included (refuses the C3 epimer and the mirror image). The record's identifiers, formula, weight, descriptors and categories are untouched (fructose and allulose stay in Ketones). Erythritol vs allulose's caption removed (its pair is now shipped, nothing marked); sucrose vs fructose now aligned.
- **The drawing guard** (from main's snapshot): `structure drawings: 894 carried, 0 repainted, 2 drawn, 19 with no drawing`, `structure parts: 716 carried, 2 made, 193 with no part, 4 drawings unreadable`, `compare drawings: 147 pairs (aligned 45, aligned+highlight 29, shipped 72, shipped+highlight 1); 144 carried, 0 repainted, 3 made`, `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`; made: fructose and allulose (drawing, parts), erythritol-vs-allulose, glucose-vs-fructose, sucrose-vs-fructose, each "its display structure changed (structure_display.yaml: drawn as ...)", nothing else. **After this deploys, Monday's lines are** 896 carried / 718 carried / `aligned 45, aligned+highlight 29 ... 147 carried` / 2 carried, made: none (`tests/test_drawing_guard.py` MONDAY updated). Monday 2026-11-16, before the deploy, is unaffected.
- **Checks:** 1,302 passed, 1 skipped (main 1,291 + 11 in `tests/test_phase3a.py` and the guard's); ruff 130 = main; `mfetl sync-inputs` (f69fd345c58bfa08), keys blanked: built from main's snapshot, the output equals the commit byte for byte; twice byte-identical; 0 PubChem POSTs. The drawing tests now read each drawing with the SMILES it is drawn from.

## Phase 10: the DEPLOY (2026-11-14). ETL `main` eb429a4 -> `6848793` (code `beed3d0`, data `e7a9426`, records `6848793`), with web `74f2e68`
- No ETL change in the deploy session: the two changes are web-only (`../moleculefinder-web/HISTORY.md`, "Phase 10 ... the DEPLOY"). Queued for the next ETL phase (plan, phase 3): the "Also called" line on a one-element record from Wikidata's names only, the Latin names the symbols come from kept as a small curated seed (natrium, kalium, ferrum, cuprum, argentum, stannum, stibium, wolfram, aurum, hydrargyrum, plumbum), sodium sulfite's "S-WAT, Sulftech" and any other product-label name that moved up swept in the same pass; no title moves.
- **DEPLOYED 2026-11-14 at 16:50 UTC (this Mac's clock) on Garrett's word, given in the brief `PHASE-10-DEPLOY-PROMPT.md` (which dates his rulings 2026-11-15).** **Rulings on the review page's six decisions:** (1) the four wordings approved as proposed; (2) /best's description and the four "What else is X called?" answers accepted; (3) Wikidata names only on one-element records' "Also called" lines, in the next ETL phase, keeping the Latin names the symbols come from as a small curated seed and sweeping sodium sulfite's "S-WAT, Sulftech" (written into the plan, phase 3); (4) the one-word Latin forms left; (5) the classroom's chips inside the embeddable card kept; (6) one full IndexNow seed after the deploy. The boards' numbered table, the worlds' grid map and the classroom's embedded cards accepted as they are.
- **The two changes as shipped (web `56204a4`):** (1) the footer on every page reads "Every value labeled: Measured, Calculated, Editorial or Reported"; /about "Every displayed value says what kind of number it is (Measured, Calculated, Editorial or Reported) and names its source, so you always know how strong each claim is."; /about/labeling's description "Every value on MoleculeFinder says what kind of number it is: Measured, Calculated, Editorial or Reported. Here is exactly what each one means." (in `scripts/frozen-text.mjs` EXPECTED with /best's); the Terms' sentence "Calculated values (for example molecular descriptors, Scoville values and similarity scores) are estimates, not measurements.", the rest of the paragraph unchanged, the Terms dated November 2026 as before. (2) No product row prints "As a pure substance: LD50 ..." or "As a pure substance, its GHS hazard label: ..." any more: **420 product pages changed** (371 labels, 30 curated foods, 10 Wikidata, 8 worlds, 1 class), **1,804 lines** (1,188 LD50, 616 GHS). Each row keeps its name, role and the label's own words and links its molecule page, where the LD50 with species, route and form and the hazard label with attribution are unchanged; the section's Sources and notes lose the LD50 and hazard entries and the page the LD50 caveat. The product comparison pages and the door pages carried none of these lines before (the brief expected them on both; found none in code, on the live site or in a build of main). `lib/products.ts::hazardText` removed; the embed card and its JSON unchanged (embed.js and /embed/caffeine.json byte-identical to live before and after), its rule held in `lib/embed.test.ts` against the record; IndexNow no longer fingerprints a product page over the LD50 or GHS fields (with a test). New built-page tests: no /whats-in page carries an LD50 or a GHS signal word in an ingredient row; /m/caffeine keeps both; the four wordings. **Left for Garrett:** every product page's frozen meta description still ends "Each with its LD50 or hazard label and source." and /whats-in's "each with its LD50 or hazard label." (true of each linked molecule page, no longer of the product page; frozen, so unchanged without his word).
- **Checks before the push (keys blanked):** origin unmoved in both repos (no rebase); no other branch waiting (ETL `molecule-page-2026-11` and web `comparison-page-2026-11` are inside the removals branches; web `indexnow-dataset-2026-10` is in main by patch). ETL 1,291 passed, 1 skipped; ruff 130 (= main); `mfetl sync-inputs` (f69fd345c58bfa08), the pinned build twice byte-identical and equal to the committed data, 0 PubChem POSTs; drawing guard `structure drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`, `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`, `compare drawings: ... 147 carried, 0 repainted, 0 made`, `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`. Web: `rm -rf .next`, verify-snapshot OK, typecheck clean, `npm test` 315 passed and 58 skipped with no build, build 3,092 pages, 373 passed on the build. Frozen text against a build of main (8c0a585): only /best's and /about/labeling's description, og and twitter description; the two boards gone. Sweep of 1,711 built pages clean. Built sitemap 1,712 = live minus the three; all 1,712 other live addresses 200 on the build; the three, a shared result and its card 410 noindex; old 410s and /best/hottest 308 unchanged. Embed check passed. Lighthouse phone (23 URLs, median of 3, Brave): passed, no warning, perf 94 to 99, LCP 2.22 to 2.99 s, CLS 0, SEO 100; desktop (5): passed, all 100. IndexNow dry run against live: 1,715 to 1,712, 0 new, 34 changed, 3 removed. Screenshots re-taken (zoloft, the Advil vs Tylenol page, the medicine cabinet, /about for the footer) at 1440 and 390, each looked at; the review page carries a note of the rulings and the two changes (`74f2e68`).
- **Pushed:** ETL `main` eb429a4 -> `6848793` (16:49:31 UTC; no workflow started); web `main` 8c0a585 -> `74f2e68` (16:50:02; no news or weekly run in progress, the 12:50 news slot had not fired, none queued), GitHub deployment `7790680585` Production success 16:51:37 UTC. **IndexNow** run 43617901159: 1,715 -> 1,712, 0 new, 34 changed, 3 removed, 37 submitted, 37 accepted, audit exact, `indexnow-last` -> `74f2e68`. **`npm run indexnow:seed`** once: 1,712 submitted, 1,712 accepted, 2 chunks.
- **Live, all passed:** /best/deadliest, /best/safest, /tools/dose-lens and /tools/dose-lens?m=caffeine&kg=70 410 with x-robots-tag noindex; none in the sitemap or the search index, no link on /explore, /best, /m/caffeine or /classroom; /best's description names six boards; /tools/scoville 200. A missing address: 404, "We couldn't find that page.", the search box and the six doors. /whats-in/zoloft, /advil, /advil-vs-tylenol-extra-strength and /medicine-cabinet: no LD50, signal word or "As a pure substance" on the page or in its data; /m/caffeine "192 mg/kg, pure caffeine, rat, oral" and its hazard label (ECHA, EU CLP, Safe Work Australia via PubChem, signal word Warning). The new footer on /, /m/caffeine, /whats-in/zoloft, /legal/terms and /about/labeling; /about's and the Terms' new sentences; /about/methodology and /about/labeling name the four kinds, no removed tool, no "inferred". /classroom 200, no dose lens link; embed.js and /embed/caffeine.json 200, unchanged. Silver: "Also called Algaedyn and Argentum", no "Argentum metallicum". Live sitemap 1,712. **Live Lighthouse** (mobile, median of 3, headless Brave): / 100 (LCP 1.85 s, FCP 0.98 s); /whats-in/coffee 99 (2.13 s); /m/caffeine 100 (1.39 s); /vs/caffeine-vs-theobromine 100 (1.38 s); /best/sweetest 100 (1.08 s); CLS 0, SEO and accessibility 100 on all five.
- **Monday 2026-11-16's weekly run should show:** six boards written (no deadliest.json or safest.json), no `dose_poison`, `bac` or `still_in_system` record; the drawing guard as phase 8 left it (`structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`, the other three Drawings lines unchanged, "Made or remade this run: none."); sitemap 1,712; IndexNow 0 removed, and an LD50 or hazard-label change moving only its molecule's page, not the product pages that list it.
- `df -h /` 363 GiB free at the start, 310 at the end; none of the drop is this session's (scratchpad 67 MB, the main worktree removed, `.next`, `out`, `.lighthouseci` deleted after every build and run). The servers and browsers this session started (next start on 3317, Lighthouse's own servers, headless Brave) stopped; none left running.

## Phase 10: removals and the names rule (2026-11-14). BUILT on `removals-2026-11`, never pushed, waiting for Garrett's approval of `../moleculefinder-web/docs/design/phase-10-review-2026-11.html`
Branch `removals-2026-11` cut from `molecule-page-2026-11` (origin/main `eb429a4` plus the unpushed phase 8 records commit `e02f0b2`, kept). Commits (Trommsdorff, no trailer): `beed3d0` code, `e7a9426` data, then these records.
- **The boards:** `transform/leaderboards.py` no longer has Deadliest or Safest (and the `columns` route/species machinery and `ORAL_ONLY` that only they used), so Monday's run cannot write them back; the export deletes the two stale files; 6 boards. Note: the "LD50" line under Data rules in CLAUDE.md still names `leaderboards.ORAL_ONLY`, which is gone (a standing-rules line, left for Garrett; the rule it states, the one LD50 from `toxicity.primary_ld50`, is unchanged).
- **The hooks:** `transform/hooks.py` writes no `still_in_system`, `dose_poison` or `bac` record (237 molecules lose one or more); the curated overlay still sets the half-life and serving properties and a curated LD50 pin (caffeine, capsaicin), so the LD50 fields, the toxicity rows and the hazard label are untouched. `confidence.py` loses the four rules only those hooks used (decay, scaled_dose, bac, rodent_to_human). `claims._nicotine` reads the half-life property (the first build stopped there: "nicotine's half-life is [], not about two hours").
- **The names rule (Garrett's ruling at the phase 8 deploy):** `assemble.latin_pharmacy_name` keeps Latin remedy and pharmacopoeia label names off the synonym line, the Wikidata names and the title's parenthetical: two or three words, a Latin adjective in an ending English never uses (-icum, -icus, -osum, metallicum in any spelling, crudum, purum, the participles iodatum/chloratum/oxygenisatum...), every word Latin-shaped; a feminine form after Calcarea or Magnesia; a Latin genitive salt (Natrii sulphis). 141 of the catalog's 20,725 readable names match, no English name. Gold's do-not-use entry replaced by the rule. 13 visible lines lose 15 names (calcium gluconate, carbon monoxide, lactic acid, mefenamic acid, nickel, quinine, silicon, silver, sodium sulfite, thallium, tin, yohimbic acid, zinc); 7 more records' hidden PubChem lines move (antimony among them). No title moved. Four "What else is X called?" answers change (lactic acid, calcium gluconate, carbon monoxide, mefenamic acid), for Garrett. Not judged: one-word Latin forms (Tomoxetinum ...) and the product-label names on 34 elements (bismuth "Colitis", polonium "Mens external delayed"): the review page's decisions 3 and 4.
- **Checks (keys blanked):** `mfetl sync-inputs` (f69fd345c58bfa08); the pinned build twice, `data/snapshots` byte-identical (sha256 over every file), 0 PubChem POSTs; the first (stopped) run fetched 2 DailyMed labels and 1 parent UNII into the cache, the passing runs 0. Drawing guard: `structure drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`; `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`; `compare drawings: 147 pairs (...); 147 carried, 0 repainted, 0 made`; `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`. Against main only `deadliest.json`, `safest.json` (deleted), the board index, 237 records' `hooks`, 20 `display_synonyms` and 4 `wikidata_names` moved. pytest 1,291 passed, 1 skipped (`tests/test_latin_pharmacy_names.py`, `tests/test_phase10_removals.py` new; nine tests rewritten for the removals); ruff 130 (= main).
- **The 28-day hook counts** (read once with the real key, read-only, 2026-10-17 to 2026-11-14): hook_interaction 104 (structure 98, still_in_system 4, dose_poison 1, bac 1, scoville 0); share 5, door 7, structure_part 4, read_more 1; 3,139 pageviews; nothing on the three removed addresses.
- **Deploy (when approved):** ETL `main` first, then web `main`, together, clear of the news cron and Monday's run; the weekly run then writes six boards and no calculator hooks.

## Phase 8: Garrett's rulings, the part rules changed and the deploy (2026-11-14). DEPLOYED (ETL `eb429a4`: code `8968876`, data `eb429a4`; web `cdc2e60`)
**Garrett's rulings on the review page (2026-11-14):** (1) the molecule page approved for deploy with five changes; (2) the typical serving as built (caffeine and theobromine only; the half-life on all eight); (3) scopolamine's epoxide not accepted as built (change 2); (4) no section 4 on the largest molecules (change 1). The differences from the mockup accepted (the model rocking, the seven groups in section 2, "What is X?" first under Questions). Recorded for later (in the plan's phase 3): register the source of the standard GHS hazard statement wording and show the words beside the codes.
- **Change 1 (web):** no "Explore its structure" over 120 heavy atoms (`PARTS_MAX_HEAVY_ATOMS`, counted from the formula, `lib/molecule-page.ts` `heavyAtoms`/`showsParts`): 12 pages lose it (calcitonin, cholecystokinin, ghrelin, glucagon, liraglutide, semaglutide, tesamorelin, tirzepatide, vasoactive intestinal peptide, leptin, ivermectin, tannic acid).
- **Change 2 (ETL seed):** `epoxide` moved to just before `amine` in `structure_parts.yaml` (above both amine rules). Scopolamine: ester, epoxide, tertiary amine (was ester, tertiary amine, hydroxyl); hyoscine butylbromide: the same three parts, the epoxide now second; mupirocin: epoxide in place of hydroxyl; natamycin: epoxide in place of amine.
- **Change 3 (ETL seed):** the `amine` rule narrowed the way `tertiary-amine` is: `[NX3;H2,H1;!$(NC=O);!$(NS(=O)=O);!$(NC=N);!$(N=C);!$(N[!$([CX4])])]`, every atom bonded to the nitrogen a saturated carbon. No new rule for the nitrogens left out.
- **Change 3, the 51 molecules that lose the amine part, and what shows in its place:** nothing, one part fewer (19): 4-aminobenzoic acid, adenine, anthranilic acid, benzocaine, creatinine, cyclophosphamide, cytosine, guanine, hydralazine, indigo carmine, lamotrigine, mefenamic acid, melamine, methyl anthranilate, minoxidil, olanzapine, phenazopyridine, sulfamethoxazole, thiamine; no part left (1): meldonium; the ether oxygen (9): ADP, AMP, ATP, citicoline, cyclic AMP, FAD, GTP, metoclopramide, remdesivir; the ring system (9): aciclovir, benfotiamine, cefdinir, ceftazidime, ceftriaxone, clozapine, hydrochlorothiazide, nifedipine, prazosin; the benzene ring (6): agaritine, benzonatate, diclofenac, folic acid, imatinib, methotrexate; the hydroxyl (3): acetyl-CoA, betanin, NAD; the halogen atoms (3): furosemide, hydroxychloroquine, ticagrelor; the tertiary amine (1): daraxonrasib. Keep the amine part with one nitrogen fewer (6): amlodipine, clenbuterol, mirabegron, pramipexole, S-adenosyl methionine, valaciclovir. The narrowing takes out 66 lit nitrogens: 58 on an aromatic ring, 3 on a C=C (amlodipine, betanin, nifedipine), 5 bonded to N or P (hydralazine's end NH2, meldonium, daraxonrasib, cyclophosphamide, remdesivir).
- **Changes 2 and 3 together:** 61 molecules' parts change (60 remade, meldonium to no part); molecules with parts 719 -> 718, with none 192 -> 193. The drawing guard (`MFETL_DRAWING_SEEDS_CHANGED=1` on this Mac) listed exactly those 61 and nothing else; every structure_svg, pair drawing and repeat unit carried.
- **Change 4:** one-atom records (formula a single element symbol, `isSingleAtom`) show only formula and weight in Calculated (no XLogP3, polar surface area, H-bond donors and acceptors, rotatable bonds, complexity). Gold's "Aurum Metallicum" came from PubChem's synonym list (gold has no Wikidata names), the label name of a homeopathic preparation of gold; added to `synonym_do_not_use.yaml`, so gold's synonym line is empty; no title moved (frozen text identical). Not changed, for a later ruling: other elements carry similar homeopathic names on their line (Argentum metallicum on silver, Stannum metallicum on tin, Zyncum Metallicum on zinc, Niccolum metallicum on nickel, Silicium Metallicum on silicon, Thulium Metallicum on thallium, Stibium metallicum on antimony).
- **Change 5 (web):** Keep exploring orders its reasons: curated relationship, then a comparison the two share, then a structural neighbour of the same family or type in the hub's own words (`sharedKindLine`, the hub name's last word made singular: "Also a diabetes medicine"; family before type; "pungent" as an adjective), and the shared-groups sentence only with nothing better. **907 of the 1,783 cards change their reason, on 356 pages; 132 of them bring a different molecule into the first four.** Tirzepatide's liraglutide card now reads "Also a diabetes medicine". 42 distinct lines, each read.
- **Checks before the deploy (keys blanked):** ETL suite 1,233 passed, 1 skipped; ruff 130 (= main's 130); `mfetl sync-inputs` (f69fd345c58bfa08) then the pinned build three times (twice with the flag, once without as Monday runs) byte-identical over all 974 files under `data/` outside the cache, 0 PubChem POSTs; against main only the 61 molecule files' `structure_parts` and gold's `display_synonyms` changed. Web, the CI sequence as CI runs it: `rm -rf .next`, verify-snapshot OK, typecheck clean, `npm test` 323 passed and 43 skipped with no build, build 3,098 pages, 366 passed on the build. Frozen text against a build of `main` (`de88559`): every frozen string identical on 1,715 pages. Links (`scripts/molecule-links.mjs`): 915 pages, 13,650 links, 12,400 kept, 1,250 gone by ruling (the boards and the dose lens), 0 lost. Built sitemap 1,715; all 1,715 live sitemap addresses 200 on the build; the old 410s and /best/hottest 308 unchanged. `check-viewer.mjs` all passed. Lighthouse budget, phone (23 URLs, median of 3, Brave): passed; /m/caffeine 98, LCP 2.45 s, 279,587 B; /m/water 98, 2.38 s, 264,933 B; /m/tirzepatide 97, 2.53 s, 312,388 B (373,713 before change 1); /m/starch 97, 2.53 s, 285,844 B. Desktop (`lighthouserc.desktop.json`): passed; all four 100, LCP 0.53 to 0.57 s. IndexNow dry run against live `de88559`: 0 new, 915 changed, 0 removed. No other branch waiting in either repo (local `main` notes commits are inside the branch; `indexnow-dataset-2026-10`'s patch is already upstream). Screenshots for the review page re-taken (caffeine, tirzepatide, gold; scopolamine and diclofenac added) and looked at; the review page carries a note of the five changes.
- **DEPLOYED 2026-11-14 about 02:17 UTC on Garrett's word (given in the brief).** No news or weekly run in progress, no open data PR. ETL `main` eca7bab -> `eb429a4` (code `8968876`, data `eb429a4`; no workflow started); web `main` de88559 -> `cdc2e60` (sync `c995533`, code `99bfaee`, review page `cdc2e60`; the CLAUDE.md trim `5ff0aa8`/`7a842cf` rode along), GitHub deployment `7781159029` Production success. IndexNow run 43545568292: 1,715 -> 1,715, **0 new, 915 changed, 0 removed, 915 submitted, 915 accepted, audit exact**, `indexnow-last` -> `cdc2e60`.
- **Live (2026-11-14):** /m/caffeine, acetaminophen, ethanol, capsaicin, sodium-chloride, gold, tirzepatide, starch, collagen, water and scopolamine 200 at 1440 and 390, no console errors, no sideways scroll, every page looked at: the sections the data has, nothing empty. Caffeine: the 3D model starts by itself on a wide screen, face-on; each of the three parts lights; the marked pair with theobromine and "One methyl group apart."; "192 mg/kg, pure caffeine, rat, oral"; no dose lens, no sliders, no board link. Phone: no 3D library request until a tap (0 before, 1 after). JavaScript off: the drawing and every section's first layer. Titles, descriptions, og and twitter descriptions and H1 identical to `main`'s build on all 11; every FAQ question and answer is visible text. /tools/dose-lens, /best/deadliest, /best/safest and /tools/scoville 200. Live sitemap 1,715. Live Lighthouse, median of 3, mobile: /m/caffeine 99 (LCP 1.99 s), /m/water 96 (2.66 s), /m/tirzepatide 94 (2.94 s, a11y 96), /m/starch 95 (2.94 s), SEO 100, CLS 0, TBT 0; desktop: all four 100 (LCP 0.35 to 0.49 s). The dashboard's `event` table holds the test session's `structure_part` and `share` (Share clicked with the browser's share sheet stubbed, as `check-viewer.mjs` does; headless Brave's never resolves).
- **Monday 2026-11-16's acceptance, after this deploy:** `structure drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`; `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`; `compare drawings: 147 pairs (aligned 44, aligned+highlight 30, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`; `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`; "Made or remade this run: none." (unless a molecule or pair is new that week).
- `df -h /`: 383 GiB free at the start, 369 at the end; `.next`, `out`, `.lighthouseci` and the scratch build copies deleted after every build and run; the drop is not from this session's files (none left). Servers this session started (ports 3311) stopped by their process ids; none left running.
- **Tests changed:** `test_drawings.py` (scopolamine's three parts read directly; new: the epoxide above both amine rules, what the narrowed amine rule takes and leaves, its sentence true of every lit nitrogen, the named molecules); `test_drawing_guard.py`'s committed-snapshot line now 718/193.

---

# CLAUDE.md — moleculefinder-etl

Public ETL for MoleculeFinder. Pulls PubChem + Wikidata (+ Wikipedia pageviews),
transforms, and loads **Supabase + a static JSON snapshot** the web app builds from.
Full design: `../MoleculeFinder_Technical_Build_Plan.md` (sections 4–7).

## Golden rules (do not break these)
1. **License firewall.** Never ingest a BLOCKED source (DrugBank, HMDB, FooDB,
   FlavorDB, Leffingwell, ChEMBL). Route every source attach through
   `sources/registry.py::assert_not_blocked()`. Foods/smell come from hand-curated
   YAML, never FooDB.
2. **Label everything.** Every stored value gets a confidence via
   `transform/confidence.py` — `from_source` / `computed` / `inferred`. No exceptions.
3. **Descriptions are CC0 only.** Wikidata `schema:description`, never Wikipedia prose.
4. **Respect PubChem limits.** ≤5 req/s, ≤400/min. Use `sources/pubchem.py` (it
   throttles + caches). Cache raw responses so runs are resumable.
5. **Idempotent loads.** Upsert by natural key (`ON CONFLICT`); one `ingest_run`
   row per stage.
6. **THE SOURCE-LICENCE RULE (2026-10-23).** Every source has a licence class in
   `sources/registry.py`, and whether its values may be displayed is DERIVED from the class.
   A value reaches the snapshot only from a displayable source, and the export refuses
   (`transform/licence_gate.py`) if any value cites a source with no entry or one that may
   not be displayed. A new source, a new field or a new parser registers its source first.
   See "The source-licence rule and the registry" below.

## Commands
**STANDING ORDER (Garrett, 2026-10-21): local servers and local runs use BLANKED database keys** unless the
step genuinely needs the live database (a migration, a deploy check). Blank them on the command itself:
`SUPABASE_URL= SUPABASE_SERVICE_KEY= SUPABASE_DB_URL= <command>` (the `.env`/`.env.local` files hold the live
keys). **Every session stops its own servers and checks for leftovers before it closes:**
`lsof -nP -iTCP -sTCP:LISTEN | grep -E 'node|python'` must show nothing the session started. A leftover server
holding live keys was found on port 3000 on 2026-10-21.

**A build on this Mac is PINNED (2026-10-20): run `mfetl sync-inputs` first.** It downloads the exact
inputs main was built from (the weekly run's artifact); `mfetl all` then reproduces main, fetching only
what is genuinely new (a tranche's molecules). Without the sync, a pinned export refuses. See "Run A,
part 1" below. `MFETL_INPUTS=refresh` is a one-off local data refresh, never a code build.
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
mfetl seed --target 200      # small canon for a fast smoke test (scale to 10000 later)
mfetl all
pytest                       # offline tests must stay green
ruff check .
```
**On Garrett's machine `source .venv/bin/activate` silently gives you the WRONG python.**
The venv predates the Dropbox -> `~/137` move (2026-07-28) and its `activate` still exports
`VIRTUAL_ENV=/Users/garrettpoe/Dropbox/137/...`, a path that no longer exists, so the PATH it
prepends resolves to nothing and `python3` falls through to the system framework build, where
`rdkit` is not installed. The venv itself is fine. Call its binaries directly:
`./.venv/bin/python3 -m moleculefinder_etl.cli all`, `./.venv/bin/python3 -m pytest`. (The
`mfetl` console script has the same stale path baked into its shebang.) Recreating the venv
would also fix it; nothing in the repo depends on the old one.

## Status: LIVE on moleculefinder.com — canon is **498** (domain pointed 2026-07-14)
> The site is launched on its own domain and serves **498** molecules (489 Scope B core + 9 added for
> the boards). Since the original 489 rebuild (`scope-b-rebuild-STATUS.md`, historical): Everyday Worlds
> + Trails (`sources/seeds/{worlds.yaml,relationships.csv,why_it_matters.yaml}` compiled by
> `transform/relationships.py` → `trails` + `worlds.json`), curated brand names + odor thresholds
> (`sources/seeds/{brands.yaml,odor_thresholds.yaml}`), `has_3d`, greek-letter title normalization
> (`assemble._normalize_greek`), and the split `spiciest`/`pungent` boards. Supabase reconciled.

### Shipped + live (2026-07-10): M1 + M3-leaderboards + curation (batches 1 & 2)
`pipeline.py`'s five stages flow fetch → transform → load → export; `transform/assemble.py`
builds the per-molecule record. `mfetl all --target 200` produces a 125-molecule snapshot AND
(with Supabase creds) loads it. **M3:** `transform/leaderboards.py` emits self-describing boards
(metadata + enriched entries + `leaderboards/index.json`) that the web `/best` pages render.
**Curation, 55 overlays (was 5):** curated `types:` overlays fold into `kind:"type"` categories
(roam role pills + `/in/<type>`, ~16 clusters: vitamins/neurotransmitters/analgesics/steroids/…);
Sweetest board 2→9; `still_in_system` half-lives + `serving_mg` for theobromine/theophylline/nicotine
plus the OTC drugs (acetaminophen/ibuprofen/naproxen/melatonin) so StillInSystem fires on 8 across
0.75-14h; Hottest reframed as "Most pungent" (pure-compound Scoville: capsaicin 16M via
`capsaicinoid_ppm: 1000000`, piperine via a direct `scoville_shu` overlay); Most caffeinated dropped
(metric never wired, not an honest molecule board); `snapshot_export` prunes stale files; `_TYPE_NAMES`
fixes acronym labels (nsaid → NSAID). 42 offline tests pass; ruff clean. **Pushed + live; even with origin.**

**Color-as-Information (2026-07-11, pushed + live — commit `19a1cf6`):** for
`../MoleculeFinder-Color-System-Brief.md`. `transform/structures.py` now renders CPK-colored SVGs
(**verified recipe:** `updateAtomPalette` with **carbon = key 6** + `singleColourBonds` +
`setSymbolColour(#bdd6e6)` + `clearBackground=False` → uniform light skeleton, colored heteroatom
labels, transparent bg; since trust run 6, 2026-10-25, the palette covers every element, and since trust
run 7 every colour outside the ten is tuned into the ten's OKLCH band by one rule; see those sections). `transform/families.py` maps type-slug → family key (the web mirrors it in
`lib/families.ts`); `assemble.py` bakes `family` per molecule + `neighbor_family` per edge.
`transform/roam_layout.py` bakes a deterministic family-clustered constellation → `roam.json`
(emitted by `snapshot_export`). Regenerate all of it with `mfetl transform && mfetl export`.

**Design principle (Garrett's call):** leaderboards rank **molecules by intrinsic properties**
(sweetness, LD50, weight, pure-compound pungency). Food-shaped rankings (hottest sauces, most
caffeinated drinks) are a **separate future content type**, not a board metric. The food angle
already lives in `foods:` categories + the new type tags.

**SHIPPED — the 125 -> 489 Scope B rebuild is LIVE.** Read `../scope-b-rebuild-STATUS.md` first.
All four steps done, pushed, and deployed; Supabase reconciled to the 489. How it was built:
- **Step 1 — household seed + structureless hand-model path.** `sources/seeds/household_must_include.yaml`
  (38 must-includes). `canon.py`: `household_seed()`, `_synthetic_cid()` (hand-model rows get a stable
  **negative** CID), fetch **skips** hand-model rows; transform routes them to `assemble_handmodel()`.
- **Step 3 — buckets.** `transform/buckets.py` (labels + roam ring order; mirrors web `lib/buckets.ts`).
  `assemble.apply_scope_bucket()` stamps `scope_bucket`/`scope_family` + a `kind:"bucket"` category +
  `neighbor_bucket` on edges. `roam_layout.py` clusters by **bucket** and emits a `groups` legend.
- **Step 4 — DONE.** The 489 core is now the canon INPUT: `canon.build_scope_b_canon()` reads
  `sources/seeds/scope_b_core.csv` → exactly 489, each stamped with bucket/family, ranked by CSV
  pageviews, no notability net / no `--target`. The parquet schema carries `scope_bucket`/`scope_family`/
  `is_otc`/`dual_use` so `assemble_record` stamps all 489. Ran seed→fetch (471 CIDs)→transform (2240
  edges, 1124 hooks)→export; snapshot regenerated (489, `data/` committed). Supabase reconciled to
  the 489 post-deploy (targeted delete of the 37 stale cids + `load_all`) after fixing a
  `molecule_category` dup-key bug (`b882a07`; sweetener carries a bucket + a type slug `sweetener`).
- **CAS — DONE.** `assemble._extract_cas` pulls the first checksum-valid CAS from PubChem synonyms
  (checksum rejects same-shaped EC numbers) → `record.cas`; the web shows it beside the CID + JSON-LD.
Scope C (the 839-molecule drugs wing, `../drugs-wing-deferred.csv`) stays deferred.

## How it flows (disk-to-disk, resumable)
- `stage_seed` → `data/seed/canon.parquet` — canon: marquee names→CID
  (`pubchem.name_to_cid`, filter-2) + curated CIDs + Wikidata notability, ranked by pageviews.
- `stage_fetch` → `data/seed/fetched.json` — batched properties + synonyms; PUG-View
  Toxicity/GHS warmed into `data/raw_cache/`.
- `stage_transform` → `data/seed/molecules.json` — `assemble.py`; filter-4 applied.
- `stage_load` → Supabase upserts (idempotent) + `ingest_run`; **skips if no creds.**
- `stage_export` → `data/snapshots/` — per-molecule JSON + index + leaderboards + `featured.json`
  (molecule of the week, compiled from `sources/seeds/featured.yaml`; see its section below).
- `mfetl featured` (offline, not part of `all`) rebuilds only `featured.json` from the snapshot
  already on disk, keyed to its `meta.json` date, for previewing a seed edit. It never moves meta.json.

## Supabase / DB
- Creds in `.env` (gitignored): `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (= the `sb_secret_…`
  key). `mfetl load` uses supabase-py (REST). Refresh the web repo's snapshot copy with
  `npm run sync-data` there.
- **DDL/migrations: `mfetl migrate` (2026-10-19). NEVER ask Garrett to paste SQL into the
  Supabase dashboard** (his words: he wants a long-term fix where he does not log in each time).
  The REST keys cannot GRANT/REVOKE/CREATE, so migrations use `SUPABASE_DB_URL` in `.env` (the
  dashboard's Connect -> Session pooler string, password filled in; gitignored). `mfetl migrate`
  lists pending files; `mfetl migrate --apply` runs each in its own transaction with its row in
  `mfetl.migration_log` (a schema the Data API does not expose), then prints what the anon key may
  read. The first run records 0001-0003 as applied by hand (`migrate.PRE_LOG`) instead of re-running
  them. Needs `uv pip install --python .venv/bin/python3 "psycopg[binary]>=3.2"` (the `db` extra;
  the weekly run does not). The env has no pip: use uv. Proven end to end on a local Postgres in
  the live pre-deploy state: dry run changes nothing, apply leaves anon reading `molecule` and not
  `event`/`ingest_run`, a second apply is a no-op. A new migration still grants explicitly
  (`0003_grants.sql` and the raw-connection 42501 trap; `tests/test_migration_grants.py`).
  Pooler passwords can contain unescaped `@ # $ \` — `migrate.connect_kwargs` splits on the
  LAST `@` and passes kwargs, not a URL.
- **Rotating the database password (done 2026-10-21, after it was echoed into a session transcript by
  a shell `source .env` error).** The `postgres` login cannot change its own password (`ALTER ROLE`
  answers InsufficientPrivilege), so a rotation is Garrett's one dashboard step: Project Settings ->
  Database -> Reset database password -> Generate -> Copy; then
  `./.venv/bin/python3 scripts/set_db_password_from_clipboard.py` reads the clipboard, checks the new
  password connects before touching `.env`, swaps it in and clears the clipboard, printing no secret.
  Only `mfetl migrate` uses this password. **Never `source` or `.` the `.env` in a shell:** its unquoted
  password breaks shell parsing and the error prints the line. Read it with python-dotenv instead.

## PubChem gotchas (fixed in code — watch at 10k / on API drift)
- Property fields renamed: read `SMILES` (isomeric) + `ConnectivitySMILES` (canonical).
- Batched POSTs need ONE comma-separated `cid=1,2,3`; repeated `cid=1&cid=2` returns only
  the first CID.

## Traffic build plan 2026-09-05 — phases 0-3 DEPLOYED 2026-09-06 (`cd8eea1`, then `094d8e1`)
Phases 0-3 are live. What follows describes what they changed; the phase 4 + 7 section below
is the NEXT thing, built on `traffic-2026-09-tranche1` and NOT pushed.
Full spec: `../BUILD-PLAN-traffic-2026-09-05.md`. What changed in THIS repo:
- **Phase 0 — the refresh now reaches the site.** `etl.yml` no longer curls a Vercel deploy
  hook (that rebuilt the web app from its own July snapshot copy while this repo drifted 77
  molecule files ahead). A `sync-web` job checks out `moleculefinder-web` with a repo-scoped
  PAT, copies `data/snapshots/`, and opens a PR titled `data: weekly snapshot YYYY-MM-DD`.
  Merging is the deploy. A heartbeat-only week opens no PR.
  **⚠ Needs a `WEB_REPO_TOKEN` Actions secret on THIS repo before the workflow can run.**
- **Phase 1 — `assemble.build_description`** composes a unique 100-200 char description for
  every record from `sources/seeds/description_phrases.yaml`; a curated `why_it_matters` line
  leads it and stands alone when it already clears the floor. `why_it_matters.yaml` went from
  59 entries to **498**. `attach_descriptions` raises on a duplicate, a short one, or an
  em-dash.
- **Phase 2 — `toxicity.best_oral`** is the single LD50 selector (oral rat > oral mouse > oral
  any; sub-1 mg/kg dropped unless the slug is a named potent toxin). It feeds the Deadliest
  board AND the dose lens, so neither can rank an intravenous value under an oral heading
  again. `assemble_record` now carries `is_otc`/`dual_use`. `otc_allowlist.yaml` moved INTO
  this repo (Actions checks out one repo) and drives 7 `kind:"use"` hubs.
  `food_hubs.yaml` curates 13 food hubs by hand.
- **Phase 3 — 52 new hubs** (family / element / GHS-hazard / size-band / 8 more SMARTS) and
  **3 new boards** (lightest, safest, most-searched). `unify_category_kinds` forces one slug
  onto one kind corpus-wide; `prune_thin_categories` drops derived hubs under 3 members.

## Traffic build plan phase 4 + the automatic loop — DEPLOYED 2026-09-06 (`e937ca2`)
The weekly loop closed itself end to end on 2026-09-06: run 34064809022 opened
moleculefinder-web PR #2 (222 files), waited for its `ci` run on that exact sha, saw
`verify` succeed, squash-merged, and Vercel deployed `4a4e1ee`, which then triggered the
web repo's IndexNow workflow (222 URLs submitted, 222 accepted). Nobody clicked anything.
Three defects were found and fixed getting there; see the three commits after `9f6c934`.
- **Catalog tranche 2026-09-A: 498 -> 788 molecules** (`27b3a12`, minus the 5-row hold below). 295 rows appended to
  `scope_b_core.csv` under a new **`batch` column** (provenance: a tranche can be identified
  and lifted back out). 184 pharmaceuticals from `../drugs-wing-deferred.csv` at >=10k
  Wikipedia views/month (the plan says "the 206 pharmaceuticals at >=10k"; **206 is ALL rows
  at >=10k, of which 184 are pharmaceutical and 22 recreational**), plus 111 elements,
  materials and household chemicals from the top-500 remainder. The 89 recreational-drug rows
  stay deferred, gated on Garrett.
- **Two new buckets**, `prescription-medicine` and `element-material`, mirrored in the web's
  `lib/buckets.ts` + `--bucket-rx` / `--bucket-element`. The eight original buckets could not
  hold these honestly: OTC-vs-Rx is hand-decided per `otc_allowlist.yaml`, and 70 elements in
  `everyday-chemistry` (17 members) would be the periodic table wearing a household label.
- **`family` is now also the drug class** (ssri, benzodiazepine, beta-blocker...), so 39 new
  `/in/` hubs come free through the existing family-hub emission. 141 hubs, was 102.
  Every new family slug needs an entry in `description_phrases.yaml` or the description
  falls back to the word "compound", which is what phase 1 existed to remove.
- **290 new `why_it_matters` lines** (788 total), written from the structured record only.
- **Five rows HELD back before deploy** (Garrett, 2026-09-06) on the rule *not approved for
  human use in the US, UK or EU, or veterinary-only*: trenbolone, metandienone, ibutamoren,
  semax, xylazine. They live in `sources/seeds/deferred_rows.csv` with a reason each, and
  `tests/test_deferred_rows.py` fails the build if any reappears in `scope_b_core.csv` (they
  are high in `../drugs-wing-deferred.csv`, so the next tranche would otherwise re-add them).
  The rule is narrower than "controlled substance": fentanyl, amphetamine and the
  benzodiazepines are approved medicines and stayed. Oxandrolone stayed for the same reason.
  Side effect worth knowing: it also removed TWO `/in/` hubs, `anabolic-steroid` (3 -> 1) and
  `alpha-2-agonist` (3 -> 2), both auto-pruned under the 3-member floor. So the sitemap went
  964 -> **957**, not 959: five molecule pages and two hubs.
- `assemble_record` flags a fetched record with **no SMILES** as `macromolecule` (the
  no-figure page variant) while leaving `hand_model` false: pembrolizumab is an antibody with
  a real PubChem CID, and only a hand-modeled record may say "no single PubChem compound".
- **`sync-web` checks out the sha the `run` job pushed**, not the one that triggered the
  workflow. A bare `actions/checkout` gets the triggering sha, i.e. the tree BEFORE this run
  refreshed anything, so every weekly PR would have carried the previous week's data: the
  phase 0 failure again, one layer up. Caught on the 2026-09-06 dispatch, where the stale
  tree happened to equal the web repo's copy and the job said "already identical, no PR".
- **The weekly loop is now automatic** (`00e91de`). `sync-web` waits for the web repo's
  `verify` check on the PR it opened and **squash-merges when it is green**; the merge is the
  deploy. A red check leaves the PR open and fails the job (issue + email). It keeps exactly
  ONE open data PR: it pushes onto the open one's branch and closes any other as superseded,
  which is safe only because the snapshot is copied whole and never diffed.
  **Green is decided from the ACTIONS API by `head_sha`**, not from `gh pr checks`: *Checks is
  not a permission a fine-grained PAT can hold at all*, so the check-runs route was never open
  to this token. It requires the newest `ci` workflow run for the PR's exact head commit to be
  `completed`/`success` AND its `verify` job to be `success` (a run can conclude success with
  its only job skipped). `WEB_REPO_TOKEN` needs **Actions: Read** for this, plus **Issues: RW**
  for the superseded-PR comment; both were granted 2026-09-06 alongside Contents + Pull requests.
- Counts: 793 molecules, 793 distinct descriptions (100-209 chars, mean 137), 0 orphans,
  141 hubs, deadliest 232 entries, 97 tests, ruff clean.

### DEPLOYED 2026-09-08 — and the local raw_cache shipped a regression the loop caught
ETL `1b38269..aa0967b` (no deploy), then web `380c2e2..11c8bbb` (the deploy, live 13:26 UTC).
- **The determinism work holds on Linux CI.** The proving dispatch (run 34232247646) produced
  **zero synonym changes and zero `structure_svg` changes** against the snapshot built on macOS.
  `/m/omeprazole`'s served SVG is byte-identical before and after the deploy (11,509 bytes,
  sha256 `028384ff…`), which is the carry-forward doing its job across a platform change.
- **But my LOCAL `data/raw_cache` was stale, and it regressed 26 molecules.** The Wikidata
  cache on this machine held bulk-batch QIDs where the live source has the real items, and a
  PUG-View miss for omeprazole. `mfetl all` read that stale cache and wrote WORSE values into
  the snapshot I shipped: 22 `wikidata_qid` (alanine `Q218642` -> `Q106345485`, glycine
  `Q620730` -> `Q106345678`, taurine `Q207051` -> `Q106345481`), 11 `summary` back to "chemical
  compound" (taurine, hesperidin...), and omeprazole's oral LD50 to null. **I misread these in
  the run-3 report as an upstream refresh; they were the opposite.**
- **The weekly loop caught it unattended**, which is exactly what part B of run 2 was built for:
  CI fetched fresh, corrected all 26, pushed `c01ce71`, opened web PR #3, waited for CI, and
  squash-merged at 13:33 UTC. Live within four minutes of the regression being detected.
- **Lesson, and why `data/raw_cache` was wiped in the cleanup:** a stale local cache silently
  overwrites good data, and nothing in the pipeline notices, because a cache hit looks exactly
  like a fetch. Worth an expiry on the Wikidata and PUG-View entries. The PubChem property and
  synonym caches are safe (their content genuinely does not change); the derived ones are not.

## Run 4 (2026-09-08) — the raw_cache can no longer ship a regression. DEPLOYED 2026-09-09
ETL `main` at `be1e92e`, web at `e40eb22` (its own deploy; nothing deploys from this repo).
Answers the lesson at the end of the run 3 section: "a stale local cache silently overwrites
good data, and nothing in the pipeline notices, because a cache hit looks exactly like a
fetch." **Verified after deploy:** dispatch 34341534405 ran 11m12s against the previous
4m52s (+6m20s, the one-time PUG-View re-warm of 770 CIDs whose restored cache entries were
undated), the guard logged no refusal, the snapshot came out byte-identical, and sync-web
reported "web repo snapshot already identical — no PR needed".

- **`sources/cache.py`** — every cached entry now carries the UTC instant it was fetched
  and whether THIS run fetched it. An entry written before the envelope existed reads back
  as *unknown age*, and unknown age is never fresh, so the very entries that caused the
  incident cannot be reused even once more.
- **Only the DERIVED sources expire.** Wikidata items get merged and split and PUG-View
  annotations get added to, so a stale copy of either is a claim about the past presented
  as the present: `descriptions.json`, `notable.json` and the per-CID PUG-View files now
  have a TTL (`MFETL_WIKIDATA_TTL_DAYS`, default **6**; `MFETL_PUGVIEW_TTL_DAYS`, default
  **30**). **The PubChem property and synonym caches are unchanged, on purpose** — a CID's
  formula, weight and name list are what that CID *is*, and a test pins that they keep no
  date. 6 and not 7 because the cron is weekly and CI carries `data/raw_cache` forward
  (`actions/cache` save+restore, so a stale entry can persist in CI too): a 7-day window
  would sit on the boundary and scheduler jitter would decide whether Wikidata got re-read.
- **`load/snapshot_guard.py`, the backstop.** `snapshot_export.export()` writes nothing
  until it has compared the records against the snapshot already on disk. The rule is not
  "these fields may never change", it is: **a protected field may only regress if the input
  behind the new value was fetched live in this run.** Three protected shapes, which are
  the three the incident had: a `summary` reverting to "chemical compound", an existing
  `ld50_mg_per_kg` going null, an existing `wikidata_qid` changing to a different one
  (filling a null is not a regression). A live fetch is by definition fresher than anything
  on disk, so **the weekly CI run that corrected all 26 passes untouched**; a cache hit is
  not, so the run that caused them stops. `MFETL_ALLOW_REGRESSION=1` overrides and logs
  every molecule it let through, because a deliberate rule change (tightening
  `toxicity.best_oral`) legitimately drops values and must stay shippable.
- **Freshness is NOT stored on the records or in `canon.parquet`.** Both are committed, and
  a timestamp that moves every run would put all 788 molecule files (or the parquet, which
  gates the workflow's heartbeat) into every weekly diff: exactly the churn run 3 removed.
  It goes in gitignored `data/seed/freshness.json` beside `fetched.json`, merged across
  stages so `seed` records Wikidata and `transform` records PUG-View without either
  erasing the other. An input a run never touched counts as not-live, so a partial re-run
  cannot launder a stale value in.
- **`tests/test_cache_safety.py` replays 2026-09-08 with the real values** (alanine
  `Q218642` -> `Q106345485`, taurine's summary back to "chemical compound", omeprazole's
  4000 mg/kg nulled) and asserts the export is refused *and* that the good snapshot is
  still whole on disk afterwards. Verified the test is load-bearing: remove the one
  `snapshot_guard.check` line and it fails. 24 tests here, 151 in the repo, ruff clean.
- **Not run at the time:** a live `mfetl all`. `data/raw_cache` was empty after the run-3
  cleanup, so a full run would have been a fresh fetch of the whole catalog and therefore a
  data refresh riding on a code deploy. The wiring was proven by offline tests against
  mocked WDQS/PUG-View. **That gap hid a real bug for a full deploy cycle — see run 5.**

## Run 5 (2026-09-09) — the Wikidata refresh was dead, and had been since run 2
Branch `fix-wikidata-post`. Run 4's TTL work exposed a latent bug and then a second one
behind it. Neither was caused by run 4; run 4 is what made them visible.

- **HTTP 414: the refresh had silently stopped happening.** `descriptions_for_cids` inlines
  one `VALUES` entry per CID, so the query LENGTH is the size of the catalog, and it was
  sent as a GET, i.e. in the URL. Measured: **the GET form breaks between 612 and 613 real
  CIDs** (~4,757 chars of query; the ceiling is characters, not CIDs, since real CIDs run 4
  to 8 digits). The catalog reached 770 in run 2's tranche. Before run 4 this never fired
  because the cache only ever queried the *missing* CIDs, which was 0 on a warm cache; the
  6-day TTL expires all 770 at once, and every run since had been failing with a warning
  nobody read, producing an identical snapshot and reporting success.
  **Fixed by POSTing** the query (`sparql(..., method="POST")`), where there is no URL
  ceiling and which stays correct as the catalog grows. Live: 770 fetched in one request,
  1.5 s.
- **A failed Wikidata query is now a FAILED RUN**, not a warning, and the message carries
  the exception class and text. The fallback is safe (values kept, marked not-live, so
  `snapshot_guard` refuses any regression built on them) and *that safety is exactly what
  let this hide*. `MFETL_ALLOW_STALE_WIKIDATA=1` restores the warning for a deliberately
  offline run.
- **One PubChem CID is not one Wikidata item, and "first binding wins" was arbitrary.**
  With the POST working, the first live run wanted to change **15 QIDs and 13 summaries**
  and three of those summaries were `"chemical compound"` written over good prose
  (fluorine, mercury, vasopressin), plus carbon, phosphorus and lead swapped off their
  element items onto allotropes. Cause: **70 of the 769 CIDs have two Wikidata items sharing
  the same P662** (element vs allotrope, hormone vs compound), and the code took whatever
  order WDQS returned. That order is stable between back-to-back queries but had already
  moved for 15 CIDs since the snapshot was built. **The export guard would have allowed all
  of it**, correctly by its own rule: it asks whether a value came from a live fetch, and
  these did. Fresh is not the same as right.
  `wikidata._choose_item` now decides: **never a placeholder description over a real one,
  then the lowest Q-number** (the oldest item, a good proxy for canonical: Q623 carbon,
  Q650 fluorine, Q674 phosphorus, Q708 lead, Q925 mercury all predate the items shadowing
  them, and the `Q1063456xx` bulk-import items behind the 2026-09-08 regression sort last by
  construction). Result against the committed snapshot: **759 of 769 CIDs keep the QID they
  had; 10 change; 7 of the 8 summary changes remove a `"chemical compound"`; none add one.**
  Repeating the query picks the same item for all 769.
- Live proof from the Mac (`mfetl seed`, the Wikidata stage alone): 770 queried, **769
  returned a QID** (1 CID has no Wikidata item), **770/770 recorded live** so the guard
  accepts them as fresh fetches. `canon.parquet` was restored afterwards so the branch is
  code-only and CI produces the data change through the normal loop.
- 163 tests (was 155), ruff clean. New tests pin: a 900-CID query is built as a POST with
  the query in the body and the bare endpoint as the URL; a failed query raises with the
  exception class and message; the override downgrades it; and item selection is stable
  under row reordering, prefers a real description, sorts Q-numbers numerically, and never
  lets a bulk-batch item displace a real one.
- **Worth knowing:** the guard cannot tell "fresh and correct" from "fresh and arbitrary".
  Making the placeholder-summary check freshness-independent (a `"chemical compound"`
  summary is never an improvement, however fresh) would have caught this class directly.
  Not done here; done in run 6 (next section).

## Run 6 (2026-09-12) — feedback triage: the classifier, the placeholder, the date. DEPLOYED 2026-09-12
Branch `traffic-2026-09-feedback` from `56d3342`. Scope: the MF 6 items of
`../network/FEEDBACK-TRIAGE-2026-09-12.md` that live in this repo (the web half is in the web
CLAUDE.md). Four commits:
- **MF-3, `d00bcf3`: a carboxylic acid needs a carbon or a hydrogen on the carboxyl carbon.**
  `[CX3](=O)[OX2H1]` matched a carbonyl carbon bonded only to oxygen, so bicarbonate and its
  sodium, potassium and ammonium salts sat in `/in/carboxylic-acids` (carbonic and carbamic
  acid would have too). Now `[CX3;$([CX3H1]),$([CX3][#6])](=O)[OX2H1]`.
  `tests/test_categories.py` pins all 13 functional groups (107 cases, at least two positives
  and two negatives each), plus a test that the OLD pattern really matched the carbonates, so
  the negatives are load-bearing. A group added to `FUNCTIONAL_GROUPS` without cases fails.
- **MF-6, `12b857b`: the placeholder summary is refused even when fetched live** (run 5's
  open item; tranche 2 no longer carries it). The LD50 and QID keep the live-fetch rule. A
  summary reverting to "chemical compound" never passes, whatever its provenance, because
  fresh is not the same as right. `MFETL_ALLOW_REGRESSION=1` still overrides.
- **`0fc0080`: `data/snapshots/meta.json` = `{"refreshed": "YYYY-MM-DD"}`,** which the web
  prints as "Data refreshed" (MF-9). Not in the prompt's ETL list: the web item needed a
  snapshot field and none existed. `export()` renders every output first, compares it with
  disk, and moves the date only when a file differs or is pruned, so a quiet week stays
  byte-identical (tested). No per-record timestamp, for the run-3 churn reason.
- **Data, `8798ebb`: exactly four molecule files, plus meta.json.** The prompt said "from the
  cache", but `data/raw_cache` was empty (the run-3 cleanup wiped it), so:
  1. **Pass 1** at origin/main code, live: seed, fetch, transform, export called directly (no
     Supabase load). 18 minutes, most of it PubChem backing off at the start. Upstream drift
     since the 2026-09-09 snapshot: the synonym lists of 12 molecules. No summary, QID, LD50 or
     category moved; the guard was silent.
  2. **Pass 2** at the new code from that cache: 1.9 s, no network. Pass 1 to pass 2 changes
     `ammonium-bicarbonate`, `bicarbonate`, `potassium-bicarbonate` and `sodium-bicarbonate`,
     each losing `carboxylic-acids` and nothing else (descriptions included). 165 of 166 hubs
     unchanged; `/in/carboxylic-acids` 150 to 146; nothing joins any hub.
  3. The 12 drifted files, `index.json` and `canon.parquet` (content-identical, re-encoded)
     restored from HEAD, so the commit carries the classifier's effect and nothing upstream.
     Monday's scheduled run publishes the synonym refresh through the normal loop.
- **Second pass before the deploy (Garrett, same day): `display_synonyms` on every record.**
  `assemble.display_synonyms`: Wikidata's English label, then its aliases in Wikidata's order,
  then the stored PubChem synonyms; a name is kept only if it starts with a letter, holds only
  letters, spaces, hyphens and apostrophes, is 25 characters or fewer, is not all capitals
  beyond 5 characters, and is not the title in any case; case-insensitive de-dup, first four.
  756 of 788 records get at least one (652 get four). The web prints them under the H1 and
  takes the first, capitalised, as the title's parenthetical.
  - **The names come from the Wikidata API (`wbgetentities`), not GROUP_CONCAT in the POST
    query**, which is what the prompt named. Measured: WDQS returns an item's aliases in a
    server-dependent order (the same query three times, a minute apart, three backend servers:
    13 of 136 items came back reordered, same sets), so it cannot be both "Wikidata order" and
    deterministic. `sources/wikidata.py::names_for_qids` reads each item's stored order, 50 ids a
    request, for the QID the unchanged run-5 selection chose. Cached in the same descriptions
    entry (an entry with no `aliases` key is a miss), carried through `canon.parquet` as
    `wikidata_label` and `wikidata_aliases` with pinned types.
  - **The label leads the aliases** because for acetaminophen "paracetamol" is Wikidata's English
    label and "acetaminophen" only an alias; from aliases alone, Paracetamol never appears.
  - Data: the cache had been wiped at the last cleanup, so this fetched live again (7 min).
    Against the same inputs the only change is `display_synonyms` on all 788 files plus the two
    parquet columns. The 12-molecule PubChem synonym refresh rides along this time: restoring
    those files from HEAD would have dropped the new field from them.
- 322 tests, ruff clean. **Deploy order unchanged: ETL main first (no deploy), then web main.**
  The first CI run after the merge keeps `refreshed: 2026-09-12` unless the data moves.
- **Round two before the deploy (Garrett, same day): near duplicates, the parenthetical, one
  LD50.** Code `8e8dd8c`, data `3a80ffb`, regenerated from the kept `data/raw_cache` in seconds
  (fetch, transform, export; no seed, so `canon.parquet` did not move). Against the previous
  snapshot only molecule files changed; index, roam, worlds, comparisons, meta and all eight
  boards are byte-identical.
  - **`display_synonyms` drops a near duplicate of the title**, case-insensitively: a name that
    contains the title, sits inside it, or is within two letters of it (Levenshtein), also
    compared with the title's Greek letters spelled out ("beta-alanine" under β-Alanine). The
    four are counted after the filter. 996 names left 526 lines; 708 records keep a line (was
    756). The rule is literal and takes some real names with it: "Cipro" (inside
    Ciprofloxacin), "Naprosyn" and "chlorpheniramine" (two letters from Naproxen and
    Chlorphenamine), "sodium citrate" (inside Trisodium citrate).
  - **`title_synonym`, the title's parenthetical, is chosen here** (`assemble.title_synonym`,
    stamped by `attach_title_synonyms` after the descriptions), because its first rule needs the
    Wikidata label and the web never sees it: never when the title has a parenthesis; the label
    when it survived the display filters; else the first display synonym the description or
    why_it_matters text uses as a whole word; else none. 135 chosen (34 label, 101 text); the web
    renders 111 (24 would pass 65 characters). **44 of the 111 are drug brand names** (Fluoxetine
    (Prozac), Ibuprofen (Advil)), and a few name something other than the molecule because
    PubChem lists it as a synonym: Apigenin (Chamomile), Ephedrine (Ephedra), Estradiol
    (Estrogen). Both are Garrett's call and not decided.
  - **`toxicity.primary_ld50` is the one LD50**: oral rat, then oral mouse, then any oral
    (`best_oral`; a sub-floor oral value is dropped, not demoted), then the lowest value by any
    other route, ties broken on route then species. `_apply_primary_ld50` stamps `ld50_*` and
    moves that row to the front of `toxicity`, so the Safety panel's first row is the value the
    dose hook, the boards and the /vs tables read. **The dose hook and the Deadliest and Safest
    boards take it only when it is oral** (`leaderboards.ORAL_ONLY`): the boards' copy says oral,
    and the lens must never scale an injected dose. Effect: `toxicity` order on 56 records,
    `ld50_*` filled on 42 whose values are all by another route (oxymetazoline's 0.8 mg/kg oral
    is a sub-floor artifact, so its 1.1 by another route leads). No LD50 value, hook, description
    or board entry changed. A curated `dose_poison` overlay still pins the value (caffeine,
    capsaicin), each the row the rule picks anyway.
  - 354 tests (was 322): `tests/test_one_ld50.py` pins the selector and that the panel row, the
    hook and the boards read one row; `tests/test_display_synonyms.py` pins the near-duplicate
    rule and the parenthetical. Ruff clean.
  - **Found here, fixed in round three: the Iodine record was hydroiodic acid.** `scope_b_core.csv`
    row 475 mapped Iodine to CID 24841, hydrogen iodide (formula HI, CAS 10034-85-2, Wikidata
    Q908093). The page had shown HI's formula and CAS since the Scope B rebuild, and the label rule
    printed "Iodine (Hydroiodic acid)" in its title.
- **Round three before the deploy (Garrett, same day): a do-not-use list, and Iodine as I2.**
  Code `f62a953`, seeds `6574ccd`, data `daabe56`.
  - **`seeds/title_synonym_do_not_use.yaml`** lists names the parenthetical never uses, each with a
    reason, passed over by both rules (`assemble.title_synonym_do_not_use`, casefolded): the four
    Garrett named (chamomile, ephedra, estrogen, cochineal) and two found re-reading every
    remaining parenthetical, vitamin A (a group of compounds, under Retinol) and fused quartz (one
    glass made of silicon dioxide). Brand names stay, and so do everyday product names on the same
    reasoning (Bleach, Mothballs). The listed names still show on the synonym line under the H1.
    A test fails if any committed snapshot title uses a listed name. 357 tests, ruff clean.
  - **Iodine is CID 807 (I2)** in both `scope_b_core.csv` and `household_must_include.yaml`. Only
    CID 807 was fetched live (Wikidata Q2064483 "diiodine" and its PubChem properties, synonyms,
    Toxicity and GHS); the rest came from the cache. The swap changed iodine's own file, its
    search-index entry, the six leaderboard files its row moved in (its oral rat LD50 of 14,000
    mg/kg puts it on Deadliest at #222 and Safest at #13) and its canon.parquet row, and nothing
    else: no hub gained or lost a member other than iodine, and roam, worlds, comparisons and meta
    are byte-identical. Iodine leaves the compressed-gas and corrosive hubs and joins irritant and
    environmental-hazard; it gains the dose hook, so the web shows its Relative acute toxicity
    block. Its synonym line reads "Jod · Eranol · Iosan superdip · Jood", and it has no
    parenthetical ("diiodine" contains the title).
- **DEPLOYED 2026-09-12 on Garrett's word.** This repo's `main` fast-forwarded to `6ea1d68` (no
  deploy), then web `main` to `ee090a5`, Vercel Production ready at 22:34:51 UTC. Live checks,
  IndexNow and Lighthouse are recorded in the web CLAUDE.md. **The ETL dispatch was not run**, for the
  reason below.
  - **Resolved the same evening: the Supabase iodine row.** Supabase still keyed slug `iodine` to CID
    24841 (molecule id 809), and `load_all` upserts on `cid` with `molecule.slug` unique, so the next
    load would have failed inserting CID 807. Garrett authorized the one-row fix, sent as exactly
    `update molecule set cid = 807 where id = 809 and cid = 24841` through the REST API with the
    service key (no direct database password is kept locally): 1 row changed, and row 809 is the only
    row carrying CID 807 or 24841.
- **After the deploy, same evening: the loop, the loader, and the synonym line.**
  - **ETL dispatch 34724364616:** the load succeeded (788 molecules; `toxicity_value` 831 with iodine's
    three rows). Its snapshot differed from `main` in 12 molecules' PubChem synonym lists plus
    index.json (`90cdb69`), so sync-web opened web PR #5, which the loop verified and merged; Vercel
    deployed it and IndexNow accepted its 17 URLs. Two of those changes show on pages: doxycycline's
    line has Vibramycin where Doxychel was, and pantoprazole's gains Protonix and with it the title
    "Pantoprazole (Protonix)". **Why they moved:** the local raw_cache was wiped and re-fetched live
    on 2026-09-12, while CI's `syn60` entries are older and never expire, so the two caches disagree
    for those 12 molecules (cannabigerol, coenzyme-q10, doxycycline, erythromycin, etomidate,
    lisdexamfetamine, methadone, montelukast, naproxen, natamycin, pantoprazole,
    sodium-lauryl-sulfate). Any local regeneration flips them back: restore those files and
    index.json from `main` before committing local data, or the next weekly run opens a PR to undo it.
    (Since `5031441` the synonym entries expire, so this split should close with the first weekly
    run after it; see the last follow-up below.)
  - **`supabase_loader.rekey_moved_slugs`** (`0a83290`): before the molecule upsert, a slug whose
    existing row carries a different CID is re-keyed, `update molecule set cid = <new> where id = <id>
    and cid = <old>`, checked to change exactly one row, so a catalog correction like Iodine no longer
    stops the loop. A new CID another row already holds fails loudly instead of guessing. Counted as
    `rekeyed` in the ingest_run notes; `tests/test_load_rekey.py`.
  - **The do-not-use names leave the synonym line too** (`2b42778`): `display_synonyms` drops them
    and the next name moves up; the list is now `seeds/synonym_do_not_use.yaml`
    (`synonym_do_not_use()`). Data `20d4c23`: apigenin, carmine, ephedrine, estradiol, retinol and
    silicon-dioxide change that line and nothing else, and the snapshot differs from `90cdb69` only
    there. 363 tests, ruff clean.
  - **Two slips on `main`, both corrected forward; nothing ran or deployed in between.** `0a83290`
    also carried the staged seed rename, so for a few minutes the code read a missing file (an empty
    list) until `2b42778`. `bcafea3` meant to carry only the six lines but also carried the 12
    local-cache synonym lists and index.json (a restore step failed on zsh word splitting and its exit
    code went unchecked); `20d4c23` put those back exactly as `90cdb69` has them.
- **Last follow-up (2026-09-13 UTC, Garrett): the siblings, garbled names, and a synonym expiry.**
  Code `5a67549` (names and rule) and `5031441` (expiry), data `b50cc75`.
  - **Eight more do-not-use names**, the ones that moved up once the first six left their lines:
    oestrogen (estradiol); Mormon Tea and Mahuang (ephedrine); C ochineal and red food coloring
    (carmine); quartz glass, vitreous silica and fused silica (silicon dioxide).
  - **A one-letter word followed by a space marks a garbled name** (`assemble._GARBLED_NAME`, checked
    in `_readable_name`, so it governs the synonym line and the parenthetical; the search list is
    untouched). Words split on spaces, so "E-Z Prep", "baker's ammonia" and "vitamin A" stay. On the
    committed lines it took C ochineal, L Thyrox, L Thyroxin beta and L Thyroxin Henning
    (levothyroxine), E Mulsin and E Vicotrat (tocopherol), L Valylacyclovir (valaciclovir), and,
    being literal, two real names: neovitamin A acid (isotretinoin) and K citrate (potassium
    citrate). Isotretinoin's next name is Accutane, which its description uses, so its title is now
    "Isotretinoin (Accutane)". Data: nine molecule files (display_synonyms, plus isotretinoin's
    title_synonym) and meta.json (refreshed 2026-09-13, the UTC date). No other field or file moved.
  - **The PubChem synonym cache expires after 30 days** (`SYNONYMS_CACHE_TTL_DAYS`, env
    `MFETL_SYNONYMS_TTL_DAYS`), the same as PUG-View. `pipeline._fetch_cached(..., max_age_days)`
    writes syn60 entries in the `sources.cache` envelope; the props cache stays undated and permanent.
    The prefix is still syn60: an existing entry is a bare list, unknown age, never fresh, so the first
    run after this re-fetches every list once. Synonyms record no freshness; the export guard does not
    protect them.
  - **The cold case, measured at full size before relying on it** (the run-4 lesson): every syn60
    entry undated, all 770 PubChem CIDs (788 minus the 18 hand-modeled), through `mfetl fetch` against
    live PubChem: 6 batched POSTs (150 CIDs each, then 20), all HTTP 200, 6.1 MB of responses, 7.1 s
    for the whole stage. PubChem's X-Throttling-Control read Green on every response (request count
    and request time at most 1%). The warm re-run made 0 requests in 0.6 s. The weekly `run` job has
    no `timeout-minutes` (GitHub's 360-minute default); its `mfetl all` step took 94 s on 2026-09-12
    and 625 s on the 2026-09-09 PUG-View re-warm, so a synonym re-warm adds seconds. Locally the one
    undated syn60 file left is CID 24841, iodine's old record, which nothing fetches now.
  - **The 12-file split, restored once more.** The regeneration flipped the same 12 files and
    index.json; they were put back from `main` and checked identical before `b50cc75`.
    **Monday's scheduled run (2026-09-14) is the one that closes it:** CI's syn60 entries are all
    undated, so it re-fetches every list and should open and merge a data PR carrying those 12 as
    PubChem has them now. On pages that means doxycycline's line has Doxychel again where Vibramycin
    is, and pantoprazole's line has Zovanta where Protonix is, which takes "(Protonix)" off its title.
    That PR is the loop working, not a regression. Afterwards a local and a CI fetch can still disagree
    if upstream moves between them, but for at most one expiry window instead of forever; keep diffing
    synonym-only files against `main` before committing local data.
  - 380 tests (was 363), ruff clean. New tests pin both sides of the rule, replay levothyroxine's and
    carmine's lines, check that no committed page shows a name the filters drop, and pin the expiry:
    a dated entry, a hit at 29 days and a re-fetch at 31, an undated list re-fetched once in one pass,
    a CID with no synonyms kept as a dated miss, and `stage_fetch` passing the TTL for syn60 and none
    for props (that test caught the call site missing its argument before the commit).
- **The first weekly runs after it, recorded 2026-09-23: Sep 14 failed in the load, Sep 21 went
  green cold.** Code `6548a72`.
  - **Why Sep 14 failed (run 34838019124, issue #2):** stage 3, the Supabase load. The per-molecule
    synonym DELETE for molecule 3 (the child-table replace in `load_all`) came back **504 Gateway
    Timeout** from the proxy in front of PostgREST, 5 s after the DELETE before it succeeded, and
    nothing retried it: the loader called `.execute()` once, and postgrest's own `send_with_retry`
    covers only a GET answered 503 or 520. Stages 1 and 2 had finished, including the predicted
    re-fetch of all 770 synonym lists.
  - **Decision: a bounded retry on that call**, `supabase_loader._execute_idempotent`: 3 attempts,
    5 s and 10 s apart, on a dropped connection or a 429/500/502/503/504 from the gateway (the set
    `pubchem` retries). Each retry logs a warning and the third failure raises the gateway's own
    error, so the run still fails loudly. A database error is never retried. The DELETE is 1,085 of
    the load's 1,099 requests. The other 14 are not wrapped: the 9 upserts and the one read are
    idempotent and could take the same wrapper if one ever times out; **the 4 inserts must not** (a
    timeout does not say whether the rows landed, and a second insert could store them twice).
    `tests/test_load_retry.py` replays the 504 through the real postgrest client; with the old call
    site its load test fails on the exact Sep 14 error. 386 tests, ruff clean.
  - **Sep 21 (run 35595148008) was a full cold run, not a restore of Sep 14's cache.** GitHub
    deletes an Actions cache nobody has read for 7 days: Sep 14's was saved at 11:25 UTC, the Sep 21
    restore ran at 11:38 UTC and found nothing. So everything was fetched live: Wikidata (770),
    PubChem properties and synonyms (6 batched POSTs each, 150 CIDs a POST; synonyms took 9.4 s)
    and PUG-View (770 CIDs, 6 minutes); 8m23s in all, green. The PubChem client logs neither the
    X-Throttling-Control header nor its own retries, so the CI log cannot say what the throttle read
    or prove that no POST was repeated. **The cron sits on that 7-day boundary:** it is set for 06:00
    UTC, but GitHub started it at 11:24 and 11:38 these two Mondays, so whether a weekly run starts
    warm is decided by scheduler delay. Cold costs about 6 minutes and ~1,550 PubChem requests,
    inside the limits.
  - **The prediction above was half right.** The Sep 21 data PR (web #6; Production deployment of
    `a4939ba` succeeded; IndexNow 50 submitted, 50 accepted, audit exact at 1107) took the local
    Sep 12 lists for 5 of the 12 split files (cannabigerol, etomidate, montelukast, naproxen,
    natamycin), a third version for sodium-lauryl-sulfate (a stored name only; its page line did not
    change), and **kept CI's lists for the other 6** (coenzyme-q10, doxycycline, erythromycin,
    lisdexamfetamine, methadone, pantoprazole). Doxycycline still shows Vibramycin, and pantoprazole
    keeps Protonix and "(Protonix)" in its title. A live PubChem request from the Mac on 2026-09-23
    selects CI's version for both, so it was the local Sep 12 fetch that caught a state PubChem no
    longer serves. Either way the split is closed: CI and a local fetch agree today. The PR also
    carried the cold PUG-View refresh: LD50s for chlordiazepoxide (537 mg/kg, oral rat) and
    ketoconazole (702, oral mouse), both gaining the dose block; more GHS for carfentanil (joins
    health-hazard and irritant) and formic acid (joins environmental-hazard); and four synonym lines
    (clindamycin gains Cleocin, daraxonrasib Rasonque, oxytocin Pitocin, galactose's "cerebrose" is
    capitalised).
- **Sep 28 failed in the EXPORT, not the load: the guard refused an upstream Wikidata edit.**
  Run 36422607328 (schedule, started 12:33 UTC, warm cache `pubchem-raw-35912517716`), issue #3,
  failure heartbeat `be338df`. Stage 4, `snapshot_guard.check`, raised `SnapshotRegression`:
  `dicalcium-phosphate (summary): 'chemical compound CaHPO₄' -> 'chemical compound'`, fetched live.
  **Not the Sep 14 DELETE and not transient:** all 1,099 Supabase requests answered 2xx, the load
  finished (788 molecules), and the retry logged no warning. Zero PubChem POSTs (warm cache), so no
  throttle lines; the throttle log is still unexercised. **Cause, upstream and legitimate:** on
  2026-09-25 08:19 UTC a Wikidata editor reset Q414619's English description to "chemical compound"
  (the formula became a `mul` alias; ~20 languages in one sweep). Same item, same QID, one item for
  CID 24441, so `_choose_item` had nothing to choose. The guard's placeholder rule (run 6, MF-6)
  refuses that however fresh, and nothing a later run does changes the answer, so **every Monday
  would have failed the same way** until a person stepped in, over a field no page shows (the page
  reads `description` first; all 788 have one). The retry stays at 3 attempts: this was not the DELETE.
  - **Fix, `assemble._carried_summary`** (beside `_carried_svg`, fed by the same prior snapshot): when
    the canon row carries the SAME QID as the shipped record and only the placeholder, the shipped
    summary is kept and the run logs `summary: kept <slug>'s shipped ...`. A real new description
    still replaces the old one; a record that shipped the placeholder keeps getting it; a placeholder
    arriving with a DIFFERENT item (the 2026-09-09 shape) is left to the guard and still stops the
    run. It happens at assembly, so Supabase and `worlds.json` get the kept text too (on Sep 28 the
    load had already written the placeholder to Supabase before the export refused).
    `wikidata.is_placeholder` is now the one predicate that item selection, assembly and the guard
    share. `tests/test_summary_carry.py` (11) replays the day with the real values end to end through
    the export; with the carry disabled 3 of them fail, including the Sep 28 export. 453 tests, ruff
    clean.
  - **Local full-size check before the push:** `seed` (Wikidata live, 770), `fetch`, `transform`, then
    the guard read-only against the committed snapshot. The carry fired for dicalcium phosphate only;
    no summary or QID regression. The guard did flag chlordiazepoxide's and ketoconazole's LD50s: this
    Mac's PUG-View cache is from Sep 12 and predates the Sep 21 CI refresh that found them (the guard
    catching a stale local cache, as built; CI's cache has both). One real upstream summary edit rides
    in the next data PR (folic acid, `vitamin B9; nutrient essential for DNA synthesis` ->
    `compound, a vitamer of "vitamin B9"`, not displayed). `data/` restored from HEAD afterwards.
  - **Worth knowing:** 29 shipped summaries read "chemical compound" plus a qualifier, and phenol's
    (`chemical compound C6H5OH`) has exactly the shape that editor cleaned up. If it goes the same way,
    the carry keeps it and the run stays green.
  - **The week redelivered the same evening** (fix `aeda8bf`, pushed; no workflow ran on the push).
    Dispatch run 36492622117 (22:28 to 22:33 UTC), all green. `run` 2m43s: restored the failed run's
    cache (`pubchem-raw-36422607328`, so Wikidata still fresh from 12:34 and not re-read), zero PubChem
    POSTs so still no throttle lines, the carry line for dicalcium phosphate and no other, load 788
    with every request 2xx and no retry warning (Supabase's summary for it is back to the shipped
    text), week 40 compiled, refresh commit `ae951d8` (canon.parquet, featured.json, meta.json
    `2026-09-28`, folic-acid, tocopherol), cache saved `pubchem-raw-36492622117`. `sync-web` opened web
    PR #7 (4 files), waited for `ci` run 36492928295 (`verify` success on `70a988ba`), squash-merged as
    web `55ca81b`. `all-clear` closed issue #3 with its comment; `alarm` skipped. Production deployment
    6722084901 succeeded; IndexNow run 36493134081: base `4e3a187`, 1108 -> 1108, 4 changed, 4
    submitted and 4 accepted (HTTP 200), audit exact, tag moved to `55ca81b`. **Live:** `/` shows
    "Week 40, 2026 · from September 28, 2026" Quinine; `/molecule-of-the-week` lists weeks 40 and 39;
    the feed (200, `application/rss+xml`) has two items, W40 Quinine and W39 Cinnamaldehyde. What moved
    on pages besides the week: folic acid's synonym line (vitamin Bc leaves, PteGlu joins) and
    tocopherol's (Wikidata's alias "methyltocols" leads); folic acid's new Wikidata summary is stored
    but not displayed. The Oct 5 cron re-reads Wikidata (the 6-day TTL lapses Oct 4 about 12:34) and
    should restore this cache warm.

## Molecule of the week (2026-09-23) — DEPLOYED 2026-09-23 (`e09a853`, then heartbeat `5cc2a62`)
A weekly pick for the home page, `/molecule-of-the-week` and its RSS feed (the web half is in the
web CLAUDE.md). A reason to come back and a thing to share.
- **Seed: `sources/seeds/featured.yaml`**, a `weeks:` list, one entry per ISO week 1 to 53: `slug`
  plus an optional one-line `hook`. All 53 are filled and all 53 have a hook; the seasonal ones are
  anchored to the 2026-27 calendar (pumpkin spice W39, Halloween candy W44, Thanksgiving W48,
  Christmas tree scent W52, Valentine's chocolate W06, spring pollen W15, sunscreen W22, chili
  W30, back-to-school coffee W35), each entry's comment giving its first Monday. The same week
  number repeats every year; W53 exists only in some ISO years (2026, 2032, 2037) and is skipped
  in the rest.
- **The compiler, `transform/featured.py::compile_queue`**, runs in `stage_export` against the
  catalog being exported and fails the run listing every problem, like `why_it_matters`: all 53
  weeks exactly once; an unknown slug; a slug twice; **a molecule that appears twice in the
  catalog**, meaning two records sharing an InChIKey skeleton (17 such pairs today: estradiol and
  estradiol-medication, vitamin-b12 and cyanocobalamin, omeprazole and esomeprazole, but also
  real stereoisomer pairs like glucose and galactose, which the rule also keeps out); a
  hand-modeled macromolecule or no structure; no why_it_matters line; a row held in
  `deferred_rows.csv` (by CID or name); a hook outside 40 to 170 characters, not one line, not
  ending in a full stop, with an em or en dash, or matching the /vs advice-and-dosing patterns
  (`relationships._ADVICE_PATTERNS`). A failed compile writes nothing. No held or recreational
  (drugs-wing, gated) row is in the catalog, so none can be picked.
- **Selection is deterministic and stateless.** The featured molecule is the entry for the ISO
  week of the snapshot's own `refreshed` date, never a clock: `export()` renders featured.json for
  the candidate date and compares it like every other file, so featured.json always names the
  week of the date meta.json ends up with (tested across a sequence of runs). The history is
  rebuilt from the seed every run, from `START_WEEK` = 2026-W39 (Monday 2026-09-21, the launch
  week) to the current week, so **editing a week that has already run rewrites the archive and
  re-issues its RSS item**; the seed's header says so.
- **`data/snapshots/featured.json`**: `{start, current, weeks}`, `weeks` newest first with
  `weeks[0] == current`; each item `week` ("2026-W39"), `iso_year`, `iso_week`, `monday`
  (YYYY-MM-DD), `slug`, `title`, `formula`, `line` (the hook, else the why_it_matters text),
  `line_source` ("hook" or "why_it_matters"), `confidence` from_source, `source` "MoleculeFinder
  curated". 819 bytes today, about 370 more per week (about 20 KB after the first year).
- **Every Monday run now changes the snapshot and opens a data PR.** A new ISO week always
  changes featured.json, so meta.json's `refreshed` moves every week too (the "Data refreshed" line
  on every molecule page now advances weekly, since the weekly run re-reads Wikidata anyway), the
  weekly PR is never empty, and every Monday is a Vercel deploy plus an IndexNow ping for `/` and
  `/molecule-of-the-week`. **The heartbeat still exists, twice.** The no-change branch of `commit
  snapshot` now fires only for a second run in the same ISO week (a dispatch), and is not dead
  code. And a new `heartbeat after a failed run` step (`if: failure()`) resets to `$GITHUB_SHA`,
  throws away whatever the failed run half-wrote, and commits only `data/LAST_CHECK`, because a
  seed error nobody fixes would otherwise fail, and commit nothing, every week until GitHub
  disabled the public repo's cron and the watchdog with it. The job still fails, so the alarm
  still fires.
- `mfetl featured` built today's file offline from the committed snapshot: 2026-W39,
  cinnamaldehyde, archive of one week, meta.json untouched (still 2026-09-21, the same week).
- Tests: `tests/test_featured.py` (42: every rule, the committed seed against the committed
  snapshot, the week arithmetic across 2026-W53 and a year without one, the clock never read, a
  same-week re-run byte-identical, a new week moving exactly featured.json and meta.json) and
  `tests/test_etl_workflow.py` (the workflow's own shell run against a throwaway repo and a bare
  origin: the refresh path, the no-change heartbeat, the failed-run heartbeat publishing only
  LAST_CHECK, and the step wiring). 433 tests, ruff clean. Mutation-checked: disabling the twin
  rule, or leaving featured.json out of the change decision, fails the matching tests.
- **Three small things from the Sep 23 review, same branch:**
  - **`all-clear` job in etl.yml** (`3aae86e`), the mirror of `alarm`: `needs: [run, sync-web]`,
    runs only when both succeed, `issues: write`, and closes every open `refresh-failure` issue
    with a comment naming the run ("Run <url> (schedule, date) went green..."). Issue #2, the Sep 14
    failure, stayed open through the green Sep 21 run until it was closed by hand on 2026-09-23.
    It cannot fail a green run: no open issue is a clean exit, and a list or close failure is a
    `::warning::`. Tested with a stub `gh` on PATH running the step's own script.
  - **PubChem logs its throttle** (`939ffd4`). Each batched properties or synonyms POST logs one
    line, `pubchem POST synonyms: 150 CIDs from 2244, HTTP 200 in 1.3 s, X-Throttling-Control:
    Request Count status: Green (0%), ...` (logger `mfetl.pubchem`), and the retry decorator logs a
    warning before every retry. Never per PUG-View GET. A cold run's log now says what the throttle
    read and whether any POST was sent twice (a repeated batch prints a second line with the same
    first CID). Tested through the real decorator with real `requests.Response` objects.
  - The web CLAUDE.md's prediction that pantoprazole's title would lose "(Protonix)" is corrected in
    place there: it keeps it.
  - 442 tests after these (433 + 5 PubChem log + 4 all-clear), ruff clean.
- **Deploy order (for the separate deploy prompt):** push this repo's `main` before or together
  with web `main`, and before the next Monday cron (06:00 UTC scheduled, in practice about 11:30).
  Pushing here deploys nothing by itself. `sync-web` copies the snapshot WHOLE, so a Monday run on
  the old code would ship a snapshot without featured.json and its data PR would remove the web's
  copy (the block, the archive and the feed would then render nothing until this code is merged).
  With both merged, the first Monday run moves to week 40 and opens the data PR on its own.
- **Deployed 2026-09-23, on Garrett's word, with one seed fix first** (`e09a853`): week 46's hook
  (aspirin) now says willow bark carries salicin, which the body turns into salicylic acid, the
  compound aspirin is made from. Week 46 is outside the exported window, so `mfetl featured` rebuilt
  featured.json byte-identical (`cmp` against HEAD); 42 featured tests, then all 442, pass; ruff
  clean. `main` fast-forwarded `2f29561` -> `e09a853` and was pushed before web `main`; no workflow
  runs on push. **The pre-Monday dispatch** (run 35912517716, 19:55 UTC) was green in about 90 s: the
  Sep 21 cold run's cache restored (`pubchem-raw-35595148008`), nothing fetched, so **zero PubChem
  POSTs and zero X-Throttling-Control lines** (the throttle log is still unexercised; the first run
  that POSTs is the first cold one, or the first after about Oct 21); Supabase load 788 molecules, 0
  re-keyed; CI compiled the corrected seed (53 weeks, 53 with a hook); export identical, so heartbeat
  `5cc2a62` touching only `data/LAST_CHECK`; `sync-web` "web repo snapshot already identical — no PR
  needed"; `all-clear` "no open refresh-failure issue, nothing to close"; `alarm` skipped. A fresh
  cache was saved as `pubchem-raw-35912517716`, so the Sep 28 cron should restore it warm.

## Trust run 2 (2026-10-24): a label's other ingredients, named. DEPLOYED 2026-10-24 with trust run 3 (ETL `b7b034d`)
Item 2 of the agreed trust list (company CLAUDE.md, "Trust run 1"). Branch `trust-2026-10` from `main` `5e5c379`:
code `4a6e478`, data `e33f26e`, plus this notes commit. Never pushed.
- `products.compile_products` stored `not_in_catalog = len(unmatched)`. It now stores the names it already had
  (`products._not_in_catalog`): `{"name", "role"}` in label order, actives first, one per name, as the label prints
  them; a name a listed molecule already carries is left out (none does today). `actives_not_in_catalog` unchanged;
  the list's actives are exactly it. The gate, the matching and every other field are untouched. Display only.
- Tests: 735 (733; `test_products.py` 46: the list's order, actives first, dedupe, the left-out name, a world
  product carries no list). Ruff 130, the same as `main`; the two changed files clean.
- Pinned build (`sync-inputs` 17122735c9f95167, all three keys blanked), exit 0: the ONLY change under `data/` is
  `not_in_catalog` in `products.json`, on the 351 DailyMed products: **339 list 2,482 names** (102 active, 753
  distinct), 12 an empty list. Every other field, `products_gate.json`, the queue and every molecule file identical.
- **Found, not fixed (needs Garrett):** 23 of the listed names are the exact title of an MF molecule, 153 rows on 118
  pages (polysorbate 80 on 45, xanthan gum 33, shellac 17, gelatin 10, maltodextrin 9, acesulfame potassium 7,
  tirzepatide 2, ...). The code match missed them: hand-modelled molecules have no UNII (xanthan gum, gelatin,
  carrageenan, pectin, agar, guar gum), a label's form has its own UNII (polysorbate 80, lactic acid, the salts), and
  PubChem lists tirzepatide's UNII bare (`OYN3CCI6QE`), not as `UNII-OYN3CCI6QE`, so `pubchem.uniis` never reads it.
  So the live Mounjaro page already says "tirzepatide, is not yet in MoleculeFinder" beside an existing
  `/m/tirzepatide`. The fix belongs here (read bare UNII synonyms; give the hand-modelled records their UNIIs or hand
  aliases, each checked), and it changes product pages and possibly the gate, so it is a run of its own.
- **Deploy: ETL `main` FIRST, then web `main`, both before Monday 2026-10-26's weekly run** (it would otherwise
  rebuild products.json with the count, and the web would show no names until the next deploy). Nothing deploys from
  this repo.

## Trust run 4 (2026-10-25): the Deadliest board says first what it is not. DEPLOYED 2026-10-25 (`e400a54`)
**DEPLOYED about 17:20 UTC on Garrett's word**: ETL `main` fcb4aa9 -> `e400a54` first (with `80f52e3`; deploys nothing),
then web `main` -> `619508b`; IndexNow 0 new, 3 changed, 3 accepted, audit exact; the sentence verbatim live on
`/best/deadliest` and `/best` (company CLAUDE.md "Trust run 4"). Monday 2026-10-26's weekly run is the first on this
code. Note: the page's meta description puts the web's leader line ("Colchicine leads the Deadliest board at ...")
before this sentence (web `lib/seo.ts`), so a search snippet may cut it. **Fixed the same day in the web only**
(`0a2a7b7`): the meta description is Garrett's shorter sentence plus the leader, 140 characters; this board text unchanged.
The agreed trust list's item 4 (item 3, the home news block, is web only; company CLAUDE.md "Trust run 4"). Commits
`fad4696` (code), `3a1bb49` (data). `transform/leaderboards.py`: the deadliest board's description now leads with "A
ranking of pure substances by one animal measurement, not of how dangerous any food, drink, medicine or product is to a
person." Pinned build (keys blanked): exactly `leaderboards/deadliest.json` and `leaderboards/index.json` change; 756
tests; ruff 131. Deploy: ETL `main` first, then web `main`, before Monday 2026-10-26.

## Trust run 6 (2026-10-25): every atom in every drawing has its CPK colour. DEPLOYED 2026-10-25 (`5eda549`)
**DEPLOYED 2026-10-25 about 21:04 UTC on Garrett's word**: ETL `main` e400a54 -> `5eda549` first (with the notes
commits `7e558e1`, `d621886`; deploys nothing, no workflow ran), then web `main` -> `03c1ab2`, GitHub deployment
`7319142561` Production success. IndexNow 169 changed (160 /m, 7 /vs, /, /classroom), 169 accepted, audit exact; live
checks and Lighthouse in the company CLAUDE.md, "Trust run 6". **Monday 2026-10-26's weekly run is the first on this
code:** every key is current, so it carries all 896 drawings forward on Linux (the snapshot sweep test fails the run if
a drawing ships black or a key is stale); a NEW molecule is drawn fresh with the full palette. Its Supabase load also
carries the new SVGs into the `molecule` table (this Mac's build skipped the load, keys blanked).
**The finding** (trust run 5): `structures.CPK_HEX` listed ten elements and RDKit drew every other atom label black,
nearly invisible on the navy panel: 160 of 896 drawings, 66 entirely black (the element pages, `/m/aluminium` a faint
"Al"), 94 in part (88 with a black label, calcium carbonate's Ca, acesulfame potassium's K, the dyes' Na; and 6 whose
only black was RDKit's **radical electron dots**: carbon, fluorine, nitric oxide, phosphorus, sulfur, PMMA). 67
elements outside the ten occur in the catalog (Na 36 molecules, K 13, Ca 12, Mg 11...). **Garrett's ruling:** the full
standard CPK table, so each element's colour keeps meaning something (Color-as-Information), one light fallback only
for an element outside it. Branch `rdkit-cpk-2026-10`: code `35d4457`, data `5eda549`.
- **`CPK_HEX`**: the ten brief hues kept exactly (the 736 drawings that use only them do not change), plus Jmol's CPK
  colour for every other element 1 to 109 (parsed from `jmol.sourceforge.net/jscolors/jmol_constants.js`, Jmol 12.1.15
  rev 14469, not typed from memory). **Contrast** (WCAG, graphical objects, 3:1 on `PANEL_HEX` #0e2233, the lightest
  surface a drawing sits on; the stage is #09161e): 15 Jmol colours fall short and are lightened by HSL lightness only,
  the minimum to reach 3:1, hue within 0.3 degrees and saturation kept, each noted beside its entry: K #8f40d4 -> #9041d4
  (2.97 -> 3.01), Rb #702eb0 -> #8c46cf (2.09 -> 3.00), Pd #006985 -> #007493 (2.59 -> 3.03), Cs #57178f -> #923adf
  (1.49 -> 3.01), Os #266696 -> #296fa3 (2.64 -> 3.01), Ir #175487 -> #1e6eb0 (2.05 -> 3.02), Pb #575961 -> #686a72
  (2.32 -> 3.01; the plain lightness search rounded to a hue 3 degrees off on this near grey, so the nearest hex at hue
  228.0 was taken), At #754f45 -> #8d5f53 (2.29 -> 3.01), Fr #420066 -> #a200fa (1.10 -> 3.02), Fm #b31fba -> #b51fbc
  (2.95 -> 3.00), Md #b30da6 -> #be0eb1 (2.72 -> 3.00), No #bd0d87 -> #c80e8f (2.76 -> 3.02), Lr #c70066 -> #d0006a
  (2.79 -> 3.00), Rf #cc0059 -> #d2005b (2.87 -> 3.00), Db #d1004f -> #d40050 (2.95 -> 3.02). Iodine is one of the kept
  ten (#c79af0, 7.19:1), so it needed nothing. In the catalog the adjusted ones are K, Cs, Fr, Ir, Os, Pb, Pd, At.
- **`FALLBACK_HEX` #ffffff** for 110 to 118 (past Jmol's table) and a dummy atom: RDKit palette keys -1 (default black)
  and 0 (near black). No catalog molecule uses it today.
- **Radical dots:** RDKit draws them black whatever the options say (checked every colour option it has). `svg_for` now
  ends with `_paint`: any black left on an atom (`class='atom-N'`, never a bond) takes that atom's colour.
- **`RECIPE_VERSION` 2026-10-25.1, and a repaint instead of a redraw.** rdkit on this Mac is now **2026.09.1**, and it
  lays out **406 of the 896 shipped drawings differently** from the release that drew them (benzene mirrored top to
  bottom; caffeine happens to match). A literal redraw would have flipped or rearranged about 400 structures for a
  colour fix. So `assemble._carried_svg` repaints a drawing whose key is a `structures.RECOLOURABLE` recipe's
  (2026-09-07.1) with `structures.recolour` (black atom elements only), and stores the new key. **Proven on all 896:**
  repainting a 2026-09-07.1 drawing made here equals a fresh 2026-10-25.1 draw made here, byte for byte (896 equal, 0
  differ). A palette-only change in future: add the outgoing version to `RECOLOURABLE`. A layout change (draw options,
  canvas): bump without it, and expect every drawing to redraw on whatever machine runs it.
- `tests/test_structure_palette.py` (36): the ten kept, every element 0 to 118 at 3:1 or more, each lightened entry
  needed it and kept its hue, the comments name exactly the lightened Jmol colours; aluminium, calcium carbonate,
  acesulfame potassium, potassium iodide, caffeine and nitric oxide carried from their SHIPPED drawings
  (`tests/fixtures/structures-2026-09-07.1/`) and drawn fresh: no black, each element in its table colour; repaint
  equals a fresh draw; caffeine byte-identical with only its key moved; a repainted drawing keeps every coordinate; and
  a sweep of the committed snapshot (no black, every atom colour 3:1 or more, every key current, so the Linux weekly run
  carries the drawings forward instead of redrawing them). **792 passed, 1 skipped** (756 before); ruff 131 (unchanged;
  the new files clean).
- **Pinned build** (`mfetl sync-inputs` 17122735c9f95167, then `mfetl all`, all three keys blanked), exit 0: **896
  molecule files change, `structure_svg_key` on all 896, `structure_svg` on exactly 160** (all 66 and all 94); no other
  field, no other file (meta.json, products, boards, seed files identical). Version not embedded in the SVG itself.

## Trust run 7 (2026-10-25): every colour outside the ten tuned into the ten's band, by one rule. DEPLOYED 2026-10-25 (`ee3e49d`)
**DEPLOYED 2026-10-25 about 22:15 UTC on Garrett's word** (his brief carried the deploy step). No other branch was
waiting in either repo. ETL `main` 5eda549 -> `16dc5ae` (with the waiting notes commit `c8a6cb2`; deploys nothing, no
workflow ran), pushed 22:15:19; web `main` 03c1ab2 -> `e1c4994` (with `dc4e556`), pushed 22:15:25, GitHub deployment
`7319980098` Production success. Clear of the news cron (the 18:50 slot had run at 21:16, the next is 00:50) and of
Monday's 06:00 weekly run. **IndexNow** run 40239435718: 1,697 -> 1,697, 0 new, 136 changed, 0 removed, 136 submitted
and 136 accepted, audit exact, `indexnow-last` -> `e1c4994` (the 127 /m pages, `/`, `/classroom`, 7 /vs, as the dry
run said). **Live** (headless Brave): `/m/calcium-carbonate`, `/m/magnesium`, `/m/acesulfame-potassium`,
`/m/potassium-iodide`, `/m/gold`, `/m/caffeine` 200, 0 console errors, 0 failed requests; the drawings carry Ca
#95EF87, Mg #ADF481, K #B884F2, Au #FDD23B; caffeine all 28 paths of its shipped drawing verbatim;
`/embed/calcium-carbonate.svg` 200 image/svg+xml with Ca #95EF87; `/classroom`'s sodium fluoride (Na #BA83F1) and
potassium nitrate (K #B884F2) cards load; sitemap 1,697. **Live Lighthouse** (mobile, median of 3, headless Brave):
`/m/caffeine` perf 99, SEO 100, LCP 2.00 s, CLS 0, 382 KB; `/m/calcium-carbonate` 99, 100, 2.13 s, 0, 374 KB; observed
first paint 0.43 to 0.47 s. **Next:** Monday 2026-10-26's weekly run is the first on this code: every key is current,
so it carries all 896 drawings forward on Linux and loads the new SVGs into Supabase; a new molecule is drawn fresh in
the tuned palette.
**Garrett's ruling:** trust run 6's Jmol colours were never tuned for the navy panel the way the brief's ten were (raw
CPK "vibrates on dark", `../MoleculeFinder-Color-System-Brief.md` §2): calcium neon green, magnesium and strontium the
same, potassium a dark purple. Tune them the way the ten were tuned, by ONE rule, not by eye, so every element present
or future gets the same treatment and the drawings read as one system. Branch `cpk-tune-2026-10`: code `232924f`, data
`ee3e49d`.
- **The band, in OKLCH** (Ottosson's OKLab in polar form: L from 0 black to 1 white, C the distance from grey, h the
  hue). The ten measured: C #bdd6e6 L .863 C .035; N #6fb1ff .749 .132; O #ff7a72 .733 .164; S #f2d06b .867 .126; P
  #8fd982 .816 .139; F #7fe0c0 .838 .104; Cl #7fd98a .809 .140; Br #d98a6a .708 .107; I #c79af0 .759 .129; H #dbe9f2
  .926 .019. **Band = the minimum and maximum over all ten on each axis: L 0.708 (bromine) to 0.926 (hydrogen), C 0.019
  (hydrogen) to 0.164 (oxygen)**; hue is not banded (the ten span the wheel). OKLCH because its L and C track what the
  eye sees evenly across hues (HSL calls #00ff00 and #0000ff equally light). Carbon and hydrogen count: they are the
  brief's tuned neutrals, and without them the chroma floor would be 0.104 and every grey metal (silver, platinum,
  mercury) would be forced into a colour. `BAND_L`/`BAND_C` are computed from `BRIEF_HEX`; the comment at the table
  states the measurements and a test keeps it true.
- **The rule, `structures.tuned`, applied to Jmol's own colour** (`JMOL_HEX`, verbatim; re-compared entry by entry with
  Jmol's published `jmol_constants.js` this run, all 99 match; trust run 6's 15 HSL lightenings are not the starting
  point): (1) a colour already inside the band and at 3:1 is kept exactly; (2) its OKLCH hue is kept, and a grey (R = G
  = B) takes carbon's, 235.9; (3) L and C are clamped into the band; (4) a point outside sRGB has its chroma lowered to
  the gamut's edge, same L and hue (U, Np, Pu, Am: C 0.152 to 0.157); (5) L is raised to 3:1 if needed (a no-op today:
  the lowest result is 5.77:1); (6) the nearest 8-bit colour (OKLab distance) still inside the band and at 3:1 (hue
  within 1.2 degrees where C is 0.03 or more, astatine the most; up to 4.7 on the near greys held at the floor, lead).
  `CPK_HEX` = the ten + `tuned(JMOL_HEX)`. **The fallback follows the rule: white comes out #dbe9f2, hydrogen's own
  colour** (the band's lightest, least coloured corner, in carbon's hue); no catalog molecule uses it. **79 of 99 Jmol
  colours move, 20 are kept.**
- **Before and after**, every colour that moved: Jmol's colour (trust run 6's live value where it differed) -> the
  tuned colour (OKLCH L and C before -> after; the number of catalog drawings that show the element, if any): He #d9ffff -> #caefef (L .973->.926, C .039->.038; 1); Li #cc80ff -> #c787f3 (L .729->.729, C .190->.164; 2); Be #c2ff00 -> #ccf979 (L .924->.924, C .233->.163; 1); Na #ab5cf2 -> #ba83f1 (L .636->.708, C .219->.164; 36); Mg #8aff00 -> #adf481 (L .895->.895, C .260->.163; 11); K #8f40d4 (live #9041d4) -> #b884f2 (L .549->.709, C .217->.163; 13); Ca #3dff00 -> #95ef87 (L .872->.871, C .287->.163; 12); Sc #e6e6e6 -> #dae9f2 (L .925->.925, C .000->.020; 1); Ti #bfc2c7 -> #bbc2cf (L .813->.813, C .008->.020; 1); V #a6a6ab -> #a5a5b3 (L .727->.726, C .007->.020; 1); Cr #8a99c7 -> #909fce (L .688->.708, C .070->.071; 2); Mn #9c7ac7 -> #b18edd (L .642->.709, C .117->.118; 2); Fe #e06633 -> #f37948 (L .652->.709, C .166->.163; 3); Ni #50d050 -> #6acb69 (L .760->.760, C .203->.163; 1); Cu #c88033 -> #d88e43 (L .662->.708, C .127->.127; 2); Zn #7d80b0 -> #999cce (L .616->.708, C .072->.073; 3); Ga #c28f8f -> #c59292 (L .699->.709, C .062->.062; 1); Ge #668f8f -> #81aaaa (L .620->.708, C .045->.044; 1); As #bd80e3 -> #c083e6 (L .699->.709, C .153->.153; 1); Se #ffa100 -> #fca323 (L .786->.786, C .172->.163; 2); Rb #702eb0 (live #8c46cf) -> #b585f4 (L .464->.708, C .194->.163); Sr #00ff00 -> #90ee88 (L .866->.867, C .295->.164; 1); Y #94ffff -> #8ffcfc (L .936->.926, C .099->.101; 1); Tc #3b9e9e -> #52b3b3 (L .642->.709, C .091->.091; 1); Ru #248f8f -> #50b3b3 (L .593->.708, C .092->.092); Rh #0a7d8c -> #52b1c0 (L .541->.709, C .092->.092; 1); Pd #006985 (live #007493) -> #5cadcb (L .484->.708, C .091->.090; 1); Ag #c0c0c0 -> #b5c3cc (L .808->.809, C .000->.020; 1); In #a67573 -> #c59290 (L .612->.708, C .062->.062; 1); Sn #668080 -> #8ca7a7 (L .580->.708, C .030->.030; 1); Sb #9e63b5 -> #c285da (L .596->.709, C .136->.136; 1); Te #d47a00 -> #e38822 (L .664->.709, C .153->.153; 1); Xe #429eb0 -> #55b0c2 (L .652->.709, C .090->.090; 1); Cs #57178f (live #923adf) -> #b585f4 (L .382->.708, C .179->.163; 1); Ba #00c900 -> #61bf5c (L .724->.724, C .246->.163; 1); Ce #ffffc7 -> #eaebb4 (L .986->.926, C .072->.071); Pr #d9ffc7 -> #cef4bc (L .959->.926, C .083->.084); Nd #c7ffc7 -> #bff8c0 (L .947->.926, C .094->.095; 1); Pm #a3ffc7 -> #a3fec6 (L .927->.925, C .117->.117); Gd #45ffc7 -> #4affc8 (L .896->.897, C .166->.164); Tb #30ffc7 -> #45fec9 (L .892->.894, C .172->.163); Dy #1fffc7 -> #43fdc8 (L .891->.891, C .175->.164); Ho #00ff9c -> #6bf7aa (L .880->.879, C .211->.164); Er #00e675 -> #62de8a (L .810->.809, C .215->.163); Tm #00d452 -> #5ecc71 (L .758->.759, C .223->.163); Yb #00bf38 -> #54bb5d (L .700->.709, C .218->.163); Lu #00ab24 -> #59ba5a (L .644->.708, C .208->.162); W #2194d6 -> #3fabee (L .637->.709, C .138->.138; 2); Re #267dab -> #58abdb (L .560->.709, C .107->.107); Os #266696 (live #296fa3) -> #68a8dc (L .493->.709, C .100->.101; 1); Ir #175487 (live #1e6eb0) -> #6ca6df (L .435->.708, C .104->.104; 1); Au #ffd123 -> #fdd23b (L .876->.877, C .173->.163; 1); Tl #a6544d -> #dd857d (L .544->.708, C .109->.110; 1); Pb #575961 (live #686a72) -> #9ea0ae (L .465->.709, C .013->.020; 1); Bi #9e4fb5 -> #ca7de2 (L .566->.708, C .169->.163; 2); Po #ab5c00 -> #de8a43 (L .556->.708, C .133->.134; 1); At #754f45 (live #8d5f53) -> #c0968a (L .467->.709, C .054->.054; 1); Rn #428296 -> #6bacc1 (L .572->.709, C .072->.073; 1); Fr #420066 (live #a200fa) -> #ba85ea (L .298->.708, C .153->.152; 1); Ra #007d00 -> #5cba57 (L .511->.709, C .174->.163; 1); Pa #00a1ff -> #31a8ff (L .687->.708, C .176->.163; 1); U #008fff -> #50a4ff (L .647->.708, C .194->.157; 1); Np #0080ff -> #5ba2ff (L .615->.708, C .211->.155); Pu #006bff -> #66a0ff (L .573->.709, C .235->.152; 1); Am #545cf2 -> #8597ff (L .560->.708, C .221->.153; 1); Cm #785ce3 -> #9f8dff (L .575->.709, C .196->.163); Bk #8a4fe3 -> #ad88f9 (L .573->.709, C .213->.163); Cf #a136d4 -> #c380ea (L .561->.709, C .233->.163; 1); Es #b31fd4 -> #cb7de1 (L .570->.709, C .258->.162); Fm #b31fba (live #b51fbc) -> #d479d7 (L .553->.708, C .239->.164); Md #b30da6 (live #be0eb1) -> #da77cd (L .533->.708, C .234->.162); No #bd0d87 (live #c80e8f) -> #e772b6 (L .534->.708, C .221->.164); Lr #c70066 (live #d0006a) -> #f0709b (L .537->.708, C .217->.163); Rf #cc0059 (live #d2005b) -> #f3708f (L .542->.709, C .217->.163); Db #d1004f (live #d40050) -> #f47086 (L .549->.708, C .219->.163); Sg #d90045 -> #f5707e (L .562->.708, C .225->.163); Bh #e00038 -> #f67174 (L .573->.708, C .230->.164); Hs #e6002e -> #f6726f (L .583->.709, C .236->.163); Mt #eb0026 -> #f6726b (L .592->.708, C .240->.164).
- **Kept** (already inside the band at 3:1): B #ffb5b5, Ne #b3e3f5, Al #bfa6a6, Si #f0c8a0, Ar #80d1e3, Co #f090a0, Kr #5cb8d1, Zr #94e0e0, Nb #73c2c9, Mo #54b5b5, Cd #ffd98f, La #70d4ff, Sm #8fffc7, Eu #61ffc7, Hf #4dc2ff, Ta #4da6ff, Pt #d0d0e0, Hg #b8b8d0, Ac #70abfa, Th #00baff.
- **Repaint, not redraw** (trust run 6's path, extended). `RECIPE_VERSION` 2026-10-25.2. `RECOLOURABLE` is now a dict,
  recipe -> (the palette it drew with, its colour for an unlisted element): 2026-09-07.1 (the ten, black) and
  2026-10-25.1 (the ten + Jmol + the 15 lightened, white). `_paint` replaces in an atom's tags exactly the colours a
  recolourable recipe drew that element in, plus black (radical dots), and nothing else. **Found while checking:**
  RDKit's close-contact flag, a pure red #FF0000 box round an atom the layout put too close to another, is classed with
  the atom (`class='atom-N'`, `fill:none`); 14 shipped drawings carry one (calcitonin, cholecystokinin, ghrelin,
  glucagon, huperzine A, insulin, inulin, ivermectin, leptin, liraglutide, semaglutide, tesamorelin, tirzepatide,
  vasoactive intestinal peptide). A first cut that repainted every colour in an atom's tags turned those boxes carbon;
  the byte-identical check on the ten-only drawings caught it before commit. The flag is now left as drawn (a test pins
  it). rdkit 2026.09.1 lays huperzine A out without the contact, so the box comes from the older layout. Proven on all
  896: a 2026-10-25.1 drawing made here, repainted, equals a fresh 2026-10-25.2 draw made here, byte for byte (896
  equal, 0 differ).
- **Pinned build** (`mfetl sync-inputs` 17122735c9f95167, then `mfetl all`, all three keys blanked), exit 0: **896
  molecule files change, `structure_svg_key` on all 896, `structure_svg` on 127**, by colour only (every one with its
  colours stripped is the drawing that shipped); no other field and no other file. **The 742 drawings that use only the
  ten are byte-identical** (trust run 6's 736 plus its 6 radicals), caffeine among them. The 127 by element: Na 36, K 13,
  Ca 12, Mg 11, Zn 3, Fe 3, then one or two each. 27 drawings outside the ten keep their bytes (aluminium, silicon,
  boron, cobalt and the B12 family, the noble gases, mercury, cisplatin...: their colours were already in the band).
- **Tests**, `tests/test_structure_palette.py` rewritten (155): OKLCH against CSS Color 4's worked red; the module's
  contrast is WCAG's; the band equals the ten's extremes and the comment's numbers are true; the ten kept; the source
  table is Jmol's; every colour 0 to 118 inside the band and at 3:1; each Jmol colour is the rule's (kept where it was
  inside, each axis kept or clamped to its edge within one 8-bit step, chroma lower only where sRGB ends, hue kept); the
  fallback follows the rule; the palette's fingerprint is pinned to the recipe version (change the palette without a
  bump and it fails); each label carries its table colour, from both older recipes' shipped drawings
  (`tests/fixtures/structures-2026-09-07.1/` and `-2026-10-25.1/`, eight molecules each, magnesium and gold added);
  repaint equals a fresh draw for both recipes; caffeine byte-identical; geometry kept; the close-contact flag
  untouched; and the snapshot sweep: every atom label and dot in every drawing in its table colour, 14 flagged
  drawings, every key current. **911 passed, 1 skipped** (792 before); ruff 131, unchanged; the new code clean.
- **What the rule costs (measured; not hand-adjusted, per the brief).** Clamping puts many of Jmol's darker colours
  on the band's floor, so colours Jmol told apart by lightness now meet. OKLab distances (about 0.02 is a just-
  noticeable difference): Rb and Cs identical (#b585f4; Rb is not in the catalog); **Na #ba83f1 and K #b884f2 0.004**,
  and they meet in one drawing, potassium sodium tartrate; K and I 0.062 (potassium iodide; 0.226 before), K and Mn
  0.045 (potassium permanganate); Ca and Cl 0.068 (calcium chloride; 0.161 before), Ca and P 0.060 (the calcium
  phosphates), Ca and Sr 0.006, Mg and Ca 0.030. Every label stays readable and is its own text. **Garrett's ruling, 2026-10-25: "keep it as is."** The rule stands as built: no per-element exceptions and no proportional lightness mapping; these near-matches are its accepted cost, not an open question.

## Phase 8, the tertiary amine part rule (2026-11-13): BUILT, waiting for Garrett's approval of the web review page (code `7252ad1`, data `711882c`)
**Built 2026-11-13 on branch `molecule-page-2026-11` (from `main` `ca6525c`, after `mfetl sync-inputs` f69fd345c58bfa08), never
pushed.** The one ETL change of phase 8 (the molecule page, web; full record: the web CLAUDE.md "Phase 8"), queued at the phase 5
deploy: the `amine` rule takes a nitrogen with one or two hydrogens only, so a tertiary amine (diphenhydramine's, amitriptyline's
nitrogen) was never offered as a part. **The rule** (`sources/seeds/structure_parts.yaml`, right after `amine`, 25 default rules;
the change table at the top of the seed has a Phase 8 entry): `id: tertiary-amine`, SMARTS `[NX3;H0;+0;$(N([CX4])([CX4])[CX4])]`
(a neutral nitrogen with no hydrogen and three sp3 carbons), lights the nitrogen alone (as `amine` does), label "The tertiary amine
group", sentence "A nitrogen bonded to three carbons, with no hydrogen of its own. Its spare pair of electrons can still pick up a
hydrogen ion, so a tertiary amine is a base.", from "standard chemistry." No claim word (no claims_allowed entry); `check_text`
passes. **Kept out by construction:** amide, lactam, carbamate, urea, imide, thioamide, sulfonamide, guanidine, amidine and cyanamide
nitrogens; aromatic nitrogens; quaternary and protonated nitrogens, N-oxides, nitro; N bonded to N or O; anilines and enamines (their
spare pair is shared, so "it is a base" would not hold for all; 29 catalog molecules carry one, e.g. chlorpromazine's ring N). Every lit
nitrogen in the build checked against the sentence (the weakest bases, clopidogrel about pKa 4.5, EDTA's and imatinib's second N, are
still bases).
- **Counts:** matches 104 molecules; **98 change their parts**: 40 gain a part with nothing displaced, 58 lose one displayed part to the
  three-part cap (benzene ring 18, ring system 17, halogen 10, ether 7, hydroxyl 4, acetal 1, scopolamine's epoxide 1); trimethylamine
  had no part and now has one; 6 matched and unchanged (dextromethorphan and doxylamine curated; daraxonrasib, doxycycline,
  rifampicin, tetracycline already full). Molecules with parts **718 -> 719**, with none **193 -> 192**, 4 unreadable; 1,774 parts
  (1,734). Examples (before -> after): diphenhydramine ether, benzene -> tertiary amine, ether, benzene; amitriptyline ring system ->
  tertiary amine, ring system; trimethylamine none -> tertiary amine; nicotine; lidocaine; EDTA (both N); morphine (the ether leaves);
  fentanyl (the piperidine N, not the amide N); cetirizine (2 N; the halogen leaves); scopolamine (the epoxide leaves); azithromycin (2 N;
  the acetal leaves); quinine (the quinuclidine N, not the quinoline N).
- **The drawing guard** (a deliberate pattern change, so this Mac's build ran with `MFETL_DRAWING_SEEDS_CHANGED=1`): `structure
  drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`; `structure parts: 621 carried, 98 made, 192 with no part, 4 drawings
  unreadable`; `compare drawings: 147 pairs (...) 147 carried, 0 repainted, 0 made`; `repeat units: 2 (2 carried, 0 repainted, 0 drawn
  this run)`. Its made list is exactly the 98 molecules whose matched parts changed, nothing else (the report file prints the first 40
  and "and 58 more"; the full set was checked from the log). Built from main's snapshot without the flag it stops on the 98 and writes
  nothing (what Monday would do if the seed reached `main` without its data).
- **Checks (keys blanked):** suite **1,214 passed, 1 skipped** (1,181 + 33 new: position, what it lights, 6 matches, 23 nitrogens it
  must not take, diphenhydramine and amitriptyline, the sentence true of every lit N, house rules and claim rule); two tests updated
  honestly (`test_drawing_guard.py`'s committed-snapshot line now 719/192; `test_drawings.py`'s scopolamine epoxide check reads its parts
  with the cap lifted, still proving epoxide never ether). Ruff **130**, identical to main by rule and file. Pinned build four times (with
  the flag, again, without the flag as Monday would, and remade from main's molecule files): all 6,940 files under `data/` byte-identical,
  0 PubChem POSTs; against main only the 98 molecule files' `structure_parts` change; every `structure_svg` and key as main.
- **For Garrett (on the web review page):** scopolamine's epoxide (question 3, recommended accept; else curated parts); no Explore its
  structure over 120 heavy atoms (question 4, a web change). **Found, not changed:** the `amine` rule's sentence is shaky on about 63 lit
  nitrogens on an aromatic ring or a C=C (adenine's and cytosine's ring amino, nifedipine's and amlodipine's NH, diclofenac's diarylamine,
  hydralazine's hydrazine N); narrowing it the same way is its own ruling.
- **Deploy (his word, after the review page):** ETL `main` FIRST (the seed and the 98 data files together; a seed without its data stops
  Monday's run), then web `main`. **Monday's acceptance after this deploy:** `structure parts: 719 carried, 0 made, 192 with no part, 4
  drawings unreadable`; the other three Drawings lines unchanged; "Made or remade this run: none."

## Phase 7, the door pages go live (2026-11-13): DEPLOYED 2026-11-13 (code `1374fda`, data `b5f2c0a`, the ruling `eca7bab`)
**DEPLOYED 2026-11-13 on Garrett's word, ETL `main` 5dac67f -> `eca7bab` (22:55:04 UTC, then web `main`; no workflow started).** His ruling on the review page added one ETL change: coffee's Where next card line is now "See what that one group changes." (`sources/seeds/doors/coffee.yaml`), so it no longer repeats the pair's caption "One methyl group apart." (commit `eca7bab`, seed and doors.json together). Checks: 1,181 passed, 1 skipped; ruff 130 (= main); pinned build (sync-inputs f69fd345c58bfa08, keys blanked) twice, 974 files byte-identical, 0 POSTs, only that line in doors.json moved; drawing guard nothing made or remade (896 carried, 718 parts carried, 147 pairs carried, 2 repeat units carried). Full deploy record, the web changes and the live checks: the company CLAUDE.md and the web CLAUDE.md, "Phase 7". **Monday 2026-11-16's run:** the Drawings section exactly as in the drawing guard's acceptance below ("Made or remade this run: none."), sitemap 1,715 on the web side, doors.json unchanged unless a label moves, the ledger keeps the three group slugs.
The build record:
Build plan everyday chemistry, phase 7 (the web renders the six door pages; this repo's half is small). **Waiting for
Garrett's approval of the review page** (`../moleculefinder-web/docs/design/phase-7-review-2026-11.html`); then ETL `main`,
then web `main`, on his word, clear of the news cron and of Monday's 06:00 UTC run.
- **The three group seeds are live** (`sources/seeds/doors/{medicine-cabinet,sugar-and-sweeteners,household-cleaners}.yaml`:
  `page: {group: <slug>, live: true}`, `interim` removed; the compiler refuses an interim on a live door). doors.json: each
  group's `live` true, `interim` null, `card.href` its own page (`/whats-in/medicine-cabinet`, `/whats-in/sugar-and-sweeteners`,
  `/whats-in/household-cleaners`), so the home cards follow with no web change. Nothing else in doors.json moved.
- **A live group joins the products ledger** (`transform/products_hold.published(previous, products, pairs, doors)`; the
  pipeline passes `door_data`): its slug is added to `products` in `products_published.json`, so a later removal must answer
  410 through the web's `lib/gone.ts` (the web's `lib/gone.test.ts` counts live group pages). A group is never a products.json
  record (no molecule page lists it under "Found in these products"); the web renders it from doors.json alone.
- **Tests** (`tests/test_doors.py`): all six live with each card on its own page; the live groups are no product record and
  are in the ledger; the ledger takes a live group and never a dark one; a dark door still needs an interim and a live one may
  not carry one. Suite **1,181 passed, 1 skipped** (main 1,180); ruff **130** (= main).
- **Pinned build** (`sync-inputs` f69fd345c58bfa08, keys blanked) twice, **byte-identical** (974 files under `data/` outside
  the raw cache), 0 PubChem POSTs; the snapshot changed exactly `doors.json` (the three groups' `live`, `interim`, `card.href`)
  and `products_published.json` (+3 slugs). **The drawing guard reported nothing made or remade:** `structure drawings: 896
  carried, 0 repainted, 0 drawn, 19 with no drawing`; `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings
  unreadable`; `compare drawings: 147 pairs (aligned 44, aligned+highlight 30, shipped 72, shipped+highlight 1); 147 carried, 0
  repainted, 0 made`; `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`; doors: all six live.
- **The weekly run** compiles the live groups exactly as before; a failed `requires:` still stops the run before the load.
  Monday 2026-11-16's data PR should carry no doors.json change (unless a label moves) and the ledger keeps the three slugs.

## Drawing guard (2026-11-13): every drawing checked against what shipped, before the load and the export. DEPLOYED 2026-11-13 (ETL `d669d76`; code `6558fe6`)
**DEPLOYED 2026-11-13 about 12:39 UTC on Garrett's word (given in the brief).** ETL `main` 0005fbe -> `d669d76` (`92068ba` the
waiting phase 5 notes, `6558fe6` code, `d669d76` records), pushed 12:38:52 UTC; no other branch was waiting in either repo
(web `indexnow-dataset-2026-10` is in `main` by patch). **The push started no workflow:** `etl.yml` runs only on its Monday
cron or a dispatch, `news.yml` and `watchdog.yml` only on their crons (neither commits here), and `migrations.yml`'s push
trigger is path-filtered to the migrations, which this push did not touch; the Actions API listed 0 runs for `d669d76`.
**Not dispatched by hand:** Monday's scheduled run is the acceptance. Web not pushed (nothing to push: the sync moved nothing).
**Garrett's ruling (2026-11-13): close the gap found at the phase 5 deploy before Monday 2026-11-16's run, at the root, and
deploy it on his word (given in the brief).** Branch `drawing-guard-2026-11` from `main` `92068ba` (fetched; origin unmoved at
`0005fbe`; no other branch waiting in either repo), after `mfetl sync-inputs` (f69fd345c58bfa08). ETL only; no web change.
Full guide: `docs/DRAWING-RECIPES.md` section 10.
- **The gap.** The weekly run's only check on the drawings was the web's `lib/drawings.test.ts` (caffeine's parts, the
  caffeine and theobromine pair, acetone vs ethyl acetate's frame). Any other part layer, pair drawing or repeat unit made
  again on the Linux runner merged unseen, and the counts were only in the step log.
- **What it checks** (`transform/drawing_guard.py`, called in `pipeline._preflight` right after the pairs compile, so before
  the Supabase load and before anything is written): EVERY `structure_svg`, every part layer in `structure_parts`, every pair
  in `compare_drawings.json`, every `structure_repeat_unit`, against the snapshot on disk, which is what shipped. It compares
  bytes only: it reads, lays out and draws nothing, so it changes no output (a test makes every such call raise).
- **What it allows**, each entry listed by name with its reason: an output carried byte for byte (not listed); a palette
  repaint (only colours, the palette field moving to the current recipe); a new molecule, pair or repeat unit; a key that moved
  with a named input (the recipe version, a SMILES, the drawing it rests on, itself checked under its own key); a key that moved
  with only a seed's WORDS (a caption, a part's label, sentence or `from`, a repeat unit's label) and every drawn byte as
  shipped. A molecule or pair that leaves is listed "removed".
- **What stops the run:** (1) any changed output under an unchanged key; (2) an output carried under an unchanged key although
  an input its key covers moved (its drawing or SMILES), and isotretinoin vs tretinoin's mark on tretinoin's SHIPPED drawing if
  that drawing moves (the pair's key does not cover it; bump `PAIRS_RECIPE`); (3) a key that moved with none of those inputs
  moving: the Linux shape (the parts key holds which atoms RDKit's patterns match, and a remade layer comes from reading the
  drawing on that machine). Only (3) has a release valve, `MFETL_DRAWING_SEEDS_CHANGED=1`, for a build on the Mac that carries
  a deliberate change to a seed's PATTERNS committed with its data (5B's SMARTS changes would have needed it; a words-only
  change does not). `etl.yml` never sets it; a test holds that.
- **What a stop looks like:** the `mfetl all` step fails with `DrawingChanged: refusing to export: N drawing(s) changed with
  nothing to explain it.` and one line per entry, `<slug> (structure parts|compare drawing|structure drawing|repeat unit):
  <why> (<the fields that differ>)`; `drawing STOPPED:` log lines and an `::error` annotation each; the summary page's Drawings
  section opens with **STOPPED (N)**. Nothing is loaded or written, the failed-run heartbeat resets the tree, no data PR opens,
  the alarm opens the refresh-failure issue (or comments "Failed again") with the Drawings block in it, and the live site keeps
  last week's data. What to do: section 10 of the guide (do not re-run; never set the flag in the workflow).
- **The summary page.** The export's preflight writes a "Drawings" section to `$GITHUB_STEP_SUMMARY`: four lines, then every
  drawing made or remade with its reason, or "Made or remade this run: none." `etl.yml`: `MFETL_DRAWINGS_REPORT=${{
  runner.temp }}/drawings.json` on the `mfetl all` step (outside the repository: never committed, not in the inputs artifact);
  a `Count drawings` step (`if: always()`, before the commit) reads it into the job output `drawings`, which the all-clear
  `Summary`, the alarm's summary, its issue body and its "Failed again" comment print in a code block ("unknown: the run failed
  before the drawing guard ran" when it did). The step keeps its name, `Run mfetl all --target 10000`, and its log keeps the
  recipes' own lines (`repeat units: 2 (0 drawn this run)` included); the summary's parts and pairs lines are those log lines
  character for character (tested), the structure drawings line is new, the repeat units line adds carried and repainted.
- **Tests** (`tests/test_drawing_guard.py`, 26): Monday's four lines on the committed snapshot; the recipes' log lines; no
  drawing call; a changed part layer, pair drawing, structure drawing, repeat unit, caption or unread note under an unchanged
  key stops, named; a new molecule and pair, a corrected SMILES, three recipe bumps, a palette repaint, words-only edits pass
  and are listed; a repaint that moved a coordinate, a layer moved with its words, a key-only move, a part set gained or lost,
  the second-drawing mark stop; the flag (and its env var); a leaving molecule; the refusal before the database (0 requests,
  0 clients) and with the snapshot untouched; the summary page, report and annotations; the workflow wiring, its Count step's
  shell, the all-clear and alarm text, no flag anywhere. Mutation-checked: stops disabled, 15 fail; the refusal taken out of
  the preflight, 3 fail.
- **Checks (keys blanked):** suite **1,180 passed, 1 skipped** (1,154 + 26); ruff **130**, findings identical to main's by rule
  and file. Pinned build three times, exit 0, 0 PubChem POSTs, `data/` identical to `main` (`git diff` empty), the 952 files
  under `data/snapshots` and `data/seed` byte-identical across the three, each logging Monday's four lines. Web: `npm run
  sync-data` moved nothing; no web change, no web push.
- **Proved on the real build** (pinned, keys blanked). (1) `mfetl all` with caffeine's methyl-groups layer and caffeine vs
  theobromine's second drawing each moved 1 px right after their recipes made them, keys untouched (a scratch runner wrapping
  the two recipe functions; no repository file edited): exit 1, `caffeine (structure parts): changed under an unchanged key
  (parts[methyl-groups].layer)` and `caffeine-vs-theobromine (compare drawing): changed under an unchanged key (b_svg)`; the
  summary page opened "STOPPED (2)" and counted 717 carried, 1 made and 146 carried, 1 made (the recipe's own log line still
  said 718 carried: the guard measures the output); `data/snapshots` byte for byte unchanged. (2) The Linux shape: the shipped
  key of caffeine's parts and of that pair changed in the two snapshot files, then the plain `mfetl all`: the run made both
  again on this Mac and stopped, each "remade with its recipe, SMILES and drawing unchanged (only the key moved)", writing
  nothing; both files restored with `git checkout`, and a third build was byte-identical to the first two.
- **MONDAY 2026-11-16, THE ACCEPTANCE (supersedes 5B's "in the log, not on the summary page").** The `etl` run's summary page,
  `run` job, section "Drawings", exactly:
  `structure drawings: 896 carried, 0 repainted, 0 drawn, 19 with no drawing`;
  `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`;
  `compare drawings: 147 pairs (aligned 44, aligned+highlight 30, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`;
  `repeat units: 2 (2 carried, 0 repainted, 0 drawn this run)`;
  then **"Made or remade this run: none."** The all-clear job's summary carries the same block in a code block. A molecule or
  pair new that week adds its own lines, each "new". A STOPPED section means the run refused: section 10 of the guide.

## Phase 5A, the drawing engine (2026-11-12): DEPLOYED 2026-11-13 with 5B (ETL `0005fbe`; code `db70373`, data `8b400d3`)
**Deployed with 5B (next section), 2026-11-13.** The acceptance counts below are 5A's; 5B's rules and pairs changed them, and
**the counts Monday 2026-11-16 must show are in 5B's section** (718 carried; 147 pairs, aligned 44, aligned+highlight 30,
shipped 72, shipped+highlight 1).
Build plan everyday chemistry, phase 5A (the plan's phase 5 split in two: 5A the engine, 5B the content, the web and the
deploy). The plan named Fable for it; the session ran on Opus 5.5. Branch `drawing-recipes-2026-11` from `main` `4ca1f10`
(fetched; origin had nothing new), after `mfetl sync-inputs` (f69fd345c58bfa08). **Full guide for 5B:
`docs/DRAWING-RECIPES.md`.** Nothing renders it yet; no web change.
- **The rule: nothing redraws a shipped structure.** All 896 `structure_svg` byte for byte as shipped
  (`tests/fixtures/shipped-drawings-2026-11-12.json`; a drawing may change only with its own key).
- **Atom positions are read from the shipped SVG and proven per drawing** (`transform/svg_geometry.py`): skeleton atoms
  where their bond lines meet (exact to 0.1 px), labelled atoms on their bond axes, hash ends, the stereo hydrogens rebuilt
  as drawn; refined against a redraw by the shipped recipe. Proofs: `identical` (this Mac draws the SMILES byte for byte as
  shipped) 490; `read` (a redraw from the read positions is the shipped drawing path for path within 0.35 px) 384;
  `read-anchors` (every atom's own marks match; only a bond decoration differs by RDKit release) 17; unproven 5
  (aldosterone, chitosan, insulin, inulin; sodium iodide has no bond). Against RDKit's own positions on the 397 bonded
  drawings where the truth is known and the SVG-only reading proves itself: worst 0.15 px. **Nothing redrawn**: the four
  bonded unproven drawings carry no highlight, recorded under their key (`unread`) so no machine retries them. A redraw
  needs a separate proof of positions (RDKit refits any drawing to the canvas), so positions always come from the matching
  redraw's own drawer.
- **Parts** (`structure_parts` on each record; `sources/seeds/structure_parts.yaml`): SMARTS rules, never atom numbers; the
  13 `/in` functional groups plus the ring system, most specific first, at most three; caffeine's three curated parts from
  the approved mockup verbatim (xanthine core, three methyl groups, carbonyl oxygens). Each part is one amber `#E9A23B`
  path layered UNDER the one shipped drawing (`drawings.compose`); removed, the drawing is the shipped one path for path.
  719 molecules with parts (417 three, 198 two, 104 one), 192 none, 4 unread; default labels and sentences null (5B).
  Part text is in the claim corpus as kind `part` (caffeine's "only accept them": an `ordinary` entry).
- **Pairs** (`data/snapshots/compare_drawings.json`; captions in `compare_drawings.yaml`): RDKit MCS core; align when the
  core has 3+ atoms and 40%+ of the larger molecule; the first keeps its shipped drawing, the second is laid out with its
  core pinned to the first's read positions and drawn at the first's scale (a shared `frame` viewBox when it reaches past
  400 by 300: 31 pairs); highlight when 1 to 4 atoms differ; molecules over 120 heavy atoms are not searched (a size rule,
  not a timeout). **147 pairs: 24 aligned and highlighted, 51 aligned, 72 shipped** (59 core too small, 7 no drawing, 5
  too large, 1 no core). Caffeine vs theobromine: aligned, both ring systems on the same pixels, caffeine's extra methyl
  and its N and theobromine's N-H nitrogen marked, "One methyl group apart."
- **Repeat units** (`structure_repeat_unit`; `repeat_units.yaml`): starch alpha-1,4 and cellulose beta-1,4, "Two units of
  the chain", derived from the catalog's maltose and proven by a chiral pattern cut from it (a CIP check got starch's
  internal linkage backwards first; the maltose test caught it). Both drawings share one layout to the pixel. Which other
  polymers suit one: the guide (gluten does not: a mixture of proteins).
- **Keys** (`PARTS_RECIPE`, `PAIRS_RECIPE`, `REPEAT_RECIPE` 2026-11-12.1): over the drawing's colour-free geometry, the
  SMILES, the seeds; carried byte for byte; a palette change repaints the new drawings (`palette` field); only a version
  bump draws again.
- **Two machines:** no Linux runtime here and no push allowed, so no Linux build. `test_a_run_with_current_keys_never_reads_
  lays_out_or_draws` patches every platform-dependent call to raise and re-runs the three recipes against the committed
  snapshot: all byte for byte. **Monday's acceptance:** `structure parts: 719 carried, 0 made, 192 with no part, 4 drawings
  unreadable`, `repeat units: 2 (0 drawn this run)`, `compare drawings: ... 147 carried, 0 repainted, 0 made`.
- **Checks:** 1,146 passed, 1 skipped (1,125 + 21 in `tests/test_drawings.py`); ruff 130 (= main). Pinned build (keys
  blanked) exit 0, 0 PubChem POSTs; carried twice byte-identical and made from `HEAD`'s snapshot again byte-identical; the
  snapshot changes only by the two fields on the 915 molecule files (each, with them removed, byte for byte `HEAD`) and the
  new `compare_drawings.json`; meta.json and canon.parquet unchanged. Growth about 1.1 MB in molecule files (a layer is
  271 bytes at the median) plus 0.9 MB.
- **Before any deploy (5B):** the web's IndexNow delta must ignore `structure_parts`, `structure_repeat_unit` and
  `compare_drawings.json` before or with the sync, or every molecule page resubmits.

## Phase 5B, the drawing content (2026-11-12): DEPLOYED 2026-11-13 with Garrett's rulings (ETL `0005fbe`, web `ce761cb`; code `6999ddc` + `00cf7e8`, data `ba4a2b1` + `0e34e01`)
**Approved and DEPLOYED 2026-11-13 about 01:36 UTC on Garrett's word. His rulings on the review page (2026-11-13), all as
recommended:** (1) the 24 rule labels and sentences, the 53 curated parts and the 31 pair captions approved as written (read
against the chemistry, the starch and cellulose reading of each wedge and hash included; nothing corrected); (2) the two salt
pairs (calcium carbonate vs sodium bicarbonate, sodium bicarbonate vs sodium carbonate) stay aligned with nothing marked; (3)
the seven door-chain molecules without parts (ammonia, hydrogen peroxide, sodium hypochlorite, sodium hydroxide, gluten,
starch, cellulose) stay without them. **Recorded for later (the plan's phase 8):** the amine rule covers a nitrogen with one
or two hydrogens only (`[NX3;H2,H1;...]`), so a tertiary amine (diphenhydramine's or amitriptyline's nitrogen) is not offered
as a part by rule; a tertiary amine rule with its own label and sentence, reviewed like the others, is to be settled when the
molecule page first shows parts. Not done here.
- **Checks (keys blanked).** `git fetch`: origin unmoved in both repos (ETL `be2ed30`, web `d84e200`), no rebase; no other
  branch waiting (web `indexnow-dataset-2026-10` is in `main` by patch, `git cherry`); `mfetl sync-inputs` f69fd345c58bfa08.
  Suite 1,154 passed, 1 skipped (the dataset skip), the 29 drawing tests (every 5A proof) among them; ruff 130 (=
  `origin/main`). Pinned build (`mfetl all --target 10000`) twice: exit 0, 0 PubChem POSTs, `git status` clean after each, all
  937 snapshot files byte-identical between the runs, both logging the three acceptance lines below; all 896 `structure_svg`
  and their keys byte for byte `origin/main`'s. Web: `npm run sync-data` moved nothing; `rm -rf .next`, verify-snapshot OK,
  typecheck clean, `npm test` 299 passed and 26 skipped with no build; build 3,092; 325 passed on the build; built sitemap
  1,712; only the home page's HTML carries a drawing layer; frozen text against a build of `main` (one saved news feed for
  both): exactly vitamin C's description, og:description and twitter:description; IndexNow dry run against live `d84e200`:
  1,712 -> 1,712, 0 new, 14 changed, 0 removed; Lighthouse budget (15 URLs) passed with no warning. Numbers in the web
  CLAUDE.md.
- **Deployed:** ETL `main` be2ed30 -> `0005fbe` (pushed 01:34:53 UTC; no workflow ran), then web `main` d84e200 -> `ce761cb`
  (pushed 01:35:08; no news run in progress), GitHub deployment `7754634663` Production success 01:36:26. IndexNow run
  43346173116: 0 new, 14 changed, 0 removed, 14 submitted and 14 accepted, audit exact. Live: the home page's Compare two
  molecules card shows the aligned pair with its amber marks and caption; vitamin C's new line, title unchanged; every other
  checked page identical to before the push. Full live record: the web CLAUDE.md.
- **MONDAY 2026-11-16, THE ACCEPTANCE (the first weekly run on this code).** *Superseded the same day by the drawing guard
  (above): the lines are now on the run's summary page and a change nothing explains stops the run; read that section's
  acceptance.* Where to read it: the `etl` run (schedule, 06:00
  UTC), job `run`, step `Run mfetl all --target 10000`. The three lines are in that step's LOG, not on the run's summary page
  (`$GITHUB_STEP_SUMMARY` carries only the held Wikidata, held product and unmarked presence lines):
  `gh run view <id> --repo Trommsdorff/moleculefinder-etl --log | grep -E 'structure parts|repeat units|compare drawings'`.
  Unless a molecule or a pair is new that week they must read exactly:
  `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`;
  `repeat units: 2 (0 drawn this run)`;
  `compare drawings: 147 pairs (aligned 44, aligned+highlight 30, shipped 72, shipped+highlight 1); 147 carried, 0 repainted, 0 made`.
  And the web data PR must not touch `compare_drawings.json` and must change no `structure_svg`, `structure_svg_key`,
  `structure_parts` or `structure_repeat_unit` in any molecule file (read the PR's file list; diff those four fields against
  `main`).
- **What holds the data PR, found at this deploy (it is narrower than the brief assumed).** The run's own check is the web
  repo's `ci / verify`, whose `lib/drawings.test.ts` pins by sha256 (`lib/fixtures/drawings-compose.json`) caffeine's three
  parts, the caffeine and theobromine pair's two drawings (the home page card) and acetone vs ethyl acetate's framed first
  drawing. If any of those bytes move, `verify` fails, `sync-web` leaves the PR open and fails, nothing deploys, and the
  `alarm` job opens the refresh-failure issue. **Any other part set or pair the run makes or changes is NOT held: the PR
  merges.** Nothing on the site renders those yet (the home card is the only drawing layer anywhere, and it is pinned;
  IndexNow ignores `structure_parts` and `structure_repeat_unit`), so nothing visible would move, but the acceptance would
  fail silently. No step fails on a `made` count.
- **If the lines differ:** a `made` or `repainted` above 0 with no new molecule or pair is a key that differs on Linux or an
  input that moved upstream. (1) Do not re-run the job, and do not merge a held PR by hand (a re-run replays the old merge;
  close and reopen the PR after a fix). (2) Compare the run's commit (`etl: refresh 2026-11-16`) with `0005fbe`: list the
  molecules and pairs whose key moved, and compare each key's inputs (the drawing's geometry, `isomeric_smiles`, the matched
  parts, the seeds). If a SMILES or drawing moved upstream, the new entry is legitimate (made from a proven reading, or
  recorded `unread`) and needs only a note. If the inputs are identical, the key depends on the platform: fix it on a branch,
  restore the shipped entries, and deploy on Garrett's word, before phase 7 renders any part. (3) While a PR is held the live
  site keeps last week's data (week 46, aspirin, on the home page).
- **For Garrett (recommended; BUILT the same day as the drawing guard, above):** a guard so the run's own check holds the PR on ANY such change: the ETL writes the
  three lines to the run summary and fails before its commit when it makes or repaints an entry the previous snapshot had
  with the same drawing and SMILES. An ETL push deploys nothing, so it can go in before Monday on his word.

The build record (2026-11-12):
Build plan everyday chemistry, phase 5B (content, the web's first use, the review page; the deploy waits for Garrett's
approval of `../moleculefinder-web/docs/design/phase-5-review-2026-11.html`). Garrett's rulings on 5A (2026-11-12): the four
unreadable drawings (aldosterone, chitosan, insulin, inulin) are not redrawn; 5A's results accepted. Full guide, section 9
of `docs/DRAWING-RECIPES.md`.
- **Parts:** 24 default rules (14 in 5A), each with a label, one sentence and `from` (standard chemistry), written true of
  every match; rules fixed most specific first from the contact sheet: epoxide (scopolamine read as ether), barbiturate ring
  (pentobarbital, amobarbital read as amide), imide and urea (phenytoin, buspirone, carbamazepine), carbamate (12 read as
  ester), lactone, sulfonamide (12 read as amine), guanidine, acetal and hemiacetal (glycosidic carbons read as ethers);
  ester, amide, aldehyde (formic acid, a formamide), amine, phenol (maltol), phosphate (glyphosate, fosfomycin,
  phosphocreatine, remdesivir are not phosphates), halogen (bleach, cisplatin) and ether narrowed by their own SMARTS; a
  fused benzene ring belongs to the ring system, so the ring system never repeats the benzene ring part. The `/in` hubs'
  `categories.FUNCTIONAL_GROUPS` untouched. **718 molecules show parts (1,734 parts; 414 three, 188 two, 116 one), 193
  none, 4 unread;** 23 with curated parts: caffeine (unchanged) and the door chains' stop molecules (adenosine, theobromine,
  acetaminophen, ibuprofen, dextromethorphan, doxylamine, menthol, camphor, ethanol, maltol, furaneol, sucrose, aspartame,
  sucralose, stevioside, xylitol, erythritol, sodium bicarbonate, sodium carbonate, vitamin C, citric acid, limonene).
  Without parts on purpose: ammonia, hydrogen peroxide, sodium hypochlorite, sodium hydroxide, gluten, starch, cellulose.
- **Text rules:** `drawings.check_text()` at the start of `stage_transform` (no dash, no advice word, no completeness phrase,
  no LD50, no "inferred", lengths, a full stop) beside the claim rule (kind `part`; no new claims_allowed entry).
- **Captions, all 31 highlighted pairs:** `drawings.caption_rule` writes them from the computed difference (substructure
  facts, no layout); 19 by rule, 12 curated with the reason under `curated:` (erythritol/allulose, hyoscine
  butylbromide/scopolamine, nicotinamide/niacin, prednisone/dexamethasone, xylitol/erythritol, and the seven 3D marks); a
  test holds every other caption to the rule.
- **Three-dimensional marks (the one engine change):** `stereo:` in `compare_drawings.yaml`, a pattern matched on both
  molecules that must light the same atoms across the core map; joins the pair's key only when present. Seven pairs:
  armodafinil/modafinil, betamethasone/dexamethasone (C16's methyl), dexmethylphenidate/methylphenidate,
  escitalopram/citalopram, eszopiclone/zopiclone, isotretinoin/tretinoin, levocetirizine/cetirizine.
- **Found and fixed, a 5A fault:** pinning the second molecule to the first's core can draw a double bond the wrong way
  round (tretinoin laid out on isotretinoin came out cis; checked every aligned pair, the only one). `_double_bonds_kept`
  refuses such a layout; isotretinoin vs tretinoin shows its two shipped drawings, each marked from its own reading
  (`drawings: shipped`, `_stereo_mark_shipped`). **147 pairs: aligned 44, aligned+highlight 30, shipped 72,
  shipped+highlight 1.**
- **Vitamin C (live copy):** "humans, apes, monkeys and guinea pigs cannot" (lemurs can); 189 characters, title
  unchanged; the citrus door re-pinned (`49ba2ef87e15`).
- **Checks:** every 5A proof passes (two counts updated for the new pairs: 74 aligned, the mode table; the dot test now
  also places a chain-end double-bond carbon midway between its two lines, as RDKit does); suite **1,154 passed, 1
  skipped**; ruff 130 (= main); pinned build (`sync-inputs` f69fd345c58bfa08, keys blanked) 0 POSTs, twice byte-identical;
  every `structure_svg` byte for byte unchanged; against 5A the snapshot changes by `structure_parts` (726 files), vitamin
  C's line and description, the line's quote in doors.json and worlds.json, and compare_drawings.json (30 pairs made: 23
  captions, 7 marks).
- **Scripts:** `scripts/compose_fixture.py` writes the web's proof fixture (`lib/fixtures/drawings-compose.json`);
  `scripts/phase5_review.py --shots DIR --checks FILE` writes the review page from the snapshot.
- **Deploy (Garrett's word, after he approves the review page), before Monday 2026-11-16's weekly run:** ETL `main`, then
  web `main`. Monday's acceptance: `structure parts: 718 carried, 0 made, 193 with no part, 4 drawings unreadable`,
  `repeat units: 2 (0 drawn this run)`, `compare drawings: 147 pairs (aligned 44, aligned+highlight 30, shipped 72,
  shipped+highlight 1); 147 carried, 0 repainted, 0 made`.

## Phase 4, door seeds (2026-11-10): DEPLOYED 2026-11-10 with Garrett's rulings (ETL `be2ed30`; code `557077d`, data `2dbbd3d`)
**Garrett approved the review page on 2026-11-10 with rulings; applied and DEPLOYED the same day about 15:44 UTC on his word.** Rulings: bread re-ordered around what makes bread bread (starch; cellulose, unmarked, with its note; gluten; ethanol, formed by fermentation, "Made by the yeast as the dough rises; most bakes off"; the smell, maltol and furaneol; then also in the loaf, the other six; maltodextrin leaves the stops for starch's Read more as the maltodextrin vs starch answer line and link; card line, lede and headings rewritten); doxylamine's line stays; dextromethorphan's stop accepted; the bleach and ammonia sentence stays in Read more; coffee keeps the half-life sentence and theobromine's stop gains, in its first layer, "Dogs clear theobromine far more slowly than people do, which is why chocolate is dangerous to them." (a new stop field, `note`: one sentence of new writing, 40 to 160, house rules, claim corpus); the added members stay. **Four line fixes (live copy):** the baking soda vs washing soda sentence now reads Garrett's wording ("both sodium salts of carbonic acid, NaHCO3 against Na2CO3: washing soda has a second sodium where baking soda keeps a hydrogen..."); vitamin C's line "Vitamin C, the nutrient whose absence causes scurvy. Dogs, cats and nearly all other mammals make their own, but humans, other primates and guinea pigs cannot, so ours has to come from food." (190, also its description; title unchanged; "nearly all other mammals" rather than "most animals": no claim word and true, since most bony fish cannot make it either); limonene "makes up most of citrus peel oil" (claims_allowed entry, science); ammonia's "Dissolved in water, ammonia is alkaline, which breaks up grease, and it evaporates completely, which is why it leaves glass without streaks." placed as a sixth sentence of the ammonia vs bleach paragraph (so the door quotes it by reference and ammonia joins what_it_does, 22 entries); every door reference re-pinned. **Asked in the session:** that placement shows on `/vs/ammonia-vs-sodium-hypochlorite`, and the IndexNow dry run listed 15 URLs that missed `/roam/citrus` (a world page was fingerprinted on its summary only, not the roster lines it shows); Garrett chose to fix the gap first: `scripts/indexnow-urls.mjs` now fingerprints a world over its detail too, with a test that fails on the old script. **Checks:** ETL 1,125 passed, 1 skipped; ruff 130 (= main); pinned build (f69fd345c58bfa08, keys blanked) twice byte-identical, 0 POSTs; the snapshot changed only by doors.json, the three paragraphs, vitamin C's line and description, ammonia's what_it_does and the Citrus world's quote of the line; 281 door strings clean. Web: verify-snapshot OK, typecheck clean, `npm test` 258 + 21 skipped with no build (CI runs `npm test`, whose pretest regenerates the embed cards; bare `npx vitest run` read stale cards), build 3,091, 279 on the build, sitemap 1,711. Against a build of main (one saved news feed): visible changes only on `/m/ascorbic-acid`, the five food pages that quote it (`/whats-in/citrus`, `fruit`, `chili-peppers`, `romaine-lettuce`, `bullens-pilsnerkorv`), `/roam/citrus`'s world panel, its embed card, and the three /vs paragraphs; titles, descriptions and answer lines unchanged elsewhere. **Deployed:** no other branch waiting, origin unmoved; ETL `main` 4c635a7 -> `be2ed30` (`557077d` code, `2dbbd3d` data, `be2ed30` review page; pushed 15:42:51 UTC, deploys nothing), web `main` c6102f3 -> `9e99180` (`96cc354` sync, `d035a97` review page, `9e99180` the IndexNow fix; pushed 15:43:04, no news run in progress); GitHub deployment `7686722754` Production success 15:44:12. **IndexNow** run 42847461230: 1,711 -> 1,711, 0 new, 16 changed (the 10 changed pages plus 5 label pages and `/vs/citric-acid-vs-ascorbic-acid` fingerprinted on vitamin C's record), 16 submitted and 16 accepted, audit exact, `indexnow-last` -> `9e99180`. **Live:** the new lines on `/m/ascorbic-acid` (title unchanged) and the three /vs pages; `/whats-in/medicine-cabinet`, `sugar-and-sweeteners`, `household-cleaners` 404 and absent from the sitemap and the search index; `/`, `/whats-in/coffee`, `/whats-in/bread` identical in visible text to the main build, `/whats-in/citrus` identical but for vitamin C's line; all 200 with 0 console errors and 0 failed requests (headless Brave); sitemap 1,711. `.next` deleted (434 MB); `df -h /` 396 GiB free at the start, 391 before the deletion, 392 after. **For phase 6/7:** a stop may carry `note` (render under its text, first layer); bread has six stops, "Also in the loaf" last; `scripts/frozen-text.mjs` still needs its phase 2 `EXPECTED` cleared, and vitamin C's description is now part of the baseline.
Build plan everyday chemistry (`../BUILD-PLAN-everyday-chemistry-2026-11.md`), phase 4, with Garrett's ruling of 2026-11-10 (the web
phases deploy one at a time; the group pages go live in phase 7). Branch `door-seeds-2026-11`, never pushed. **Nothing renders it yet.**
- **`transform/doors.py`.** `load_seeds()` reads `sources/seeds/doors/<slug>.yaml` (the six: coffee, medicine-cabinet, bread,
  sugar-and-sweeteners, household-cleaners, citrus; the file name is the slug). `compile_doors(molecules, comparisons, boards, products,
  product_pairs)` runs in `pipeline._preflight` (now a 4-tuple: boards, comparisons, queue, doors), after the comparisons, against the
  staged products.json and product_pairs.json, so a failure stops `mfetl load` and `mfetl export` before anything is written
  (`DoorError`, every problem listed, each naming the door and the fact). `snapshot_export.export(..., doors=)` writes
  `data/snapshots/doors.json` and removes it when there are no seeds.
- **A seed holds references, not copies.** Text: `why`, `sentence` (+ `starts`), `answer`, `editorial` (+ `starts`), `product_pair`,
  `board`, `world`; each with `pin`, 12 hex of sha256 over the whitespace-collapsed text (`doors.pin`, the same as `claims.line_id`), so
  an edited line stops the build until the door is read again. "Also on the list" lines are the list's own why-it-matters lines,
  unpinned. Numbers: `amount: {list}` (the list's note, "~" -> "about"), `strength: {label}` (the DailyMed active's own figure),
  `sweetness: <slug>`. Marks: `mark: {list}` reads the presence the list's own seed holds (a products.json row, else a curated hub
  category); a lead molecule with no list says why in `unmarked` (new writing). Stops carry `labels` (label rows: purpose and strength
  as the label states them), `items` (a grid; `companion` draws a second molecule), `more` (Read more: references, a `subheading`, an
  `aside`), `links` (typed targets: molecule, pair, product, product_pair, hub, board, world; each must have a live page) and `requires`.
- **`requires:`** `lists: {product, molecule, role?, purpose_has?}`, `not_lists`, `in_list: {list, molecule}`, `page`, `formula_delta:
  {a, b, delta}` (signed, "Cl3H-3O-3"), `sweetness_at_least`, `says: {ref, words}`. Resolving any reference is itself a requirement.
- **Rules the compiler holds.** An in-place door's stops plus `also` equal its product page's list exactly (nothing lost when phase 7
  upgrades it); a group (`page: {group}`) passes the three-molecule gate, lists `members`, is `live: false` with `interim` (the page
  its home card links to) until phase 7, and is not a product page; a live door may not carry `interim`. Every string shown: no dash,
  no advice or dosing word (the web's ADVICE), no completeness phrase, no "LD50", no "inferred", any hangover line says "long blamed
  for part of a hangover"; new writing also the /vs advice patterns and lengths (title 60, lede 260, card line 130, heading 72, page
  title 65, description 100 to 160); titles, ledes, card lines, page titles and descriptions unique; a group description is no molecule
  page's. **`claims.corpus()` now includes the doors' new writing as kind `door`** (`doors.door_strings`): a claim word there needs an
  entry under `door:` in claims_allowed.yaml (none carries one today).
- **`what_it_does.yaml`** -> `doors.attach_what_it_does` in `stage_transform` (after the why-it-matters lines): `{sentences: [{text, pair,
  starts, href}], illustration, confidence, source}` on 21 records; every sentence a pinned comparison sentence from the molecule's own
  pair or naming it, no advice word, no LD50; illustrations only from `doors.ILLUSTRATIONS` (`receptor-block`). The licence gate cites it
  as curated (`IMPLIED`).
- **Scripts.** `scripts/door_pins.py` fills `pin: "?"` from the committed snapshot and never overwrites a pin (a mismatch is the build
  asking a person to read the changed line; replace that pin with "?" after reading). `scripts/door_chains_review.py` writes
  `../moleculefinder-web/docs/design/door-chains-review-2026-11.html` from doors.json and `scripts/door_chains_2026_11.yaml` (the basis
  for every new string and what needs Garrett); it refuses to write if a new string has no basis.
- **The chains, the changes from the plan's table and the seven questions for Garrett:** the plan's DONE block and the review page.
- **Checks.** `tests/test_doors.py` (35); suite 1,119 passed, 1 skipped; ruff 130 (= main). Pinned build (`sync-inputs`
  f69fd345c58bfa08, keys blanked) byte-identical on every repeat, 0 PubChem POSTs; against `main` exactly `doors.json` (new) and
  `what_it_does` on 21 molecule files (compared with the field stripped: identical); meta.json and `canon.parquet` unchanged. **The real
  `mfetl all` stops when a fact fails** (proved, then restored): a door's quoted sentence edited, a `requires` made false; the snapshot
  untouched by each failed run.
- **The weekly run.** It recompiles the doors from the seeds against that week's data. A DailyMed label that drops or gains what a door
  line rests on, a list that loses a stop molecule, a pair that loses its page: the run fails in the preflight, before the load, naming
  the door and the fact; the alarm issue opens; the live site keeps last week's data. To fix: edit the seed (and re-pin), or, if the
  label is wrong, hold the product (gate hold). A Wikidata edit cannot fail it: no door rests on a Wikidata row.
- **Deploy (Garrett's word, after he approves the review page):** ETL `main` first, then web `main` (no visible change), before phase 6.

## Phase 2, the copy sweep (2026-11-09): DEPLOYED 2026-11-10 with Garrett's rulings (ETL `4c635a7`, web `c6102f3`)
**The rulings and the deploy (2026-11-10).** Commits on the branch: `963b818` code (seeds, rule text, record, review generator, test), `6e4686f` data, `748a432` and `f9c273b` the hub-name fix, `4c635a7` the review page's final numbers. **Garrett's rulings (2026-11-10):** caffeine's editorial candidate A, as built; the 410 for `/whats-in/table-sugar` stands, `/in/table-sugar` stays; glutamic acid with the note on Cheese, Soy sauce and Mushrooms accepted as built; meloxicam's answer line stays (still `held`); **furosemide's answer line fixed** to "Furosemide is a strong loop diuretic acting in the loop of Henle, while hydrochlorothiazide acts further along the kidney tubule and is gentler." (its `held` entry removed: no claim word now). **Five line fixes:** doxorubicin "Its deep red colour comes from the four fused rings at the molecule's core."; radon "A radioactive noble gas that seeps from soil into basements and, as the densest gaseous element, gathers in low rooms. The US EPA ranks it second only to smoking as a cause of lung cancer. Element 86." (his 214-character wording trimmed to 200, facts kept; entry `history`, and the rule's text in `claims.py`, its `BASES` and the yaml header now say a US government agency's finding counts when the line names the agency, as suzetrigine's FDA line); nicotine's editorial "...addictive, and it clears fast: its half-life is only about two hours, part of why cravings return so quickly..." (`data` entry re-pinned); ABS "the tough, glossy plastic"; acetaldehyde "...and long blamed for part of a hangover." **Every acetaldehyde hangover line brought into line:** the why-it-matters line (and so its description), the formaldehyde/acetaldehyde paragraph ("...; it is long blamed for part of a hangover, and it causes the flushing reaction...") and that pair's answer line, "Formaldehyde is the simplest aldehyde, used in resins and embalming; acetaldehyde is what ethanol becomes in the body, long blamed for part of a hangover." (154; the answer line collided with "the one /vs description allowed to change", so it was asked in the session and Garrett chose to change it too; the wording first offered him ran 166, over the 160 limit, and was trimmed). No list note mentions it. `test_garretts_review_fixes_2026_11_10` holds all of it. **Found at the final check, ruled by Garrett in the session:** the frozen-text check (web `scripts/frozen-text.mjs`, new, every page title) found 7 titles moved by the 2026-11-10 roster removals, which the build session's check (only /vs, /m and the molecule of the week) never compared: six molecule counts (What's in tea 11 to 10, What's in wine 21 to 20, A glass of wine 6 to 5 on `/whats-in` and `/roam`, The smell after rain 4 to 3, Fresh-baked bread 6 to 5), **accepted as they are**; and `/in/table-sugar` "In Table sugar" -> "In Table Sugar", **fixed**: a curated overlay's `foods:` row named its category by title-casing the slug, and with glucose and fructose gone sucrose's row alone supplied the hub. `assemble._food_hub_names`: an overlay food row now takes the hub's name from food_hubs.yaml (`748a432` code and test, `f9c273b` data); five more rows align (Energy drinks on caffeine, Chili peppers and Hot sauce on capsaicin, Soy sauce on glutamic acid, Black pepper on piperine), no title moves. **Checks:** ETL 1,084 passed, 1 skipped (1,082 + 2); ruff 130 (= main); pinned build (`sync-inputs` f69fd345c58bfa08, keys blanked) twice after each change, exit 0, 0 PubChem POSTs, byte-identical; against the branch before the session the snapshot changes only in those lines and what quotes them (radon, doxorubicin, acetaldehyde, ABS: `why_it_matters` and `description`; nicotine: its editorial; comparisons.json: the two answer lines and the aldehyde paragraph) plus the six hub names; no title; descriptions 915 unique, 100 to 209 (duloxetine's 209 predates). Web, as CI runs it: `rm -rf .next`, verify-snapshot OK, typecheck clean, `npm test` 249 passed and 21 skipped with no build; build 3,091; 270 passed on the build; built sitemap 1,711; frozen-text check against a build of `main`: exactly the allowed differences. **DEPLOYED 2026-11-10 about 13:45 UTC on Garrett's word**, after his approval of the review page with rulings. ETL `main` b15488e -> `4c635a7` (pushed 13:43:52, deploys nothing), then web `main` b0c1412 -> `c6102f3` (pushed 13:44:08); origin/main unmoved in both (no rebase), no other branch waiting, no news run in progress (the 12:50 slot had not started). GitHub deployment `7683764053` Production success 13:45:18. IndexNow run 42827422015: 1,712 -> 1,711, 0 new, 385 changed, 1 removed (`/whats-in/table-sugar`), 386 submitted and 386 accepted, audit exact, `indexnow-last` -> `c6102f3`; then the six label-only pages by hand (base `6173fd4`, an empty delta): 6 submitted, 6 accepted, audit exact. **Live, all passed:** `/m/caffeine` candidate A; `/m/radon`, `/m/doxorubicin`, `/m/acetaldehyde`, `/m/acrylonitrile-butadiene-styrene` and `/m/nicotine` their final lines; `/vs/hydrochlorothiazide-vs-furosemide` and `/vs/formaldehyde-vs-acetaldehyde` the new descriptions, titles unchanged; `/whats-in/table-sugar` 410 with `x-robots-tag: noindex`; `/in/table-sugar` 200, "In Table sugar"; `/whats-in/tea` (10) and `/whats-in/wine` (20) without tannic acid; `/whats-in/cheese` glutamic acid with "free glutamate, the taste of MSG", no MSG link; `/whats-in/coffee` "Browse the coffee list"; sitemap 1,711; `/` and `/m/caffeine` 0 console errors. **Live Lighthouse** (mobile, median of 3, headless Brave): `/m/caffeine` perf 98, SEO 100, LCP 2.28 s, CLS 0, 391 KB; `/whats-in/coffee` 99, 100, 2.15 s, 0, 283 KB (observed first paint 0.35 to 0.45 s). `.next` deleted (434 MB; `out`, `.lighthouseci` absent); `df -h /` 405 GiB free before the web builds, 396 GiB after. No server left by this session (a GravityFinder `next-server` on port 3007, started 08:46 local by another session, was left alone). **Monday 2026-11-16's weekly run** is the first on this code: the seeds are already live, so its data PR carries no copy change, only week 47 (benzoic acid), meta 2026-11-16 and whatever Wikidata moves (held 7 days); the claim check passes at transform and the four data claims in the preflight; 424 products, `products_held.json` `[]`, the ledger keeps table-sugar and `lib/gone.test.ts` passes on its 410; sitemap stays 1,711; IndexNow 0 removed; `ci / verify` green. The review page (`scripts/copy_sweep_review.py`) now shows the rulings applied and the final text; it refuses to write when the record and the seeds disagree.
The build record (2026-11-09) follows.
Build plan everyday chemistry (`../BUILD-PLAN-everyday-chemistry-2026-11.md`), phase 2, with Garrett's amendment of 2026-11-10 (a
rewrite stays as interesting as the line it replaces: a specific true fact, never a list of where the molecule occurs). **Approved and deployed 2026-11-10
(above); the 2026-11-24 read no longer gates anything (Garrett, 2026-11-10; `../GSC-PRE-REDESIGN-2026-11-10.md`).**
- **THE CLAIM RULE (`transform/claims.py`).** A curated line may say "only", "first", "most", "leading", "largest", "world's", "never"
  or "always" when our data shows it and the build asserts it (basis `data`, with a named check in `DATA_CHECKS`), when it is a
  standard datable fact (`science`, `history`), or when the word ranks nothing (`ordinary`); a comparison answer line, never edited,
  may be `held` for Garrett. A claim about how common something is, what people do or a health outcome is rewritten or loses the word.
  **`sources/seeds/claims_allowed.yaml`** lists every line that keeps a word (180: science 68, history 65, ordinary 41, data 4, held
  2), pinned to the line by `line`, the first 12 hex of sha256 over its whitespace-collapsed text. Covered: why_it_matters.yaml,
  every curated editorial, comparisons.yaml's paragraphs and answer lines. **`claims.check_lines()` runs at the start of
  `stage_transform` and in pytest**: a new or edited line carrying a word with no matching entry, a stale entry, a wrong word list, an
  unknown basis or a `data` entry with no check stops the build, naming the line and printing its new hash. **To add or edit such a
  line:** check the claim, then write or update its entry (words, basis, why, line). **`claims.check_data_claims()` runs in
  `_preflight`** (so before the Supabase load and in the export): resiniferatoxin first on Spiciest and about 1,000 times capsaicin,
  ethanethiol in Most pungent's top three, glucose about three quarters as sweet, nicotine's half-life about two hours; a check is
  skipped only when its molecule is not in the catalog (no page carries the line). `CLAIM_WORDS` and `COMPLETENESS` ("every molecule
  in", "all the molecules in", "the molecules in it") are pinned here and in the web's `lib/copy-rules.ts`: change both or neither.
- **The sweep.** 1,229 lines examined (915 why-it-matters, 20 editorials, 147 comparison paragraphs, 147 answer lines); 252 carried a
  word. Rewritten: 71 why-it-matters lines, the caffeine and acetaminophen editorials, 27 sentences in 26 comparison paragraphs. The
  record, each with why the old line fails and the basis for the new: `scripts/copy_sweep_2026_11.yaml`. Wrong outright, not just
  overreaching: tirzepatide "the largest medicine on this site" (tesamorelin and insulin are heavier), semaglutide/tirzepatide "the
  two largest molecules in this catalog", insulin "the first human protein made by engineered bacteria", fluoxetine "the first SSRI to
  reach the market", olive oil "stays liquid in the fridge", HFCS "mostly" fructose, californium "a gram", PMD "the only
  plant-derived repellent", celecoxib "only COX-2", and furosemide's "where the bulk of it happens" (no claim word). The caffeine
  editorial on the branch is the review page's candidate A (adenosine, and coffee, tea and cocoa each evolving their own way of making
  it); candidate B is from our own presence marks. Answer lines held: hydrochlorothiazide/furosemide (wrong) and meloxicam/ibuprofen.
  **A why-it-matters line can move a title:** `assemble.title_synonym` picks the first display synonym the line uses, and a first
  sulfuric acid rewrite naming "oil of vitriol" would have made "Sulfuric acid (Oil of vitriol)". Compare `title` and
  `title_synonym` against main after any rewrite.
- **Garrett's rulings of 2026-11-10.** Tannic acid off `food_hubs.yaml` tea and wine and the glass-of-wine world (roster and journey);
  2-nonenal off after-the-rain (it stays on beer); ethyl maltol off fresh-bread (roster and journey); glucose and fructose off
  table-sugar; cheese, soy-sauce and mushrooms list `glutamic-acid` in place of MSG, with `curated/glutamic-acid.yaml` adding the
  three `foods:` rows and the note "free glutamate, the taste of MSG" (marks unchanged). Hand marks 521 -> 514 (none 28 -> 21;
  `tests/test_presence.py` updated). **Table sugar is then sucrose alone**, under the gate: its `products.yaml` row is removed (a
  comment says why), the ledger keeps the slug, the web answers 410; `tests/test_relationships.py` has `SINGLE_SUBSTANCE_LISTS` for
  the table-sugar hub (it keeps `/in/table-sugar`). Garrett may prefer a one-molecule page instead (review page).
- **Checks.** `tests/test_copy_sweep.py` (18): the pinned lists, the matcher, every line covered, new/edited/stale/wrong entries
  fail, the data claims hold and refuse when broken, the named wrong claims gone, caffeine's places are its natural marks, house
  rules, the removals in the seeds and the snapshot, glutamate. Suite 1,082 passed, 1 skipped (1,064 + 18); ruff 130 (= main). Pinned
  build (keys blanked) from the final code three times, exit 0, 0 PubChem POSTs, byte-identical (the very first run reported the
  table sugar row as removed against main's products, so its products_gate.json differed once; every run after is identical).
  Against main: 79 molecule files, comparisons.json, products.json, worlds.json, products_gate.json; no title moves; featured.json
  and canon.parquet unchanged; descriptions 915 unique, 100 to 209 (duloxetine's 209 predates; fluvoxamine's 202 now under 200).
- **Review page:** `scripts/copy_sweep_review.py` writes `../moleculefinder-web/docs/design/copy-sweep-review-2026-11.html` from
  the record, main's seeds (git) and claims_allowed.yaml. Rerun it after any change to the record or the seeds.
- **Before the deploy:** merge `main` (Monday's data) into the branch, rerun the pinned build and the claim test.

## Phase 1, the presence field (2026-11-09): DEPLOYED 2026-11-10 with Garrett's corrections (ETL `b15488e`, web `b0c1412`)
Build plan everyday chemistry (`../BUILD-PLAN-everyday-chemistry-2026-11.md`), phase 1; Garrett's rulings b and g. Every curated
food, drink, product and world entry says by hand how its molecule comes to be there, so no page ever shows an inferred mark.
**Garrett approved the review page on 2026-11-10 with corrections; applied, then DEPLOYED on his word, 2026-11-10 about 02:33 UTC**
(record below, "The corrections and the deploy"). No page renders the field yet.
- **`transform/presence.py`.** Values `natural`, `added`, `body`, `formed` (+ `formed_when`: roasted, baked, cooked, cured, aged,
  crushed (added 2026-11-10), fermentation; `FORMED_WHEN` holds the page words), `none` (+ a written `presence_note`). `load_marks()` reads and checks every
  mark; `mark_categories()` stamps the curated `food`/`product` categories (after the prune, so exactly the shipped ones);
  `mark_products()` stamps every products.json molecule row by role (curated hub, world, Wikidata from the seed; label rows
  `added` and class rows `none` by rule, `rule: "label"`/`"class"`), and `attach_products` copies the mark onto the molecule's
  `products` rows. Exported shape: `presence: {value, formed_when?, note?, rule?, confidence: "from_source", source: "curated"}`.
  `licence_gate` cites each mark's source.
- **The seeds.** Each entry is a flow mapping, `- {slug: niacin, presence: formed, formed_when: roasted, presence_note: "..."}`
  with the old comment kept: `food_hubs.yaml` (306), `product_hubs.yaml` (83), the curated overlays' `foods:` rows (43 in 20
  files; 20 repeat a food-hub row and must agree, or the build stops), `worlds.yaml` rosters (60, now block lists;
  `load_worlds` and `_load_hub_yaml` still return slugs, so trails, worlds.json and the product compiler are unchanged), and the
  new `presence_wikidata.yaml` (the 49 Wikidata ingredient rows, `products: {<product>: [{slug, presence, ...}]}`).
- **Stops the build** (`PresenceError`, raised at the start of `stage_transform` and in pytest): no mark, a value outside the
  list, `formed` without a listed `formed_when`, `none` without a reason, a dash or "inferred" in a note, a note over 160, two
  marks for one fact. **Never stops Monday:** a Wikidata row a refresh adds with no mark is exported `presence: null`, listed in
  the committed `data/seed/presence_unmarked.json` (`[]` today) and, on Actions, a `::notice` and a run-summary section
  ("Ingredient rows with no presence mark"); a seed mark whose row Wikidata dropped is logged as unused. To fix: add the row to
  `presence_wikidata.yaml`.
- **Numbers (as built 2026-11-09; superseded by the corrections below).** 521 distinct hand marks (541 seed rows): natural 208,
  added 212, formed 48 (fermentation 27, roasted 7, aged 5, baked 5, cured 2, cooked 2), body 16, none 37 (20 with a reason, 17
  "not yet checked"). By rule: 2,479 label rows on 371 label pages added, 4 PFAS rows none. 412 curated categories marked.
- **Checks.** `tests/test_presence.py` (25); suite 1,060 passed, 1 skipped (1,035 + 25); ruff 130 (= main). Pinned build
  (`sync-inputs` f69fd345c58bfa08, keys blanked) twice, 0 POSTs, byte-identical; against `main` 477 molecule files and
  products.json differ by `presence` alone (compared with the field stripped), `canon.parquet` unchanged, plus
  `presence_unmarked.json`.
- **`scripts/presence_review.py`** rebuilds the review page from the seeds (after Garrett's corrections, edit the seed lines,
  run it, rebuild).
- **For Garrett (recommendations, all answered 2026-11-10):** `crushed` added; ethyl maltol and 2-nonenal come off their worlds
  in phase 2; folic acid in greens stays unmarked.
- **The corrections and the deploy (2026-11-10).** Garrett's rulings, applied to the seeds only (commits `089068f` code, seeds and
  tests, `b15488e` data, on top of the branch's `e5d6ee6`): phenethylamine and tyramine in Chocolate, Cocoa and the Chocolate
  world (6) formed by fermentation ("Made by microbes from the bean's amino acids as the cocoa ferments." for tyramine, "Made by
  microbes as the cocoa ferments; roasting forms more." for phenethylamine); tannic acid in Tea, Wine and A glass of wine (3)
  unmarked, "Tea and wine tannins are a different family from tannic acid; this entry is due to be removed."; benzene and
  toluene in Fuel and flame (2) unmarked, "Partly from the crude oil and partly made in refining."; hyaluronic acid in Sunscreen
  and summer skin body, "Your skin makes it; skincare products also add it."; Valio ValSa milk salt's four elements unmarked,
  "The milk salt's composition is not confirmed, so it carries no mark."; 2-nonenal in The smell after rain unmarked, "No basis
  found for it here; this entry is due to be removed."; `crushed` joins `FORMED_WHEN` ("Formed when crushed") and allicin and
  allyl isothiocyanate in A spicy dinner are formed, crushed, reasons kept; methylglyoxal in Honey natural -> formed, aged,
  "Forms from the nectar's dihydroxyacetone as the honey matures; manuka honey holds the most." (no other list carries
  methylglyoxal; a test holds any future one to the same mark). Apostrophes written straight, as every other note. 20 entries.
  **Counts now:** 521 hand marks: natural 207, added 212, formed 57 (fermentation 33, roasted 7, aged 6, baked 5, cured 2, cooked
  2, crushed 2), body 17, none 28 (each with a reason). No entry carries "not yet checked". By rule unchanged (2,479 label rows
  added, 4 PFAS rows none). **Tests** (+4, `tests/test_presence.py`): the closed list exactly (with crushed), no "not yet
  checked" in any mark or any seed or overlay file, the counts above pinned, each correction. 1,064 passed, 1 skipped; ruff 130
  (= main). **Pinned build** (`sync-inputs` f69fd345c58bfa08, keys blanked) twice: exit 0, 0 PubChem POSTs, byte-identical over
  `data/seed` and `data/snapshots`; against the branch before the session exactly 14 molecule files and `products.json`
  change, and with `presence` stripped every one is equal: 41 presence changes, all and only the 20 corrected entries (their
  categories, their products.json rows and the molecules' own products rows); `canon.parquet` unchanged. `scripts/
  presence_review.py` now lists the corrections first (and asserts none is "not yet checked"), the rulings in place of the
  questions; the page regenerated. Phase 2 queue (Garrett, 2026-11-10): the plan's phase 2, "Garrett's rulings, 2026-11-10".
  **Deployed:** no other branch waiting in either repo; origin/main unmoved (ETL `fcc88f4`, web `8bd8e47`), so no rebase; no
  news run in progress (the 00:50 slot had not fired). ETL `main` fcc88f4 -> `b15488e` (pushed 02:32:41 UTC, deploys nothing,
  with the notes commit `9277d7d` and the phase 1 commits), then web `main` 8bd8e47 -> `b0c1412` (pushed 02:32:58). GitHub
  deployment `7671909837` Production success 02:33:55. IndexNow run 42743636072: 1,712 -> 1,712, 0 new, 0 changed, 0 removed,
  audit exact, nothing submitted (`indexnow-last` stays `8bd8e47`). Live `/`, `/whats-in/coffee`, `/m/caffeine`,
  `/whats-in/ambien` 200, 0 console errors, 0 failed requests (headless Brave); sitemap 1,712.
  **Monday 2026-11-16's weekly run is the first on this code:** it rebuilds the same marks from the seeds (nothing is fetched
  for them), so the data PR's only presence change would come from Wikidata: a new "has part" row is exported unmarked, listed
  in `presence_unmarked.json` (today `[]`) and the run summary, and never fails the run; a dropped row is logged as unused. The
  PR carries week 47 and meta 2026-11-16 as usual; IndexNow ignores `presence`, so no page is sent for it.

## Gate hold (2026-11-09): a live product page is held, never silently dropped. DEPLOYED 2026-11-10 (ETL `fcc88f4`; `24cce3a` code, `688b084` data)
**DEPLOYED 2026-11-10 about 01:10 UTC (2026-11-09 his time) on Garrett's word**, with both choices confirmed: Ambien restored on Cosette's current label, Blue Lizard Sport SPF 50 on Crown's current label (the mineral-only formula). Before the push: origin/main unmoved in both repos (ETL `ed5912d`, web `1c1c9d5`), no rebase; ETL venv pyarrow 26.0.0 -> **26.0.1**, the version weekly run 42638720696 installed (`pip install -e .` leaves it unpinned, so the run takes the newest), and the pinned build (`sync-inputs` f69fd345c58bfa08, keys blanked) exited 0 with `git status` clean, `canon.parquet` included; web `front-door-research-2026-11` merged in as `8bd8e47`, documents only (30 files under `docs/design/`, nothing under app/, components/, lib/, data/ or public/, checked by diff). Checks: ETL 1,035 passed, 1 skipped, ruff 130 (= main); web `rm -rf .next`, verify-snapshot OK, typecheck clean, vitest 244 passed and 20 skipped with no build, build 3,093 pages, 264 passed on the build, built sitemap 1,712; IndexNow dry run vs live `1c1c9d5`: 2 new, 21 changed, 0 removed. No other branch was waiting. ETL `main` ed5912d -> `fcc88f4` (pushed 01:07:14 UTC, deploys nothing); web `main` 1c1c9d5 -> `8bd8e47` (with `94ae652`, `12e6f93`, the docs merge; pushed 01:09:25 UTC; the auto-mode classifier refused the first attempt and Garrett confirmed; no news run in progress, the 18:50 slot had run at 22:44 and the 00:50 slot had not started). GitHub deployment `7670641494` Production success 01:10:27 UTC. **IndexNow** run 42733844306: 1,710 -> 1,712, 2 new, 21 changed, 0 removed, 23 submitted and 23 accepted, audit exact, `indexnow-last` -> `8bd8e47` (the same base and head as the dry run, which listed both restored pages, so nothing was sent by hand). **Live, all passed:** `/whats-in/ambien` 200, "from Cosette Pharmaceuticals, Inc.", 11 ingredients, 6 matched, set id `747949c5-...`, no Sanofi; `/whats-in/blue-lizard-sport-spf-50` 200, "from Crown Laboratories", version 2, set id `2f3844d8-...`, 33 ingredients, 8 matched, zinc oxide (10%) the linked active, titanium dioxide "(active)" under Also on the label, no octisalate anywhere in the page; `/m/zolpidem` lists Ambien, `/m/zinc-oxide` and `/m/gluconic-acid` list Blue Lizard under "Found in these products"; `/whats-in/sudafed-sinus-congestion` and `/whats-in/mucinex-vs-sudafed-sinus-congestion` 200; sitemap 1,712; `/` and `/m/caffeine` 200 with 0 console errors and 0 failed requests. **Live Lighthouse** (mobile, median of 3, headless Brave): Ambien perf 100, SEO 100, LCP 1.87 s, CLS 0, TBT 0, 275 KB; Blue Lizard 99, 100, 2.13 s, 0, 0, 276 KB (one of its three runs had CLS 0.03). `.next` deleted (434 MB; `out` and `.lighthouseci` absent); `df -h /` 437 GiB free before and after. **Monday 2026-11-16's weekly run is the first on this code:** green, both new set ids fetched (the products cache lives 6 days), 425 products pass, 0 held (`products_held.json` stays `[]`, the all-clear shows held 0), the ledger 425 products and 11 pairs unless a new page arrives; data PR with week 47 benzoic acid and meta 2026-11-16, `ci / verify` green with `lib/gone.test.ts`; sitemap stays 1,712; IndexNow 0 removed. A label that 404s again shows as held (notice, run summary), never as a missing page.
Branch `gate-hold-2026-11` (from `main` `ed5912d`, the 2026-11-09 refresh); web branch of the same name. Never pushed.
**The incident.** `/whats-in/ambien` and `/whats-in/blue-lizard-sport-spf-50` (live since 2026-10-22) answered 404
from the 2026-11-09 deploy: the weekly run (42638720696) re-fetched every label (the products cache lives 6 days)
and DailyMed answered 404 for both set ids, so `dailymed.fetch` returned None, the cache stored `{"missing": true}`
(fetched 14:52 and 14:53 UTC) and the gate wrote "label not found on DailyMed" into `products_gate.json` (423 of 476
pass, 425 the week before). Nothing logged the set ids; the run, web PR #14 and its CI were green.
- **Ambien:** Sanofi's label (`c36cadf4-...`, version 26, 2025-04-15) was retired; DailyMed's history endpoint still
  knows it, its SPL is gone. The brand's current label is Cosette Pharmaceuticals' (`747949c5-2c91-4909-8a07-71b6826f8e97`,
  version 1, 2025-02-07): the same film-coated tablets with the same eleven ingredients. Not a lost ingredient, not a
  code match, not Wikidata.
- **Blue Lizard Sport SPF 50:** Crown withdrew the label the page read (`4955fa1c-...`, version 8, 2026-05-01; DailyMed's
  history lists a version 9 dated 2026-11-02, but the SPL answers 404). It was the octisalate formula (actives
  octisalate, titanium dioxide, zinc oxide 10%). Crown's current Blue Lizard Sport SPF 50 Sunscreen lotion label is
  `2f3844d8-0367-aad9-e063-6294a90a1fce` (version 2, 2026-01-12), the mineral formula (zinc oxide, titanium dioxide).
**The rule (`transform/products_hold.py`, wired in `stage_transform`).** A product the SHIPPED snapshot has
(`data/snapshots/products.json` read before the export overwrites it), whose row is still in `products.yaml`, and which
this run would drop for any reason, is HELD: its shipped entry is published again (molecule titles follow the catalog),
the gate report marks its failure `"held": true` and gains `held`, `held_products`, `removed_products`; one `held:` log
line per product (the gate's reason, the shipped set id, version and date, what to do), a `::notice` and a "Product pages
held" section of the run summary on GitHub, and the committed `data/seed/products_held.json` (`[]` when nothing is held;
`since` keeps the first held date). A product leaves ONLY when its row is removed from `products.yaml`: it is not held,
it is logged as removed (`::warning`), and the web must list `/whats-in/<slug>` in `lib/gone.ts` (410, noindex, through
`proxy.ts`, tranche 2's mechanism; the sitemap drops it and IndexNow submits it as removed). A held product whose
molecules left the catalog and that would fall under 3 refuses the run, naming it. `etl.yml`: a `Count held product
pages` step (`if: always()`) feeds `products_held` into the all-clear summary and the alarm's summary, issue body and
"Failed again" comment. `dailymed.fetch` now logs every 404 with its set id.
**The ledger.** `data/snapshots/products_published.json` lists every product and comparison slug ever published; the
export writes the union of the previous ledger and this snapshot (never shrinks; never deleted). Seeded from every
`products.json` and `product_pairs.json` main has carried: 425 products, 11 pairs. It reaches the web with
`npm run sync-data`, where `lib/gone.test.ts` fails if a ledger slug has neither a page nor a 410.
**Garrett confirmed (2026-11-09): both restored by re-pointing their rows to the current labels** (`products.yaml`, a comment on
each row). Ambien: the product is exactly what it was, so it is restored; only its source line changes (Cosette, version
1). Blue Lizard: the product (same maker, name and form) is still on DailyMed, reformulated; the page now reads the
current label: 8 molecules (zinc oxide 10% active; aluminium oxide, stearic acid, EDTA, water as before; arginine
gone; gluconic acid, tocopherol, aspartic acid new), 24 names under "Also on the label", titanium dioxide still the
unmatched active, octisalate gone. The alternative for Blue Lizard is removal: drop the row and add the path to the
web's `lib/gone.ts`.
**Checks (keys blanked).** `mfetl sync-inputs` (f69fd345c58bfa08, 5,961 files), then `mfetl all` twice: exit 0, 0
PubChem POSTs; the first fetched the two new labels and one parent; the two builds byte-identical over `data/seed` and
`data/snapshots`. Against `main`: 2 product pages back (425, by_kind as on 2026-11-02), every other product entry
identical, 14 molecule files changed by `products` alone (allura-red-ac, aluminium-oxide, aspartic-acid, cellulose,
EDTA, gluconic-acid, lactose, magnesium-stearate, polysorbate-80, stearic-acid, tocopherol, water, zinc-oxide,
zolpidem), the new ledger and `products_held.json` (`[]`); and, as consequences of the two labels, `products_gate.json`
(425 pass, 51 fail, held 0), `next_tranche_queue.csv` (6 new names, the rest re-ranked by count) and `unii_index.json`
(+1: copper gluconate -> gluconic acid, by parent). meta.json unchanged (2026-11-09). **`canon.parquet` is rewritten by
any Mac build with identical rows**: only its writer stamp differs (pyarrow 26.0.0 here, 26.0.1 on the weekly run), so
it was restored from main; `pip install pyarrow==26.0.1` in the venv would make the Mac byte-exact again. **Replay of
2026-11-09 through the rule, in memory** (the old set ids, this cache's 404s, the 2026-11-02 snapshot as shipped): 423
pass, both held, each byte for byte its 2026-11-02 page. 1,035 tests passed, 1 skipped (1,016 + 19 in
`tests/test_products_hold.py`); ruff 130 (= main).
**Deploy (Garrett's word): ETL `main` FIRST, then web `main`, clear of the news cron (:50 past 00/06/12/18 UTC) and
before Monday 2026-11-16's weekly run.** A run on the old ETL would rebuild products.json from the old seed rows without
the two pages or the ledger, and the web's new test would then (rightly) hold that data PR.

## Trust run 8 (2026-10-26): a Wikidata edit ages 7 days before it ships. DEPLOYED 2026-10-27 (`3ab6178`)
**DEPLOYED 2026-10-27 about 01:25 UTC on Garrett's word** (his brief carried the deploy step). No other branch was
waiting in either repo. ETL `main` 2931e21 -> `3ab6178` (with the waiting notes commits `9522123`, `8bf0cf6`, rebased
onto Monday's refresh; deploys nothing, no workflow fired on the push). Web not pushed: its sync changed nothing.
**The incident** (company CLAUDE.md "Weekly loop, 2026-10-26"): an anonymous edit (revision 2560697164, 2026-10-25
13:37:28 UTC, a temporary account) set propane's (Q131189) English label to "priest"; Monday's run read it live and
would have titled the page "Propane (Priest)". Garrett held propane by hand on web PR #12, but Monday's refresh
(`2931e21`) had already committed "priest" HERE, in `canon.parquet` and `propane.json`.
**Garrett's ruling:** not a blacklist of names. A CHANGE to a Wikidata text field the site shows ships only once the
Wikidata revision that introduced it is at least 7 days old; until then the shipped value stands (the spirit of the
2026-09-28 placeholder carry). A brand-new molecule takes the current value; an edit reverted before it ages never ships.
- **The fields:** the English description, label and aliases, all read by `descriptions_for_cids` (they feed `summary`,
  `title_synonym`, `display_synonyms`, `wikidata_names`). Nothing else the ETL reads from Wikidata is text: product
  parts (`parts_for_qids`) are P527/P186 statements, and the notability query is unused while the Scope B CSV exists.
- **Per field, not per item (chosen over the `modified` stamp).** `modified` alone would hold every field of any item
  edited for any reason (propane's previous edit was a statement). `transform/wikidata_age.py` instead reads, for each
  item whose values differ from the shipped ones, the item AS IT STOOD AT THE CUTOFF (now minus 7 days):
  `wikidata.entity_as_of`, the revisions API with `rvstart=<cutoff>&rvdir=older&rvlimit=1`, one request per changed item
  (about 134 KB for propane), plus one batched `wbgetentities props=info` request per 50 items for the modified dates the
  report prints. A field ships when the item already carried that value at the cutoff, else the shipped value stands.
  A CID moving to another item (or losing its item) is aged by the item's P662 at the cutoff the same way, and holds
  the whole shipped entry until settled. An alias list ages as one field (order matters on the page).
- **"Shipped"** = the committed `data/seed/canon.parquet`, read by `build_scope_b_canon` before the seed stage
  overwrites it (it holds each CID's raw QID, description, label and aliases; the records carry only filtered names).
  A held value is written back into the new parquet, so next week compares against it again.
- **Reproducible:** the answers go in `raw_cache/wikidata/ageing.json` (an `entries` map, hashed per entry by the inputs
  manifest). The weekly run asks afresh every run (`AGEING_TTL_DAYS` 0, the cutoff moves); a pinned build reuses the
  artifact's answers and asks only for an item it lacks. A failed read fails the run (`WikidataQueryError`);
  `MFETL_ALLOW_STALE_WIKIDATA=1` holds every change instead.
- **Visible, not silent:** one log line per held field (`held: <slug>: <field> held, shipped ..., Wikidata now ...,
  item <qid> modified <date>`; an alias line says only what was added or removed), a GitHub notice and a step-summary
  section, and `data/seed/wikidata_held.json` (committed; `[]` when nothing is held). `etl.yml`: a `Count held
  Wikidata changes` step (`if: always()`; counts the file only if this run rewrote it) feeds the `wikidata_held` job
  output into the all-clear job's new `Summary` step and the alarm's summary, issue body and "Failed again" comment.
- **The alarm issue's new sentence:** "If the data PR's check failed: re-running a failed check on the data PR reuses
  the old merge and cannot pick up a fix on main; close and reopen the PR to get a fresh check."
- **Tests:** `tests/test_wikidata_age.py` (22): a fresh edit held (and exactly one info and one revision request), an
  8-day-old edit ships, a reverted edit changes nothing and asks nothing, a new molecule takes the current value, each
  field ages on its own, an item newer than the cutoff holds, the item swap held and settled, a CID losing its item,
  the placeholder (an aged edit to "chemical compound" still keeps the shipped summary through `_carried_summary`; a
  fresh one is held first), a failed read fails the run, the override holds, a pinned build reuses the answers, the
  cache is an entries map, the canon build end to end on a real parquet, the report and committed file, and both reads
  on Wikidata's own response shapes. Mutation-checked: with the hold disabled 10 fail. **933 passed, 1 skipped** (911);
  ruff 131, findings identical to main's.
- **Data** (`3ab6178`): propane's label restored to "propane" in `canon.parquet` (the baseline), then `mfetl
  sync-inputs` (38c753fb02ec9b09) and a pinned `mfetl all`, all three keys blanked, exit 0, 0 PubChem POSTs: exactly
  `canon.parquet` (propane's label), `propane.json` (byte for byte the live web copy: no "priest" in `title_synonym`,
  `display_synonyms` or `wikidata_names`) and the new `wikidata_held.json`; meta.json and every other file unchanged.
  A second pinned build reused the cached answer and was identical. **Held this week: propane's label only.**
  Had the rule run on Monday it would also have held three changes that shipped: sucrose's new alias "sugar" (Q4027534,
  modified 2026-10-20 19:56, the live "Sucrose (Sugar)" title), naringin's aliases lower-cased (Q418469, 2026-10-26
  10:42) and two long ketoconazole aliases (Q407883, 2026-10-20 07:45, not displayed). They are live and now the
  baseline; the rule does not unship them.
- **The dispatch** (run 40432469793, 01:25 to 01:27 UTC, on `3ab6178`), all green: `run` read 1 item as of
  2026-10-20T01:25:52Z, held propane (notice and summary), 0 PubChem POSTs, Supabase load 915 molecules, and committed
  `a60b4b4` "etl: refresh 2026-10-27" changing `data/seed/inputs.json` ONLY (artifact `inputs-b32ee345a19c9b16`, 5,960
  files, now with `ageing.json`): CI rebuilt the parquet, propane and the held file byte for byte as the Mac did.
  `sync-web` "web repo snapshot already identical, no PR needed"; `all-clear` ran, nothing to close; `alarm` skipped.
  A pinned build here now needs `mfetl sync-inputs` again (b32ee345a19c9b16).
- **Closed 2026-10-28:** the vandal label was undone on Wikidata at 00:59 UTC (Q131189's English label is "propane"
  again), so the next run sees no change and holds nothing. The rule buys a week for a person to see the held line and
  revert; it does not decide what is vandalism.
- **Housekeeping, port 4173:** a leftover `node` static server from an earlier TheFiscalFinder session (PID 2556,
  `serve-out.mjs` serving `thefiscalfinder/tff-dist-wt/out`) was listening at the start; stopped, port confirmed free.
  This session's builds started no servers; none left at the end.

## SEO run 1 (2026-10-28): answer the question the searcher typed. DEPLOYED 2026-10-28 (ETL `c3f68e3`, web `fbd7d2f`)
**DEPLOYED 2026-10-28 about 13:33 UTC on Garrett's word** (his brief carried the deploy step). No other branch was
waiting in either repo. ETL `main` a60b4b4 -> `c3f68e3` (`49c5d95` code, `87fa6aa` data, `c3f68e3` notes, on top of the
waiting notes commit `43a8820`; deploys nothing, no workflow ran), pushed 13:32:41; then web `main` c213d56 -> `fbd7d2f`,
GitHub deployment `7386809976` Production success; no news run was in progress. IndexNow run 40697621678: 219 changed,
219 accepted, audit exact. Live checks and Lighthouse: company CLAUDE.md "SEO run 1". **Monday 2026-11-02's weekly run is
the first on this code;** the web typecheck fix it needed went out 2026-10-28 about 15:06 UTC (web `a907bbc`). Built as:
From the Search Console export `../gsc-2026-10-27/` (SUMMARY.md): the 108 /vs pages with data are the engine (3,585 of
10,400 impressions, position 21.5, 11 of 28 clicks), and 23 pages sit on Google's first page with no clicks
(`/best/sweetest` 315 impressions at 10.2, `/vs/lactose-vs-galactose` 245 at 6.7). Molecule pages were out of scope
(their impressions are identifier lookups). Three parts, one deploy; the web half is in the web CLAUDE.md.
- **Part 1, sweetness with a named source.** The Sweetest board said sucralose leads at 600 because only 8 molecules
  carried a value, each a bare "commonly cited" figure in its curated overlay, while lugduname's own line said
  200,000. Now **`sources/seeds/sweetness.yaml` is the one home of every relative sweetness**: 26 molecules, each with
  `value`, `source` (a registry key that may be displayed), `cite` and `says` (the source's own words, read
  2026-10-28; an en dash written as a hyphen). `relationships.attach_sweetness` (after the odor thresholds, before the
  descriptions) sets `relative_sweetness`, the new **`relative_sweetness_source`**, the property row (source = the key)
  and the sweetness hook where assemble used to put it, and fails the build on an unknown slug, a missing or extra
  field, a non-positive value, sucrose at anything but 1, or a source that may not be displayed. The assemble and
  hooks overlay paths are gone, and `tests/test_sweetness.py` fails if any overlay carries `relative_sweetness` again.
  **The convention, stated in the seed:** the eight had no source and no rule; the one that matches a published range
  (stevioside's 200 against the FDA's "200 to 400 times" for steviol glycosides) is its low end, so: a single figure
  beats a range; a US government source (FDA, NLM's HSDB and MeSH) first, then EFSA, then an open-access CC BY
  article; a range gives its LOW end; a percent its fraction. Three of the eight moved: **saccharin 300 -> 400** (the
  FDA's own table: "sweetness intensity at 400 times sucrose"), **stevioside 200 -> 300** (MeSH: "300 times as sweet
  as sugar"), **glucose 0.75 -> 0.74** (HSDB). The board: **lugduname 220,000** (Dragomir et al., Foods 2025, CC BY:
  Table 2 "Lugduname 220,000", text "between 220,000 and 300,000"), sucralose 600, saccharin 400, rebaudioside A 300
  (FDA table), stevioside 300, mogroside V 250 (EFSA Journal 2019, CC BY-ND 4.0), aspartame 200, acesulfame potassium
  200 (both FDA), glycyrrhizin 33 (HSDB), cyclamate 30 (21 CFR 189.135, "30 to 40"), fructose 1.73 and galactose 0.32
  (Weber et al., J. Agric. Food Chem. 2025, CC BY), sucrose 1, xylitol 1.0, glucose 0.74, allulose 0.7 (FDA's allulose
  guidance, reporting public comments), maltitol 0.65, sorbitol 0.6, erythritol 0.6 (HSDB "60-70%"), glycerol 0.6
  (Foods 2026, CC BY, "60-75%"), mannitol 0.5 (HSDB's polyol table, "50 - 70"), lactulose 0.48 (Foods 2025, CC BY),
  isomalt 0.45, trehalose 0.43 (IJERPH 2020, CC BY), maltose 0.3 (Nutrients 2018, CC BY, "30-35%"), lactose 0.17
  (HSDB, "about one-sixth"). **Not sourced, left out:** ribose (searched: PubChem, HSDB, EFSA's 2018 opinion, open
  articles), inositol, deoxyribose, dihydroxyacetone, glucosamine, N-acetylglucosamine; the polysaccharides are not
  sweet. Tagatose is not in the catalog (FDA GRN 78: 75-92 percent). **Nine sources registered** (`registry.py`):
  `fda`, `mesh` (public domain), `efsa` ("acknowledged": CC BY-ND allows verbatim reuse with attribution) and six
  CC BY articles, each with its citation as the attribution line, so `sources.json` gains nine entries.
  `leaderboards.SOURCE_FIELDS` puts `source` on every Sweetest entry; `LEADS` opens the board's description with the
  leader's answer, built from the data: "Lugduname is the sweetest molecule in MoleculeFinder, an estimated 220,000
  times sweeter than sugar. Table sugar is 1, and every value names its source." (152). **Corrected to the sourced
  value:** why-it-matters lines of saccharin (400), stevioside (300), rebaudioside A (300, was 250), glycyrrhizin (33,
  was 50), cyclamate (30, was 40), erythritol (60 percent, was 70), lugduname ("an estimated 220,000", was "roughly
  200,000"); the saccharin and stevioside editorials; five /vs paragraphs (below). A test fails any why-it-matters line
  or editorial that quotes a different multiple from its value. **Found, not fixed:** `sources/curated/fructose.yaml`
  has never applied (CID 2723872; the catalog's fructose is 5984), so its types, foods and editorial are not on the
  site; a comment in it now says so (fixing the CID would add hubs, a separate change).
- **Part 2, the answer line.** `comparisons.yaml` entries are now `{answer, text}` (header documents it). 144 lines,
  each written from its pair's own paragraph (no new facts), checked by `relationships._answer_errors`: under 160
  characters, one sentence ending in a full stop, both page titles named (β written "beta-"), no advice or dosing word
  (the web's ADVICE pattern plus `_ADVICE_PATTERNS`), no dash. First sentences edited on 83 pairs (one deleted) where they would now
  repeat the line (one later sentence, betamethasone/dexamethasone). Sweetness figures in the prose follow Part 1:
  aspartame/saccharin (400), sucralose/stevioside (300), xylitol/erythritol (erythritol 60 percent),
  erythritol/allulose (allulose is now the SWEETER of the two, 70 against 60; the text said less sweet),
  stevioside/rebaudioside A (both 300; "slightly sweeter, near 250" became "as sweet, near 300"). The licence gate's
  mg/kg check reads the answer too.
- **Checks:** `mfetl sync-inputs` (b32ee345a19c9b16), then `mfetl all` with all three keys blanked, exit 0, twice,
  byte-identical; 0 PubChem POSTs; propane's label still held. **The snapshot changes exactly:** 26 molecule files
  (value, source, property, hook; 7 why-it-matters lines and the descriptions built from them; 2 editorials),
  `comparisons.json`, `leaderboards/sweetest.json` and `index.json`, `sources.json`. meta.json and every other file
  unchanged. **957 passed, 1 skipped** (933); ruff 130 (131 on main: the touched test file's import order).
- **Garrett's rulings, 2026-10-28.** (1) **Lugduname stays as built** (its only allowed source is a 2025 open-access
  review whose sentence mirrors Wikipedia and cites an unrelated paper; the original, Nofre, Tinti and Glaser, Chem.
  Senses 1996, is paywalled; no allowed source calls it "the sweetest molecule known", so the board says "in
  MoleculeFinder"). (2) **Credit-required sweetness values stay out of the CC0 dataset** under its existing licence
  rule (`dataset.py`'s `public_domain`/`cc0` classes). There are EIGHT: lugduname, fructose, galactose, trehalose,
  maltose, lactulose, glycerol (`cc_by`) and mogroside V (`efsa`, `acknowledged`). **To do, next ETL run:**
  `molecule_row` (`dataset.py`, `"relative_sweetness": m.get("relative_sweetness")`) copies the value without checking
  `relative_sweetness_source`; make it null when that source's class is outside the dataset's, with a test, before any
  new dataset version (2026.10.1, the published one, predates these values). (3) **To do, next ETL run, not its own
  deploy:** fix fructose's CID in `sources/curated/fructose.yaml` (2723872 -> the catalog's 5984); it will add fructose's
  curated types, foods and editorial, so expect hub and world pages to move in that run's snapshot.

## SEO run 2 (2026-10-28): comparisons where search shows demand, the first product-vs-product pages, three fixes. DEPLOYED 2026-10-28 (ETL `0d9d4ce`, web `a8fa6f3`)
**DEPLOYED 2026-10-28 about 18:00 UTC on Garrett's word** (his brief carried the deploy step). No other branch was
waiting in either repo. ETL `main` c3f68e3 -> `0d9d4ce` (`c56e3d5` code, `0d9d4ce` data, on top of the waiting notes
commits `c7b0cf1` and `346b45d`; deploys nothing, no workflow ran), pushed 17:59:34 UTC; then web `main` a907bbc ->
`a8fa6f3` (`4587f13` sync, `a8fa6f3` code, with the waiting notes commit `43ca941`), pushed 17:59:36, clear of the news
cron (the day's runs had fired 30 to 90 minutes late; the 18:50 slot had not started). GitHub deployment
`7393336754` Production success (18:00:50 UTC); IndexNow run 40741116281: 1,697 -> 1,710, 13 new, 206 changed, 0
removed, 219 submitted and 219 accepted, audit exact, `indexnow-last` -> `a8fa6f3`. Live checks (33 of 33) and live
Lighthouse: company CLAUDE.md "SEO run 2". Branch `seo-compare-2026-10`. **Monday 2026-11-02's weekly
run is the first on this code:** it compiles the 10 product pairs and the strengths from the cached labels (no new
fetch), and a label whose product drops out of the gate drops its pair with a logged reason, never a failure.
**Part 1, the molecule comparisons (`sources/seeds/comparisons.yaml`, `transform/relationships.py`).** Every
comparison-shaped query in the Search Console export (`../gsc-2026-10-27/Queries.csv`, 288 of the 1,000 rows) was
split and each side resolved to a catalog molecule by title, slug, Wikidata name, synonym, curated brand or a hand
alias; the full list is at the end of this section. 70 queries' pairs already had a page (the brief's three
"starting" pairs among them: hydroxyzine/diphenhydramine, nicotinamide/niacin and ethanol/isopropyl-alcohol were
all live). **Three new pairs**, the only ones with no page whose two sides are both catalog molecules:
`temazepam/zopiclone` (4 impressions at 60.2), `gamma-aminobutyric-acid/gabapentin` (2 at 70.0),
`calcium-carbonate/sodium-bicarbonate` (2 at 70.5, "calcium carbonate vs baking soda"), each written from the records
(the two LD50s quoted, 6450 and 4220 mg/kg, are HSDB rows, so the licence gate's mg/kg check passes). **The
searcher's words on existing pages:** nine answer lines rewritten so the line, the description and the FAQ answer
carry the words people type (corn starch; "a starch chain's", "a cellulose chain's"; "or isopropanol"; rubbing alcohol
on the two isopropyl alcohol pages; "or agar agar"; C4H10 and C3H8 on butane/propane; Oxycontin; niacin and
niacinamide). **The title parenthetical, a new optional `names` map per pair** ({slug: name}): the title carries the
name in a parenthetical under the molecule page's own rule, enforced by `relationships._names_errors`: the name must
be one the record carries (a curated brand, a Wikidata name, a synonym line entry, the ETL's title synonym, or the
slug's own words), must not be the title itself, must appear in the answer line (the page's own words), no dash; it
is exported in comparisons.json as `names` and the web's `pairTitle` drops it when the phrase would pass 65. Set on
four pairs: `hydroxyzine/diphenhydramine` {diphenhydramine: Benadryl} ("hydroxyzine vs benadryl", 27 impressions at
9.7, the biggest Cohort B query), `tramadol/oxycodone` {oxycodone: Oxycontin}, `citric-acid/ascorbic-acid`
{ascorbic-acid: Ascorbic acid} (the page title is Vitamin C), `nicotinamide/niacin` {nicotinamide: Niacinamide,
niacin: Niacin} (the title had neither common name; "nicotinamide vs niacinamide", 9 impressions, is the same
molecule, and the line now says so). Not set where the question form would have been lost for a name already in the
title (rubbing alcohol on the hydrogen peroxide page), and impossible under the rule for "corn starch" and "agar agar"
(names the starch and agar records do not carry): those two are in the answer lines only. `build_comparisons` and
`test_comparisons.py`'s shipped-file tests now compile against the full molecule files, not index.json (a brand is
only in the full record).
**Part 2, product comparisons (`sources/seeds/product_pairs.yaml`, `products.load_pairs`, `products.compile_pairs`,
`dailymed.strengths`).** A pair names two seeded DailyMed labels by slug with a one-sentence `answer` written from
label facts (`_pair_answer_errors`: under 160, one sentence, both product names as products.yaml spells them, no dash,
the /vs advice patterns, which also refuse a bare "200 mg" in a line, so strengths live on the page's rows, not in the
lines). `compile_pairs` runs after `compile_products`: a pair naming an unseeded product, a non-label, a URL that is a
product's own slug, or a bad line stops the build; a pair whose product passed the seed but not the gate this run is
SKIPPED with its reason (in `products_gate.json` under `product_pairs`, and a warning), exactly as a withdrawn label
drops its own page. Exported as `data/snapshots/product_pairs.json` (`{"pairs": [{slug, a, b, answer, confidence,
source}]}`, `snapshot_export.export(product_pairs=...)`, removed when None); the web computes the shared and unshared
lists from the two product records. **The strength:** `dailymed.strength_text` reads the first quantity on an
active-ingredient line or table-row cell ("200 mg"; a parenthetical kept only when it carries a quantity itself,
"220 mg (naproxen 200 mg)", "0.24% (0.15% w/v fluoride ion)", never "(NSAID)"), `strengths` pairs it to the active
by the same name keys `purposes` uses, `strength_per` reads "(in each tablet)" from the section header; both land on
the active's entry as `strength` and `strength_per`. Read from the cached labels (`active_lines`, `purpose_rows`), so
the pinned build needed no fetch and the cache prefix is unchanged. 207 of 392 actives carry a strength, 56 of them
with what for. **The ten pairs** (the brief's list; "Tylenol" is Tylenol Extra Strength, the catalog has no plain
Tylenol; "Benadryl" Benadryl Allergy; "Prilosec" Prilosec OTC; "Nexium" Nexium 24HR; "Pepcid" Pepcid Complete;
"Rolaids" Rolaids Advanced Soft Chews; the two toothpastes sharing sodium fluoride are Sensodyne and Colgate Cavity
Protection): advil/tylenol-extra-strength, advil/motrin-ib, advil/aleve, tylenol-extra-strength/aleve,
zyrtec/claritin, benadryl-allergy/zyrtec, prilosec-otc/nexium-24hr, pepcid-complete/prilosec-otc,
tums/rolaids-advanced-soft-chews, sensodyne/colgate-cavity-protection. **Skipped: Mucinex vs Sudafed**, because the
catalog's two Sudafed labels are combination products (PE Head Congestion + Pain with ibuprofen and phenylephrine;
Sinus Congestion + Cold Severe with pseudoephedrine and acetaminophen), not the plain decongestant a searcher means;
one plain Sudafed set id in products.yaml would make the pair possible. No other pair: Queries.csv holds no
product-vs-product query at all.
**Part 3, the three fixes.** (a) `sources/curated/fructose.yaml` carried CID 2723872 against the catalog's 5984 since
it was written, so its `sugar` type, its foods and its editorial never applied; re-keyed, and the new
`tests/test_curated_overlays.py` holds EVERY overlay's CID and slug to the snapshot, which found three more of the
same bug: `glutamic-acid.yaml` (33032 -> 611), `guanine.yaml` (135398634 -> 764) and `alpha-tocopherol.yaml` (14985,
a molecule the catalog does not hold; re-keyed and renamed to `tocopherol.yaml`, CID 14986, the catalog's vitamin E).
Fructose was already in the fruit and honey hubs through food_hubs.yaml, and `sugar` is already its family, so the
visible gain is its editorial; the other three gain their family (amino, nucleobase, vitamin), which moves their roam
nodes and the `neighbor_family` on 24 neighbours' edges. Nothing else was keyed on 2723872 (grep of seeds, tests and
data). (b) **The dataset gate** (`dataset.py`): `DATASET_CLASSES` = public_domain, cc0, own, computed; `SOURCED_FIELDS`
maps a column to the record field naming its source (`relative_sweetness` -> `relative_sweetness_source`);
`withheld_fields(m)` lists what a record's row leaves blank (no source or an unknown one fails closed); the row, the
manifest's `withheld.sweetness` count and a README bullet follow it. On the committed snapshot exactly the eight
Garrett named are withheld (lugduname, fructose, galactose, trehalose, maltose, lactulose, glycerol: CC BY; mogroside
V: EFSA) and 18 kept, pinned by `test_dataset.py`. No new dataset version was built (2026.10.1 stays published; the
next `mfetl dataset` applies the gate). (c) The phone rows are web only.
**Checks:** 998 tests (957; 41 new across `test_product_pairs.py`, `test_curated_overlays.py`, `test_comparisons.py`,
`test_dataset.py`), ruff 130 (= main). `mfetl sync-inputs` (b32ee345a19c9b16) then `mfetl all` with all three keys
blanked: exit 0 in 6 s, 0 PubChem POSTs, propane's label still held, 147 comparisons compiled, 10 of 10 pairs built;
run twice, the snapshot diff byte-identical. **The snapshot changes exactly:** `comparisons.json` (144 -> 147, `names`
on 4, 9 answer lines), `product_pairs.json` (new, 10), `products.json` (146 entries, by `strength` and `strength_per`
on their active entries alone), 28 molecule files (fructose: `content_blocks` and the `curated` source; glutamic acid,
guanine, tocopherol: `family` and the source; 24 neighbours: one edge's `neighbor_family` each), `roam.json` (those
three nodes and two edges), `products_gate.json` (the pairs report). meta.json unchanged (pinned); index, boards,
worlds, featured and sources untouched.
**Measurement note (first check 2026-11-24, with SEO run 1).** The 13 new pages (10 product comparisons, 3 /vs) are
their own cohort with no baseline: on 2026-11-24 pull 2026-10-28 to 2026-11-23 per page (clicks, impressions,
position) and read them beside SEO run 1's /vs cohort and the /m seasonal control. The 13 existing /vs pages whose
title or line changed today (the four with `names`, the nine rewritten lines, less the overlap: acetone/isopropyl
alcohol, agar/gelatin, butane/propane, citric acid/ascorbic acid, ethanol/isopropyl alcohol, hydrogen
peroxide/isopropyl alcohol, hydroxyzine/diphenhydramine, maltodextrin/starch, nicotinamide/niacin, starch/cellulose,
tramadol/oxycodone, plus glucose/fructose and sucrose/fructose, which moved only because fructose's record did) sit
inside SEO run 1's cohort already; note them when reading it.

### The queries considered (SEO run 2; impressions in brackets, position after; the aggregate is per pair)
Comparison-shaped queries in Queries.csv ("A vs B", "A or B", "difference between A and B", "is A the same as B",
"A and B difference"), each side resolved to a catalog molecule by title, slug, Wikidata name, synonym, curated brand
or a hand alias (Benadryl, isopropyl/IPA/isopropanol/rubbing alcohol, nicotinic acid, niacin, corn starch, agar agar,
baking soda, caustic soda, Oxycontin, estrogen, dex, acetate).
- **Existing page, nothing to change (the searcher's words already in the title or line):** acetone/ethyl acetate (72
  at 9.8; "acetate" alone is ethyl acetate), lactose/galactose (32 at 6.4), ethanol/methanol (27), sucralose/aspartame
  (26), sumatriptan/naratriptan (23), famotidine/omeprazole (23), sodium hydroxide/sodium bicarbonate (21 at 8.3, the
  only /vs query with a click; "caustic soda" already in the line), amitriptyline/nortriptyline (16), gelatin/pectin
  (13), urea/uric acid (13), menthol/camphor (12), glucose/glycogen (11), diazepam/lorazepam (11), nicotine/caffeine
  (10, 1 click), benzene/toluene (10), creatine/creatinine (9), glucose/fructose (9), serotonin/dopamine (8),
  sertraline/fluoxetine (8), acetaminophen/aspirin (8), formaldehyde/acetaldehyde (7), limonene/linalool (6),
  xylitol/erythritol (6), codeine/tramadol (6), caffeine/theobromine (5), taurine/caffeine (5), sucrose/fructose (5),
  gabapentin/pregabalin (5), naloxone/naltrexone (5), prednisone/dexamethasone (5; "dex"), hydrogen peroxide/sodium
  hypochlorite (4), collagen/keratin (4), hydrochlorothiazide/furosemide (4), bupropion/sertraline (4),
  levocetirizine/cetirizine (3), oleic/linoleic acid (3), quetiapine/olanzapine (3), zolpidem/temazepam (3),
  methylphenidate/amphetamine (3), lisinopril/losartan (3), melatonin/serotonin (3), losartan/valsartan (3),
  cortisol/epinephrine (2; the title is Adrenaline), adenosine/caffeine (2), atorvastatin/rosuvastatin (2),
  lisdexamfetamine/dextroamphetamine (2), palmitic/stearic acid (2), ethylene glycol/propylene glycol (2),
  leptin/ghrelin (2), clonazepam/alprazolam (1), glycerol/propylene glycol (1), diphenhydramine/cetirizine (1),
  doxycycline/azithromycin (1), estradiol/testosterone (1; "estrogen").
- **Existing page, the searcher's words added to the answer line:** butane/propane (62 at 35.1: "propane vs butane
  chemical formula" 13, "formula" 10, "chemical structure" 6), ethanol/isopropyl alcohol (45 at 32.4: "isopropyl" 7,
  "ipa" 2, "isopropanol" 2), starch/cellulose (38 at 10.1: "chain of starch vs chain of cellulose" 17), maltodextrin/
  starch (37 at 51.1: "maltodextrin vs corn starch" 19 + 14), agar/gelatin (34 at 41.8: "agar agar" in eight queries,
  12), hydrogen peroxide/isopropyl alcohol (17 at 16.4: "rubbing alcohol" 2), acetone/isopropyl alcohol (12 at 27.7:
  "rubbing alcohol" 1, "ipa" 1, "isopropyl" 1).
- **Existing page, the brand or common name in the title parenthetical (`names`):** hydroxyzine/diphenhydramine (42
  at 12.4: "benadryl" in six queries, 38), tramadol/oxycodone (40 at 28.8: "oxycontin" 3, "oxy" 2), citric
  acid/ascorbic acid (22 at 26.7: "ascorbic acid" in six queries, 11), nicotinamide/niacin (12 at 78.9: "nicotinic
  acid vs niacinamide" 9, "nicotinamide vs niacin" 3; plus "nicotinamide vs niacinamide" 9, the same molecule).
- **New pages:** temazepam/zopiclone (4 at 60.2), GABA/gabapentin (2 at 70.0), calcium carbonate/sodium bicarbonate
  (2 at 70.5).
- **Not made, with the reason:** "nicotinamide vs niacinamide" (9) and "isopropanol vs isopropyl" (3) compare a
  molecule with itself; "butene vs butane" (1), "8-chlorotheophylline vs caffeine" (1): not catalog molecules;
  "acetaldehyde vs aldehyde", "phenyl vs toluene": a class, not a molecule; "acetone vs alcohol" (3 queries, 3):
  "alcohol" is ambiguous, and the acetone/isopropyl alcohol page now says rubbing alcohol; "glycerol vs glycogen" (1):
  no comparison a reader would want; "sucrose vs glucose vs fructose" (1): three-way, two of its pairs exist (a
  sucrose/glucose page is possible, not asked for); "na2co3 vs nahco3", "sodium carbonate vs bicarbonate": the sodium
  bicarbonate/sodium carbonate page; the 26 Tylenol and Advil "chemical formula / structure / name" queries (position
  60 to 85) are molecule-page lookups, out of scope. Product vs product: no such query exists in the export.
- **Garrett's rulings, 2026-10-28 (after the deploy):** (1) no Tylenol Regular Strength pair: Extra Strength is what
  people search, and a second Tylenol page against the same Advil would be a near duplicate. (2) **Plain Sudafed added
  to the seed so Mucinex vs Sudafed can build, with the next ETL run rather than its own deploy.** Done on `main` as
  `a565528` seed + `d101edc` data, pushed the next day (below). `products.yaml` gains `sudafed-sinus-congestion` ("Sudafed Sinus
  Congestion", Kenvue's own label, pseudoephedrine hydrochloride alone, set id `c05d7e27-6821-468f-b27d-9c0b02a07b0f`;
  not the 12 Hour label or a repackager's); it passes the gate with seven catalog molecules (pseudoephedrine 30 mg,
  silicon dioxide, Allura Red AC, aluminium oxide, sunset yellow FCF, magnesium stearate, cellulose; nine label names
  unmatched). `product_pairs.yaml` gains mucinex/sudafed-sinus-congestion, answer line 144 characters: "Mucinex's active
  ingredient is guaifenesin and Sudafed Sinus Congestion's is pseudoephedrine; both labels list cellulose and magnesium
  stearate." Pinned build (keys blanked) three times, byte-identical: 425 products (424), 11 of 11 comparisons, seven
  molecule files change by `products` alone, the gate report and the queue move by the one label; one DailyMed fetch,
  0 PubChem POSTs; 998 tests, ruff 130. Checked in the web repo against this snapshot (synced, built, then restored to
  its committed copy, nothing committed there): verify-snapshot OK, 259 tests passed with the build, 1,712 pages and
  sitemap URLs (1,710); `/whats-in/mucinex-vs-sudafed-sinus-congestion` titled "What's in Mucinex vs Sudafed Sinus
  Congestion? · MoleculeFinder" (the "Ingredients compared" form would pass 65), the line as description, three FAQs,
  the labels-not-effects line, both product links, no advice word; "Compare with" on both product pages; in the
  `/whats-in` group and the sitemap. **PUSHED 2026-10-29 16:24:06 UTC on Garrett's word:** ETL `main` 0d9d4ce ->
  `30f7a3f` (five commits: the seed, its data, three notes commits), clear of the news cron (that day's 12:50 slot had
  run at 13:46; the 18:50 slot had not started) and before Monday 2026-11-02's 06:00 UTC weekly run. **No workflow
  ran on the push** (checked at 16:24:43: only the scheduled news and watchdog runs are listed; `migrations.yml`, the
  one push-triggered workflow, is path-filtered to `supabase/migrations/**`). Web `main` a8fa6f3 -> `114a01f` pushed
  16:24:10 (its two notes commits, a no-change rebuild): GitHub deployment `7417987701` Production success 16:25:15,
  IndexNow run 40911395506: 1,710 -> 1,710, 0 new, 0 changed, 0 removed, audit exact, `indexnow-last` stays `a8fa6f3`;
  live sitemap 1,710, `/whats-in/advil-vs-tylenol-extra-strength` and `/vs/hydroxyzine-vs-diphenhydramine` 200, the
  two Sudafed pages 404 until Monday. **Next: Monday 2026-11-02's weekly run** is the first on this seed: it fetches
  the label itself (DailyMed, version 7), builds the pair and opens the web data PR (2 new URLs, sitemap 1,710 ->
  1,712), which `ci / verify` has to pass (verify-snapshot and vitest both passed on this snapshot here). (3) Strengths stay on the product pages: label
  data from the source, and the two page kinds must agree. (4) No "corn starch" or "agar agar" in titles: the answer
  lines carry them; a name seed for titles would be name-matching by the back door. (5) The nicotinamide/niacin title
  stands. (6) The three extra overlay fixes need nothing more. (7) The measurement plan is agreed.

## The forms ruling (2026-10-25). DEPLOYED 2026-10-25 (ETL `fcb4aa9`, web `96b2786`), built as `94a4122` code, `81bbb59` data
**DEPLOYED about 01:03 UTC on Garrett's word**; IndexNow 11 new, 203 changed, 214 accepted, audit exact; live 19 of 19
checks (company CLAUDE.md). Monday 2026-10-26's weekly run is the first on this code.
Garrett, 2026-10-25: "yes on linking cellulose, starch, and lecithin and other chemically identical materials". This
answers the open question at the end of trust run 3. Thirteen codes join `unii_aliases.yaml` `aliases`, under a comment
quoting the ruling: microcrystalline cellulose (OP1R32D61U, and the 101 and 102 grades) and powdered cellulose ->
cellulose; corn, potato, rice starch -> starch; soybean lecithin -> lecithin; sorbitol solution (the FDA's specified
substance) -> sorbitol; dibasic calcium phosphate dihydrate, disodium phosphate dihydrate and heptahydrate, sodium
carbonate monohydrate -> their salts. **How they were found:** every `not_in_catalog` code whose FDA display name (or
label name) is a catalog molecule's title or Wikidata name plus only form, grade, source, purity or hydration words; then
a looser pass listing every label name containing a molecule's name, read by hand. **Left out on purpose** (chemically
altered, a different chemical): croscarmellose sodium, hydroxypropyl cellulose (all grades), low-substituted HPC,
cellulose acetate, sodium starch glycolate, aluminum starch octenylsuccinate, alpha-tocopherol acetate, sucrose stearate,
titanium dioxide (not titanium), "sodium phosphate" unspecified (mono, di or tri). `tests/test_unii_index.py` pins both
sides. Pinned build: 255 rows gained on 182 pages, 0 lost; 424 product pages (413; 11 new); 18 molecule files by
`products` alone; `unii_index.json` 1,131 codes. 756 tests, ruff 131. **A new form found later is one more line here,
under the same rule; a chemically altered material never is.** Deploy: ETL `main` first, then web `main`, before Monday.

## Trust run 3 (2026-10-24): the label join reads the FDA's own UNII table. DEPLOYED 2026-10-24 (ETL `b7b034d`, web `9f8bc4a`)
**DEPLOYED 2026-10-24 about 23:30 UTC on Garrett's word**, with trust runs 1 and 2 and web `indexnow-dataset-2026-10`.
ETL `main` f4fac9f -> `b7b034d` (with `5e5c379`; deploys nothing, no workflow ran); web `main` 45808d9 -> `9f8bc4a`,
GitHub deployment `7305985915` Production success; IndexNow run 40143070998: 1,678 -> 1,686, 8 new, 417 changed, 425
accepted, audit exact. Live: 34 of 34 checks (the company CLAUDE.md lists them). **Monday 2026-10-26 is the first
weekly run on this code**: it downloads the FDA table (`data/raw_cache/fda/`), re-reads the 897 synonym lists as
`unii2` (6 POSTs) and asks about 790 parents by CID (`pubchem/parent-<cid>.json`, about 3 minutes); after that it is
warm. If its data PR goes red on `tests/test_unii_index.py` or the web sweep, a refreshed label is showing a molecule
as "not yet": add the code to `unii_aliases.yaml` (a form) or `substances` (the molecule's own code), never a name rule.
Closes the gap trust run 2 found: 23 label ingredients shown as "not yet MoleculeFinder molecules" that ARE
MoleculeFinder molecules (153 entries on 118 pages; Mounjaro's live "tirzepatide is not yet in MoleculeFinder"
beside `/m/tirzepatide`). Garrett's ruling: fix the matching, never soften the line; a label ingredient is matched by
CODE only. Commits `e9e7ba3` (code), `fcb572e` (data), plus this notes commit, on top of trust runs 1 and 2.
Never pushed.
- **Why they missed (diagnosis, all 23).** (a) PubChem lists the molecule's UNII bare or under another CID, 5:
  acesulfame potassium and potassium (bare), sodium metabisulfite and sodium bisulfite (PubChem lists no synonyms;
  the FDA links the code to another CID with the same InChIKey), tirzepatide (bare; the FDA registers the protein
  with no PubChem CID). (b) A hydrate or unspecified form PubChem has no parent for, 5: magnesium carbonate
  (0E53J927NA is the hydrate, CID 71376; the record is magnesite), calcium chloride (the dihydrate), sodium acetate
  (the trihydrate), zinc sulfate and lactic acid ("UNSPECIFIED FORM", no PubChem CID at all); PubChem's parent
  lookup answers "no CIDs for the given type" for an inorganic hydrate. (c) Neither PubChem nor the FDA links the
  code to a compound, 13: the six hand-modelled polymers and mixtures (xanthan gum, gelatin, carrageenan, agar, guar
  gum, pectin: no PubChem compound), five the FDA registers as a polymer or mixture without a PubChem CID whose
  PubChem page lists no UNII (polysorbate 80, shellac, maltodextrin, hyaluronic acid, butylated hydroxyanisole),
  pembrolizumab (CID 254741536 lists no synonyms) and minoxidil (the FDA draws the other tautomer, InChIKey
  ZFMITUMMTDLWHR vs PubChem's ZIMGGGWCDYVHOY, no CID; PubChem's 261 synonyms hold no UNII). The same reading also
  explained 102 label codes whose parent lookup (`compound/name/UNII-<code>`) had come back empty: PubChem had no
  such synonym, not no parent. The table, one row per name (label code; the record; cause; how it is reached now):

  | Label name (code) | Record | Cause | Why the code match missed it | Reached now by |
  |---|---|---|---|---|
  | acesulfame potassium (23OV73Q5G9) | acesulfame-potassium, CID 11074431 | a | PubChem lists the code bare; the parent lookup reached the acid, CID 36573 | FDA table, CID |
  | potassium (RWP5GA015D) | potassium, CID 5462222 | a | PubChem lists the code bare | FDA table, CID |
  | sodium metabisulfite (4VON5FNS3C) | sodium-metabisulfite, CID 51000477 | a | PubChem lists no synonyms; the FDA links the code to CID 656671, same InChIKey | FDA table, InChIKey |
  | sodium bisulfite (TZX5469Z6I) | sodium-bisulfite, CID 656672 | a | PubChem lists no synonyms; the FDA links the code to CID 18000336, same InChIKey | FDA table, InChIKey |
  | tirzepatide (OYN3CCI6QE) | tirzepatide, CID 156588324 | a | PubChem lists the code bare; the FDA registers the protein with no CID | PubChem's bare code, listed by the FDA table |
  | magnesium carbonate (0E53J927NA) | magnesium-carbonate, CID 11029 | b | the code is the hydrate (CID 71376); no PubChem parent; the record is magnesite | alias |
  | calcium chloride (M4I0D6VV5M) | calcium-chloride, CID 24854 | b | the dihydrate (CID 24844); no PubChem parent; the record is the anhydrous salt | alias |
  | sodium acetate (4550K0SC9B) | sodium-acetate, CID 517045 | b | the trihydrate (CID 23665404); no PubChem parent; the record is the anhydrous salt | alias |
  | zinc sulfate (89DS0H96TB) | zinc-sulfate, CID 24424 | b | "UNSPECIFIED FORM", no PubChem CID at all | alias |
  | lactic acid (33X04XA5AT) | lactic-acid, CID 612 | b | "UNSPECIFIED FORM", no PubChem CID; the record is DL-lactic acid | alias |
  | polysorbate 80 (6OZP39ZG8H) | polysorbate-80, CID 5281955 | c | the FDA registers a polymer with no PubChem link; PubChem's CID lists no UNII | substance |
  | shellac (46N107B71O) | shellac, CID 6850749 | c | structurally diverse, no PubChem link; PubChem's CID lists no UNII | substance |
  | maltodextrin (7CVR7L4A2D) | maltodextrin, CID 62698 | c | polymer, no PubChem link; PubChem's CID lists no UNII | substance |
  | hyaluronic acid (S270N0TRQY) | hyaluronic-acid, CID 24759 | c | polymer, no PubChem link; PubChem's CID lists no UNII | substance |
  | butylated hydroxyanisole (REK4960K2U) | butylated-hydroxyanisole, CID 24667 | c | the FDA registers the two-isomer mixture with no PubChem link; PubChem's CID lists no UNII | substance |
  | pembrolizumab (DPT0O3T46P) | pembrolizumab, CID 254741536 | c | protein, no PubChem link; PubChem lists no synonyms at all | substance |
  | minoxidil (5965120SH1) | minoxidil, CID 4201 | c | the FDA draws the other tautomer (InChIKey ZFMITUMMTDLWHR), no CID; PubChem's 261 synonyms hold no UNII | substance |
  | xanthan gum (TTV12P4NEE) | xanthan-gum, hand-modelled | c | no PubChem compound; the FDA registers it with no PubChem link | substance |
  | gelatin (2G86QN327L) | gelatin, hand-modelled | c | as xanthan gum ("GELATIN, UNSPECIFIED") | substance |
  | carrageenan (5C69YCD2YJ) | carrageenan, hand-modelled | c | as xanthan gum | substance |
  | agar (89T13OHQ2B) | agar, hand-modelled | c | as xanthan gum ("AGAR, UNSPECIFIED") | substance |
  | guar gum (E89I1637KE) | guar-gum, hand-modelled | c | no PubChem compound on the record (the FDA links CID 44134661, which the record does not carry) | substance |
  | pectin (89NA02M4RX) | pectin, hand-modelled | c | as xanthan gum | substance |
- **`sources/fda_unii.py`, the FDA's UNII table** (`precision.fda.gov/uniisearch/archive/latest/UNII_Data.zip`,
  14.5 MB, redirects to the newest edition; checked 2026-10-24: `UNII_Records_4Aug2026.txt`, tab-separated,
  171,912 rows, no UNII twice, 126,672 with a PubChem CID, 129,398 with an InChIKey; the enclosed README documents
  the columns). Parsed BY COLUMN NAME (UNII, DISPLAY_NAME, PUBCHEM, INCHIKEY, SUBSTANCE_TYPE; a renamed column or
  a missing records file fails the run) into `data/raw_cache/fda/unii-records-v2.json` (13.7 MB, a dated envelope
  like the labels; the prefix is bumped when the kept columns change), so it travels with the snapshot through the
  inputs artifact; re-read weekly (`FDA_UNII_CACHE_TTL_DAYS`, 6). Registered `fda_unii`, `public_domain` (FDA website
  policies: "in the public domain and may be republished, reprinted and otherwise used freely"); `sources.json`
  carries it. A pipeline `compile_products` with a label seeded and no table in the cache REFUSES.
- **The molecule side of the join (`products.unii_index`, `_record_codes`)** is now a UNION of the FDA's table and
  PubChem's lists, each with codes the other lacks: a code names a record when the FDA's PubChem CID for it is the
  record's (`cid`, 788 codes), when the FDA's InChIKey is the record's exactly (`inchikey`, 22; the FDA links some
  substances to another CID of the same structure), when PubChem's synonym list for the CID carries it (`pubchem`,
  160: a `UNII-` entry, or a BARE code the table lists, never a bare code it does not, which is a screening-library
  id of the same shape), or when the hand list's new `substances` section says so (`substance`, 16; see below). A
  code two records claim goes to the one holding it by the FDA's own link or the hand list when exactly one does,
  else to neither. `pubchem.uniis` now keeps bare codes (cache prefix `unii` -> `unii2`, re-read once, 6 POSTs).
  864 of 915 molecules hold a code (was 789 with any PubChem `UNII-` entry). `data/seed/unii_index.json`
  (committed, one line per code: slug, how, the FDA's display name) is the index, 1,118 codes.
- **A code the FDA registers as a source-defined substance (ISO 11238 `structurallyDiverse`: cochineal, corn syrup)
  joins no record by any automatic route**, only by the hand list. Found while measuring: the FDA links COCHINEAL
  to carminic acid's CID (it would have put carmine on Hysingla's page, and Garrett ruled in run 6 that cochineal
  is not a name for carmine) and CORN SYRUP to a glucose whose parent is glucose (6 pages would have listed
  glucose). Every other non-chemical link checked is right and kept: semaglutide on Ozempic and Wegovy (protein),
  carboxymethylcellulose (polymer), permethrin and doxepin (isomer mixtures), the 19 "MENTHOL, UNSPECIFIED FORM"
  rows (mixture) that run C1 designed the skeleton rule for.
- **The by-rule route (`parent_index`)** asks PubChem for a label code's parent BY THE FDA'S CID
  (`pubchem.cid_parents`, cached `pubchem/parent-<cid>.json`) when the table has one, else by the `UNII-` synonym
  as before; the FDA's InChIKey skeleton counts beside the parents' (L-lactic acid reaches DL-lactic acid with no
  parent at all); a hand alias is FINAL (it was a gap-filler): without that, potassium citrate monohydrate on
  Halls would list citric acid. An alias on an ACTIVE's own code applies after its moiety reached nothing; the two
  rules never do (zinc acetate stays zinc acetate, not acetic acid).
- **The hand list (`sources/seeds/unii_aliases.yaml`)** has two sections now. `substances` (the molecule's OWN
  code; the FDA display name IS the molecule): the 13 of cause (c) above plus casein, fibrin and hemoglobin (hand-
  modelled, exact FDA names) and ivermectin (the FDA registers the B1a/B1b mixture with no PubChem link; the code
  came up on Stromectol, a page that now passes the gate). `aliases` gains eight forms: calcium chloride dihydrate,
  magnesium carbonate hydrate, sodium acetate trihydrate, potassium citrate monohydrate, sodium borate (the
  decahydrate, for borax), carboxymethylcellulose sodium ("cellulose gum", the salt of the polymer), and zinc
  sulfate and lactic acid unspecified forms; the last two of those surfaced through the web's name sweep, which is
  what it is for. Every code is checked at build time (a slug must be a molecule; a code must be in the table) and
  `tests/test_unii_index.py` checks each substance's FDA display name against its molecule's title.
- **A label that gives no UNII for an ingredient is not matched at all** (gate reason "the label gives no UNII code
  for N ingredient(s) (...)"). Keflex's label names Cellulose, D&C Yellow No. 10, FD&C Blue No. 1, FD&C Yellow No. 6
  and silicone with no codes, three of them molecules here under other titles; nothing can match a code-less row,
  and the page would have called them not MoleculeFinder molecules on no evidence. Keflex is the only such label.
- **Every matched row and every `not_in_catalog` entry carries `unii`**, the code it was decided on (a row: the
  ingredient's own or its moiety's; an entry: the label's code, None when the label gives none). Display only.
- **Pinned rebuild** (`sync-inputs` 17122735c9f95167, all three keys blanked, exit 0; the artifact predates run C1,
  so the 790 parent lookups were fetched once, plus the table and the 6 `unii2` POSTs): **all 153 entries moved
  into the linked lists; 268 label rows gained on 164 pages (231 direct, 4 parent, 30 alias, 3 moiety), 0 lost**;
  one label name moved molecule (Halls' potassium citrate: citric acid -> potassium citrate, the alias); 18 rows
  keep their molecule and are now direct. **413 product pages (405): flagyl, flonase-allergy-relief, foundayo,
  pamelor, strattera, stromectol, supergoop-unseen-sunscreen-spf-50 and zomig pass the gate** (62 fail, was 70;
  keflex held as above); none gone. Molecules with "Found in these products" 424 -> 446 (22 gain it: tirzepatide,
  pembrolizumab, polysorbate-80, xanthan gum, borax... and metronidazole, fluticasone propionate, nortriptyline,
  orforglipron, ivermectin through the new pages). **47 molecule files change, by `products` alone**; the other
  changes are products.json, products_gate.json (new `matched_by_code` and `unii_index` counts), the queue,
  sources.json and the new unii_index.json; meta.json unchanged (2026-10-21). Mounjaro: 7 molecules, tirzepatide
  its active, no "not yet" sentence, two names left (sodium phosphate dibasic heptahydrate, hydrochloric acid).
  Advil 12 molecules and 14 names (shellac and gelatin moved); CeraVe 13 and 35 (titanium dioxide active first);
  Sun Bum 8 and 55. The two directions are one fact (2,635 pairs each way). Gate totals: 1,861 rows by the
  ingredient's code, 155 by its moiety, 127 parent, 32 skeleton, 116 alias.
- **Tests: 755 (735)**: `test_fda_unii.py` (7: the parser by column name, the refusals, the Table, the dated cache,
  the registry, PubChem's bare codes), `test_unii_matching.py` (10: the union and the authority rule, bare codes,
  substances, the source-defined guard, the FDA skeleton, alias wins, an alias on an active's own code, parents by
  the FDA's CID, rows carry codes, the code-less gate, the refusal without a table, the index file) and
  `test_unii_index.py` (5, over the committed snapshot and index: no name shown as not in the catalog carries a
  code that reaches a molecule, with ONE exemption by design, an active whose own code resolves only by rule;
  every matched row's code reaches its molecule; no such name is a molecule's title; the hand list is in the
  index with its names). `test_products.py` fixtures now hold codes as PubChem writes them (`UNII-...`). Ruff 131
  = main's 130 + one C408 for the registry entry, in that file's established `dict(...)` style.
- **The weekly run from the first Monday after deploy:** downloads the FDA table (14.5 MB) each week, re-reads
  the 897 synonym lists once (6 POSTs) and asks about 790 parents by CID once (3 minutes), then is warm. The
  artifact grows by about 7 MB (the table compresses to 6 MB).
- **Open, for Garrett (one question):** the hand-modelled polymers' FORMS are the biggest names still shown as
  "not yet MoleculeFinder molecules": MICROCRYSTALLINE CELLULOSE (122 labels) and POWDERED CELLULOSE (7) beside
  `/m/cellulose`, STARCH, CORN (80) and STARCH, POTATO beside `/m/starch`, SOYBEAN LECITHIN (9) beside `/m/lecithin`.
  Each is the same substance in a named physical form or from a named source; each is one `aliases` line if he
  rules they are forms of the molecule. Not done here: it changes about 200 pages and is his call.
- **Deploy: ETL `main` FIRST, then web `main`, trust runs 1 to 3 together, before Monday 2026-10-26's weekly run.**
  Nothing deploys from this repo.

## The source-licence rule and the registry (2026-10-23). DEPLOYED 2026-10-24 (ETL `41a688d`, web `f164fba`)
**DEPLOYED 2026-10-24 about 01:24 UTC on Garrett's word** (2026-10-23 his time), as built (NITE and CAS out). ETL `main` 0b9d3c9 -> `41a688d` (with `cbfe63f`; no workflow ran); web `main` 7585f9e -> `f164fba` (with `e936096`), GitHub deployment `7292228245` Production success. No other branch was waiting; pushed at 01:23, clear of the news cron. IndexNow run 40049651456: 1,678 -> 1,678, 0 new, 1,404 changed, 0 removed, 1,404 submitted and 1,404 accepted, audit exact, `indexnow-last` -> `f164fba`. Live, 14 of 14 checks: /m/caffeine (LD50 "HSDB via PubChem", the Hazard label row with ECHA's attribution, signal word Warning, no CAS), /m/ethanol (no LD50, Danger), /m/acetaminophen 2,400 (rat, oral), /m/capsaicin 47.2 (mouse, oral), /best/deadliest without ethanol or methotrexate, /about/methodology (citation, both DOIs, the not-used list), /classroom (the dataset block, Kaggle link), /embed ("Download the dataset"), /embed/caffeine.json (source "HSDB via PubChem"), /vs/acetaminophen-vs-ibuprofen (2400, no 1944), sitemap 1,678. Live Lighthouse (mobile, median of 3, Brave): /m/caffeine perf 98, SEO 100, LCP 2.29 s, CLS 0, 382 KB; /classroom 99, 100, 2.18 s, 0, 289 KB; /m/ethanol 98, 100, 2.32 s, 0, 375 KB. **Next, Garrett (optional, not urgent):** upload dataset 2026.10.1 as a New version on Zenodo and replace the Kaggle files, then send the new version DOI.
Run D found 41 live LD50s whose only source, T3DB, restricts commercial reuse. Fixed at the root, not by deleting
values: commits `4e73e8f` (code), `2b32acf` (data and dataset 2026.10.1), `5491468` (short names), plus notes.
- **The registry** (`sources/registry.py::SOURCES`): every source has `licence_class`, one of `LICENCE_CLASSES`:
  `public_domain`, `cc0`, `own` (MoleculeFinder curated, CC0 in the dataset), `computed` (RDKit) and `cc_by`, `ogl`,
  `acknowledged` (these three may be displayed WITH their `attribution` line, which the entry must carry), and
  `restricted`, `non_commercial`, `share_alike` (never displayed). `may_display(key)` reads the class; an unknown key is
  False. BLOCKED (the firewall) is unchanged and sits beside it.
- **PubChem's annotations are their depositors' content**, so each depositor is its own source, matched by its exact
  PUG-View `SourceName` (`pugview_names`; `PUGVIEW_NAMES`, `pugview_key`). Registered 2026-10-23, with the terms read
  that day: **HSDB, ChemIDplus and 16 more US government toxicology sources** (`public_domain`); **ECHA** (legal
  notice: reproduction authorised, source acknowledged; `acknowledged`); **EUR-Lex, the CLP Regulation**
  (Decision 2011/833/EU; `acknowledged`); **Safe Work Australia HCIS** (site-wide CC BY 4.0, "© Commonwealth of
  Australia"; `cc_by`); **T3DB** (downloads page: commercial reuse "requires explicit permission of the authors";
  `restricted`); **NITE-CMC** (site terms: "All information and materials appearing on this site are copyright
  protected", publication needs permission; its GHS pages allow copying only for a label or SDS; `restricted`);
  **the CAS Registry** (CAS: a licence is required to publish CAS RNs or use them to power a public platform;
  `restricted`). An unregistered depositor fails closed (its values are dropped) until it is registered.
- **Where the rule bites:** `toxicity.parse_ld50` and `ghs.parse_ghs` read each Information item with its reference
  and keep only displayable sources; every LD50 row carries `sources` (registry keys) and so does `ghs`
  (`withheld=` lists what was left out). `parse_ld50(..., gate=False)` is for tracing only (the dataset's
  `ld50_sources`). `assemble`: `cas` only if `may_display("cas_registry")` (so none); a curated `dose_poison` pin must
  equal a row a displayable source reports, or the build raises `LicenceRuleError` (capsaicin's pin said rat; HSDB
  reports 47.2 in the MOUSE, fixed); the hazard hubs (`kind: poison`) cite the classification's sources
  (`"echa+hcis"`). The loader's `_source: "pubchem"` columns are unchanged (the DB is not displayed).
- **The gate** (`transform/licence_gate.py`): walks every displayed value of every record (explicit `source` fields,
  implied ones in `IMPLIED`: a CAS number cites `cas_registry`, a drawing `rdkit`; licence records by register,
  products by source type) and every mg/kg figure in the curated /vs prose (it must be a row a displayable source
  reports for one of the pair). `snapshot_export.export` calls `enforce` after the snapshot guard and writes nothing
  on a failure; `tests/test_licence_gate.py` (39) runs the same check on the committed snapshot. Hand-transcribed
  single facts cited in seed files (half-lives, sweetness, Scoville, odor thresholds) are `curated`.
- **`data/snapshots/sources.json`** = `registry.public_registry()` (name, short name, licence, class, may_display,
  attribution, links). The web names sources and prints attribution from it (`scripts/source-names.mjs`).
- **What the rule caught (pinned rebuild, inputs 17122735c9f95167, keys blanked, `MFETL_ALLOW_REGRESSION=1` for the
  deliberate drop; a second rebuild without it: exit 0, `git status` clean):** the 41 LD50s (31 molecules lose their
  LD50, 10 show another value a displayable source reports); 124 secondary LD50 rows on 73 Safety panels; NITE's
  classifications (5 molecules lose their hazard label, 173 change, 26 of them Danger -> Warning); all 842 CAS numbers;
  six /vs paragraphs that quoted T3DB figures (rewritten in `comparisons.yaml`). Boards 265 -> 235 each, no entrant;
  dose hooks 265 -> 235. Full list: `../source-licence-rule-2026-10-23-changes.md`.
- **The dataset:** `PUBLIC_DOMAIN_TOX_SOURCES` is now READ from the registry (the public-domain and CC0 classes). The
  published record lives in `sources/seeds/dataset_published.yaml` (concept DOI 10.5281/zenodo.23605767, version
  2026.10 = 10.5281/zenodo.23605768, the Zenodo record, Kaggle `trommsdorff/moleculefinder-molecules-in-everyday-products`;
  the old `KAGGLE_ID` was wrong) and goes into README.md (citation and links), CITATION.cff (`doi`, `identifiers`),
  zenodo.json (`doi` for a published version, `isNewVersionOf` otherwise, the concept DOI in `notes`) and the Kaggle
  metadata. **`mfetl dataset` refuses (exit 1, nothing written) when any of those fields is empty** (`Unpublished`).
  **Since 2026-10-24 (`ba23f1c`, DEPLOYED 2026-10-24 with ETL `main` `f4fac9f`, web `45808d9`): the citation is the concept DOI alone, with "This
  version <v>, <its DOI>" beside it (README, CITATION.cff `doi`, zenodo.json `notes`).** Versions are listed oldest
  first; the last is the latest and `zenodo_record` must be its page. **A new version's DOI is recorded by `mfetl
  dataset --version V --doi D`** (never by hand); it refuses a non-Zenodo or reused DOI, a version already recorded
  with another, or `--doi` without `--version`. Then add the same line to the web's `lib/dataset.ts`. Version
  **2026.10.1** = 10.5281/zenodo.23620892 (uploaded 2026-10-24, Kaggle Version 2), recorded that way.
- Checks: 724 ETL tests (677), ruff 129 = main's 120 + 9 C408 in the registry's established `dict(...)` style.
  `.github`, snapshot_guard.py, news.py, inputs.py, cache.py, pipeline.py: git diff empty.

## Run D (2026-10-22): the CC0 dataset for Zenodo and Kaggle. DEPLOYED 2026-10-23 (ETL `0b9d3c9`, web `7585f9e`)
**DEPLOYED 2026-10-23 about 01:18 UTC on Garrett's word** (2026-10-22 his time), with his two rulings: the Terms gain one sentence ("MoleculeFinder's descriptions and curated data are also released under CC0 1.0 in the MoleculeFinder dataset.", Terms dated October 2026; web `7585f9e`) and CAS numbers stay out of the dataset. ETL `main` 7703167 -> `0b9d3c9` (with `1d4b7f9`; no workflow ran); web `main` 2b67549 -> `7585f9e` (with `ab3068f`), GitHub deployment `7267757391` Production success. No other branch was waiting. Live: `/`, `/classroom`, `/embed`, `/legal/terms` 200 (the sentence and the date on the page; the home "For the classroom" card); `/embed.js`, `/embed/caffeine.json`, `/embed/caffeine.svg` 200 with ACAO `*`, an unknown card 404 with ACAO `*`; sitemap 1,678; `BASE=https://moleculefinder.com node scripts/check-embed.mjs` all checks passed (plain and hostile-CSS pages from disk). IndexNow run 39883365865: 1,676 -> 1,678, 2 new, 5 changed (`/` and the four legal pages, which share one source file), 7 submitted and 7 accepted, audit exact, `indexnow-last` -> `7585f9e`. Live Lighthouse (mobile, median of 3, Brave): `/classroom` perf 99, SEO 100, LCP 2.14 s, CLS 0, 294 KB; `/embed` 98, 100, 2.18 s, 0, 281 KB. **Next, Garrett:** upload to Zenodo then Kaggle, send the DOI. **Outreach HQ:** `/classroom` and `/embed` may now join MF's good pages.
Branch `teacher-kit-2026-10` (code `e680f79`, data `71b01e8`, plus notes), never pushed. Full record: the plan's DONE block.
- **`mfetl dataset [--version X]`** (`moleculefinder_etl/dataset.py`, texts in `dataset_docs.py`, CC0 legal code in
  `dataset_cc0.txt`): rebuilds `data/dataset/` from the committed snapshot, offline. Refuses unless `data/raw_cache` is
  main's pinned inputs (`inputs.verify`; run `mfetl sync-inputs` first), checks every table's rows against the snapshot
  before writing (`check_counts`), writes atomically, MANIFEST.json with checksums. Version defaults to the snapshot's
  YYYY.MM. **Not in the weekly run** (etl.yml untouched): a tranche republishes by running it and committing the folder.
- **Field rule:** public domain or CC0 only. PubChem's computed identity and descriptors; Wikidata (CC0); page views;
  MF's curated lines, groups, hubs, products, worlds, relationships (CC0 by Garrett's instruction); DailyMed; Drugs@FDA.
  **An LD50 is kept only when a US government source in the pinned PUG-View record reports that exact value, species
  and route** (`ld50_sources`, per Information item with `toxicity.parse_ld50`; allowlist `PUBLIC_DOMAIN_TOX_SOURCES`).
  272 kept (all HSDB; ChemIDplus's PUG-View rows carry no parseable value), **41 withheld: their only source is T3DB's
  "LD50: x mg/kg (Oral, Rat)" text, the DrugBank-style form `parse_ld50` accepts** (acetaminophen, ethanol, capsaicin...).
  That is also what the live pages show; see "needs Garrett" in the plan. Left out: GHS and the `poison` hubs, MHRA/EMA/
  national licence rows, CAS, PubChem synonyms, `serving_mg`, prose. `iupac_name` is null on every record, so no column.
- `tests/test_dataset.py` (13): the committed package (files, checksums, headers, types, joins, LD50 sources, licences,
  the README's exclusions, counts against the snapshot when it is the one built from; skipped with a reason otherwise) and
  the builder offline (the trace on a PUG-View-shaped record, withholding, licences, counts refused, the inputs refusal).
- **Upload steps (Garrett; nothing here uploads).** Zenodo first, so Kaggle can carry the DOI.
  *Zenodo* (zenodo.org, signed in as for PolitiFinder's record): New upload; drag in every file in
  `moleculefinder-etl/data/dataset/` (18); "Do you already have a DOI?" No; Resource type Dataset; Title
  `MoleculeFinder: the molecules in everyday foods, drinks and products`; Publication date today; Creators: Add
  organization, `MoleculeFinder (137 Finder LLC)`; Description: paste `description` from `zenodo.json`; Licenses: Creative
  Commons Zero v1.0 Universal; Keywords: the 12 in `zenodo.json`; Version `2026.10`; Related works (optional): Is documented
  by, `https://moleculefinder.com`, URL; Publish; copy the DOI.
  *Kaggle* (kaggle.com as Trommsdorff): Datasets, New Dataset; drag in the ten CSVs, `moleculefinder.json` and
  `README.md`; Title `MoleculeFinder: Molecules in Everyday Products`; URL `moleculefinder`; Create. Then on the dataset
  page: Settings, License CC0: Public Domain; Subtitle `915 molecules, 405 foods, drinks and products, CC0`; About:
  paste `description` from `dataset-metadata.json` and add the Zenodo DOI line; Tags chemistry, food, education, biology;
  Settings, Sharing: Public.

## Run C2 (2026-10-22): the front door's ETL half. DEPLOYED 2026-10-22 (web `2b67549`)
**DEPLOYED 2026-10-22 about 19:17 UTC on Garrett's word.** ETL `main` 7cabb07 -> `7703167` (deploys nothing); web `main` c9fc016 -> `2b67549`, GitHub deployment `7261339955` Production success. No other branch was waiting; pushed at 19:16, clear of the news cron. Live: `/`, `/whats-in`, `/whats-in/pfas`, `/whats-in/energy-drinks`, `/in/energy-drinks`, both new /m pages, `/about` and the PFAS card 200; an unknown product 404; the home title, description, stamp "915 molecules · 405 products" and all eight cards; no index in the page; `/search-index.json` 1,320 entries (405 products); sitemap 1,676. Live search (headless Brave): coffee -> Coffee; zoloft -> Zoloft; caffeine -> Caffeine; sertraline -> Sertraline, Zoloft; pfas -> PFAS. IndexNow run 39838830285: 1,671 -> 1,676, 5 new, 60 changed, 0 removed, 65 submitted and 65 accepted, audit exact, `indexnow-last` -> `2b67549`. Live Lighthouse (mobile, median of 3, Brave): `/` perf 99, SEO 100, LCP 2.15 s, CLS 0, 312 KB; `/whats-in/pfas` 99, 100, 2.20 s, 0, 283 KB; `/whats-in/energy-drinks` 99, 100, 2.17 s, 0, 284 KB; `/m/caffeine` 98, 100, 2.29 s, 0, 392 KB. Next, Garrett's step: the Product Hunt launch.
Branch `front-door-2026-10` (code `8bc6916`, data `e5d39f6`, plus notes), never pushed. Full record: the plan's DONE block.
- **PFNA (67821) and PFHxS (67734)**, a two-row addition `2026-10-runC2` (tests/test_scope_b_canon.py ADDITIONS). 915.
- **Class pages** (`transform/products.py`): `sources/seeds/product_classes.yaml` (PFAS: four slugs, `rule:
  perfluorinated`), seed row `class: pfas`, kind `chemistry` (KINDS order: ... household, chemistry, moment). A class
  stands alone; only a class is kind chemistry. Every member must be a catalog molecule whose formula passes the rule (at
  most one H, at least 2C - 1 F) or the build stops; entries carry `role: "class"`, `carbons`, `fluorines`.
- **Energy drinks:** `food_hubs.yaml` `energy-drinks` (22) + caffeine overlay note; seed row `curated: energy-drinks`.
- **news.py:** aliases PFNA/PFHxS; `CLASS_TERMS = {"pfas": ["PFAS"]}`, used only when `data/snapshots/products.json` has
  that class page (`load_classes`); `page_path` links /whats-in/pfas; `class_queries` asked every run before the
  rotated batches. Feed rows keep the five fields. Tests use `JOB_INDEX` (molecules + classes); the fixture's PFAS line
  expects `pfas`. Run the job locally with `./.venv/bin/python3` (system python3 is 3.9; the job needs 3.11+).
- Pinned build exit 0, 2 POSTs, no drift; 664 tests, ruff 120 (= main). Workflows, guard, inputs, cache untouched.

## Run C1 (2026-10-22): What's in it, the product pages. DEPLOYED 2026-10-22 (ETL `7ad50aa`, web `6448ab6`)
**DEPLOYED 2026-10-22 about 13:23 UTC on Garrett's word.** ETL `main` 105ce67 -> `7ad50aa` (deploys nothing; no workflow ran); web `main` 86c8671 -> `6448ab6` (with the waiting notes commit `94449a2`), GitHub deployment `7253388927` Production success. No other branch was waiting. Live: `/whats-in`, coffee, wine, chocolate, Zoloft, Mounjaro (its tirzepatide line), Ritalin (methylphenidate hydrochloride), Listerine Cool Mint and `/m/caffeine` ("Found in these products") 200; the coffee card 200 image/png; an unknown product 404; sitemap 1,671 (404 `/whats-in`). IndexNow run 39786319341: 1,267 -> 1,671, 404 new, 540 changed, 0 removed, 944 submitted and 944 accepted, audit exact, `indexnow-last` -> `6448ab6`. Live Lighthouse (mobile, median of 3, Brave): `/whats-in` perf 99, SEO 100, LCP 2.14 s, CLS 0, 291 KB; `/whats-in/coffee` 99, 100, 2.16 s, 0, 279 KB; `/whats-in/zoloft` 99, 100, 2.17 s, 0, 278 KB; `/m/caffeine` 98, 100, 2.29 s, 0, 390 KB. The first Monday run after this re-reads 418 labels and asks PubChem for about 840 parent compounds (about 3 more minutes).
**Amendments (Garrett, same day), commits `a11246a` (code) and `d3d4b7c` (data): 403 pages (was 346).**
- **Curated foods and drinks.** A seed row `curated: <hub>` reads the records' curated `kind: food` memberships
  (`products.curated_hubs`: food_hubs.yaml plus the curated overlays, the list `/in/<hub>` shows; order of
  food_hubs.yaml, then slug). A food or drink row may name curated, world and wikidata together (never with
  dailymed): one page, their union, curated first, one entry per molecule; a source that adds no molecule is not
  cited (`also`). Molecule entries `role: "curated"` carry `hub` and the hub's `note`. 33 curated rows; 30 new pages;
  chocolate, citrus and milk combined; `tabletop-sweetener` left out (alternatives, not ingredients); no energy drink
  hub exists. `warm` now fetches a combined row's Wikidata item too (it had read only a row's first source).
- **Salts, hydrates and stereo forms by rule** (`products.parent_index`, `_resolve`). A label UNII no molecule
  claims goes to PubChem (`pubchem.unii_parents`: `compound/name/UNII-<code>/cids?cids_type=parent`, one GET a UNII,
  400/404 = none; cached as `pubchem/uniiparent-<UNII>.json`, UNII TTL; parents' properties through the permanent
  `props` cache for the InChIKey). An ACTIVE is looked up by its active moiety (zinc acetate's moiety is zinc, so a
  lozenge never lists acetic acid; PubChem files methylphenidate's own UNII under the dex form), an excipient by its
  own UNII. Accepted when the parent CID is a catalog CID (`parent`), else exactly one catalog molecule shares the
  parent's InChIKey first block (`skeleton`), and that molecule has 2+ carbons (`carbon_count`; an inorganic salt's
  parent is its acid). Hand list `sources/seeds/unii_aliases.yaml` (`alias`), 5 entries, only for forms the rule cannot
  reach: three lactose forms (lactose and maltose share a skeleton), methylphenidate, oseltamivir. Matches: 125
  parent, 46 skeleton, 88 alias (`products_gate.json` `matched_by_rule`). 839 label UNIIs looked up; the first run
  without them in the cache costs about 840 GETs (3 minutes).
- **`data/seed/next_tranche_queue.csv`** (committed, written by `stage_transform`, `products.write_queue`): every label
  ingredient MF lacks, by UNII (or name), actives first (an ingredient active on ANY seeded label), each section by
  label count: rank, section, name, unii, labels, labels_as_active, pubchem_parent_cid, example_products. 656 rows (76
  active, 580 inactive). The gate report keeps its top 60.
- Results: medicine 280, cosmetic 59, household 12, food 35, drink 13, moment 4; 70 fail (34 with 2, 23 with 1, 12 with
  0, 1 animal label); inactive-only label pages 55 -> 49; 415 molecules carry `products` (320). Pinned build
  (`sync-inputs` 17122735c9f95167, keys blanked), exit 0; molecule files differ from main by `products` alone.
  650 tests (641; `test_products.py` 38), ruff 120 (the branch baseline). Protected files untouched (git diff
  empty; their suites, 203 tests, pass).

Branch `whats-in-2026-10` (from `main` `47d6515`, the waiting Run B2 notes commit): code `5f190d7`, data
`03b2927`, helper `d429710`, plus its notes commit. Never pushed. Plan: `../BUILD-PLAN-growth-2026-10-18.md`
run C, first half (C2 changes the front door). Decisions (Garrett, 2026-10-22): URL `/whats-in/<product>`
(never `/in/`); a product page exists only when MF already holds THREE OR MORE of its molecules (a gate,
not a quota); the ten worlds are the first ten products.
- **Seed `sources/seeds/products.yaml` (HAND-MAINTAINED, 447 candidates):** slug, name, kind (food, drink,
  medicine, cosmetic, household, moment) and ONE source item: `dailymed: <set id>` (418), `wikidata: <QID>`
  (19), `world: <slug>` (10). `scripts/draft_products.py` drafts rows (brand owner's label, newest, never a
  repackager's: the Drugs@FDA holder for the 155 NDA brands in licences.yaml, a labeler stop list
  otherwise) and never writes the seed. `transform/products.load_seed` refuses a bad row, naming all.
- **Fetch (stage 1, `products.warm`), into raw_cache so the inputs artifact carries them:** each label
  (`sources/dailymed.py`: ingredients with class, UNII and active moiety; the OTC active and purpose lines;
  labeler, document type, version; `dailymed/spl1-<setid>.json`, 6-day expiry like Wikidata; a 404 is
  cached as `{"missing": true}`; a transient failure after 3 tries FAILS the run), the Wikidata items'
  P527/P186 via `wbgetentities` (stored order; `wikidata/product_parts.json`), and every molecule's UNII
  codes (`pubchem.uniis`, the full synonym list's `UNII-` entries, `pubchem/unii-<cid>.json`, 30-day
  expiry; 6 batched POSTs). A never-cached item is a miss even in a pinned build.
- **Match by code only (`compile_products`):** a label ingredient's UNII, else its active moiety's UNII,
  against PubChem's UNIIs for the molecule's CID; a UNII two molecules share matches neither. A Wikidata
  part's QID against `wikidata_qid`. No name matching, no Wikipedia prose; Open Food Facts is BLOCKED in
  the registry. An active's purpose is read off the label (a table row naming it, else the active and
  purpose lines paired by position, else a single purpose for all); 173 of 325 active lines carry one.
- **The gate:** 3+ distinct molecules, and a DailyMed label must be a label for people (Betadine's set id
  was an animal label). **346 of 447 pass:** medicine 258 (153 prescription, 105 OTC), cosmetic 54,
  household 12, food 13 (4 worlds, 9 Wikidata), drink 5 (2 worlds, 3 Wikidata), moment 4 (the after-rain,
  sleep, workout and sunscreen worlds). 101 fail, every one in `data/seed/products_gate.json` (committed,
  rewritten weekly) with its reason; 58 had 2 molecules, 23 had 1, 19 had 0, 1 was the animal label. The
  report also ranks the label ingredients MF lacks (titanium dioxide 132 labels, microcrystalline cellulose
  86, corn starch 71, talc 54, lactose monohydrate 51, iron oxides 48/43): the tranche queue's product
  order. Coffee, tea, wine, beer, chocolate, Coca-Cola and Red Bull fail: Wikidata gives them 0 to 2
  molecule parts.
- **Both directions are one fact:** `attach_products` writes `products` (slug, name, kind, role) on each of
  the 320 molecules in a product, the exact reverse of `products.json`; a molecule in none gets no field.
  55 label products have no ACTIVE ingredient that is an MF molecule (racemic menthol, tirzepatide's UNII,
  titanium dioxide...); they pass on inactives and carry `actives_not_in_catalog` (the label's names).
  Every DailyMed product also carries `not_in_catalog`: since Trust run 2 (2026-10-24) the LIST of its label
  ingredients that are not MF molecules, `{"name": <the label's name>, "role": "active" | "inactive"}`, label
  order, actives first, one entry per name, a name a listed molecule carries left out (it was a bare count). Its
  actives are exactly `actives_not_in_catalog`, which stays as it was. Display only: the web prints the names as
  plain text; nothing is matched or linked by name.
- **Export:** `snapshot_export.export(products=...)` writes `products.json`; None removes it. `stage_export`
  refuses records listing products with no staged `data/seed/products.json` (gitignored, written by transform).
- **Build:** `mfetl sync-inputs` (17122735c9f95167), `mfetl all` with all three database keys blanked: exit 0,
  0 property/synonym POSTs, pinned. Against main: 320 molecule files differ by `products` alone;
  `products.json` and `products_gate.json` new; index, boards, roam, worlds, comparisons, featured and meta
  byte-identical. **Untouched:** `.github/` (etl.yml, news.yml), `snapshot_guard.py`, `news.py`, `inputs.py`,
  `cache.py` (git diff empty). One existing test edited: the props/syn60 wiring test in
  `test_cache_safety.py` now stubs the product seed (it would otherwise reach DailyMed); the products wiring
  has its own test. 641 tests (612), ruff 120 against main's 119 (registry.py's own `dict()` idiom).
- **Weekly run, from the first Monday after deploy:** about 418 DailyMed requests (4 a second, about 2
  minutes), 6 UNII POSTs, the artifact about 2 MB bigger. A withdrawn label drops its page through the gate.
- **Deploy:** push ETL `main` BEFORE or WITH web `main` (sync-web copies the snapshot whole: a Monday run on
  the old ETL would remove products.json from the web). Nothing deploys from this repo.

## Run B2 (2026-10-21): the two fields run B waits for. DEPLOYED 2026-10-22 (ETL `105ce67`, web `86c8671`)
**DEPLOYED 2026-10-22 about 00:34 UTC on Garrett's word.** ETL `main` be00c11 -> `105ce67` (deploys nothing; no workflow ran); web `main` 6d36028 -> `86c8671` (with the Run E notes commit `f9b633b`), GitHub deployment `7240665097` Production success. No other branch was waiting. Live: `/m/sertraline` (Zoloft, NDA 019839), `/m/agomelatine` (European Commission, Valdoxan), `/m/zopiclone` (MHRA, Zimovane) each one FAQPage of 4 questions and a License row with its register's attribution; `/m/caffeine` 5 questions with its Wikidata names; `/m/lorazepam` no Lormetazepam; titles "Modafinil (Provigil)"; `/about/methodology` lists the three registers; sitemap 1,267. IndexNow run 39700502442: 1,267 -> 1,267, 0 new, 1,058 changed, 1,058 accepted, audit exact, `indexnow-last` -> `86c8671`. Live Lighthouse (mobile, median of 3, Brave): `/m/caffeine` perf 98, SEO 100, LCP 2.29 s, CLS 0, 389 KB; `/m/orforglipron` 98, 100, 2.33 s, CLS 0, 424 KB.
Commit `02e928f` (code, seeds, data). Web `2457707` carries the sync. Waiting for "deploy".
- **`wikidata_names` on every record** (`assemble.wikidata_display_names`): up to four names from the
  Wikidata label then aliases, through exactly the synonym line's filters (readable, not near the title,
  not on the do-not-use list) with NO PubChem synonym. 582 of 913 carry at least one. The web's
  "What else is X called?" reads it with the curated brands.
- **Fourteen do-not-use names added** (each with a reason in `synonym_do_not_use.yaml`): Wikidata aliases
  that are slang (Effies, Herbal Ecstasy, NOS) or name a different substance (Lormetazepam under lorazepam,
  retinoic acid under isotretinoin, acylcarnitine under SAMe, alpha-type CGRP, CGRP, CALCA and katacalcin
  under calcitonin, flue gas, root bark oil, Moderateafinil, Silymarin). They were already on the live
  synonym line under the H1; they leave it too (10 lines change). Two titles gain a parenthetical:
  "Modafinil (Provigil)" and "S-adenosyl methionine (SAMe)".
- **A licence record for every medicine** (`moleculefinder_etl/licences.py`, `mfetl licences`). Reads the
  Drugs@FDA data files (zip, public domain) and the EMA's medicines JSON (centrally authorised; the
  regulator named is the European Commission, which grants the authorisation on the EMA's assessment),
  matches each of the 336 medicines (`prescription-medicine` + `otc-medicine`) by active ingredient, and
  writes `sources/seeds/licences.yaml` (GENERATED, committed, sorted) with `regulator`, `register`,
  `application`, `product`, `authorised`, `holder`, `combination`, `basis`, `source`, `read`.
  - FDA: only products marketed today (Prescription or OTC; Discontinued and tentative do not count);
    a single-ingredient product first, then NDA/BLA before ANDA, then the oldest original approval.
    Source = the application's Drugs@FDA overview page. EMA: Human + Authorised; originator before generic.
  - Matching: the ingredient is one of the molecule's names, alone or followed only by salt/ester/hydrate
    words (`SALT_WORDS`). Names: title, preferred name, Wikipedia title, Wikidata label and aliases, EXCEPT
    an alias sitting inside the title (the racemate or parent: "citalopram" under escitalopram, "ofloxacin"
    under levofloxacin) or another catalog molecule's own name ("omeprazole" under esomeprazole). Only a
    TRAILING parenthesis is stripped ("(S)-citalopram" stays escitalopram). Every alias-driven match was
    audited: all 15 are INN/USAN spellings (aciclovir/acyclovir, pethidine/meperidine, rifampicin/rifampin).
  - **MHRA was read BY HAND** into `sources/seeds/licences_mhra.yaml` (substance as the index spells it,
    one product, date read; source = the public substance page). The site's GraphQL API answered 503 to
    every request on 2026-10-21; its fallback is an Azure search index behind a key shipped in the site's
    script, which was NOT used; product pages (with PL numbers) sit behind a disclaimer that was not
    accepted on anyone's behalf, so MHRA records carry no licence number. Used only where FDA and EMA have
    nothing. `mfetl licences` re-merges the file on every run.
  - **Counts: 295 Drugs@FDA, 1 EMA (agomelatine), 23 MHRA, 6 hand rulings unchanged = 325 of 336.**
    11 in no register, listed in the seed header, no record, no licence answer: amobarbital, bromazepam,
    cortisone, levomethamphetamine, metamizole, oxymetholone, phenazopyridine, rilmenidine, secobarbital,
    tianeptine, trimetazidine. 6 records are combination-only (`combination: true`; 5 FDA, 1 MHRA).
  - `relationships.attach_licences` runs after `attach_approvals` (the hand rulings win) and refuses an
    unknown slug, a non-medicine, a missing or unknown field, or a source that is not `https` on fda.gov,
    ema.europa.eu, mhra.gov.uk or aifa.gov.it (`is_regulator_url`). **A build only reads the committed
    file: `mfetl all` and the weekly run make no register request.** Refresh = run `mfetl licences` by
    hand and review the diff; it deletes its downloads (`data/regulators/`, gitignored) when done.
  - Registry: `drugs_at_fda`, `ema`, `mhra` sources (terms checked: EMA allows commercial reuse with EMA
    acknowledged as the source; MHRA content is Crown copyright under OGL v3).
- **Build:** `mfetl sync-inputs` (17122735c9f95167), then `mfetl all` with all three database keys blanked:
  exit 0, 0 PubChem POSTs, inputs pinned. The diff is exactly `wikidata_names` (913 files), `approval`
  (319), and the do-not-use list's 10 lines and 2 titles; index, boards, roam, worlds, meta untouched.
  Snapshot guard, `inputs.py` and `.github/` untouched. 612 tests (588), ruff 119 against main's 118 (the
  file idiom in `registry.py`/`assemble.py`). `tests/test_licences.py` (21) includes the order's test:
  every medicine's record names its regulator and a regulator source, none cites anything else (the four
  sourceless hand rulings, meldonium, phenibut, clenbuterol, clostebol, are named exceptions).
- **Deploy:** push ETL `main` (fast-forward to `names-licences-2026-10`; nothing deploys), then web `main`.
  The next Monday run rebuilds from these seeds with no change.

## Run A (2026-10-20) — inputs travel with the snapshot; molecules in the news. DEPLOYED 2026-10-20
**DEPLOYED 2026-10-20 about 19:00 UTC on Garrett's word.** (1) `mfetl migrate --apply` applied 0006 to the live database; the public key over REST: `molecule_news` five name columns 200, `select=*` 401, `updated_at` 401, `molecule_news_match` 401, an insert 401 (`molecule` 200, `event` 401 as before). (2) ETL `main` 4ae9022 -> `ef418fe` (the migrations check green). `news.yml` dry run 39479474794: 60 requests, 0 failed, 3,064 headlines, 70 molecules. Real run 39479816293: 3,036 headlines, 74 molecules, 314 rows in `molecule_news_match` (counted with the service key, nothing printed), 74 in `molecule_news`, the feed 200 with exactly five keys per molecule and `"ranked_by": "count"` (served `public, max-age=300`), IndexNow 75 URLs HTTP 200. Home eight: Ammonia, Ethanol, Uranium, Fentanyl, Magnesium, Creatine, Caffeine, Arsenic. PFOA and PFOS were not reached in that run (their batch past the budget); the rotated runs reach it. (3) Web `main` 4f15bbb -> `d3fe15c` (with `b5f9c40`), GitHub deployment `7208573405` Production success; IndexNow run 39480305068: 1,262 -> 1,265, 3 new, 21 changed, 24 submitted and 24 accepted, audit exact, `indexnow-last` moved to `d3fe15c`. Live: sitemap 1,265; the two PFAS pages and `/in/organohalogen` 200; the home cards render and the badge shows on `/m/ammonia` (53 headlines) and `/m/sucrose`. Live Lighthouse (mobile, median of 3, Brave): `/` perf 99, SEO 100, LCP 2.15 s, CLS 0, 298 KB; `/m/caffeine` 99, 100, 2.16 s, CLS 0, 376 KB; `/m/ammonia` (badge) 99, 100, 2.24 s, CLS 0, 366 KB. Spike ranking from about 2026-11-17.

**THE INPUTS FIX IS ACCEPTED (2026-10-21, five days early, on Garrett's word).** `etl.yml` dispatched by hand
(run 39691617286 on `0e25612`): run, sync-web, all-clear green, alarm skipped; it uploaded the first inputs
artifact `inputs-17122735c9f95167` (15.9 MB, 3,593 files, expires 2027-01-19) and committed `6e90bef`
(`data/seed/inputs.json` new, meta 2026-10-21, 100 molecule files). Web PR #11 self-merged as `dd1a5f0`,
Production deployment 7239649800 success; IndexNow run 39692873956: 1,265 -> 1,265, 0 new, 134 changed, 134
accepted, audit exact, `indexnow-last` -> `dd1a5f0`. Then on this Mac, `main` fast-forwarded to `6e90bef`:
`mfetl sync-inputs` (installed 17122735c9f95167, 3,593 files) and `mfetl all` **with SUPABASE_URL and
SUPABASE_SERVICE_KEY blanked for that one command** (stage 3 skipped, so the test never wrote to the live
database; the acceptance is the snapshot, which the load does not touch): exit 0, 0 PubChem POSTs, 913
molecules exported, **`git status --short` empty (0 lines)**. A Mac build now reproduces main exactly.
What the refresh itself moved (live since `dd1a5f0`; the same upstream drift tranche 2 reverted by hand,
now shipped as the weekly loop is meant to): `synonyms` on 95 molecules, `display_synonyms` 29, `ghs` 4
(disodium inosinate gains GHS08; water loses its label), `cas` 2 (carbon re-keyed, magnesium hydroxide none),
`categories` 3, `title_synonym` 2: **flunitrazepam's title gained "(Rohypnol)"** (its brand; no slang on the
record) and pantoprazole's lost "(Protonix)". The zinc oxide and dicalcium phosphate placeholder guards held.

Branch `news-2026-10` in both repos, from `origin/main` here and from local `main` on the web (which
carries tranche 2's notes-only commit `b5f9c40`, going out with this deploy).

### Part 1: the snapshot comes out the same whichever machine builds it (`moleculefinder_etl/inputs.py`)
**The cause.** The snapshot is a pure function of the code and `data/raw_cache` (PubChem properties,
synonyms, PUG-View; Wikidata descriptions). That cache is in no commit: GitHub keeps one copy in its
Actions cache, this Mac another, each refreshed on its own clock. Twice in tranche 2 a Mac rebuild
carried upstream drift the weekly run had not shipped (96 files the second time) and it was reverted by
hand. **An expiry cannot fix that** (it decides when a machine refreshes, not what it gets), and "refuse a
cache older than the last data PR" alone would not have either: the Mac's copy was NEWER both times.
**The design: the inputs travel with the snapshot.**
- The weekly run (GitHub, mode `refresh`, chosen by the CLI because `GITHUB_ACTIONS=true`) fetches as it
  always has, then records a fingerprint of every cache entry it built from: `data/seed/inputs.json`
  (committed by the existing `git add data/seed`), `data/raw_cache/INPUTS.json` (per-entry hashes), and
  one new step in `etl.yml` uploads `data/raw_cache` as the artifact `inputs-<fingerprint16>` (90 days,
  success only; public repo, free). Nothing else in the loop changed.
- Every other run is `pinned` (the CLI's default off GitHub). `mfetl sync-inputs` downloads that artifact
  with `gh`, verifies it hashes to the committed fingerprint before touching anything, and swaps it in
  (one cache, never a second copy). A pinned run never expires a cache entry (`cache.is_fresh`), so
  nothing main was built from is fetched again; a pinned export **refuses** unless every input main was
  built from is present and unchanged (`inputs.verify`; new molecules' files and new map entries are
  allowed), and keeps main's `refreshed` date so the molecule of the week does not move.
- Library code and the tests leave `MFETL_INPUTS` unset: neither mode, every expiry rule as before.
- **Proof on this Mac (2026-10-20, real 911-molecule data):** a pinned export from the Mac's own cache
  refused and wrote nothing; a simulated Monday (refresh mode, 0 PubChem POSTs) recorded fingerprint
  `d5338f69…` over 3,585 files; the cache was then drifted the tranche-2 way (flunitrazepam's synonyms,
  a deleted GHS file, a Wikidata description) and `mfetl all` refused before fetching anything, naming
  all three; after `sync` from the 15 MB artifact zip, a pinned `mfetl all` produced **0 changes** against
  the simulated Monday snapshot, with 0 PubChem and 0 Wikidata requests. The simulation commit was dropped.
  **The real acceptance is the first Monday after deploy:** that run uploads the first artifact; then
  `mfetl sync-inputs && mfetl all` here must show `git status` clean against main.
- `tests/test_inputs.py` (16): the record, the refusal (a foreign cache, a changed/missing file, a changed
  map entry, nothing to pin to), the stage refusing before `snapshot_export.export` is called, the sync
  (exact install, a corrupted download leaves the cache alone), pinned reads ignore expiry, the kept date,
  the CLI's mode choice, and the workflow step's place (after the commit, success only).

### Part 2: molecules in the news (`moleculefinder_etl/news.py`, `.github/workflows/news.yml`)
PolitiFinder's pattern (`politifinder/repo/scripts/news-politicians.mjs`), with these differences, each
deliberate:
- **Standard library only (Python 3.11+),** run as `python3 -m moleculefinder_etl.news` after
  `setup-python` with NO pip install, so the six-hourly cron never pays for rdkit. Cron `50 */6 * * *`.
- **Names only in public; the audit trail private (amended the same day, see "Amendments" below).**
  PF's `trending_politician` keeps the latest headline, outlet and link "for auditing". Here the public
  face (`molecule_news`'s five name columns, the feed, the site) carries none of it; every match's
  headline, outlet, link and query go to the private `molecule_news_match`. The job never PRINTS a
  headline (this repo's logs are public); `--show-headlines` is for a LOCAL dry run only and refuses on GitHub.
- **Same source as PF: Google News RSS (en-US).** Different queries: PF's eleven title queries find
  "Sen. X"; a molecule has no title, so the catalogue's own names are the queries (titles + brands +
  curated aliases + qualified phrases, ~40 per OR batch, ordered by page views) plus six topic queries.
  **A query returns at most 100 items** (measured), so a full batch is split in two and re-asked until a
  name stands alone, under a 60-request budget (caffeine matched 0 headlines inside a batch fentanyl
  filled, and 48 when asked alone). The day's four runs start from four rotation points, and a row stays
  listed from whichever run found it.
- **Matching is exact on names, a miss before a wrong match.** Terms: title, preferred name, the title's
  parenthetical, Wikipedia title, curated brands, `ALIASES` (Red 40, Red Dye No. 3, Ozempic, Mounjaro,
  Foundayo, BPA, CBD, THC), and display synonyms only when chemical-shaped and (one word) 7+ letters.
  Never the raw PubChem synonyms (lead's has "Glover", MSG's "Accent"). A term two molecules share
  matches neither (DHA names three). `STOP`: iron, lead, salt, water, gold, the commodity metals,
  mercury, chrome, carbon, silicon, plus names that are people or products (Allegra, Bayer, Endorphin,
  Tungsten). `QUALIFIED`: the only forms a stop word matches in (lead poisoning, iron deficiency, salt
  intake...). Dye numbers need a dye word nearby. A name followed by a compound word is a different
  compound (ethylene oxide, sodium alginate). Market/mining headlines are skipped (tickers, % moves,
  drilling, private placements, "market to reach USD..."). Quoted titles and `EXCLUDE` phrases
  ("Dopamine Chamber", "Arsenic and Old Lace") do not count.
- **Output:** upsert per match (keeps first_seen, never moves last_seen back), prune 21 days after the
  last headline, then `public-data/news/in-the-news.json` rebuilt from the table: every molecule whose
  last headline is inside 7 days (slug, name, first_seen, last_seen as dates, hits), max-age 300.
  **IndexNow:** only entrants (new to the list) plus `/`, as PF does: the page itself does not change
  while its molecule stays in the news. Key is the public one the site serves.
- **The dry run (2026-10-20 03:10 UTC, last 7 days):** 29 queries, 60 requests, 0 failed, 3,451
  distinct headlines, **82 molecules matched**. Top eight: fentanyl 152, ammonia 102, lead 65 (all
  "lead poisoning/exposure/levels"), ethanol 59, uranium 39, caffeine 26, creatine 24, sulfur 22. Also
  the Aleve/Claritin recall (naproxen, loratadine), the acetaminophen bottle recall, sertraline/
  fluoxetine/citalopram leaflet warnings, semaglutide/tirzepatide, the FSSAI sucrose/fructose proposal,
  daraxonrasib's CHMP opinion. Audit of every match: about 2 wrong of ~600 matched headlines (an
  "Ozone Communications Group", a tokenized-stock page). The first two dry runs found and fixed: Allegra
  (people), Endorphin (a shoe), Dopamine Chamber (an album), ethylene oxide, mining tickers.
- **PFAS:** the catalogue had no PFAS molecule; PFOA and PFOS were added the same day (Amendments, 2).
- **Tests:** `tests/test_news.py` (68 with the fixture): `tests/fixtures/news-headlines.txt` is 54
  SYNTHETIC headlines (never copied coverage) each stating its match; the job run end to end on it with
  the network off (no headline or outlet in its output, the feed's keys exactly the five); plan_write,
  build_feed, the split, the rotation, stdlib-only import, the workflow's shape (no pip, no push, no
  `--show-headlines`), and that `etl.yml` does not mention the news job. `test_migration_grants.py`:
  18 tables; molecule_news read-only to anon. **575 tests here (480 at tranche 2), ruff 113 = main's baseline.**
- **0006 verified on a local Postgres via `mfetl migrate --apply`** at the live state (0001-0005 logged):
  applied, a second run "up to date", raw SQL applied twice more; anon SELECT yes / INSERT no, RLS on.
  The Storage bucket insert is guarded (`to_regclass('storage.buckets')`), so it is a no-op off Supabase.

### Amendments (Garrett, 2026-10-20, the same day; commits `0c1f927`, `89ccbd2`)
1. **The home block is ordered by spike, not count.** `news.spikes`: a molecule's distinct headlines this
   week over its own average week across the four before, floored at `SPIKE_FLOOR` = 2 headlines a week
   (one stray headline is not a baseline of zero, and a molecule with no history divides by 2). Ties go to
   the count, then recency. The history is `molecule_news_match`; until it holds four weeks (its oldest
   match found 28 or more days ago, `has_history`) the order is the raw count, and the feed says which in
   a new top-level `"ranked_by": "spike" | "count"`. The web keeps the feed's order. **hits is now counted
   over every run's matches** (distinct stories in the last seven days), so the day's four rotated runs add
   up instead of each overwriting the last. The badge shows hits as before. Tests on a fixed five-week
   history: acetaminophen 5 a week then 40 (spike 8.0) outranks fentanyl 150 then 152 (1.01), a brand-new
   molecule with 3 sits between them (1.5), and without four weeks the order is the count.
   **The two top eights.** Today's dry run (2026-10-20 ~11:30 UTC, 60 requests, 0 failed, 3,033 headlines,
   91 molecules) has no history, so it ranks by count, as the live feed will for its first four weeks:
   ammonia 48, propane 37, ozone 36, ethanol 31, uranium 27, fentanyl 26, retinol 19, creatine 15. To show the
   spike order now, a LOCAL simulation fetched five weeks the same way each week (Google News `after:`/`before:`,
   120 requests a week, 0 failed, about 6,500 headlines a week; names and counts only, nothing written):
   **by count** fentanyl 88, ammonia 85, ethanol 81, insulin 73, aluminium 68, THC 68, uranium 64, lead 64;
   **by spike** sucrose 34 (usual 4.5 a week, x7.6), phenol 15 (1.2, x7.5), fructose 37 (5.2, x7.0), acetone 11
   (0.8, x5.5), citalopram 8 (2.0, x4.0), daraxonrasib 8 (2.0, x4.0), testosterone 54 (14.8, x3.7), sertraline 18
   (5.0, x3.6). The spike list is this week's actual stories: India's FSSAI infant-food sugar proposal, a new
   phenol and acetone plant, the UK antidepressant leaflet warnings, daraxonrasib's CHMP opinion. Fentanyl drops
   out of the eight (x1.0). Numbers are after the wire-copy fix below (before it, today's dry run had fentanyl 91).
   PFOA and PFOS show 0 in both runs because their batch was past the request budget in those passes; asked
   directly, `PFOA OR PFOS` matched 4 headlines to each, and the day's four rotated runs reach that batch.
2. **PFOA and PFOS joined the catalogue** (`2026-10-runA`, a two-row addition, not a tranche: bucket
   everyday-chemistry, family organohalogen, which reaches 3 and gets `/in/organohalogen`). 911 -> 913,
   sitemap 1,262 -> 1,265. Built pinned from this Mac's cache with a TEMPORARY local `inputs.json` (no
   artifact exists before the first Monday), fetching only the two CIDs (2 PubChem POSTs, Green); the
   cache's 97-file drift against main was kept out by a three-way merge against a no-change build of the
   same cache, so the commit carries only the two rows' effects. Aliases `PFOA`, `PFOS`,
   `perfluorooctanoate`, `perfluorooctane sulfonate`. **"PFAS" alone matches nothing:** it names a class
   of thousands of chemicals. Measured 2026-10-20: a `PFAS` query returned 86 PFAS headlines, of which 1
   named PFOA or PFOS; a `PFOA OR PFOS` query matched 4 headlines to each (EPA production data, a PFOS
   exposure study, an HPLC method note).
3. **The audit trail, private.** `molecule_news_match` (0006): one row per (molecule, story) with the
   headline (outlet suffix cut, its normalised text is the story key), outlet, Google News link of the first copy found, the query that found it, its date and when a run
   first found it; inserted with `resolution=ignore-duplicates`, so a story keeps its first query. Pruned 42
   days after the headline's date. Service role only: `revoke all ... from anon, authenticated`, RLS on,
   NO policy. `molecule_news` is revoked too and anon then gets `select (slug, name, first_seen,
   last_seen, hits)` only: **0003's default privileges grant SELECT on every new table to anon and
   authenticated, so without the revoke the column grant would mean nothing** (a test proves it).
   PostgREST echoes a failing row in its error, so every request to the private table is `quiet` and
   reports the status only. Tests: write() against a fake PostgREST (coverage reaches only the private
   table, never the names-only rows, the Storage JSON or the log), the quiet error, and the grants replay
   now models column grants and revoke-all. Web `lib/news-build.test.ts` reads the built site.
   **0006 checked on a throwaway local Postgres at the live state (0001-0005 logged):** `mfetl migrate
   --apply` applied it, a second run "up to date", raw re-applies twice more clean; anon: table-level
   SELECT on molecule_news false, columns slug/hits true and updated_at false, `select *` "permission
   denied", INSERT false, nothing at all on molecule_news_match ("permission denied"); authenticated:
   nothing on either; RLS on both; 0 policies on the match table; service_role reads the match row.
   Database and the scratch Postgres deleted.
4. **Found auditing the spike leaders (commit after `89ccbd2`):** a story's identity is its normalised
   headline text, not its Google News link (one local mercury story ran under six links and counted six
   times); and the market filter skips "mine", "stock options", "options expiring" ("...vanadium mine
   plans" had got through). Phenol and acetone's spike was real: an Indian phenol and acetone plant opened.
- **Tests:** 588 here (575 before the amendments); ruff adds nothing to main's baseline. Web 94 (92).

### Deploy sequence (on Garrett's word)
1. `mfetl migrate --apply` (0006: both tables and the `public-data` bucket); then, with the anon key over
   REST, `molecule_news?select=slug,name,hits` answers 200, `select=*` and any read of
   `molecule_news_match` answer 401/permission denied, and an insert is refused.
2. Push ETL `news-2026-10` to main. This arms the news cron and adds the inputs upload to the Monday run.
   Dispatch `news.yml` once with `dry_run: true` (names and counts in the log), then once for real: the
   table has rows, `molecule_news_match` has rows (read with the service key, locally, never printed),
   `.../storage/v1/object/public/public-data/news/in-the-news.json` answers 200 with five keys per
   molecule and `"ranked_by": "count"` (it reads "spike" from about 2026-11-17, four weeks after the first
   run), IndexNow accepted.
3. Push web `news-2026-10` to main (with `b5f9c40`), Vercel to Ready; the home block shows cards and a
   matched page shows its badge; Lighthouse `/` and `/m/caffeine` live. The deploy's own IndexNow delta,
   dry-run against production `4f15bbb`: URL set 1,262 -> 1,265, **24 URLs** (3 new: the two pages and
   `/in/organohalogen`; 21 changed: dichloromethane and 1,1-difluoroethane, the 12 hubs PFOA/PFOS join,
   `/best` and the boards they enter). The news code itself moves no fingerprint.
4. The Monday after: `mfetl sync-inputs && mfetl all` on this Mac must leave `git status` clean. **DONE 2026-10-21 by a hand dispatch: clean (see "THE INPUTS FIX IS ACCEPTED" above).**

## Tranche 2 (2026-10-18) — 788 -> 911, guard before load, grants. DEPLOYED 2026-10-19/20
**DEPLOYED 2026-10-19/20 on Garrett's word** (ETL `main` `9f10994`; web `main` `4f15bbb`, GitHub deployment `7188401307` Production, Ready about 00:33 UTC). Monday's green refresh (`cb86769`, web PR #10) was merged in first; the warm-cache rebuild re-surfaced the upstream synonym/CAS/GHS drift on 96 files and they were restored to the approved branch versions (the refresh's own changes kept: week 43 Adrenaline, meta 2026-10-19, fluconazole's brand order). This morning's PR had put "roofies"/"floonies" on flunitrazepam live for about 13 hours; the deploy removed them. Migrations 0004 and 0005 were applied to the live database with the new `mfetl migrate --apply` (SUPABASE_DB_URL in the ETL `.env`; 0001-0003 recorded as pre-log). Four checks: anon 401 on `event` and `ingest_run` (200 before), 200 on `molecule`; one `/api/e` POST (page_type `deploy-check`) shows on `/dashboard` as `deploy-check 1`. Live: 1,262 sitemap URLs, all 200; the three removed pages 410 with noindex; /in/anabolic-steroid 404. IndexNow run `39348330572`: 1108 -> 1262, 157 new, 260 changed, 3 removed, 420 submitted and 420 accepted, audit exact, `indexnow-last` moved to `4f15bbb`. Live Lighthouse (mobile, median of 3, Brave): perf 98-99, SEO 100, LCP 2.13-2.28 s, CLS 0, TBT 0 on /roam, /m/caffeine, /in/vitamin, /vs/caffeine-vs-theobromine, /best/deadliest.

Branch `traffic-2026-10-tranche2` from `origin/main` `b7b9217`. The "recurring tranche" of
`../BUILD-PLAN-growth-2026-10-18.md`. Review page (every assignment, every ruling, every pair):
https://claude.ai/artifact/TU7jpGmY3M9aq4TynVmCr1

### THE APPROVED-MEDICINE RULE, clarified (Garrett, 2026-10-18). Read before any tranche.
A molecule qualifies as an approved medicine when it holds a **CURRENT marketing authorisation for
human use** from the **FDA, the MHRA, the EMA, or the national regulator of any single EU member
state. One national licence is enough.** It applies the same way to new rows and to pages already
live. Rows that fail go to `sources/seeds/deferred_rows.csv` (held for good, test-enforced); rows let
in under a ruling carry their licence basis in `sources/seeds/approvals.yaml`, which
`relationships.attach_approvals` puts on the record as `approval` (orforglipron's cites Drugs@FDA NDA
220934 and its DailyMed label). **Phenibut stays: Latvia licenses it, exactly as meldonium qualifies.
Do not raise it again.** No recreational-drug row, ever (Garrett, 2026-10-18).

### What the branch carries
- **Catalog tranche `2026-10-A`: 126 rows.** `../drugs-wing-deferred.csv` read in view order from where
  tranche 1 stopped (9,945 views a month) down to 5,530: 148 rows read. 120 kept on the first pass,
  21 held, 7 queued; Garrett's rulings on the 7: **IN** meldonium (Latvian licence), clenbuterol (EU
  national licences), clostebol (Italian licence), orforglipron (FDA NDA 220934, Foundayo, approved
  2026-04-01, confirmed from Drugs@FDA and DailyMed), artemisinin (as a **plant compound**, bucket
  `plant-compound`, family terpenoid, beside quinine), thiomersal (as a **preservative**, bucket
  `everyday-chemistry` beside triclosan and formaldehyde, no medical claims); **HELD** nandrolone (no
  current licence confirmable; Ireland and the UK withdrew Deca-Durabolin). Its esters nandrolone
  decanoate and nandrolone phenylpropionate are lower in the queue and not yet read: the next tranche
  must rule on them under the same reasoning.
  Totals: 118 `prescription-medicine`, 6 `otc-medicine`, 1 `plant-compound`, 1 `everyday-chemistry`;
  12 `is_otc` (all in `otc_allowlist.yaml`; new unmapped group `urinary_otc`), 9 `dual_use`. One new
  family, `addiction-medicine`. 126 `why_it_matters` lines (90 to 170 chars).
- **Three live pages removed under the rule (Garrett, 2026-10-18): fenbendazole and carfentanil**, both
  veterinary only, **and oxandrolone** (second ruling, same day; see below). Out of `scope_b_core.csv`
  (tranche `2026-09-A` is now 287), into `deferred_rows.csv`,
  their `why_it_matters` lines deleted. What referenced them, and what happened: **worlds, trails
  (`relationships.csv`), comparisons, featured weeks, brands, food and product hubs: nothing** (checked
  by grep and by the web test `lib/gone.test.ts`); **boards** lightest, biggest and most-searched
  re-rank without them (carfentanil had no oral LD50, so it was never on Deadliest or Safest);
  **hubs** they belonged to (opioid, antiparasitic, health-hazard, irritant, the element and
  functional-group hubs) all stay at 3 or more, antiparasitic exactly 3 because albendazole joins;
  **similarity edges** of fentanyl, pethidine and 9 other molecules recompute. `carfentanil` stays in
  `toxicity.POTENT_TOXIN_SLUGS`, a list of names allowed a sub-floor LD50, where it does nothing
  without a row. The web answers **410** for both URLs (web CLAUDE.md).
- **22 comparisons** (`comparisons.yaml`, 122 -> 144); every formula and weight checked against both records.
- **The export's refusals run BEFORE the Supabase load** (`pipeline._preflight`, the Sep 28 lesson).
  `tests/test_guard_before_load.py` (5): the Sep 28 run sends 0 requests and leaves the snapshot
  byte-identical; on the old `pipeline.py` it sent 10 before the export refused.
- **Throttle log exercised and summarised** (`pubchem.throttle_summary`, a `::notice` on Actions). First
  cold run: 12 POSTs, all 200, none repeated, our Request Count and Time Green, PubChem's own Service
  status Black (220 to 240%) on 3 POSTs: PubChem's load, not ours.
- **Supabase (standing order 17).** 17 tables, none granted by name before. `0004_explicit_grants.sql`
  grants each by name. **`0005_private_tables.sql` revokes everything on `event` and `ingest_run` (and
  their sequences) from anon and authenticated**: 0003's blanket grant had let anyone with the public
  key read both. `tests/test_migration_grants.py` (12) replays every migration in order (named grants,
  revokes, blanket "all tables" grants, default privileges) and fails if either table becomes readable
  by anon or authenticated again, or a new table lacks its grants. `.github/workflows/migrations.yml`
  runs it on any push or PR touching a migration (public repo: no minutes billed).
  **Verified end to end against a throwaway local database, not production:** Postgres 16 plus
  PostgREST 16.3 with Supabase's roles (anon, authenticated, service_role, authenticator), migrations
  0001-0005 from this repo (the local copy of 0001 dropped `pg_trgm`, `vector` and the trigram index,
  which that build lacks and which touch no grant). With 0001-0004 the anon key read `event` and
  `ingest_run` (HTTP 200); after 0005 it gets 401 "permission denied for table event" on read and
  insert, while `molecule` stays readable. The web build pointed at it: 4 POSTs to `/api/e` all 204
  and 4 rows written; `/dashboard` 200 showing them (2 organic pageviews, 1 share, 1 hook
  interaction); `supabase_loader.record_run` wrote `ingest_run` with the service key. Stack deleted.
  **0004 and 0005 are approved for the live database and are applied AS A STEP OF THE DEPLOY, not before.**
- **Data, drift kept out.** Fresh fetch (`data/raw_cache` emptied first), Supabase blanked. Upstream
  moves on existing molecules (about 90 synonym lists, two CAS, two GHS sets, pantoprazole losing
  "(Protonix)", flunitrazepam gaining "(Rohypnol)") were reverted to the shipped values, so the
  commit carries the tranche only. "roofies" and "floonies" (flunitrazepam's new PubChem head) are on
  `synonym_do_not_use.yaml`.
- 480 tests. Ruff 0.17.0 reports 113 findings on `main` already; this branch adds none.

### Second rulings (Garrett, 2026-10-18)
- **Oxandrolone: HELD and removed**, exactly like fenbendazole and carfentanil. The FDA withdrew approval
  of Oxandrin and every generic on 2023-06-28 (88 FR 41970); no UK or EU licence. What referenced it:
  six live hubs (alcohols, esters, prescription-medicine, irritant, health-hazard, ghs-danger), all still
  far over the floor; the anabolic-steroid hub, which clostebol had just brought to 3 (not live: pruned
  2026-09-06), back to 2 and not emitted; the biggest, lightest and most-searched boards (no oral LD50,
  so never on Deadliest or Safest); the similarity edges of androstenone, dihydrotestosterone and
  oxymetholone, recomputed; the search index and the /roam map. No comparison, world, trail, featured
  week, brand or curated hub named it. `/m/oxandrolone` answers 410.
- **Flunitrazepam: STAYS**, confirmed from the regulator's own register: AIFA (Italy) lists ROIPNOL
  1 mg film-coated tablets, holder Cheplapharm Arzneimittel GmbH, AIC 023328 (pack 023328077),
  administrative status A (authorised), marketed, not revoked or suspended, special prescription (RMR),
  pack authorised 2000-12-11. Queried 2026-10-18 through AIFA's public medicines-database API; recorded
  in `approvals.yaml` and on the record. Spain's AEMPS register (CIMA REST API) lists no flunitrazepam
  product (checked against diazepam, 44 products, so the zero is real); one national licence is enough.
- Checked and fine: daraxonrasib (FDA approved 2026-08-26, Rasonque), suzetrigine, methoxyflurane,
  metamizole, tianeptine, secobarbital.

### Deploy sequence (on Garrett's word, after Monday 2026-10-19's scheduled run is green)
1. **Merge Monday's data refresh into the branch, rebuild, retest, publish pipeline main.** Merge ETL
   `origin/main` into `traffic-2026-10-tranche2`; `mfetl transform` + `mfetl export` from the warm cache
   with Supabase blanked (re-apply the drift revert only if a fresh fetch was made); all 480 tests;
   fast-forward ETL `main` and push. Nothing deploys from this repo.
2. **Apply 0004 then 0005 to the live database** with `mfetl migrate --apply` (both idempotent),
   then the four checks: the public (anon) key gets 401 on `event`; 401 on `ingest_run`;
   200 on `molecule`; one POST to `https://moleculefinder.com/api/e` lands a row that `/dashboard` shows.
3. **Push web `main` and watch the Vercel build to Ready**: merge web `origin/main`, `npm run sync-data`,
   build and page sweep first, then push. Re-measure Lighthouse on the five archetypes against production.
4. **Confirm IndexNow ran** from `deployment_status`: the batch includes the three removed URLs
   (`/m/fenbendazole`, `/m/carfentanil`, `/m/oxandrolone`), all three answer 410 live, and the audit count
   matches the new sitemap (1,262 plus whatever Monday's refresh moves).

## Run 3 (2026-09-07) — determinism + phases 5 and 6, DEPLOYED 2026-09-08
- **The snapshot is deterministic now.** The 2026-09-06 weekly PR changed 217 molecule files
  and roughly 190 of them carried nothing a reader could see. Two causes, both fixed:
  - **Synonyms.** Selection still follows PubChem's order (the only signal for which names a
    reader recognises, and its head is stable for months); STORAGE no longer does, the chosen
    twelve are sorted with the title first. The fetch window went 20 -> 60, which costs
    nothing at the API and drops starved lists (fewer than 12 display names, so the tail sat
    on the truncation boundary) from 209 to 73. Cache prefix is `syn60`, so the old 20-name
    entries are not reused. Measured on the real lists under a realistic perturbation:
    671 of 751 changed under the old rule, 95 under the new one, and every survivor is a real
    membership change. Side effect: 20 CAS numbers the 20-name window had been hiding.
  - **`structure_svg`.** **The rdkit VERSION is not the variable, the PLATFORM is.** rdkit
    2026.03.3 and 2026.03.6 on macOS agree on all 769 structures and both disagree with the
    Linux CI output on the same 53, the fused and bridged polycyclics whose layout goes
    through a numerical minimiser. **Pinning the version would fix nothing.** So the drawing is
    now a stored artifact: `structures.svg_key()` fingerprints the SMILES plus
    `RECIPE_VERSION`, and `assemble._carried_svg` reuses the previously exported SVG when the
    fingerprint matches. Records from before the key are adopted by their SMILES, so the
    migration did NOT redraw the catalog: all 53 Linux drawings carried across byte-for-byte.
    **Bump `RECIPE_VERSION` to force a redraw on purpose.**
  - Proof: `mfetl all` twice from the same `fetched.json` leaves the snapshot, `canon.parquet`
    and `fetched.json` byte-identical. `tests/test_determinism.py` pins both rules.
  - One-time cost: every one of the 788 files changed once (each gains `structure_svg_key`
    and its synonyms settle into the stored order). Real content moving with it: 20 CAS,
    22 `wikidata_qid`, 11 `summary`, 3 GHS, omeprazole's LD50, eugenol's categories.
- **Phase 5, the written half.** `sources/seeds/comparisons.yaml`, 122 pairs, compiled to
  `data/snapshots/comparisons.json` keyed `a-vs-b`. The pair LIST lives in the web repo
  (`lib/compare-pairs.ts`); the web build fails if the two disagree. Fenced like every other
  curated seed: unknown slug, self-comparison and the same pair in both orders all fail the
  run. Prose rules are enforced (`_comparison_prose_errors`): 4 to 6 sentences, 320+ chars, no
  em-dash, no dosing, no "which one to take". Half these pairs are medicines. The dosing
  pattern has a negative lookahead so "636 mg/kg" reads as the LD50 it is and "500 mg" trips.
  Every numeric claim was audited against the two records; four were wrong and are fixed.
- **Phase 6, everyday sources.** The plan asked for foods on the 60 highest-demand molecules
  still saying "Not yet mapped". After tranche 1 that list is 47 prescription medicines,
  elements and body molecules, so taken literally it would have meant inventing foods. Three
  parts instead: 18 new **food** hubs where a food genuinely exists (including several of
  those elements as the dietary minerals they are), 9 new **product** hubs under a new
  `kind:"product"` (`sources/seeds/product_hubs.yaml`, sharing the food hubs' validated
  additive machinery), and a web-side honest answer for the four buckets where neither is ever
  coming. 83 -> 191 molecules name a curated food or product; pages saying "Not yet mapped"
  705 -> 217 (plan target: under 420). All 60 of the top 60 stop saying it, 13 by curation and
  47 by the honest answer. `/in/coffee` 10 -> 14, `/in/wine` 15 -> 21, `/in/chocolate` 12 -> 17.
- Counts: 788 molecules, 788 distinct descriptions (100-209, mean 137), 168 hubs, 8 boards,
  122 comparisons, 127 tests, ruff clean, `mfetl all` idempotent.
- **Deploy order (unchanged): ETL main first (no deploy), then web main (the deploy).**

## The links kit and the Hugging Face dataset card (2026-10-29): DEPLOYED 2026-10-29 (ETL `344cc92`, web `0dee735`)
**DEPLOYED 2026-10-29 about 22:30 UTC on Garrett's word** (his brief carried the deploy step, with his six rulings on
the kit). No other branch was waiting in either repo (the web's `indexnow-dataset-2026-10` is in `main` by patch).
ETL `main` 30f7a3f -> `344cc92` (the three branch commits plus the waiting notes commit `a3e481e`; deploys nothing,
and no workflow ran: the one push-triggered workflow is path-filtered to the migrations), pushed 22:29:50 UTC, clear
of the news cron (no run in progress; today's 18:50 slot had not fired, the 13:46 run was the last). Then web `main`
114a01f -> `0dee735` at 22:29:52 (the lessons' CC BY 4.0 sentence on /classroom and in the Terms, the kit with the
rulings applied, the Sweetest bar chart; its record is in the web CLAUDE.md): GitHub deployment `7425792867`
Production success 22:31:15 UTC, IndexNow run 40966489282 1,710 -> 1,710, 0 new, 6 changed, 6 accepted, audit exact;
live `/classroom` and `/legal/terms` carry the sentence, sitemap 1,710. Before the push: 1,016 ETL tests
passed, 1 skipped (re-run, keys blanked), ruff 130 (= main). **The ruling that touches this repo:** the Hugging Face
id is `Trommsdorff/moleculefinder-molecules-in-everyday-products`, as the kit's upload line already reads;
`huggingface:` in `dataset_published.yaml` stays empty until the repo exists (then `mfetl dataset --card` and the
card re-upload, the one-line follow-up below), so neither the card nor the site links a page that is not there yet.
What was built:
Garrett's brief: put the site and its CC0 dataset in the places that catalogue free resources; he submits
everything himself (nothing was posted, uploaded or opened from here; no Hacker News, no Product Hunt). The kit
is `moleculefinder-web/docs/outreach/LINKS-KIT-2026-10.md`. **This repo's half is the Hugging Face dataset
card** (`dataset_docs.huggingface_card`): `mfetl dataset` now also writes `data/dataset/huggingface/README.md`,
the file the Hub renders as the dataset repo's README.md, with the front matter the Hub reads (`license:
cc0-1.0`, the Hub's identifier for CC0; `language: en`; `size_categories` from the rows of all ten tables,
12,604, so `10K<n<100K`; `task_categories` tabular-classification, tabular-regression, other, from the Hub's
pipeline list; `tags`; one `configs` entry per CSV so the viewer shows each table as a subset) over the same
sections as the package README: files, the column dictionary with each column's source, the sources and their
licences, what is left out and why, the notes, the citation as a line and as BibTeX, links to the site,
`/about/methodology`, Zenodo and Kaggle. The card sits OUTSIDE the manifest: it is not a file of the Zenodo or
Kaggle record. **`mfetl dataset --card`** (`dataset.write_card`) rewrites the card alone from the committed
`MANIFEST.json` and the published record, no pinned inputs and no rebuild, which is how the card for the
published 2026.10.1 was written without touching a package already on Zenodo (every committed CSV, the README
and the MANIFEST are byte-identical to main). The published record (`dataset_published.yaml`) gains an optional
`huggingface:` (owner/name, empty allowed, kept ABOVE `versions:` because `record_version` appends at the
file's end); once set, the card, the README, CITATION.cff and zenodo.json link the Hub copy and the card shows
`load_dataset(...)`. Refactor: the README's shared sections are helpers (`_files_section`,
`_column_dictionary`, `_sources_section`, `_exclusions_section`, `_notes_section`, `_citation_links`), and
`dataset.withheld_counts` is the manifest's `withheld` block; the README text is unchanged while `huggingface`
is empty. Tests: `tests/test_dataset_card.py` (12: the committed card against its manifest and the published
record; `write_card` reproducing the committed card byte for byte; the card written with the package and
alone from the manifest; the Hub link in the card, README, CITATION.cff and zenodo.json once the record names
it; the size buckets; the id's validation; `--card` refusals), and `test_dataset.py`'s on-disk check counts
files only. **1,016 tests (998), ruff 130 (= main).** `mfetl dataset` is not in the weekly run, so nothing
changes for Monday. **Garrett's steps (in the kit):** `brew install hf` (the CLI is not on this Mac: no `hf`,
no `huggingface-cli`, no `huggingface_hub` in either Python), `hf auth login` as Trommsdorff, then the one
upload line (the data files from `data/dataset/` minus the package README and the card's folder, then the card
as README.md). **Follow-up, one line, once the Hub repo exists:** set `huggingface:` in `dataset_published.yaml`,
run `mfetl dataset --card`, re-upload the card, and add the URL to the web repo's `lib/dataset.ts` so
`DatasetCitation` (/about/methodology, /classroom) links it; the dataset README picks it up at the next
`mfetl dataset` build. **Housekeeping:** two files fetched for the kit's research (an awesome list's README.rst,
the Hub's card template) landed in `~/137/moleculefinder/` by a wrong working directory and were moved to the
session scratchpad at once; the project folder is as it was.

## The Hugging Face URL (2026-10-30): DEPLOYED 2026-10-30 (ETL `93da291`, web `75089f1`)
Garrett created the Hub repo on 2026-10-30 (https://huggingface.co/datasets/Trommsdorff/moleculefinder-molecules-in-everyday-products,
cc0-1.0, 19 files). Branch `hf-url-2026-10`, `93da291`: `huggingface: Trommsdorff/moleculefinder-molecules-in-everyday-products`
in `dataset_published.yaml`, then `mfetl dataset --card` (keys blanked, exit 0): the card gains the Hugging Face row,
the `load_dataset(...)` lines under Loading and the link under Citation; nothing else changed (the package README,
CITATION.cff and zenodo.json carry it at the next `mfetl dataset` build, not before: 2026.10.1 is already on Zenodo).
1,016 tests passed, 1 skipped; ruff 130 (= main). **The card re-upload** (the kit's second command, `hf upload ...
huggingface/README.md README.md --repo-type dataset --commit-message "Dataset card"`, `hf` 2.4.0 logged in as
Trommsdorff): Hub commit `bca1ec7`, README.md only, 19 files before and after; the Hub's README was byte-identical to
the old committed card before the upload and to the new one after; the rendered page shows the row. Pushed
`main` 344cc92 -> `93da291` at 22:38:34 UTC on Garrett's word (with the notes commit `6f20607`; no workflow ran),
before the web. The web half and the three awesome-list pull requests: company CLAUDE.md, "Links kit follow-up".
**Housekeeping:** an empty, untracked `node_modules/` folder (dated 2026-10-28) sits in this repo's root; left as
found.

## Next
- **Launched on moleculefinder.com (498 live; 793 built and waiting on the branch above).** The `load_all` slug *reassignment* edge (moving a slug
  from one CID to another when the canon changes) is handled since 2026-09-12:
  `supabase_loader.rekey_moved_slugs` re-keys the existing row before the upsert. It still fails
  loudly, and needs a person, when the new CID already belongs to another row. The dup-key crash
  itself is fixed (`b882a07`).
- **Catalog growth is ON and tranche 1 is BUILT** (see the section above). The next tranche
  appends the next block of `../drugs-wing-deferred.csv` (the 566 pharmaceuticals under 10k
  views) with a new `batch` value. The 89 recreational-drug rows are a separate tranche that
  needs Garrett's explicit yes.
- Scale to `--target 10000` — still gated on engagement.
- Weekly `.github/workflows/etl.yml` is live (Supabase secrets are set; the Vercel deploy hook
  is gone, replaced by the phase 0 PR job).
