import json

from config.settings import settings
from tools.builtin_view_file import view_file


def _parse(result: str) -> dict:
    return json.loads(result)


def test_view_file_reads_lines(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    target = tmp_path / "note.txt"
    target.write_text("a\nb\nc\n", encoding="utf-8")

    result = _parse(view_file.invoke({"file_path": "note.txt", "offset": 2, "limit": 2}))

    assert result["status"] == "ok"
    assert result["start_line"] == 2
    assert result["end_line"] == 3
    assert result["lines"] == [
        {"line_no": 2, "content": "b"},
        {"line_no": 3, "content": "c"},
    ]


def test_view_file_empty_file(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "empty.txt").write_text("", encoding="utf-8")

    result = _parse(view_file.invoke({"file_path": "empty.txt"}))

    assert result["status"] == "ok"
    assert result["total_lines"] == 0


def test_view_file_rejects_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "folder").mkdir()

    result = _parse(view_file.invoke({"file_path": "folder"}))

    assert result["status"] == "error"
    assert "directory" in result["message"]


def test_view_file_rejects_binary(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "bin.dat").write_bytes(b"\xff\xfe\x00\x01")

    result = _parse(view_file.invoke({"file_path": "bin.dat"}))

    assert result["status"] == "error"
    assert "binary file" in result["message"]


def test_view_file_rejects_offset_beyond_end(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "short.txt").write_text("one\n", encoding="utf-8")

    result = _parse(view_file.invoke({"file_path": "short.txt", "offset": 5}))

    assert result["status"] == "error"
    assert "exceeds total lines" in result["message"]
