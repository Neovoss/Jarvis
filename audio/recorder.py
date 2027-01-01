"""Mikrofon kaydı: bağlı mikrofonların hepsini dinler, konuşulanı kullanır."""
import tempfile
import threading
import time
import wave

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
FULL_LEVEL_RMS = 3000  # normal konuşma bu RMS civarında; göstergede 1.0 sayılır
USABLE_RMS = 120  # bundan sessiz bir mikrofona konuşulmuyordur
MIN_CONTRAST = 4  # konuşma, mikrofonun kendi uğultusundan en az bu kadar yüksek
HEADSET_HOLD_SECONDS = 120  # kulaklığa konuşulduktan sonra oda mikrofonuna geçilmez
SWITCH_RATIO = 2  # kayıt sürerken benzer mikrofonlar arasında gidip gelinmesin

# Sanal aygıtlar gerçek bir mikrofonun kopyasıdır ya da hoparlörü kaydeder.
_VIRTUAL = ("sound mapper", "primary sound", "stereo mix", "sonar", "voicemeeter",
            "virtual", "cable", "what u hear", "line in", "hands-free")
# Odayı dinler ve en yüksek sesi verir; yalnızca kulaklığa konuşulmuyorsa kullanılır.
_ROOM = ("webcam", "web cam", "camera", "nexigo", " web")


def find_microphones() -> list:
    """(aygıt numarası, ad) çiftleri; None, sistemin varsayılan mikrofonudur."""
    try:
        default = sd.default.device[0]
        api = sd.query_devices(default, "input")["hostapi"]
        found = [
            (index, device["name"]) for index, device in enumerate(sd.query_devices())
            if device["hostapi"] == api and device["max_input_channels"] > 0
            and not any(word in device["name"].lower() for word in _VIRTUAL)
        ]
    except Exception:  # noqa: BLE001 - liste alınamazsa varsayılan mikrofon denenir
        found = []
    return found or [(None, "Varsayılan mikrofon")]


def _rms(samples) -> float:
    return float(np.sqrt(np.mean(samples.astype("float32") ** 2))) if len(samples) else 0.0


class _Microphone:
    def __init__(self, name: str):
        self.name = name
        self.is_room = any(word in name.lower() for word in _ROOM)
        self.frames: list = []
        self.level = 0.0
        self.recording = False
        self.stream = None

    def callback(self, indata, frames, time_info, status):
        if self.recording:
            self.frames.append(indata.copy())
            self.level = min(1.0, _rms(indata) / FULL_LEVEL_RMS)

    def score(self, seconds: float | None = None, sample_rate: int = SAMPLE_RATE) -> tuple:
        """(kullanılabilir mi, kulaklık mı, konuşma/uğultu oranı); büyük olan iyidir."""
        samples = self.tail(int(seconds * sample_rate) if seconds else None)
        size = int(sample_rate * 0.03)
        levels = [_rms(samples[i:i + size]) for i in range(0, len(samples), size)]
        if not levels:
            return (False, not self.is_room, 0.0)
        loud, floor = np.percentile(levels, 90), max(8.0, np.percentile(levels, 10))
        contrast = float(loud / floor)
        return (bool(loud >= USABLE_RMS and contrast >= MIN_CONTRAST), not self.is_room, contrast)

    def tail(self, wanted: int | None):
        picked, count = [], 0
        for frame in reversed(list(self.frames)):
            picked.append(frame)
            count += len(frame)
            if wanted is not None and count >= wanted:
                break
        if not picked:
            return np.zeros(0, dtype="int16")
        samples = np.concatenate(picked[::-1]).reshape(-1)
        return samples if wanted is None else samples[-wanted:]

    def trim(self, wanted: int) -> None:
        frames, count = self.frames, 0
        for index in range(len(frames) - 1, -1, -1):
            count += len(frames[index])
            if count >= wanted:
                del frames[:index]
                return


