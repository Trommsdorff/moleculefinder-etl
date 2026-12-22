"""The snapshot comes out the same whichever machine builds it (moleculefinder_etl/inputs.py).

Tranche 2 twice rebuilt on the Mac and got upstream drift the weekly run had not shipped (96
molecule files the second time), because the two machines held different caches. These pin
the fix: the weekly run records the inputs it built from, a pinned build refuses any other
cache, `sync-inputs` installs exactly those inputs, and a pinned build never re-fetches them.
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
import yaml

from moleculefinder_etl import cli, inputs, pipeline
from moleculefinder_etl.load import snapshot_export
from moleculefinder_etl.sources import cache

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "etl.yml"


def _cache(root: Path) -> Path:
    """A miniature data/raw_cache: two PubChem entries and a Wikidata descriptions map."""
    (root / "pubchem").mkdir(parents=True)
    (root / "wikidata").mkdir()
    cache.write_json(root / "pubchem" / "syn60-2519.json", ["Caffeine", "Guaranine"], "2026-10-19T06:01:00Z")
    (root / "pubchem" / "props-2519.json").write_text(json.dumps({"CID": 2519, "MolecularFormula": "C8H10N4O2"}))
    (root / "wikidata" / "descriptions.json").write_text(json.dumps({
        cache.ENVELOPE_KEY: 1, "fetched_at": "2026-10-19T06:00:00Z",
        "entries": {"2519": {"desc": "stimulant", "qid": "Q60235", "aliases": [],
                             "fetched_at": "2026-10-19T06:00:00Z"}}}))
    return root


def _published(tmp_path: Path) -> tuple[Path, Path]:
    """The weekly run's side: a cache plus the committed inputs.json naming it."""
    root, inputs_file = _cache(tmp_path / "ci_cache"), tmp_path / "inputs.json"
    inputs.record(root, inputs_file, publish=True)
    return root, inputs_file


def _zip(root: Path) -> bytes:
    """What actions/upload-artifact stores: the cache directory's contents."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(root).as_posix())
    return buf.getvalue()


# ── the weekly run records what it built from ───────────────────────────────
def test_the_weekly_run_records_a_fingerprint_and_an_artifact_name(tmp_path):
    root, inputs_file = _published(tmp_path)
    pointer = json.loads(inputs_file.read_text())
    manifest = json.loads((root / inputs.MANIFEST_NAME).read_text())
    assert pointer["fingerprint"] == manifest["fingerprint"] == inputs.fingerprint(inputs.manifest(root))
    assert pointer["artifact"] == "inputs-" + pointer["fingerprint"][:16] and pointer["files"] == 3
    # The descriptions map is hashed entry by entry; a plain file is one hash.
    assert set(manifest["files"]["wikidata/descriptions.json"]["entries"]) == {"2519"}
    assert isinstance(manifest["files"]["pubchem/props-2519.json"], str)
    assert inputs.verify(root, inputs_file) == pointer["fingerprint"]


def test_a_local_refresh_never_publishes_and_pinned_builds_then_refuse(tmp_path):
    root, inputs_file = _published(tmp_path)
    before = inputs_file.read_text()
    cache.write_json(root / "pubchem" / "syn60-2519.json", ["Caffeine", "Theine"])   # a fresh local fetch
    inputs.record(root, inputs_file, publish=False)
    assert inputs_file.read_text() == before                     # main's pointer is untouched
    with pytest.raises(inputs.InputsMismatch, match="sync-inputs"):
        inputs.verify(root, inputs_file)


# ── the refusal ──────────────────────────────────────────────────────────────
def test_a_cache_main_was_not_built_from_is_refused(tmp_path):
    """Tranche 2's case: this Mac's own cache, newer than the weekly run's, never synced."""
    _, inputs_file = _published(tmp_path)
    mac = _cache(tmp_path / "mac_cache")
    cache.write_json(mac / "pubchem" / "syn60-2519.json", ["Caffeine", "Rohypnol"])
    with pytest.raises(inputs.InputsMismatch, match="not the cache main was built from"):
        inputs.verify(mac, inputs_file)


