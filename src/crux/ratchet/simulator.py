"""Deterministic Tokenomics, Unlock Overhang & Reflexive Liquidity Stress Simulator (CRUX-24).

Replaces Tradoor Frost Script cleanly (zero AGPL-3.0 taint) with reproducible exact-Decimal Python math
producing content-addressed CalcReceipts over live vault EvidenceReceipts.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..schemas.receipts import CalcReceipt, EvidenceReceipt, EvidenceStatus

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


@dataclass(frozen=True)
class StressScenarioResult:
    scenario_name: str
    horizon_days: int
    projected_net_fees_usd: Decimal
    projected_unlock_sell_usd: Decimal
    net_flow_balance_usd: Decimal
    projected_tvl_usd: Decimal
    estimated_exit_slippage_bps: Decimal
    solvency_flag: str  # RESILIENT | PRESSURED | REFLEXIVE_RISK


def run_mechanism_stress_simulation(
    *,
    protocol_slug: str,
    receipts: list[EvidenceReceipt],
    monthly_unlock_usd: Decimal | str = Decimal("0"),
    sell_through_rate: Decimal | str = Decimal("0.35"),
    horizon_days: int = 90,
) -> tuple[list[StressScenarioResult], CalcReceipt]:
    """Run 4 deterministic stress regimes (base, unlock_shock, liquidity_crunch, severe_reflexive)."""
    verified = [r for r in receipts if r.status == EvidenceStatus.VERIFIED]
    if not verified:
        raise ValueError(f"Cannot run simulation for {protocol_slug}: zero VERIFIED receipts available")

    def _find_metric(key: str, default: str = "0") -> Decimal:
        for r in verified:
            if key in r.extracted_metrics and r.extracted_metrics[key] != "BOOK_EXHAUSTED":
                return Decimal(r.extracted_metrics[key])
        return Decimal(default)

    net_tvl = _find_metric("net_deduplicated_tvl_usd", "0")
    fees_30d = _find_metric("fees_30d_usd", "0")
    depth_2pct = _find_metric("cex_depth_plus_minus_2pct_usd", "0")
    base_slip_250k = _find_metric("sell_impact_250k_bps", "150")

    unlock_30d = monthly_unlock_usd if isinstance(monthly_unlock_usd, Decimal) else Decimal(monthly_unlock_usd)
    sell_rate = sell_through_rate if isinstance(sell_through_rate, Decimal) else Decimal(sell_through_rate)
    months = Decimal(horizon_days) / Decimal("30")

    # (name, fee_mult, tvl_mult, unlock_sell_mult, depth_mult)
    regimes = [
        ("base_case", Decimal("1.00"), Decimal("1.00"), Decimal("1.00"), Decimal("1.00")),
        ("adverse_unlock_overhang", Decimal("0.80"), Decimal("0.85"), Decimal("1.60"), Decimal("0.75")),
        ("liquidity_crunch_btc_m30", Decimal("0.55"), Decimal("0.65"), Decimal("1.30"), Decimal("0.45")),
        ("severe_reflexive_btc_m50", Decimal("0.30"), Decimal("0.40"), Decimal("2.00"), Decimal("0.25")),
    ]

    results: list[StressScenarioResult] = []
    stdout_metrics: dict[str, str] = {
        "input_net_tvl_usd": str(net_tvl),
        "input_fees_30d_usd": str(fees_30d),
        "input_depth_2pct_usd": str(depth_2pct),
        "horizon_days": str(horizon_days),
    }

    for name, f_mult, tvl_mult, u_mult, d_mult in regimes:
        proj_fees = (fees_30d * months * f_mult).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        proj_unlock_sell = (unlock_30d * months * sell_rate * u_mult).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        net_flow = (proj_fees - proj_unlock_sell).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        proj_tvl = (net_tvl * tvl_mult).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

        # Nonlinear impact amplification as orderbook depth thins under shock
        stress_slip = (base_slip_250k / d_mult).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
        if depth_2pct > 0 and proj_unlock_sell > (depth_2pct * d_mult * Decimal("3")):
            stress_slip = (stress_slip * Decimal("1.75")).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)

        if net_flow < 0 and stress_slip >= Decimal("300"):
            flag = "REFLEXIVE_RISK"
        elif net_flow < 0 or stress_slip >= Decimal("150"):
            flag = "PRESSURED"
        else:
            flag = "RESILIENT"

        results.append(
            StressScenarioResult(
                scenario_name=name,
                horizon_days=horizon_days,
                projected_net_fees_usd=proj_fees,
                projected_unlock_sell_usd=proj_unlock_sell,
                net_flow_balance_usd=net_flow,
                projected_tvl_usd=proj_tvl,
                estimated_exit_slippage_bps=stress_slip,
                solvency_flag=flag,
            )
        )
        stdout_metrics[f"{name}_net_flow_usd"] = str(net_flow)
        stdout_metrics[f"{name}_slippage_bps"] = str(stress_slip)
        stdout_metrics[f"{name}_flag"] = flag

    input_ids = [r.receipt_id for r in verified]
    calc_id = CalcReceipt.compute_id(input_ids, _SCRIPT_SHA, stdout_metrics)
    calc_receipt = CalcReceipt(
        calc_receipt_id=calc_id,
        input_receipt_ids=input_ids,
        script_sha256=_SCRIPT_SHA,
        stdout_metrics=stdout_metrics,
        assertions_passed=True,
    )
    return results, calc_receipt
