from io import StringIO
import unittest

from validation import Summary, validate_rows


class ValidationTests(unittest.TestCase):
    def test_lazy_mixed_rows(self):
        source = StringIO('name,age\n"A\nB",12\nC,no\nD,2\n')
        summary = Summary()
        rows = validate_rows(source, summary, required=["name"],
                             rules={"age": lambda x: None if x.isdigit() else "expected digits"})
        self.assertEqual(next(rows), {"name": "A\nB", "age": "12"})
        self.assertEqual(summary.total_rows, 1)
        self.assertEqual(list(rows), [{"name": "D", "age": "2"}])
        self.assertEqual((summary.total_rows, summary.valid_rows, summary.invalid_rows), (3, 2, 1))
        self.assertEqual(summary.errors, [{"row": 4, "column": "age", "reason": "expected digits"}])

    def test_header_errors(self):
        for data in ("", "other\n1\n", "name,name\n1,2\n"):
            with self.subTest(data=data):
                summary = Summary()
                self.assertEqual(list(validate_rows(StringIO(data), summary, required=["name"])), [])
                self.assertEqual(summary.errors[0]["column"], "name")
                self.assertEqual(summary.total_rows, 0)

    def test_empty_input(self):
        summary = Summary()
        self.assertEqual(list(validate_rows(StringIO(""), summary)), [])
        self.assertEqual(summary, Summary())

    def test_bounded_errors_and_full_callback(self):
        source = StringIO('a,b\n1\n2,3,4\n"unfinished')
        summary = Summary()
        errors = []
        self.assertEqual(list(validate_rows(source, summary, max_errors=1, on_error=errors.append)), [])
        self.assertEqual([e["row"] for e in errors], [2, 3, 4])
        self.assertEqual(summary.invalid_rows, 3)
        self.assertEqual(len(summary.errors), 1)
        self.assertEqual(summary.omitted_errors, 2)

    def test_multiple_errors_count_one_invalid_row(self):
        summary = Summary()
        rules = {"a": lambda _: "bad a", "b": lambda _: "bad b"}
        self.assertEqual(list(validate_rows(StringIO("a,b\n1,2\n"), summary, rules=rules)), [])
        self.assertEqual(summary.invalid_rows, 1)
        self.assertEqual(len(summary.errors), 2)
