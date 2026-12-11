# Seam: geospatial live-feed convention

Provider: scion-sdk SCION-SOURCE-INGEST-R018
Consumer: maritime-ais-mcp CONN-MARITIME-AIS-MCP-R002

## Wire shape

The source declaration follows the geospatial live-feed family convention. The SDK source lifecycle owns bounded sweeps, durable receipts and checkpoint advance (`SCION-SOURCE-INGEST-R001`). The connector holds no retention code.

## Refusal codes

The connector adds no refusal code to the sweep. The tool contracts declare `MISSING_TOKEN`, `OUT_OF_RANGE_CORNER`, `INVERTED_BOX`, `BAD_WINDOW`, `SUBSCRIPTION_REFUSED`, `AREA_TOO_LARGE` and `TOO_MANY_VESSELS`. The code raises the SDK typed `RefusalError` for each, served as an MCP error carrying the code and reason; a non-numeric edge or window raises TypeError for the SDK's invalid-params path.

## Authoritative types

The `source_meta` helper in `scion_sdk.ingest.live_declaration`.

## Test vectors

`tests/test_api_client.py::test_the_declared_position_source_maps_onto_the_geospatial_fix_class` and `tests/test_api_client.py::test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class`.