@pytest.mark.parametrize("tamper, says", [
    (lambda r: (r / "pubchem" / "props-2519.json").write_text('{"CID": 2519}'), "props-2519.json: changed"),
    (lambda r: (r / "pubchem" / "syn60-2519.json").unlink(), "syn60-2519.json: missing"),
    (lambda r: (r / "wikidata" / "descriptions.json").write_text(json.dumps({
        cache.ENVELOPE_KEY: 1, "entries": {"2519": {"desc": "chemical compound"}}})), "entry 2519: changed"),
])
def test_an_input_changed_after_the_sync_is_refused(tmp_path, tamper, says):
    root, inputs_file = _published(tmp_path)
    tamper(root)
    with pytest.raises(inputs.InputsMismatch, match=says):
        inputs.verify(root, inputs_file)


def test_a_new_molecules_inputs_are_not_a_difference(tmp_path):
    """A tranche built pinned fetches only its new molecules: new files and new entries pass."""
    root, inputs_file = _published(tmp_path)
    cache.write_json(root / "pubchem" / "syn60-5793.json", ["Glucose"])
    d = json.loads((root / "wikidata" / "descriptions.json").read_text())
    d["entries"]["5793"] = {"desc": "sugar", "qid": "Q37525", "aliases": [], "fetched_at": "2026-10-20T00:00:00Z"}
    d["fetched_at"] = "2026-10-20T00:00:00Z"
    (root / "wikidata" / "descriptions.json").write_text(json.dumps(d))
    inputs.verify(root, inputs_file)


def test_nothing_to_pin_to_is_a_refusal_with_the_way_out(tmp_path):
    with pytest.raises(inputs.InputsMismatch, match="MFETL_INPUTS=refresh"):
        inputs.verify(_cache(tmp_path / "c"), tmp_path / "absent.json")


def test_a_pinned_export_refuses_before_it_writes_anything(tmp_path, monkeypatch):
    """Through the real stage: the refusal comes before snapshot_export.export is called."""
    _, inputs_file = _published(tmp_path)
    mac = _cache(tmp_path / "mac_cache")
    cache.write_json(mac / "pubchem" / "syn60-2519.json", ["Caffeine", "Rohypnol"])
    molecules = tmp_path / "molecules.json"
    molecules.write_text("[]")
    monkeypatch.setenv(inputs.MODE_ENV, "pinned")
    monkeypatch.setattr(inputs, "RAW_CACHE", mac)
    monkeypatch.setattr(inputs, "INPUTS_FILE", inputs_file)
    monkeypatch.setattr(pipeline, "MOLECULES", molecules)
    monkeypatch.setattr(pipeline, "_preflight", lambda m, guard=True: ({}, {}, None, None, None))
    wrote = []
    monkeypatch.setattr(snapshot_export, "export", lambda *a, **k: wrote.append(1))
    with pytest.raises(inputs.InputsMismatch):
        pipeline.stage_export(None)
    assert wrote == []


# ── the sync ─────────────────────────────────────────────────────────────────
def test_sync_installs_exactly_the_published_inputs(tmp_path):
    ci, inputs_file = _published(tmp_path)
    mac = _cache(tmp_path / "mac_cache")
    cache.write_json(mac / "pubchem" / "syn60-2519.json", ["Caffeine", "Rohypnol"])
    (mac / ".gitkeep").write_text("")
    inputs.sync(_zip(ci), mac, inputs_file)
    assert json.loads((mac / "pubchem" / "syn60-2519.json").read_text())["value"] == ["Caffeine", "Guaranine"]
    assert (mac / ".gitkeep").exists() and not mac.with_name("mac_cache.incoming").exists()
    inputs.verify(mac, inputs_file)


def test_a_download_that_does_not_hash_to_main_leaves_the_cache_alone(tmp_path):
    ci, inputs_file = _published(tmp_path)
    (ci / "pubchem" / "props-2519.json").write_text('{"CID": 1}')           # corrupted in transit
    mac = _cache(tmp_path / "mac_cache")
    before = inputs.manifest(mac)
    with pytest.raises(SystemExit, match="the cache was left as it was"):
        inputs.sync(_zip(ci), mac, inputs_file)
    assert inputs.manifest(mac) == before and not mac.with_name("mac_cache.incoming").exists()


