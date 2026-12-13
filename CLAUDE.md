# CLAUDE.md — moleculefinder-etl

**Keep this file short.** Claude Code stops loading instruction files past 150,000 characters in total. It holds the standing rules and the current state only. **Run records do not go here:**
add them at the top of `HISTORY.md` (this repo), and keep this file under 20,000 characters.

Public ETL: PubChem, Wikidata, DailyMed and hand seeds to **a static JSON snapshot**
(`data/snapshots/`) the web builds from, plus Supabase. The web repo is `../moleculefinder-web/` (its own CLAUDE.md).

## Current state (update these lines; the record goes in HISTORY.md)
- **The plan in force:** `../BUILD-PLAN-everyday-chemistry-2026-11.md`. **All ten phases are live** (with the gate hold
  and the drawing guard). Catalog 926 molecules (release A, 2026-12-13); 430 product pages; 6 doors; release B 2026-12-13.
- **Next weekly run's Drawings:** 884 / 711 / 147 / 11 carried, 42 none.
- **Both scheduled jobs run on the Mac mini:** the weekly refresh (`scripts/mac/weekly-refresh.sh`, Mon 03:10 ET;
  `docs/MAC-WEEKLY-REFRESH.md`) and the news job (`scripts/mac/news.sh`, 01:50, 07:50, 13:50, 19:50 ET;
  `docs/MAC-NEWS.md`). `etl.yml`/`news.yml` are manual backups; the watchdog is on GitHub.
- **Dataset 2026.11 on Zenodo** (`10.5281/zenodo.24407566`) and both mirrors, weekly.
- **Trust reviews** (read-only, `mfetl review <name>`; Mac `scripts/mac/trust-review.sh <name>`; runbook
  `docs/MAC-TRUST-REVIEWS.md`): 3 `drawings` 06:30 ET; 2 `facts` 06:45, all Tue; 5 `findings` 06:55; 4 `sources`
  08:15, all Tue; 6 `walk` 07:05, Tue 09:00 (Brave). Allowlists and exceptions: a ruling.
  **`mail`** 08:45, Tue 09:50; subject `ACTION` only when Garrett must act (docs 9). **7 `chemistry`** Tue 10:30, one
  boxed `claude -p` (Opus), SURE to QUEUE.md (docs 10). **`checker`** 11:50: a second boxed session checks each queued
  chemistry line; `APPROVED by checker <date>` (docs 12). **8 `fix`** 12:30: a gate on QUEUE.md (`review/fix_holds.yaml`),
  then one boxed session on `trust-fix-<date>`; Garrett pastes `fix-<date>-ACCEPT.md` (docs 11). **Cowork reads only
  `trust-reports/COWORK-TODAY.md`** (`STATUS: NOTHING` on a clear day; docs 12).
