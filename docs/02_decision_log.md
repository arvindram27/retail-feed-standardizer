# Decision log

Each entry records a choice, the reason, and the alternative that was rejected.
Entries are added as decisions are made, not after the fact.
Status values: ADOPTED (agreed for this project) or OPEN (still to be settled).

## D1. One row per source record

Status: ADOPTED
Choice: the standard table keeps one row per source record.
Reason: several orders for the same product on the same day are real, separate sales.
Collapsing them would hide sales and break the promise that every input row is accounted for.
Daily totals are produced later by an aggregation view.
Rejected alternative: one row per product per day, built during ingestion.
That would lose transactions and make reconciliation against input rows impossible.

## D2. Identity is source system plus record id

Status: ADOPTED
Choice: the identity key is (source_system, record_id). Currency is not part of the key.
Reason: a record id is only unique inside the system that issued it.
Currency is a business attribute, so a changed currency is a changed record, not a different record.
Rejected alternative: include currency in the key.
That would let the same sale arrive twice under two currencies and load twice.

## D3. Content hash covers business fields only

Status: ADOPTED
Choice: the content hash covers retailer_key, product_key, sale_date, units, sales_value and currency.
It does not cover mapping_version or file name.
Reason: a re-sent identical sale should not look like a conflict only because the mapping version changed.
Rejected alternative: hash the whole mapped row including mapping_version and file name.
That would turn harmless replays into false conflicts.

## D4. Quarantine instead of overwrite

Status: ADOPTED
Choice: a conflicting row is quarantined and never overwrites a loaded row.
Reason: the project must be able to explain why a number changed. Silent overwrite destroys that explanation.
Rejected alternative: last write wins.
That hides conflicts and makes totals depend on arrival order.

## D5. Stop on partial state instead of repair

Status: ADOPTED
Choice: if a control record shows a run that started and never finished, the job stops with PARTIAL_STATE.
Reason: automatic repair requires assumptions the project cannot justify yet.
Stopping keeps the failure visible and keeps the data honest.
Rejected alternative: retry or clean up automatically.
That could duplicate or delete data and would need its own design.

## D6. Partial state identity spans all earlier runs

Status: ADOPTED
Choice: at startup, a STARTED control record with no later COMPLETED or REJECTED record for the same file identity stops the job.
File identity is run_id plus source_system plus mapping_version plus file_sha256, checked across all earlier runs.
Reason: a later run, or another file finishing, must never hide an unfinished file.
The plan wording could be read as being limited to the current run, where detection would never fire.
Rejected alternative: check only records written by the current run.
That would miss every real partial state left by an earlier run.

## D7. SKIPPED_REPLAY and REJECTED are single terminal records with NULL counts

Status: ADOPTED
Choice: a replayed file and a structurally rejected file each produce exactly one terminal control record.
Their row count columns are NULL, not zero.
They are outside the row and value sums.
Reason: zero would claim that we counted rows and found none.
NULL says the rows were deliberately not counted, which matches the rule that these files are outside the invariants.
Rejected alternative: write zeros.
That would make an uncounted file look like an empty one.

## D8. rows_in counts physical data lines

Status: ADOPTED
Choice: rows_in counts physical data lines, excluding the header and blank lines.
Blank lines are counted separately in blank_lines.
A line that cannot be parsed still counts as one row.
Reason: this keeps row counting exact and makes the row invariant checkable.
Rejected alternative: count parsed records only.
Unparseable lines would then vanish from the totals.

## D9. Amount policy: no rounding, invalid values are BAD_TYPE

Status: ADOPTED
Choice: a valid amount is a finite decimal with at most 2 decimal places after scaling that fits decimal(18,2).
NaN, Infinity, more than 2 decimals, or a value too large for decimal(18,2) is BAD_TYPE.
There is no silent cast to null.
Reason: rounding would change reported money without telling anyone, and null would hide a bad value inside a valid-looking row.
Rejected alternative: round to 2 decimals or coerce bad values to null.
Both hide input errors and make value reconciliation untrustworthy.

## D10. One documentation file per part of plan section 11

Status: ADOPTED
Choice: docs/ holds one file per named part of section 11. Together they are the one living documentation set.
Reason: each part has its own owner gate and its own review point.
Separate files keep the evidence and the teaching material easy to find.
Rejected alternative: one long document.
That makes gate-by-gate review and updating harder.

## D11. Generator writes fixed text, not random data

Status: ADOPTED for G1
Choice: generator.py uses only the Python standard library and writes the exact lines frozen in the fixture manifest.
There is no seed and no random value.
Running it creates data/ under the repo and writes exactly the two G1 files.
Importing it writes nothing.
Reason: the manifest was worked out by hand and is the source of truth. Fixed text makes the expected counts exact.
The plan describes a seeded generator. For these two fixtures a fixed transcript is stricter and simpler.
Rejected alternative: random generation with a seed in G1.
It would add a dependency on random library behaviour and make the frozen counts harder to defend.

## D12. Storage format and runtime

Status: OPEN
Choice: Delta Lake is named in the plan as the storage format.
Reason: the plan proposes Delta. The G1 smoke check and the G2 tests and pipeline ran on this runtime on 17 Nov 2026. D12 keeps its OPEN status only for any decision to move beyond this local container.
Compatibility with those earlier pins is not established.
Rejected alternative: decide now.
That would be a guess, which this project does not allow in the decision log.

## D13. Mapping by config

