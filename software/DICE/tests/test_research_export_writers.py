"""Zip and xlsx writers for the researcher export."""
import io
import unittest
import zipfile

from openpyxl import load_workbook

from DICE.research_export.table import Table
from DICE.research_export.writers import TRUNCATION_MARKER, XLSX_CELL_LIMIT, csv_value, write_xlsx, write_zip

TABLES = [
    Table("answers", ["participant_code", "q_open"], [["p1", "=HYPERLINK(\"x\")"], ["p2", "Ação"]]),
    Table("steps", ["participant_code", "scroll_sequence_raw"], [["p1", "x" * (XLSX_CELL_LIMIT + 10)]]),
]


class ZipWriterTests(unittest.TestCase):
    def test_contains_named_csvs_with_bom(self):
        content = write_zip(TABLES, "readme\n", lambda name, ext: f"ab12cd_2026-12-13_{name}.{ext}")
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            self.assertEqual(
                archive.namelist(),
                ["ab12cd_2026-12-13_README.txt", "ab12cd_2026-12-13_answers.csv", "ab12cd_2026-12-13_steps.csv"],
            )
            answers = archive.read("ab12cd_2026-12-13_answers.csv").decode("utf-8")
        self.assertTrue(answers.startswith("﻿participant_code,q_open"))
        self.assertIn("Ação", answers)
        self.assertIn("'=HYPERLINK", answers)

    def test_csv_value_neutralizes_formulas_only_for_text(self):
        self.assertEqual(csv_value("=1+1"), "'=1+1")
        self.assertEqual(csv_value("@SUM(A1)"), "'@SUM(A1)")
        self.assertEqual(csv_value(-3), -3)
        self.assertEqual(csv_value("ok"), "ok")


class XlsxWriterTests(unittest.TestCase):
    def test_sheets_truncation_and_formula_safety(self):
        workbook = load_workbook(io.BytesIO(write_xlsx(TABLES, "line 1\nline 2\n")))
        self.assertEqual(workbook.sheetnames, ["README", "answers", "steps"])
        self.assertEqual(workbook["README"]["A2"].value, "line 2")

        formula_cell = workbook["answers"]["B2"]
        self.assertEqual(formula_cell.data_type, "s")
        self.assertEqual(formula_cell.value, "=HYPERLINK(\"x\")")
        self.assertEqual(workbook["answers"]["B3"].value, "Ação")

        long_value = workbook["steps"]["B2"].value
        self.assertEqual(len(long_value), XLSX_CELL_LIMIT)
        self.assertTrue(long_value.endswith(TRUNCATION_MARKER))
        self.assertEqual(workbook["steps"].freeze_panes, "A2")

    def test_strips_control_characters(self):
        tables = [Table("answers", ["q_open"], [["a\x0bb\x1f"]])]
        workbook = load_workbook(io.BytesIO(write_xlsx(tables, "readme\n")))
        self.assertEqual(workbook["answers"]["A2"].value, "ab")


if __name__ == "__main__":
    unittest.main()
