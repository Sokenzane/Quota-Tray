import time

from quota_tray import paths
from quota_tray.app import TrayApp
from quota_tray.history import History
from quota_tray.model import ProviderData, Window


class FakeIcon:
    title = ""
    icon = None

    def update_menu(self):
        pass

    def notify(self, *_args):
        pass


def _demo_app():
    app = TrayApp(demo=True)
    app.icon = FakeIcon()
    app._poll(time.time())
    return app


def test_demo_history_follows_the_setting():
    app = _demo_app()
    assert len(app.history_series("claude")) > 100
    app._toggle_history(None, None)
    assert app.history_series("claude") == []
    app._toggle_history(None, None)
    assert app.history_series("claude")


def test_demo_never_touches_real_files():
    real = History()
    real.record([ProviderData("Claude", Window(30, time.time() + 3600), None, time.time())], time.time())
    assert real.path.exists()
    app = _demo_app()
    app._toggle_history(None, None)  # would delete the real history outside the demo
    app._set("icon_style", "bars")(None, None)
    assert real.path.exists()
    assert not paths.config_file().exists()


def test_real_app_saves_settings_and_clears_history():
    app = TrayApp(demo=False)
    app.icon = FakeIcon()
    app.history.record([ProviderData("Claude", Window(30, time.time() + 3600), None, time.time())], time.time())
    assert app.history.path.exists()
    app._toggle_history(None, None)
    assert not app.history.path.exists() and app.history_series("claude") == []
    assert paths.config_file().exists()
