"""Read a tiny input file on the driver, exactly once.

The read is deliberately on the driver. The files here are a few hundred
bytes. This is not a scale claim and it is stated in the docs.

Structure problems raise StructureError before any write happens.
"""

from dataclasses import dataclass
import hashlib
from pathlib import Path

from . import mapping

BOM = b"\xef\xbb\xbf"


class StructureError(Exception):
    """A whole-file problem. G2 stops this file before any write."""


@dataclass
class SourceFile:
    """The exact physical lines of one accepted file."""

    path: Path
    sha256: str
    header: str | None
    data_lines: list[tuple[int, str]]
    blank_lines: int
    rows_in: int


def expected_header(config):
    """Return the exact CSV header the config requires."""
    return ",".join(mapping.required_fields(config))


def split_physical_lines(raw):
    """Split bytes into physical lines, 1-based, with no phantom last line."""
    if raw == b"":
        return []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StructureError("file is not valid UTF-8: " + str(exc))
    if text.endswith("\n"):
        text = text[:-1]
    return text.split("\n")


def read_source(path, config):
    """Read one file and classify its physical lines."""
    path = Path(path)
    raw = path.read_bytes()
    if raw.startswith(BOM):
        raise StructureError("file starts with a UTF-8 BOM")
    if b"\r" in raw:
        raise StructureError("file contains CR bytes; LF line endings only")
    lines = split_physical_lines(raw)
    sha256 = hashlib.sha256(raw).hexdigest()

    header = None
    if config["format"] == "csv":
        if not lines:
            raise StructureError("CSV file has no header line")
        header = lines[0]
        if header != expected_header(config):
            raise StructureError(
                "CSV header does not match the config: " + repr(header)
            )
        candidates = list(enumerate(lines[1:], start=2))
    else:
        candidates = list(enumerate(lines, start=1))

    data_lines = []
    blank_lines = 0
    for line_no, line in candidates:
        if line.strip() == "":
            blank_lines += 1
            continue
        data_lines.append((line_no, line))

    return SourceFile(
        path=path,
        sha256=sha256,
        header=header,
        data_lines=data_lines,
        blank_lines=blank_lines,
        rows_in=len(data_lines),
    )
