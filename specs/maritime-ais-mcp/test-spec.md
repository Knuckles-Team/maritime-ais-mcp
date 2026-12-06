# CONN-MARITIME-AIS-MCP — Test specification

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_position_read_subscribes_with_the_key_and_the_box` |
| T-002 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_vessel_read_normalizes_the_static_and_voyage_reports` |
| T-003 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_an_invalid_bounding_box_refuses` |
| T-004 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_bad_window_refuses` |
| T-005 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_missing_key_refuses_before_the_socket_opens` |
| T-006 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_an_error_envelope_refuses` |
| T-007 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_the_ais_sentinel_speed_and_course_become_null` |
| T-008 | `CONN-MARITIME-AIS-MCP-R002` | `tests/test_api_client.py::test_the_declared_position_source_maps_onto_the_geospatial_fix_class` |
| T-009 | `CONN-MARITIME-AIS-MCP-R002` | `tests/test_api_client.py::test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class` |
| T-010 | `CONN-MARITIME-AIS-MCP-R003` | `tests/test_api_client.py::test_the_ontology_declares_only_sync_bookkeeping` |
| T-011 | `CONN-MARITIME-AIS-MCP-R004` | `tests/test_api_client.py::test_the_connector_never_tracks_a_person` |

SDK-generated behavior tests (fleet name, content, ontology, source, startup,
version) run from the SDK pytest plugin in any environment that installs it;
this repository copies none of them.
