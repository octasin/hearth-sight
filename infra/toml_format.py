"""Shared TOML value formatting used by tag_registry and set_registry pipelines."""


def escape_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def format_toml_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    elif isinstance(v, int):
        return str(v)
    elif isinstance(v, str):
        return f'"{escape_str(v)}"'
    elif isinstance(v, list):
        items = ", ".join(format_toml_value(i) for i in v)
        return f"[{items}]"
    else:
        return f'"{escape_str(str(v))}"'
