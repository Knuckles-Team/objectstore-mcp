"""Store records are peers of the workload-inventory link (CONN-OBJECTSTORE-MCP-R011)."""

from __future__ import annotations

import json

import pytest
from scion_sdk.ingest import load_declaration
from scion_sdk.links import get_contract, normalize_key

from tests.link_support import sync_source

PACKAGE = "objectstore_mcp"
SOURCE = "objectstore-stores"
CONTRACT = "workload-inventory-link"

pytestmark = pytest.mark.spec("CONN-OBJECTSTORE-MCP-R011")


def test_the_store_source_declares_a_peer_edge_of_the_contract() -> None:
    spec = load_declaration(PACKAGE).source(SOURCE)
    assert spec is not None and spec.record_type == "ObjectStore"
    (edge,) = spec.edges
    assert (edge.contract, edge.role) == (CONTRACT, "peer")
    assert (edge.relationship, edge.target_field) == ("hasLinkKey", "endpoint")


async def test_a_store_mints_the_shared_host_key_through_the_contract() -> None:
    contract = get_contract(CONTRACT)
    records = [
        {
            "name": "media",
            "backend": "s3",
            "bucket": "m",
            "endpoint": "https://Objects.Example.Invalid:9000/",
        },
        {
            "name": "share",
            "backend": "webdav",
            "bucket": None,
            "endpoint": "https://files.example.invalid./dav",
        },
        {"name": "scratch", "backend": "filesystem", "bucket": None, "endpoint": None},
    ]
    report, batches = await sync_source(PACKAGE, SOURCE, records)
    assert report.state == "completed" and report.link_refusals == 0
    (changes,) = batches
    expected = {
        "media": normalize_key(contract, records[0]["endpoint"]),
        "share": normalize_key(contract, records[1]["endpoint"]),
    }
    assert expected == {
        "media": "host:objects.example.invalid",
        "share": "host:files.example.invalid",
    }
    assert {e.id for e in changes.entities if e.node_type == "LinkKey"} == {
        f"linkkey:{CONTRACT}:{key}" for key in expected.values()
    }
    links = {
        (r.source.id, r.target)
        for r in changes.relationships
        if r.relationship == "hasLinkKey"
    }
    assert links == {(n, f"linkkey:{CONTRACT}:{key}") for n, key in expected.items()}


async def test_an_endpoint_that_is_no_host_name_is_refused_for_that_edge_not_the_run() -> (
    None
):
    records = [
        {
            "name": "bad",
            "backend": "s3",
            "bucket": None,
            "endpoint": "http://localhost:9000",
        },
        {
            "name": "ok",
            "backend": "s3",
            "bucket": None,
            "endpoint": "https://ok.example.invalid",
        },
    ]
    report, batches = await sync_source(PACKAGE, SOURCE, records)
    assert report.state == "completed" and report.submitted == 2
    assert report.link_refusals == 1
    (sample,) = report.link_refusal_samples
    assert (sample.record_id, sample.code, sample.contract) == (
        "bad",
        "LINK_KEY_INVALID",
        CONTRACT,
    )
    (changes,) = batches
    assert {e.id for e in changes.entities if e.node_type == "LinkKey"} == {
        f"linkkey:{CONTRACT}:host:ok.example.invalid"
    }


async def test_the_served_resources_declaration_carries_the_edge_end_to_end() -> None:
    from fastmcp import Client
    from scion_sdk.connector import build_server
    from scion_sdk.manifest.sources import IngestSourceDeclaration

    server = build_server(
        PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
    )[1]
    async with Client(server) as client:
        served = await client.read_resource("connector://resources")
    declaration = IngestSourceDeclaration.model_validate(json.loads(served[0].text))
    spec = next(s for s in declaration.sources if s.source_id == SOURCE)
    (edge,) = spec.edges
    assert (edge.contract, edge.role, edge.target_field) == (
        CONTRACT,
        "peer",
        "endpoint",
    )
