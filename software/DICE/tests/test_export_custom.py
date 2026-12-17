"""oTree custom export: step_order is appended as the last column of every row."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from DICE import export_custom


def _player():
    participant = SimpleNamespace(code="p1", label="", vars={"journey_step_order": "step_1, step_3, step_2"})
    return SimpleNamespace(
        participant=participant, session=SimpleNamespace(code="s1"), round_number=1, id_in_group=1,
        feed_condition="A", sequence="1, 2", scroll_sequence="", viewport_data="", likes_data="",
        replies_data="", reposts_data="", promoted_post_clicks="", step_id="step_1",
        questionnaire_completion_mode="", callback_valid=None,
    )


class CustomExportTests(unittest.TestCase):
    def test_step_order_is_the_last_column_of_every_row(self):
        response_row = ["questionnaire_response", "q1", "Prompt", "open_text", "hi"]
        with patch.object(export_custom, "is_active_round", return_value=True), \
                patch.object(export_custom, "questionnaire_response_export_rows", return_value=[response_row]):
            rows = list(export_custom.custom_export([_player()]))
        header, feed_row, answer_row = rows
        self.assertEqual(header[-1], "step_order")
        self.assertEqual(header[-2], "answer_value")  # existing columns unchanged
        for row in (feed_row, answer_row):
            self.assertEqual(len(row), len(header))
            self.assertEqual(row[-1], "step_1, step_3, step_2")
        self.assertEqual(answer_row[-6:-1], response_row)


if __name__ == "__main__":
    unittest.main()
