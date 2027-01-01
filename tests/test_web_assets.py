from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def test_index_html_has_required_hooks():
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    for hook in [
        'id="idLabel"',
        'id="chatLog"',
        'id="textInput"',
        'id="micBtn"',
        'id="sendBtn"',
        'id="personaJarvisBtn"',
        'id="personaUltronBtn"',
        'id="clock"',
    ]:
        assert hook in html, f"{hook} index.html içinde bulunamadı"


def test_app_js_calls_pywebview_api():
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    for call in [
        "window.pywebview.api.send_text",
        "window.pywebview.api.start_recording",
        "window.pywebview.api.stop_recording",
        "window.pywebview.api.get_persona",
    ]:
        assert call in js, f"{call} app.js içinde bulunamadı"


def test_app_js_syncs_persona_on_pywebviewready():
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    assert "pywebviewready" in js, "pywebviewready listener app.js içinde bulunamadı"
