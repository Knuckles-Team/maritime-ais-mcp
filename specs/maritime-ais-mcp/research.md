# CONN-MARITIME-AIS-MCP — Research

Governing spec: [spec.md](spec.md). Plan: [plan.md](plan.md).

## Grounding

- Entry point: `maritime_ais_mcp/api_client.py:464` and `maritime_ais_mcp/api_client.py:494` serve the two stream tools; `maritime_ais_mcp/api_client.py:579`, `maritime_ais_mcp/api_client.py:621`, `maritime_ais_mcp/api_client.py:637`, `maritime_ais_mcp/api_client.py:661` through `maritime_ais_mcp/api_client.py:970` serve the nineteen HTTP reads.
- Caller: `maritime_ais_mcp/api_client.py:521` runs the shared bounded session for both stream tools.
- Contract: `maritime_ais_mcp/api_client.py:317` holds the box guard, `maritime_ais_mcp/api_client.py:334` the window guard, `maritime_ais_mcp/api_client.py:344` the token guard, `maritime_ais_mcp/api_client.py:356` the filter guard and `maritime_ais_mcp/api_client.py:374` the free-tier area cap.
- Contract: `maritime_ais_mcp/api_client.py:283` reads frames: a `SubscriptionConfirmation` confirms and yields no record, the provider's error frame refuses the session.
- Normalizer: `maritime_ais_mcp/api_client.py:212` builds one fix record and `maritime_ais_mcp/api_client.py:236` one vessel record.
- Contract: `maritime_ais_mcp/api_client.py:417` maps every HTTP answer onto data or a typed refusal and `maritime_ais_mcp/api_client.py:402` carries the provider's message.
- Entry point: `maritime_ais_mcp/auth.py:34`, `maritime_ais_mcp/auth.py:42` and `maritime_ais_mcp/auth.py:48` declare the three governed clients; `maritime_ais_mcp/auth.py:56` builds the `Api` per call.
- Constants: `maritime_ais_mcp/api_client.py:60` through `maritime_ais_mcp/api_client.py:66` hold the endpoints, `maritime_ais_mcp/api_client.py:69` the User-Agent and `maritime_ais_mcp/api_client.py:78` through `maritime_ais_mcp/api_client.py:87` the caps and the backoff bounds.
- Source declaration: `maritime_ais_mcp/connector_sources.py:30` and `maritime_ais_mcp/connector_sources.py:47` declare the two streams.
- Contract: `maritime_ais_mcp/connector_contracts.py:95` declares the tool use, `maritime_ais_mcp/connector_contracts.py:287` the links, `maritime_ais_mcp/connector_contracts.py:357` the locations and `maritime_ais_mcp/connector_contracts.py:373` the role.
- Entry point: `maritime_ais_mcp/__init__.py:8` declares the `Connector` the SDK serves.
- Ontology: `maritime_ais_mcp/ontology/maritime-ais.ttl:25` declares the one bookkeeping class.
- Manifest: `pyproject.toml:11` pins the SDK line the fleet serves.
- Existing rows: `CONN-MARITIME-AIS-MCP-R001` through `CONN-MARITIME-AIS-MCP-R009` in [requirements.md](requirements.md).
- Tests: `tests/test_api_client.py:243` binds the subscription and `tests/test_api_client.py:1125` the governed clients.
- Provider fact: `tests/fixtures/ws-error-frame.json:2` holds the provider's own refusal document and `tests/fixtures/tides-station-404.json:2` its station-lookup 404; the recorded set is the offline proof of every tool.
- Provider fact: `tests/fixtures/currents-station-events-451.json:2` holds the provider's redistribution refusal and `tests/fixtures/currents-station-events-404.json:2` its missing-model answer; no fixture carries a credential.
- Cross-repo row: `MEDULLA-GEOSPATIAL-R001` owns the `Fix` and `Vessel` vocabulary.
- Cross-repo row: `MEDULLA-GEOSPATIAL-R005` owns the retention window.
- Cross-repo row: `SCION-SOURCE-INGEST-R001` owns bounded sessions and durable receipts.
- Cross-repo row: `SCION-SOURCE-INGEST-R018` owns the geospatial live-feed convention.

