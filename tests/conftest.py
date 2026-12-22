import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "spark"))


@pytest.fixture(scope="session")
def spark():
    from spark_session import get_spark

    session = get_spark("tests")
    yield session
    session.stop()
