import wave

import numpy as np

from audio.recorder import Recorder


class FakeStream:
    def __init__(self, samplerate, channels, dtype, callback):
        self.callback = callback
        self.started = False
        self.stopped = False
        self.closed = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True


def test_start_creates_stream_and_stop_writes_wav(monkeypatch):
    created = {}

    def fake_input_stream(**kwargs):
        stream = FakeStream(**kwargs)
        created["stream"] = stream
        return stream

    monkeypatch.setattr("audio.recorder.sd.InputStream", fake_input_stream)

    recorder = Recorder(sample_rate=16000)
    recorder.start()

    stream = created["stream"]
    assert stream.started is True

    frame = np.zeros((1600, 1), dtype="int16")
    stream.callback(frame, 1600, None, None)

    wav_path = recorder.stop()

    assert stream.stopped is True
    assert stream.closed is True
    with wave.open(wav_path, "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 16000
        assert wf.getnframes() == 1600
