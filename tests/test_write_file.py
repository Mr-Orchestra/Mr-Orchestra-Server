import asyncio
import json

import pytest

from config.settings import settings
from tools.builtin_write_file import write_file


def _parse(result: str) -> dict:
    return json.loads(result)


@pytest.mark.asyncio
async def test_write_file_creates_new_file(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    result = _parse(await write_file.ainvoke({"file_path": "essay.txt", "content": "hello"}))

    assert result["status"] == "ok"
    assert result["action"] == "created"
    assert (tmp_path / "essay.txt").read_text(encoding="utf-8") == "hello"


@pytest.mark.asyncio
async def test_write_file_requires_overwrite_flag(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "essay.txt").write_text("old", encoding="utf-8")

    result = _parse(await write_file.ainvoke({"file_path": "essay.txt", "content": "new"}))

    assert result["status"] == "error"
    assert "overwrite=true" in result["message"]


@pytest.mark.asyncio
async def test_write_file_overwrites_with_flag(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "essay.txt").write_text("old", encoding="utf-8")

    result = _parse(
        await write_file.ainvoke({"file_path": "essay.txt", "content": "new", "overwrite": True})
    )

    assert result["status"] == "ok"
    assert result["action"] == "overwritten"
    assert (tmp_path / "essay.txt").read_text(encoding="utf-8") == "new"


@pytest.mark.asyncio
async def test_write_file_rejects_binary_overwrite(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))
    (tmp_path / "file.bin").write_bytes(b"\xff\xfe\x00")

    result = _parse(
        await write_file.ainvoke({"file_path": "file.bin", "content": "new", "overwrite": True})
    )

    assert result["status"] == "error"
    assert "binary file" in result["message"]


@pytest.mark.asyncio
async def test_write_file_serializes_same_file_writes(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    async def write_text(value: str) -> dict:
        return _parse(
            await write_file.ainvoke({"file_path": "same.txt", "content": value, "overwrite": True})
        )

    first = await write_file.ainvoke({"file_path": "same.txt", "content": "start"})
    assert _parse(first)["status"] == "ok"

    await asyncio.gather(write_text("one"), write_text("two"))

    assert (tmp_path / "same.txt").read_text(encoding="utf-8") in {"one", "two"}


@pytest.mark.asyncio
async def test_write_file_allows_different_files_in_parallel(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "workspace_dir", str(tmp_path))

    await asyncio.gather(
        write_file.ainvoke({"file_path": "a.txt", "content": "A"}),
        write_file.ainvoke({"file_path": "b.txt", "content": "B"}),
    )

    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "A"
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "B"
