"""The safety governor every tool call goes through (CONN-OBJECTSTORE-MCP-R006).

CONCEPT:OB-OS.safety.size-caps-list-batch. The SDK generates one tool per
``ObjectStoreBackend`` method and calls the backend that ``get_client`` returns,
so the caps and key checks are enforced here, on a wrapper
around that backend, instead of in each tool. Backends stay pure storage
adapters; the wrapper changes no result, it only refuses.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from scion_sdk.storage import ObjectInfo, ObjectPage
from scion_sdk.storage.base import STORAGE_UNSUPPORTED

from objectstore_mcp.config import load_limits

_FORBIDDEN_KEY_CHARS = ("*", "?")


UNSUPPORTED_LAST_ACCESS: dict[str, str] = {
    "status": "unsupported",
    "code": STORAGE_UNSUPPORTED,
    "reason": "this backend does not record the last access time of an object",
}


@dataclass
class AccessedObjectInfo(ObjectInfo):
    """An object description that also reports its last access time.

    ``last_accessed`` is an ISO 8601 time when the backend records one, else the
    typed ``unsupported`` result (``UNSUPPORTED_LAST_ACCESS``).
    """

    last_accessed: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "last_accessed": self.last_accessed}


def _last_accessed(backend: Any, bucket: str, key: str) -> Any:
    """The last access time of one object, or the typed ``unsupported`` result.

    Only a backend that exposes the access time of an object reports one: the
    local filesystem store (the file's access time). Object stores that keep no
    access time (S3, GCS, Azure Blob, WebDAV) answer ``unsupported``.
    """
    if getattr(backend, "backend_type", "") != "filesystem":
        return dict(UNSUPPORTED_LAST_ACCESS)
    try:
        target = backend._object_path(bucket, key)
        return datetime.fromtimestamp(target.stat().st_atime, tz=UTC).isoformat()
    except OSError:
        return dict(UNSUPPORTED_LAST_ACCESS)


class GuardedBackend:
    """An ``ObjectStoreBackend`` that applies the environment's ``Limits``."""

    def __init__(self, backend: Any) -> None:
        # A backend that is already guarded is not wrapped twice.
        self._backend = (
            backend.inner if isinstance(backend, GuardedBackend) else backend
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self._backend, name)

    @property
    def inner(self) -> Any:
        """The wrapped SDK backend."""
        return self._backend

    def list_objects(
        self,
        bucket: str,
        prefix: str = "",
        delimiter: str | None = None,
        max_keys: int | None = None,
        continuation_token: str | None = None,
    ) -> ObjectPage:
        cap = load_limits().max_list_keys
        page = self._backend.list_objects(
            bucket,
            prefix=prefix,
            delimiter=delimiter,
            max_keys=min(max_keys or cap, cap),
            continuation_token=continuation_token,
        )
        page.objects = [self._with_access(bucket, info) for info in page.objects]
        return page

    def head_object(self, bucket: str, key: str) -> ObjectInfo:
        return self._with_access(bucket, self._backend.head_object(bucket, key))

    def _with_access(self, bucket: str, info: ObjectInfo) -> AccessedObjectInfo:
        fields = {name: getattr(info, name) for name in info.__dataclass_fields__}
        return AccessedObjectInfo(
            **fields, last_accessed=_last_accessed(self._backend, bucket, info.key)
        )

    def get_object(self, bucket: str, key: str, max_bytes: int | None = None) -> bytes:
        cap = load_limits().max_get_bytes
        return self._backend.get_object(
            bucket, key, max_bytes=min(cap if max_bytes is None else max_bytes, cap)
        )

    def put_object(
        self,
        bucket: str,
        key: str,
        data: bytes | str,
        content_type: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> ObjectInfo:
        payload = data.encode("utf-8") if isinstance(data, str) else data
        cap = load_limits().max_put_bytes
        if len(payload) > cap:
            raise ValueError(
                f"Payload is {len(payload)} bytes, over the {cap}-byte put cap "
                "(OBJECTSTORE_MAX_PUT_BYTES); use objectstore_upload_file."
            )
        return self._backend.put_object(
            bucket, key, payload, content_type=content_type, metadata=metadata
        )

    def delete_object(self, bucket: str, key: str) -> None:
        if not bucket or not key:
            raise ValueError("delete requires an explicit bucket and key.")
        if any(ch in key for ch in _FORBIDDEN_KEY_CHARS):
            raise ValueError(
                f"delete targets exactly one object; wildcard characters are not "
                f"allowed in key {key!r}. Use objectstore_delete_objects_by_prefix."
            )
        self._backend.delete_object(bucket, key)

    def delete_bucket(self, bucket: str) -> None:
        self._backend.delete_bucket(bucket)


__all__ = ["GuardedBackend"]
