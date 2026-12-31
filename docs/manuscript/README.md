# Manuscript

Section sources for PDF rendering. See [`AGENTS.md`](AGENTS.md).

## Public-repository standard

The numbered `{{TOKEN}}` sections remain canonical for the repo hydration pipeline; `resolved/` holds the hydrated snapshot listed in `config.yaml` for the docxology public-repository standard validator and renderer.

From the prepared standalone root, regenerate only the four image destinations in
each retained results snapshot without replacing the measurements or captions.

```sh
uv run --no-sync python scripts/01_generate_manuscript_assets.py --refresh-results-links
uv run --no-sync python scripts/check_docs_links.py
```

This operation requires the existing PNGs and both snapshots. For new measurements
and a full render, use the [parent build](../manuscript-build.md) in a disposable copy.
