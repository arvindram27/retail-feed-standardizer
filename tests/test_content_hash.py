from datetime import date
from decimal import Decimal

from retail_feed_standardizer import identity
import expected


def row(retailer_key, record_product="1000000000011"):
    return {
        "retailer_key": retailer_key,
        "product_key": record_product,
        "sale_date": date(2026, 10, 30),
        "units": 2,
        "sales_value": Decimal("100.00"),
        "currency": "INR",
    }


def test_hash_literal_with_non_ascii_retailer_key():
    assert identity.content_hash(row("Mélange Store")) == expected.HASH_MELANGE


def test_hash_literal_with_ascii_retailer_key():
    assert identity.content_hash(row("S01")) == expected.HASH_S01


def test_hash_is_stable():
    first = identity.content_hash(row("S01"))
    second = identity.content_hash(row("S01"))
    assert first == second


def test_hash_ignores_mapping_version():
    value = row("S01")
    value["mapping_version"] = "store_pos_v2"
    assert identity.content_hash(value) == expected.HASH_S01
