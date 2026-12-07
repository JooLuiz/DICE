"""Feed CSV reading: encoding fallback and delimiter detection."""
import gzip
import os
import tempfile
import unittest
from unittest import mock

from DICE.feed_data import read_feed

DESCRIPTION = "O maior reality gastronômico do mundo!"


class ReadFeedTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def _write(self, separator, encoding):
        text = f"username{separator}user_description\nmasterchefbr{separator}{DESCRIPTION}\n"
        return self._write_bytes(text.encode(encoding))

    def _write_bytes(self, raw):
        path = os.path.join(self._tmp.name, f"feed_{len(os.listdir(self._tmp.name))}.csv")
        with open(path, "wb") as feed_file:
            feed_file.write(raw)
        return path

    def test_explicit_tab_delimiter_is_not_dropped(self):
        raw = "username\tuser_description\nmasterchefbr\tdescrição, com vírgula; e ponto\n".encode("utf-8")
        dataframe = read_feed(path=self._write_bytes(raw), delimiter="\t")
        self.assertEqual(list(dataframe.columns), ["username", "user_description"])

    def test_stray_byte_keeps_utf8_accents(self):
        raw = "username;user_description\nmasterchefbr;não, você está\n".encode("utf-8") + b"x;caf\xe9\n"
        dataframe = read_feed(path=self._write_bytes(raw), delimiter="")
        self.assertEqual(dataframe.loc[0, "user_description"], "não, você está")

    def test_one_utf8_looking_pair_keeps_cp1252_accents(self):
        # "AVÓ”" in cp1252 is 0xD3 0x94, which is also a valid UTF-8 character.
        text = "username;user_description\nmasterchefbr;não, gastronômico, AVÓ”\n"
        dataframe = read_feed(path=self._write_bytes(text.encode("cp1252")), delimiter="")
        self.assertEqual(dataframe.loc[0, "user_description"], "não, gastronômico, AVÓ”")

    def test_detects_semicolon_when_header_contains_comma(self):
        raw = "text;likes,count;condition\na;1;x\nb;2;y\n".encode("utf-8")
        dataframe = read_feed(path=self._write_bytes(raw), delimiter="")
        self.assertEqual(list(dataframe.columns), ["text", "likes,count", "condition"])

    def test_reads_gzip_file(self):
        text = f"username,user_description\nmasterchefbr,{DESCRIPTION}\n"
        path = os.path.join(self._tmp.name, "feed.csv.gz")
        with gzip.open(path, "wb") as feed_file:
            feed_file.write(text.encode("utf-8"))
        dataframe = read_feed(path=path, delimiter="")
        self.assertEqual(dataframe.loc[0, "user_description"], DESCRIPTION)

    def test_expands_home_directory(self):
        self._write(",", "utf-8")
        filename = os.listdir(self._tmp.name)[0]
        with mock.patch.dict(os.environ, {"HOME": self._tmp.name, "USERPROFILE": self._tmp.name}):
            dataframe = read_feed(path=f"~/{filename}", delimiter="")
        self.assertEqual(dataframe.loc[0, "user_description"], DESCRIPTION)

    def test_undetectable_delimiter_raises_value_error(self):
        dataframe_path = self._write_bytes(b"username\nmasterchefbr\n")
        with self.assertRaises(ValueError):
            read_feed(path=dataframe_path, delimiter="")

    def test_detects_semicolon_in_utf8_file(self):
        dataframe = read_feed(path=self._write(";", "utf-8"), delimiter="")
        self.assertEqual(list(dataframe.columns), ["username", "user_description"])
        self.assertEqual(dataframe.loc[0, "user_description"], DESCRIPTION)

    def test_detects_comma_in_cp1252_file(self):
        dataframe = read_feed(path=self._write(",", "cp1252"), delimiter="")
        self.assertEqual(dataframe.loc[0, "user_description"], DESCRIPTION)

    def test_strips_utf8_bom_from_first_column(self):
        dataframe = read_feed(path=self._write(",", "utf-8-sig"), delimiter="")
        self.assertEqual(dataframe.columns[0], "username")

    def test_uses_explicit_delimiter(self):
        dataframe = read_feed(path=self._write(";", "utf-8"), delimiter=";")
        self.assertEqual(dataframe.loc[0, "username"], "masterchefbr")

    def test_wrong_explicit_delimiter_raises(self):
        with self.assertRaises(ValueError):
            read_feed(path=self._write(";", "utf-8"), delimiter=",")


if __name__ == "__main__":
    unittest.main()
