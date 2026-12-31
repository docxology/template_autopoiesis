"""Tests for dependency vendoring in materialize."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from template_autopoiesis.core.grammar import KNOWN_DOMAINS, force_domain, parse_grammar
from template_autopoiesis.core.expand import expand
from template_autopoiesis.gates.materialize import (
    materialize,
    _resolve_deps,
    _template_seam_file,
    _infra_seam_test_file,
    _vendor_infra_module,
)
from template_autopoiesis.gates.realization_contract import _verify_source
from template_autopoiesis.gates.verify import verify_child


def _make_grammar(domain=None, seed=42, dep_mode="vendor", deps=None):
    block = {
        "seed": seed,
        "slots": [
            {"name": "primitive_domain", "options": list(KNOWN_DOMAINS)},
            {"name": "dep_mode", "options": [dep_mode]},
            {"name": "figure_profile", "options": ["minimal"]},
            {"name": "qr_profile", "options": ["off"]},
            {"name": "integrity_profile", "options": ["sha256"]},
        ],
        "deps": deps or [],
    }
    g = parse_grammar(block)
    if domain:
        g = force_domain(g, domain)
    return g


@pytest.fixture
def template_root():
    return Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# _vendor_infra_module
# ---------------------------------------------------------------------------


def test_vendor_infra_module_returns_tuple():
    template_root = Path(__file__).parent.parent.parent
    dest, content = _vendor_infra_module("glossary_gen", template_root)
    assert isinstance(dest, str)
    assert isinstance(content, str)


def test_vendor_infra_module_dest_under_vendored():
    template_root = Path(__file__).parent.parent.parent
    dest, _ = _vendor_infra_module("glossary_gen", template_root)
    assert dest.startswith("vendored/")


def test_vendor_uses_only_the_selected_project(tmp_path: Path, template_root: Path) -> None:
    project = tmp_path / "projects" / "templates" / "fork"
    project.mkdir(parents=True)
    relative = Path("infrastructure/rendering/glossary_gen.py")
    outside = tmp_path / relative
    outside.parent.mkdir(parents=True)
    outside.write_text("ORIGIN = 'ancestor'\n", encoding="utf-8")
    spec = expand(_make_grammar(domain="optimization", deps=["glossary_gen"]))
    additions, manifest = _resolve_deps(spec, project)
    destination = manifest["glossary_gen"]
    assert "Source not found at build time" in additions[destination]

    source = project / relative
    source.parent.mkdir(parents=True)
    source.write_bytes(b"ORIGIN = 'fork'\r\n")
    additions, manifest = _resolve_deps(spec, project)
    assert manifest["glossary_gen"] == "vendored/glossary_gen.py"
    assert additions[destination].encode("utf-8") == source.read_bytes()

    for name in (
        "src/template_autopoiesis/primitives/base.py",
        "src/template_autopoiesis/primitives/optimization.py",
        "tests/primitives/test_primitives_optimization.py",
    ):
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template_root / name, project / name)
    child = materialize(spec, out_root=tmp_path / "children", template_root=project)
    assert (child.root / destination).read_bytes() == source.read_bytes()
    assert verify_child(child.root).all_passed
    assert destination in _verify_source(child.root, child.files)
    (child.root / destination).write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
    assert not verify_child(child.root).all_passed
    with pytest.raises(ValueError, match="generated child source drift"):
        _verify_source(child.root, child.files)


def test_vendor_refuses_linked_infrastructure(tmp_path: Path) -> None:
    outside = tmp_path / "other"
    outside.mkdir()
    project = tmp_path / "project"
    project.mkdir()
    (project / "infrastructure").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="symlinks"):
        _vendor_infra_module("glossary_gen", project)


# ---------------------------------------------------------------------------
# _template_seam_file
# ---------------------------------------------------------------------------


def test_template_seam_file_imports_all():
    mods = ["logging", "glossary_gen"]
    seam = _template_seam_file(mods)
    assert "from . import logging" in seam
    assert "from . import glossary_gen" in seam


def test_template_seam_file_has_docstring():
    seam = _template_seam_file(["logging"])
    assert "Vendored" in seam


# ---------------------------------------------------------------------------
# _infra_seam_test_file
# ---------------------------------------------------------------------------


def test_infra_seam_test_file_has_test_functions():
    content = _infra_seam_test_file(["logging", "glossary_gen"])
    assert "def test_vendored_logging_importable" in content
    assert "def test_vendored_glossary_gen_importable" in content


def test_infra_seam_test_file_uses_importlib():
    content = _infra_seam_test_file(["logging"])
    assert "importlib" in content


# ---------------------------------------------------------------------------
# _resolve_deps — vendor mode
# ---------------------------------------------------------------------------


def test_resolve_deps_vendor_mode_adds_files(template_root):
    g = _make_grammar(domain="optimization", dep_mode="vendor", deps=["glossary_gen"])
    spec = expand(g)
    additions, manifest = _resolve_deps(spec, template_root)
    assert len(additions) > 0


def test_resolve_deps_vendor_mode_manifest_has_dep(template_root):
    g = _make_grammar(domain="optimization", dep_mode="vendor", deps=["glossary_gen"])
    spec = expand(g)
    _, manifest = _resolve_deps(spec, template_root)
    assert "glossary_gen" in manifest


def test_resolve_deps_vendor_mode_seam_init(template_root):
    g = _make_grammar(domain="optimization", dep_mode="vendor", deps=["glossary_gen"])
    spec = expand(g)
    additions, _ = _resolve_deps(spec, template_root)
    assert "vendored/__init__.py" in additions


def test_resolve_deps_empty_no_files(template_root):
    g = _make_grammar(domain="optimization", dep_mode="vendor", deps=[])
    spec = expand(g)
    additions, manifest = _resolve_deps(spec, template_root)
    assert len(additions) == 0
    assert len(manifest) == 0


# ---------------------------------------------------------------------------
# _resolve_deps — "template" dep_mode is a documented-but-unimplemented gap
# (SYNTAX.md describes a per-dependency template/vendor seam; the code only
# reads one scalar dep_mode). Rather than silently no-op (produce zero files
# and zero seam, indistinguishable from a bug), _resolve_deps must fail
# loudly so a fork cannot mistake the gap for a working feature.
# ---------------------------------------------------------------------------


def test_resolve_deps_template_mode_raises_not_implemented(template_root):
    g = _make_grammar(domain="optimization", dep_mode="template", deps=["glossary_gen"])
    spec = expand(g)
    with pytest.raises(NotImplementedError, match="dep_mode='template'"):
        _resolve_deps(spec, template_root)


def test_resolve_deps_template_mode_empty_deps_does_not_raise(template_root):
    # No deps requested → nothing to resolve, regardless of dep_mode.
    g = _make_grammar(domain="optimization", dep_mode="template", deps=[])
    spec = expand(g)
    additions, manifest = _resolve_deps(spec, template_root)
    assert additions == {}
    assert manifest == {}


def test_resolve_deps_unknown_dep_mode_raises_value_error(template_root):
    g = _make_grammar(domain="optimization", dep_mode="bogus_mode", deps=["glossary_gen"])
    spec = expand(g)
    with pytest.raises(ValueError, match="Unknown dep_mode"):
        _resolve_deps(spec, template_root)


def test_materialize_template_mode_raises_not_implemented(tmp_path, template_root):
    g = _make_grammar(domain="optimization", dep_mode="template", deps=["glossary_gen"])
    spec = expand(g)
    with pytest.raises(NotImplementedError):
        materialize(spec, out_root=tmp_path, template_root=template_root)


# ---------------------------------------------------------------------------
# Materialize with deps
# ---------------------------------------------------------------------------


def test_materialize_with_glossary_dep(tmp_path, template_root):
    g = _make_grammar(domain="optimization", dep_mode="vendor", deps=["glossary_gen"])
    spec = expand(g)
    result = materialize(spec, out_root=tmp_path, template_root=template_root)
    assert result.root.is_dir()
    # Should have vendored/__init__.py
    assert (result.root / "vendored" / "__init__.py").exists()
