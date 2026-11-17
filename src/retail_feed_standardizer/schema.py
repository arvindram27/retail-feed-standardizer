"""Column definitions for the three tables.

Definitions only. No reads, writes, Spark imports or logic belong here.

Table purposes
    sales_standard      valid canonical rows, one row per source record
    sales_quarantine    rows that failed a rule, with one reason code
    ingest_files        control history, one record per status per file per run

Control record rules carried by these definitions
    SKIPPED_REPLAY and REJECTED are single terminal records.
    For those two statuses the row count columns are NULL, not zero,
    and they are outside the row and value sums.
"""

# Column shape: (name, type, nullable)
#
# Types are written as storage-neutral names. The physical Delta types are
# the ones the G1c runtime smoke check settled: Python 3.13.18, PySpark 4.2.0,
# delta-spark 4.4.1, Java 17.0.21.

SALES_STANDARD_COLUMNS = (
    ("source_system", "string", False),
    ("record_id", "string", False),
    ("retailer_key", "string", False),
    ("product_key", "string", False),
    ("sale_date", "date", False),
    ("units", "long", False),
    ("sales_value", "decimal(18,2)", False),
    ("currency", "string", False),
    ("content_hash", "string", False),
    ("mapping_version", "string", False),
    ("source_file", "string", False),
    ("file_sha256", "string", False),
    ("run_id", "string", False),
)

SALES_QUARANTINE_COLUMNS = (
    ("source_system", "string", False),
    ("mapping_version", "string", False),
    ("record_id", "string", True),
    ("raw_row", "string", False),
    ("parsed_currency", "string", True),
    ("parsed_amount", "decimal(18,2)", True),
    ("source_file", "string", False),
    ("file_sha256", "string", False),
    ("reason_code", "string", False),
    ("run_id", "string", False),
)

INGEST_FILES_COLUMNS = (
    ("file_name", "string", False),
    ("source_system", "string", False),
    ("mapping_version", "string", False),
    ("file_sha256", "string", False),
    ("run_id", "string", False),
    ("status", "string", False),
    ("reason", "string", True),
    ("rows_in", "long", True),
    ("rows_loaded", "long", True),
    ("rows_quarantined", "long", True),
    ("blank_lines", "long", True),
    # Per-row sales_value stays decimal(18,2). The per-currency sums use
    # decimal(38,2), which is much wider but still finite.
    (
        "value_totals_by_currency",
        "array<struct<currency:string,"
        "value_parseable_in:decimal(38,2),"
        "value_loaded:decimal(38,2),"
        "value_quarantined_parseable:decimal(38,2)>>",
        True,
    ),
    ("started_at", "timestamp", False),
    ("finished_at", "timestamp", True),
)

STATUS_STARTED = "STARTED"
STATUS_COMPLETED = "COMPLETED"
STATUS_REJECTED = "REJECTED"
STATUS_SKIPPED_REPLAY = "SKIPPED_REPLAY"

STATUSES = (
    STATUS_STARTED,
    STATUS_COMPLETED,
    STATUS_REJECTED,
    STATUS_SKIPPED_REPLAY,
)

# Partial state detection uses this identity across all earlier runs.
# A STARTED record stops the job if no later COMPLETED or REJECTED record
# shares the same identity.
CONTROL_FILE_IDENTITY_COLUMNS = (
    "run_id",
    "source_system",
    "mapping_version",
    "file_sha256",
)
