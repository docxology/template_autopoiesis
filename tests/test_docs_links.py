"""Public documentation link checker behavior."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_public_docs_links_resolve() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_docs_links.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "OK: checked public documentation links" in result.stdout


def test_broken_and_escaping_links_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text(
        "[missing](missing.md)\n[escape](../../outside.md)\n[ok](docs/ok.md)\n",
        encoding="utf-8",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ok.md").write_text("# OK\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_docs_links.py"), "--root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "missing target" in result.stderr
    assert "escapes repository" in result.stderr
