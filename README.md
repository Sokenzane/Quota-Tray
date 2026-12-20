<p align="center">
  <img src="https://raw.githubusercontent.com/Sokenzane/Quota-Tray/main/assets/logo.png" width="96" alt="Quota-Tray logo">
</p>

<h1 align="center">Quota-Tray</h1>

<p align="center">
  See how much <b>Claude</b>, <b>ChatGPT</b> and <b>Gemini</b> you have left, right next to the Windows clock.<br>
  A tiny tray icon with each service's logo and remaining quota, reset times, a forecast, and a soft sound when your quota comes back. Windows 10 and 11.
</p>

<p align="center">
  <a href="https://github.com/Sokenzane/Quota-Tray/releases/latest"><img src="https://img.shields.io/github/v/release/Sokenzane/Quota-Tray?label=download" alt="Latest release"></a>
  <a href="https://github.com/Sokenzane/Quota-Tray/actions/workflows/build.yml"><img src="https://github.com/Sokenzane/Quota-Tray/actions/workflows/build.yml/badge.svg" alt="Build"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-blue" alt="License: GPL-3.0"></a>
</p>

<p align="center">
  <a href="https://github.com/Sokenzane/Quota-Tray/releases/latest/download/QuotaTray.zip"><b>Download QuotaTray.zip</b></a>
  &nbsp;·&nbsp; <a href="README.fr.md">Lire en français</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Sokenzane/Quota-Tray/main/docs/icon-styles.png" width="720" alt="The tray icon styles: each service's logo with its remaining percentage in a badge, one after the other, or the double bar">
</p>

## Contents

