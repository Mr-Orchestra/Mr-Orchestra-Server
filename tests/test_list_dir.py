import json

from config.settings import settings
from tools.builtin_list_dir import list_dir


def _parse(result: str) -> dict:
    return json.loads(result)


def test_list_dir_lists_current_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "sub").mkdir()

    result = _parse(list_dir.invoke({"dir_path": "."}))

    assert result["status"] == "ok"
    assert result["path"] == "."
    assert result["count"] == 2
    assert [entry["name"] for entry in result["entries"]] == ["a.txt", "sub"]


def test_list_dir_recursive(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    nested = tmp_path / "sub"
    nested.mkdir()
    (nested / "child.txt").write_text("x", encoding="utf-8")

    result = _parse(list_dir.invoke({"dir_path": ".", "recursive": True}))

    assert result["status"] == "ok"
    assert any(entry["path"] == "sub/child.txt" for entry in result["entries"])


def test_list_dir_truncates(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    for index in range(205):
        (tmp_path / f"f{index}.txt").write_text("x", encoding="utf-8")

    result = _parse(list_dir.invoke({"dir_path": "."}))

    assert result["status"] == "ok"
    assert result["count"] == 200
    assert result["total_count"] == 205
    assert result["truncated"] is True


def test_list_dir_rejects_file(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    file_path = tmp_path / "note.txt"
    file_path.write_text("x", encoding="utf-8")

    result = _parse(list_dir.invoke({"dir_path": "note.txt"}))

    assert result["status"] == "error"
    assert "not a directory" in result["message"]


def test_list_dir_marks_hidden(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    hidden_file = tmp_path / ".secret"
    hidden_file.write_text("x", encoding="utf-8")

    result = _parse(list_dir.invoke({"dir_path": "."}))

    hidden_entry = next(entry for entry in result["entries"] if entry["name"] == ".secret")
    assert hidden_entry["is_hidden"] is True
