# Retail Feed Standardizer

Synthetic retail sales feeds turned into one standard Delta table, with a
quarantine for bad rows and two reconciliation checks.
Learning project: synthetic data, tiny scale.

## The business problem

A retailer sells in shops and online. Every sale produces records that say
what was sold, where, when, in what quantity and for how much.
Different systems describe the same sale in different ways: one calls the
receipt line id `receipt_line_id`, another calls it `order_line_id`; one
writes `2026-10-30`, another writes a full UTC timestamp; one sends comma
separated CSV, another sends one JSON object per line.

A data team needs one dependable table so analysts can answer questions like
how much sold this week, which products moved, and whether reported totals
match the files received.
Bad rows that vanish make totals impossible to explain.
In a run that completes, every data row of an accepted file ends in the
standard table or in quarantine with a reason, and the counts must add up.
Blank lines and the CSV header are not data rows. A file with a broken
structure still stops the job before anything is written. Recording that as
one REJECTED control row, and then stopping, is planned and not built.

## What is implemented in G2 and G3 so far

- Two synthetic feeds and three fixture files. Feed A is CSV with comma
  delimiters (`store_pos`, `configs/feed_a_store_pos.json`) and has two files,
  `feed_a_store_pos_2026-10-30.csv` and `feed_a_store_pos_2026-10-31.csv`.
  Feed B is JSON lines (`ecommerce`, `configs/feed_b_ecommerce.json`) and has
  one file. All three are fixed text in
  `src/retail_feed_standardizer/generator.py`; `data/` is gitignored.
- Field mapping, date handling and allowed currencies are read from a JSON
  config per feed. Two formats are supported, CSV and JSON lines. A new feed
  in one of these formats is meant to be a new config, which is untested. A
  new file format needs code.
- Seven row rules, applied in order, first failure wins (`validation.py`):
  BAD_RECORD, MISSING_REQUIRED, BAD_TYPE, NEGATIVE_UNITS, NEGATIVE_VALUE,
  BAD_CURRENCY, FUTURE_DATE.
- Amounts are judged on text, never float, with no rounding. At most 2
  decimals and at most 16 significant integer digits (`mapping.py`,
  `docs/04_contracts_and_failure_cases.md`).
- In-file duplicate and conflict handling over the key
  (source_system, record_id), using a Spark window with count, min and max of
  `content_hash` and `row_number` (`identity.py`). One identical row is kept
  and the rest are DUPLICATE_IN_FILE. Today the code keeps the first by line
  number. That is current behaviour, not a tested promise. Different content
  under one key quarantines all occurrences as CONFLICT_IN_FILE.
- Cross-file identity against `sales_standard` (`identity.py`): for the same
  `source_system`, a record id already loaded with the same `content_hash` is
  quarantined as DUPLICATE_ACROSS_FILES; the same id with a different hash is
  quarantined as CONFLICT_ACROSS_FILES, including when the stored id holds two
  different hashes. Ids are not compared across sources. An existing row-rule
  reason is never overwritten. The resolved rows are frozen once
  (`identity.freeze`), before the STARTED control row and before both writes.
- Three Delta tables (`pipeline.table_paths`): `sales_standard`,
  `sales_quarantine`, `ingest_files`.
- A control history of two rows per file run, STARTED then COMPLETED, never
  updated, matched by run id, source, mapping version and file sha256
  (`control.py`).
- Both reconciliation checks (`reconcile.py`): rows_in equals persisted
  standard plus quarantine; and per currency, parseable value in equals
  loaded plus quarantined parseable value.

## Observed results, 17 November 2026

Observed in Docker image `rfs-g2:g2e` (`docs/05_evidence_log.md`):

- 74 tests passed, 0 failed.
- One pipeline run on both fixture files, exit code 0.
- The printed report matched the frozen fixture manifest
  (`docs/fixture_manifest.md`): Feed A 14 rows in, 4 loaded, 10 quarantined,
  1 blank line; INR 1050.50 in, 575.50 loaded, 475.00 quarantined; USD 20.00
  in, 0.00 loaded, 20.00 quarantined. Feed B 12 rows in, 5 loaded,
  7 quarantined, 0 blank lines; EUR 90.00 / 0.00 / 90.00; INR 3200.00 /
  3200.00 / 0.00; NONE 45.00 / 0.00 / 45.00.
- A separate read-only look at the saved tables found 9 standard rows,
  17 quarantine rows and 4 control rows, with 9 distinct standard keys.

## Observed results, 18 November 2026

Reported from Arvind's OpenCode runs on 18 November 2026, reviewed against the
printed output and not re-run for this document. Full detail is in
`docs/05_evidence_log.md`.

- G3a: 77 tests passed and the smoke check printed `SMOKE OK` with file 3
  (an earlier, smaller suite).
- The three-file suite first had 6 failures out of 89 tests. After the freeze
  change and one added test (89 to 90 tests), 90 of 90 passed. That is
  consistent with a lazy re-read of the stored table between the two writes.
  It is not proven, because no test shows the unfrozen frame changing.
- One real three-file run (run id `g3-real-001`): 29 rows in, 10 loaded,
  19 quarantined, INR loaded 3865.50.
