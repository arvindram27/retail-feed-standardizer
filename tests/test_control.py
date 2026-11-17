from conftest import CONFIG_A
from retail_feed_standardizer import control, pipeline


def control_rows(spark, tables, feed_a_file):
    run_id = control.new_run_id()
    pipeline.run_file(spark, CONFIG_A, feed_a_file, tables, run_id)
    return control.read_control(
        spark, str(tables / "ingest_files")
    ).collect()


def test_one_started_and_one_completed_row(spark, tables, feed_a_file):
    rows = control_rows(spark, tables, feed_a_file)
    assert len(rows) == 2
    statuses = sorted(row["status"] for row in rows)
    assert statuses == ["COMPLETED", "STARTED"]


def test_started_counts_and_totals_are_null(spark, tables, feed_a_file):
    rows = control_rows(spark, tables, feed_a_file)
    started = [row for row in rows if row["status"] == "STARTED"][0]
    assert started["rows_in"] is None
    assert started["rows_loaded"] is None
    assert started["rows_quarantined"] is None
    assert started["blank_lines"] is None
    assert started["value_totals_by_currency"] is None
    assert started["finished_at"] is None


def test_completed_counts_match_the_manifest(spark, tables, feed_a_file):
    rows = control_rows(spark, tables, feed_a_file)
    completed = [row for row in rows if row["status"] == "COMPLETED"][0]
    assert completed["rows_in"] == 14
    assert completed["rows_loaded"] == 4
    assert completed["rows_quarantined"] == 10
    assert completed["blank_lines"] == 1
    assert completed["reason"] is None


def test_identity_columns_are_filled_and_match(spark, tables, feed_a_file):
    rows = control_rows(spark, tables, feed_a_file)
    started = [row for row in rows if row["status"] == "STARTED"][0]
    completed = [row for row in rows if row["status"] == "COMPLETED"][0]
    for column in (
        "run_id",
        "source_system",
        "mapping_version",
        "file_sha256",
    ):
        assert started[column] is not None
        assert started[column] == completed[column]
    assert started["file_name"] == "feed_a_store_pos_2026-10-30.csv"
