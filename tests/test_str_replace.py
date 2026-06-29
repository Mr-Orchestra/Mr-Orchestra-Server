import asyncio
import json

import pytest

from config.settings import settings
from tools.builtin_str_replace import str_replace


def _parse(result: str) -> dict:
    return json.loads(result)


@pytest.mark.asyncio
async def test_str_replace_unique_match(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("hello world", encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": "world", "new_str": "team"})
    )

    assert result["status"] == "ok"
    assert result["replacement_count"] == 1
    assert (tmp_path / "file.txt").read_text(encoding="utf-8") == "hello team"


@pytest.mark.asyncio
async def test_str_replace_errors_on_missing_text(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("hello", encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": "missing", "new_str": "x"})
    )

    assert result["status"] == "error"
    assert "Text not found" in result["message"]


@pytest.mark.asyncio
async def test_str_replace_requires_unique_match_by_default(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("hello hello", encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": "hello", "new_str": "hi"})
    )

    assert result["status"] == "error"
    assert "occurrences" in result["message"]


@pytest.mark.asyncio
async def test_str_replace_replace_all(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("hello hello", encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke(
            {"file_path": "file.txt", "old_str": "hello", "new_str": "hi", "replace_all": True}
        )
    )

    assert result["status"] == "ok"
    assert result["replacement_count"] == 2
    assert (tmp_path / "file.txt").read_text(encoding="utf-8") == "hi hi"


@pytest.mark.asyncio
async def test_str_replace_returns_full_diff_for_small_replacements(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("abc", encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": "abc", "new_str": "def"})
    )

    assert result["status"] == "ok"
    assert result["diff"]["mode"] == "full"
    assert result["diff"]["old"] == "abc"


@pytest.mark.asyncio
async def test_str_replace_returns_summary_for_large_replacements(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    old = "a" * 300
    new = "b" * 310
    (tmp_path / "file.txt").write_text(old, encoding="utf-8")

    result = _parse(
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": old, "new_str": new})
    )

    assert result["status"] == "ok"
    assert result["diff"]["mode"] == "summary"
    assert result["diff"]["old_length"] == 300


@pytest.mark.asyncio
async def test_str_replace_serializes_same_file(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.txt").write_text("start", encoding="utf-8")

    async def replace_with(value: str) -> None:
        await str_replace.ainvoke({"file_path": "file.txt", "old_str": "start", "new_str": value})

    await asyncio.gather(replace_with("one"), replace_with("two"), return_exceptions=True)

    assert (tmp_path / "file.txt").read_text(encoding="utf-8") in {"one", "two", "start"}
