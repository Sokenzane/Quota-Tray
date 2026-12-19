# Security policy

## Contents

- [Reporting a vulnerability](#reporting-a-vulnerability)
- [Verifying a download](#verifying-a-download)
- [What the app reads and writes](#what-the-app-reads-and-writes)

## Reporting a vulnerability

Please do not open a public issue. Use [**Report a vulnerability**](https://github.com/Sokenzane/Quota-Tray/security/advisories/new) (Security tab) to contact the maintainer privately.

## Verifying a download

Only download `QuotaTray.zip` from this repository's [Releases](https://github.com/Sokenzane/Quota-Tray/releases). Each release lists the SHA-256 of the zip; to check it, run in PowerShell:

```powershell
Get-FileHash .\QuotaTray.zip -Algorithm SHA256
```

The exe is built by GitHub Actions from the tagged source (see `.github/workflows/build.yml`) and is not code-signed.

## What the app reads and writes

- **Network and external commands**. Quota-Tray makes no network requests. At most once every two minutes a background worker looks for `agy` on the `PATH` or in `%LOCALAPPDATA%\agy\bin`. It checks `agy --version` before requesting `agy usage --json` (1.5.22 or later). The CLI contacts Google using its own session. Verify which executable your PATH selects.
- **Process lifetime**. On Windows each command starts suspended and runs only after assignment to a job. Closing the job terminates its remaining processes, even after the parent exits. Quitting the tray also closes active Gemini jobs. There is no `taskkill` fallback. Output collection allows 15 seconds for each of the two `agy` commands and 10 seconds for a chained command. Process creation and cleanup add time, including up to two seconds for a second drain attempt.
- **Reads**. The app lists Codex session files under `~/.codex/sessions` and searches up to the last 8 MiB of each of the 20 most recently modified files. Conversation text may enter memory during this search. Only general quota fields and timestamps are used. The app also reads `agy` output, its data folder and, during connection setup, Claude Code settings and recovery file names. It never opens credential files (`auth.json`, `.credentials.json` or the Antigravity token).
- **Foreground tool** (*Follow the active tool*, on by default): every 2 seconds, the program name of the foreground window (Windows gives its full path; only the file name is kept). For a terminal, also the window title; for a terminal or a code editor, the program names of the running processes and the start time of the agents found under that window. All of it stays in memory: nothing is stored or sent.
- **History**. When enabled (the default), `history.jsonl` stores times, service keys including Claude profile IDs, and remaining percentages. At load and roughly hourly during recording, the app attempts to prune readings older than eight days. Failed reads delay rewriting. Disabling history requests deletion and reports failure.
- **Links**: the details window opens the official usage pages (`https://claude.ai/...`, `https://chatgpt.com/...`) in your default browser, only when you click a service's name.
- **Storage and locks**. The default data folder is `%LOCALAPPDATA%\QuotaTray`. A named mutex limits normal instances to one per Windows session and normalised data folder path. Failure to create it stops startup. `connect.lock` coordinates hook setup and saved command reads within that folder. Enabling startup creates `Quota-Tray.vbs` in the Windows Startup folder.
- **Claude Code hook**. The hook receives session details via standard input. Its cache holds quota, timestamps and a profile identifier (`default` or 12 hexadecimal characters derived from the settings path). Caches without a matching identifier are ignored. The latest valid profile supplies the figures, alerts and chart. Changing accounts in a single settings folder does not separate them.
- **Forwarding**. A previous command you agree to keep receives the entire input. Trust it and protect `chain.txt` or `chain-<id>.txt` like the original settings. Forwarding is skipped when the hook profile differs from the active one, during setup, on read failure or while the corresponding `.pending` marker exists. Reconnect older hooks under the intended `CLAUDE_CONFIG_DIR`. When prompted, use `--chain` to keep a saved command or `--drop-chain` to discard it.
- **Settings changes**. With approval, setup writes a complete temporary file in the Claude Code profile. For an existing `settings.json` it saves the first backup as `settings.json.bak-quota-tray`. Existing backups are neither overwritten nor validated. Setup rechecks the approved bytes before installation. Windows `ReplaceFileW` retains the displaced version for comparison. A conflicting edit is restored if the installed version is still current, with a second recovery copy protecting a race during restoration. A new file is created only if the name is free. Other platforms use a final check then replacement for development.
- **Recovery**. A conflict or interruption can leave `settings.json.quota-tray-old*` copies, temporary files or a `chain*.pending` marker. A cleanup warning alone leaves the approved command active. Close both apps, preserve and compare every version, restore or merge the desired settings, then move reviewed recovery copies aside. Verify the hook and matching command file before moving the marker. If unsure, move the command file aside first. Connection setup stops while a recovery copy or marker remains. Backups and recovery files may contain private settings. Keep them out of bug reports.
- **Build**: the release exe is built by GitHub Actions with exact dependency versions (`requirements-build.txt`), and the workflow's actions are pinned to a commit. Only the release job, run for version tags, can write to the repository.
