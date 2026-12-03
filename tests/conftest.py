"""Shared fixtures: isolated filesystem stores and clean env/caches."""

import pytest
from scion_sdk.storage import FilesystemBackend

from objectstore_mcp.auth import reset_backend_cache

ENV_VARS = [
    "OBJECTSTORE_STORES",
    "OBJECTSTORE_DEFAULT_STORE",
    "OBJECTSTORE_FS_ROOT",
    "OBJECTSTORE_MAX_GET_BYTES",
    "OBJECTSTORE_MAX_PUT_BYTES",
    "OBJECTSTORE_MAX_TRANSFER_BYTES",
    "OBJECTSTORE_MAX_BATCH_KEYS",
    "OBJECTSTORE_MAX_LIST_KEYS",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Each test starts with no objectstore env vars and an empty cache."""
    for var in ENV_VARS:
        monkeypatch.delenv(var, raising=False)
    reset_backend_cache()
    yield
    reset_backend_cache()


@pytest.fixture
def fs_backend(tmp_path):
    """A filesystem backend rooted at a per-test temp directory."""
    return FilesystemBackend(root=str(tmp_path / "store"))


@pytest.fixture
def local_store_env(tmp_path, monkeypatch):
    """Point the implicit 'local' store at a per-test temp root."""
    root = tmp_path / "local-store"
    monkeypatch.setenv("OBJECTSTORE_FS_ROOT", str(root))
    return root


#: One open in-memory session per served surface: the SDK's call ledger keys on
#: the JSON-RPC request id, which restarts at zero in every new session, so a
#: test's calls share one session the way a real caller's do.
_SESSIONS: dict[int, object] = {}


@pytest.fixture
async def mcp(local_store_env):
    """The served tool surface: SDK per-operation tools plus the typed tools."""
    from scion_sdk.connector import build_server

    _args, server = build_server("objectstore_mcp", command_args=[])
    yield server
    session = _SESSIONS.pop(id(server), None)
    if session is not None:
        await session.__aexit__(None, None, None)


def tool_payload(result):
    """A tool result as plain data (structured content or decoded text)."""
    import json

    if getattr(result, "data", None) is not None:
        return result.data
    if getattr(result, "structured_content", None) is not None:
        return result.structured_content
    if not result.content:
        return None
    text = result.content[0].text
    try:
        return json.loads(text)
    except ValueError:
        return text


async def call_tool(server, tool, **arguments):
    """Call one tool over the in-memory client and return its payload."""
    return await _call(server, tool, arguments, None)


async def approved_call(server, tool, **arguments):
    """Call one tool carrying the caller's approval reference.

    The SDK refuses a destructive tool (``approval_required``) unless the
    request carries the approval the caller obtained from the owner.
    """
    from scion_sdk.mcp.call_context import APPROVAL_META_KEY

    return await _call(server, tool, arguments, {APPROVAL_META_KEY: "approval:1"})


async def _call(server, tool, arguments, meta):
    from fastmcp import Client

    client = _SESSIONS.get(id(server))
    if client is None:
        client = await Client(server).__aenter__()
        _SESSIONS[id(server)] = client
    return tool_payload(await client.call_tool(tool, arguments, meta=meta))


def _tool_failures():
    from fastmcp.exceptions import ToolError
    from mcp.shared.exceptions import MCPError

    return (ToolError, MCPError)


#: A refused tool call surfaces as either error type over the in-memory client.
ToolFailure = _tool_failures()
