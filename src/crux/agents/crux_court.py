"""Blind 1-Pass Red/Blue Crux Court with FinCom Stage-2 Quant Supplement & Cross-Model Judge (CRUX-14, Gate V4.1).

Pipeline:
  Frozen EvidenceReceipts -> Blind Parallel Blue & Red Benches (DeepSeek uncensored, ZERO cross-talk)
  -> Gate D1 Pre-Judge Linter (hard-drops uncited/drifted lines)
  -> Stage 2 FinCom Deterministic Quant Supplement (max 1 pass: exact-Decimal 4-regime stress CalcReceipt)
  -> Cross-Model Judge (GLM-5.3 distinct vendor family, FinCom Disagree-or-Commit)
  -> Gate D2 Universal Output Linter -> court_verdict.md + typed CruxForecastContract (with UnresolvedCruxes)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from ..gates.citation_linter import LintResult, lint_markdown_output
from ..ledger.forecast_builder import build_forecast_contract
from ..llm import chat_completion, estimate_llm_cost_usd, load_local_env
from ..ratchet.simulator import StressScenarioResult, run_mechanism_stress_simulation
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord
from ..schemas.forecast import CruxForecastContract, UnresolvedCrux
from ..schemas.identity import build_tradoor_deep_link
from ..schemas.receipts import CalcReceipt, EvidenceReceipt
from ..security.doom_loop import DoomLoopBreaker
from ..security.prior_masker import MaskedQuery
from ..security.quarantine import QuarantinedNarrative

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

_BLUE_SYSTEM = """You are the BLIND BLUE BENCH (Upside Mechanism Analyst) in Crux's adversarial research court.
You have ZERO visibility into the Red Bench. Build the strongest objective, receipt-backed case for why this protocol's fundamentals, demand, or mechanism design can succeed.
STRICT GATE D1 RULES:
1. Neutral, impersonal analytical tone — ZERO buy/long/position-sizing directives.
2. EVERY line with any dollar amount ($...), percentage (...%), or bps (... bps) MUST carry the exact `[E-xxxxxxxxxxxx]` citation and copy the receipt's exact stored number verbatim.
3. Any reference to an UNVERIFIED receipt MUST include `[UNVERIFIED]`.
4. Under 180 words. No preamble, no code fences. Use heading: `### Blue Bench (Receipt-Backed Upside Case)`."""

_RED_SYSTEM = """You are the BLIND RED BENCH (Forensic Skeptic / Short-Seller Analyst) in Crux's adversarial research court.
You have ZERO visibility into the Blue Bench. Build the sharpest objective, receipt-backed case exposing structural risks: proxy/admin/mint control planes, TVL double-counting, thin exit liquidity, governance/code weaknesses, or unverified claims.
STRICT GATE D1 RULES:
1. Neutral, impersonal analytical tone — ZERO sell/short/position-sizing directives.
2. EVERY line with any dollar amount ($...), percentage (...%), or bps (... bps) MUST carry the exact `[E-xxxxxxxxxxxx]` citation and copy the receipt's exact stored number verbatim.
3. Any reference to an UNVERIFIED receipt MUST include `[UNVERIFIED]`.
4. Under 180 words. No preamble, no code fences. Use heading: `### Red Bench (Receipt-Backed Forensic Skeptic Case)`."""

_JUDGE_SYSTEM = """You are the CROSS-MODEL EVIDENCE-GATED JUDGE adjudicating Crux's Blind Blue vs. Red Court under FinCom Disagree-or-Commit rules.
RULES (ENFORCED BY NON-LLM GATE D2):
1. Do NOT force polite false consensus. Explicitly separate Consensus Verified Facts from Unresolved Empirical Cruxes where Blue and Red materially disagree.
2. Neutral, impersonal research ONLY — ZERO buy/sell/long/short/sizing advice.
3. EVERY line containing ANY dollar figure ($...), percentage (...%), or bps (... bps) MUST include the exact `[E-xxxxxxxxxxxx]` tag and match the stored receipt number verbatim (do NOT compute new rounded percentages in prose).
4. Any mention of an UNVERIFIED receipt MUST include `[UNVERIFIED]`.
5. Output ONLY clean Markdown (under 240 words, no preamble, no code fences) with these exact three headings:
### Consensus Verified Facts
### Unresolved Empirical Cruxes (Disagree-or-Commit)
### Falsifiable 30-Day Resolution Watch"""


@dataclass(frozen=True)
class BenchOutput:
    role: str
    model: str
    admitted_markdown: str
    passed_gate_d1: bool
    dropped_lines: int
    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True)
