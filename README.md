# maritime-ais-mcp

![PyPI - Version](https://img.shields.io/pypi/v/maritime-ais-mcp)
![PyPI - License](https://img.shields.io/pypi/l/maritime-ais-mcp)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/maritime-ais-mcp)

> MCP connector for the AISStream live-vessel feed.

## Overview

The SDK serves everything over MCP: tools, prompts, skills, ontology resources and the data-source declaration (`connector://resources`).

Each position report becomes one `Fix` and each static voyage report one
`Vessel` of the medulla geospatial-v1 vocabulary through the declared source
mappings, with a deterministic fix identity (MMSI plus the report time the
source states) — the connector never redeclares a domain class, models
vessels as assets (never people), leaves track joining to the engine, and
holds no retention code of its own. See `specs/maritime-ais-mcp/`.

## Tools

The SDK serves one tool per `Api` method of `maritime_ais_mcp/api_client.py`, named `<prefix>_<method>`. Every tool is read-only.

| Tool | What it does |
|---|---|
| `maritime_ais_get_position_reports` | Read the AIS position reports inside a bounding box, for a bounded window. |
| `maritime_ais_get_vessel_reports` | Read the static and voyage reports inside a bounding box, for a bounded window. |

## Data sources

Declared in `maritime_ais_mcp/connector_sources.py` and served as `connector://resources`.

| Source | Tool | Record type |
|---|---|---|
| `maritime_aisstream_positions` | `maritime_ais_get_position_reports` | `Fix` |
| `maritime_aisstream_vessels` | `maritime_ais_get_vessel_reports` | `Vessel` |

## Installation

```bash
pip install maritime-ais-mcp
maritime-ais-mcp --transport stdio
```

For HTTP, `maritime-ais-mcp --transport streamable-http --host 0.0.0.0 --port 8000`. The connector is also published as a container image by the shared release pipeline.

## Configuration

| Variable | Kind |
|---|---|
| `AISSTREAM_API_KEY` | Credential (server-side only) |
| `MARITIME_AIS_BASE_URL` | Endpoint |

`AISSTREAM_API_KEY` — the AISStream subscription key, carried as a
field of the subscription payload (never in a URL or a header); a sweep
without one refuses. Optional: `MARITIME_AIS_BASE_URL` — override the
AISStream WebSocket endpoint (default `wss://stream.aisstream.io/v0/stream`).
The AISStream service is free and in beta: AIS is a public broadcast, with no
formal terms of service.

Transport, auth, TLS profile, retries and credential rotation are SDK components; see the scion-sdk documentation for the inherited `SCION_*` and `MCP_*` variables.

## Specifications

Every behavior is a row in `specs/maritime-ais-mcp/` with a bound test (`specs/README.md` indexes the specs). Status is computed, never written.

## Development

```bash
uv sync --all-extras
uv run pytest
pre-commit run --all-files
```

`AGENTS.md` holds the contributor guidance, the spec-driven flow and the release steps (bump first, tag last).

## License

MIT. See `LICENSE`.
