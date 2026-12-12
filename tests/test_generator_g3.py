from retail_feed_standardizer import generator

FEED_A_HEADER = b"receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency"

FILE_THREE_BYTES = (
    b"receipt_line_id,store_id,gtin,sale_date,units,sales_amount,currency\n"
    b"R1002,S01,1000000000028,2026-10-30,3,150.50,INR\n"
    b"R1003,S02,1000000000035,2026-10-30,2,150.00,INR\n"
    b"R1020,S01,1000000000127,2026-10-29,1,90.00,INR\n"
)


def test_file_three_bytes():
    actual = generator.render(generator.FEED_A_G3_LINES).encode("utf-8")
    assert actual == FILE_THREE_BYTES
    assert b"\r" not in actual
    assert actual.endswith(b"\n")
    assert not actual.endswith(b"\n\n")


def test_file_three_has_the_feed_a_header():
    assert FILE_THREE_BYTES.split(b"\n")[0] == FEED_A_HEADER


def test_generator_main_writes_three_files(tmp_path, monkeypatch):
    monkeypatch.setattr(generator, "DATA_DIR", tmp_path)
    generator.main()

    names = sorted(path.name for path in tmp_path.iterdir())
    assert names == sorted(
        [
            generator.FEED_A_FILE_NAME,
            generator.FEED_A_G3_FILE_NAME,
            generator.FEED_B_FILE_NAME,
        ]
    )
    assert (
        tmp_path / generator.FEED_A_G3_FILE_NAME
    ).read_bytes() == FILE_THREE_BYTES
