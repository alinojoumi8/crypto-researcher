"""$0 Governance & Tokenomics Catalyst Scanner (Snapshot GraphQL + Discourse .json, 7-30d Horizon).

Strictly isolates untrusted proposal titles/bodies through Q1 `sanitize_untrusted_text` (Gate V3.2)
before running our deterministic financial-catalyst classifier (closing Verification Gap #3 with a
20-proposal labeled golden eval suite in `tests/unit/test_gov_catalyst_eval.py`).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from ..proxy.clients.narrative import DISCOURSE_ALLOW_HOSTS, fetch_discourse_governance_narratives
from ..proxy.clients.transport import proxy_aware_post
from ..schemas.opportunity import (
    HorizonBucket,
    InvalidationRule,
    LinkageStatus,
    OpportunitySignal,
    SetupDirection,
    SignalEngine,
)
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.quarantine import sanitize_untrusted_text
from .universe import (
    HyperliquidPerpMarket,
    RegistryBridge,
    build_venue_links,
    make_canonical_asset_for_signal,
)

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


@dataclass(frozen=True)
class CatalystClassification:
    is_catalyst: bool
    catalyst_type: str
    direction: SetupDirection | None
    strength: Decimal
    matched_signals: tuple[str, ...]
    rejected_reason: str | None = None


# High-signal bullish token-flow / value-accrual patterns
_BULLISH_PATTERNS: tuple[tuple[str, re.Pattern[str], Decimal], ...] = (
    ("fee_switch", re.compile(r"\b(?:fee\s+switch|activate\s+protocol\s+fees?|protocol\s+fee\s+activation|turn\s+on\s+protocol\s+fees?)\b", re.I), Decimal("82")),
    ("buyback_burn", re.compile(r"\b(?:buyback(?:\s+and\s+burn)?|token\s+buyback|repurchase\s+(?:and\s+)?(?:burn|retire)|programmatic\s+buyback)\b", re.I), Decimal("80")),
    ("revenue_share", re.compile(r"\b(?:revenue\s+shar(?:e|ing)|fee\s+distribution\s+to\s+(?:token\s*)?(?:holders|stakers)|real\s+yield\s+distribution|staker\s+revenue\s+share)\b", re.I), Decimal("76")),
    ("token_burn", re.compile(r"\b(?:burn\s+[0-9.,]+\s*(?:m|million|%|percent)?\s*(?:tokens?|supply)?|permanent\s+supply\s+burn|deflationary\s+burn\s+mechanism)\b", re.I), Decimal("74")),
    ("emission_cut", re.compile(r"\b(?:(?:cut|reduce|halve|sunset|deprecate)\s+(?:token\s+)?(?:emissions?|inflation|staking\s+inflation)|emission\s+reduction|inflation\s+cap)\b", re.I), Decimal("72")),
)

# High-signal bearish / dilutive supply-shock patterns
_BEARISH_PATTERNS: tuple[tuple[str, re.Pattern[str], Decimal], ...] = (
    ("supply_dilution", re.compile(r"\b(?:mint\s+(?:new\s+|additional\s+)?[0-9.,]*\s*(?:m|million|b|billion)?\s*tokens?|increase\s+(?:token\s+)?(?:inflation|emissions?)|expand\s+max\s+supply|remove\s+supply\s+cap)\b", re.I), Decimal("78")),
    ("unlock_or_sale", re.compile(r"\b(?:accelerat(?:e|ing)\s+(?:token\s+)?unlocks?|treasury\s+(?:token\s+)?(?:sale|liquidation|otc\s+sale)|sell\s+[0-9.,]+\s*(?:m|million)?\s*(?:treasury\s+)?tokens?)\b", re.I), Decimal("74")),
)

# Explicit administrative / governance noise patterns to suppress false positives
_NOISE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("delegate_compensation", re.compile(r"\b(?:delegate\s+(?:compensation|incentives?|stipend|rewards?)|voter\s+compensation)\b", re.I)),
    ("committee_election", re.compile(r"\b(?:election\s+of|security\s+council\s+election|steward\s+election|multisig\s+signer\s+rotation|working\s+group\s+budget)\b", re.I)),
    ("grants_or_hackathon", re.compile(r"\b(?:grant\s+(?:program|council|round|allocation)|hackathon\s+sponsorship|ambassador\s+program|marketing\s+budget|event\s+sponsorship)\b", re.I)),
    ("routine_ops", re.compile(r"\b(?:snapshot\s+test|test\s+proposal|community\s+call|monthly\s+transparency\s+report|brand\s+refresh|collateral\s+parameter\s+update|risk\s+parameter\s+update|ltv\s+adjustment|borrow\s+cap\s+increase|supply\s+cap\s+increase)\b", re.I)),
)


def classify_governance_catalyst(title: str, body: str = "") -> CatalystClassification:
    """Deterministically classify a sanitized governance proposal into financially material catalyst vs noise.

    Evaluates title + body, rejecting administrative/committee/grant/parameter noise unless an explicit
    high-conviction token-flow mechanism (fee switch, buyback, emission cut, or supply mint/dilution) appears.
    """
    title_clean = (title or "").strip()
    body_clean = (body or "")[:1500].strip()

    bull_hits: list[tuple[str, Decimal]] = []
    for name, pat, weight in _BULLISH_PATTERNS:
        if pat.search(title_clean):
            bull_hits.append((name, min(Decimal("92"), weight + Decimal("6"))))
        elif pat.search(body_clean):
            bull_hits.append((name, weight))

    bear_hits: list[tuple[str, Decimal]] = []
    for name, pat, weight in _BEARISH_PATTERNS:
        if pat.search(title_clean):
            bear_hits.append((name, min(Decimal("90"), weight + Decimal("6"))))
        elif pat.search(body_clean):
            bear_hits.append((name, weight))

    noise_hits = [name for name, pat in _NOISE_PATTERNS if pat.search(title_clean)]

    # If the title itself is clearly admin/grants/risk-param noise and title does NOT name a core catalyst, reject!
    title_has_bull = any(pat.search(title_clean) for _, pat, _ in _BULLISH_PATTERNS)
    title_has_bear = any(pat.search(title_clean) for _, pat, _ in _BEARISH_PATTERNS)
    if noise_hits and not (title_has_bull or title_has_bear):
        return CatalystClassification(
            is_catalyst=False,
            catalyst_type="noise",
            direction=None,
            strength=Decimal("0"),
            matched_signals=(),
            rejected_reason=f"admin_noise:{','.join(noise_hits)}",
        )

    if not bull_hits and not bear_hits:
        return CatalystClassification(
            is_catalyst=False,
            catalyst_type="none",
            direction=None,
            strength=Decimal("0"),
            matched_signals=(),
            rejected_reason="no_material_token_flow_catalyst",
        )

    best_bull = max((w for _, w in bull_hits), default=Decimal("0"))
    best_bear = max((w for _, w in bear_hits), default=Decimal("0"))

    if best_bull >= best_bear and bull_hits:
        bull_names = list(dict.fromkeys(n for n, _ in bull_hits))
        bonus = Decimal("5") if len(bull_names) >= 2 else Decimal("0")
        return CatalystClassification(
            is_catalyst=True,
            catalyst_type=bull_names[0],
            direction=SetupDirection.LONG,
            strength=min(Decimal("96"), best_bull + bonus),
            matched_signals=tuple(bull_names),
        )

    bear_names = list(dict.fromkeys(n for n, _ in bear_hits))
    bonus = Decimal("5") if len(bear_names) >= 2 else Decimal("0")
    return CatalystClassification(
        is_catalyst=True,
        catalyst_type=bear_names[0],
        direction=SetupDirection.SHORT,
        strength=min(Decimal("94"), best_bear + bonus),
        matched_signals=tuple(bear_names),
    )


async def scan_governance_catalysts(
    *,
    bridge: RegistryBridge,
    hl_markets_by_coin: dict[str, HyperliquidPerpMarket] | None = None,
    lookback_days: int = 14,
) -> tuple[list[OpportunitySignal], dict[str, Any]]:
    """Scan active/recent Snapshot proposals & allowlisted Discourse forums for token-flow catalysts."""
    now = datetime.now(timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    cutoff_ts = int((now - timedelta(days=lookback_days)).timestamp())
    hl_map = hl_markets_by_coin or {}

    space_to_slug: dict[str, str] = {}
    discourse_targets: list[tuple[str, str]] = []
    for slug, entry in bridge.by_slug.items():
        if entry.snapshot_space:
            space_to_slug[entry.snapshot_space.strip().lower()] = slug
        if entry.discourse_url:
            discourse_targets.append((slug, entry.discourse_url))

    signals: list[OpportunitySignal] = []
    seen_keys: set[str] = set()
    snapshot_checked = 0
    discourse_checked = 0

    # 1. Batched Snapshot GraphQL query across all configured protocol spaces
    if space_to_slug:
        query = """
        query($spaces: [String!], $created_gte: Int!) {
          proposals(
            first: 60,
            where: {space_in: $spaces, created_gte: $created_gte},
            orderBy: "created",
            orderDirection: desc
          ) {
            id
            title
            body
            state
            created
            end
            scores_total
            space { id name }
          }
        }
        """
        try:
            resp = await proxy_aware_post(
                "https://hub.snapshot.org/graphql",
                allow_hosts={"hub.snapshot.org"},
                json_body={
                    "query": query,
                    "variables": {"spaces": list(space_to_slug.keys()), "created_gte": cutoff_ts},
                },
                timeout_s=15.0,
            )
            props = ((resp.data or {}).get("data") or {}).get("proposals") or [] if (resp.status_code == 200 and isinstance(resp.data, dict)) else []
            for prop in props:
                if not isinstance(prop, dict):
                    continue
                snapshot_checked += 1
                space_id = str((prop.get("space") or {}).get("id") or "").strip().lower()
                slug = space_to_slug.get(space_id)
                if not slug or slug not in bridge.by_slug:
                    continue
                state = str(prop.get("state") or "").lower()
                if state not in {"active", "pending", "closed"}:
                    continue

                # Quarantine untrusted proposal text BEFORE classification (Gate V3.2)
                q_title = sanitize_untrusted_text(str(prop.get("title") or ""), source_id=f"snapshot:{space_id}", max_chars=240)
                q_body = sanitize_untrusted_text(str(prop.get("body") or ""), source_id=f"snapshot:{space_id}", max_chars=1500)
                cls = classify_governance_catalyst(q_title.sanitized_text, q_body.sanitized_text)
                if not cls.is_catalyst or cls.direction is None:
                    continue
                dedupe_key = f"{slug}:{cls.catalyst_type}"
                if dedupe_key in seen_keys:
                    continue
                seen_keys.add(dedupe_key)

                entry = bridge.by_slug[slug]
                hl_coin = entry.hyperliquid_coin.strip().upper() if entry.hyperliquid_coin else None
                hl_mkt = hl_map.get(hl_coin) if hl_coin else None
                asset_symbol = hl_coin or (
                    entry.cex_symbol.split("/", 1)[0].strip().upper()
                    if (entry.cex_symbol and "/" in entry.cex_symbol)
                    else slug.upper()
                )
                # Active votes get a small urgency boost over closed proposals
                strength = min(Decimal("96"), cls.strength + (Decimal("4") if state == "active" else Decimal("0")))
                prop_id = str(prop.get("id") or "")
                metrics = {
                    "governance_platform": "snapshot",
                    "snapshot_space": space_id,
                    "proposal_id": prop_id,
                    "proposal_state": state,
                    "catalyst_type": cls.catalyst_type,
                    "matched_signals": ",".join(cls.matched_signals),
                }
                if hl_mkt is not None:
                    metrics["reference_price_usd"] = str(hl_mkt.mark_price_usd)
                    metrics["hl_day_volume_usd"] = str(hl_mkt.day_volume_usd)

                raw_bytes = json.dumps({"space": space_id, "proposal_id": prop_id, "state": state, "catalyst": cls.catalyst_type}, sort_keys=True).encode("utf-8")
                rid, psha = EvidenceReceipt.make_receipt_id(raw_bytes, "gov_catalysts.py", now_iso)
                rcpt = EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=make_canonical_asset_for_signal(entry=entry, fallback_slug=slug),
                    verifier_name="gov_catalysts.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"snapshot_catalyst:{space_id}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.VERIFIED,
                    freshness_ttl_sec=3600,
                    raw_payload_sha256=psha,
                    extracted_metrics=metrics,
                )
                links = build_venue_links(hl_coin=hl_coin, entry=entry)
                links["snapshot"] = f"https://snapshot.org/#/{space_id}/proposal/{prop_id}"
                title_snip = q_title.sanitized_text[:110]
                sig_id = f"SIG-GOV-{hashlib.sha256(f'{slug}:{prop_id}:{rid}'.encode()).hexdigest()[:10]}"
                signals.append(
                    OpportunitySignal(
                        signal_id=sig_id,
                        engine=SignalEngine.GOV_CATALYSTS,
                        asset_symbol=asset_symbol,
                        protocol_slug=slug,
                        display_name=entry.name,
                        linkage_status=LinkageStatus.REGISTRY_VERIFIED,
                        direction=cls.direction,
                        horizon=HorizonBucket.SWING_30D,
                        raw_strength=strength,
                        reference_price_usd=hl_mkt.mark_price_usd if hl_mkt else None,
                        day_volume_usd=hl_mkt.day_volume_usd if hl_mkt else None,
                        depth_2pct_usd=None,
                        summary=f"Snapshot ({state}) {cls.catalyst_type.replace('_', ' ')} catalyst: \"{title_snip}\" [{rid}].",
                        metrics=metrics,
                        receipt=rcpt,
                        invalidation=InvalidationRule(
                            condition=f"Invalidated if Snapshot proposal {prop_id[:10]} is defeated or fails quorum",
                            metric="proposal_state",
                            threshold_value="DEFEATED",
                            horizon_days=30,
                        ),
                        venue_links=links,
                        observed_at_utc=now,
                    )
                )
        except Exception:
            pass

    # 2. Bounded-concurrency Discourse governance forum check on allowlisted registry forums
    if discourse_targets:
        sem = asyncio.Semaphore(5)

        async def _poll_discourse(slug: str, url: str) -> tuple[str, list[Any]]:
            async with sem:
                qs, _ = await fetch_discourse_governance_narratives(url, max_topics=6)
                return slug, qs

        disc_results = await asyncio.gather(
            *(_poll_discourse(s, u) for s, u in discourse_targets if any(h in u for h in DISCOURSE_ALLOW_HOSTS)),
            return_exceptions=True,
        )
        for item in disc_results:
            if not isinstance(item, tuple):
                continue
            slug, qs = item
            entry = bridge.by_slug.get(slug)
            if entry is None:
                continue
            for q in qs:
                discourse_checked += 1
                # Topic text is already sanitized by Q1 `fetch_discourse_governance_narratives`
                text = str(q.sanitized_text or "")
                first_line = text.split(".", 1)[0]
                cls = classify_governance_catalyst(first_line, text)
                if not cls.is_catalyst or cls.direction is None:
                    continue
                dedupe_key = f"{slug}:{cls.catalyst_type}"
                if dedupe_key in seen_keys:
                    continue
                seen_keys.add(dedupe_key)

                hl_coin = entry.hyperliquid_coin.strip().upper() if entry.hyperliquid_coin else None
                hl_mkt = hl_map.get(hl_coin) if hl_coin else None
                asset_symbol = hl_coin or (
                    entry.cex_symbol.split("/", 1)[0].strip().upper()
                    if (entry.cex_symbol and "/" in entry.cex_symbol)
                    else slug.upper()
                )
                # Forum discussions are earlier-stage than live Snapshot votes -> slight discount & WATCH if unconfirmed
                strength = max(Decimal("55"), cls.strength - Decimal("8"))
                metrics = {
                    "governance_platform": "discourse",
                    "source_id": q.source_id,
                    "catalyst_type": cls.catalyst_type,
                    "matched_signals": ",".join(cls.matched_signals),
                }
                if hl_mkt is not None:
                    metrics["reference_price_usd"] = str(hl_mkt.mark_price_usd)
                    metrics["hl_day_volume_usd"] = str(hl_mkt.day_volume_usd)

                raw_bytes = json.dumps({"slug": slug, "source_id": q.source_id, "catalyst": cls.catalyst_type}, sort_keys=True).encode("utf-8")
                rid, psha = EvidenceReceipt.make_receipt_id(raw_bytes, "gov_catalysts.py", now_iso)
                rcpt = EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=make_canonical_asset_for_signal(entry=entry, fallback_slug=slug),
                    verifier_name="gov_catalysts.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"discourse_catalyst:{slug}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.VERIFIED,
                    freshness_ttl_sec=3600,
                    raw_payload_sha256=psha,
                    extracted_metrics=metrics,
                )
                links = build_venue_links(hl_coin=hl_coin, entry=entry)
                if entry.discourse_url:
                    links["forum"] = entry.discourse_url
                sig_id = f"SIG-GOV-{hashlib.sha256(f'{slug}:{q.source_id}:{rid}'.encode()).hexdigest()[:10]}"
                signals.append(
                    OpportunitySignal(
                        signal_id=sig_id,
                        engine=SignalEngine.GOV_CATALYSTS,
                        asset_symbol=asset_symbol,
                        protocol_slug=slug,
                        display_name=entry.name,
                        linkage_status=LinkageStatus.REGISTRY_VERIFIED,
                        direction=SetupDirection.WATCH if cls.direction == SetupDirection.LONG else cls.direction,
                        horizon=HorizonBucket.SWING_30D,
                        raw_strength=strength,
                        reference_price_usd=hl_mkt.mark_price_usd if hl_mkt else None,
                        day_volume_usd=hl_mkt.day_volume_usd if hl_mkt else None,
                        depth_2pct_usd=None,
                        summary=f"Discourse forum {cls.catalyst_type.replace('_', ' ')} discussion: \"{first_line[:110]}\" [{rid}].",
                        metrics=metrics,
                        receipt=rcpt,
                        invalidation=InvalidationRule(
                            condition="Invalidated if governance discussion stalls without advancing to on-chain/Snapshot vote within 14d",
                            metric="governance_stage",
                            threshold_value="STALLED",
                            horizon_days=30,
                        ),
                        venue_links=links,
                        observed_at_utc=now,
                    )
                )

    signals.sort(key=lambda s: s.raw_strength, reverse=True)
    return signals, {
        "snapshot_spaces_monitored": len(space_to_slug),
        "snapshot_proposals_checked": snapshot_checked,
        "discourse_topics_checked": discourse_checked,
        "catalyst_signals": len(signals),
    }
