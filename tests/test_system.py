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
