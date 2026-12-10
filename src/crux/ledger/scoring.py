"""Unconditional Brier Score, Brier Skill Score (BSS), Murphy Decomposition, 10-bin ECE, and Kish N_eff (Gate V4.3)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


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
    sum_w = sum(Decimal(c) for c in counts_by_proto.values())
    sum_w2 = sum(Decimal(c) ** 2 for c in counts_by_proto.values())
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
