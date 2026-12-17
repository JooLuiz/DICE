"""participant.finished means the participant reached the debrief page, not just a feed."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import DICE
from DICE import C_Feed, D_Debrief


def _player():
    return SimpleNamespace(participant=SimpleNamespace(finished=False))


class FinishedFlagTests(unittest.TestCase):
    def test_leaving_a_feed_does_not_mark_the_participant_finished(self):
        player = _player()
        with patch.object(DICE, "_step_config", return_value={}), patch.object(
            DICE, "assign_round_identity"
        ) as assign:
            C_Feed.before_next_page(player, timeout_happened=False)
        assign.assert_called_once_with(player, {})
        self.assertFalse(player.participant.finished)

    def test_reaching_the_debrief_marks_the_participant_finished(self):
        player = _player()
        with patch.object(DICE, "get_debrief_context", return_value={"ui": {}}) as context:
            result = D_Debrief.vars_for_template(player)
        self.assertEqual(result, {"ui": {}})
        context.assert_called_once_with(player)
        self.assertTrue(player.participant.finished)


if __name__ == "__main__":
    unittest.main()
