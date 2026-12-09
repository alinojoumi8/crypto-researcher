"""Per-run step/wall-clock caps and 3-repeat call-fingerprint doom-loop breaker (Gate V6.1)."""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any


class DoomLoopExceededError(RuntimeError):
    """Raised when an autonomous loop repeats identical calls or breaches step/time budgets."""


class DoomLoopBreaker:
    """Deterministic circuit breaker preventing runaway agent retries and cost explosions."""

    def __init__(self, *, max_steps: int = 25, max_repeats: int = 3, max_wall_sec: float = 180.0) -> None:
        self.max_steps = max_steps
        self.max_repeats = max_repeats
        self.max_wall_sec = max_wall_sec
        self._started = time.monotonic()
        self._steps = 0
        self._counts: dict[str, int] = {}

    def record_call(self, tool_name: str, args: dict[str, Any]) -> None:
        self._steps += 1
        elapsed = time.monotonic() - self._started
        if elapsed > self.max_wall_sec:
            raise DoomLoopExceededError(f"Wall-clock cap exceeded ({elapsed:.1f}s > {self.max_wall_sec}s)")
        if self._steps > self.max_steps:
            raise DoomLoopExceededError(f"Step budget exceeded ({self._steps} > {self.max_steps})")

        fingerprint = hashlib.sha256(
            json.dumps({"tool": tool_name, "args": args}, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        count = self._counts.get(fingerprint, 0) + 1
        self._counts[fingerprint] = count
        if count >= self.max_repeats:
            raise DoomLoopExceededError(
                f"Doom-loop detected: tool {tool_name!r} repeated {count} times with identical args"
            )
