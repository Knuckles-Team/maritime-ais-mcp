"""The Open Waters maritime operations. The SDK serves one MCP tool per public method.

The provider serves one maritime surface over three transports:

- the AIS stream, a WebSocket subscription service (``wss://ais.openwaters.io/v0/stream``):
  a client connects, sends one subscription — the token, the bounding boxes, the
  optional vessel filter and the message-type filter — and reads the AIS traffic
  inside those boxes until the session ends. The connector turns each bounded
  session into one tool call: it subscribes right after each connect, inside the
  provider's 3-second subscribe window, listens for `seconds`, and returns the
  frames it heard, normalized. A `SubscriptionConfirmation` frame confirms each
  subscription; a socket the provider drops — a client more than 1,024 events
  behind is disconnected — reconnects with the SDK backoff, never faster than the
  provider's connect limit of 20 per minute. Position reports (AIS messages 1/2/3)
  become one fix record each with a deterministic identity (``fix_id`` = MMSI +
  the report time the source states), so the declared source maps each row onto
  the medulla geospatial-v1 :Fix class through its `ontology_class` hint
  (CONN-MARITIME-AIS-MCP-R002); static and voyage reports (messages 5 and 24)
  become one vessel record each, mapping onto :Vessel. The connector never
  redeclares a domain class.
- the AIS vessel record, an HTTP API (``https://ais.openwaters.io``): a search,
  one vessel and one vessel track, each answering with the provider's GeoJSON
  document unchanged, attribution included.
- the tide and current prediction services (``https://api.openwaters.io``): the
  high and low waters, the timelines, the current events and the station reads,
  each answering with the provider's document, the station's `license` and
  `attribution` unchanged.

The free tier's caps are enforced before the socket opens: a box may not exceed
400 square degrees unless a vessel filter narrows the read (the provider exempts
a filtered subscription from the area cap), and a vessel filter holds at most 50
nine-digit marks. The HTTP answers are typed: a 2xx document and the 300
candidate document return as data; 429, 451, 404 and every other failing answer
refuse with the declared code. Every outbound request names the connector — the
provider answers a missing or library-default User-Agent with 403.

The feed is a public broadcast: reports may be incomplete, delayed or spoofed.
A tide or current answer is a prediction model's output, never an observation.
The connector reports what the provider reports and holds no track, retention or
identity code of its own.
"""

from __future__ import annotations

import asyncio
import json
import math
import time
import urllib.parse
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from importlib import metadata as importlib_metadata
from typing import Any

import httpx
from scion_sdk.exceptions import RefusalError
from scion_sdk.ingest.backoff import Backoff

#: The AIS stream WebSocket endpoint.
STREAM_URL = "wss://ais.openwaters.io/v0/stream"
#: The AIS vessel-record API.
AIS_API_URL = "https://ais.openwaters.io"
#: The tide prediction service.
TIDES_URL = "https://api.openwaters.io/tides"
#: The current prediction service.
CURRENTS_URL = "https://api.openwaters.io/currents"
#: The connector identity every outbound request carries; the provider refuses
#: a missing or library-default User-Agent with 403.
USER_AGENT = (
    f"maritime-ais-mcp/{importlib_metadata.version('maritime-ais-mcp')}"
    " (+https://github.com/Knuckles-Team/maritime-ais-mcp)"
)
#: The message types the position tool subscribes to: AIS messages 1/2/3.
POSITION_MESSAGE_TYPES = ("PositionReport",)
#: The message types the vessel tool subscribes to: messages 5 and 24.
STATIC_MESSAGE_TYPES = ("ShipStaticData", "StaticDataReport")
#: The longest bounded listen window a tool call may ask for, in seconds.
MAX_WINDOW_SECONDS = 300
#: The free tier's area cap in square degrees: a box may not exceed it unless a
#: vessel filter narrows the read (the provider exempts filtered subscriptions).
MAX_AREA_SQUARE_DEGREES = 400.0
#: The free tier's vessel-filter cap: at most 50 nine-digit marks per subscription.
MAX_VESSEL_FILTERS = 50
#: The reconnect backoff: the provider allows 20 connects per minute, so a
#: reconnect waits at least 3 seconds; the delay doubles up to 30.
RECONNECT_INITIAL_SECONDS = 3.0
RECONNECT_MAXIMUM_SECONDS = 30.0

