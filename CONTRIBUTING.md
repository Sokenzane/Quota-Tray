# Contributing to Quota-Tray

Thanks for your interest! Quota-Tray is a small project: a few Python modules and two dependencies (`pystray`, `Pillow`). Keeping it small and private is part of the goal.

## Contents

- [Report a bug or suggest an idea](#report-a-bug-or-suggest-an-idea)
- [Set up](#set-up)
- [Code guidelines](#code-guidelines)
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
run.bat --demo               # fake data, a reset after 8 seconds
py -3 tools/make_assets.py   # redraws assets/quota-tray.ico, assets/logo.png and docs/icon-states.png
build.bat                    # builds dist\QuotaTray.zip with PyInstaller
```

Layout of `quota_tray/`: `app.py` (tray, menu, loop), `cli.py` (options), `icon.py` (icon drawing), `detail_ui.py` (details window), `codex_reader.py` and `claude_reader.py` (the two data sources), `statusline.py` and `statusline_setup.py` (Claude Code hook and its setup), `monitor.py` (reset and low-quota detection), `sounds.py`, `i18n.py` (texts), `formatting.py`, `model.py`.

## Code guidelines

- **No network access, no credentials.** The app must never open a connection, nor read `auth.json`, `.credentials.json` or similar files. Read the quota fields you need and nothing else.
- **Two dependencies only** (`pystray`, `Pillow`) plus the standard library. Ask before adding one.
- **Python 3.9+**, type hints on functions, `from __future__ import annotations`. Keep modules small and single-purpose.
- **No hard-coded UI text**: every string lives in `quota_tray/i18n.py`, in English and French.
- **Tests for logic, not for pixels of the tray.** Anything that can run without a display should have a test in `tests/`. Windows-only calls (`ctypes`, `winsound`, `msvcrt`) must fail quietly elsewhere so tests run everywhere.
- **The packaged exe has no console**: `sys.stdout` and `sys.stdin` can be `None`. Do not `print` in the tray path; write problems to `error.log` instead.
- Code, comments and docs in English (the French README is a translation), 4-space indentation, CRLF in `.bat` files (handled by `.editorconfig` and `.gitattributes`).
- Do not add the logos of Claude or ChatGPT to the repository.

## Add a language

1. In `quota_tray/i18n.py`, add the two-letter code to `SUPPORTED`, a list of short weekday names to `WEEKDAYS`, and a block to `STRINGS`. Copy the `"en"` block and translate it; keys you leave out fall back to English. Keep the `{placeholders}` as they are.
2. In `quota_tray/app.py`, add an item for the language in the `languages` submenu of `_menu()` and in `config.py` add the code to `LANGUAGE_CHOICES`.
3. `tests/test_i18n.py` checks that placeholders match English; run `py -3 -m pytest`.
4. Try it with `run.bat --demo --lang=xx`, and look at the details window (left click) and the tooltip: nothing should be cut off (tooltips are limited to 127 characters).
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
