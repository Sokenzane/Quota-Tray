"""Checks that a built QuotaTray.exe really works as the Claude Code status line hook.

    py -3 tools/smoke_exe.py dist/QuotaTray/QuotaTray.exe

The packaged app has no console, so this is the part most likely to break after packaging:
the exe must read JSON on stdin, print a line and write the quota file. It must also ship the
provider logos (data files are easy to forget when packaging).
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PAYLOAD = {"rate_limits": {"five_hour": {"used_percentage": 28, "resets_at": 4000000000},
                           "seven_day": {"used_percentage": 39, "resets_at": 4000003600}}}


def _hook(exe: str, folder: Path, custom: bool) -> bool:
    env = dict(os.environ, QUOTA_TRAY_DATA_DIR=str(folder))
    env.pop("CLAUDE_CONFIG_DIR", None)
    args = [exe, "--statusline", "--lang", "en"]
    profile = "default"
    if custom:
        settings = folder / "profile" / "settings.json"
        env["CLAUDE_CONFIG_DIR"] = str(settings.parent)
        key = os.path.normcase(os.path.abspath(settings)).encode("utf-8", "replace")
        profile = hashlib.sha256(key).hexdigest()[:12]
        args.extend(["--profile", profile])
    result = subprocess.run(args, input=json.dumps(PAYLOAD).encode(), capture_output=True, env=env, timeout=120)
    output = result.stdout.decode("utf-8", "replace").strip()
    saved = folder / (f"claude-{profile}.json" if custom else "claude.json")
    print(saved.name, result.returncode, output)
    if list(folder.glob("claude*.json")) != [saved]:
        return False
    data = json.loads(saved.read_text(encoding="utf-8"))
    return (result.returncode == 0 and "5h 72%" in output and "7d 61%" in output
            and data.get("profile") == profile
            and all({f: data.get(k, {}).get(f) for f in v} == v for k, v in PAYLOAD["rate_limits"].items())
            and all(isinstance(data.get(k, {}).get("measured_at"), (int, float)) for k in PAYLOAD["rate_limits"]))


def main(exe: str) -> int:
    for custom in (False, True):
        with tempfile.TemporaryDirectory() as folder:
            if not _hook(exe, Path(folder), custom):
                print("FAILED: the exe did not behave as the status line hook", file=sys.stderr)
                return 1
    assets = subprocess.run([exe, "--check-assets"], capture_output=True, timeout=120)
    print("assets   :", assets.stdout.decode("utf-8", "replace").strip())
    if assets.returncode != 0 or assets.stdout.strip() != b"assets ok":
        print("FAILED: the exe does not ship the provider logos", file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
