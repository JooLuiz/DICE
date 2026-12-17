"""Researcher-friendly session exports (xlsx workbook or zip of CSVs) and export file names.

Role: public hooks named in settings.py (RESEARCH_EXPORT_ZIP, RESEARCH_EXPORT_XLSX,
EXPORT_FILE_BASE_NAME) and called by the vendored oTree export views.
Not in this file: table shaping (tables_*.py), file writing (writers.py), DB access (session_reader.py).
See also: software/DICE/vendor/otree-5.11.5/otree/views/export.py.
"""
import datetime
from typing import Any, Dict, List, Tuple

from .codebook import build_codebook_table, build_readme
from .filenames import export_base_name, inner_file_name
from .table import Table
from .tables_answers import build_answers_table
from .tables_core import build_participants_table, build_steps_table
from .tables_interactions import build_interactions_table
from .tables_posts import build_posts_table
from .writers import needs_truncation, write_xlsx, write_zip


def build_tables(data: Dict[str, Any]) -> List[Table]:
    """Returns participants, steps, interactions, answers, posts and codebook tables."""
    steps = data["steps"]
    steps_index = {str(step.get("step_id")): step for step in steps}
    tables = [
        build_participants_table(data["participants"], data["players"]),
        build_steps_table(data["players"], steps_index),
        build_interactions_table(data["players"], steps_index),
        build_answers_table(data["participants"], data["players"], data["responses"], steps),
        build_posts_table(data["players"], [str(step.get("step_id")) for step in steps]),
    ]
    return tables + [build_codebook_table(tables, steps)]


def _now_utc() -> datetime.datetime:
    """One UTC timestamp per export, so the file-name date and README time always agree."""
    return datetime.datetime.now(datetime.timezone.utc)


def _date(now: datetime.datetime) -> str:
    return now.date().isoformat()


def _timestamp(now: datetime.datetime) -> str:
    return now.strftime("%Y-%m-%d %H:%M:%S")


def _base_name(session: Dict[str, Any], date: str) -> str:
    return export_base_name(session["code"], date, session.get("study_name", ""), session.get("label", ""))


def _load(session_code: str) -> Dict[str, Any]:
    from .session_reader import load_session_data

    return load_session_data(session_code)


def export_base_name_for(session_code: str) -> str:
    """Hook: '{study}_{session_code}_{date}' (UTC date) used for every download of this session."""
    from .session_reader import load_session_summary

    return _base_name(load_session_summary(session_code), _date(_now_utc()))


def build_research_zip(session_code: str) -> Tuple[str, bytes]:
    """Hook: returns ('{base}_research.zip', bytes) with one CSV per table and a README."""
    data, now = _load(session_code), _now_utc()
    session, date = data["session"], _date(now)
    tables = build_tables(data)
    readme = build_readme(session, _timestamp(now), tables, truncates=False)
    content = write_zip(tables, readme, lambda name, ext: inner_file_name(session["code"], date, name, ext))
    return f"{_base_name(session, date)}_research.zip", content


def build_research_xlsx(session_code: str) -> Tuple[str, bytes]:
    """Hook: returns ('{base}_research.xlsx', bytes) with a README sheet and one sheet per table."""
    data, now = _load(session_code), _now_utc()
    session = data["session"]
    tables = build_tables(data)
    readme = build_readme(session, _timestamp(now), tables, truncates=needs_truncation(tables))
    return f"{_base_name(session, _date(now))}_research.xlsx", write_xlsx(tables, readme)
