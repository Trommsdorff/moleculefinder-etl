"""Put a Resend API key into RESEND_API_KEY (.env) from the clipboard, without the key ever appearing on screen.

The morning email (docs/MAC-TRUST-REVIEWS.md section 9) sends through Resend. Garrett makes the key himself:
resend.com -> API Keys -> Create API Key, name "MoleculeFinder reviews", permission "Sending access" -> Add -> Copy.
Then, from any folder:

    /Users/garrettpoe/137/moleculefinder/moleculefinder-etl/.venv/bin/python3 /Users/garrettpoe/137/moleculefinder/moleculefinder-etl/scripts/set_resend_key_from_clipboard.py

It reads the key from the clipboard, checks with Resend that it is a real key BEFORE touching .env (a "sending access"
key is refused by Resend's read endpoints with "restricted_api_key", which proves the key is real without sending
anything), swaps it in, and clears the clipboard. It prints no key. The same line replaces a key later. Only the
morning email's step reads this file entry.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
NAME = "RESEND_API_KEY"
LOOKS_LIKE_A_KEY = re.compile(r"re_[A-Za-z0-9_]{16,}")


def check_with_resend(key: str, timeout: int = 20) -> tuple[bool, str]:
    """(is it a real key, words). Asks the domains list: 200 (a full-access key) or 401 "restricted_api_key" (a sending-only
    key, which is what we want) both prove the key is real; any other answer does not."""
    req = urllib.request.Request("https://api.resend.com/domains", headers={
        "Authorization": f"Bearer {key}", "User-Agent": "moleculefinder-trust-review/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200, "a full-access key (it works; a sending-only key is safer)"
    except urllib.error.HTTPError as e:
        try:
            name = json.loads(e.read() or b"{}").get("name", "")
        except ValueError:
            name = ""
        if e.code == 401 and name == "restricted_api_key":
            return True, "a sending-only key"
        return False, f"Resend refused it (HTTP {e.code}{': ' + name if name else ''})"
    except Exception as e:                                           # noqa: BLE001
        return False, f"could not reach Resend ({type(e).__name__})"


def put_key(env_path: Path, key: str) -> None:
    """Replace the RESEND_API_KEY line (or add it), atomically, keeping the file's mode. Prints nothing."""
    lines = env_path.read_text().split("\n") if env_path.exists() else []
    at = [i for i, ln in enumerate(lines) if ln.startswith(f"{NAME}=")]
    if len(at) > 1:
        raise ValueError(f"expected at most one {NAME} line in .env")
    if at:
        lines[at[0]] = f"{NAME}={key}"
    else:
        while lines and lines[-1] == "":
            lines.pop()
        lines += [f"{NAME}={key}", ""]
    staged = env_path.with_name(".env.new")
    staged.write_text("\n".join(lines))
    os.chmod(staged, (env_path.stat().st_mode & 0o777) if env_path.exists() else 0o600)
    os.replace(staged, env_path)


def main(clipboard: str | None = None, check=check_with_resend, env_path: Path = ENV, clear: bool = True) -> int:
    key = (subprocess.run(["pbpaste"], capture_output=True, text=True, check=False).stdout if clipboard is None else clipboard).strip()
    if not LOOKS_LIKE_A_KEY.fullmatch(key):
        print("the clipboard does not hold a Resend key (it starts re_ and has no spaces); copy the key in Resend first. Nothing changed.")
        return 1
    ok, words = check(key)
    if not ok:
        print(f"{words}. .env untouched.")
        return 1
    try:
        put_key(env_path, key)
    except ValueError as e:
        print(f"{e}; nothing changed")
        return 1
    if clear:
        subprocess.run(["pbcopy"], input="", text=True, check=False)
    print(f"{NAME} saved in .env ({len(key)} characters, {words}); clipboard cleared. The key is not shown anywhere.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
