import sys

from quota_tray import autostart, launcher
from quota_tray.config import Config


def test_config_defaults_and_roundtrip():
    assert Config.load() == Config(sound=True, language="auto")
    Config(sound=False, language="fr").save()
    assert Config.load() == Config(sound=False, language="fr")


def test_config_invalid_values_fall_back(tmp_path):
    from quota_tray import paths

    paths.data_dir().mkdir(parents=True)
    paths.config_file().write_text('{"language": "klingon", "sound": 0}', encoding="utf-8")
    assert Config.load() == Config(sound=False, language="auto")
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
    script = (autostart.startup_dir() / autostart.SCRIPT_NAME).read_text(encoding="utf-8")
    assert script.startswith('CreateObject("Wscript.Shell").Run "')
    assert "run.pyw" in script and script.rstrip().endswith(", 0, False")
    autostart.disable()
    assert not autostart.is_enabled()
    autostart.disable()  # nothing left to remove: no error
