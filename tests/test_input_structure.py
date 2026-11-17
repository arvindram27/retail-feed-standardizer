from decimal import Decimal

import pytest

from conftest import CONFIG_A, CONFIG_B
from retail_feed_standardizer import (
    control,
    fileio,
    generator,
    mapping,
    pipeline,
    validation,
)


def a_config():
    return mapping.load_config(CONFIG_A)


def b_config():
    return mapping.load_config(CONFIG_B)


def a_bytes():
    return generator.render(generator.FEED_A_LINES).encode("utf-8")


def test_bom_is_a_structure_problem(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_bytes(b"\xef\xbb\xbf" + a_bytes())
    with pytest.raises(fileio.StructureError):
        fileio.read_source(path, a_config())


def test_crlf_is_a_structure_problem(tmp_path):
    path = tmp_path / "crlf.csv"
    text = generator.render(generator.FEED_A_LINES).replace("\n", "\r\n")
    path.write_bytes(text.encode("utf-8"))
    with pytest.raises(fileio.StructureError):
        fileio.read_source(path, a_config())


def test_blank_first_csv_line_is_a_structure_problem(tmp_path):
    path = tmp_path / "blank_header.csv"
    path.write_bytes(b"\n" + a_bytes())
    with pytest.raises(fileio.StructureError):
        fileio.read_source(path, a_config())


def test_json_bare_nan_is_bad_record():
    raw = (
        '{"order_line_id":"O1","merchant_id":"M01","product_id":"P1",'
        '"order_ts":"2026-10-31T09:00:00Z","qty":1,'
        '"price_total":NaN,"currency_code":"INR"}'
    )
    row = validation.validate_line(1, raw, b_config())
    assert row.reason == "BAD_RECORD"


def test_json_duplicate_keys_are_bad_record():
    raw = (
        '{"order_line_id":"O1","order_line_id":"O2","merchant_id":"M01",'
        '"product_id":"P1","order_ts":"2026-10-31T09:00:00Z","qty":1,'
        '"price_total":"1.00","currency_code":"INR"}'
    )
    row = validation.validate_line(1, raw, b_config())
    assert row.reason == "BAD_RECORD"


def json_line(order_ts):
    return (
        '{"order_line_id":"O1","merchant_id":"M01","product_id":"P1",'
        '"order_ts":"' + order_ts + '","qty":1,'
        '"price_total":"1.00","currency_code":"INR"}'
    )


def test_feed_b_date_only_rejected():
    row = validation.validate_line(1, json_line("2026-10-31"), b_config())
    assert row.reason == "BAD_TYPE"


def test_feed_b_no_zone_rejected():
    row = validation.validate_line(
        1, json_line("2026-10-31T09:00:00"), b_config()
    )
    assert row.reason == "BAD_TYPE"


def test_feed_a_single_digit_month_rejected():
    raw = "R1001,S01,1000000000011,2026-1-1,2,100.00,INR"
    row = validation.validate_line(2, raw, a_config())
    assert row.reason == "BAD_TYPE"


def test_sixteen_integer_digits_with_leading_zeros_accepted():
    raw = "R1001,S01,1000000000011,2026-10-30,2,0000000000000001.00,INR"
    row = validation.validate_line(2, raw, a_config())
    assert row.reason is None
    assert row.sales_value == Decimal("1.00")


def test_seventeen_significant_integer_digits_rejected():
    raw = (
        "R1001,S01,1000000000011,2026-10-30,2,"
        "10000000000000000.00,INR"
    )
    row = validation.validate_line(2, raw, a_config())
    assert row.reason == "BAD_TYPE"


def test_plus_sign_in_units_accepted():
    raw = "R1001,S01,1000000000011,2026-10-30,+2,100.00,INR"
    row = validation.validate_line(2, raw, a_config())
    assert row.reason is None
    assert row.units == 2


def test_padded_currency_is_bad_currency():
    raw = "R1001,S01,1000000000011,2026-10-30,2,100.00, INR"
    row = validation.validate_line(2, raw, a_config())
    assert row.reason == "BAD_CURRENCY"


def test_padded_key_stays_distinct():
    padded = validation.validate_line(
        2, " R1001,S01,1000000000011,2026-10-30,2,100.00,INR", a_config()
    )
    plain = validation.validate_line(
        3, "R1001,S01,1000000000011,2026-10-30,2,100.00,INR", a_config()
    )
    assert padded.record_id == " R1001"
    assert plain.record_id == "R1001"


def quarantine_rows(spark, tables, feed_a_file):
    run_id = control.new_run_id()
    pipeline.run_file(spark, CONFIG_A, feed_a_file, tables, run_id)
    frame = spark.read.format("delta").load(str(tables / "sales_quarantine"))
    return frame.collect()


def test_quarantine_keeps_parsed_currency_and_amount(
    spark, tables, feed_a_file
):
    rows = quarantine_rows(spark, tables, feed_a_file)
    by_raw = {row["raw_row"]: row for row in rows}

    usd = by_raw["R1009,S01,1000000000097,2026-10-30,1,20.00,USD"]
    assert usd["parsed_currency"] == "USD"
    assert usd["parsed_amount"] == Decimal("20.00")

    negative = by_raw["R1008,S01,1000000000080,2026-10-30,1,-5.00,INR"]
    assert negative["parsed_amount"] == Decimal("-5.00")

    bad_record = by_raw["R1011,S01,1000000000110"]
    assert bad_record["parsed_currency"] is None
    assert bad_record["parsed_amount"] is None

    missing = by_raw["R1012,S02,,2026-10-30,1,30.00,INR"]
    assert missing["parsed_currency"] == "INR"
    assert missing["parsed_amount"] == Decimal("30.00")