#: A provider document: the GeoJSON and prediction answers are objects, the
#: station searches answer with a list of station records.
Document = dict[str, Any] | list[Any]

# ITU-R M.1371 unavailable codes: 1022 means "102.2 knots or higher" and
# 1023 means unavailable, so 102.3 knots is a sentinel, not a reading; a
# course of 3600 in 0.1-degree units (360.0) means "not available".
_SOG_UNAVAILABLE = 102.3
_COG_UNAVAILABLE = 360.0


def _default_socket_factory() -> Callable[[str], Any]:
    """The real transport: ``websockets.connect`` carrying the connector
    User-Agent, imported lazily.

    Tests inject their own factory; the import stays out of module scope so
    importing the package never needs the ``stream`` extra installed.
    """
    from functools import partial

    from websockets import connect

    return partial(connect, user_agent_header=USER_AGENT)


def _first(*values: Any) -> Any:
    """The first value the source actually states (nullish, not falsy)."""
    for value in values:
        if value is not None:
            return value
    return None


def _number(value: Any) -> float | None:
    """A finite number, or None when the frame carries none."""
    if isinstance(value, bool) or value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _text(value: Any) -> str:
    """A trimmed string; the empty string stands for "the source states none"."""
    return "" if value is None else str(value).strip()


def _normalize_mmsi(value: Any) -> str | None:
    """The MMSI as the fleet spells it: a 7- or 8-digit mark zero-padded to 9.

    The stream sends the MMSI as a number, so a coast station's leading zeros
    are put back and its 00 prefix still says what it is.
    """
    text = _text(value)
    if not text:
        return None
    return text.zfill(9) if text.isdigit() and len(text) in (7, 8) else text


def _mmsi_of(meta: dict[str, Any], body: dict[str, Any]) -> str | None:
    """The envelope's MMSI: MetaData first, then the body's own marks."""
    return _normalize_mmsi(
        _first(
            meta.get("MMSI"), body.get("UserID"), body.get("UserId"), body.get("Mmsi")
        )
    )


def _speed(value: Any) -> float | None:
    """Speed over ground in knots, or None for AIS's unavailable code."""
    speed = _number(value)
    return speed if speed is not None and 0.0 <= speed < _SOG_UNAVAILABLE else None


def _course(value: Any) -> float | None:
    """Course over ground in degrees, or None for AIS's unavailable code."""
    course = _number(value)
    return course if course is not None and 0.0 <= course < _COG_UNAVAILABLE else None


def _code(value: Any) -> int | None:
    """An AIS static code (ship type): zero means unavailable, not a value."""
    number = _number(value)
    if number is None or number <= 0 or not number.is_integer():
        return None
    return int(number)


def _dimensions(dimension: Any) -> dict[str, float | None]:
    """The hull size from the AIS dimensions: the antenna's distances to bow
    (A), stern (B), port (C) and starboard (D), in metres. Zero is AIS's "not
    available", so a side missing both of its parts has none.
    """
    parts = dimension if isinstance(dimension, dict) else {}

    def part(key: str) -> float:
        number = _number(parts.get(key))
        return number if number is not None and number > 0 else 0.0

    length = part("A") + part("B")
    beam = part("C") + part("D")
    return {"length": length or None, "beam": beam or None}


def _name(meta: dict[str, Any], body: dict[str, Any]) -> str:
    """The vessel name the source states, metadata first (the fleet's order)."""
    report_a = body.get("ReportA") if isinstance(body.get("ReportA"), dict) else {}
    report_b = body.get("ReportB") if isinstance(body.get("ReportB"), dict) else {}
    for value in (
        meta.get("ShipName"),
        body.get("Name"),
        body.get("ShipName"),
        report_a.get("Name"),
        report_b.get("Name"),
    ):
        text = _text(value)
        if text:
            return text
    return ""


def _position_record(
    envelope: dict[str, Any], sweep_start: str
) -> dict[str, Any] | None:
    """One PositionReport envelope as one fix record of a vessel."""
    body = (envelope.get("Message") or {}).get(envelope.get("MessageType"))
    meta = envelope.get("MetaData") or {}
    if not isinstance(body, dict):
        return None
    mmsi = _mmsi_of(meta, body)
    if not mmsi:
        return None
    timestamp = _text(_first(meta.get("time_utc"), meta.get("TimeUtc"))) or sweep_start
    return {
        "fix_id": f"{mmsi}:{timestamp}",
        "mmsi": mmsi,
        "name": _name(meta, body),
        "latitude": _number(body.get("Latitude")),
        "longitude": _number(body.get("Longitude")),
        "sog": _speed(_first(body.get("Sog"), body.get("SOG"))),
        "cog": _course(_first(body.get("Cog"), body.get("COG"))),
        "timestamp": timestamp,
    }


