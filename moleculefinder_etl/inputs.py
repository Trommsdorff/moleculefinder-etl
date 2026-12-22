"""Which upstream inputs a snapshot was built from, so any machine rebuilds it exactly.

THE PROBLEM (tranche 2, 2026-10-18 and 2026-10-19). The snapshot is a pure function of the code
and of the upstream answers in ``data/raw_cache`` (PubChem properties, synonyms and PUG-View
annotations; Wikidata descriptions). That cache is in no commit: GitHub keeps one copy in its
Actions cache, this Mac keeps another, and each machine refreshes its own on its own clock. So
the same commit built two different snapshots, and twice a rebuild on the Mac came out with
upstream drift the weekly run had not shipped (96 molecule files the second time: synonym
order, a CAS, doxycycline's GHS block, "Rohypnol" back on flunitrazepam), which were reverted
by hand. An expiry cannot fix that (it decides WHEN a machine refreshes, not WHAT it gets), and
neither can "refuse a cache older than the last data PR" alone, because the Mac's copy was
NEWER than GitHub's both times.

THE FIX: the inputs travel with the snapshot.
* The weekly run (GitHub Actions, mode ``refresh``) fetches as it always has, then records a
  fingerprint of every input it built from: ``data/seed/inputs.json`` (committed, tiny) names
  it, ``data/raw_cache/INPUTS.json`` (inside the cache) lists every entry's hash, and the
  workflow uploads the whole cache as the artifact ``inputs-<fingerprint>`` (public repo: no
  paid minutes or storage).
* Every other run is ``pinned`` (the CLI's default off GitHub). ``mfetl sync-inputs`` downloads
  that exact artifact. A pinned run never expires a cache entry, so nothing that main was built
  from is fetched again; only what is genuinely missing (a new tranche's molecules) is fetched.
  A pinned export REFUSES unless every input main was built from is present and byte-identical,
  and it keeps main's ``refreshed`` date, so the molecule of the week does not move either.
* ``MFETL_INPUTS=refresh`` on the Mac is a one-off local refresh: it fetches fresh, records a
  local fingerprint that matches nothing on main, and so every pinned build after it refuses
  until the next ``sync-inputs``. Only the weekly run publishes inputs.

Library code (and the test suite) leaves ``MFETL_INPUTS`` unset, which is neither mode: nothing
here runs, and the caches keep the expiry rules they have always had.

THE MOVE TO THE MAC MINI (2026-11, scripts/mac/weekly-refresh.sh). The weekly run moves off GitHub
Actions to a launchd job on the Mac mini, which becomes the canonical builder. It runs in refresh
mode with ``MFETL_WEEKLY=1`` and keeps its cache outside its throwaway checkout
(``MFETL_RAW_CACHE``, ``MAC_CACHE`` below). Nothing can upload an Actions artifact from outside
Actions, so a Mac-built ``inputs.json`` says ``"built_on": "mac-mini"`` and names no artifact, and
``sync-inputs`` copies the Mac job's copy of main's inputs (``MAC_CACHE``, refreshed after each push)
instead of downloading one (same fingerprint check, same swap). A pointer with no ``built_on`` (every one GitHub wrote) still downloads its artifact, so a
manual run of the GitHub workflow, the backup, stays reproducible too.

THE COPY IS EXACT, AND NOBODY WRITES INTO IT (brief PASTED-2, 2026-12-22). On 2026-12-21 Finder wrote its
``.DS_Store`` into ``inputs-main`` hours after the weekly run, the copy no longer hashed to main's fingerprint, and
every ``sync-inputs`` refused. So: Finder's files are never inputs (``finder_file``); the weekly job makes the copy with
``stage`` (exactly what ``record`` recorded, or the run fails before it pushes anything), swaps it in with ``keep``
(checked again where it lies) and leaves it read-only (``lock``); and every refusal names the files that differ.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

from .config import RAW_CACHE, SEED_DIR, on_github, weekly_run

log = logging.getLogger("mfetl")

MODE_ENV = "MFETL_INPUTS"
INPUTS_FILE = SEED_DIR / "inputs.json"          # committed: the fingerprint main was built from
MANIFEST_NAME = "INPUTS.json"                   # inside the cache and the artifact: per-entry hashes
REPO = "Trommsdorff/moleculefinder-etl"
_SKIP = {MANIFEST_NAME, ".gitkeep"}
# The Mac mini weekly job's copy of the inputs main names: after each push to main the job clones its
# cache here (copy-on-write, so it costs only what changed), the way GitHub uploaded the artifact. Not the
# working cache: a run that fails has already fetched into that one, and it would no longer match main.
MAC_CACHE_ENV = "MFETL_MAC_CACHE"
MAC_CACHE = Path.home() / "Library" / "Application Support" / "MoleculeFinder" / "inputs-main"
BUILT_ON_MAC = "mac-mini"


def mac_cache() -> Path:
    return Path(os.environ[MAC_CACHE_ENV]) if os.getenv(MAC_CACHE_ENV) else MAC_CACHE


class InputsMismatch(SystemExit):
    """A pinned run whose cache is not the one main was built from."""


def mode() -> str | None:
    value = os.getenv(MODE_ENV)
    return value if value in ("pinned", "refresh") else None


def pinned() -> bool:
    return mode() == "pinned"


def finder_file(path: Path) -> bool:
    """macOS's own files (Finder's window settings, AppleDouble halves): written by looking at a folder, never inputs."""
    return path.name == ".DS_Store" or path.name.startswith("._")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest(root: Path) -> dict[str, object]:
    """Every cache file's hash, keyed by its path under ``root``. A file that is a map of dated
    entries (the Wikidata descriptions) is hashed entry by entry, because a pinned run adds a new
    molecule's entry to it without touching anybody else's, and that must not read as a change."""
    out: dict[str, object] = {}
    if not root.is_dir():
        return out
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name not in _SKIP and not finder_file(p)):
        data = path.read_bytes()
        rel = path.relative_to(root).as_posix()
        try:
            parsed = json.loads(data)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict) and isinstance(parsed.get("entries"), dict):
            out[rel] = {"entries": {k: _sha(json.dumps(v, sort_keys=True).encode())
                                    for k, v in parsed["entries"].items()}}
        else:
            out[rel] = _sha(data)
    return out


def fingerprint(files: dict[str, object]) -> str:
    return _sha(json.dumps(files, sort_keys=True).encode())


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def differences(want: dict[str, object], have: dict[str, object], limit: int = 5) -> list[str]:
    """Inputs ``want`` names that ``have`` lacks or holds differently. Extra inputs in ``have``
    (a new molecule's) are not differences."""
    out: list[str] = []
    for rel, expected in sorted(want.items()):
        got = have.get(rel)
        if isinstance(expected, dict):
            entries = got.get("entries", {}) if isinstance(got, dict) else {}
            for key, digest in sorted(expected.get("entries", {}).items()):
                if entries.get(key) != digest:
                    out.append(f"{rel} entry {key}: {'missing' if key not in entries else 'changed'}")
                    break
        elif got != expected:
            out.append(f"{rel}: {'missing' if got is None else 'changed'}")
        if len(out) >= limit:
            break
    return out


def exact_differences(want: dict[str, object], have: dict[str, object]) -> list[str]:
    """Every way ``have`` is not exactly ``want``: changed, missing and (unlike ``differences``) extra."""
    out = differences(want, have, limit=sys.maxsize)
    for rel, got in sorted(have.items()):
        if rel not in want:
            out.append(f"{rel}: extra")
        elif isinstance(got, dict) and isinstance(want[rel], dict):
            known = want[rel].get("entries", {})
            out += [f"{rel} entry {key}: extra" for key in sorted(got.get("entries", {})) if key not in known][:1]
    return out


def check_exact(root: Path, fp: str) -> dict[str, object]:
    """``root``'s manifest, once it hashes to ``fp``. Otherwise a refusal, on one line, naming the first files that
    differ from the record kept inside ``root``."""
    files = manifest(root)
    if fingerprint(files) == fp:
        return files
    recorded = (_read(root / MANIFEST_NAME) or {}).get("files")
    if isinstance(recorded, dict) and fingerprint(recorded) == fp:
        found = exact_differences(recorded, files)
        what = "; ".join(found[:5]) + (f"; and {len(found) - 5} more" if len(found) > 5 else "")
    else:
        what = "the record inside them is not main's either, so the files cannot be named"
    raise InputsMismatch(f"the inputs differ from main's record: {what} (they hash to {fingerprint(files)[:16]}, not "
                         f"main's {fp[:16]})")


def verify(root: Path | None = None, inputs_file: Path | None = None) -> str:
    """Refuse unless ``root`` holds every input main was built from, unchanged. Returns the
    fingerprint. Called before a pinned run fetches anything and again before it exports."""
    root, inputs_file = root or RAW_CACHE, inputs_file or INPUTS_FILE
    committed = _read(inputs_file)
    if not committed or not committed.get("fingerprint"):
        raise InputsMismatch(
            f"{inputs_file.name} names no inputs yet, so there is nothing to pin this build to. "
            f"It is written by the weekly run; until that has run once, set "
            f"{MODE_ENV}=refresh for a one-off local refresh (a data refresh, not a code build).")
    local = _read(root / MANIFEST_NAME)
    if not local or local.get("fingerprint") != committed["fingerprint"]:
        raise InputsMismatch(
            f"data/raw_cache is not the cache main was built from (main: "
            f"{committed['fingerprint'][:16]}, here: {(local or {}).get('fingerprint', 'none')[:16]}). "
            f"Run `mfetl sync-inputs` to fetch it, then build again. Building from this cache is "
            f"how tranche 2 shipped upstream drift that the weekly run had not.")
    problems = differences(local.get("files") or {}, manifest(root))
    if problems:
        raise InputsMismatch(
            "data/raw_cache has inputs that differ from the ones main was built from: "
            + "; ".join(problems) + ". Run `mfetl sync-inputs` to restore them.")
    return committed["fingerprint"]


def record(root: Path | None = None, inputs_file: Path | None = None, *, publish: bool,
           built_on: str | None = None) -> str:
    """After a refresh export: write the manifest into the cache and, on the weekly run
    (``publish``), the committed pointer the artifact upload and every pinned build read.
    ``built_on`` is ``mac-mini`` for the Mac job: its pointer names no artifact (nothing uploads
    one), and ``sync-inputs`` copies the Mac's cache instead."""
    root, inputs_file = root or RAW_CACHE, inputs_file or INPUTS_FILE
    files = manifest(root)
    fp = fingerprint(files)
    if not publish:
        fp = "local-" + fp                      # matches nothing on main, by construction
    root.mkdir(parents=True, exist_ok=True)
    (root / MANIFEST_NAME).write_text(json.dumps({"fingerprint": fp, "files": files}, sort_keys=True))
    if publish:
        pointer: dict[str, object] = {"fingerprint": fp, "files": len(files)}
        if built_on == BUILT_ON_MAC:
            pointer["built_on"] = BUILT_ON_MAC
        else:
            pointer["artifact"] = artifact_name(fp)
        inputs_file.write_text(json.dumps(pointer, indent=1, sort_keys=True) + "\n")
    log.info("  inputs: %d cache file(s), fingerprint %s%s", len(files), fp[:22],
             "" if publish else " (local refresh: pinned builds will refuse until `mfetl sync-inputs`)")
    return fp


def artifact_name(fp: str) -> str:
    return f"inputs-{fp[:16]}"


def before_run() -> None:
    """A pinned run checks its inputs before it fetches anything."""
    if pinned():
        fp = verify()
        log.info("inputs: pinned to %s (the inputs main was built from)", fp[:16])


def before_export() -> None:
    if pinned():
        verify()


def after_export() -> None:
    if mode() == "refresh":
        record(publish=weekly_run(), built_on=None if on_github() else BUILT_ON_MAC)


def refreshed_date(meta_path: Path) -> str | None:
    """A pinned export keeps main's data date: nothing upstream was refreshed."""
    if not pinned():
        return None
    data = _read(meta_path)
    value = (data or {}).get("refreshed")
    return value if isinstance(value, str) and value else None


# ── sync-inputs ──────────────────────────────────────────────────────────────
def _gh(*args: str) -> bytes:
    res = subprocess.run(["gh", *args], capture_output=True, check=False)
    if res.returncode != 0:
        raise SystemExit(f"gh {' '.join(args[:2])} failed: {res.stderr.decode(errors='replace').strip()}")
    return res.stdout


def download(name: str) -> bytes:
    """The newest unexpired artifact called ``name`` on the ETL repo, as zip bytes."""
    listing = json.loads(_gh("api", f"repos/{REPO}/actions/artifacts?name={name}&per_page=10"))
    live = [a for a in listing.get("artifacts", []) if not a.get("expired")]
    if not live:
        raise SystemExit(f"no unexpired artifact named {name} on {REPO}. The weekly run uploads it; "
                         f"if it has expired, set {MODE_ENV}=refresh for a one-off local refresh.")
    newest = max(live, key=lambda a: a["created_at"])
    log.info("sync-inputs: downloading %s (%.1f MB, %s)", name, newest["size_in_bytes"] / 1e6,
             newest["created_at"])
    return _gh("api", f"repos/{REPO}/actions/artifacts/{newest['id']}/zip")


def _clone(src: Path, dest: Path) -> None:
    """Copy a cache folder: writable, and without Finder's files. A copy-on-write clone where the disk allows it
    (APFS), so the copy costs no space until a file in it changes."""
    if subprocess.run(["cp", "-cR", str(src), str(dest)], capture_output=True, check=False).returncode != 0:
        remove(dest)
        shutil.copytree(src, dest)
    unlock(dest)
    for p in [p for p in dest.rglob("*") if p.is_file() and finder_file(p)]:
        p.unlink()


def _chmod(root: Path, change) -> None:
    for p in [root, *root.rglob("*")]:
        if not p.is_symlink():
            p.chmod(change(stat.S_IMODE(p.stat().st_mode)))


def lock(root: Path) -> None:
    """Read-only, files and folders: Finder (or a stray job) cannot write into it. ``rm -rf`` needs ``unlock`` first."""
    _chmod(root, lambda m: m & ~0o222)


def unlock(root: Path) -> None:
    _chmod(root, lambda m: m | stat.S_IWUSR)


def remove(root: Path) -> None:
    if root.is_dir():
        unlock(root)
        shutil.rmtree(root)


def stage(src: Path, staged: Path, inputs_file: Path | None = None) -> str:
    """The weekly job, before it pushes: copy the run's cache to ``staged`` and prove the copy is exactly what
    ``record`` recorded. Something that wrote to the cache after the record is caught here, by name."""
    fp = (_read(inputs_file or INPUTS_FILE) or {}).get("fingerprint")
    if not fp:
        raise InputsMismatch("inputs.json names no inputs, so there is nothing to keep")
    remove(staged)
    _clone(src, staged)
    check_exact(staged, fp)
    lock(staged)
    return fp


def keep(staged: Path, dest: Path, inputs_file: Path | None = None) -> str:
    """The weekly job, after the push: swap the staged copy in as the inputs main names, and check it where it lies."""
    fp = (_read(inputs_file or INPUTS_FILE) or {}).get("fingerprint") or ""
    check_exact(staged, fp)
    old = dest.with_name(dest.name + ".old")
    remove(old)
    if dest.exists():
        dest.rename(old)
    staged.rename(dest)
    remove(old)
    check_exact(dest, fp)
    return fp


def _copy_mac_cache(fp: str, incoming: Path) -> None:
    """A Mac-built pointer: copy the Mac weekly job's cache, once it is the one ``fp`` names. The
    fingerprint is checked again on the copy by the caller."""
    src = mac_cache()
    have = _read(src / MANIFEST_NAME)
    if not have or have.get("fingerprint") != fp:
        raise SystemExit(
            f"main's inputs ({fp[:16]}) were built by the Mac mini's weekly job, and its cache at {src} "
            f"holds {(have or {}).get('fingerprint', 'nothing')[:16]}. Check out the commit that job built "
            f"last (normally origin/main), or wait for a running job to finish; the cache was left as it was.")
    _clone(src, incoming)


def sync(zip_bytes: bytes | None = None, root: Path | None = None, inputs_file: Path | None = None) -> str:
    """Replace ``root`` with the inputs main was built from. Verified before anything is replaced:
    a download that does not hash to the committed fingerprint leaves the cache as it was. One
    cache only, never a second copy (the disk rule): the new one is unpacked beside it, checked,
    then swapped in and the old one deleted."""
    root, inputs_file = root or RAW_CACHE, inputs_file or INPUTS_FILE
    committed = _read(inputs_file)
    if not committed or not committed.get("fingerprint"):
        raise SystemExit(f"{inputs_file} names no inputs yet; nothing to sync")
    fp = committed["fingerprint"]
    from_mac = zip_bytes is None and committed.get("built_on") == BUILT_ON_MAC
    if zip_bytes is None and not from_mac:
        zip_bytes = download(committed.get("artifact") or artifact_name(fp))
    incoming = root.with_name(root.name + ".incoming")
    shutil.rmtree(incoming, ignore_errors=True)
    try:
        if from_mac:
            _copy_mac_cache(fp, incoming)
        else:
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                for info in z.infolist():
                    target = (incoming / info.filename).resolve()
                    if not str(target).startswith(str(incoming.resolve())):
                        raise SystemExit(f"refusing an artifact path outside the cache: {info.filename}")
                z.extractall(incoming)
        try:
            files = check_exact(incoming, fp)
        except InputsMismatch as e:
            raise InputsMismatch(f"{e}; read from {mac_cache() if from_mac else 'the artifact'}; the cache was left as "
                                 "it was") from None
        (incoming / MANIFEST_NAME).write_text(json.dumps({"fingerprint": fp, "files": files}, sort_keys=True))
        gitkeep = root / ".gitkeep"
        keep = gitkeep.read_bytes() if gitkeep.exists() else None
        shutil.rmtree(root, ignore_errors=True)
        incoming.rename(root)
        if keep is not None:
            (root / ".gitkeep").write_bytes(keep)
    finally:
        shutil.rmtree(incoming, ignore_errors=True)
    log.info("sync-inputs: data/raw_cache is now the cache main was built from (%s, %d files%s)",
             fp[:16], len(files), f", from {mac_cache()}" if from_mac else "")
    return fp


def main(argv: list[str]) -> int:
    """The weekly job's own steps (scripts/mac/weekly-refresh.sh): ``stage SRC STAGED``, ``keep STAGED DEST``;
    and by hand ``lock DIR``."""
    if len(argv) == 3 and argv[0] in ("stage", "keep"):
        fp = {"stage": stage, "keep": keep}[argv[0]](Path(argv[1]), Path(argv[2]))
        print(f"{argv[0]}: {argv[2]} is exactly what main's inputs.json names ({fp[:16]})")
        return 0
    if len(argv) == 2 and argv[0] == "lock":
        lock(Path(argv[1]))
        return 0
    raise SystemExit("usage: python -m moleculefinder_etl.inputs stage SRC STAGED | keep STAGED DEST | lock DIR")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
