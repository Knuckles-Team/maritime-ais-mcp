---
name: maritime-ais-operations
skill_type: skill
domain: connector
description: >-
  Read the AISStream live-vessel feed through the connector's MCP tools. Use
  when answering questions about live vessel positions, movements, names,
  ship types, hull dimensions, destinations or feed recency.
---

# Maritime AIS operations

1. Read position reports with `maritime_ais_get_position_reports`, bounded by
   a box (west, south, east, north in degrees) and a listen window
   (`seconds`, a whole number in 1..300). Each PositionReport heard becomes
   one fix.
2. Read static and voyage reports with `maritime_ais_get_vessel_reports` over
   the same box and window: name, ship type, hull dimensions, destination and
   call sign per vessel.
3. Report fixes and vessels with their MMSI, name, position and the report
   time the source states. Never invent a position the feed does not report.
4. AIS is a public broadcast: it may be incomplete, delayed, spoofed or
   decoded in error. Report vessels as reported; never present them as
   navigation truth.
5. The feed models vessels — assets, never people: no answer names a natural
   person as a subject of the data, and no record carries a crew field.
