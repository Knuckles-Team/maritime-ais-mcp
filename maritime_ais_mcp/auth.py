"""The one place the maritime client is declared.

The AISStream feed is a WebSocket subscription service, not an HTTP API:
there is no outbound HTTP for the SDK to govern, and the API key travels as
a field of the subscription payload — never in a URL, a header or a log.
The socket factory stays an injected seam: the server runs on
``websockets.connect``, tests inject a fake. The key itself is read from the
environment when the client is built; a sweep without one refuses.
"""

from __future__ import annotations

import os

from .api_client import AISSTREAM_URL, Api


def get_client() -> Api:
    """Return the maritime client for the configured endpoint and key."""
    return Api(
        os.environ.get("MARITIME_AIS_BASE_URL") or AISSTREAM_URL,
        api_key=os.environ.get("AISSTREAM_API_KEY", ""),
    )
