"""Tests of the maritime client logic and its declarations. SDK behavior is tested by the SDK plugin.

Every HTTP tool is proven offline against a recorded provider fixture
(`tests/fixtures/`, scrubbed of credentials) replayed through a mock HTTP
transport; the stream tools run over an injected fake socket. The 429, the
300 candidate document and the server-error answers are constructed locally
(they are shapes the provider's retry and candidate semantics define, and
the recorded fixtures prove the same mappings).
"""

from __future__ import annotations

import asyncio
import json
import os
import tomllib
from pathlib import Path
from typing import Any, Self

import httpx
import pytest
from scion_sdk.auth.declare import Bearer, NoAuth, open_client
from scion_sdk.exceptions import RefusalError
from scion_sdk.http.retry import RetryPolicy

from maritime_ais_mcp import api_client, auth
from maritime_ais_mcp.api_client import (
    AIS_API_URL,
    CURRENTS_URL,
    TIDES_URL,
    USER_AGENT,
    Api,
)
from maritime_ais_mcp.connector_contracts import LOCATIONS
from maritime_ais_mcp.connector_sources import SOURCES

# The subscription value the tests send; it is a fixture, not a credential.
TOKEN = "fixture-token"  # sanitizer:ignore - synthetic fixture token the offline suite sends, not a credential

PKG = Path(__file__).resolve().parents[1] / "maritime_ais_mcp"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
ROOT = Path(__file__).resolve().parents[1]

CONFIRMATION = json.dumps(
    {"Message": {"CompressionEnabled": True}, "MessageType": "SubscriptionConfirmation"}
)

# One documented position envelope: the service files the report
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

_BASES = {"ais": AIS_API_URL, "tides": TIDES_URL, "currents": CURRENTS_URL}


