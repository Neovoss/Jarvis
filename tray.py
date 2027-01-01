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
