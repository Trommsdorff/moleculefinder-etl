#!/bin/bash
# MoleculeFinder's trust reviews on Garrett's Mac mini, one script for each review (plan ../TRUST-REVIEWS-PLAN.md).
# Runbook: docs/MAC-TRUST-REVIEWS.md. The first argument names the review:
#   drawings  review 3, drawing truth (2026-11-27; brief ../TRUST-2-DRAWING-TRUTH-PROMPT.md), daily 06:30 Eastern
#   facts     review 2, one fact on every surface (2026-11-27; brief ../TRUST-3-ONE-FACT-PROMPT.md), daily 06:45
#             Eastern; on Tuesdays it reads every sitemap address
#   findings  review 5, findings arithmetic (2026-11-28; brief ../TRUST-4-FINDINGS-ARITHMETIC-PROMPT.md), daily 06:55
#             Eastern: every findings address, its CSV and JSON, every label page it links, recomputed from the labels
#   sources   review 4, the source check (2026-11-28; brief ../TRUST-5-SOURCE-CHECK-PROMPT.md), daily 08:15 Eastern, after
#             the 07:50 news job: every source a page cites still says it (DailyMed, Drugs@FDA, the EMA, PubChem,
#             Wikidata, the dataset's mirrors, the door photographs); on Tuesdays everything. Its requests to those
#             sources are its own, paced per host, one per address, within a per-run budget per host
#   walk      review 6, the reader walk (2026-11-28; brief ../TRUST-6-READER-WALK-PROMPT.md), daily 07:05 Eastern (about
#             6 minutes; its own budget stops it by 07:30, before the 07:50 news slot) and Tuesdays 09:00 (the larger
#             read, its own budget ends it inside the hour): live pages in a headless browser (the Mac's Brave, through
#             Playwright) at 375 and 1280 px, with every event and analytics request answered inside the browser and
#             never sent; screenshots in trust-reports/walk-shots/<date>/ (8 days kept, the job clears older ones).
#             Its Python is its own environment (walk-venv, the lock's `walk` extra), never the weekly job's
#   mail      trust step 4, the one morning email (2026-11-29; brief ../TRUST-7-MORNING-EMAIL-PROMPT.md), 08:45 Eastern daily
#             and 09:50 on Tuesdays (after the walk's larger read and the source check's full read): reads the other
#             reviews' heartbeats and reports and QUEUE.md, and sends ONE email through Resend. It does NOT wait for the
#             weekly refresh or the news job (it only reads text files; a refresh still running is reported as such). The
#             key (RESEND_API_KEY) and the recipient are read from the interactive repository's gitignored .env by this
#             step alone; no key, or Resend refusing, writes NOT SENT and the email's text into trust-reports/, exit 0
#   chemistry review 7, the weekly chemistry read (2026-11-29; brief ../TRUST-8-CHEMISTRY-READ-PROMPT.md), Tuesdays 10:30
#             Eastern (after the walk's larger read and the 09:50 email): ONE boxed headless Claude Code session (claude -p,
#             model opus, tools Read and Edit on its own folder only, no shell, no network, 45 minutes, a turn limit) reads
#             about 40 pages with their records and pictures and returns only what is wrong; the box is proved by a short
#             session before every real one. It waits (spending nothing) while the weekly refresh, the news job or another
#             review runs, up to two hours, then records DID NOT RUN. Its Python is the walk's (Playwright, for pages the
#             walk has not read this week and for the drawings). It costs Garrett's Claude usage (docs section 10)
#   fix       review 8, the fix agent (2026-11-30; brief ../TRUST-9-FIX-AGENT-PROMPT.md), daily 12:30 Eastern: a gate in
#             plain code reads QUEUE.md; on a day with nothing it may fix it writes "nothing to fix" and stops (no agent, no
#             cost). With work it waits for a window clear of the news slots (in practice 14:05, after the 13:50 slot),
#             makes fresh clones of both repositories in its own folder, proves its box, and starts ONE boxed headless
#             Claude Code session (model opus, 2 hours, a turn limit) that fixes on its own branch. The session never
#             pushes, merges or deploys: a ready branch goes to the publish gate (review/publish.py, AUTOMATION-1), and
#             to Garrett as bundles and an ACCEPT brief only when the gate holds it (docs section 11)
#   briefs    the brief runner (2026-12-15; brief ../AUTOMATION-1-BRIEF-RUNNER-PROMPT.md), daily 10:07, 14:07 and 20:07
#             Eastern (each after a news slot; PASTED-9): the oldest brief Cowork wrote into
#             ~/137/moleculefinder/briefs/inbox/, up to three a day, one after another, when the Mac is quiet; ONE boxed headless Claude Code session (the fix agent's box, 3 hours, the brief's spend cap)
#             builds it on its own branches; a READY branch goes to the publish gate (review/publish.py), which reruns every
#             check itself and publishes (three a day, briefs and fixes together), or holds it for Garrett. briefs/STOP
#             halts it. It runs from its own clone (briefs-checkout), which no other job replaces while it works; when a
#             brief ends and another waits, it exits 4 and this script starts again, on main as it is then. Runbook docs/MAC-BRIEFS-AND-PUBLISHING.md
#   checker   the chemistry checker (2026-12-06; brief ../TRUST-11A-AUTOMATION-PROMPT.md), daily 11:50 Eastern, after the
#             chemistry read and before the fix gate: on a day the queue holds a chemistry line with no verdict, ONE boxed
#             headless Claude Code session (model opus, tools Read, Edit and WebFetch to the allowed sources only, 25
#             minutes, a cost cap) checks each line independently; it writes only the queue marks and its report. Any other
#             day it writes "nothing to check" and costs nothing (docs section 12)
#
# WHAT IT DOES: runs `python -m moleculefinder_etl.review.<review>`, which reads the snapshot main holds, the seeds and
# pages of the live site, and writes its report to ~/137/moleculefinder/trust-reports/ (<review>-<date>.md and .json,
# the heartbeat <review>-last-run.json, and QUEUE.md for a finding class seen on two consecutive runs). That is ALL it
# writes (the source check also keeps its own cache of the two regulators' data files, trust-sources-cache in the
# state folder, never the build's). It commits nothing, pushes nothing, deploys nothing and loads no database key; only
# the source check asks PubChem anything (read-only, paced under PubChem's published limit, counted in its report).
#
# IT NEVER GETS IN ANYONE'S WAY. It takes only its own lock (trust-<review>.lock); no other job reads it. It runs the
# review as a module, never through `mfetl`, so the weekly refresh's check for another build
# (pgrep 'moleculefinder_etl\.cli|bin/mfetl ') never sees it and never steps aside for it. If the weekly refresh
# (running.lock) or the news job (news.lock) is running, it WAITS, up to an hour, then runs; still busy after the hour,
# it records "did not run" and the reason in the heartbeat and stops. A failure raises no alarm and blocks nothing: the
# report and the heartbeat say what happened (the morning email, later, reads them). The two reviews never wait for
# each other: each only reads.
#
# WHEN: launchd (com.137finder.moleculefinder.trust-<review>, scripts/mac/com.137finder.moleculefinder.trust-<review>.plist).
#
# WHICH CODE AND SNAPSHOT: its own shallow clone of the public repository's main (origin/main: the code and the
# snapshot that were published), under ~/Library/Application Support/MoleculeFinder/trust-checkout, never the
# interactive checkout and never the other jobs'. Until origin/main carries the review (the days between a merge and
# Garrett's push), it runs the interactive repository's local `main` instead and says so in the log.
# PYTHON: the weekly job's environment (~/Library/Application Support/MoleculeFinder/venv, built from uv.lock).
#
# EXIT: 0 when the review ran, whatever it found; 2 when it could not run (the heartbeat says why); 3 when it did not
# run because another job held the Mac for the whole hour.
#
# MANUAL:  scripts/mac/trust-review.sh drawings            a real run now (it only reads, so a manual run is safe)
#          scripts/mac/trust-review.sh drawings --no-live  skip the live site (check 9)
#          scripts/mac/trust-review.sh facts --full        read every sitemap address (the Tuesday read), any day
#          scripts/mac/trust-review.sh facts --sample      the pinned set and the day's sample, even on a Tuesday
#          scripts/mac/trust-review.sh sources --full      the source check's Tuesday read, any day (--sample likewise)
#          scripts/mac/trust-review.sh walk --full         the walk's Tuesday larger read, any day (--sample: the daily
#                                                          read even on a Tuesday after 08:30; --no-browser: text only)
#          scripts/mac/trust-review.sh <review> --out DIR  write the report elsewhere (a test)
set -uo pipefail

