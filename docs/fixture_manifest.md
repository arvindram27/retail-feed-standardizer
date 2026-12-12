# Fixture manifest (frozen by hand before any code)

Status: planning artifact frozen before code. The fixtures were generated and matched this file on 17 Nov 2026. The counts here remain the source of truth. The generator must write these exact lines and nothing random. If its output differs from this file, the generator is wrong, not this file.

All data is invented. Reference date for the run: 2026-11-01. INR is the only accepted currency. The USD, EUR and missing-currency rows are invalid-currency test rows.

## Amount policy (applies to every feed)
- A valid amount is a finite decimal that has at most 2 decimal places after scaling and fits decimal(18,2).
- There is no rounding anywhere. Values like NaN, Infinity, 10.005 or a 19 digit number are not valid amounts. The row is quarantined as BAD_TYPE. There is no silent cast to null.
- value_parseable_in counts only valid amounts. Rows with no valid amount add zero and still count as rows.
- sale_date for feed B is the UTC date of order_ts.

## File 1: feed_a_store_pos_2026-10-30.csv (source_system store_pos)
Header: receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency

| Line | Content | Expected outcome |
| ---- | ------- | ---------------- |
| 1 | R1001,S01,1000000000011,2026-10-30,2,100.00,INR | one of the identical pair with line 5 is loaded |
| 2 | R1002,S01,1000000000028,2026-10-30,3,150.50,INR | loaded |
| 3 | R1003,S02,1000000000035,2026-10-30,1,75.00,INR | loaded |
| 4 | R1004,S02,1000000000042,2026-10-30,5,250.00,INR | loaded |
| blank | (empty line) | skipped, blank_lines = 1 |
| 5 | R1001,S01,1000000000011,2026-10-30,2,100.00,INR | DUPLICATE_IN_FILE (the other of the identical pair; which physical line is kept is not fixed, only that one is) |
| 6 | R1005,S01,1000000000059,2026-10-30,1,80.00,INR | CONFLICT_IN_FILE |
| 7 | R1005,S01,1000000000059,2026-10-30,2,160.00,INR | CONFLICT_IN_FILE |
| 8 | R1006,S02,1000000000066,2026-10-30,two,40.00,INR | BAD_TYPE |
| 9 | R1007,S02,1000000000073,2026-10-30,-1,10.00,INR | NEGATIVE_UNITS |
| 10 | R1008,S01,1000000000080,2026-10-30,1,-5.00,INR | NEGATIVE_VALUE |
| 11 | R1009,S01,1000000000097,2026-10-30,1,20.00,USD | BAD_CURRENCY |
| 12 | R1010,S02,1000000000103,2026-12-01,1,60.00,INR | FUTURE_DATE |
| 13 | R1011,S01,1000000000110 | BAD_RECORD |
| 14 | R1012,S02,,2026-10-30,1,30.00,INR | MISSING_REQUIRED |

Counts: rows_in 14, rows_loaded 4, rows_quarantined 10, blank_lines 1. Check 4 + 10 = 14.
Quarantine by reason: DUPLICATE_IN_FILE 1, CONFLICT_IN_FILE 2, BAD_TYPE 1, NEGATIVE_UNITS 1, NEGATIVE_VALUE 1, BAD_CURRENCY 1, FUTURE_DATE 1, BAD_RECORD 1, MISSING_REQUIRED 1. Sum 10.
Values, currency INR: valid amounts in = 100.00 + 150.50 + 75.00 + 250.00 + 100.00 + 80.00 + 160.00 + 40.00 + 10.00 + (-5.00) + 60.00 + 30.00 = 1050.50. Loaded = 575.50. Quarantined with valid amount = 475.00. Check 575.50 + 475.00 = 1050.50.
Values, currency USD: in 20.00, loaded 0.00, quarantined 20.00. Line 13 has no valid amount and adds zero.

## File 2: feed_b_ecommerce_2026-10-31.jsonl (source_system ecommerce)
All amounts are JSON strings. One object per line.

