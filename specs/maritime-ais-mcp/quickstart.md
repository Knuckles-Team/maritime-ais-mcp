# CONN-MARITIME-AIS-MCP quickstart

Run the served proof from a fresh checkout after `uv sync --locked --extra test`:

- `uv run pytest tests/test_api_client.py::test_a_position_read_subscribes_with_the_token_and_the_box -q`
- `uv run pytest tests/test_api_client.py::test_a_bad_window_refuses -q`
- `uv run pytest tests/test_api_client.py -q`

The served scenario reads one bounded session through `Api.get_position_reports` over a fake socket. The ingest scenario loads the declared sources and checks their mapping onto `Fix` and `Vessel`.
