---
name: maritime-ais-operations
skill_type: skill
domain: connector
description: >-
  Read the maritime feed through the connector's MCP tools. Use
  when answering questions about live vessel positions, movements, names,
  ship types, hull dimensions, destinations, vessel records, feed recency,
  tide extremes, tide timelines, tide stations, current events, current
  timelines or current stations.
---

# Maritime AIS operations

## The stream

1. Read position reports with `maritime_ais_get_position_reports`, bounded by
   a box (west, south, east, north in degrees), a listen window (`seconds`, a
   whole number in 1..300) and at most 50 nine-digit vessel marks (`mmsi`).
   Each PositionReport heard becomes one fix. A box above the free tier's 400
   square degrees refuses unless a vessel filter narrows the read.
2. Read static and voyage reports with `maritime_ais_get_vessel_reports` over
   the same box, window and filter: name, ship type, hull dimensions,
   destination and call sign per vessel.
3. Report fixes and vessels with their MMSI, name, position and the report
   time the source states. Never invent a position the feed does not report.

## The vessel record

4. Search the vessel record with `maritime_ais_find_vessels` by bounding box
   (`minLat,minLon,maxLat,maxLon`), MMSI, IMO, name or MMSI-prefix query,
   distance-ordering point, transponder class, ship type, minimum speed or
   report age. Read one vessel with `maritime_ais_get_vessel` and its
   positions with `maritime_ais_get_vessel_track` over a window.
5. The 300 candidate answer for a mark many transmitters share is data:
   report the candidates, never half a vessel.

## The tides and the currents

6. Read the tide extremes and timeline nearest a point with
   `maritime_ais_get_tide_extremes` and `maritime_ais_get_tide_timeline`, or
   at one station named by its source-qualified mark with
   `maritime_ais_get_tide_station_extremes` and
   `maritime_ais_get_tide_station_timeline`. Search stations with
   `maritime_ais_find_tide_stations`; read one with `maritime_ais_get_tide_station`
   (unprefixed mark) or `maritime_ais_get_tide_station_by_source`
   (source-qualified mark).
7. Read the current events and timeline nearest a point with
   `maritime_ais_get_current_events` and `maritime_ais_get_current_timeline`,
   or at one station with `maritime_ais_get_current_station_events`,
   `maritime_ais_get_current_station_events_by_source`,
   `maritime_ais_get_current_station_timeline` and
   `maritime_ais_get_current_station_timeline_by_source`. Search stations with
   `maritime_ais_find_current_stations`; read one with
   `maritime_ais_get_current_station` or `maritime_ais_get_current_station_by_source`.
8. Carry the station's `license` and `attribution` with every prediction
   answer, unchanged. A tide or current answer is a prediction model's
   output, never an observation. When a refusal names an official source
   (the source terms forbid redistribution), give that source with the answer.

## The boundary

9. AIS is a public broadcast: it may be incomplete, delayed, spoofed or
   decoded in error. Report vessels as reported; never present them as
   navigation truth.
10. The feed models vessels — assets, never people: no answer names a natural
    person as a subject of the data, and no record carries a crew field.
