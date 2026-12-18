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


#: The SDK test verifier of the running test (set by the autouse fixture below).
_VERIFIER: list = []


@pytest.fixture(autouse=True)
def _approval(approval_verifier):
    """Install the SDK test verifier; proofs for approved calls come from it."""
    _VERIFIER[:] = [approval_verifier]
    yield approval_verifier
    _VERIFIER.clear()


def approval_meta(tool, arguments):
    """The request metadata carrying a proof bound to exactly this call.

    The proof binds the tool and the arguments other than the approval
    envelope (``confirm`` and ``dry_run``); the SDK test verifier issues it.
    """
    from scion_sdk.mcp.call_context import APPROVAL_META_KEY

    bound = {k: v for k, v in arguments.items() if k not in ("confirm", "dry_run")}
    return {APPROVAL_META_KEY: _VERIFIER[0].issue(tool, bound)}


async def call_tool(server, tool, **arguments):
    """Call one tool over the in-memory client and return its payload.

    A tool the server holds for approval is called on a proof the SDK test
    verifier issued for exactly this call; the tests of the refusal itself
    call ``_call`` with no proof.
    """
    client = await _session(server)
    gated = {
        t.name
        for t in await client.list_tools()
        if getattr(t.annotations, "destructive_hint", False)
    }
    meta = approval_meta(tool, arguments) if tool in gated else None
    return await _call(server, tool, arguments, meta)


async def approved_call(server, tool, **arguments):
    """Call one tool on a proof the SDK test verifier issued for this call.

    The SDK refuses a destructive tool (``approval_required``) unless the
    request carries a proof bound to the tool and its arguments.
    """
    return await _call(server, tool, arguments, approval_meta(tool, arguments))


async def _session(server):
    from fastmcp import Client

    client = _SESSIONS.get(id(server))
    if client is None:
        client = await Client(server).__aenter__()
        _SESSIONS[id(server)] = client
    return client


async def _call(server, tool, arguments, meta):
    client = await _session(server)
    return tool_payload(await client.call_tool(tool, arguments, meta=meta))


def _tool_failures():
    from fastmcp.exceptions import ToolError
    from mcp.shared.exceptions import MCPError

    return (ToolError, MCPError)


#: A refused tool call surfaces as either error type over the in-memory client.
ToolFailure = _tool_failures()
