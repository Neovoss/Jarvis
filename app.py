import os
import sys
import threading

from paths import APP_DIR, DATA_DIR

WEB_DIR = os.path.join(APP_DIR, "web")
ICON_PATH = os.path.join(APP_DIR, "assets", "jarvis.ico")

# pythonw.exe konsolsuz çalışır: stdout/stderr None olur ve ekrana yazmaya
# çalışan kütüphaneler (ör. model indirme çubuğu) hata verir.
if sys.stderr is None:
    sys.stdout = sys.stderr = open(
        os.path.join(DATA_DIR, "jarvis.log"), "w", encoding="utf-8", buffering=1
    )

import webview

import config
import single_instance
from audio import stt
from audio.tts import speak
from jarvis_core import Jarvis
from tools import health
from tools.watch import watcher
from tray import build_tray_icon, register_hotkey
from ui_bridge import Api


def main():
    show_event = single_instance.acquire()
    if show_event is None:
        return

    jarvis = Jarvis(speak_fn=speak, default_persona=config.DEFAULT_PERSONA)
    api = Api(jarvis)
    watcher.client = jarvis.brain.client
    watcher.on_alert = jarvis.alert

    window = webview.create_window(
        "Jarvis",
        os.path.join(WEB_DIR, "index.html"),
        js_api=api,
        width=460,
        height=760,
        min_size=(380, 600),
        background_color="#060a10",
        frameless=False,
        easy_drag=True,
    )

    state = {"hidden": False, "minimized": False}
    window.events.minimized += lambda: state.update(minimized=True)
    window.events.restored += lambda: state.update(minimized=False)

    def set_animating(visible):
        window.evaluate_js(f"window.setHudVisible({str(visible).lower()})")

    def show_window():
        window.show()
        if state["minimized"]:
            window.restore()
        window.on_top = True
        window.on_top = False
        state.update(hidden=False, minimized=False)
        set_animating(True)

    def toggle_window():
        if state["hidden"]:
            show_window()
        else:
            set_animating(False)
            window.hide()
            state["hidden"] = True

    def quit_app():
        window.destroy()

    icon = build_tray_icon(on_toggle_window=toggle_window, on_quit=quit_app)
    register_hotkey(config.HOTKEY, toggle_window)
    register_hotkey(config.STOP_HOTKEY, api.stop_speaking)
    single_instance.on_show_request(show_event, show_window)

    threading.Thread(target=icon.run, daemon=True).start()
    threading.Thread(target=stt.get_model, daemon=True).start()  # ilk cümle beklemesin
    on_health = jarvis.alert if config.HEALTH_ALERTS else lambda text: None
    threading.Thread(target=health.monitor, args=(on_health,), daemon=True).start()
    webview.start(icon=ICON_PATH)
    watcher.stop()  # kamera açık kalmasın


if __name__ == "__main__":
    if sys.argv[1:2] == ["--self-test"]:
        import selftest
        sys.exit(selftest.run(sys.argv[2]))
    main()