class CruxCourtResult:
    protocol_slug: str
    blue: BenchOutput
    red: BenchOutput
    judge_model: str
    verdict_markdown: str
    full_report_markdown: str
    passed_gate_d2: bool
    elapsed_sec: float
    total_prompt_tokens: int
    total_completion_tokens: int
    estimated_cost_usd: float
    judge_lint: LintResult
    quant_calc_receipt: CalcReceipt | None = None
    unresolved_cruxes: list[UnresolvedCrux] = ()  # type: ignore[assignment]
    forecast_contract: CruxForecastContract | None = None


def _strip_think(text: str) -> str:
    return _THINK_RE.sub("", text).strip()


def _hard_drop_violating_lines(markdown: str, lint: LintResult) -> tuple[str, int]:
    """Gate D1 fail-closed sanitizer: physically drop any line that violated citation/decimal rules."""
    bad_lines = {v.line_no for v in lint.violations}
    kept = [line for idx, line in enumerate(markdown.splitlines(), start=1) if idx not in bad_lines]
    return "\n".join(kept).strip(), len(bad_lines)


def _extract_unresolved_cruxes(verdict_md: str, blue_md: str, red_md: str) -> list[UnresolvedCrux]:
    """Deterministically parse bulleted empirical cruxes from the Judge's Disagree-or-Commit section."""
    cruxes: list[UnresolvedCrux] = []
    in_section = False
    blue_summary = " ".join(line.strip("-* ") for line in blue_md.splitlines() if line.strip() and not line.startswith("#"))[:260] or "Receipt-backed upside mechanism."
    red_summary = " ".join(line.strip("-* ") for line in red_md.splitlines() if line.strip() and not line.startswith("#"))[:260] or "Receipt-backed structural risk."

    for line in verdict_md.splitlines():
        s = line.strip()
        if s.lower().startswith("### unresolved empirical cruxes"):
            in_section = True
            continue
        if in_section and s.startswith("### "):
            break
        if in_section and s.startswith(("-", "*")):
            bullet = s.lstrip("-* ").strip()
            if len(bullet) >= 8:
                cruxes.append(
                    UnresolvedCrux(
                        crux_id=f"CRUX-{len(cruxes) + 1}",
                        empirical_variable=bullet[:195],
                        bull_mechanism_cited=blue_summary,
                        bear_mechanism_cited=red_summary,
                        valuation_sensitivity_pct=Decimal("25.0"),
                    )
                )
        if len(cruxes) >= 3:
            break
    return cruxes


def _format_frozen_bundle(
    entry: ProtocolEntry,
    masked: MaskedQuery,
    receipts: list[EvidenceReceipt],
    discrepancies: list[DiscrepancyRecord],
    narratives: list[QuarantinedNarrative],
) -> str:
    rcpts = [
        {
            "receipt_id": r.receipt_id,
            "verifier": r.verifier_name,
            "source_id": r.source_id,
            "status": r.status.value,
            "failure_reason": r.failure_reason,
            "block_or_bar_ts": r.block_or_bar_ts,
            "extracted_metrics": r.extracted_metrics,
        }
        for r in receipts
    ]
    discs = [
        {"domain": d.domain, "status": d.status.value, "severity": d.severity.value, "verified_reality": d.verified_reality}
        for d in discrepancies
    ]
    narrs = [{"trust_label": n.trust_label, "source_id": n.source_id, "sanitized_text": n.sanitized_text[:800]} for n in narratives]
    return (
        f"Mandate: {masked.neutral_research_question}\n"
        f"Protocol: {entry.name} ({entry.slug}, {entry.chain_id} / {entry.token_address})\n\n"
        f"FROZEN EVIDENCE RECEIPTS:\n{json.dumps(rcpts, indent=2)}\n\n"
        f"DETERMINISTIC DISCREPANCIES:\n{json.dumps(discs, indent=2)}\n\n"
        f"QUARANTINED NARRATIVE CLAIMS (UNTRUSTED):\n{json.dumps(narrs, indent=2)}\n"
    )


def _format_stage2_quant_supplement(scenarios: list[StressScenarioResult], calc_rcpt: CalcReceipt) -> str:
    lines = [
        f"--- STAGE 2 FINCOM DETERMINISTIC QUANT SUPPLEMENT ({calc_rcpt.calc_receipt_id}) ---",
        "Note: Qualitative regime flags from exact-Decimal stress simulation (do NOT cite raw simulated dollars as [E-...] receipts; cite only frozen [E-...] receipts for numeric figures):",
    ]
    for s in scenarios:
        lines.append(f"- Regime `{s.scenario_name}` ({s.horizon_days}d): solvency_flag=`{s.solvency_flag}`")
    return "\n".join(lines)


