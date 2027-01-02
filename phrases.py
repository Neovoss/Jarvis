"""Kısa sesli kalıplar: onay, vedalaşma ve ses tanımanın uydurduğu cümleler."""
import re
from difflib import SequenceMatcher

# Ses tanımaya ipucu: Türkçe cümlede sık geçen adlar ve İngilizce kelimeler.
SPEECH_HINT = (
    "Jarvis, Ultron, Chrome, Firefox, YouTube, Spotify, Discord, Steam, WhatsApp, Instagram, "
    "GitHub, Visual Studio Code, Windows, Downloads, screenshot, playlist, browser, update, "
    "meeting, reminder, repository, pull request"
)
_CONFIRM = {"evet", "eminim", "onaylıyorum", "onayla", "yes", "confirm"}
_CONFIRM_EXTRA = {"yap", "sil", "kapat", "taşı", "çalıştır", "tamam", "lütfen", "jarvis", "ultron",
                  "do", "it", "please"}
_FAREWELLS = (
    "görüşürüz", "görüşmek üzere", "hoşça kal", "hoşçakal",
    "konuşmayı bitir", "konuşmayı kapat", "dinlemeyi bırak",
    "goodbye", "good bye", "bye", "see you", "stop listening",
)
_FAREWELL_EXTRA = {"tamam", "hadi", "sonra", "teşekkürler", "sağ", "ol", "jarvis", "ultron",
                   "okay", "ok", "thanks", "later", "bye"}
_HUSH = {"dur", "sus", "yeter", "kes", "stop", "quiet", "enough"}
# Ses tanımanın "Jarvis" yerine sık yazdıkları dahil.
_NAMES = {"jarvis", "jarviz", "jervis", "carvis", "carviz", "cervis", "cerviz", "çarvis", "ultron"}
# Whisper, gürültü ya da sessizlikte sık sık bu altyazı cümlelerini üretir.
_HALLUCINATIONS = (
    "altyazı", "izlediğiniz için teşekkür", "abone ol",
    "bir sonraki videoda", "bu videoyu beğenmeyi",
    "thank you for watching", "thanks for watching",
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
    return bool(words & _HUSH) and words <= _HUSH | {"jarvis", "ultron", "tamam", "be", "it", "please"}


def _name_stems(text: str) -> list:
    # Kesme işaretinden sonraki ek ("Jarvis'e") ada dahil değildir.
    return normalize(re.sub(r"['’]\w+", "", text)).split()


def calls_jarvis(text: str) -> bool:
    return any(word in _NAMES for word in _name_stems(text))


def is_only_name(text: str) -> bool:
    words = set(_name_stems(text))
    return bool(words & _NAMES) and words <= _NAMES | {"hey", "selam", "merhaba", "hi", "hello", "okay", "ok"}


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
    if len(cleaned.split()) >= 3 and f" {cleaned} " in f" {normalize(SPEECH_HINT)} ":
        return True
    return cleaned in ("", "jarvis ultron") or any(cleaned.startswith(h) for h in _HALLUCINATIONS)


_ENGLISH = set(
    "the is are am was were i i'm i've i'll you you're your it it's its that's this that there "
    "to and of for with have has can can't could would will what which how do does did don't "
    "not no yes my me we done sorry sure opened opening closed closing playing now "
    "turned turning set started stopped deleted moved saved found here".split()
)


def is_english(text: str) -> bool:
    """Cevap İngilizce mi? İçinde İngilizce kelime geçen Türkçe cümle sayılmaz."""
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", text.replace("’", "'").lower())
    english = sum(word in _ENGLISH for word in words)
    turkish = sum(bool(re.search("[çğışöü]", word)) for word in words)
    return english > turkish and english / len(words) > 0.25
