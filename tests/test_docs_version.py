"""The docs footer prints `driver vX.Y.Z` from mkdocs.yml extra.version — keep it equal to the package version."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_footer_version_matches_pyproject():
    py = re.search(r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M).group(1)
    yml = re.search(r"^\s+version:\s*(\S+)", (ROOT / "mkdocs.yml").read_text(), re.M).group(1)
    assert yml == py, f"mkdocs.yml extra.version {yml} != pyproject {py}"