async def _run_blind_bench(
    *,
    role: str,
    system_prompt: str,
    evidence_prompt: str,
    receipt_map: dict[str, EvidenceReceipt],
    model: str,
    use_litellm_gateway: bool | None,
) -> BenchOutput:
    breaker = DoomLoopBreaker(max_steps=4, max_repeats=3, max_wall_sec=120.0)
    prompt = evidence_prompt
    total_in = 0
    total_out = 0
    used_model = model
    cleaned = ""
    lint = LintResult(passed=False)

    for _attempt in (1, 2):
        resp = await chat_completion(
            system_prompt=system_prompt,
            user_prompt=prompt,
            model=model,
            temperature=0.1,
            max_tokens=2200,
            use_litellm_gateway=use_litellm_gateway,
            breaker=breaker,
        )
        total_in += resp.prompt_tokens
        total_out += resp.completion_tokens
        used_model = resp.model
        cleaned = _strip_think(resp.content)
        lint = lint_markdown_output(cleaned, receipt_map)
        if lint.passed and cleaned:
            return BenchOutput(
                role=role,
                model=used_model,
                admitted_markdown=cleaned,
                passed_gate_d1=True,
                dropped_lines=0,
                prompt_tokens=total_in,
                completion_tokens=total_out,
            )
        errs = "\n".join(f"- Line {v.line_no} [{v.code}]: {v.message}" for v in lint.violations)
        prompt = (
            f"{evidence_prompt}\n\n"
            f"YOUR BRIEF FAILED GATE D1 LINTER:\n{errs}\n"
            "Rewrite fixing EVERY violation above by copying exact receipt numbers with `[E-xxxxxxxxxxxx]` on the same line."
        )

    admitted, dropped = _hard_drop_violating_lines(cleaned, lint)
    if not admitted:
        admitted = f"### {role.title()} Bench\n- [UNVERIFIED] All lines dropped by Gate D1 due to citation/numeric drift."
    return BenchOutput(
        role=role,
        model=used_model,
        admitted_markdown=admitted,
        passed_gate_d1=False,
        dropped_lines=dropped,
        prompt_tokens=total_in,
        completion_tokens=total_out,
    )


