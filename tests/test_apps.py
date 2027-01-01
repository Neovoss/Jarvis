from tools import apps


def test_open_path_calls_os_startfile(monkeypatch):
    calls = []
    monkeypatch.setattr(apps.os, "startfile", lambda path: calls.append(path))

    result = apps.open_path("C:\\Users\\berke\\Desktop\\rapor.docx")

    assert calls == ["C:\\Users\\berke\\Desktop\\rapor.docx"]
    assert "açıldı" in result


def test_open_app_uses_subprocess_popen(monkeypatch):
    calls = []

    class FakePopen:
        def __init__(self, cmd, shell=False):
            calls.append((cmd, shell))

    monkeypatch.setattr(apps.subprocess, "Popen", FakePopen)

    result = apps.open_app("chrome")

    assert calls == [("chrome", True)]
    assert "başlatıldı" in result
