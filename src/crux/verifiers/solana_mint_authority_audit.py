"""Deterministic Solana SPL & Token-2022 mint/freeze/extension verifier (Gate V2.4)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from ..llm import load_local_env
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_post

TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


async def run_solana_mint_authority_audit(entry: ProtocolEntry) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Audit live Solana SPL / Token-2022 mintAuthority, freezeAuthority, decimals, and dangerous extensions."""
    asset = entry.to_canonical_asset()
    if not entry.chain_id.startswith("solana:"):
        payload = json.dumps({"skipped": True, "chain_id": entry.chain_id}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "solana_mint_authority_audit.py", "non-solana")
        return (
            EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="solana_mint_authority_audit.py",
                script_sha256=_SCRIPT_SHA,
                source_id="solana_rpc_skipped",
                block_or_bar_ts="non-solana-chain",
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"Asset chain {entry.chain_id} is not Solana",
                raw_payload_sha256=psha,
            ),
            [],
        )

    load_local_env()
    rpc_url = os.getenv("HELIUS_SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    host = (urlparse(rpc_url).hostname or "").lower()
    try:
        resp = await safe_http_post(
            rpc_url,
            allow_hosts={host},
            json_body={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getAccountInfo",
                "params": [entry.token_address, {"encoding": "jsonParsed"}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        ctx_slot = str(data.get("result", {}).get("context", {}).get("slot", "0"))
        val = data.get("result", {}).get("value") or {}
        owner_program = val.get("owner", "")
        parsed_info = val.get("data", {}).get("parsed", {}).get("info", {})

        is_token_2022 = owner_program == TOKEN_2022_PROGRAM
        live_decimals = parsed_info.get("decimals")
        mint_auth = parsed_info.get("mintAuthority")
        freeze_auth = parsed_info.get("freezeAuthority")
        extensions = parsed_info.get("extensions", []) or []
        ext_names = [e.get("extension", "unknown") for e in extensions if isinstance(e, dict)]

        bundle = {
            "slot": ctx_slot,
            "mint": entry.token_address,
            "owner_program": owner_program,
            "is_token_2022": is_token_2022,
            "decimals": live_decimals,
            "mint_authority": mint_auth,
            "freeze_authority": freeze_auth,
            "extensions": ext_names,
        }
        payload = json.dumps(bundle, sort_keys=True).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "solana_mint_authority_audit.py", f"slot:{ctx_slot}")

        metrics = {
            "solana_slot": ctx_slot,
            "is_token_2022": str(is_token_2022).lower(),
            "mint_authority_active": str(bool(mint_auth)).lower(),
            "freeze_authority_active": str(bool(freeze_auth)).lower(),
            "extension_count": str(len(ext_names)),
        }
        if live_decimals is not None:
            metrics["live_decimals"] = str(live_decimals)

        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=entry.to_canonical_asset(decimals_override=live_decimals),
            verifier_name="solana_mint_authority_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"solana_jsonrpc:{host}",
            block_or_bar_ts=f"slot:{ctx_slot}",
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            extracted_metrics=metrics,
            metadata=bundle,
        )

        discrepancies: list[DiscrepancyRecord] = []
        high_risk_exts = [e for e in ext_names if e in {"permanentDelegate", "transferHook", "transferFeeConfig", "defaultAccountState"}]
        if mint_auth or freeze_auth or high_risk_exts:
            sev = DiscrepancySeverity.CRITICAL if "permanentDelegate" in high_risk_exts or mint_auth else DiscrepancySeverity.HIGH
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-sol-auth",
                    protocol_slug=entry.slug,
                    domain="solana_mint",
                    narrative_claim="Solana token supply and holder balances are non-custodial and immutable.",
                    verified_reality=(
                        f"Active Solana control surfaces at slot {ctx_slot}: is_token_2022={is_token_2022}, "
                        f"mintAuthority={mint_auth or 'revoked'}, freezeAuthority={freeze_auth or 'revoked'}, "
                        f"extensions={ext_names} [{rid}]."
                    ),
                    status=DiscrepancyStatus.CONTRADICTION if (mint_auth or high_risk_exts) else DiscrepancyStatus.WARN,
                    severity=sev,
                    receipt_ids=[rid],
                )
            )
        return receipt, discrepancies

    except Exception as exc:
        payload = json.dumps({"error": str(exc), "mint": entry.token_address}).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "solana_mint_authority_audit.py", "error")
        return (
            EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="solana_mint_authority_audit.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"solana_jsonrpc:{host}",
                block_or_bar_ts="unverified-solana-rpc-error",
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"Solana RPC call failed: {type(exc).__name__}: {exc}",
                raw_payload_sha256=psha,
            ),
            [],
        )
