import os

STARTUP_DIR = os.path.join(
    os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
)


def shortcut_path(startup_dir: str = STARTUP_DIR) -> str:
    return os.path.join(startup_dir, "Jarvis.bat")


def create_startup_entry(project_dir: str, startup_dir: str = STARTUP_DIR) -> str:
    os.makedirs(startup_dir, exist_ok=True)
    path = shortcut_path(startup_dir)
    pythonw = os.path.join(project_dir, ".venv", "Scripts", "pythonw.exe")
    app_entry = os.path.join(project_dir, "app.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'@echo off\nstart "" "{pythonw}" "{app_entry}"\n')
    return path


if __name__ == "__main__":
    this_project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    created = create_startup_entry(this_project_dir)
    print(f"Başlangıç girdisi oluşturuldu: {created}")
