from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FakeWorker:
    """Phase 0 lifecycle placeholder; no user code or scientific computation."""

    name: str = "fake-worker"

    def health(self) -> str:
        return "available"
