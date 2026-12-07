"""The AISStream live-vessel operations. The SDK serves one MCP tool per public method.

The AISStream feed (stream.aisstream.io) is a WebSocket subscription service:
a client connects, sends one subscription — the API key, the bounding boxes
and the message-type filter — and reads the AIS traffic inside those boxes
until the session ends. The connector turns each bounded session into one
tool call: it subscribes, listens for `seconds`, and returns the frames it
heard, normalized. Position reports (AIS messages 1/2/3) become one fix
record each with a deterministic identity (``fix_id`` = MMSI + the report
time the source states), so the declared source maps each row onto the
medulla geospatial-v1 :Fix class through its `ontology_class` hint
(CONN-MARITIME-AIS-MCP-R002); static and voyage reports (messages 5 and 24)
become one vessel record each, mapping onto :Vessel. The connector never
redeclares a domain class.

The feed is a public broadcast: reports may be incomplete, delayed or
spoofed. The connector reports what the stream reports and holds no track,
retention or identity code of its own.
"""

from __future__ import annotations

import asyncio
import json
import math
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

#: The AISStream WebSocket endpoint.
AISSTREAM_URL = "wss://stream.aisstream.io/v0/stream"
#: The message types the position tool subscribes to: AIS messages 1/2/3.
POSITION_MESSAGE_TYPES = ("PositionReport",)
#: The message types the vessel tool subscribes to: messages 5 and 24.
STATIC_MESSAGE_TYPES = ("ShipStaticData", "StaticDataReport")
#: The longest bounded listen window a tool call may ask for, in seconds.
MAX_WINDOW_SECONDS = 300

# ITU-R M.1371 unavailable codes: 1022 means "102.2 knots or higher" and
# 1023 means unavailable, so 102.3 knots is a sentinel, not a reading; a
# course of 3600 in 0.1-degree units (360.0) means "not available".
_SOG_UNAVAILABLE = 102.3
_COG_UNAVAILABLE = 360.0


def _default_socket_factory() -> Callable[[str], Any]:
    """The real transport: ``websockets.connect``, imported lazily.

    Tests inject their own factory; the import stays out of module scope so
    importing the package never needs the ``stream`` extra installed.
    """
    from websockets import connect

    return connect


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

    AISStream sends the MMSI as a number, so a coast station's leading zeros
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
) -> dict[str, Any] | None:
    """One received frame as one record, or None when it carries no report.

    An error envelope is the service refusing the subscription: it refuses
    the whole session rather than passing as silence.
    """
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="replace")
    try:
        envelope = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(envelope, dict):
        return None
    error = envelope.get("error")
    if error:
        raise ValueError(f"AISStream refused the subscription: {error}")
    if envelope.get("MessageType") not in message_types:
        return None
    return normalize(envelope, sweep_start)


def _check_box(west: float, south: float, east: float, north: float) -> None:
    """The bounding-box guard: four real edges, in range, not inverted."""
    edges = {"west": west, "south": south, "east": east, "north": north}
    for name, value in edges.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} must be a number of degrees")
        low, high = (-90.0, 90.0) if name in ("south", "north") else (-180.0, 180.0)
        if not low <= value <= high:
            raise ValueError(f"{name} {value} is outside [{low:g}, {high:g}]")
    if west > east:
        raise ValueError("the bounding box west edge must not exceed its east edge")
    if south > north:
        raise ValueError("the bounding box south edge must not exceed its north edge")


def _check_window(seconds: int) -> None:
    """The listen-window guard: a whole number of seconds in 1..300."""
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be a whole number of seconds")
    if not 1 <= seconds <= MAX_WINDOW_SECONDS:
        raise ValueError(f"seconds {seconds} is outside [1, {MAX_WINDOW_SECONDS}]")


class Api:
    """One method per AISStream feed operation."""

    def __init__(
        self,
        url: str = AISSTREAM_URL,
        api_key: str = "",
        socket_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._url = url
        self._api_key = api_key
        self._socket_factory = socket_factory

    async def get_position_reports(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        seconds: int = 30,
    ) -> dict[str, Any]:
        """Read the AIS position reports inside a bounding box, for a bounded window.

        The box is given by its four edges (west, south, east, north in
        degrees); an edge outside its range or an inverted box refuses.
        `seconds` is the listen window: a whole number in 1..300. Each
        PositionReport heard becomes one fix record. Read-only: the feed is
        a public broadcast, so the surface has no write or delete path.
        """
        return await self._sweep(
            west, south, east, north, seconds, POSITION_MESSAGE_TYPES, _position_record
        )

    async def get_vessel_reports(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        seconds: int = 30,
    ) -> dict[str, Any]:
        """Read the static and voyage reports inside a bounding box, for a bounded window.

        The same box and window guards as the position read. Each
        ShipStaticData or StaticDataReport heard becomes one vessel record:
        the vessel's name, ship type, hull dimensions, destination and call
        sign — the vessel as an asset, never its crew.
        """
        return await self._sweep(
            west, south, east, north, seconds, STATIC_MESSAGE_TYPES, _vessel_record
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
    ) -> dict[str, Any]:
        """One bounded session: subscribe, listen for `seconds`, return what was heard."""
        _check_box(west, south, east, north)
        _check_window(seconds)
        if not self._api_key:
            raise ValueError(
                "AISSTREAM_API_KEY is not set: the AISStream subscription carries "
                "the key and refuses without it"
            )
        subscription = {
            "APIKey": self._api_key,
            "BoundingBoxes": [[[south, west], [north, east]]],
            "FilterMessageTypes": list(message_types),
        }
        factory = self._socket_factory or _default_socket_factory()
        sweep_start = datetime.now(UTC).isoformat()
        records: list[dict[str, Any]] = []
        async with factory(self._url) as socket:
            await socket.send(json.dumps(subscription))
            try:
                async with asyncio.timeout(seconds):
                    while True:
                        record = _decode(
                            await socket.recv(), message_types, normalize, sweep_start
                        )
                        if record is not None:
                            records.append(record)
            except TimeoutError:
                pass  # the bounded window ended: the session is over by design
        return {"time": time.time(), "messages": records}
