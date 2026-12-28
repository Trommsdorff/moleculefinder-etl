"""One changed launchd file, installed and its job reloaded (brief ../PASTED-9-BACKGROUND-LANE-PROMPT.md line 11).

The publish gate calls ``install`` after a green publish for each ``scripts/mac/*.plist`` a brief changed (an approval of
the kind ``safety`` let it change). Plain code, no agent. It touches only labels ``com.137finder.moleculefinder.*`` whose
file carries the same name, and only files in ``~/Library/LaunchAgents``. A file that does not load puts the old one back
and loads that.

A JOB THAT IS RUNNING is never reloaded under itself (``launchctl bootout`` ends it, and the brief runner that publishes
its own new times IS such a job): a small process of its own session waits until the job has ended, then reloads it, and
writes what happened. Every result goes into ``trust-reports/launchd-last-reload.json`` beside the reports; a reload that
failed is an item in COWORK-TODAY.md (``cowork.launchd_items``).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

LABEL = re.compile(r"com\.137finder\.moleculefinder\.[a-z0-9-]+")
AGENTS = Path.home() / "Library" / "LaunchAgents"
RESULT = "launchd-last-reload.json"
OUT = Path.home() / "137" / "moleculefinder" / "trust-reports"
WAIT_S = 26 * 3600                    # the longest a job may run is the brief runner's 22 h
POLL_S = 20
TRIES, TRY_S = 6, 3                   # launchd needs a moment between a bootout and the bootstrap


def _launchctl(*args: str) -> tuple[int, str]:
    r = subprocess.run(["/bin/launchctl", *args], capture_output=True, text=True, check=False, timeout=60)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _domain() -> str:
    return f"gui/{os.getuid()}"


def refusal(plist: Path) -> str | None:
    """Why this file is not one the step may install."""
    try:
        label = str(plistlib.loads(plist.read_bytes()).get("Label") or "")
    except Exception as e:                                   # noqa: BLE001 (any unreadable file is refused)
        return f"it is not a readable launchd file ({type(e).__name__})"
    if not LABEL.fullmatch(label):
        return f"its label {label or '(none)'} is not one of com.137finder.moleculefinder.*"
    if plist.name != f"{label}.plist":
        return f"its label {label} is not its file name"
    return None


def running(label: str, ctl=_launchctl) -> bool:
    rc, text = ctl("print", f"{_domain()}/{label}")
    return rc == 0 and bool(re.search(r"^\s*(state = running|pid = \d+)", text, re.MULTILINE))


def _load(dest: Path, label: str, ctl, sleep) -> str | None:
    """bootout (if loaded), bootstrap, and a look that it is loaded: None, or why not."""
    ctl("bootout", f"{_domain()}/{label}")
    said = ""
    for i in range(TRIES):
        rc, text = ctl("bootstrap", _domain(), str(dest))
        if rc == 0 and ctl("print", f"{_domain()}/{label}")[0] == 0:
            return None
        said = " ".join(text.split())[:200] or f"exit {rc}"
        if i < TRIES - 1:
            sleep(TRY_S)
    return said


def reload_now(plist: Path, agents: Path = AGENTS, ctl=_launchctl, sleep=time.sleep) -> dict:
    """Install ``plist`` and load it; on a failure put the old file back and load that. {"ok", "label", "words"}"""
    why = refusal(plist)
    if why:
        return {"ok": False, "label": plist.stem, "words": f"not installed: {why}"}
    label, dest = plist.stem, agents / plist.name
    old = dest.read_bytes() if dest.exists() else None
    if old == plist.read_bytes() and ctl("print", f"{_domain()}/{label}")[0] == 0:
        return {"ok": True, "label": label, "words": "already installed and loaded"}
    agents.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(plist, dest)
    said = _load(dest, label, ctl, sleep)
    if said is None:
        return {"ok": True, "label": label, "words": "installed and its job reloaded"}
    if old is None:
        dest.unlink(missing_ok=True)
        return {"ok": False, "label": label, "words": f"the new job did not load ({said}); its file was removed again"}
    dest.write_bytes(old)
    back = _load(dest, label, ctl, sleep)
    return {"ok": False, "label": label, "words": f"the new file did not load ({said}); the old one is back "
            + ("and loaded" if back is None else f"but did not load either ({back}): a person looks now")}


def record(out: Path, result: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    f = out / RESULT
    try:
        rows = json.loads(f.read_text())
    except (OSError, ValueError):
        rows = []
    rows.append({"time": dt.datetime.now(dt.UTC).astimezone().isoformat(timespec="seconds"), **result})
    f.write_text(json.dumps(rows[-50:], indent=1) + "\n")


def install(plist: Path, state_dir: Path, log=print, out: Path = OUT, agents: Path = AGENTS, ctl=_launchctl, spawn=None) -> dict:
    """The gate's step: now when the job is idle; after it has ended when it is running (its own small process)."""
    why = refusal(plist)
    if why:
        r = {"ok": False, "label": plist.stem, "words": f"not installed: {why}"}
        record(out, r)
        return r
    if not running(plist.stem, ctl):
        r = reload_now(plist, agents, ctl)
        record(out, r)
        return r
    # its own copy of the file and of this code: the checkout this runs from is replaced by the next job
    keep = state_dir / "launchd-reload" / plist.stem
    keep.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(plist, keep / plist.name)
    shutil.copyfile(Path(__file__), keep / "launchd_reload.py")
    cmd = [sys.executable, "-I", str(keep / "launchd_reload.py"), str(keep / plist.name), "--out", str(out),
           "--agents", str(agents)]
    (spawn or _spawn)(cmd, keep / "log.txt")
    log(f"launchd: {plist.stem} is running, so it is reloaded when it ends")
    return {"ok": True, "label": plist.stem, "words": f"its job is running now, so it is installed and reloaded as soon as that "
            f"run ends (the result: trust-reports/{RESULT})"}


def _spawn(cmd: list[str], log: Path) -> None:
    with open(log, "a") as fh:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True, cwd="/")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="wait until a launchd job has ended, then install its file and reload it")
    p.add_argument("plist", type=Path)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--agents", type=Path, default=AGENTS)
    a = p.parse_args(argv)
    end = time.monotonic() + WAIT_S
    while running(a.plist.stem):
        if time.monotonic() > end:
            record(a.out, {"ok": False, "label": a.plist.stem, "words": "not reloaded: its job never ended in 26 hours"})
            return 1
        time.sleep(POLL_S)
    r = reload_now(a.plist, a.agents)
    record(a.out, r)
    print(r["words"])
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
