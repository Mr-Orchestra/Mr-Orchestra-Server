"""Shared filesystem helpers for built-in tools."""
from __future__ import annotations

import asyncio
import json
import os
import stat
from typing import Any

from config.settings import settings

_FILE_LOCKS: dict[str, asyncio.Lock] = {}
_FILE_LOCKS_GUARD = asyncio.Lock()


def get_workspace() -> str:
    """Return the agent's workspace root directory."""
    base = settings.workspace_dir or os.getcwd()
    return os.path.realpath(os.path.abspath(base))


def to_workspace_relative(path: str) -> str:
    """Return a workspace-relative path using forward slashes."""
    workspace = get_workspace()
    rel_path = os.path.relpath(path, workspace)
    if rel_path == ".":
        return "."
    return rel_path.replace(os.sep, "/")


def resolve_workspace_path(path: str) -> str:
    """
    Resolve a user-supplied path inside the configured workspace.

    Raises:
        ValueError: If the path is empty.
        PermissionError: If the resolved path escapes the workspace root.
    """
    if not path:
        raise ValueError("path cannot be empty.")

    workspace = get_workspace()
    candidate = path if os.path.isabs(path) else os.path.join(workspace, path)
    resolved = os.path.realpath(candidate)

    workspace_prefix = workspace.rstrip(os.sep) + os.sep
    if resolved != workspace and not resolved.startswith(workspace_prefix):
        raise PermissionError(f"Access to '{resolved}' is denied.")

    return resolved


def is_hidden(path: str) -> bool:
    """Best-effort hidden file detection across Unix and Windows."""
    if os.path.basename(path).startswith("."):
        return True

    hidden_flag = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0)
    if hidden_flag == 0:
        return False

    try:
        attributes = getattr(os.stat(path, follow_symlinks=False), "st_file_attributes", 0)
    except (AttributeError, OSError):
        return False
    return bool(attributes & hidden_flag)


def build_ok(**payload: Any) -> str:
    """Serialize a successful tool response as JSON."""
    return json.dumps({"status": "ok", **payload}, ensure_ascii=False)


def build_error(message: str, **payload: Any) -> str:
    """Serialize a failed tool response as JSON."""
    return json.dumps({"status": "error", "message": message, **payload}, ensure_ascii=False)


def text_line_count(text: str) -> int:
    """Count logical lines in a text blob."""
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def build_preview(text: str, limit: int = 120) -> tuple[str, bool]:
    """Return a preview plus a truncation flag."""
    truncated = len(text) > limit
    return text[:limit], truncated


async def get_file_lock(path: str) -> asyncio.Lock:
    """Return the per-file async lock for a resolved absolute path."""
    async with _FILE_LOCKS_GUARD:
        lock = _FILE_LOCKS.get(path)
        if lock is None:
            lock = asyncio.Lock()
            _FILE_LOCKS[path] = lock
        return lock
