"""Append-only control history.

Two rows per completed file run: STARTED, then COMPLETED. Rows are never
updated. Counts and totals are NULL on STARTED.
"""

from datetime import datetime, timezone
from uuid import uuid4

from pyspark.sql import Row

from . import schema, spark_session


def new_run_id():
    """Return a new run identifier."""
    return uuid4().hex


def now_utc():
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


def started_row(file_name, source_system, mapping_version, file_sha256,
                run_id):
    """Build the STARTED control row. Counts and totals are NULL."""
    return Row(
        file_name=file_name,
        source_system=source_system,
        mapping_version=mapping_version,
        file_sha256=file_sha256,
        run_id=run_id,
        status=schema.STATUS_STARTED,
        reason=None,
        rows_in=None,
        rows_loaded=None,
        rows_quarantined=None,
        blank_lines=None,
        value_totals_by_currency=None,
        started_at=now_utc(),
        finished_at=None,
    )


def completed_row(file_name, source_system, mapping_version, file_sha256,
                  run_id, rows_in, rows_loaded, rows_quarantined,
                  blank_lines, value_totals, started_at):
    """Build the COMPLETED control row with counts and totals."""
    return Row(
        file_name=file_name,
        source_system=source_system,
        mapping_version=mapping_version,
        file_sha256=file_sha256,
        run_id=run_id,
        status=schema.STATUS_COMPLETED,
        reason=None,
        rows_in=rows_in,
        rows_loaded=rows_loaded,
        rows_quarantined=rows_quarantined,
        blank_lines=blank_lines,
        value_totals_by_currency=value_totals,
        started_at=started_at,
        finished_at=now_utc(),
    )


def append_control(spark, path, record):
    """Append one control row as its own Delta transaction."""
    frame = spark.createDataFrame([record], schema=spark_session.CONTROL_SCHEMA)
    frame.write.format("delta").mode("append").save(path)


def read_control(spark, path):
    """Read the control table."""
    return spark.read.format("delta").load(path)
