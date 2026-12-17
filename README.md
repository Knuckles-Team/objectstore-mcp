# Object Store

[Pages](https://knuckles-team.github.io/objectstore-mcp/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=objectstore-mcp) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/objectstore-mcp)](https://pypi.org/project/objectstore-mcp/) [![License](https://img.shields.io/pypi/l/objectstore-mcp)](LICENSE) [![CI](https://github.com/Knuckles-Team/objectstore-mcp/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/objectstore-mcp/actions/workflows/connector.yml)

Browse, copy, upload and download files in S3-compatible, Google Cloud, Azure or local object storage, with deletes limited to what you ask for.

## What you can ask

- List the buckets in my default store and show what is under the reports/ prefix of the backups bucket.
- Upload ./build.zip to the releases bucket and give me a link that works for one hour.
- Turn on versioning for the media bucket and expire objects under tmp/ after 30 days.

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Object Store tools")`. Arbora serves this connector as the fleet server `objectstore-mcp`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `objectstore-mcp`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install objectstore-mcp
objectstore-mcp --transport stdio
```

## Example

Returns the named stores you may use with their backend and endpoint; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "objectstore-mcp",
        "tool": "objectstore_list_stores",
        "arguments": {},
    },
)
```

## Tools by purpose

32 tools; 13 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Stores | List the configured stores and report which optional features each backend supports. | none |
| Buckets | List, inspect, create and delete buckets (deleting needs an empty bucket). | `objectstore_create_bucket`, `objectstore_delete_bucket` |
| Objects | List, read, write, copy, move and delete single objects, delete by prefix (dry run by default) and make presigned links. | `objectstore_copy_object`, `objectstore_delete_object`, `objectstore_delete_objects_by_prefix`, `objectstore_move_object`, `objectstore_put_object` |
| Metadata and tags | Read and replace the user metadata and the tags of an object. | `objectstore_delete_object_tags`, `objectstore_put_object_tags`, `objectstore_set_object_metadata` |
| File transfers | Upload or download whole files and directories between local disk and a bucket, within a size cap. | `objectstore_download_file`, `objectstore_download_prefix`, `objectstore_upload_directory`, `objectstore_upload_file` |
| Lifecycle and versioning | Read and change a bucket's expiry rules and whether it keeps old versions of objects. | `objectstore_delete_bucket_lifecycle`, `objectstore_put_bucket_lifecycle`, `objectstore_put_bucket_versioning` |
| Knowledge graph | Mirror buckets and object metadata into the knowledge graph. | `objectstore_ingest_buckets`, `objectstore_ingest_objects` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `OBJECTSTORE_STORES` | no | JSON map of store names to backend and connection settings; a local filesystem store always exists. |
| `OBJECTSTORE_DEFAULT_STORE` | no | The store used when a call names none. |
| `OBJECTSTORE_FS_ROOT` | no | Folder that holds the local filesystem store. |
| `OBJECTSTORE_MAX_TRANSFER_BYTES` | no | Largest file the transfer tools will move. |
| `OBJECTSTORE_MAX_LIST_KEYS` | no | Most keys one listing returns. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).
