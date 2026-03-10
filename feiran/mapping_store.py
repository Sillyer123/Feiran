from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class MappingEntry:
    placeholder: str
    original: str
    entity_type: str  # "PERSON" | "ORG"


class InMemoryMappingStore:
    def __init__(self, ttl_seconds: int):
        self._ttl = ttl_seconds
        self._data: Dict[str, Tuple[float, List[MappingEntry]]] = {}

    def set(self, request_id: str, entries: List[MappingEntry]) -> None:
        self._data[request_id] = (time.time(), entries)

    def get(self, request_id: str) -> List[MappingEntry] | None:
        item = self._data.get(request_id)
        if not item:
            return None
        created_at, entries = item
        if time.time() - created_at > self._ttl:
            self._data.pop(request_id, None)
            return None
        return entries

    def cleanup(self) -> int:
        now = time.time()
        to_delete = [rid for rid, (ts, _) in self._data.items() if now - ts > self._ttl]
        for rid in to_delete:
            self._data.pop(rid, None)
        return len(to_delete)
