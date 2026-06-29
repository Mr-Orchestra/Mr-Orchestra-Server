"""write_file tool — create or overwrite text files atomically."""
from __future__ import annotations

import os
import tempfile

from langchain_core.tools import tool

from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import (
    build_error,
    build_ok,
    build_preview,
    get_file_lock,
    resolve_workspace_path,
    text_line_count,
    to_workspace_relative,
)

WRITE_PREVIEW_LIMIT = 120


def _read_existing_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _write_text_atomic(path: str, content: str) -> None:
    parent_dir = os.path.dirname(path)
    os.makedirs(parent_dir, exist_ok=True)
    tmp_fd, tmp_path = tempfile.mkstemp(dir=parent_dir)
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


@tool("write_file", description=BUILTIN_TOOL_PROMPTS["write_file"])
async def write_file(
    file_path: str,
    content: str,
    overwrite: bool = False,
) -> str:
    """Create a new file or overwrite an existing text file inside the workspace."""
    try:
        resolved = resolve_workspace_path(file_path)
    except (PermissionError, ValueError) as exc:
        return build_error(str(exc), path=file_path)

    if os.path.isdir(resolved):
        return build_error(f"'{file_path}' is a directory.", path=file_path)

    lock = await get_file_lock(resolved)
    async with lock:
        existed = os.path.exists(resolved)
        old_content = ""

        if existed:
            if not overwrite:
                return build_error(
                    "File already exists. Re-run with overwrite=true if you intend to replace it.",
                    path=to_workspace_relative(resolved),
                )

            try:
                old_content = _read_existing_text(resolved)
            except UnicodeDecodeError:
                return build_error(
                    f"{to_workspace_relative(resolved)} is a binary file, cannot overwrite as text.",
                    path=to_workspace_relative(resolved),
                )
            except Exception as exc:
                return build_error(
                    f"Cannot read {to_workspace_relative(resolved)}: {exc}",
                    path=to_workspace_relative(resolved),
                )

        try:
            _write_text_atomic(resolved, content)
        except Exception as exc:
            return build_error(
                f"Cannot write to {to_workspace_relative(resolved)}: {exc}",
                path=to_workspace_relative(resolved),
            )

        preview, preview_truncated = build_preview(content, WRITE_PREVIEW_LIMIT)
        return build_ok(
            action="overwritten" if existed else "created",
            path=to_workspace_relative(resolved),
            existed=existed,
            old_line_count=text_line_count(old_content),
            new_line_count=text_line_count(content),
            old_char_count=len(old_content),
            new_char_count=len(content),
            content_preview=preview,
            preview_truncated=preview_truncated,
        )
