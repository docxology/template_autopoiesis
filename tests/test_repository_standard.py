"""Repository-standard conformance tests for template_autopoiesis."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_required_docs_exist() -> None:
    for rel in (
        "docs/README.md",
        "docs/documentation-index.md",
        "docs/repository-standard.md",
        "docs/verification.md",
        "docs/manuscript/README.md",
        "docs/manuscript/config.yaml",
        "docs/manuscript/references.bib",
        "docs/api/README.md",
        "docs/api/index.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "CITATION.cff",
    ):
        assert (ROOT / rel).is_file(), rel
        assert (ROOT / rel).stat().st_size > 0, rel


def test_manuscript_declares_files_and_version() -> None:
    text = (ROOT / "docs" / "manuscript" / "config.yaml").read_text(encoding="utf-8")
    assert "files:" in text
    assert "2.0.0" in text
    assert "{{" not in (ROOT / "docs" / "manuscript" / "resolved" / "00_abstract.md").read_text(encoding="utf-8")


def test_version_alignment() -> None:
    assert "2.0.0" in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert '"version": "2.0.0"' in (ROOT / "codemeta.json").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    headings = [m.group(1) for m in re.finditer(r"^##\s+\[?([^\]\s]+)\]?", changelog, re.M) if m.group(1).lower() != "unreleased"]
    assert headings and headings[0] == "2.0.0"
