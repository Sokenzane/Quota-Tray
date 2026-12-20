# Changelog

All notable changes to Quota-Tray are listed here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## Contents

- [Unreleased](#unreleased)
- [1.1.1](#111)
- [1.1.0](#110)
- [1.0.0](#100)

## Unreleased

## 1.1.1

### Added

- **One icon per service** (right-click > Icon): a separate tray icon for each service shown, each with its own figure and tooltip, in the chosen style, instead of one rotating icon. Off by default.

### Changed

- A figure assumed after a reset is marked with `~` (`~100%`) in the tooltip, the details window and Claude Code's status line: nothing has been measured since, and the quota may already have been used, for example from the Claude app. Such figures no longer enter the 24-hour chart, and no forecast is made from them.
- Claude's details show *Last reading from the terminal* with its time, and each window keeps the time of its own reading (shown when it is older than the latest one).
- Build: Pillow 13.0.0, pytest 9.2 or later, and the latest major versions of the artifact and release actions used by the release workflow.
- The Claude "no data" text explains that its figures come from Claude Code in a terminal, not the Claude app or the VS Code extension, and that the name opens the usage page on claude.ai.

## 1.1.0

### Added

- **Gemini**, read through Google's official Antigravity CLI (`agy usage --json`, version 1.5.22 or later), at most every two minutes. Quota-Tray never reads the Google login.
- **New default icon**: each service's logo at full size with its remaining quota in a badge, one service after the other (also with a single service). Logos are Simple Icons and lobe-icons marks, via ai-usagebar, and also appear in the details window.
- **Icon style** (right-click > Icon): logo and percentage, or the double bar (two services at once, then the next ones); rotation every 3, 5 or 10 seconds.
- **Providers** menu to hide or show each service; `order` in `config.json` sets their order.
- **Forecast** in the details window: "On pace: ~20% left at reset", "At this rate, runs out around 15:20".
- **Windows notifications** at each reset and when a window drops under 10 % (menu > Notifications).
- **Follow the active tool**: the icon stays on the service whose app, terminal or editor you are using (program names, terminal titles and agent start times stay in memory).
- **History**: a small chart of the last 24 hours per service in the details window, from about eight days of local history (menu > Keep a history, with a warning if deletion fails).
- **Usage pages**: click a service's name in the details window to open its official usage page (Claude, ChatGPT).
- **⚠ in the tooltip** when a service will run out before its reset at the current pace.
- **Demo test menu** (`--demo`): trigger a reset, a low quota, the ⚠ forecast, a full quota, missing data or a tool in the foreground, with a fake 24-hour history.
- **Settings**: low-quota alert under 5, 10 or 20 %; **Providers > Put first** to order the services; colour thresholds `warn_threshold` and `critical_threshold` in `config.json`.
- On a reset, the icon jumps to the service concerned while it flashes.

### Changed

- The tooltip shortens to the limiting window of each service when the full lines do not fit.
- A service whose tool is not on the PC (no Codex sessions, no `agy`) is hidden instead of showing "no data".
- The optional user logo folder is gone: logos are built in.

### Fixed (from a full review before release)

- A Windows mutex now lasts for the entire normal run, per session and data folder path. Startup reports a lock creation error and stops.
- The demo uses a temporary folder. Startup, connection and opening the settings folder are disabled.
- Claude Code setup checks the approved settings again, preserves the first backup and compares the version displaced on Windows. Recovery copies block a retry pending review. Interrupted setup can suspend forwarding. A cleanup failure leaves the approved command in place.
- Reconnect older hooks in the intended profile and choose `--chain` or `--drop-chain` when a saved command is found. Unreadable commands stop setup before backup.
- Gemini refreshes in the background. Version and usage each have a 15-second output timeout. Chained commands have 10 seconds. Windows jobs control descendants even after the parent exits. Slow local files can still delay a poll.
- Menu updates run on the Windows icon thread and failed refreshes are retried.
- A reset that was already replaced by the next one between two readings is still announced; a quota that is already low at startup is announced too, and so is a reset whose window was missing from a reading.
- Codex sessions are sorted by modification time. The reader searches up to 20 files, up to the last 8 MiB of each. **Refresh** clears the file list cache.
- Invalid dates, malformed readings and unexpected settings are handled. Configuration saves and history rewrites use temporary files. Failed history reads defer pruning.
- The details window fits small screens (a compact version without forecasts and charts, scrolling if needed) and opens on the screen of the tray.
- Follow the active tool reads a window title only for terminals.
- Claude figures, alerts and charts follow the most recently updated valid settings profile. Unmarked caches and old unscoped chart points are ignored for display. Each settings folder defines one profile, even across login changes.
- Percentages outside 0–100 and Codex limits other than the general one are ignored.

Thanks to [ai-usagebar](https://github.com/akitaonrails/ai-usagebar) and [TaskbarQuota](https://github.com/zioder/TaskbarQuota) for ideas (rotation, forecast, Antigravity CLI). No code was copied.

## 1.0.0

First public release.

### Added

- Tray icon with two bars (top Claude, bottom ChatGPT) that empty as the quota drops: green, amber, red. A coloured dot tells the bars apart, and the icon shows the window that limits you first (5 hours or 7 days).
- Tooltip with the remaining quota and the reset time of each window; details window on left click, with the age of the data.
- Reset notification: the icon flashes for 10 seconds and a soft "tu-tut" plays. A quieter "tut-tu" plays when a window drops under 10 %. Sounds are generated by the app, no Windows sound is used.
- ChatGPT figures read from Codex's local session files; Claude figures received from Claude Code's status line.
- **Connect Claude Code...** menu item (and `--install-statusline`) to set up the status line safely: backup of `settings.json`, and an existing status line can be kept next to ours.
- English and French interface, following the Windows language until you choose (menu > Language, or `--lang`).
- Start with Windows, single instance, optional logos in the details window.
- Windows build with PyInstaller (`build.bat`), GitHub Actions tests, build and release.
