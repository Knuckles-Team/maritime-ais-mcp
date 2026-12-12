# CONN-MARITIME-AIS-MCP — Test specification

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_position_read_subscribes_with_the_token_and_the_box` |
| T-002 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_vessel_read_normalizes_the_static_and_voyage_reports` |
| T-003 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_an_invalid_bounding_box_refuses_before_the_socket_opens` |
| T-004 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_bad_window_refuses` |
| T-005 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_missing_token_refuses_before_the_socket_opens` |
| T-006 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_an_error_frame_refuses_the_session` |
| T-007 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_the_ais_sentinel_speed_and_course_become_null` |
| T-008 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_dropped_socket_reconnects_within_the_window` |
| T-009 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_subscription_confirmation_is_not_a_record` |
| T-010 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_the_area_cap_refuses_a_large_unfiltered_box` |
| T-011 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_vessel_filter_exempts_the_box_from_the_area_cap` |
| T-012 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_more_than_fifty_vessel_filters_refuse` |
| T-013 | `CONN-MARITIME-AIS-MCP-R001` | `tests/test_api_client.py::test_a_malformed_vessel_filter_refuses` |
| T-014 | `CONN-MARITIME-AIS-MCP-R002` | `tests/test_api_client.py::test_the_declared_position_source_maps_onto_the_geospatial_fix_class` |
| T-015 | `CONN-MARITIME-AIS-MCP-R002` | `tests/test_api_client.py::test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class` |
| T-016 | `CONN-MARITIME-AIS-MCP-R003` | `tests/test_api_client.py::test_the_ontology_declares_only_sync_bookkeeping` |
| T-017 | `CONN-MARITIME-AIS-MCP-R004` | `tests/test_api_client.py::test_the_connector_never_tracks_a_person` |
| T-018 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_search_returns_the_provider_document` |
| T-019 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_read_returns_the_provider_document` |
| T-020 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_track_read_returns_the_provider_document` |
| T-021 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_read_refuses_an_unknown_vessel` |
| T-022 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_shared_mmsi_candidate_answer_is_data` |
| T-023 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_read_without_a_token_refuses` |
| T-024 | `CONN-MARITIME-AIS-MCP-R005` | `tests/test_api_client.py::test_a_vessel_read_with_a_rejected_token_refuses` |
| T-025 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_extremes_read_returns_the_provider_document` |
| T-026 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_timeline_read_returns_the_provider_document` |
| T-027 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_search_returns_the_provider_document` |
| T-028 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_read_by_unprefixed_mark_returns_the_provider_document` |
| T-029 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_read_by_source_returns_the_provider_document` |
| T-030 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_extremes_read_returns_the_provider_document` |
| T-031 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_timeline_read_returns_the_provider_document` |
| T-032 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_station_read_refuses_an_unknown_station` |
| T-033 | `CONN-MARITIME-AIS-MCP-R006` | `tests/test_api_client.py::test_a_tide_read_refuses_an_invalid_parameter` |
| T-034 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_events_read_returns_the_provider_document` |
| T-035 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_timeline_read_returns_the_provider_document` |
| T-036 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_search_returns_the_provider_document` |
| T-037 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_read_by_unprefixed_mark_returns_the_provider_document` |
| T-038 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_read_by_source_returns_the_provider_document` |
| T-039 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_events_read_by_source_returns_the_provider_document` |
| T-040 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_timeline_read_by_source_returns_the_provider_document` |
| T-041 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_prediction_read_refuses_a_non_redistributable_source` |
| T-042 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_an_unprefixed_current_prediction_read_refuses_the_curated_source` |
| T-043 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_prediction_read_refuses_a_missing_model` |
| T-044 | `CONN-MARITIME-AIS-MCP-R007` | `tests/test_api_client.py::test_a_current_station_read_refuses_an_unknown_station` |
| T-045 | `CONN-MARITIME-AIS-MCP-R008` | `tests/test_api_client.py::test_every_request_carries_the_connector_user_agent` |
| T-046 | `CONN-MARITIME-AIS-MCP-R008` | `tests/test_api_client.py::test_a_rate_limited_answer_refuses` |
| T-047 | `CONN-MARITIME-AIS-MCP-R008` | `tests/test_api_client.py::test_an_unset_parameter_is_omitted` |
| T-048 | `CONN-MARITIME-AIS-MCP-R008` | `tests/test_api_client.py::test_a_server_error_refuses` |
| T-049 | `CONN-MARITIME-AIS-MCP-R009` | `tests/test_api_client.py::test_the_scion_sdk_0_16_line_is_served` |
| T-050 | `CONN-MARITIME-AIS-MCP-R009` | `tests/test_api_client.py::test_get_client_builds_the_governed_clients` |
| T-051 | `CONN-MARITIME-AIS-MCP-R010` | `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` |
| T-052 | `CONN-MARITIME-AIS-MCP-R011` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid`, `::test_the_video_source_stays_inside_the_sentence_ceiling`, `::test_the_video_source_names_its_grounding`, `::test_the_video_source_holds_no_private_content` |
| T-053 | `CONN-MARITIME-AIS-MCP-R012` | `tests/test_repo_video_source.py::test_the_pages_deploy_opts_into_the_video_render`, `::test_the_readme_links_the_rendered_video` |
| T-054 | `CONN-MARITIME-AIS-MCP-R013` | `tests/test_repo_video_source.py::test_every_sentence_declares_its_scene` |
| T-055 | `CONN-MARITIME-AIS-MCP-R014` | `tests/test_repo_video_source.py::test_the_code_scenes_name_a_documented_symbol`, `::test_the_tools_sentence_counts_the_contract` |
| T-056 | `CONN-MARITIME-AIS-MCP-R015` | `tests/test_repo_video_source.py::test_the_chain_scene_declares_the_selection_rule` |

SDK-generated behavior tests (fleet name, content, ontology, source, startup,
version) run from the SDK pytest plugin in any environment that installs it;
this repository copies none of them.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-MARITIME-AIS-MCP-R001` | CONN-MARITIME-AIS-MCP-R001 (a bad box, window, cap breach or malformed filter refuses before the socket opens; the contract names the codes) | CONN-MARITIME-AIS-MCP-R001 (a missing token refuses before the socket opens) | CONN-MARITIME-AIS-MCP-R001 (each call opens its own socket and shares no state; a dropped socket reconnects with backoff) | CONN-MARITIME-AIS-MCP-R001 (an error frame refuses the whole session) | CONN-MARITIME-AIS-MCP-R001 (the fix identity is the MMSI plus the report time, so a repeat sweep mints the same identity for a frame that states a time; reconnects never outpace the connect limit) | CONN-MARITIME-AIS-MCP-R001 (the window is 1 to 300 seconds and bounds the whole session, reconnect waits included) | CONN-MARITIME-AIS-MCP-R001 (the token travels in the subscription payload only) | n/a: the tool holds no stored data |
| `CONN-MARITIME-AIS-MCP-R002` | CONN-MARITIME-AIS-MCP-R001 (the source tools refuse a bad box or window) | CONN-MARITIME-AIS-MCP-R001 (the source reads through the feed tools) | n/a: the SDK source lifecycle owns sweeps | n/a: the SDK source lifecycle owns receipts and checkpoints | n/a: the SDK source lifecycle owns replay | n/a: the SDK source lifecycle bounds each sweep | CONN-MARITIME-AIS-MCP-R001 (a sweep without the token refuses) | n/a: the declaration is static data and the engine owns retention |
| `CONN-MARITIME-AIS-MCP-R003` | n/a: the ontology file takes no input | CONN-MARITIME-AIS-MCP-R002 (the domain classes come from the source hints) | n/a: the ontology file is static | n/a: the ontology file loads whole | n/a: the ontology file is static | n/a: no I/O beyond a file read | n/a: the ontology holds no credential or data | CONN-MARITIME-AIS-MCP-R003 (a domain class in this file fails the test) |
| `CONN-MARITIME-AIS-MCP-R004` | CONN-MARITIME-AIS-MCP-R004 (a person class in a declaration fails the test) | n/a: the check reads local declarations | n/a: the check is static | n/a: the check reads local declarations | n/a: the check is a pure read | n/a: no I/O beyond file reads | CONN-MARITIME-AIS-MCP-R004 (no person subject exists to authorize) | CONN-MARITIME-AIS-MCP-R002 (a changed mapping reruns the same check) |
| `CONN-MARITIME-AIS-MCP-R005` | CONN-MARITIME-AIS-MCP-R005 (the provider's 400 refuses as REQUEST_REFUSED with its message) | CONN-MARITIME-AIS-MCP-R005 (a missing token refuses before the request) | n/a: each call is one request | CONN-MARITIME-AIS-MCP-R005 (the 300 candidate answer returns as data, never half a vessel) | CONN-MARITIME-AIS-MCP-R008 (the SDK retry policy owns transient retries; the fix identity is the provider's) | CONN-MARITIME-AIS-MCP-R005 (the track window is at most 366 days and the tier caps the positions) | CONN-MARITIME-AIS-MCP-R005 (the token travels as a bearer credential only) | n/a: the tool holds no stored data |
| `CONN-MARITIME-AIS-MCP-R006` | CONN-MARITIME-AIS-MCP-R006 (the provider's 400 refuses as REQUEST_REFUSED with its message) | n/a: the service needs no credential | n/a: each call is one request | n/a: the document returns whole or refuses | CONN-MARITIME-AIS-MCP-R008 (the SDK retry policy owns transient retries) | CONN-MARITIME-AIS-MCP-R006 (the provider caps requests per address; 429 refuses RATE_LIMITED) | n/a: the service is public | n/a: the tool holds no stored data |
| `CONN-MARITIME-AIS-MCP-R007` | CONN-MARITIME-AIS-MCP-R007 (the provider's 400 refuses as REQUEST_REFUSED with its message) | n/a: the service needs no credential | n/a: each call is one request | CONN-MARITIME-AIS-MCP-R007 (a redistribution-refusing source refuses whole, with the official link) | CONN-MARITIME-AIS-MCP-R008 (the SDK retry policy owns transient retries) | CONN-MARITIME-AIS-MCP-R007 (the provider caps requests per address; 429 refuses RATE_LIMITED) | n/a: the service is public; redistribution is the source's term | n/a: the tool holds no stored data |
| `CONN-MARITIME-AIS-MCP-R008` | CONN-MARITIME-AIS-MCP-R008 (an unset parameter is omitted, never sent empty) | CONN-MARITIME-AIS-MCP-R009 (the clients come from the SDK declarations) | n/a: each call is one request | CONN-MARITIME-AIS-MCP-R008 (a failing answer refuses whole with the provider's status and message) | CONN-MARITIME-AIS-MCP-R008 (the SDK retry policy retries transient statuses and honors Retry-After) | CONN-MARITIME-AIS-MCP-R008 (the SDK retry policy bounds attempts and Retry-After waits) | CONN-MARITIME-AIS-MCP-R008 (every request carries the connector User-Agent) | n/a: no stored data |
| `CONN-MARITIME-AIS-MCP-R009` | n/a: the declaration takes no input | CONN-MARITIME-AIS-MCP-R009 (the SDK builds the clients; a broken declaration fails at import, never silently) | n/a: the clients are built once and shared read-only | n/a: each client is independent | n/a: no retries at build time | n/a: building a client performs no I/O | CONN-MARITIME-AIS-MCP-R009 (the token never reaches a repr, log or error message) | CONN-MARITIME-AIS-MCP-R009 (the pin moves only within the fleet range) |
| `CONN-MARITIME-AIS-MCP-R010` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-MARITIME-AIS-MCP-R010` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-MARITIME-AIS-MCP-R011` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` (an empty sentence or a broken palette color refuses by index or slot) | `::test_the_video_source_names_its_grounding` (the echoed document must exist and carry the install command) | n/a: one test process reads two files | n/a: validation is whole-file; nothing is written half-way | n/a: rerunning revalidates from the committed bytes | `::test_the_video_source_stays_inside_the_sentence_ceiling` (40 sentences, 32 words each) | n/a: the sources hold no credential; `::test_the_video_source_holds_no_private_content` refuses private content | n/a: editing the source is an ordinary docs commit |
| `CONN-MARITIME-AIS-MCP-R012` | `::test_the_pages_deploy_opts_into_the_video_render` (the caller without the opt-in line fails) | `::test_the_readme_links_the_rendered_video` (the link without the render is a dead link the test catches) | n/a: the Pages concurrency group serializes deploys | n/a: a failed render fails the deploy loudly; the site keeps the previous revision | n/a: a re-dispatched deploy re-renders from the cached model | the renderer's own 600 s narration ceiling bounds a runaway source | n/a: the deploy job's Pages scope gates the render step | rollback is a revert of the input line and the README link |
| `CONN-MARITIME-AIS-MCP-R013` | `CONN-MARITIME-AIS-MCP-R013` (a missing scene, an unknown kind or an empty ref refuses by sentence index, caught by `::test_every_sentence_declares_its_scene`) | n/a: the bound test reads the committed source and repository files only | n/a: one test process reads the source | n/a: validation is whole-file; nothing is written half-way | n/a: rerunning revalidates from the committed bytes | `CONN-MARITIME-AIS-MCP-R011` (the 40-sentence and 32-word ceilings bound the script) | n/a: the source holds no credential | n/a: editing the source is an ordinary docs commit |
| `CONN-MARITIME-AIS-MCP-R014` | `CONN-MARITIME-AIS-MCP-R014` (a code span without a public method or a sentence naming none of them refuses by sentence index, caught by `::test_the_code_scenes_name_a_documented_symbol`) | `CONN-MARITIME-AIS-MCP-R013` (the scene declaration grammar the refs ride) | n/a: one test process reads the source | n/a: validation is whole-file; nothing is written half-way | n/a: rerunning revalidates from the committed bytes | n/a: the excerpt stays inside the skill's eighteen-line ceiling | n/a: the source holds no credential | n/a: editing the source is an ordinary docs commit |
| `CONN-MARITIME-AIS-MCP-R015` | `CONN-MARITIME-AIS-MCP-R015` (a chain scene pinning a question instead of `catalogue:auto` refuses by sentence index, caught by `::test_the_chain_scene_declares_the_selection_rule`) | `CONN-MARITIME-AIS-MCP-R013` (the scene declaration grammar the ref rides); the selection rule and its own tests live in the explainer-video skill | n/a: one test process reads the source | n/a: validation is whole-file; nothing is written half-way | n/a: rerunning revalidates from the committed bytes | n/a: the painted window stays inside the skill's six-hop cap | n/a: the source holds no credential | n/a: editing the source is an ordinary docs commit |
