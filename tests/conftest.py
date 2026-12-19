import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quota_tray import i18n  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path, monkeypatch):
    """Tests never touch the real settings, and always start in English."""
    monkeypatch.setenv("QUOTA_TRAY_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    i18n.set_language("en")
    yield
    i18n.set_language("en")
