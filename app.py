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

    state = {"hidden": False}

    def toggle_window():
        if state["hidden"]:
            window.show()
        else:
            window.hide()
        state["hidden"] = not state["hidden"]

    def quit_app():
        window.destroy()

    icon = build_tray_icon(on_toggle_window=toggle_window, on_quit=quit_app)
    register_hotkey(config.HOTKEY, toggle_window)

    threading.Thread(target=icon.run, daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
