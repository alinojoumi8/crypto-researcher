"""Envio HyperSync + local DuckDB ERC-20 transfer & fee-collector log analyzer (fail-closed Gate V1.3/V6.3)."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from ...llm import load_local_env
from ...schemas.identity import CanonicalAsset
from ...schemas.receipts import EvidenceReceipt, EvidenceStatus
from ...verifiers.decimals import scale_token_amount
from .transport import is_sandbox_mode, proxy_aware_post

ERC20_TRANSFER_TOPIC0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64

_HYPERSYNC_ENDPOINTS: dict[str, str] = {
    "eip155:1": "https://eth.hypersync.xyz/query",
    "eip155:42161": "https://arbitrum.hypersync.xyz/query",
    "eip155:10": "https://optimism.hypersync.xyz/query",
    "eip155:8453": "https://base.hypersync.xyz/query",
}


def aggregate_transfers_in_duckdb(
    *,
    logs: list[dict[str, Any]],
    decimals: int,
    watched_address: str | None = None,
) -> dict[str, str]:
    """Load raw ERC-20 Transfer logs into an in-memory DuckDB table and compute exact outflows/inflows."""
    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE transfer_events (
            block_number BIGINT,
            sender VARCHAR,
            recipient VARCHAR,
            amount_norm DOUBLE
        );
        """
    )
    rows: list[tuple[int, str, str, str]] = []
    total_vol = Decimal("0")
    outflow = Decimal("0")
    inflow = Decimal("0")
    w = watched_address.lower() if watched_address else None

    for log in logs:
        topics = log.get("topics") or []
        if len(topics) < 3:
            continue
        sender = "0x" + str(topics[1])[-40:].lower()
        recipient = "0x" + str(topics[2])[-40:].lower()
        raw_hex = str(log.get("data") or "0x0")
        try:
            raw_int = int(raw_hex, 16)
        except ValueError:
            continue
        amt_dec = scale_token_amount(raw_int, decimals)
        total_vol += amt_dec
        if w:
            if sender == w:
                outflow += amt_dec
            if recipient == w:
                inflow += amt_dec
        blk = int(log.get("block_number") or 0)
        rows.append((blk, sender, recipient, str(amt_dec)))

    if rows:
        conn.executemany("INSERT INTO transfer_events VALUES (?, ?, ?, CAST(? AS DOUBLE))", rows)

    count_row = conn.execute("SELECT COUNT(*) FROM transfer_events").fetchone()
    total_count = int(count_row[0]) if count_row is not None else 0
    metrics: dict[str, str] = {
        "transfer_log_count": str(total_count),
        "transfer_total_volume_tokens": str(total_vol.quantize(Decimal("0.0001"))),
    }
    if w:
        metrics["watched_outflow_tokens"] = str(outflow.quantize(Decimal("0.0001")))
        metrics["watched_inflow_tokens"] = str(inflow.quantize(Decimal("0.0001")))
        metrics["watched_net_outflow_tokens"] = str((outflow - inflow).quantize(Decimal("0.0001")))
    return metrics


