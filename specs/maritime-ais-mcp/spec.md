# CONN-MARITIME-AIS-MCP — Maritime AIS connector

Owner: maritime-ais-mcp.

## Outcome

The maritime connector serves its provider's maritime feed surface over MCP:
one bounded stream read tool per AIS report family, three vessel-record read
tools, seven tide prediction read tools and nine current prediction read
tools — all read-only. Two declared ingest sources map each position report
onto the medulla geospatial-v1 `:Fix` class and each static or voyage report
onto `:Vessel`, with a deterministic fix identity (MMSI plus the report time
the source states), the provider's terms on the evidence spine, and no person
as a subject anywhere in the catalog. Consecutive fixes of one vessel join
its `:Track` engine-side through `:hasFix`/`:fixSequence`; the connector
holds no track code of its own. Tide and current predictions carry no
ontology class and stay typed records. Every outbound request names the
connector, and every provider refusal surfaces as a typed code.

## Caller chain

A caller reads the feed through the served tools of
`maritime_ais_mcp/api_client.py`; the SDK serves one tool per `Api` method
and the declared sources (`maritime_ais_mcp/connector_sources.py`) through
`connector://resources`. The three HTTP clients are built by the SDK auth
declarations in `maritime_ais_mcp/auth.py`; the WebSocket transport stays an
injected socket-factory seam. Ingestion rides the SDK source lifecycle
(SCION-SOURCE-INGEST-R001: bounded extract, durable receipts, checkpoint
advance); the retention window for this high-cadence feed is a governed
engine fact (MEDULLA-GEOSPATIAL-R005) — the connector holds no retention
code of its own.

## Cross-connector use cases

The geospatial-v1 record classes this connector serves (`:Fix`, `:Vessel`,
`:Track`) join with the same classes any other fleet connector serves,
through the identities below. Each competency question joins this
connector's served classes with the classes other fleet connectors serve
through the shared geospatial-v1 vocabulary.

### CQ-1 Which recent fixes does a given vessel hold?

- Join keys: the MMSI of the static or voyage report and the report time the source states (the deterministic fix identity).
- OWL: `:hasFix` relates `:Vessel` to its `:Fix` records and `:fixSequence` orders them; both properties and their ranges are declared in the geospatial-v1 vocabulary, never redeclared here.
- SHACL: the geospatial shapes (MEDULLA-GEOSPATIAL-R002) constrain every fix node of the joined data; a fix without its source-stated time fails the shape.
- UQL: match the `:Vessel` node by MMSI, traverse `:hasFix` ordered by `:fixSequence`, return the newest fixes with their report times.

### CQ-2 Which track does a moving vessel hold and how dense are its fixes?

- Join keys: the MMSI plus the `:Track` identity the engine holds; the connector holds no track code of its own.
- OWL: the engine joins consecutive fixes of one vessel into its `:Track` through `:hasFix` and `:fixSequence`, declared in the geospatial-v1 vocabulary.
- SHACL: the joined track data carries the geospatial shapes; the retention window for this high-cadence feed stays a governed engine fact (MEDULLA-GEOSPATIAL-R005), so no shape here constrains staleness.
- UQL: match the `:Vessel` node by MMSI, traverse its `:Track`, count the `:hasFix` nodes and return the fix density and span.

### CQ-3 Which provider terms stand behind a served fix?

- Join keys: the source name of the report family and the report identity within that family.
- OWL: the provider's terms ride the evidence spine of each fix; the evidence link is a declared property of the evidence spine, not a connector-local class.
- SHACL: a served fix without its evidence-spine record fails the joined shape; the connector maps no person as a subject anywhere in the catalog (rule 6).
- UQL: match the `:Fix` node, traverse the evidence spine and return the provider terms behind each fix.

## Cross-repo seams

- Binds the medulla contract
  `specs/geospatial-world-model/contracts/connector-geospatial-mapping.md`
  (MEDULLA-GEOSPATIAL-R001 vocabulary, MEDULLA-GEOSPATIAL-R002 shapes): the
  position stream maps onto `:Fix` under rule 1 ("positions are fixes") and
  the static stream onto `:Vessel` under rule 2 ("assets are assets"); it
  never redeclares a domain class, and it never maps a person (rule 6).
