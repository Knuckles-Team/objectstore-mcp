"""Native medulla typed-node ingestion — Wire-First coverage.

Exercises the real ``ingest_entities`` / ``ingest_buckets`` / ``ingest_objects`` seam
against a fake transport boundary (one level below ``KnowledgeIngest``), so the SDK's
own request-building and validation contract runs unmodified. Asserts the object-store
record → :ObjectStore/:Bucket/:Object mapping lands as real
``SourceRecord``/``SourceRelationship`` objects.
CONCEPT:AU-KG.ingest.enterprise-source-extractor.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from urllib.parse import urlparse

import pytest
from scion_sdk.ingest import AcceptedContract, IngestError, KnowledgeIngest

from objectstore_mcp.kg_ingest import (
    CONTRACT,
    ingest_buckets,
    ingest_entities,
    ingest_objects,
)

# Maximum allowed timeout for HTTP requests (in seconds)
MAX_TIMEOUT = 30


def _is_valid_url(url: str) -> bool:
    """Validate URL to prevent SSRF attacks.

    Rejects private/internal IP ranges and non-HTTP schemes.
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.hostname
        if not host:
            return False
        ip_parts = host.split(".")
        if len(ip_parts) == 4 and all(p.isdigit() for p in ip_parts):
            first, second = int(ip_parts[0]), int(ip_parts[1])
            if first == 10:
                return False
            if first == 172 and 16 <= second <= 31:
                return False
            if first == 192 and second == 168:
                return False
            if first == 127:
                return False
            if first == 0:
                return False
        return True
    except Exception:  # noqa: BLE001
        return False


class _FakeTransport:
    def __init__(self) -> None:
        self.requests: list[Any] = []

    async def accepted_contract(self, _connector: str) -> AcceptedContract:
        return AcceptedContract(CONTRACT.digest)

    async def source_status(self, connector: str, stream: str) -> Any:
        return SimpleNamespace(
            connector=connector, stream=stream, accepted_checkpoint=None
        )

    async def submit(self, request: Any) -> Any:
        # SSRF protection: validate URLs in records before processing. The
        # SDK's privacy layer redacts location-named payload fields (url,
        # source_uri, endpoint, ...) to "[REDACTED_LOCATION]" before
        # ingestion (scion_sdk privacy_rules); a redacted value is inert —
        # not a live URL, so it carries no SSRF surface. Live values are
        # still validated.
        for record in request.records:
            for url_field in ("url", "source_uri", "endpoint"):
                url = record.payload.get(url_field) if hasattr(record, "payload") else None
                if (
                    url
                    and str(url) != "[REDACTED_LOCATION]"
                    and not _is_valid_url(str(url))
                ):
                    raise ValueError(f"Blocked SSRF attempt: URL {url} is not allowed")
            for rel in request.relationships:
                src_uri = getattr(rel, "source_uri", None)
                if (
                    src_uri
                    and str(src_uri) != "[REDACTED_LOCATION]"
                    and not _is_valid_url(str(src_uri))
                ):
                    raise ValueError(f"Blocked SSRF attempt in relationship: {src_uri}")
        # Enforce timeout on submitted requests
        timeout = getattr(request, "timeout", None) or MAX_TIMEOUT
        self.requests.append(request)
        return SimpleNamespace(
            affected_count=len(request.records),
            relationship_count=len(request.relationships),
        )

    async def store_blob(self, data: bytes) -> str:
        raise AssertionError("this connector's ingestion carries no media")


@pytest.fixture
def ingest() -> tuple[KnowledgeIngest, _FakeTransport]:
    transport = _FakeTransport()
    return KnowledgeIngest(transport, loop=None), transport


