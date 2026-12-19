import unittest
from io import BytesIO, StringIO

from validation import Summary, decode_utf8, validate_rows


class ImportTests(unittest.TestCase):
    def test_bom_before_quoted_header(self):
        for prefix in ("", "\ufeff"):
            text = prefix + '"name",n\ncafé,2\n'
            for stream in (StringIO(text), decode_utf8(BytesIO(text.encode()))):
                self.assertEqual(list(validate_rows(stream, Summary(), required=["name"])),
                                 [{"name": "café", "n": "2"}])

    def test_absolute_byte_position(self):
        raw = b"\xef\xbb\xbfid\n1\n2\xff\n"
        with self.assertRaisesRegex(ValueError, "byte 9"):
            list(validate_rows(decode_utf8(BytesIO(raw)), Summary()))

    def test_types_and_bad_values(self):
        data = StringIO("a,b,c,d\nx,2,3.1,false\ny,,0,1\nz,xx,2,maybe\n")
        summary = Summary()
        rows = list(validate_rows(data, summary, types=dict(a=str, b=int, c=float, d=bool)))
        self.assertEqual(rows, [dict(a="x", b=2, c=3.1, d=False), dict(a="y", b=None, c=0, d=True)])
        self.assertIs(rows[1]["d"], True)
        self.assertEqual(summary.invalid_rows, 1)
        self.assertEqual([(e["column"], e["reason"]) for e in summary.errors],
                         [("b", "expected int"), ("d", "expected bool")])

    def test_strict_headers_are_optional(self):
        for strict in (False, True):
            summary = Summary()
            rows = list(validate_rows(StringIO("b,a\n1,2\n"), summary, required=["a", "b"],
                                      strict_header_order=strict))
            self.assertEqual(len(rows), 0 if strict else 1)
            if strict:
                self.assertIn("header order", summary.errors[0]["reason"])
