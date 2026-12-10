"""FastAPI Backend serving the Crux v2 Dark-Glass Intelligence Cockpit (127.0.0.1 local-only)."""

from __future__ import annotations

import asyncio
import json
import re
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..agents.crux_court import run_crux_court
from ..cli import _run_audit_async
from ..daemon.filter_pipeline import MaterialityFilterPipeline
from ..daemon.watchers import execute_watch_sweep_with_actions
from ..gates.citation_linter import lint_markdown_output
from ..ledger.resolver import resolve_open_predictions
from ..ledger.scoring import ResolvedForecast, compute_calibration_report
from ..ledger.store import HashChainLedger, LedgerTamperError
from ..llm import load_local_env
from ..ratchet.baselines import (
    fetch_deribit_implied_prob,
    fetch_kalshi_baseline,
    fetch_polymarket_baseline,
)
from ..ratchet.contagion_graph import ContagionGraph
from ..ratchet.shadow_runner import ShadowRatchetStore, draft_meta_postmortem_pr
from ..ratchet.simulator import run_mechanism_stress_simulation
from ..ratchet.stats_gate import evaluate_candidate_promotion
from ..registry import ProtocolEntry, append_protocol_to_registry, load_registry
from ..schemas.discrepancy import DiscrepancyRecord
from ..schemas.identity import build_tradoor_deep_link
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.mcp_pin import inspect_mcp_lock_status
from ..security.prior_masker import mask_user_query
from ..security.quarantine import QuarantinedNarrative
from ..storage.bitemporal import BiTemporalStore

STATIC_DIR = Path(__file__).parent / "static"


class AddProtocolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")
    name: str = Field(..., min_length=1, max_length=80)
    category: str = Field(default="defi", min_length=2, max_length=40)
    tier: str = Field(default="custom", min_length=2, max_length=40)
    chain_id: str = Field(..., min_length=3, max_length=40)
    token_address: str = Field(..., min_length=4, max_length=128)
    defillama_slug: str | None = None
    github_repo: str | None = None
    snapshot_space: str | None = None
    cex_symbol: str | None = None
    tradoor_market: str | None = None
    hyperliquid_coin: str | None = None
    expected_decimals: int | None = Field(default=None, ge=0, le=36)
    run_audit: bool = False


class WatchdogToggleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    interval_sec: int = Field(default=300, ge=30, le=86400)
    slugs: list[str] | None = None
    notify: bool = True


class RatchetProposeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(default="", max_length=500)


