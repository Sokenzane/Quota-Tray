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


def test_one_icon_per_service_gives_one_slot_per_visible_provider():
    app = _demo_app()
    now = time.time()
    assert len(app._slots(now)) == 1  # default: one rotating icon
    app._toggle("separate_icons")(None, None)
    slots = app._slots(now)
    assert [providers[0].key for providers, _ in slots] == [p.key for p in app.visible()]
    tips = app._slot_tooltips(now)
    assert len(tips) == len(slots) and all(p[0].name in tip for (p, _), tip in zip(slots, tips))
    images = app._new_images(now)
    assert len(images) == len(slots) and all(image is not None for image in images)
    assert app._new_images(now) == [None] * len(slots)  # nothing changed: nothing redrawn


def test_one_icon_per_service_survives_hiding_every_provider():
    app = _demo_app()
    app._toggle("separate_icons")(None, None)
    for p in app.visible():
        app._toggle_provider(p.key)(None, None)
    assert app._slots(time.time()) == [([], False)]


def test_only_the_flashing_service_icon_blinks(monkeypatch):
    app = _demo_app()
    app._toggle("separate_icons")(None, None)
    first, second = app.visible()[:2]
    app.flash_key, app.flash_until = second.key, 10_000.0
    slots = app._slots(1000.0)  # an even half-second: the blink is on
    assert [highlight for _, highlight in slots][:2] == [False, True]
