"""DIY $0 Top-Holder -> CEX Flow Watcher (Shadow / Confirmation Mode, Slice 4).

Uses Envio HyperSync + DuckDB (EVM) and Helius/Solana RPC (Solana) against curated public CEX hot
wallets (`crux-vault/cex_hot_wallets.yaml`) with strict internal exchange-to-exchange sweep exclusion
(Verification Gap #4). Operates strictly in SHADOW / CONFIRMATION mode: annotates top setups with
net CEX inflows (sell pressure) vs. outflows (accumulation) and NEVER triggers standalone alerts.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any

import duckdb
import yaml

from ..llm import load_local_env
from ..proxy.clients.evm_rpc import evm_rpc_call, pick_working_evm_rpc, rpc_candidates_for
from ..proxy.clients.hypersync_duckdb import ERC20_TRANSFER_TOPIC0
from ..proxy.clients.solana_rpc import _solana_rpc_with_fallback
from ..proxy.clients.transport import is_sandbox_mode, proxy_aware_post
from ..registry import ProtocolEntry
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..verifiers.decimals import scale_token_amount

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64

_HYPERSYNC_ENDPOINTS: dict[str, str] = {
    "eip155:1": "https://eth.hypersync.xyz/query",
    "eip155:42161": "https://arbitrum.hypersync.xyz/query",
    "eip155:10": "https://optimism.hypersync.xyz/query",
    "eip155:8453": "https://base.hypersync.xyz/query",
}

_BLOCKS_PER_24H: dict[str, int] = {
    "eip155:1": 7200,
    "eip155:42161": 345600,
    "eip155:10": 43200,
    "eip155:8453": 43200,
}

_PUBLICNODE_LOG_RPCS: dict[str, tuple[str, int]] = {
    "eip155:1": ("https://ethereum-rpc.publicnode.com", 3000),
    "eip155:42161": ("https://arbitrum-one-rpc.publicnode.com", 20000),
    "eip155:10": ("https://optimism-rpc.publicnode.com", 10000),
    "eip155:8453": ("https://base-rpc.publicnode.com", 10000),
}


@dataclass(frozen=True)
class CexFlowSummary:
    inflow_tokens: Decimal
    outflow_tokens: Decimal
    net_inflow_tokens: Decimal
    external_transfer_count: int
    excluded_internal_sweeps_count: int
    excluded_internal_sweeps_tokens: Decimal
    flow_bias: str  # NET_INFLOW_SELL_PRESSURE | NET_OUTFLOW_ACCUMULATION | NEUTRAL


def load_cex_hot_wallets(
    *,
    chain_id: str,
    vault_dir: Path = Path("crux-vault"),
) -> dict[str, str]:
    """Load verified CEX hot wallets for `chain_id` returning `{normalized_addr: exchange_label}`."""
    cfg_path = vault_dir / "cex_hot_wallets.yaml"
    if not cfg_path.exists():
        return {}
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    entries = (raw.get("chains") or {}).get(chain_id) or []
    out: dict[str, str] = {}
    for item in entries:
        if not isinstance(item, dict) or not item.get("address"):
            continue
        addr = str(item["address"]).strip()
        key = addr.lower() if chain_id.startswith("eip155:") else addr
        out[key] = str(item.get("label") or item.get("exchange") or "cex")
    return out


def aggregate_cex_flows_duckdb(
    *,
    logs: list[dict[str, Any]],
    decimals: int,
    cex_addresses: set[str],
) -> CexFlowSummary:
    """Aggregate ERC-20 transfer logs in DuckDB, strictly excluding internal CEX-to-CEX sweeps."""
    norm_cex = {a.lower() for a in cex_addresses}
    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE cex_transfer_events (
            block_number BIGINT,
            sender VARCHAR,
            recipient VARCHAR,
            flow_kind VARCHAR
        );
        """
    )

    inflow = Decimal("0")
    outflow = Decimal("0")
    sweep_tokens = Decimal("0")
    sweep_count = 0
    ext_count = 0
    rows: list[tuple[int, str, str, str]] = []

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
        amt = scale_token_amount(raw_int, decimals)
        if amt <= Decimal("0"):
            continue

        s_is_cex = sender in norm_cex
        r_is_cex = recipient in norm_cex
        blk = int(log.get("block_number") or 0)

        if s_is_cex and r_is_cex:
            # Exclude internal exchange-to-exchange / cold-to-hot sweeps (Verification Gap #4)
            sweep_count += 1
            sweep_tokens += amt
            rows.append((blk, sender, recipient, "INTERNAL_SWEEP_EXCLUDED"))
        elif r_is_cex:
            inflow += amt
            ext_count += 1
            rows.append((blk, sender, recipient, "CEX_INFLOW"))
        elif s_is_cex:
            outflow += amt
            ext_count += 1
            rows.append((blk, sender, recipient, "CEX_OUTFLOW"))

    if rows:
        conn.executemany("INSERT INTO cex_transfer_events VALUES (?, ?, ?, ?)", rows)
    _ = conn.execute("SELECT COUNT(*) FROM cex_transfer_events").fetchone()
    conn.close()

    inflow_q = inflow.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
    outflow_q = outflow.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
    net_q = (inflow_q - outflow_q).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
    sweep_q = sweep_tokens.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)

    gross = inflow_q + outflow_q
    if gross == Decimal("0"):
        bias = "NEUTRAL"
    elif net_q > Decimal("0") and (net_q / gross) >= Decimal("0.15"):
        bias = "NET_INFLOW_SELL_PRESSURE"
    elif net_q < Decimal("0") and (abs(net_q) / gross) >= Decimal("0.15"):
        bias = "NET_OUTFLOW_ACCUMULATION"
    else:
        bias = "NEUTRAL"

    return CexFlowSummary(
        inflow_tokens=inflow_q,
        outflow_tokens=outflow_q,
        net_inflow_tokens=net_q,
        external_transfer_count=ext_count,
        excluded_internal_sweeps_count=sweep_count,
        excluded_internal_sweeps_tokens=sweep_q,
        flow_bias=bias,
    )


