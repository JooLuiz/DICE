"""Per-participant step order: fixed steps stay put, shuffled steps swap among themselves."""
import itertools
import random
import unittest
from types import SimpleNamespace

from DICE.journey_config import resolve_journey_steps
from DICE.step_order import (
    ONE_SHUFFLED_STEP_MESSAGE,
    assign_step_orders,
    draw_step_order,
    step_config_for_player,
    step_order_label,
    validate_shuffle_selection,
)
from session_config_steps import build_steps_from_numbered_fields, parse_flag


def _steps(*shuffle_flags):
    return [{"step_id": f"step_{n}", "shuffle": flag} for n, flag in enumerate(shuffle_flags, start=1)]


def _player(round_number=1, participant=None):
    return SimpleNamespace(round_number=round_number, participant=participant or SimpleNamespace(vars={}))


class DrawStepOrderTests(unittest.TestCase):
    def test_without_shuffled_steps_the_order_is_as_listed(self):
        self.assertEqual(draw_step_order(_steps(False, False, False)), [0, 1, 2])

    def test_fixed_steps_never_move(self):
        steps = _steps(False, True, False, True, True)
        rng = random.Random(7)
        for _ in range(200):
            order = draw_step_order(steps, rng=rng)
            self.assertEqual(order[0], 0)
            self.assertEqual(order[2], 2)
            self.assertEqual(sorted(order[i] for i in (1, 3, 4)), [1, 3, 4])

    def test_every_arrangement_of_shuffled_steps_can_occur(self):
        # Like the posts without a fixed sequence: uniform over all arrangements.
        steps = _steps(False, True, True, True)
        rng = random.Random(1)
        seen = {tuple(draw_step_order(steps, rng=rng)) for _ in range(500)}
        expected = {(0,) + perm for perm in itertools.permutations((1, 2, 3))}
        self.assertEqual(seen, expected)


class ShuffleSelectionTests(unittest.TestCase):
    def test_exactly_one_shuffled_step_is_rejected(self):
        with self.assertRaises(ValueError) as raised:
            validate_shuffle_selection(_steps(False, True, False))
        self.assertEqual(str(raised.exception), ONE_SHUFFLED_STEP_MESSAGE)

    def test_none_or_two_shuffled_steps_are_accepted(self):
        validate_shuffle_selection(_steps(False, False))
        validate_shuffle_selection(_steps(True, True))

    def test_resolving_the_session_rejects_one_shuffled_step(self):
        config = {"journey_steps": [{"data_path": "a.csv", "shuffle": True}, {"data_path": "b.csv"}]}
        with self.assertRaises(ValueError):
            resolve_journey_steps(config, max_supported_steps=6)

    def test_shuffle_defaults_to_false(self):
        steps = resolve_journey_steps({"journey_steps": [{"data_path": "a.csv"}]}, max_supported_steps=6)
        self.assertIs(steps[0]["shuffle"], False)

    def test_numbered_fields_carry_the_checkbox(self):
        steps = build_steps_from_numbered_fields({
            "step_1_feed_csv_url": "a.csv",
            "step_2_feed_csv_url": "b.csv", "step_2_shuffle": True,
            "step_3_feed_csv_url": "c.csv", "step_3_shuffle": True,
        })
        self.assertEqual([step["shuffle"] for step in steps], [False, True, True])

    def test_checkbox_alone_does_not_create_a_step(self):
        self.assertEqual(build_steps_from_numbered_fields({"step_1_shuffle": True}), [])


class ParseFlagTests(unittest.TestCase):
    def test_false_values(self):
        for value in ("false", "False", "0", "", "  ", "no", None, False, 0):
            self.assertIs(parse_flag(value), False, value)

    def test_true_values(self):
        for value in ("True", " yes ", "1", "on", True, 1):
            self.assertIs(parse_flag(value), True, value)

    def test_text_false_does_not_shuffle_or_get_rejected(self):
        config = {"journey_steps": [{"data_path": "a.csv", "shuffle": "false"}, {"data_path": "b.csv"}]}
        steps = resolve_journey_steps(config, max_supported_steps=6)
        self.assertEqual([step["shuffle"] for step in steps], [False, False])


class AssignAndLookupTests(unittest.TestCase):
    def test_each_participant_gets_an_order_and_a_label(self):
        steps = _steps(False, True, True)
        players = [_player(), _player()]
        assign_step_orders(players, steps, rng=random.Random(3))
        for player in players:
            order = player.participant.vars["journey_step_order_index"]
            self.assertEqual(order[0], 0)
            label = step_order_label(player.participant)
            self.assertEqual(label, ", ".join(f"step_{i + 1}" for i in order))

    def test_round_uses_the_participant_order(self):
        steps = _steps(False, True, True)
        participant = SimpleNamespace(vars={"journey_step_order_index": [0, 2, 1]})
        self.assertEqual(step_config_for_player(_player(2, participant), steps)["step_id"], "step_3")
        self.assertEqual(step_config_for_player(_player(3, participant), steps)["step_id"], "step_2")

    def test_without_a_stored_order_the_listed_order_is_used(self):
        # Sessions created before step shuffling existed.
        steps = _steps(False, False)
        self.assertEqual(step_config_for_player(_player(2), steps)["step_id"], "step_2")
        self.assertEqual(step_order_label(SimpleNamespace(vars={})), "")

    def test_rounds_past_the_last_step_have_no_step(self):
        self.assertIsNone(step_config_for_player(_player(3), _steps(False, False)))


if __name__ == "__main__":
    unittest.main()
