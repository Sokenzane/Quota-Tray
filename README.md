<p align="center">
  <img src="assets/logo.png" width="96" alt="Quota-Tray logo">
</p>

<h1 align="center">Quota-Tray</h1>

<p align="center">
  See how much <b>Claude</b> and <b>ChatGPT</b> you have left, right next to the Windows clock.<br>
  A tiny tray icon with two bars, reset times, and a soft sound when your quota comes back. Windows 10 and 11.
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
  <img src="docs/icon-states.png" width="640" alt="The tray icon in its different states, on a dark and a light taskbar">
</p>

## Contents

- [Why Quota-Tray?](#why-quota-tray)
- [Download](#download)
- [First launch](#first-launch)
- [Reading the icon](#reading-the-icon)
- [Connect Claude Code](#connect-claude-code)
- [Where the numbers come from](#where-the-numbers-come-from)
- [Security and privacy](#security-and-privacy)
- [Language](#language)
- [Settings and files](#settings-and-files)
- [Command line](#command-line)
- [Logos](#logos)
- [Run or build from source](#run-or-build-from-source)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Why Quota-Tray?

Both services limit how much you can use them in a 5-hour window and a 7-day window, and you only find out when you hit the wall. Quota-Tray keeps the answer one glance away:

- **Two bars in one icon**: the top bar is Claude (orange dot), the bottom bar is ChatGPT (green dot). They empty as your quota goes down.
- **Hover** for the exact figures and the reset times.
- **Click** for a small window with both windows of each service.
- **Soft sound and flashing icon** the moment a window resets, and a quieter one when you drop under 10 %.
- **Private and light**: no network access, no account, no password. It only reads two small local files.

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
| Sound | Turns the sounds on or off |
| Start with Windows | Launches Quota-Tray at every sign-in |
| Connect Claude Code... | One-time setup to get Claude's figures, see [below](#connect-claude-code) |
| Language | Automatic, English or Français |
| Open settings folder | Opens the folder where Quota-Tray keeps its files |
| Quit | Closes the app |

ChatGPT's figures show up on their own once you have used Codex. For Claude, do the one-time [connection](#connect-claude-code).

## Reading the icon

- **Bar colour**: green above 50 % left, amber from 50 % to 20 %, red below 20 %.
- **Which window?** Each bar shows the window that will limit you first: the lower of the 5-hour and the 7-day windows.
- **Grey bar**: no data yet for this service.
- **Reset**: when a window resets, the icon flashes white and yellow for 10 seconds and a soft rising "tu-tut" plays.
- **Low quota**: when a window drops under 10 %, a softer falling "tut-tu" plays, once per window.
- **Tooltip**: two lines, one per service, for example `Claude 5h 72% (21:40) · 7d 61% (Mon 08:00)`: remaining quota and reset time of each window. If the data is more than 6 hours old, the tooltip says so.

A window whose reset time has passed counts as 100 % again.

## Connect Claude Code

Claude only shares its quota with Claude Code, through its *status line*. Quota-Tray plugs into it with one click:

1. Right-click the tray icon, then **Connect Claude Code...**
2. Confirm. Quota-Tray adds a status line to Claude Code's `settings.json` (a backup is made first). If you already have a status line, it is kept and shown next to Quota-Tray's.
3. Restart Claude Code. The Claude bar fills after Claude Code's first reply in a session.

Claude Code only provides these figures for Claude.ai subscription plans, and only after its first reply of a session, so the Claude bar stays grey until you have used Claude Code.

You can also do it from a terminal (see [Command line](#command-line)): `QuotaTray.exe --install-statusline --apply`.

## Where the numbers come from

- **ChatGPT**: Codex writes your usage and reset times in its local session files (`%USERPROFILE%\.codex\sessions`). Quota-Tray reads the end of the newest one. The figures update whenever you use Codex.
- **Claude**: Claude Code hands its usage and reset times to the status line command, which saves them in `%LOCALAPPDATA%\QuotaTray\claude.json`. The figures update whenever you use Claude Code.
- **Nothing else**: no network access, and Quota-Tray never opens your credential files (`auth.json`, `.credentials.json`) or reads your conversations. Using it does not consume any quota.

The app re-reads the data every 20 seconds, and exactly at the next known reset time.

## Security and privacy

- **No network, no account**: Quota-Tray never connects to the internet and never asks for a login. It does not open your credential files (`auth.json`, `.credentials.json`) and does not keep anything from your conversations: only percentages and reset times.
- **Your Claude Code settings are safe**: before the first change, `settings.json` is copied to `settings.json.bak-quota-tray`, and that original backup is never overwritten. The new file is written in one step, so it can never be left half-written. An existing status line is only replaced if you agree, and you can keep it.
- **Transparent build**: the release zip is built by GitHub Actions from the tagged source, with exact dependency versions, and its SHA-256 is listed on each release. The exe is not code-signed, see [Download](#download).
- **Found a problem?** Please report it privately, see [SECURITY.md](SECURITY.md).

## Language

Quota-Tray follows your Windows display language: **French** if Windows is in French, **English** otherwise. To choose, right-click the icon > **Language**; your choice is remembered. You can also force it for one launch with `QuotaTray.exe --lang=en` or `--lang=fr`.

Want to add your language? It is one block of text to translate, see [CONTRIBUTING.md](CONTRIBUTING.md#add-a-language).

## Settings and files

Everything is kept in `%LOCALAPPDATA%\QuotaTray` (menu > **Open settings folder**):

| File | Content |
|---|---|
| `config.json` | Your settings: sound on/off, language |
| `claude.json` | The latest Claude quota received from Claude Code |
| `chain.txt` | Your previous Claude Code status line, if you chose to keep it |
| `logos\` | Optional logo images, see [Logos](#logos) |
| `error.log` | Written only if the app crashes |

Besides this folder, Quota-Tray only writes where you ask it to: Claude Code's `settings.json` when you connect it (backup: `settings.json.bak-quota-tray`) and a small `Quota-Tray.vbs` in your Windows Startup folder if you turn on **Start with Windows**. Delete the folder to reset everything; to uninstall, turn off *Start with Windows*, delete the app folder and, if you connected Claude Code, put the status line back from the backup.

Optional environment variables: `QUOTA_TRAY_DATA_DIR` (settings folder), `QUOTA_TRAY_CODEX_DIR` (Codex sessions folder).

## Command line

| Option | Effect |
|---|---|
| `--demo` | Fake data, with a Claude reset 8 seconds after the start: handy to hear and see a reset |
| `--lang=en` or `--lang=fr` | Force the language for this launch |
| `--test-sound reset` or `low` | Plays a sound and exits |
| `--install-statusline` | Shows how Claude Code would be connected, changes nothing |
| `--install-statusline --apply` | Connects Claude Code (refuses if you already have a status line) |
| `--install-statusline --apply --chain` | Connects Claude Code and keeps your existing status line |
| `--statusline` | The hook Claude Code calls; not meant to be run by hand |
| `--version` | Prints the version |

The packaged app has no console window: run the options that print something (`--install-statusline`, `--version`) from source, or use the tray menu.

## Logos

The project does not ship the Claude and ChatGPT logos, which belong to their owners. If you want them in the details window, create a `logos` folder inside the settings folder and add two PNG images with a transparent background, named exactly `claude.png` and `chatgpt.png`. Both must be present. They are shown as light silhouettes (original colours are not kept). The tray icon always uses the coloured dots: at 16 to 24 pixels a logo would be unreadable.

## Run or build from source

You need Python 3 for Windows (the `py` launcher).

- **Run**: double-click `run.bat`. It installs the two dependencies (`pystray`, `Pillow`) on the first launch, then starts the app without a console. Options are passed on, for example `run.bat --demo`.
- **Test**: `py -3 -m pip install -r requirements-dev.txt`, then `py -3 -m pytest`.
- **Build the exe**: double-click `build.bat`. It uses PyInstaller and produces `dist\QuotaTray\QuotaTray.exe` and `dist\QuotaTray.zip`.
- **Images**: `py -3 tools/make_assets.py` redraws the app icon, the logo and the preview above from the icon code.

## Troubleshooting

| Problem | What to try |
|---|---|
| I do not see the icon | Click the **^** arrow next to the clock and drag the icon onto the taskbar |
| ChatGPT bar is grey | Use Codex once: the quota is written in its session files |
| Claude bar is grey | Use **Connect Claude Code...**, restart Claude Code, send one message. `claude.json` must appear in the settings folder. Claude Code only provides the figures on subscription plans |
| The app does not start or disappears | Open the settings folder and read `error.log`; open an [issue](https://github.com/Sokenzane/Quota-Tray/issues/new/choose) with it (remove anything personal) |
| No sound | Check **Sound** in the menu and your Windows volume. `QuotaTray.exe --test-sound reset` tests it |
| Figures look old | The tooltip shows how old the data is. Claude updates when you use Claude Code, ChatGPT when you use Codex |

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Quota-Tray is free software, released under the [GNU General Public License v3.0](LICENSE).
You can use, study, share and modify it; modified versions you distribute must stay open source under the same license and credit the original project.

Copyright © 2026 [Sokenzane](https://github.com/Sokenzane).

Third-party components: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Quota-Tray is an independent project. It is not affiliated with, endorsed by or sponsored by Anthropic or OpenAI. Claude and ChatGPT are trademarks of their respective owners; they are only used here to say which service a figure is about.
