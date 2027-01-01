"""Konuşmanın başladığını ve bittiğini algılar (düğmeye basmadan diyalog için)."""
import time

SAMPLE_RATE = 16000
TAIL_SECONDS = 2.0  # her kontrolde bakılan son ses parçası
POLL_SECONDS = 0.2
MIN_SPEECH_SECONDS = 0.25  # tıkırtı gibi kısa sesler konuşma sayılmaz
END_SILENCE_SECONDS = 1.3
MAX_UTTERANCE_SECONDS = 30
IDLE_TIMEOUT_SECONDS = 60
INTERRUPT_WINDOW_SECONDS = 1.0
INTERRUPT_SPEECH_SECONDS = 0.35


def find_speech(samples) -> list:
    """int16 ses içindeki konuşma aralıklarını (başlangıç, bitiş) saniye olarak döner."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(min_silence_duration_ms=200, speech_pad_ms=0)
    spans = get_speech_timestamps(samples.astype("float32") / 32768, options)
    return [(s["start"] / SAMPLE_RATE, s["end"] / SAMPLE_RATE) for s in spans]


def wait_for_utterance(
    recorder, cancelled, find_speech_fn=find_speech, clock=time.monotonic,
    idle_timeout=IDLE_TIMEOUT_SECONDS, already_speaking=False,
) -> str:
    """Bir cümle bitene kadar bekler: "speech", "timeout" veya "cancelled" döner."""
    began = clock()
    speech_began = began if already_speaking else None
    while not cancelled.wait(POLL_SECONDS):
        now = clock()
        samples = recorder.tail(TAIL_SECONDS)
        spans = find_speech_fn(samples)
        if speech_began is None:
            if sum(end - start for start, end in spans) >= MIN_SPEECH_SECONDS:
                speech_began = now
            elif now - began >= idle_timeout:
                return "timeout"
            else:
                # Uzun sessizlik birikip yazıya dökmeyi yavaşlatmasın.
                recorder.trim(TAIL_SECONDS)
            continue
        length = len(samples) / SAMPLE_RATE
        silence = length - spans[-1][1] if spans else length
        if silence >= END_SILENCE_SECONDS or now - speech_began >= MAX_UTTERANCE_SECONDS:
            return "speech"
    return "cancelled"


def watch_for_interruption(recorder, cancelled, is_speaking, find_speech_fn=find_speech) -> str:
    """Jarvis konuşurken mikrofonu izler: "speech", "spoken" (sözü bitti) veya "cancelled"."""
    while not cancelled.wait(POLL_SECONDS):
        speaking = is_speaking()
        spans = find_speech_fn(recorder.tail(INTERRUPT_WINDOW_SECONDS))
        # Söz bittiği anda başlayan kısa bir "evet" de kaçmasın diye önce sese bakılır.
        if sum(end - start for start, end in spans) >= INTERRUPT_SPEECH_SECONDS:
            return "speech"
        if not speaking:
            return "spoken"
        recorder.trim(TAIL_SECONDS)
    return "cancelled"