## Assumptions

- A-1: The AIS feed is a public broadcast that needs the token in the subscription payload, and the vessel-record reads authenticate with a bearer credential. Status: resolved-by-fact `maritime_ais_mcp/auth.py:34`. Decision: the token travels in the subscription payload and the bearer header, never in a URL or a log.
- A-2: A bad box, window, filter or cap breach refuses before the socket opens. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:317`. Decision: the guards raise the SDK typed `RefusalError` carrying the declared codes (D-1); a non-numeric edge or window raises TypeError for the SDK's invalid-params path.
- A-3: The socket transport is an injected seam. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:100`. Decision: tests inject a fake socket and open no connection; the shipped factory names the connector on the handshake.
- A-4: The retention window is a governed engine fact. Status: resolved-by-fact `maritime_ais_mcp/connector_sources.py:1`. Decision: the connector holds no retention code.
- A-5: A fix identity needs the report time. Status: resolved-by-fact `maritime_ais_mcp/api_client.py:212`. Decision: a frame that states no time takes the sweep start, and the identity shape still follows the source-stated shape (D-2).
- A-6: The unprefixed station prediction form serves curated records only. Status: resolved-by-fact `tests/fixtures/currents-station-events-451.json:2`. Decision: those two reads answer REDISTRIBUTION_REFUSED with the provider's message and the official link (`CONN-MARITIME-AIS-MCP-R007`).
- A-7: The SDK credential declaration reads its secret at build time, not at request time. Status: resolved-by-fact `scion_sdk/auth/rotating.py:36`. Decision: the vessel-record declaration is conditional on provisioning (D-4); the typed MISSING_TOKEN refusal owns the unprovisioned state.
- A-8: A geospatial-v1 class fits a tide or current prediction or station. Status: decided D-6. Decision: none fits — `:Prediction` is a propagated position of an asset, `:GroundStation` serves space objects and the module's places are places of movement; the tools answer with typed records and the ownership question goes to REPORT.md.

## Gap sweep

- crud: n/a: the surface is read-only — the feed is a public broadcast and no row writes or deletes.
- consumers: CONN-MARITIME-AIS-MCP-R002
- config: CONN-MARITIME-AIS-MCP-R009
- docs: n/a: the README and the env example are delivery documentation; the behaviour they document is owned by CONN-MARITIME-AIS-MCP-R009.
- observability: n/a: the SDK serve path owns trace events and metrics for every tool call; the connector adds no telemetry code.
- security-privacy: CONN-MARITIME-AIS-MCP-R004
- performance: CONN-MARITIME-AIS-MCP-R001
- deploy: n/a: the deployment repo and the pipelines own images and rendering; this change renames one secret key there and deploys nothing.
- non-goals: CONN-MARITIME-AIS-MCP-R003

## Contradictions

- same-repo: none found against the nine rows of this repository.
- cross-repo-index: none found; the index built from the lane's clones resolves every cited cross-repo row (MEDULLA-GEOSPATIAL-R001, MEDULLA-GEOSPATIAL-R002, MEDULLA-GEOSPATIAL-R005, SCION-SOURCE-INGEST-R001, SCION-SOURCE-INGEST-R018) against its owning repository.
- constitution: none found.
- ecosystem-boundaries: none found; the connector owns calls and mappings only — medulla owns the vocabulary and the track join, the SDK owns the transports and the governances.
- C-1: The auth design wanted a lazily resolved bearer credential, but the SDK `RotatingAuth` reads its secret at build time (`scion_sdk/auth/rotating.py:36`): an unprovisioned import would fail. Resolution: decided D-4.

