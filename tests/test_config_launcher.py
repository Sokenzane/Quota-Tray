import sys

from quota_tray import autostart, launcher
from quota_tray.config import Config


def test_config_defaults_and_roundtrip():
    default = Config.load()
    assert default == Config()
    assert default.icon_style == "badge"
    changed = Config(sound=False, language="fr", icon_style="bars", rotate_seconds=10, hidden_providers=["gemini"], order=["gemini", "claude", "chatgpt"])
    changed.save()
    assert Config.load() == changed


def test_config_invalid_values_fall_back(tmp_path):
    from quota_tray import paths

    paths.data_dir().mkdir(parents=True)
    paths.config_file().write_text('{"language": "klingon", "sound": 0, "icon_style": "pie", "rotate_seconds": 7,'
                                   ' "hidden_providers": ["nope", "claude", 3], "order": "x"}', encoding="utf-8")
    loaded = Config.load()
    assert (loaded.language, loaded.sound, loaded.icon_style, loaded.rotate_seconds) == ("auto", True, "badge", 5)
    assert loaded.hidden_providers == ["claude"] and loaded.order == Config().order
    paths.config_file().write_text("not json", encoding="utf-8")
    assert Config.load() == Config()


def test_command_from_source_uses_run_pyw():
    command = launcher.command("--statusline")
    assert command[0] == sys.executable
    assert command[1].endswith("run.pyw") and command[-1] == "--statusline"


def test_command_when_packaged_is_the_exe(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "C:/Apps/QuotaTray/QuotaTray.exe")
    assert launcher.command("--statusline") == ["C:/Apps/QuotaTray/QuotaTray.exe", "--statusline"]
    assert launcher.command_string("--statusline") == '"C:/Apps/QuotaTray/QuotaTray.exe" --statusline'


def test_command_string_quotes_the_programs_with_forward_slashes():
    text = launcher.command_string("--statusline")
    assert text.endswith(" --statusline")
    assert text.startswith('"') and "\\" not in text


def test_autostart_enable_and_disable():
    assert not autostart.is_enabled()
    autostart.enable()
    assert autostart.is_enabled()
    script = (autostart.startup_dir() / autostart.SCRIPT_NAME).read_text(encoding="utf-16")
    assert script.startswith('CreateObject("Wscript.Shell").Run "')
    assert "run.pyw" in script and script.rstrip().endswith(", 0, False")
    autostart.disable()
    assert not autostart.is_enabled()
    autostart.disable()  # nothing left to remove: no error


def test_provider_visibility_and_order():
    config = Config(order=["gemini", "nope", "claude"])
    assert config.ordered() == ["gemini", "claude", "chatgpt"]  # unknown dropped, missing appended
    assert config.is_shown("claude")
    config.toggle_provider("claude")
    assert not config.is_shown("claude")
    config.toggle_provider("claude")
    assert config.is_shown("claude")


def test_check_assets_option(capfd):
    from quota_tray.cli import main

    assert main(["--check-assets"]) == 0
    assert "assets ok" in capfd.readouterr().out


def test_new_settings_defaults_and_validation(tmp_path):
    from quota_tray import paths

    config = Config()
    assert (config.low_alert, config.warn_threshold, config.critical_threshold) == (10, 50, 20)
    assert config.follow_active and config.history
    paths.data_dir().mkdir(parents=True)
    paths.config_file().write_text('{"low_alert": 20, "warn_threshold": 60, "critical_threshold": 25,'
                                   ' "follow_active": false, "history": false}', encoding="utf-8")
    loaded = Config.load()
    assert (loaded.low_alert, loaded.warn_threshold, loaded.critical_threshold) == (20, 60, 25)
    assert not loaded.follow_active and not loaded.history
    paths.config_file().write_text('{"low_alert": 7, "warn_threshold": 10, "critical_threshold": 30}', encoding="utf-8")
    loaded = Config.load()
    assert (loaded.low_alert, loaded.warn_threshold, loaded.critical_threshold) == (10, 50, 20)


def test_thresholds_change_the_colours():
    from quota_tray.icon import AMBER, GREEN, RED, color_for, set_thresholds

    try:
        set_thresholds(70, 30)
        assert color_for(71) == GREEN and color_for(70) == AMBER and color_for(29) == RED
    finally:
        set_thresholds(50, 20)


def test_put_first_and_usage_pages():
    from quota_tray.providers import by_key, move_first

    assert move_first(["claude", "chatgpt", "gemini"], "gemini") == ["gemini", "claude", "chatgpt"]
    assert by_key("claude").usage_url.startswith("https://claude.ai/")
    assert by_key("chatgpt").usage_url.startswith("https://chatgpt.com/")
    assert by_key("gemini").usage_url is None


def test_low_alert_threshold_is_adjustable():
    from quota_tray.model import ProviderData, Window
    from quota_tray.monitor import Monitor

    monitor = Monitor([lambda: ProviderData("Claude", Window(85, 5000.0))], low_threshold=20)
    assert [e.kind for e in monitor.poll(1000.0)[1]] == ["low"]  # 15 % left is under 20 %
    monitor = Monitor([lambda: ProviderData("Claude", Window(85, 5000.0))], low_threshold=10)
    assert monitor.poll(1000.0)[1] == []
