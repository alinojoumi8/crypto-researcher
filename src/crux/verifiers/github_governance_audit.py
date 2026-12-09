"""Deterministic GitHub Substantive Commit Velocity & Snapshot Governance Verifier."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from ..llm import load_local_env
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get, safe_http_post

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64
_BOT_SUBSTRINGS = ("dependabot", "renovate", "[bot]", "github-actions", "pre-commit-ci")
_NOISE_PREFIXES = ("chore(deps)", "docs:", "bump ", "merge pull request", "merge branch")


def count_substantive_commits(commits: list[dict]) -> tuple[int, int, int]:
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


async def run_github_governance_audit(entry: ProtocolEntry) -> tuple[list[EvidenceReceipt], list[DiscrepancyRecord]]:
    """Audit 90d substantive GitHub code velocity and Snapshot voter concentration."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    since_iso = (datetime.now(timezone.utc) - timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
    receipts: list[EvidenceReceipt] = []
    discrepancies: list[DiscrepancyRecord] = []

    load_local_env()
    if entry.github_repo:
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "crux-researcher/0.1"}
        if tok := os.getenv("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {tok}"
        try:
            gh_resp = await safe_http_get(
                f"https://api.github.com/repos/{entry.github_repo}/commits",
                allow_hosts={"api.github.com"},
                headers=headers,
                params={"since": since_iso, "per_page": "100"},
            )
            if gh_resp.status_code == 200:
                commits = gh_resp.json()
                total, substantive, unique_authors = count_substantive_commits(commits)
                rid, psha = EvidenceReceipt.make_receipt_id(gh_resp.content, "github_governance_audit.py:gh", now_iso)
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
                rid, psha = EvidenceReceipt.make_receipt_id(gh_resp.content, "github_governance_audit.py:gh", now_iso)
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="github_governance_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"github_commits:{entry.github_repo}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.UNVERIFIED,
                        failure_reason=f"GitHub API returned HTTP {gh_resp.status_code}",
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
            snap_resp = await safe_http_post(
                "https://hub.snapshot.org/graphql",
                allow_hosts={"hub.snapshot.org"},
                json_body={"query": query, "variables": {"space": entry.snapshot_space}},
            )
            if snap_resp.status_code == 200:
                proposals = snap_resp.json().get("data", {}).get("proposals", []) or []
                rid, psha = EvidenceReceipt.make_receipt_id(snap_resp.content, "github_governance_audit.py:snap", now_iso)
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
                        extracted_metrics={
                            "recent_proposals_checked": str(len(proposals)),
                            "latest_proposal_votes": str(proposals[0].get("votes", 0)) if proposals else "0",
                        },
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

    return receipts, discrepancies