class Recorder:
    def __init__(self, sample_rate: int = SAMPLE_RATE):
        self.sample_rate = sample_rate
        self._mics: list = []
        self._active = None
        self._recording = False
        self._headset_heard = None
        self._lock = threading.RLock()

    @property
    def level(self) -> float:
        return self._active.level if self._active and self._recording else 0.0

    @property
    def microphone(self) -> str:
        """Şu an dinlenen mikrofonun adı."""
        return self._active.name if self._active else ""

    def _open(self) -> None:
        if hasattr(sd, "_terminate"):  # sonradan takılan mikrofonlar da görünsün
            sd._terminate()
            sd._initialize()
        last_error = None
        for device, name in find_microphones():
            mic = _Microphone(name)
            options = {} if device is None else {"device": device}
            try:
                mic.stream = sd.InputStream(
                    samplerate=self.sample_rate, channels=1, dtype="int16",
                    callback=mic.callback, **options,
                )
                mic.stream.start()
                self._mics.append(mic)
            except Exception as exc:  # noqa: BLE001 - biri açılmazsa diğerleri yeter
                last_error = exc
        if not self._mics:
            raise last_error or RuntimeError("Mikrofon bulunamadı.")
        previous = self.microphone
        self._active = next(
            (m for m in self._mics if m.name == previous),
            next((m for m in self._mics if not m.is_room), self._mics[0]),
        )

    def start(self) -> None:
        with self._lock:
            if not self._mics:
                self._open()
            for mic in self._mics:
                mic.frames = []
                mic.level = 0.0
                mic.recording = True
            self._recording = True

    def _end(self) -> bool:
        was_recording, self._recording = self._recording, False
        for mic in self._mics:
            mic.recording = False
        return was_recording

    def cancel(self) -> None:
        """Kaydı dosyaya yazmadan bırakır; kayıt yoksa bir şey yapmaz."""
        with self._lock:
            self._end()
            for mic in self._mics:
                mic.frames = []

    def release(self) -> None:
        """Mikrofonları tamamen kapatır.

        Cümle aralarında açık kalırlar: yeniden açmak yarım saniye sürüyor ve
        kullanıcının ilk kelimesi kaçardı.
        """
        with self._lock:
            self.cancel()
            mics, self._mics = self._mics, []
            for mic in mics:
                try:
                    mic.stream.stop()
                    mic.stream.close()
                except Exception:  # noqa: BLE001 - çıkarılmış aygıt
                    pass

    def _choose(self, seconds: float | None = None) -> None:
        """Konuşulan mikrofona geçer."""
        if len(self._mics) < 2:
            return
        scores = {mic: mic.score(seconds, self.sample_rate) for mic in self._mics}
        now = time.monotonic()
        if any(usable and headset for usable, headset, _contrast in scores.values()):
            self._headset_heard = now
        elif self._headset_heard is not None and now - self._headset_heard < HEADSET_HOLD_SECONDS:
            return  # kullanıcı sustu; odadaki sesler onun sözü sanılmasın
        best = max(self._mics, key=scores.get)
        current = scores.get(self._active, (False, False, 0.0))
        if scores[best][0] and (
            scores[best][:2] > current[:2] or scores[best][2] > current[2] * SWITCH_RATIO
        ):
            self._active = best

    def tail(self, seconds: float):
        """Kaydın son parçasını int16 dizi olarak döner."""
        self._choose(seconds)
        if self._active is None:
            return np.zeros(0, dtype="int16")
        return self._active.tail(int(seconds * self.sample_rate))

    def trim(self, seconds: float) -> None:
        """Son parça dışındaki eski sesi atar."""
        for mic in self._mics:
            mic.trim(int(seconds * self.sample_rate))

    def stop(self) -> str:
        with self._lock:
            if not self._end():
                raise RuntimeError("Kayıt başlatılmamış.")
            self._choose()  # cümlenin tamamına bakarak son karar
            samples = self._active.tail(None)
            for mic in self._mics:
                mic.frames = []

        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(samples.tobytes())
        return tmp.name
