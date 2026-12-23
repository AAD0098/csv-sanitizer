# csv-sanitizer
Streaming CSV validator, formula-injection guard, and row error reporter.

## Duplicate headers

By default, `validate_rows` reports exact duplicate headers in the summary
and stops before reading data rows. To reject case variants as well and
raise an exception during iteration, pass both options:

```python
from validation import Summary, validate_rows

summary = Summary()
rows = validate_rows(stream, summary, ignore_header_case=True, strict_duplicates=True)
```

`ignore_header_case` uses Unicode case folding only to detect collisions.
Row keys, required names, rules, types and header order still use exact spelling.
`strict_duplicates` raises `ValueError` after reporting the collisions.
With either option enabled, each duplicate report identifies both spellings
and their one-based column positions. Use `on_error` to receive every report
even when `max_errors` limits the stored sample.

## Input limits

`validate_rows(stream, summary, max_rows=1000, max_cell_length=256)`
reads at most 1000 data records, including invalid records. A quoted
multiline record counts once. The next record stays unread. Zero reads
only the header. Reaching the cap is a normal stop.

The cell limit counts Unicode characters after CSV parsing. An oversized
header stops validation. Oversized data fields invalidate the record
before rules or type conversion, with diagnostics subject to `max_errors`.
This limits what reaches downstream code. The CSV parser still allocates
the current record and enforces its own field size limit.

Both options accept nonnegative integers and default to `None` (no added limit).
