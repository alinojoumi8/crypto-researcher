"""Fast 1-Pass Blind Bear Adversarial Counter-Thesis (Gate D2 Enforced, ~$0.002/card).

Runs on `Score >= 70` setups to answer one question sharply:
"How do you lose money on this exact setup?"
Explicitly bans lazy macro boilerplate ("crypto is volatile", "DYOR", "market conditions")
and runs Universal Gate D2 (`lint_markdown_output`) fail-closed before accepting LLM output.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal

from ..gates.citation_linter import lint_markdown_output
from ..llm import BudgetExceededError, chat_completion
from ..schemas.opportunity import LinkageStatus, OpportunitySetup, SetupDirection
from ..schemas.receipts import EvidenceReceipt

_BANNED_BOILERPLATE_RE = re.compile(
    r"\b(?:crypto\s+is\s+(?:highly\s+)?volatile|do\s+your\s+own\s+research|dyor|not\s+financial\s+advice|"
    r"always\s+manage\s+(?:your\s+)?risk|market\s+conditions\s+could\s+change|past\s+performance\s+is\s+not)\b",
    re.IGNORECASE,
)


def build_deterministic_bear_risk(setup: OpportunitySetup) -> str:
    """Zero-LLM fail-closed Bear counter-thesis citing ONLY verified setup metrics & receipt IDs."""
    rid = setup.receipt_ids[0]
    m = setup.metrics
    reasons: list[str] = []

    if setup.linkage_status == LinkageStatus.PERP_ONLY_UNLINKED:
        reasons.append(
            f"Perp-only unlinked asset: on-chain tokenomics/admin controls are unverified; signal relies solely on perp positioning [{rid}]."
        )
    if setup.traps_detected:
        reasons.append(f"Forensic trap flags active ({', '.join(setup.traps_detected[:2])}) [{rid}].")

    if "hl_funding_8h_bps" in m:
        f_bps = m["hl_funding_8h_bps"]
        if setup.direction == SetupDirection.LONG:
            reasons.append(
                f"Crowded positioning unwind risk: 8h funding sits at {f_bps} bps and whale books can flip intraday without warning [{rid}]."
            )
        else:
            reasons.append(
                f"Short-squeeze blow-off risk: elevated {f_bps} bps funding can stay extreme during momentum squeezes before mean-reverting [{rid}]."
            )
    elif "fees_7d_usd" in m:
        fees_fmt = f"{Decimal(m['fees_7d_usd']):,.2f}"
        reasons.append(
            f"Temporary fee spike risk: ${fees_fmt} in 7d fees can revert sharply if incentive farming or one-off volatility fades [{rid}]."
        )
    elif "catalyst_type" in m:
        reasons.append(
            f"Governance execution lag: {m['catalyst_type'].replace('_', ' ')} proposals frequently stall on quorum, delegate pushback, or timelock delays [{rid}]."
        )

    if not reasons:
        reasons.append(f"Liquidity and execution risk: {setup.invalidation.condition} [{rid}].")

    return " ".join(reasons[:2])[:420]


async def run_blind_bear_check(
    setup: OpportunitySetup,
    *,
    receipt_store: dict[str, EvidenceReceipt],
    use_llm: bool = True,
) -> tuple[str, bool]:
    """Run 1-pass Blind Bear counter-thesis under Universal Gate D2 with deterministic fallback.

    Returns `(bear_risk_text, passed_gate_d2)`.
    """
    deterministic = build_deterministic_bear_risk(setup)
    if not use_llm:
        lint = lint_markdown_output(deterministic, receipt_store, now=datetime.now(timezone.utc))
        return deterministic, lint.passed

    rid_list = ", ".join(f"[{r}]" for r in setup.receipt_ids)
    metrics_lines = "\n".join(f"- {k}: {v}" for k, v in sorted(setup.metrics.items())[:12])
    system_prompt = (
        "You are a ruthless Blind Bear short-seller reviewing a proposed crypto trade setup. "
        "Your ONLY job is to state in 2 tight sentences (max 55 words) the sharpest, concrete mechanism "
        "that makes this exact trade lose money. "
        "RULES:\n"
        "1. NEVER write generic disclaimers like 'crypto is volatile', 'market conditions could change', 'DYOR', or 'manage risk'.\n"
        "2. If you cite ANY dollar amount, percentage, or bps number, it MUST match the Verified Metrics below and MUST include the exact receipt tag like [E-xxxxxxxxxxxx] on the same line.\n"
        "3. Focus on structural flaws: whale exit liquidity, temporary fee-spike decay, funding blow-offs, unverified contracts, or governance defeat."
    )
    user_prompt = (
        f"Asset: {setup.display_name} ({setup.asset_symbol})\n"
        f"Proposed Direction: {setup.direction.value} | Horizon: {setup.horizon.value}\n"
        f"Linkage: {setup.linkage_status.value}\n"
        f"Thesis: {setup.why_now}\n"
        f"Invalidation: {setup.invalidation.condition}\n"
        f"Known Traps: {', '.join(setup.traps_detected) if setup.traps_detected else 'none'}\n"
        f"Available Receipt Tags: {rid_list}\n"
        f"Verified Metrics:\n{metrics_lines}\n\n"
        "Write the 2-sentence Bear counter-thesis now:"
    )

    try:
        resp = await chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1,
            max_tokens=180,
        )
        candidate = " ".join(resp.content.strip().split())
        if not candidate or len(candidate) < 25 or _BANNED_BOILERPLATE_RE.search(candidate):
            lint_fb = lint_markdown_output(deterministic, receipt_store, now=datetime.now(timezone.utc))
            return deterministic, lint_fb.passed

        lint = lint_markdown_output(candidate, receipt_store, now=datetime.now(timezone.utc))
        if lint.passed:
            return candidate[:460], True
    except (BudgetExceededError, RuntimeError, Exception):
        pass

    lint_fb = lint_markdown_output(deterministic, receipt_store, now=datetime.now(timezone.utc))
    return deterministic, lint_fb.passed