def _vessel_record(
    envelope: dict[str, Any], _sweep_start: str = ""
) -> dict[str, Any] | None:
    """One static or voyage report envelope (messages 5 and 24) as one vessel
    record. A message 24 part whose Valid flag is false says nothing (the
    fleet reads it as absent); the record names the vessel, not any person.
    """
    message_type = envelope.get("MessageType")
    body = (envelope.get("Message") or {}).get(message_type)
    meta = envelope.get("MetaData") or {}
    if not isinstance(body, dict):
        return None
    mmsi = _mmsi_of(meta, body)
    if not mmsi:
        return None
    report_a = body.get("ReportA") if isinstance(body.get("ReportA"), dict) else {}
    report_b = body.get("ReportB") if isinstance(body.get("ReportB"), dict) else {}
    if message_type == "StaticDataReport":
        name_source = (
            report_a.get("Name") if report_a.get("Valid") is not False else None
        )
        type_source = (
            report_b.get("ShipType") if report_b.get("Valid") is not False else None
        )
        dimension_source = (
            report_b.get("Dimension") if report_b.get("Valid") is not False else None
        )
        call_sign_source = (
            report_b.get("CallSign") if report_b.get("Valid") is not False else None
        )
    else:
        name_source = _first(body.get("Name"), body.get("ShipName"))
        type_source = _first(body.get("Type"), body.get("ShipType"))
        dimension_source = body.get("Dimension")
        call_sign_source = body.get("CallSign")
    return {
        "mmsi": mmsi,
        "name": _text(name_source)
        or _text(body.get("ShipName"))
        or _text(meta.get("ShipName")),
        "ship_type": _code(type_source),
        "dimensions": _dimensions(dimension_source),
        "destination": _text(body.get("Destination")),
        "call_sign": _text(call_sign_source),
    }


def _decode(
    raw: Any,
    message_types: tuple[str, ...],
    normalize: Callable[[dict[str, Any], str], dict[str, Any] | None],
    sweep_start: str,
) -> tuple[bool, dict[str, Any] | None]:
    """One received frame: whether it confirmed the subscription, and the
    record it carries, or None when the frame carries no report.

    The provider confirms each subscription with a `SubscriptionConfirmation`
    frame before any data. An error envelope is the provider refusing the
    subscription: it refuses the whole session rather than passing as silence.
    """
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="replace")
    try:
        envelope = json.loads(raw)
    except (TypeError, ValueError):
        return False, None
    if not isinstance(envelope, dict):
        return False, None
    error = envelope.get("error")
    if error:
        raise RefusalError(
            "SUBSCRIPTION_REFUSED",
            f"the AIS provider refused the subscription: {error}",
        )
    if envelope.get("MessageType") == "SubscriptionConfirmation":
        return True, None
    if envelope.get("MessageType") not in message_types:
        return False, None
    return False, normalize(envelope, sweep_start)


def _check_box(west: float, south: float, east: float, north: float) -> None:
    """The bounding-box guard: four real edges, in range, not inverted."""
    edges = {"west": west, "south": south, "east": east, "north": north}
    for name, value in edges.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} must be a number of degrees")
        low, high = (-90.0, 90.0) if name in ("south", "north") else (-180.0, 180.0)
        if not low <= value <= high:
            raise RefusalError(
                "OUT_OF_RANGE_CORNER", f"{name} {value} is outside [{low:g}, {high:g}]"
            )
    if west > east or south > north:
        raise RefusalError(
            "INVERTED_BOX", "a bounding box min edge must not exceed its max edge"
        )


def _check_window(seconds: int) -> None:
    """The listen-window guard: a whole number of seconds in 1..300."""
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be a whole number of seconds")
    if not 1 <= seconds <= MAX_WINDOW_SECONDS:
        raise RefusalError(
            "BAD_WINDOW", f"seconds {seconds} is outside [1, {MAX_WINDOW_SECONDS}]"
        )


