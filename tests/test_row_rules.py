from collections import Counter
import datetime
import json
from decimal import Decimal
from pathlib import Path

import pytest

from conftest import CONFIG_A, CONFIG_B
from retail_feed_standardizer import control, mapping, pipeline, validation


def validate_a(raw, line_no=2):
    return validation.validate_line(
        line_no, raw, mapping.load_config(CONFIG_A)
    )


def run_a(spark, tables, feed_a_file):
    run_id = control.new_run_id()
    pipeline.run_file(spark, CONFIG_A, feed_a_file, tables, run_id)
    frame = spark.read.format("delta").load(str(tables / "sales_quarantine"))
    return Counter(
        row["reason_code"] for row in frame.select("reason_code").collect()
    )


def test_bad_record_counts_as_one_row():
    row = validate_a("R1011,S01,1000000000110")
    assert row.reason == "BAD_RECORD"
    assert row.record_id is None


def test_missing_required_empty_gtin():
    row = validate_a("R1012,S02,,2026-10-30,1,30.00,INR")
    assert row.reason == "MISSING_REQUIRED"


def test_bad_type_units_text():
    row = validate_a("R1006,S02,1000000000066,2026-10-30,two,40.00,INR")
    assert row.reason == "BAD_TYPE"


def test_negative_units():
    row = validate_a("R1007,S02,1000000000073,2026-10-30,-1,10.00,INR")
    assert row.reason == "NEGATIVE_UNITS"


def test_negative_value():
    row = validate_a(
        "R1008,S01,1000000000080,2026-10-30,1,-5.00,INR"
    )
    assert row.reason == "NEGATIVE_VALUE"


def test_bad_currency_usd():
    row = validate_a(
        "R1009,S01,1000000000097,2026-10-30,1,20.00,USD"
    )
    assert row.reason == "BAD_CURRENCY"


def test_future_date():
    row = validate_a(
        "R1010,S02,1000000000103,2026-12-01,1,60.00,INR"
    )
    assert row.reason == "FUTURE_DATE"


def test_reason_order_bad_record_before_missing():
    row = validate_a("R1011,S01,1000000000110")
    assert row.reason == "BAD_RECORD"


def test_duplicate_in_file_keeps_one(spark, tables, feed_a_file):
    reasons = run_a(spark, tables, feed_a_file)
    assert reasons["DUPLICATE_IN_FILE"] == 1


def test_conflict_in_file_quarantines_all(spark, tables, feed_a_file):
    reasons = run_a(spark, tables, feed_a_file)
    assert reasons["CONFLICT_IN_FILE"] == 2


def test_loaded_count_for_file_a(spark, tables, feed_a_file):
    run_id = control.new_run_id()
    summary = pipeline.run_file(
        spark, CONFIG_A, feed_a_file, tables, run_id
    )
    assert summary["rows_loaded"] == 4
    assert summary["rows_quarantined"] == 10


def _config_variant(tmp_path, mutate):
    config = json.loads(Path(CONFIG_B).read_text(encoding="utf-8"))
    mutate(config)
    path = tmp_path / "variant.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def test_both_feed_configs_load():
    assert mapping.required_fields(mapping.load_config(CONFIG_A))[0] == "receipt_line_id"
    assert mapping.required_fields(mapping.load_config(CONFIG_B))[0] == "order_line_id"


def test_config_with_both_required_keys_is_rejected(tmp_path):
    def both(config):
        config["required_source_columns"] = list(config["required_source_fields"])

    with pytest.raises(mapping.ConfigError):
        mapping.load_config(_config_variant(tmp_path, both))


def test_config_with_neither_required_key_is_rejected(tmp_path):
    def neither(config):
        del config["required_source_fields"]

    with pytest.raises(mapping.ConfigError):
        mapping.load_config(_config_variant(tmp_path, neither))


@pytest.mark.parametrize(
    "bad", [[], "order_line_id", ["order_line_id", ""], ["order_line_id", 5]]
)
def test_config_with_bad_required_list_is_rejected(tmp_path, bad):
    def set_bad(config):
        config["required_source_fields"] = bad

    with pytest.raises(mapping.ConfigError):
        mapping.load_config(_config_variant(tmp_path, set_bad))


def test_resolve_in_file_uses_only_validated_columns(spark):
    from retail_feed_standardizer import identity, spark_session

    def make(line_no, record_id, content_hash):
        return (
            line_no, "raw", None, record_id, "R1", "P1",
            datetime.date(2026, 10, 30), 1, Decimal("1.00"), "INR",
            Decimal("1.00"), "INR", content_hash,
        )

    frame = spark.createDataFrame(
        [
            make(1, "K1", "h1"),
            make(2, "K1", "h1"),
            make(3, "K2", "h2"),
            make(4, "K2", "h3"),
            make(5, "K3", "h4"),
        ],
        spark_session.VALIDATED_SCHEMA,
    )
    assert "source_system" not in frame.columns
    out = identity.resolve_in_file(frame, "feed_a")
    reasons = {row.line_no: row.reason for row in out.collect()}
    assert sorted(
        [reasons[1], reasons[2]], key=lambda value: value or ""
    ) == [None, "DUPLICATE_IN_FILE"]
    assert reasons[3] == "CONFLICT_IN_FILE"
    assert reasons[4] == "CONFLICT_IN_FILE"
    assert reasons[5] is None
    assert "source_system" not in out.columns
