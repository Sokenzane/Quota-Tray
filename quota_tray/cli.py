"""Command line: start the tray app, or run one of the helper modes."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import traceback
from typing import List, Optional

from . import __version__, i18n, paths


def _profile_id(value: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{6,64}", value):
        raise argparse.ArgumentTypeError("not a profile id")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="QuotaTray",
        description="Remaining AI quota (Claude, ChatGPT, Gemini) in the Windows notification area.")
    parser.add_argument("--demo", action="store_true",
                        help="fake data and a test menu to trigger every state (nothing real is read or written)")
    parser.add_argument("--lang", choices=i18n.SUPPORTED, help="force the language (default: automatic)")
    parser.add_argument("--test-sound", choices=["reset", "low"], help="play a sound and exit")
    parser.add_argument("--statusline", action="store_true",
                        help="Claude Code status line hook: JSON on stdin (used by Claude Code)")
    parser.add_argument("--install-statusline", action="store_true",
                        help="show how to connect Claude Code (use with --apply to do it)")
    parser.add_argument("--apply", action="store_true", help="with --install-statusline: write the setting")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--chain", action="store_true",
                        help="with --install-statusline --apply: keep an existing status line")
    choice.add_argument("--drop-chain", action="store_true",
                        help="with --install-statusline --apply: stop running the command an older Quota-Tray hook ran")
    parser.add_argument("--profile", type=_profile_id, help=argparse.SUPPRESS)  # written in the hook itself
    parser.add_argument("--check-assets", action="store_true", help=argparse.SUPPRESS)  # used by the release check
    parser.add_argument("--version", action="version", version=f"Quota-Tray {__version__}")
    return parser


def _set_dpi_awareness() -> None:
    """Crisp tray icon on scaled displays."""
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        pass


def _run_tray(demo: bool) -> int:
    from .app import TrayApp
    from .instance import SingleInstance

    _set_dpi_awareness()
    lock = SingleInstance()
    try:
        if not demo and not lock.acquire():
            return 0  # already running
    except OSError as error:
        from . import dialogs

        dialogs.tell(i18n.t("instance.failed", code=getattr(error, "winerror", error.errno)))
        return 1
    try:
        TrayApp(demo=demo).run()
    except Exception:
        # The packaged app has no console: keep the error where the user can find it
        # (in the demo, that is the demo's own throw-away folder).
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            paths.error_log().write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        raise
    finally:
        lock.release()
    return 0


def _isolate_demo() -> str:
    """Points every settings path at a fresh temporary folder: the demo never touches real files."""
    import tempfile

    folder = tempfile.mkdtemp(prefix="quota-tray-demo-")
    os.environ["QUOTA_TRAY_DATA_DIR"] = folder
    return folder


def _check_assets() -> int:
    """Prints which provider logos the app can load (the packaged exe must ship them all)."""
    from .icon import logo_image
    from .providers import PROVIDERS
    from .statusline import _write_stdout

    def usable(key: str) -> bool:  # the file must decode into a visible shape, not just exist
        logo = logo_image(key, 16, (255, 255, 255, 255))
        return logo is not None and logo.getchannel("A").getbbox() is not None

    missing = [p.key for p in PROVIDERS if not usable(p.key)]
    _write_stdout("missing logos: " + ", ".join(missing) if missing else "assets ok")
    return 1 if missing else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.demo and (args.statusline or args.install_statusline or args.check_assets or args.test_sound):
        parser.error("--demo cannot be combined with another mode")
    if args.statusline:  # called very often by Claude Code: import as little as possible
        from . import statusline

        statusline.main(args.lang, args.profile)
        return 0
    if args.check_assets:
        return _check_assets()
    folder = _isolate_demo() if args.demo else None  # before anything is read: the demo reads nothing real
    try:
        return _run_mode(args, folder is not None)
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)


def _run_mode(args: argparse.Namespace, demo: bool) -> int:
    from .config import Config

    i18n.set_language(args.lang or Config.load().language)
    if args.install_statusline:
        from . import statusline_setup

        return statusline_setup.run_cli(args.apply, args.chain, args.drop_chain)
    if args.test_sound:
        from . import sounds

        sounds.play_now(args.test_sound)
        return 0
    return _run_tray(demo)
