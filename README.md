# maritime-ais-mcp

![PyPI - Version](https://img.shields.io/pypi/v/maritime-ais-mcp)
![PyPI - License](https://img.shields.io/pypi/l/maritime-ais-mcp)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/maritime-ais-mcp)

> MCP connector for the Open Waters maritime feed: AIS vessels, tides and currents.

## Overview

The connector serves the [Open Waters](https://openwaters.io) maritime feed
over MCP — the AIS vessel streams, the vessel record and the tide and current
predictions — 21 read-only tools. The SDK serves everything: tools, prompts,
skills, ontology resources and the data-source declaration
(`connector://resources`).

Each position report becomes one `Fix` and each static voyage report one
`Vessel` of the medulla geospatial-v1 vocabulary through the declared source
mappings, with a deterministic fix identity (MMSI plus the report time the
source states) — the connector never redeclares a domain class, models
vessels as assets (never people), leaves track joining to the engine, and
holds no retention code of its own. Tide and current predictions carry no
ontology class: they answer with the provider's document, license and
attribution unchanged. See `specs/maritime-ais-mcp/`.

**Narrated overview:** [watch the video (about a minute)](https://github.com/Knuckles-Team/maritime-ais-mcp/releases/download/video-0.1.0/final.mp4) ·
[poster frame](https://github.com/Knuckles-Team/maritime-ais-mcp/releases/download/video-0.1.0/poster.png)

## Tools

The SDK serves one tool per `Api` method of `maritime_ais_mcp/api_client.py`, named `<prefix>_<method>`. Every tool is read-only.

| Tool | What it does |
|---|---|
| `maritime_ais_get_position_reports` | Read the AIS position reports inside a bounding box, for a bounded window (1–300 s). |
| `maritime_ais_get_vessel_reports` | Read the static and voyage reports inside a bounding box, for a bounded window. |
| `maritime_ais_find_vessels` | Search the vessel record by area, MMSI, IMO, name or report age. |
| `maritime_ais_get_vessel` | Read one vessel's record by its MMSI or IMO mark. |
| `maritime_ais_get_vessel_track` | Read one vessel's positions over a window. |
| `maritime_ais_get_tide_extremes` | The high and low waters nearest a point, for a window. |
| `maritime_ais_get_tide_timeline` | The hourly tide heights nearest a point, for a window. |
| `maritime_ais_find_tide_stations` | Search the tide stations by query, point, radius or box. |
| `maritime_ais_get_tide_station` | Read one tide station by its unprefixed mark. |
| `maritime_ais_get_tide_station_by_source` | Read one tide station by its source-qualified mark. |
| `maritime_ais_get_tide_station_extremes` | The high and low waters at one station, for a window. |
| `maritime_ais_get_tide_station_timeline` | The hourly tide heights at one station, for a window. |
| `maritime_ais_get_current_events` | The slack, flood and ebb events nearest a point, for a window. |
| `maritime_ais_get_current_timeline` | The signed-speed current timeline nearest a point, for a window. |
| `maritime_ais_find_current_stations` | Search the current stations by query, point, radius or box. |
| `maritime_ais_get_current_station` | Read one current station by its unprefixed mark. |
| `maritime_ais_get_current_station_by_source` | Read one current station by its source-qualified mark. |
| `maritime_ais_get_current_station_events` | The current events at one station, for a window. |
| `maritime_ais_get_current_station_events_by_source` | The current events at one station named by its source-qualified mark. |
| `maritime_ais_get_current_station_timeline` | The current timeline at one station, for a window. |
| `maritime_ais_get_current_station_timeline_by_source` | The current timeline at one station named by its source-qualified mark. |

## Data sources

Declared in `maritime_ais_mcp/connector_sources.py` and served as `connector://resources`.

| Source | Tool | Record type |
|---|---|---|
| `maritime_ais_positions` | `maritime_ais_get_position_reports` | `Fix` |
| `maritime_ais_vessels` | `maritime_ais_get_vessel_reports` | `Vessel` |

## Installation

```bash
pip install maritime-ais-mcp
maritime-ais-mcp --transport stdio
```

For HTTP, `maritime-ais-mcp --transport streamable-http --host 0.0.0.0 --port 8000`. The connector is also published as a container image by the shared release pipeline.

## Configuration

| Variable | Kind |
|---|---|
| `OPENWATERS_AIS_TOKEN` | Credential (server-side only) |

`OPENWATERS_AIS_TOKEN` — the Open Waters AIS token, carried as a field of
the stream subscription payload and as a bearer credential of the
vessel-record reads (never in a URL or a log); an AIS call without one
refuses with `MISSING_TOKEN` before any provider call. The tide and current
services need no credential. The three endpoints are constants of
`maritime_ais_mcp/api_client.py`; there is no endpoint override. See
`.env.example`.

**Free tier** (the connector targets the free personal tier only; there is
no paid plan): the AIS stream serves 2 concurrent streams at 50 messages
per second, bounding boxes of at most 400 square degrees unless a vessel
filter narrows the read, at most 50 vessel marks, drops a client more than
1,024 events behind, and allows 20 WebSocket connects per minute and 120
HTTP requests per minute. The tide and current services allow 100 requests
per minute and 10,000 per day per IP. The connector enforces the stream
caps client-side before the socket opens and answers a rate limit as the
typed refusal `RATE_LIMITED`.

Open Waters is free for the personal tier. AIS is a public broadcast that
may be incomplete, delayed or spoofed, and a tide or current answer is a
prediction model's output, never an observation: the prompts and the skill
carry those lines with the tools.

Transport, auth, TLS profile, retries and credential rotation are SDK components; see the scion-sdk documentation for the inherited `SCION_*` and `MCP_*` variables.

## Specifications

Every behavior is a row in `specs/maritime-ais-mcp/` with a bound test (`specs/README.md` indexes the specs). Status is computed, never written.

## Development

```bash
uv sync --all-extras
uv run pytest
pre-commit run --all-files
```

`scripts/live_smoke.py` runs one bounded live smoke of the feed by hand
with a provisioned token; it is never part of the default suite.

`AGENTS.md` holds the contributor guidance, the spec-driven flow and the release steps (bump first, tag last).

## License

MIT. See `LICENSE`.
