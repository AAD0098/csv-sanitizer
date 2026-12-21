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
