"""view_file tool — read a range of lines from a text file."""
from __future__ import annotations

import os

from langchain_core.tools import tool

from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import build_error, build_ok, resolve_workspace_path, to_workspace_relative

MAX_VIEW_FILE_SIZE = 1 * 1024 * 1024


@tool("view_file", description=BUILTIN_TOOL_PROMPTS["view_file"])
def view_file(
    file_path: str,
    offset: int = 1,
    limit: int = 100,
) -> str:
    """Read a specific range of lines from a text file inside the workspace."""
    if limit < 1:
        return build_error("limit must be at least 1.", path=file_path)

    try:
        resolved = resolve_workspace_path(file_path)
    except (PermissionError, ValueError) as exc:
        return build_error(str(exc), path=file_path)

    if not os.path.exists(resolved):
        return build_error(f"File '{file_path}' does not exist.", path=file_path)
    if os.path.isdir(resolved):
        return build_error(f"'{file_path}' is a directory.", path=file_path)

    file_size = os.path.getsize(resolved)
    if file_size > MAX_VIEW_FILE_SIZE:
        return build_error(
            f"File too large ({file_size / 1024 / 1024:.1f}MB), max {MAX_VIEW_FILE_SIZE / 1024 / 1024:.0f}MB.",
            path=to_workspace_relative(resolved),
        )

    try:
        with open(resolved, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except UnicodeDecodeError:
        return build_error(
            f"{to_workspace_relative(resolved)} is a binary file, cannot display as text.",
            path=to_workspace_relative(resolved),
        )
    except Exception as exc:
        return build_error(
            f"Cannot read {to_workspace_relative(resolved)}: {exc}",
            path=to_workspace_relative(resolved),
        )

    total_lines = len(lines)
    if total_lines == 0:
        return build_ok(
            path=to_workspace_relative(resolved),
            total_lines=0,
            start_line=0,
            end_line=0,
            remaining=0,
            lines=[],
        )

    offset = 1 if offset < 1 else offset
    if offset > total_lines:
        return build_error(
            f"Start line {offset} exceeds total lines {total_lines}.",
            path=to_workspace_relative(resolved),
        )

    start_idx = offset - 1
    end_idx = min(start_idx + limit, total_lines)
    selected_lines = lines[start_idx:end_idx]
    numbered_lines = [
        {"line_no": line_number, "content": line.rstrip("\n")}
        for line_number, line in enumerate(selected_lines, start=offset)
    ]

    return build_ok(
        path=to_workspace_relative(resolved),
        total_lines=total_lines,
        start_line=offset,
        end_line=end_idx,
        remaining=total_lines - end_idx,
        lines=numbered_lines,
    )
