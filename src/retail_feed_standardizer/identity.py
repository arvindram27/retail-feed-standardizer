"""Content hash, and in-file and cross-file duplicate and conflict resolution.

The window uses count, min and max of content_hash only. Distinct window
aggregates are not used.
"""

import hashlib
import json
from pathlib import Path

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
DUPLICATE_ACROSS_FILES = "DUPLICATE_ACROSS_FILES"
CONFLICT_ACROSS_FILES = "CONFLICT_ACROSS_FILES"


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


def load_standard_keys(spark, standard_path, source_system):
    """Return the record ids and content hashes already loaded for one source.

    The standard table does not exist on the first file of a fresh table
    root, so an absent path returns an empty frame with the same two columns.
    """
    if not Path(standard_path).exists():
        return spark.createDataFrame(
            [], "record_id string, content_hash string"
        )
    return (
        spark.read.format("delta")
        .load(standard_path)
        .filter(col("source_system") == source_system)
        .select("record_id", "content_hash")
    )


def resolve_across_files(df, standard_keys):
    """Add the cross-file identity outcome to rows whose reason is still null.

    standard_keys must already be filtered to this file's source_system, so
    the join key is record_id alone. df is the frame returned by
    resolve_in_file and has no source_system column.

    A stored id that holds two different hashes is a conflict, never a
    duplicate. The output keeps exactly the input columns, in input order,
    and one output row per input row.
    """
    keys = standard_keys.groupBy("record_id").agg(
        spark_min("content_hash").alias("stored_hash_min"),
        spark_max("content_hash").alias("stored_hash_max"),
    )
    joined = df.join(keys, "record_id", "left")
    return joined.withColumn(
        "reason",
        when(col("reason").isNotNull(), col("reason"))
        .when(col("stored_hash_min").isNull(), lit(None).cast("string"))
        .when(
            (col("content_hash") == col("stored_hash_min"))
            & (col("stored_hash_min") == col("stored_hash_max")),
            lit(DUPLICATE_ACROSS_FILES),
        )
        .otherwise(lit(CONFLICT_ACROSS_FILES)),
    ).select(*df.columns)


def freeze(spark, df):
    """Return df as a fixed local frame, one evaluation, same schema.

    Collects the rows to the driver and rebuilds the frame from them with
    the explicit schema of df, so later table writes cannot change it. An
    empty frame keeps its columns. Suitable for the size of one input file.
    """
    rows = df.collect()
    return spark.createDataFrame(rows, df.schema)
