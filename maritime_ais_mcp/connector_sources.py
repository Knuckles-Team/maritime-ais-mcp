"""Declared data sources: typed data the SDK reads with `load_declaration`.

The AIS streams map onto the medulla geospatial-v1 vocabulary: each position
report becomes one :Fix and each static or voyage report one :Vessel
(MEDULLA-GEOSPATIAL-R001; the mapping contract's rule 1 "positions are
fixes") through the `ontology_class` hints, never by redeclaring the classes
here. Consecutive fixes of one vessel join its :Track engine-side through
:hasFix/:fixSequence — the connector holds no track code. The deterministic
fix identity (MMSI plus the report time the source states) keeps one identity
per vessel per report, never per arrival. Bounded sessions and durable
receipts are the SDK source lifecycle (SCION-SOURCE-INGEST-R001); the
retention window for this high-cadence feed is a governed engine fact
(MEDULLA-GEOSPATIAL-R005). The provider's terms ride the evidence spine per
the mapping contract's rule 5: AIS is a public broadcast that may be
incomplete, delayed or spoofed. The tide and current predictions carry no
ontology class — no geospatial-v1 class fits a prediction — so they answer
with typed records and declare no ingest source here (research D-6).
See CONN-MARITIME-AIS-MCP-R002 and the binding contracts:
medulla specs/geospatial-world-model/contracts/connector-geospatial-mapping.md
and scion-sdk specs/scion-source-ingest/contracts/geospatial-live-feed.md.
"""

from scion_sdk.ingest.live_declaration import source_meta

SCHEMA_VERSION = 1

SOURCES = (
    source_meta(
        tool="maritime_ais_get_position_reports",
        source_id="maritime_ais_positions",
        record_type="Fix",
        records_path="messages",
        id_field="fix_id",
        title_field="name",
        ontology_class="Fix",
        fields={
            "geoLatitude": "latitude",
            "geoLongitude": "longitude",
            "observedAt": "timestamp",
            "speedOverGround": "sog",
            "courseOverGround": "cog",
            "registeredMark": "mmsi",
        },
    ),
    source_meta(
        tool="maritime_ais_get_vessel_reports",
        source_id="maritime_ais_vessels",
        record_type="Vessel",
        records_path="messages",
        id_field="mmsi",
        title_field="name",
        ontology_class="Vessel",
        fields={"registeredMark": "mmsi"},
    ),
)
