# Briefs and publishing on the Mac mini (AUTOMATION-1, 2026-12-15)

Garrett, 2026-12-13 (TRAFFIC-BOARD 22:00): Cowork starts briefs on the mini itself through a watched folder, pushes to
ETL main and web main included, **"Max 1 per day for now"**. He no longer carries prompts into Claude Code and reports
back out. Brief: `../AUTOMATION-1-BRIEF-RUNNER-PROMPT.md`. Two pieces:

- **The brief runner** (`moleculefinder_etl/review/briefs.py`, launchd `com.137finder.moleculefinder.brief-runner`, daily
  20:07 Eastern): takes ONE brief Cowork wrote into the inbox and runs ONE boxed Claude Code session on it.
- **The publish gate** (`moleculefinder_etl/review/publish.py`): plain code, no agent. It decides whether a finished
  branch pair (a brief's, or the fix agent's, `MAC-TRUST-REVIEWS.md` section 11) is published, held for a person or
  blocked, publishes it, watches the deploy smoke and reverts on a failure. **No session ever pushes.**

Tests: `tests/test_review_publish.py` (every HELD and BLOCKED reason, each proved to fail on a gate without its rule),
`tests/test_briefs.py` (the runner, the fix agent's hand-off, what Cowork reads), `tests/test_mac_trust.py`.

## 1. The folder: `~/137/moleculefinder/briefs/`

| Path | What |
|---|---|
| `inbox/` | Cowork writes ONE brief file here (Markdown, with the header below). **Nothing else starts a brief.** |
| `running/` | the brief while its session runs (a file left here by a runner that died is finished as BLOCKED, never resumed) |
| `done/` | `<name>.md` (the brief), `<name>-REPORT.md`, `<name>-CHANGES.md`, `<name>-GATE.md` and `.json` (the gate's record), `<name>-box-proof.json`; for a held or blocked branch `<name>-etl.bundle`/`-web.bundle` and `<name>-ACCEPT.md` |
| `STOP` | while it exists: the runner starts nothing, the gate publishes nothing, the fix agent's branches fall back to the paste. The weekly refresh and the reviews are unaffected. The gate writes it itself after a revert. **A person removes it.** |
| `publish-ledger.json` | every unattended publish (briefs and fixes together), written BEFORE the push: the one-a-day count |
| `runner-state.json` | the day the runner last started a brief (one start a day) |

## 2. The brief's header (the first lines of the file, exactly this shape)

    ---
    name: release-c-2026-12              # 3-60 characters, a-z, 0-9, hyphens; the branches are brief-<name>
    model: opus                          # opus (the default), sonnet, haiku, fable, or a claude-... model id
    effort: high                         # optional: low, medium, high, xhigh, max
    titles_descriptions_limit: 12        # REQUIRED: how many titles and descriptions it may change (0 if none)
    pages:                               # the pages it adds or removes, each with the date of the ruling that allows it
      - add: /in/carbamates
        ruling: 2026-12-14
      - remove: /m/amobarbital
        ruling: 2026-11-28
    spend_cap_usd: 25                    # optional (default 25, at most 100), API-equivalent dollars
    ---
    # Brief: <title>                     (the first "# " line is the brief's title in the emails)

    <the brief, numbered lines>

Check one before it goes in: `./.venv/bin/python3 -m moleculefinder_etl.review.briefs --check-header <file>` (prints
the header read, or `NOT VALID:` and every problem). An invalid header is BLOCKED at once, with an ACTION email, and
costs nothing. **The session's changes file cites the brief's line numbers**, so a brief is written as numbered items.

## 3. The runner, step by step

1. **20:07 Eastern** (after the 19:50 news slot's quiet), through `scripts/mac/trust-review.sh briefs` (the shared Mac
   script: it waits while the weekly refresh, the news job, any review, the checker or the fix agent runs; never for
   another site's jobs, which run beside it on the same Claude login, Garrett 2026-12-24). An empty inbox ends there (seconds, no cost). `briefs/STOP` ends there.
2. **One a day:** if a brief already started today (Eastern), the next waits for tomorrow. **The oldest file first.**
3. **Quiet** (the gate's rule 6, section 4): it waits, spending nothing, until 22:00 (`LAST_START`); still not quiet:
   DID NOT START, the brief stays in the inbox, the heartbeat `trust-reports/briefs-last-run.json` says why. A Claude
   Code session open in `~/137/moleculefinder` holds it only while that session is **working** (section 4a); an idle,
   finished one does not (brief PASTED-1 line 6, 2026-12-20). **When a working session is among the reasons at 22:00**
   (PASTED-1 line 7), an ACTION email "MoleculeFinder ACTION <date>: brief <name> did not start" names the session's
   pid and folder and what keeps it counted (a child process, with its command, or the last write, with its time and
   file), and asks him to close it if it is finished; the heartbeat carries the same (`sessions`), and COWORK-TODAY says
   "The brief <name> did not start: a Claude Code session was still working at 22:00 (pid ..., ...)". Any other reason
   at 22:00 sends nothing, as before (the heartbeat, and COWORK-TODAY's "The brief runner did not start").
4. **Main first** (HOUSEKEEPING-1, 2026-12-17): the runner clones GitHub's `main` (`<date>-main-suite/` in the work
   folder) and runs the whole ETL suite on it, after `sync-inputs` (a copy of the weekly job's read-only `inputs-main`;
   when it refuses, the email and the heartbeat name the first files that differ: `MAC-WEEKLY-REFRESH.md` section 6a). **Main red, or not checkable: no session starts**, the
   brief stays in the inbox, **today's one start is not used**, the heartbeat says `BLOCKED` with the failing tests, and
   an ACTION email ("brief <name> BLOCKED (main is red)") names them. **The failing tests' full output** (the commit, every assertion message, the last 200
   lines) is kept in `trust-reports/main-suite-<date>.txt`; the heartbeat (`main.output_file`), the email and
   COWORK-TODAY name it (PASTED-7, 2026-12-27). Main must be fixed first; the brief runs the next
   evening on its own. (2026-12-16: release C's session went green on a main whose date test had expired that day.)
5. **The start email:** "MoleculeFinder brief: started <name>" (two lines: the brief's title, where the report will be).
6. **Preparing** (outside the box, `~/Library/Application Support/MoleculeFinder/brief-work/<date>-<name>/`): fresh
   clones of both repositories' GitHub `main` on `brief-<name>` (no local main); the Python (`brief-venv`, uv.lock);
   `sync-inputs` and a warm pinned build (it must reproduce main's snapshot); the web's packages; main's web build and
   its frozen strings; the checks (`checks.sh`, the fix agent's, in **brief mode**: a frozen string that differs is
   listed in `checks/frozen-diff.md`, not failed; a drawing that changes is listed as what the gate will hold; a
   British spelling on a built page fails `checks.sh web`, every one in `checks/spelling.json`: the gate's rule 8).
7. **The box proof** (`fix.prove_box`, about $0.25): a short session tries every forbidden thing once; any check failing
   and the real session never starts (BLOCKED).
8. **The session:** `claude -p` in the fix agent's box (`fix.command`: `dontAsk`, an allowlist of exact commands, the
   deny list, `--restricted`, `--safe-mode`, the macOS sandbox: no network but localhost, nothing written outside its
   folder, no key in its environment), the header's model and effort, `--max-budget-usd` the header's cap, **3 hours**
   (`TIME_LIMIT_S`). The files it may not change are the gate's protected list (section 5). Its instructions:
   `prompts/brief-session.md`. **Over the time or the spend cap: BLOCKED, whatever it wrote.** So is a session the
   Claude usage limit stops (every job and site shares one allowance): the report and the email say so, in the box
   proof too.
9. **It must write** `REPORT.md` (first line `STATUS: READY`, `STATUS: NEEDS A RULING` or `STATUS: BLOCKED`; then
   `Changed:` and `Look at:` lines) and `CHANGES.md` (one line per frozen-string difference, `- <page> <kind> (brief line
   N): before -> after`, then every other change in plain words). The runner copies both into `done/`.
10. **The job's own look** at the branches (`fix.branch_audit`: HEAD, `origin/main` unmoved, every commit by Trommsdorff
   with no co-author trailer). READY goes to the gate; NEEDS A RULING is HELD (no gate); anything else BLOCKED.
11. **The verdict:** the report's first line is rewritten to `STATUS: DEPLOYED`, `HELD`, `BLOCKED` or `REVERTED`, the
    gate's reasons beneath (`Gate: ...`), then `Session said: <its own first line>` and the rest of its report. A held or
    blocked branch with commits is kept as bundles with `<name>-ACCEPT.md`: **Garrett can still publish it by pasting
    "Read /Users/garrettpoe/137/moleculefinder/briefs/done/<name>-ACCEPT.md and follow it exactly."** The runner then
    rewrites `trust-reports/COWORK-TODAY.md` (a STOP file; any brief finished as DEPLOYED, HELD, BLOCKED or REVERTED; a
    brief waiting in the inbox over two days; the runner not able to run).
12. **The emails** (the morning email's sender, Resend): DEPLOYED is "MoleculeFinder brief: DEPLOYED <name>", two
    lines ("Changed: ..." and "Look at: <the live address>"). HELD, BLOCKED and REVERTED are "MoleculeFinder ACTION
    <date>: brief <name> <verdict>" with the reason and **what is asked of him in one sentence** (HELD: the line to
    paste; BLOCKED: nothing, Cowork rewrites the brief; REVERTED: remove `briefs/STOP` once Cowork has said what failed).
13. **Cleaning up** (HOUSEKEEPING-1): when a brief ends, whatever its verdict, every build output in its work folder
    (`.next`, `.lighthouseci`, and `out` beside a `next.config.*`) is deleted (`briefs.clear_build_output`; the heartbeat
    lists them under `build_output_deleted`), then the packages and the Python as before.

## 4. The publish gate: what it checks, and how it decides

It works in its own folder (`gate-work/`): fresh clones of GitHub's `main`, the candidate's branches fetched beside
them, each merged `--no-ff` onto `main`. **It checks the merge, which is exactly what it would push.** A branch that does
not merge cleanly is BLOCKED.

| # | Rule | Fails as |
|---|---|---|
| 1 | It reruns, itself, on the merge: `sync-inputs`; the ETL suite; ruff at most main's count; `mfetl all` twice, byte-identical, the build leaving the commit clean, 0 PubChem POSTs; `weekly-refresh.sh --dry-run --ref <the merge>` to `DRY RUN complete`; the web's CI sequence as CI runs it (`rm -rf .next`, verify-snapshot, typecheck, `npm test`, build, `npm test`); the web's snapshot equal to the ETL's. **The session's word counts for nothing.** | BLOCKED |
| 2 | The drawing guard against main lists nothing (`fix_checks.drawing_changes` on the merge's committed snapshot): a new, changed or removed drawing, part layer, pair drawing or repeat unit, a molecule added or removed. | HELD |
| 3 | Every frozen string (main's own `extract` from `scripts/frozen-text.mjs`, run on main's build and the merge's) that differs is in `CHANGES.md` as `- <page> <kind> (brief line N)`, N a non-blank line of the brief; the titles and descriptions changed (a title counts its og:title once; a description its OpenGraph and Twitter copies) are at most the header's limit. A fix's limit is 0. | HELD |
| 4 | The pages added and removed (the merge's built sitemap against production's live one) are exactly the header's, each with a ruling date not in the future. A declared page the build does not add or remove is HELD too. | HELD |
| 5 | No protected file changed (`publish.PROTECTED`, section 5); no hold removed or shortened in `fix_holds.yaml` (one added or extended is allowed); no test deleted. Every commit by the global identity with no co-author trailer (else BLOCKED). | HELD |
| 6 | **Quiet:** no weekly refresh, news job, review, checker, fix agent, brief runner or other gate running; no Claude Code session **working** in `~/137/moleculefinder` (section 4a: an open session that is idle and finished is not a reason); not within 15 minutes of a news slot (01:50, 07:50, 13:50, 19:50); not from Sunday 23:00 until Monday's refresh has succeeded; no open "FAILED" alarm issue by github-actions on either repository; both of the Mac's mains level with GitHub. **It waits, never forces** (up to 8 hours for a brief, to 19:30 for a fix); still not quiet: HELD with why. The dry run (it holds the weekly lock for ~40 min, and the news job steps aside for that lock) waits for a window that ends before the next slot. | waits, then HELD |
| 7 | **One unattended publish per calendar day (Eastern), briefs and fixes together** (`publish-ledger.json`, written before the push). A second waits for tomorrow (a wait that crosses midnight publishes after it). `briefs/STOP` halts it. | waits, then HELD |
| 8 | **American spelling on every built page** (brief PASTED-1 line 8, 2026-12-20): every page of the merge's web build (`.next/server/app/**/*.html`) is read the way the reader walk reads a page (`walk.html_probe`, plus the text a reader opens by hand), and a British form of the one word list (`moleculefinder_etl/spelling.py`, which `tests/test_american_spelling.py` reads) outside the keep rules (`review/spelling.py`: quoted and label words, the "Also called" and "Also sold as" lines, the snapshot's names and brands, the registry's source titles, a Wikidata description) holds the publish. The reason reads `a British spelling on a built page (brief PASTED-1 line 8): <page>: "<word>", ... (in "<the words around it>")`, one per page for ten pages, then `a British spelling on N more built page(s)`; every finding is in the gate's JSON (`spelling`). No built page read: BLOCKED. By hand: `./.venv/bin/python3 -m moleculefinder_etl.review.spelling --app <web>/.next/server/app --snapshot <web>/data/snapshots`. | HELD |

`mfetl review publish --quiet-now` prints every reason rules 6 and 7 give right now.

### 4a. An open Claude Code session: working or idle (brief PASTED-1 line 6, 2026-12-20)

A session is found as before: `pgrep -x claude`, then each one's folder (`lsof -d cwd`); only one whose folder is
`~/137/moleculefinder` or inside it is looked at (`publish.session_reasons`). It is a reason to wait only while it is
**working**, which is either of:

- **It has a child process that is work** (`publish.session_children`, from one `ps -o pid=,ppid=,command= -A`). Claude
  Code runs every command it is given, in the foreground or the background, as its own child, and keeps a
  `caffeinate -i -t 300` while a turn is running. It also keeps, for its whole life, git's file watcher
  (`git ... fsmonitor--daemon run` under a `/bin/sh -c exec 3<&0; ...` wrapper), which is not work and does not count
  (`SESSION_HELPERS`). Seen on the mini on 2026-12-20: sessions idle for 13 hours and for a day had only those
  watchers. Any other child counts (the safe way): the 22:00 email names its command, and a new kind of helper is added
  to `SESSION_HELPERS` by a ruling.
- **Something under `~/137/moleculefinder` was written less than 2 hours ago** (`SESSION_IDLE_S`; `publish.last_write`,
  a walk of the whole folder, files and folders, under a second on the mini). Not read: every `.git` folder (the
  gate's own quiet check fetches GitHub's main into both repositories every minute, and Claude Code's file watcher
  writes there), `briefs/` and `trust-reports/` at the top (the jobs, the gate, the runner and Cowork write those) and
  Finder's `.DS_Store`. `node_modules`, `.next` and the rest are read: a write there is a write. A walk that takes over
  30 seconds (`SESSION_SCAN_S`) or a process list that cannot be read counts as working.

Otherwise the session is **idle** and is not a reason. Exactly 2 hours since the last write is idle. The clock is the
gate's own (`publish._now`), so the moved clock (section 7) moves it; the tests are in `tests/test_review_publish.py`
and `tests/test_briefs.py`.

**Publishing:** ETL `main` first (a fast-forward push of the merge, confirmed with `git ls-remote`), then web `main` if
the web changed (a deploy). `main` moved since the checks: nothing is pushed (BLOCKED). Then it waits for Vercel's
production deployment of that commit (30 min) and the deploy smoke on it (`smoke.yml`, 15 min to start, 30 to finish).
Smoke green: **DEPLOYED** (IndexNow runs from the smoke, as for every deploy). An ETL-only change is DEPLOYED with no
deploy (the site changes when a web deploy carries it).

**The rollback, armed (no Vercel token):** the deployment failed, the smoke FAILED, or it DID NOT START (no run, or a
startup failure): the gate pushes `git revert -m 1` of its own merge as a new commit (never a force-push), web first,
then the ETL (so Monday's refresh does not ship it again), waits for the revert's deployment and smoke, opens the alarm
issue "MoleculeFinder unattended publish FAILED" (mac-alarm.yml, label `publish-failure`, which emails Garrett) and
writes `briefs/STOP`. Verdict **REVERTED**. Nothing publishes unattended again until a person has looked and removed
STOP (and the open alarm issue alone also holds every publish). The token method (web `docs/deploy-rollback.md`) stays
unbuilt.

The gate commits as the global identity (Trommsdorff), never with a co-author trailer; it never runs `mfetl migrate` and
holds no database key (every step's keys are blank). `--no-push` (a rehearsal) runs every check and says each publishing
step it would take; it pushes, writes and counts nothing.

## 5. The protected files (`publish.PROTECTED`; a change is HELD)

- **ETL:** every module in `moleculefinder_etl/review/` (this gate, the runner, the fix agent's box and checks, the trust
  reviews) and the reviews' allowlists (`drawings_rulings.yaml`, `facts_differences.yaml`, `walk_rules.yaml`,
  `pitched_numbers.yaml`, `pitched/`); `prompts/`; the gate's, the runner's and the fix agent's tests, the moved clock
  and its guard (`tests/conftest.py`, `tests/test_moved_clock.py`); the weekly guards
  (`scripts/mac/`, `drawing_guard.py`, `snapshot_guard.py`, `title_hold.py`, `products_hold.py`, `wikidata_age.py`,
  `ld50_hold.py`, `doors.py`, `presence.py`, `claims.py`, `inputs.py`); rule 8's word list
  (`moleculefinder_etl/spelling.py`, brief PASTED-1 line 8: a keep added is a person's call); the source-licence rule (`sources/registry.py`,
  `licences*.yaml`, `licence_gate.py`); the dataset (`dataset.py`, `dataset_published.yaml`: a raised release publishes
  to Zenodo); the database (`supabase/`, `migrate.py`, `load/`, `news.py`); `.github/`, `uv.lock`, `pyproject.toml`.
- **Web:** `.github/`, `vercel.json`; the smoke's checking code (`scripts/deploy-smoke.mjs` and its two tests; **its table
  of expected answers, `scripts/deploy-smoke.config.mjs`, may change**); IndexNow (`scripts/indexnow*` and its tests);
  the legal pages (`app/legal/`); `app/api/`, `app/dashboard/`, `lib/news.ts`; `lib/sources.test.ts`; `package.json`,
  `package-lock.json`.
- `fix_holds.yaml` is read rule by rule instead: a hold may be added or extended, never removed, shortened or rematched.

## 6. What one brief costs

- **Claude usage** (Garrett's Claude Code subscription on the mini, never an API key): the box proof (about $0.25
  API-equivalent) and one session up to the header's spend cap (default $25; the harness stops it there, BLOCKED). The
  rehearsal's numbers are in `../AUTOMATION-1-REPORT.md`.
- **The Mac:** preparing (~20 min), the session (up to 3 h), the gate (~1 h of builds and checks, plus the ~40 min dry
  run). The runner's job is allowed 22 hours (`JOB_LIMIT_S`) and the gate starts no wait it could not finish inside it.
- **GitHub Actions minutes:** a publish is a push like any other: the web's `ci.yml` and `smoke.yml` (the private
  repository's shared 2,000 free minutes, a few minutes a publish) and the ETL's checks (public, free).
- **Disk:** the work folders keep their clones 8 days; builds and `node_modules` are deleted after each run.

## 7. By hand

    ./.venv/bin/python3 -m moleculefinder_etl.review.briefs --check-header <file>      # is a brief's header valid?
    ./.venv/bin/python3 -m moleculefinder_etl.review.briefs --prove                    # prove the session's box (~$0.25)
    ./.venv/bin/python3 -m moleculefinder_etl.review.publish --quiet-now               # rules 6 and 7, now
    ./.venv/bin/python3 -m moleculefinder_etl.review.publish --resubmit <name>         # a finished brief, again
    scripts/mac/trust-review.sh briefs --no-wait --no-push --no-mail --no-cowork       # a rehearsal of the next brief

**Resubmitting a finished brief** (HOUSEKEEPING-1, 2026-12-17): a brief that ended HELD or BLOCKED for a reason now
fixed on `main` goes through the same gate again from its bundles in `done/` (`<name>-etl.bundle`, `<name>-web.bundle`),
its own brief, header and `CHANGES.md`, merged onto today's `main` with every rule rerun (quiet, one publish a day, the
smoke and the revert). Its report gets the new verdict on top and keeps the earlier one beneath; the runner's emails go
out. Refused: a brief already published (its `GATE.json` or the ledger), one with no bundle, a header no longer valid.
`--no-push` rehearses it. Run it from a person's command (a session the brief or Garrett asked), never from the runner;
it waits up to the gate's own limits for quiet, so start it in the background. The ACCEPT file stays the fallback.

**The suite, one command** (PASTED-4, 2026-12-22): in `moleculefinder-etl/`,

    uv sync --frozen --extra dev --extra walk          # once, and after uv.lock moves: the runner's and the gate's extras
    ./.venv/bin/python3 -m moleculefinder_etl.cli sync-inputs
    ./.venv/bin/python3 -m pytest

That is what the runner runs on GitHub's `main` (section 3, step 4) and the gate on the merge (rule 1), so a pasted session
runs the same. **On the Mac a run without the browser tests is red:** `test_on_the_mac_the_browser_tests_run`
(`tests/test_review_walk.py`) fails when the Python has no Playwright (the `walk` extra) or no browser is found, whoever
started the run. It is a test and not a wrapper script because every way of starting the suite runs it, and nobody has to
remember it. The box's `checks.sh etl` leaves out the tests that start a browser by name (`fix_checks.SANDBOX_DESELECT`); the
gate runs them.

**Moved clocks** (HOUSEKEEPING-1): `MFETL_TEST_CLOCK=tomorrow|+40d|monday-0330|<ISO time> ./.venv/bin/python3 -m pytest`
runs the suite with the clock moved (`tests/conftest.py`, time-machine; files written during the run carry the moved
time). `tests/test_moved_clock.py` runs the runner's, gate's and fix agent's tests under all three in every suite run, so
a test that reads today's date without setting it fails the day it is written, not weeks later.

A rehearsal can take a separate folder (`--briefs <dir> --out <dir>`) so it touches neither the real inbox's one-a-day
state nor what Cowork reads.

## 8. What it cannot do (say so in a brief, or it ends NEEDS A RULING)

- **The box has no network.** A brief that needs a new input from upstream (a DailyMed label not in main's inputs, a
  new molecule's PubChem record, a Wikidata read) cannot be done unattended; the session reports NEEDS A RULING and a
  person runs that part (the ACCEPT file's way).
- It cannot change a protected file; a brief that needs one is HELD for Garrett.
- It never pushes a branch other than `main` through the gate's merge, never runs a migration, never publishes the
  dataset, never touches a key.

## 9. Turning it off, and changing it

- **A pause:** create `~/137/moleculefinder/briefs/STOP` (any text: the first line is the reason). Remove it to resume.
- **Off:** `launchctl bootout gui/$(id -u)/com.137finder.moleculefinder.brief-runner` and remove
  `~/Library/LaunchAgents/com.137finder.moleculefinder.brief-runner.plist`. The fix agent keeps using the gate; STOP
  stops that too.
- **Install** (done 2026-12-15): `cp scripts/mac/com.137finder.moleculefinder.brief-runner.plist ~/Library/LaunchAgents/`
  then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.137finder.moleculefinder.brief-runner.plist`.
- **Garrett rules on any change** to the limits (`briefs.py`: `TIME_LIMIT_S`, `DEFAULT_CAP_USD`, `LAST_START`;
  `publish.py`: `MAX_WAIT_S`, the quiet rules (`SESSION_IDLE_S`, `SESSION_HELPERS` among them), one a day), the box, the protected list or the instructions. A change is
  a commit on a branch, the tests, then the push; the job runs GitHub's `main`, and every one of these files is itself
  protected, so no brief can change them unattended.
