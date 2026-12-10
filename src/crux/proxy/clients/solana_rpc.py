"""Read-only Solana JSON-RPC client helpers including SPL Token-2022 & BPF Loader v3 upgrade authority (Gate V2.4)."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

from ...llm import load_local_env
from .transport import is_sandbox_mode, proxy_aware_rpc

BPF_LOADER_UPGRADEABLE_PROGRAM = "BPFLoaderUpgradeab1e11111111111111111111111"


def get_solana_rpc_candidates() -> list[tuple[str | None, str]]:
    """Return ordered (direct_url_or_None_in_sandbox, sanitized_host_label) candidates."""
    if is_sandbox_mode():
        return [(None, "data-proxy")]
    load_local_env()
    primary = os.getenv("HELIUS_SOLANA_RPC_URL", "").strip()
    fallback = "https://api.mainnet-beta.solana.com"
    urls: list[str] = []
    if primary:
        urls.append(primary)
    if fallback not in urls:
        urls.append(fallback)
    return [(u, (urlparse(u).hostname or "solana-rpc").lower()) for u in urls]


def get_solana_rpc_url() -> tuple[str | None, str]:
    """Return primary (direct_url_or_None_in_sandbox, sanitized_host_label)."""
    return get_solana_rpc_candidates()[0]


async def _solana_rpc_with_fallback(method: str, params: list[Any]) -> tuple[dict[str, Any], str]:
    last_err: Exception | None = None
    for direct_url, host in get_solana_rpc_candidates():
        try:
            data = await proxy_aware_rpc(
                chain_id="solana:mainnet-beta",
                method=method,
                params=params,
                direct_url=direct_url,
            )
            if isinstance(data, dict) and data.get("error"):
                last_err = RuntimeError(f"Solana RPC {host} JSON-RPC error: {data['error']}")
                continue
            return data, host
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"All Solana RPC endpoints failed for {method}: {last_err}")


async def solana_get_account_info_parsed(address: str) -> tuple[dict[str, Any], str]:
    """Call Solana `getAccountInfo` with `jsonParsed` encoding (proxy-aware with fallback)."""
    return await _solana_rpc_with_fallback("getAccountInfo", [address, {"encoding": "jsonParsed"}])


async def inspect_bpf_loader_v3_upgrade_authority(program_id: str) -> dict[str, Any]:
    """Inspect a Solana BPF Loader v3 upgradeable program -> ProgramData -> upgrade authority."""
    prog_resp, _ = await solana_get_account_info_parsed(program_id)
    val = (prog_resp.get("result") or {}).get("value") or {}
    owner = val.get("owner", "")
    parsed = (val.get("data") or {}).get("parsed") or {}
    info = parsed.get("info") or {}
    program_data_addr = info.get("programData")

    if not owner or owner != BPF_LOADER_UPGRADEABLE_PROGRAM or not program_data_addr:
        return {
            "program_id": program_id,
            "is_upgradeable_loader_v3": owner == BPF_LOADER_UPGRADEABLE_PROGRAM,
            "program_data_address": program_data_addr,
            "upgrade_authority": None,
            "upgrade_authority_active": False,
            "immutable": bool(owner) and owner != BPF_LOADER_UPGRADEABLE_PROGRAM,
            "last_deploy_slot": None,
        }

    pd_resp, _ = await solana_get_account_info_parsed(program_data_addr)
    pd_val = (pd_resp.get("result") or {}).get("value") or {}
    pd_info = ((pd_val.get("data") or {}).get("parsed") or {}).get("info") or {}
    authority = pd_info.get("authority")
    return {
        "program_id": program_id,
        "is_upgradeable_loader_v3": True,
        "program_data_address": program_data_addr,
        "upgrade_authority": authority,
        "upgrade_authority_active": bool(authority),
        "immutable": authority is None,
        "last_deploy_slot": pd_info.get("slot"),
    }


async def solana_get_token_supply(mint_address: str) -> tuple[int, int] | None:
    """Return (raw_amount_int, decimals) for an SPL/Token-2022 mint."""
    data, _ = await _solana_rpc_with_fallback("getTokenSupply", [mint_address])
    val = (data.get("result") or {}).get("value") or {}
    raw_amt = val.get("amount")
    dec = val.get("decimals")
    if raw_amt is None or dec is None:
        return None
    return int(raw_amt), int(dec)
