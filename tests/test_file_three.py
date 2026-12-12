from collections import Counter
from decimal import Decimal

from conftest import CONFIG_A, CONFIG_B
import expected as values
from retail_feed_standardizer import control, pipeline


def _run(spark, tables, feed_file):
    run_id = control.new_run_id()
    return pipeline.run_file(spark, CONFIG_A, feed_file, tables, run_id)


def _quarantine_reasons(spark, tables):
    frame = spark.read.format("delta").load(str(tables / "sales_quarantine"))
    return Counter(
        row["reason_code"] for row in frame.select("reason_code").collect()
    )


def _merged(*reason_counts):
    totals = {}
    for counts in reason_counts:
        for reason, count in counts.items():
            totals[reason] = totals.get(reason, 0) + count
    return totals


def test_file_three_summary_and_report(
    spark, tables, feed_a_file, feed_a_g3_file
):
    _run(spark, tables, feed_a_file)
    summary = _run(spark, tables, feed_a_g3_file)

    assert summary["rows_in"] == values.FILE_A_G3["rows_in"]
    assert summary["rows_loaded"] == values.FILE_A_G3["loaded"]
    assert summary["rows_quarantined"] == values.FILE_A_G3["quarantined"]
    assert summary["blank_lines"] == values.FILE_A_G3["blank_lines"]
    assert summary["report"] == values.REPORT_A_G3


def test_file_three_reason_counts(
    spark, tables, feed_a_file, feed_a_g3_file
):
    _run(spark, tables, feed_a_file)
    before = _quarantine_reasons(spark, tables)
    _run(spark, tables, feed_a_g3_file)
    after = _quarantine_reasons(spark, tables)

    added = {}
    for reason in set(after) | set(before):
        difference = after[reason] - before[reason]
        if difference:
            added[reason] = difference

    assert added == values.FILE_A_G3_REASONS


def test_file_three_value_totals(
    spark, tables, feed_a_file, feed_a_g3_file
):
    _run(spark, tables, feed_a_file)
    summary = _run(spark, tables, feed_a_g3_file)

    for currency, totals in values.FILE_A_G3_VALUES.items():
        actual = summary["currencies"][currency]
        assert format(actual["in"], ".2f") == totals["in"]
        assert format(actual["loaded"], ".2f") == totals["loaded"]
        assert format(actual["quarantined"], ".2f") == totals["quarantined"]


def test_file_three_does_not_overwrite_standard(
    spark, tables, feed_a_file, feed_a_g3_file
):
    _run(spark, tables, feed_a_file)
    _run(spark, tables, feed_a_g3_file)

    frame = spark.read.format("delta").load(str(tables / "sales_standard"))
    assert frame.count() == values.FILE_A["loaded"] + values.FILE_A_G3["loaded"]

    rows = {
        row["record_id"]: row
        for row in frame.filter(
            frame.record_id.isin("R1002", "R1003")
        ).collect()
    }
    assert rows["R1002"]["units"] == 3
    assert rows["R1002"]["sales_value"] == Decimal("150.50")
    assert rows["R1003"]["units"] == 1
    assert rows["R1003"]["sales_value"] == Decimal("75.00")


def test_three_file_reason_totals(
    spark, tables, tmp_path, feed_a_file, feed_a_g3_file, feed_b_file
):
    run_id = control.new_run_id()
    pipeline.run_all(
        spark, [CONFIG_A, CONFIG_B], tmp_path, tables, run_id
    )

    reasons = _quarantine_reasons(spark, tables)

    assert dict(reasons) == _merged(
        values.FILE_A_REASONS,
        values.FILE_A_G3_REASONS,
        values.FILE_B_REASONS,
    )
    assert sum(reasons.values()) == values.COMBINED_G3["quarantined"]
