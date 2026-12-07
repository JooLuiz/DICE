"""Google Drive image links are rewritten to direct image URLs."""
import math
import unittest

from DICE.feed_media import to_direct_image_url

FILE_ID = "1XII1gRtQKmIr9T8DScrFLK68C9t_jhhe"
DIRECT = f"https://lh3.googleusercontent.com/d/{FILE_ID}"


class ToDirectImageUrlTests(unittest.TestCase):
    def test_share_link(self):
        url = f"https://drive.google.com/file/d/{FILE_ID}/view?usp=sharing"
        self.assertEqual(to_direct_image_url(url), DIRECT)

    def test_open_and_uc_links(self):
        for url in (
            f"https://drive.google.com/open?id={FILE_ID}",
            f"https://drive.google.com/uc?export=view&id={FILE_ID}",
        ):
            self.assertEqual(to_direct_image_url(url), DIRECT)

    def test_other_urls_unchanged(self):
        for url in (
            "https://raw.githubusercontent.com/org/repo/main/img.png",
            f"https://docs.google.com/document/d/{FILE_ID}/edit",
            f"https://docs.google.com/spreadsheets/d/{FILE_ID}/edit",
            f"https://drive.google.com/file/d/{FILE_ID}/view?resourcekey=0-abc",
        ):
            self.assertEqual(to_direct_image_url(url), url)

    def test_docs_uc_link(self):
        self.assertEqual(to_direct_image_url(f"https://docs.google.com/uc?export=view&id={FILE_ID}"), DIRECT)

    def test_non_url_values_unchanged(self):
        self.assertEqual(to_direct_image_url(""), "")
        self.assertEqual(to_direct_image_url("nan"), "nan")
        self.assertTrue(math.isnan(to_direct_image_url(float("nan"))))


if __name__ == "__main__":
    unittest.main()
