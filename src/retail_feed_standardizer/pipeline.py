"""Pipeline orchestration for one run of the three frozen fixtures.

Order per file: structure checks, the row rules, in-file identity, cross-file
identity against the standard table, then a freeze of the resolved rows in
memory. Only then STARTED, standard, quarantine, reconciliation on the
persisted tables, and COMPLETED if both checks pass. Four Delta transactions
per accepted file, not atomic.
"""

import argparse
from decimal import Decimal
from pathlib import Path

from pyspark.sql import Row, functions as F

from . import (
    control,
    fileio,
    generator,
    identity,
    mapping,
    reconcile,
    spark_session,
    validation,
)

# One tuple of fixture file names per source. The run order is by file name.
FILES_BY_SOURCE = {
    "store_pos": (generator.FEED_A_FILE_NAME, generator.FEED_A_G3_FILE_NAME),
    "ecommerce": (generator.FEED_B_FILE_NAME,),
}


def table_paths(table_root):
    """Return the three Delta table paths under one root."""
    root = Path(table_root)
    return {
        "standard": str(root / "sales_standard"),
        "quarantine": str(root / "sales_quarantine"),
        "control": str(root / "ingest_files"),
    }


def _validated_dict(line_no, raw, config):
    row = validation.validate_line(line_no, raw, config).as_dict()
    row["content_hash"] = (
        identity.content_hash(row) if row["reason"] is None else None
    )
    return row


def _write(frame, path):
    frame.write.format("delta").mode("append").save(path)


def _standard_rows(resolved, config, source, run_id):
    return resolved.filter(F.col("reason").isNull()).select(
        F.lit(config["source_system"]).alias("source_system"),
        F.col("record_id"),
        F.col("retailer_key"),
        F.col("product_key"),
        F.col("sale_date"),
        F.col("units"),
        F.col("sales_value"),
        F.col("currency"),
        F.col("content_hash"),
        F.lit(config["mapping_version"]).alias("mapping_version"),
        F.lit(source.path.name).alias("source_file"),
        F.lit(source.sha256).alias("file_sha256"),
        F.lit(run_id).alias("run_id"),
    )


def _quarantine_rows(resolved, config, source, run_id):
    return resolved.filter(F.col("reason").isNotNull()).select(
        F.lit(config["source_system"]).alias("source_system"),
        F.lit(config["mapping_version"]).alias("mapping_version"),
        F.col("record_id"),
        F.col("raw").alias("raw_row"),
        F.col("parsed_currency"),
        F.col("parsed_amount"),
        F.lit(source.path.name).alias("source_file"),
        F.lit(source.sha256).alias("file_sha256"),
        F.col("reason").alias("reason_code"),
        F.lit(run_id).alias("run_id"),
    )


def run_file(spark, config_path, file_path, table_root, run_id):
    """Run one file through steps 1 to 7 and return its summary."""
    config = mapping.load_config(config_path)
    source = fileio.read_source(file_path, config)
    paths = table_paths(table_root)

    lines = spark.createDataFrame(
        source.data_lines, "line_no long, raw string"
    )
    row_dicts = lines.rdd.map(
        lambda row: _validated_dict(row.line_no, row.raw, config)
    ).collect()

    validated = spark.createDataFrame(row_dicts, spark_session.VALIDATED_SCHEMA)
    resolved = identity.resolve_in_file(validated, config["source_system"])

    standard_keys = identity.load_standard_keys(
        spark, paths["standard"], config["source_system"]
    )
    resolved = identity.resolve_across_files(resolved, standard_keys)
    resolved = identity.freeze(spark, resolved)

    expected = reconcile.expected_value_totals(row_dicts)
    identity_values = {
        "run_id": run_id,
        "source_system": config["source_system"],
        "mapping_version": config["mapping_version"],
        "file_sha256": source.sha256,
    }

    started = control.started_row(
        file_name=source.path.name,
        source_system=config["source_system"],
        mapping_version=config["mapping_version"],
        file_sha256=source.sha256,
        run_id=run_id,
    )
    started_at = started.started_at
    control.append_control(spark, paths["control"], started)

    _write(_standard_rows(resolved, config, source, run_id), paths["standard"])
    _write(
        _quarantine_rows(resolved, config, source, run_id),
        paths["quarantine"],
    )

    persisted = reconcile.persisted_totals(spark, paths, identity_values)
    reconcile.check_row(source.rows_in, persisted)
    reconcile.check_value(expected, persisted)

    currencies = sorted(
        set(expected)
        | set(persisted["standard"])
        | set(persisted["quarantine"])
    )
    completed_totals = [
        Row(
            currency=currency,
            value_parseable_in=expected.get(currency, Decimal("0.00")),
            value_loaded=persisted["standard"].get(
                currency, Decimal("0.00")
            ),
            value_quarantined_parseable=persisted["quarantine"].get(
                currency, Decimal("0.00")
            ),
        )
        for currency in currencies
    ]

    completed = control.completed_row(
        file_name=source.path.name,
        source_system=config["source_system"],
        mapping_version=config["mapping_version"],
        file_sha256=source.sha256,
        run_id=run_id,
        rows_in=source.rows_in,
        rows_loaded=persisted["rows_loaded"],
        rows_quarantined=persisted["rows_quarantined"],
        blank_lines=source.blank_lines,
        value_totals=completed_totals,
        started_at=started_at,
    )
    control.append_control(spark, paths["control"], completed)

    currency_totals = {
        currency: {
            "in": expected.get(currency, Decimal("0.00")),
            "loaded": persisted["standard"].get(
                currency, Decimal("0.00")
            ),
            "quarantined": persisted["quarantine"].get(
                currency, Decimal("0.00")
            ),
        }
        for currency in currencies
    }
    lines_out = reconcile.report_lines(
        source.path.name,
        "COMPLETED",
        source.rows_in,
        persisted["rows_loaded"],
        persisted["rows_quarantined"],
        source.blank_lines,
        currency_totals,
    )

    return {
        "file_name": source.path.name,
        "status": "COMPLETED",
        "rows_in": source.rows_in,
        "rows_loaded": persisted["rows_loaded"],
        "rows_quarantined": persisted["rows_quarantined"],
        "blank_lines": source.blank_lines,
        "currencies": currency_totals,
        "report": lines_out,
    }


def run_files(spark, jobs, data_dir, table_root, run_id):
    """Run (file_name, config_path) jobs in ascending file name order."""
    summaries = []
    for file_name, config_path in sorted(jobs, key=lambda job: job[0]):
        summaries.append(
            run_file(
                spark,
                config_path,
                Path(data_dir) / file_name,
                table_root,
                run_id,
            )
        )
    return summaries


def run_all(spark, config_paths, data_dir, table_root, run_id):
    """Run every fixture file of every config, in ascending file name order."""
    jobs = []
    for config_path in config_paths:
        config = mapping.load_config(config_path)
        for file_name in FILES_BY_SOURCE[config["source_system"]]:
            jobs.append((file_name, config_path))
    return run_files(spark, jobs, data_dir, table_root, run_id)


def main():
    """Entry point. Runs the three default fixtures into the given table root."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--table-root", default="data/g2_tables")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()

    config_paths = [
        Path("configs/feed_a_store_pos.json"),
        Path("configs/feed_b_ecommerce.json"),
    ]
    run_id = args.run_id or control.new_run_id()
    spark = spark_session.build_session()
    try:
        summaries = run_all(
            spark, config_paths, args.data_dir, args.table_root, run_id
        )
        for summary in summaries:
            for line in summary["report"]:
                print(line)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