MF="$HOME/137/moleculefinder"
ETL_REPO="$MF/moleculefinder-etl"
STATE_DIR="${MF_TRUST_STATE_DIR:-$HOME/Library/Application Support/MoleculeFinder}"
LOG_DIR="${MF_TRUST_LOG_DIR:-$HOME/Library/Logs/MoleculeFinder}"
OUT="${MF_TRUST_OUT:-$MF/trust-reports}"
CHECKOUT="$STATE_DIR/trust-checkout"                       # this job's own clone of origin/main
VENV="$STATE_DIR/venv"                                     # the weekly job's uv.lock environment (rdkit, yaml)
WALK_VENV="$STATE_DIR/walk-venv"                           # the walk's own: the same lock plus its `walk` extra
PY_BASE="/opt/homebrew/opt/python@3.12/bin/python3.12"     # the weekly job's base Python (weekly-refresh.sh)
ETL_URL="https://github.com/Trommsdorff/moleculefinder-etl.git"
REVIEW="${1:-}"; shift || true
case "$REVIEW" in
  drawings) NEXT_START="06:30 tomorrow"; LIMIT_SECONDS=1800 ;;   # about a minute; stopped at 30
  facts)    NEXT_START="06:45 tomorrow"; LIMIT_SECONDS=3600 ;;   # a few minutes; the Tuesday full read about 10
  findings) NEXT_START="06:55 tomorrow"; LIMIT_SECONDS=1800 ;;   # about half a minute; stopped at 30
  sources)  NEXT_START="08:15 tomorrow"; LIMIT_SECONDS=3600 ;;   # about two minutes; the Tuesday full read about 10
  walk)     NEXT_START="the next 07:05"; LIMIT_SECONDS=3600 ;;  # about 6 minutes; Tuesday's 09:00 read stops itself by 50
  mail)     NEXT_START="08:45 tomorrow"; LIMIT_SECONDS=5400 ;;   # seconds to build and send; up to an hour more only to wait for a review still running
  chemistry) NEXT_START="next Tuesday 10:30"; LIMIT_SECONDS=5400 ;;  # the session's own limit is 45 min; preparing, the proof and the sources besides
  fix)      NEXT_START="12:30 tomorrow"; LIMIT_SECONDS=50400 ;;  # the gate takes seconds; with work: the wait for its window, preparing, 2 h of session, the report, the publish gate (fix.JOB_LIMIT_S)
  briefs)   NEXT_START="the next of 10:07, 14:07 and 20:07"; LIMIT_SECONDS=79200 ;;  # seconds with an empty inbox; else preparing, 3 h of session, the publish gate's checks, waits and deploy (briefs.JOB_LIMIT_S)
  checker)  NEXT_START="11:50 tomorrow"; LIMIT_SECONDS=3600 ;;   # seconds with nothing to check; else the proof, 25 min of session, the report
  *) echo "usage: trust-review.sh drawings|facts|findings|sources|walk|mail|chemistry|checker|fix|briefs [options]" >&2; exit 2 ;;
