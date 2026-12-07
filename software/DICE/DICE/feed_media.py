"""Turns image links from feed CSVs into URLs an <img> tag can load.

Role: rewrites Google Drive share links (which open Drive's HTML viewer) to direct image URLs.
Not in this file: reading the CSV (DICE.feed_csv) or the rest of feed preprocessing.
"""
import re
from typing import Any

# Matches Drive file links (/file/d/<ID>, open?id=<ID>, uc?id=<ID>) and docs.google.com/uc?id=<ID>.
# Docs/Sheets/Slides links (docs.google.com/document/d/...) are deliberately not matched.
_DRIVE_ID_PATTERN = re.compile(
    r"^https?://(?:drive\.google\.com/.*?(?:/d/|[?&]id=)|docs\.google\.com/uc\?(?:.*&)?id=)"
    r"([A-Za-z0-9_-]{10,})"
)
DIRECT_IMAGE_URL = "https://lh3.googleusercontent.com/d/{file_id}"


def to_direct_image_url(value: Any) -> Any:
    """Returns a direct image URL for Google Drive links; other values are returned unchanged."""
    if not isinstance(value, str):
        return value
    match = _DRIVE_ID_PATTERN.match(value.strip())
    # Files shared with a resourcekey need it in the URL; the direct form would drop it.
    if not match or "resourcekey=" in value:
        return value
    return DIRECT_IMAGE_URL.format(file_id=match.group(1))
