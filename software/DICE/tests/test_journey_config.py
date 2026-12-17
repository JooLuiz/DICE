"""Journey-step title normalization and numbered session-form fields."""
import unittest

from DICE.journey_config import resolve_journey_steps
from session_config_steps import build_steps_from_numbered_fields


def _internal_question():
    return [{"question_type": "open_text", "prompt": "Thoughts?"}]


class JourneyTitleNormalizationTests(unittest.TestCase):
    def test_blank_title_normalizes_to_an_empty_string(self):
        # The page resolver treats an empty title as "use the session language default".
        steps = resolve_journey_steps(
            {
                "journey_steps": [
                    {
                        "step_id": "step_1",
                        "questionnaire_mode": "internal",
                        "questionnaire_questions": _internal_question(),
                    }
                ],
            },
            max_supported_steps=6,
        )
        self.assertEqual(steps[0]["questionnaire_title"], "")

    def test_configured_title_is_stripped(self):
        # Surrounding whitespace must not become part of the heading.
        steps = resolve_journey_steps(
            {
                "journey_steps": [
                    {
                        "questionnaire_mode": "internal",
                        "questionnaire_title": "  Feedback  ",
                        "questionnaire_questions": _internal_question(),
                    }
                ],
            },
            max_supported_steps=6,
        )
        self.assertEqual(steps[0]["questionnaire_title"], "Feedback")

    def test_prefeed_fields_default_to_blank_and_are_stripped(self):
        # Optional: a step without pre-feed text resolves to "" and shows no pre-feed page.
        steps = resolve_journey_steps(
            {
                "journey_steps": [
                    {"step_id": "step_1", "data_path": "a.csv"},
                    {"step_id": "step_2", "data_path": "b.csv", "prefeed_title": "  Next  "},
                ],
            },
            max_supported_steps=6,
        )
        self.assertEqual(steps[0]["prefeed_title"], "")
        self.assertEqual(steps[0]["prefeed_message"], "")
        self.assertEqual(steps[1]["prefeed_title"], "Next")


class NumberedFieldTitleTests(unittest.TestCase):
    def test_copies_title_onto_a_questionnaire_only_step(self):
        # The /sessions form stores the title beside the questions JSON, not inside it.
        steps = build_steps_from_numbered_fields(
            {
                "channel_type": "Insta",
                "step_1_questionnaire_json": '[{"question_type": "open_text", "prompt": "Hi"}]',
                "step_1_questionnaire_title": "Minha pesquisa",
            }
        )
        self.assertEqual(steps[0]["questionnaire_title"], "Minha pesquisa")
        self.assertEqual(steps[0]["questionnaire_mode"], "internal")

    def test_title_alone_does_not_create_a_step(self):
        # A heading without questions, a feed, or a survey link is an unused slot.
        steps = build_steps_from_numbered_fields(
            {"step_1_questionnaire_title": "Unused heading"}
        )
        self.assertEqual(steps, [])

    def test_copies_prefeed_text_onto_a_feed_step(self):
        steps = build_steps_from_numbered_fields(
            {
                "step_1_feed_csv_url": "https://example.org/feed.csv",
                "step_1_prefeed_title": "  Get ready  ",
                "step_1_prefeed_message": "<p>Scroll as usual.</p>",
            }
        )
        self.assertEqual(steps[0]["prefeed_title"], "Get ready")
        self.assertEqual(steps[0]["prefeed_message"], "<p>Scroll as usual.</p>")

    def test_prefeed_text_alone_does_not_create_a_step(self):
        steps = build_steps_from_numbered_fields(
            {"step_1_prefeed_title": "Get ready", "step_1_prefeed_message": "Hi"}
        )
        self.assertEqual(steps, [])

    def test_broken_questions_json_names_the_step_and_position(self):
        # The create-session page shows this message to the researcher as is.
        with self.assertRaises(ValueError) as raised:
            build_steps_from_numbered_fields(
                {"step_2_questionnaire_json": '[\n  {"prompt": "Hi"\n]'}
            )
        message = str(raised.exception)
        self.assertTrue(message.startswith("Step 2: the questions (JSON) could not be read"))
        self.assertIn("line 3", message)


class UniqueStepIdTests(unittest.TestCase):
    @staticmethod
    def _resolve(steps):
        return resolve_journey_steps({"journey_steps": steps}, max_supported_steps=6)

    def test_repeated_explicit_step_id_is_rejected(self):
        with self.assertRaises(ValueError) as raised:
            self._resolve([{"step_id": "a"}, {"step_id": "b"}, {"step_id": "a"}])
        self.assertIn("Step id 'a' is used by more than one step (steps 1, 3)", str(raised.exception))

    def test_explicit_id_colliding_with_a_default_id_is_rejected(self):
        # The second step has no id and defaults to step_2.
        with self.assertRaisesRegex(ValueError, "Step id 'step_2'"):
            self._resolve([{"step_id": "step_2"}, {}])

    def test_unique_step_ids_are_accepted(self):
        steps = self._resolve([{"step_id": "intro"}, {}, {"step_id": "outro"}])
        self.assertEqual([step["step_id"] for step in steps], ["intro", "step_2", "outro"])


if __name__ == "__main__":
    unittest.main()
