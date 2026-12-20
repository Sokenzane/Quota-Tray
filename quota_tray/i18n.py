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
        "menu.agents": "Providers",
        "menu.agent_missing": "{name} (not found on this PC)",
        "menu.icon": "Icon",
        "menu.icon_badge": "Logo and percentage (one at a time)",
        "menu.icon_bars": "Double bar (two at once)",
        "menu.icon_separate": "One icon per service",
        "menu.icon_speed": "Rotation speed",
        "menu.seconds": "{n} seconds",
        "menu.notifications": "Notifications",
        "menu.put_first": "Put first",
        "demo.menu": "Demo: test",
        "demo.reset": "Reset in 3 seconds",
        "demo.low": "Low quota",
        "demo.running_out": "Runs out before the reset (⚠)",
        "demo.full": "Full quota (100)",
        "demo.no_data": "No data / data back",
        "demo.active": "Tool in the foreground",
        "demo.none": "None (rotation)",
        "demo.restart": "Restart the demo",
        "menu.low_alert": "Low quota alert",
        "menu.below": "Under {n}%",
        "menu.follow_active": "Follow the active tool",
        "menu.history": "Keep a history",
        "detail.open_usage": "Open the usage page",
        "detail.last_24h": "Last 24 hours",
        "notify.reset": "{name}: your {window} quota is back.",
        "notify.low": "{name}: less than {n}% left on the {window} window.",
        "notify.low_reset": "{name}: less than {n}% left on the {window} window (reset {when}).",
        "pace.on_pace": "On pace: ~{n}% left at reset",
        "pace.close": "Tight: should just last until the reset",
        "pace.runs_out_at": "At this rate, runs out around {when}",
        "pace.runs_out": "At this rate, runs out before the reset",
        "pace.spent": "Limit reached",
        "detail.no_data_gemini": ("No data yet. Gemini figures come from the Antigravity CLI: install agy "
                                  "1.5.22 or later and sign in once."),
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
        "detail.reset_done_estimated": "reset done at {when}: ~ means assumed, not measured since",
        "detail.window_measured": "this figure: {age}",
        "detail.data_age": "Data: {age}",
        "detail.claude_last_reading": "Last reading from the terminal: {when} ({age})",
        "detail.no_data_claude": ("No reading from the terminal yet. Claude's figures come from Claude Code "
                                  "in a terminal (`claude`), not the Claude app or the VS Code extension. "
                                  "Use \"Connect Claude Code\" in the tray menu, then send a message. "
                                  "Click the name to check your usage on claude.ai."),
        "detail.no_data_chatgpt": "No data yet. Run Codex once so its session files contain the quota.",
        "statusline.left": "Left {parts}",
        "connect.title": "Quota-Tray",
        "connect.ask_new": ("Connect Claude Code to Quota-Tray?\n\nThis adds a status line to Claude Code's "
                            "settings. The first backup of existing settings is kept."),
        "connect.ask_chain": ("Claude Code already has a status line.\n\nKeep it and show Quota-Tray's "
                              "figures next to it? The first backup of existing settings is kept."),
        "connect.done": ("Done. Restart Claude Code: the Claude figures appear after its first reply "
                         "in a session."),
        "connect.already": "Claude Code is already connected to Quota-Tray.",
        "connect.invalid": "Could not read {path}: nothing was changed.",
        "connect.unsupported": "Your current status line is not a command: nothing was changed.",
        "connect.failed": "Could not read or save the settings or the previous command. Check file permissions.",
        "connect.recovery": ("Connection interrupted. Review {path}, settings.json and the saved command before "
                             "retrying. A .pending file disables forwarding until you move it aside."),
        "connect.leftover": "Connected. Review the recovery copy before moving it aside: {path}",
        "instance.failed": "Cannot create the Windows lock. Quota-Tray could not start. Windows error {code}.",
        "autostart.failed": "Could not change the Windows startup setting.",
        "history.clear_failed": "The history is no longer recorded, but {path} could not be deleted.",
        "connect.changed": "Settings changed or another connection is in progress. Check the file and try again.",
        "setup.settings_file": "Settings file: {path}",
        "setup.wanted": "Status line to set:",
        "setup.existing": "A status line already exists:",
        "setup.dry_run": ("Nothing was changed. Run again with --apply to add it "
                          "(and --chain to keep an existing status line)."),
        "connect.ask_keep_chain": ("The older Quota-Tray status line also ran this command:\n\n{command}\n\n"
                                   "Keep running it next to Quota-Tray?"),
        "setup.drops_chain": "The older status line also ran this command: {command}\nNothing was changed: add --chain to keep it or --drop-chain to stop it.",
        "setup.exists_no_chain": ("A status line already exists: nothing was changed. "
                                  "Run again with --apply --chain to keep it next to ours."),
        "setup.done": "Done. Restart Claude Code.",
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
        "menu.agents": "Services",
        "menu.agent_missing": "{name} (introuvable sur ce PC)",
        "menu.icon": "Icône",
        "menu.icon_badge": "Logo et pourcentage (un à la fois)",
        "menu.icon_bars": "Double barre (deux à la fois)",
        "menu.icon_separate": "Une icône par service",
        "menu.icon_speed": "Vitesse de rotation",
        "menu.seconds": "{n} secondes",
        "menu.notifications": "Notifications",
        "menu.put_first": "Mettre en premier",
        "demo.menu": "Démo : tester",
        "demo.reset": "Reset dans 3 secondes",
        "demo.low": "Quota bas",
        "demo.running_out": "Épuisé avant le reset (⚠)",
        "demo.full": "Quota plein (100)",
        "demo.no_data": "Pas de donnée / retour des données",
        "demo.active": "Outil au premier plan",
        "demo.none": "Aucun (rotation)",
        "demo.restart": "Recommencer la démo",
        "menu.low_alert": "Alerte quota bas",
        "menu.below": "Sous {n} %",
        "menu.follow_active": "Suivre l'outil actif",
        "menu.history": "Garder un historique",
        "detail.open_usage": "Ouvrir la page d'usage",
        "detail.last_24h": "Dernières 24 heures",
        "notify.reset": "{name} : ton quota {window} est de retour.",
        "notify.low": "{name} : moins de {n} % restant sur la fenêtre {window}.",
        "notify.low_reset": "{name} : moins de {n} % restant sur la fenêtre {window} (reset {when}).",
        "pace.on_pace": "Bon rythme : ~{n} % restant au reset",
        "pace.close": "Juste : ça devrait tenir jusqu'au reset",
        "pace.runs_out_at": "À ce rythme, épuisé vers {when}",
        "pace.runs_out": "À ce rythme, épuisé avant le reset",
        "pace.spent": "Limite atteinte",
        "detail.no_data_gemini": ("Pas de donnée. Les chiffres de Gemini viennent de la CLI Antigravity : "
                                  "installe agy 1.5.22 ou plus récent et connecte-toi une fois."),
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
        "detail.reset_done_estimated": "reset effectué à {when} : ~ veut dire supposé, pas mesuré depuis",
        "detail.window_measured": "ce chiffre : {age}",
        "detail.data_age": "Donnée : {age}",
        "detail.claude_last_reading": "Dernier relevé du terminal : {when} ({age})",
        "detail.no_data_claude": ("Aucun relevé du terminal. Les chiffres de Claude viennent de Claude Code "
                                  "dans un terminal (`claude`), pas de l'appli Claude ni de l'extension VS Code. "
                                  "Utilise « Connecter Claude Code » dans le menu de l'icône, puis envoie un "
                                  "message. Clique sur le nom pour vérifier ton usage sur claude.ai."),
        "detail.no_data_chatgpt": ("Pas de donnée. Lance Codex une fois pour que ses fichiers de session "
                                   "contiennent le quota."),
        "statusline.left": "Reste {parts}",
        "connect.ask_new": ("Connecter Claude Code à Quota-Tray ?\n\nCela ajoute une barre d'état dans les "
                            "réglages de Claude Code. La première sauvegarde des réglages existants est conservée."),
        "connect.ask_chain": ("Claude Code a déjà une barre d'état.\n\nLa conserver et afficher les chiffres "
                              "de Quota-Tray à côté ? La première sauvegarde des réglages existants est conservée."),
        "connect.done": ("C'est fait. Relance Claude Code : les chiffres de Claude apparaissent après sa "
                         "première réponse dans une session."),
        "connect.already": "Claude Code est déjà connecté à Quota-Tray.",
        "connect.invalid": "Impossible de lire {path} : rien n'a été modifié.",
        "connect.unsupported": "Ta barre d'état actuelle n'est pas une commande : rien n'a été modifié.",
        "connect.failed": "Lecture ou écriture des réglages ou de la commande impossible. Vérifie les permissions.",
        "connect.recovery": ("Connexion interrompue. Vérifie {path}, settings.json et la commande enregistrée avant "
                             "de réessayer. Tout fichier .pending suspend le chaînage jusqu'à son déplacement."),
        "connect.leftover": "Connexion réussie. Vérifie la copie de récupération avant de la déplacer : {path}",
        "instance.failed": "Création du verrou Windows impossible. Quota-Tray ne peut pas démarrer. Erreur {code}.",
        "autostart.failed": "Impossible de modifier le lancement au démarrage de Windows.",
        "history.clear_failed": "L'historique n'est plus enregistré, mais {path} n'a pas pu être supprimé.",
        "connect.changed": "Réglages modifiés ou connexion en cours. Vérifie le fichier et réessaie.",
        "setup.settings_file": "Fichier de réglages : {path}",
        "setup.wanted": "Barre d'état à avoir :",
        "setup.existing": "Une barre d'état existe déjà :",
        "setup.dry_run": ("Rien n'a été modifié. Relance avec --apply pour l'ajouter "
                          "(et --chain pour conserver une barre d'état existante)."),
        "connect.ask_keep_chain": ("L'ancienne barre d'état de Quota-Tray lançait aussi cette commande :\n\n{command}\n\n"
                                   "Continuer à la lancer à côté de Quota-Tray ?"),
        "setup.drops_chain": "L'ancienne barre d'état lançait aussi cette commande : {command}\nRien n'a été modifié : ajoute --chain pour la garder ou --drop-chain pour l'arrêter.",
        "setup.exists_no_chain": ("Une barre d'état existe déjà : rien n'a été modifié. "
                                  "Relance avec --apply --chain pour la garder à côté de la nôtre."),
        "setup.done": "Fait. Relance Claude Code.",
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
