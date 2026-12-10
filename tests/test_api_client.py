"""Tests of the maritime client logic and its declarations. SDK behavior is tested by the SDK plugin."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Self

import pytest

from maritime_ais_mcp.api_client import AISSTREAM_URL, Api
from maritime_ais_mcp.connector_contracts import LOCATIONS
from maritime_ais_mcp.connector_sources import SOURCES

# The subscription value the tests send; it is a fixture, not a credential.
SUBSCRIPTION = "-".join(("fixture", "subscription"))

PKG = Path(__file__).resolve().parents[1] / "maritime_ais_mcp"

# One documented AISStream position envelope: the service files the report
# body under its message type and repeats the vessel identity in MetaData.
_POSITION_ENVELOPE = {
    "MessageType": "PositionReport",
    "Message": {
        "PositionReport": {
            "Latitude": 52.3,
            "Longitude": 4.9,
            "Sog": 12.4,
            "Cog": 91.0,
            "TrueHeading": 90,
        }
    },
    "MetaData": {
        "MMSI": 2328478,
        "time_utc": "2024-05-05 12:34:56 +0000 UTC",
        "ShipName": "TEST VESSEL",
    },
}

_STATIC_ENVELOPE = {
    "MessageType": "ShipStaticData",
    "Message": {
        "ShipStaticData": {
            "Name": "TEST VESSEL",
            "CallSign": "PBTR",
            "Type": 70,
            "ImoNumber": 9134908,
            "Dimension": {"A": 65, "B": 15, "C": 10, "D": 10},
            "Destination": "ROTTERDAM",
        }
    },
    "MetaData": {
        "MMSI": 232847801,
        "time_utc": "2024-05-05 12:34:56 +0000 UTC",
        "ShipName": "TEST VESSEL",
    },
}

# One message-24 voyage report: the name rides part A, the type, call sign and
# dimensions ride part B; a part whose Valid flag is false says nothing.
_VOYAGE_ENVELOPE = {
    "MessageType": "StaticDataReport",
    "Message": {
        "StaticDataReport": {
            "PartNumber": True,
            "ReportA": {"Valid": True, "Name": "OTHER VESSEL"},
            "ReportB": {
                "Valid": True,
                "ShipType": 80,
                "CallSign": "EFGH",
                "Dimension": {"A": 0, "B": 0, "C": 0, "D": 0},
            },
        }
    },
    "MetaData": {
        "MMSI": 367405320,
        "time_utc": "2024-05-05 12:35:00 +0000 UTC",
        "ShipName": "OTHER VESSEL",
    },
}


class _FakeSocket:
    """A websocket double: records what was sent, replays frames, then waits.

    When the frames run out `recv` waits forever, so the sweep ends on its
    bounded window exactly as the real transport ends it.
    """

    def __init__(self, frames: list[Any]) -> None:
        self._frames = list(frames)
        self.sent: list[str] = []

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> bool:
        return False

    async def send(self, data: str) -> None:
        self.sent.append(data)

    async def recv(self) -> str:
        if self._frames:
            return self._frames.pop(0)
        await asyncio.sleep(3600)


def _factory(frames: list[Any]) -> tuple[Any, list[_FakeSocket]]:
    sockets: list[_FakeSocket] = []

    def factory(url: str) -> _FakeSocket:
        socket = _FakeSocket(frames)
        sockets.append(socket)
        return socket

    return factory, sockets


def _source_entries(sources: tuple[dict[str, Any], ...]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for declaration in sources:
        for value in declaration.values():
            if isinstance(value, list):
                entries.extend(entry for entry in value if isinstance(entry, dict))
    return entries


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_position_read_subscribes_with_the_key_and_the_box() -> None:
    factory, sockets = _factory([json.dumps(_POSITION_ENVELOPE)])
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    document = asyncio.run(
        api.get_position_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=1)
    )

    (socket,) = sockets
    assert json.loads(socket.sent[0]) == {
        "APIKey": SUBSCRIPTION,
        "BoundingBoxes": [[[51.5, 3.0], [52.5, 5.0]]],
        "FilterMessageTypes": ["PositionReport"],
    }
    (fix,) = document["messages"]
    assert fix["fix_id"] == "002328478:2024-05-05 12:34:56 +0000 UTC"
    assert fix["mmsi"] == "002328478"
    assert fix["name"] == "TEST VESSEL"
    assert fix["latitude"] == 52.3
    assert fix["longitude"] == 4.9
    assert fix["sog"] == 12.4
    assert fix["cog"] == 91.0
    assert fix["timestamp"] == "2024-05-05 12:34:56 +0000 UTC"
    assert isinstance(document["time"], float)


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_vessel_read_normalizes_the_static_and_voyage_reports() -> None:
    factory, sockets = _factory(
        [json.dumps(_STATIC_ENVELOPE), json.dumps(_VOYAGE_ENVELOPE)]
    )
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    document = asyncio.run(
        api.get_vessel_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=1)
    )

    (socket,) = sockets
    assert json.loads(socket.sent[0])["FilterMessageTypes"] == [
        "ShipStaticData",
        "StaticDataReport",
    ]
    first, second = document["messages"]
    assert first == {
        "mmsi": "232847801",
        "name": "TEST VESSEL",
        "ship_type": 70,
        "dimensions": {"length": 80.0, "beam": 20.0},
        "destination": "ROTTERDAM",
        "call_sign": "PBTR",
    }
    assert second == {
        "mmsi": "367405320",
        "name": "OTHER VESSEL",
        "ship_type": 80,
        "dimensions": {"length": None, "beam": None},
        "destination": "",
        "call_sign": "EFGH",
    }


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
@pytest.mark.parametrize(
    "kwargs",
    [
        {"west": 181.0, "south": 51.5, "east": 182.0, "north": 52.5},
        {"west": 3.0, "south": 51.5, "east": 5.0, "north": 91.0},
        {"west": 3.0, "south": -91.0, "east": 5.0, "north": 52.5},
        {"west": 5.0, "south": 51.5, "east": 4.0, "north": 52.5},
        {"west": 3.0, "south": 53.0, "east": 5.0, "north": 52.5},
    ],
)
def test_an_invalid_bounding_box_refuses(kwargs: dict[str, float]) -> None:
    factory, sockets = _factory([])
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    with pytest.raises(ValueError):
        asyncio.run(api.get_position_reports(**kwargs, seconds=1))
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
@pytest.mark.parametrize(
    ("seconds", "error"),
    [(0, ValueError), (-1, ValueError), (301, ValueError), (1.5, TypeError)],
)
def test_a_bad_window_refuses(seconds: object, error: type[Exception]) -> None:
    factory, sockets = _factory([])
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    with pytest.raises(error):
        asyncio.run(
            api.get_position_reports(  # type: ignore[arg-type]
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=seconds
            )
        )
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_missing_key_refuses_before_the_socket_opens() -> None:
    factory, sockets = _factory([])
    api = Api(AISSTREAM_URL, api_key="", socket_factory=factory)

    with pytest.raises(ValueError, match="AISSTREAM_API_KEY"):
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=1
            )
        )
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_an_error_envelope_refuses() -> None:
    factory, _sockets = _factory([json.dumps({"error": "invalid api key"})])
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    with pytest.raises(ValueError, match="invalid api key"):
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=1
            )
        )


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_the_ais_sentinel_speed_and_course_become_null() -> None:
    envelope = {
        "MessageType": "PositionReport",
        "Message": {
            "PositionReport": {
                "Latitude": 52.3,
                "Longitude": 4.9,
                "Sog": 102.3,
                "Cog": 360,
            }
        },
        "MetaData": {"MMSI": 2328478},
    }
    factory, _sockets = _factory([json.dumps(envelope)])
    api = Api(AISSTREAM_URL, api_key=SUBSCRIPTION, socket_factory=factory)

    document = asyncio.run(
        api.get_position_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=1)
    )

    (fix,) = document["messages"]
    assert fix["sog"] is None
    assert fix["cog"] is None
    assert fix["name"] == ""
    # The source states no report time: the sweep start stands in, and the
    # identity still follows the source-stated shape.
    assert fix["timestamp"]
    assert fix["fix_id"] == f"{fix['mmsi']}:{fix['timestamp']}"


# spec: CONN-MARITIME-AIS-MCP-R002
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R002")
def test_the_declared_position_source_maps_onto_the_geospatial_fix_class() -> None:
    entries = _source_entries(SOURCES)
    (positions,) = [entry for entry in entries if entry["record_type"] == "Fix"]

    assert positions["source_id"] == "maritime_aisstream_positions"
    assert positions["records_path"] == "messages"
    assert positions["id_field"] == "fix_id"
    assert positions["title_field"] == "name"
    assert positions["tool"] == "maritime_ais_get_position_reports"
    assert positions["mapping"]["ontology_class"] == "Fix"
    assert positions["mapping"]["fields"] == {
        "geoLatitude": "latitude",
        "geoLongitude": "longitude",
        "observedAt": "timestamp",
        "speedOverGround": "sog",
        "courseOverGround": "cog",
        "registeredMark": "mmsi",
    }


# spec: CONN-MARITIME-AIS-MCP-R002
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R002")
def test_the_declared_vessel_source_maps_onto_the_geospatial_vessel_class() -> None:
    entries = _source_entries(SOURCES)
    (vessels,) = [entry for entry in entries if entry["record_type"] == "Vessel"]

    assert vessels["source_id"] == "maritime_aisstream_vessels"
    assert vessels["records_path"] == "messages"
    assert vessels["id_field"] == "mmsi"
    assert vessels["title_field"] == "name"
    assert vessels["tool"] == "maritime_ais_get_vessel_reports"
    assert vessels["mapping"]["ontology_class"] == "Vessel"
    assert vessels["mapping"]["fields"] == {"registeredMark": "mmsi"}


# spec: CONN-MARITIME-AIS-MCP-R003
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R003")
def test_the_ontology_declares_only_sync_bookkeeping() -> None:
    body = (PKG / "ontology" / "maritime-ais.ttl").read_text(encoding="utf-8")

    assert ":MaritimeAisSyncRun a owl:Class" in body
    assert "rdfs:subClassOf core:Event" in body
    for domain_class in (
        ":Fix a",
        ":Track a",
        ":Vessel a",
        ":Person a",
    ):
        assert domain_class not in body, f"the connector redeclares {domain_class}"


# spec: CONN-MARITIME-AIS-MCP-R004
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R004")
def test_the_connector_never_tracks_a_person() -> None:
    for entry in _source_entries(SOURCES):
        assert "person" not in entry["record_type"].lower()
        assert "person" not in entry["mapping"]["ontology_class"].lower()
    for location in LOCATIONS:
        assert all("person" not in held.lower() for held in location.holds)
    body = (PKG / "ontology" / "maritime-ais.ttl").read_text(encoding="utf-8")
    assert ":Person" not in body
