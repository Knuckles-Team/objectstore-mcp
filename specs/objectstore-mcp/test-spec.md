# CONN-OBJECTSTORE-MCP — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-OBJECTSTORE-MCP-R001` | `tests/test_sdk_backends.py::test_tools_route_through_sdk_backends_and_no_local_copy` (planned) | A filesystem store call returns the object, and no package class defines `backend_type`. |
| T-002 | `CONN-OBJECTSTORE-MCP-R002` | `tests/test_sdk_backends.py::test_extras_name_the_sdk_storage_extras` (planned) | Each extra names one SDK storage extra and no provider library. |
| T-003 | `CONN-OBJECTSTORE-MCP-R003` | `tests/test_sdk_backends.py::test_webdav_store_routes_through_sdk` (planned) | A `webdav` store builds a `WebDavBackend`, and presign returns `STORAGE_UNSUPPORTED`. |
| T-004 | `CONN-OBJECTSTORE-MCP-R004` | `tests/test_sdk_backends.py::test_no_retired_sdk_name_in_package_or_docs` (planned) | 0 matches for the retired name. |
| T-005 | `CONN-OBJECTSTORE-MCP-R002.1` | `tests/test_sdk_backends.py::test_served_image_installs_every_provider_extra` | The `mcp` image target installs `s3`, `gcs` and `azure`. |
| T-006 | `CONN-OBJECTSTORE-MCP-R005` | `tests/test_objectstore_mcp_validation.py::test_tool_inventory_is_typed_with_no_action_routing`, `tests/test_objectstore_mcp_validation.py::test_refusal_keeps_the_storage_cause` | No `action`/`params_json` parameter and no `split-action` tag; refusal names its storage code. |
| T-007 | `CONN-OBJECTSTORE-MCP-R006` | `tests/test_safety.py` | Caps, delete flags, wildcard refusal and dry-run hold on generated and typed tools. |
| T-008 | `CONN-OBJECTSTORE-MCP-R007` | `tests/test_objectstore_mcp_validation.py::test_s3_lifecycle_versioning_and_tags`, `tests/test_objectstore_mcp_validation.py::test_s3_management_refuses_on_filesystem_store` | Lifecycle, versioning and tags round-trip on an S3 client; a filesystem store refuses `STORAGE_UNSUPPORTED`. |
| T-009 | `CONN-OBJECTSTORE-MCP-R008` | `tests/test_surface_ontology.py` | Ontology tools equal served tools; skills, prompt and contracts name served tools; classes subclass core. |

## Negative and boundary cases

A literal credential refuses with `STORAGE_SECRET_LITERAL`. A missing provider library refuses with `STORAGE_DEPENDENCY_MISSING`.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Adoption of scion-sdk 0.10.0 (`CONN-OBJECTSTORE-MCP-R009`)

| Requirement | Test | Observation |
|---|---|---|
| `CONN-OBJECTSTORE-MCP-R009` | `tests/test_scion_sdk_0_10_imports.py::test_every_scion_sdk_import_resolves_on_the_pinned_release` | Every `scion_sdk` import resolves on the pinned release; a removed path fails the test. |

## Row test entries

- `CONN-OBJECTSTORE-MCP-R010`: `tests/test_scion_sdk_served.py::test_the_installed_scion_sdk_satisfies_every_declared_requirement` — reads every scion-sdk requirement from pyproject.toml, asserts the installed scion-sdk satisfies each, and drives the SDK RefusalError the served refusals ride on.
- `CONN-OBJECTSTORE-MCP-R011`: `tests/test_link_emission.py::test_a_store_mints_the_shared_host_key_through_the_contract` runs the real declaration through the SDK sync runner over recorded records and asserts the relationship, the key node and its contract-normalized key; `test_the_store_source_declares_a_peer_edge_of_the_contract` asserts the declared edges and `test_an_endpoint_that_is_no_host_name_is_refused_for_that_edge_not_the_run` asserts the per-edge refusal with the run completed.
- `CONN-OBJECTSTORE-MCP-R012`: `tests/test_tool_effects.py::test_every_served_tool_states_read_only_destructive_or_an_effect` — builds the real server and asserts every tool states its effect.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-OBJECTSTORE-MCP-R010` | n/a: the row reads a manifest and the installed distribution, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: an unsatisfied requirement fails the bound test whole | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-OBJECTSTORE-MCP-R010` (the bound test fails when the installed scion-sdk leaves a declared range) |
| `CONN-OBJECTSTORE-MCP-R011` | `CONN-OBJECTSTORE-MCP-R011` (a field that is no usable key is refused for that edge, the run completes) | n/a: the key is read from the record already fetched | n/a: the key node id is a pure function of the contract and the key | `CONN-OBJECTSTORE-MCP-R011` (the other records and edges of the batch are kept) | `CONN-OBJECTSTORE-MCP-R011` (a replay mints the same key node id) | n/a: no call beyond the existing source sync | n/a: no credential is added; the edge reads the record the existing tool returns | n/a: the contract ships with the pinned SDK line, a hard cutover |
| `CONN-OBJECTSTORE-MCP-R012` | `CONN-OBJECTSTORE-MCP-R012` (a served tool that states no effect fails the proving test) | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: the declaration and the served tools are read together by the proving test | n/a: reading a declaration is repeatable | n/a: the row sets no limit | `CONN-OBJECTSTORE-MCP-R012` (the effect declaration is what the caller's approval rules read) | n/a: removing the row restores the prior declaration |
