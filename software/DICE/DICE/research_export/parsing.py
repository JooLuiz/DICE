"""Tolerant parsers for the JSON and sequence strings stored on Player rows.

Role: never raises on missing or malformed tracking data; callers get empty values instead.
Not in this file: building table rows (see tables_*.py).
"""
import json
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple


def load_json(raw: Any, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    if isinstance(raw, (list, dict)):
        return raw
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


def load_list(raw: Any) -> List[Dict[str, Any]]:
    """Returns the dict items of a JSON list, e.g. viewport_data or likes_data."""
    parsed = load_json(raw, [])
    if not isinstance(parsed, list):
        return []
    return [item for item in parsed if isinstance(item, dict)]


def load_dict(raw: Any) -> Dict[str, Any]:
    parsed = load_json(raw, {})
    return parsed if isinstance(parsed, dict) else {}


def doc_key(value: Any) -> str:
    """Normalizes a doc_id so 206, '206', 206.0 and '206.0' match."""
    if value is None:
        return ""
    text = str(value).strip()
    try:
        number = float(text)
    except ValueError:
        return text
    return str(int(number)) if number.is_integer() else text


def sum_by_doc_id(items: List[Dict[str, Any]], field: str) -> Dict[str, float]:
    """Returns {doc_id: total of `field`} over every entry, e.g. dwell time across repeat visits."""
    totals: Dict[str, float] = {}
    for item in items:
        key = doc_key(item.get("doc_id"))
        number = as_number(item.get(field))
        if key and isinstance(number, (int, float)):
            totals[key] = round(totals.get(key, 0) + number, 3)
    return totals


def index_by_doc_id(items: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Returns the first item per doc_id."""
    indexed: Dict[str, Dict[str, Any]] = {}
    for item in items:
        key = doc_key(item.get("doc_id"))
        if key and key not in indexed:
            indexed[key] = item
    return indexed


def parse_sequence(raw: Any) -> List[str]:
    """Parses player.sequence ('206, 202, 204') into doc ids."""
    return [doc_key(part) for part in str(raw or "").split(",") if part.strip()]


VIEW, CLICK = "view", "click"
# 'i206' / '206' = post in view, 'c206' = click on the post's link (Mass Media). Anything else,
# such as the banner/CTA events 'is', 'ibr', 'cbr' and 'cta', is not a post and is ignored.
_SCROLL_TOKEN = re.compile(r"^(?P<kind>[ic]?)(?P<doc>\d+(?:\.0+)?)$")


def parse_scroll_tokens(raw: Any) -> List[Tuple[str, str]]:
    """Parses scroll_sequence ('is-i206-c206-i202' or '206,202') into (VIEW|CLICK, doc_id) pairs."""
    tokens = []
    for part in re.split(r"[-,\s]+", str(raw or "")):
        match = _SCROLL_TOKEN.match(part.strip())
        if match:
            kind = CLICK if match.group("kind") == "c" else VIEW
            tokens.append((kind, doc_key(match.group("doc"))))
    return tokens


def summarize_scroll_sequence(raw: Any, doc_ids: Optional[Iterable[str]] = None) -> Dict[str, Tuple[Any, int, int]]:
    """Returns {doc_id: (first_seen_order, views, clicks)}.

    first_seen_order counts only post views (1, 2, 3, ...), restricted to doc_ids when given;
    it is '' for a post that was clicked but never logged in view.
    """
    allowed = set(doc_ids) if doc_ids is not None else None
    summary: Dict[str, Tuple[Any, int, int]] = {}
    next_order = 1
    for kind, doc_id in parse_scroll_tokens(raw):
        if allowed is not None and doc_id not in allowed:
            continue
        first_order, views, clicks = summary.get(doc_id, ("", 0, 0))
        if kind == CLICK:
            summary[doc_id] = (first_order, views, clicks + 1)
            continue
        if first_order == "":
            first_order, next_order = next_order, next_order + 1
        summary[doc_id] = (first_order, views + 1, clicks)
    return summary


def as_flag(value: Any) -> Any:
    """Returns 1/0 for truthy/falsy tracking values, '' when unknown."""
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return 1 if value.strip().lower() in ("true", "1", "yes") else 0
    return 1 if value else 0


def as_number(value: Any) -> Any:
    """Returns int/float when value is numeric, '' when missing, else the original text."""
    if value is None or value == "":
        return ""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    try:
        number = float(str(value).strip())
    except ValueError:
        return value
    return int(number) if number.is_integer() else number
