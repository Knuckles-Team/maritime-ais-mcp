# Seam: vessel and fix mapping

Provider: medulla MEDULLA-GEOSPATIAL-R001
Consumer: maritime-ais-mcp CONN-MARITIME-AIS-MCP-R002

## Wire shape

The source `maritime_aisstream_positions` sets `ontology_class` to `Fix`, `records_path` to `messages` and `id_field` to `fix_id`. Its fields are `geoLatitude`, `geoLongitude`, `observedAt`, `speedOverGround`, `courseOverGround` and `registeredMark`. The source `maritime_aisstream_vessels` sets `ontology_class` to `Vessel` and `id_field` to `mmsi`, with the field `registeredMark`. The retention window is a governed engine fact (`MEDULLA-GEOSPATIAL-R005`). The connector never redeclares a class.

## Refusal codes

The connector adds no refusal code at this seam.

## Authoritative types

The geospatial-v1 `Fix` and `Vessel` classes in medulla. The `source_meta` helper in `scion_sdk.ingest.live_declaration`.

## Test vectors

`tests/test_api_client.py::test_the_declared_position_source_maps_onto_the_geospatial_fix_class` and `tests/test_api_client.py::test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class`.
