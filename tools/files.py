import os
import shutil

from send2trash import send2trash


def search_files(query: str, root: str) -> list[str]:
    query_lower = query.lower()
    matches = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for filename in filenames:
            if query_lower in filename.lower():
                matches.append(os.path.join(dirpath, filename))
    return matches


def move_file(source: str, destination: str) -> str:
    shutil.move(source, destination)
    return f"{source} -> {destination} taşındı."


def rename_file(path: str, new_name: str) -> str:
    directory = os.path.dirname(path)
    new_path = os.path.join(directory, new_name)
    os.rename(path, new_path)
    return f"{path} -> {new_name} olarak yeniden adlandırıldı."


def delete_file(path: str) -> str:
    send2trash(path)
    return f"{path} Geri Dönüşüm Kutusu'na taşındı."