def _record(name: str) -> dict[str, Any]:
    """One recorded provider fixture, scrubbed of credentials."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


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


class _DroppingSocket(_FakeSocket):
    """A socket that delivers its frames, then the provider drops it."""

    def __init__(self, frames: list[Any]) -> None:
        super().__init__(frames)
        self._dropped = False

    async def recv(self) -> str:
        if self._frames:
            return self._frames.pop(0)
        if not self._dropped:
            from websockets.exceptions import ConnectionClosed

            self._dropped = True
            raise ConnectionClosed(None, None)
        await asyncio.sleep(3600)


def _factory(frames: list[Any]) -> tuple[Any, list[_FakeSocket]]:
    sockets: list[_FakeSocket] = []

    def factory(url: str) -> _FakeSocket:
        socket = _FakeSocket(frames)
        sockets.append(socket)
        return socket

    return factory, sockets


def _stream_api(token: str = TOKEN, socket_factory: Any = None) -> Api:
    """An Api for the stream tools: the HTTP clients stay idle and unused."""
    idle = httpx.Client()
    return Api(idle, idle, idle, token=token, socket_factory=socket_factory)


def _http_client(
    service: str,
    fixture: str | None = None,
    *,
    status: int = 200,
    body: Any = None,
    requests: list[httpx.Request] | None = None,
) -> httpx.Client:
    """A mock-transport client replaying a recorded fixture or a constructed answer."""

    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        code, payload, content_type = (
            status,
            {} if body is None else body,
            "application/json",
        )
        if fixture is not None:
            record = _record(fixture)
            code, payload, content_type = (
                record["status"],
                record["body"],
                record["content_type"],
            )
        text = payload if isinstance(payload, str) else json.dumps(payload)
        return httpx.Response(code, text=text, headers={"content-type": content_type})

    return httpx.Client(
        base_url=_BASES[service], transport=httpx.MockTransport(handler)
    )


def _api_for(
    service: str,
    fixture: str | None = None,
    *,
    token: str = TOKEN,
    **kwargs: Any,
) -> tuple[Api, list[httpx.Request]]:
    """An Api whose one service client replays a fixture; the others stay idle."""
    requests: list[httpx.Request] = []
    client = _http_client(service, fixture, requests=requests, **kwargs)
    idle = httpx.Client()
    api = Api(
        vessel_client=client if service == "ais" else idle,
        tide_client=client if service == "tides" else idle,
        current_client=client if service == "currents" else idle,
        token=token,
    )
    return api, requests


def _source_entries(sources: tuple[dict[str, Any], ...]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for declaration in sources:
        for value in declaration.values():
            if isinstance(value, list):
                entries.extend(entry for entry in value if isinstance(entry, dict))
    return entries


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_position_read_subscribes_with_the_token_and_the_box() -> None:
    factory, sockets = _factory([json.dumps(_POSITION_ENVELOPE)])
    api = _stream_api(socket_factory=factory)

    document = asyncio.run(
        api.get_position_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=1)
    )

    (socket,) = sockets
    assert json.loads(socket.sent[0]) == {
        "APIKey": TOKEN,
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
    api = _stream_api(socket_factory=factory)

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
    ("kwargs", "code"),
    [
        (
            {"west": 181.0, "south": 51.5, "east": 182.0, "north": 52.5},
            "OUT_OF_RANGE_CORNER",
        ),
        (
            {"west": 3.0, "south": 51.5, "east": 5.0, "north": 91.0},
            "OUT_OF_RANGE_CORNER",
        ),
        (
            {"west": 3.0, "south": -91.0, "east": 5.0, "north": 52.5},
            "OUT_OF_RANGE_CORNER",
        ),
        ({"west": 5.0, "south": 51.5, "east": 4.0, "north": 52.5}, "INVERTED_BOX"),
        ({"west": 3.0, "south": 53.0, "east": 5.0, "north": 52.5}, "INVERTED_BOX"),
        # A non-numeric edge is an invalid parameter: the SDK serves the
        # TypeError as an invalid-params error without a contract code.
        ({"west": "3.0", "south": 51.5, "east": 5.0, "north": 52.5}, None),
    ],
)
def test_an_invalid_bounding_box_refuses_before_the_socket_opens(
    kwargs: dict[str, Any], code: str | None
) -> None:
    factory, sockets = _factory([])
    api = _stream_api(socket_factory=factory)

    with pytest.raises(RefusalError if code else TypeError) as exc_info:
        asyncio.run(api.get_position_reports(**kwargs, seconds=1))
    if code:
        assert exc_info.value.reason == code
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"seconds": 0}, "BAD_WINDOW"),
        ({"seconds": -1}, "BAD_WINDOW"),
        ({"seconds": 301}, "BAD_WINDOW"),
        # A window that is not a whole number is an invalid parameter.
        ({"seconds": 1.5}, None),
        ({"seconds": "30"}, None),
    ],
)
def test_a_bad_window_refuses(kwargs: dict[str, Any], code: str | None) -> None:
    factory, sockets = _factory([])
    api = _stream_api(socket_factory=factory)

    with pytest.raises(RefusalError if code else TypeError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, **kwargs
            )
        )
    if code:
        assert exc_info.value.reason == code
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_missing_token_refuses_before_the_socket_opens() -> None:
    factory, sockets = _factory([])
    api = _stream_api(token="", socket_factory=factory)

    with pytest.raises(RefusalError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=1
            )
        )
    assert exc_info.value.reason == "MISSING_TOKEN"
    assert "OPENWATERS_AIS_TOKEN" in str(exc_info.value)
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_an_error_frame_refuses_the_session() -> None:
    # The recorded error frame: the provider's own refusal document.
    frame = _record("ws-error-frame.json")["body"]
    factory, _sockets = _factory([json.dumps(frame)])
    api = _stream_api(socket_factory=factory)

    with pytest.raises(RefusalError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=44.0, south=44.0, east=45.0, north=45.0, seconds=1
            )
        )
    assert exc_info.value.reason == "SUBSCRIPTION_REFUSED"
    assert "Api Key Is Not Valid" in str(exc_info.value)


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
    api = _stream_api(socket_factory=factory)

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


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_dropped_socket_reconnects_within_the_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The reconnect never waits faster than the provider's connect limit;
    # the test shrinks the backoff so the suite stays fast.
    monkeypatch.setattr(api_client, "RECONNECT_INITIAL_SECONDS", 0.01)
    monkeypatch.setattr(api_client, "RECONNECT_MAXIMUM_SECONDS", 0.02)
    sockets: list[_FakeSocket] = []
    first = _DroppingSocket([CONFIRMATION, json.dumps(_POSITION_ENVELOPE)])
    second = _FakeSocket([])

    def factory(url: str) -> _FakeSocket:
        socket = first if not sockets else second
        sockets.append(socket)
        return socket

    api = _stream_api(socket_factory=factory)
    document = asyncio.run(
        api.get_position_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=2)
    )

    assert len(sockets) == 2
    # The second connect resubscribes with the same subscription.
    assert json.loads(sockets[1].sent[0])["APIKey"] == TOKEN
    (fix,) = document["messages"]
    assert fix["fix_id"] == "002328478:2024-05-05 12:34:56 +0000 UTC"


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_subscription_confirmation_is_not_a_record() -> None:
    factory, _sockets = _factory([CONFIRMATION, json.dumps(_POSITION_ENVELOPE)])
    api = _stream_api(socket_factory=factory)

    document = asyncio.run(
        api.get_position_reports(west=3.0, south=51.5, east=5.0, north=52.5, seconds=1)
    )
    assert len(document["messages"]) == 1


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_the_area_cap_refuses_a_large_unfiltered_box() -> None:
    factory, sockets = _factory([])
    api = _stream_api(socket_factory=factory)

    with pytest.raises(RefusalError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=0.0, south=0.0, east=30.0, north=20.0, seconds=1
            )
        )
    assert exc_info.value.reason == "AREA_TOO_LARGE"
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_a_vessel_filter_exempts_the_box_from_the_area_cap() -> None:
    factory, sockets = _factory([json.dumps(_POSITION_ENVELOPE)])
    api = _stream_api(socket_factory=factory)

    document = asyncio.run(
        api.get_position_reports(
            west=0.0, south=0.0, east=30.0, north=20.0, seconds=1, mmsi=["002328478"]
        )
    )

    (socket,) = sockets
    subscription = json.loads(socket.sent[0])
    assert subscription["FiltersShipMMSI"] == ["002328478"]
    assert len(document["messages"]) == 1


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
def test_more_than_fifty_vessel_filters_refuse() -> None:
    factory, sockets = _factory([])
    api = _stream_api(socket_factory=factory)
    marks = [str(100000000 + index) for index in range(51)]

    with pytest.raises(RefusalError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=1, mmsi=marks
            )
        )
    assert exc_info.value.reason == "TOO_MANY_VESSELS"
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R001
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R001")
@pytest.mark.parametrize("marks", [["123"], ["0023284780"], [2328478]])
def test_a_malformed_vessel_filter_refuses(marks: list[Any]) -> None:
    factory, sockets = _factory([])
    api = _stream_api(socket_factory=factory)

    with pytest.raises(RefusalError) as exc_info:
        asyncio.run(
            api.get_position_reports(
                west=3.0, south=51.5, east=5.0, north=52.5, seconds=1, mmsi=marks
            )
        )
    assert exc_info.value.reason == "SUBSCRIPTION_REFUSED"
    assert sockets == []


# spec: CONN-MARITIME-AIS-MCP-R002
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R002")
def test_the_declared_position_source_maps_onto_the_geospatial_fix_class() -> None:
    entries = _source_entries(SOURCES)
    (positions,) = [entry for entry in entries if entry["record_type"] == "Fix"]

    assert positions["source_id"] == "maritime_ais_positions"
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

    assert vessels["source_id"] == "maritime_ais_vessels"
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


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_search_returns_the_provider_document() -> None:
    api, requests = _api_for("ais", "ais-vessels-search.json")

    document = api.find_vessels(bbox="49.28,-123.15,49.31,-123.11", max_age="6h")

    assert document == _record("ais-vessels-search.json")["body"]
    (request,) = requests
    assert request.url.path == "/v1/vessels"
    assert request.url.params["bbox"] == "49.28,-123.15,49.31,-123.11"
    assert request.url.params["max_age"] == "6h"

    # A bare search draws the provider's own refusal document.
    api, requests = _api_for("ais", "ais-vessels-400.json")
    with pytest.raises(RefusalError) as exc_info:
        api.find_vessels()
    assert exc_info.value.reason == "REQUEST_REFUSED"
    assert "bbox or mmsi required" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_read_returns_the_provider_document() -> None:
    api, requests = _api_for("ais", "ais-vessel-details.json")

    document = api.get_vessel("316031567")

    assert document == _record("ais-vessel-details.json")["body"]
    assert "attribution" in document
    (request,) = requests
    assert request.url.path == "/v1/vessels/316031567"
    assert list(request.url.params) == []


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_track_read_returns_the_provider_document() -> None:
    api, requests = _api_for("ais", "ais-vessel-track.json")

    document = api.get_vessel_track(
        "316031567",
        start="2026-12-10T00:00:00Z",
        end="2026-12-11T00:00:00Z",
        limit=20,
    )

    assert document == _record("ais-vessel-track.json")["body"]
    (request,) = requests
    assert request.url.path == "/v1/vessels/316031567/track"
    assert request.url.params["from"] == "2026-12-10T00:00:00Z"
    assert request.url.params["to"] == "2026-12-11T00:00:00Z"
    assert request.url.params["limit"] == "20"
    assert "interval" not in request.url.params


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_read_refuses_an_unknown_vessel() -> None:
    api, _requests = _api_for("ais", "ais-vessel-details-404.json")

    with pytest.raises(RefusalError) as exc_info:
        api.get_vessel("123456789")
    assert exc_info.value.reason == "VESSEL_NOT_FOUND"
    assert "unknown vessel" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_read_with_a_rejected_token_refuses() -> None:
    # The recorded refusal document of the provider for a token it rejects.
    api, _requests = _api_for(
        "ais",
        "ais-vessel-details-401.json",
        token="invalid-fixture-token",  # sanitizer:ignore - synthetic fixture token proving the rejection path, not a credential
    )

    with pytest.raises(RefusalError) as exc_info:
        api.get_vessel("316031567")
    assert exc_info.value.reason == "REQUEST_REFUSED"
    assert "invalid token" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_shared_mmsi_candidate_answer_is_data() -> None:
    candidates = {
        "type": "FeatureCollection",
        "features": [
            {"id": 1, "properties": {"mmsi": 2328478}},
            {"id": 2, "properties": {"mmsi": 2328479}},
        ],
    }
    client = _http_client("ais", status=300, body=candidates)
    api = Api(client, client, client, token=TOKEN)

    document = api.get_vessel("2328478")
    assert document == candidates


# spec: CONN-MARITIME-AIS-MCP-R005
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R005")
def test_a_vessel_read_without_a_token_refuses() -> None:
    api, requests = _api_for("ais", "ais-vessel-details.json", token="")

    with pytest.raises(RefusalError) as exc_info:
        api.get_vessel("316031567")
    assert exc_info.value.reason == "MISSING_TOKEN"
    assert requests == []


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_extremes_read_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-extremes.json")

    document = api.get_tide_extremes(
        44.65, -63.57, start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    body = _record("tides-extremes.json")["body"]
    assert document == body
    # The station's license and attribution ride through unchanged.
    assert document["station"]["license"] == body["station"]["license"]
    assert document["station"]["attribution"] == body["station"]["attribution"]
    (request,) = requests
    assert request.url.path == "/tides/extremes"
    assert request.url.params["latitude"] == "44.65"
    assert request.url.params["longitude"] == "-63.57"
    assert request.url.params["start"] == "2026-12-10T00:00:00Z"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_timeline_read_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-timeline.json")

    document = api.get_tide_timeline(
        44.65, -63.57, start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    assert document == _record("tides-timeline.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/timeline"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_search_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-stations.json")

    document = api.find_tide_stations(query="halifax", max_results=5)

    assert document == _record("tides-stations.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/stations"
    assert request.url.params["query"] == "halifax"
    # The wire name is camelCase: the tool's own name is the snake_case one.
    assert request.url.params["maxResults"] == "5"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_read_by_unprefixed_mark_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-station-chs.json")

    document = api.get_tide_station("chs-abbotts-harbour")

    assert document == _record("tides-station-chs.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/stations/chs-abbotts-harbour"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_read_by_source_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-station-by-source.json")

    document = api.get_tide_station_by_source("ticon/halifax-275-can-uhslc_fd")

    assert document == _record("tides-station-by-source.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/stations/ticon/halifax-275-can-uhslc_fd"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_extremes_read_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-station-extremes.json")

    document = api.get_tide_station_extremes(
        "ticon/halifax-275-can-uhslc_fd",
        start="2026-12-10T00:00:00Z",
        end="2026-12-11T00:00:00Z",
    )

    assert document == _record("tides-station-extremes.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/stations/ticon/halifax-275-can-uhslc_fd/extremes"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_timeline_read_returns_the_provider_document() -> None:
    api, requests = _api_for("tides", "tides-station-timeline.json")

    document = api.get_tide_station_timeline(
        "ticon/halifax-275-can-uhslc_fd",
        start="2026-12-10T00:00:00Z",
        end="2026-12-11T00:00:00Z",
    )

    assert document == _record("tides-station-timeline.json")["body"]
    (request,) = requests
    assert request.url.path == "/tides/stations/ticon/halifax-275-can-uhslc_fd/timeline"


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_station_read_refuses_an_unknown_station() -> None:
    api, _requests = _api_for("tides", "tides-station-404.json")

    with pytest.raises(RefusalError) as exc_info:
        api.get_tide_station("no-such-station")
    assert exc_info.value.reason == "STATION_NOT_FOUND"
    assert "Station not found" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R006
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R006")
def test_a_tide_read_refuses_an_invalid_parameter() -> None:
    # The recorded refusal document of the provider for a latitude of 91.
    api, _requests = _api_for("tides", "tides-extremes-400.json")

    with pytest.raises(RefusalError) as exc_info:
        api.get_tide_extremes(91.0, 0.0)
    assert exc_info.value.reason == "REQUEST_REFUSED"
    assert "latitude must be <= 90" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_events_read_returns_the_provider_document() -> None:
    api, requests = _api_for("currents", "currents-events.json")

    document = api.get_current_events(
        44.65, -63.57, start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    body = _record("currents-events.json")["body"]
    assert document == body
    assert document["station"]["license"] == body["station"]["license"]
    assert document["station"]["attribution"] == body["station"]["attribution"]
    (request,) = requests
    assert request.url.path == "/currents/events"
    assert request.url.params["latitude"] == "44.65"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_timeline_read_returns_the_provider_document() -> None:
    api, requests = _api_for("currents", "currents-timeline.json")

    document = api.get_current_timeline(
        44.65, -63.57, start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    assert document == _record("currents-timeline.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/timeline"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_search_returns_the_provider_document() -> None:
    api, requests = _api_for("currents", "currents-stations.json")

    document = api.find_current_stations(
        latitude=44.65, longitude=-63.57, max_results=5
    )

    assert document == _record("currents-stations.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/stations"
    assert request.url.params["maxResults"] == "5"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_read_by_unprefixed_mark_returns_the_provider_document() -> (
    None
):
    api, requests = _api_for("currents", "currents-station-chs.json")

    document = api.get_current_station("chs-tillicum-bridge")

    assert document == _record("currents-station-chs.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/stations/chs-tillicum-bridge"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_read_by_source_returns_the_provider_document() -> None:
    api, requests = _api_for("currents", "currents-station-by-source.json")

    document = api.get_current_station_by_source("noaa/ACT0091")

    assert document == _record("currents-station-by-source.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/stations/noaa/ACT0091"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_events_read_by_source_returns_the_provider_document() -> (
    None
):
    api, requests = _api_for("currents", "currents-station-events-by-source.json")

    document = api.get_current_station_events_by_source(
        "noaa/ACT0091", start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    assert document == _record("currents-station-events-by-source.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/stations/noaa/ACT0091/events"
    assert request.url.params["start"] == "2026-12-10T00:00:00Z"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_timeline_read_by_source_returns_the_provider_document() -> (
    None
):
    api, requests = _api_for("currents", "currents-station-timeline-by-source.json")

    document = api.get_current_station_timeline_by_source(
        "noaa/ACT0091", start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
    )

    assert document == _record("currents-station-timeline-by-source.json")["body"]
    (request,) = requests
    assert request.url.path == "/currents/stations/noaa/ACT0091/timeline"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_prediction_read_refuses_a_non_redistributable_source() -> None:
    # The recorded 451: the source terms forbid redistribution, and the
    # provider's message names the official source.
    api, _requests = _api_for("currents", "currents-events-451.json")

    with pytest.raises(RefusalError) as exc_info:
        api.get_current_events(
            48.42, -123.37, start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
        )
    assert exc_info.value.reason == "REDISTRIBUTION_REFUSED"
    assert "https://tides.gc.ca/en/tides-currents-and-water-levels" in str(
        exc_info.value
    )


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_an_unprefixed_current_prediction_read_refuses_the_curated_source() -> None:
    # The unprefixed station form serves the curated records only; their
    # predictions are never redistributed, so both reads answer 451.
    api, _requests = _api_for("currents", "currents-station-events-451.json")
    with pytest.raises(RefusalError) as exc_info:
        api.get_current_station_events(
            "chs-tillicum-bridge",
            start="2026-12-10T00:00:00Z",
            end="2026-12-11T00:00:00Z",
        )
    assert exc_info.value.reason == "REDISTRIBUTION_REFUSED"

    api, _requests = _api_for("currents", "currents-station-timeline-451.json")
    with pytest.raises(RefusalError) as exc_info:
        api.get_current_station_timeline(
            "chs-tillicum-bridge",
            start="2026-12-10T00:00:00Z",
            end="2026-12-11T00:00:00Z",
        )
    assert exc_info.value.reason == "REDISTRIBUTION_REFUSED"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_prediction_read_refuses_a_missing_model() -> None:
    # The recorded 404s: the service holds no prediction model for the mark.
    api, _requests = _api_for("currents", "currents-station-events-404.json")
    with pytest.raises(RefusalError) as exc_info:
        api.get_current_station_events(
            "ACT0091", start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
        )
    assert exc_info.value.reason == "NO_PREDICTION_MODEL"

    api, _requests = _api_for("currents", "currents-station-timeline-404.json")
    with pytest.raises(RefusalError) as exc_info:
        api.get_current_station_timeline(
            "ACT0091", start="2026-12-10T00:00:00Z", end="2026-12-11T00:00:00Z"
        )
    assert exc_info.value.reason == "NO_PREDICTION_MODEL"


# spec: CONN-MARITIME-AIS-MCP-R007
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R007")
def test_a_current_station_read_refuses_an_unknown_station() -> None:
    api, _requests = _api_for("currents", "currents-station-404.json")

    with pytest.raises(RefusalError) as exc_info:
        api.get_current_station("no-such-station")
    assert exc_info.value.reason == "STATION_NOT_FOUND"
    assert "Current station not found" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R008
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R008")
def test_every_request_carries_the_connector_user_agent() -> None:
    # The three shipped clients carry the connector User-Agent by default.
    for client in (auth._VESSELS, auth._TIDES, auth._CURRENTS):
        assert client.client.headers["user-agent"] == USER_AGENT
    # The socket handshake carries it too.
    factory = api_client._default_socket_factory()
    assert factory.keywords["user_agent_header"] == USER_AGENT
    # And a governed request sends it: one captured request through the
    # SDK-built stack proves the header rides the governed client.
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={})

    with open_client(
        base_url=TIDES_URL,
        auth=NoAuth(),
        tls="maritime-ais",
        headers={"User-Agent": USER_AGENT},
        transport=httpx.MockTransport(handler),
    ) as managed:
        managed.client.get("extremes", params={"latitude": 44.65, "longitude": -63.57})
    (request,) = captured
    assert request.headers["user-agent"] == USER_AGENT


# spec: CONN-MARITIME-AIS-MCP-R008
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R008")
def test_a_rate_limited_answer_refuses() -> None:
    # The provider's 429 shape: the SDK retry policy retries it, then the
    # answer surfaces as the typed refusal.
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429, json={"message": "slow down"})

    with open_client(
        base_url=CURRENTS_URL,
        auth=NoAuth(),
        tls="maritime-ais",
        headers={"User-Agent": USER_AGENT},
        retry=RetryPolicy(max_attempts=2, backoff_base=0.01, jitter=False),
        transport=httpx.MockTransport(handler),
    ) as managed:
        api = Api(managed.client, managed.client, managed.client, token=TOKEN)
        with pytest.raises(RefusalError) as exc_info:
            api.get_current_events(44.65, -63.57)
    assert exc_info.value.reason == "RATE_LIMITED"
    assert "429" in str(exc_info.value)
    assert "slow down" in str(exc_info.value)
    assert attempts == 2


# spec: CONN-MARITIME-AIS-MCP-R008
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R008")
def test_an_unset_parameter_is_omitted() -> None:
    api, requests = _api_for("tides")

    api.get_tide_extremes(44.65, -63.57)

    (request,) = requests
    assert dict(request.url.params) == {"latitude": "44.65", "longitude": "-63.57"}


# spec: CONN-MARITIME-AIS-MCP-R008
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R008")
def test_a_server_error_refuses() -> None:
    api, _requests = _api_for(
        "currents", status=503, body={"message": "upstream unavailable"}
    )

    with pytest.raises(RefusalError) as exc_info:
        api.get_current_timeline(44.65, -63.57)
    assert exc_info.value.reason == "REQUEST_REFUSED"
    assert "503" in str(exc_info.value)
    assert "upstream unavailable" in str(exc_info.value)


# spec: CONN-MARITIME-AIS-MCP-R009
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R009")
def test_the_scion_sdk_0_16_line_is_served() -> None:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        project = tomllib.load(handle)
    assert "scion-sdk[mcp,stream]>=0.16.0,<0.17" in project["project"]["dependencies"]

    with (ROOT / "uv.lock").open("rb") as handle:
        lock = tomllib.load(handle)
    (sdk,) = [package for package in lock["package"] if package["name"] == "scion-sdk"]
    assert sdk["version"].startswith("0.16.")


# spec: CONN-MARITIME-AIS-MCP-R009
@pytest.mark.spec("CONN-MARITIME-AIS-MCP-R009")
def test_get_client_builds_the_governed_clients(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = auth.get_client()

    assert api._vessels is auth._VESSELS.client
    assert api._tides is auth._TIDES.client
    assert api._currents is auth._CURRENTS.client
    assert api._token == os.environ.get("OPENWATERS_AIS_TOKEN", "")
    for client in (api._vessels, api._tides, api._currents):
        assert isinstance(client, httpx.Client)
        assert client.headers["user-agent"] == USER_AGENT

    # The bearer declaration governs the credential when it is provisioned:
    # a governed request carries it, and the token never rides a repr.
    monkeypatch.setenv("OPENWATERS_AIS_TOKEN", "fixture-token")
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={})

    with open_client(
        base_url=AIS_API_URL,
        auth=Bearer(env="OPENWATERS_AIS_TOKEN"),
        tls="maritime-ais",
        headers={"User-Agent": USER_AGENT},
        transport=httpx.MockTransport(handler),
    ) as managed:
        assert "fixture-token" not in repr(managed.client)
        managed.client.get("/v1/vessels/316031567")
    (request,) = captured
    assert request.headers["authorization"] == "Bearer fixture-token"
