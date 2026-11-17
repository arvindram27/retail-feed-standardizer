"""Content hash and in-file duplicate and conflict resolution.

The window uses count, min and max of content_hash only. Distinct window
aggregates are not used.
"""

import hashlib
import json

from pyspark.sql import Window
from pyspark.sql.functions import (
    col,
    count,
    lit,
    max as spark_max,
    min as spark_min,
    row_number,
    when,
)

DUPLICATE_IN_FILE = "DUPLICATE_IN_FILE"
CONFLICT_IN_FILE = "CONFLICT_IN_FILE"


def _date_text(value):
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def content_hash(row):
    """SHA-256 hex of the exact business field serialisation."""
    payload = [
        row["retailer_key"],
        row["product_key"],
        _date_text(row["sale_date"]),
        int(row["units"]),
        format(row["sales_value"], ".2f"),
        row["currency"],
    ]
    text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_in_file(df, source_system):
    """Add the in-file identity outcome to a validated row DataFrame.
    source_system is the one source of the file being run. The window key is
    (source_system, record_id)."""
    passed = df.filter(col("reason").isNull()).withColumn(
        "source_system", lit(source_system)
    )
    window = Window.partitionBy("source_system", "record_id")
    scored = (
        passed.withColumn("key_count", count("content_hash").over(window))
        .withColumn("hash_min", spark_min("content_hash").over(window))
        .withColumn("hash_max", spark_max("content_hash").over(window))
        .withColumn("rn", row_number().over(window.orderBy("line_no")))
    )
    identity = scored.withColumn(
        "identity_reason",
        when(col("key_count") == 1, lit(None).cast("string"))
        .when(
            col("hash_min") == col("hash_max"),
            when(col("rn") == 1, lit(None).cast("string"))
            .otherwise(lit(DUPLICATE_IN_FILE)),
        )
        .otherwise(lit(CONFLICT_IN_FILE)),
    ).select("line_no", "identity_reason")

    joined = df.join(identity, "line_no", "left")
    return (
        joined.withColumn(
            "reason",
            when(col("reason").isNull(), col("identity_reason"))
            .otherwise(col("reason")),
        )
        .drop("identity_reason")
    )