- Read-back of that run's tables: `sales_standard` 10 rows,
  `sales_quarantine` 19 rows, `ingest_files` 6 rows (STARTED and COMPLETED per
  file). File 3: R1002 DUPLICATE_ACROSS_FILES, R1003 CONFLICT_ACROSS_FILES,
  R1020 loaded once.

## How to run

The repo has no run script or Makefile. The Dockerfile's own command is
`python scripts/smoke_runtime.py` (`Dockerfile`, `CMD` line), and the pipeline
entry point is `python -m retail_feed_standardizer.pipeline`
(`pipeline.py`, `docs/05_evidence_log.md`).

Example commands (PowerShell, run from the repo folder). They were checked against the source, but this exact block was not executed. The observed run on 17 Nov 2026 used the same generator and pipeline commands on a fresh, empty mounted folder.

```powershell
docker build -t retail-feed-standardizer .
if ($LASTEXITCODE -ne 0) { throw "docker build failed" }
docker run retail-feed-standardizer python -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "tests failed" }
$out = Join-Path (Get-Location).Path "out-001"
if (Test-Path $out) { throw "$out already exists, choose a new folder name" }
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
docker run --mount "type=bind,source=$out,target=/app/data" retail-feed-standardizer sh -c "python -m retail_feed_standardizer.generator && python -m retail_feed_standardizer.pipeline --table-root /app/data/g2_tables --data-dir /app/data"
if ($LASTEXITCODE -ne 0) { throw "pipeline run failed" }
```

Each step stops the script if it fails. The folder path must not contain a comma. Use a new folder for every pipeline run. Replay and protection for a table root that already exists are planned and not built, so a second run into a used folder has not been tried. Cross-file identity is built: a file that repeats a record id already loaded for its source is quarantined as DUPLICATE_ACROSS_FILES or CONFLICT_ACROSS_FILES instead of being loaded twice. The default run processes file 1, file 3 and file 2 in that order. After a run, `out-001` holds the generated fixture files and the Delta tables under `g2_tables`, and the printed report should match the three-file block in `docs/fixture_manifest.md`. No automatic removal is set (no `--rm`), so Docker keeps each stopped container. Nothing in these steps cleans them up. The image's default command, `python scripts/smoke_runtime.py`, is a runtime check and is not needed for the steps above.

The pipeline flags `--table-root`, `--data-dir` and `--run-id` exist in
`pipeline.main()`. The image pins Python 3.13 and Java 17, and installs
`pyspark==4.2.0` and `delta-spark==4.4.1` from `requirements-spark.txt`.

## Implemented in G3 so far

- Cross-file duplicates and conflicts against `sales_standard`, with existing
  row-rule reasons kept.
- File 3, `feed_a_store_pos_2026-10-31.csv`, in the generator, the manifest and
  the smoke byte check.
- A default run over three files in file name order. 90 tests passed on
  18 Nov 2026.

## Planned and not built

- Replay and SKIPPED_REPLAY.
- Structure rejection as one REJECTED control row, then a stop.
- Partial-state detection, and partial-state recovery.
- A late-arrival order test.
- Protection against a second run into an existing table root.
- A walkthrough and a Q and A written from the real build.

## Not planned for the minimum demo, optional later or out of scope

- Corrections.
- Feed C.
- GitHub Actions CI.
- A Databricks run.

## Honest limits

- Synthetic data only, tiny scale. Not a production system.
- Each file is read on the driver, validated in Spark local mode, and the
  validated rows are collected back to the driver as Python objects before
  the duplicate check. The resolved rows are collected to the driver a second
  time and frozen before the two appends. Each collection holds one input
  file's rows. This is a tiny-input design and says nothing about scale.
- Each file causes four separate Delta appends over three tables, in this
  order: STARTED control row, sales_standard, sales_quarantine, COMPLETED
  control row. They are not one atomic commit. No crash recovery is claimed.
  A failure after the STARTED row and before the COMPLETED row is written can
  leave a STARTED row with no COMPLETED row, and partial table writes.
- A second run into a used output folder is not detected or prevented. Replay
  and protection for an existing table root are planned and not built, and a
  second run has not been tried. Cross-file identity does quarantine a record
  id that is already loaded as DUPLICATE_ACROSS_FILES or CONFLICT_ACROSS_FILES.
- On read-back every field in all three tables reported nullable, so NOT NULL
  is not enforced by the saved tables.
- No Databricks run and no CI. Two demo pipeline runs exist, a two-file run on
  17 Nov 2026 and a three-file run on 18 Nov 2026. No re-run test and no scale
  test.
- Order independence is only stated for files with different record ids, and
  is not tested yet.

## Documentation

- `docs/01_business_basics.md`: plain explanation of the domain.
- `docs/02_decision_log.md`: decisions with reasons.
- `docs/03_sample_record_lineage.md`: three records traced end to end.
- `docs/04_contracts_and_failure_cases.md`: rules with test names.
- `docs/05_evidence_log.md`: what actually ran.
- `docs/06_implemented_vs_planned.md`: built, tested, planned.
- `docs/architecture.md`: context, container, component and workflow diagrams.
- `docs/fixture_manifest.md`: frozen expected counts.

## Licence

No licence file yet.
