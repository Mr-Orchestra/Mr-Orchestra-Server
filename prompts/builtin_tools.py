"""Prompt descriptions and templates for built-in tools."""

WEB_FETCH_SUMMARIZE_TEMPLATE = """You are condensing webpage content for a tool call.

User intent:
{prompt}

Webpage content:
{content}

Extract only the information relevant to the user's intent. Keep it factual and concise.
"""


BUILTIN_TOOL_PROMPTS = {
    "list_dir": (
        "List files and directories inside the workspace. Use this when you need to discover "
        "what exists before reading or editing anything.\n"
        "Parameters:\n"
        "- dir_path: directory path relative to workspace root (default '.')\n"
        "- recursive: whether to descend into subdirectories (default false)\n"
        "- limit: maximum number of entries to return; capped at 200\n"
        "Returns JSON with path, recursive, count, total_count, truncated, and entries[]. "
        "Each entry includes name, path, type, size, and is_hidden."
    ),
    "view_file": (
        "Read a specific range of lines from a text file.\n"
        "Parameters:\n"
        "- file_path: file path relative to workspace root\n"
        "- offset: starting line number (1-based, default 1)\n"
        "- limit: maximum lines to read (default 100)\n"
        "Returns JSON with path, total_lines, start_line, end_line, remaining, and lines[]. "
        "Each line item includes line_no and content.\n"
        "Use this BEFORE editing any file. If remaining > 0, call view_file again with "
        "offset = end_line + 1."
    ),
    "write_file": (
        "Create a new text file or overwrite an existing text file inside the workspace.\n"
        "Parameters:\n"
        "- file_path: file path relative to workspace root\n"
        "- content: complete text content to write\n"
        "- overwrite: must be true to replace an existing file; omit or false for new files\n"
        "Returns JSON with an auditable summary: action, existed, old/new line counts, "
        "old/new char counts, and a short preview of the new content.\n"
        "Use this for creating a file or fully rewriting one. For targeted edits, prefer str_replace."
    ),
    "str_replace": (
        "Replace exact text inside an existing text file.\n"
        "Parameters:\n"
        "- file_path: file path relative to workspace root\n"
        "- old_str: exact text to replace; must not be empty\n"
        "- new_str: replacement text\n"
        "- replace_all: default false; if false the match must be unique\n"
        "Returns JSON with replacement_count and diff details. Small replacements return the full "
        "old/new snippets; larger ones return lengths plus truncated previews.\n"
        "Prefer this over write_file when you only need a focused edit."
    ),
    "web_search": (
        "Search the public web for external information. Provider order is DDGS first, then Tavily "
        "fallback if DDGS fails.\n"
        "Parameters:\n"
        "- query: search query text\n"
        "- max_results: number of results to return\n"
        "- allowed_domains: optional allowlist of domains\n"
        "- blocked_domains: optional denylist of domains; mutually exclusive with allowed_domains\n"
        "Returns JSON with provider, query, count, and results[]. Each result includes title, url, and snippet."
    ),
    "fetch_web": (
        "Fetch and clean the contents of a webpage. Short pages return cleaned full text; long pages "
        "are summarized according to the prompt.\n"
        "Parameters:\n"
        "- url: full URL beginning with http:// or https://\n"
        "- prompt: what information to extract or focus on from the page\n"
        "Returns JSON with url, source, was_summarized, and content."
    ),
}