- Binds the scion-sdk contract `specs/scion-source-ingest/contracts/
  geospatial-live-feed.md` (SCION-SOURCE-INGEST-R018): the source
  declarations and the `ontology_class` hints follow the geospatial
  live-feed family convention.
- Source follow-ons (not this landing): the GEV vessel picture also reads
  base-station and SAR-aircraft reports off the same socket; each lands as
  its own row here, never inside these streams' mappings.

## Scope

In scope: the stream and HTTP operations of the one external provider, the
source mappings, the prompts, skills and ontology bookkeeping of the
maritime surface.
Out of scope: server start, tests of SDK behavior, version files, container
rendering and gates (the SDK and pipelines own them); the geospatial
vocabulary itself (medulla); track joining and retention enforcement (the
engine); continuous streaming policy (the SDK's streaming concern); the
base-station and SAR follow-on sources; any paid tier of the provider.

## Why a new spec

No spec in this repository owns the maritime operations, and no connector
spec owns the provider feed surface. The geospatial vocabulary this
connector maps onto is owned by medulla (MEDULLA-GEOSPATIAL); the adapter
family convention is owned by scion-sdk (SCION-SOURCE-INGEST-R018). This
spec owns this connector's behavior against those contracts.

## User Scenarios & Testing

### User Story 1 - Read position reports (Priority: P1)

An operator listens for position reports inside a bounding box for a bounded window.

**Acceptance Scenarios**:

1. **Given** a valid box and a window of 30 seconds, **When** the position tool runs, **Then** the reply holds one fix record per position report heard.
2. **Given** a box with an edge outside its range, or west above east, **When** the tool runs, **Then** it refuses with OUT_OF_RANGE_CORNER or INVERTED_BOX before the socket opens.
3. **Given** a window of 0, 301 or 1.5, **When** the tool runs, **Then** it refuses with BAD_WINDOW before the socket opens.
4. **Given** a box above the free tier's 400 square degrees with no vessel filter, **When** the tool runs, **Then** it refuses with AREA_TOO_LARGE before the socket opens.

### User Story 2 - Read vessel reports (Priority: P1)

An operator reads the static and voyage reports heard inside the same kind of box.

**Acceptance Scenarios**:

1. **Given** a valid box, **When** the vessel tool runs, **Then** the reply holds one vessel record per static or voyage report heard.
2. **Given** no token in the environment, **When** the tool runs, **Then** it refuses with MISSING_TOKEN before the socket opens.
3. **Given** an error frame from the service, **When** the tool runs, **Then** the session refuses with SUBSCRIPTION_REFUSED.
4. **Given** a filter of more than 50 marks, **When** the tool runs, **Then** it refuses with TOO_MANY_VESSELS before the socket opens.

### User Story 3 - Ingest vessels and fixes (Priority: P1)

The SDK sweeps the declared sources and lands each report as a `Fix` or a `Vessel`.

**Acceptance Scenarios**:

1. **Given** the declared sources, **When** the SDK loads them, **Then** each position report maps onto `Fix` and each vessel report onto `Vessel`, both keyed by the MMSI.

### User Story 4 - Vessels, never people (Priority: P2)

A reviewer checks that no declaration models a person.

**Acceptance Scenarios**:

1. **Given** the sources, locations and ontology, **When** the check runs, **Then** none names a person class or a crew field.

### User Story 5 - Find a vessel and read its track (Priority: P1)

An operator searches the vessel record by area, mark or name and reads one vessel's track.

**Acceptance Scenarios**:

1. **Given** a small bounding box, **When** the search tool runs, **Then** the reply holds the provider's GeoJSON document for the vessels heard there.
2. **Given** an MMSI the service has never heard, **When** the vessel or track tool runs, **Then** it refuses with VESSEL_NOT_FOUND.
3. **Given** an MMSI many transmitters share, **When** the vessel tool runs, **Then** the 300 candidate answer returns as data.

### User Story 6 - Read the tides (Priority: P1)

An operator reads the tide extremes and timeline near a point, or at a named station.

**Acceptance Scenarios**:

1. **Given** a point and a window, **When** the extremes or timeline tool runs, **Then** the reply holds the provider's document with the station's license and attribution unchanged.
2. **Given** a station mark the service does not carry, **When** a station tool runs, **Then** it refuses with STATION_NOT_FOUND.

### User Story 7 - Read the currents (Priority: P1)

An operator reads the current events and timeline near a point, or at a named station.

**Acceptance Scenarios**:

1. **Given** a point and a window, **When** the events or timeline tool runs, **Then** the reply holds the provider's document with the station's license and attribution unchanged.
2. **Given** a point whose nearest current station's terms forbid redistribution, **When** a prediction tool runs, **Then** it refuses with REDISTRIBUTION_REFUSED, carrying the official link.
3. **Given** a station the service holds no model for, **When** a station prediction tool runs, **Then** it refuses with NO_PREDICTION_MODEL.

### User Story 8 - Name every request (Priority: P2)

A reviewer checks that every outbound request identifies the connector.

**Acceptance Scenarios**:

1. **Given** any HTTP tool call, **When** the provider receives the request, **Then** it carries the connector User-Agent naming the app, version and contact URL.
2. **Given** a rate-limited or failing answer, **When** the tool runs, **Then** it refuses with RATE_LIMITED or REQUEST_REFUSED carrying the provider's status and message.

### Edge Cases

- A box whose west edge equals its east edge passes the guard.
- A box that crosses the antimeridian has west above east and refuses.
- A speed of 102.3 knots or more and a course of 360 degrees become null.
- A ship type of zero becomes null.
- A message 24 part flagged invalid says nothing and yields no name, type or size.
- A frame that is not JSON, carries another message type or names no MMSI yields no record.
- A frame that states no report time takes the sweep start as its time.
- A window that ends with no frames heard returns an empty record list, not an error.
- A `SubscriptionConfirmation` frame confirms the subscription and yields no record.
- A socket dropped mid-session reconnects with backoff from 3 seconds and resubscribes.
- A box above 400 square degrees passes when a vessel filter narrows the read.
- A station search answer is a list, not a document; the tool returns it as recorded.
- A prediction document for a station whose license forbids redistribution never answers 200.

## Requirements

- FR-001: the two stream read tools guard the box, the window, the area and MMSI caps and normalize the reports deterministically (CONN-MARITIME-AIS-MCP-R001).
- FR-002: the declared sources map the streams onto `Fix` and `Vessel` through ontology hints, never a redeclared class (CONN-MARITIME-AIS-MCP-R002).
- FR-003: the ontology declares lifecycle bookkeeping only (CONN-MARITIME-AIS-MCP-R003).
- FR-004: no declaration models a person (CONN-MARITIME-AIS-MCP-R004).
- FR-005: the three vessel-record reads answer with the provider's document, the 300 candidate answer as data (CONN-MARITIME-AIS-MCP-R005).
- FR-006: the seven tide reads answer with the provider's document, license and attribution unchanged (CONN-MARITIME-AIS-MCP-R006).
- FR-007: the nine current reads answer with the provider's document and refuse redistribution, missing models and unknown stations with typed codes (CONN-MARITIME-AIS-MCP-R007).
- FR-008: every request names the connector and every provider answer is typed (CONN-MARITIME-AIS-MCP-R008).
- FR-009: one credential setting, constant endpoints, SDK-built clients on the scion-sdk 0.16 line (CONN-MARITIME-AIS-MCP-R009).

## Success Criteria

- SC-001: every bound test of CONN-MARITIME-AIS-MCP-R001 through CONN-MARITIME-AIS-MCP-R009 passes offline against recorded fixtures, with no live credential and no live network.
- SC-002: a caller never sees an untyped provider error: every refusal is a declared code with the provider's message (CONN-MARITIME-AIS-MCP-R005, CONN-MARITIME-AIS-MCP-R006, CONN-MARITIME-AIS-MCP-R007, CONN-MARITIME-AIS-MCP-R008).
- SC-003: the free-tier caps are enforced before the socket opens, so a refused call spends no connect or request (CONN-MARITIME-AIS-MCP-R001, CONN-MARITIME-AIS-MCP-R008).

## Assumptions

- The feed stays a public broadcast whose reports may be incomplete, delayed or spoofed.
- The geospatial vocabulary stays owned by medulla and the sweep lifecycle by the SDK.
- The operator supplies the AIS token in the environment; the tide and current services need none.
- The provider stays on the free tier this connector targets; no paid tier is assumed.
