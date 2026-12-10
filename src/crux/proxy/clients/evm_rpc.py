"""Read-only EVM JSON-RPC client helpers with Keccak-256 codehash & ABI decoding (Gates V2.1, V2.2)."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

from Crypto.Hash import keccak

from ...llm import load_local_env
from ...schemas.identity import to_checksum_address
from .transport import is_sandbox_mode, proxy_aware_rpc

DECIMALS_SELECTOR = "0x313ce567"
TOTAL_SUPPLY_SELECTOR = "0x18160ddd"
BALANCE_OF_SELECTOR = "0x70a08231"
OWNER_SELECTOR = "0x8da5cb5b"
PAUSED_SELECTOR = "0x5c975abb"
GET_MIN_DELAY_SELECTOR = "0xf27a0c92"
DIAMOND_FACETS_SELECTOR = "0x7a0ed627"
SAFE_GET_THRESHOLD_SELECTOR = "0xe75235b8"
SAFE_GET_OWNERS_SELECTOR = "0xa0e67e2b"
SAFE_SENTINEL_MODULES = "0000000000000000000000000000000000000000000000000000000000000001"
# getModulesPaginated(address start = 0x1, uint256 pageSize = 10)
SAFE_GET_MODULES_PAGINATED_CALLDATA = (
    "0xcc2f8452"
    + SAFE_SENTINEL_MODULES
    + "000000000000000000000000000000000000000000000000000000000000000a"
)


def rpc_candidates_for(chain_id: str) -> tuple[list[str], int, str]:
    """Return (rpc_urls, numeric_chain_id, safe_api_slug) for supported EVM chains."""
    if not is_sandbox_mode():
        load_local_env()
    if chain_id == "eip155:1":
        primary = "" if is_sandbox_mode() else os.getenv("ALCHEMY_ETH_RPC_URL", "")
        urls = [u for u in (primary, "https://ethereum-rpc.publicnode.com") if u]
        return urls, 1, "eth"
    if chain_id == "eip155:42161":
        primary = "" if is_sandbox_mode() else os.getenv("ALCHEMY_ARB_RPC_URL", "")
        urls = [u for u in (primary, "https://arbitrum-one-rpc.publicnode.com") if u]
        return urls, 42161, "arb1"
    if chain_id == "eip155:10":
        primary = "" if is_sandbox_mode() else os.getenv("ALCHEMY_OP_RPC_URL", "")
        urls = [u for u in (primary, "https://optimism-rpc.publicnode.com") if u]
        return urls, 10, "oeth"
    if chain_id == "eip155:8453":
        primary = "" if is_sandbox_mode() else os.getenv("ALCHEMY_BASE_RPC_URL", "")
        urls = [u for u in (primary, "https://base-rpc.publicnode.com") if u]
        return urls, 8453, "base"
    raise ValueError(f"Unsupported EVM chain_id: {chain_id}")


def keccak256_hex(raw: bytes) -> str:
    h = keccak.new(digest_bits=256)
    h.update(raw)
    return "0x" + h.hexdigest()


def decode_abi_address(raw_hex: str | None) -> str | None:
    if not raw_hex or not raw_hex.startswith("0x"):
        return None
    body = raw_hex[2:]
    if len(body) < 64:
        return None
    word = body[:64]
    if word[:24] != "0" * 24:
        return None
    addr_hex = word[24:]
    if addr_hex == "0" * 40:
        return None
    return to_checksum_address("0x" + addr_hex)


def decode_abi_uint256(raw_hex: str | None) -> int | None:
    if not raw_hex or not raw_hex.startswith("0x") or len(raw_hex) < 66:
        return None
    try:
        return int(raw_hex[2:66], 16)
    except ValueError:
        return None


def decode_abi_bool(raw_hex: str | None) -> bool | None:
    val = decode_abi_uint256(raw_hex)
    if val in (0, 1):
        return bool(val)
    return None


def decode_abi_address_array(raw_hex: str | None) -> list[str] | None:
    """Decode ABI-encoded `address[]` (or first `address[]` element of a tuple like getModulesPaginated)."""
    if not raw_hex or not raw_hex.startswith("0x"):
        return None
    body = raw_hex[2:]
    if len(body) < 128 or len(body) % 64 != 0:
        return None
    try:
        offset_bytes = int(body[0:64], 16)
        offset_hex = offset_bytes * 2
        if offset_hex + 64 > len(body):
            return None
        length = int(body[offset_hex : offset_hex + 64], 16)
        if length > 256:
            return None
        addrs: list[str] = []
        cursor = offset_hex + 64
        for _ in range(length):
            if cursor + 64 > len(body):
                return None
            word = body[cursor : cursor + 64]
            if word[:24] != "0" * 24:
                return None
            addrs.append(to_checksum_address("0x" + word[24:]))
            cursor += 64
        return addrs
    except ValueError:
        return None


def decode_diamond_facet_count(raw_hex: str | None) -> int | None:
    """Decode length of EIP-2535 `facets()` return value `Facet[]` = `(address, bytes4[])[]`."""
    if not raw_hex or not raw_hex.startswith("0x"):
        return None
    body = raw_hex[2:]
    if len(body) < 128 or len(body) % 64 != 0:
        return None
    try:
        offset_bytes = int(body[0:64], 16)
        if offset_bytes != 32:
            return None
        count = int(body[64:128], 16)
        if count <= 0 or count > 256:
            return None
        # Basic structural sanity check: at least `count` offset words follow
        if 128 + count * 64 > len(body):
            return None
        return count
    except ValueError:
        return None


def encode_balance_of_calldata(account_address: str) -> str:
    clean = account_address.lower().removeprefix("0x").zfill(64)
    return BALANCE_OF_SELECTOR + clean


async def evm_rpc_call(
    *,
    chain_id: str,
    rpc_url: str | None,
    method: str,
    params: list[Any],
) -> dict[str, Any]:
    return await proxy_aware_rpc(chain_id=chain_id, method=method, params=params, direct_url=rpc_url)


async def pick_working_evm_rpc(
    chain_id: str,
    *,
    candidates: list[str],
    expected_chain_id: int,
) -> tuple[str, str, dict[str, Any]]:
    """Return (active_rpc_url_or_proxy, host_label, latest_block_response)."""
    if is_sandbox_mode():
        cid_resp = await proxy_aware_rpc(chain_id=chain_id, method="eth_chainId", params=[])
        cid_hex = cid_resp.get("result")
        if not isinstance(cid_hex, str) or int(cid_hex, 16) != expected_chain_id:
            raise ValueError(f"Proxy RPC returned eth_chainId={cid_hex!r}, expected {expected_chain_id}")
        blk_resp = await proxy_aware_rpc(chain_id=chain_id, method="eth_getBlockByNumber", params=["latest", False])
        if not blk_resp.get("result"):
            raise RuntimeError("Proxy RPC returned empty latest block")
        return "proxy", "data-proxy", blk_resp

    last_err: Exception | None = None
    for url in candidates:
        host = (urlparse(url).hostname or "evm-rpc").lower()
        try:
            cid_resp = await proxy_aware_rpc(chain_id=chain_id, method="eth_chainId", params=[], direct_url=url)
            cid_hex = cid_resp.get("result")
            if not isinstance(cid_hex, str) or int(cid_hex, 16) != expected_chain_id:
                raise ValueError(f"RPC host {host} returned eth_chainId={cid_hex!r}, expected {expected_chain_id}")
            blk_resp = await proxy_aware_rpc(
                chain_id=chain_id,
                method="eth_getBlockByNumber",
                params=["latest", False],
                direct_url=url,
            )
            if blk_resp.get("result"):
                return url, host, blk_resp
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"All EVM RPC endpoints failed: {type(last_err).__name__}: {last_err}")


async def probe_safe_onchain_rpc(
    *,
    chain_id: str,
    rpc_url: str | None,
    admin_addr: str,
    block_hex: str,
) -> dict[str, Any] | None:
    """Fallback on-chain Safe inspection via getThreshold(), getOwners(), getModulesPaginated()."""
    try:
        thr_resp = await evm_rpc_call(
            chain_id=chain_id,
            rpc_url=rpc_url,
            method="eth_call",
            params=[{"to": admin_addr, "data": SAFE_GET_THRESHOLD_SELECTOR}, block_hex],
        )
        threshold = decode_abi_uint256(thr_resp.get("result"))
        if threshold is None or threshold <= 0 or threshold > 100:
            return None

        own_resp = await evm_rpc_call(
            chain_id=chain_id,
            rpc_url=rpc_url,
            method="eth_call",
            params=[{"to": admin_addr, "data": SAFE_GET_OWNERS_SELECTOR}, block_hex],
        )
        owners = decode_abi_address_array(own_resp.get("result"))
        if not owners or threshold > len(owners):
            return None

        mod_resp = await evm_rpc_call(
            chain_id=chain_id,
            rpc_url=rpc_url,
            method="eth_call",
            params=[{"to": admin_addr, "data": SAFE_GET_MODULES_PAGINATED_CALLDATA}, block_hex],
        )
        modules = decode_abi_address_array(mod_resp.get("result"))
        return {
            "owners_count": len(owners),
            "threshold": threshold,
            "modules_count": len(modules) if modules is not None else None,
            "pending_tx_count": None,
            "source": "onchain_rpc_fallback",
        }
    except Exception:
        return None
