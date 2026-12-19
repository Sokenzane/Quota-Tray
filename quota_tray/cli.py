"""Command line: start the tray app, or run one of the helper modes."""
from __future__ import annotations

import argparse
import traceback
from typing import List, Optional

from . import __version__, i18n, paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="QuotaTray",
        description="Remaining Claude and ChatGPT quota in the Windows notification area.")
    parser.add_argument("--demo", action="store_true",
                        help="fake data, with a reset 8 seconds after the start")
    parser.add_argument("--lang", choices=i18n.SUPPORTED, help="force the language (default: automatic)")
    parser.add_argument("--test-sound", choices=["reset", "low"], help="play a sound and exit")
    parser.add_argument("--statusline", action="store_true",
                        help="Claude Code status line hook: JSON on stdin (used by Claude Code)")
    parser.add_argument("--install-statusline", action="store_true",
                        help="show how to connect Claude Code (use with --apply to do it)")
    parser.add_argument("--apply", action="store_true", help="with --install-statusline: write the setting")
    parser.add_argument("--chain", action="store_true",
                        help="with --install-statusline --apply: keep an existing status line")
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
    if not demo and not SingleInstance().acquire():
        return 0  # already running
    try:
        TrayApp(demo=demo).run()
    except Exception:
        # The packaged app has no console: keep the error where the user can find it.
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            paths.error_log().write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        raise
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.statusline:  # called very often by Claude Code: import as little as possible
        from . import statusline

        statusline.main(args.lang)
        return 0
    from .config import Config

    i18n.set_language(args.lang or Config.load().language)
    if args.install_statusline:
        from . import statusline_setup

        return statusline_setup.run_cli(args.apply, args.chain)
    if args.test_sound:
        from . import sounds

        sounds.play_now(args.test_sound)
        return 0
    return _run_tray(args.demo)
