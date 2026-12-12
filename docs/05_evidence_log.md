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

## G3 evidence, 18 Nov 2026

Reported by Arvind from OpenCode runs on 18 November 2026 IST, reviewed against the printed source and results. These runs were not repeated for this log. Each entry records what printed and what it does not show.

### 18 November 2026, G3a: file 3, tests and smoke

Environment: image rfs-g3:g3a.
- Tests: 77 passed.
- Smoke: the default command printed three "fixture matches manifest" lines, the Delta line and SMOKE OK. File 3 is 211 bytes.
Does not show: anything about cross-file identity, which was not built yet.

### 18 November 2026, three-file tests, first run

Environment: image rfs-g3:g3e.
- Tests: 89 collected, 83 passed, 6 failed.
- All six failures printed ROW_CHECK rows_in=3 but standard+quarantine=4 for file 3.
Does not show: which table held the extra row, or why. No query was run against the tables at that point.

### 18 November 2026, after the freeze change

Environment: image rfs-g3:g3f, container rfs-g3f-pytest-001.
- Tests: 90 collected, 90 passed, exit code 0. The suite is the 89 tests plus one new test, test_freeze_keeps_the_result_after_the_standard_table_changes.
Does not show: the failure mechanism. No test compared the unfrozen and frozen frames against a changing table. The result is consistent with a lazy re-read of the stored table between the two writes. That explanation is not proven.

### 18 November 2026, one real three-file run

Environment: image rfs-g3:g3f, container rfs-g3f-run-001, fresh folder data\g3-002, table root /app/data/g3_tables, run id g3-real-001. Exit code 0. Nine report lines:
- File 1: 14 in, 4 loaded, 10 quarantined, blank lines 1. INR in 1050.50, loaded 575.50, quarantined 475.00. USD in 20.00, loaded 0.00, quarantined 20.00.
- File 3: 3 in, 1 loaded, 2 quarantined, blank lines 0. INR in 390.50, loaded 90.00, quarantined 300.50.
- File 2: 12 in, 5 loaded, 7 quarantined, blank lines 0. EUR in 90.00, loaded 0.00, quarantined 90.00. INR in 3200.00, loaded 3200.00, quarantined 0.00. NONE in 45.00, loaded 0.00, quarantined 45.00.
- Totals: 29 in, 10 loaded, 19 quarantined, INR loaded 3865.50.
Does not show: a second run, any replay, any rejection, any partial state, or any file other than the three fixtures. One synthetic run in one table root.

### 18 November 2026, read-only inspection of that run's tables

Environment: image rfs-g3:g3f, container rfs-g3f-inspect-001, the folder mounted read-only.
- sales_standard 10 rows, sales_quarantine 19 rows, ingest_files 6 rows, a STARTED and a COMPLETED row per file, all with run id g3-real-001.
- File 3: R1002 DUPLICATE_ACROSS_FILES, R1003 CONFLICT_ACROSS_FILES, R1020 in the standard table once.
- File 1's R1002 and R1003 are still present as first loaded.
- The folder file count was 75 before and 75 after. That is not integrity evidence on its own. The read-only mount is the control.
Does not show: any later run, or any behaviour of the planned rejection, replay or partial-state paths.

### Planned, not evidence

Decisions A, B and C, SKIPPED_REPLAY, partial-state recovery, a late-arrival test and protection for an existing table root have no entry here because none of them has run. The smoke script has not been run on image rfs-g3:g3f. Nothing for G3 is committed or pushed.
