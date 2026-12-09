"""Deterministic EVM proxy/admin/decimals/Etherscan-v2/Safe verifier (Gates V1.2, V2.1, V2.2)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..llm import load_local_env
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.identity import to_checksum_address
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get, safe_http_post

EIP1967_IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
EIP1967_ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
EIP1967_BEACON_SLOT = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
EIP1822_PROXIABLE_SLOT = "0xc5f16f0fcc639fa48a6947836d9850f504798523bf8c9a3a87d5876cf622bcf7"
ZEPPELINOS_IMPL_SLOT = "0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f8c3"
ZEPPELINOS_ADMIN_SLOT = "0x10d6a54a4754c8869d6886b5f5d7fbfa5b4522237ea5c60d11a4e7a1a47908f9"
DECIMALS_SELECTOR = "0x313ce567"

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


def _rpc_candidates_for(chain_id: str) -> tuple[list[str], int, str]:
    load_local_env()
    if chain_id == "eip155:1":
        primary = os.getenv("ALCHEMY_ETH_RPC_URL")
        urls = [u for u in (primary, "https://ethereum-rpc.publicnode.com") if u]
        return urls, 1, "eth"
    if chain_id == "eip155:42161":
        primary = os.getenv("ALCHEMY_ARB_RPC_URL")
        urls = [u for u in (primary, "https://arbitrum-one-rpc.publicnode.com") if u]
        return urls, 42161, "arb1"
    if chain_id == "eip155:10":
        primary = os.getenv("ALCHEMY_OP_RPC_URL")
        urls = [u for u in (primary, "https://optimism-rpc.publicnode.com") if u]
        return urls, 10, "oeth"
    if chain_id == "eip155:8453":
        primary = os.getenv("ALCHEMY_BASE_RPC_URL")
        urls = [u for u in (primary, "https://base-rpc.publicnode.com") if u]
        return urls, 8453, "base"
    raise ValueError(f"Unsupported EVM chain_id: {chain_id}")


def _extract_slot_address(slot_hex: str | None) -> str | None:
    if not slot_hex or not slot_hex.startswith("0x"):
        return None
    stripped = slot_hex[2:].zfill(64)
    addr_hex = stripped[-40:]
    if addr_hex == "0" * 40:
        return None
    return to_checksum_address("0x" + addr_hex)


async def _rpc_call(rpc_url: str, method: str, params: list[Any]) -> dict[str, Any]:
    host = (urlparse(rpc_url).hostname or "").lower()
    resp = await safe_http_post(
        rpc_url,
        allow_hosts={host},
        json_body={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
    )
    resp.raise_for_status()
    return resp.json()


async def _pick_working_rpc(
    candidates: list[str],
    *,
    expected_chain_id: int | None = None,
) -> tuple[str, dict[str, Any]]:
    last_err: Exception | None = None
    for url in candidates:
        try:
            if expected_chain_id is not None:
                cid_resp = await _rpc_call(url, "eth_chainId", [])
                cid_hex = cid_resp.get("result")
                if not isinstance(cid_hex, str) or int(cid_hex, 16) != expected_chain_id:
                    raise ValueError(
                        f"RPC {url} returned eth_chainId={cid_hex!r}, expected {expected_chain_id}"
                    )
            blk_resp = await _rpc_call(url, "eth_getBlockByNumber", ["latest", False])
            if blk_resp.get("result"):
                return url, blk_resp
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"All EVM RPC endpoints failed: {last_err}")


async def _check_etherscan_v2(numeric_chain: int, address: str) -> tuple[bool, str, str | None]:
    """Check verified contract source via Etherscan API v2 (redacts API key from all outputs)."""
    api_key = os.getenv("ETHERSCAN_API_KEY", "").strip()
    if not api_key:
        return False, "no_key", None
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
            return False, f"http_{resp.status_code}", None
        data = resp.json()
        res = data.get("result")
        if isinstance(res, list) and res and isinstance(res[0], dict):
            cname = res[0].get("ContractName") or ""
            src = res[0].get("SourceCode") or ""
            if cname and src:
                return True, "verified", cname
            return False, "unverified", None
        return False, f"api_status_{data.get('status')}", None
    except Exception as exc:
        return False, f"error:{type(exc).__name__}", None


async def _check_safe_multisig(safe_chain_slug: str, admin_addr: str) -> dict[str, Any] | None:
    """Query Safe Transaction Service API (requires EIP-55 checksummed address)."""
    admin_addr = to_checksum_address(admin_addr)
    safe_key = os.getenv("SAFE_API_KEY", "").strip()
    headers = {"Accept": "application/json"}
    if safe_key:
        headers["Authorization"] = f"Bearer {safe_key}"
    # Try official unified Safe API gateway first (requires JWT API key), then legacy fallback
    endpoints = [
        (f"https://api.safe.global/tx-service/{safe_chain_slug}/api/v1/safes/{admin_addr}/", "api.safe.global"),
        (f"https://safe-transaction-mainnet.safe.global/api/v1/safes/{admin_addr}/", "safe-transaction-mainnet.safe.global"),
    ]
    for url, host in endpoints:
        if safe_chain_slug != "eth" and "mainnet" in host:
            continue
        try:
            resp = await safe_http_get(url, allow_hosts={host}, headers=headers, timeout_s=10.0)
            if resp.status_code == 200:
                info = resp.json()
                if "owners" in info and "threshold" in info:
                    return {
                        "owners_count": len(info.get("owners", [])),
                        "threshold": int(info.get("threshold", 0)),
                        "modules_count": len(info.get("modules", []) or []),
                    }
            elif resp.status_code == 404:
                return None
        except Exception:
            continue
    return None


async def run_evm_proxy_admin_audit(entry: ProtocolEntry) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Audit live EVM decimals(), proxy slots (EIP-1967/1822/ZeppelinOS), Sourcify/Etherscan v2, and Safe admin."""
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

    candidates, numeric_chain, safe_slug = _rpc_candidates_for(target_chain)
    try:
        rpc_url, blk_resp = await _pick_working_rpc(candidates, expected_chain_id=numeric_chain)
        rpc_host = (urlparse(rpc_url).hostname or "evm-rpc").lower()
        blk = blk_resp["result"]
        block_hex = blk["number"]
        block_num = int(block_hex, 16)
        block_hash = blk["hash"]

        live_decimals: int | None = None
        if entry.chain_id == target_chain and entry.token_address.startswith("0x"):
            dec_resp = await _rpc_call(
                rpc_url,
                "eth_call",
                [{"to": entry.token_address, "data": DECIMALS_SELECTOR}, block_hex],
            )
            dec_hex = dec_resp.get("result")
            if dec_hex and dec_hex != "0x":
                live_decimals = int(dec_hex, 16)

        impl_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, EIP1967_IMPL_SLOT, block_hex])).get("result")
        admin_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, EIP1967_ADMIN_SLOT, block_hex])).get("result")
        beacon_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, EIP1967_BEACON_SLOT, block_hex])).get("result")
        uups_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, EIP1822_PROXIABLE_SLOT, block_hex])).get("result")
        zos_impl_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, ZEPPELINOS_IMPL_SLOT, block_hex])).get("result")
        zos_admin_raw = (await _rpc_call(rpc_url, "eth_getStorageAt", [target_addr, ZEPPELINOS_ADMIN_SLOT, block_hex])).get("result")

        impl_addr = (
            _extract_slot_address(impl_raw)
            or _extract_slot_address(uups_raw)
            or _extract_slot_address(zos_impl_raw)
        )
        admin_addr = _extract_slot_address(admin_raw) or _extract_slot_address(zos_admin_raw)
        beacon_addr = _extract_slot_address(beacon_raw)
        proxy_standard = (
            "eip1967"
            if _extract_slot_address(impl_raw)
            else "eip1822"
            if _extract_slot_address(uups_raw)
            else "zeppelinos_legacy"
            if _extract_slot_address(zos_impl_raw)
            else "beacon"
            if beacon_addr
            else "none"
        )

        # Verify source on Sourcify v2 AND Etherscan API v2
        check_addr = impl_addr or target_addr
        sourcify_verified = False
        sourcify_status = "unknown"
        try:
            sc_resp = await safe_http_get(
                f"https://sourcify.dev/server/v2/contract/{numeric_chain}/{check_addr}",
                allow_hosts={"sourcify.dev"},
                timeout_s=12.0,
            )
            if sc_resp.status_code == 200:
                sc_json = sc_resp.json()
                sourcify_status = str(sc_json.get("match") or "verified")
                sourcify_verified = True
            else:
                sourcify_status = f"http_{sc_resp.status_code}"
        except Exception as exc:
            sourcify_status = f"error:{type(exc).__name__}"

        etherscan_verified, etherscan_status, contract_name = await _check_etherscan_v2(numeric_chain, check_addr)
        source_verified = sourcify_verified or etherscan_verified

        safe_info = await _check_safe_multisig(safe_slug, admin_addr) if admin_addr else None

        bundle = {
            "chain_id": target_chain,
            "block_number": block_num,
            "block_hash": block_hash,
            "target_address": target_addr,
            "live_decimals": live_decimals,
            "proxy_standard": proxy_standard,
            "eip1967_implementation": impl_addr,
            "eip1967_admin": admin_addr,
            "eip1967_beacon": beacon_addr,
            "sourcify_verified": sourcify_verified,
            "sourcify_status": sourcify_status,
            "etherscan_verified": etherscan_verified,
            "etherscan_status": etherscan_status,
            "contract_name": contract_name,
            "safe_admin_multisig": safe_info,
        }
        payload = json.dumps(bundle, sort_keys=True).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "evm_proxy_admin_audit.py", str(block_num))

        metrics: dict[str, str] = {
            "block_number": str(block_num),
            "is_upgradeable_proxy": str(bool(impl_addr or beacon_addr)).lower(),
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
        if contract_name:
            metrics["contract_name"] = contract_name
        if safe_info:
            metrics["safe_threshold"] = str(safe_info["threshold"])
            metrics["safe_owners_count"] = str(safe_info["owners_count"])
            metrics["safe_modules_count"] = str(safe_info["modules_count"])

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
        if impl_addr or beacon_addr:
            sev = DiscrepancySeverity.HIGH if not source_verified else DiscrepancySeverity.MEDIUM
            st = DiscrepancyStatus.CONTRADICTION if not source_verified else DiscrepancyStatus.WARN
            flag = "UNVERIFIED_CUSTOM_PROXY" if not source_verified else "UPGRADEABLE_PROXY_DETECTED"
            safe_str = f" safe={safe_info['threshold']}/{safe_info['owners_count']}" if safe_info else ""
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-proxy",
                    protocol_slug=entry.slug,
                    domain="admin_proxy",
                    narrative_claim="Core contract is immutable and source-verified on-chain.",
                    verified_reality=(
                        f"{flag}: {target_addr} ({proxy_standard}) delegates to impl={impl_addr or 'none'} "
                        f"admin={admin_addr or 'none'}{safe_str} (sourcify={sourcify_status}, "
                        f"etherscan_v2={etherscan_status}, contract={contract_name or 'unknown'}) "
                        f"at block {block_num} [{rid}]."
                    ),
                    status=st,
                    severity=sev,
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
