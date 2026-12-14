# Contract — the workload-inventory-link link key emitted by objectstore-mcp

Provider: scion-sdk SCION-SOURCE-INGEST-R926.7
Consumer: objectstore-mcp CONN-OBJECTSTORE-MCP-R011

## Wire shape

A `ObjectStore` record carries one `hasLinkKey` relationship to the shared key node `linkkey:workload-inventory-link:<key>` as the `peer` of the `workload-inventory-link` contract. The key is `host:<fqdn lower-case, no trailing dot>`, read from the record field `endpoint` and minted by the contract's own normalizer, so every connector that names the contract reaches the same node. The key node is an entity of type `LinkKey` with the properties `contract` and `key`.

## Refusal codes

`LINK_KEY_INVALID`: the field value is no usable key for the contract. The refusal is per edge: the record keeps its other edges, the batch is submitted and the run completes, with the refusal counted and sampled in the sync report. `LINK_CONTRACT_UNKNOWN` and `LINK_ROLE_CLASS_MISMATCH` are declaration errors of the connector and fail at load, before any sync.

## Authoritative types

The contract entry, its key function and its role and class lists are authoritative in scion-sdk (`scion_sdk.links`, `SCION-SOURCE-INGEST-R926.7`). objectstore-mcp declares the edge and reuses the SDK key function; it defines no normalizer of its own.

## Test vectors

`tests/test_link_emission.py::test_a_store_mints_the_shared_host_key_through_the_contract`, `tests/test_link_emission.py::test_an_endpoint_that_is_no_host_name_is_refused_for_that_edge_not_the_run`.
