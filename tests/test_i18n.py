from string import Formatter

from quota_tray import i18n
from quota_tray.i18n import STRINGS, t


def _fields(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name}


def test_every_french_key_exists_in_english_with_the_same_placeholders():
    for key, text in STRINGS["fr"].items():
        assert key in STRINGS["en"], key
        assert _fields(text) == _fields(STRINGS["en"][key]), key


def test_missing_french_key_falls_back_to_english():
    i18n.set_language("fr")
    assert t("lang.en") == "English"
    assert t("menu.quit") == "Quitter"


def test_set_language_and_auto(monkeypatch):
    assert i18n.set_language("fr") == "fr"
    monkeypatch.setattr(i18n, "detect_system_language", lambda: "fr")
    assert i18n.set_language("auto") == "fr"
    assert i18n.set_language("klingon") == "fr"  # unknown code behaves like "auto"
    monkeypatch.setattr(i18n, "detect_system_language", lambda: "en")
    assert i18n.set_language("auto") == "en"


def test_detection_from_windows(monkeypatch):
    monkeypatch.setattr(i18n, "_windows_language", lambda: "fr")
    assert i18n.detect_system_language() == "fr"


def test_detection_from_the_environment(monkeypatch):
    monkeypatch.setattr(i18n, "_windows_language", lambda: None)  # as on Linux and macOS
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    assert i18n.detect_system_language() == "fr"
    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
    assert i18n.detect_system_language() == "en"


def test_weekday_names_follow_the_language():
    assert i18n.weekday_name(0) == "Mon"
    i18n.set_language("fr")
    assert i18n.weekday_name(0) == "lun."
