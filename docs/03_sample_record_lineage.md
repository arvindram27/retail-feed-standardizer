# Sample-record lineage

Status: filled from the 17 Nov 2026 run where marked OBSERVED. Items marked FROM FIXTURE AND CODE were not read back from the tables.

This file follows three synthetic records from the raw line to the tables.
It shows what happened to one valid sale, one sale that cannot be used, and one sale that arrived twice.
Every fact is labelled OBSERVED (seen in the saved tables or the run output on 17 Nov 2026) or FROM FIXTURE AND CODE (taken from the fixture text in generator.py and the code, not read back from the tables).

## Record 1, valid: ecommerce O2001

- Raw line (FROM FIXTURE AND CODE):
  {"order_line_id":"O2001","merchant_id":"M01","product_id":"P100","order_ts":"2026-10-31T09:15:00Z","qty":1,"price_total":"500.00","currency_code":"INR"}
- Mapping version and source file (OBSERVED): ecommerce_v1, feed_b_ecommerce_2026-10-31.jsonl.
- Mapped fields and the sales_standard row (OBSERVED): source_system ecommerce, record_id O2001, retailer_key M01, product_key P100, sale_date 2026-10-31, units 1, sales_value 500.00, currency INR, content_hash be8872024f60f1f1345894a9d9c29e1a5c45c313d7cf21bf01fdb0d2649f22fb, mapping_version ecommerce_v1, source_file feed_b_ecommerce_2026-10-31.jsonl, file_sha256 634344b027e9cdf012da92e6e60ffe27f3a758f74555c91a73dfd159aea5198f, run_id f9b4364e816543c7be7265efeaa2aeaa.
- Rule outcome: passed all seven row rules and was loaded.
- Control rows for the file (OBSERVED): one STARTED row then one COMPLETED row. Both carry run_id f9b4364e816543c7be7265efeaa2aeaa. The COMPLETED row has rows_in 12, rows_loaded 5, rows_quarantined 7 and blank_lines 0. The STARTED row has NULL counts, NULL totals and NULL finished_at.

## Record 2, quarantined: store_pos R1008

- Raw line (FROM FIXTURE AND CODE):
  R1008,S01,1000000000080,2026-10-30,1,-5.00,INR
- Failing rule (FROM FIXTURE AND CODE): NEGATIVE_VALUE.
- Parsed values kept in the quarantine row (FROM FIXTURE AND CODE): parsed_currency INR and parsed_amount -5.00.
- Consistency check: the observed store_pos quarantined INR total is 475.00. Adding up the fixture's quarantined INR amounts gives 475.00 only when -5.00 is counted, so the negative amount is part of that total (the total is OBSERVED, the addition is FROM FIXTURE AND CODE).
- This row was not read back from sales_quarantine.
- Control rows for the file (OBSERVED): one STARTED row and one COMPLETED row. The COMPLETED row has rows_in 14, rows_loaded 4, rows_quarantined 10 and blank_lines 1. The STARTED row has NULL counts.

## Record 3, duplicate: store_pos R1001

- Raw line (FROM FIXTURE AND CODE), the repeated occurrence:
  R1001,S01,1000000000011,2026-10-30,2,100.00,INR
- Identity key: (store_pos, R1001).
- Both occurrences carry the same six business fields, so they produce the same content hash by design. No hash is printed here.
- Outcome: exactly one of the two identical rows is kept and the other is DUPLICATE_IN_FILE. The code numbers the identical rows by line number and keeps the first, but that is current behaviour, not a tested promise (FROM FIXTURE AND CODE).
- OBSERVED: store_pos has exactly one DUPLICATE_IN_FILE row in sales_quarantine and 4 rows in sales_standard.
- Not read back: the duplicate quarantine row itself.
- Control rows for the file: the same two rows as record 2, rows_in 14, loaded 4, quarantined 10, blank_lines 1.

## Why the quarantine keeps parsed values

The quarantine keeps the raw line, and also the parsed amount and currency
when they exist. Reconciliation needs the sum of every valid amount, including
amounts on rows that fail a later rule. Without the parsed columns the value
check could only be computed from the same parsed data used to write the
standard rows, which would make the check circular.

## Honest limits

- The data is synthetic and tiny.
- The file read is on the driver.
- No crash recovery is claimed.
- Order independence is only for files with different record ids, to be tested in G3.
- One pipeline run only. No re-run, no scale test.
- Quarantine rows were counted by reason in the saved tables but not read back one by one. The quarantine and duplicate examples above are traced from the fixture and the code.