- **Names ledger (8C):** `seeds/names_ledger.yaml`: a name shows only once kept. **Release B (2026-12-13):** one audit
  of the group patterns (`transform/categories.py`), ruled families (`assemble.ruled_family`: an organic acid's salt is
  `organic-acid-salt`), a thin ruled group is named without a hub (`groups_unlinked`), conventional formulas from ONE
  seed (`seeds/conventional_formulas.yaml`, atoms checked; the record keeps PubChem's), BHA one isomer
  (`structure_notes.yaml one_isomer`), fluorine is F2 (CID 24524), one- and two-atom records take no similarity edge.
  **Deferred:** monthly
  tranches (`../drugs-wing-deferred.csv`); the ~10k bulk canon, gated on `/dashboard`.

## Golden rules (do not break these)
1. **License firewall.** Never ingest a BLOCKED source (DrugBank, HMDB, FooDB, FlavorDB, Leffingwell, ChEMBL). Route
   every source attach through `sources/registry.py::assert_not_blocked()`. Foods/smell: hand-curated YAML, never FooDB.
2. **Label everything.** Every stored value gets a confidence via `transform/confidence.py` — `from_source` /
   `computed` / `inferred`. No exceptions.
3. **Descriptions are CC0 only.** Wikidata `schema:description`, never Wikipedia prose.
4. **Respect PubChem limits.** ≤5 req/s, ≤400/min. Use `sources/pubchem.py` (it throttles + caches). Raw responses
   are cached (resumable runs).
5. **Idempotent loads.** Upsert by natural key (`ON CONFLICT`); one `ingest_run`
   row per stage.
6. **THE SOURCE-LICENCE RULE (2026-10-23).** Every source has a licence class in
   `sources/registry.py`, and whether its values may be displayed is DERIVED from the class.
   A value reaches the snapshot only from a displayable source, and the export refuses
   (`transform/licence_gate.py`) if any value cites a source with no entry or one that may
   not be displayed. A new source, a new field or a new parser registers its source first.
   Classes: `public_domain`, `cc0`, `own`, `computed`; `cc_by`, `ogl`, `acknowledged` (displayed WITH the entry's
   `attribution` line); `restricted`, `non_commercial`, `share_alike` (never displayed); an unknown key is False.
   PubChem annotations are their depositors' content: each depositor is its own source, matched by its exact PUG-View
   `SourceName`; an unregistered depositor fails closed. The CC0 dataset takes only public-domain, CC0, own or computed values.

## Commands
**STANDING ORDER (Garrett, 2026-10-21): local servers and local runs use BLANKED database keys** unless the
step genuinely needs the live database (a migration, a deploy check). Blank them on the command itself:
`SUPABASE_URL= SUPABASE_SERVICE_KEY= SUPABASE_DB_URL= <command>` (the `.env`/`.env.local` files hold the live
keys). **Every session stops its own servers (by process id) and checks for leftovers before it closes:**
`lsof -nP -iTCP -sTCP:LISTEN | grep -E 'node|python'` must show nothing the session started.

**A build on this Mac is PINNED (2026-10-20): run `mfetl sync-inputs` first.** It downloads the exact inputs main was
built from (the Mac's `inputs-main`, or a GitHub run's `inputs-<fingerprint16>` artifact; fingerprint-checked); `mfetl all`
then reproduces main, fetching only what is genuinely new. Without the sync, a pinned export refuses. A pinned run never
expires a cache entry and keeps main's `refreshed` date. `MFETL_INPUTS=refresh` is a one-off local data refresh, never a
code build. **The build here is checked by running it twice: byte-identical, and no unexpected PubChem requests.**

**`source .venv/bin/activate` gives the WRONG python here** (no rdkit); call the venv's binaries:
```bash
./.venv/bin/python3 -m moleculefinder_etl.cli sync-inputs
./.venv/bin/python3 -m moleculefinder_etl.cli all       # = mfetl all
./.venv/bin/python3 -m pytest                           # offline tests must stay green
./.venv/bin/ruff check .
./.venv/bin/python3 -m moleculefinder_etl.cli migrate [--apply]
```
Fresh setup: `uv sync --frozen --extra dev` (no pip). After a run, `npm run sync-data` in the web.

## How it flows (disk-to-disk, resumable)
- `stage_seed` → `data/seed/canon.parquet` (marquee names→CID + curated CIDs + Wikidata notability, ranked by pageviews).
- `stage_fetch` → `data/seed/fetched.json` (batched properties + synonyms; PUG-View Toxicity/GHS into `data/raw_cache/`;
  DailyMed labels; the FDA UNII table).
- `stage_transform` → `data/seed/molecules.json` (`assemble.py`; the presence, claim and product-hold checks run here).
- `pipeline._preflight` (boards, comparisons, doors, drawing guard, data claims), then `stage_load` → Supabase upserts
  (**skips with no creds**), then `stage_export` → `data/snapshots/` (per-molecule JSON, index, boards, `featured.json`,
  `products.json`, `products_published.json`, `doors.json`, `compare_drawings.json`, `sources.json`, `meta.json`).
- `mfetl featured` (offline) rebuilds only `featured.json` to preview a seed edit; never moves meta.json.

## Deploying and the weekly loop
- **Pushes are held by default.** Commit locally as Trommsdorff / `291580674+Trommsdorff@users.noreply.github.com` (never a
  local identity override, no `Co-Authored-By` trailer); push only on Garrett's word. **ETL `main` first, then web `main`**,
  clear of the Mac's news slots (:50 past 01, 07, 13, 19 ET; check no `news.sh` runs) and of its Monday job.
  Before any publish, name every finished branch waiting to merge and ask whether it goes too.
- **The weekly refresh (the Mac job; it may publish on its own, that is authorised):** `mfetl all --target 10000` with the
  real keys, commits the refresh, copies `data/snapshots/` WHOLE into the web repo as ONE data PR, waits for `ci / verify`
  on that exact commit and squash-merges (the deploy), waits for Vercel's Production success. A failure (or a red check,
  named in the alarm) dispatches `mac-alarm.yml`: the refresh-failure issue and an email. Log
  `~/Library/Logs/MoleculeFinder/`. **`etl.yml`** does the same on GitHub, from its button only (no schedule; uv.lock
  frozen); `WEB_REPO_TOKEN` needs Contents, Pull requests, Actions: Read, Issues: RW. The news job alarms through
  `mac-alarm.yml` (label `news-failure`).
