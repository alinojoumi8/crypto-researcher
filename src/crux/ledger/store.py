"""Append-only SHA-256 hash-chained forecast & resolution ledger (Gate V4.3).

Every record chains `prev_hash` -> `entry_hash`. Modifying, deleting, or reordering any committed
prediction breaks `verify_chain()` immediately. Supports optional mirrored export (`CRUX_LEDGER_MIRROR_DIR`)
so an independent read-only copy + SHA-256 digest can be verified outside the agent workspace.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..schemas.forecast import CruxForecastContract

GENESIS_HASH = "0" * 64


class LedgerTamperError(RuntimeError):
    """Raised when hash-chain verification detects retroactive editing or deletion."""


class HashChainLedger:
    def __init__(self, ledger_path: Path | str, *, mirror_dir: Path | str | None = None) -> None:
        self.path = Path(ledger_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        env_mirror = os.getenv("CRUX_LEDGER_MIRROR_DIR", "").strip()
        self.mirror_dir: Path | None = Path(mirror_dir) if mirror_dir else (Path(env_mirror) if env_mirror else None)
        if self.mirror_dir is not None and self.mirror_dir.resolve() == self.path.parent.resolve():
            raise ValueError("CRUX_LEDGER_MIRROR_DIR must not resolve to the primary ledger directory")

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

    def _sync_mirror(self) -> None:
        """Atomically mirror ledger.jsonl + SHA-256 digest when CRUX_LEDGER_MIRROR_DIR is configured."""
        if self.mirror_dir is None or not self.path.exists():
            return
        if self.mirror_dir.resolve() == self.path.parent.resolve():
            raise ValueError("CRUX_LEDGER_MIRROR_DIR must not resolve to the primary ledger directory")
        self.mirror_dir.mkdir(parents=True, exist_ok=True)
        dest = self.mirror_dir / self.path.name
        tmp = dest.with_suffix(".jsonl.tmp")
        shutil.copyfile(self.path, tmp)
        digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
        tmp.replace(dest)
        sha_dest = self.mirror_dir / f"{self.path.stem}.sha256"
        sha_tmp = sha_dest.with_suffix(".sha256.tmp")
        sha_tmp.write_text(f"{digest}  {dest.name}\n", encoding="utf-8")
        sha_tmp.replace(sha_dest)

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
        try:
            self._sync_mirror()
        except ValueError:
            raise
        except Exception as exc:
            # Primary append already committed cleanly; surface mirror drift via warning instead of silent pass
            warnings.warn(f"Ledger mirror sync failed ({self.mirror_dir}): {type(exc).__name__}: {exc}", stacklevel=2)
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
