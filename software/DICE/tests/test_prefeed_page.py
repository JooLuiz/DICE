"""Optional pre-feed page: shown only before a feed whose step has pre-feed text."""
import unittest
from types import SimpleNamespace

from DICE.pages_prefeed import C_PreFeed


def _player(steps, round_number=1, language="en"):
    session = SimpleNamespace(
        config={"language": language},
        vars={"journey_steps_resolved": steps},
    )
    participant = SimpleNamespace(vars={})  # no stored step order: listed order
    return SimpleNamespace(session=session, round_number=round_number, participant=participant)


def _feed_step(**extra):
    step = {"step_id": "step_1", "data_path": "https://example.org/feed.csv"}
    step.update(extra)
    return step


class PreFeedDisplayTests(unittest.TestCase):
    def test_shown_when_feed_step_has_a_title(self):
        player = _player([_feed_step(prefeed_title="Get ready")])
        self.assertTrue(C_PreFeed.is_displayed(player))

    def test_shown_when_feed_step_has_only_a_message(self):
        player = _player([_feed_step(prefeed_message="<p>Scroll as usual.</p>")])
        self.assertTrue(C_PreFeed.is_displayed(player))

    def test_hidden_when_both_fields_are_blank(self):
        # Optional feature: an unconfigured step goes straight to the feed, as before.
        player = _player([_feed_step(prefeed_title="  ", prefeed_message="")])
        self.assertFalse(C_PreFeed.is_displayed(player))

    def test_hidden_for_sessions_resolved_before_the_feature(self):
        # Older sessions cached their steps without the prefeed keys.
        self.assertFalse(C_PreFeed.is_displayed(_player([_feed_step()])))

    def test_hidden_for_a_step_without_a_feed(self):
        step = {"step_id": "step_1", "data_path": "", "prefeed_title": "Get ready"}
        self.assertFalse(C_PreFeed.is_displayed(_player([step])))

    def test_hidden_for_an_inactive_round(self):
        player = _player([_feed_step(prefeed_title="Get ready")], round_number=2)
        self.assertFalse(C_PreFeed.is_displayed(player))

    def test_each_step_uses_its_own_text(self):
        steps = [
            _feed_step(prefeed_title="First"),
            _feed_step(step_id="step_2", prefeed_title=""),
        ]
        self.assertTrue(C_PreFeed.is_displayed(_player(steps, round_number=1)))
        self.assertFalse(C_PreFeed.is_displayed(_player(steps, round_number=2)))


class PreFeedTemplateVarsTests(unittest.TestCase):
    def test_passes_text_and_language_start_button(self):
        player = _player(
            [_feed_step(prefeed_title=" Get ready ", prefeed_message="<p>Hi</p>")],
            language="pt-br",
        )
        context = C_PreFeed.vars_for_template(player)
        self.assertEqual(context["prefeed_title"], "Get ready")
        self.assertEqual(context["prefeed_message"], "<p>Hi</p>")
        self.assertEqual(context["ui"]["intro_start"], "Começar")


if __name__ == "__main__":
    unittest.main()
