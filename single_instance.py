"""Aynı anda tek Jarvis: ikinci kopya, açık olana "pencereni göster" der."""
import ctypes
import threading

import win32api
import win32event
import winerror

EVENT_NAME = "Local\\JarvisShowWindow"
ASFW_ANY = -1


def acquire(name: str = EVENT_NAME):
    """İlk kopyaysa olay tanıtıcısını döner; değilse açık olanı uyarıp None döner."""
    event = win32event.CreateEvent(None, False, False, name)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        ctypes.windll.user32.AllowSetForegroundWindow(ASFW_ANY)
        win32event.SetEvent(event)
        return None
    return event


def on_show_request(event, callback) -> None:
    def wait_loop():
        while True:
            win32event.WaitForSingleObject(event, win32event.INFINITE)
            callback()

    threading.Thread(target=wait_loop, daemon=True).start()
