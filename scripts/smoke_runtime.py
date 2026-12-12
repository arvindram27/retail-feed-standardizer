"""Runtime smoke check. Not the pipeline.

Runs inside the container only. It does three things:
  1. Prints the Python, PySpark, Delta and Java versions.
  2. Runs the generator, then compares the three files it wrote with the
     frozen fixture manifest, byte for byte.
  3. Writes a three row Delta table under /tmp, reads it back and checks
     the row count and the exact sum.

It stops with a non-zero exit code at the first failure. It deletes nothing.
"""

import subprocess
import sys
from decimal import Decimal
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = APP_ROOT / "docs" / "fixture_manifest.md"
DATA_DIR = APP_ROOT / "data"
DELTA_PATH = "/tmp/smoke_delta"

FEED_A_HEADER = "receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency"
EMPTY_LINE_MARKER = "(empty line)"


def fail(message):
    print("SMOKE FAILED: " + message)
    sys.exit(1)


def manifest_rows(manifest_text, heading_prefix):
    """Return the Content cells of the table under a '## ' heading."""
    rows = []
    in_section = False
    for line in manifest_text.split("\n"):
        if line.startswith("## "):
            in_section = line[3:].startswith(heading_prefix)
            continue
        if not in_section or not line.startswith("| "):
            continue
        if line.startswith("| Line ") or line.startswith("| ---"):
            continue
        cells = line.split(" | ")
        rows.append(cells[1].strip())
    return rows


def expected_files(manifest_text):
    """Return {file name: expected full text} from the manifest."""
    feed_a = [FEED_A_HEADER]
    for cell in manifest_rows(manifest_text, "File 1:"):
        feed_a.append("" if cell == EMPTY_LINE_MARKER else cell)
    feed_a_g3 = [FEED_A_HEADER]
    for cell in manifest_rows(manifest_text, "File 3:"):
        feed_a_g3.append("" if cell == EMPTY_LINE_MARKER else cell)
    feed_b = manifest_rows(manifest_text, "File 2:")
    return {
        "feed_a_store_pos_2026-10-30.csv": "\n".join(feed_a) + "\n",
        "feed_a_store_pos_2026-10-31.csv": "\n".join(feed_a_g3) + "\n",
        "feed_b_ecommerce_2026-10-31.jsonl": "\n".join(feed_b) + "\n",
    }


def check_generator_against_manifest():
    from retail_feed_standardizer import generator

    generator.main()
    expected = expected_files(MANIFEST_PATH.read_text(encoding="utf-8"))
    written = sorted(path.name for path in DATA_DIR.iterdir())
    if written != sorted(expected):
        fail("data folder holds " + repr(written) + ", expected " + repr(sorted(expected)))
    for name, text in expected.items():
        actual = (DATA_DIR / name).read_bytes()
        if actual != text.encode("utf-8"):
            fail("content of " + name + " differs from the manifest")
        print("fixture matches manifest: " + name)


def check_spark_delta():
    import pyspark
    import delta
    from delta import configure_spark_with_delta_pip
    from pyspark.sql import SparkSession
    from pyspark.sql.types import DecimalType, StringType, StructField, StructType

    print("python " + sys.version.split()[0])
    print("pyspark " + pyspark.__version__)
    print("delta-spark " + getattr(delta, "__version__", "version attribute not present"))
    subprocess.run(["java", "-version"], check=True)

    builder = (
        SparkSession.builder.master("local[1]")
        .appName("retail-feed-standardizer-smoke")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    )
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    try:
        schema = StructType(
            [
                StructField("record_id", StringType(), False),
                StructField("sales_value", DecimalType(18, 2), False),
            ]
        )
        rows = [
            ("R1001", Decimal("100.00")),
            ("R1002", Decimal("150.50")),
            ("R1003", Decimal("75.00")),
        ]
        spark.createDataFrame(rows, schema).write.format("delta").save(DELTA_PATH)
        back = spark.read.format("delta").load(DELTA_PATH)
        count = back.count()
        total = back.agg({"sales_value": "sum"}).collect()[0][0]
        if count != 3:
            fail("delta row count " + str(count) + ", expected 3")
        if total != Decimal("325.50"):
            fail("delta sum " + str(total) + ", expected 325.50")
        print("delta write and read ok: 3 rows, sum 325.50")
    finally:
        spark.stop()


def main():
    check_generator_against_manifest()
    check_spark_delta()
    print("SMOKE OK")


if __name__ == "__main__":
    main()
