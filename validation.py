"""Streaming CSV validation with a bounded diagnostic sample."""

import csv
from itertools import chain
from dataclasses import dataclass, field


@dataclass
class Summary:
    total_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    errors: list[dict] = field(default_factory=list)
    omitted_errors: int = 0


def decode_utf8(stream):
    """Yield lines from a binary file, reporting absolute zero-based byte offsets."""
    offset = 0
    for raw in stream:
        try:
            line = raw.decode("utf-8", errors="strict")
            yield line.removeprefix("\ufeff") if offset == 0 else line
        except UnicodeDecodeError as exc:
            raise ValueError(f"Invalid UTF-8 at byte {offset + exc.start}") from exc
        offset += len(raw)


def _coerce(value, kind):
    if not value.strip():
        return None
    if kind is bool:
        options = {"true": True, "false": False, "1": True, "0": False}
        normalized = value.strip().lower()
        if normalized not in options:
            raise ValueError("expected boolean")
        return options[normalized]
    return kind(value)


def validate_rows(stream, summary, *, required=(), rules=None, max_errors=100, on_error=None,
                  types=None, strict_header_order=False):
    """Yield valid dicts from a text stream opened with newline="".

    Pass a fresh Summary and read it after iteration. Each rule takes a cell
    and returns None or a reason string. Rule columns are required. Row numbers
    refer to the starting physical line, including the header on line one.
    Header errors stop iteration before data rows count. Use on_error for a
    complete stream of diagnostics, including those beyond max_errors.
    With strict_header_order, declare all columns in required in order.
    Rules receive raw strings before coercion. Blank typed cells become None.
    For binary files pass decode_utf8(file) as the stream.
    """
    if type(max_errors) is not int or max_errors < 0:
        raise ValueError("max_errors must be a nonnegative integer")
    rules = dict(rules or {})
    types = dict(types or {})
    if any(kind not in (str, int, float, bool) for kind in types.values()):
        raise ValueError("Supported types are str, int, float and bool")
    columns = list(dict.fromkeys([*required, *rules, *types]))
    expected = set(columns)
    lines = iter(stream)
    first = next(lines, None)
    stream = () if first is None else chain([first.removeprefix("\ufeff")], lines)
    reader = csv.reader(stream, strict=True)

    def report(line, column, reason):
        error = {"row": line, "column": column, "reason": reason}
        if len(summary.errors) < max_errors:
            summary.errors.append(error)
        else:
            summary.omitted_errors += 1
        if on_error is not None:
            on_error(error.copy())

    try:
        header = next(reader, [])
    except csv.Error as exc:
        report(1, None, str(exc))
        return
    if not header:
        if expected:
            for name in sorted(expected):
                report(1, name, "missing header")
        return
    seen = set()
    bad_header = False
    for name in header:
        if not name.strip() or name in seen:
            report(1, name, "blank or duplicate header")
            bad_header = True
        seen.add(name)
    missing = expected - seen
    for name in sorted(missing):
        report(1, name, "missing header")
    if missing or bad_header:
        return

    if strict_header_order and header != columns:
        report(1, None, f"expected header order {columns}")
        return

    while True:
        line = reader.line_num + 1
        try:
            cells = next(reader)
        except StopIteration:
            return
        except csv.Error as exc:
            summary.total_rows += 1
            summary.invalid_rows += 1
            report(line, None, str(exc))
            return  # A malformed quote can consume subsequent physical lines.

        summary.total_rows += 1
        if len(cells) != len(header):
            summary.invalid_rows += 1
            report(line, None, f"expected {len(header)} cells, got {len(cells)}")
            continue
        row = dict(zip(header, cells))
        valid = True
        for column, check in rules.items():
            reason = check(row[column])
            if reason is not None:
                report(line, column, reason)
                valid = False
        for column, kind in types.items():
            try:
                row[column] = _coerce(row[column], kind)
            except (ValueError, OverflowError):
                report(line, column, f"expected {kind.__name__}")
                valid = False
        if valid:
            summary.valid_rows += 1
            yield row
        else:
            summary.invalid_rows += 1
