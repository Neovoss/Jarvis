import os

from win32com.client import Dispatch

from scripts.shortcuts import create_shortcut


def test_create_shortcut_targets_consoleless_python(tmp_path):
    project_dir = "C:\\Users\\berke\\Jarvis"

    path = create_shortcut(str(tmp_path / "Masaüstü"), project_dir)

    assert path.endswith("Jarvis.lnk") and os.path.exists(path)
    shortcut = Dispatch("WScript.Shell").CreateShortcut(path)
    assert shortcut.TargetPath.lower().endswith("\\.venv\\scripts\\pythonw.exe")
    assert shortcut.Arguments == f'"{project_dir}\\app.py"'
    assert shortcut.WorkingDirectory == project_dir
    assert "jarvis.ico" in shortcut.IconLocation
