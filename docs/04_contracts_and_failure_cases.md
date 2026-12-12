# Data contracts and failure cases

Status: checked against one Docker run on 17 Nov 2026 (74 tests passed, one pipeline run on both fixture files, and one separate read-only inspection of the saved tables). Also checked on 18 Nov 2026: a three-file suite of 90 tests passed, one three-file run, and one read-only inspection of the saved tables. Planned behaviour is marked as planned. Synthetic data at tiny scale. See docs\05_evidence_log.md for what was observed.

## Input contract

- Valid UTF-8, no BOM, LF line endings only. Any CR byte is a structure problem.
- One trailing LF is allowed and ignored. No trailing LF is also fine.
- CSV: line 1 is the header and must equal the config header exactly.
  A blank line 1 is a structure problem.
- The required field list is read from required_source_fields or required_source_columns, exactly one of the two.
- Blank lines elsewhere are skipped and counted as blank_lines.
- JSON lines: no header. Blank lines are skipped and counted the same way.
- Built: a structure problem stops that file before any write, and the run
  stops at the first such file. No control row is written.
- Planned, not built: one REJECTED control row, then the run stops.

## Row rules, in order, first failure wins

| Rule | Reason code | Failing example | Test |
| ---- | ----------- | --------------- | ---- |
| 1 | BAD_RECORD | CSV line with 3 fields against a 7 field header; invalid JSON; bare NaN; duplicate JSON key | test_bad_record_counts_as_one_row, test_json_bare_nan_is_bad_record, test_json_duplicate_keys_are_bad_record |
| 2 | MISSING_REQUIRED | empty gtin | test_missing_required_empty_gtin |
| 3 | BAD_TYPE | units `two`; amount `10.005`; date `2026-1-1`; timestamp without a zone | test_bad_type_units_text, test_three_decimals_rejected, test_feed_a_single_digit_month_rejected, test_feed_b_no_zone_rejected, test_non_ascii_digits_are_rejected |
| 4 | NEGATIVE_UNITS | units `-1` | test_negative_units |
| 5 | NEGATIVE_VALUE | amount `-5.00` | test_negative_value |
| 6 | BAD_CURRENCY | `USD` when only `INR` is allowed; `" INR"` | test_bad_currency_usd, test_padded_currency_is_bad_currency |
| 7 | FUTURE_DATE | `2026-12-01` against reference `2026-11-01` | test_future_date |

## Amount policy

- Optional sign, digits, optional point with 1 or 2 digits.
- At most 16 significant integer digits after leading zeros are removed.
- No exponent, NaN or Infinity. No rounding. `-0.00` becomes `0.00`.
- Parsed with Decimal, stored with exactly 2 decimals.
- Covered by test_amount_policy.py and test_json_number_text.py.

## Identity contract

- Key is (source_system, record_id), values exactly as written.
- content_hash covers the six business fields only.
- Same key, same hash: one kept, the rest DUPLICATE_IN_FILE.
- Same key, different hash: all CONFLICT_IN_FILE.
- Built: against rows already loaded for the same source_system, reason-null
  rows only, the same key with the same content_hash is DUPLICATE_ACROSS_FILES,
  and the same key with a different content_hash is CONFLICT_ACROSS_FILES. A
  stored key holding two different hashes is a conflict. An existing row-rule
  reason is never overwritten. Ids are not compared across sources.
- Covered by test_content_hash.py, test_row_rules.py, test_input_structure.py
  and the cross-file identity tests.

## Reconciliation contract

- rows_in = data lines excluding header and blank lines.
- Row check: rows_in equals persisted standard plus persisted quarantine.
- Value check: per currency, value_parseable_in equals persisted standard
  sales_value plus persisted quarantine parsed_amount.
- Only quarantine rows that have a parsed amount count towards the value check and the report, as on the expected side. Rows with no parsed amount still count in rows_quarantined. A currency whose valid amounts net to zero keeps its line.
- Persisted side is filtered by run_id, source_system, mapping_version and
  file_sha256.
- Failure stops the run, names the check and the currency, and writes no
  COMPLETED record.
- Covered by test_end_to_end.py, test_reconcile.py and test_control.py.

## Control contract

- Built: append-only history, STARTED then COMPLETED, per file per run.
- STARTED counts, totals and finished_at are NULL.
- Rows are never updated.
- Planned, not built: one REJECTED row for a structurally broken file, and one
  SKIPPED_REPLAY row for a replay.
- Covered by test_control.py.

## Observed in the 17 Nov 2026 run

- The row check and the value check passed for both files.
- Counts: Feed A 14 in, 4 loaded, 10 quarantined, 1 blank line. Feed B 12 in, 5 loaded, 7 quarantined, 0 blank lines.
- Quarantine reasons, ecommerce: BAD_CURRENCY 1, BAD_RECORD 1, BAD_TYPE 4, MISSING_REQUIRED 1. store_pos: BAD_CURRENCY 1, BAD_RECORD 1, BAD_TYPE 1, CONFLICT_IN_FILE 2, DUPLICATE_IN_FILE 1, FUTURE_DATE 1, MISSING_REQUIRED 1, NEGATIVE_UNITS 1, NEGATIVE_VALUE 1.
- Control has two rows per file, STARTED then COMPLETED, with one run id.
- Standard keys were unique: 9 rows and 9 distinct keys.
- Every table field reads back as nullable, so NOT NULL is not enforced by the saved tables.

## Built since G2

- Cross-file duplicates and conflicts, as DUPLICATE_ACROSS_FILES and
  CONFLICT_ACROSS_FILES.

## Planned and not built

- Replay by key, as one SKIPPED_REPLAY control row.
- Structure rejection, as one REJECTED control row and then a stop.
- Partial-state detection, and partial-state recovery.
- A late-arrival order test.
- Protection against a second run into an existing table root.
- Corrections.

## Honest limits

Driver side file read, no crash recovery, separate Delta transactions,
reference date from config, synthetic data at tiny scale.
The row rules run through Spark, but their output is collected to the driver
and rebuilt as a DataFrame before the duplicate window and the writes. The
resolved rows are collected to the driver a second time and frozen before the
two appends. Each collection holds one input file's rows, so this is a tiny
input design, not a scale design.
- One pipeline run only. A second run on the same input, other file names and scale are not tested.
