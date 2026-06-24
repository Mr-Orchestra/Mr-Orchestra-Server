from tools.builtin_view_file import view_file

from langchain_core.tools import BaseTool

BUILTIN_TOOLS: list[BaseTool] = [
    view_file,
]
