# CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT — The connector serves its packaged content

Owner: objectstore-mcp. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `objectstore-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Delivery mapping

Component: objectstore-mcp connector
Part: conn.data.objectstore-mcp — objectstore-mcp

Code: ../../objectstore_mcp/__init__.py

## Why a new spec

Searched `specs/` of `objectstore-mcp` with `git grep` for the terms of this spec. No other spec of this repository owns the capability, so this spec owns it.

## User Scenarios & Testing

### User Story 1 - Default content (Priority: P1)

The fleet operator and the engine rely on this behaviour of `objectstore-mcp`: `pyproject.toml` declares `objectstore-mcp` as the single `scion_sdk.connector` entry point. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `objectstore-mcp` connector built from the default branch, **When** `tests/test_default_content_surfaces.py::test_default_content_surfaces` runs, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Default content. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: Object store operator agent. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R003`.
- **FR-003**: Storage administrator agent. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R004`.
- **FR-004**: Asset Librarian agent. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R005`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: The prompt `objectstore-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R003`.
- **SC-003**: The prompt `objectstore-storage-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R004`.
- **SC-004**: The prompt `objectstore_asset_librarian` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R005`.

## Assumptions

- The `objectstore-mcp` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-001 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-002 | `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R003` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R004` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-004 | `CONN-OBJECTSTORE-MCP-CONNECTOR-CONTENT-R005` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