async def fetch_evm_24h_cex_flows(
    *,
    entry: ProtocolEntry,
    vault_dir: Path = Path("crux-vault"),
) -> tuple[CexFlowSummary | None, EvidenceReceipt | None]:
    """Query Envio HyperSync for 24h ERC-20 transfers touching public CEX hot wallets."""
    endpoint = _HYPERSYNC_ENDPOINTS.get(entry.chain_id)
    if not endpoint or not entry.token_address.startswith("0x"):
        return None, None
    wallets = load_cex_hot_wallets(chain_id=entry.chain_id, vault_dir=vault_dir)
    if not wallets:
        return None, None

    try:
        candidates, numeric_chain, _ = rpc_candidates_for(entry.chain_id)
        _, _, blk_resp = await pick_working_evm_rpc(
            entry.chain_id,
            candidates=candidates,
            expected_chain_id=numeric_chain,
        )
        cur_blk = int(blk_resp["result"]["number"], 16)
    except Exception:
        return None, None

    from_blk = max(1, cur_blk - _BLOCKS_PER_24H.get(entry.chain_id, 7200))
    padded_addrs = ["0x" + addr.removeprefix("0x").zfill(64) for addr in wallets]
    headers: dict[str, str] = {"Accept": "application/json", "Content-Type": "application/json"}
    if not is_sandbox_mode():
        load_local_env()
        tok = os.getenv("ENVIO_HYPERSYNC_TOKEN", "").strip()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"

    query_body: dict[str, Any] = {
        "from_block": from_blk,
        "to_block": cur_blk,
        "logs": [
            {"address": [entry.token_address], "topics": [[ERC20_TRANSFER_TOPIC0], padded_addrs]},
            {"address": [entry.token_address], "topics": [[ERC20_TRANSFER_TOPIC0], [], padded_addrs]},
        ],
        "field_selection": {
            "log": ["block_number", "address", "data", "topic0", "topic1", "topic2"],
        },
        "max_num_logs": 2500,
    }
    host = endpoint.split("//", 1)[1].split("/", 1)[0]
    raw_logs: list[dict[str, Any]] = []
    source_used = f"hypersync_cex_flows:{entry.chain_id}"
    query_from_blk = from_blk

    try:
        resp = await proxy_aware_post(
            endpoint,
            allow_hosts={host},
            headers=headers,
            json_body=query_body,
            timeout_s=12.0,
        )
        if resp.status_code == 200 and isinstance(resp.data, dict):
            for batch in resp.data.get("data") or []:
                for lg in batch.get("logs") or []:
                    if isinstance(lg, dict):
                        topics = [lg.get("topic0"), lg.get("topic1"), lg.get("topic2")]
                        raw_logs.append(
                            {
                                "block_number": lg.get("block_number", 0),
                                "data": lg.get("data", "0x0"),
                                "topics": [t for t in topics if t is not None],
                            }
                        )
    except Exception:
        raw_logs = []

    # Fallback to keyless PublicNode `eth_getLogs` when HyperSync is unreachable on host network
    if not raw_logs and entry.chain_id in _PUBLICNODE_LOG_RPCS:
        pn_url, window_blks = _PUBLICNODE_LOG_RPCS[entry.chain_id]
        query_from_blk = max(1, cur_blk - window_blks)
        try:
            log_resp = await evm_rpc_call(
                chain_id=entry.chain_id,
                rpc_url=None if is_sandbox_mode() else pn_url,
                method="eth_getLogs",
                params=[
                    {
                        "address": entry.token_address,
                        "fromBlock": hex(query_from_blk),
                        "toBlock": hex(cur_blk),
                        "topics": [ERC20_TRANSFER_TOPIC0],
                    }
                ],
            )
            res_logs = log_resp.get("result")
            if isinstance(res_logs, list):
                source_used = f"publicnode_getlogs:{entry.chain_id}"
                for lg in res_logs[:4000]:
                    if isinstance(lg, dict):
                        blk_raw = lg.get("blockNumber", "0x0")
                        blk_num = int(blk_raw, 16) if isinstance(blk_raw, str) and blk_raw.startswith("0x") else int(blk_raw or 0)
                        raw_logs.append(
                            {
                                "block_number": blk_num,
                                "data": str(lg.get("data") or "0x0"),
                                "topics": list(lg.get("topics") or []),
                            }
                        )
            else:
                return None, None
        except Exception:
            return None, None
    elif not raw_logs:
        return None, None

    decimals = entry.expected_decimals if entry.expected_decimals is not None else 18
    summary = aggregate_cex_flows_duckdb(
        logs=raw_logs,
        decimals=decimals,
        cex_addresses=set(wallets.keys()),
    )
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    metrics = {
        "cex_inflow_24h_tokens": str(summary.inflow_tokens),
        "cex_outflow_24h_tokens": str(summary.outflow_tokens),
        "cex_net_inflow_24h_tokens": str(summary.net_inflow_tokens),
        "cex_external_transfers": str(summary.external_transfer_count),
        "cex_excluded_internal_sweeps": str(summary.excluded_internal_sweeps_count),
        "cex_flow_bias": summary.flow_bias,
    }
    payload = json.dumps({"slug": entry.slug, "blocks": [query_from_blk, cur_blk], "metrics": metrics}, sort_keys=True).encode()
    rid, psha = EvidenceReceipt.make_receipt_id(payload, "cex_flows.py", now_iso)
    rcpt = EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=entry.to_canonical_asset(),
        verifier_name="cex_flows.py",
        script_sha256=_SCRIPT_SHA,
        source_id=source_used,
        block_or_bar_ts=f"{query_from_blk}->{cur_blk}",
        status=EvidenceStatus.VERIFIED,
        freshness_ttl_sec=1800,
        raw_payload_sha256=psha,
        extracted_metrics=metrics,
    )
    return summary, rcpt


