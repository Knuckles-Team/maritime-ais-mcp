"""MCP connector for the AISStream live-vessel feed."""

from scion_sdk.connector import Connector

from .api_client import Api
from .auth import get_client

connector = Connector(
    api=Api,
    get_client=get_client,
    instructions=(
        "Operate the AISStream live-vessel feed. Read position reports and "
        "static voyage reports inside a bounding box and a bounded listen "
        "window; AIS is a public broadcast that may be incomplete, delayed "
        "or spoofed — report vessels as reported, never as navigation truth."
    ),
)
