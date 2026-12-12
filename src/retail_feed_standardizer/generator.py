"""Write the three frozen fixtures exactly as recorded in the manifest.

Python standard library only.

Rules built into this module
    The lines are fixed text. There are no random values and no seed.
    Importing this module does nothing.
    Running it as a script creates repo_root/data and writes exactly three
    files there. It writes nothing outside that folder.
    It never overwrites. An existing target file stops it before anything
    is written.

Repo root is derived from this file's location:
    <repo>/src/retail_feed_standardizer/generator.py
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

FEED_A_FILE_NAME = "feed_a_store_pos_2026-10-30.csv"
FEED_B_FILE_NAME = "feed_b_ecommerce_2026-10-31.jsonl"

# Feed A: CSV with comma delimiter. One physical line per record.
# The empty string after the first four data lines is the one blank line
# recorded in the manifest. It is kept on purpose.
FEED_A_LINES = (
    "receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency",
    "R1001,S01,1000000000011,2026-10-30,2,100.00,INR",
    "R1002,S01,1000000000028,2026-10-30,3,150.50,INR",
    "R1003,S02,1000000000035,2026-10-30,1,75.00,INR",
    "R1004,S02,1000000000042,2026-10-30,5,250.00,INR",
    "",
    "R1001,S01,1000000000011,2026-10-30,2,100.00,INR",
    "R1005,S01,1000000000059,2026-10-30,1,80.00,INR",
    "R1005,S01,1000000000059,2026-10-30,2,160.00,INR",
    "R1006,S02,1000000000066,2026-10-30,two,40.00,INR",
    "R1007,S02,1000000000073,2026-10-30,-1,10.00,INR",
    "R1008,S01,1000000000080,2026-10-30,1,-5.00,INR",
    "R1009,S01,1000000000097,2026-10-30,1,20.00,USD",
    "R1010,S02,1000000000103,2026-12-01,1,60.00,INR",
    "R1011,S01,1000000000110",
    "R1012,S02,,2026-10-30,1,30.00,INR",
)

# Feed B: JSON lines. One JSON object per physical line.
# Amounts are JSON strings on purpose. Line 6 is deliberately invalid JSON.
FEED_B_LINES = (
    '{"order_line_id":"O2001","merchant_id":"M01","product_id":"P100",'
    '"order_ts":"2026-10-31T09:15:00Z","qty":1,"price_total":"500.00",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2002","merchant_id":"M01","product_id":"P101",'
    '"order_ts":"2026-10-31T10:00:00Z","qty":2,"price_total":"1200.00",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2003","merchant_id":"M02","product_id":"P102",'
    '"order_ts":"2026-10-31T11:30:00Z","qty":1,"price_total":"300.00",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2004","merchant_id":"M02","product_id":"P103",'
    '"order_ts":"2026-10-31T12:00:00Z","qty":3,"price_total":"900.00",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2005","merchant_id":"M02","product_id":"P103",'
    '"order_ts":"2026-10-31T15:45:00Z","qty":1,"price_total":"300.00",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2006"',
    '{"order_line_id":"O2007","merchant_id":"M01","product_id":"P104",'
    '"order_ts":"2026-10-31T16:00:00Z","qty":1,"price_total":"abc",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2008","merchant_id":"M01","product_id":"P104",'
    '"order_ts":"2026-10-31T16:05:00Z","qty":1,"price_total":"NaN",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2009","merchant_id":"M01","product_id":"P104",'
    '"order_ts":"2026-10-31T16:10:00Z","qty":1,'
    '"price_total":"1000000000000000000.00","currency_code":"INR"}',
    '{"order_line_id":"O2010","merchant_id":"M01","product_id":"P104",'
    '"order_ts":"2026-10-31T16:15:00Z","qty":1,"price_total":"10.005",'
    '"currency_code":"INR"}',
    '{"order_line_id":"O2011","merchant_id":"M01","product_id":"P105",'
    '"order_ts":"2026-10-31T16:20:00Z","qty":1,"price_total":"90.00",'
    '"currency_code":"EUR"}',
    '{"order_line_id":"O2012","merchant_id":"M01","product_id":"P105",'
    '"order_ts":"2026-10-31T16:25:00Z","qty":1,"price_total":"45.00"}',
)


FEED_A_G3_FILE_NAME = "feed_a_store_pos_2026-10-31.csv"
# File 3, frozen for G3. Same header as file 1. Three data lines, no blank line.
FEED_A_G3_LINES = (
    "receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency",
    "R1002,S01,1000000000028,2026-10-30,3,150.50,INR",
    "R1003,S02,1000000000035,2026-10-30,2,150.00,INR",
    "R1020,S01,1000000000127,2026-10-29,1,90.00,INR",
)


def render(lines):
    """Return the given lines as text with a trailing newline."""
    return "\n".join(lines) + "\n"


def write_text_file(path, text):
    """Create text as UTF-8 with plain newlines. Fails if the file exists."""
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def main():
    """Create data/ under the repo and write the three manifest files once."""
    this_file = REPO_ROOT / "src" / "retail_feed_standardizer" / "generator.py"
    if not this_file.is_file():
        raise RuntimeError(
            "generator.py is not where it should be: " + str(this_file)
        )

    feed_a_path = DATA_DIR / FEED_A_FILE_NAME
    feed_a_g3_path = DATA_DIR / FEED_A_G3_FILE_NAME
    feed_b_path = DATA_DIR / FEED_B_FILE_NAME
    for target in (feed_a_path, feed_a_g3_path, feed_b_path):
        if target.exists():
            raise FileExistsError(str(target))

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_text_file(feed_a_path, render(FEED_A_LINES))
    write_text_file(feed_a_g3_path, render(FEED_A_G3_LINES))
    write_text_file(feed_b_path, render(FEED_B_LINES))


if __name__ == "__main__":
    main()
