from decimal import Decimal

from conftest import CONFIG_B
from retail_feed_standardizer import mapping, validation

BASE = (
    '{"order_line_id":"O9001","merchant_id":"M01","product_id":"P900",'
    '"order_ts":"2026-10-31T09:00:00Z","qty":%s,"price_total":"1.00",'
    '"currency_code":"INR"}'
)

PRICE = (
    '{"order_line_id":"O9001","merchant_id":"M01","product_id":"P900",'
    '"order_ts":"2026-10-31T09:00:00Z","qty":1,"price_total":%s,'
    '"currency_code":"INR"}'
)


def validate_b(raw, line_no=1):
    return validation.validate_line(
        line_no, raw, mapping.load_config(CONFIG_B)
    )


def test_qty_float_text_rejected():
    assert validate_b(BASE % "2.0").reason == "BAD_TYPE"


def test_qty_exponent_text_rejected():
    assert validate_b(BASE % "1e0").reason == "BAD_TYPE"


def test_price_exponent_text_rejected():
    assert validate_b(PRICE % "1e3").reason == "BAD_TYPE"


def test_price_single_decimal_normalised():
    row = validate_b(PRICE % "10.0")
    assert row.reason is None
    assert row.sales_value == Decimal("10.00")


def test_price_three_decimals_rejected():
    assert validate_b(PRICE % '"10.005"').reason == "BAD_TYPE"


def test_qty_beyond_int64_rejected():
    assert validate_b(BASE % "9223372036854775808").reason == "BAD_TYPE"


def test_json_true_as_qty_is_bad_type():
    assert validate_b(BASE % "true").reason == "BAD_TYPE"
