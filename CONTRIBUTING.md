# Contributing to Quota-Tray

Thanks for your interest! Quota-Tray is a small project: a few Python modules and two dependencies (`pystray`, `Pillow`). Keeping it small and private is part of the goal.

## Contents

- [Report a bug or suggest an idea](#report-a-bug-or-suggest-an-idea)
- [Set up](#set-up)
- [Code guidelines](#code-guidelines)
- [Add a service](#add-a-service)
- [Add a language](#add-a-language)
- [Pull requests](#pull-requests)
- [Release (maintainer)](#release-maintainer)

## Report a bug or suggest an idea

Open an [issue](https://github.com/Sokenzane/Quota-Tray/issues/new/choose). For a bug, your Quota-Tray version, your Windows version and the content of `error.log` (settings folder, if the app crashed) help a lot. Remove anything personal first.

## Set up

You need Python 3 for Windows (the `py` launcher).

```
py -3 -m pip install -r requirements-dev.txt
py -3 -m pytest              # the tests also run on Linux and macOS
run.bat --demo               # fake data and a "Demo: test" menu to trigger every state
py -3 tools/make_assets.py   # redraws assets/quota-tray.ico, assets/logo.png and docs/icon-styles.png
build.bat                    # builds dist\QuotaTray.zip with PyInstaller
```

Layout of `quota_tray/`: `app.py` (tray, menu, loop), `cli.py` (options), `providers.py` (the list of services), `icon.py` (icon drawing) and `frames.py` (rotation), `detail_ui.py` (details window), `claude_reader.py`, `codex_reader.py` and `gemini_reader.py` (the data sources), `statusline.py` and `statusline_setup.py` (Claude Code hook and its setup), `monitor.py` (reset and low-quota detection), `pacing.py` (forecast), `sounds.py`, `i18n.py` (texts), `formatting.py`, `model.py`, `assets/` (logo masks).

## Code guidelines

- **No network access, no credentials.** The app must never open a connection, nor read `auth.json`, `.credentials.json` or similar files. A service's own official command (like `agy usage --json`) is fine: run it without a window, with a time limit, and not more than every couple of minutes. Read the quota fields you need and nothing else.
- **Two dependencies only** (`pystray`, `Pillow`) plus the standard library. Ask before adding one.
- **Python 3.9+**, type hints on functions, `from __future__ import annotations`. Keep modules small and single-purpose.
- **No hard-coded UI text**: every string lives in `quota_tray/i18n.py`, in English and French.
- **Tests for logic, not for pixels of the tray.** Anything that can run without a display should have a test in `tests/`. Windows-only calls (`ctypes`, `winsound`, `msvcrt`) must fail quietly elsewhere so tests run everywhere.
- **The packaged exe has no console**: `sys.stdout` and `sys.stdin` can be `None`. Do not `print` in the tray path; write problems to `error.log` instead.
- Code, comments and docs in English (the French README is a translation), 4-space indentation, CRLF in `.bat` files (handled by `.editorconfig` and `.gitattributes`).
- Service logos come from open icon sets (Simple Icons, lobe-icons): add the source and license to `THIRD_PARTY_NOTICES.md`.

## Add a service

1. Write a reader in `quota_tray/` that returns a `ProviderData` (see `gemini_reader.py`): `available=False` when the service's tool is not on the PC, empty windows when it is there but has no data yet, and the last good reading when a read fails. Give it tests with fake data in `tests/`.
2. Add a `Provider` (key, name, colour) to `PROVIDERS` in `providers.py` and its reader to `real_readers()`, in the same order.
3. Add its monochrome SVG mark to `assets/providers/<key>.svg`, run `py -3 tools/make_provider_masks.py` (needs `pip install cairosvg`), and credit it in `THIRD_PARTY_NOTICES.md`.
4. Add `"detail.no_data_<key>"` in English and French in `i18n.py`, and a line to the READMEs.

## Add a language

1. In `quota_tray/i18n.py`, add the two-letter code to `SUPPORTED`, a list of short weekday names to `WEEKDAYS`, and a block to `STRINGS`. Copy the `"en"` block and translate it; keys you leave out fall back to English. Keep the `{placeholders}` as they are.
2. In `quota_tray/app.py`, add a `choice(...)` for the language in the `languages` submenu of `_menu()`, and in `config.py` add the code to `LANGUAGE_CHOICES`.
3. `tests/test_i18n.py` checks that placeholders match English; run `py -3 -m pytest`.
4. Try it with `run.bat --demo --lang=xx`, and look at the menu, the details window (left click) and the tooltip: nothing should be cut off (tooltips are limited to 127 characters).
5. Mention the language in the "Language" section of both READMEs.

## Pull requests

1. Fork, create a branch, make your change.
2. Run `py -3 -m pytest` and, if you touched the tray, sounds or the details window, test on Windows.
3. Add a line to `CHANGELOG.md` under **Unreleased**.
4. Open the pull request and fill in the checklist.

By contributing, you agree that your contribution is licensed under the [GPL-3.0](LICENSE), like the rest of the project.

## Release (maintainer)

1. Update `__version__` in `quota_tray/__init__.py`.
2. Move the **Unreleased** notes in `CHANGELOG.md` under the new version.
3. Commit, then tag: `git tag v1.1.0` and `git push --tags`.
4. GitHub Actions runs the tests, checks that the tag matches `__version__`, builds `QuotaTray.zip`, checks that the built exe works as the Claude Code hook (`tools/smoke_exe.py`), and publishes the release with the CHANGELOG notes and the zip's SHA-256. The README download link always points to the latest release.
