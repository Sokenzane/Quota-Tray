"""Interface texts (English and French) and language detection.

To add a language: add its code to SUPPORTED, a block to STRINGS and a list to WEEKDAYS.
Missing keys fall back to English.
"""
from __future__ import annotations

import os
from typing import Dict, Optional, Tuple

SUPPORTED = ("en", "fr")
FRENCH_PRIMARY_LANGID = 0x0C

WEEKDAYS: Dict[str, Tuple[str, ...]] = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "fr": ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."),
}

STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "menu.details": "Details",
        "menu.refresh": "Refresh",
        "menu.sound": "Sound",
        "menu.autostart": "Start with Windows",
        "menu.connect_claude": "Connect Claude Code...",
        "menu.language": "Language",
        "menu.open_folder": "Open settings folder",
        "menu.quit": "Quit",
        "lang.auto": "Automatic",
        "lang.en": "English",
        "lang.fr": "Français",
        "pct": "{n}%",
        "window.five_hour": "5 hours",
        "window.seven_day": "7 days",
        "short.five_hour": "5h",
        "short.seven_day": "7d",
        "tooltip.no_data": "{name}: no data",
        "age.unknown": "unknown date",
        "age.now": "just now",
        "age.minutes": "{n} min ago",
        "age.hours": "{n} h ago",
        "age.days": "{n} d ago",
        "duration.under_minute": "less than 1 min",
        "duration.minutes": "{n} min",
        "duration.hours": "{hours} h {minutes:02d}",
        "duration.days": "{days} d {hours} h",
        "detail.reset_at": "reset {when} (in {delta})",
        "detail.reset_done": "reset done at {when}",
        "detail.data_age": "Data: {age}",
        "detail.no_data_claude": ("No data yet. Use \"Connect Claude Code\" in the tray menu, "
                                  "then send a message in Claude Code."),
        "detail.no_data_chatgpt": "No data yet. Run Codex once so its session files contain the quota.",
        "statusline.left": "Left {parts}",
        "connect.title": "Quota-Tray",
        "connect.ask_new": ("Connect Claude Code to Quota-Tray?\n\nThis adds a status line to Claude Code's "
                            "settings. A backup of the file is made first."),
        "connect.ask_chain": ("Claude Code already has a status line.\n\nKeep it and show Quota-Tray's "
                              "figures next to it? A backup of the settings file is made first."),
        "connect.done": ("Done. Restart Claude Code: the Claude figures appear after its first reply "
                         "in a session."),
        "connect.already": "Claude Code is already connected to Quota-Tray.",
        "connect.invalid": "Could not read {path}: nothing was changed.",
        "connect.unsupported": "Your current status line is not a command: nothing was changed.",
        "connect.failed": "Could not write the settings file: nothing was changed.",
        "setup.settings_file": "Settings file: {path}",
        "setup.wanted": "Status line to set:",
        "setup.existing": "A status line already exists:",
        "setup.dry_run": ("Nothing was changed. Run again with --apply to add it "
                          "(and --chain to keep an existing status line)."),
        "setup.exists_no_chain": ("A status line already exists: nothing was changed. "
                                  "Run again with --apply --chain to keep it next to ours."),
        "setup.done": "Done. Backup: settings.json.bak-quota-tray. Restart Claude Code.",
    },
    "fr": {
        "menu.details": "Détails",
        "menu.refresh": "Actualiser",
        "menu.sound": "Son",
        "menu.autostart": "Lancer au démarrage de Windows",
        "menu.connect_claude": "Connecter Claude Code...",
        "menu.language": "Langue",
        "menu.open_folder": "Ouvrir le dossier des réglages",
        "menu.quit": "Quitter",
        "lang.auto": "Automatique",
        "pct": "{n} %",
        "window.five_hour": "5 heures",
        "window.seven_day": "7 jours",
        "short.five_hour": "5h",
        "short.seven_day": "7j",
        "tooltip.no_data": "{name} : pas de donnée",
        "age.unknown": "date inconnue",
        "age.now": "à l'instant",
        "age.minutes": "il y a {n} min",
        "age.hours": "il y a {n} h",
        "age.days": "il y a {n} j",
        "duration.under_minute": "moins d'1 min",
        "duration.days": "{days} j {hours} h",
        "detail.reset_at": "reset {when} (dans {delta})",
        "detail.reset_done": "reset effectué à {when}",
        "detail.data_age": "Donnée : {age}",
        "detail.no_data_claude": ("Pas de donnée. Utilise « Connecter Claude Code » dans le menu de "
                                  "l'icône, puis envoie un message dans Claude Code."),
        "detail.no_data_chatgpt": ("Pas de donnée. Lance Codex une fois pour que ses fichiers de session "
                                   "contiennent le quota."),
        "statusline.left": "Reste {parts}",
        "connect.ask_new": ("Connecter Claude Code à Quota-Tray ?\n\nCela ajoute une barre d'état dans les "
                            "réglages de Claude Code. Le fichier est sauvegardé avant."),
        "connect.ask_chain": ("Claude Code a déjà une barre d'état.\n\nLa conserver et afficher les chiffres "
                              "de Quota-Tray à côté ? Le fichier de réglages est sauvegardé avant."),
        "connect.done": ("C'est fait. Relance Claude Code : les chiffres de Claude apparaissent après sa "
                         "première réponse dans une session."),
        "connect.already": "Claude Code est déjà connecté à Quota-Tray.",
        "connect.invalid": "Impossible de lire {path} : rien n'a été modifié.",
        "connect.unsupported": "Ta barre d'état actuelle n'est pas une commande : rien n'a été modifié.",
        "connect.failed": "Impossible d'écrire le fichier de réglages : rien n'a été modifié.",
        "setup.settings_file": "Fichier de réglages : {path}",
        "setup.wanted": "Barre d'état à avoir :",
        "setup.existing": "Une barre d'état existe déjà :",
        "setup.dry_run": ("Rien n'a été modifié. Relance avec --apply pour l'ajouter "
                          "(et --chain pour conserver une barre d'état existante)."),
        "setup.exists_no_chain": ("Une barre d'état existe déjà : rien n'a été modifié. "
                                  "Relance avec --apply --chain pour la garder à côté de la nôtre."),
        "setup.done": "Fait. Sauvegarde : settings.json.bak-quota-tray. Relance Claude Code.",
    },
}

_language = "en"


def _windows_language() -> Optional[str]:
    """"fr" or "en" from the Windows display language, or None when not on Windows."""
    try:
        import ctypes

        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return None
    return "fr" if (lang_id & 0x3FF) == FRENCH_PRIMARY_LANGID else "en"


def detect_system_language() -> str:
    """French if Windows (or the environment) is in French, English otherwise."""
    windows = _windows_language()
    if windows is not None:
        return windows
    code = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "")[:2].lower()
    return code if code in SUPPORTED else "en"


def resolve(code: str) -> str:
    """Turns "auto" (or anything unknown) into a supported language code."""
    return code if code in SUPPORTED else detect_system_language()


def set_language(code: str) -> str:
    """Selects the language ("auto" follows the system) and returns the one in use."""
    global _language
    _language = resolve(code)
    return _language


def current_language() -> str:
    return _language


def t(key: str, **values: object) -> str:
    """Text for `key` in the current language, English if it is missing."""
    text = STRINGS[_language].get(key) or STRINGS["en"][key]
    return text.format(**values) if values else text


def weekday_name(index: int) -> str:
    """Short weekday name, Monday = 0."""
    return WEEKDAYS.get(_language, WEEKDAYS["en"])[index]
