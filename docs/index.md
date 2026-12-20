# Amazon S3

Connects to S3-compatible object storage so you can list buckets, upload and download files, copy objects, and set lifecycle rules.

**Ask your agent**

- Which buckets exist and how many objects are in each?
- Can you give me a download link for this file?
- Which objects were uploaded in the last week?

**Use it through Arbora.** Connect your assistant once with `arbora plugin install --harness <your harness>`,
then ask in plain words, or look for its tools with `find(intent="Amazon S3 tools")`. [How to use Arbora](/use/).

**Install it on its own**

```
pip install objectstore-mcp
```

**What needs your approval.** Anything that changes data asks first, for example `objectstore_copy_object`, `objectstore_create_bucket`, `objectstore_delete_bucket`, `objectstore_delete_bucket_lifecycle`.

## Why one connector

Agents need durable blob storage for artifacts, datasets, backups, and
hand-offs between tools. Instead of one MCP server per provider, this
connector multiplexes named stores (`OBJECTSTORE_STORES`) across providers
behind a single, safety-governed tool surface — and because the filesystem
backend implements the same protocol, everything works on a laptop with no
cloud credentials.

The generated [spec-delivery dashboard](spec-delivery/) records the connector's
current delivery contracts and source status.
