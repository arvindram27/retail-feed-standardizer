"""Config loading and row parsing.

Text is never trimmed except for the emptiness test. Every other check and
comparison uses the text exactly as written.
"""

import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import re

INT64_MIN = -(2 ** 63)
INT64_MAX = 2 ** 63 - 1

_UNITS_RE = re.compile(r"^[+-]?\d+$", re.ASCII)
_AMOUNT_RE = re.compile(r"^[+-]?\d+(?:\.\d{1,2})?$", re.ASCII)
_DATE_A_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)
_TIMESTAMP_B_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})"
    r"(?:\.\d{1,6})?(Z|[+-]\d{2}:\d{2})$",
    re.ASCII,
)


class ConfigError(Exception):
    """The feed config is missing a key or holds an unsupported value."""


class RowParseError(Exception):
    """One physical line cannot be parsed at all. This is BAD_RECORD."""


def load_config(path):
    """Load a feed config and check the keys G2 depends on."""
    with Path(path).open("r", encoding="utf-8") as handle:
        config = json.load(handle)

    required = (
        "source_system",
        "mapping_version",
        "format",
        "columns",
        "allowed_currencies",
        "date_handling",
        "value_handling",
    )
    has_fields = "required_source_fields" in config
    has_columns = "required_source_columns" in config
    if has_fields == has_columns:
        raise ConfigError(
            "exactly one of required_source_fields or required_source_columns is needed"
        )
    names = required_fields(config)
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) and name.strip() for name in names)
    ):
        raise ConfigError(
            "the required field list must be a non-empty list of non-empty strings"
        )
    for key in required:
        if key not in config:
            raise ConfigError("config is missing key: " + key)

    if config["format"] not in ("csv", "jsonl"):
        raise ConfigError("unsupported format: " + repr(config["format"]))

    value = config["value_handling"]
    checks = (
        ("scale_factor", "1"),
        ("minor_units", False),
        ("rounding", "none"),
        ("invalid_values", "BAD_TYPE"),
    )
    for key, expected in checks:
        if value.get(key) != expected:
            raise ConfigError(
                "value_handling." + key + " must be " + repr(expected)
            )

    if "reference_date" not in config["date_handling"]:
        raise ConfigError("date_handling.reference_date is required")

    if not isinstance(config["allowed_currencies"], list):
        raise ConfigError("allowed_currencies must be a list")

    return config


def required_fields(config):
    """Return the required source field list from whichever of the two keys is present."""
    if "required_source_fields" in config:
        return config["required_source_fields"]
    return config["required_source_columns"]


def expected_header(config):
    """Return the exact CSV header required by the config."""
    return tuple(required_fields(config))


def parse_csv_record(raw, header, delimiter):
    """Parse one physical CSV line into a field map, or raise."""
    try:
        fields = next(csv.reader([raw], delimiter=delimiter, strict=True))
    except csv.Error as exc:
        raise RowParseError("broken CSV line: " + str(exc))
    if len(fields) != len(header):
        raise RowParseError(
            "field count " + str(len(fields)) + " does not match header "
            + str(len(header))
        )
    return dict(zip(header, fields))


def _reject_constant(value):
    raise RowParseError("JSON constant is not allowed: " + value)


def _unique_object(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise RowParseError("duplicate JSON key: " + key)
        seen[key] = value
    return seen


def parse_json_record(raw):
    """Parse one JSON object line, keeping every number as its text."""
    try:
        value = json.loads(
            raw,
            parse_float=str,
            parse_int=str,
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except RowParseError:
        raise
    except json.JSONDecodeError as exc:
        raise RowParseError("invalid JSON: " + str(exc))
    if not isinstance(value, dict):
        raise RowParseError("JSON line is not an object")
    return value


def parse_units(text):
    """Text to int with sign and signed 64 bit range checks."""
    if not isinstance(text, str) or not _UNITS_RE.fullmatch(text):
        raise ValueError("units text is not an optional sign and digits")
    value = int(text)
    if value < INT64_MIN or value > INT64_MAX:
        raise ValueError("units does not fit a signed 64 bit integer")
    return value


def parse_amount(text):
    """Text to Decimal with digit and scale checks. Never rounds."""
    if not isinstance(text, str) or not _AMOUNT_RE.fullmatch(text):
        raise ValueError("amount text is not digits with 1 or 2 decimals")
    integer_part = text.lstrip("+-").split(".")[0]
    significant = integer_part.lstrip("0")
    if len(significant) > 16:
        raise ValueError("amount has more than 16 integer digits")
    value = Decimal(text)
    if value == 0:
        return Decimal("0.00")
    return value.quantize(Decimal("0.01"))


def format_amount(value):
    """Decimal to exactly two decimal places."""
    if value == 0:
        return "0.00"
    return format(value.quantize(Decimal("0.01")), ".2f")


def parse_date_a(text):
    """Strict YYYY-MM-DD to a real calendar date."""
    if not isinstance(text, str) or not _DATE_A_RE.fullmatch(text):
        raise ValueError("date is not YYYY-MM-DD")
    year, month, day = (int(part) for part in text.split("-"))
    return date(year, month, day)


def parse_date_b(text):
    """ISO timestamp with Z or an offset to its UTC calendar date."""
    if not isinstance(text, str):
        raise ValueError("timestamp is not text")
    match = _TIMESTAMP_B_RE.fullmatch(text)
    if match is None:
        raise ValueError("timestamp is not the required ISO form")
    year, month, day, hour, minute, second = (
        int(match.group(index)) for index in range(1, 7)
    )
    zone = match.group(7)
    if zone == "Z":
        tzinfo = timezone.utc
    else:
        sign = 1 if zone[0] == "+" else -1
        hours = int(zone[1:3])
        minutes = int(zone[4:6])
        if hours > 23 or minutes > 59:
            raise ValueError("timestamp offset is out of range")
        tzinfo = timezone(sign * timedelta(hours=hours, minutes=minutes))
    stamp = datetime(year, month, day, hour, minute, second, tzinfo=tzinfo)
    return stamp.astimezone(timezone.utc).date()


def parse_date(config, text):
    """Dispatch date parsing by feed format."""
    if config["format"] == "csv":
        return parse_date_a(text)
    return parse_date_b(text)