- **A run stopped or its PR held:** never re-run it or merge a held PR by hand (close and reopen the PR after a fix).
  Read the log or summary, find the input that moved, fix it on a branch.

## The guards in the weekly run (none may be weakened) and what a stop looks like
- **The snapshot guard** (`load/snapshot_guard.py`, before the export writes anything): a protected field may only regress
  if the input behind the new value was fetched live in this run (an existing LD50 going null, a QID changing). A summary
  reverting to "chemical compound" never passes, live or not. `MFETL_ALLOW_REGRESSION=1` overrides and logs each molecule,
  for a deliberate rule change only.
- **An LD50 a LIVE answer drops is held 7 days** (`transform/ld50_hold.py`, 2026-11-21): released on a live fetch 7+
  days after first seen gone; a cache hit never starts or releases a hold. `data/seed/ld50_held.json`; runbook section 10.
- **Wikidata text ages 7 days** (`transform/wikidata_age.py`, Garrett's ruling, trust run 8): a CHANGE to a Wikidata text
  field the site shows (description, label, aliases) ships only once the revision that introduced it is at least 7 days
  old; until then the shipped value stands. A brand-new molecule takes the current value; a reverted edit never ships.
  Held: the summary, `data/seed/wikidata_held.json`.
- **Titles are held** (`transform/title_hold.py`, 2026-12-08): a title or its parenthetical changes only by a seed
  decision (do-not-use, a ledger drop) or `title_changes.yaml`; else the published one (`data/seed/titles_shipped.json`)
  stands ("Titles held"). **A failed web check is not retried:** the week stops until a fix reaches main.
- **Product pages are held, not dropped** (`transform/products_hold.py`, gate hold): a product the SHIPPED snapshot has,
  whose row is still in `products.yaml`, and which this run would drop, is published again from what shipped, logged
  `held:`, in the run summary and `data/seed/products_held.json`. A product leaves ONLY by removing its row from
  `products.yaml`; then the web must list `/whats-in/<slug>` in `lib/gone.ts` (410). A held product that would fall under 3
  molecules refuses the run. The ledger `products_published.json` never shrinks.
- **Doors** (`transform/doors.py`, `pipeline._preflight`): every door's `requires:` fact must hold and every pinned line must
  match its `pin` (12 hex of sha256 over the whitespace-collapsed text); otherwise `DoorError` lists each problem and
  nothing is loaded or written. An edited line stops the build until the door is read again: replace its pin with "?" and
  run `scripts/door_pins.py` (it never overwrites a pin). Every `links` target must have a live page.
- **The drawing guard** (`transform/drawing_guard.py`, before the load and the export): every `structure_svg`, part layer,
  pair drawing and repeat unit is compared byte for byte with what shipped. Allowed: carried, a palette repaint, a new
  molecule/pair/unit, a key moved with a named input, a words-only seed change. Anything else stops the run:
  `DrawingChanged: refusing to export: N drawing(s) changed with nothing to explain it.`, one line per entry, **STOPPED (N)**
  at the top of the summary's Drawings section, no data PR, the site keeps last week's data. The only release valve,
  `MFETL_DRAWING_SEEDS_CHANGED=1`, is for a Mac build carrying a deliberate seed PATTERN change committed with its data;
  `etl.yml` never sets it (a test holds that). What to do: `docs/DRAWING-RECIPES.md` section 10.
- **Presence** (`transform/presence.py`, start of `stage_transform` and pytest): a bad mark stops the build (no mark on a
  seed row, a value outside the list, `formed` without `formed_when`, `none` without a reason, a dash or "inferred" in a
  note, a note over 160, two marks for one fact). **Never stops Monday:** a new unmarked Wikidata row exports
  `presence: null`, listed in `data/seed/presence_unmarked.json` and the run summary.
- **Claims** (`transform/claims.py`): `check_lines()` at the start of `stage_transform` and in pytest, `check_data_claims()`
  in `_preflight`. See the claim rule below.
- **The licence gate** (`transform/licence_gate.py`) at export; the pinned-input refusal (`inputs.verify`); the featured
  compiler (a failed compile writes nothing); `attach_descriptions` raises on a duplicate, short (<100) or dashed description.
- The Supabase load retries only the idempotent DELETE (3 attempts) on a dropped connection or gateway 429/5xx; **the 4
  inserts must never be retried**; a database error is never retried.

## Data rules
- **THE APPROVED-MEDICINE RULE (Garrett, 2026-10-18; read before any tranche).** A molecule qualifies when it holds a
  **CURRENT marketing authorisation for human use** from the **FDA, the MHRA, the EMA, or the national regulator of any
  single EU member state. One national licence is enough** (an FDA OTC monograph counts). It applies the same way to new
  rows and to pages already live. Rows that fail go to `sources/seeds/deferred_rows.csv` (held for good,
  `tests/test_deferred_rows.py`); rows let in under a ruling carry their basis in `sources/seeds/approvals.yaml`.
  **Phenibut and flunitrazepam stay** (and phenazopyridine, 2026-11-28, sold unapproved): ruled exceptions, approvals.yaml
  `exception:` (phenibut's line names Latvia). Do not raise them again. No recreational-drug row, ever (Garrett, 2026-10-18).
  A live page removed under the rule answers 410 (web `lib/gone.ts`).
- **A label ingredient is matched to a molecule by CODE only (UNII), never by name** (Garrett's ruling, trust run 3: fix
  the matching, never soften the line). A molecule shown as "not yet" that is one: add the code to
  `unii_aliases.yaml` (a form) or `substances` (the molecule's own code), never a name rule; a chemically altered
  material is never a form.
- **Product pages:** URL `/whats-in/<product>` (never `/in/`); a page exists only when MF holds THREE OR MORE of its
  molecules (a gate, not a quota); a DailyMed label must be a label for people; the brand owner's label, never a
  repackager's. `products.yaml` is HAND-MAINTAINED; `scripts/draft_products.py` drafts rows and never writes the seed.
- **Structure drawings: nothing redraws a shipped structure.** A drawing is a stored artifact keyed by
  `structures.svg_key()` (SMILES + `RECIPE_VERSION`) and carried byte for byte; a live drawing changes only by a repaint
  (colours only) or a deliberate `RECIPE_VERSION` bump. The palette's fingerprint is pinned to the recipe version. CPK
  colours: the ten brief hues exactly, every other element Jmol's colour tuned into their band by one rule
  (`structures.tuned`), no per-element exceptions (Garrett, 2026-10-25: "keep it as is"). Parts are SMARTS rules
  (`structure_parts.yaml`), never atom numbers; never an unlabelled part.
- **Names and titles:** a name goes in a title only when the record carries it (no hand seed of names for titles).
  `title_synonym` is never used when the title has a parenthesis; `synonym_do_not_use.yaml` lists names the parenthetical
  never uses (a test fails any committed title using one). Short answers' other names come only from curated `brands` and
  `wikidata_names`, never raw PubChem synonyms. A pair's `names` parenthetical must be a name the record carries, not
  the title, and appear in the answer line.
- **LD50:** `toxicity.primary_ld50` is the one LD50 (oral rat, oral mouse, any oral, then the lowest by another route);
  the boards take it only when oral (`leaderboards.ORAL_ONLY`). A limit is not a value (`ld50_qualifier`, 2026-11-15).
- **Descriptions:** every record gets a unique 100-200 character description; every new family slug needs an entry in
  `description_phrases.yaml`.
- **Determinism:** `mfetl all` twice from the same inputs is byte-identical (`tests/test_determinism.py`). No timestamps on
  committed records; freshness lives in gitignored `data/seed/freshness.json`. The molecule of the week is keyed to the
  snapshot's `refreshed` date, never a clock.
- **Dataset:** a version reaches Zenodo only by `mfetl zenodo`, which records its DOI (never by hand). Runbook:
  `docs/MAC-WEEKLY-REFRESH.md` section 8. Lessons' text CC BY 4.0; descriptions and curated data CC0.
- **News:** names only in public; every match's headline, outlet, link and query go to the private `molecule_news_match`.
  Matching is exact on names, a miss before a wrong match; never the raw PubChem synonyms.
- **IndexNow ignore list:** a new field no page renders goes on the web's ignore list, with a test.

## Copy rules
- No em or en dash. No advice and no dosing. A door answers "what is in it and how does it work", never "is it bad for you".
- **THE CLAIM RULE.** "only", "first", "most", "leading", "largest", "world's", "never", "always" need an entry in
  `sources/seeds/claims_allowed.yaml` (words, basis `data`/`science`/`history`/`ordinary`/`held`, why, and `line`, 12 hex of
  sha256 over the whitespace-collapsed text). A claim about how common something is, what people do or a health outcome is
  rewritten or loses the word; a rewrite stays as interesting as the line it replaces (a specific true fact, never a list
  of where the molecule occurs). To add or edit such a line: check the claim, then write or update its entry.
- **The completeness rule:** a curated list never claims to be every molecule in something.
- **A title or description changes only by a brief; the frozen-text check compares every build with the last release.** An LD50 shows its chemical form: "pure <the record>", or the source's form; a record that is not what an
  animal is dosed with (`seeds/ld50_forms.yaml`) shows a value only with its source's form (release A).

## Supabase / DB
- Creds in gitignored `.env`: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_DB_URL` (session pooler, for migrations only).
  Project ref `nzhhjdbgogfidjrsuqiv`. It powers only `/api/e`, `/dashboard` and the news feed.
- **DDL/migrations run from this Mac with `mfetl migrate` (lists pending) / `--apply`. NEVER ask Garrett to paste SQL into
  the Supabase dashboard.** Each migration grants explicitly by name (`tests/test_migration_grants.py`); `event` and
  `ingest_run` stay unreadable to anon. Needs the `db` extra (psycopg).
- **Never `source` or `.` the `.env` in a shell** (its unquoted password breaks parsing and the error prints it); read it with
  python-dotenv. Password rotation: Garrett's one dashboard step, then `scripts/set_db_password_from_clipboard.py`.

## Working on this Mac
- `data/raw_cache` holds the inputs; `sync-inputs` swaps the artifact in (one cache, never a second copy).
- PubChem: read `SMILES` + `ConnectivitySMILES`; batched POSTs take ONE comma-separated `cid=1,2,3`.

## Where things live
- `moleculefinder_etl/`: `cli.py`, `pipeline.py`, `inputs.py`, `migrate.py`, `news.py`, `dataset.py`; `sources/`
  (`registry.py`, the fetchers, `seeds/`); `transform/` (`assemble.py`, `structures.py`,
  `drawings.py`, `drawing_guard.py`, `doors.py`, `presence.py`, `claims.py`, `products.py`, `products_hold.py`,
  `wikidata_age.py`, `licence_gate.py`, `toxicity.py`, `relationships.py`); `load/` (`snapshot_guard.py`, the loaders).
- **Seeds** (`moleculefinder_etl/sources/seeds/`): `scope_b_core.csv`, `deferred_rows.csv`, `approvals.yaml`,
  `licences*.yaml`, `products.yaml`, `product_pairs.yaml`, `comparisons.yaml`, `why_it_matters.yaml`, `food_hubs.yaml`,
  `worlds.yaml`, `featured.yaml`, `claims_allowed.yaml`, `structure_parts.yaml`, `compare_drawings.yaml`,
  `repeat_units.yaml`, `presence_wikidata.yaml`, `unii_aliases.yaml`, `synonym_do_not_use.yaml`, `doors/`.
- **Recipes:** `docs/DRAWING-RECIPES.md` (the drawing engine, parts, pairs, the guard; section 10 is what to do on a stop).
- **Scripts:** `scripts/door_pins.py`, `draft_products.py`, the review-page generators (`scripts/*_review.py`, writing
  into the web's `docs/design/`), `scripts/mac/` (the Mac jobs).
- `supabase/migrations/`; `tests/`; `.github/workflows/` (`etl.yml`, `mac-alarm.yml`, `news.yml`, `migrations.yml`, `watchdog.yml`).

## More
- `HISTORY.md`: every run record, newest first (the CLAUDE.md before 2026-11-14 at its foot).
- `../CLAUDE.md` (standing rules for both repos), `../HISTORY.md`, `../BUILD-PLAN-everyday-chemistry-2026-11.md`.
- GitHub `Trommsdorff/moleculefinder-etl` (public).