# ── a pinned build never re-fetches, and keeps main's date ──────────────────
def test_pinned_reads_ignore_the_expiry_and_unset_mode_keeps_it(monkeypatch, tmp_path):
    p = tmp_path / "old.json"
    cache.write_json(p, "x", "2026-01-01T00:00:00Z")
    monkeypatch.delenv(inputs.MODE_ENV, raising=False)
    assert cache.read_json(p, 6) is None                      # library default: expired
    monkeypatch.setenv(inputs.MODE_ENV, "refresh")
    assert cache.read_json(p, 6) is None                      # the weekly run: expired, re-fetched
    monkeypatch.setenv(inputs.MODE_ENV, "pinned")
    assert cache.read_json(p, 6).value == "x"                 # pinned: the input main used


def test_a_pinned_export_keeps_mains_refreshed_date(monkeypatch, tmp_path):
    meta = tmp_path / "meta.json"
    meta.write_text('{"refreshed": "2026-10-19"}')
    monkeypatch.setenv(inputs.MODE_ENV, "pinned")
    assert inputs.refreshed_date(meta) == "2026-10-19"
    monkeypatch.setenv(inputs.MODE_ENV, "refresh")
    assert inputs.refreshed_date(meta) is None                # the weekly run stamps today


@pytest.mark.parametrize("gha, expected", [("true", "refresh"), (None, "pinned")])
def test_the_cli_pins_everywhere_but_the_weekly_run(monkeypatch, gha, expected):
    monkeypatch.delenv(inputs.MODE_ENV, raising=False)
    if gha:
        monkeypatch.setenv("GITHUB_ACTIONS", gha)
    else:
        monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(inputs, "sync", lambda: None)
    assert cli.main(["sync-inputs"]) == 0
    assert inputs.mode() == expected


def test_the_weekly_run_uploads_the_inputs_only_after_a_green_commit():
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["run"]["steps"]
    names = [s.get("name") or s.get("uses") for s in steps]
    commit, name = names.index("commit snapshot"), names.index("Name the inputs artifact")
    upload = names.index("actions/upload-artifact@v4")
    failed = names.index("heartbeat after a failed run")
    assert commit < name < upload < failed
    assert "if" not in steps[name] and "if" not in steps[upload]        # success() only
    assert "data/seed/inputs.json" in steps[name]["run"]
    assert steps[upload]["with"]["path"] == "data/raw_cache"
    assert steps[upload]["with"]["name"] == "${{ steps.inputs.outputs.artifact }}"


