"""Builds readable download and inner-file names for session exports.

Role: turns a study name / session label / session code into ASCII-safe file names.
Not in this file: reading sessions from the database (see session_reader.py).
See also: software/DICE/tests/test_research_export_filenames.py.
"""
import re
import unicodedata
from typing import Optional

MAX_SLUG_LENGTH = 50


def slugify(text: Optional[str]) -> str:
    """Returns lowercase ASCII words joined by '-', e.g. 'Pesquisa Ação 1' -> 'pesquisa-acao-1'."""
    ascii_text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:MAX_SLUG_LENGTH].strip("-")


def export_base_name(session_code: str, date: str, study_name: str = "", session_label: str = "") -> str:
    """Returns '{study}_{session_code}_{date}'; study falls back to the label, then is omitted."""
    study_slug = slugify(study_name) or slugify(session_label)
    parts = [study_slug, slugify(session_code) or "session", date]
    return "_".join(part for part in parts if part)


def inner_file_name(session_code: str, date: str, table_name: str, extension: str = "csv") -> str:
    """Returns the name of one file inside the research zip, e.g. 'abc123_2026-12-13_answers.csv'."""
    return f"{slugify(session_code) or 'session'}_{date}_{table_name}.{extension}"
