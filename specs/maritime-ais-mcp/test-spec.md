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

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-MARITIME-AIS-MCP-R001` | CONN-MARITIME-AIS-MCP-R001 (a bad box or window raises before the socket opens; the contract names the codes) | CONN-MARITIME-AIS-MCP-R001 (a missing key raises before the socket opens) | n/a: each call opens its own socket and shares no state | CONN-MARITIME-AIS-MCP-R001 (an error envelope raises and ends the whole session) | CONN-MARITIME-AIS-MCP-R001 (the fix identity is the MMSI plus the report time, so a repeat sweep mints the same identity for a frame that states a time) | CONN-MARITIME-AIS-MCP-R001 (the window is 1 to 300 seconds, and the connector sets no other timeout) | CONN-MARITIME-AIS-MCP-R001 (the key travels in the subscription payload only) | n/a: the tool holds no stored data |
| `CONN-MARITIME-AIS-MCP-R002` | CONN-MARITIME-AIS-MCP-R001 (the source tools raise on a bad box or window) | CONN-MARITIME-AIS-MCP-R001 (the source reads through the feed tools) | n/a: the SDK source lifecycle owns sweeps | n/a: the SDK source lifecycle owns receipts and checkpoints | n/a: the SDK source lifecycle owns replay | n/a: the SDK source lifecycle bounds each sweep | CONN-MARITIME-AIS-MCP-R001 (a sweep without the key raises) | n/a: the declaration is static data and the engine owns retention |
| `CONN-MARITIME-AIS-MCP-R003` | n/a: the ontology file takes no input | CONN-MARITIME-AIS-MCP-R002 (the domain classes come from the source hints) | n/a: the ontology file is static | n/a: the ontology file loads whole | n/a: the ontology file is static | n/a: no I/O beyond a file read | n/a: the ontology holds no credential or data | CONN-MARITIME-AIS-MCP-R003 (a domain class in this file fails the test) |
| `CONN-MARITIME-AIS-MCP-R004` | CONN-MARITIME-AIS-MCP-R004 (a person class in a declaration fails the test) | n/a: the check reads local declarations | n/a: the check is static | n/a: the check reads local declarations | n/a: the check is a pure read | n/a: no I/O beyond file reads | CONN-MARITIME-AIS-MCP-R004 (no person subject exists to authorize) | CONN-MARITIME-AIS-MCP-R002 (a changed mapping reruns the same check) |
