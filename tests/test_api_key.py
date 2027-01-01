from types import SimpleNamespace as NS

import anthropic
import httpx2
import pytest

import brain as module
import config
from brain import INVALID_KEY_REPLY, Brain


def _auth_error(*_args, **_kwargs):
    response = httpx2.Response(401, request=httpx2.Request("GET", "https://x"))
    raise anthropic.AuthenticationError("no", response=response, body=None)


@pytest.fixture
def no_key(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    monkeypatch.setattr(config, "ENV_PATH", str(tmp_path / ".env"))
    return tmp_path / ".env"


def _accept(monkeypatch, retrieve):
    made = []
    client = NS(with_options=lambda **_: NS(models=NS(retrieve=retrieve)))
    monkeypatch.setattr(module.anthropic, "Anthropic", lambda api_key: made.append(api_key) or client)
    return made


def test_working_key_is_cleaned_and_saved(monkeypatch, no_key):
    made = _accept(monkeypatch, lambda model: None)
    brain = Brain()
    assert brain.missing_key
    assert brain.use_api_key(' "sk-ant-abc". ') == ""
    assert made[-1] == "sk-ant-abc"
    assert not brain.missing_key
    assert "ANTHROPIC_API_KEY=sk-ant-abc" in no_key.read_text(encoding="utf-8")


def test_rejected_or_malformed_key_is_not_saved(monkeypatch, no_key):
    _accept(monkeypatch, _auth_error)
    brain = Brain()
    assert "kabul edilmedi" in brain.use_api_key("sk-ant-abc")
    assert "benzemiyor" in brain.use_api_key("merhaba")
    assert brain.missing_key and not no_key.exists()


def test_expired_key_asks_for_a_new_one():
    brain = Brain(client=NS(messages=NS(create=_auth_error)))
    assert brain.ask("selam") == INVALID_KEY_REPLY
    assert brain.key_rejected and brain.history == []
