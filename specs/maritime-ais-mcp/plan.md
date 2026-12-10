# CONN-MARITIME-AIS-MCP — Plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).
Component: Connector
Code: ../../maritime_ais_mcp/api_client.py ../../maritime_ais_mcp/connector_sources.py ../../tests/

## Summary

The connector serves two bounded read tools over the live-vessel socket feed and declares two ingest sources that map position reports onto `Fix` and static reports onto `Vessel`. A fleet agent reaches it through arbora. The runtime owner is `scion-sdk`, whose `Connector` this package reuses.

## Technical Context

- **Language/Version**: Python 3.12–3.14
- **Primary Dependencies**: `scion-sdk` with the `stream` extra (`websockets`)
- **Storage**: N/A; the connector stores nothing
- **Testing**: pytest over an injected fake socket; the SDK plugin covers SDK behavior
- **Target Platform**: Linux containers built by the pipelines images
- **Project Type**: connector (MCP server)
- **Performance Goals**: one bounded session per call, at most 300 seconds
- **Constraints**: the key travels in the subscription payload only; read-only; no retention code; no track code
- **Scale/Scope**: two tools, two sources, one bookkeeping ontology

## Constitution Check

- One owner per concept: pass. The connector owns calls and mappings; medulla owns the vocabulary.
- Connectors depend on the SDK only: pass.
- No ratchets: pass. No row adds a suppression.

## Project Structure

```text
maritime_ais_mcp/__init__.py            existing  Connector declaration
maritime_ais_mcp/api_client.py          existing  bounded sessions, guards and normalizers
maritime_ais_mcp/auth.py                existing  client from the environment
maritime_ais_mcp/connector_contracts.py existing  tool use, links, locations, roles
maritime_ais_mcp/connector_sources.py   existing  declared ingest sources
maritime_ais_mcp/ontology/              existing  bookkeeping ontology
tests/test_api_client.py                existing  bound tests
```

## Phase 0: Research

No unknowns. [research.md](research.md) grounds each caller, contract and cross-repo row.

## Phase 1: Design

- **Owner:** maritime-ais-mcp owns every row; `scion-sdk` owns the runtime and ingest lifecycle.
- **Cohesion:** one method per report family; the source declarations are data.
- **Dependency direction:** the package depends on `scion-sdk` only.
- **Interface depth:** None. The tools reuse the SDK `Connector` registration; the socket factory is the one injected seam.
- **Special cases:** a bad box, a bad window or a missing key raises before the socket opens.
- **State:** none.
- **Environment:** Python 3.12–3.14; the tests inject a fake socket and open no network connection.

## Phase 2: Task approach

`tasks.md` holds one task line per requirement row: the tools, the sources, the ontology, then the ethics check.

## Complexity Tracking

None. No row adds a suppression, an exception or a second client.

## Build contract

The repository pre-commit hooks apply. The offline suite has no live-network dependency, and each row has a bound test that runs.

## Production caller chain

1. A fleet agent reaches the server through arbora over MCP.
2. The `Connector` in `maritime_ais_mcp/__init__.py` serves `Api.get_position_reports` and `Api.get_vessel_reports` as tools.
3. The SDK source lifecycle reads `SOURCES` and calls those tools for each sweep.

## Cross-repo seams

- `MEDULLA-GEOSPATIAL-R001`: the streams map onto `Fix` and `Vessel` ([contract](contracts/geospatial-event-mapping.md)).
- `SCION-SOURCE-INGEST-R018`: the sources follow the live-feed convention ([contract](contracts/geospatial-live-feed.md)).

## Architecture

`maritime_ais_mcp/api_client.py` holds one method per AISStream feed
operation, with the bounding-box and listen-window guards, the deterministic
fix normalization and the bounded session loop (subscribe, listen for
`seconds`, return what was heard). `maritime_ais_mcp/auth.py` builds the
client from the environment (the subscription key and an optional endpoint
override) and a socket-factory seam — the feed is a WebSocket subscription
service, not an HTTP API, so no outbound HTTP scheme applies. The SDK
`Connector` and `run` entry serve one tool per method, the prompts, skills,
ontology resources and the source declaration.

## Interfaces

Entry point `scion_sdk.connector`: `maritime-ais-mcp = "maritime_ais_mcp:connector"`.
Settings: `AISSTREAM_API_KEY` (required; carried as a field of the
subscription payload), `MARITIME_AIS_BASE_URL` (optional endpoint override,
default `wss://stream.aisstream.io/v0/stream`). Tools:
`maritime_ais_get_position_reports`, `maritime_ais_get_vessel_reports`.
Sources: `maritime_aisstream_positions` → `Fix` and
`maritime_aisstream_vessels` → `Vessel` (geospatial-v1).

## Reuse

Socket transport: the `websockets` package from the SDK `stream` extra. The code does not call `scion_sdk.streaming`. The geospatial vocabulary and its shapes: medulla
geospatial-v1 (MEDULLA-GEOSPATIAL-R001/R002). The adapter family
convention: scion-sdk SCION-SOURCE-INGEST-R018. The MMSI normalization and
the sentinel rules follow the fleet's AIS reader: zero-padded marks,
unavailable codes as null.

## Decisions

- One tool per report family, not one tool per box or message type: the box,
  the message filter and the listen window are parameters of the bounded
  session operation (never a dispatch tool).
- Fix identity is deterministic (MMSI + report time), so re-sweeps of one
  report never mint a second identity; arrival order is never identity.
- The key travels in the subscription payload, never in a URL or a header;
  a sweep without one raises before the socket opens (fail closed at the
  point of use — the server starts, the call raises).
- Bounded sessions only: a tool listens for `seconds` (1..300) and returns
  what it heard; continuous streaming, backoff and socket lifecycle are the
  SDK's streaming concern, not this surface's.
- No track code: the engine joins consecutive fixes of one vessel into its
  `:Track` through `:hasFix`/`:fixSequence` (mapping-contract rule 1).
- Bookkeeping-only ontology: the connector declares `MaritimeAisSyncRun`,
  never a second copy of `Fix` or `Vessel` (the medulla mapping contract).
- No retention code: the window fact is governed engine-side (R005).
- Sentinel codes become null: AIS's "not available" codes (SOG at 102.3
  knots, COG at 360°, zero ship type) are never readings.
- The MMSI is normalized the fleet's way (a 7- or 8-digit mark zero-padded
  to nine), so a coast station's leading zeros are put back.
- No HTTP auth scheme: the feed is a WebSocket subscription service; `auth.py`
  builds the client from the environment and the socket-factory seam instead
  of the governed HTTP stack.
- The base-station and SAR-aircraft reports are follow-on rows, not a
  second mapping inside these streams (the GEV default subscription reads
  them off the same socket; this connector's tools stay vessel-only).
