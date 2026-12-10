"""Portfolio Domino Risk Analyzer & Daily Telegram Morning Brief Autopilot (auto-resolve + <=120w digest)."""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from ..dashboard.analytics import (
    build_investor_summary,
    friendly_chain_name,
    load_protocol_discrepancies,
    load_protocol_receipts,
)
from ..ledger.resolver import resolve_open_predictions
from ..ledger.scoring import ResolvedForecast, compute_calibration_report
from ..ledger.store import HashChainLedger, LedgerTamperError
from ..ratchet.contagion_graph import ContagionGraph
from ..registry import load_registry
from ..storage.bitemporal import BiTemporalStore
from .notifier import AlertDeliveryResult, deliver_delta_brief

_AUTOPILOT_LOCK = asyncio.Lock()


def analyze_portfolio(
    *,
    vault_dir: Path = Path("crux-vault"),
    db_path: Path = Path(".crux-runtime/crux.db"),
) -> dict[str, Any]:
    """Evaluate all user-pinned holdings/watch items plus shared Portfolio Domino Risk chokepoints."""
    reg = load_registry(vault_dir)
    store = BiTemporalStore(db_path)
    pinned = store.list_portfolio()

    holdings: list[dict[str, Any]] = []
    pinned_slugs: set[str] = set()
    for row in pinned:
        slug = row["protocol_slug"]
        if slug not in reg:
            continue
        pinned_slugs.add(slug)
        entry = reg[slug]
        rcpts = load_protocol_receipts(vault_dir, slug)
        discs = load_protocol_discrepancies(vault_dir, slug, {r.receipt_id for r in rcpts})
        inv = build_investor_summary(entry, rcpts, discs)
        holdings.append({
            "protocol_slug": slug,
            "name": entry.name,
            "status": row["status"],
            "notes": row["notes"],
            "updated_at_utc": row["updated_at_utc"],
            "chain_label": friendly_chain_name(entry.chain_id),
            "category": entry.category,
            "risk_level": inv["risk_level"],
            "risk_label": inv["risk_label"],
            "headline": inv["headline"],
            "red_flags": inv["red_flags"],
            "checks": inv["checks"],
        })

    # Compute shared Domino Risk chokepoints affecting 2+ pinned tokens (or 1+ if only 1 pinned)
    shared_risks: list[dict[str, Any]] = []
    if pinned_slugs:
        g = ContagionGraph()
        g.ingest_vault_shared_admins(vault_dir)
        g.ingest_registry_dependencies(vault_dir)
        chokepoints = g.top_systemic_chokepoints(limit=20)
        min_hits = 2 if len(pinned_slugs) >= 2 else 1
        for node, _total_exposed, _cum in chokepoints:
            hits, _ = g.query_blast_radius(node)
            affected = [h for h in hits if h.target_protocol in pinned_slugs]
            if len(affected) >= min_hits:
                max_exp = max(h.compounded_exposure for h in affected)
                shared_risks.append({
                    "chokepoint": node,
                    "affected_count": len(affected),
                    "affected_protocols": [h.target_protocol for h in affected],
                    "max_exposure_pct": f"{(Decimal(str(max_exp)) * Decimal('100')).quantize(Decimal('1'))}%",
                })
        shared_risks.sort(key=lambda r: r["affected_count"], reverse=True)

    counts = {
        "total": len(holdings),
        "holding": sum(1 for h in holdings if h["status"] == "holding"),
        "watching": sum(1 for h in holdings if h["status"] == "watching"),
        "high": sum(1 for h in holdings if h["risk_level"] == "high"),
        "caution": sum(1 for h in holdings if h["risk_level"] == "caution"),
        "low": sum(1 for h in holdings if h["risk_level"] == "low"),
    }
    return {
        "counts": counts,
        "holdings": holdings,
        "shared_domino_risks": shared_risks[:8],
        "last_daily_brief_day_utc": store.get_state("last_daily_brief_day_utc"),
    }


