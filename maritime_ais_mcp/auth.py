"""The one place the maritime clients are declared, from SDK components.

The Open Waters surface serves three HTTP clients and one WebSocket stream.
The vessel-record API needs the AIS token: the SDK auth declaration sends it
from env OPENWATERS_AIS_TOKEN as a bearer credential, and a 401 re-reads the
credential so a rotated token recovers without a restart. The tide and
current services are public: no credential. Every request names the connector
with the User-Agent header — the provider answers a missing or
library-default User-Agent with 403 — and the SDK retry policy retries the
provider's transient statuses before the answer surfaces. The stream socket
carries the token in the subscription payload and the same User-Agent on the
handshake; its factory stays an injected seam.

The vessel-record declaration is conditional on provisioning: with
OPENWATERS_AIS_TOKEN set the client is bearer-governed; without one the
client is declared inert and every AIS call refuses MISSING_TOKEN before any
provider call, so the server starts unprovisioned and the call fails closed
at the point of use. Building a client performs no I/O; a broken declaration
fails here at import, never silently.
"""

from __future__ import annotations

import os

from scion_sdk.auth.declare import Bearer, NoAuth, open_client

from .api_client import AIS_API_URL, CURRENTS_URL, TIDES_URL, USER_AGENT, Api

# The three governed clients, built once from one declaration set: bearer for
# the vessel-record client when the token is provisioned, none for the two
# prediction services. Auth scheme, TLS profile, retries and credential
# rotation are SDK components.
_VESSELS = open_client(
    base_url=AIS_API_URL,
    auth=Bearer(env="OPENWATERS_AIS_TOKEN")
    if os.environ.get("OPENWATERS_AIS_TOKEN")
    else NoAuth(),
    tls="maritime-ais",
    headers={"User-Agent": USER_AGENT},
)
_TIDES = open_client(
    base_url=TIDES_URL,
    auth=NoAuth(),
    tls="maritime-ais",
    headers={"User-Agent": USER_AGENT},
)
_CURRENTS = open_client(
    base_url=CURRENTS_URL,
    auth=NoAuth(),
    tls="maritime-ais",
    headers={"User-Agent": USER_AGENT},
)


def get_client() -> Api:
    """Return the maritime client over the SDK-governed HTTP clients.

    The token is read per call: an AIS tool call without it refuses
    MISSING_TOKEN before any provider call, and the server starts either way.
    """
    return Api(
        vessel_client=_VESSELS.client,
        tide_client=_TIDES.client,
        current_client=_CURRENTS.client,
        token=os.environ.get("OPENWATERS_AIS_TOKEN", ""),
    )