- [Why Quota-Tray?](#why-quota-tray)
- [Download](#download)
- [First launch](#first-launch)
- [Reading the icon](#reading-the-icon)
- [Customise the icon](#customise-the-icon)
- [Follow the active tool](#follow-the-active-tool)
- [Connect Claude Code](#connect-claude-code)
- [Gemini](#gemini)
- [Where the numbers come from](#where-the-numbers-come-from)
- [Security and privacy](#security-and-privacy)
- [Language](#language)
- [Settings and files](#settings-and-files)
- [Command line](#command-line)
- [Run or build from source](#run-or-build-from-source)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Credits](#credits)
- [License](#license)

## Why Quota-Tray?

These services limit how much you can use them in a 5-hour window and a 7-day window, and you only find out when you hit the wall. Quota-Tray keeps the answer one glance away:

- **One icon for all your services**: each one's logo with its remaining quota, one after the other, or two at once with the double bar.
- **Hover** for the exact figures and the reset times.
- **Click** for a small window with both windows of each service and a **forecast**: *"At this rate, runs out around 15:20"*.
- **Soft sound, notification and flashing icon** the moment a window resets, and a quieter alert when you drop under 10 %.
- **Private and light**: Quota-Tray itself never goes online, needs no account and never reads your passwords or login tokens.

## Download

**[Download QuotaTray.zip](https://github.com/Sokenzane/Quota-Tray/releases/latest/download/QuotaTray.zip)**, unzip it anywhere (for example `C:\Tools\QuotaTray`) and run `QuotaTray.exe`. No installer, no admin rights, nothing else to install. Release notes and previous versions are on the [Releases](https://github.com/Sokenzane/Quota-Tray/releases) page, with the SHA-256 of each zip (see [SECURITY.md](SECURITY.md#verifying-a-download)).

> The exe is not code-signed, so Windows SmartScreen may show *"Windows protected your PC"*: click **More info**, then **Run anyway**. Some antivirus tools are also wary of apps packaged this way. If in doubt, [build it yourself](#run-or-build-from-source): the whole source is here.

## First launch

1. Run `QuotaTray.exe`. The icon appears next to the clock. If you do not see it, Windows may have put it under the **^** arrow: drag it onto the taskbar to keep it visible.
2. **Hover** the icon for the figures, **left-click** for the details window.
3. **Right-click** for the menu:

| Menu item | What it does |
|---|---|
| Details | Opens the details window (same as a left click) |
| Refresh | Reads the data right now |
| Providers | Turns each service on or off in the icon; **Put first** changes their order |
| Icon | Logo and percentage, or double bar, one icon per service, and the rotation speed, see [Customise the icon](#customise-the-icon) |
| Sound | Turns the sounds on or off |
| Notifications | Turns the Windows notifications on or off |
| Low quota alert | When the low-quota sound and notification come: under 5, 10 (default) or 20 % |
| Follow the active tool | The icon stays on the service whose app or terminal you are using, see [Follow the active tool](#follow-the-active-tool) |
| Keep a history | Keeps the readings for the chart in the details window (turning it off requests deletion) |
| Start with Windows | Launches Quota-Tray at every sign-in |
| Connect Claude Code... | One-time setup to get Claude's figures, see [below](#connect-claude-code) |
| Language | Automatic, English or Français |
| Open settings folder | Opens the folder where Quota-Tray keeps its files |
| Quit | Closes the app |

Each service shows up on its own once its tool is on your PC: ChatGPT as soon as you have used Codex, Gemini as soon as the Antigravity CLI is installed (see [Gemini](#gemini)). For Claude, do the one-time [connection](#connect-claude-code).

## Reading the icon

By default the icon shows **one service at a time**: its logo at full size, with the quota you have left in a small badge in the corner. It moves to the next service every 5 seconds.

- **Colour of the figure (or bar)**: green above 50 % left, amber from 50 % to 20 %, red below 20 %.
- **Which window?** The figure is the window that will limit you first: the lower of the 5-hour and the 7-day windows.
- **`--`** or a grey bar means no data yet.
- **Reset**: when a window resets, the icon jumps to that service and flashes yellow for 10 seconds, a soft rising "tu-tut" plays and Windows shows a notification.
- **Low quota**: when a window drops under 10 % (or the threshold you chose), a softer falling "tut-tu" plays and a notification says so, once per window.
- **⚠ in the tooltip**: at your current pace, that service will run out before its next reset.
- **Tooltip**: one line per service, for example `Claude 5h 72% (21:40) · 7d 61% (Mon 08:00)`: remaining quota and reset time of each window, and the age of data older than 6 hours. Windows limits tooltips to 127 characters: when the lines are longer, the age is left out first, then each service shows only its limiting window. A `~` before a figure (`~100%`) means its reset time has passed: the quota is assumed full again, but nothing has been measured since (you may already have used some, for example from the Claude app).
- **Details window** (left click): every window of every service, the time left before each reset, a forecast at your current pace, a small chart of the last 24 hours (assumed figures are left out) and how old the data is. For Claude it reads *Last reading from the terminal*, with its time; a window missing from that reading shows the age of its own figure. On a small screen it switches to a compact version (no forecasts or charts) and scrolls with the mouse wheel if needed. Click a service's name (↗) to open its official usage page in your browser (Claude and ChatGPT; Gemini has no such page).

A window whose reset time has passed counts as 100 % again.

## Customise the icon

Right-click > **Icon**:

| Style | What you see |
|---|---|
| **Logo and percentage** (default) | One service at a time: its logo at full size and its remaining quota in a badge. Works with a single service too |
| **Double bar** | Two services at once, each a coloured dot (orange Claude, green ChatGPT, blue Gemini) and a bar that empties as the quota drops. With three services, the icon shows two, then the next one. With a single service, its 5-hour window is on top and its 7-day window below |

**One icon per service** puts a separate icon in the notification area for each service you show, with no rotation: each keeps its own figure and tooltip, in the chosen style (with the double bar, each icon shows that service's 5-hour and 7-day windows). Windows may place new icons in the hidden area (^): drag them next to the clock to keep them in view.

**Rotation speed** (3, 5 or 10 seconds) sets how long each service, or pair, stays on screen when they share one icon. **Providers** hides the services you do not want to see, and **Providers > Put first** changes their order.

The colours change at 50 % and 20 % left. To move these thresholds, set `warn_threshold` and `critical_threshold` in `config.json` while Quota-Tray is closed. The badge figures get bigger and bolder when Windows draws larger tray icons (125 % scaling and above).

## Follow the active tool

When **Follow the active tool** is on (the default), the icon stops rotating and shows the service you are using: the Claude, ChatGPT or Antigravity app, or a terminal or code editor running Claude Code, Codex or the Antigravity CLI. It keeps showing it for 15 seconds after you switch to something else, then rotates again. A reset still takes priority.

To know which tool is in front, Quota-Tray looks every 2 seconds at the program name of the foreground window. Only for a terminal does it also read the window title; for a terminal or a code editor, it looks at the names of the running programs to find an agent it started (and at when those agents started). This stays in memory: nothing is stored or sent. A CLI started through Node.js is only recognised from the terminal's title (for example *Claude Code*).

## Connect Claude Code

Claude Code passes quota information to its *status line*. To connect it to Quota-Tray, follow these steps.

1. Right-click the tray icon, then **Connect Claude Code...**
2. Confirm the change to `settings.json`. If you have a status line command, you can keep it alongside Quota-Tray’s or cancel. When replacing an older Quota-Tray hook, choose whether to keep its saved command.
3. Restart Claude Code. The Claude figure appears after Claude Code's first reply in a session.

Claude Code only provides these figures for Claude.ai subscription plans, and only after its first reply of a session, so Claude shows `--` until you have used Claude Code. They come through the status line, which only exists in Claude Code in a terminal (Windows Terminal, PowerShell, or the terminal of VS Code): the Claude desktop app and the VS Code extension do not run it, so using them does not update the figures.

For a custom profile, start Quota-Tray with the same `CLAUDE_CONFIG_DIR` as Claude Code. Reconnect after moving Quota-Tray or upgrading a hook that lacks the profile ID. A mismatched hook can still record quota, but skips the previous command. See [Command line](#command-line) for setup from a terminal.

## Gemini

Gemini's quota comes from Google's official **Antigravity CLI** (`agy`), version **1.5.22 or later**:

1. Install the Antigravity CLI and sign in once with `agy` (use the same Google account as in your other Gemini tools).
2. That's it: Quota-Tray finds `agy` (on your `PATH` or in `%LOCALAPPDATA%\agy\bin`) and runs `agy usage --json` at most every two minutes. It shows Gemini's 5-hour and weekly windows.

Quota-Tray never reads your Google login: `agy` uses its own saved session. An older `agy` is never asked for its usage (before 1.5.22 the word "usage" could be taken as a prompt). If `agy` is not installed, Gemini is simply not shown.

## Where the numbers come from

- **ChatGPT** uses local Codex sessions in `%USERPROFILE%\.codex\sessions`. Quota-Tray checks up to 20 of the newest files, searching up to the last 8 MiB of each. This may briefly put conversation text in memory. Only the general quota and its timestamps are used. Refresh after using Codex if an update is missing.
- **Claude** uses `%LOCALAPPDATA%\QuotaTray\claude.json` for the default profile and `claude-<id>.json` for each custom settings folder. The most recently updated valid profile supplies both figures, alerts and the chart. Older caches without a matching profile ID are ignored. After upgrading, use Claude Code again to populate the new cache. Switching accounts in the same folder does not create a separate profile.
- **Gemini**: the official `agy usage --json` command, at most every two minutes (see [Gemini](#gemini)). That command contacts Google with the session `agy` already has.
- **Nothing else**: Quota-Tray never opens your credential files (`auth.json`, `.credentials.json`) and keeps nothing from your conversations. Reading the figures does not consume any quota.

The app normally polls every 20 seconds and at the next known reset. Slow local reads can delay a poll. Gemini refreshes in the background at most once every two minutes.

## Security and privacy

- **Privacy**. Quota-Tray makes no network requests. Google’s `agy` uses its own session. A previous status line you keep receives the full input from Claude Code, including session details. Only keep commands you trust. Windows runs each command in a job that also stops its descendants. The output timeout is 15 seconds per `agy` command (version and usage separately) and 10 seconds for a chained command. Startup and cleanup can take extra time. No `taskkill` is used.
- **Claude Code settings**. Before changing an existing `settings.json`, Quota-Tray saves the first copy as `settings.json.bak-quota-tray`. It never replaces or validates a pre-existing backup. It checks the approved bytes again before installing the complete file. On Windows it also checks the file displaced by the replacement. If another edit is detected, it stops and attempts to restore that edit if its own version is still current.
- **Recovery**. After a conflict or interruption, close both apps and compare `settings.json`, the backup and any `settings.json.quota-tray-old*` copies in the profile folder. Preserve each version, merge your changes and move reviewed copies aside. If only cleanup failed, the approved command remains active. A `chain*.pending` file in the Quota-Tray folder suspends forwarding for that profile. Check the matching `chain*.txt` and the installed hook before moving the marker aside. If unsure, move the command file aside first. Connection stops while recovery files remain. See [SECURITY.md](SECURITY.md#what-the-app-reads-and-writes).
- **Local access**. Program names, terminal titles and agent start times used to follow the active tool stay in memory. Usage pages open in your browser when clicked.
- **Transparent build**: the release zip is built by GitHub Actions from the tagged source, with exact dependency versions, and its SHA-256 is listed on each release. The exe is not code-signed, see [Download](#download).
- **Found a problem?** Please report it privately, see [SECURITY.md](SECURITY.md).

## Language

Quota-Tray follows your Windows display language: **French** if Windows is in French, **English** otherwise. To choose, right-click the icon > **Language**; your choice is remembered. You can also force it for one launch with `QuotaTray.exe --lang=en` or `--lang=fr`.

Want to add your language? It is one block of text to translate, see [CONTRIBUTING.md](CONTRIBUTING.md#add-a-language).

## Settings and files

Everything is kept in `%LOCALAPPDATA%\QuotaTray` (menu > **Open settings folder**):

| File | Content |
|---|---|
| `config.json` | Your settings: sound, notifications, language, icon style, hidden services, service order, alert and colour thresholds |
| `history.jsonl` | About eight days of chart readings (time, service including the Claude profile ID, remaining percentage). Turning off **Keep a history** requests deletion and reports any failure |
| `claude.json` or `claude-<id>.json` | Latest quota, timestamps and profile ID. Custom IDs are 12 hexadecimal characters derived from the settings path |
| `chain.txt` | Your previous Claude Code status line, if you chose to keep it (`chain-<id>.txt` for a Claude Code profile set with `CLAUDE_CONFIG_DIR`) |
| `error.log` | Written only if the app runs into an unexpected error |
| `connect.lock` | Serialises connections and saved command reads within this data folder |
| `chain.pending` or `chain-<id>.pending` | Suspends forwarding during setup or after an interruption |

Everything in `config.json` can be changed from the menu, except the colour thresholds (`warn_threshold`, `critical_threshold`): edit them while Quota-Tray is closed.

Outside this folder, connecting Claude Code may create settings, backups, temporary files and recovery copies in its profile folder. **Start with Windows** creates `Quota-Tray.vbs` in your Startup folder. To uninstall, disable startup and restore just the previous `statusLine` entry if applicable. Check for recovery files before deleting the app and data folders.

Optional environment variables: `QUOTA_TRAY_DATA_DIR` (settings folder), `QUOTA_TRAY_CODEX_DIR` (Codex sessions folder).

## Command line

| Option | Effect |
|---|---|
| `--demo` | Fake data for three services, a fake 24-hour history, and a **Demo: test** menu to trigger a reset, a low quota, the ⚠ forecast, a full quota, missing data or a tool in the foreground at will. Nothing real is read or written |
| `--lang=en` or `--lang=fr` | Force the language for this launch |
| `--test-sound reset` or `low` | Plays a sound and exits |
| `--install-statusline` | Shows how Claude Code would be connected, changes nothing |
| `--install-statusline --apply` | Installs a hook when no existing or saved command requires a choice |
| `--install-statusline --apply --chain` | Keeps the existing command or the one saved by an older hook |
| `--install-statusline --apply --drop-chain` | Replaces an older hook without keeping its saved command. Choose only one of `--chain` and `--drop-chain` |
| `--statusline` | The hook Claude Code calls; not meant to be run by hand |
| `--version` | Prints the version |

The packaged app has no console window: run the options that print something (`--install-statusline`, `--version`) from source, or use the tray menu.

## Run or build from source

You need Python 3 for Windows (the `py` launcher).

- **Run**: double-click `run.bat`. It installs the two dependencies (`pystray`, `Pillow`) on the first launch, then starts the app without a console. Options are passed on, for example `run.bat --demo`.
- **Test**: `py -3 -m pip install -r requirements-dev.txt`, then `py -3 -m pytest`.
- **Build the exe**: double-click `build.bat`. It uses PyInstaller and produces `dist\QuotaTray\QuotaTray.exe` and `dist\QuotaTray.zip`.
- **Images**: `py -3 tools/make_assets.py` redraws the app icon, the logo and the preview above; `tools/make_provider_masks.py` turns the service logos in `assets/providers` into the masks the app uses.

## Troubleshooting

| Problem | What to try |
|---|---|
| I do not see the icon | Click the **^** arrow next to the clock and drag the icon onto the taskbar |
| ChatGPT is missing | Use Codex once: its session files hold the quota. Check that it is ticked in **Providers** |
| Claude shows `--` | Use Claude Code in a terminal (`claude`), not the desktop app or the VS Code extension: only the terminal version runs the status line. Otherwise, reconnect using the correct settings folder, restart Claude Code and send a message on a subscription plan. Look for an updated `claude.json` or `claude-<id>.json`. For an interrupted setup, follow [Recovery](#security-and-privacy) |
| Gemini is missing or shows `--` | Install the Antigravity CLI 1.5.22 or later and sign in with `agy`; `agy usage` in a terminal must show your quota. **Providers** says "not found" when `agy` cannot be found |
| The figures are hard to read | Try **Icon > Double bar**. At 125 % or 150 % Windows scaling the badge figures are bigger |
| The app does not start or disappears | One normal instance runs per Windows session and data folder path. If Windows cannot create the lock, startup stops and displays the error code. For other errors, check `error.log` if present. Remove personal details before opening an [issue](https://github.com/Sokenzane/Quota-Tray/issues/new/choose) |
| No sound or notification | Check **Sound** and **Notifications** in the menu, your Windows volume and Windows notification settings. `QuotaTray.exe --test-sound reset` tests the sound |
| Figures look old | The details window shows how old the data is, and the tooltip too when it is over 6 hours old (if there is room). Claude updates when you use Claude Code, ChatGPT when you use Codex |

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

- Service logos: [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0) and [lobe-icons](https://github.com/lobehub/lobe-icons) (MIT), as collected by [ai-usagebar](https://github.com/akitaonrails/ai-usagebar). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Ideas such as the forecast and the rotation were inspired by [ai-usagebar](https://github.com/akitaonrails/ai-usagebar) and [TaskbarQuota](https://github.com/zioder/TaskbarQuota). No code was copied.

## License

Quota-Tray is free software, released under the [GNU General Public License v3.0](LICENSE).
You can use, study, share and modify it; modified versions you distribute must stay open source under the same license and credit the original project.

Copyright © 2026 [Sokenzane](https://github.com/Sokenzane).

Quota-Tray is an independent project. It is not affiliated with, endorsed by or sponsored by Anthropic, OpenAI or Google. Claude, ChatGPT, Gemini and their logos are trademarks of their respective owners; they are only used here to show which service a figure is about.
