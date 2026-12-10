"""Deterministic Solana SPL, Token-2022 & BPF Loader v3 Upgrade Authority verifier (Gate V2.4)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from ..proxy.clients.solana_rpc import (
    inspect_bpf_loader_v3_upgrade_authority,
    solana_get_account_info_parsed,
)
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus

TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


async def run_solana_mint_authority_audit(entry: ProtocolEntry) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Audit live Solana SPL / Token-2022 mint/freeze/extensions + BPF Loader v3 program upgrade authority."""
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

    host = "solana-rpc"
    try:
        data, host = await solana_get_account_info_parsed(entry.token_address)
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

        program_upgrade_info: dict[str, Any] | None = None
        if entry.solana_program_id:
            try:
                program_upgrade_info = await inspect_bpf_loader_v3_upgrade_authority(entry.solana_program_id)
            except Exception:
                program_upgrade_info = None

        bundle = {
            "slot": ctx_slot,
            "mint": entry.token_address,
            "owner_program": owner_program,
            "is_token_2022": is_token_2022,
            "decimals": live_decimals,
            "mint_authority": mint_auth,
            "freeze_authority": freeze_auth,
            "extensions": ext_names,
            "bpf_loader_v3_program": program_upgrade_info,
        }
        payload = json.dumps(bundle, sort_keys=True).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "solana_mint_authority_audit.py", f"slot:{ctx_slot}")

        metrics: dict[str, str] = {
            "solana_slot": ctx_slot,
            "is_token_2022": str(is_token_2022).lower(),
            "mint_authority_active": str(bool(mint_auth)).lower(),
            "freeze_authority_active": str(bool(freeze_auth)).lower(),
            "extension_count": str(len(ext_names)),
        }
        if live_decimals is not None:
            metrics["live_decimals"] = str(live_decimals)
        if program_upgrade_info is not None:
            metrics["program_upgrade_authority_active"] = str(
                bool(program_upgrade_info.get("upgrade_authority_active"))
            ).lower()
            if program_upgrade_info.get("upgrade_authority"):
                metrics["program_upgrade_authority"] = str(program_upgrade_info["upgrade_authority"])

        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=entry.to_canonical_asset(decimals_override=live_decimals),
            verifier_name="solana_mint_authority_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"solana_jsonrpc:{host}",
            block_or_bar_ts=f"slot:{ctx_slot}",
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            replay_command=f"spl-token display {entry.token_address}",
            extracted_metrics=metrics,
            metadata=bundle,
        )

        discrepancies: list[DiscrepancyRecord] = []
        high_risk_exts = [
            e for e in ext_names if e in {"permanentDelegate", "transferHook", "transferFeeConfig", "defaultAccountState"}
        ]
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
        if program_upgrade_info and program_upgrade_info.get("upgrade_authority_active"):
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-sol-bpf-upgrade",
                    protocol_slug=entry.slug,
                    domain="solana_mint",
                    narrative_claim="Core Solana protocol program bytecode is immutable.",
                    verified_reality=(
                        f"BPF_LOADER_V3_UPGRADEABLE: Program {program_upgrade_info['program_id']} retains active "
                        f"upgrade authority {program_upgrade_info['upgrade_authority']} at slot {ctx_slot} [{rid}]."
                    ),
                    status=DiscrepancyStatus.WARN,
                    severity=DiscrepancySeverity.HIGH,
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
