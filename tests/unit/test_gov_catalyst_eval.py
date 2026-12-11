"""20-Proposal Labeled Golden Eval Suite for Governance Catalyst Classifier (Verification Gap #3).

Verifies precision >= 90% and recall >= 90% across realistic Snapshot & Discourse proposals:
- 10 positive financially material token-flow catalysts (fee switches, buybacks, burns, emission cuts, dilutions)
- 10 negative governance noise proposals (delegate pay, grants, committee elections, routine risk parameter updates)
"""

from __future__ import annotations

from dataclasses import dataclass

from crux.opportunities.gov_catalysts import classify_governance_catalyst
from crux.schemas.opportunity import SetupDirection


@dataclass(frozen=True)
class GoldenProposal:
    case_id: str
    title: str
    body: str
    expected_catalyst: bool
    expected_direction: SetupDirection | None = None


GOLDEN_PROPOSALS: tuple[GoldenProposal, ...] = (
    # --- 10 POSITIVE FINANCIALLY MATERIAL CATALYSTS ---
    GoldenProposal(
        "POS-01",
        "Activate Protocol Fee Switch Across V3 Mainnet Pools",
        "Turns on the protocol fee switch allocating 15% of swap fees to the DAO fee collector.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-02",
        "[ARFC] Aavenomics Update: Programmatic AAVE Buyback and Revenue Distribution",
        "Allocates $1M/week of net protocol surplus toward programmatic token buyback from open markets.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-03",
        "Proposal to Initiate Buyback and Burn Using 30% of Perpetual Trading Fees",
        "Directs 30% of exchange fees to repurchase and burn governance tokens weekly.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-04",
        "OIP-42: Staker Revenue Sharing Model for veToken Holders",
        "Implements real yield distribution sending ETH protocol revenue directly to locked stakers.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-05",
        "MIP-19: Reduce Token Emissions by 50% Ahead of Schedule",
        "Cuts liquidity mining inflation in half to curb sell pressure and establish an inflation cap.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-06",
        "Permanent Supply Burn of 30M Treasury Tokens",
        "Executes a permanent supply burn removing 30M tokens from total circulating and max supply.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-07",
        "Protocol Fee Activation for L2 Sequencer Margin & Fee Distribution to Holders",
        "Routes net protocol fees to token holders via an on-chain fee distribution contract.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-08",
        "Sunset Staking Inflation and Transition to Real Fee Yield",
        "Deprecates token emissions completely in favor of organic protocol fee yield.",
        True,
        SetupDirection.LONG,
    ),
    GoldenProposal(
        "POS-09",
        "Mint Additional 50M Tokens for Ecosystem Growth Expansion",
        "Proposes to mint additional 50M tokens and expand max supply above the original 1B cap.",
        True,
        SetupDirection.SHORT,
    ),
    GoldenProposal(
        "POS-10",
        "Emergency Treasury Token Sale (OTC Sale of 15M Tokens)",
        "Authorizes an immediate treasury liquidation via OTC sale of 15M tokens to fund runway.",
        True,
        SetupDirection.SHORT,
    ),
    # --- 10 NEGATIVE ADMINISTRATIVE / ROUTINE GOVERNANCE NOISE ---
    GoldenProposal(
        "NEG-01",
        "ARB Delegate Compensation Program v1.5 Renewal",
        "Pays active delegates up to 7,000 ARB per month for forum participation and voting attendance.",
        False,
    ),
    GoldenProposal(
        "NEG-02",
        "Security Council Election — Cohort B Nominee Selection",
        "Elect 6 signers for the 9-of-12 Security Council multisig for the next 12-month term.",
        False,
    ),
    GoldenProposal(
        "NEG-03",
        "Season 6 Grants Council Allocation & Hackathon Sponsorship",
        "Funds developer hackathons and ecosystem micro-grants across partner universities.",
        False,
    ),
    GoldenProposal(
        "NEG-04",
        "[ARFC] Risk Parameter Update: Adjust WBTC Collateral LTV and Borrow Cap Increase",
        "Gauntlet recommends raising WBTC borrow cap by 10% and updating liquidation threshold by 50 bps.",
        False,
    ),
    GoldenProposal(
        "NEG-05",
        "Q4 Working Group Budget & Marketing Budget Renewal",
        "Approves quarterly operational budget for communications, social media, and event sponsorship.",
        False,
    ),
    GoldenProposal(
        "NEG-06",
        "Monthly Transparency Report — November DAO Operations",
        "Summary of community call attendance, contributor headcount, and operational expenses.",
        False,
    ),
    GoldenProposal(
        "NEG-07",
        "Ambassador Program Expansion for LATAM & APAC",
        "Establishes regional ambassador stipends and local meetup sponsorship.",
        False,
    ),
    GoldenProposal(
        "NEG-08",
        "Multisig Signer Rotation for Ops Safe",
        "Replaces one departing ops multisig signer with a newly vetted contributor address.",
        False,
    ),
    GoldenProposal(
        "NEG-09",
        "Snapshot Test Proposal — Verify New Voting Strategy",
        "Test proposal to confirm ERC-20 delegation strategy reads block height correctly.",
        False,
    ),
    GoldenProposal(
        "NEG-10",
        "Brand Refresh and Documentation Portal Redesign",
        "Updates logo typography, website copy, and developer docs navigation.",
        False,
    ),
)


def test_governance_catalyst_20_proposal_golden_eval_precision_and_recall() -> None:
    """Ensure >=90% precision, >=90% recall, and exact direction accuracy across the 20-case golden set."""
    assert len(GOLDEN_PROPOSALS) == 20
    tp = fp = fn = tn = dir_errors = 0
    failures: list[str] = []

    for case in GOLDEN_PROPOSALS:
        res = classify_governance_catalyst(case.title, case.body)
        if case.expected_catalyst:
            if res.is_catalyst:
                tp += 1
                if case.expected_direction is not None and res.direction != case.expected_direction:
                    dir_errors += 1
                    failures.append(f"{case.case_id}: wrong direction {res.direction} != {case.expected_direction}")
            else:
                fn += 1
                failures.append(f"{case.case_id}: missed positive ({res.rejected_reason})")
        else:
            if res.is_catalyst:
                fp += 1
                failures.append(f"{case.case_id}: false positive ({res.catalyst_type}, {res.matched_signals})")
            else:
                tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    assert precision >= 0.90, f"Precision {precision:.2%} < 90%: {failures}"
    assert recall >= 0.90, f"Recall {recall:.2%} < 90%: {failures}"
    assert dir_errors == 0, f"Direction mismatches: {failures}"
    assert tn >= 9
