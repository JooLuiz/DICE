"""Questionnaire question validation."""
import unittest

from DICE.questionnaire_schema import normalize_questionnaire_questions


def open_question(question_id):
    return {"question_id": question_id, "prompt": "Why?", "question_type": "open_text"}


class DuplicateQuestionIdTests(unittest.TestCase):
    def test_rejects_repeated_id_within_a_step(self):
        with self.assertRaisesRegex(ValueError, "step_1.*q1"):
            normalize_questionnaire_questions([open_question("q1"), open_question("q1")], step_id="step_1")

    def test_allows_same_id_in_different_steps(self):
        first = normalize_questionnaire_questions([open_question("q1")], step_id="step_1")
        second = normalize_questionnaire_questions([open_question("q1")], step_id="step_2")
        self.assertEqual((first[0]["question_id"], second[0]["question_id"]), ("q1", "q1"))

    def test_default_ids_stay_unique(self):
        questions = normalize_questionnaire_questions([open_question(None), open_question(None)], step_id="step_1")
        self.assertEqual([question["question_id"] for question in questions], ["step_1_q1", "step_1_q2"])


if __name__ == "__main__":
    unittest.main()
