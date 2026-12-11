"""MCP connector for the Open Waters maritime feed."""

from scion_sdk.connector import Connector

from .api_client import Api
from .auth import get_client

connector = Connector(
    api=Api,
    get_client=get_client,
    instructions=(
        "Operate the Open Waters maritime feed. Read position reports and "
        "static voyage reports inside a bounding box and a bounded listen "
        "window; search the vessel record and read one vessel and its track; "
        "read the tide extremes, timelines and stations and the current "
        "events, timelines and stations. AIS is a public broadcast that may "
        "be incomplete, delayed or spoofed — report vessels as reported, "
        "never as navigation truth — and a tide or current answer is a "
        "prediction model's output, never an observation."
    ),
)