def _check_token(token: str) -> None:
    """The credential guard: an AIS call without the token refuses before the
    provider call. The stream carries the token in the subscription payload;
    the vessel-record reads send it as a bearer credential."""
    if not token:
        raise RefusalError(
            "MISSING_TOKEN",
            "OPENWATERS_AIS_TOKEN is not set: the AIS subscription carries the token "
            "and the vessel-record reads send it as a bearer credential",
        )


def _check_filter(marks: list[str] | None) -> list[str] | None:
    """The vessel-filter guard: at most 50 marks, each a nine-digit string."""
    if not marks:
        return None
    if len(marks) > MAX_VESSEL_FILTERS:
        raise RefusalError(
            "TOO_MANY_VESSELS",
            f"a subscription holds at most {MAX_VESSEL_FILTERS} vessel marks",
        )
    for mark in marks:
        if not isinstance(mark, str) or not mark.isdigit() or len(mark) != 9:
            raise RefusalError(
                "SUBSCRIPTION_REFUSED",
                f"the vessel filter mark {mark!r} is not a nine-digit string",
            )
    return marks


def _check_area(
    west: float, south: float, east: float, north: float, marks: list[str] | None
) -> None:
    """The free-tier area cap: a box may not exceed 400 square degrees unless
    a vessel filter narrows the read — the provider does not count a filtered
    subscription against the cap."""
    if marks:
        return
    area = (east - west) * (north - south)
    if area > MAX_AREA_SQUARE_DEGREES:
        raise RefusalError(
            "AREA_TOO_LARGE",
            f"the box covers {area:g} square degrees; the free tier allows "
            f"{MAX_AREA_SQUARE_DEGREES:g} unless a vessel filter narrows the read",
        )


def _quoted(mark: str) -> str:
    """A path mark quoted so it can never leave its own path segment."""
    return urllib.parse.quote(mark, safe="")


def _quoted_source(source_id: str) -> str:
    """A source-qualified mark as path segments: every segment quoted, the
    slash between the source and the mark kept."""
    return "/".join(_quoted(segment) for segment in source_id.split("/"))


def _provider_message(response: httpx.Response) -> str:
    """The provider's own message from a failing answer: its JSON body's
    message or error field, or the plain-text body."""
    try:
        body = response.json()
    except ValueError:
        return response.text.strip()
    if isinstance(body, dict):
        for key in ("message", "error"):
            value = body.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return response.text.strip()


def _get(
    client: httpx.Client, path: str, params: Mapping[str, Any], *, not_found: str
) -> Document:
    """One GET through the governed client: the document returns as data — the
    300 candidate document included — and every failing answer refuses with
    its typed code. A parameter the caller left unset is omitted, never sent
    empty."""
    query = {key: value for key, value in params.items() if value is not None}
    response = client.get(path, params=query)
    if response.is_success or response.status_code == 300:
        return response.json()
    status = response.status_code
    message = _provider_message(response)
    if status == 429:
        raise RefusalError(
            "RATE_LIMITED",
            f"the provider rate limit answered 429 after the retry backoff: {message}",
        )
    if status == 451:
        raise RefusalError(
            "REDISTRIBUTION_REFUSED",
            f"the source terms forbid redistributing this prediction: {message}",
        )
    if status == 404:
        raise RefusalError(not_found, message)
    raise RefusalError("REQUEST_REFUSED", f"the provider answered {status}: {message}")


