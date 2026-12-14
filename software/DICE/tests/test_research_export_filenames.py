"""File names for session exports."""
import unittest

from DICE.research_export.filenames import export_base_name, inner_file_name, slugify


class SlugifyTests(unittest.TestCase):
    def test_strips_accents_and_punctuation(self):
        self.assertEqual(slugify("Pesquisa Ação: Instagram 1!"), "pesquisa-acao-instagram-1")

    def test_empty_values(self):
        self.assertEqual(slugify(None), "")
        self.assertEqual(slugify("  ***  "), "")

    def test_limits_length(self):
        self.assertLessEqual(len(slugify("a" * 80)), 50)


class ExportBaseNameTests(unittest.TestCase):
    def test_prefers_study_name(self):
        self.assertEqual(
            export_base_name("ab12cd", "2026-12-13", study_name="Estudo Feed", session_label="pilot"),
            "estudo-feed_ab12cd_2026-12-13",
        )

    def test_falls_back_to_label_then_code_only(self):
        self.assertEqual(export_base_name("ab12cd", "2026-12-13", session_label="Pilot A"), "pilot-a_ab12cd_2026-12-13")
        self.assertEqual(export_base_name("ab12cd", "2026-12-13"), "ab12cd_2026-12-13")

    def test_inner_file_name(self):
        self.assertEqual(inner_file_name("ab12cd", "2026-12-13", "answers"), "ab12cd_2026-12-13_answers.csv")
        self.assertEqual(inner_file_name("ab12cd", "2026-12-13", "README", "txt"), "ab12cd_2026-12-13_README.txt")


if __name__ == "__main__":
    unittest.main()