esac
LOCK="$STATE_DIR/trust-$REVIEW.lock"                       # this job's alone
WEEKLY_LOCK="$STATE_DIR/running.lock"                      # weekly-refresh.sh
NEWS_LOCK="$STATE_DIR/news.lock"                           # news.sh
WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-3600}"              # how long it waits for the other jobs
[ "$REVIEW" = chemistry ] && WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-7200}"   # two hours: it then still ends before the 13:50 news slot
[ "$REVIEW" = checker ] && WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-7200}"     # two hours: the Tuesday chemistry read can run to about 12:15
[ "$REVIEW" = fix ] && WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-10800}"        # three hours; its own code then waits for a window clear of the news slots
if [ "$REVIEW" = briefs ]; then                            # to 21:57 from whichever start; its own code then waits for quiet to 22:00 (briefs.LAST_START)
  left=$(( $(TZ=America/New_York date -j -f '%F %T' "$(TZ=America/New_York date +%F) 21:57:00" +%s) - $(date +%s) ))
  WAIT_SECONDS="${MF_TRUST_WAIT_SECONDS:-$(( left > 0 ? left : 0 ))}"
  CHECKOUT="$STATE_DIR/briefs-checkout"                    # its own: a job of hours, and the fix agent may start while it only waits
fi
CLAUDE_BIN="${MF_CLAUDE_BIN:-$HOME/.local/bin/claude}"     # the chemistry read's one session (Garrett's Claude Code login)
POLL_SECONDS="${MF_TRUST_POLL_SECONDS:-60}"
NET_SECONDS=120
LOG_KEEP_DAYS=30
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME LANG="${LANG:-en_US.UTF-8}" LC_ALL="${LC_ALL:-en_US.UTF-8}"
export TZ="America/New_York"                               # the report's date and the log's times are Eastern
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="credential.helper" GIT_CONFIG_VALUE_0=""   # public repo: no keychain

