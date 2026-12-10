# CONN-MARITIME-AIS-MCP — Research

Governing spec: [spec.md](spec.md). Plan: [plan.md](plan.md).

## Grounding

- Entry point: `maritime_ais_mcp/api_client.py:290` serves `Api.get_position_reports` as a tool.
- Entry point: `maritime_ais_mcp/api_client.py:310` serves `Api.get_vessel_reports` as a tool.
- Caller: `maritime_ais_mcp/api_client.py:329` runs the shared bounded session for both tools.
- Contract: `maritime_ais_mcp/api_client.py:254` holds the box guard and `maritime_ais_mcp/api_client.py:269` the window guard.
- Contract: `maritime_ais_mcp/api_client.py:342` refuses a sweep with no key before the socket opens.
- Contract: `maritime_ais_mcp/api_client.py:248` refuses the session on an error envelope.
- Contract: `maritime_ais_mcp/connector_contracts.py:29` and `maritime_ais_mcp/connector_contracts.py:61` declare the five typed refusals for the two tools.
- Contract: `maritime_ais_mcp/connector_contracts.py:100` declares the data locations for the two streams.
- Normalizer: `maritime_ais_mcp/api_client.py:156` builds one fix record and `maritime_ais_mcp/api_client.py:180` one vessel record.
- Normalizer: `maritime_ais_mcp/api_client.py:43` holds the unavailable-code sentinels for speed and course.
- Entry point: `maritime_ais_mcp/auth.py:18` builds the client from the environment.
- Data store: none held by the connector; `maritime_ais_mcp/connector_sources.py:24` hands records to the engine.
- Source declaration: `maritime_ais_mcp/connector_sources.py:27` and `maritime_ais_mcp/connector_sources.py:44` declare the two streams.
- Existing rows: `CONN-MARITIME-AIS-MCP-R001` to `CONN-MARITIME-AIS-MCP-R004` in [requirements.md](requirements.md).
- Tests: `tests/test_api_client.py:129` and `tests/test_api_client.py:203` bind the read and the box guard.
- Cross-repo row: `MEDULLA-GEOSPATIAL-R001` owns the `Fix` and `Vessel` vocabulary.
- Cross-repo row: `MEDULLA-GEOSPATIAL-R005` owns the retention window.
- Cross-repo row: `SCION-SOURCE-INGEST-R001` owns bounded sessions and durable receipts.
- Cross-repo row: `SCION-SOURCE-INGEST-R018` owns the geospatial live-feed convention.

## Assumptions

- A-1: The feed is a public broadcast that needs only a key in the subscription. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:347`. Decision: the key travels in the subscription payload and nowhere else.
- A-2: A bad box or window raises a plain error and the contract names the typed code. Status: decided D-1. Decision: the contract names `OUT_OF_RANGE_CORNER`, `INVERTED_BOX` and `BAD_WINDOW`, and the SDK serves the raised error as an invalid-params error without the code (R-1).
- A-3: The socket transport is injected. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:352`. Decision: tests inject a fake socket and open no connection.
- A-4: The retention window is an engine fact. Status: resolved-by-fact `maritime_ais_mcp/connector_sources.py:1`. Decision: the connector holds no retention code.
- A-5: The fix identity needs the report time. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:167`. Decision: the record takes the sweep start when a frame states no time, as C-1 records.

## Gap sweep

- crud: CONN-MARITIME-AIS-MCP-R001
- consumers: CONN-MARITIME-AIS-MCP-R002
- config: n/a: the two settings, the key and the endpoint override, are read in `auth.py` and add no behavior beyond R001
- docs: CONN-MARITIME-AIS-MCP-R004
- observability: n/a: the SDK serve path owns trace events and metrics for every tool
- security-privacy: CONN-MARITIME-AIS-MCP-R004
- performance: CONN-MARITIME-AIS-MCP-R001
- deploy: n/a: the SDK and pipelines own images and rendering
- non-goals: CONN-MARITIME-AIS-MCP-R003

## Contradictions

- same-repo: none found against the four rows of this repository
- cross-repo-index: none found; the index is absent locally, so the cited rows are checked by name only
- constitution: none found
- ecosystem-boundaries: none found; the connector owns calls and mappings only, medulla owns the vocabulary and the track join
- C-1: Row R001 names the report time the source states, but `maritime_ais_mcp/api_client.py:167` uses the sweep start when a frame states none. Resolution: decided D-2.

## Alternatives

- One tool per box or message type. Rejected: the box and filter are parameters of one bounded session operation.
- Identity by arrival order. Rejected: a repeat sweep would mint a second identity for one report.
- Track joining in the connector. Rejected: the engine joins fixes into a track.
- Continuous streaming in the tool. Rejected: the SDK owns streaming policy and each call stays bounded.

## Decisions

- D-1: The contract names the typed codes, and the code raises plain errors.
- D-2: The fallback to the sweep start stays so every record has a time, and a fix with no stated time has a per-sweep identity.
- D-3: Licence checks for a use class stay in the engine, and the connector holds no refusal for them.
- D-4: The connector keeps the contract codes as declared names and raises plain exceptions, because the SDK offers no code mapping.
- D-5: The decisions live in this section, and the index note says the rows are checked by name only.

## SDK refusal mapping

Fact: the SDK invokes an `Api` method with no exception handler (`scion_sdk/mcp/_method_invoke.py:98-137`). The served middleware stack puts `TypedRefusalErrorHandlingMiddleware` first (`scion_sdk/mcp/middleware.py:125-128`). That class passes through only an exception with an integer `code` and a string `reason`, or a `PermissionError` (`scion_sdk/mcp/middleware.py:59-78`). A plain ValueError or TypeError falls to the stock handler, which returns the MCP error `-32602 Invalid params: <message>` (`fastmcp/server/middleware/error_handling.py:105-106`). The SDK reads `Refusal(code=...)` entries only to render the contract graph and to count declared refusals (`scion_sdk/surface_contracts/__init__.py:335-341`, `:565-570`). It maps no code onto a raised exception. The caller sees the message text and the invalid-params code, and never the contract code.

## Review

- Author: connector author agent
- Reviewer: independent reviewer agent
- R-1: A-2 said the SDK reports the raised error against the contract codes, and the SDK maps no code onto a raised exception. Closed by: decided D-4.
- R-2: R002 said a deployment whose use class the licence refuses refuses the stream, and no code or test does that. Closed by: CONN-MARITIME-AIS-MCP-R002.
- R-3: The plan named `scion_sdk.streaming` and `scion_sdk/geospatial/` as reused modules, and the code calls neither. Closed by: CONN-MARITIME-AIS-MCP-R001.
- R-4: The repeat-sweep idempotency claim fails for a frame with no stated time, whose identity takes the sweep start. Closed by: CONN-MARITIME-AIS-MCP-R001.
- R-5: The `D-2` decision sat in the Contradictions list, and the cross-repo index note named a gate run that the review could not reproduce. Closed by: decided D-5.
