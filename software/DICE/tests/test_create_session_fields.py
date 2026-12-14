"""Tests how a create-session submission turns into changed session-config fields.

Covers otree.channels.consumers.modified_config_fields: a blank text field clears the value,
a blank number keeps it, and a missing field keeps its settings.py value.
"""
import unittest

from otree.channels.consumers import modified_config_fields


class _StubConfig(dict):
    def editable_fields(self):
        return [key for key in self if key != "name"]

    def html_field_name(self, field):
        return f"{self['name']}.{field}"


def _config():
    return _StubConfig(
        name="Twitter",
        search_term="@9GAG",
        dwell_threshold=75,
        participation_fee=0.0,
        topics=True,
    )


class ModifiedConfigFieldsTests(unittest.TestCase):
    def test_blank_text_field_clears_the_value(self):
        changed, errors = modified_config_fields(_config(), {"Twitter.search_term": "", "Twitter.topics": "1"})
        self.assertEqual(errors, {})
        self.assertEqual(changed, {"search_term": ""})

    def test_missing_text_field_keeps_the_value(self):
        changed, errors = modified_config_fields(_config(), {"Twitter.topics": "1"})
        self.assertEqual((changed, errors), ({}, {}))

    def test_blank_number_keeps_the_value(self):
        form = {"Twitter.dwell_threshold": "", "Twitter.participation_fee": "", "Twitter.topics": "1"}
        changed, errors = modified_config_fields(_config(), form)
        self.assertEqual((changed, errors), ({}, {}))

    def test_numbers_are_converted(self):
        form = {"Twitter.dwell_threshold": "60.0", "Twitter.participation_fee": "2.5", "Twitter.topics": "1"}
        changed, _ = modified_config_fields(_config(), form)
        self.assertEqual(changed, {"dwell_threshold": 60, "participation_fee": 2.5})

    def test_non_number_is_a_field_error(self):
        changed, errors = modified_config_fields(_config(), {"Twitter.dwell_threshold": "ten"})
        self.assertEqual(changed, {})
        self.assertEqual(errors, {"dwell_threshold": ["Must be a number"]})

    def test_missing_boolean_becomes_false(self):
        changed, _ = modified_config_fields(_config(), {})
        self.assertEqual(changed, {"topics": False})


if __name__ == "__main__":
    unittest.main()