LIVE=(); while [ $# -gt 0 ]; do
  case "$1" in
    --no-live) [ "$REVIEW" = drawings ] || { echo "--no-live is the drawing review's" >&2; exit 2; }; LIVE=(--no-live) ;;
    --full|--sample) case "$REVIEW" in facts|sources|walk) ;; *) echo "$1 is the facts, sources and walk reviews'" >&2; exit 2 ;; esac; LIVE=("$1") ;;
    --no-browser) [ "$REVIEW" = walk ] || { echo "--no-browser is the walk's" >&2; exit 2; }; LIVE=(--no-browser) ;;
    --dry-run) case "$REVIEW" in mail|chemistry|checker) ;; *) echo "--dry-run is the morning email's, the chemistry read's and the checker's" >&2; exit 2 ;; esac; LIVE=(--dry-run) ;;
    --prove) case "$REVIEW" in chemistry|checker|fix|briefs) ;; *) echo "--prove is the chemistry read's, the checker's, the fix agent's and the brief runner's" >&2; exit 2 ;; esac; LIVE=(--prove) ;;
    --no-push|--no-mail|--no-wait|--no-cowork) [ "$REVIEW" = briefs ] || { echo "$1 is the brief runner's (a rehearsal)" >&2; exit 2; }; LIVE+=("$1") ;;
    --plan) [ "$REVIEW" = fix ] || { echo "--plan is the fix agent's" >&2; exit 2; }; LIVE=(--plan) ;;
    --out) OUT="${2:?--out needs a folder}"; shift ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done

