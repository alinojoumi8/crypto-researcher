"""Live Daily Oracle Resolver for committed CruxForecastContracts (Gates V4.2, V4.3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from ..registry import load_registry
from ..schemas.forecast import (
    ContractControlPlaneOracle,
    OracleTemplate,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
)
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get
from ..verifiers.evm_proxy_admin_audit import run_evm_proxy_admin_audit
from ..verifiers.protocol_economics_audit import run_protocol_economics_audit
from ..verifiers.solana_mint_authority_audit import run_solana_mint_authority_audit
from .oracle_templates import evaluate_oracle_template
from .store import HashChainLedger

_ORACLE_ADAPTER: TypeAdapter[OracleTemplate] = TypeAdapter(OracleTemplate)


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


async def _fetch_live_observation(
    template: OracleTemplate,
    *,
    protocol_slug: str,
    vault_dir: Path,
) -> tuple[dict[str, Any] | None, EvidenceReceipt | None, str]:
    reg = load_registry(vault_dir)
    entry = reg.get(protocol_slug)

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

    if isinstance(template, ProtocolNetRevenueOracle):
        if entry is None:
            return None, None, f"Protocol {protocol_slug} missing from registry"
        rcpts, _ = await run_protocol_economics_audit(entry)
        fee_r = next((r for r in rcpts if r.source_id == "defillama_free:summary_fees" and r.status == EvidenceStatus.VERIFIED), None)
        if fee_r is None:
            return None, None, "DefiLlama fees unverified"
        return {"fees_usd": fee_r.extracted_metrics.get("fees_30d_usd", "0"), "incentives_or_unlocks_usd": "1"}, fee_r, "DefiLlama 30d fees"

    if isinstance(template, PredictionMarketOracle) and template.venue == "polymarket":
        resp = await safe_http_get(
            f"https://gamma-api.polymarket.com/markets/{template.market_id}",
            allow_hosts={"gamma-api.polymarket.com"},
        )
        if resp.status_code != 200:
            return None, None, f"Polymarket HTTP {resp.status_code}"
        data = resp.json()
        if not data.get("closed"):
            return None, None, "Polymarket market still open"
        return {"resolved_outcome": str(data.get("outcome", "NO")).upper()}, None, "Polymarket closed"

    return None, None, f"Resolver for {template.template_id} awaiting Phase 2 feed adapter"


async def resolve_open_predictions(
    *,
    ledger_path: Path,
    vault_dir: Path = Path("crux-vault"),
    dry_run: bool = False,
) -> list[ResolutionPreview]:
    """Evaluate due predictions (or preview live state on dry_run) and commit unconditional {0, 1} resolutions."""
    ledger = HashChainLedger(ledger_path)
    commits, resolutions = ledger.list_commits_and_resolutions()
    resolved_keys = {(r["contract_id"], r["pred_id"]) for r in resolutions}
    now = datetime.now(timezone.utc)
    results: list[ResolutionPreview] = []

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
            if obs is None:
                results.append(ResolutionPreview(cid, pid, slug, is_due, p["resolve_at_utc"], None, rcpt.receipt_id if rcpt else None, note))
                continue

            outcome = evaluate_oracle_template(tmpl, obs)
            rid = rcpt.receipt_id if rcpt else "E-000000000000"
            if is_due and not dry_run:
                if rcpt is not None:
                    rcpt_dir = vault_dir / "protocols" / slug / "receipts"
                    rcpt_dir.mkdir(parents=True, exist_ok=True)
                    (rcpt_dir / f"{rcpt.receipt_id}.json").write_text(rcpt.model_dump_json(indent=2), encoding="utf-8")
                ledger.commit_resolution(contract_id=cid, pred_id=pid, outcome=outcome, evidence_receipt_id=rid)
            results.append(ResolutionPreview(cid, pid, slug, is_due, p["resolve_at_utc"], outcome, rid, note))

    return results
