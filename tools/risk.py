"""Sesli modda onay gerektiren işlemler ve kullanıcıya okunacak açıklamaları."""
import os
import re

from tools import screen

# Yalnızca bir program adı ("chrome", "start spotify:"). Parametreli ya da
# birleşik komutlar kabukta her şeyi yapabileceği için onay ister.
_PLAIN_APP = re.compile(r"(start\s+)?[\w.+\-]+:?", re.IGNORECASE)

_RISKY_CLICK = re.compile(
    r"\b(sil|gönder|paylaş|yayınla|satın|öde|sipariş|onayla|kaldır|kabul|"
    r"delete|remove|send|submit|post|publish|buy|pay|purchase|order|confirm|accept|uninstall)",
    re.IGNORECASE,
)

_RISKY_KEYS = {
    "delete", "del", "shift+delete", "alt+f4", "ctrl+enter", "win+r", "windows+r", "win+x", "windows+x",
}


def _describe_path(path: str) -> str:
    folder, name = os.path.split(path.rstrip("\\/"))
    folder = os.path.basename(folder)
    return f"{folder} klasöründeki {name}" if folder else name or path


def describe_risk(name: str, args: dict) -> str | None:
    """İşlem riskliyse açıklamasını, değilse None döner."""
    if name == "delete_file":
        return f"{_describe_path(str(args.get('path', '')))} silinecek"
    if name == "move_file":
        return f"{_describe_path(str(args.get('source', '')))} taşınacak"
    if name == "kill_process":
        return f"{args.get('name', '')} kapatılacak"
    if name == "shutdown_system":
        return "Bilgisayar kapatılacak"
    if name == "restart_system":
        return "Bilgisayar yeniden başlatılacak"
    if name == "set_wifi" and not args.get("enabled"):
        return "Wi-Fi kapatılacak"
    if name == "open_app" and not _PLAIN_APP.fullmatch(str(args.get("app_name", "")).strip()):
        return f"Şu komut çalıştırılacak: {args.get('app_name', '')}"
    if name == "click_screen":
        target = str(args.get("target", ""))
        if args.get("consequential", True) or _RISKY_CLICK.search(target):
            return f"Ekranda şuna tıklanacak: {target}"
    if name == "start_watch" and args.get("source") == "camera":
        return "Kamera açılıp sürekli izlenecek"
    if name == "press_keys":
        keys = str(args.get("keys", "")).lower().replace(" ", "")
        runs_command = "enter" in keys and screen.target_is_terminal()
        if args.get("consequential", True) or keys in _RISKY_KEYS or runs_command:
            return f"{args.get('keys', '')} tuşuna basılacak"
    return None
