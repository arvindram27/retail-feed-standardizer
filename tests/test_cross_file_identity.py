import datetime
from decimal import Decimal

from retail_feed_standardizer import identity, spark_session


def _validated_row(line_no, record_id, content_hash, reason):
    return (
        line_no, "raw", reason, record_id, "R1", "P1",
        datetime.date(2026, 10, 30), 1, Decimal("1.00"), "INR",
        Decimal("1.00"), "INR", content_hash,
    )


def _validated_frame(spark, rows):
    return spark.createDataFrame(
        [
            _validated_row(line_no, record_id, content_hash, reason)
            for line_no, record_id, content_hash, reason in rows
        ],
        spark_session.VALIDATED_SCHEMA,
    )


def _keys_frame(spark, pairs):
    return spark.createDataFrame(
        pairs, "record_id string, content_hash string"
    )


def _standard_row(source_system, record_id, content_hash):
    return (
        source_system, record_id, "R1", "P1", datetime.date(2026, 10, 30),
        1, Decimal("1.00"), "INR", content_hash, "v1", "file", "sha", "run",
    )


def test_resolve_across_files_marks_duplicate_and_conflict(spark):
    frame = _validated_frame(
        spark,
        [
            (1, "K1", "h1", None),
            (2, "K2", "h2", None),
            (3, "K3", "h3", None),
        ],
    )
    keys = _keys_frame(spark, [("K1", "h1"), ("K2", "other")])

    out = identity.resolve_across_files(frame, keys)
    reasons = {row.record_id: row.reason for row in out.collect()}

    assert reasons["K1"] == "DUPLICATE_ACROSS_FILES"
    assert reasons["K2"] == "CONFLICT_ACROSS_FILES"
    assert reasons["K3"] is None


def test_resolve_across_files_leaves_row_rule_reason_alone(spark):
    frame = _validated_frame(
        spark, [(1, "K1", "h1", "NEGATIVE_UNITS")]
    )
    keys = _keys_frame(spark, [("K1", "h1")])

    out = identity.resolve_across_files(frame, keys)

    assert out.collect()[0].reason == "NEGATIVE_UNITS"


def test_resolve_across_files_returns_the_input_columns(spark):
    frame = _validated_frame(spark, [(1, "K1", "h1", None)])
    keys = _keys_frame(spark, [("K1", "h1")])

    out = identity.resolve_across_files(frame, keys)

    assert out.columns == frame.columns


def test_load_standard_keys_is_empty_when_the_table_is_absent(
    spark, tmp_path
):
    keys = identity.load_standard_keys(
        spark, str(tmp_path / "sales_standard"), "store_pos"
    )

    assert keys.columns == ["record_id", "content_hash"]
    assert keys.count() == 0


def test_load_standard_keys_reads_only_the_files_source(spark, tmp_path):
    frame = spark.createDataFrame(
        [
            _standard_row("store_pos", "K1", "h1"),
            _standard_row("ecommerce", "K1", "h9"),
        ],
        spark_session.STANDARD_SCHEMA,
    )
    path = str(tmp_path / "sales_standard")
    frame.write.format("delta").mode("append").save(path)

    keys = identity.load_standard_keys(spark, path, "store_pos")
    rows = keys.collect()

    assert len(rows) == 1
    assert rows[0]["record_id"] == "K1"
    assert rows[0]["content_hash"] == "h1"


def test_resolve_across_files_conflicting_stored_hashes_are_a_conflict(
    spark,
):
    frame = _validated_frame(spark, [(1, "K1", "h1", None)])
    keys = _keys_frame(spark, [("K1", "h1"), ("K1", "h2")])

    out = identity.resolve_across_files(frame, keys)

    assert out.collect()[0].reason == "CONFLICT_ACROSS_FILES"


def test_resolve_across_files_does_not_change_the_row_count(spark):
    frame = _validated_frame(
        spark,
        [
            (1, "K1", "h1", None),
            (2, "K9", "h9", None),
        ],
    )
    keys = _keys_frame(spark, [("K1", "h1"), ("K1", "h1")])

    out = identity.resolve_across_files(frame, keys)

    assert out.count() == frame.count()


def test_freeze_keeps_the_result_after_the_standard_table_changes(
    spark, tmp_path
):
    stored = spark.createDataFrame(
        [_standard_row("store_pos", "R1", "h1")],
        spark_session.STANDARD_SCHEMA,
    )
    path = str(tmp_path / "sales_standard")
    stored.write.format("delta").mode("append").save(path)

    validated = _validated_frame(
        spark,
        [
            (1, "R1", "h1", None),
            (2, "R9", "h9", None),
        ],
    )
    keys = identity.load_standard_keys(spark, path, "store_pos")
    resolved = identity.resolve_across_files(validated, keys)
    frozen = identity.freeze(spark, resolved)

    added = spark.createDataFrame(
        [_standard_row("store_pos", "R9", "h9")],
        spark_session.STANDARD_SCHEMA,
    )
    added.write.format("delta").mode("append").save(path)

    reasons = {row["record_id"]: row["reason"] for row in frozen.collect()}
    assert reasons["R1"] == "DUPLICATE_ACROSS_FILES"
    assert reasons["R9"] is None
    assert frozen.count() == 2
    assert frozen.columns == validated.columns

    frozen_empty = identity.freeze(spark, validated.limit(0))
    assert frozen_empty.count() == 0
    assert frozen_empty.columns == validated.columns
