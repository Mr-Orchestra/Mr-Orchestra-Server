import os

from config.settings import settings


def get_workspace() -> str:
    """Return the agent's workspace root directory."""
    return os.path.abspath(settings.workspace_dir)
