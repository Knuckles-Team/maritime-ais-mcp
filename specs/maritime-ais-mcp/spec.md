# CONN-MARITIME-AIS-MCP — Maritime AIS connector

Owner: maritime-ais-mcp.

## Outcome

The maritime connector serves the AISStream live-vessel feed surface over
MCP: one bounded read tool per feed report family, and two declared ingest
sources that map each position report onto the medulla geospatial-v1 `:Fix`
class and each static or voyage report onto `:Vessel` — so live vessel
positions and identities enter the world model through one vocabulary, with
a deterministic fix identity (MMSI plus the report time the source states),
the source's terms on the evidence spine, and no person as a subject
anywhere in the catalog. Consecutive fixes of one vessel join its `:Track`
engine-side through `:hasFix`/`:fixSequence`; the connector holds no track
code of its own.

## Caller chain

A caller reads the feed through the served tools
`maritime_ais_get_position_reports` and `maritime_ais_get_vessel_reports`
(`maritime_ais_mcp/api_client.py`); the SDK serves one tool per `Api` method
and the declared sources (`maritime_ais_mcp/connector_sources.py`) through
`connector://resources`. Ingestion rides the SDK source lifecycle
(SCION-SOURCE-INGEST-R001: bounded extract, durable receipts, checkpoint
advance); the retention window for this high-cadence feed is a governed
engine fact (MEDULLA-GEOSPATIAL-R005) — the connector holds no retention
code of its own.

## Cross-repo seams

- Binds the medulla contract
  `specs/geospatial-world-model/contracts/connector-geospatial-mapping.md`
  (MEDULLA-GEOSPATIAL-R001 vocabulary, MEDULLA-GEOSPATIAL-R002 shapes): the
  position stream maps onto `:Fix` under rule 1 ("positions are fixes") and
  the static stream onto `:Vessel` under rule 2 ("assets are assets"); it
  never re-declares a domain class, and it never maps a person (rule 6).
- Binds the scion-sdk contract `specs/scion-source-ingest/contracts/
  geospatial-live-feed.md` (SCION-SOURCE-INGEST-R018): the source
  declarations and the `ontology_class` hints follow the geospatial
  live-feed family convention.
- Source follow-ons (not this landing): the GEV vessel picture also reads
  base-station and SAR-aircraft reports off the same socket; each lands as
  its own row here, never inside these streams' mappings.

## Scope

In scope: the feed operations, the source mappings, the prompts, skills and
ontology bookkeeping of the maritime surface.
Out of scope: server start, tests of SDK behavior, version files, container
rendering and gates (the SDK and pipelines own them); the geospatial
vocabulary itself (medulla); track joining and retention enforcement (the
engine); continuous streaming policy (the SDK's streaming concern); the
base-station and SAR follow-on sources.

## Why a new spec

No spec in this repository owns the maritime operations, and no connector
spec owns the AISStream feed surface. The geospatial vocabulary this
connector maps onto is owned by medulla (MEDULLA-GEOSPATIAL); the adapter
family convention is owned by scion-sdk (SCION-SOURCE-INGEST-R018). This
spec owns this connector's behavior against those contracts.
