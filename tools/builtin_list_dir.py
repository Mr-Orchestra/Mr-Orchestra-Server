"""list_dir tool — enumerate workspace directory contents."""
from __future__ import annotations

import os

from langchain_core.tools import tool

from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import build_error, build_ok, is_hidden, resolve_workspace_path, to_workspace_relative

MAX_LIST_DIR_RESULTS = 200


def _build_entry(abs_path: str) -> dict:
    entry_type = "directory" if os.path.isdir(abs_path) else "file"
    size = None if entry_type == "directory" else os.path.getsize(abs_path)
    return {
        "name": os.path.basename(abs_path),
        "path": to_workspace_relative(abs_path),
        "type": entry_type,
        "size": size,
        "is_hidden": is_hidden(abs_path),
    }


@tool("list_dir", description=BUILTIN_TOOL_PROMPTS["list_dir"])
def list_dir(
    dir_path: str = ".",
    recursive: bool = False,
    limit: int = MAX_LIST_DIR_RESULTS,
) -> str:
    """List directory contents inside the configured workspace."""
    if limit < 1:
        return build_error("limit must be at least 1.")

    effective_limit = min(limit, MAX_LIST_DIR_RESULTS)

    try:
        resolved = resolve_workspace_path(dir_path)
    except (PermissionError, ValueError) as exc:
        return build_error(str(exc), path=dir_path)

    if not os.path.exists(resolved):
        return build_error(f"Directory '{dir_path}' does not exist.", path=dir_path)
    if not os.path.isdir(resolved):
        return build_error(f"'{dir_path}' is not a directory.", path=dir_path)

    entries: list[dict] = []
    total_count = 0

    if recursive:
        for root, dirnames, filenames in os.walk(resolved):
            dirnames.sort()
            filenames.sort()
            for name in dirnames + filenames:
                abs_path = os.path.join(root, name)
                total_count += 1
                if len(entries) < effective_limit:
                    entries.append(_build_entry(abs_path))
    else:
        names = sorted(os.listdir(resolved))
        total_count = len(names)
        for name in names[:effective_limit]:
            abs_path = os.path.join(resolved, name)
            entries.append(_build_entry(abs_path))

    return build_ok(
        path=to_workspace_relative(resolved),
        recursive=recursive,
        count=len(entries),
        total_count=total_count,
        truncated=total_count > effective_limit,
        entries=entries,
    )
