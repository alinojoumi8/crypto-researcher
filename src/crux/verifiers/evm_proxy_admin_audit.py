"""Deterministic EVM proxy/Diamond/Timelock/owner/paused/Safe/Etherscan-v2/Sourcify verifier (Gates V1.2, V2.1, V2.2)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from ..llm import load_local_env
from ..proxy.clients.evm_rpc import (
    DECIMALS_SELECTOR,
    DIAMOND_FACETS_SELECTOR,
    GET_MIN_DELAY_SELECTOR,
    OWNER_SELECTOR,
    PAUSED_SELECTOR,
    decode_abi_address,
    decode_abi_bool,
    decode_abi_uint256,
    decode_diamond_facet_count,
    evm_rpc_call,
    keccak256_hex,
    pick_working_evm_rpc,
    probe_safe_onchain_rpc,
    rpc_candidates_for,
)
from ..proxy.clients.transport import is_sandbox_mode, proxy_aware_get, proxy_aware_service_post
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.identity import to_checksum_address
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get

EIP1967_IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
EIP1967_ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
EIP1967_BEACON_SLOT = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
EIP1822_PROXIABLE_SLOT = "0xc5f16f0fcc639fa48a6947836d9850f504798523bf8c9a3a87d5876cf622bcf7"
ZEPPELINOS_IMPL_SLOT = "0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f8c3"
ZEPPELINOS_ADMIN_SLOT = "0x10d6a54a4754c8869d6886b5f5d7fbfa5b4522237ea5c60d11a4e7a1a47908f9"

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64
MIN_SAFE_TIMELOCK_SEC = 172_800  # 48 hours


def _extract_slot_address(slot_hex: str | None) -> str | None:
    if not slot_hex or not slot_hex.startswith("0x"):
        return None
    stripped = slot_hex[2:].zfill(64)
    addr_hex = stripped[-40:]
    if addr_hex == "0" * 40:
        return None
    return to_checksum_address("0x" + addr_hex)


def detect_rebasing_or_fot_traits(source_or_abi: str) -> str:
    """Inspect verified Solidity source/ABI for rebasing or fee-on-transfer mechanics (Gate V2.4)."""
    if not source_or_abi:
        return "unknown"
    lower = source_or_abi.lower()
    rebasing_markers = ("getsharesbypooledeth", "sharesof(", "getpooledethbyshares", "function rebase(")
    fot_markers = ("_taxfee", "transferfee", "_takefee", "feesonbuy", "feesonsell", "reflectionfromtoken")
    is_rebasing = any(m in lower for m in rebasing_markers)
    is_fot = any(m in lower for m in fot_markers)
    if is_rebasing and is_fot:
        return "rebasing_and_fee_on_transfer"
    if is_rebasing:
        return "rebasing"
    if is_fot:
        return "fee_on_transfer"
    return "standard_erc20"


async def _check_etherscan_v2(numeric_chain: int, address: str) -> dict[str, Any]:
    """Check verified source, compiler version, and mechanics via Etherscan v2 (proxy-aware, redacts key)."""
    if is_sandbox_mode():
        res = await proxy_aware_service_post(
            "/deterministic/etherscan",
            {"chain_id": numeric_chain, "address": address},
            timeout_s=15.0,
        )
        if res.get("status") == "VERIFIED" and isinstance(res.get("data"), dict):
            return dict(res["data"])
        return {
            "verified": False,
            "status": str(res.get("failure_reason") or "proxy_unverified"),
            "contract_name": None,
            "compiler_version": None,
            "source_tree_sha256": None,
            "token_mechanics_trait": "unknown",
        }

    load_local_env()
    api_key = os.getenv("ETHERSCAN_API_KEY", "").strip()
    if not api_key:
        return {
            "verified": False,
            "status": "no_key",
            "contract_name": None,
            "compiler_version": None,
            "source_tree_sha256": None,
            "token_mechanics_trait": "unknown",
        }
    try:
        resp = await safe_http_get(
            "https://api.etherscan.io/v2/api",
            allow_hosts={"api.etherscan.io"},
            params={
                "chainid": str(numeric_chain),
                "module": "contract",
                "action": "getsourcecode",
                "address": address,
                "apikey": api_key,
            },
            timeout_s=15.0,
        )
        if resp.status_code != 200:
            return {
                "verified": False,
                "status": f"http_{resp.status_code}",
                "contract_name": None,
                "compiler_version": None,
                "source_tree_sha256": None,
                "token_mechanics_trait": "unknown",
            }
        data = resp.json()
        res = data.get("result")
        if isinstance(res, list) and res and isinstance(res[0], dict):
            cname = res[0].get("ContractName") or ""
            src = res[0].get("SourceCode") or ""
            abi = res[0].get("ABI") or ""
            comp = res[0].get("CompilerVersion") or None
            if cname and src:
                return {
                    "verified": True,
                    "status": "verified",
                    "contract_name": cname,
                    "compiler_version": comp,
                    "source_tree_sha256": hashlib.sha256(src.encode("utf-8", errors="replace")).hexdigest(),
                    "token_mechanics_trait": detect_rebasing_or_fot_traits(f"{src}\n{abi}"),
                }
            return {
                "verified": False,
                "status": "unverified",
                "contract_name": None,
                "compiler_version": None,
                "source_tree_sha256": None,
                "token_mechanics_trait": "unknown",
            }
        return {
            "verified": False,
            "status": f"api_status_{data.get('status')}",
            "contract_name": None,
            "compiler_version": None,
            "source_tree_sha256": None,
            "token_mechanics_trait": "unknown",
        }
    except Exception as exc:
        return {
            "verified": False,
            "status": f"error:{type(exc).__name__}",
            "contract_name": None,
            "compiler_version": None,
            "source_tree_sha256": None,
            "token_mechanics_trait": "unknown",
        }


async def _check_safe_multisig(safe_chain_slug: str, admin_addr: str) -> dict[str, Any] | None:
    """Query Safe Transaction Service API (owners, threshold, modules, pending queue) with proxy support."""
    admin_addr = to_checksum_address(admin_addr)
    if is_sandbox_mode():
        res = await proxy_aware_service_post(
            "/deterministic/safe",
            {"safe_chain_slug": safe_chain_slug, "address": admin_addr},
            timeout_s=12.0,
        )
        if res.get("status") == "VERIFIED" and isinstance(res.get("data"), dict):
            return dict(res["data"])
        return None

    load_local_env()
    safe_key = os.getenv("SAFE_API_KEY", "").strip()
    headers = {"Accept": "application/json"}
    if safe_key:
        headers["Authorization"] = f"Bearer {safe_key}"
    endpoints = [
        (f"https://api.safe.global/tx-service/{safe_chain_slug}/api/v1/safes/{admin_addr}", "api.safe.global"),
        (
            f"https://safe-transaction-mainnet.safe.global/api/v1/safes/{admin_addr}",
            "safe-transaction-mainnet.safe.global",
        ),
    ]
    for base_url, host in endpoints:
        if safe_chain_slug != "eth" and "mainnet" in host:
            continue
        try:
            resp = await safe_http_get(f"{base_url}/", allow_hosts={host}, headers=headers, timeout_s=10.0)
            if resp.status_code == 200:
                info = resp.json()
                if "owners" in info and "threshold" in info:
                    pending_count: int | None = None
                    try:
                        q_resp = await safe_http_get(
                            f"{base_url}/multisig-transactions/",
                            allow_hosts={host},
                            headers=headers,
                            params={"executed": "false", "limit": "10"},
                            timeout_s=8.0,
                        )
                        if q_resp.status_code == 200:
                            q_data = q_resp.json()
                            pending_count = int(q_data.get("count", len(q_data.get("results") or [])))
                    except Exception:
                        pending_count = None
                    return {
                        "owners_count": len(info.get("owners", [])),
                        "threshold": int(info.get("threshold", 0)),
                        "modules_count": len(info.get("modules", []) or []),
                        "pending_tx_count": pending_count,
                        "source": "safe_tx_service_api",
                    }
            elif resp.status_code == 404:
                return None
        except Exception:
            continue
    return None


async def run_evm_proxy_admin_audit(entry: ProtocolEntry) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Audit EVM decimals(), EIP-1967/1822/2535/ZeppelinOS proxies, owner/paused/timelock, Safe, and source."""
    target_chain = entry.chain_id
    target_addr = entry.token_address
    if entry.proxy_contracts:
        target_chain = entry.proxy_contracts[0].chain_id
        target_addr = entry.proxy_contracts[0].address

    asset = entry.to_canonical_asset()
    if not target_chain.startswith("eip155:"):
        payload = json.dumps({"skipped": True, "chain_id": target_chain}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "evm_proxy_admin_audit.py", "n/a")
        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="evm_proxy_admin_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id="evm_rpc_skipped",
            block_or_bar_ts="non-evm-chain",
            status=EvidenceStatus.UNVERIFIED,
            failure_reason=f"Protocol primary/proxy chain {target_chain} is not EVM",
            raw_payload_sha256=psha,
        )
        return receipt, []

    try:
        candidates, numeric_chain, safe_slug = rpc_candidates_for(target_chain)
        rpc_url, rpc_host, blk_resp = await pick_working_evm_rpc(
            target_chain,
            candidates=candidates,
            expected_chain_id=numeric_chain,
        )
        direct_url = None if is_sandbox_mode() else rpc_url
        blk = blk_resp["result"]
        block_hex = blk["number"]
        block_num = int(block_hex, 16)
        block_hash = blk["hash"]

        live_decimals: int | None = None
        if entry.chain_id == target_chain and entry.token_address.startswith("0x"):
            dec_resp = await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": entry.token_address, "data": DECIMALS_SELECTOR}, block_hex],
            )
            dec_hex = dec_resp.get("result")
            if dec_hex and dec_hex != "0x":
                live_decimals = int(dec_hex, 16)

        impl_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, EIP1967_IMPL_SLOT, block_hex],
            )
        ).get("result")
        admin_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, EIP1967_ADMIN_SLOT, block_hex],
            )
        ).get("result")
        beacon_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, EIP1967_BEACON_SLOT, block_hex],
            )
        ).get("result")
        uups_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, EIP1822_PROXIABLE_SLOT, block_hex],
            )
        ).get("result")
        zos_impl_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, ZEPPELINOS_IMPL_SLOT, block_hex],
            )
        ).get("result")
        zos_admin_raw = (
            await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_getStorageAt",
                params=[target_addr, ZEPPELINOS_ADMIN_SLOT, block_hex],
            )
        ).get("result")

        impl_addr = (
            _extract_slot_address(impl_raw)
            or _extract_slot_address(uups_raw)
            or _extract_slot_address(zos_impl_raw)
        )
        admin_addr = _extract_slot_address(admin_raw) or _extract_slot_address(zos_admin_raw)
        beacon_addr = _extract_slot_address(beacon_raw)

        # EIP-2535 Diamond `facets()` check
        diamond_facet_count: int | None = None
        if not impl_addr and not beacon_addr:
            try:
                facets_resp = await evm_rpc_call(
                    chain_id=target_chain,
                    rpc_url=direct_url,
                    method="eth_call",
                    params=[{"to": target_addr, "data": DIAMOND_FACETS_SELECTOR}, block_hex],
                )
                diamond_facet_count = decode_diamond_facet_count(facets_resp.get("result"))
            except Exception:
                diamond_facet_count = None

        proxy_standard = (
            "eip1967"
            if _extract_slot_address(impl_raw)
            else "eip1822"
            if _extract_slot_address(uups_raw)
            else "zeppelinos_legacy"
            if _extract_slot_address(zos_impl_raw)
            else "beacon"
            if beacon_addr
            else "eip2535_diamond"
            if diamond_facet_count
            else "none"
        )

        # OZ owner(), paused(), and Timelock getMinDelay() checks
        contract_owner: str | None = None
        is_paused: bool | None = None
        timelock_delay_sec: int | None = None
        try:
            own_resp = await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": target_addr, "data": OWNER_SELECTOR}, block_hex],
            )
            contract_owner = decode_abi_address(own_resp.get("result"))
        except Exception:
            contract_owner = None

        try:
            paused_resp = await evm_rpc_call(
                chain_id=target_chain,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": target_addr, "data": PAUSED_SELECTOR}, block_hex],
            )
            is_paused = decode_abi_bool(paused_resp.get("result"))
        except Exception:
            is_paused = None

        controller_addr = admin_addr or contract_owner
        for probe_addr in [a for a in (admin_addr, contract_owner, target_addr) if a]:
            try:
                tl_resp = await evm_rpc_call(
                    chain_id=target_chain,
                    rpc_url=direct_url,
                    method="eth_call",
                    params=[{"to": probe_addr, "data": GET_MIN_DELAY_SELECTOR}, block_hex],
                )
                delay = decode_abi_uint256(tl_resp.get("result"))
                if delay is not None and delay <= 365 * 86400:
                    timelock_delay_sec = delay
                    break
            except Exception:
                continue

        # On-chain runtime codehash on active implementation (or target contract)
        check_addr = impl_addr or target_addr
        onchain_codehash: str | None = None
        admin_is_contract: bool | None = None
        try:
            code_hex = (
                await evm_rpc_call(
                    chain_id=target_chain,
                    rpc_url=direct_url,
                    method="eth_getCode",
                    params=[check_addr, block_hex],
                )
            ).get("result")
            if isinstance(code_hex, str) and code_hex.startswith("0x") and len(code_hex) > 2:
                onchain_codehash = keccak256_hex(bytes.fromhex(code_hex[2:]))
        except Exception:
            onchain_codehash = None

        if controller_addr:
            try:
                ctl_code = (
                    await evm_rpc_call(
                        chain_id=target_chain,
                        rpc_url=direct_url,
                        method="eth_getCode",
                        params=[controller_addr, block_hex],
                    )
                ).get("result")
                admin_is_contract = isinstance(ctl_code, str) and len(ctl_code) > 2
            except Exception:
                admin_is_contract = None

        # Verify source on Sourcify v2 AND Etherscan API v2
        sourcify_verified = False
        sourcify_status = "unknown"
        try:
            sc_resp = await proxy_aware_get(
                f"https://sourcify.dev/server/v2/contract/{numeric_chain}/{check_addr}",
                allow_hosts={"sourcify.dev"},
                timeout_s=12.0,
            )
            if sc_resp.status_code == 200 and isinstance(sc_resp.data, dict):
                sourcify_status = str(sc_resp.data.get("match") or "verified")
                sourcify_verified = True
            else:
                sourcify_status = f"http_{sc_resp.status_code}"
        except Exception as exc:
            sourcify_status = f"error:{type(exc).__name__}"

        es_info = await _check_etherscan_v2(numeric_chain, check_addr)
        etherscan_verified = bool(es_info.get("verified"))
        etherscan_status = str(es_info.get("status") or "unknown")
        contract_name = es_info.get("contract_name")
        source_verified = sourcify_verified or etherscan_verified

        # Check Safe multisig via Safe API first, then deterministic on-chain RPC fallback
        safe_info: dict[str, Any] | None = None
        if controller_addr and admin_is_contract is not False:
            safe_info = await _check_safe_multisig(safe_slug, controller_addr)
            if safe_info is None:
                safe_info = await probe_safe_onchain_rpc(
                    chain_id=target_chain,
                    rpc_url=direct_url,
                    admin_addr=controller_addr,
                    block_hex=block_hex,
                )

        bundle = {
            "chain_id": target_chain,
            "block_number": block_num,
            "block_hash": block_hash,
            "target_address": target_addr,
            "live_decimals": live_decimals,
            "proxy_standard": proxy_standard,
            "diamond_facet_count": diamond_facet_count,
            "eip1967_implementation": impl_addr,
            "eip1967_admin": admin_addr,
            "eip1967_beacon": beacon_addr,
            "contract_owner": contract_owner,
            "admin_is_contract": admin_is_contract,
            "is_paused": is_paused,
            "timelock_delay_sec": timelock_delay_sec,
            "onchain_codehash": onchain_codehash,
            "sourcify_verified": sourcify_verified,
            "sourcify_status": sourcify_status,
            "etherscan_verified": etherscan_verified,
            "etherscan_status": etherscan_status,
            "contract_name": contract_name,
            "compiler_version": es_info.get("compiler_version"),
            "source_tree_sha256": es_info.get("source_tree_sha256"),
            "token_mechanics_trait": es_info.get("token_mechanics_trait", "unknown"),
            "safe_admin_multisig": safe_info,
        }
        payload = json.dumps(bundle, sort_keys=True).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "evm_proxy_admin_audit.py", str(block_num))

        metrics: dict[str, str] = {
            "block_number": str(block_num),
            "is_upgradeable_proxy": str(bool(impl_addr or beacon_addr or diamond_facet_count)).lower(),
            "proxy_standard": proxy_standard,
            "sourcify_verified": str(sourcify_verified).lower(),
            "etherscan_v2_verified": str(etherscan_verified).lower(),
            "source_verified_any": str(source_verified).lower(),
        }
        if live_decimals is not None:
            metrics["live_decimals"] = str(live_decimals)
        if impl_addr:
            metrics["eip1967_implementation"] = impl_addr
        if admin_addr:
            metrics["eip1967_admin"] = admin_addr
        if beacon_addr:
            metrics["eip1967_beacon"] = beacon_addr
        if diamond_facet_count is not None:
            metrics["diamond_facet_count"] = str(diamond_facet_count)
        if contract_owner:
            metrics["contract_owner"] = contract_owner
        if is_paused is not None:
            metrics["is_paused"] = str(is_paused).lower()
        if timelock_delay_sec is not None:
            metrics["timelock_delay_sec"] = str(timelock_delay_sec)
        if onchain_codehash:
            metrics["onchain_codehash"] = onchain_codehash
        if contract_name:
            metrics["contract_name"] = str(contract_name)
        if es_info.get("token_mechanics_trait") and es_info["token_mechanics_trait"] != "unknown":
            metrics["token_mechanics_trait"] = str(es_info["token_mechanics_trait"])
        if safe_info:
            metrics["safe_threshold"] = str(safe_info["threshold"])
            metrics["safe_owners_count"] = str(safe_info["owners_count"])
            metrics["safe_modules_count"] = str(safe_info["modules_count"])
            if safe_info.get("pending_tx_count") is not None:
                metrics["safe_pending_txs"] = str(safe_info["pending_tx_count"])

        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=entry.to_canonical_asset(decimals_override=live_decimals),
            verifier_name="evm_proxy_admin_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"evm_jsonrpc:{rpc_host}+sourcify_v2+etherscan_v2",
            block_or_bar_ts=f"{block_num}:{block_hash[:14]}",
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            replay_command=f"cast storage --block {block_num} {target_addr} {EIP1967_IMPL_SLOT}",
            extracted_metrics=metrics,
            metadata=bundle,
        )

        discrepancies: list[DiscrepancyRecord] = []
        if impl_addr or beacon_addr or diamond_facet_count:
            sev = DiscrepancySeverity.HIGH if not source_verified else DiscrepancySeverity.MEDIUM
            st = DiscrepancyStatus.CONTRADICTION if not source_verified else DiscrepancyStatus.WARN
            flag = "UNVERIFIED_CUSTOM_PROXY" if not source_verified else "UPGRADEABLE_PROXY_DETECTED"
            safe_str = f" safe={safe_info['threshold']}/{safe_info['owners_count']}" if safe_info else ""
            tl_str = f" timelock={timelock_delay_sec}s" if timelock_delay_sec is not None else ""
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-proxy",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="Core contract is immutable and source-verified on-chain.",
                    verified_reality=(
                        f"{flag}: {target_addr} ({proxy_standard}) delegates to impl={impl_addr or 'none'} "
                        f"admin={admin_addr or contract_owner or 'none'}{safe_str}{tl_str} "
                        f"(sourcify={sourcify_status}, etherscan_v2={etherscan_status}, contract={contract_name or 'unknown'}) "
                        f"at block {block_num} [{rid}]."
                    ),
                    status=st,
                    severity=sev,
                    receipt_ids=[rid],
                )
            )
            if admin_is_contract is False and controller_addr:
                discrepancies.append(
                    DiscrepancyRecord(
                        discrepancy_id=f"DISC-{entry.slug}-eoa-admin",
                        protocol_slug=entry.slug,
                        domain="admin_proxy",
                        narrative_claim="Upgrade authority is protected by a multi-signature or governance timelock.",
                        verified_reality=(
                            f"EOA_PROXY_ADMIN: Controller {controller_addr} has empty bytecode (EOA) on an "
                            f"upgradeable {proxy_standard} contract at block {block_num} [{rid}]."
                        ),
                        status=DiscrepancyStatus.CONTRADICTION,
                        severity=DiscrepancySeverity.CRITICAL,
                        receipt_ids=[rid],
                    )
                )

        if timelock_delay_sec is not None and timelock_delay_sec < MIN_SAFE_TIMELOCK_SEC:
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-short-timelock",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="Governance upgrades enforce at least a 48-hour timelock delay.",
                    verified_reality=(
                        f"SHORT_TIMELOCK_DELAY: getMinDelay() returned {timelock_delay_sec}s (< 172800s / 48h) "
                        f"at block {block_num} [{rid}]."
                    ),
                    status=DiscrepancyStatus.CONTRADICTION,
                    severity=DiscrepancySeverity.HIGH,
                    receipt_ids=[rid],
                )
            )

        if safe_info and int(safe_info.get("threshold", 0)) < 3:
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-low-safe-threshold",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="Admin multisig requires >= 3 independent signers.",
                    verified_reality=(
                        f"LOW_SAFE_THRESHOLD: Safe multisig threshold is {safe_info['threshold']}/{safe_info['owners_count']} "
                        f"(modules={safe_info['modules_count']}) at block {block_num} [{rid}]."
                    ),
                    status=DiscrepancyStatus.CONTRADICTION,
                    severity=DiscrepancySeverity.HIGH,
                    receipt_ids=[rid],
                )
            )

        if safe_info and (safe_info.get("pending_tx_count") or 0) > 0:
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-safe-pending-tx",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="No unexecuted admin upgrade transactions are queued in Safe.",
                    verified_reality=(
                        f"SAFE_PENDING_TX_QUEUE: {safe_info['pending_tx_count']} unexecuted multisig transactions "
                        f"queued on Safe {controller_addr} [{rid}]."
                    ),
                    status=DiscrepancyStatus.WARN,
                    severity=DiscrepancySeverity.HIGH,
                    receipt_ids=[rid],
                )
            )

        if is_paused is True:
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-paused",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="Protocol contract is live and unpaused.",
                    verified_reality=f"CONTRACT_PAUSED: paused() returned true at block {block_num} [{rid}].",
                    status=DiscrepancyStatus.CONTRADICTION,
                    severity=DiscrepancySeverity.CRITICAL,
                    receipt_ids=[rid],
                )
            )

        return receipt, discrepancies

    except Exception as exc:
        payload = json.dumps({"error": str(exc), "target": target_addr}).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "evm_proxy_admin_audit.py", "error")
        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="evm_proxy_admin_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id="evm_jsonrpc:error",
            block_or_bar_ts="unverified-rpc-error",
            status=EvidenceStatus.UNVERIFIED,
            failure_reason=f"EVM RPC call failed: {type(exc).__name__}: {exc}",
            raw_payload_sha256=psha,
        )
        return receipt, []
