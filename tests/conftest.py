from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def cenario_classico() -> Path:
    return ROOT / "cenarios" / "classico.json"
