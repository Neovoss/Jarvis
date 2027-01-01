import os
import subprocess


def open_path(path: str) -> str:
    os.startfile(path)
    return f"{path} açıldı."


def open_app(app_name: str) -> str:
    subprocess.Popen(app_name, shell=True)
    return f"{app_name} başlatıldı."
