import csv
from io import StringIO
import unittest

from export import sanitize_cell, write_rows


class ExportTests(unittest.TestCase):
    def test_dangerous_prefixes(self):
        for prefix in ("=", "+", "-", "@", "\t", "\r", "\n"):
            for space in ("", "   ", "\u00a0", "\ufeff"):
                value = space + prefix + "example"
                with self.subTest(value=value):
                    self.assertEqual(sanitize_cell(value), "'" + value)

    def test_safe_values(self):
        self.assertEqual(sanitize_cell(None), "")
        for text in ("", "   ", " ordinary", "2026-12-19", "'=already text", "a+b"):
            self.assertEqual(sanitize_cell(text), text)

    def test_number_exception_must_be_explicit_and_complete(self):
        for number in (-5, "-1.23", "+4", "-.2", "-5e-3"):
            self.assertEqual(sanitize_cell(number), "'" + str(number))
            self.assertEqual(sanitize_cell(number, preserve_numbers=True), str(number))
        for text in ("+1+2", "-3\n", "\t-5", " -2", "-1,2", "+1e3+4"):
            self.assertEqual(sanitize_cell(text, preserve_numbers=True), "'" + text)

    def test_csv_round_trip(self):
        output = StringIO(newline="")
        row = ['a,"quoted"', "first\r\n=second", "\r\n=first", None, -2]
        write_rows(output, [row], preserve_numbers=True)
        output.seek(0)
        self.assertEqual(list(csv.reader(output)), [
            ['a,"quoted"', "first\r\n=second", "'\r\n=first", "", "-2"]
        ])
