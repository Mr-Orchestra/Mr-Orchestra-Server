"""
view_file tool — read a range of lines from a file with line numbers.
"""
import json
import os

from langchain_core.tools import tool

from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import get_workspace


@tool("view_file", description=BUILTIN_TOOL_PROMPTS["view_file"])
def view_file(
    file_path: str,
    offset: int = 1,
    limit: int = 100
) -> str:
    """
    Read a specific range of lines from a file, with line numbers.

    Flow: security check (path traversal, existence, directory check, size limit)
    → read file → return empty for empty files → clamp offset → slice lines
    → number lines → return JSON.

    Args:
        file_path: File path relative to workspace root.
        offset:    Starting line number (1-based, default 1).
        limit:     Maximum lines to read (default 100).

    Returns:
        JSON string with status, path, total_lines, start_line, end_line,
        remaining, and a numbered lines array.  Errors return
        ``{"status": "error", "message": "..."}``.
    """
    # Security check
    safe_root = get_workspace()
    try:
        if not os.path.isabs(file_path):
            file_path = os.path.realpath(os.path.join(safe_root, file_path))
        else:
            file_path = os.path.realpath(file_path)
    except OSError as exc:
        return json.dumps({
            "status": "error",
            "message": f"Invalid path: {exc}"
        })
    safe_root = safe_root.rstrip(os.sep) + os.sep
    if not file_path.startswith(safe_root):
        return json.dumps({
            "status": "error",
            "message": f"Access to '{file_path}' is denied."
        })
    if not os.path.exists(file_path):
        return json.dumps(
            {"status": "error",
            "message": f"File '{file_path}' does not exist."
        })
    if os.path.isdir(file_path):
        return json.dumps({
            "status": "error",
            "message": f"'{file_path}' is a directory."
        })
    MAX_FILE_SIZE = 1 * 1024 * 1024        # 1MB
    file_size = os.path.getsize(file_path)
    if file_size > MAX_FILE_SIZE:
        return json.dumps({
            "status": "error",
            "message": f"File too large ({file_size / 1024 / 1024:.1f}MB), max {MAX_FILE_SIZE / 1024 / 1024:.0f}MB."
        })

    # Read file contents
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        return json.dumps({
            "status": "error",
            "message": f"{file_path} is a binary file, cannot display as text."
        })
    except Exception as exc:
        return json.dumps({
            "status": "error",
            "message": f"Cannot read {file_path}: {exc}"
        })

    # Total line count for LLM reference
    total_lines = len(lines)
    if total_lines == 0:
        return json.dumps({
            "status": "ok",
            "path": file_path,
            "total_lines": 0,
            "start_line": 0,
            "end_line": 0,
            "remaining": 0,
            "lines": [],
        })

    # Clamp offset to valid range
    offset = 1 if offset < 1 else offset
    if offset > total_lines:
        return json.dumps({
            "status": "error",
            "message": f"Start line {offset} exceeds total lines {total_lines}."
        })

    # Slice the requested range
    start_idx = offset - 1
    end_idx = min(start_idx + limit, total_lines)
    selected_lines = lines[start_idx:end_idx]

    # Number each line
    numbered_lines = [f"{i}→{line.rstrip()}" for i, line in enumerate(selected_lines, start=offset)]

    return json.dumps({
        "status": "ok",
        "path": file_path,
        "total_lines": total_lines,
        "start_line": offset,
        "end_line": end_idx,
        "remaining": total_lines - end_idx,
        "lines": numbered_lines,
    })
