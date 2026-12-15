# CONN-MARITIME-AIS-MCP — Tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. One task per requirement row.

- [x] T001 [US1] CONN-MARITIME-AIS-MCP-R001 One tool per stream read, with the box, window, cap and filter guards and the deterministic fix normalization.
- [x] T002 [US3] CONN-MARITIME-AIS-MCP-R002 The declared sources map onto the geospatial Fix and Vessel classes.
- [x] T003 [US3] CONN-MARITIME-AIS-MCP-R003 The ontology declares lifecycle bookkeeping only.
- [x] T004 [US4] CONN-MARITIME-AIS-MCP-R004 The ethics boundary: vessels are assets, never people.
- [x] T005 [US5] CONN-MARITIME-AIS-MCP-R005 One tool per vessel-record operation.
- [x] T006 [US6] CONN-MARITIME-AIS-MCP-R006 One tool per tide prediction operation.
- [x] T007 [US7] CONN-MARITIME-AIS-MCP-R007 One tool per current prediction operation.
- [x] T008 [US8] CONN-MARITIME-AIS-MCP-R008 Every outbound request names the connector and every provider answer is typed.
- [x] T009 [US2] CONN-MARITIME-AIS-MCP-R009 One credential setting, constant endpoints, SDK-built clients.
- [x] T010 [US1] CONN-MARITIME-AIS-MCP-R010 Serve the scion-sdk 0.16 line: move the pin, relock, and bind the test.
- [ ] T011 [US1] CONN-MARITIME-AIS-MCP-R011 Commit the narration source and bind tests/test_repo_video_source.py.
- [ ] T012 [US1] CONN-MARITIME-AIS-MCP-R012 Publish the video as a release asset of the dedicated immutable `video-<version>` release, record the scene content digest in docs/video/digest.json, link the video from README.md by release asset URL and drop the Pages video input.
- [ ] T013 [US1] CONN-MARITIME-AIS-MCP-R013 Serve the surface through the package aggregator: keep the declaration module as the re-export, keep the served surface byte-identical and bind the differential test.
