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
