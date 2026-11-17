from decimal import Decimal

import pytest

from conftest import CONFIG_B
from retail_feed_standardizer import mapping, validation

BASE = (
    '{"order_line_id":"O9001","merchant_id":"M01","product_id":"P900",'
    '"order_ts":"2026-10-31T09:00:00Z","qty":1,"price_total":%s,'
    '"currency_code":"INR"}'
)


def validate_b(raw, line_no=1):
    return validation.validate_line(
        line_no, raw, mapping.load_config(CONFIG_B)
    )


def test_three_decimals_rejected():
    row = validate_b(BASE % '"10.005"')
    assert row.reason == "BAD_TYPE"


def test_nan_string_rejected():
    row = validate_b(BASE % '"NaN"')
    assert row.reason == "BAD_TYPE"


def test_exponent_text_rejected():
    row = validate_b(BASE % "1e3")
    assert row.reason == "BAD_TYPE"


def test_seventeen_integer_digits_rejected():
    row = validate_b(BASE % '"10000000000000000.00"')
    assert row.reason == "BAD_TYPE"


def test_negative_amount_is_valid_amount_then_negative_value():
    row = validate_b(BASE % '"-5.00"')
    assert row.reason == "NEGATIVE_VALUE"
    assert row.parsed_amount == Decimal("-5.00")


def test_single_decimal_normalised_to_two():
    row = validate_b(BASE % '"10.0"')
    assert row.reason is None
    assert row.sales_value == Decimal("10.00")


def test_negative_zero_is_zero_and_not_negative():
    row = validate_b(BASE % '"-0.00"')
    assert row.reason is None
    assert row.sales_value == Decimal("0.00")


def test_non_ascii_digits_are_rejected():
    with pytest.raises(ValueError):
        mapping.parse_units("\u0663")
    with pytest.raises(ValueError):
        mapping.parse_amount("\u0663.00")
    with pytest.raises(ValueError):
        mapping.parse_date_a("\u0662\u0660\u0662\u0666-10-30")
