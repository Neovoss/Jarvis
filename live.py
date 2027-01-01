"""Jarvis'in o an ne yaptığını arayüze taşır. Yalnızca bellekte tutulur."""
import threading
import time
from collections import deque

_STEPS = {
    "open_path": "Açıyor: {path}",
    "open_app": "Uygulama açıyor: {app_name}",
    "search_files": "Dosya arıyor: {query}",
    "move_file": "Taşıyor: {source}",
    "rename_file": "Yeniden adlandırıyor: {path}",
    "delete_file": "Siliyor: {path}",
    "set_volume": "Sesi %{percent} yapıyor",
    "set_brightness": "Parlaklığı %{percent} yapıyor",
    "shutdown_system": "Bilgisayarı kapatıyor",
    "restart_system": "Bilgisayarı yeniden başlatıyor",
    "set_wifi": "Wi-Fi ayarını değiştiriyor",
    "list_processes": "Çalışan işlemlere bakıyor",
    "kill_process": "Kapatıyor: {name}",
    "look_at_screen": "Ekrana bakıyor",
    "look_at_camera": "Kameraya bakıyor",
    "click_screen": "Tıklıyor: {target}",
    "type_text": "Yazıyor: {text}",
    "press_keys": "Tuşa basıyor: {keys}",
    "scroll_screen": "Sayfayı kaydırıyor",
    "start_watch": "İzlemeyi başlatıyor: {what}",
    "stop_watch": "İzlemeyi durduruyor",
    "system_status": "Bilgisayarın durumuna bakıyor",
}


def describe_step(name: str, args: dict) -> str:
    try:
        text = _STEPS[name].format(**args)
    except (KeyError, IndexError):
        text = name
    return text if len(text) <= 160 else text[:159] + "…"


class LiveFeed:
    def __init__(self):
        self._lock = threading.Lock()
        self._events = deque(maxlen=60)
        self._count = 0
        self._image = None
        self._image_count = 0

    def add(self, text: str, kind: str = "step") -> None:
        """kind: "step", "problem" ya da sohbette de gösterilen "alert"."""
        with self._lock:
            self._count += 1
            self._events.append({
                "id": self._count, "kind": kind, "text": text, "time": time.strftime("%H:%M:%S"),
            })

    def show(self, blocks: list, label: str) -> None:
        """API'ye giden görüntüyü arayüzde de gösterir."""
        for block in blocks:
            if block.get("type") == "image" and "source" in block:
                with self._lock:
                    self._image_count += 1
                    source = block["source"]
                    self._image = {
                        "id": self._image_count, "label": label, "time": time.strftime("%H:%M:%S"),
                        "src": f"data:{source['media_type']};base64,{source['data']}",
                        "mark": None,
                    }

    def mark(self, x: float, y: float) -> None:
        """Son görüntüde tıklanan noktayı (0-1 arası) işaretler."""
        with self._lock:
            if self._image:
                self._image_count += 1
                self._image = {**self._image, "id": self._image_count, "mark": [x, y]}

    def since(self, event_id: int, image_id: int) -> dict:
        with self._lock:
            image = self._image
            return {
                "events": [e for e in self._events if e["id"] > event_id],
                "image": image if image and image["id"] > image_id else None,
            }


feed = LiveFeed()