# ── the move to the Mac mini (2026-11, scripts/mac/weekly-refresh.sh) ────────
def test_the_cli_refreshes_on_the_mac_weekly_job(monkeypatch):
    """The Mac job sets MFETL_WEEKLY=1 and nothing GitHub-shaped: it is the weekly run all the same."""
    monkeypatch.delenv(inputs.MODE_ENV, raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("MFETL_WEEKLY", "1")
    monkeypatch.setattr(inputs, "sync", lambda: None)
    assert cli.main(["sync-inputs"]) == 0
    assert inputs.mode() == "refresh"


def test_a_mac_weekly_run_publishes_its_inputs_and_names_no_artifact(tmp_path, monkeypatch):
    """Nothing can upload an Actions artifact from the Mac: its pointer says where the inputs live."""
    monkeypatch.setenv(inputs.MODE_ENV, "refresh")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("MFETL_WEEKLY", "1")
    root, inputs_file = _cache(tmp_path / "mac_cache"), tmp_path / "inputs.json"
    monkeypatch.setattr(inputs, "RAW_CACHE", root)
    monkeypatch.setattr(inputs, "INPUTS_FILE", inputs_file)
    inputs.after_export()
    pointer = json.loads(inputs_file.read_text())
    assert pointer["built_on"] == "mac-mini" and "artifact" not in pointer
    assert not pointer["fingerprint"].startswith("local-")
    assert inputs.verify(root, inputs_file) == pointer["fingerprint"]


def test_the_github_backup_still_names_its_artifact(tmp_path, monkeypatch):
    monkeypatch.setenv(inputs.MODE_ENV, "refresh")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("MFETL_WEEKLY", raising=False)
    root, inputs_file = _cache(tmp_path / "ci_cache"), tmp_path / "inputs.json"
    monkeypatch.setattr(inputs, "RAW_CACHE", root)
    monkeypatch.setattr(inputs, "INPUTS_FILE", inputs_file)
    inputs.after_export()
    pointer = json.loads(inputs_file.read_text())
    assert pointer["artifact"] == "inputs-" + pointer["fingerprint"][:16] and "built_on" not in pointer


def test_sync_copies_the_mac_jobs_inputs_when_main_was_built_there(tmp_path, monkeypatch):
    mac = _cache(tmp_path / "mac_cache")
    inputs_file = tmp_path / "inputs.json"
    inputs.record(mac, inputs_file, publish=True, built_on="mac-mini")
    monkeypatch.setenv(inputs.MAC_CACHE_ENV, str(mac))
    monkeypatch.setattr(inputs, "download", lambda name: pytest.fail("a Mac-built pointer downloads nothing"))
    local = tmp_path / "raw_cache"
    local.mkdir()
    (local / ".gitkeep").write_text("")
    (local / "stale.json").write_text("{}")
    fp = inputs.sync(root=local, inputs_file=inputs_file)
    assert fp == json.loads(inputs_file.read_text())["fingerprint"]
    assert not (local / "stale.json").exists() and (local / ".gitkeep").exists()
    assert inputs.verify(local, inputs_file) == fp
    assert (mac / "pubchem" / "props-2519.json").exists()               # the Mac's copy is untouched


def test_sync_refuses_a_mac_cache_that_has_moved_on(tmp_path, monkeypatch):
    mac = _cache(tmp_path / "mac_cache")
    inputs_file = tmp_path / "inputs.json"
    inputs.record(mac, inputs_file, publish=True, built_on="mac-mini")
    cache.write_json(mac / "pubchem" / "syn60-2519.json", ["Caffeine", "Theine"])    # next week's run
    inputs.record(mac, tmp_path / "newer.json", publish=True, built_on="mac-mini")
    monkeypatch.setenv(inputs.MAC_CACHE_ENV, str(mac))
    local = tmp_path / "raw_cache"
    local.mkdir()
    (local / "kept.json").write_text("{}")
    with pytest.raises(SystemExit, match="built by the Mac mini"):
        inputs.sync(root=local, inputs_file=inputs_file)
    assert (local / "kept.json").exists()                                # left as it was


def test_the_mac_job_can_keep_its_cache_outside_the_checkout(tmp_path):
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-c", "from moleculefinder_etl import config; print(config.RAW_CACHE)"],
                         capture_output=True, text=True, check=True,
                         env={**__import__("os").environ, "MFETL_RAW_CACHE": str(tmp_path / "c")})
    assert out.stdout.strip() == str(tmp_path / "c")


# ── the kept copy is exact, checked and read-only (brief PASTED-2, 2026-12-22) ─
def _mac_built(tmp_path: Path, monkeypatch) -> tuple[Path, Path, Path]:
    """The weekly job's cache, recorded, with the pointer main would commit; and where the kept copy goes."""
    run, inputs_file, kept = _cache(tmp_path / "run_cache"), tmp_path / "inputs.json", tmp_path / "inputs-main"
    inputs.record(run, inputs_file, publish=True, built_on="mac-mini")
    monkeypatch.setattr(inputs, "INPUTS_FILE", inputs_file)
    monkeypatch.setenv(inputs.MAC_CACHE_ENV, str(kept))
    return run, inputs_file, kept


