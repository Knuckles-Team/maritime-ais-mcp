# CONN-MARITIME-AIS-MCP — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).
Component: Connector
Code: ../../maritime_ais_mcp/api_client.py ../../maritime_ais_mcp/auth.py ../../maritime_ais_mcp/connector_sources.py ../../tests/

## Summary

The connector serves the maritime feed of its one external provider: two bounded stream read
tools over the AIS WebSocket, three vessel-record read tools, seven tide and
nine current prediction read tools over the SDK-built HTTP clients, and two
declared ingest sources that map position reports onto `Fix` and static
reports onto `Vessel`. A fleet agent reaches it through arbora. The runtime
owner is `scion-sdk`, whose `Connector` this package reuses.

## Technical Context

- **Language/Version**: Python 3.12–3.14
- **Primary Dependencies**: `scion-sdk[mcp,stream]>=0.16.0,<0.17` (the SDK
  brings `httpx` and `websockets`; the `stream` extra serves the socket)
- **Storage**: N/A; the connector stores nothing
- **Testing**: pytest over an injected fake socket and recorded provider
  fixtures replayed through a mock HTTP transport; the SDK plugin covers SDK behavior
- **Target Platform**: Linux containers built by the pipelines images
- **Project Type**: connector (MCP server)
- **Performance Goals**: one bounded session per stream call, at most 300 seconds; reconnects never faster than 3 seconds
- **Constraints**: the token travels in the subscription payload and the bearer header only; read-only; the free-tier caps are enforced client-side; no retention code; no track code
- **Scale/Scope**: 21 tools, two sources, one bookkeeping ontology

## Constitution Check

- R-I one external system: pass. The connector wraps the one provider's
  maritime surface — AIS stream, vessel record, tides and currents — and
  nothing else; shared helpers, domain maths and stores belong to their
  owners. (The owner decision of 2026-12-10 puts tides and currents in this
  connector as the same external system.)
- R-II one tool per API operation: pass. Every operation is one public
  method of `Api` and one served tool; no tool dispatches on an action.
- R-III the SDK is the only dependency: pass. Auth, HTTP, retries, TLS and
  the socket extra come from SDK components; no direct dependency is added.

## Project Structure

```text
maritime_ais_mcp/__init__.py            existing  Connector declaration
maritime_ais_mcp/api_client.py          existing  bounded sessions, guards, normalizers, HTTP reads
maritime_ais_mcp/auth.py                existing  the three SDK-built clients and the token
maritime_ais_mcp/connector_contracts.py existing  tool use, links, locations, roles
maritime_ais_mcp/connector_sources.py   existing  declared ingest sources
maritime_ais_mcp/ontology/              existing  bookkeeping ontology
maritime_ais_mcp/prompts/                existing  operator and steward prompts
maritime_ais_mcp/skills/                 existing  operations and development skills
tests/test_api_client.py                existing  bound tests
tests/fixtures/                          existing  recorded provider fixtures, scrubbed
```

## Phase 0: Research

No unknowns. [research.md](research.md) grounds each caller, contract and cross-repo row.

## Phase 1: Design

- **Owner:** maritime-ais-mcp owns every row; `scion-sdk` owns the runtime,
  the HTTP stack and the ingest lifecycle.
- **Cohesion:** one method per operation; the source declarations are data;
  one shared `_get` reader maps every HTTP answer.
- **Dependency direction:** the package depends on `scion-sdk` only.
- **Interface depth:** None. The tools reuse the SDK `Connector` registration;
  the socket factory and the three HTTP clients are the injected seams.
- **Special cases:** a bad box, a bad window, a missing token or a cap
  breach refuses before the socket opens; a 451, 404, 429 or other failing
  answer refuses with its typed code after the request.
- **State:** none. Each call builds its own session or request.
- **Environment:** Python 3.12–3.14; the tests inject a fake socket and a
  mock HTTP transport and open no network connection.

## Phase 2: Task approach

`tasks.md` holds one task line per requirement row: the configuration and
clients, the stream tools, the sources, the ontology, the ethics check, the
three HTTP families and the shared read.

### Architecture

`maritime_ais_mcp/api_client.py` holds one method per provider operation.
The two stream methods share `_sweep`: guards, one subscription, a bounded
listen window, backoff reconnects on a dropped socket and the deterministic
fix normalization. The 19 HTTP methods are synchronous reads over the three
SDK-built clients and share `_get`, which shapes the query (unset parameters
are omitted), returns the provider's document as data (the 300 candidate
document included) and maps every failing answer onto a typed refusal.
`maritime_ais_mcp/auth.py` declares the three clients — bearer for the
vessel-record client, none for the two prediction services — with the
connector User-Agent header and the SDK retry policy, and reads the one
credential setting. The SDK `Connector` serves one tool per method, the
prompts, skills, ontology resources and the source declaration.

