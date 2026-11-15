import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(ROOT / 'examples'))


@pytest.fixture(autouse=True)
def clean_argv(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['logos'])
