#!/usr/bin/env bash
# Single verification entry point for template_autopoiesis.
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/check_docs_links.py
uv run --locked --extra dev pytest tests/ --cov=src/template_autopoiesis --cov-branch --cov-fail-under=90
