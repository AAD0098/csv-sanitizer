"""Write untrusted values as quoted CSV cells for spreadsheet import."""

import csv
import re

_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def sanitize_cell(value, *, preserve_numbers=False):
    """Return text. Only opt out for complete decimal or scientific literals."""
    if value is None:
        return ""
    text = str(value)
    if preserve_numbers and _NUMBER.fullmatch(text):
        return text

    for char in text:
        if char in "=+-@\t\r\n":
            return "'" + text
        if not char.isspace() and char != "\ufeff":
            break
    return text


def write_rows(stream, rows, *, preserve_numbers=False):
    """Open the output text stream with newline='' and include any header in rows."""
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    for row in rows:
        writer.writerow(sanitize_cell(value, preserve_numbers=preserve_numbers) for value in row)
