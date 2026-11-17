from datetime import date

from conftest import CONFIG_A, CONFIG_B
from retail_feed_standardizer import mapping, validation


def validate_a(raw, line_no=2):
    return validation.validate_line(
        line_no, raw, mapping.load_config(CONFIG_A)
    )


def validate_b(raw, line_no=1):
    return validation.validate_line(
        line_no, raw, mapping.load_config(CONFIG_B)
    )


def test_feed_a_rejects_single_digit_month():
    row = validate_a("R1001,S01,1000000000011,2026-1-1,2,100.00,INR")
    assert row.reason == "BAD_TYPE"


def test_feed_a_accepts_strict_date():
    row = validate_a(
        "R1001,S01,1000000000011,2026-10-30,2,100.00,INR"
    )
    assert row.reason is None
    assert row.sale_date == date(2026, 10, 30)


def test_feed_b_utc_date_from_z():
    row = validate_b(
        '{"order_line_id":"O1","merchant_id":"M01","product_id":"P1",'
        '"order_ts":"2026-10-31T09:15:00Z","qty":1,'
        '"price_total":"1.00","currency_code":"INR"}'
    )
    assert row.reason is None
    assert row.sale_date == date(2026, 10, 31)


def test_feed_b_offset_changes_utc_date():
    assert mapping.parse_date_b("2026-10-31T23:30:00-05:00") == date(
        2026, 11, 1
    )


def test_feed_b_space_separator_rejected():
    row = validate_b(
        '{"order_line_id":"O1","merchant_id":"M01","product_id":"P1",'
        '"order_ts":"2026-10-31 09:15:00Z","qty":1,'
        '"price_total":"1.00","currency_code":"INR"}'
    )
    assert row.reason == "BAD_TYPE"


def test_feed_b_fraction_accepted():
    assert mapping.parse_date_b("2026-10-31T09:15:00.123456Z") == date(
        2026, 10, 31
    )
