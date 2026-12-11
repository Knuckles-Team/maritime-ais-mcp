"""What the maritime surface declares: tool use, links, data locations and roles.

The SDK serves these as the `ontology://` contracts resource and answers "how
do I do task X" from them. Every tool is called by a step and named by a link.
The locations hold the medulla geospatial-v1 classes the streams map onto
(:Fix and :Vessel, MEDULLA-GEOSPATIAL-R001; the mapping contract's rule 1
"positions are fixes"); the connector's own ontology declares only its
sync-lifecycle bookkeeping (CONN-MARITIME-AIS-MCP-R003). The tide and current
predictions carry no ontology class — no geospatial-v1 class fits a
prediction — so they answer with typed records and declare no location
(research D-6). The surface audit reads this module statically: every
declaration states its literals.
"""

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

CONTRACTS = (
    ToolUseContract(
        "read-vessel-positions",
        (
            ToolStep(
                "maritime_ais_get_position_reports",
                params=("west", "south", "east", "north", "seconds", "mmsi"),
                result=("time", "messages"),
                refusals=(
                    Refusal(
                        "MISSING_TOKEN",
                        "OPENWATERS_AIS_TOKEN is not set: the AIS calls need the token",
                    ),
                    Refusal(
                        "OUT_OF_RANGE_CORNER",
                        "a box edge is outside its latitude or longitude range",
                    ),
                    Refusal("INVERTED_BOX", "a box min edge exceeds its max edge"),
                    Refusal("BAD_WINDOW", "seconds must be a whole number in 1..300"),
                    Refusal(
                        "SUBSCRIPTION_REFUSED",
                        "the AIS provider refused the subscription",
                    ),
                    Refusal(
                        "AREA_TOO_LARGE",
                        "the box exceeds the free tier's area cap and no vessel filter narrows the read",
                    ),
                    Refusal(
                        "TOO_MANY_VESSELS", "the vessel filter holds more than 50 marks"
                    ),
                ),
            ),
        ),
        description="One bounded session of position reports inside a box.",
    ),
    ToolUseContract(
        "read-vessel-reports",
        (
            ToolStep(
                "maritime_ais_get_vessel_reports",
                params=("west", "south", "east", "north", "seconds", "mmsi"),
                result=("time", "messages"),
                refusals=(
                    Refusal(
                        "MISSING_TOKEN",
                        "OPENWATERS_AIS_TOKEN is not set: the AIS calls need the token",
                    ),
                    Refusal(
                        "OUT_OF_RANGE_CORNER",
                        "a box edge is outside its latitude or longitude range",
                    ),
                    Refusal("INVERTED_BOX", "a box min edge exceeds its max edge"),
                    Refusal("BAD_WINDOW", "seconds must be a whole number in 1..300"),
                    Refusal(
                        "SUBSCRIPTION_REFUSED",
                        "the AIS provider refused the subscription",
                    ),
                    Refusal(
                        "AREA_TOO_LARGE",
                        "the box exceeds the free tier's area cap and no vessel filter narrows the read",
                    ),
                    Refusal(
                        "TOO_MANY_VESSELS", "the vessel filter holds more than 50 marks"
                    ),
                ),
            ),
        ),
        description="One bounded session of static and voyage reports inside a box.",
    ),
    ToolUseContract(
        "find-vessels",
        (
            ToolStep(
                "maritime_ais_find_vessels",
                params=(
                    "bbox",
                    "mmsi",
                    "imo",
                    "q",
                    "around",
                    "kind",
                    "vessel_class",
                    "ship_type",
                    "min_sog",
                    "max_age",
                    "max_age_moving",
                ),
                result=("features",),
                refusals=(
                    Refusal(
                        "MISSING_TOKEN",
                        "OPENWATERS_AIS_TOKEN is not set: the vessel-record reads need the token",
                    ),
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal("VESSEL_NOT_FOUND", "the service has never heard the mark"),
                ),
            ),
        ),
        description="A search of the vessel record by area, mark, name or report age.",
    ),
    ToolUseContract(
        "read-vessel-record",
        (
            ToolStep(
                "maritime_ais_get_vessel",
                params=("mmsi",),
                result=("geometry", "properties", "attribution"),
                refusals=(
                    Refusal(
                        "MISSING_TOKEN",
                        "OPENWATERS_AIS_TOKEN is not set: the vessel-record reads need the token",
                    ),
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal("VESSEL_NOT_FOUND", "the service has never heard the mark"),
                ),
            ),
            ToolStep(
                "maritime_ais_get_vessel_track",
                params=("mmsi", "start", "end", "interval", "limit"),
                result=("geometry", "properties", "attribution"),
                refusals=(
                    Refusal(
                        "MISSING_TOKEN",
                        "OPENWATERS_AIS_TOKEN is not set: the vessel-record reads need the token",
                    ),
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal("VESSEL_NOT_FOUND", "the service has never heard the mark"),
                ),
            ),
        ),
        description="One vessel's record and its positions over a window.",
    ),
    ToolUseContract(
        "read-tide-predictions",
        (
            ToolStep(
                "maritime_ais_get_tide_extremes",
                params=("latitude", "longitude", "start", "end", "datum", "units"),
                result=("extremes", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_tide_timeline",
                params=("latitude", "longitude", "start", "end", "datum", "units"),
                result=("timeline", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_tide_station_extremes",
                params=("source_id", "start", "end", "datum", "units"),
                result=("extremes", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_tide_station_timeline",
                params=("source_id", "start", "end", "datum", "units"),
                result=("timeline", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
        ),
        description="The high and low waters and the hourly heights, near a point or at a station.",
    ),
    ToolUseContract(
        "find-tide-stations",
        (
            ToolStep(
                "maritime_ais_find_tide_stations",
                params=(
                    "query",
                    "latitude",
                    "longitude",
                    "max_results",
                    "max_distance",
                    "bbox",
                ),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_tide_station",
                params=("station_id",),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_tide_station_by_source",
                params=("source_id",),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
        ),
        description="The tide stations: a search, and one station by either mark.",
    ),
    ToolUseContract(
        "read-current-predictions",
        (
            ToolStep(
                "maritime_ais_get_current_events",
                params=("latitude", "longitude", "start", "end"),
                result=("events", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_timeline",
                params=("latitude", "longitude", "start", "end"),
                result=("timeline", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station_events",
                params=("station_id", "start", "end"),
                result=("events", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station_events_by_source",
                params=("source_id", "start", "end"),
                result=("events", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station_timeline",
                params=("station_id", "start", "end"),
                result=("timeline", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station_timeline_by_source",
                params=("source_id", "start", "end"),
                result=("timeline", "station"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "NO_PREDICTION_MODEL",
                        "the service holds no prediction model for the station",
                    ),
                    Refusal(
                        "REDISTRIBUTION_REFUSED",
                        "the source terms forbid redistribution; the refusal names the official source",
                    ),
                ),
            ),
        ),
        description="The slack, flood and ebb events and the signed-speed timelines.",
    ),
    ToolUseContract(
        "find-current-stations",
        (
            ToolStep(
                "maritime_ais_find_current_stations",
                params=(
                    "query",
                    "latitude",
                    "longitude",
                    "max_results",
                    "max_distance",
                    "bbox",
                ),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station",
                params=("station_id",),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
            ToolStep(
                "maritime_ais_get_current_station_by_source",
                params=("source_id",),
                result=("id", "name", "license", "attribution"),
                refusals=(
                    Refusal(
                        "REQUEST_REFUSED",
                        "the provider answered a failing status with its message",
                    ),
                    Refusal(
                        "RATE_LIMITED",
                        "the provider rate limit answered 429 after the retry backoff",
                    ),
                    Refusal(
                        "STATION_NOT_FOUND", "the service does not carry the station"
                    ),
                ),
            ),
        ),
        description="The current stations: a search, and one station by either mark.",
    ),
)
LINKS = (
    SurfaceLink(
        "read-vessel-positions",
        tools=("maritime_ais_get_position_reports",),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "read-vessel-reports",
        tools=("maritime_ais_get_vessel_reports",),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "find-vessels",
        tools=("maritime_ais_find_vessels",),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "read-vessel-record",
        tools=("maritime_ais_get_vessel", "maritime_ais_get_vessel_track"),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "read-tide-predictions",
        tools=(
            "maritime_ais_get_tide_extremes",
            "maritime_ais_get_tide_timeline",
            "maritime_ais_get_tide_station_extremes",
            "maritime_ais_get_tide_station_timeline",
        ),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "find-tide-stations",
        tools=(
            "maritime_ais_find_tide_stations",
            "maritime_ais_get_tide_station",
            "maritime_ais_get_tide_station_by_source",
        ),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "read-current-predictions",
        tools=(
            "maritime_ais_get_current_events",
            "maritime_ais_get_current_timeline",
            "maritime_ais_get_current_station_events",
            "maritime_ais_get_current_station_events_by_source",
            "maritime_ais_get_current_station_timeline",
            "maritime_ais_get_current_station_timeline_by_source",
        ),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
    SurfaceLink(
        "find-current-stations",
        tools=(
            "maritime_ais_find_current_stations",
            "maritime_ais_get_current_station",
            "maritime_ais_get_current_station_by_source",
        ),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
)
LOCATIONS = (
    DataLocation(
        "maritime_ais_positions",
        ("Fix",),
        "openwaters-ais",
        "maritime_ais_get_position_reports",
        federation_key="fix_id",
    ),
    DataLocation(
        "maritime_ais_vessels",
        ("Vessel",),
        "openwaters-ais",
        "maritime_ais_get_vessel_reports",
        federation_key="mmsi",
    ),
)
ROLES = (
    BusinessRole(
        "steward",
        tasks=(
            "read-vessel-positions",
            "read-vessel-reports",
            "find-vessels",
            "read-vessel-record",
            "read-tide-predictions",
            "find-tide-stations",
            "read-current-predictions",
            "find-current-stations",
        ),
        description="Keeps every read faithful to the provider: the document as recorded, the license and attribution unchanged, the refusal typed.",
    ),
)
