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
structure stops the job before anything is written. Writing that down as a
rejected record is planned for G3.

## What is implemented in G2

- Two synthetic feeds. Feed A is CSV with comma delimiters (`store_pos`,
  `configs/feed_a_store_pos.json`). Feed B is JSON lines (`ecommerce`,
  `configs/feed_b_ecommerce.json`). The fixtures are fixed text in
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

Each step stops the script if it fails. The folder path must not contain a comma. Use a new folder for every pipeline run. Re-run safety is not implemented in G2. It has no replay and no cross-file check, so a pipeline run against Delta tables that already exist in a folder may append duplicate rows. That was not tried. After a run, `out-001` holds the generated fixture files and the Delta tables under `g2_tables`, and the printed report should match `docs/fixture_manifest.md`. No automatic removal is set (no `--rm`), so Docker keeps each stopped container. Nothing in these steps cleans them up. The image's default command, `python scripts/smoke_runtime.py`, is a runtime check and is not needed for the steps above.

The pipeline flags `--table-root`, `--data-dir` and `--run-id` exist in
`pipeline.main()`. The image pins Python 3.13 and Java 17, and installs
`pyspark==4.2.0` and `delta-spark==4.4.1` from `requirements-spark.txt`.

## Planned for G3

- Cross-file duplicates and conflicts.
- Replay and SKIPPED_REPLAY.
- Structure rejection as a REJECTED control row.
- Partial-state detection.
- Late-arrival order test.
- README limits and the walkthrough and Q and A written from the real build.

## Not planned for the minimum demo, optional later or out of scope

- Corrections.
- Feed C.
- GitHub Actions CI.
- A Databricks run.

## Honest limits

- Synthetic data only, tiny scale. Not a production system.
- Each file is read on the driver, validated in Spark local mode, and the
  validated rows are collected back to the driver as Python objects before
  the duplicate check. This is a tiny-input design and says nothing about
  scale.
- Each file causes four separate Delta appends over three tables, in this
  order: STARTED control row, sales_standard, sales_quarantine, COMPLETED
  control row. They are not one atomic commit. No crash recovery is claimed.
  A failure after the STARTED row and before the COMPLETED row is written can
  leave a STARTED row with no COMPLETED row, and partial table writes.
- A second run into a used output folder is not detected in G2 and may add
  the same rows again. That was not tried. Replay handling is planned for G3.
- On read-back every field in all three tables reported nullable, so NOT NULL
  is not enforced by the saved tables.
- No Databricks run and no CI. One pipeline run only; no re-run or scale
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