| Line | Content | Expected outcome |
| ---- | ------- | ---------------- |
| 1 | {"order_line_id":"O2001","merchant_id":"M01","product_id":"P100","order_ts":"2026-10-31T09:15:00Z","qty":1,"price_total":"500.00","currency_code":"INR"} | loaded |
| 2 | {"order_line_id":"O2002","merchant_id":"M01","product_id":"P101","order_ts":"2026-10-31T10:00:00Z","qty":2,"price_total":"1200.00","currency_code":"INR"} | loaded |
| 3 | {"order_line_id":"O2003","merchant_id":"M02","product_id":"P102","order_ts":"2026-10-31T11:30:00Z","qty":1,"price_total":"300.00","currency_code":"INR"} | loaded |
| 4 | {"order_line_id":"O2004","merchant_id":"M02","product_id":"P103","order_ts":"2026-10-31T12:00:00Z","qty":3,"price_total":"900.00","currency_code":"INR"} | loaded |
| 5 | {"order_line_id":"O2005","merchant_id":"M02","product_id":"P103","order_ts":"2026-10-31T15:45:00Z","qty":1,"price_total":"300.00","currency_code":"INR"} | loaded (same product and day as line 4, a separate real order) |
| 6 | {"order_line_id":"O2006" | BAD_RECORD (invalid JSON) |
| 7 | {"order_line_id":"O2007","merchant_id":"M01","product_id":"P104","order_ts":"2026-10-31T16:00:00Z","qty":1,"price_total":"abc","currency_code":"INR"} | BAD_TYPE |
| 8 | {"order_line_id":"O2008","merchant_id":"M01","product_id":"P104","order_ts":"2026-10-31T16:05:00Z","qty":1,"price_total":"NaN","currency_code":"INR"} | BAD_TYPE |
| 9 | {"order_line_id":"O2009","merchant_id":"M01","product_id":"P104","order_ts":"2026-10-31T16:10:00Z","qty":1,"price_total":"1000000000000000000.00","currency_code":"INR"} | BAD_TYPE (does not fit decimal(18,2)) |
| 10 | {"order_line_id":"O2010","merchant_id":"M01","product_id":"P104","order_ts":"2026-10-31T16:15:00Z","qty":1,"price_total":"10.005","currency_code":"INR"} | BAD_TYPE (3 decimals, no rounding) |
| 11 | {"order_line_id":"O2011","merchant_id":"M01","product_id":"P105","order_ts":"2026-10-31T16:20:00Z","qty":1,"price_total":"90.00","currency_code":"EUR"} | BAD_CURRENCY |
| 12 | {"order_line_id":"O2012","merchant_id":"M01","product_id":"P105","order_ts":"2026-10-31T16:25:00Z","qty":1,"price_total":"45.00"} | MISSING_REQUIRED (no currency_code) |

Counts: rows_in 12, rows_loaded 5, rows_quarantined 7, blank_lines 0. Check 5 + 7 = 12.
Quarantine by reason: BAD_RECORD 1, BAD_TYPE 4, BAD_CURRENCY 1, MISSING_REQUIRED 1. Sum 7.
Values, INR: in 500.00 + 1200.00 + 300.00 + 900.00 + 300.00 = 3200.00. Loaded 3200.00. Quarantined with valid amount 0.00.
Values, EUR: in 90.00, loaded 0.00, quarantined 90.00.
Values, NONE (currency missing): in 45.00, loaded 0.00, quarantined 45.00.
Lines 7 to 10 have no valid amount and add zero.

## Run of files 1 and 2 only (the 17 Nov 2026 two-file run)
rows_in 26, rows_loaded 9, rows_quarantined 17, blank_lines 1.
Quarantine by reason: BAD_RECORD 2, MISSING_REQUIRED 2, BAD_TYPE 5, NEGATIVE_UNITS 1, NEGATIVE_VALUE 1, BAD_CURRENCY 2, FUTURE_DATE 1, DUPLICATE_IN_FILE 1, CONFLICT_IN_FILE 2. Sum 17.
sales_standard has 9 rows. Value loaded: INR 575.50 + 3200.00 = 3775.50.

## Run of all three files in file name order (file 1, file 3, file 2)
rows_in 29, rows_loaded 10, rows_quarantined 19, blank_lines 1.
Quarantine by reason: the 17 listed for files 1 and 2, plus DUPLICATE_ACROSS_FILES 1 and CONFLICT_ACROSS_FILES 1. Sum 19.
sales_standard has 10 rows (4 from file 1, 1 from file 3, 5 from file 2). Value loaded: INR 575.50 + 90.00 + 3200.00 = 3865.50.

## File 3: feed_a_store_pos_2026-10-31.csv (source_system store_pos)
| Line | Content | Expected outcome |
| ---- | ------- | ---------------- |
| 1 | R1002,S01,1000000000028,2026-10-30,3,150.50,INR | DUPLICATE_ACROSS_FILES (identical to file 1 line 2) |
| 2 | R1003,S02,1000000000035,2026-10-30,2,150.00,INR | CONFLICT_ACROSS_FILES (differs from file 1 line 3) |
| 3 | R1020,S01,1000000000127,2026-10-29,1,90.00,INR | loaded (late arrival, older date, new id) |
Counts: rows_in 3, loaded 1, quarantined 2. INR in 390.50, loaded 90.00, quarantined 300.50.
Planned, not built: replay tests would re-run file 1 unchanged (SKIPPED_REPLAY: sales_standard and sales_quarantine unchanged, one new control record added). Proposed behaviour, not tested: file 1 with a changed mapping_version would be a new load, where the row validation rules run first and only rows that pass them go through the identity rules.
