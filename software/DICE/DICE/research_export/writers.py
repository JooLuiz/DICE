"""Serializes export tables to a zip of CSVs or to one xlsx workbook, in memory."""
import csv
import io
import zipfile
from typing import Any, Callable, List

from .table import Table

CSV_BOM = "﻿"  # lets Excel detect UTF-8, so accented text opens correctly
XLSX_CELL_LIMIT = 32767
TRUNCATION_MARKER = "…[truncated]"
FORMULA_PREFIXES = ("=", "+", "-", "@")
SHEET_NAME_LIMIT = 31


CSV_FORMULA_PREFIXES = FORMULA_PREFIXES + ("\t", "\r")


def csv_value(value: Any) -> Any:
    """Prefixes ' to text Excel would run as a formula (OWASP CSV injection guidance)."""
    if isinstance(value, str) and value.startswith(CSV_FORMULA_PREFIXES):
        return "'" + value
    return value


def table_to_csv(table: Table) -> str:
    buffer = io.StringIO()
    buffer.write(CSV_BOM)
    writer = csv.writer(buffer)
    writer.writerow([csv_value(column) for column in table.header])
    writer.writerows([csv_value(value) for value in row] for row in table.rows)
    return buffer.getvalue()


def write_zip(tables: List[Table], readme: str, name_for: Callable[[str, str], str]) -> bytes:
    """Returns zip bytes; name_for(table_name, extension) gives each inner file name."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name_for("README", "txt"), readme)
        for table in tables:
            archive.writestr(name_for(table.name, "csv"), table_to_csv(table))
    return buffer.getvalue()


def needs_truncation(tables: List[Table]) -> bool:
    return any(
        isinstance(value, str) and len(value) > XLSX_CELL_LIMIT for table in tables for row in table.rows for value in row
    )


def xlsx_value(value: Any) -> Any:
    """Removes control characters Excel rejects, then truncates to the cell limit."""
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub("", value)
    if isinstance(value, str) and len(value) > XLSX_CELL_LIMIT:
        return value[: XLSX_CELL_LIMIT - len(TRUNCATION_MARKER)] + TRUNCATION_MARKER
    return value


def write_xlsx(tables: List[Table], readme: str) -> bytes:
    """Returns xlsx bytes: a README sheet, then one sheet per table with a bold, frozen header."""
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font

    workbook = Workbook(write_only=True)
    header_font = Font(bold=True)

    def make_cell(sheet, value: Any, bold: bool = False):
        cell = WriteOnlyCell(sheet, value=xlsx_value(value))
        if isinstance(cell.value, str) and cell.value.startswith(FORMULA_PREFIXES):
            cell.data_type = "s"  # participant text must never be evaluated as a formula
        if bold:
            cell.font = header_font
        return cell

    readme_sheet = workbook.create_sheet("README")
    for line in readme.splitlines():
        readme_sheet.append([make_cell(readme_sheet, line)])

    for table in tables:
        sheet = workbook.create_sheet(table.name[:SHEET_NAME_LIMIT])
        sheet.freeze_panes = "A2"
        sheet.append([make_cell(sheet, column, bold=True) for column in table.header])
        for row in table.rows:
            sheet.append([make_cell(sheet, value) for value in row])

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
