"""Check all source, generated pages, offline files and archive members."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_release import check_release  # noqa: E402


def test_public_open_source_boundary():
    assert check_release() == []
