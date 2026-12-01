import tempfile
import unittest
from pathlib import Path
from argparse import Namespace
from unittest.mock import patch

from plugins import json_lint


class TestJsonLint(unittest.TestCase):

    def test_valid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            file_path = Path(temp) / "valid.json"
            file_path.write_text('{"name": "Shailendra"}', encoding="utf-8")

            with patch("builtins.print") as mock_print:
                result = json_lint.validate_json_file(file_path)

            self.assertTrue(result)
            mock_print.assert_called()

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            file_path = Path(temp) / "invalid.json"
            file_path.write_text('{"name": }', encoding="utf-8")

            with patch("builtins.print") as mock_print:
                result = json_lint.validate_json_file(file_path)

            self.assertFalse(result)
            mock_print.assert_called()

    def test_missing_path(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.json"

            with patch("builtins.print"):
                result = json_lint.run(Namespace(path=str(missing)))

            self.assertEqual(result, 1)

    def test_valid_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "valid.json").write_text(
                '{"age": 21}', encoding="utf-8"
            )

            result = json_lint.run(Namespace(path=str(directory)))

            self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
