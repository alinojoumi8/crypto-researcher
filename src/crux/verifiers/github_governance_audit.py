"""Deterministic GitHub Substantive Velocity, Snapshot Nakamoto Concentration, Discourse & Tally Verifier."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any

from ..llm import load_local_env
from ..proxy.clients.narrative import fetch_discourse_governance_narratives
from ..proxy.clients.transport import (
    is_sandbox_mode,
    proxy_aware_get,
    proxy_aware_post,
    proxy_aware_service_post,
)
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64
_BOT_SUBSTRINGS = ("dependabot", "renovate", "[bot]", "github-actions", "pre-commit-ci")
_NOISE_PREFIXES = ("chore(deps)", "docs:", "bump ", "merge pull request", "merge branch")


def count_substantive_commits(commits: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Filter out bots, merge commits, and chore/docs theater; return (total, substantive, unique_authors)."""
    total = len(commits)
    substantive = 0
    authors: set[str] = set()
    for c in commits:
        msg = (c.get("commit", {}).get("message") or "").splitlines()[0].strip().lower()
        author_login = (c.get("author") or {}).get("login") or (c.get("commit", {}).get("author") or {}).get("name") or ""
        author_lower = author_login.lower()
        if any(b in author_lower for b in _BOT_SUBSTRINGS):
            continue
        if any(msg.startswith(p) for p in _NOISE_PREFIXES):
            continue
        substantive += 1
        if author_lower:
            authors.add(author_lower)
    return total, substantive, len(authors)


def compute_voter_concentration(votes: list[dict[str, Any]], scores_total: float | Decimal) -> tuple[Decimal, int]:
    """Compute (top_3_voter_pct, nakamoto_coefficient_51pct) from descending Snapshot vote power list."""
    total_vp = Decimal(str(scores_total or 0))
    vps = sorted((Decimal(str(v.get("vp") or 0)) for v in votes if float(v.get("vp") or 0) > 0), reverse=True)
    if total_vp <= 0:
        total_vp = sum(vps, Decimal("0"))
    if total_vp <= 0 or not vps:
        return Decimal("0.0"), 0

    top3_sum = sum(vps[:3], Decimal("0"))
    top3_pct = min(Decimal("100.0"), ((top3_sum / total_vp) * Decimal("100"))).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_EVEN
    )

    cumulative = Decimal("0")
    nakamoto = 0
    threshold = total_vp * Decimal("0.51")
    for vp in vps:
        cumulative += vp
        nakamoto += 1
        if cumulative >= threshold:
            break
    if cumulative < threshold:
        nakamoto = len(vps) + 1
    return top3_pct, nakamoto


