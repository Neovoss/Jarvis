import os

from win32com.client import Dispatch

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def special_folder(name: str) -> str:
    """Windows klasörünün gerçek yolu (OneDrive'a taşınmış olsa bile)."""
    return Dispatch("WScript.Shell").SpecialFolders(name)


def create_shortcut(folder: str, project_dir: str = PROJECT_DIR) -> str:
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "Jarvis.lnk")
    shortcut = Dispatch("WScript.Shell").CreateShortcut(path)
    shortcut.TargetPath = os.path.join(project_dir, ".venv", "Scripts", "pythonw.exe")
    shortcut.Arguments = f'"{os.path.join(project_dir, "app.py")}"'
    shortcut.WorkingDirectory = project_dir
    shortcut.IconLocation = os.path.join(project_dir, "assets", "jarvis.ico")
    shortcut.Description = "Jarvis masaüstü asistanı"
    shortcut.Save()
    return path
