"""Head and list report a last-access time or a typed unsupported result."""

import pytest

from objectstore_mcp.guard import GuardedBackend
from tests.conftest import approved_call, call_tool


class _NoAccessTime:
    """A backend whose store keeps no access time (as S3 does)."""

    backend_type = "s3"

    def __init__(self, inner):
        self._inner = inner

    def __getattr__(self, name):
        return getattr(self._inner, name)


@pytest.mark.spec("CONN-OBJECTSTORE-MCP-DATA-PLATFORM-OPERATIONS-R001")
async def test_head_and_list_carry_last_accessed_or_unsupported(mcp):
    await call_tool(mcp, "objectstore_create_bucket", bucket="data")
    await approved_call(
        mcp, "objectstore_put_object", bucket="data", key="a.txt", data="hello"
    )
    head = await call_tool(mcp, "objectstore_head_object", bucket="data", key="a.txt")
    assert isinstance(head["last_accessed"], str)

    listing = await call_tool(mcp, "objectstore_list_objects", bucket="data")
    assert [o["key"] for o in listing["objects"]] == ["a.txt"]
    assert isinstance(listing["objects"][0]["last_accessed"], str)


@pytest.mark.spec("CONN-OBJECTSTORE-MCP-DATA-PLATFORM-OPERATIONS-R001")
def test_a_backend_without_an_access_time_answers_unsupported(local_store_env):
    from objectstore_mcp.auth import get_backend

    guarded, _config = get_backend("local")
    guarded.create_bucket("data")
    guarded.put_object("data", "a.txt", b"hello")
    wrapped = GuardedBackend(_NoAccessTime(guarded.inner))
    expected = {
        "status": "unsupported",
        "code": "STORAGE_UNSUPPORTED",
        "reason": "this backend does not record the last access time of an object",
    }
    assert wrapped.head_object("data", "a.txt").last_accessed == expected
    page = wrapped.list_objects("data")
    assert page.objects[0].to_dict()["last_accessed"] == expected
