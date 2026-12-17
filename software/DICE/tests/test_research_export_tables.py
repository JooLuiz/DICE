"""Researcher export tables built from plain session data (no database)."""
import json
import unittest

from DICE.research_export import build_tables
from DICE.research_export.parsing import summarize_scroll_sequence
from DICE.research_export.tables_answers import build_answers_table
from DICE.research_export.tables_interactions import build_interactions_table
from DICE.research_export.tables_posts import build_posts_table

STEPS = [
    {
        "step_id": "step_1",
        "channel_type": "Insta",
        "questionnaire_mode": "internal",
        "questionnaire_questions": [
            {"question_id": "q_gender", "prompt": "Gender", "question_type": "single_choice",
             "options": [{"value": "f", "label": "Feminino"}, {"value": "m", "label": "Masculino"}]},
            {"question_id": "q_cats", "prompt": "Categories", "question_type": "multiple_choice",
             "options": [{"value": "a", "label": "Cat A"}, {"value": "b", "label": "Cat B"}]},
            {"question_id": "q_like", "prompt": "Liking", "question_type": "likert",
             "options": [{"value": str(v), "label": str(v)} for v in range(1, 6)]},
            {"question_id": "q_open", "prompt": "Comments", "question_type": "open_text", "options": []},
        ],
    },
]

FEED = {"0": {"doc_id": 206, "username": "ana", "sponsored": False},
        "1": {"doc_id": 202, "username": "bia", "sponsored": True}}


def make_player(code="p1", **overrides):
    player = {
        "participant_code": code, "participant_label": "", "participant_id_in_session": 1, "round_number": 1,
        "step_id": "step_1", "feed_condition": "A", "sequence": "206, 202",
        "scroll_sequence": "is-i206-i206-i202",
        "viewport_data": json.dumps([{"doc_id": 206, "duration": 2.5}, {"doc_id": 202, "duration": 0.4}]),
        "rowheight_data": json.dumps([{"doc_id": 206, "height": 211}]),
        "likes_data": json.dumps([{"doc_id": 206, "liked": True}, {"doc_id": 202, "liked": False}]),
        "replies_data": json.dumps([{"doc_id": 206, "reply": "ameiii", "hasReply": True}]),
        "reposts_data": "not json",
        "promoted_post_clicks": json.dumps([{"doc_id": 202, "clicked": True}]),
        "feed_items_json": json.dumps(FEED),
        "questionnaire_answers_json": "",
    }
    player.update(overrides)
    return player


class ScrollSummaryTests(unittest.TestCase):
    def test_feed_and_stories_formats(self):
        self.assertEqual(summarize_scroll_sequence("is-i206-i206-i202"), {"206": (1, 2, 0), "202": (2, 1, 0)})
        self.assertEqual(summarize_scroll_sequence("5,3"), {"5": (1, 1, 0), "3": (2, 1, 0)})
        self.assertEqual(summarize_scroll_sequence(None), {})

    def test_ignores_banner_events_and_counts_link_clicks(self):
        summary = summarize_scroll_sequence("is-ibr-cta-i206-c206-cbr-i999-i202", doc_ids=["206", "202"])
        self.assertEqual(summary, {"206": (1, 1, 1), "202": (2, 1, 0)})


STEPS_INDEX = {"step_1": STEPS[0]}


def interaction_rows(players, steps=None):
    table = build_interactions_table(players, steps or STEPS_INDEX)
    return [dict(zip(table.header, row)) for row in table.rows]


class InteractionsTableTests(unittest.TestCase):
    def test_sums_dwell_over_repeat_visits(self):
        viewport = json.dumps([{"doc_id": 206, "duration": 2.1}, {"doc_id": 202, "duration": 1}, {"doc_id": 206, "duration": 15.0}])
        rows = interaction_rows([make_player(viewport_data=viewport)])
        self.assertEqual([row["dwell_seconds"] for row in rows], [17.1, 1])

    def test_float_doc_ids_in_sequence_match_tracking(self):
        rows = interaction_rows([make_player(sequence="206.0, 202.0")])
        self.assertEqual([(row["doc_id"], row["position_shown"]) for row in rows], [(206, 1), (202, 2)])
        self.assertEqual(rows[0]["liked"], 1)

    def test_stories_steps_leave_scroll_summary_empty(self):
        stories = {"step_1": dict(STEPS[0], channel_type="Stories")}
        rows = interaction_rows([make_player(scroll_sequence="206,202")], stories)
        self.assertEqual(
            {(row["first_seen_order"], row["times_in_scroll_sequence"], row["link_clicks"]) for row in rows},
            {("", "", "")},
        )

    def test_scroll_columns_skip_banner_events(self):
        rows = interaction_rows([make_player(scroll_sequence="is-ibr-cta-i206-c206-i202")])
        self.assertEqual(
            [(row["first_seen_order"], row["times_in_scroll_sequence"], row["link_clicks"]) for row in rows],
            [(1, 1, 1), (2, 1, 0)],
        )

    def test_merges_tracking_lists_by_doc_id(self):
        table = build_interactions_table([make_player()], STEPS_INDEX)
        rows = [dict(zip(table.header, row)) for row in table.rows]
        self.assertEqual([row["doc_id"] for row in rows], [206, 202])
        first, second = rows
        self.assertEqual((first["dwell_seconds"], first["row_height_px"], first["liked"]), (2.5, 211, 1))
        self.assertEqual((first["replied"], first["reply_text"]), (1, "ameiii"))
        self.assertEqual((first["reposted"], first["first_seen_order"], first["times_in_scroll_sequence"]), ("", 1, 2))
        self.assertEqual((second["is_promoted"], second["promoted_clicked"], second["row_height_px"]), (1, 1, ""))

    def test_missing_tracking_data_does_not_crash(self):
        player = make_player(sequence="", viewport_data=None, likes_data=None, feed_items_json=None,
                             replies_data=None, promoted_post_clicks=None, scroll_sequence=None)
        self.assertEqual(build_interactions_table([player], STEPS_INDEX).rows, [])