async def run_crux_court(
    *,
    entry: ProtocolEntry,
    masked: MaskedQuery,
    receipts: list[EvidenceReceipt],
    discrepancies: list[DiscrepancyRecord],
    narratives: list[QuarantinedNarrative] | None = None,
    bench_model: str | None = None,
    judge_model: str | None = None,
    use_litellm_gateway: bool | None = None,
) -> CruxCourtResult:
    """Execute Blind Blue/Red -> Gate D1 -> Stage-2 Deterministic Quant Supplement -> Cross-Model Judge -> Gate D2."""
    load_local_env()
    t0 = time.monotonic()

    b_model = bench_model or os.getenv("VENICE_DEFAULT_MODEL", "deepseek-v4-1-flash-uncensored")
    j_model = judge_model or os.getenv("VENICE_JUDGE_MODEL", "glm-5-3-flash-uncensored")
    if b_model == j_model:
        raise ValueError(f"Cross-Model Judge separation violated (Gate V4.1): bench and judge cannot share {b_model!r}")

    receipt_map = {r.receipt_id: r for r in receipts}
    frozen_ctx = _format_frozen_bundle(entry, masked, receipts, discrepancies, narratives or [])

    # Step 1: Blind parallel 1-pass Blue & Red benches (ZERO peer cross-talk)
    blue, red = await asyncio.gather(
        _run_blind_bench(
            role="blue",
            system_prompt=_BLUE_SYSTEM,
            evidence_prompt=frozen_ctx,
            receipt_map=receipt_map,
            model=b_model,
            use_litellm_gateway=use_litellm_gateway,
        ),
        _run_blind_bench(
            role="red",
            system_prompt=_RED_SYSTEM,
            evidence_prompt=frozen_ctx,
            receipt_map=receipt_map,
            model=b_model,
            use_litellm_gateway=use_litellm_gateway,
        ),
    )

    # Step 2: FinCom Stage-2 Deterministic Quant Supplement (max 1 pass, zero LLM cross-talk)
    quant_calc_receipt: CalcReceipt | None = None
    quant_block = ""
    try:
        scenarios, calc_rcpt = run_mechanism_stress_simulation(
            protocol_slug=entry.slug,
            receipts=receipts,
            monthly_unlock_usd=Decimal("0"),
            horizon_days=90,
        )
        quant_calc_receipt = calc_rcpt
        quant_block = "\n\n" + _format_stage2_quant_supplement(scenarios, calc_rcpt)
    except Exception:
        quant_calc_receipt = None
        quant_block = ""

    # Step 3: Cross-Model Judge under FinCom Disagree-or-Commit + Gate D2
    judge_breaker = DoomLoopBreaker(max_steps=4, max_repeats=3, max_wall_sec=120.0)
    base_judge_prompt = (
        f"{frozen_ctx}\n\n"
        f"--- ADMITTED BLUE BENCH (POST-GATE D1) ---\n{blue.admitted_markdown}\n\n"
        f"--- ADMITTED RED BENCH (POST-GATE D1) ---\n{red.admitted_markdown}"
        f"{quant_block}\n"
    )
    j_prompt = base_judge_prompt
    j_in = 0
    j_out = 0
    j_used = j_model
    verdict_md = ""
    j_lint = LintResult(passed=False)

    for _attempt in (1, 2):
        j_resp = await chat_completion(
            system_prompt=_JUDGE_SYSTEM,
            user_prompt=j_prompt,
            model=j_model,
            temperature=0.1,
            max_tokens=2400,
            use_litellm_gateway=use_litellm_gateway,
            breaker=judge_breaker,
        )
        j_in += j_resp.prompt_tokens
        j_out += j_resp.completion_tokens
        j_used = j_resp.model
        verdict_md = _strip_think(j_resp.content)
        j_lint = lint_markdown_output(verdict_md, receipt_map)
        if j_lint.passed and verdict_md:
            break
        errs = "\n".join(f"- Line {v.line_no} [{v.code}]: {v.message}" for v in j_lint.violations)
        j_prompt = (
            f"{base_judge_prompt}\n\n"
            f"YOUR VERDICT FAILED GATE D2:\n{errs}\n"
            "Rewrite fixing every citation/number violation above using exact receipt values and `[E-xxxxxxxxxxxx]` tags."
        )

    passed_d2 = bool(j_lint.passed and verdict_md)
    if not passed_d2:
        fallback_ids = ", ".join(f"[{r.receipt_id}]" for r in receipts[:3])
        verdict_md = (
            "### Consensus Verified Facts\n"
            f"- [UNVERIFIED] Judge verdict failed Universal Gate D2 ({len(j_lint.violations)} violations). "
            f"Refer directly to verified receipts ({fallback_ids}).\n"
        )
        j_lint = lint_markdown_output(verdict_md, receipt_map)

    unresolved_cruxes = _extract_unresolved_cruxes(verdict_md, blue.admitted_markdown, red.admitted_markdown)
    forecast_contract = (
        build_forecast_contract(
            entry=entry,
            receipts=receipts,
            discrepancies=discrepancies,
            prompt_sha256=hashlib.sha256(masked.neutral_research_question.encode("utf-8")).hexdigest(),
            models_used={"blue_bench": blue.model, "red_bench": red.model, "judge": j_used},
            unresolved_cruxes=unresolved_cruxes,
        )
        if receipts
        else None
    )

    tradoor_link = build_tradoor_deep_link(entry.tradoor_market)
    total_in = blue.prompt_tokens + red.prompt_tokens + j_in
    total_out = blue.completion_tokens + red.completion_tokens + j_out
    est_cost = (
        estimate_llm_cost_usd(blue.model, blue.prompt_tokens + red.prompt_tokens, blue.completion_tokens + red.completion_tokens)
        + estimate_llm_cost_usd(j_used, j_in, j_out)
    )

    header = [
        f"# Crux Adversarial Court Verdict: {entry.name} (`{entry.slug}`)",
        "",
        f"- **Generated (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"- **Blind Benches (No Cross-Talk):** `{blue.model}` (Blue Gate D1: `{blue.passed_gate_d1}`, Red Gate D1: `{red.passed_gate_d1}`)",
        f"- **Stage 2 Quant Supplement:** `{quant_calc_receipt.calc_receipt_id if quant_calc_receipt else 'none'}`",
        f"- **Cross-Model Judge (Distinct Family):** `{j_used}` (Gate D2: `{passed_d2}`)",
        f"- **Forecast Contract:** `{forecast_contract.contract_id if forecast_contract else 'none'}` (`{len(unresolved_cruxes)}` cruxes)",
        f"- **Wall Time / Est. Inference Cost:** `{time.monotonic() - t0:.1f}s` / `${est_cost:.4f}` [UNVERIFIED]",
    ]
    if tradoor_link:
        header.append(f"- **Visual Chart Verification (Tradoor Deep-Link):** {tradoor_link}")

    full_report = (
        "\n".join(header)
        + "\n\n"
        + verdict_md
        + "\n\n---\n\n"
        + blue.admitted_markdown
        + "\n\n"
        + red.admitted_markdown
        + "\n"
    )
    return CruxCourtResult(
        protocol_slug=entry.slug,
        blue=blue,
        red=red,
        judge_model=j_used,
        verdict_markdown=verdict_md,
        full_report_markdown=full_report,
        passed_gate_d2=passed_d2,
        elapsed_sec=round(time.monotonic() - t0, 2),
        total_prompt_tokens=total_in,
        total_completion_tokens=total_out,
        estimated_cost_usd=round(est_cost, 6),
        judge_lint=j_lint,
        quant_calc_receipt=quant_calc_receipt,
        unresolved_cruxes=unresolved_cruxes,
        forecast_contract=forecast_contract,
    )
