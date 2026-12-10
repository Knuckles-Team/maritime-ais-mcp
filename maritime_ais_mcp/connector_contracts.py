"""What the maritime surface declares: tool use, links, data locations and roles.

The SDK serves these as the `ontology://` contracts resource and answers "how
do I do task X" from them. Every tool is called by a step and named by a link.
The locations hold the medulla geospatial-v1 classes the streams map onto
(:Fix and :Vessel, MEDULLA-GEOSPATIAL-R001; the mapping contract's rule 1
"positions are fixes"); the connector's own ontology declares only its
sync-lifecycle bookkeeping (CONN-MARITIME-AIS-MCP-R003).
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
                params=("west", "south", "east", "north", "seconds"),
                result=("time", "messages"),
                refusals=(
                    Refusal(
                        "MISSING_KEY",
                        "AISSTREAM_API_KEY is not set: the subscription carries the key and refuses without it",
                    ),
                    Refusal(
                        "OUT_OF_RANGE_CORNER",
                        "a box edge is outside its latitude or longitude range",
                    ),
                    Refusal(
                        "INVERTED_BOX",
                        "a box min edge exceeds its max edge",
                    ),
                    Refusal(
                        "BAD_WINDOW",
                        "seconds must be a whole number in 1..300",
                    ),
                    Refusal(
                        "SUBSCRIPTION_REFUSED",
                        "AISStream refused the subscription with an error envelope",
                    ),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "read-vessel-details",
        (
            ToolStep(
                "maritime_ais_get_vessel_reports",
                params=("west", "south", "east", "north", "seconds"),
                result=("time", "messages"),
                refusals=(
                    Refusal(
                        "MISSING_KEY",
                        "AISSTREAM_API_KEY is not set: the subscription carries the key and refuses without it",
                    ),
                    Refusal(
                        "OUT_OF_RANGE_CORNER",
                        "a box edge is outside its latitude or longitude range",
                    ),
                    Refusal(
                        "INVERTED_BOX",
                        "a box min edge exceeds its max edge",
                    ),
                    Refusal(
                        "BAD_WINDOW",
                        "seconds must be a whole number in 1..300",
                    ),
                    Refusal(
                        "SUBSCRIPTION_REFUSED",
                        "AISStream refused the subscription with an error envelope",
                    ),
                ),
            ),
        ),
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
        "read-vessel-details",
        tools=("maritime_ais_get_vessel_reports",),
        prompts=("maritime-ais-operator", "maritime-ais-steward"),
        skills=("maritime-ais-operations",),
    ),
)
LOCATIONS = (
    DataLocation(
        "maritime_aisstream_positions",
        ("Fix",),
        "MARITIME_AIS_BASE_URL",
        "maritime_ais_get_position_reports",
        federation_key="fix_id",
    ),
    DataLocation(
        "maritime_aisstream_vessels",
        ("Vessel",),
        "MARITIME_AIS_BASE_URL",
        "maritime_ais_get_vessel_reports",
        federation_key="mmsi",
    ),
)
ROLES = (
    BusinessRole("steward", tasks=("read-vessel-positions", "read-vessel-details")),
)
