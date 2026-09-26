import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def docasna_data(tmp_path, monkeypatch):
    """Postup hráče se v testech ukládá do dočasné složky."""
    monkeypatch.setenv("ROBOCOD_DATA", str(tmp_path / "data"))


@pytest.fixture(scope="session")
def obsah():
    from robocod.engine.content import nacti_obsah

    return nacti_obsah()