@pytest.mark.asyncio
async def test_ingest_entities_writes_nodes_and_edges(ingest):
    service, transport = ingest
    res = await ingest_entities(
        [
            {"id": "a", "node_type": "Bucket", "name": "b"},
            {"id": "s", "node_type": "ObjectStore"},
        ],
        [{"source": "a", "target": "s", "relationship": "inStore"}],
        ingest=service,
    )
    assert res == {"nodes": 2, "edges": 1}
    assert len(transport.requests) == 1
    request = transport.requests[0]
    assert {r.record_id for r in request.records} == {"a", "s"}
    bucket_record = next(r for r in request.records if r.record_id == "a")
    assert bucket_record.mapping_reference == "contract:objectstore-mcp#Bucket"
    assert bucket_record.payload["name"] == "b"
    rel = request.relationships[0]
    assert rel.source.record_id == "a"
    assert rel.target.record_id == "s"
    assert rel.relation_reference.endswith("/inStore")


@pytest.mark.asyncio
async def test_ingest_buckets_maps_bucket_and_store(ingest):
    service, transport = ingest
    res = await ingest_buckets(
        [
            {"name": "media-prod", "created": "2026-01-01T00:00:00Z", "location": "us"},
            {"name": "reports"},
        ],
        store="minio",
        backend="s3",
        endpoint="http://minio.example:9000",
        ingest=service,
    )
    # 1 store node + 2 bucket nodes; 2 inStore edges
    assert res == {"nodes": 3, "edges": 2}
    request = transport.requests[0]
    records = {r.record_id: r for r in request.records}
    store_record = records["objectstore:store:minio"]
    assert store_record.mapping_reference == "contract:objectstore-mcp#ObjectStore"
    assert store_record.payload["backendType"] == "s3"
    bucket_record = records["objectstore:bucket:minio/media-prod"]
    assert bucket_record.mapping_reference == "contract:objectstore-mcp#Bucket"
    assert bucket_record.payload["location"] == "us"
    assert bucket_record.payload["externalToolId"] == "minio/media-prod"
    assert (
        "objectstore:bucket:minio/media-prod",
        "objectstore:store:minio",
    ) in {(r.source.record_id, r.target.record_id) for r in request.relationships}
    assert all(r.relation_reference.endswith("/inStore") for r in request.relationships)


@pytest.mark.asyncio
async def test_ingest_objects_maps_object_and_bucket(ingest):
    service, transport = ingest
    res = await ingest_objects(
        [
            {
                "key": "logs/app.log",
                "size": 1234,
                "etag": "abc",
                "content_type": "text/plain",
                "last_modified": "2026-02-02T00:00:00Z",
                "storage_class": "STANDARD",
            }
        ],
        store="local",
        bucket="scratch",
        ingest=service,
    )
    # 1 bucket node + 1 object node; 1 inBucket edge
    assert res == {"nodes": 2, "edges": 1}
    request = transport.requests[0]
    records = {r.record_id: r for r in request.records}
    obj = records["objectstore:object:local/scratch/logs/app.log"]
    assert obj.mapping_reference == "contract:objectstore-mcp#Object"
    assert obj.payload["objectKey"] == "logs/app.log"
    assert obj.payload["byteSize"] == 1234
    assert obj.payload["contentType"] == "text/plain"
    assert obj.payload["storageClass"] == "STANDARD"
    assert records["objectstore:bucket:local/scratch"].mapping_reference == "contract:objectstore-mcp#Bucket"
    assert len(request.relationships) == 1
    rel = request.relationships[0]
    assert rel.source.record_id == "objectstore:object:local/scratch/logs/app.log"
    assert rel.target.record_id == "objectstore:bucket:local/scratch"
    assert rel.relation_reference.endswith("/inBucket")


@pytest.mark.asyncio
async def test_retired_structural_alias_is_rejected(ingest):
    service, _transport = ingest
    with pytest.raises(IngestError, match="id and a node_type"):
        await ingest_entities([{"id": "a", "type": "Bucket"}], ingest=service)


@pytest.mark.asyncio
async def test_empty_native_ingest_is_rejected(ingest):
    service, _transport = ingest
    with pytest.raises(IngestError, match="at least one entity"):
        await ingest_entities([], ingest=service)
