from langchain_core.tools import BaseTool

from tools.builtin_fetch_web import fetch_web
from tools.builtin_list_dir import list_dir
from tools.builtin_str_replace import str_replace
from tools.builtin_view_file import view_file
from tools.builtin_web_search import web_search
from tools.builtin_write_file import write_file

BUILTIN_TOOLS: list[BaseTool] = [
    list_dir,
    view_file,
    write_file,
    str_replace,
    web_search,
    fetch_web,
]
