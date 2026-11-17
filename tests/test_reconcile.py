from decimal import Decimal

import pytest
from pyspark.sql import Row

from conftest import CONFIG_A
from retail_feed_standardizer import (
    control,
    pipeline,
    reconcile,
    spark_session,
)


def run_a(spark, tables, feed_a_file):
    run_id = control.new_run_id()
    summary = pipeline.run_file(
        spark, CONFIG_A, feed_a_file, tables, run_id
    )
    rows = control.read_control(
        spark, str(tables / "ingest_files")
    ).collect()
    started = [row for row in rows if row["status"] == "STARTED"][0]
    identity = {
        "run_id": started["run_id"],
        "source_system": started["source_system"],
        "mapping_version": started["mapping_version"],
        "file_sha256": started["file_sha256"],
    }
    expected = {
        currency: Decimal(totals["in"])
        for currency, totals in summary["currencies"].items()
    }
    return identity, expected


def test_row_check_fails_on_mismatch():
    with pytest.raises(reconcile.ReconciliationError, match="ROW_CHECK"):
        reconcile.check_row(
            15, {"rows_loaded": 4, "rows_quarantined": 10}
        )


def test_value_check_fails_on_mismatch():
    with pytest.raises(reconcile.ReconciliationError, match="VALUE_CHECK"):
        reconcile.check_value(
            {"INR": Decimal("1.00")},
            {"standard": {"INR": Decimal("0.00")}, "quarantine": {}},
        )


def test_value_check_catches_tampered_quarantine_amount(
    spark, tables, feed_a_file
):
    identity, expected = run_a(spark, tables, feed_a_file)
    paths = pipeline.table_paths(tables)

    tampered_row = Row(
        source_system=identity["source_system"],
        mapping_version=identity["mapping_version"],
        record_id="R9999",
        raw_row="TAMPER",
        parsed_currency="INR",
        parsed_amount=Decimal("999.00"),
        source_file="tamper",
        file_sha256=identity["file_sha256"],
        reason_code="BAD_TYPE",
        run_id=identity["run_id"],
    )
    frame = spark.createDataFrame([tampered_row], spark_session.QUARANTINE_SCHEMA)
    frame.write.format("delta").mode("append").save(paths["quarantine"])

    tampered = reconcile.persisted_totals(spark, paths, identity)
    with pytest.raises(reconcile.ReconciliationError, match="VALUE_CHECK"):
        reconcile.check_value(expected, tampered)


def test_persisted_quarantine_totals_follow_parsed_amounts(
    spark, tables, feed_a_file
):
    identity, _ = run_a(spark, tables, feed_a_file)
    paths = pipeline.table_paths(tables)

    def make(record_id, amount):
        return Row(
            source_system=identity["source_system"],
            mapping_version=identity["mapping_version"],
            record_id=record_id,
            raw_row="EXTRA",
            parsed_currency="EUR",
            parsed_amount=Decimal(amount),
            source_file="extra",
            file_sha256=identity["file_sha256"],
            reason_code="BAD_CURRENCY",
            run_id=identity["run_id"],
        )

    frame = spark.createDataFrame(
        [make("R9001", "5.00"), make("R9002", "-5.00")],
        spark_session.QUARANTINE_SCHEMA,
    )
    frame.write.format("delta").mode("append").save(paths["quarantine"])

    persisted = reconcile.persisted_totals(spark, paths, identity)
    assert "NONE" not in persisted["quarantine"]
    assert persisted["quarantine"]["EUR"] == Decimal("0.00")
    assert persisted["rows_quarantined"] == 12
