"""Checks that a built QuotaTray.exe really works as the Claude Code status line hook.

    py -3 tools/smoke_exe.py dist/QuotaTray/QuotaTray.exe

The packaged app has no console, so this is the part most likely to break after packaging:
the exe must read JSON on stdin, print a line and write the quota file.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PAYLOAD = {"rate_limits": {"five_hour": {"used_percentage": 28, "resets_at": 1797716655},
                           "seven_day": {"used_percentage": 39, "resets_at": 1798194323}}}


def main(exe: str) -> int:
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, QUOTA_TRAY_DATA_DIR=folder)
        result = subprocess.run([exe, "--statusline", "--lang", "en"], input=json.dumps(PAYLOAD).encode(),
                                capture_output=True, env=env, timeout=120)
        output = result.stdout.decode("utf-8", "replace").strip()
        print("exit code:", result.returncode)
        print("output   :", output)
        saved = Path(folder) / "claude.json"
        if result.returncode != 0 or "5h 72%" not in output or not saved.exists():
            print("FAILED: the exe did not behave as the status line hook", file=sys.stderr)
            return 1
        print("saved    :", json.loads(saved.read_text(encoding="utf-8")))
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
