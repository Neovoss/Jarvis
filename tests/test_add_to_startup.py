from scripts.add_to_startup import create_startup_entry, shortcut_path


def test_shortcut_path_uses_given_startup_dir(tmp_path):
    path = shortcut_path(str(tmp_path))
    assert path == str(tmp_path / "Jarvis.bat")


def test_create_startup_entry_writes_batch_file(tmp_path):
    startup_dir = tmp_path / "Startup"
    project_dir = "C:\\Users\\berke\\Jarvis"

    created_path = create_startup_entry(project_dir, str(startup_dir))

    content = open(created_path, encoding="utf-8").read()
    assert "pythonw.exe" in content
    assert "app.py" in content
    assert project_dir in content
