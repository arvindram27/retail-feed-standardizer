import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from retail_feed_standardizer import spark_session  # noqa: E402

CONFIG_A = str(REPO_ROOT / "configs" / "feed_a_store_pos.json")
CONFIG_B = str(REPO_ROOT / "configs" / "feed_b_ecommerce.json")


@pytest.fixture(scope="session")
def spark():
    session = spark_session.build_session("rfs-g2-tests")
    yield session
    session.stop()


def write_lines(directory, lines, name):
    path = Path(directory) / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


@pytest.fixture
def feed_a_file(tmp_path):
    from retail_feed_standardizer import generator

    return write_lines(
        tmp_path, generator.FEED_A_LINES, generator.FEED_A_FILE_NAME
    )


@pytest.fixture
def feed_a_g3_file(tmp_path):
    from retail_feed_standardizer import generator

    return write_lines(
        tmp_path, generator.FEED_A_G3_LINES, generator.FEED_A_G3_FILE_NAME
    )


@pytest.fixture
def feed_b_file(tmp_path):
    from retail_feed_standardizer import generator

    return write_lines(
        tmp_path, generator.FEED_B_LINES, generator.FEED_B_FILE_NAME
    )


@pytest.fixture
def tables(tmp_path):
    return tmp_path / "tables"
