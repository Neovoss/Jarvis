import subprocess

import psutil
import screen_brightness_control as sbc
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume


def _get_volume_interface():
    devices = AudioUtilities.GetSpeakers()
    if hasattr(devices, "EndpointVolume"):  # yeni pycaw sürümleri
        return devices.EndpointVolume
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
