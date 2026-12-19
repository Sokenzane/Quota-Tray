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

- **Network**: none. Quota-Tray never opens a connection.
- **Reads**: the end of the newest Codex session file (`~/.codex/sessions`), looking only for the quota fields; its own files in `%LOCALAPPDATA%\QuotaTray`; Claude Code's `settings.json` when you use *Connect Claude Code*. It never opens credential files (`auth.json`, `.credentials.json`).
- **Writes**: its own folder `%LOCALAPPDATA%\QuotaTray`; Claude Code's `settings.json` (after a backup) when you connect it; a `Quota-Tray.vbs` in your Startup folder when you turn on *Start with Windows*.
- **Claude Code hook**: once connected, Claude Code runs `QuotaTray.exe --statusline` and passes it a JSON document on standard input (session details included). The hook saves only the quota fields; nothing else is kept. If you chose to keep a previous status line, its command (copied from your own Claude Code settings into `chain.txt`) is run with the same input, exactly as Claude Code would have run it. A Quota-Tray command is never chained to itself.
- **Your Claude Code settings**: before the first change, the original `settings.json` is copied to `settings.json.bak-quota-tray`, and that first backup is never overwritten. The new file is written in one step, so it is never left half-written.
- **Build**: the release exe is built by GitHub Actions with exact dependency versions (`requirements-build.txt`), and the workflow's actions are pinned to a commit. Only the release job, run for version tags, can write to the repository.
