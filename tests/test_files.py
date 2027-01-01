import os

from tools import files


def test_search_files_finds_matching_name(tmp_path):
    target = tmp_path / "rapor.pdf"
    target.write_text("içerik")
    (tmp_path / "baska.txt").write_text("içerik")

    results = files.search_files("rapor", str(tmp_path))

    assert str(target) in results


def test_move_file_moves_to_destination(tmp_path):
    source = tmp_path / "kaynak.txt"
    source.write_text("merhaba")
    dest_dir = tmp_path / "hedef"
    dest_dir.mkdir()

    result = files.move_file(str(source), str(dest_dir / "kaynak.txt"))

    assert not source.exists()
    assert (dest_dir / "kaynak.txt").exists()
    assert "taşındı" in result


def test_rename_file_renames_in_place(tmp_path):
    source = tmp_path / "eski.txt"
    source.write_text("merhaba")

    result = files.rename_file(str(source), "yeni.txt")

    assert not source.exists()
    assert (tmp_path / "yeni.txt").exists()
    assert "yeniden adlandırıldı" in result


def test_delete_file_sends_to_recycle_bin(tmp_path, monkeypatch):
    target = tmp_path / "silinecek.txt"
    target.write_text("merhaba")
    calls = []
    monkeypatch.setattr(files, "send2trash", lambda path: calls.append(path))

    result = files.delete_file(str(target))

    assert calls == [str(target)]
    assert "Geri Dönüşüm Kutusu" in result
