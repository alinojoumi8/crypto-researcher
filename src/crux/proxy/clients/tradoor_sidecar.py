"""Optional Unmodified `tradoor:latest` Read-Only Sidecar Adapter (CRUX-16, Gate A6).

LICENSING & SECURITY BOUNDARY (Code-Verified on tradoor commit 1dceb37):
- Strictly read-only HTTP GET against an unmodified isolated Docker sidecar container (`TRADOOR_SIDECAR_URL`).
- ZERO Tradoor Rust crate imports (`crates/codec`, `crates/frost-script`, `crates/trade` permanently banned).
- ZERO Tradoor write routes (`/api/alerts`, `/api/drawings`, `/api/journal`, `/api/training`, `/api/scripts` blocked).
- Majors-only enrichment: BTC/ETH 30d footprints & BTC/ETH/SOL Binance resting heatmaps.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx

from ...llm import load_local_env
from ...registry import ProtocolEntry
from ...schemas.receipts import EvidenceReceipt, EvidenceStatus

ALLOWED_READONLY_ROUTES: frozenset[str] = frozenset(
    {
        "/api/catalog",
        "/api/open-interest",
        "/api/flow",
        "/api/liquidations",
        "/api/footprint",
        "/api/heatmap",
    }
)
_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


class TradoorBoundaryError(RuntimeError):
    """Raised if caller attempts a write route or non-allowlisted path on Tradoor sidecar."""


def validate_tradoor_readonly_route(route: str) -> str:
    clean = "/" + route.lstrip("/").split("?", 1)[0]
    if clean not in ALLOWED_READONLY_ROUTES:
        raise TradoorBoundaryError(
            f"Blocked Tradoor route {clean!r}: only read-only microstructure endpoints "
            f"{sorted(ALLOWED_READONLY_ROUTES)} are permitted (Gate A1/A6)."
        )
    return clean


async def fetch_tradoor_sidecar_snapshot(
    entry: ProtocolEntry,
    *,
    route: str = "/api/heatmap",
    params: dict[str, str] | None = None,
    sidecar_url: str | None = None,
) -> EvidenceReceipt:
    """Query an optional unmodified local/container Tradoor sidecar strictly read-only."""
    load_local_env()
    clean_route = validate_tradoor_readonly_route(route)
    base = (sidecar_url or os.getenv("TRADOOR_SIDECAR_URL", "")).strip().rstrip("/")
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if not base:
        payload = json.dumps({"disabled": True, "route": clean_route}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "tradoor_sidecar.py", now_iso)
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="tradoor_sidecar.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"tradoor_sidecar:{clean_route}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.UNVERIFIED,
            failure_reason="TRADOOR_SIDECAR_URL not configured (optional V1+ majors sidecar disabled)",
            raw_payload_sha256=psha,
        )

    parsed = urlparse(base)
    if parsed.scheme not in {"http", "https"} or (parsed.hostname or "").lower() not in {"127.0.0.1", "localhost", "tradoor", "tradoor-sidecar"}:
        raise TradoorBoundaryError(f"Tradoor sidecar must run on local/container bridge only; rejected {base!r}")

    try:
        async with httpx.AsyncClient(follow_redirects=False, timeout=10.0) as client:
            resp = await client.get(f"{base}{clean_route}", params=params)
        if resp.status_code != 200:
            rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "tradoor_sidecar.py", now_iso)
            return EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="tradoor_sidecar.py",
                script_sha256=_SCRIPT_SHA,
                source_id=f"tradoor_sidecar:{clean_route}",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"Tradoor sidecar returned HTTP {resp.status_code}",
                raw_payload_sha256=psha,
            )
        rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "tradoor_sidecar.py", now_iso)
        body = resp.json()
        item_count = len(body) if isinstance(body, (list, dict)) else 1
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="tradoor_sidecar.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"tradoor_sidecar:{clean_route}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            extracted_metrics={"sidecar_items_count": str(item_count)},
        )
    except Exception as exc:
        payload = json.dumps({"error": str(exc), "route": clean_route}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "tradoor_sidecar.py", now_iso)
        return EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="tradoor_sidecar.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"tradoor_sidecar:{clean_route}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.UNVERIFIED,
            failure_reason=f"Tradoor sidecar unreachable: {type(exc).__name__}: {exc}",
            raw_payload_sha256=psha,
        )