class WatchdogLoopController:
    """In-process 24/7 Tier-0 watchdog loop manager with live activity ring buffer."""

    def __init__(self, *, vault_dir: Path, db_path: Path) -> None:
        self.vault_dir = vault_dir
        self.db_path = db_path
        self.running: bool = False
        self.interval_sec: int = 300
        self.slugs: list[str] | None = None
        self.notify: bool = True
        self.cycles_completed: int = 0
        self.last_run_utc: str | None = None
        self.last_error: str | None = None
        self.last_summary: dict[str, Any] = {
            "protocols": 0,
            "seeded_claims": 0,
            "events_generated": 0,
            "admitted": 0,
            "patches_committed": 0,
            "alerts_sent": 0,
            "btc_delta_pct": None,
        }
        self._task: asyncio.Task[None] | None = None
        self._cycle_feed: deque[dict[str, Any]] = deque(maxlen=25)

    def record_cycle(self, summary: dict[str, Any], *, source: str, slugs: list[str] | None = None) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        self.cycles_completed += 1
        self.last_run_utc = now_iso
        self.last_error = None
        self.last_summary = dict(summary)
        scope = ",".join(slugs) if slugs else f"all({summary.get('protocols', 0)})"
        self._cycle_feed.appendleft(
            {
                "kind": "cycle",
                "id": f"cycle-{self.cycles_completed}",
                "protocol_slug": scope,
                "domain": source,
                "severity": "INFO",
                "materiality_z": 0.0,
                "disposition": "WATCH_SWEEP",
                "detail": (
                    f"protocols={summary.get('protocols', 0)} · seeded={summary.get('seeded_claims', 0)} · "
                    f"events={summary.get('events_generated', 0)} · admitted={summary.get('admitted', 0)} · "
                    f"patches={summary.get('patches_committed', 0)} · alerts={summary.get('alerts_sent', 0)}"
                ),
                "receipt_id": None,
                "timestamp_utc": now_iso,
            }
        )

    async def _loop(self) -> None:
        try:
            while self.running:
                try:
                    store = BiTemporalStore(self.db_path)
                    pipe = MaterialityFilterPipeline(store)
                    res = await execute_watch_sweep_with_actions(
                        store=store,
                        pipeline=pipe,
                        vault_dir=self.vault_dir,
                        slugs=self.slugs,
                        llm_patch=False,
                        dry_run=not self.notify,
                    )
                    summary: dict[str, Any] = {
                        "protocols": res.protocols,
                        "seeded_claims": res.seeded_claims,
                        "events_generated": res.events_generated,
                        "admitted": res.admitted,
                        "patches_committed": res.patches_committed,
                        "alerts_sent": res.alerts_sent,
                        "btc_delta_pct": res.btc_delta_pct,
                    }
                    self.record_cycle(summary, source="daemon_loop", slugs=self.slugs)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self.last_error = str(exc)
                    self._cycle_feed.appendleft(
                        {
                            "kind": "error",
                            "id": f"err-{self.cycles_completed + 1}",
                            "protocol_slug": "daemon",
                            "domain": "daemon_loop",
                            "severity": "WARN",
                            "materiality_z": 0.0,
                            "disposition": "ERROR",
                            "detail": str(exc)[:140],
                            "receipt_id": None,
                            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                await asyncio.sleep(self.interval_sec)
        except asyncio.CancelledError:
            return

    async def start(self, *, interval_sec: int = 300, slugs: list[str] | None = None, notify: bool = True) -> None:
        self.interval_sec = interval_sec
        self.slugs = slugs
        self.notify = notify
        if self.running and self._task and not self._task.done():
            await self.stop()
        self.running = True
        self.last_error = None
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self.running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    def snapshot(self, store: BiTemporalStore, *, limit: int = 20) -> dict[str, Any]:
        db_items = store.list_recent_activity(limit=limit)
        merged = list(self._cycle_feed) + db_items
        merged.sort(key=lambda x: str(x.get("timestamp_utc", "")), reverse=True)
        return {
            "running": self.running,
            "interval_sec": self.interval_sec,
            "slugs": self.slugs,
            "cycles_completed": self.cycles_completed,
            "last_run_utc": self.last_run_utc,
            "last_error": self.last_error,
            "last_summary": self.last_summary,
            "activity": merged[:limit],
        }


_GEN_TS_RE = re.compile(r"\*\*Generated \(UTC\):\*\*\s*([0-9T:\-\.+Z]+)")


def _dossier_eval_timestamp(markdown: str) -> datetime | None:
    """Extract dossier generation UTC timestamp for archival Gate D2 provenance verification."""
    m = _GEN_TS_RE.search(markdown)
    if not m:
        return None
    raw = m.group(1).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _load_protocol_receipts(vault_dir: Path, slug: str) -> list[EvidenceReceipt]:
    rcpt_dir = vault_dir / "protocols" / slug / "receipts"
    if not rcpt_dir.exists():
        return []
    out: list[EvidenceReceipt] = []
    for p in sorted(rcpt_dir.glob("E-*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            out.append(EvidenceReceipt.model_validate_json(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _latest_metric(receipts: list[EvidenceReceipt], key: str) -> str | None:
    for r in receipts:
        if r.status == EvidenceStatus.VERIFIED and key in r.extracted_metrics:
            return r.extracted_metrics[key]
    return None


def _latest_metric_with_receipt(receipts: list[EvidenceReceipt], key: str) -> tuple[str | None, str | None]:
    for r in receipts:
        if r.status == EvidenceStatus.VERIFIED and key in r.extracted_metrics:
            return r.extracted_metrics[key], r.receipt_id
    return None, None


_CHAIN_LABELS: dict[str, str] = {
    "eip155:1": "Ethereum",
    "eip155:42161": "Arbitrum",
    "eip155:10": "Optimism",
    "eip155:8453": "Base",
    "eip155:137": "Polygon",
    "solana:mainnet-beta": "Solana",
    "hyperliquid:l1": "Hyperliquid",
}


def _friendly_chain_name(chain_id: str) -> str:
    return _CHAIN_LABELS.get(chain_id, chain_id)


def _fmt_usd_short(raw: str | None) -> str:
    if not raw:
        return "N/A"
    n = _safe_decimal(raw)
    if n is None:
        return str(raw)
    abs_n = abs(n)
    sign = "-" if n < 0 else ""
    if abs_n >= Decimal("1000000000"):
        return f"{sign}${(abs_n / Decimal('1000000000')).quantize(Decimal('0.01'))}B"
    if abs_n >= Decimal("1000000"):
        return f"{sign}${(abs_n / Decimal('1000000')).quantize(Decimal('0.01'))}M"
    if abs_n >= Decimal("1000"):
        return f"{sign}${(abs_n / Decimal('1000')).quantize(Decimal('0.1'))}K"
    return f"{sign}${abs_n.quantize(Decimal('0.01'))}"


def _safe_decimal(raw: str | None) -> Decimal | None:
    if raw is None or raw == "":
        return None
    try:
        return Decimal(str(raw))
    except InvalidOperation:
        return None


def _fmt_bps_display(raw: str | None) -> str:
    if not raw:
        return "—"
    bps = _safe_decimal(raw)
    if bps is None:
        return str(raw)
    pct = (bps / Decimal("100")).quantize(Decimal("0.01"))
    return f"{pct}% ({bps.quantize(Decimal('1'))} bps)"


def _fmt_prob_pct(raw: str | Decimal | None, places: str = "1") -> str:
    val = _safe_decimal(str(raw) if raw is not None else None)
    if val is None:
        return "—"
    pct = (val * Decimal("100")).quantize(Decimal(places))
    return f"{pct}%"


def _load_protocol_discrepancies(vault_dir: Path, slug: str, rcpt_ids: set[str]) -> list[DiscrepancyRecord]:
    discs: list[DiscrepancyRecord] = []
    disc_file = vault_dir / "protocols" / slug / "discrepancies.jsonl"
    if not disc_file.exists():
        return discs
    for line in disc_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                d_obj = DiscrepancyRecord.model_validate_json(line)
                if not d_obj.receipt_ids or any(rid in rcpt_ids for rid in d_obj.receipt_ids):
                    discs.append(d_obj)
            except Exception:
                continue
    return discs


def _build_investor_summary(
    entry: ProtocolEntry,
    receipts: list[EvidenceReceipt],
    discrepancies: list[DiscrepancyRecord],
) -> dict[str, Any]:
    """Build a deterministic, Decimal-exact plain-English investor summary from verified receipts."""
    red_flags: list[dict[str, Any]] = []

    # 1. Contract Safety ("Can devs rug, mint, or secretly change rules?")
    # Read strictly from the SINGLE newest verified control-plane receipt so obsolete timelocks
    # from older receipts can never be mixed with a newer proxy snapshot.
    expected_ctrl_verifier = (
        "solana_mint_authority_audit.py"
        if entry.chain_id.startswith("solana:")
        else "evm_proxy_admin_audit.py"
    )
    ctrl_receipt = next(
        (
            r
            for r in receipts
            if r.status == EvidenceStatus.VERIFIED and r.verifier_name == expected_ctrl_verifier
        ),
        None,
    )
    cm = ctrl_receipt.extracted_metrics if ctrl_receipt else {}
    ctrl_rcpt = ctrl_receipt.receipt_id if ctrl_receipt else None

    sol_mint = cm.get("mint_authority_active")
    sol_freeze = cm.get("freeze_authority_active")
    sol_upg = cm.get("program_upgradeable")
    is_proxy = cm.get("is_upgradeable_proxy")
    admin_eoa = cm.get("admin_is_eoa")
    timelock_s = cm.get("timelock_delay_sec")
    safe_thresh = cm.get("safe_threshold")
    src_ver = cm.get("source_verified_any")
    trait = cm.get("contract_trait")

    if entry.chain_id.startswith("solana:"):
        if sol_mint == "true":
            c_status = "crit"
            c_verdict = "Team can still mint new tokens"
            c_detail = "Solana mint authority is active (supply is not locked)."
            red_flags.append({
                "severity": "high",
                "title": "Active token mint authority",
                "explanation": "The token issuer still holds permission to print unlimited new tokens on Solana.",
                "receipt_id": ctrl_rcpt,
            })
        elif sol_freeze == "true":
            c_status = "warn"
            c_verdict = "Issuer can freeze wallets"
            c_detail = "Minting is locked, but freeze authority remains active."
            red_flags.append({
                "severity": "medium",
                "title": "Active wallet freeze authority",
                "explanation": "The issuer can freeze token transfers for specific wallets on Solana.",
                "receipt_id": ctrl_rcpt,
            })
        elif sol_upg == "true":
            c_status = "warn"
            c_verdict = "Mint locked, program upgradeable"
            c_detail = "Token supply is fixed, though the on-chain program still has an active upgrade authority."
        elif sol_mint == "false":
            c_status = "ok"
            c_verdict = "Supply locked (mint revoked)"
            c_detail = "Verified on-chain: mint authority is permanently revoked."
        else:
            c_status = "warn"
            c_verdict = "Not yet audited on-chain"
            c_detail = "Click Refresh Live Data to verify Solana mint and program permissions."
    else:
        tl_sec = _safe_decimal(timelock_s)
        if admin_eoa == "true":
            c_status = "crit"
            c_verdict = "Single wallet controls upgrades"
            c_detail = "Admin is a regular wallet (EOA), not a multisig or timelock."
            red_flags.append({
                "severity": "high",
                "title": "Single-wallet upgrade control",
                "explanation": "One private key can upgrade this smart contract without multisig approval.",
                "receipt_id": ctrl_rcpt,
            })
        elif is_proxy == "true":
            if tl_sec is not None and tl_sec >= Decimal("172800"):
                tl_hours = (tl_sec / Decimal("3600")).quantize(Decimal("1"))
                c_status = "ok"
                c_verdict = f"Upgradeable with {tl_hours}h timelock"
                c_detail = "Code is public and users get at least 48 hours notice before any upgrade."
            else:
                c_status = "warn"
                c_verdict = "Upgradeable contract (watch admin)"
                parts = []
                if src_ver == "true":
                    parts.append("source code verified")
                if safe_thresh:
                    parts.append(f"Safe multisig ({safe_thresh} signers)")
                else:
                    parts.append("no verified 48h timelock")
                c_detail = "Contract can be changed by its admin (" + ", ".join(parts) + ")."
                red_flags.append({
                    "severity": "medium",
                    "title": "Upgradeable smart contract",
                    "explanation": "The core contract uses a proxy that can be upgraded; watch governance and admin changes.",
                    "receipt_id": ctrl_rcpt,
                })
        elif is_proxy == "false":
            c_status = "ok"
            c_verdict = "Fixed contract (non-upgradeable)"
            c_detail = "Standard non-proxy contract verified directly on-chain."
        else:
            c_status = "warn"
            c_verdict = "Control check pending"
            c_detail = "Run Refresh Live Data to inspect live smart-contract ownership."
        if trait in {"rebasing", "fee_on_transfer"}:
            red_flags.append({
                "severity": "medium",
                "title": f"Special token mechanic ({trait.replace('_', ' ')})",
                "explanation": "Token balances shift automatically or deduct fees on transfer — verify DeFi compatibility.",
                "receipt_id": ctrl_rcpt,
            })

    # 2. Real TVL & Revenue ("Is the money real or inflated?")
    net_tvl, tvl_rcpt = _latest_metric_with_receipt(receipts, "net_deduplicated_tvl_usd")
    gross_tvl, _ = _latest_metric_with_receipt(receipts, "gross_tvl_usd")
    excl_pct, _ = _latest_metric_with_receipt(receipts, "excluded_tvl_pct")
    ann_fees, fee_rcpt = _latest_metric_with_receipt(receipts, "annualized_fees_usd")
    rev_pct, _ = _latest_metric_with_receipt(receipts, "revenue_to_fees_pct")
    econ_rcpt = tvl_rcpt or fee_rcpt
    excl_d = _safe_decimal(excl_pct)
    if net_tvl or ann_fees:
        if excl_d is not None and excl_d >= Decimal("35"):
            e_status = "warn"
            e_verdict = f"{_fmt_usd_short(net_tvl)} real TVL ({excl_d.quantize(Decimal('1'))}% fluff cut)"
            e_detail = f"Headline TVL is {_fmt_usd_short(gross_tvl)}, but {excl_d.quantize(Decimal('0.1'))}% is borrowed/double-counted. Fees: {_fmt_usd_short(ann_fees)}/yr."
            red_flags.append({
                "severity": "medium",
                "title": f"Headline TVL inflated by {excl_d.quantize(Decimal('0.1'))}%",
                "explanation": f"Stripping borrowed and double-counted assets cuts TVL from {_fmt_usd_short(gross_tvl)} to {_fmt_usd_short(net_tvl)}.",
                "receipt_id": econ_rcpt,
            })
        elif excl_d is not None and excl_d >= Decimal("20"):
            e_status = "warn"
            e_verdict = f"{_fmt_usd_short(net_tvl)} real TVL · {_fmt_usd_short(ann_fees)}/yr fees"
            e_detail = f"{excl_d.quantize(Decimal('0.1'))}% borrowed/double-counted TVL removed from {_fmt_usd_short(gross_tvl)} headline."
        else:
            e_status = "ok"
            tvl_part = f"{_fmt_usd_short(net_tvl)} real TVL" if net_tvl else "TVL N/A"
            fee_part = f"{_fmt_usd_short(ann_fees)}/yr fees" if ann_fees else "Fees N/A"
            e_verdict = f"{tvl_part} · {fee_part}"
            if rev_pct:
                e_detail = f"Protocol keeps {rev_pct}% of fees as net revenue."
            elif excl_d is not None:
                e_detail = f"Verified from DefiLlama ({excl_d.quantize(Decimal('0.1'))}% borrowed/double-counted TVL excluded)."
            else:
                e_detail = "Verified from DefiLlama (double-count exclusion breakdown not reported for this asset)."
    else:
        e_status = "warn"
        e_verdict = "Economics data unavailable"
        e_detail = "No DefiLlama TVL or fee feed matched this asset."

    # 3. Exit Liquidity ("Can you sell $250K without crashing the price?")
    slip_250k, liq_rcpt = _latest_metric_with_receipt(receipts, "sell_impact_250k_bps")
    depth_2pct, _ = _latest_metric_with_receipt(receipts, "cex_depth_plus_minus_2pct_usd")
    dex_50k, _ = _latest_metric_with_receipt(receipts, "dex_sell_impact_50k_bps")
    wash_ratio, _ = _latest_metric_with_receipt(receipts, "dex_vol_to_liquidity_ratio")
    slip_d = _safe_decimal(slip_250k)
    dex_50k_d = _safe_decimal(dex_50k)
    if slip_250k == "BOOK_EXHAUSTED":
        l_status = "crit"
        l_verdict = "Danger: Orderbook too thin for $250K"
        l_detail = f"Live bids within ±2% hold only {_fmt_usd_short(depth_2pct)} — large sells face severe slippage."
        red_flags.append({
            "severity": "high",
            "title": "Thin exit liquidity (book exhausted)",
            "explanation": f"Selling $250K exhausts visible bids (only {_fmt_usd_short(depth_2pct)} within ±2%).",
            "receipt_id": liq_rcpt,
        })
    elif slip_d is not None:
        impact_pct = (slip_d / Decimal("100")).quantize(Decimal("0.01"))
        if impact_pct >= Decimal("2.00"):
            l_status = "crit"
            l_verdict = f"{impact_pct}% loss selling $250K (Thin)"
            l_detail = f"±2% orderbook depth is {_fmt_usd_short(depth_2pct)} — expect heavy slippage on exits."
            red_flags.append({
                "severity": "high",
                "title": f"High exit slippage ({impact_pct}% on $250K)",
                "explanation": "Orderbooks are thin relative to a $250K exit size.",
                "receipt_id": liq_rcpt,
            })
        elif impact_pct >= Decimal("0.75"):
            l_status = "warn"
            l_verdict = f"{impact_pct}% impact selling $250K"
            l_detail = f"Moderate slippage ({slip_250k} bps). Live ±2% bid/ask depth: {_fmt_usd_short(depth_2pct)}."
        else:
            l_status = "ok"
            l_verdict = f"{impact_pct}% impact selling $250K (Deep)"
            l_detail = f"Healthy exit liquidity with {_fmt_usd_short(depth_2pct)} within ±2% of mid-price."
        if dex_50k_d is not None:
            dex_pct = (dex_50k_d / Decimal("100")).quantize(Decimal("0.01"))
            l_detail += f" On-chain DEX $50K sell impact: {dex_pct}%."
    else:
        l_status = "warn"
        l_verdict = "No live orderbook matched"
        l_detail = "Click Refresh Live Data or configure a CEX/DEX pair to measure real exit slippage."

    wash_d = _safe_decimal(wash_ratio)
    if wash_d is not None and wash_d > Decimal("20"):
        red_flags.append({
            "severity": "medium",
            "title": f"Unusual DEX volume/liquidity ratio ({wash_d.quantize(Decimal('0.1'))}x)",
            "explanation": "24h DEX volume is unusually high compared to pool liquidity — possible wash trading or bot churn.",
            "receipt_id": liq_rcpt,
        })

    # 4. Team & Governance ("Active developers & decentralized voting?")
    commits_90d, gov_rcpt = _latest_metric_with_receipt(receipts, "commits_90d_substantive")
    top3_pct, snap_rcpt = _latest_metric_with_receipt(receipts, "snapshot_top3_voter_pct")
    nakamoto, _ = _latest_metric_with_receipt(receipts, "snapshot_nakamoto_coeff")
    top3_d = _safe_decimal(top3_pct)
    comm_d = _safe_decimal(commits_90d)
    if top3_d is not None and top3_d >= Decimal("60"):
        g_status = "warn"
        g_rcpt = snap_rcpt
        g_verdict = f"Whale-dominated voting ({top3_d.quantize(Decimal('1'))}% top 3)"
        g_detail = f"Top 3 voters cast {top3_d.quantize(Decimal('0.1'))}% of recent governance votes (Nakamoto coeff: {nakamoto or '—'})."
        red_flags.append({
            "severity": "medium",
            "title": f"Centralized governance ({top3_d.quantize(Decimal('0.1'))}% top-3 vote share)",
            "explanation": "A small group of whale wallets controls recent Snapshot governance outcomes.",
            "receipt_id": g_rcpt,
        })
    elif comm_d is not None and comm_d >= Decimal("10"):
        g_status = "ok"
        g_rcpt = gov_rcpt
        g_verdict = f"Active core dev ({int(comm_d)} commits / 90d)"
        g_detail = (
            f"Top 3 voters hold {top3_d.quantize(Decimal('0.1'))}% of votes."
            if top3_d is not None
            else "Consistent substantive engineering commits on public GitHub."
        )
    elif comm_d is not None:
        g_status = "warn"
        g_rcpt = gov_rcpt
        g_verdict = f"Quiet repo ({int(comm_d)} commits / 90d)"
        g_detail = "Low recent commits on the tracked public repo (development may happen on a newer repo or private branch)."
    elif top3_d is not None:
        g_status = "ok"
        g_rcpt = snap_rcpt
        g_verdict = f"Governance checked ({top3_d.quantize(Decimal('1'))}% top-3 share)"
        g_detail = f"Snapshot voting concentration measured (Nakamoto coeff: {nakamoto or '—'})."
    else:
        g_status = "warn"
        g_rcpt = None
        g_verdict = "Governance check pending"
        g_detail = "No GitHub commit or Snapshot voting receipt verified for this asset yet."

    # Merge any high/critical persisted discrepancies not already represented
    seen_titles = {f["title"].lower() for f in red_flags}
    for d in discrepancies:
        sev = d.severity.value.lower()
        if sev not in {"critical", "high"}:
            continue
        t = f"{d.domain.replace('_', ' ').title()}: {d.status.value.replace('_', ' ').lower()}"
        if t.lower() in seen_titles:
            continue
        seen_titles.add(t.lower())
        red_flags.append({
            "severity": "high" if sev == "critical" else "medium",
            "title": t,
            "explanation": d.verified_reality[:200],
            "receipt_id": d.receipt_ids[0] if d.receipt_ids else None,
        })

    checks = [
        {
            "key": "safety",
            "title": "Contract Safety",
            "question": "Can devs rug or change rules?",
            "status": c_status,
            "verdict": c_verdict,
            "detail": c_detail,
            "receipt_id": ctrl_rcpt,
        },
        {
            "key": "economics",
            "title": "Real TVL & Fees",
            "question": "Is the money real or inflated?",
            "status": e_status,
            "verdict": e_verdict,
            "detail": e_detail,
            "receipt_id": econ_rcpt,
        },
        {
            "key": "liquidity",
            "title": "Exit Liquidity",
            "question": "Can you sell $250K safely?",
            "status": l_status,
            "verdict": l_verdict,
            "detail": l_detail,
            "receipt_id": liq_rcpt,
        },
        {
            "key": "governance",
            "title": "Devs & Governance",
            "question": "Active team & fair voting?",
            "status": g_status,
            "verdict": g_verdict,
            "detail": g_detail,
            "receipt_id": g_rcpt,
        },
    ]

    statuses = {c["status"] for c in checks}
    if "crit" in statuses or any(f["severity"] == "high" for f in red_flags):
        risk_level, risk_label = "high", "High Risk"
    elif "warn" in statuses or red_flags:
        risk_level, risk_label = "caution", "Caution — Review Flags"
    else:
        risk_level, risk_label = "low", "Low Risk"

    tvl_txt = f"{_fmt_usd_short(net_tvl)} in real TVL" if net_tvl else "verified on-chain data"
    fee_txt = f" and {_fmt_usd_short(ann_fees)}/yr in fees" if ann_fees else ""
    if risk_level == "high":
        top_issue = red_flags[0]["title"].lower() if red_flags else "critical risk flags"
        headline = f"{entry.name} shows {tvl_txt}{fee_txt}, but carries a high-risk warning: {top_issue}."
    elif risk_level == "caution":
        top_issue = red_flags[0]["title"].lower() if red_flags else "items worth monitoring"
        headline = f"{entry.name} shows {tvl_txt}{fee_txt} — review {len(red_flags) or 1} caution item(s), led by {top_issue}."
    else:
        headline = f"{entry.name} passes all 4 live checks with {tvl_txt}{fee_txt} and no critical red flags detected."

    return {
        "risk_level": risk_level,
        "risk_label": risk_label,
        "chain_label": _friendly_chain_name(entry.chain_id),
        "headline": headline,
        "checks": checks,
        "red_flags": red_flags[:5],
    }


def create_dashboard_app(
    *,
    vault_dir: Path = Path("crux-vault"),
    ledger_path: Path = Path(".crux-runtime/ledger/ledger.jsonl"),
    db_path: Path = Path(".crux-runtime/crux.db"),
    shadow_db_path: Path = Path(".crux-runtime/shadow_ratchet.db"),
) -> FastAPI:
    load_local_env()
    watchdog_ctrl = WatchdogLoopController(vault_dir=vault_dir, db_path=db_path)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        await watchdog_ctrl.stop()

    app = FastAPI(title="Crux v2 Intelligence Console", version="0.2.0", lifespan=lifespan)

    def _collect_resolved_forecasts() -> list[ResolvedForecast]:
        ledger = HashChainLedger(ledger_path)
        commits, resolutions = ledger.list_commits_and_resolutions()
        res_map = {(r["contract_id"], r["pred_id"]): int(r["outcome"]) for r in resolutions}
        return [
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

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        html_path = STATIC_DIR / "index.html"
        return HTMLResponse(html_path.read_text(encoding="utf-8"))

    @app.get("/api/overview")
    async def api_overview() -> dict[str, Any]:
        reg = load_registry(vault_dir)
        dossiers_passed = 0
        total_receipts = 0
        verified_receipts = 0
        court_verdicts = 0

        for slug in reg:
            rcpts = _load_protocol_receipts(vault_dir, slug)
            total_receipts += len(rcpts)
            verified_receipts += sum(1 for r in rcpts if r.status == EvidenceStatus.VERIFIED)
            dossier = vault_dir / "protocols" / slug / "dossier.md"
            if dossier.exists():
                md_text = dossier.read_text(encoding="utf-8")
                rmap = {r.receipt_id: r for r in rcpts}
                if lint_markdown_output(md_text, rmap, now=_dossier_eval_timestamp(md_text)).passed:
                    dossiers_passed += 1
            if (vault_dir / "protocols" / slug / "court_verdict.md").exists():
                court_verdicts += 1

        ledger = HashChainLedger(ledger_path)
        ledger_intact = True
        commits: list[dict] = []
        resolutions: list[dict] = []
        try:
            commits, resolutions = ledger.list_commits_and_resolutions()
        except LedgerTamperError:
            ledger_intact = False

        res_map = {(r["contract_id"], r["pred_id"]): int(r["outcome"]) for r in resolutions}
        resolved_objs = [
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
        cal = compute_calibration_report(resolved_objs)
        store = BiTemporalStore(db_path)
        tel = store.get_telemetry()
        ratchet = ShadowRatchetStore(shadow_db_path)

        return {
            "protocols_total": len(reg),
            "gate_d2_passed": dossiers_passed,
            "court_verdicts_count": court_verdicts,
            "total_receipts": total_receipts,
            "verified_receipts": verified_receipts,
            "ledger": {
                "intact": ledger_intact,
                "commits": len(commits),
                "resolved": cal.n_total,
                "kish_n_eff": str(cal.kish_n_eff),
                "brier_model": str(cal.brier_model),
                "brier_baseline": str(cal.brier_baseline),
                "bss": str(cal.brier_skill_score),
                "ece": str(cal.ece_10bin),
                "murphy_reliability": str(cal.murphy_reliability),
                "murphy_resolution": str(cal.murphy_resolution),
                "murphy_uncertainty": str(cal.murphy_uncertainty),
            },
            "budget": store.get_daily_budget(),
            "mcp_lock": inspect_mcp_lock_status(),
            "watchdog": {
                "total_events": tel.total_events,
                "filtered_zero_llm": tel.filtered_zero_llm,
                "zero_llm_filter_pct": tel.zero_llm_filter_pct,
                "emitted_alerts": tel.emitted_alerts,
                "false_positive_pct": tel.false_positive_pct,
            },
            "ratchet": {
                "n_trials_cumulative": ratchet.get_cumulative_n_trials(),
                "candidates": [
                    {
                        "candidate_id": c.candidate_id,
                        "trial_number": c.trial_number,
                        "status": c.status,
                        "created_at_utc": c.created_at_utc.isoformat(),
                        "resolved_pairs": len(ratchet.get_resolved_pairs(c.candidate_id)),
                    }
                    for c in ratchet.list_candidates()
                ],
            },
        }

    @app.get("/api/protocols")
    async def api_protocols() -> list[dict[str, Any]]:
        reg = load_registry(vault_dir)
        store = BiTemporalStore(db_path)
        items: list[dict[str, Any]] = []
        for slug, entry in reg.items():
            rcpts = _load_protocol_receipts(vault_dir, slug)
            ver = sum(1 for r in rcpts if r.status == EvidenceStatus.VERIFIED)
            dossier_exists = (vault_dir / "protocols" / slug / "dossier.md").exists()
            court_exists = (vault_dir / "protocols" / slug / "court_verdict.md").exists()
            claims = store.list_active_claims(slug)

            # Reuse exact _build_investor_summary risk logic so Watchlist & Token Detail always agree
            discs = _load_protocol_discrepancies(vault_dir, slug, {r.receipt_id for r in rcpts})
            inv_sum = _build_investor_summary(entry, rcpts, discs)
            r_lvl = inv_sum["risk_level"]
            health = "critical" if r_lvl == "high" else ("warn" if r_lvl == "caution" else "verified")
            risk_label = "High Risk" if r_lvl == "high" else ("Caution" if r_lvl == "caution" else "Low Risk")
            slip_250k = _latest_metric(rcpts, "sell_impact_250k_bps")
            items.append(
                {
                    "slug": slug,
                    "name": entry.name,
                    "category": entry.category,
                    "tier": entry.tier,
                    "chain_id": entry.chain_id,
                    "chain_label": _friendly_chain_name(entry.chain_id),
                    "token_address": entry.token_address,
                    "tradoor_deep_link": build_tradoor_deep_link(entry.tradoor_market),
                    "receipts_verified": ver,
                    "receipts_total": len(rcpts),
                    "has_dossier": dossier_exists,
                    "has_court": court_exists,
                    "active_claims": len(claims),
                    "net_tvl_usd": _latest_metric(rcpts, "net_deduplicated_tvl_usd"),
                    "annualized_fees_usd": _latest_metric(rcpts, "annualized_fees_usd"),
                    "sell_impact_250k_bps": slip_250k,
                    "health": health,
                    "risk_label": risk_label,
                }
            )
        return items

    @app.get("/api/protocols/{slug}")
    async def api_protocol_detail(slug: str, monthly_unlock_usd: str = Query("5000000")) -> dict[str, Any]:
        reg = load_registry(vault_dir)
        if slug not in reg:
            raise HTTPException(status_code=404, detail=f"Unknown protocol: {slug}")
        entry = reg[slug]
        proto_dir = vault_dir / "protocols" / slug
        rcpts = _load_protocol_receipts(vault_dir, slug)
        dossier_md = (proto_dir / "dossier.md").read_text(encoding="utf-8") if (proto_dir / "dossier.md").exists() else ""
        court_md = (proto_dir / "court_verdict.md").read_text(encoding="utf-8") if (proto_dir / "court_verdict.md").exists() else ""
        rmap = {r.receipt_id: r for r in rcpts}
        dossier_gate_passed = (
            lint_markdown_output(dossier_md, rmap, now=_dossier_eval_timestamp(dossier_md)).passed
            if dossier_md
            else False
        )
        receipts_fresh_now = (
            lint_markdown_output(dossier_md, rmap).passed if dossier_md else False
        )

        store = BiTemporalStore(db_path)
        claims = [c.model_dump(mode="json") for c in store.list_active_claims(slug)]

        discs = _load_protocol_discrepancies(vault_dir, slug, {r.receipt_id for r in rcpts})
        investor_summary = _build_investor_summary(entry, rcpts, discs)

        sim_data: dict[str, Any] | None = None
        if any(r.status == EvidenceStatus.VERIFIED for r in rcpts):
            scenarios, calc_rcpt = run_mechanism_stress_simulation(
                protocol_slug=slug,
                receipts=rcpts,
                monthly_unlock_usd=monthly_unlock_usd,
                horizon_days=90,
            )
            sim_data = {
                "calc_receipt_id": calc_rcpt.calc_receipt_id,
                "scenarios": [
                    {
                        "scenario_name": s.scenario_name,
                        "projected_net_fees_usd": str(s.projected_net_fees_usd),
                        "projected_unlock_sell_usd": str(s.projected_unlock_sell_usd),
                        "net_flow_balance_usd": str(s.net_flow_balance_usd),
                        "projected_tvl_usd": str(s.projected_tvl_usd),
                        "estimated_exit_slippage_bps": str(s.estimated_exit_slippage_bps),
                        "estimated_exit_slippage_display": _fmt_bps_display(str(s.estimated_exit_slippage_bps)),
                        "solvency_flag": s.solvency_flag,
                    }
                    for s in scenarios
                ],
            }

        return {
            "protocol": entry.model_dump(mode="json"),
            "tradoor_deep_link": build_tradoor_deep_link(entry.tradoor_market),
            "investor_summary": investor_summary,
            "kpis": {
                "gross_tvl_usd": _latest_metric(rcpts, "gross_tvl_usd"),
                "net_tvl_usd": _latest_metric(rcpts, "net_deduplicated_tvl_usd"),
                "excluded_tvl_pct": _latest_metric(rcpts, "excluded_tvl_pct"),
                "annualized_fees_usd": _latest_metric(rcpts, "annualized_fees_usd"),
                "fees_30d_usd": _latest_metric(rcpts, "fees_30d_usd"),
                "revenue_30d_usd": _latest_metric(rcpts, "revenue_30d_usd"),
                "revenue_to_fees_pct": _latest_metric(rcpts, "revenue_to_fees_pct"),
                "fdv_usd": _latest_metric(rcpts, "fdv_usd"),
                "mid_price_usd": _latest_metric(rcpts, "mid_price_usd"),
                "depth_2pct_usd": _latest_metric(rcpts, "cex_depth_plus_minus_2pct_usd"),
                "sell_impact_250k_bps": _latest_metric(rcpts, "sell_impact_250k_bps"),
                "dex_sell_impact_50k_bps": _latest_metric(rcpts, "dex_sell_impact_50k_bps"),
                "elr_250k": _latest_metric(rcpts, "executable_liquidity_ratio_250k"),
                "proxy_standard": _latest_metric(rcpts, "proxy_standard"),
                "is_token_2022": _latest_metric(rcpts, "is_token_2022"),
                "mint_authority_active": _latest_metric(rcpts, "mint_authority_active"),
                "program_upgradeable": _latest_metric(rcpts, "program_upgradeable"),
                "extension_count": _latest_metric(rcpts, "extension_count"),
                "commits_90d_substantive": _latest_metric(rcpts, "commits_90d_substantive"),
                "snapshot_top3_voter_pct": _latest_metric(rcpts, "snapshot_top3_voter_pct"),
                "snapshot_nakamoto_coeff": _latest_metric(rcpts, "snapshot_nakamoto_coeff"),
            },
            "dossier_markdown": dossier_md,
            "dossier_gate_d2_passed": dossier_gate_passed,
            "receipts_fresh_now": receipts_fresh_now,
            "court_markdown": court_md,
            "receipts": [r.model_dump(mode="json") for r in rcpts],
            "active_claims": claims,
            "simulation": sim_data,
        }

    @app.get("/api/contagion")
    async def api_contagion(origin: str = Query("oracle:chainlink")) -> dict[str, Any]:
        g = ContagionGraph()
        g.ingest_vault_shared_admins(vault_dir)
        hits, elapsed_ms = g.query_blast_radius(origin)
        chokepoints = g.top_systemic_chokepoints(limit=10)
        all_edges = [
            {"source": r[0], "target": r[1], "type": r[2], "weight": float(r[3]), "note": r[4]}
            for r in g.conn.execute("SELECT source_node, target_protocol, dependency_type, exposure_weight, evidence_note FROM contagion_edges").fetchall()
        ]
        return {
            "origin": origin,
            "elapsed_ms": elapsed_ms,
            "hits": [
                {
                    "target_protocol": h.target_protocol,
                    "hop_depth": h.hop_depth,
                    "compounded_exposure": h.compounded_exposure,
                    "dependency_path": h.dependency_path,
                    "dependency_types": h.dependency_types,
                }
                for h in hits
            ],
            "chokepoints": [{"node": c[0], "exposed_count": c[1], "cumulative_exposure": c[2]} for c in chokepoints],
            "edges": all_edges,
        }

    @app.get("/api/ledger")
    async def api_ledger() -> dict[str, Any]:
        ledger = HashChainLedger(ledger_path)
        try:
            commits, resolutions = ledger.list_commits_and_resolutions()
            enriched: list[dict[str, Any]] = []
            for c in list(reversed(commits))[:40]:
                c_copy = dict(c)
                preds = []
                for p in c.get("falsifiable_predictions") or []:
                    p_copy = dict(p)
                    p_copy["p_model_pct"] = _fmt_prob_pct(p.get("p_model"), "1")
                    p_copy["p_baseline_pct"] = _fmt_prob_pct(p.get("p_baseline"), "1")
                    preds.append(p_copy)
                c_copy["falsifiable_predictions"] = preds
                enriched.append(c_copy)
            return {"intact": True, "commits": enriched, "resolutions": resolutions}
        except LedgerTamperError as exc:
            return {"intact": False, "error": str(exc), "commits": [], "resolutions": []}

    @app.get("/api/mcp-status")
    async def api_mcp_status() -> dict[str, Any]:
        return inspect_mcp_lock_status()

    @app.get("/api/baselines")
    async def api_baselines(query: str = Query("bitcoin"), currency: str = Query("BTC")) -> list[dict[str, Any]]:
        results = await asyncio.gather(
            fetch_polymarket_baseline(query=query),
            fetch_kalshi_baseline(),
            fetch_deribit_implied_prob(currency=currency),
            return_exceptions=True,
        )
        out: list[dict[str, Any]] = []
        for res in results:
            if isinstance(res, Exception) or res is None:
                continue
            out.append(
                {
                    "venue": res.venue,
                    "market_id": res.market_id,
                    "question": res.question,
                    "p_baseline": str(res.p_baseline),
                    "p_baseline_pct": _fmt_prob_pct(res.p_baseline, "0.1"),
                    "liquidity_or_oi_usd": str(res.liquidity_or_oi_usd),
                    "receipt_id": res.receipt.receipt_id,
                    "metrics": res.receipt.extracted_metrics,
                }
            )
        return out

    @app.post("/api/actions/audit/{slug}")
    async def api_run_audit(slug: str, llm: bool = Query(True)) -> dict[str, Any]:
        reg = load_registry(vault_dir)
        if slug not in reg:
            raise HTTPException(status_code=404, detail=f"Unknown protocol: {slug}")
        path, rcpts, discs, used_model = await _run_audit_async(
            reg[slug],
            vault_dir=vault_dir,
            ledger_path=ledger_path,
            raw_query=None,
            commit_forecast=True,
            enable_llm=llm,
        )
        return {
            "status": "ok",
            "dossier": str(path),
            "receipts_verified": sum(1 for r in rcpts if r.status == EvidenceStatus.VERIFIED),
            "receipts_total": len(rcpts),
            "flags": len(discs),
            "model": used_model,
        }

    @app.post("/api/actions/court/{slug}")
    async def api_run_court(slug: str) -> dict[str, Any]:
        reg = load_registry(vault_dir)
        if slug not in reg:
            raise HTTPException(status_code=404, detail=f"Unknown protocol: {slug}")
        entry = reg[slug]
        proto_dir = vault_dir / "protocols" / slug
        rcpts = _load_protocol_receipts(vault_dir, slug)
        if not rcpts:
            _, rcpts, _, _ = await _run_audit_async(
                entry,
                vault_dir=vault_dir,
                ledger_path=ledger_path,
                raw_query=None,
                commit_forecast=False,
            )

        # Deduplicate keeping the newest VERIFIED receipt per (verifier_name, source_id)
        latest_by_source: dict[tuple[str, str], EvidenceReceipt] = {}
        for r in rcpts:
            key = (r.verifier_name, r.source_id)
            prev = latest_by_source.get(key)
            if prev is None or (prev.status != EvidenceStatus.VERIFIED and r.status == EvidenceStatus.VERIFIED):
                latest_by_source[key] = r
        selected_rcpts = list(latest_by_source.values())
        selected_ids = {r.receipt_id for r in selected_rcpts}

        # Load persisted discrepancies.jsonl matching selected receipts & narratives.json if present
        discs: list[DiscrepancyRecord] = []
        disc_file = proto_dir / "discrepancies.jsonl"
        if disc_file.exists():
            for line in disc_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        d_obj = DiscrepancyRecord.model_validate_json(line)
                        if not d_obj.receipt_ids or any(rid in selected_ids for rid in d_obj.receipt_ids):
                            discs.append(d_obj)
                    except Exception:
                        continue
        narratives: list[QuarantinedNarrative] = []
        narr_file = proto_dir / "narratives.json"
        if narr_file.exists():
            try:
                narratives = [
                    QuarantinedNarrative.model_validate(item)
                    for item in json.loads(narr_file.read_text(encoding="utf-8"))
                ]
            except Exception:
                narratives = []

        masked = mask_user_query(protocol_slug=slug, canonical_asset=entry.to_canonical_asset())
        res = await run_crux_court(
            entry=entry,
            masked=masked,
            receipts=selected_rcpts,
            discrepancies=discs,
            narratives=narratives,
        )
        # Gate D2 fail-closed: only persist court_verdict.md, contract JSON & hash-chained ledger commit on D2 pass
        ledger_committed = False
        if res.passed_gate_d2:
            (proto_dir / "court_verdict.md").write_text(res.full_report_markdown, encoding="utf-8")
            if res.forecast_contract is not None:
                cdir = proto_dir / "contracts"
                cdir.mkdir(parents=True, exist_ok=True)
                (cdir / f"{res.forecast_contract.contract_id}.json").write_text(
                    res.forecast_contract.model_dump_json(indent=2),
                    encoding="utf-8",
                )
                ledger = HashChainLedger(ledger_path)
                ledger.commit_contract(res.forecast_contract)
                ledger_committed = True
                try:
                    shadow = ShadowRatchetStore(shadow_db_path)
                    for pred in res.forecast_contract.predictions:
                        shadow.record_live_shadow_forecast_for_active_candidates(
                            forecast_key=f"{res.forecast_contract.contract_id}:{pred.pred_id}",
                            protocol_slug=slug,
                            observed_at_utc=res.forecast_contract.created_at_utc,
                            p_champion=pred.p_model,
                            p_baseline=pred.p_baseline,
                        )
                except Exception:
                    pass
        return {
            "status": "ok",
            "blue_d1": res.blue.passed_gate_d1,
            "red_d1": res.red.passed_gate_d1,
            "judge_model": res.judge_model,
            "judge_d2": res.passed_gate_d2,
            "ledger_committed": ledger_committed,
            "elapsed_sec": res.elapsed_sec,
            "estimated_cost_usd": res.estimated_cost_usd,
            "quant_calc_id": res.quant_calc_receipt.calc_receipt_id if res.quant_calc_receipt else None,
            "contract_id": res.forecast_contract.contract_id if res.forecast_contract else None,
            "cruxes_count": len(res.unresolved_cruxes),
        }

    @app.post("/api/protocols")
    async def api_add_protocol(req: AddProtocolRequest) -> dict[str, Any]:
        """Validate and persist a custom canonical protocol into registry.yaml (+ optional immediate audit)."""
        def _clean_opt(val: str | None) -> str | None:
            return val.strip() if isinstance(val, str) and val.strip() else None

        try:
            entry = ProtocolEntry(
                slug=req.slug.strip().lower(),
                name=req.name.strip(),
                category=req.category.strip().lower(),
                tier=req.tier.strip().lower(),
                chain_id=req.chain_id.strip(),
                token_address=req.token_address.strip(),
                defillama_slug=_clean_opt(req.defillama_slug),
                github_repo=_clean_opt(req.github_repo),
                snapshot_space=_clean_opt(req.snapshot_space),
                cex_symbol=_clean_opt(req.cex_symbol),
                tradoor_market=_clean_opt(req.tradoor_market),
                hyperliquid_coin=_clean_opt(req.hyperliquid_coin),
                expected_decimals=req.expected_decimals,
            )
            saved = append_protocol_to_registry(entry, vault_dir=vault_dir)
        except ValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            msg = str(exc)
            code = 409 if "already" in msg.lower() else 400
            raise HTTPException(status_code=code, detail=msg) from exc

        audit_summary: dict[str, Any] | None = None
        if req.run_audit:
            path, rcpts, discs, used_model = await _run_audit_async(
                saved,
                vault_dir=vault_dir,
                ledger_path=ledger_path,
                raw_query=None,
                commit_forecast=True,
                enable_llm=True,
            )
            audit_summary = {
                "dossier": str(path),
                "receipts_verified": sum(1 for r in rcpts if r.status == EvidenceStatus.VERIFIED),
                "receipts_total": len(rcpts),
                "flags": len(discs),
                "model": used_model,
            }

        return {
            "status": "ok",
            "protocol": saved.model_dump(mode="json"),
            "tradoor_deep_link": build_tradoor_deep_link(saved.tradoor_market),
            "audit": audit_summary,
        }

    @app.get("/api/watchdog/status")
    async def api_watchdog_status(limit: int = Query(20, ge=1, le=50)) -> dict[str, Any]:
        store = BiTemporalStore(db_path)
        return watchdog_ctrl.snapshot(store, limit=limit)

    @app.post("/api/actions/watchdog/toggle")
    async def api_watchdog_toggle(req: WatchdogToggleRequest) -> dict[str, Any]:
        if req.enabled:
            await watchdog_ctrl.start(interval_sec=req.interval_sec, slugs=req.slugs, notify=req.notify)
        else:
            await watchdog_ctrl.stop()
        store = BiTemporalStore(db_path)
        return watchdog_ctrl.snapshot(store)

    @app.post("/api/actions/resolve")
    async def api_resolve_forecasts(dry_run: bool = Query(True)) -> dict[str, Any]:
        previews = await resolve_open_predictions(
            ledger_path=ledger_path,
            vault_dir=vault_dir,
            dry_run=dry_run,
        )
        due_count = sum(1 for p in previews if p.due)
        committed_count = sum(1 for p in previews if p.due and p.outcome is not None and not dry_run)
        return {
            "status": "ok",
            "dry_run": dry_run,
            "checked": len(previews),
            "due_count": due_count,
            "committed_count": committed_count,
            "previews": [
                {
                    "contract_id": p.contract_id,
                    "pred_id": p.pred_id,
                    "protocol_slug": p.protocol_slug,
                    "due": p.due,
                    "resolve_at_utc": p.resolve_at_utc,
                    "outcome": p.outcome,
                    "receipt_id": p.receipt_id,
                    "note": p.note,
                }
                for p in previews[:30]
            ],
        }

    @app.post("/api/actions/ratchet/propose")
    async def api_ratchet_propose(req: RatchetProposeRequest | None = None) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        base_playbook = vault_dir / "playbooks" / "forensic-base.md"
        cand_dir = vault_dir / "playbooks" / "candidates"
        cand_dir.mkdir(parents=True, exist_ok=True)
        ratchet = ShadowRatchetStore(shadow_db_path)
        next_trial = ratchet.get_cumulative_n_trials() + 1
        cand_id = f"cand-{now.strftime('%Y%m%d-%H%M%S')}-t{next_trial}"
        cand_path = cand_dir / f"{cand_id}.md"
        base_text = base_playbook.read_text(encoding="utf-8") if base_playbook.exists() else "# Crux Forensic Playbook\n"
        custom_note = (req.note.strip() if req and req.note else "") or (
            "Prospective forward-only challenger candidate registered via Crux Console (Gate V5.1: zero back-replay)."
        )
        patch_block = (
            f"\n\n## Prospective Shadow Candidate (`{cand_id}` — HUMAN PR APPROVAL REQUIRED)\n"
            f"- **Created (UTC):** {now.strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
            f"- **Hypothesis / Refinement:** {custom_note}\n"
            "- **Anti-Leakage Invariant (Gate V5.1):** Strictly forward out-of-sample evaluation only.\n"
        )
        cand_path.write_text(base_text.rstrip() + patch_block, encoding="utf-8")
        cand = ratchet.register_candidate(
            candidate_id=cand_id,
            parent_playbook=str(base_playbook),
            candidate_path=cand_path,
            created_at_utc=now,
        )
        return {
            "status": "ok",
            "candidate_id": cand.candidate_id,
            "trial_number": cand.trial_number,
            "created_at_utc": cand.created_at_utc.isoformat(),
            "candidate_path": str(cand_path),
            "playbook_sha256": cand.playbook_sha256,
        }

    @app.post("/api/actions/ratchet/postmortem")
    async def api_ratchet_postmortem() -> dict[str, Any]:
        resolved_objs = _collect_resolved_forecasts()
        ratchet = ShadowRatchetStore(shadow_db_path)
        cand, cand_path = draft_meta_postmortem_pr(
            resolved_forecasts=resolved_objs,
            base_playbook_path=vault_dir / "playbooks" / "forensic-base.md",
            candidates_dir=vault_dir / "playbooks" / "candidates",
            store=ratchet,
        )
        excerpt = "\n".join(cand_path.read_text(encoding="utf-8").splitlines()[-14:])
        return {
            "status": "ok",
            "candidate_id": cand.candidate_id,
            "trial_number": cand.trial_number,
            "resolved_analyzed": len(resolved_objs),
            "candidate_path": str(cand_path),
            "created_at_utc": cand.created_at_utc.isoformat(),
            "excerpt": excerpt,
        }

    @app.post("/api/actions/ratchet/evaluate/{candidate_id}")
    async def api_ratchet_evaluate(candidate_id: str) -> dict[str, Any]:
        ratchet = ShadowRatchetStore(shadow_db_path)
        try:
            cand = ratchet.get_candidate(candidate_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        pairs = ratchet.get_resolved_pairs(cand.candidate_id)
        dec = evaluate_candidate_promotion(
            candidate_id=cand.candidate_id,
            pairs=pairs,
            n_trials_cumulative=ratchet.get_cumulative_n_trials(),
        )
        return {
            "status": "ok",
            "candidate_id": dec.candidate_id,
            "approved_for_human_pr": dec.approved_for_human_pr,
            "n_resolved": dec.n_resolved,
            "n_trials_cumulative": dec.n_trials_cumulative,
            "kish_n_eff": str(dec.challenger_report.kish_n_eff),
            "challenger_bss": str(dec.challenger_report.brier_skill_score),
            "champion_bss": str(dec.champion_report.brier_skill_score),
            "challenger_ece": str(dec.challenger_report.ece_10bin),
            "dsr_probability": dec.dsr_probability,
            "blocking_reasons": dec.blocking_reasons,
        }

    @app.post("/api/actions/watch-once")
    async def api_watch_once(
        slugs: str | None = Query(None),
        dry_run: bool = Query(False),
    ) -> dict[str, Any]:
        store = BiTemporalStore(db_path)
        pipe = MaterialityFilterPipeline(store)
        s_list = [s.strip() for s in slugs.split(",") if s.strip()] if slugs else None
        res = await execute_watch_sweep_with_actions(
            store=store,
            pipeline=pipe,
            vault_dir=vault_dir,
            slugs=s_list,
            llm_patch=False,
            dry_run=dry_run,
        )
        summary: dict[str, Any] = {
            "protocols": res.protocols,
            "seeded_claims": res.seeded_claims,
            "events_generated": res.events_generated,
            "admitted": res.admitted,
            "patches_committed": res.patches_committed,
            "alerts_sent": res.alerts_sent,
            "btc_delta_pct": res.btc_delta_pct,
        }
        watchdog_ctrl.record_cycle(summary, source="manual_sweep", slugs=s_list)
        return summary

    return app