### Interfaces

Entry point `scion_sdk.connector`: `maritime-ais-mcp = "maritime_ais_mcp:connector"`.
Settings: `OPENWATERS_AIS_TOKEN` (the AIS token; the stream subscription
carries it as a field and the vessel-record reads send it as a bearer
credential). The three endpoints are constants: the WebSocket stream, the
vessel-record API and the two prediction services. Tools: the 21 methods of
`Api`, served as `maritime_ais_*`. Sources: `maritime_ais_positions` → `Fix`
and `maritime_ais_vessels` → `Vessel` (geospatial-v1).

### Reuse

Socket transport: the `websockets` package from the SDK `stream` extra. The
code does not call `scion_sdk.streaming`. HTTP clients, retries, TLS and
auth: the SDK `open_client` declarations. Reconnect backoff: the SDK
`scion_sdk.ingest.backoff.Backoff`. The geospatial vocabulary and its shapes:
medulla geospatial-v1 (MEDULLA-GEOSPATIAL-R001/R002). The adapter family
convention: scion-sdk SCION-SOURCE-INGEST-R018. The MMSI normalization and
the sentinel rules follow the fleet's AIS reader: zero-padded marks,
unavailable codes as null.

### Decisions

- One tool per operation, not one tool per box or message type: the box, the
  message filter and the listen window are parameters of the bounded
  session operation (never a dispatch tool).
- Fix identity is deterministic (MMSI + report time), so re-sweeps of one
  report never mint a second identity; arrival order is never identity.
- The token travels in the subscription payload and the bearer header, never
  in a URL or a log; an AIS call without one refuses before the provider call
  (fail closed at the point of use — the server starts, the call refuses). The
  vessel-record client is declared bearer-governed when the token is
  provisioned and inert when it is not; the typed refusal owns the unprovisioned
  state, so no hand-rolled credential path exists.
- Bounded sessions only: a stream tool listens for `seconds` (1..300) and
  returns what it heard; continuous streaming is the SDK's concern.
- Reconnects use the SDK `Backoff` from 3 seconds, the provider's connect
  limit, and reset on each `SubscriptionConfirmation`.
- The free-tier area and MMSI caps are enforced client-side before the
  socket opens; the provider exempts a filtered subscription from the area
  cap, so the cap check skips a filtered read.
- No track code: the engine joins consecutive fixes of one vessel into its
  `:Track` through `:hasFix`/`:fixSequence` (mapping-contract rule 1).
- Bookkeeping-only ontology: the connector declares `MaritimeAisSyncRun`,
  never a second copy of `Fix` or `Vessel` (the medulla mapping contract).
- Tide and current predictions carry no ontology class: no geospatial-v1
  class fits a prediction, so the tools answer with typed records and declare
  no ingest source (research D-6).
- No retention code: the window fact is governed engine-side (R005).
- Sentinel codes become null: AIS's "not available" codes (SOG at 102.3
  knots, COG at 360°, zero ship type) are never readings.
- The MMSI is normalized the fleet's way (a 7- or 8-digit mark zero-padded
  to nine), so a coast station's leading zeros are put back.
- Every HTTP answer is typed: the shared `_get` maps 429, 451, 404 and any
  other failing status onto the declared codes; the 300 candidate document
  returns as data.
- Every request names the connector: the User-Agent header rides all three
  clients and the socket connect; the provider refuses a library default.
- The unprefixed station form serves curated records only; their
  predictions are never redistributed, so those reads answer 451 for every
  mark the service carries unprefixed (research A-6).

## Complexity Tracking

None. No row adds a suppression, an exception or a second client.

## Build contract

The repository pre-commit hooks apply. The offline suite has no live-network
dependency and no live credential, and each row has bound tests that run.

## Production caller chain

1. A fleet agent reaches the server through arbora over MCP.
2. The `Connector` in `maritime_ais_mcp/__init__.py` serves the 21 `Api`
   methods as tools; `auth.get_client` builds the clients per call.
3. The SDK source lifecycle reads `SOURCES` and calls the two stream tools
   for each sweep.

## Cross-repo seams

- `MEDULLA-GEOSPATIAL-R001`: the streams map onto `Fix` and `Vessel` ([contract](contracts/geospatial-event-mapping.md)).
- `SCION-SOURCE-INGEST-R018`: the sources follow the live-feed convention ([contract](contracts/geospatial-live-feed.md)).
