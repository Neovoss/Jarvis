import wave

import numpy as np
import pytest

from audio import recorder as module
from audio.recorder import Recorder


class FakeStream:
    def __init__(self, callback, device=None, **_options):
        self.callback = callback
        self.device = device
        self.closed = False

    def start(self):
        pass

    def stop(self):
        pass

    def close(self):
        self.closed = True

    def feed(self, samples):
        self.callback(np.asarray(samples, dtype="int16").reshape(-1, 1), len(samples), None, None)


def speech(loudness, seconds=2.0):
    """Yarısı sessiz, yarısı sesli."""
    half = int(seconds * 8000)
    return np.concatenate([np.zeros(half), np.tile([loudness, -loudness], half // 2)])


@pytest.fixture
def mics(monkeypatch):
    def build(*names):
        streams = {}

        def open_stream(**options):
            stream = FakeStream(**options)
            streams[names[options["device"]]] = stream
            return stream

        monkeypatch.setattr(module.sd, "_terminate", lambda: None)
        monkeypatch.setattr(module.sd, "_initialize", lambda: None)
        monkeypatch.setattr(module, "find_microphones", lambda: list(enumerate(names)))
        monkeypatch.setattr(module.sd, "InputStream", open_stream)
        return streams

    return build


def test_stop_writes_the_recording_and_release_closes(mics):
    streams = mics("Kulaklık")
    recorder = Recorder()
    recorder.start()
    streams["Kulaklık"].feed(np.zeros(1600))

    with wave.open(recorder.stop(), "rb") as wf:
        assert (wf.getnchannels(), wf.getsampwidth(), wf.getframerate()) == (1, 2, 16000)
        assert wf.getnframes() == 1600
    assert not streams["Kulaklık"].closed  # cümle arasında açık kalır
    recorder.release()
    assert streams["Kulaklık"].closed


def test_nothing_is_kept_between_recordings(mics):
    streams = mics("Kulaklık")
    recorder = Recorder()
    recorder.start()
    recorder.cancel()
    streams["Kulaklık"].feed(speech(3000))
    recorder.start()
    assert len(recorder.tail(2)) == 0
    recorder.cancel()
    with pytest.raises(RuntimeError):
        recorder.stop()


def test_level_follows_loudness_and_resets_on_stop(mics):
    streams = mics("Kulaklık")
    recorder = Recorder()
    recorder.start()
    streams["Kulaklık"].feed(np.full(160, 1500))
    assert 0.4 < recorder.level < 0.6
    streams["Kulaklık"].feed(np.full(160, 30000))
    assert recorder.level == 1.0
    recorder.stop()
    assert recorder.level == 0.0


def test_headset_in_use_beats_a_louder_webcam(mics):
    streams = mics("HyperX", "GameBuds", "NexiGo Webcam")
    recorder = Recorder()
    recorder.start()
    streams["HyperX"].feed(np.zeros(32000))
    streams["GameBuds"].feed(speech(1500))
    streams["NexiGo Webcam"].feed(speech(20000))
    assert abs(recorder.tail(2)).max() == 1500
    assert recorder.microphone == "GameBuds"


def test_webcam_is_used_when_no_headset_hears_anything(mics):
    streams = mics("HyperX", "NexiGo Webcam")
    recorder = Recorder()
    recorder.start()
    streams["HyperX"].feed(np.ones(32000))
    streams["NexiGo Webcam"].feed(speech(9000))
    with wave.open(recorder.stop(), "rb") as wf:
        assert abs(np.frombuffer(wf.readframes(-1), dtype="int16")).max() == 9000


def test_room_sounds_are_ignored_while_the_headset_is_in_use(mics, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    streams = mics("HyperX", "NexiGo Webcam")
    recorder = Recorder()
    recorder.start()
    streams["HyperX"].feed(speech(2000))
    recorder.tail(2)
    recorder.start()
    streams["HyperX"].feed(np.ones(32000))
    streams["NexiGo Webcam"].feed(speech(9000))
    recorder.tail(2)
    assert recorder.microphone == "HyperX"
    now[0] = 200
    recorder.tail(2)
    assert recorder.microphone == "NexiGo Webcam"


def test_silence_keeps_the_current_microphone(mics):
    streams = mics("HyperX", "NexiGo Webcam")
    recorder = Recorder()
    recorder.start()
    for stream in streams.values():
        stream.feed(np.ones(32000))
    recorder.tail(2)
    assert recorder.microphone == "HyperX"


def test_virtual_devices_are_skipped(monkeypatch):
    names = ["Microsoft Sound Mapper - Input", "SteelSeries Sonar - Microphone",
             "Microphone (HyperX Cloud II Cor", "Stereo Mix (Realtek)"]
    devices = [{"name": n, "hostapi": 0, "max_input_channels": 1} for n in names]
    monkeypatch.setattr(module.sd, "query_devices", lambda *a: devices[0] if a else devices)
    assert module.find_microphones() == [(2, "Microphone (HyperX Cloud II Cor")]
