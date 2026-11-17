"""Explicit Spark schemas and the one local Delta session.

Schemas mirror schema.py. They are written out here because Spark needs
physical types, not the storage-neutral names schema.py keeps for review.
"""

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql.types import (
    ArrayType,
    DateType,
    DecimalType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

MONEY = DecimalType(18, 2)
SUM_MONEY = DecimalType(38, 2)

VALIDATED_SCHEMA = StructType(
    [
        StructField("line_no", LongType(), False),
        StructField("raw", StringType(), False),
        StructField("reason", StringType(), True),
        StructField("record_id", StringType(), True),
        StructField("retailer_key", StringType(), True),
        StructField("product_key", StringType(), True),
        StructField("sale_date", DateType(), True),
        StructField("units", LongType(), True),
        StructField("sales_value", MONEY, True),
        StructField("currency", StringType(), True),
        StructField("parsed_amount", MONEY, True),
        StructField("parsed_currency", StringType(), True),
        StructField("content_hash", StringType(), True),
    ]
)

# Documents the standard table. Not applied when writing, so Delta nullability
# is whatever Spark creates and is recorded from the first run.
STANDARD_SCHEMA = StructType(
    [
        StructField("source_system", StringType(), False),
        StructField("record_id", StringType(), False),
        StructField("retailer_key", StringType(), False),
        StructField("product_key", StringType(), False),
        StructField("sale_date", DateType(), False),
        StructField("units", LongType(), False),
        StructField("sales_value", MONEY, False),
        StructField("currency", StringType(), False),
        StructField("content_hash", StringType(), False),
        StructField("mapping_version", StringType(), False),
        StructField("source_file", StringType(), False),
        StructField("file_sha256", StringType(), False),
        StructField("run_id", StringType(), False),
    ]
)

QUARANTINE_SCHEMA = StructType(
    [
        StructField("source_system", StringType(), False),
        StructField("mapping_version", StringType(), False),
        StructField("record_id", StringType(), True),
        StructField("raw_row", StringType(), False),
        StructField("parsed_currency", StringType(), True),
        StructField("parsed_amount", MONEY, True),
        StructField("source_file", StringType(), False),
        StructField("file_sha256", StringType(), False),
        StructField("reason_code", StringType(), False),
        StructField("run_id", StringType(), False),
    ]
)

VALUE_TOTALS = ArrayType(
    StructType(
        [
            StructField("currency", StringType(), False),
            StructField("value_parseable_in", SUM_MONEY, True),
            StructField("value_loaded", SUM_MONEY, True),
            StructField("value_quarantined_parseable", SUM_MONEY, True),
        ]
    )
)

CONTROL_SCHEMA = StructType(
    [
        StructField("file_name", StringType(), False),
        StructField("source_system", StringType(), False),
        StructField("mapping_version", StringType(), False),
        StructField("file_sha256", StringType(), False),
        StructField("run_id", StringType(), False),
        StructField("status", StringType(), False),
        StructField("reason", StringType(), True),
        StructField("rows_in", LongType(), True),
        StructField("rows_loaded", LongType(), True),
        StructField("rows_quarantined", LongType(), True),
        StructField("blank_lines", LongType(), True),
        StructField("value_totals_by_currency", VALUE_TOTALS, True),
        StructField("started_at", TimestampType(), False),
        StructField("finished_at", TimestampType(), True),
    ]
)


def build_session(app_name="retail-feed-standardizer"):
    """Build the one local Delta session used by the pipeline and tests."""
    builder = (
        SparkSession.builder.master("local[1]")
        .appName(app_name)
        .config("spark.ui.enabled", "false")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()
