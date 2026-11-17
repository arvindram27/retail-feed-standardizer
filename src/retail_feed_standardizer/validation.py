"""The row rules, as small pure functions.

Order matters. The first failing rule gives the single reason code.
Text is never trimmed except for the emptiness test.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from . import mapping

BAD_RECORD = "BAD_RECORD"
MISSING_REQUIRED = "MISSING_REQUIRED"
BAD_TYPE = "BAD_TYPE"
NEGATIVE_UNITS = "NEGATIVE_UNITS"
NEGATIVE_VALUE = "NEGATIVE_VALUE"
BAD_CURRENCY = "BAD_CURRENCY"
FUTURE_DATE = "FUTURE_DATE"

ROW_RULES = (
    BAD_RECORD,
    MISSING_REQUIRED,
    BAD_TYPE,
    NEGATIVE_UNITS,
    NEGATIVE_VALUE,
    BAD_CURRENCY,
    FUTURE_DATE,
)

_MISSING = object()


@dataclass
class ValidatedRow:
    """One physical data line after the row rules."""

    line_no: int
    raw: str
    reason: str | None
    record_id: str | None
    retailer_key: str | None
    product_key: str | None
    sale_date: date | None
    units: int | None
    sales_value: Decimal | None
    currency: str | None
    parsed_amount: Decimal | None
    parsed_currency: str | None

    def as_dict(self):
        return {
            "line_no": self.line_no,
            "raw": self.raw,
            "reason": self.reason,
            "record_id": self.record_id,
            "retailer_key": self.retailer_key,
            "product_key": self.product_key,
            "sale_date": self.sale_date,
            "units": self.units,
            "sales_value": self.sales_value,
            "currency": self.currency,
            "parsed_amount": self.parsed_amount,
            "parsed_currency": self.parsed_currency,
        }


def _empty(value):
    """True for the emptiness test only. No trimming anywhere else."""
    if value is _MISSING or value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _text(value):
    return value if isinstance(value, str) else None


def _row(line_no, raw, reason, record_id=None, retailer_key=None,
         product_key=None, sale_date=None, units=None, sales_value=None,
         currency=None, parsed_amount=None, parsed_currency=None):
    return ValidatedRow(
        line_no=line_no,
        raw=raw,
        reason=reason,
        record_id=record_id,
        retailer_key=retailer_key,
        product_key=product_key,
        sale_date=sale_date,
        units=units,
        sales_value=sales_value,
        currency=currency,
        parsed_amount=parsed_amount,
        parsed_currency=parsed_currency,
    )


def _parse(config, raw):
    if config["format"] == "csv":
        header = tuple(mapping.required_fields(config))
        return mapping.parse_csv_record(raw, header, config["delimiter"])
    return mapping.parse_json_record(raw)


def _source_fields(config):
    return {
        standard: source for source, standard in config["columns"].items()
    }


def validate_line(line_no, raw, config):
    """Apply rules 1 to 7 in order and return the normalised row."""
    try:
        record = _parse(config, raw)
    except mapping.RowParseError:
        return _row(line_no, raw, BAD_RECORD)

    fields = _source_fields(config)
    record_id_field = fields["record_id"]
    record_id = _text(record.get(record_id_field, _MISSING))
    if record_id is not None and record_id.strip() == "":
        record_id = None

    currency_value = record.get(fields["currency"], _MISSING)
    parsed_currency = None
    if not _empty(currency_value) and isinstance(currency_value, str):
        parsed_currency = currency_value

    amount_value = record.get(fields["sales_value"], _MISSING)
    parsed_amount = None
    if isinstance(amount_value, str):
        try:
            parsed_amount = mapping.parse_amount(amount_value)
        except ValueError:
            parsed_amount = None

    for source_field in mapping.required_fields(config):
        if _empty(record.get(source_field, _MISSING)):
            return _row(
                line_no, raw, MISSING_REQUIRED,
                record_id=record_id,
                parsed_amount=parsed_amount,
                parsed_currency=parsed_currency,
            )

    for source_field in config["columns"]:
        value = record.get(source_field, _MISSING)
        if value is not _MISSING and value is not None:
            if not isinstance(value, str):
                return _row(
                    line_no, raw, BAD_TYPE,
                    record_id=record_id,
                    parsed_amount=parsed_amount,
                    parsed_currency=parsed_currency,
                )

    units_text = record.get(fields["units"])
    amount_text = record.get(fields["sales_value"])
    date_text = record.get(fields["sale_date"])
    currency_text = record.get(fields["currency"])

    try:
        units = mapping.parse_units(units_text)
        sales_value = mapping.parse_amount(amount_text)
        sale_date = mapping.parse_date(config, date_text)
    except (ValueError, OverflowError):
        return _row(
            line_no, raw, BAD_TYPE,
            record_id=record_id,
            parsed_amount=parsed_amount,
            parsed_currency=parsed_currency,
        )

    if units < 0:
        return _row(
            line_no, raw, NEGATIVE_UNITS,
            record_id=record_id,
            parsed_amount=parsed_amount,
            parsed_currency=parsed_currency,
        )

    if sales_value < 0:
        return _row(
            line_no, raw, NEGATIVE_VALUE,
            record_id=record_id,
            parsed_amount=parsed_amount,
            parsed_currency=parsed_currency,
        )

    if currency_text not in config["allowed_currencies"]:
        return _row(
            line_no, raw, BAD_CURRENCY,
            record_id=record_id,
            parsed_amount=parsed_amount,
            parsed_currency=parsed_currency,
        )

    reference_date = mapping.parse_date_a(
        config["date_handling"]["reference_date"]
    )
    if sale_date > reference_date:
        return _row(
            line_no, raw, FUTURE_DATE,
            record_id=record_id,
            parsed_amount=parsed_amount,
            parsed_currency=parsed_currency,
        )

    return _row(
        line_no,
        raw,
        None,
        record_id=record_id,
        retailer_key=record.get(fields["retailer_key"]),
        product_key=record.get(fields["product_key"]),
        sale_date=sale_date,
        units=units,
        sales_value=sales_value,
        currency=currency_text,
        parsed_amount=parsed_amount,
        parsed_currency=parsed_currency,
    )