Status: ADOPTED
Choice: each feed has a JSON mapping config with a mapping version, column mapping, date handling, allowed currencies and value handling.
Reason: adding a feed should mean adding a config, not new pipeline code. This is the varied ingestion idea in miniature.
Rejected alternative: hard code each feed in the pipeline.
That grows code for every source and makes mapping changes harder to review.

## D14. G1 correction pass for overwrite safety and type clarity

Status: ADOPTED (17 November 2026)
Choice: the generator checks both targets first, raises FileExistsError naming the file, writes with mode "x", and refuses to run outside the expected repo path. retailer_key and product_key are non-nullable. units is long. sales_quarantine carries mapping_version. ingest_files carries an optional reason. Per-currency sums use decimal(38,2) while per-row sales_value stays decimal(18,2). Feed A uses required_source_fields. .gitignore covers Spark local output.
Reason: frozen fixtures must never be replaced by a second run. An empty key is MISSING_REQUIRED and must never load. An 18,2 sum over many rows can overflow, while a single row cannot. The two configs and the ignore list should read consistently.
Rejected alternative: keep mode "w" and rely on care. Care is not a guard.
This entry describes the G1 correction. The related code ran later in the G2 container run on 17 Nov 2026.

## 17 Nov 2026, runtime preparation

Status: IMAGE BUILT, SMOKE CHECK AND G2 RUNS DONE, 17 Nov 2026. The smoke check, the G2 tests and one G2 pipeline run all ran in the container.

- The Dockerfile copies the source into the image. The repo folder on the PC is not mounted into the container.
  Reason: this keeps the PC source separate from the container.
  Cost: the image must be rebuilt after a source change.
- The base image is the official python:3.13-slim-bookworm, pinned by index digest
  sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72.
  Source: the Docker Hub tag record for library/python 3.13-slim-bookworm, last pushed 2026-11-05, read on 17 Nov 2026.
  It matches the digest logged in an earlier local run on 14 Nov. The digest was read from the registry, not from memory.
- The pins are the same four as an earlier local project's requirements-spark.txt. Metadata compatibility was read from PyPI and the Spark 4.2.0 documentation.
  The smoke check ran on 17 Nov 2026, and the G2 tests and pipeline ran on this runtime.
- When the smoke check runs, Delta's Python helper makes Spark download the Delta jars from Maven Central at the first session.
  That is a network fetch at run time, in addition to the image pull, apt and pip.
- The smoke check is a runtime check only. It is not the pipeline.
  It compares the generated files with the manifest and does one three row Delta write and read inside the container.
- Run step used later: a fresh output folder on the PC mounted at /app/data, a named container, no automatic removal, and no cleanup without separate approval.
- The schema comment about decimal(38,2) was corrected. It is finite capacity, not a guarantee against overflow.

## 17 Nov 2026, G2 decisions (built and tested)

Status: BUILT AND TESTED ON 17 NOV 2026. 74 tests passed in the container, one pipeline run on both fixtures, report matches the manifest.

- Spark does the transformation work, Python holds the row rules as pure functions, and the file read is on the driver. Reason: this is the smallest version that is honestly a PySpark and Delta job on tiny files. The driver read is a stated limit, not a scale claim.
- In-file duplicate and conflict handling is in G2. Reason: the frozen manifest counts for both files already depend on it, and the standard table cannot hold two rows with one key. Cross-file identity, replay, structure rejection records and partial-state detection stay in G3.
- Text is never trimmed except for the emptiness test. Padded keys and padded currency stay exactly as written. Reason: no hidden normalisation, and the manifest does not need trimming.
- Input is UTF-8 with no BOM and LF line endings only. A CR byte or BOM is a structure problem. Reason: the raw line kept in quarantine must be exact.
- The control table is append-only history: STARTED then COMPLETED, two rows per file per run, never updated. Plan section 5 "one record per file per run" is read as one record per status. Reason: both event times are kept and evidence is never overwritten. A single updated row was the alternative and remains possible.
- The quarantine keeps parsed_currency and parsed_amount in nullable columns. Reason: the value check needs the sum of every valid amount, including rows that fail a later rule, without recomputing from the same data used to write.
- Reconciliation compares two independently computed sides: driver parse before write, and Delta read back filtered by the four identity columns. Reason: a check that compares a value with itself proves nothing.
- In-file identity uses a Spark window with count, min and max of content_hash and row_number. Reason: distinct aggregates over a window are rejected by Spark, and min and max answer the conflict question.
- Tests build their fixture lines from generator.FEED_A_LINES and FEED_B_LINES into tmp paths. Reason: generator.main() never overwrites and writes into the repo data folder, which tests must not depend on.
- The run report has a fixed string format. Reason: tests compare the exact lines.
- docs 03 and 04 are filled from the 17 Nov 2026 run, see docs\05_evidence_log.md. Reason: they must not present planned behaviour as evidence.
- The two configs name their required list differently (required_source_columns in Feed A, required_source_fields in Feed B). The code accepts exactly one of the two names and rejects a config with both or neither. Reason: found by reading the configs against the code before any run. The build scope had named only one of them.
- Numbers and dates are matched as ASCII digits only. Reason: the default regex digit class accepts other scripts and int() converts them.
- In-file identity window. The key is (source_system, record_id). A file run has one source, so resolve_in_file takes it as an argument and adds it to the rows it checks. Rows from different sources are never in one call. Found in the first G2 test run (17 tests failed on the missing column).
- Value totals. A quarantined row counts towards a currency total only if its amount parsed. The persisted side now follows the same rule as the expected side. Before, rows with no parsed amount formed an empty NONE group on the persisted side and Feed A's report showed a zero NONE line. A currency whose valid amounts net to zero keeps its line. Found in the second G2 test run.
