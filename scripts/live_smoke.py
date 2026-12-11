"""One bounded live smoke of the maritime feed. Never part of the default suite.

Run by hand with a provisioned token against the real provider:

    OPENWATERS_AIS_TOKEN=... uv run python scripts/live_smoke.py

The AIS stream read needs the token; the tide and current reads need none.
The script prints counts and refusal reasons only — never a credential,
never a provider document. A typed refusal is an answer and prints its
reason; any other failure surfaces as its own traceback.
"""

from __future__ import annotations

import asyncio
import os
import sys

from scion_sdk.exceptions import RefusalError

from maritime_ais_mcp.auth import get_client

# A small box over the Rotterdam approaches: well inside the free-tier area cap.
_BOX = {"west": 4.0, "south": 51.8, "east": 4.2, "north": 52.0}
_POINT = (44.65, -63.57)


def main() -> int:
    api = get_client()
    failures = 0

    if os.environ.get("OPENWATERS_AIS_TOKEN"):
        try:
            document = asyncio.run(api.get_position_reports(**_BOX, seconds=5))
            print(f"positions: {len(document['messages'])} records")
        except RefusalError as exc:
            failures += 1
            print(f"positions: refused {exc.reason}")
    else:
        print("positions: skipped (no OPENWATERS_AIS_TOKEN)")

    try:
        document = api.get_tide_extremes(*_POINT)
        print(f"tides: {len(document.get('extremes', []))} extremes")
    except RefusalError as exc:
        failures += 1
        print(f"tides: refused {exc.reason}")

    try:
        document = api.get_current_timeline(*_POINT)
        print(f"currents: {len(document.get('timeline', []))} timeline records")
    except RefusalError as exc:
        failures += 1
        print(f"currents: refused {exc.reason}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