async def query_hypersync_erc20_transfers(
    *,
    asset: CanonicalAsset,
    from_block: int,
    to_block: int | None = None,
    watched_address: str | None = None,
    decimals: int = 18,
) -> EvidenceReceipt:
    """Query Envio HyperSync REST query API for ERC-20 Transfer logs and aggregate in DuckDB.

    Fails closed with an UNVERIFIED EvidenceReceipt if HyperSync TLS/network or auth fails.
    """
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    endpoint = _HYPERSYNC_ENDPOINTS.get(asset.chain_id)
    if not endpoint:
        payload = json.dumps({"error": "unsupported_chain", "chain_id": asset.chain_id}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "hypersync_duckdb.py", now_iso)
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="hypersync_duckdb.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"hypersync:{asset.chain_id}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.UNVERIFIED,
            failure_reason=f"Envio HyperSync does not support chain {asset.chain_id}",
            raw_payload_sha256=psha,
        )

    headers: dict[str, str] = {"Accept": "application/json", "Content-Type": "application/json"}
    if not is_sandbox_mode():
        load_local_env()
        tok = os.getenv("ENVIO_HYPERSYNC_TOKEN", "").strip()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"

    log_filters: list[dict[str, Any]]
    if watched_address:
        padded = "0x" + watched_address.lower().removeprefix("0x").zfill(64)
        log_filters = [
            {"address": [asset.token_address], "topics": [[ERC20_TRANSFER_TOPIC0], [padded]]},
            {"address": [asset.token_address], "topics": [[ERC20_TRANSFER_TOPIC0], [], [padded]]},
        ]
    else:
        log_filters = [{"address": [asset.token_address], "topics": [[ERC20_TRANSFER_TOPIC0]]}]

    query_body: dict[str, Any] = {
        "from_block": from_block,
        "logs": log_filters,
        "field_selection": {
            "log": ["block_number", "address", "data", "topic0", "topic1", "topic2"],
        },
        "max_num_logs": 2500,
    }
    if to_block is not None:
        query_body["to_block"] = to_block

    host = endpoint.split("//", 1)[1].split("/", 1)[0]
    raw_logs: list[dict[str, Any]] = []
    page_hashes: list[str] = []
    cursor_block = from_block
    archive_height: int | None = None
    max_pages = 20
    complete = False

    try:
        for _ in range(max_pages):
            page_query = dict(query_body)
            page_query["from_block"] = cursor_block
            resp = await proxy_aware_post(
                endpoint,
                allow_hosts={host},
                json_body=page_query,
                headers=headers,
                timeout_s=15.0,
            )
            if resp.status_code != 200 or not isinstance(resp.data, dict) or not isinstance(resp.data.get("data"), list):
                rid, psha = EvidenceReceipt.make_receipt_id(resp.content or b"{}", "hypersync_duckdb.py", now_iso)
                return EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="hypersync_duckdb.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"hypersync:{host}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"Envio HyperSync returned HTTP {resp.status_code} or missing data batches",
                    raw_payload_sha256=psha,
                )

            page_hashes.append(hashlib.sha256(resp.content).hexdigest())
            for batch in resp.data["data"]:
                for lg in batch.get("logs") or []:
                    topics = lg.get("topics")
                    if not isinstance(topics, list) or not topics:
                        topics = [lg.get(f"topic{i}") for i in range(3) if lg.get(f"topic{i}")]
                    raw_logs.append(
                        {
                            "block_number": lg.get("block_number", 0),
                            "topics": topics,
                            "data": lg.get("data", "0x0"),
                        }
                    )

            raw_ah = resp.data.get("archive_height")
            if isinstance(raw_ah, int):
                archive_height = raw_ah
            next_block = resp.data.get("next_block")
            target_end = to_block if to_block is not None else archive_height
            if isinstance(next_block, int) and target_end is not None and next_block >= target_end:
                complete = True
                break
            if not isinstance(next_block, int) or next_block <= cursor_block:
                break
            cursor_block = next_block

        combined_payload = json.dumps(
            {
                "from_block": from_block,
                "to_block": to_block,
                "archive_height": archive_height,
                "pages": len(page_hashes),
                "page_hashes": page_hashes,
                "complete": complete,
            },
            sort_keys=True,
        ).encode("utf-8")

        if not complete:
            rid, psha = EvidenceReceipt.make_receipt_id(combined_payload, "hypersync_duckdb.py", now_iso)
            return EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="hypersync_duckdb.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"hypersync_duckdb:{host}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=(
                    f"Incomplete Envio HyperSync transfer window coverage after {len(page_hashes)} pages "
                    f"(reached block {cursor_block}, target {to_block or archive_height}) — fail-closed"
                ),
                raw_payload_sha256=psha,
            )

        metrics = aggregate_transfers_in_duckdb(logs=raw_logs, decimals=decimals, watched_address=watched_address)
        metrics["archive_height"] = str(archive_height or to_block or from_block)
        metrics["pages_fetched"] = str(len(page_hashes))
        rid, psha = EvidenceReceipt.make_receipt_id(combined_payload, "hypersync_duckdb.py", metrics["archive_height"])
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="hypersync_duckdb.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"hypersync_duckdb:{host}",
            block_or_bar_ts=f"block:{metrics['archive_height']}",
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            extracted_metrics=metrics,
        )
    except Exception as exc:
        payload = json.dumps({"error": f"{type(exc).__name__}: {exc}"}).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "hypersync_duckdb.py", now_iso)
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="hypersync_duckdb.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"hypersync:{host}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.UNVERIFIED,
            failure_reason=f"Envio HyperSync unreachable: {type(exc).__name__}: {exc}",
            raw_payload_sha256=psha,
        )
