"""Round feed preparation when participants in one round can be on different steps."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from DICE import feed_assignment
from DICE.feed_data import build_player_feed, uses_replies_view

STEPS = [
    {"step_id": "step_1", "data_path": "one.csv", "delimiter": "", "channel_type": "Insta"},
    {"step_id": "step_2", "data_path": "two.csv", "delimiter": "", "channel_type": "Insta"},
    {"step_id": "step_3", "data_path": "", "delimiter": "", "channel_type": "Insta"},  # questions only
]


def _feed(path):
    prefix = 100 if path == "one.csv" else 200
    return pd.DataFrame({
        "doc_id": [prefix + 1, prefix + 2, prefix + 3, prefix + 4],
        "condition": ["A", "A", "B", "B"],
        "sequence": [float("nan")] * 4,
    })


def _player(id_in_session, order, round_number):
    participant = SimpleNamespace(id_in_session=id_in_session, vars={"journey_step_order_index": order})
    return SimpleNamespace(
        participant=participant, round_number=round_number,
        feed_condition=None, feed_items_json=None, sequence=None,
    )


def _subsession(players, code="sess1"):
    return SimpleNamespace(
        get_players=lambda: players, session=SimpleNamespace(code=code), FEED=None, feed_conditions=None,
    )


class PrepareFeedsForRoundTests(unittest.TestCase):
    def setUp(self):
        feed_assignment._feed_cache.clear()
        self.addCleanup(feed_assignment._feed_cache.clear)
        self.reads = []

        def fake_read(path, delimiter):
            self.reads.append(path)
            return _feed(path)

        patches = [
            patch.object(feed_assignment, "read_feed", side_effect=fake_read),
            patch.object(feed_assignment, "preprocess_feed", side_effect=lambda dataframe, step_config: dataframe),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def test_each_player_gets_the_feed_of_their_own_step(self):
        players = [_player(1, [0, 1, 2], 1), _player(2, [1, 0, 2], 1)]
        feed_assignment.prepare_feeds_for_round(_subsession(players), STEPS)
        self.assertTrue(players[0].sequence.startswith("10"))
        self.assertTrue(players[1].sequence.startswith("20"))

    def test_condition_follows_the_participant_not_the_round(self):
        # Same as today's cycle over a round's players in id order, for every step.
        players = [_player(n, [0, 1, 2], 1) for n in (1, 2, 3)]
        feed_assignment.prepare_feeds_for_round(_subsession(players), STEPS)
        self.assertEqual([p.feed_condition for p in players], ["A", "B", "A"])

        moved = _player(2, [1, 0, 2], 2)  # participant 2 sees step_1 in round 2
        feed_assignment.prepare_feeds_for_round(_subsession([moved]), STEPS)
        self.assertEqual(moved.feed_condition, "B")
        self.assertEqual(sorted(moved.sequence.split(", ")), ["103", "104"])

    def test_each_feed_is_read_once_per_session(self):
        for round_number in (1, 2):
            players = [_player(1, [0, 1, 2], round_number), _player(2, [1, 0, 2], round_number)]
            feed_assignment.prepare_feeds_for_round(_subsession(players), STEPS)
        self.assertEqual(sorted(self.reads), ["one.csv", "two.csv"])

    def test_clearing_the_cache_reads_the_feed_again(self):
        players = [_player(1, [0, 1, 2], 1)]
        feed_assignment.prepare_feeds_for_round(_subsession(players), STEPS)
        feed_assignment.clear_feed_cache("sess1")
        self.assertNotIn("sess1", feed_assignment._feed_cache)
        feed_assignment.prepare_feeds_for_round(_subsession(players), STEPS)
        self.assertEqual(self.reads, ["one.csv", "one.csv"])

    def test_sessions_created_together_keep_their_own_feeds(self):
        # Interleaved creation: clearing or filling one session never touches the other's feeds.
        feed_assignment.prepare_feeds_for_round(_subsession([_player(1, [0, 1, 2], 1)], "a"), STEPS)
        feed_assignment.prepare_feeds_for_round(_subsession([_player(1, [1, 0, 2], 1)], "b"), STEPS)
        self.assertEqual(set(feed_assignment._feed_cache["a"]), {0})
        self.assertEqual(set(feed_assignment._feed_cache["b"]), {1})
        feed_assignment.clear_feed_cache("b")
        later = _player(1, [0, 1, 2], 1)
        feed_assignment.prepare_feeds_for_round(_subsession([later], "a"), STEPS)
        self.assertEqual(self.reads, ["one.csv", "two.csv"])  # "a" still cached
        self.assertTrue(later.sequence.startswith("10"))

    def test_players_on_a_step_without_feed_are_skipped(self):
        player = _player(1, [0, 1, 2], 3)
        subsession = _subsession([player])
        feed_assignment.prepare_feeds_for_round(subsession, STEPS)
        self.assertIsNone(player.feed_items_json)
        self.assertEqual(subsession.FEED, "")

    def test_round_level_fields_are_still_filled(self):
        subsession = _subsession([_player(1, [0, 1, 2], 1)])
        feed_assignment.prepare_feeds_for_round(subsession, STEPS)
        self.assertEqual(subsession.FEED, "DICE/T_Feed_Insta.html")
        self.assertEqual(subsession.feed_conditions, "A, B")


class CommentedPostValidationTests(unittest.TestCase):
    def setUp(self):
        feed_assignment._feed_cache.clear()
        self.addCleanup(feed_assignment._feed_cache.clear)

    def _prepare(self, feed):
        with patch.object(feed_assignment, "read_feed", return_value=feed), patch.object(
            feed_assignment, "preprocess_feed", side_effect=lambda dataframe, step_config: dataframe
        ):
            subsession = _subsession([_player(1, [0, 1, 2], 1)])
            feed_assignment.prepare_feeds_for_round(subsession, STEPS)

    def test_two_commented_posts_in_one_condition_are_rejected(self):
        feed = pd.DataFrame({
            "doc_id": [1, 2, 3, 4],
            "condition": ["A", "A", "B", "B"],
            "commented_post": ["1", 1.0, 1, ""],
            "sequence": [float("nan")] * 4,
        })
        with self.assertRaises(ValueError) as raised:
            self._prepare(feed)
        message = str(raised.exception)
        self.assertIn("step_1", message)
        self.assertIn("condition 'A' has 2 posts", message)
        self.assertNotIn("'B'", message)

    def test_one_commented_post_per_condition_is_accepted(self):
        feed = pd.DataFrame({
            "doc_id": [1, 2, 3, 4],
            "condition": ["A", "A", "B", "B"],
            "commented_post": [1, 0, 0, 1],
            "sequence": [float("nan")] * 4,
        })
        self._prepare(feed)  # no error

    def test_feed_without_conditions_is_checked_as_a_whole(self):
        feed = pd.DataFrame({"doc_id": [1, 2], "commented_post": [1, 1], "sequence": [float("nan")] * 2})
        with self.assertRaisesRegex(ValueError, "the feed has 2 posts"):
            self._prepare(feed)


class RepliesViewTests(unittest.TestCase):
    def test_text_commented_post_is_read_the_same_everywhere(self):
        feed = pd.DataFrame({
            "doc_id": [1, 2, 3],
            "commented_post": ["0", "1", ""],
            "sequence": [float("nan")] * 3,
        })
        player = SimpleNamespace(feed_condition=None, feed_items_json=None, sequence=None)
        self.assertTrue(build_player_feed(feed, None, player))
        items = json.loads(player.feed_items_json)
        self.assertEqual(items["0"]["doc_id"], 2)  # the commented post is pinned to the top
        self.assertTrue(uses_replies_view(items))

    def test_exactly_one_commented_post_uses_the_replies_view(self):
        items = json.loads(json.dumps({"0": {"commented_post": 1}, "1": {"commented_post": 0}}))
        self.assertTrue(uses_replies_view(items))

    def test_no_or_several_commented_posts_use_the_normal_view(self):
        self.assertFalse(uses_replies_view({"0": {"commented_post": 0}}))
        self.assertFalse(uses_replies_view({"0": {"commented_post": 1}, "1": {"commented_post": 1.0}}))


if __name__ == "__main__":
    unittest.main()
