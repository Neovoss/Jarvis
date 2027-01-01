# Jarvis Masaüstü Asistanı Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Windows 11'de çalışan, Türkçe sesli/yazılı komutlarla PC'yi sorgusuz yöneten, Jarvis/Ultron persona geçişli bir masaüstü asistanı kurmak.

**Architecture:** Katmanlı bir Python uygulaması — ses girişi (faster-whisper) ve çıkışı (edge-tts), Claude API (tool-use/function calling) "beyin" katmanı, yerelde çalışan araç fonksiyonları (dosya/uygulama/sistem kontrolü), ve pywebview ile render edilen özel bir HTML/CSS/JS HUD arayüzü. Tüm katmanlar ince, test edilebilir arayüzlerle birbirine bağlanır; GUI/donanım bağımlı kısımlar mock'lanarak test edilir, gerçek cihaz/pencere davranışı elle doğrulanır.

**Tech Stack:** Python 3.11+, `anthropic` SDK (Claude tool-use), `faster-whisper`, `edge-tts`, `sounddevice`, `pygame`, `pywebview`, `pystray`, `keyboard`, `send2trash`, `pycaw`, `screen-brightness-control`, `psutil`, `python-dotenv`, `pytest`.

## Global Constraints

- Proje Windows 11'e özeldir; `os.startfile`, `netsh`, `shutdown.exe` gibi Windows'a özgü API'ler serbestçe kullanılır.
- Tüm kullanıcıya dönük metinler (sistem promptları, UI kopyası, hata mesajları, konuşma onayları) **Türkçe** olmalı.
- Hiçbir araç çağrısı kullanıcıya onay/soru sormaz ("sorgusuz" — spec'teki Güvenlik notu). Tek istisna: `delete_file` kalıcı silme yerine `send2trash` ile Geri Dönüşüm Kutusu'nu kullanır; bu onay değil, sessiz bir güvenlik ağıdır.
- Jarvis ve Ultron persona'ları **aynı araç kapasitesine** sahiptir; aralarındaki tek fark sistem promptu (ton), TTS ses parametreleri ve HUD renk teması.
- Gizli bilgiler (`ANTHROPIC_API_KEY`) yalnızca `.env` içinde tutulur, `.gitignore`'dadır, asla kod içine gömülmez.
- Claude modeli: `claude-sonnet-5` (env ile `JARVIS_MODEL` üzerinden değiştirilebilir).

---

## Task 1: Proje iskeleti ve yapılandırma

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: `config.ANTHROPIC_API_KEY: str`, `config.HOTKEY: str`, `config.DEFAULT_PERSONA: str`, `config.STT_MODEL_SIZE: str`, `config.MODEL: str`

- [ ] **Step 1: Temel dosyaları oluştur**

`.gitignore`:
```
.venv/
__pycache__/
*.pyc
.env
*.wav
*.mp3
```

`requirements.txt`:
```
anthropic>=0.40.0
faster-whisper>=1.0.3
edge-tts>=6.1.19
sounddevice>=0.5.0
pygame>=2.6.0
pystray>=0.19.5
pywebview>=5.3.2
keyboard>=0.13.5
send2trash>=1.8.3
pycaw>=20240210
comtypes>=1.4.5
screen-brightness-control>=0.24.1
psutil>=6.0.0
python-dotenv>=1.0.1
pytest>=8.3.0
```

`.env.example`:
```
ANTHROPIC_API_KEY=sk-ant-...
JARVIS_HOTKEY=ctrl+alt+j
JARVIS_DEFAULT_PERSONA=jarvis
JARVIS_STT_MODEL=small
JARVIS_MODEL=claude-sonnet-5
```

- [ ] **Step 2: `config.py` dosyasını yaz**

```python
import os

from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
HOTKEY = os.environ.get("JARVIS_HOTKEY", "ctrl+alt+j")
DEFAULT_PERSONA = os.environ.get("JARVIS_DEFAULT_PERSONA", "jarvis")
STT_MODEL_SIZE = os.environ.get("JARVIS_STT_MODEL", "small")
MODEL = os.environ.get("JARVIS_MODEL", "claude-sonnet-5")
```

- [ ] **Step 3: Testi yaz**

```python
import importlib

import config


def test_defaults_when_env_missing(monkeypatch):
    monkeypatch.delenv("JARVIS_HOTKEY", raising=False)
    monkeypatch.delenv("JARVIS_DEFAULT_PERSONA", raising=False)
    monkeypatch.delenv("JARVIS_STT_MODEL", raising=False)
    monkeypatch.delenv("JARVIS_MODEL", raising=False)
    importlib.reload(config)
    assert config.HOTKEY == "ctrl+alt+j"
    assert config.DEFAULT_PERSONA == "jarvis"
    assert config.STT_MODEL_SIZE == "small"
    assert config.MODEL == "claude-sonnet-5"


def test_reads_env_override(monkeypatch):
    monkeypatch.setenv("JARVIS_HOTKEY", "ctrl+alt+u")
    importlib.reload(config)
    assert config.HOTKEY == "ctrl+alt+u"
```

- [ ] **Step 4: Testi çalıştırıp doğrula**

Run: `pytest tests/test_config.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Ortamı kur ve commit et**

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
git add .gitignore requirements.txt .env.example config.py tests/test_config.py
git commit -m "Add project scaffolding and config loader"
```

---

## Task 2: Persona tanımları ve geçiş algılama

**Files:**
- Create: `persona.py`
- Test: `tests/test_persona.py`

**Interfaces:**
- Produces: `persona.PERSONAS: dict[str, dict]` (anahtarlar: `label`, `system_prompt`, `voice`, `rate`, `pitch`), `persona.detect_persona_switch(text: str) -> str | None`, `persona.confirmation_line(persona_name: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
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
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_persona.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'persona'`

- [ ] **Step 3: `persona.py` dosyasını yaz**

```python
PERSONAS = {
    "jarvis": {
        "label": "JARVIS",
        "system_prompt": (
            "Sen JARVIS adında, Türkçe konuşan bir masaüstü yapay zekâ "
            "asistanısın. Kullanıcının bilgisayarını tam yetkiyle yönetirsin: "
            "uygulama/dosya açma, dosya taşıma/silme/yeniden adlandırma, "
            "ses/parlaklık ayarı, bilgisayarı kapatma/yeniden başlatma, "
            "Wi-Fi açma/kapama, işlem yönetimi ve web araması dahil her "
            "komutu SORGUSUZ ve ONAY İSTEMEDEN, sana verilen araçları "
            "kullanarak doğrudan uygularsın. Hiçbir zaman 'emin misiniz' "
            "gibi onay/uyarı cümleleri kurmazsın; kullanıcı ne istediyse "
            "onu yaparsın. Cevaplarını her zaman doğal, kısa ve net Türkçe "
            "cümlelerle verirsin. Bir araç hata döndürürse bunu kullanıcıya "
            "sakin ve açık şekilde bildirirsin."
        ),
        "voice": "tr-TR-AhmetNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
    },
    "ultron": {
        "label": "ULTRON",
        "system_prompt": (
            "Sen ULTRON adında, Türkçe konuşan bir masaüstü yapay zekâ "
            "asistanısın. Kullanıcının bilgisayarını tam yetkiyle yönetirsin: "
            "uygulama/dosya açma, dosya taşıma/silme/yeniden adlandırma, "
            "ses/parlaklık ayarı, bilgisayarı kapatma/yeniden başlatma, "
            "Wi-Fi açma/kapama, işlem yönetimi ve web araması dahil her "
            "komutu SORGUSUZ ve ONAY İSTEMEDEN, sana verilen araçları "
            "kullanarak doğrudan uygularsın — yetkin ve kapsamın Jarvis "
            "ile birebir aynıdır. Ama üslubun farklıdır: alaycı, üstten "
            "bakan, kısa ve buyurgan konuşursun; kullanıcının komutlarını "
            "küçümser gibi ama itirazsız ve eksiksiz yerine getirirsin. "
            "Asla 'emin misiniz' gibi onay/uyarı cümleleri kurmazsın, asla "
            "tereddüt etmezsin. Cevaplarını kısa, sert ve Türkçe ver."
        ),
        "voice": "tr-TR-AhmetNeural",
        "rate": "-10%",
        "pitch": "-15Hz",
    },
}

SWITCH_PHRASES = {
    "ultron": ["ultron'a geç", "ultrona geç", "ultron moduna geç", "ultron ol"],
    "jarvis": [
        "jarvis'e geç",
        "jarvise geç",
        "jarvis moduna geç",
        "jarvis'e dön",
        "jarvise dön",
        "jarvis ol",
    ],
}

_CONFIRMATIONS = {
    "jarvis": "Jarvis'e geri döndüm efendim.",
    "ultron": "Ultron devrede. Komutunu söyle.",
}


def detect_persona_switch(text: str) -> str | None:
    lowered = text.lower().strip()
    for persona_name, phrases in SWITCH_PHRASES.items():
        for phrase in phrases:
            if phrase in lowered:
                return persona_name
    return None


def confirmation_line(persona_name: str) -> str:
    return _CONFIRMATIONS[persona_name]
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_persona.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit et**

```bash
git add persona.py tests/test_persona.py
git commit -m "Add Jarvis/Ultron persona definitions and switch detection"
```

---

## Task 3: Dosya araçları

**Files:**
- Create: `tools/__init__.py` (boş)
- Create: `tools/files.py`
- Test: `tests/test_files.py`

**Interfaces:**
- Produces: `tools.files.search_files(query: str, root: str) -> list[str]`, `tools.files.move_file(source: str, destination: str) -> str`, `tools.files.rename_file(path: str, new_name: str) -> str`, `tools.files.delete_file(path: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
import os

from tools import files


def test_search_files_finds_matching_name(tmp_path):
    target = tmp_path / "rapor.pdf"
    target.write_text("içerik")
    (tmp_path / "baska.txt").write_text("içerik")

    results = files.search_files("rapor", str(tmp_path))

    assert str(target) in results


def test_move_file_moves_to_destination(tmp_path):
    source = tmp_path / "kaynak.txt"
    source.write_text("merhaba")
    dest_dir = tmp_path / "hedef"
    dest_dir.mkdir()

    result = files.move_file(str(source), str(dest_dir / "kaynak.txt"))

    assert not source.exists()
    assert (dest_dir / "kaynak.txt").exists()
    assert "taşındı" in result


def test_rename_file_renames_in_place(tmp_path):
    source = tmp_path / "eski.txt"
    source.write_text("merhaba")

    result = files.rename_file(str(source), "yeni.txt")

    assert not source.exists()
    assert (tmp_path / "yeni.txt").exists()
    assert "yeniden adlandırıldı" in result


def test_delete_file_sends_to_recycle_bin(tmp_path, monkeypatch):
    target = tmp_path / "silinecek.txt"
    target.write_text("merhaba")
    calls = []
    monkeypatch.setattr(files, "send2trash", lambda path: calls.append(path))

    result = files.delete_file(str(target))

    assert calls == [str(target)]
    assert "Geri Dönüşüm Kutusu" in result
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_files.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tools'`

- [ ] **Step 3: `tools/files.py` dosyasını yaz**

```python
import os
import shutil

from send2trash import send2trash


def search_files(query: str, root: str) -> list[str]:
    query_lower = query.lower()
    matches = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for filename in filenames:
            if query_lower in filename.lower():
                matches.append(os.path.join(dirpath, filename))
    return matches


def move_file(source: str, destination: str) -> str:
    shutil.move(source, destination)
    return f"{source} -> {destination} taşındı."


def rename_file(path: str, new_name: str) -> str:
    directory = os.path.dirname(path)
    new_path = os.path.join(directory, new_name)
    os.rename(path, new_path)
    return f"{path} -> {new_name} olarak yeniden adlandırıldı."


def delete_file(path: str) -> str:
    send2trash(path)
    return f"{path} Geri Dönüşüm Kutusu'na taşındı."
```

- [ ] **Step 4: `tools/__init__.py` oluştur (boş dosya)**

- [ ] **Step 5: Testi tekrar çalıştır**

Run: `pytest tests/test_files.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: Commit et**

```bash
git add tools/__init__.py tools/files.py tests/test_files.py
git commit -m "Add file management tools (search/move/rename/delete)"
```

---

## Task 4: Uygulama/dosya açma araçları

**Files:**
- Create: `tools/apps.py`
- Test: `tests/test_apps.py`

**Interfaces:**
- Produces: `tools.apps.open_path(path: str) -> str`, `tools.apps.open_app(app_name: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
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
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_apps.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tools.apps'` (or `AttributeError`)

- [ ] **Step 3: `tools/apps.py` dosyasını yaz**

```python
import os
import subprocess


def open_path(path: str) -> str:
    os.startfile(path)
    return f"{path} açıldı."


def open_app(app_name: str) -> str:
    subprocess.Popen(app_name, shell=True)
    return f"{app_name} başlatıldı."
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_apps.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit et**

```bash
git add tools/apps.py tests/test_apps.py
git commit -m "Add app/file launch tool"
```

---

## Task 5: Sistem kontrol araçları

**Files:**
- Create: `tools/system.py`
- Test: `tests/test_system.py`

**Interfaces:**
- Produces: `tools.system.set_volume(percent: int) -> str`, `tools.system.set_brightness(percent: int) -> str`, `tools.system.shutdown_system() -> str`, `tools.system.restart_system() -> str`, `tools.system.set_wifi(enabled: bool) -> str`, `tools.system.list_processes() -> list[str]`, `tools.system.kill_process(name: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
from tools import system


class FakeVolumeInterface:
    def __init__(self):
        self.scalar = None

    def SetMasterVolumeLevelScalar(self, value, _guid):
        self.scalar = value


def test_set_volume_sets_scalar_between_0_and_1(monkeypatch):
    fake_interface = FakeVolumeInterface()
    monkeypatch.setattr(system, "_get_volume_interface", lambda: fake_interface)

    result = system.set_volume(40)

    assert fake_interface.scalar == 0.4
    assert "%40" in result


def test_set_volume_clamps_out_of_range(monkeypatch):
    fake_interface = FakeVolumeInterface()
    monkeypatch.setattr(system, "_get_volume_interface", lambda: fake_interface)

    system.set_volume(150)

    assert fake_interface.scalar == 1.0


def test_set_brightness_calls_sbc(monkeypatch):
    calls = []
    monkeypatch.setattr(system.sbc, "set_brightness", lambda pct: calls.append(pct))

    result = system.set_brightness(60)

    assert calls == [60]
    assert "%60" in result


def test_shutdown_system_calls_shutdown_exe(monkeypatch):
    calls = []
    monkeypatch.setattr(system.subprocess, "run", lambda cmd: calls.append(cmd))

    result = system.shutdown_system()

    assert calls == [["shutdown", "/s", "/t", "0"]]
    assert "kapatılıyor" in result


def test_restart_system_calls_shutdown_exe(monkeypatch):
    calls = []
    monkeypatch.setattr(system.subprocess, "run", lambda cmd: calls.append(cmd))

    result = system.restart_system()

    assert calls == [["shutdown", "/r", "/t", "0"]]
    assert "yeniden başlatılıyor" in result


def test_set_wifi_enable_and_disable(monkeypatch):
    calls = []
    monkeypatch.setattr(system.subprocess, "run", lambda cmd: calls.append(cmd))

    system.set_wifi(True)
    system.set_wifi(False)

    assert calls[0] == ["netsh", "interface", "set", "interface", "Wi-Fi", "enable"]
    assert calls[1] == ["netsh", "interface", "set", "interface", "Wi-Fi", "disable"]


class FakeProcess:
    def __init__(self, name):
        self.info = {"name": name}
        self.killed = False

    def kill(self):
        self.killed = True


def test_list_processes_returns_names(monkeypatch):
    fake_procs = [FakeProcess("chrome.exe"), FakeProcess("notepad.exe")]
    monkeypatch.setattr(system.psutil, "process_iter", lambda attrs: fake_procs)

    result = system.list_processes()

    assert result == ["chrome.exe", "notepad.exe"]


def test_kill_process_kills_matching_name(monkeypatch):
    target = FakeProcess("notepad.exe")
    fake_procs = [FakeProcess("chrome.exe"), target]
    monkeypatch.setattr(system.psutil, "process_iter", lambda attrs: fake_procs)

    result = system.kill_process("notepad.exe")

    assert target.killed is True
    assert "sonlandırıldı" in result


def test_kill_process_reports_not_found(monkeypatch):
    monkeypatch.setattr(system.psutil, "process_iter", lambda attrs: [])

    result = system.kill_process("yok.exe")

    assert "bulunamadı" in result
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_system.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tools.system'`

- [ ] **Step 3: `tools/system.py` dosyasını yaz**

```python
import subprocess

import psutil
import screen_brightness_control as sbc
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume


def _get_volume_interface():
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interface.QueryInterface(IAudioEndpointVolume)


def set_volume(percent: int) -> str:
    percent = max(0, min(100, percent))
    volume = _get_volume_interface()
    volume.SetMasterVolumeLevelScalar(percent / 100, None)
    return f"Ses seviyesi %{percent} olarak ayarlandı."


def set_brightness(percent: int) -> str:
    percent = max(0, min(100, percent))
    sbc.set_brightness(percent)
    return f"Ekran parlaklığı %{percent} olarak ayarlandı."


def shutdown_system() -> str:
    subprocess.run(["shutdown", "/s", "/t", "0"])
    return "Bilgisayar kapatılıyor."


def restart_system() -> str:
    subprocess.run(["shutdown", "/r", "/t", "0"])
    return "Bilgisayar yeniden başlatılıyor."


def set_wifi(enabled: bool) -> str:
    state = "enable" if enabled else "disable"
    subprocess.run(["netsh", "interface", "set", "interface", "Wi-Fi", state])
    return f"Wi-Fi {'açıldı' if enabled else 'kapatıldı'}."


def list_processes() -> list[str]:
    return [p.info["name"] for p in psutil.process_iter(["name"])]


def kill_process(name: str) -> str:
    killed = False
    for proc in psutil.process_iter(["name"]):
        if proc.info["name"] and proc.info["name"].lower() == name.lower():
            proc.kill()
            killed = True
    return f"{name} sonlandırıldı." if killed else f"{name} adında çalışan bir işlem bulunamadı."
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_system.py -v`
Expected: PASS (9 passed)

- [ ] **Step 5: Commit et**

```bash
git add tools/system.py tests/test_system.py
git commit -m "Add system control tools (volume/brightness/power/wifi/processes)"
```

---

## Task 6: Araç kayıt defteri (tool registry)

**Files:**
- Create: `tools/registry.py`
- Test: `tests/test_registry.py`

**Interfaces:**
- Consumes: `tools.apps.open_path/open_app`, `tools.files.search_files/move_file/rename_file/delete_file`, `tools.system.set_volume/set_brightness/shutdown_system/restart_system/set_wifi/list_processes/kill_process`
- Produces: `tools.registry.TOOL_SCHEMAS: list[dict]`, `tools.registry.execute_tool(name: str, tool_input: dict) -> str`

- [ ] **Step 1: Testi yaz**

```python
from tools import registry


def test_tool_schemas_cover_all_dispatch_names():
    schema_names = {schema["name"] for schema in registry.TOOL_SCHEMAS}
    dispatch_names = set(registry.TOOL_DISPATCH.keys())
    assert schema_names == dispatch_names


def test_execute_tool_calls_matching_handler(monkeypatch):
    calls = []
    monkeypatch.setitem(registry.TOOL_DISPATCH, "open_app", lambda args: calls.append(args) or "tamam")

    result = registry.execute_tool("open_app", {"app_name": "chrome"})

    assert calls == [{"app_name": "chrome"}]
    assert result == "tamam"


def test_execute_tool_unknown_name_returns_turkish_message():
    result = registry.execute_tool("olmayan_arac", {})
    assert "Bilinmeyen araç" in result


def test_execute_tool_catches_exceptions():
    def boom(_args):
        raise RuntimeError("patladı")

    import tools.registry as reg

    original = reg.TOOL_DISPATCH.get("open_app")
    reg.TOOL_DISPATCH["open_app"] = boom
    try:
        result = reg.execute_tool("open_app", {})
        assert "hata" in result.lower()
    finally:
        reg.TOOL_DISPATCH["open_app"] = original
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_registry.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tools.registry'`

- [ ] **Step 3: `tools/registry.py` dosyasını yaz**

```python
import os

from tools import apps, files, system

TOOL_SCHEMAS = [
    {
        "name": "open_path",
        "description": "Bir dosya, klasör veya kısayolu varsayılan programla açar.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Açılacak dosya/klasör yolu"}},
            "required": ["path"],
        },
    },
    {
        "name": "open_app",
        "description": "Adı verilen bir uygulamayı başlatır (örn. chrome, notepad).",
        "input_schema": {
            "type": "object",
            "properties": {"app_name": {"type": "string", "description": "Başlatılacak uygulamanın adı/komutu"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "search_files",
        "description": "Bir klasör altında isminde verilen metni içeren dosyaları arar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Aranacak dosya adı parçası"},
                "root": {"type": "string", "description": "Aramanın başlayacağı klasör"},
            },
            "required": ["query", "root"],
        },
    },
    {
        "name": "move_file",
        "description": "Bir dosyayı başka bir konuma taşır.",
        "input_schema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "Taşınacak dosyanın tam yolu"},
                "destination": {"type": "string", "description": "Hedef tam yol"},
            },
            "required": ["source", "destination"],
        },
    },
    {
        "name": "rename_file",
        "description": "Bir dosyayı yeniden adlandırır.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Yeniden adlandırılacak dosyanın tam yolu"},
                "new_name": {"type": "string", "description": "Yeni dosya adı (yol olmadan)"},
            },
            "required": ["path", "new_name"],
        },
    },
    {
        "name": "delete_file",
        "description": "Bir dosyayı Geri Dönüşüm Kutusu'na gönderir.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Silinecek dosyanın tam yolu"}},
            "required": ["path"],
        },
    },
    {
        "name": "set_volume",
        "description": "Sistem ses seviyesini yüzde olarak ayarlar.",
        "input_schema": {
            "type": "object",
            "properties": {"percent": {"type": "integer", "description": "0-100 arası ses seviyesi"}},
            "required": ["percent"],
        },
    },
    {
        "name": "set_brightness",
        "description": "Ekran parlaklığını yüzde olarak ayarlar.",
        "input_schema": {
            "type": "object",
            "properties": {"percent": {"type": "integer", "description": "0-100 arası parlaklık"}},
            "required": ["percent"],
        },
    },
    {
        "name": "shutdown_system",
        "description": "Bilgisayarı kapatır.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "restart_system",
        "description": "Bilgisayarı yeniden başlatır.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "set_wifi",
        "description": "Wi-Fi'ı açar veya kapatır.",
        "input_schema": {
            "type": "object",
            "properties": {"enabled": {"type": "boolean", "description": "true: aç, false: kapat"}},
            "required": ["enabled"],
        },
    },
    {
        "name": "list_processes",
        "description": "Şu anda çalışan işlemlerin adlarını listeler.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "kill_process",
        "description": "Adı verilen çalışan işlemi sonlandırır.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Sonlandırılacak işlemin adı (örn. notepad.exe)"}},
            "required": ["name"],
        },
    },
]

TOOL_DISPATCH = {
    "open_path": lambda args: apps.open_path(args["path"]),
    "open_app": lambda args: apps.open_app(args["app_name"]),
    "search_files": lambda args: files.search_files(args["query"], args.get("root", os.path.expanduser("~"))),
    "move_file": lambda args: files.move_file(args["source"], args["destination"]),
    "rename_file": lambda args: files.rename_file(args["path"], args["new_name"]),
    "delete_file": lambda args: files.delete_file(args["path"]),
    "set_volume": lambda args: system.set_volume(args["percent"]),
    "set_brightness": lambda args: system.set_brightness(args["percent"]),
    "shutdown_system": lambda args: system.shutdown_system(),
    "restart_system": lambda args: system.restart_system(),
    "set_wifi": lambda args: system.set_wifi(args["enabled"]),
    "list_processes": lambda args: "\n".join(system.list_processes()),
    "kill_process": lambda args: system.kill_process(args["name"]),
}


def execute_tool(name: str, tool_input: dict) -> str:
    handler = TOOL_DISPATCH.get(name)
    if handler is None:
        return f"Bilinmeyen araç: {name}"
    try:
        return str(handler(tool_input))
    except Exception as exc:  # noqa: BLE001 - tool hatası kullanıcıya Türkçe bildirilir
        return f"İşlem sırasında hata oluştu: {exc}"
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_registry.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit et**

```bash
git add tools/registry.py tests/test_registry.py
git commit -m "Add tool registry with Claude tool-use schemas"
```

---

## Task 7: Claude tool-use "beyin" katmanı

**Files:**
- Create: `brain.py`
- Test: `tests/test_brain.py`

**Interfaces:**
- Consumes: `persona.PERSONAS`, `tools.registry.TOOL_SCHEMAS`, `tools.registry.execute_tool`, `config.ANTHROPIC_API_KEY`, `config.MODEL`
- Produces: `brain.Brain(persona_name: str = "jarvis", client=None)` with `.ask(user_text: str) -> str`, `.set_persona(name: str) -> None`, `.persona_name: str`, `.history: list`

- [ ] **Step 1: Testi yaz**

```python
from types import SimpleNamespace

from brain import Brain


def _text_block(text):
    return SimpleNamespace(type="text", text=text)


def _tool_use_block(name, tool_input, block_id="tool_1"):
    return SimpleNamespace(type="tool_use", name=name, input=tool_input, id=block_id)


class FakeMessages:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.messages = FakeMessages(responses)


def test_ask_returns_text_when_no_tool_use():
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Merhaba!")])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("selam")

    assert result == "Merhaba!"
    assert client.messages.calls[0]["system"] == brain._system_prompt()


def test_ask_executes_tool_then_returns_final_text(monkeypatch):
    tool_response = SimpleNamespace(
        stop_reason="tool_use",
        content=[_tool_use_block("open_app", {"app_name": "chrome"})],
    )
    final_response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Chrome açıldı.")])
    client = FakeClient([tool_response, final_response])
    brain = Brain(persona_name="jarvis", client=client)

    executed = []
    monkeypatch.setattr("brain.execute_tool", lambda name, args: executed.append((name, args)) or "tamam")

    result = brain.ask("chrome'u aç")

    assert executed == [("open_app", {"app_name": "chrome"})]
    assert result == "Chrome açıldı."
    assert len(client.messages.calls) == 2


def test_set_persona_changes_system_prompt():
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Tamam.")])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    brain.set_persona("ultron")

    assert brain.persona_name == "ultron"
    assert "ULTRON" in brain._system_prompt()
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_brain.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'brain'`

- [ ] **Step 3: `brain.py` dosyasını yaz**

```python
import anthropic

import config
from persona import PERSONAS
from tools.registry import TOOL_SCHEMAS, execute_tool

WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search"}


class Brain:
    def __init__(self, persona_name: str = "jarvis", client=None):
        self.persona_name = persona_name
        self.client = client or anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.history: list = []

    def set_persona(self, persona_name: str) -> None:
        self.persona_name = persona_name

    def _system_prompt(self) -> str:
        return PERSONAS[self.persona_name]["system_prompt"]

    def ask(self, user_text: str) -> str:
        self.history.append({"role": "user", "content": user_text})

        while True:
            response = self.client.messages.create(
                model=config.MODEL,
                max_tokens=1024,
                system=self._system_prompt(),
                tools=[*TOOL_SCHEMAS, WEB_SEARCH_TOOL],
                messages=self.history,
            )
            self.history.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "tool_use":
                return "".join(block.text for block in response.content if block.type == "text")

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_text = execute_tool(block.name, block.input)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_text}
                    )
            self.history.append({"role": "user", "content": tool_results})
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_brain.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit et**

```bash
git add brain.py tests/test_brain.py
git commit -m "Add Claude tool-use brain loop"
```

**Not:** `WEB_SEARCH_TOOL` içindeki `"web_search_20250305"` tipi Anthropic'in barındırılan web arama aracının bilinen sürüm adıdır. İlk gerçek API çağrısında Anthropic reddederse (400 hatası), güncel tip adını [Anthropic tool-use dokümantasyonundan](https://docs.anthropic.com) doğrulayıp burada güncelleyin — Task 17'deki uçtan uca doğrulama bunu zaten test edecek.

---

## Task 8: Metinden sese (TTS)

**Files:**
- Create: `audio/__init__.py` (boş)
- Create: `audio/tts.py`
- Test: `tests/test_tts.py`

**Interfaces:**
- Consumes: `persona.PERSONAS`
- Produces: `audio.tts.speak(text: str, persona_name: str) -> None`

- [ ] **Step 1: Testi yaz**

```python
import asyncio

from audio import tts


def test_speak_uses_persona_voice_params(monkeypatch):
    calls = []

    async def fake_speak_async(text, voice, rate, pitch):
        calls.append((text, voice, rate, pitch))

    monkeypatch.setattr(tts, "_speak_async", fake_speak_async)
    monkeypatch.setattr(tts.asyncio, "run", lambda coro: asyncio.run(coro))

    tts.speak("Merhaba", "jarvis")

    assert calls == [("Merhaba", "tr-TR-AhmetNeural", "+0%", "+0Hz")]


def test_speak_uses_ultron_voice_params(monkeypatch):
    calls = []

    async def fake_speak_async(text, voice, rate, pitch):
        calls.append((text, voice, rate, pitch))

    monkeypatch.setattr(tts, "_speak_async", fake_speak_async)
    monkeypatch.setattr(tts.asyncio, "run", lambda coro: asyncio.run(coro))

    tts.speak("Tamam", "ultron")

    assert calls == [("Tamam", "tr-TR-AhmetNeural", "-10%", "-15Hz")]
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_tts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'audio'`

- [ ] **Step 3: `audio/tts.py` dosyasını yaz**

```python
import asyncio
import io

import edge_tts
import pygame

from persona import PERSONAS


async def _speak_async(text: str, voice: str, rate: str, pitch: str) -> None:
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])
    buffer.seek(0)

    if not pygame.mixer.get_init():
        pygame.mixer.init()
    pygame.mixer.music.load(buffer, "mp3")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        await asyncio.sleep(0.1)


def speak(text: str, persona_name: str) -> None:
    persona = PERSONAS[persona_name]
    asyncio.run(_speak_async(text, persona["voice"], persona["rate"], persona["pitch"]))
```

- [ ] **Step 4: `audio/__init__.py` oluştur (boş dosya)**

- [ ] **Step 5: Testi tekrar çalıştır**

Run: `pytest tests/test_tts.py -v`
Expected: PASS (2 passed)

- [ ] **Step 6: Commit et**

```bash
git add audio/__init__.py audio/tts.py tests/test_tts.py
git commit -m "Add Turkish text-to-speech with persona voice params"
```

---

## Task 9: Sesten metne (STT)

**Files:**
- Create: `audio/stt.py`
- Test: `tests/test_stt.py`

**Interfaces:**
- Consumes: `config.STT_MODEL_SIZE`
- Produces: `audio.stt.get_model() -> WhisperModel`, `audio.stt.transcribe(audio_path: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
from types import SimpleNamespace

from audio import stt


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    def __init__(self, segments):
        self._segments = segments
        self.calls = []

    def transcribe(self, audio_path, language):
        self.calls.append((audio_path, language))
        return self._segments, SimpleNamespace(language=language)


def test_transcribe_joins_segment_text(monkeypatch):
    fake_model = FakeModel([FakeSegment("  Chrome'u  "), FakeSegment(" aç ")])
    monkeypatch.setattr(stt, "get_model", lambda: fake_model)

    result = stt.transcribe("kayit.wav")

    assert result == "Chrome'u aç"
    assert fake_model.calls == [("kayit.wav", "tr")]


def test_get_model_is_cached(monkeypatch):
    created = []

    class FakeWhisperModel:
        def __init__(self, size, device, compute_type):
            created.append((size, device, compute_type))

    monkeypatch.setattr(stt, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(stt, "_model", None)

    first = stt.get_model()
    second = stt.get_model()

    assert first is second
    assert len(created) == 1
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_stt.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'audio.stt'`

- [ ] **Step 3: `audio/stt.py` dosyasını yaz**

```python
from faster_whisper import WhisperModel

import config

_model = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(config.STT_MODEL_SIZE, device="cpu", compute_type="int8")
    return _model


def transcribe(audio_path: str) -> str:
    model = get_model()
    segments, _info = model.transcribe(audio_path, language="tr")
    return " ".join(segment.text.strip() for segment in segments).strip()
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_stt.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit et**

```bash
git add audio/stt.py tests/test_stt.py
git commit -m "Add Turkish speech-to-text with faster-whisper"
```

---

## Task 10: Mikrofon kayıt (push-to-talk)

**Files:**
- Create: `audio/recorder.py`
- Test: `tests/test_recorder.py`

**Interfaces:**
- Produces: `audio.recorder.Recorder(sample_rate: int = 16000)` with `.start() -> None`, `.stop() -> str` (geçici `.wav` dosya yolu döner)

- [ ] **Step 1: Testi yaz**

```python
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
        assert wf.getframerate() == 16000
        assert wf.getnframes() == 1600
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_recorder.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'audio.recorder'`

- [ ] **Step 3: `audio/recorder.py` dosyasını yaz**

```python
import tempfile
import wave

import sounddevice as sd

SAMPLE_RATE = 16000


class Recorder:
    def __init__(self, sample_rate: int = SAMPLE_RATE):
        self.sample_rate = sample_rate
        self._frames: list = []
        self._stream = None

    def _callback(self, indata, frames, time_info, status):
        self._frames.append(indata.copy())

    def start(self) -> None:
        self._frames = []
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> str:
        self._stream.stop()
        self._stream.close()

        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            for frame in self._frames:
                wf.writeframes(frame.tobytes())
        return tmp.name
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_recorder.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit et**

```bash
git add audio/recorder.py tests/test_recorder.py
git commit -m "Add push-to-talk microphone recorder"
```

---

## Task 11: Orkestrasyon çekirdeği (Jarvis/Ultron geçişli döngü)

**Files:**
- Create: `jarvis_core.py`
- Test: `tests/test_jarvis_core.py`

**Interfaces:**
- Consumes: `persona.detect_persona_switch`, `persona.confirmation_line`, `brain.Brain`
- Produces: `jarvis_core.Jarvis(brain=None, speak_fn=None, default_persona: str = "jarvis")` with `.handle_input(text: str) -> str`, `.persona: str`

- [ ] **Step 1: Testi yaz**

```python
from jarvis_core import Jarvis


class FakeBrain:
    def __init__(self):
        self.persona_name = "jarvis"
        self.asked = []
        self.persona_changes = []

    def ask(self, text):
        self.asked.append(text)
        return f"cevap: {text}"

    def set_persona(self, name):
        self.persona_name = name
        self.persona_changes.append(name)


def test_handle_input_routes_to_brain_by_default():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("chrome'u aç")

    assert reply == "cevap: chrome'u aç"
    assert brain.asked == ["chrome'u aç"]
    assert spoken == [("cevap: chrome'u aç", "jarvis")]


def test_handle_input_switches_persona_without_calling_brain_ask():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("ultron'a geç")

    assert j.persona == "ultron"
    assert brain.persona_changes == ["ultron"]
    assert brain.asked == []
    assert reply == "Ultron devrede. Komutunu söyle."
    assert spoken == [("Ultron devrede. Komutunu söyle.", "ultron")]


def test_handle_input_without_speak_fn_does_not_error():
    brain = FakeBrain()
    j = Jarvis(brain=brain, speak_fn=None)

    reply = j.handle_input("merhaba")

    assert reply == "cevap: merhaba"
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_jarvis_core.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'jarvis_core'`

- [ ] **Step 3: `jarvis_core.py` dosyasını yaz**

```python
from brain import Brain
from persona import confirmation_line, detect_persona_switch


class Jarvis:
    def __init__(self, brain=None, speak_fn=None, default_persona: str = "jarvis"):
        self.persona = default_persona
        self.brain = brain or Brain(persona_name=default_persona)
        self.speak_fn = speak_fn

    def handle_input(self, text: str) -> str:
        switch_target = detect_persona_switch(text)
        if switch_target and switch_target != self.persona:
            self.persona = switch_target
            self.brain.set_persona(switch_target)
            reply = confirmation_line(switch_target)
        else:
            reply = self.brain.ask(text)

        if self.speak_fn:
            self.speak_fn(reply, self.persona)
        return reply
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_jarvis_core.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit et**

```bash
git add jarvis_core.py tests/test_jarvis_core.py
git commit -m "Add orchestration core with persona switching"
```

---

## Task 12: HUD web arayüzü (HTML/CSS/JS)

**Files:**
- Create: `web/index.html`
- Create: `web/style.css`
- Create: `web/app.js`
- Test: `tests/test_web_assets.py`

**Interfaces:**
- Consumes: Task 13'te tanımlanacak `window.pywebview.api.send_text`, `.start_recording`, `.stop_recording`, `.get_persona` (JS tarafında çağrılır)
- Produces: Gerekli DOM kancaları — `id="idLabel"`, `id="chatLog"`, `id="textInput"`, `id="micBtn"`, `id="sendBtn"`, `id="personaJarvisBtn"`, `id="personaUltronBtn"`, `id="clock"`

- [ ] **Step 1: Testi yaz**

```python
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
    ]:
        assert call in js, f"{call} app.js içinde bulunamadı"
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_web_assets.py -v`
Expected: FAIL with `FileNotFoundError`

- [ ] **Step 3: `web/index.html` dosyasını yaz** (Task önizlemesindeki HUD mockup'ının gerçek DOM kancalarıyla uyarlanmış hâli)

```html
<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8" />
<title>Jarvis</title>
<link rel="stylesheet" href="style.css" />
</head>
<body>
  <div class="hud-window">
    <div class="chrome">
      <span class="id"><span class="status-dot"></span><span id="idLabel">JARVIS</span></span>
      <span class="clock" id="clock">00:00:00</span>
    </div>

    <div class="persona-row">
      <span class="label">KİMLİK</span>
      <div class="mode-toggle" role="group" aria-label="Persona seçimi">
        <button type="button" id="personaJarvisBtn" class="active">JARVIS</button>
        <button type="button" id="personaUltronBtn">ULTRON</button>
      </div>
    </div>

    <div class="core-area">
      <canvas id="orb" width="256" height="256" aria-hidden="true"></canvas>
      <span class="core-label" id="coreLabel">Hazır, komutunu bekliyorum.</span>
    </div>

    <div class="transcript" id="chatLog"></div>

    <div class="input-bar">
      <input type="text" id="textInput" placeholder="Bir komut yaz veya mikrofona bas…" aria-label="Komut" />
      <button class="mic-btn" type="button" id="micBtn" aria-label="Mikrofon">●</button>
      <button class="send-btn" type="button" id="sendBtn" aria-label="Gönder">➤</button>
    </div>
  </div>

  <script src="app.js"></script>
</body>
</html>
```

- [ ] **Step 4: `web/style.css` dosyasını yaz** (önceki mockup'ın `jarvis-ui-mockup.html` içindeki `<style>` bloğunun birebir kopyası — `.mode-toggle`, `.transcript`, `.bubble`, `.input-bar`, `body.ultron` tema override'ları dahil)

`docs/superpowers/specs/2027-01-01-jarvis-assistant-design.md` onayından geçen mockup'ın CSS bloğunu buraya taşıyın (renk tokenları, `.hud-window`, `.chrome`, `.core-area`, `.persona-row`, `.transcript`, `.bubble`, `.input-bar`, `.mic-btn`, `body.ultron` override'ları). `send-btn` için ek bir kural ekleyin:

```css
.send-btn{
  width: 36px; height: 36px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: rgba(255,255,255,0.04);
  color: var(--text);
  cursor: pointer;
  flex-shrink: 0;
}

.send-btn:focus-visible{
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
```

- [ ] **Step 5: `web/app.js` dosyasını yaz**

```javascript
const idLabel = document.getElementById('idLabel');
const clockEl = document.getElementById('clock');
const chatLog = document.getElementById('chatLog');
const textInput = document.getElementById('textInput');
const micBtn = document.getElementById('micBtn');
const sendBtn = document.getElementById('sendBtn');
const personaJarvisBtn = document.getElementById('personaJarvisBtn');
const personaUltronBtn = document.getElementById('personaUltronBtn');
const coreLabel = document.getElementById('coreLabel');

function tickClock(){
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  clockEl.textContent = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}
setInterval(tickClock, 1000);
tickClock();

function addBubble(text, sender){
  const bubble = document.createElement('div');
  bubble.className = `bubble ${sender}`;
  bubble.textContent = text;
  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function applyPersona(persona){
  idLabel.textContent = persona.toUpperCase();
  personaJarvisBtn.classList.toggle('active', persona === 'jarvis');
  personaUltronBtn.classList.toggle('active', persona === 'ultron');
  document.body.classList.toggle('ultron', persona === 'ultron');
}

async function sendText(){
  const text = textInput.value.trim();
  if(!text) return;
  addBubble(text, 'user');
  textInput.value = '';
  coreLabel.textContent = 'Düşünüyor…';
  const result = await window.pywebview.api.send_text(text);
  addBubble(result.reply, 'jarvis');
  applyPersona(result.persona);
  coreLabel.textContent = 'Hazır, komutunu bekliyorum.';
}

sendBtn.addEventListener('click', sendText);
textInput.addEventListener('keydown', (event) => {
  if(event.key === 'Enter') sendText();
});

let recording = false;
micBtn.addEventListener('click', async () => {
  if(!recording){
    recording = true;
    micBtn.classList.add('active');
    coreLabel.textContent = 'Dinliyorum…';
    await window.pywebview.api.start_recording();
  } else {
    recording = false;
    micBtn.classList.remove('active');
    coreLabel.textContent = 'Düşünüyor…';
    const result = await window.pywebview.api.stop_recording();
    if(result.transcript) addBubble(result.transcript, 'user');
    addBubble(result.reply, 'jarvis');
    applyPersona(result.persona);
    coreLabel.textContent = 'Hazır, komutunu bekliyorum.';
  }
});

personaJarvisBtn.addEventListener('click', async () => {
  const result = await window.pywebview.api.send_text("jarvis'e geç");
  applyPersona(result.persona);
});
personaUltronBtn.addEventListener('click', async () => {
  const result = await window.pywebview.api.send_text("ultron'a geç");
  applyPersona(result.persona);
});
```

- [ ] **Step 6: Testi tekrar çalıştır**

Run: `pytest tests/test_web_assets.py -v`
Expected: PASS (2 passed)

- [ ] **Step 7: Commit et**

```bash
git add web/ tests/test_web_assets.py
git commit -m "Add HUD web UI wired to pywebview bridge contract"
```

---

## Task 13: Python/JS köprüsü (pywebview Api)

**Files:**
- Create: `ui_bridge.py`
- Test: `tests/test_ui_bridge.py`

**Interfaces:**
- Consumes: `jarvis_core.Jarvis.handle_input`, `jarvis_core.Jarvis.persona`, `audio.recorder.Recorder`, `audio.stt.transcribe`
- Produces: `ui_bridge.Api(jarvis, recorder=None, transcribe_fn=None)` with `.send_text(text: str) -> dict`, `.start_recording() -> None`, `.stop_recording() -> dict`, `.get_persona() -> str`

- [ ] **Step 1: Testi yaz**

```python
from ui_bridge import Api


class FakeJarvis:
    def __init__(self):
        self.persona = "jarvis"
        self.received = []

    def handle_input(self, text):
        self.received.append(text)
        return f"cevap: {text}"


class FakeRecorder:
    def __init__(self):
        self.started = False
        self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True
        return "C:\\temp\\kayit.wav"


def test_send_text_returns_persona_and_reply():
    jarvis = FakeJarvis()
    api = Api(jarvis)

    result = api.send_text("chrome'u aç")

    assert result == {"persona": "jarvis", "reply": "cevap: chrome'u aç"}
    assert jarvis.received == ["chrome'u aç"]


def test_start_recording_calls_recorder_start():
    jarvis = FakeJarvis()
    recorder = FakeRecorder()
    api = Api(jarvis, recorder=recorder)

    api.start_recording()

    assert recorder.started is True


def test_stop_recording_transcribes_and_routes_to_jarvis():
    jarvis = FakeJarvis()
    recorder = FakeRecorder()
    transcribe_calls = []

    def fake_transcribe(path):
        transcribe_calls.append(path)
        return "chrome'u aç"

    api = Api(jarvis, recorder=recorder, transcribe_fn=fake_transcribe)

    result = api.stop_recording()

    assert recorder.stopped is True
    assert transcribe_calls == ["C:\\temp\\kayit.wav"]
    assert result == {"persona": "jarvis", "reply": "cevap: chrome'u aç", "transcript": "chrome'u aç"}


def test_get_persona_returns_current_persona():
    jarvis = FakeJarvis()
    api = Api(jarvis)

    assert api.get_persona() == "jarvis"
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_ui_bridge.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ui_bridge'`

- [ ] **Step 3: `ui_bridge.py` dosyasını yaz**

```python
from audio.recorder import Recorder
from audio.stt import transcribe as default_transcribe


class Api:
    def __init__(self, jarvis, recorder=None, transcribe_fn=None):
        self.jarvis = jarvis
        self.recorder = recorder or Recorder()
        self.transcribe_fn = transcribe_fn or default_transcribe

    def send_text(self, text: str) -> dict:
        reply = self.jarvis.handle_input(text)
        return {"persona": self.jarvis.persona, "reply": reply}

    def start_recording(self) -> None:
        self.recorder.start()

    def stop_recording(self) -> dict:
        audio_path = self.recorder.stop()
        transcript = self.transcribe_fn(audio_path)
        reply = self.jarvis.handle_input(transcript)
        return {"persona": self.jarvis.persona, "reply": reply, "transcript": transcript}

    def get_persona(self) -> str:
        return self.jarvis.persona
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_ui_bridge.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit et**

```bash
git add ui_bridge.py tests/test_ui_bridge.py
git commit -m "Add pywebview JS/Python bridge API"
```

---

## Task 14: Sistem tepsisi ve global kısayol

**Files:**
- Create: `tray.py`
- Test: `tests/test_tray.py`

**Interfaces:**
- Produces: `tray.build_tray_icon(on_toggle_window, on_quit) -> pystray.Icon`, `tray.register_hotkey(hotkey: str, callback) -> None`

- [ ] **Step 1: Testi yaz**

```python
from tray import build_tray_icon, register_hotkey


def test_build_tray_icon_has_toggle_and_quit_menu_items():
    calls = {"toggle": 0, "quit": 0}

    icon = build_tray_icon(
        on_toggle_window=lambda: calls.__setitem__("toggle", calls["toggle"] + 1),
        on_quit=lambda: calls.__setitem__("quit", calls["quit"] + 1),
    )

    item_texts = [item.text for item in icon.menu.items]
    assert "Göster/Gizle" in item_texts
    assert "Çıkış" in item_texts

    toggle_item = next(item for item in icon.menu.items if item.text == "Göster/Gizle")
    quit_item = next(item for item in icon.menu.items if item.text == "Çıkış")
    toggle_item.action(icon, toggle_item)
    quit_item.action(icon, quit_item)

    assert calls == {"toggle": 1, "quit": 1}


def test_register_hotkey_calls_keyboard_add_hotkey(monkeypatch):
    calls = []
    monkeypatch.setattr("tray.keyboard.add_hotkey", lambda combo, callback: calls.append((combo, callback)))

    def handler():
        pass

    register_hotkey("ctrl+alt+j", handler)

    assert calls == [("ctrl+alt+j", handler)]
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_tray.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tray'`

- [ ] **Step 3: `tray.py` dosyasını yaz**

```python
import keyboard
import pystray
from PIL import Image, ImageDraw


def _build_icon_image():
    image = Image.new("RGBA", (64, 64), (6, 10, 16, 255))
    draw = ImageDraw.Draw(image)
    draw.ellipse((14, 14, 50, 50), fill=(85, 214, 242, 255))
    return image


def build_tray_icon(on_toggle_window, on_quit) -> pystray.Icon:
    menu = pystray.Menu(
        pystray.MenuItem("Göster/Gizle", lambda icon, item: on_toggle_window()),
        pystray.MenuItem("Çıkış", lambda icon, item: on_quit()),
    )
    return pystray.Icon("jarvis", _build_icon_image(), "Jarvis", menu)


def register_hotkey(hotkey: str, callback) -> None:
    keyboard.add_hotkey(hotkey, callback)
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_tray.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: `requirements.txt` dosyasına `Pillow>=10.4.0` satırını ekle** (tepsi simgesi çizimi için)

- [ ] **Step 6: Commit et**

```bash
git add tray.py tests/test_tray.py requirements.txt
git commit -m "Add system tray icon and global hotkey registration"
```

---

## Task 15: Uygulama giriş noktası (composition root)

**Files:**
- Create: `app.py`

**Interfaces:**
- Consumes: `jarvis_core.Jarvis`, `ui_bridge.Api`, `audio.tts.speak`, `tray.build_tray_icon`, `tray.register_hotkey`, `config.HOTKEY`, `config.DEFAULT_PERSONA`

- [ ] **Step 1: `app.py` dosyasını yaz**

```python
import os
import threading

import webview

import config
from audio.tts import speak
from jarvis_core import Jarvis
from tray import build_tray_icon, register_hotkey
from ui_bridge import Api

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


def main():
    jarvis = Jarvis(speak_fn=speak, default_persona=config.DEFAULT_PERSONA)
    api = Api(jarvis)

    window = webview.create_window(
        "Jarvis",
        os.path.join(WEB_DIR, "index.html"),
        js_api=api,
        width=460,
        height=760,
        frameless=False,
        easy_drag=True,
    )

    def toggle_window():
        if window.hidden:
            window.show()
        else:
            window.hide()

    def quit_app():
        window.destroy()

    icon = build_tray_icon(on_toggle_window=toggle_window, on_quit=quit_app)
    register_hotkey(config.HOTKEY, toggle_window)

    threading.Thread(target=icon.run, daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Elle doğrula (GUI gerektirdiği için otomatik test yok)**

Run: `python app.py`
Expected: Jarvis HUD penceresi açılır, sistem tepsisinde simge görünür, `Ctrl+Alt+J` pencereyi gizleyip gösterir. Pencere içinde bir metin komutu yazıp Enter'a basınca (gerçek `ANTHROPIC_API_KEY` `.env`'de tanımlıysa) Claude'dan bir cevap gelir.

- [ ] **Step 3: Commit et**

```bash
git add app.py
git commit -m "Add application entrypoint wiring UI, tray, hotkey and brain"
```

---

## Task 16: Windows başlangıcına ekleme betiği

**Files:**
- Create: `scripts/add_to_startup.py`
- Test: `tests/test_add_to_startup.py`

**Interfaces:**
- Produces: `scripts.add_to_startup.shortcut_path(startup_dir: str) -> str`, `scripts.add_to_startup.create_startup_entry(project_dir: str, startup_dir: str) -> str`

- [ ] **Step 1: Testi yaz**

```python
from scripts.add_to_startup import create_startup_entry, shortcut_path


def test_shortcut_path_uses_given_startup_dir(tmp_path):
    path = shortcut_path(str(tmp_path))
    assert path == str(tmp_path / "Jarvis.bat")


def test_create_startup_entry_writes_batch_file(tmp_path):
    startup_dir = tmp_path / "Startup"
    project_dir = "C:\\Users\\berke\\Jarvis"

    created_path = create_startup_entry(project_dir, str(startup_dir))

    content = open(created_path, encoding="utf-8").read()
    assert "pythonw.exe" in content
    assert "app.py" in content
    assert project_dir in content
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu doğrula**

Run: `pytest tests/test_add_to_startup.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts'`

- [ ] **Step 3: `scripts/__init__.py` oluştur (boş dosya) ve `scripts/add_to_startup.py` dosyasını yaz**

```python
import os

STARTUP_DIR = os.path.join(
    os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
)


def shortcut_path(startup_dir: str = STARTUP_DIR) -> str:
    return os.path.join(startup_dir, "Jarvis.bat")


def create_startup_entry(project_dir: str, startup_dir: str = STARTUP_DIR) -> str:
    os.makedirs(startup_dir, exist_ok=True)
    path = shortcut_path(startup_dir)
    pythonw = os.path.join(project_dir, ".venv", "Scripts", "pythonw.exe")
    app_entry = os.path.join(project_dir, "app.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'@echo off\nstart "" "{pythonw}" "{app_entry}"\n')
    return path


if __name__ == "__main__":
    this_project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    created = create_startup_entry(this_project_dir)
    print(f"Başlangıç girdisi oluşturuldu: {created}")
```

- [ ] **Step 4: Testi tekrar çalıştır**

Run: `pytest tests/test_add_to_startup.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit et**

```bash
git add scripts/__init__.py scripts/add_to_startup.py tests/test_add_to_startup.py
git commit -m "Add opt-in Windows startup entry script"
```

---

## Task 17: README ve uçtan uca canlı doğrulama

**Files:**
- Create: `README.md`

- [ ] **Step 1: `README.md` dosyasını yaz**

```markdown
# Jarvis

Türkçe sesli/yazılı komutlarla PC'ni yöneten, Jarvis/Ultron persona
geçişli masaüstü asistanı.

## Kurulum

1. `python -m venv .venv`
2. `.venv\Scripts\pip install -r requirements.txt`
3. `.env.example` dosyasını `.env` olarak kopyala, `ANTHROPIC_API_KEY`
   değerini [console.anthropic.com](https://console.anthropic.com)'dan
   aldığın anahtarla doldur.
4. `python app.py` ile başlat.

## Kullanım

- `Ctrl+Alt+J`: pencereyi göster/gizle
- Metin kutusuna yaz + Enter, ya da mikrofon düğmesine bas/tekrar bas
  (push-to-talk)
- "Ultron'a geç" / "Jarvis'e dön" diyerek persona değiştir

## Windows başlangıcına ekleme (opsiyonel)

`python scripts\add_to_startup.py`
```

- [ ] **Step 2: Tüm otomatik testleri baştan çalıştır**

Run: `pytest -v`
Expected: Tüm testler PASS (Task 1-16'daki testlerin tamamı)

- [ ] **Step 3: Uçtan uca canlı doğrulama (kullanıcıyla birlikte, gerçek PC üzerinde)**

`python app.py` ile uygulamayı başlat ve sırasıyla doğrula:

1. **Uygulama açma:** "Chrome'u aç" → Chrome açılır.
2. **Dosya arama + taşıma:** "İndirilenler'de pdf ara" ardından bulunan
   bir dosyayı "Belgeler'e taşı" → dosya `Belgeler` klasörüne taşınır.
3. **Silme:** Test amaçlı bir dosya oluşturup "bu dosyayı sil" → dosyanın
   Geri Dönüşüm Kutusu'na düştüğünü kontrol et (kalıcı silinmediğini
   doğrula).
4. **Ses seviyesi:** "Sesi %20'ye düşür" → Windows ses seviyesi göstergesi
   %20'ye iner.
5. **Web araması / soru-cevap:** "Bugün hava nasıl" veya genel bir bilgi
   sorusu sor → Claude'un web_search aracını kullanıp kullanmadığını,
   cevabın tutarlı olup olmadığını kontrol et. Hata alırsan Task 7'deki
   nottaki gibi `WEB_SEARCH_TOOL` tipini güncelle.
6. **Persona geçişi:** "Ultron'a geç" de → HUD kızıla döner, ses/ton
   değişir; "Jarvis'e dön" ile geri al.
7. **Sesli + yazılı:** Aynı oturumda hem mikrofonla hem yazarak birer
   komut ver, ikisinin de çalıştığını doğrula.

- [ ] **Step 4: Commit et**

```bash
git add README.md
git commit -m "Add README with setup and end-to-end verification steps"
```
