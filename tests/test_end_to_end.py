from collections import Counter
from decimal import Decimal

from conftest import CONFIG_A, CONFIG_B, write_lines
import expected as values
from retail_feed_standardizer import control, generator, pipeline


def run_one(spark, tables, config, feed_file):
    run_id = control.new_run_id()
    return pipeline.run_file(spark, config, feed_file, tables, run_id)


def test_file_a_summary_and_report(spark, tables, feed_a_file):
    summary = run_one(spark, tables, CONFIG_A, feed_a_file)
    assert summary["rows_in"] == values.FILE_A["rows_in"]
    assert summary["rows_loaded"] == values.FILE_A["loaded"]
    assert summary["rows_quarantined"] == values.FILE_A["quarantined"]
    assert summary["blank_lines"] == values.FILE_A["blank_lines"]
    assert summary["report"] == values.REPORT_A


def test_file_a_reason_counts(spark, tables, feed_a_file):
    run_one(spark, tables, CONFIG_A, feed_a_file)
    frame = spark.read.format("delta").load(str(tables / "sales_quarantine"))
    reasons = Counter(
        row["reason_code"] for row in frame.select("reason_code").collect()
    )
    assert dict(reasons) == values.FILE_A_REASONS


def test_file_a_value_totals(spark, tables, feed_a_file):
    summary = run_one(spark, tables, CONFIG_A, feed_a_file)
    for currency, totals in values.FILE_A_VALUES.items():
        actual = summary["currencies"][currency]
        assert format(actual["in"], ".2f") == totals["in"]
        assert format(actual["loaded"], ".2f") == totals["loaded"]
        assert format(actual["quarantined"], ".2f") == totals["quarantined"]


def test_output_schema_names_and_types(spark, tables, feed_a_file):
    run_one(spark, tables, CONFIG_A, feed_a_file)
    frame = spark.read.format("delta").load(str(tables / "sales_standard"))
    print(frame.schema)
    assert frame.dtypes == values.STANDARD_DTYPES


def test_standard_keys_are_unique(spark, tables, feed_a_file):
    run_one(spark, tables, CONFIG_A, feed_a_file)
    frame = spark.read.format("delta").load(str(tables / "sales_standard"))
    assert frame.count() == 4
    assert frame.select("source_system", "record_id").distinct().count() == 4


def test_file_b_summary_and_report(spark, tables, feed_b_file):
    summary = run_one(spark, tables, CONFIG_B, feed_b_file)
    assert summary["rows_in"] == values.FILE_B["rows_in"]
    assert summary["rows_loaded"] == values.FILE_B["loaded"]
    assert summary["rows_quarantined"] == values.FILE_B["quarantined"]
    assert summary["blank_lines"] == values.FILE_B["blank_lines"]
    assert summary["report"] == values.REPORT_B


def test_file_b_reason_counts(spark, tables, feed_b_file):
    run_one(spark, tables, CONFIG_B, feed_b_file)
    frame = spark.read.format("delta").load(str(tables / "sales_quarantine"))
    reasons = Counter(
        row["reason_code"] for row in frame.select("reason_code").collect()
    )
    assert dict(reasons) == values.FILE_B_REASONS


def test_all_files_in_name_order(spark, tables, tmp_path):
    write_lines(
        tmp_path, generator.FEED_A_LINES, generator.FEED_A_FILE_NAME
    )
    write_lines(
        tmp_path, generator.FEED_A_G3_LINES, generator.FEED_A_G3_FILE_NAME
    )
    write_lines(
        tmp_path, generator.FEED_B_LINES, generator.FEED_B_FILE_NAME
    )
    run_id = control.new_run_id()
    summaries = pipeline.run_all(
        spark, [CONFIG_A, CONFIG_B], tmp_path, tables, run_id
    )

    assert [item["file_name"] for item in summaries] == [
        generator.FEED_A_FILE_NAME,
        generator.FEED_A_G3_FILE_NAME,
        generator.FEED_B_FILE_NAME,
    ]
    assert sum(item["rows_in"] for item in summaries) == values.COMBINED_G3[
        "rows_in"
    ]
    assert sum(item["rows_loaded"] for item in summaries) == values.COMBINED_G3[
        "loaded"
    ]
    assert sum(
        item["rows_quarantined"] for item in summaries
    ) == values.COMBINED_G3["quarantined"]
    assert sum(item["blank_lines"] for item in summaries) == values.COMBINED_G3[
        "blank_lines"
    ]

    frame = spark.read.format("delta").load(str(tables / "sales_standard"))
    assert frame.count() == values.COMBINED_G3["standard_rows"]
    total = frame.filter(frame.currency == "INR").agg(
        {"sales_value": "sum"}
    ).collect()[0][0]
    assert total == Decimal(values.COMBINED_G3["inr_loaded"])
