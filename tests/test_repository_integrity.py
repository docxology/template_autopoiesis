"""Repository-level integrity checks for manifests and ignored runtime output."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXPORT_MANIFEST = PROJECT_ROOT / ".template-export.json"
PUBLICATION_MANIFEST = PROJECT_ROOT / ".template-publication-tree.json"
PIPELINE_PROBE = "output/.pipeline/child_realization/exports/x"


def _record_sha256(record: object) -> str:
    return record["sha256"] if isinstance(record, dict) else str(record)


def _load_manifest(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_export_and_publication_manifests_match_live_files() -> None:
    if not EXPORT_MANIFEST.is_file() or not PUBLICATION_MANIFEST.is_file():
        pytest.skip("standalone export manifests are not checked into this source tree")

    export = _load_manifest(EXPORT_MANIFEST)
    publication = _load_manifest(PUBLICATION_MANIFEST)

    for name, manifest in (("export", export), ("publication", publication)):
        files = manifest["files"]
        assert isinstance(files, dict)
        for relative_path, record in files.items():
            live = PROJECT_ROOT / relative_path
            assert live.is_file(), f"{name} manifest lists a missing file: {relative_path}"
            expected = _record_sha256(record)
            actual = hashlib.sha256(live.read_bytes()).hexdigest()
            assert actual == expected, f"{name} manifest is stale for {relative_path}"

    export_files = set(export["files"])
    publication_files = set(publication["files"])
    assert publication_files == export_files | {EXPORT_MANIFEST.name}


def test_output_pipeline_is_gitignored() -> None:
    entries = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "output/.pipeline/" in entries

    if shutil.which("git") is None:
        pytest.skip("git is unavailable")

    result = subprocess.run(
        ["git", "check-ignore", "-v", PIPELINE_PROBE],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 128:
        pytest.skip("requires a git checkout")
    assert result.returncode == 0, f"{PIPELINE_PROBE} is not ignored: {result.stderr}"