def build_daily_morning_brief(
    *,
    vault_dir: Path = Path("crux-vault"),
    ledger_path: Path = Path(".crux-runtime/ledger/ledger.jsonl"),
    db_path: Path = Path(".crux-runtime/crux.db"),
    graded_count: int = 0,
    checked_count: int = 0,
) -> tuple[str, list[str], dict[str, Any]]:
    """Build a crisp <=120-word Telegram Morning Brief + structured metadata (deterministic, zero LLM)."""
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    portfolio = analyze_portfolio(vault_dir=vault_dir, db_path=db_path)
    store = BiTemporalStore(db_path)
    budget = store.get_daily_budget()

    # Read ledger calibration summary cleanly
    ledger = HashChainLedger(ledger_path)
    commits_count = 0
    resolved_count = 0
    brier_txt = "pending"
    try:
        commits, resolutions = ledger.list_commits_and_resolutions()
        commits_count = len(commits)
        res_map = {(r["contract_id"], r["pred_id"]): int(r["outcome"]) for r in resolutions}
        resolved_forecasts = [
            ResolvedForecast(
                c["contract_id"],
                p["pred_id"],
                c["canonical_asset"]["protocol_slug"],
                Decimal(str(p["p_model"])),
                Decimal(str(p["p_baseline"])),
                res_map[(c["contract_id"], p["pred_id"])],
            )
            for c in commits
            for p in c.get("falsifiable_predictions", [])
            if (c["contract_id"], p["pred_id"]) in res_map
        ]
        resolved_count = len(resolved_forecasts)
        if resolved_count > 0:
            cal = compute_calibration_report(resolved_forecasts)
            brier_txt = f"Brier {cal.brier_model} (BSS {cal.brier_skill_score})"
    except LedgerTamperError:
        brier_txt = "LEDGER TAMPER ALERT"

    receipt_ids: list[str] = []
    lines: list[str] = [f"CRUX Morning Brief ({today_str} UTC)"]

    if portfolio["counts"]["total"] > 0:
        c = portfolio["counts"]
        lines.append(
            f"Portfolio ({c['total']} pinned): {c['high']} High Risk, {c['caution']} Caution, {c['low']} Low Risk."
        )
        flagged = [h for h in portfolio["holdings"] if h["risk_level"] in {"high", "caution"}][:3]
        for h in flagged:
            top_f = h["red_flags"][0] if h["red_flags"] else None
            if top_f and top_f.get("receipt_id"):
                receipt_ids.append(str(top_f["receipt_id"]))
            flag_txt = top_f["title"] if top_f else h["risk_label"]
            lines.append(f"- {h['name']}: {flag_txt}")
        if portfolio["shared_domino_risks"]:
            top_cp = portfolio["shared_domino_risks"][0]
            lines.append(
                f"Domino risk: {top_cp['chokepoint']} hits {top_cp['affected_count']} pinned tokens ({', '.join(top_cp['affected_protocols'][:4])})."
            )
    else:
        lines.append("Portfolio: 0 tokens pinned yet (star tokens in Crux to monitor holdings).")

    lines.append(
        f"Track record: {commits_count} locked, {resolved_count} graded ({graded_count} new/{checked_count} checked), {brier_txt}."
    )
    spend_d = Decimal(str(budget.get("estimated_cost_usd", 0))).quantize(Decimal("0.001"))
    cap_d = Decimal(str(budget.get("hard_cap_usd", 10))).quantize(Decimal("0.01"))
    lines.append(f"AI spend today: ${spend_d} / ${cap_d} cap.")

    brief_text = "\n".join(lines)
    # Enforce <=120-word Telegram Delta Brief cap cleanly
    words = brief_text.split()
    if len(words) > 118:
        brief_text = " ".join(words[:115]) + " ..."

    return brief_text, receipt_ids, {
        "date_utc": today_str,
        "portfolio_counts": portfolio["counts"],
        "shared_domino_risks": portfolio["shared_domino_risks"][:3],
        "graded_count": graded_count,
        "checked_count": checked_count,
        "commits_count": commits_count,
        "resolved_count": resolved_count,
    }


async def run_daily_autopilot(
    *,
    vault_dir: Path = Path("crux-vault"),
    ledger_path: Path = Path(".crux-runtime/ledger/ledger.jsonl"),
    db_path: Path = Path(".crux-runtime/crux.db"),
    shadow_db_path: Path = Path(".crux-runtime/shadow_ratchet.db"),
    send_telegram: bool = True,
    commit_resolutions: bool = True,
) -> dict[str, Any]:
    """Run daily autopilot: auto-grade due oracle predictions + send <=120w Telegram Morning Brief.

    Serialized by `_AUTOPILOT_LOCK` so concurrent manual and scheduled triggers can never
    double-commit a resolution or double-send a digest.
    """
    async with _AUTOPILOT_LOCK:
        graded_count = 0
        checked_count = 0
        if commit_resolutions:
            previews = await resolve_open_predictions(
                ledger_path=ledger_path,
                vault_dir=vault_dir,
                dry_run=False,
                shadow_db_path=shadow_db_path,
            )
            checked_count = len(previews)
            graded_count = sum(1 for p in previews if p.due and p.outcome is not None)
        brief_text, receipt_ids, meta = build_daily_morning_brief(
            vault_dir=vault_dir,
            ledger_path=ledger_path,
            db_path=db_path,
            graded_count=graded_count,
            checked_count=checked_count,
        )

        store = BiTemporalStore(db_path)
        delivery: AlertDeliveryResult | None = None
        if send_telegram:
            delivery = await deliver_delta_brief(
                protocol_slug="portfolio",
                domain="daily_brief",
                brief_text=brief_text,
                receipt_ids=receipt_ids,
                store=store,
                dry_run=False,
            )
            tg_configured = bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip() and os.getenv("TELEGRAM_CHAT_ID", "").strip())
            # Only stamp today's completion marker when delivery succeeded (or Telegram isn't configured),
            # so a transient Telegram outage cleanly retries on the next watchdog cycle without duplicate grading.
            if (not tg_configured) or ("telegram" in delivery.channels_sent):
                store.set_state("last_daily_brief_day_utc", meta["date_utc"])

        return {
            "status": "ok",
            "sent_telegram": bool(delivery and "telegram" in delivery.channels_sent),
            "channels_sent": delivery.channels_sent if delivery else [],
            "brief_text": brief_text,
            "word_count": len(brief_text.split()),
            "meta": meta,
        }
