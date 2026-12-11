"""Unconditional Brier Score, Brier Skill Score (BSS), Murphy Decomposition, 10-bin ECE, and Kish N_eff (Gate V4.3)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from ..schemas.opportunity import EngineAttributionRow, SignalEngine


@dataclass(frozen=True)
class ResolvedForecast:
    contract_id: str
    pred_id: str
    protocol_slug: str
    p_model: Decimal
    p_baseline: Decimal
    outcome: int  # Strictly 0 or 1 — zero INVALIDATED_EARLY exclusion loophole


@dataclass(frozen=True)
class CalibrationReport:
    n_total: int
    kish_n_eff: Decimal
    brier_model: Decimal
    brier_baseline: Decimal
    brier_skill_score: Decimal
    ece_10bin: Decimal
    murphy_reliability: Decimal = Decimal("0.0000")
    murphy_resolution: Decimal = Decimal("0.0000")
    murphy_uncertainty: Decimal = Decimal("0.0000")


def compute_calibration_report(forecasts: list[ResolvedForecast]) -> CalibrationReport:
    """Compute exact Brier, BSS vs baseline, 10-bin ECE, Murphy decomposition, and cluster-adjusted Kish N_eff."""
    if not forecasts:
        return CalibrationReport(
            n_total=0,
            kish_n_eff=Decimal("0"),
            brier_model=Decimal("0"),
            brier_baseline=Decimal("0"),
            brier_skill_score=Decimal("0"),
            ece_10bin=Decimal("0"),
            murphy_reliability=Decimal("0"),
            murphy_resolution=Decimal("0"),
            murphy_uncertainty=Decimal("0"),
        )

    n = Decimal(len(forecasts))
    brier_m = sum((f.p_model - Decimal(f.outcome)) ** 2 for f in forecasts) / n
    brier_b = sum((f.p_baseline - Decimal(f.outcome)) ** 2 for f in forecasts) / n
    bss = Decimal("1") - (brier_m / brier_b) if brier_b > 0 else Decimal("0")

    # Base rate o_bar and Murphy uncertainty = o_bar * (1 - o_bar)
    o_bar = sum(Decimal(f.outcome) for f in forecasts) / n
    murphy_unc = o_bar * (Decimal("1") - o_bar)

    # 10-bin Expected Calibration Error (ECE)
    ece = Decimal("0")
    for b in range(10):
        lo = Decimal(b) / Decimal("10")
        hi = Decimal(b + 1) / Decimal("10")
        bucket = [
            f for f in forecasts
            if (lo <= f.p_model < hi) or (b == 9 and f.p_model == Decimal("1"))
        ]
        if not bucket:
            continue
        bn = Decimal(len(bucket))
        avg_conf = sum(f.p_model for f in bucket) / bn
        avg_acc = sum(Decimal(f.outcome) for f in bucket) / bn
        weight = bn / n
        ece += weight * abs(avg_conf - avg_acc)

    # Exact Murphy (1973) calibration-vs-discrimination decomposition grouped by unique p_model
    # Preserves exact identity: Brier = Reliability - Resolution + Uncertainty (zero binning residual)
    by_prob: dict[Decimal, list[int]] = {}
    for f in forecasts:
        by_prob.setdefault(f.p_model, []).append(f.outcome)
    murphy_rel = Decimal("0")
    murphy_res = Decimal("0")
    for p_val, outcomes in by_prob.items():
        kn = Decimal(len(outcomes))
        avg_o = sum(Decimal(o) for o in outcomes) / kn
        weight = kn / n
        murphy_rel += weight * ((p_val - avg_o) ** 2)
        murphy_res += weight * ((avg_o - o_bar) ** 2)

    # Cluster-adjusted Kish effective sample size across protocols (prevents correlated token inflation)
    counts_by_proto: dict[str, int] = {}
    for f in forecasts:
        counts_by_proto[f.protocol_slug] = counts_by_proto.get(f.protocol_slug, 0) + 1
    sum_w = sum((Decimal(c) for c in counts_by_proto.values()), Decimal("0"))
    sum_w2 = sum((Decimal(c) ** 2 for c in counts_by_proto.values()), Decimal("0"))
    kish = (sum_w ** 2) / sum_w2 if sum_w2 > 0 else Decimal("0")

    return CalibrationReport(
        n_total=len(forecasts),
        kish_n_eff=kish.quantize(Decimal("0.01")),
        brier_model=brier_m.quantize(Decimal("0.0001")),
        brier_baseline=brier_b.quantize(Decimal("0.0001")),
        brier_skill_score=bss.quantize(Decimal("0.0001")),
        ece_10bin=ece.quantize(Decimal("0.0001")),
        murphy_reliability=murphy_rel.quantize(Decimal("0.0001")),
        murphy_resolution=murphy_res.quantize(Decimal("0.0001")),
        murphy_uncertainty=murphy_unc.quantize(Decimal("0.0001")),
    )


def compute_opportunity_return_metrics(
    *,
    direction: str,
    entry_price_usd: Decimal,
    exit_price_usd: Decimal,
    btc_entry_price_usd: Decimal,
    btc_exit_price_usd: Decimal,
) -> tuple[Decimal, Decimal, int]:
    """Compute exact Decimal (raw_return_pct, excess_vs_btc_pct, outcome) for a matured setup.

    `excess_vs_btc_pct = raw_return_pct - btc_return_pct` answers directly whether taking the setup
    outperformed simply holding BTC over the identical window (Long: token_ret - btc_ret;
    Short: (-token_ret) - btc_ret). Outcome = 1 iff excess_vs_btc_pct > 0.
    """
    if entry_price_usd <= Decimal("0") or btc_entry_price_usd <= Decimal("0"):
        raise ValueError("Entry and BTC benchmark prices must be positive")
    token_ret_pct = ((exit_price_usd - entry_price_usd) / entry_price_usd) * Decimal("100")
    btc_ret_pct = ((btc_exit_price_usd - btc_entry_price_usd) / btc_entry_price_usd) * Decimal("100")
    raw_ret_pct = (-token_ret_pct) if "SHORT" in direction.upper() else token_ret_pct
    excess_pct = raw_ret_pct - btc_ret_pct
    raw_q = raw_ret_pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    excess_q = excess_pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    outcome = 1 if excess_q > Decimal("0") else 0
    return raw_q, excess_q, outcome


def compute_engine_attribution(
    commits: list[dict[str, Any]],
    resolutions: list[dict[str, Any]],
    *,
    prune_min_resolved: int = 15,
) -> list[EngineAttributionRow]:
    """Compute per-alpha-engine track record & auto-flag PROBATION / PRUNE when excess < 0 at n >= 15."""
    res_by_setup = {str(r["setup_id"]): r for r in resolutions if "setup_id" in r}
    all_engines = [
        SignalEngine.HL_WHALES.value,
        SignalEngine.FEE_BREAKOUTS.value,
        SignalEngine.GOV_CATALYSTS.value,
        SignalEngine.CEX_FLOWS.value,
        SignalEngine.MULTI_ENGINE.value,
    ]
    buckets: dict[str, dict[str, Any]] = {
        eng: {"total": 0, "resolved": [], "open": 0} for eng in all_engines
    }

    for c in commits:
        eng = str(c.get("primary_engine") or SignalEngine.HL_WHALES.value)
        if eng not in buckets:
            buckets[eng] = {"total": 0, "resolved": [], "open": 0}
        buckets[eng]["total"] += 1
        sid = str(c.get("setup_id") or "")
        if sid in res_by_setup:
            buckets[eng]["resolved"].append(res_by_setup[sid])
        else:
            buckets[eng]["open"] += 1

    # Also include any resolution whose commit wasn't passed separately
    seen_commit_ids = {str(c.get("setup_id") or "") for c in commits}
    for r in resolutions:
        sid = str(r.get("setup_id") or "")
        if sid and sid not in seen_commit_ids:
            eng = str(r.get("primary_engine") or SignalEngine.HL_WHALES.value)
            buckets.setdefault(eng, {"total": 0, "resolved": [], "open": 0})
            buckets[eng]["total"] += 1
            buckets[eng]["resolved"].append(r)

    rows: list[EngineAttributionRow] = []
    for eng, b in buckets.items():
        resolved_list: list[dict[str, Any]] = b["resolved"]
        n_res = len(resolved_list)
        if n_res == 0:
            rows.append(
                EngineAttributionRow(
                    engine=eng,
                    total_calls=int(b["total"]),
                    resolved_calls=0,
                    open_calls=int(b["open"]),
                    win_rate_pct=None,
                    avg_excess_vs_btc_pct=None,
                    avg_raw_return_pct=None,
                    status="CALIBRATING",
                )
            )
            continue

        wins = sum(1 for r in resolved_list if int(r.get("outcome", 0)) == 1)
        win_rate = ((Decimal(wins) / Decimal(n_res)) * Decimal("100")).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_EVEN
        )
        avg_excess = (
            sum((Decimal(str(r["excess_vs_btc_pct"])) for r in resolved_list), Decimal("0")) / Decimal(n_res)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        avg_raw = (
            sum((Decimal(str(r["raw_return_pct"])) for r in resolved_list), Decimal("0")) / Decimal(n_res)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

        if n_res >= prune_min_resolved and avg_excess < Decimal("0"):
            status = "PROBATION / PRUNE"
        elif n_res >= 5:
            status = "ACTIVE"
        else:
            status = "CALIBRATING"

        rows.append(
            EngineAttributionRow(
                engine=eng,
                total_calls=int(b["total"]),
                resolved_calls=n_res,
                open_calls=int(b["open"]),
                win_rate_pct=win_rate,
                avg_excess_vs_btc_pct=avg_excess,
                avg_raw_return_pct=avg_raw,
                status=status,
            )
        )
    return rows
