# PyInstaller tarifi; installer/build.ps1 çalıştırır.
import os

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = os.path.dirname(SPECPATH)
ICON = os.path.join(ROOT, "assets", "jarvis.ico")

a = Analysis(
    [os.path.join(ROOT, "app.py")],
    pathex=[ROOT],
    binaries=collect_dynamic_libs("ctranslate2"),
    datas=[
        (os.path.join(ROOT, "web"), "web"),
        (os.path.join(ROOT, "assets"), "assets"),
        (os.path.join(ROOT, "models"), "models"),
        *collect_data_files("faster_whisper"),
    ],
    hiddenimports=["pystray._win32", "pynvml"],
    excludes=["tkinter", "pytest", "matplotlib"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="Jarvis", icon=ICON, console=False, upx=False)
COLLECT(exe, a.binaries, a.datas, name="Jarvis", upx=False)