class Api:
    """One method per provider operation."""

    def __init__(
        self,
        vessel_client: httpx.Client,
        tide_client: httpx.Client,
        current_client: httpx.Client,
        token: str = "",
        socket_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._vessels = vessel_client
        self._tides = tide_client
        self._currents = current_client
        self._token = token
        self._socket_factory = socket_factory

    # -- the AIS stream ------------------------------------------------------

    async def get_position_reports(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        seconds: int = 30,
        mmsi: list[str] | None = None,
    ) -> dict[str, Any]:
        """Read the AIS position reports inside a bounding box, for a bounded window.

        The box is given by its four edges (west, south, east, north in
        degrees); an edge outside its range or an inverted box refuses.
        `seconds` is the listen window: a whole number in 1..300. `mmsi` is an
        optional vessel filter: at most 50 nine-digit marks, and a filtered
        subscription is exempt from the free tier's area cap. Each
        PositionReport heard becomes one fix record. Read-only: the feed is a
        public broadcast, so the surface has no write or delete path.
        """
        return await self._sweep(
            west,
            south,
            east,
            north,
            seconds,
            POSITION_MESSAGE_TYPES,
            _position_record,
            mmsi,
        )

    async def get_vessel_reports(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        seconds: int = 30,
        mmsi: list[str] | None = None,
    ) -> dict[str, Any]:
        """Read the static and voyage reports inside a bounding box, for a bounded window.

        The same box, window, cap and filter guards as the position read. Each
        ShipStaticData or StaticDataReport heard becomes one vessel record:
        the vessel's name, ship type, hull dimensions, destination and call
        sign — the vessel as an asset, never its crew.
        """
        return await self._sweep(
            west,
            south,
            east,
            north,
            seconds,
            STATIC_MESSAGE_TYPES,
            _vessel_record,
            mmsi,
        )

    async def _sweep(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        seconds: int,
        message_types: tuple[str, ...],
        normalize: Callable[[dict[str, Any], str], dict[str, Any] | None],
        mmsi: list[str] | None = None,
    ) -> dict[str, Any]:
        """One bounded session: subscribe, listen for `seconds`, return what
        was heard. A dropped socket reconnects with backoff, never faster than
        the provider's connect limit, and resubscribes."""
        from websockets.exceptions import ConnectionClosed

        _check_box(west, south, east, north)
        _check_window(seconds)
        _check_token(self._token)
        marks = _check_filter(mmsi)
        _check_area(west, south, east, north, marks)
        subscription: dict[str, Any] = {
            "APIKey": self._token,
            "BoundingBoxes": [[[south, west], [north, east]]],
            "FilterMessageTypes": list(message_types),
        }
        if marks:
            subscription["FiltersShipMMSI"] = marks
        factory = self._socket_factory or _default_socket_factory()
        sweep_start = datetime.now(UTC).isoformat()
        records: list[dict[str, Any]] = []
        backoff = Backoff(RECONNECT_INITIAL_SECONDS, RECONNECT_MAXIMUM_SECONDS)
        try:
            async with asyncio.timeout(seconds):
                while True:
                    async with factory(STREAM_URL) as socket:
                        await socket.send(json.dumps(subscription))
                        try:
                            while True:
                                confirmed, record = _decode(
                                    await socket.recv(),
                                    message_types,
                                    normalize,
                                    sweep_start,
                                )
                                if confirmed:
                                    backoff.reset()
                                if record is not None:
                                    records.append(record)
                        except ConnectionClosed:
                            pass  # the provider dropped the socket: reconnect with backoff
                    await asyncio.sleep(backoff.next_delay())
        except TimeoutError:
            pass  # the bounded window ended: the session is over by design
        return {"time": time.time(), "messages": records}

    # -- the AIS vessel record ----------------------------------------------

    def find_vessels(
        self,
        bbox: str | None = None,
        mmsi: str | None = None,
        imo: str | None = None,
        q: str | None = None,
        around: str | None = None,
        kind: str | None = None,
        vessel_class: str | None = None,
        ship_type: str | None = None,
        min_sog: float | None = None,
        max_age: str | None = None,
        max_age_moving: str | None = None,
    ) -> Document:
        """Search the vessel record by area, mark, name or report age.

        The bounding box is ``minLat,minLon,maxLat,maxLon``; `around` orders
        the answer by distance from ``lat,lon``. `vessel_class` and
        `ship_type` are served under the tool's own names and sent as the
        provider's wire fields ``class`` and ``type``. A bare call answers the
        provider's 400, which refuses as REQUEST_REFUSED. Read-only.
        """
        _check_token(self._token)
        return _get(
            self._vessels,
            "/v1/vessels",
            {
                "bbox": bbox,
                "mmsi": mmsi,
                "imo": imo,
                "q": q,
                "around": around,
                "kind": kind,
                "class": vessel_class,
                "type": ship_type,
                "min_sog": min_sog,
                "max_age": max_age,
                "max_age_moving": max_age_moving,
            },
            not_found="VESSEL_NOT_FOUND",
        )

    def get_vessel(self, mmsi: str) -> Document:
        """Read one vessel's record by its MMSI or IMO mark.

        The answer is the provider's GeoJSON document unchanged, attribution
        included. An MMSI the service has never heard refuses with
        VESSEL_NOT_FOUND; an MMSI many transmitters share answers the 300
        candidate document, which returns as data.
        """
        _check_token(self._token)
        return _get(
            self._vessels,
            f"/v1/vessels/{_quoted(mmsi)}",
            {},
            not_found="VESSEL_NOT_FOUND",
        )

    def get_vessel_track(
        self,
        mmsi: str,
        start: str | None = None,
        end: str | None = None,
        interval: str | None = None,
        limit: int | None = None,
    ) -> Document:
        """Read one vessel's positions over a window.

        `start` and `end` are ISO 8601 instants (the provider's wire fields
        ``from`` and ``to``); `interval` thins the answer and `limit` caps it.
        The answer is the provider's GeoJSON document unchanged.
        """
        _check_token(self._token)
        return _get(
            self._vessels,
            f"/v1/vessels/{_quoted(mmsi)}/track",
            {"from": start, "to": end, "interval": interval, "limit": limit},
            not_found="VESSEL_NOT_FOUND",
        )

    # -- the tide prediction service ----------------------------------------

    def get_tide_extremes(
        self,
        latitude: float,
        longitude: float,
        start: str | None = None,
        end: str | None = None,
        datum: str | None = None,
        units: str | None = None,
    ) -> Document:
        """Read the high and low waters nearest a point, for a window.

        The answer is the provider's document, the station's `license` and
        `attribution` unchanged. A tide answer is a prediction model's output,
        never an observation. Read-only.
        """
        return _get(
            self._tides,
            "extremes",
            {
                "latitude": latitude,
                "longitude": longitude,
                "start": start,
                "end": end,
                "datum": datum,
                "units": units,
            },
            not_found="STATION_NOT_FOUND",
        )

    def get_tide_timeline(
        self,
        latitude: float,
        longitude: float,
        start: str | None = None,
        end: str | None = None,
        datum: str | None = None,
        units: str | None = None,
    ) -> Document:
        """Read the hourly tide heights nearest a point, for a window.

        The same document shape as the extremes read, license and attribution
        unchanged.
        """
        return _get(
            self._tides,
            "timeline",
            {
                "latitude": latitude,
                "longitude": longitude,
                "start": start,
                "end": end,
                "datum": datum,
                "units": units,
            },
            not_found="STATION_NOT_FOUND",
        )

    def find_tide_stations(
        self,
        query: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        max_results: int | None = None,
        max_distance: float | None = None,
        bbox: str | None = None,
    ) -> Document:
        """Search the tide stations by query, point, radius or bounding box.

        The answer is the provider's list of station records, each carrying
        its `license` and `attribution` unchanged. The station bounding box is
        ``minLon,minLat,maxLon,maxLat``.
        """
        return _get(
            self._tides,
            "stations",
            {
                "query": query,
                "latitude": latitude,
                "longitude": longitude,
                "maxResults": max_results,
                "maxDistance": max_distance,
                "bbox": bbox,
            },
            not_found="STATION_NOT_FOUND",
        )

    def get_tide_station(self, station_id: str) -> Document:
        """Read one tide station by its unprefixed mark.

        The answer is the provider's station document, license and attribution
        unchanged. A mark the service does not carry refuses with
        STATION_NOT_FOUND.
        """
        return _get(
            self._tides,
            f"stations/{_quoted(station_id)}",
            {},
            not_found="STATION_NOT_FOUND",
        )

    def get_tide_station_by_source(self, source_id: str) -> Document:
        """Read one tide station by its source-qualified mark.

        The mark is the station's `id` as the provider spells it, source and
        mark joined by a slash (``ticon/halifax-275-can-uhslc_fd``); every
        segment is quoted so it can never leave its path segment.
        """
        return _get(
            self._tides,
            f"stations/{_quoted_source(source_id)}",
            {},
            not_found="STATION_NOT_FOUND",
        )

    def get_tide_station_extremes(
        self,
        source_id: str,
        start: str | None = None,
        end: str | None = None,
        datum: str | None = None,
        units: str | None = None,
    ) -> Document:
        """Read the high and low waters at one station, for a window.

        The station is named by its source-qualified mark. A station the
        service holds no prediction model for refuses with STATION_NOT_FOUND.
        """
        return _get(
            self._tides,
            f"stations/{_quoted_source(source_id)}/extremes",
            {"start": start, "end": end, "datum": datum, "units": units},
            not_found="STATION_NOT_FOUND",
        )

    def get_tide_station_timeline(
        self,
        source_id: str,
        start: str | None = None,
        end: str | None = None,
        datum: str | None = None,
        units: str | None = None,
    ) -> Document:
        """Read the hourly tide heights at one station, for a window.

        The station is named by its source-qualified mark; the answer carries
        the station's license and attribution unchanged.
        """
        return _get(
            self._tides,
            f"stations/{_quoted_source(source_id)}/timeline",
            {"start": start, "end": end, "datum": datum, "units": units},
            not_found="STATION_NOT_FOUND",
        )

    # -- the current prediction service ------------------------------------

    def get_current_events(
        self,
        latitude: float,
        longitude: float,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the slack, maximum-flood and maximum-ebb events nearest a point.

        The answer is the provider's document, the station's `license` and
        `attribution` unchanged. A prediction whose source terms forbid
        redistribution answers 451: the refusal names the official source the
        provider's message carries. Read-only.
        """
        return _get(
            self._currents,
            "events",
            {"latitude": latitude, "longitude": longitude, "start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )

    def get_current_timeline(
        self,
        latitude: float,
        longitude: float,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the ten-minute signed-speed current timeline nearest a point.

        The same document shape as the events read, license and attribution
        unchanged.
        """
        return _get(
            self._currents,
            "timeline",
            {"latitude": latitude, "longitude": longitude, "start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )

    def find_current_stations(
        self,
        query: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        max_results: int | None = None,
        max_distance: float | None = None,
        bbox: str | None = None,
    ) -> Document:
        """Search the current stations by query, point, radius or bounding box.

        The answer is the provider's list of station records, each carrying
        its `license` and `attribution` unchanged. The station bounding box is
        ``minLon,minLat,maxLon,maxLat``.
        """
        return _get(
            self._currents,
            "stations",
            {
                "query": query,
                "latitude": latitude,
                "longitude": longitude,
                "maxResults": max_results,
                "maxDistance": max_distance,
                "bbox": bbox,
            },
            not_found="STATION_NOT_FOUND",
        )

    def get_current_station(self, station_id: str) -> Document:
        """Read one current station by its unprefixed mark.

        The answer is the provider's station document, license and attribution
        unchanged. A mark the service does not carry refuses with
        STATION_NOT_FOUND.
        """
        return _get(
            self._currents,
            f"stations/{_quoted(station_id)}",
            {},
            not_found="STATION_NOT_FOUND",
        )

    def get_current_station_by_source(self, source_id: str) -> Document:
        """Read one current station by its source-qualified mark.

        The mark is the station's `id` as the provider spells it (``noaa/ACT0091``);
        every segment is quoted so it can never leave its path segment.
        """
        return _get(
            self._currents,
            f"stations/{_quoted_source(source_id)}",
            {},
            not_found="STATION_NOT_FOUND",
        )

    def get_current_station_events(
        self,
        station_id: str,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the current events at one station, named by its unprefixed mark.

        The unprefixed station form serves the curated records only, and their
        predictions are never redistributed, so this read answers 451 for
        every mark the service carries unprefixed: the refusal names the
        official source.
        """
        return _get(
            self._currents,
            f"stations/{_quoted(station_id)}/events",
            {"start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )

    def get_current_station_events_by_source(
        self,
        source_id: str,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the current events at one station, named by its source-qualified mark.

        A station the service holds no prediction model for refuses with
        NO_PREDICTION_MODEL.
        """
        return _get(
            self._currents,
            f"stations/{_quoted_source(source_id)}/events",
            {"start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )

    def get_current_station_timeline(
        self,
        station_id: str,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the current timeline at one station, named by its unprefixed mark.

        As with the events read, the curated records' predictions are never
        redistributed: this read answers 451 for every mark the service carries
        unprefixed, naming the official source.
        """
        return _get(
            self._currents,
            f"stations/{_quoted(station_id)}/timeline",
            {"start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )

    def get_current_station_timeline_by_source(
        self,
        source_id: str,
        start: str | None = None,
        end: str | None = None,
    ) -> Document:
        """Read the current timeline at one station, named by its source-qualified mark.

        The station is named by its source-qualified mark; the answer carries
        the station's license and attribution unchanged. A station the service
        holds no prediction model for refuses with NO_PREDICTION_MODEL.
        """
        return _get(
            self._currents,
            f"stations/{_quoted_source(source_id)}/timeline",
            {"start": start, "end": end},
            not_found="NO_PREDICTION_MODEL",
        )
