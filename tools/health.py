"""İşlemci, bellek, ekran kartı ve disk durumu; uzun süren sorunlarda uyarı."""
import threading
import time

import psutil

POLL_SECONDS = 2
REPEAT_SECONDS = 30 * 60  # aynı uyarı bundan sık tekrarlanmaz
DISK_EVERY = 30  # diskler her turda değil, bu kadar turda bir okunur

# ad: (sınır, sınırın üstünde geçmesi gereken saniye, söylenecek uyarı)
LIMITS = {
    "gpu_temp": (85, 30, "Ekran kartı ısındı, {} dereceye çıktı."),
    "ram": (92, 30, "Bellek dolmak üzere, yüzde {} dolu."),
    "cpu": (97, 180, "İşlemci üç dakikadır yüzde {} yükte."),
}
DISK_FREE_PERCENT = 5

_gpu = None  # None: denenmedi, False: NVIDIA kartı yok


def _read_gpu() -> dict:
    global _gpu
    if _gpu is False:
        return {}
    try:
        import pynvml
        if _gpu is None:
            pynvml.nvmlInit()
            _gpu = pynvml.nvmlDeviceGetHandleByIndex(0)
        memory = pynvml.nvmlDeviceGetMemoryInfo(_gpu)
        return {
            "gpu": pynvml.nvmlDeviceGetUtilizationRates(_gpu).gpu,
            "gpu_temp": pynvml.nvmlDeviceGetTemperature(_gpu, pynvml.NVML_TEMPERATURE_GPU),
            "gpu_memory": round(memory.used / memory.total * 100),
        }
    except Exception:  # noqa: BLE001 - sürücü yoksa diğer değerler yine gösterilir
        _gpu = False
        return {}


def _read_disks() -> list:
    disks = []
    for part in psutil.disk_partitions():
        if "fixed" not in part.opts:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        disks.append({"name": part.device[:2], "free_gb": usage.free >> 30,
                      "free_percent": round(usage.free / usage.total * 100, 1)})
    return disks


def read(with_disks: bool = True) -> dict:
    status = {"cpu": round(psutil.cpu_percent()), "ram": round(psutil.virtual_memory().percent)}
    status.update(_read_gpu())
    if with_disks:
        status["disks"] = _read_disks()
    return status


class Alarms:
    """Anlık sıçramalara değil, süren sorunlara uyarı üretir."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._above_since: dict = {}
        self._alerted_at: dict = {}

    def _due(self, key: str, now: float) -> bool:
        last = self._alerted_at.get(key)
        if last is not None and now - last < REPEAT_SECONDS:
            return False
        self._alerted_at[key] = now
        return True

    def check(self, status: dict) -> list:
        now, alerts = self._clock(), []
        for key, (limit, seconds, message) in LIMITS.items():
            value = status.get(key)
            if value is None or value < limit:
                self._above_since.pop(key, None)
            elif now - self._above_since.setdefault(key, now) >= seconds and self._due(key, now):
                alerts.append(message.format(value))
        for disk in status.get("disks", []):
            if disk["free_percent"] < DISK_FREE_PERCENT and self._due(disk["name"], now):
                alerts.append(f"{disk['name'][0]} diskinde yalnızca {disk['free_gb']} gigabayt yer kaldı.")
        return alerts


_status: dict = {}


def latest() -> dict:
    return _status


def monitor(on_alert, stop=None) -> None:
    """Sürekli ölçer; ayrı bir iş parçacığında çalıştırılır."""
    global _status
    stop = stop or threading.Event()
    alarms, turn = Alarms(), 0
    psutil.cpu_percent()  # ilk okuma her zaman 0 döner
    while not stop.wait(POLL_SECONDS):
        status = read(with_disks=turn % DISK_EVERY == 0)
        status.setdefault("disks", _status.get("disks", []))
        _status = status
        turn += 1
        for alert in alarms.check(status):
            threading.Thread(target=on_alert, args=(alert,), daemon=True).start()


def report() -> str:
    status = _status or read()
    lines = [f"İşlemci: %{status['cpu']}", f"Bellek: %{status['ram']} dolu"]
    if "gpu" in status:
        lines.append(f"Ekran kartı: %{status['gpu']} yük, {status['gpu_temp']} derece, "
                     f"belleği %{status['gpu_memory']} dolu")
    for disk in status.get("disks", []):
        lines.append(f"{disk['name']} diski: {disk['free_gb']} GB boş (%{disk['free_percent']})")
    lines.append("İşlemci sıcaklığı Windows'tan okunamıyor.")
    return "\n".join(lines)
