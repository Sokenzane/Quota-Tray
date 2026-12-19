# Third-party notices

Quota-Tray is licensed under the [GPL-3.0](LICENSE). The repository and the packaged app (`QuotaTray.zip`) include the following third-party material.

## Contents

- [Service logos](#service-logos)
- [pystray](#pystray)
- [Pillow](#pillow)
- [six](#six)
- [Python and Tcl/Tk](#python-and-tcltk)
- [PyInstaller](#pyinstaller)

## Service logos

The monochrome marks in `assets/providers/` (and the masks made from them in `quota_tray/assets/`) come from two open icon sets, in the selection made by [ai-usagebar](https://github.com/akitaonrails/ai-usagebar) (MIT). Only their shape is used; the app colours them.

| File | Source | License |
|---|---|---|
| `claude.svg` | [Simple Icons](https://github.com/simple-icons/simple-icons) `claude` | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `chatgpt.svg` | Simple Icons `openai` | CC0-1.0 |
| `gemini.svg` | Simple Icons `googlegemini` | CC0-1.0 |
| `copilot.svg` | Simple Icons `githubcopilot` | CC0-1.0 |
| `cursor.svg` | Simple Icons `cursor` | CC0-1.0 |
| `grok.svg` | [lobe-icons](https://github.com/lobehub/lobe-icons) `grok` | [MIT](https://github.com/lobehub/lobe-icons/blob/master/LICENSE) |

These licenses cover the files, not the brands: the logos are trademarks of Anthropic, OpenAI, Google, GitHub, Anysphere and xAI. Quota-Tray uses them only to show which service a figure is about, and is not affiliated with these companies.

## pystray

- **What**: the tray icon and its menu. Source: <https://github.com/moses-palmer/pystray>.
- **License**: [LGPL-3.0](https://www.gnu.org/licenses/lgpl-3.0.html), which is compatible with the GPL-3.0. Its source code is available at the address above; it is used unmodified.

## Pillow

- **What**: drawing the icon and showing logos. Source: <https://github.com/python-pillow/Pillow>.
- **License**: [HPND](https://github.com/python-pillow/Pillow/blob/main/LICENSE) (a permissive, MIT-style license).

## six

- **What**: Python 2/3 compatibility helper required by pystray. Source: <https://github.com/benjaminp/six>.
- **License**: MIT.

## Python and Tcl/Tk

- **What**: the Python runtime and the `tkinter` / Tcl/Tk toolkit used for the details window, bundled in the packaged app.
- **License**: [Python Software Foundation License](https://docs.python.org/3/license.html) and the [Tcl/Tk license](https://www.tcl.tk/software/tcltk/license.html), both permissive.

## PyInstaller

- **What**: builds the packaged app (build tool only). Source: <https://github.com/pyinstaller/pyinstaller>.
- **License**: GPL-2.0-or-later with a special exception that lets the programs it packages use any license. Its bootloader is part of `QuotaTray.exe`.

The app icon and logo (`assets/quota-tray.ico`, `assets/logo.png`) are original work, part of Quota-Tray.
