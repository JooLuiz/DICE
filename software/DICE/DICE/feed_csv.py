"""Reads feed CSV files from a URL or local path into a DataFrame.

Role: downloads once, decompresses, detects the text encoding, and detects the delimiter when none
is given.
Not in this file: resolving share links to download URLs (see DICE.feed_data.read_feed).
"""
import bz2
import csv
import gzip
import io
import lzma
import os
import re
import urllib.request
import zipfile
from typing import Optional

import pandas as pd

DOWNLOAD_TIMEOUT_SECONDS = 30
CANDIDATE_DELIMITERS = ",;\t|"
DELIMITER_SAMPLE_LINES = 20
# A valid UTF-8 multibyte character (2-4 bytes).
_UTF8_MULTIBYTE = re.compile(rb"[\xC2-\xDF][\x80-\xBF]|[\xE0-\xEF][\x80-\xBF]{2}|[\xF0-\xF4][\x80-\xBF]{3}")
_DELIMITER_HINT = "Check the delimiter setting, or leave it empty to detect it automatically."


def _is_url(source: str) -> bool:
    return bool(re.match(r"^https?://", source))


def _decompress(raw: bytes, source: str) -> bytes:
    """Decompresses by file extension, like pandas' compression='infer'."""
    name = re.split(r"[?#]", source, maxsplit=1)[0].lower()
    if name.endswith(".gz"):
        return gzip.decompress(raw)
    if name.endswith(".bz2"):
        return bz2.decompress(raw)
    if name.endswith(".xz"):
        return lzma.decompress(raw)
    if name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return archive.read(archive.namelist()[0])
    return raw


def fetch_bytes(source: str) -> bytes:
    if _is_url(source):
        with urllib.request.urlopen(source, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
            raw = response.read()
    else:
        source = os.path.expanduser(source)
        with open(source, "rb") as feed_file:
            raw = feed_file.read()
    return _decompress(raw, source)


def decode_text(raw: bytes) -> str:
    """UTF-8 (BOM stripped) first; a mostly-UTF-8 file keeps UTF-8; otherwise cp1252, then latin-1."""
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    # A stray bad byte must not turn every "ã" of a UTF-8 file into "Ã£", and one accidental
    # UTF-8-looking pair must not turn a cp1252 file into "�": the majority decides.
    replaced = raw.decode("utf-8-sig", errors="replace")
    if len(_UTF8_MULTIBYTE.findall(raw)) > replaced.count("�"):
        return replaced
    try:
        return raw.decode("cp1252")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def normalize_delimiter(delimiter: Optional[str]) -> str:
    """Empty means auto-detect. Tab or space alone are kept; padding around other values is removed."""
    if not delimiter:
        return ""
    return delimiter.strip() or delimiter


def detect_delimiter(text: str) -> str:
    """Picks the common separator that splits the first lines into the same column count."""
    lines = text.splitlines()
    sample = lines[:DELIMITER_SAMPLE_LINES]
    best_delimiter, best_score = "", (0, 0)
    for candidate in CANDIDATE_DELIMITERS:
        rows = [row for row in csv.reader(sample, delimiter=candidate) if row]
        if len(lines) > DELIMITER_SAMPLE_LINES and len(rows) > 1:
            rows = rows[:-1]  # the last sampled line may be cut mid-record
        if not rows or len(rows[0]) < 2:
            continue
        header_columns = len(rows[0])
        score = (sum(len(row) == header_columns for row in rows), header_columns)
        if score > best_score:
            best_delimiter, best_score = candidate, score
    if not best_delimiter:
        raise ValueError(f"Could not detect the feed CSV delimiter. {_DELIMITER_HINT}")
    return best_delimiter


def read_csv_source(source: str, delimiter: Optional[str] = "") -> pd.DataFrame:
    """Reads a feed CSV; an empty delimiter is detected from the first lines of the file."""
    text = decode_text(fetch_bytes(source))
    delimiter = normalize_delimiter(delimiter) or detect_delimiter(text)
    dataframe = pd.read_csv(io.StringIO(text), sep=delimiter)
    if dataframe.shape[1] < 2:
        raise ValueError(f"Feed CSV loaded as a single column (delimiter: {delimiter!r}). {_DELIMITER_HINT}")
    return dataframe