async def run_github_governance_audit(entry: ProtocolEntry) -> tuple[list[EvidenceReceipt], list[DiscrepancyRecord]]:
    """Audit 90d substantive GitHub code velocity, Snapshot voter concentration, Discourse RFCs & Tally."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    since_iso = (datetime.now(timezone.utc) - timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
    receipts: list[EvidenceReceipt] = []
    discrepancies: list[DiscrepancyRecord] = []

    if not is_sandbox_mode():
        load_local_env()

    # 1. GitHub Substantive Commit Velocity (90d)
    if entry.github_repo:
        try:
            if is_sandbox_mode():
                gh_proxy = await proxy_aware_service_post(
                    "/deterministic/github",
                    {"repo": entry.github_repo, "since": since_iso},
                    timeout_s=20.0,
                )
                gh_status = int(gh_proxy.get("http_status", 502))
                gh_data = gh_proxy.get("data")
                gh_content = json.dumps(gh_data if gh_data is not None else gh_proxy, sort_keys=True).encode("utf-8")
            else:
                headers = {"Accept": "application/vnd.github+json", "User-Agent": "crux-researcher/0.2"}
                if tok := os.getenv("GITHUB_TOKEN"):
                    headers["Authorization"] = f"Bearer {tok}"
                gh_resp = await proxy_aware_get(
                    f"https://api.github.com/repos/{entry.github_repo}/commits",
                    allow_hosts={"api.github.com"},
                    headers=headers,
                    params={"since": since_iso, "per_page": "100"},
                )
                gh_status = gh_resp.status_code
                gh_data = gh_resp.data
                gh_content = gh_resp.content

            if gh_status == 200 and isinstance(gh_data, list):
                total, substantive, unique_authors = count_substantive_commits(gh_data)
                rid, psha = EvidenceReceipt.make_receipt_id(gh_content, "github_governance_audit.py:gh", now_iso)
                noise_pct = (
                    ((Decimal(total - substantive) / Decimal(total)) * Decimal("100")).quantize(Decimal("0.1"))
                    if total > 0
                    else Decimal("0.0")
                )
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="github_governance_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"github_commits:{entry.github_repo}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.VERIFIED,
                        raw_payload_sha256=psha,
                        replay_command=f"gh api repos/{entry.github_repo}/commits?per_page=100",
                        extracted_metrics={
                            "commits_90d_total": str(total),
                            "commits_90d_substantive": str(substantive),
                            "unique_core_authors_90d": str(unique_authors),
                            "commit_noise_pct": str(noise_pct),
                        },
                    )
                )
                if total > 0 and noise_pct > Decimal("70.0"):
                    discrepancies.append(
                        DiscrepancyRecord(
                            discrepancy_id=f"DISC-{entry.slug}-gh-theater",
                            protocol_slug=entry.slug,
                            domain="github_gov",
                            narrative_claim="Active core protocol engineering velocity.",
                            verified_reality=(
                                f"{noise_pct}% of 90d commits in {entry.github_repo} were bot/merge/docs noise "
                                f"({substantive}/{total} substantive across {unique_authors} authors) [{rid}]."
                            ),
                            status=DiscrepancyStatus.WARN,
                            severity=DiscrepancySeverity.MEDIUM,
                            receipt_ids=[rid],
                        )
                    )
            else:
                rid, psha = EvidenceReceipt.make_receipt_id(
                    gh_content or b"{}", "github_governance_audit.py:gh", now_iso
                )
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="github_governance_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"github_commits:{entry.github_repo}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.UNVERIFIED,
                        failure_reason=f"GitHub API returned HTTP {gh_status}",
                        raw_payload_sha256=psha,
                    )
                )
        except Exception as exc:
            payload = json.dumps({"error": str(exc)}).encode()
            rid, psha = EvidenceReceipt.make_receipt_id(payload, "github_governance_audit.py:gh", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="github_governance_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"github_commits:{entry.github_repo}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"GitHub fetch error: {type(exc).__name__}: {exc}",
                    raw_payload_sha256=psha,
                )
            )

    # 2. Snapshot Governance + Top-3 Voter Concentration & Nakamoto Coefficient
    if entry.snapshot_space:
        query = """
        query($space: String!) {
          proposals(first: 5, where: {space: $space}, orderBy: "created", orderDirection: desc) {
            id
            title
            state
            scores_total
            votes
          }
        }
        """
        try:
            snap_resp = await proxy_aware_post(
                "https://hub.snapshot.org/graphql",
                allow_hosts={"hub.snapshot.org"},
                json_body={"query": query, "variables": {"space": entry.snapshot_space}},
            )
            if snap_resp.status_code == 200 and isinstance(snap_resp.data, dict):
                proposals = ((snap_resp.data.get("data") or {}).get("proposals")) or []
                snap_metrics: dict[str, str] = {
                    "recent_proposals_checked": str(len(proposals)),
                    "latest_proposal_votes": str(proposals[0].get("votes", 0)) if proposals else "0",
                }
                top3_pct: Decimal | None = None
                nakamoto: int | None = None
                if proposals:
                    latest = proposals[0]
                    snap_metrics["latest_proposal_state"] = str(latest.get("state") or "unknown")
                    votes_query = """
                    query($pid: String!) {
                      votes(first: 100, where: {proposal: $pid}, orderBy: "vp", orderDirection: desc) {
                        voter
                        vp
                      }
                    }
                    """
                    try:
                        v_resp = await proxy_aware_post(
                            "https://hub.snapshot.org/graphql",
                            allow_hosts={"hub.snapshot.org"},
                            json_body={"query": votes_query, "variables": {"pid": str(latest["id"])}},
                            timeout_s=12.0,
                        )
                        if v_resp.status_code == 200 and isinstance(v_resp.data, dict):
                            votes = ((v_resp.data.get("data") or {}).get("votes")) or []
                            if votes:
                                top3_pct, nakamoto = compute_voter_concentration(
                                    votes,
                                    latest.get("scores_total") or 0,
                                )
                                snap_metrics["snapshot_top3_voter_pct"] = str(top3_pct)
                                snap_metrics["snapshot_nakamoto_coeff"] = str(nakamoto)
                    except Exception:
                        pass

                # Optional Discourse governance forum activity summary
                if entry.discourse_url:
                    _, disc_metrics = await fetch_discourse_governance_narratives(entry.discourse_url, max_topics=5)
                    snap_metrics.update(disc_metrics)

                rid, psha = EvidenceReceipt.make_receipt_id(
                    snap_resp.content, "github_governance_audit.py:snap", now_iso
                )
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="github_governance_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"snapshot_graphql:{entry.snapshot_space}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.VERIFIED,
                        raw_payload_sha256=psha,
                        extracted_metrics=snap_metrics,
                    )
                )
                if top3_pct is not None and top3_pct > Decimal("51.0") and nakamoto is not None and nakamoto <= 3:
                    discrepancies.append(
                        DiscrepancyRecord(
                            discrepancy_id=f"DISC-{entry.slug}-gov-concentration",
                            protocol_slug=entry.slug,
                            domain="github_gov",
                            narrative_claim="DAO governance voting power is broadly decentralized.",
                            verified_reality=(
                                f"GOVERNANCE_CONCENTRATION: Top 3 Snapshot voters controlled {top3_pct}% of "
                                f"voting power (Nakamoto coefficient={nakamoto}) on latest proposal [{rid}]."
                            ),
                            status=DiscrepancyStatus.WARN,
                            severity=DiscrepancySeverity.HIGH,
                            receipt_ids=[rid],
                        )
                    )
        except Exception as exc:
            payload = json.dumps({"error": str(exc)}).encode()
            rid, psha = EvidenceReceipt.make_receipt_id(payload, "github_governance_audit.py:snap", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="github_governance_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"snapshot_graphql:{entry.snapshot_space}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"Snapshot GraphQL error: {type(exc).__name__}: {exc}",
                    raw_payload_sha256=psha,
                )
            )

    # 3. Optional Tally On-Chain Governance API check (fail-closed when TALLY_API_KEY not configured)
    if entry.tally_slug:
        tally_key = "" if is_sandbox_mode() else os.getenv("TALLY_API_KEY", "").strip()
        if not tally_key:
            payload = json.dumps({"tally_slug": entry.tally_slug, "reason": "missing_key"}).encode()
            rid, psha = EvidenceReceipt.make_receipt_id(payload, "github_governance_audit.py:tally", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="github_governance_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id=f"tally_graphql:{entry.tally_slug}",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason="TALLY_API_KEY not configured (fail-closed)",
                    raw_payload_sha256=psha,
                )
            )
        else:
            t_query = """
            query($slug: String!) {
              organization(input: {slug: $slug}) {
                id
                name
                proposalsCount
                delegatesCount
              }
            }
            """
            try:
                t_resp = await proxy_aware_post(
                    "https://api.tally.xyz/query",
                    allow_hosts={"api.tally.xyz"},
                    headers={"Api-Key": tally_key, "Content-Type": "application/json"},
                    json_body={"query": t_query, "variables": {"slug": entry.tally_slug}},
                )
                rid, psha = EvidenceReceipt.make_receipt_id(
                    t_resp.content or b"{}", "github_governance_audit.py:tally", now_iso
                )
                org = ((t_resp.data or {}).get("data") or {}).get("organization") if isinstance(t_resp.data, dict) else None
                if t_resp.status_code == 200 and isinstance(org, dict):
                    receipts.append(
                        EvidenceReceipt(
                            receipt_id=rid,
                            canonical_asset=asset,
                            verifier_name="github_governance_audit.py",
                            script_sha256=_SCRIPT_SHA,
                            source_id=f"tally_graphql:{entry.tally_slug}",
                            block_or_bar_ts=now_iso,
                            status=EvidenceStatus.VERIFIED,
                            raw_payload_sha256=psha,
                            extracted_metrics={
                                "tally_proposals_count": str(org.get("proposalsCount", 0)),
                                "tally_delegates_count": str(org.get("delegatesCount", 0)),
                            },
                        )
                    )
                else:
                    receipts.append(
                        EvidenceReceipt(
                            receipt_id=rid,
                            canonical_asset=asset,
                            verifier_name="github_governance_audit.py",
                            script_sha256=_SCRIPT_SHA,
                            source_id=f"tally_graphql:{entry.tally_slug}",
                            block_or_bar_ts=now_iso,
                            status=EvidenceStatus.UNVERIFIED,
                            failure_reason=f"Tally GraphQL returned HTTP {t_resp.status_code}",
                            raw_payload_sha256=psha,
                        )
                    )
            except Exception as exc:
                payload = json.dumps({"error": str(exc)}).encode()
                rid, psha = EvidenceReceipt.make_receipt_id(payload, "github_governance_audit.py:tally", now_iso)
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="github_governance_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"tally_graphql:{entry.tally_slug}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.UNVERIFIED,
                        failure_reason=f"Tally GraphQL error: {type(exc).__name__}: {exc}",
                        raw_payload_sha256=psha,
                    )
                )

    return receipts, discrepancies
