from flask import request


def body():
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        raise ValueError("Send a JSON object.")
    return j


def text(j, key, required=False):
    v = str(j.get(key, "")).strip()[:500]
    if required and not v:
        raise ValueError(f"Enter the {key}.")
    return v


def page(default):
    """limit/offset query parameters for large tables."""
    try:
        limit, offset = int(request.args.get("limit", default)), int(request.args.get("offset", 0))
    except ValueError:
        raise ValueError("limit and offset must be whole numbers.")
    return max(1, min(limit, 5000)), max(0, offset)


def safe_cell(v):
    """Stop spreadsheet formula injection in CSV exports."""
    return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v
