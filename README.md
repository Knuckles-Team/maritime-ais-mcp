# maritime-ais-mcp

MCP connector for the AISStream live-vessel feed. The SDK serves everything
over MCP: tools, prompts, skills, ontology resources and the data-source
declaration (`connector://resources`).

    pip install maritime-ais-mcp
    maritime-ais-mcp --transport stdio

Settings: `AISSTREAM_API_KEY` — the AISStream subscription key, carried as a
field of the subscription payload (never in a URL or a header); a sweep
without one refuses. Optional: `MARITIME_AIS_BASE_URL` — override the
AISStream WebSocket endpoint (default `wss://stream.aisstream.io/v0/stream`).
The AISStream service is free and in beta: AIS is a public broadcast, with no
formal terms of service.

Each position report becomes one `Fix` and each static voyage report one
`Vessel` of the medulla geospatial-v1 vocabulary through the declared source
mappings, with a deterministic fix identity (MMSI plus the report time the
source states) — the connector never re-declares a domain class, models
vessels as assets (never people), leaves track joining to the engine, and
holds no retention code of its own. See `specs/maritime-ais-mcp/`.
