"""Tests that the researcher-facing create-session form covers every editable setting.

The form under _templates/otree/includes/session_form/ writes each field out by name, so a new
entry in SESSION_CONFIG_DEFAULTS would silently be missing from it. These tests make that a
deliberate choice: each editable setting is either rendered or listed in INTENTIONALLY_HIDDEN.
"""
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import settings
from session_config_steps import MAX_CONFIGURABLE_JOURNEY_STEPS
from session_field_help import FIELD_HELP, FIELD_LABELS

FORM_DIR = Path(__file__).resolve().parents[1].joinpath("_templates", "otree", "includes", "session_form")

# Settings the form leaves at their settings.py value on purpose.
INTENTIONALLY_HIDDEN = {
    "channel_type",  # chosen by the platform dropdown at the top of the form
    "max_journey_steps",  # the number of filled steps decides the journey length
    "default_return_strategy",  # stored but not used by any page yet
    "survey_link",  # legacy single-step fallback, replaced by journey steps
    "data_path",  # legacy single-step fallback, replaced by journey steps
    "real_world_currency_per_point",  # DICE does not use points
}

# The journey step fields are built by journey_steps.js from these suffixes.
STEP_SUFFIXES = (
    "feed_csv_url", "survey_link", "questionnaire_json", "questionnaire_title",
    "prefeed_title", "prefeed_message", "shuffle",
)


def _rendered_field_names():
    names = set()
    for template in FORM_DIR.glob("*.html"):
        names.update(re.findall(r"html_field_name\('([^']+)'\)", template.read_text(encoding="utf-8")))
    return names


def _editable_defaults():
    return {
        key for key, value in settings.SESSION_CONFIG_DEFAULTS.items()
        if isinstance(value, (bool, int, float, str))
    }


class SessionFormCoverageTests(unittest.TestCase):
    def test_every_editable_setting_is_rendered_or_intentionally_hidden(self):
        step_fields = {
            f"step_{n}_{suffix}"
            for n in range(1, MAX_CONFIGURABLE_JOURNEY_STEPS + 1)
            for suffix in STEP_SUFFIXES
        }
        covered = _rendered_field_names() | INTENTIONALLY_HIDDEN | step_fields
        self.assertEqual(sorted(_editable_defaults() - covered), [])

    def test_hidden_settings_still_exist(self):
        self.assertEqual(sorted(INTENTIONALLY_HIDDEN - set(settings.SESSION_CONFIG_DEFAULTS)), [])

    def test_sort_by_is_removed(self):
        self.assertNotIn("sort_by", settings.SESSION_CONFIG_DEFAULTS)
        self.assertNotIn("sort_by", FIELD_HELP)

    def test_every_label_names_a_real_field(self):
        # bridge_redirect_delay_seconds labels the seconds input that writes bridge_redirect_delay_ms.
        form_fields = {"label", "num_participants", "session_config", "bridge_redirect_delay_seconds"}
        unknown = set(FIELD_LABELS) - set(settings.SESSION_CONFIG_DEFAULTS) - form_fields
        self.assertEqual(sorted(unknown), [])

    def test_every_rendered_setting_has_a_label(self):
        self.assertEqual(sorted(_rendered_field_names() - set(FIELD_LABELS)), [])

    def test_unshown_booleans_are_posted_as_hidden_inputs(self):
        # oTree saves a missing boolean as False, so platform-specific booleans need a fallback.
        feed_display = FORM_DIR.joinpath("FeedDisplay.html").read_text(encoding="utf-8")
        for field in ("topics", "show_cta"):
            self.assertIn(
                f'<input type="hidden" name="{{{{ config.html_field_name(\'{field}\') }}}}"',
                feed_display,
            )

    def test_journey_slot_count_matches_the_step_limit(self):
        # journey_steps.js uses the number of .journey-initial spans as its step limit.
        journey = FORM_DIR.joinpath("JourneySteps.html").read_text(encoding="utf-8")
        self.assertEqual(journey.count("<span data-feed="), MAX_CONFIGURABLE_JOURNEY_STEPS)
        for n in range(1, MAX_CONFIGURABLE_JOURNEY_STEPS + 1):
            self.assertIn(f"config.step_{n}_feed_csv_url", journey)
        self.assertIn(f"up to {MAX_CONFIGURABLE_JOURNEY_STEPS} steps", journey)

    def test_redirect_delay_seconds_accepts_any_value(self):
        # ms values such as 1250 or 45000 must not make the hidden-in-<details> input invalid.
        advanced = FORM_DIR.joinpath("Advanced.html").read_text(encoding="utf-8")
        seconds_input = re.search(r"<input[^>]*data-seconds-into[^>]*>", advanced).group(0)
        self.assertIn('step="any"', seconds_input)
        self.assertNotIn("max=", seconds_input)

    def test_custom_choice_and_unlisted_values_are_handled(self):
        recruitment = FORM_DIR.joinpath("Recruitment.html").read_text(encoding="utf-8")
        self.assertIn("data-custom-required-label=", recruitment)
        feed_display = FORM_DIR.joinpath("FeedDisplay.html").read_text(encoding="utf-8")
        self.assertEqual(feed_display.count("data-other-label="), feed_display.count("data-initial="))


class SessionFormContextTests(unittest.TestCase):
    def test_room_without_session_passes_help_and_labels(self):
        # The room page includes the same form, so it needs the same template variables.
        from otree.views import room as room_views

        view = object.__new__(room_views.RoomWithoutSession)
        view.request = SimpleNamespace(session={}, query_params={}, url_for=lambda name, **kw: f"/{name}")
        view.room = SimpleNamespace(
            get_participant_urls=lambda request: [],
            get_room_wide_url=lambda request: "/room/x",
        )
        with patch.object(room_views.AdminView, "get_context_data", lambda self, **kw: kw, create=True):
            context = room_views.RoomWithoutSession.get_context_data(view)

        self.assertEqual(context["field_labels"]["eMail"], "Contact email")
        self.assertIn("study_name", context["field_help"])


if __name__ == "__main__":
    unittest.main()