def test_finders_file_in_the_kept_copy_stops_nothing(tmp_path, monkeypatch):
    """2026-12-21, 19:53:57: Finder wrote .DS_Store into inputs-main and every sync-inputs refused."""
    run, inputs_file, kept = _mac_built(tmp_path, monkeypatch)
    __import__("shutil").copytree(run, kept)
    (kept / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
    (kept / "pubchem" / "._props-2519.json").write_bytes(b"\x00\x05\x16\x07")
    local = tmp_path / "raw_cache"
    fp = inputs.sync(root=local, inputs_file=inputs_file)
    assert inputs.verify(local, inputs_file) == fp
    assert not [p for p in local.rglob("*") if p.name.startswith("._") or p.name == ".DS_Store"]    # nor carried on


def test_the_kept_copy_is_exact_read_only_and_syncs_writable(tmp_path, monkeypatch):
    run, inputs_file, kept = _mac_built(tmp_path, monkeypatch)
    (run / ".DS_Store").write_bytes(b"x")
    staged = tmp_path / "inputs-main.new"
    for _ in range(2):                                                   # a second week replaces a read-only copy
        fp = inputs.stage(run, staged)
        assert inputs.keep(staged, kept) == fp and not staged.exists()
    assert not kept.with_name("inputs-main.old").exists() and not (kept / ".DS_Store").exists()
    assert inputs.fingerprint(inputs.manifest(kept)) == fp
    with pytest.raises(PermissionError):
        (kept / ".DS_Store").write_bytes(b"x")                           # what Finder tried
    with pytest.raises(PermissionError):
        (kept / "pubchem" / "props-2519.json").write_text("{}")
    local = tmp_path / "raw_cache"
    inputs.sync(root=local, inputs_file=inputs_file)
    cache.write_json(local / "pubchem" / "syn60-5793.json", ["Glucose"])     # a pinned build can add to its copy
    (local / "pubchem" / "props-2519.json").write_text("{}")
    inputs.sync(root=local, inputs_file=inputs_file)                         # and be replaced again
    inputs.unlock(kept)


@pytest.mark.parametrize("late, says", [
    (lambda r: (r / "pubchem" / "syn60-5793.json").write_text("[]"), "pubchem/syn60-5793.json: extra"),
    (lambda r: (r / "pubchem" / "props-2519.json").write_text("{}"), "pubchem/props-2519.json: changed"),
    (lambda r: (r / "pubchem" / "syn60-2519.json").unlink(), "pubchem/syn60-2519.json: missing"),
    (lambda r: (r / "wikidata" / "descriptions.json").write_text(
        (r / "wikidata" / "descriptions.json").read_text().replace('"entries": {', '"entries": {"5793": {"desc": "sugar"}, ')),
     "wikidata/descriptions.json entry 5793: extra"),
])
def test_a_cache_written_after_the_record_is_caught_at_the_copy_by_name(tmp_path, monkeypatch, late, says):
    run, _, kept = _mac_built(tmp_path, monkeypatch)
    late(run)
    with pytest.raises(inputs.InputsMismatch, match=says):
        inputs.stage(run, tmp_path / "inputs-main.new")
    assert not kept.exists()


def test_a_staged_copy_that_changed_before_the_swap_leaves_the_kept_one(tmp_path, monkeypatch):
    run, _, kept = _mac_built(tmp_path, monkeypatch)
    staged = tmp_path / "inputs-main.new"
    inputs.stage(run, staged)
    inputs.keep(staged, kept)
    inputs.stage(run, staged)
    inputs.unlock(staged)
    (staged / "stray.json").write_text("{}")
    with pytest.raises(inputs.InputsMismatch, match="stray.json: extra"):
        inputs.keep(staged, kept)
    assert kept.exists() and not (kept / "stray.json").exists()
    inputs.unlock(kept)


def test_a_refused_sync_names_the_files_first_and_on_one_line(tmp_path, monkeypatch):
    run, inputs_file, kept = _mac_built(tmp_path, monkeypatch)
    __import__("shutil").copytree(run, kept)
    for n in range(7):
        (kept / "pubchem" / f"new-{n}.json").write_text("{}")
    local = _cache(tmp_path / "raw_cache")
    before = inputs.manifest(local)
    with pytest.raises(SystemExit) as e:
        inputs.sync(root=local, inputs_file=inputs_file)
    said = str(e.value)
    assert said.startswith("the inputs differ from main's record: pubchem/new-0.json: extra; ") and "\n" not in said
    assert "and 2 more" in said and str(kept) in said and inputs.manifest(local) == before


def test_the_record_is_the_exports_last_act():
    """Anything after it could write to the cache the record has just described."""
    import inspect
    lines = [x.strip() for x in inspect.getsource(pipeline.stage_export).splitlines() if x.strip()]
    assert lines[-2].startswith("inputs.after_export()") and lines[-1] == "return path"
