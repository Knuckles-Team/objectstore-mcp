"""Run one declared source of this connector through the SDK sync runner over recorded records."""

from __future__ import annotations

from collections.abc import Mapping
from types import SimpleNamespace
from typing import Any

from scion_sdk.ingest import load_declaration
from scion_sdk.ingest.model import ContractSource
from scion_sdk.ingest.source_sync import (
    SourceCheckpointState,
    SourceSyncReport,
    SourceSyncRunner,
)

CONTRACT = ContractSource(digest="a" * 64)


def _wrap(records: list[Mapping[str, Any]], records_path: str) -> Any:
    found: Any = list(records)
    for part in reversed([p for p in records_path.split(".") if p]):
        found = {part: found}
    return found


class _Session:
    """Serves the recorded records of each tool on its first call and nothing after."""

    def __init__(
        self, served: Mapping[str, tuple[list[Mapping[str, Any]], str]]
    ) -> None:
        self._served = served
        self._done: set[tuple[str, str]] = set()

    async def tool_is_read_only(self, name: str) -> bool:
        return True

    async def call_tool(self, name: str, arguments: Mapping[str, Any]) -> Any:
        records, path = self._served[name]
        key = (name, repr(sorted(arguments.items())))
        if key in self._done:
            return _wrap([], path)
        self._done.add(key)
        return _wrap(records, path)


class _Ingest:
    def __init__(self) -> None:
        self.batches: list[Any] = []

    async def submit(self, binding: Any, changes: Any) -> Any:
        self.batches.append(changes)
        return SimpleNamespace(batch_digest=f"digest-{len(self.batches)}")


class _Checkpoints:
    def __init__(self) -> None:
        self._stored: dict[tuple[str, str], tuple[Any, int]] = {}

    async def load(self, connector: str, source_id: str) -> Any:
        return self._stored.get(
            (connector, source_id),
            (SourceCheckpointState(connector=connector, source_id=source_id), 0),
        )

    async def store(self, state: Any, version: int) -> int:
        self._stored[(state.connector, state.source_id)] = (state, version + 1)
        return version + 1


async def sync_source(
    package: str,
    source_id: str,
    records: list[Mapping[str, Any]],
    *,
    parents: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> tuple[SourceSyncReport, list[Any]]:
    """Sync ``source_id`` of ``package``'s declaration over ``records``.

    ``parents`` maps the source ids the source fans out over to their recorded
    records. Returns the run report and the submitted change sets.
    """
    declaration = load_declaration(package)
    sources = {s.source_id: s for s in declaration.sources}
    spec = sources.get(source_id)
    assert spec is not None, f"{package} declares no source {source_id}"
    served = {spec.tools[0]: (records, spec.records_path)}
    for parent_id, parent_records in (parents or {}).items():
        parent = sources[parent_id]
        served[parent.tools[0]] = (parent_records, parent.records_path)

    async def no_sleep(_seconds: float) -> None:
        return None

    ingest = _Ingest()
    runner = SourceSyncRunner(
        connector=declaration.connector,
        server=declaration.connector,
        session=_Session(served),
        ingest=ingest,
        checkpoints=_Checkpoints(),
        contract=CONTRACT,
        sleep=no_sleep,
    )
    report = await runner.sync(spec, mode="full", sources=sources)
    return report, ingest.batches
