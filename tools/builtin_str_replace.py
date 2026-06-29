"""str_replace tool — apply precise text replacements atomically."""
from __future__ import annotations

import os
import tempfile

from langchain_core.tools import tool

from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import build_error, build_ok, build_preview, get_file_lock, resolve_workspace_path, to_workspace_relative

STR_REPLACE_FULL_DIFF_THRESHOLD = 250


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _write_text_atomic(path: str, content: str) -> None:
    parent_dir = os.path.dirname(path)
    tmp_fd, tmp_path = tempfile.mkstemp(dir=parent_dir)
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


@tool("str_replace", description=BUILTIN_TOOL_PROMPTS["str_replace"])
async def str_replace(
    file_path: str,
    old_str: str,
    new_str: str,
    replace_all: bool = False,
) -> str:
    """Replace a precise string inside an existing text file."""
    if not old_str:
        return build_error("old_str cannot be empty.", path=file_path)

    try:
        resolved = resolve_workspace_path(file_path)
    except (PermissionError, ValueError) as exc:
        return build_error(str(exc), path=file_path)

    if not os.path.exists(resolved):
        return build_error(f"File '{file_path}' does not exist.", path=file_path)
    if os.path.isdir(resolved):
        return build_error(f"'{file_path}' is a directory.", path=file_path)

    lock = await get_file_lock(resolved)
    async with lock:
        try:
            content = _read_text(resolved)
        except UnicodeDecodeError:
            return build_error(
                f"{to_workspace_relative(resolved)} is a binary file, cannot process as text.",
                path=to_workspace_relative(resolved),
            )
        except Exception as exc:
            return build_error(
                f"Cannot read {to_workspace_relative(resolved)}: {exc}",
                path=to_workspace_relative(resolved),
            )

        match_count = content.count(old_str)
        if match_count == 0:
            return build_error(
                "Text not found. Use view_file to verify file content first.",
                path=to_workspace_relative(resolved),
            )
        if match_count > 1 and not replace_all:
            return build_error(
                f"Text matches {match_count} occurrences. Make the target unique or set replace_all=true.",
                path=to_workspace_relative(resolved),
            )
        if old_str == new_str:
            return build_ok(
                path=to_workspace_relative(resolved),
                replacement_count=0,
                replace_all=replace_all,
                message="old_str and new_str are identical; file unchanged.",
            )

        replacement_count = match_count if replace_all else 1
        new_content = content.replace(old_str, new_str, replacement_count)

        try:
            _write_text_atomic(resolved, new_content)
        except Exception as exc:
            return build_error(
                f"Cannot write to {to_workspace_relative(resolved)}: {exc}",
                path=to_workspace_relative(resolved),
            )

        if max(len(old_str), len(new_str)) <= STR_REPLACE_FULL_DIFF_THRESHOLD:
            diff = {
                "mode": "full",
                "old": old_str,
                "new": new_str,
            }
        else:
            old_preview, old_truncated = build_preview(old_str, STR_REPLACE_FULL_DIFF_THRESHOLD)
            new_preview, new_truncated = build_preview(new_str, STR_REPLACE_FULL_DIFF_THRESHOLD)
            diff = {
                "mode": "summary",
                "old_length": len(old_str),
                "new_length": len(new_str),
                "old_preview": old_preview,
                "new_preview": new_preview,
                "preview_truncated": old_truncated or new_truncated,
            }

        return build_ok(
            path=to_workspace_relative(resolved),
            replacement_count=replacement_count,
            replace_all=replace_all,
            diff=diff,
        )
