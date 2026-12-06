# CONN-MARITIME-AIS-MCP — Plan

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

Socket transport and streaming conventions: `scion_sdk.streaming`
(`websockets`). The geospatial vocabulary and its shapes: medulla
geospatial-v1 (MEDULLA-GEOSPATIAL-R001/R002). The adapter family
convention: scion-sdk SCION-SOURCE-INGEST-R018/R018.1. The family records
(GeospatialFix and kin): scion-sdk `scion_sdk/geospatial/`. The MMSI
normalization and the sentinel rules follow the fleet's AIS reader
(GEV `ais-store`): zero-padded marks, unavailable codes as null.

## Decisions

- One tool per report family, not one tool per box or message type: the box,
  the message filter and the listen window are parameters of the bounded
  session operation (never a dispatch tool).
- Fix identity is deterministic (MMSI + report time), so re-sweeps of one
  report never mint a second identity; arrival order is never identity.
- The key travels in the subscription payload, never in a URL or a header;
  a sweep without one refuses before the socket opens (fail closed at the
  point of use — the server starts, the feed refuses).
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