## Alternatives

- One tool per box or message type. Rejected: the box, the message filter and the listen window are parameters of one bounded session operation.
- Identity by arrival order. Rejected: a repeat sweep would mint a second identity for one report.
- Track joining in the connector. Rejected: the engine joins fixes into a track.
- Continuous streaming in the tool. Rejected: the SDK owns streaming policy and each call stays bounded.
- A hand-rolled WebSocket or HTTP client. Rejected: the SDK stream extra and the `open_client` declarations serve the transports; the connector owns the subscription, the guards and the mappings only.
- An invented ontology class for the tide and current records. Rejected: the mapping contract forbids a second copy of a domain class and no geospatial-v1 class fits (D-6); the question goes to REPORT.md.
- Endpoint overrides as settings. Rejected: the endpoints are constants and the config surface stays one token setting (D-5).

## Decisions

- D-1: The stream guards raise the SDK typed `RefusalError` carrying the declared reason codes; a non-numeric edge or window raises TypeError, which the SDK serves as an invalid-params error.
- D-2: A frame that states no report time takes the sweep start, so every record has a time and one identity per vessel per report.
- D-3: Licence checks for a use class stay in the engine, and the connector holds no refusal for them.
- D-4: The vessel-record client is declared bearer-governed when the token is provisioned and inert when it is not; the typed MISSING_TOKEN refusal owns the unprovisioned state, because the SDK credential declaration reads its secret at build time.
- D-5: The three endpoints are constants and the connector's whole config surface is one token setting.
- D-6: No geospatial-v1 class fits a tide or current prediction or station: the tools answer with typed records, carry no ontology hint, and the ownership question goes to REPORT.md as a question, never an invented class.
- D-7: The by-source station mark is quoted segment by segment and rejoined with `/`, because the route takes the raw two-segment mark and the mark's own characters must not expand the path.
- D-8: The connector adopts the release-asset hosting path (PIPE-PAGES-R071) and drops the Pages video input. Reason: the Pages artifact path re-uploads the whole artifact on every deploy, so the video weight rides every deploy forever; the release-asset path costs nothing per deploy. The scene content digest records the re-render rule: a video re-renders only when the committed scenes change. Status: decided, piloted end to end in this connector and flagged for owner review before fleet adoption.

## SDK refusal serving

Fact: the 0.16 SDK serves `scion_sdk.exceptions.RefusalError` (`scion_sdk/exceptions.py:35`) through `TypedRefusalErrorHandlingMiddleware` (`scion_sdk/mcp/middleware.py:41`): an exception naming an integer `code` and a string `reason` reaches the caller as that code with `"<reason>: <message>"` and `{"reason": <reason>}` (`scion_sdk/mcp/middleware.py:59`), and a default refusal carries the `-32000` code (`scion_sdk/mcp/middleware.py:38`). A plain TypeError falls to the stock invalid-params handler. The connector raises `RefusalError` for every declared code and never a bare ValueError.

## Review

- Author: connector author agent
- Reviewer: independent reviewer agent
- R-1: The old design raised plain errors for the guards, assuming the SDK maps no code onto a raised exception; the 0.16 SDK serves a typed `RefusalError` with its code and reason. Closed by: decided D-1.
- R-2: The bearer declaration was assumed to resolve its credential lazily at request time; the SDK reads the secret at build time, so an unprovisioned import would fail. Closed by: decided D-4.
- R-3: The repeat-sweep identity claim fails for a frame with no stated time, whose identity takes the sweep start. Closed by: CONN-MARITIME-AIS-MCP-R001.
- R-4: A source-qualified station mark quoted whole would arrive as one path segment and split at the wrong place; the route needs the raw two-segment mark. Closed by: decided D-7.
- R-5: The unprovisioned environment was an unknown for the suite and the server start. Closed by: CONN-MARITIME-AIS-MCP-R009.
