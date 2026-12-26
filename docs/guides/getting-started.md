# Getting started

A combinatoric grammar that deterministically generates standalone child analysis, primitives, domain tests, manuscript sources, and provenance from an explicit selected spec.

## Setup and checks

```bash
uv sync --locked --extra dev --python 3.14
uv run --no-sync pytest tests/ -q
```

- Documentation map: [../README.md](../README.md)
- Verification commands: [../verification.md](../verification.md)
- Standard contract: [../repository-standard.md](../repository-standard.md)
- Manuscript: [../manuscript/README.md](../manuscript/README.md)
