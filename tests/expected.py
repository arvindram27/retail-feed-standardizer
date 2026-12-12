"""Frozen expected values.

These are manifest literals and the two hash digests stated in the build
scope. They are never computed by the code under test.
"""

FILE_A = {
    "rows_in": 14,
    "loaded": 4,
    "quarantined": 10,
    "blank_lines": 1,
}

FILE_A_REASONS = {
    "DUPLICATE_IN_FILE": 1,
    "CONFLICT_IN_FILE": 2,
    "BAD_TYPE": 1,
    "NEGATIVE_UNITS": 1,
    "NEGATIVE_VALUE": 1,
    "BAD_CURRENCY": 1,
    "FUTURE_DATE": 1,
    "BAD_RECORD": 1,
    "MISSING_REQUIRED": 1,
}

FILE_A_VALUES = {
    "INR": {"in": "1050.50", "loaded": "575.50", "quarantined": "475.00"},
    "USD": {"in": "20.00", "loaded": "0.00", "quarantined": "20.00"},
}

FILE_A_G3 = {
    "rows_in": 3,
    "loaded": 1,
    "quarantined": 2,
    "blank_lines": 0,
}

FILE_A_G3_REASONS = {
    "DUPLICATE_ACROSS_FILES": 1,
    "CONFLICT_ACROSS_FILES": 1,
}

FILE_A_G3_VALUES = {
    "INR": {"in": "390.50", "loaded": "90.00", "quarantined": "300.50"},
}

FILE_B = {
    "rows_in": 12,
    "loaded": 5,
    "quarantined": 7,
    "blank_lines": 0,
}

FILE_B_REASONS = {
    "BAD_RECORD": 1,
    "BAD_TYPE": 4,
    "BAD_CURRENCY": 1,
    "MISSING_REQUIRED": 1,
}

FILE_B_VALUES = {
    "INR": {"in": "3200.00", "loaded": "3200.00", "quarantined": "0.00"},
    "EUR": {"in": "90.00", "loaded": "0.00", "quarantined": "90.00"},
    "NONE": {"in": "45.00", "loaded": "0.00", "quarantined": "45.00"},
}

COMBINED = {
    "rows_in": 26,
    "loaded": 9,
    "quarantined": 17,
    "blank_lines": 1,
    "standard_rows": 9,
    "inr_loaded": "3775.50",
}

COMBINED_G3 = {
    "rows_in": 29,
    "loaded": 10,
    "quarantined": 19,
    "blank_lines": 1,
    "standard_rows": 10,
    "inr_loaded": "3865.50",
}

HASH_MELANGE = (
    "2a9fd0124d59e542de04d7e9b508ae76a68e74cff91255d16d22fcddb44f7bcb"
)
HASH_S01 = (
    "e93a54a53c5bf2c443fe6f5bfc3d5c9a585b0f8bd6ecd5d29be17b748cd99353"
)

REPORT_A = [
    "file=feed_a_store_pos_2026-10-30.csv status=COMPLETED rows_in=14 "
    "loaded=4 quarantined=10 blank_lines=1",
    "currency=INR in=1050.50 loaded=575.50 quarantined=475.00",
    "currency=USD in=20.00 loaded=0.00 quarantined=20.00",
]

REPORT_A_G3 = [
    "file=feed_a_store_pos_2026-10-31.csv status=COMPLETED rows_in=3 "
    "loaded=1 quarantined=2 blank_lines=0",
    "currency=INR in=390.50 loaded=90.00 quarantined=300.50",
]

REPORT_B = [
    "file=feed_b_ecommerce_2026-10-31.jsonl status=COMPLETED rows_in=12 "
    "loaded=5 quarantined=7 blank_lines=0",
    "currency=EUR in=90.00 loaded=0.00 quarantined=90.00",
    "currency=INR in=3200.00 loaded=3200.00 quarantined=0.00",
    "currency=NONE in=45.00 loaded=0.00 quarantined=45.00",
]

STANDARD_DTYPES = [
    ("source_system", "string"),
    ("record_id", "string"),
    ("retailer_key", "string"),
    ("product_key", "string"),
    ("sale_date", "date"),
    ("units", "bigint"),
    ("sales_value", "decimal(18,2)"),
    ("currency", "string"),
    ("content_hash", "string"),
    ("mapping_version", "string"),
    ("source_file", "string"),
    ("file_sha256", "string"),
    ("run_id", "string"),
]
