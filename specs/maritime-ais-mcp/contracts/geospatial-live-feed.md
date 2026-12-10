# Seam: geospatial live-feed convention

Provider: scion-sdk SCION-SOURCE-INGEST-R018
Consumer: maritime-ais-mcp CONN-MARITIME-AIS-MCP-R002

## Wire shape

The source declaration follows the geospatial live-feed family convention. The SDK source lifecycle owns bounded sweeps, durable receipts and checkpoint advance (`SCION-SOURCE-INGEST-R001`). The connector holds no retention code.

## Refusal codes

The connector adds no refusal code to the sweep. The tool contracts declare `OUT_OF_RANGE_CORNER`, `INVERTED_BOX`, `BAD_WINDOW`, `MISSING_KEY` and `SUBSCRIPTION_REFUSED`. The code raises a plain ValueError for each.

## Authoritative types

The `source_meta` helper in `scion_sdk.ingest.live_declaration`.

## Test vectors

`tests/test_api_client.py::test_the_declared_position_source_maps_onto_the_geospatial_fix_class` and `tests/test_api_client.py::test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class`.
