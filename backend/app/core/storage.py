from __future__ import annotations

import os
from pathlib import Path
from app.core.config import get_settings


class StorageService:
    """Configurable object storage abstraction with local filesystem implementation."""

    def __init__(self, base_path: str | None = None):
        settings = get_settings()
        self.base_path = Path(base_path or settings.STORAGE_LOCAL_PATH).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        clean = key.lstrip("/").replace("..", "")
        target = (self.base_path / clean).resolve()
        if not str(target).startswith(str(self.base_path)):
            raise ValueError("Invalid storage key path traversal attempt")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def put_bytes(self, key: str, data: bytes) -> str:
        path = self._safe_path(key)
        path.write_bytes(data)
        return key

    def get_bytes(self, key: str) -> bytes | None:
        path = self._safe_path(key)
        if not path.exists():
            return None
        return path.read_bytes()

    def exists(self, key: str) -> bool:
        return self._safe_path(key).exists()

    def total_usage_bytes(self) -> int:
        total = 0
        for root, _, files in os.walk(self.base_path):
            for fname in files:
                try:
                    total += os.path.getsize(os.path.join(root, fname))
                except OSError:
                    pass
        return total
