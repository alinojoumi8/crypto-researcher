"""Live Daily Oracle Resolver covering ALL 6 Pinned Typed JSON Oracle Templates + Kalshi (Gates V4.2, V4.3)."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from ..llm import load_local_env
from ..proxy.clients.evm_rpc import (
    decode_abi_uint256,
    encode_balance_of_calldata,
    evm_rpc_call,
    pick_working_evm_rpc,
    rpc_candidates_for,
)
from ..proxy.clients.hypersync_duckdb import query_hypersync_erc20_transfers
from ..proxy.clients.markets import fetch_binance_historical_return_bps
from ..proxy.clients.transport import is_sandbox_mode, proxy_aware_get, proxy_aware_post
from ..ratchet.shadow_runner import ShadowRatchetStore
from ..registry import load_registry
from ..schemas.forecast import (
    ContractControlPlaneOracle,
    GovernanceProposalOracle,
    OnchainSupplyFlowOracle,
    OracleTemplate,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
    RelativeReturnOracle,
)
from ..schemas.identity import CanonicalAsset
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..verifiers.decimals import scale_token_amount
from ..verifiers.evm_proxy_admin_audit import run_evm_proxy_admin_audit
from ..verifiers.protocol_economics_audit import run_protocol_economics_audit
from ..verifiers.solana_mint_authority_audit import run_solana_mint_authority_audit
from .oracle_templates import evaluate_oracle_template
from .store import HashChainLedger

_ORACLE_ADAPTER: TypeAdapter[OracleTemplate] = TypeAdapter(OracleTemplate)
_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64

# Approximate blocks per day for EVM historical window estimation
_BLOCKS_PER_DAY: dict[str, int] = {
    "eip155:1": 7200,
    "eip155:42161": 345600,
    "eip155:10": 43200,
    "eip155:8453": 43200,
}


@dataclass(frozen=True)
class ResolutionPreview:
    contract_id: str
    pred_id: str
    protocol_slug: str
    due: bool
    resolve_at_utc: str
    outcome: int | None
    receipt_id: str | None
    note: str


def _fallback_asset(protocol_slug: str, chain_id: str = "market:oracle") -> CanonicalAsset:
    return CanonicalAsset(protocol_slug=protocol_slug, chain_id=chain_id, token_address=f"native:{protocol_slug}")


async def _fetch_live_observation(
    template: OracleTemplate,
    *,
    protocol_slug: str,
    vault_dir: Path,
) -> tuple[dict[str, Any] | None, EvidenceReceipt | None, str]:
    """Resolve live deterministic observations for ALL 6 pinned typed JSON oracle templates."""
    reg = load_registry(vault_dir)
    entry = reg.get(protocol_slug)
    asset = entry.to_canonical_asset() if entry is not None else _fallback_asset(protocol_slug)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. ContractControlPlaneOracle (EVM proxy/Safe/Timelock & Solana mint/freeze)
    if isinstance(template, ContractControlPlaneOracle):
        if entry is None:
            return None, None, f"Protocol {protocol_slug} missing from registry"
        if template.chain_id.startswith("solana:"):
            rcpt, _ = await run_solana_mint_authority_audit(entry)
            if rcpt.status != EvidenceStatus.VERIFIED:
                return None, rcpt, rcpt.failure_reason or "Solana RPC unverified"
            return rcpt.metadata, rcpt, f"Solana slot {rcpt.extracted_metrics.get('solana_slot')}"
        rcpt, _ = await run_evm_proxy_admin_audit(entry)
        if rcpt.status != EvidenceStatus.VERIFIED:
            return None, rcpt, rcpt.failure_reason or "EVM RPC unverified"
        obs = dict(rcpt.metadata)
        if safe := rcpt.metadata.get("safe_admin_multisig"):
            obs["safe_threshold"] = safe.get("threshold", 0)
        return obs, rcpt, f"EVM block {rcpt.extracted_metrics.get('block_number')}"

    # 2. ProtocolNetRevenueOracle (Live DefiLlama 30d revenue/fees capture ratio — zero hardcoded '1'!)
    if isinstance(template, ProtocolNetRevenueOracle):
        if entry is None:
            return None, None, f"Protocol {protocol_slug} missing from registry"
        rcpts, _ = await run_protocol_economics_audit(entry)
        fee_r = next(
            (r for r in rcpts if r.source_id == "defillama_free:summary_fees" and r.status == EvidenceStatus.VERIFIED),
            None,
        )
        if fee_r is None:
            return None, None, "DefiLlama fees/revenue unverified"
        fees_30d = Decimal(fee_r.extracted_metrics.get("fees_30d_usd", "0"))
        rev_30d_raw = fee_r.extracted_metrics.get("revenue_30d_usd")
        if fees_30d <= 0 or rev_30d_raw is None:
            return None, fee_r, "DefiLlama revenue_30d_usd or fees_30d_usd unavailable (fail-closed)"
        return (
            {"revenue_usd": rev_30d_raw, "fees_usd": str(fees_30d)},
            fee_r,
            f"DefiLlama 30d revenue=${rev_30d_raw} / fees=${fees_30d}",
        )

    # 3. RelativeReturnOracle (Live Binance 30d daily candles for asset vs. BTC/ETH/SOL benchmark)
    if isinstance(template, RelativeReturnOracle):
        asset_ret = await fetch_binance_historical_return_bps(template.asset_symbol, days=30)
        bench_ret = await fetch_binance_historical_return_bps(template.benchmark_symbol, days=30)
        if asset_ret is None or bench_ret is None:
            return None, None, f"Binance klines unavailable for {template.asset_symbol} vs {template.benchmark_symbol}"
        excess = asset_ret - bench_ret
        payload = json.dumps(
            {
                "asset": template.asset_symbol,
                "benchmark": template.benchmark_symbol,
                "asset_return_bps": str(asset_ret),
                "benchmark_return_bps": str(bench_ret),
                "excess_return_bps": str(excess),
            },
            sort_keys=True,
        ).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "resolver.py:relative_return", now_iso)
        rcpt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="resolver.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"binance_klines:{template.asset_symbol}_vs_{template.benchmark_symbol}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            extracted_metrics={
                "asset_return_bps": str(asset_ret),
                "benchmark_return_bps": str(bench_ret),
                "excess_return_bps": str(excess),
            },
        )
        return (
            {"asset_return_bps": str(asset_ret), "benchmark_return_bps": str(bench_ret)},
            rcpt,
            f"Binance 30d excess={excess} bps",
        )

    # 4. OnchainSupplyFlowOracle (Live EVM historical balanceOf delta -> Envio HyperSync fallback)
    if isinstance(template, OnchainSupplyFlowOracle):
        if not template.chain_id.startswith("eip155:") or entry is None or not entry.token_address.startswith("0x"):
            return None, None, f"On-chain supply flow oracle unsupported for chain {template.chain_id}"
        try:
            candidates, numeric_chain, _ = rpc_candidates_for(template.chain_id)
            rpc_url, host_lbl, blk_resp = await pick_working_evm_rpc(
                template.chain_id,
                candidates=candidates,
                expected_chain_id=numeric_chain,
            )
            direct_url = None if is_sandbox_mode() else rpc_url
            cur_blk = int(blk_resp["result"]["number"], 16)
            bpd = _BLOCKS_PER_DAY.get(template.chain_id, 7200)
            past_blk = max(1, cur_blk - (template.window_days * bpd))
            dec = entry.expected_decimals if entry.expected_decimals is not None else 18
            calldata = encode_balance_of_calldata(template.watched_address)

            cur_resp = await evm_rpc_call(
                chain_id=template.chain_id,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": entry.token_address, "data": calldata}, hex(cur_blk)],
            )
            past_resp = await evm_rpc_call(
                chain_id=template.chain_id,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": entry.token_address, "data": calldata}, hex(past_blk)],
            )
            cur_raw = decode_abi_uint256(cur_resp.get("result"))
            past_raw = decode_abi_uint256(past_resp.get("result"))
            if cur_raw is not None and past_raw is not None:
                cur_norm = scale_token_amount(cur_raw, dec)
                past_norm = scale_token_amount(past_raw, dec)
                net_outflow = (past_norm - cur_norm).quantize(Decimal("0.0001"))
                payload = json.dumps(
                    {
                        "chain_id": template.chain_id,
                        "watched_address": template.watched_address,
                        "past_block": past_blk,
                        "current_block": cur_blk,
                        "past_balance": str(past_norm),
                        "current_balance": str(cur_norm),
                        "net_outflow_tokens": str(net_outflow),
                    },
                    sort_keys=True,
                ).encode("utf-8")
                rid, psha = EvidenceReceipt.make_receipt_id(payload, "resolver.py:supply_flow", str(cur_blk))
                rcpt = EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="resolver.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"evm_balance_delta:{host_lbl}",
                    block_or_bar_ts=f"{past_blk}->{cur_blk}",
                    status=EvidenceStatus.VERIFIED,
                    raw_payload_sha256=psha,
                    extracted_metrics={
                        "past_balance_tokens": str(past_norm),
                        "current_balance_tokens": str(cur_norm),
                        "net_outflow_tokens": str(net_outflow),
                    },
                )
                return {"net_outflow_tokens": str(net_outflow)}, rcpt, f"EVM balance delta ({past_blk}->{cur_blk})"

            # Fallback to Envio HyperSync + DuckDB log aggregation when archive state is unavailable
            hs_rcpt = await query_hypersync_erc20_transfers(
                asset=asset,
                from_block=past_blk,
                to_block=cur_blk,
                watched_address=template.watched_address,
                decimals=dec,
            )
            if hs_rcpt.status == EvidenceStatus.VERIFIED and "watched_net_outflow_tokens" in hs_rcpt.extracted_metrics:
                outflow_s = hs_rcpt.extracted_metrics["watched_net_outflow_tokens"]
                return {"net_outflow_tokens": outflow_s}, hs_rcpt, "Envio HyperSync+DuckDB transfer delta"
            return None, hs_rcpt, hs_rcpt.failure_reason or "Archive RPC & HyperSync unavailable"
        except Exception as exc:
            return None, None, f"Supply flow resolver error: {type(exc).__name__}: {exc}"

    # 5. GovernanceProposalOracle (Live Snapshot GraphQL & Tally GraphQL)
    if isinstance(template, GovernanceProposalOracle):
        if template.platform == "snapshot":
            q = """
            query($id: String!) {
              proposal(id: $id) {
                id
                title
                state
                choices
                scores
                scores_total
                quorum
              }
            }
            """
            resp = await proxy_aware_post(
                "https://hub.snapshot.org/graphql",
                allow_hosts={"hub.snapshot.org"},
                json_body={"query": q, "variables": {"id": template.proposal_id}},
            )
            if resp.status_code != 200 or not isinstance(resp.data, dict):
                return None, None, f"Snapshot HTTP {resp.status_code}"
            prop = (resp.data.get("data") or {}).get("proposal")
            if not isinstance(prop, dict):
                return None, None, f"Snapshot proposal {template.proposal_id} not found"
            raw_state = str(prop.get("state") or "").lower()
            if raw_state != "closed":
                return None, None, f"Snapshot proposal still {raw_state}"
            choices = [str(c).lower() for c in (prop.get("choices") or [])]
            scores = [float(s or 0) for s in (prop.get("scores") or [])]
            quorum = float(prop.get("quorum") or 0)
            total = float(prop.get("scores_total") or sum(scores))
            mapped_state = "DEFEATED"
            if scores and total >= quorum:
                top_idx = max(range(len(scores)), key=lambda i: scores[i])
                top_choice = choices[top_idx] if top_idx < len(choices) else ""
                if any(k in top_choice for k in ("for", "yes", "approve", "yae", "pass", "accept")) or (
                    top_idx == 0 and "against" not in top_choice and "no" not in top_choice
                ):
                    mapped_state = "PASSED"
            rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "resolver.py:snapshot_gov", now_iso)
            rcpt = EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="resolver.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"snapshot_proposal:{template.space_or_governor}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.VERIFIED,
                raw_payload_sha256=psha,
                extracted_metrics={
                    "proposal_state": mapped_state,
                    "scores_total": str(round(total, 2)),
                    "quorum": str(round(quorum, 2)),
                },
            )
            return {"proposal_state": mapped_state}, rcpt, f"Snapshot closed -> {mapped_state}"

        if template.platform == "tally":
            if not is_sandbox_mode():
                load_local_env()
            tally_key = "" if is_sandbox_mode() else os.getenv("TALLY_API_KEY", "").strip()
            if not tally_key:
                return None, None, "TALLY_API_KEY not configured (fail-closed)"
            tq = """
            query($id: IntID!) {
              proposal(input: {id: $id}) {
                id
                status
              }
            }
            """
            t_resp = await proxy_aware_post(
                "https://api.tally.xyz/query",
                allow_hosts={"api.tally.xyz"},
                headers={"Api-Key": tally_key, "Content-Type": "application/json"},
                json_body={"query": tq, "variables": {"id": template.proposal_id}},
            )
            if t_resp.status_code != 200 or not isinstance(t_resp.data, dict):
                return None, None, f"Tally HTTP {t_resp.status_code}"
            prop = (t_resp.data.get("data") or {}).get("proposal")
            if not isinstance(prop, dict):
                return None, None, f"Tally proposal {template.proposal_id} not found"
            st = str(prop.get("status") or "").upper()
            if st not in {"EXECUTED", "SUCCEEDED", "DEFEATED", "CANCELED", "EXPIRED"}:
                return None, None, f"Tally proposal still active ({st})"
            mapped = "EXECUTED" if st == "EXECUTED" else ("PASSED" if st == "SUCCEEDED" else "DEFEATED")
            rid, psha = EvidenceReceipt.make_receipt_id(t_resp.content, "resolver.py:tally_gov", now_iso)
            rcpt = EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="resolver.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"tally_proposal:{template.space_or_governor}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.VERIFIED,
                raw_payload_sha256=psha,
                extracted_metrics={"proposal_state": mapped},
            )
            return {"proposal_state": mapped}, rcpt, f"Tally finalized -> {mapped}"

    # 6. PredictionMarketOracle (Polymarket Gamma AND Kalshi Public v2 — with real EvidenceReceipts!)
    if isinstance(template, PredictionMarketOracle):
        if template.venue == "polymarket":
            resp = await proxy_aware_get(
                f"https://gamma-api.polymarket.com/markets/{template.market_id}",
                allow_hosts={"gamma-api.polymarket.com"},
            )
            if resp.status_code != 200 or not isinstance(resp.data, dict):
                return None, None, f"Polymarket HTTP {resp.status_code}"
            data = resp.data
            if not data.get("closed"):
                return None, None, "Polymarket market still open"
            outcome_str = str(data.get("outcome") or "").upper()
            if outcome_str not in {"YES", "NO"}:
                prices = data.get("outcomePrices")
                if isinstance(prices, str):
                    prices = json.loads(prices)
                if isinstance(prices, list) and prices:
                    outcome_str = "YES" if Decimal(str(prices[0])) >= Decimal("0.95") else "NO"
                else:
                    outcome_str = "NO"
            rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "resolver.py:polymarket", now_iso)
            rcpt = EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="resolver.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"polymarket_gamma:{template.market_id}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.VERIFIED,
                raw_payload_sha256=psha,
                extracted_metrics={"resolved_outcome": outcome_str},
            )
            return {"resolved_outcome": outcome_str}, rcpt, f"Polymarket closed -> {outcome_str}"

        if template.venue == "kalshi":
            resp = await proxy_aware_get(
                f"https://api.elections.kalshi.com/trade-api/v2/markets/{template.market_id}",
                allow_hosts={"api.elections.kalshi.com"},
            )
            if resp.status_code != 200 or not isinstance(resp.data, dict):
                return None, None, f"Kalshi HTTP {resp.status_code}"
            mkt = resp.data.get("market") or resp.data
            st = str(mkt.get("status") or "").lower()
            res_raw = str(mkt.get("result") or "").upper()
            if st not in {"settled", "finalized"} or res_raw not in {"YES", "NO"}:
                return None, None, f"Kalshi market not yet settled (status={st!r}, result={res_raw!r})"
            rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "resolver.py:kalshi", now_iso)
            rcpt = EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="resolver.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"kalshi_v2:{template.market_id}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.VERIFIED,
                raw_payload_sha256=psha,
                extracted_metrics={"resolved_outcome": res_raw},
            )
            return {"resolved_outcome": res_raw}, rcpt, f"Kalshi settled -> {res_raw}"

    return None, None, f"Unsupported oracle template: {template.template_id}"


async def resolve_open_predictions(
    *,
    ledger_path: Path,
    vault_dir: Path = Path("crux-vault"),
    dry_run: bool = False,
    shadow_db_path: Path | None = Path(".crux-runtime/shadow_ratchet.db"),
) -> list[ResolutionPreview]:
    """Evaluate due predictions (or preview live state on dry_run) and commit unconditional {0, 1} resolutions."""
    ledger = HashChainLedger(ledger_path)
    commits, resolutions = ledger.list_commits_and_resolutions()
    resolved_keys = {(r["contract_id"], r["pred_id"]) for r in resolutions}
    now = datetime.now(timezone.utc)
    results: list[ResolutionPreview] = []
    shadow_store = ShadowRatchetStore(shadow_db_path) if (shadow_db_path is not None and not dry_run) else None

    for c in commits:
        cid = c["contract_id"]
        slug = c["canonical_asset"]["protocol_slug"]
        for p in c.get("falsifiable_predictions", []):
            pid = p["pred_id"]
            if (cid, pid) in resolved_keys:
                continue
            resolve_dt = datetime.fromisoformat(p["resolve_at_utc"].replace("Z", "+00:00"))
            is_due = resolve_dt <= now
            if not is_due and not dry_run:
                results.append(
                    ResolutionPreview(cid, pid, slug, False, p["resolve_at_utc"], None, None, "Not yet due")
                )
                continue

            tmpl = _ORACLE_ADAPTER.validate_python(p["oracle_template"])
            obs, rcpt, note = await _fetch_live_observation(tmpl, protocol_slug=slug, vault_dir=vault_dir)
            if obs is None or rcpt is None:
                results.append(
                    ResolutionPreview(
                        cid, pid, slug, is_due, p["resolve_at_utc"], None, rcpt.receipt_id if rcpt else None, note
                    )
                )
                continue

            outcome = evaluate_oracle_template(tmpl, obs)
            rid = rcpt.receipt_id
            if is_due and not dry_run:
                rcpt_dir = vault_dir / "protocols" / slug / "receipts"
                rcpt_dir.mkdir(parents=True, exist_ok=True)
                (rcpt_dir / f"{rcpt.receipt_id}.json").write_text(rcpt.model_dump_json(indent=2), encoding="utf-8")
                ledger.commit_resolution(contract_id=cid, pred_id=pid, outcome=outcome, evidence_receipt_id=rid)
                if shadow_store is not None:
                    shadow_store.resolve_matching_observations(forecast_key=f"{cid}:{pid}", outcome=outcome)
            results.append(ResolutionPreview(cid, pid, slug, is_due, p["resolve_at_utc"], outcome, rid, note))

    return results