async def fetch_solana_top_holder_cex_snapshot(
    *,
    entry: ProtocolEntry,
    vault_dir: Path = Path("crux-vault"),
) -> tuple[str | None, EvidenceReceipt | None]:
    """Check Solana SPL `getTokenLargestAccounts` to measure top-holder concentration in shadow mode."""
    if entry.chain_id != "solana:mainnet-beta" or not entry.token_address or entry.token_address.startswith("native:"):
        return None, None
    try:
        resp, host = await _solana_rpc_with_fallback("getTokenLargestAccounts", [entry.token_address])
        accts = (resp.get("result") or {}).get("value") or []
        if not accts:
            return None, None
        top20_total = sum((Decimal(str(a.get("uiAmountString") or "0")) for a in accts[:20]), Decimal("0"))
        top3_total = sum((Decimal(str(a.get("uiAmountString") or "0")) for a in accts[:3]), Decimal("0"))
        top3_share = (
            ((top3_total / top20_total) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
            if top20_total > Decimal("0")
            else Decimal("0.0")
        )
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        metrics = {
            "solana_top3_of_top20_pct": str(top3_share),
            "solana_top20_accounts_checked": str(len(accts[:20])),
        }
        payload = json.dumps({"slug": entry.slug, "metrics": metrics}, sort_keys=True).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "cex_flows.py:solana", now_iso)
        rcpt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=entry.to_canonical_asset(),
            verifier_name="cex_flows.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"solana_largest_accounts:{host}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.VERIFIED,
            freshness_ttl_sec=1800,
            raw_payload_sha256=psha,
            extracted_metrics=metrics,
        )
        note = f"[SHADOW] Solana top-3 hold {top3_share}% of top-20 token accounts [{rid}]"
        return note, rcpt
    except Exception:
        return None, None


async def annotate_setup_with_shadow_cex_flows(
    *,
    entry: ProtocolEntry,
    vault_dir: Path = Path("crux-vault"),
) -> tuple[str | None, EvidenceReceipt | None]:
    """Produce a shadow-mode CEX flow confirmation annotation (never triggers standalone alerts)."""
    if entry.chain_id.startswith("eip155:"):
        summary, rcpt = await fetch_evm_24h_cex_flows(entry=entry, vault_dir=vault_dir)
        if summary is None or rcpt is None:
            return None, None
        if summary.external_transfer_count == 0 and summary.excluded_internal_sweeps_count == 0:
            return f"[SHADOW] Quiet 24h CEX flow (0 external CEX transfers) [{rcpt.receipt_id}]", rcpt
        sign = "+" if summary.net_inflow_tokens > Decimal("0") else ""
        note = (
            f"[SHADOW] 24h CEX {summary.flow_bias.replace('_', ' ').lower()}: "
            f"net {sign}{summary.net_inflow_tokens:,.1f} tokens "
            f"(in {summary.inflow_tokens:,.1f} / out {summary.outflow_tokens:,.1f}; "
            f"{summary.excluded_internal_sweeps_count} internal sweeps excluded) [{rcpt.receipt_id}]"
        )
        return note, rcpt

    if entry.chain_id == "solana:mainnet-beta":
        return await fetch_solana_top_holder_cex_snapshot(entry=entry, vault_dir=vault_dir)

    return None, None
