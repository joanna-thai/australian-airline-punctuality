import pytest

from groundtruth.paths import WAREHOUSE_PATH


@pytest.fixture
def warehouse():
    """Skip integration tests until `uv run bench build` has produced the warehouse."""
    if not WAREHOUSE_PATH.exists():
        pytest.skip("warehouse not built; run `uv run bench build`")
    from groundtruth.warehouse import connect

    with connect() as con:
        yield con