umask 022
mkdir -p "$STATE_DIR" "$LOG_DIR" "$OUT"
STAMP=$(date +%Y%m%d-%H%M%S)
LOG="$LOG_DIR/trust-$REVIEW-$STAMP.log"
say() { echo "[$(date '+%F %T') ET] $*"; }
alive() { [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; }
tilde() { sed "s#$HOME#~#g"; }
# heartbeat "<state>" "<reason>" <exit>: only when the review itself could not write one
heartbeat() {
  /usr/bin/perl -MPOSIX -e '
    my ($state, $why, $rc, $f) = @ARGV; $why =~ s/(["\\])/\\$1/g; $why =~ s/[\r\n]+/ /g;
    my $t = POSIX::strftime("%Y-%m-%dT%H:%M:%S%z", localtime); $t =~ s/(\d\d)$/:$1/;
    open(my $h, ">", $f) or exit 1;
    my $v = uc($state) . ": $why";
    print $h "{\n  \"time\": \"$t\",\n  \"state\": \"$state\",\n  \"verdict\": \"$v\",\n  \"exit\": $rc,\n  \"reason\": \"$why\"\n}\n";
  ' "$1" "$2" "$3" "$OUT/$REVIEW-last-run.json"
}

# one at a time (its own lock; nobody else reads it)
if ! mkdir "$LOCK" 2>/dev/null; then
  pid=$(cat "$LOCK/pid" 2>/dev/null || true)
  if alive "$pid"; then echo "[$(date '+%F %T') ET] a $REVIEW review is already running (pid $pid)" >> "$LOG_DIR/trust-$REVIEW-skipped.log"; exit 0; fi
  rm -rf "$LOCK" && mkdir "$LOCK" || exit 0
fi
echo $$ > "$LOCK/pid"
exec >>"$LOG" 2>&1
STATE="could not run"; REASON="it stopped before the review ran"; RC=2; RAN=0
finish() {
  local rc=$?
  trap - EXIT TERM INT HUP
  [ "$RAN" = 1 ] || { heartbeat "$STATE" "$REASON" "$RC"; rc=$RC; }
  find "$LOG_DIR" -type f -name "trust-$REVIEW-*.log" -mtime +"$LOG_KEEP_DAYS" -delete 2>/dev/null
  rm -rf "$LOCK"
  say "DONE: exit $rc"
  exit "$rc"
}
trap finish EXIT
trap 'REASON="stopped by a signal"; exit 2' TERM INT HUP
fail() { REASON="$*"; say "COULD NOT RUN: $*"; exit 2; }

say "MoleculeFinder trust review: $REVIEW, host $(hostname -s), pid $$"
for v in $(compgen -e); do case "$v" in MFETL_*|SUPABASE_*|GITHUB_*) unset "$v" ;; esac; done

# ── wait for the weekly refresh and the news job (never alongside either; up to an hour) ──
# Another site's jobs are never waited for: Claude Code sessions on one login run side by side (Garrett, 2026-12-24).
# The morning email never waits: it reads text files, so it runs now and reports a job still running as still running.
waited=0
while [ "$REVIEW" != mail ]; do
  busy=""
  wpid=$(cat "$WEEKLY_LOCK/pid" 2>/dev/null || true); alive "$wpid" && busy="the weekly refresh (pid $wpid)"
  npid=$(cat "$NEWS_LOCK/pid" 2>/dev/null || true); alive "$npid" && busy="${busy:+$busy and }the news job (pid $npid)"
  if [ "$REVIEW" = chemistry ] || [ "$REVIEW" = checker ] || [ "$REVIEW" = fix ] || [ "$REVIEW" = briefs ]; then   # the agents also let every other review finish first
    others="drawings facts findings sources walk mail"
    [ "$REVIEW" = checker ] && others="$others chemistry"
    [ "$REVIEW" = fix ] && others="$others chemistry checker briefs"
    [ "$REVIEW" = briefs ] && others="$others chemistry checker fix"
    for other in $others; do
      held="$STATE_DIR/trust-$other.lock"
      # the brief runner counts only while it works on a brief: one that waits for quiet (or for this job) lets it go first
      if [ "$REVIEW" = fix ] && [ "$other" = briefs ]; then held="$STATE_DIR/brief-runner.lock"; [ -e "$held/waiting" ] && continue; fi
      opid=$(cat "$held/pid" 2>/dev/null || true); alive "$opid" && busy="${busy:+$busy and }the $other review (pid $opid)"
    done
  fi
  [ -z "$busy" ] && break
  if [ "$waited" -ge "$WAIT_SECONDS" ]; then
    STATE="did not run"; RC=3
    REASON="$busy still running after $((WAIT_SECONDS / 60)) min of waiting; the next start ($NEXT_START) runs it"
    say "DID NOT RUN: $REASON"; exit 3
  fi
  [ "$waited" = 0 ] && say "waiting: $busy is running"
  sleep "$POLL_SECONDS" & wait $!
  waited=$((waited + POLL_SECONDS))
done
[ "$waited" -gt 0 ] && say "waited $((waited / 60)) min for the other jobs"

# ── the code and the snapshot: origin/main (its own clone); local main until origin/main carries the review ──
if [ ! -d "$CHECKOUT/.git" ]; then
  rm -rf "$CHECKOUT"
  say "── clone origin/main (public, shallow)"
  /usr/bin/perl -e 'alarm shift; exec @ARGV' "$NET_SECONDS" \
    git clone --quiet --depth 1 --single-branch --branch main --no-tags "$ETL_URL" "$CHECKOUT" \
    || fail "could not clone $ETL_URL"
else
  say "── fetch origin/main"
  /usr/bin/perl -e 'alarm shift; exec @ARGV' "$NET_SECONDS" \
    git -C "$CHECKOUT" fetch --quiet --depth 1 --no-tags origin "+refs/heads/main:refs/remotes/origin/main" \
    || say "WARNING: could not fetch origin/main; running the one fetched last"
fi
REF="origin/main"
# MF_TRUST_REF=local: a rehearsal of the local main through this very script before it is pushed (never set by launchd)
if [ "${MF_TRUST_REF:-}" = local ] || ! git -C "$CHECKOUT" cat-file -e "origin/main:moleculefinder_etl/review/$REVIEW.py" 2>/dev/null; then
  git -C "$CHECKOUT" fetch --quiet --depth 1 --no-tags "$ETL_REPO" "+refs/heads/main:refs/remotes/local/main" \
    || fail "origin/main has no review yet and the local repository's main could not be read"
  REF="local/main"
  say "running the interactive repository's local main ($([ "${MF_TRUST_REF:-}" = local ] && echo "MF_TRUST_REF=local, a rehearsal" || echo "origin/main does not carry the review yet, not pushed"))"
fi
git -C "$CHECKOUT" checkout --quiet --force --detach "$REF" || fail "could not check out $REF"
git -C "$CHECKOUT" clean -fdxq
[ -z "$(git -C "$CHECKOUT" status --porcelain)" ] || fail "the checkout is not clean"
say "code and snapshot: $REF $(git -C "$CHECKOUT" log -1 --format='%h %cd %s' --date=format:'%F %H:%M' | cut -c1-110)"

# ── the review (read only; no database key; not through mfetl) ──
CACHE_ARG=(); [ "$REVIEW" = sources ] && CACHE_ARG=(--cache "$STATE_DIR/trust-sources-cache")   # its own cache, never the build's
# the morning email: its key file is the interactive repository's .env (the job's own clone has none), read by this step alone
[ "$REVIEW" = mail ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR")
# the chemistry read: the .env only for a login token if one is set there (CLAUDE_CODE_OAUTH_TOKEN), never handed on otherwise
[ "$REVIEW" = chemistry ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")
# the fix agent: the .env for a login token and the ready email's key, read by the job alone (never handed to the session)
[ "$REVIEW" = fix ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")
# the brief runner: as the fix agent (a login token and the mail key, read by the job alone; the session gets neither)
[ "$REVIEW" = briefs ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")
# the checker: as the chemistry read (a login token only, never handed on otherwise)
[ "$REVIEW" = checker ] && CACHE_ARG=(--env-file "$ETL_REPO/.env" --state-dir "$STATE_DIR" --log-dir "$LOG_DIR" --claude "$CLAUDE_BIN")
[ -x "$VENV/bin/python" ] || fail "no Python environment at $(echo "$VENV" | tilde) (the weekly job builds it from uv.lock)"
cd "$CHECKOUT" || fail "cannot enter the checkout"
PY="$VENV/bin/python"
if [ "$REVIEW" = walk ] || [ "$REVIEW" = chemistry ] || [ "$REVIEW" = checker ]; then
  # The walk's own environment: the same uv.lock with its `walk` extra (Playwright), beside the weekly job's and never
  # it (the weekly sync is exact and would remove an extra it does not ask for). Built or brought up to date here; if
  # that fails the walk runs in the weekly environment, finds no Playwright, and its verdict says pixels were not checked.
  if /usr/bin/perl -e 'alarm shift; exec @ARGV' 600 env UV_PROJECT_ENVIRONMENT="$WALK_VENV" \
       uv sync --quiet --frozen --no-dev --extra walk --no-install-project --python "$PY_BASE"; then
    PY="$WALK_VENV/bin/python"
    say "the walk's environment: $(echo "$WALK_VENV" | tilde) ($("$PY" -c 'import importlib.metadata as m; print("Playwright", m.version("playwright"))' 2>/dev/null))"
  else
    say "WARNING: the walk's environment could not be built: running without a browser (pixels will not be checked)"
  fi
fi
say "── the review: python -m moleculefinder_etl.review.$REVIEW ${LIVE[*]:-} --out $(echo "$OUT" | tilde)"
env SUPABASE_URL= SUPABASE_SERVICE_KEY= SUPABASE_DB_URL= PYTHONDONTWRITEBYTECODE=1 \
  /usr/bin/perl -e 'alarm shift; exec @ARGV' "$LIMIT_SECONDS" \
  "$PY" -m "moleculefinder_etl.review.$REVIEW" ${LIVE[@]+"${LIVE[@]}"} ${CACHE_ARG[@]+"${CACHE_ARG[@]}"} --out "$OUT" &
pid=$!; wait "$pid"; rc=$?
git -C "$CHECKOUT" clean -fdxq
case "$rc" in
  0) RAN=1
     if [ "$REVIEW" = mail ] || [ "$REVIEW" = fix ] || [ "$REVIEW" = checker ] || [ "$REVIEW" = briefs ]; then say "the $REVIEW step: $(grep -m1 '"verdict"' "$OUT/$REVIEW-last-run.json" 2>/dev/null | cut -c1-200)"
     else say "the review ran: $(head -1 "$OUT/$REVIEW-$(date +%F).md" 2>/dev/null)"; fi ;;
  2) RAN=1; say "the review could not run (its heartbeat says why)"; exit 2 ;;
  3) { [ "$REVIEW" = fix ] || [ "$REVIEW" = briefs ]; } || fail "the review stopped with exit 3"
     RAN=1; say "the $REVIEW step did not run (its heartbeat says why)"; exit 3 ;;
  4) [ "$REVIEW" = briefs ] || fail "the review stopped with exit 4"
     RAN=1; say "the briefs step: $(grep -m1 '"verdict"' "$OUT/$REVIEW-last-run.json" 2>/dev/null | cut -c1-200)"
     say "another brief waits: this job starts again now, on origin/main as it is"
     trap - EXIT TERM INT HUP
     rm -rf "$LOCK"
     exec /bin/bash "$0" briefs ${LIVE[@]+"${LIVE[@]}"} --out "$OUT" ;;
  *) fail "the review stopped with exit $rc$([ "$rc" = 142 ] && echo " (over $LIMIT_SECONDS s)")" ;;
esac
exit 0
