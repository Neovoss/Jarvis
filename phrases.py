"""Kısa sesli kalıplar: onay, vedalaşma ve ses tanımanın uydurduğu cümleler."""
import re
from difflib import SequenceMatcher

_CONFIRM = {"evet", "eminim", "onaylıyorum", "onayla"}
_CONFIRM_EXTRA = {"yap", "sil", "kapat", "taşı", "çalıştır", "tamam", "lütfen", "jarvis", "ultron"}
_FAREWELLS = (
    "görüşürüz", "görüşmek üzere", "hoşça kal", "hoşçakal",
    "konuşmayı bitir", "konuşmayı kapat", "dinlemeyi bırak",
)
_FAREWELL_EXTRA = {"tamam", "hadi", "sonra", "teşekkürler", "sağ", "ol", "jarvis", "ultron"}
_HUSH = {"dur", "sus", "yeter", "kes"}
# Ses tanımanın "Jarvis" yerine sık yazdıkları dahil.
_NAMES = {"jarvis", "jarviz", "jervis", "carvis", "carviz", "cervis", "cerviz", "çarvis", "ultron"}
# Whisper, gürültü ya da sessizlikte sık sık bu altyazı cümlelerini üretir.
_HALLUCINATIONS = (
    "altyazı", "izlediğiniz için teşekkür", "abone ol",
    "bir sonraki videoda",
)


def normalize(text: str) -> str:
    lowered = text.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\w\s]", " ", lowered).split())


def is_confirmation(text: str) -> bool:
    """Yalnızca açık ve tek başına bir onay: "evet ama dur" onay değildir."""
    words = set(normalize(text).split())
    return bool(words & _CONFIRM) and words <= _CONFIRM | _CONFIRM_EXTRA


def is_farewell(text: str) -> bool:
    cleaned = normalize(text)
    for phrase in _FAREWELLS:
        if re.search(rf"\b{phrase}\b", cleaned):
            rest = re.sub(rf"\b{phrase}\b", " ", cleaned).split()
            # Yanlış duyulan tek bir kelimeye ("Cervis") izin verilir.
            return len(set(rest) - _FAREWELL_EXTRA) <= 1
    return False


def is_hush(text: str) -> bool:
    """"Dur", "sus Jarvis": yalnızca susmasını istiyor, cevap beklemiyor."""
    words = set(normalize(text).split())
    return bool(words & _HUSH) and words <= _HUSH | {"jarvis", "ultron", "tamam"}


def _name_stems(text: str) -> list:
    # Kesme işaretinden sonraki ek ("Jarvis'e") ada dahil değildir.
    return normalize(re.sub(r"['’]\w+", "", text)).split()


def calls_jarvis(text: str) -> bool:
    return any(word in _NAMES for word in _name_stems(text))


def is_only_name(text: str) -> bool:
    words = set(_name_stems(text))
    return bool(words & _NAMES) and words <= _NAMES | {"hey", "selam", "merhaba"}


def is_echo(heard: str, spoken: str) -> bool:
    """Duyulan, hoparlörden gelen Jarvis'in kendi sözü mü?"""
    heard_words, spoken_words = normalize(heard).split(), normalize(spoken).split()
    if not heard_words or is_confirmation(heard):
        return False
    blocks = SequenceMatcher(None, heard_words, spoken_words, autojunk=False).get_matching_blocks()
    return sum(block.size for block in blocks) / len(heard_words) >= 0.6


def is_noise(text: str) -> bool:
    cleaned = normalize(text)
    # "jarvis ultron": ses tanımaya verilen ipucunun sessizlikte geri dönmesi.
    return cleaned in ("", "jarvis ultron") or any(cleaned.startswith(h) for h in _HALLUCINATIONS)
