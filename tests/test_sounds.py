import io
import sys
import threading
import types
import wave

from quota_tray import sounds


def _info(kind):
    with wave.open(io.BytesIO(sounds.build_wav(kind)), "rb") as wav:
        return wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes() / wav.getframerate()


def test_valid_wav_and_short_duration():
    for kind in ("reset", "low"):
        channels, width, rate, seconds = _info(kind)
        assert (channels, width, rate) == (1, 2, 44100)
        assert 0.2 < seconds < 0.6


def test_the_two_sounds_differ():
    assert sounds.build_wav("reset") != sounds.build_wav("low")


def test_play_does_not_fail_outside_windows():
    sounds.play("reset")
    sounds.play("low")
    sounds.play_now("low")


def test_play_uses_memory_without_the_async_flag(monkeypatch):
    calls = []
    done = threading.Event()

    def fake_play(data, flags):
        calls.append((data, flags))
        done.set()

    fake = types.SimpleNamespace(PlaySound=fake_play, SND_MEMORY=4, SND_ASYNC=1)
    monkeypatch.setitem(sys.modules, "winsound", fake)
    sounds.play("reset")
    assert done.wait(2)
    data, flags = calls[0]
    assert data[:4] == b"RIFF"
    assert flags & fake.SND_MEMORY and not flags & fake.SND_ASYNC
