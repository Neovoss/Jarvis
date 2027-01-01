from persona import PERSONAS, confirmation_line, detect_persona_switch


def test_personas_have_required_keys():
    for name in ("jarvis", "ultron"):
        p = PERSONAS[name]
        assert p["label"]
        assert p["system_prompt"]
        assert p["voice"]
        assert "rate" in p and "pitch" in p


def test_detect_switch_to_ultron():
    assert detect_persona_switch("Ultron'a geç") == "ultron"
    assert detect_persona_switch("ultron moduna geç lütfen") == "ultron"


def test_detect_switch_to_jarvis():
    assert detect_persona_switch("Jarvis'e dön") == "jarvis"


def test_detect_switch_none_for_unrelated_text():
    assert detect_persona_switch("Chrome'u aç") is None


def test_confirmation_lines_exist_for_each_persona():
    assert confirmation_line("jarvis")
    assert confirmation_line("ultron")


def test_detect_switch_does_not_false_positive_on_substring():
    # "ultron ol" is in SWITCH_PHRASES but shouldn't match "Ultron olayını anlat"
    assert detect_persona_switch("Ultron olayını anlat") is None
    # "jarvis ol" is in SWITCH_PHRASES but shouldn't match "Jarvis olmasa ne yapardık"
    assert detect_persona_switch("Jarvis olmasa ne yapardık") is None
    # "ultron moduna geç" shouldn't match arbitrary text containing these words
    assert detect_persona_switch("ultron modunun değeri nedir?") is None