class AnswersTableTests(unittest.TestCase):
    def test_wide_answers_with_labels_and_option_flags(self):
        responses = [
            {"participant_code": "p1", "step_id": "step_1", "question_id": "q_gender", "question_type": "single_choice", "answer_value": "f"},
            {"participant_code": "p1", "step_id": "step_1", "question_id": "q_cats", "question_type": "multiple_choice", "answer_value": '["a", "b"]'},
            {"participant_code": "p1", "step_id": "step_1", "question_id": "q_like", "question_type": "likert", "answer_value": "4"},
            {"participant_code": "p1", "step_id": "step_1", "question_id": "q_open", "question_type": "open_text", "answer_value": "ok"},
        ]
        participants = [{"code": "p1", "label": ""}, {"code": "p2", "label": "x"}]
        table = build_answers_table(participants, [], responses, STEPS)
        self.assertEqual(table.header, ["participant_code", "participant_label", "q_gender", "q_cats",
                                        "q_cats__a", "q_cats__b", "q_like", "q_open"])
        self.assertEqual(table.rows[0], ["p1", "", "Feminino", "Cat A; Cat B", 1, 1, 4, "ok"])
        self.assertEqual(table.rows[1], ["p2", "x", "", "", "", "", "", ""])

    def test_falls_back_to_player_answers_json(self):
        player = make_player(questionnaire_answers_json=json.dumps({"q_cats": ["b"], "q_gender": "m"}))
        table = build_answers_table([{"code": "p1", "label": ""}], [player], [], STEPS)
        self.assertEqual(table.rows[0][2:6], ["Masculino", "Cat B", 0, 1])


class PostsTableTests(unittest.TestCase):
    def test_deduplicates_by_step_condition_and_doc(self):
        players = [make_player("p1"), make_player("p2", participant_id_in_session=2)]
        table = build_posts_table(players)
        self.assertEqual(table.header, ["step_id", "feed_condition", "doc_id", "username", "sponsored"])
        self.assertEqual(table.rows, [["step_1", "A", 206, "ana", 0], ["step_1", "A", 202, "bia", 1]])

    def test_shuffled_steps_follow_the_configured_order(self):
        # p1 saw step_3 before step_2; rows still list step_2 first, whoever is read first.
        feed2 = json.dumps({"0": {"doc_id": 2}})
        feed3 = json.dumps({"0": {"doc_id": 3}})
        players = [
            make_player("p1", step_id="step_3", round_number=1, feed_items_json=feed3),
            make_player("p1", step_id="step_2", round_number=2, feed_items_json=feed2),
            make_player("p2", participant_id_in_session=2, step_id="step_2", round_number=1, feed_items_json=feed2),
            make_player("p2", participant_id_in_session=2, step_id="step_3", round_number=2, feed_items_json=feed3),
        ]
        table = build_posts_table(players, ["step_1", "step_2", "step_3"])
        self.assertEqual([row[0] for row in table.rows], ["step_2", "step_3"])

    def test_without_step_ids_rows_follow_the_round(self):
        players = [
            make_player("p1", step_id="step_3", round_number=1, feed_items_json=json.dumps({"0": {"doc_id": 3}})),
            make_player("p1", step_id="step_2", round_number=2, feed_items_json=json.dumps({"0": {"doc_id": 2}})),
        ]
        self.assertEqual([row[0] for row in build_posts_table(players).rows], ["step_3", "step_2"])

    def test_leaves_out_per_participant_and_render_columns(self):
        feed = {"0": {"doc_id": 206, "username": "ana", "sequence": 3, "color_class": "p2", "formatted_datetime": "x"}}
        table = build_posts_table([make_player(feed_items_json=json.dumps(feed))])
        self.assertEqual(table.header, ["step_id", "feed_condition", "doc_id", "username"])


class BuildTablesTests(unittest.TestCase):
    def test_builds_all_tables_without_json_cells(self):
        data = {
            "session": {"code": "ab12cd", "label": "", "study_name": "Estudo"},
            "steps": STEPS,
            "participants": [{"code": "p1", "label": "", "id_in_session": 1, "time_started_utc": "",
                              "finished": True, "current_page": "D_Debrief", "completed_steps": ["step_1"]}],
            "players": [make_player(device_type="Desktop", touch_capability=False, screen_resolution="1536x864")],
            "responses": [],
        }
        tables = build_tables(data)
        self.assertEqual([table.name for table in tables],
                         ["participants", "steps", "interactions", "answers", "posts", "codebook"])
        for table in tables:
            for row in table.rows:
                self.assertEqual(len(row), len(table.header), table.name)
                self.assertFalse(any(isinstance(value, str) and value.startswith(("[{", '{"')) for value in row))


class StepOrderColumnTests(unittest.TestCase):
    def test_participants_table_ends_with_the_step_order(self):
        from DICE.research_export.tables_core import build_participants_table

        participants = [{"code": "p1", "label": "", "id_in_session": 1, "time_started_utc": "",
                         "finished": True, "current_page": "", "completed_steps": [],
                         "step_order": "step_1, step_3, step_2"}]
        table = build_participants_table(participants, [])
        self.assertEqual(table.header[-1], "step_order")
        self.assertEqual(table.rows[0][-1], "step_1, step_3, step_2")
        self.assertEqual(table.header[:-1][-1], "steps_completed")  # existing columns unchanged


if __name__ == "__main__":
    unittest.main()
