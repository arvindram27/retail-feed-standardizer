# Evidence log

Only what actually ran is recorded here.
Entries below record only what ran, and when.

- The G1 status block that stood here is superseded by the G2 entry below.

## Entries

Each entry will record the exact command, the raw result, the versions involved and any test counts.
Planned or untested items will be marked as such, not presented as evidence.

## G2 evidence, 17 Nov 2026: tests and one pipeline run done

Status at 17 Nov 2026, updated after the third G2 run. The G2 tests and one
pipeline run have happened. The entry below records only what was observed.

### 17 November 2026, G2 round three

Environment: Docker image rfs-g2:g2e, pytest running inside the container,
synthetic fixture files at tiny scale.

- Tests: 74 passed, 0 failed.
- Pipeline: python -m retail_feed_standardizer.pipeline on both fixture
  files, exit code 0. The printed report matches the frozen fixture
  manifest: Feed A 14 in, 4 loaded, 10 quarantined, 1 blank line, INR
  1050.50 / 575.50 / 475.00 and USD 20.00 / 0.00 / 20.00. Feed B 12 in,
  5 loaded, 7 quarantined, 0 blank lines, EUR 90.00 / 0.00 / 90.00, INR
  3200.00 / 3200.00 / 0.00 and NONE 45.00 / 0.00 / 45.00.
- Separate read-only inspection of the saved tables, with the data folder
  mounted read-only: sales_standard 9 rows, sales_quarantine 17 rows,
  ingest_files 4 rows. Standard keys were unique, 9 rows and 9 distinct
  (source_system, record_id). store_pos had 4 standard rows and ecommerce 5.
- Schema: every field in all three tables read back as nullable True. So
  NOT NULL is not enforced by the saved tables, whatever the schema
  definitions in code say.
- Control: two rows per file, STARTED then COMPLETED, both files sharing run
  id f9b4364e816543c7be7265efeaa2aeaa. STARTED rows have NULL counts, NULL
  totals and NULL finished_at. reason is NULL on all four rows.
- COMPLETED value totals by currency: store_pos INR 1050.50 / 575.50 /
  475.00 and USD 20.00 / 0.00 / 20.00. ecommerce EUR 90.00 / 0.00 / 90.00,
  INR 3200.00 / 3200.00 / 0.00 and NONE 45.00 / 0.00 / 45.00.
- Quarantine reasons. ecommerce: BAD_CURRENCY 1, BAD_RECORD 1, BAD_TYPE 4,
  MISSING_REQUIRED 1. store_pos: BAD_CURRENCY 1, BAD_RECORD 1, BAD_TYPE 1,
  CONFLICT_IN_FILE 2, DUPLICATE_IN_FILE 1, FUTURE_DATE 1,
  MISSING_REQUIRED 1, NEGATIVE_UNITS 1, NEGATIVE_VALUE 1.
- Sample standard rows read back: O2001 (M01, P100, 2026-10-31, 1 unit,
  500.00 INR), O2002 (M01, P101, 2026-10-31, 2 units, 1200.00 INR) and
  O2003 (M02, P102, 2026-10-31, 1 unit, 300.00 INR).
- Earlier rounds failed first and each was fixed with a small code change
  and a regression test. Round one: 17 failed on a missing source_system
  column. Round two: 1 failed on an extra zero NONE line in Feed A's
  report. Round three passed.
- Limits of this evidence: individual quarantine rows were not read back.
  store_pos standard rows were not read back one by one. One pipeline run
  only, no re-run, no scale test, no Databricks run.
- Still not done: Git commit, push, a Databricks run, CI, feed C and the
  late-arrival test.
