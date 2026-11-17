"""Reconciliation with two independently computed sides.

Expected side: driver parse before any write.
Persisted side: read back from Delta filtered by the four identity columns.
"""

from collections import defaultdict
from decimal import Decimal

from pyspark.sql import functions as F
from pyspark.sql.types import DecimalType

NONE_CURRENCY = "NONE"
SUM_MONEY = DecimalType(38, 2)


class ReconciliationError(Exception):
    """A reconciliation check failed. The run stops and names the check."""


def expected_value_totals(rows):
    """Sum every valid amount, by currency as written, before any write."""
    totals = defaultdict(Decimal)
    for row in rows:
        amount = row["parsed_amount"]
        if amount is None:
            continue
        currency = row["parsed_currency"] or NONE_CURRENCY
        totals[currency] += amount
    return dict(totals)


def _identity_filter(identity):
    return (
        (F.col("run_id") == identity["run_id"])
        & (F.col("source_system") == identity["source_system"])
        & (F.col("mapping_version") == identity["mapping_version"])
        & (F.col("file_sha256") == identity["file_sha256"])
    )


def persisted_totals(spark, paths, identity):
    """Read back this file run only, and total it."""
    standard = (
        spark.read.format("delta")
        .load(paths["standard"])
        .filter(_identity_filter(identity))
    )
    quarantine = (
        spark.read.format("delta")
        .load(paths["quarantine"])
        .filter(_identity_filter(identity))
    )

    standard_rows = (
        standard.groupBy("currency")
        .agg(
            F.coalesce(F.sum("sales_value"), F.lit(0))
            .cast(SUM_MONEY)
            .alias("amount")
        )
        .collect()
    )
    # Only rows with a parsed amount count towards value totals, as on the
    # expected side. Rows without one still count in rows_quarantined.
    quarantine_rows = (
        quarantine.filter(F.col("parsed_amount").isNotNull())
        .groupBy(
            F.coalesce(F.col("parsed_currency"), F.lit(NONE_CURRENCY)).alias(
                "currency"
            )
        )
        .agg(
            F.coalesce(F.sum("parsed_amount"), F.lit(0))
            .cast(SUM_MONEY)
            .alias("amount")
        )
        .collect()
    )

    return {
        "rows_loaded": standard.count(),
        "rows_quarantined": quarantine.count(),
        "standard": {
            row["currency"]: row["amount"] for row in standard_rows
        },
        "quarantine": {
            row["currency"]: row["amount"] for row in quarantine_rows
        },
    }


def check_row(rows_in, persisted):
    """rows_in equals persisted standard plus persisted quarantine."""
    total = persisted["rows_loaded"] + persisted["rows_quarantined"]
    if rows_in != total:
        raise ReconciliationError(
            "ROW_CHECK rows_in="
            + str(rows_in)
            + " but standard+quarantine="
            + str(total)
        )


def check_value(expected, persisted):
    """value_parseable_in equals loaded plus quarantined, per currency."""
    currencies = sorted(
        set(expected)
        | set(persisted["standard"])
        | set(persisted["quarantine"])
    )
    for currency in currencies:
        value_in = expected.get(currency, Decimal("0.00"))
        value_loaded = persisted["standard"].get(currency, Decimal("0.00"))
        value_quarantined = persisted["quarantine"].get(
            currency, Decimal("0.00")
        )
        total = value_loaded + value_quarantined
        if value_in != total:
            raise ReconciliationError(
                "VALUE_CHECK currency="
                + currency
                + " value_parseable_in="
                + str(value_in)
                + " but loaded+quarantined="
                + str(total)
            )


def report_lines(file_name, status, rows_in, rows_loaded, rows_quarantined,
                 blank_lines, currency_totals):
    """Fixed-format run report lines for one file."""
    lines = [
        "file="
        + file_name
        + " status="
        + status
        + " rows_in="
        + str(rows_in)
        + " loaded="
        + str(rows_loaded)
        + " quarantined="
        + str(rows_quarantined)
        + " blank_lines="
        + str(blank_lines)
    ]
    for currency, totals in currency_totals.items():
        lines.append(
            "currency="
            + currency
            + " in="
            + format(totals["in"], ".2f")
            + " loaded="
            + format(totals["loaded"], ".2f")
            + " quarantined="
            + format(totals["quarantined"], ".2f")
        )
    return lines
