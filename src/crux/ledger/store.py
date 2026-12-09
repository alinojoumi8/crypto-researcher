"""Append-only SHA-256 hash-chained forecast & resolution ledger (Gate V4.3).

Every record chains `prev_hash` -> `entry_hash`. Modifying, deleting, or reordering any committed
prediction breaks `verify_chain()` immediately. In Linux/Docker production, run under dedicated
OS user `crux-ledger`; on Windows local dev, isolate under a dedicated ledger directory + Git mirror.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..schemas.forecast import CruxForecastContract

GENESIS_HASH = "0" * 64


class LedgerTamperError(RuntimeError):
    """Raised when hash-chain verification detects retroactive editing or deletion."""


class HashChainLedger:
    def __init__(self, ledger_path: Path | str) -> None:
        self.path = Path(ledger_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read_entries(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        entries: list[dict[str, Any]] = []
        for idx, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise LedgerTamperError(f"Corrupted JSON at ledger line {idx}: {exc}") from exc
        return entries

    @staticmethod
    def _compute_entry_hash(prev_hash: str, record_type: str, committed_at_utc: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(
            {"prev_hash": prev_hash, "record_type": record_type, "committed_at_utc": committed_at_utc, "payload": payload},
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify_chain(self) -> int:
        """Verify every link from GENESIS_HASH forward; returns verified record count."""
        entries = self._read_entries()
        expected_prev = GENESIS_HASH
        for idx, entry in enumerate(entries, start=1):
            if entry.get("prev_hash") != expected_prev:
                raise LedgerTamperError(f"Chain break at line {idx}: prev_hash mismatch")
            recomputed = self._compute_entry_hash(
                entry["prev_hash"],
                entry["record_type"],
                entry["committed_at_utc"],
                entry["payload"],
            )
            if entry.get("entry_hash") != recomputed:
                raise LedgerTamperError(f"Tamper detected at line {idx}: entry_hash mismatch")
            expected_prev = recomputed
        return len(entries)

    def _append(self, record_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        entries = self._read_entries()
        prev_hash = entries[-1]["entry_hash"] if entries else GENESIS_HASH
        if entries:
            self.verify_chain()
        committed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        entry_hash = self._compute_entry_hash(prev_hash, record_type, committed_at, payload)
        record = {
            "seq": len(entries) + 1,
            "prev_hash": prev_hash,
            "record_type": record_type,
            "committed_at_utc": committed_at,
            "payload": payload,
            "entry_hash": entry_hash,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
        return record

    def commit_contract(self, contract: CruxForecastContract) -> dict[str, Any]:
        payload = json.loads(contract.model_dump_json())
        payload["contract_commit_sha256"] = contract.compute_commit_sha256()
        return self._append("FORECAST_COMMIT", payload)

    def commit_resolution(
        self,
        *,
        contract_id: str,
        pred_id: str,
        outcome: int,
        evidence_receipt_id: str,
    ) -> dict[str, Any]:
        if outcome not in (0, 1):
            raise ValueError(f"Unconditional Brier resolution requires outcome in {{0, 1}}, got {outcome}")
        return self._append(
            "PREDICTION_RESOLUTION",
            {
                "contract_id": contract_id,
                "pred_id": pred_id,
                "outcome": outcome,
                "evidence_receipt_id": evidence_receipt_id,
            },
        )

    def list_commits_and_resolutions(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        self.verify_chain()
        entries = self._read_entries()
        commits = [e["payload"] for e in entries if e["record_type"] == "FORECAST_COMMIT"]
        resolutions = [e["payload"] for e in entries if e["record_type"] == "PREDICTION_RESOLUTION"]
        return commits, resolutions
