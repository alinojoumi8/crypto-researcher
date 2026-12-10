"""Q1 Quarantined Narrative Collector (Gate V3.2 — strictly isolated from deterministic AU verifiers).

Fetches untrusted narrative text from GitHub READMEs, Discourse `.json` governance forums,
and Snapshot proposals, passing EVERY byte through `sanitize_untrusted_text` before returning
strict `QuarantinedNarrative` containers.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

import httpx

from ...llm import load_local_env
from ...registry import ProtocolEntry
from ...security.quarantine import QuarantinedNarrative, sanitize_untrusted_text
from ...security.ssrf import safe_http_get, safe_http_post
from .transport import get_proxy_url, is_sandbox_mode

DISCOURSE_ALLOW_HOSTS: set[str] = {
    "governance.aave.com",
    "gov.uniswap.org",
    "research.lido.fi",
    "forum.arbitrum.foundation",
    "gov.optimism.io",
    "www.comp.xyz",
    "forum.sky.money",
    "gov.curve.finance",
    "gov.gmx.io",
    "discuss.ens.domains",
    "forum.balancer.fi",
    "forum.cow.fi",
}


async def _fetch_quarantined_url(url: str, *, allow_hosts: set[str], source_id: str) -> QuarantinedNarrative | None:
    """Fetch untrusted narrative URL via proxy `/narrative/fetch` (sandbox) or SSRF GET + sanitizer (host)."""
    if is_sandbox_mode():
        proxy_base = get_proxy_url()
        try:
            async with httpx.AsyncClient(follow_redirects=False, timeout=12.0) as client:
                resp = await client.post(f"{proxy_base}/narrative/fetch", json={"url": url})
            if resp.status_code != 200:
                return None
            body = resp.json()
            if body.get("status") != "VERIFIED" or not body.get("narrative"):
                return None
            return QuarantinedNarrative.model_validate(body["narrative"])
        except Exception:
            return None

    try:
        resp = await safe_http_get(
            url,
            allow_hosts=allow_hosts,
            headers={"Accept": "application/json, text/plain;q=0.9", "User-Agent": "crux-researcher/0.2"},
            timeout_s=12.0,
        )
        if resp.status_code != 200:
            return None
        return sanitize_untrusted_text(resp.text, source_id=source_id)
    except Exception:
        return None


async def fetch_github_readme_narrative(github_repo: str) -> QuarantinedNarrative | None:
    """Fetch protocol repository README.md raw text and quarantine all prompt-injection vectors."""
    for branch in ("main", "master"):
        url = f"https://raw.githubusercontent.com/{github_repo}/{branch}/README.md"
        q = await _fetch_quarantined_url(
            url,
            allow_hosts={"raw.githubusercontent.com"},
            source_id=f"github_readme:{github_repo}@{branch}",
        )
        if q is not None and q.sanitized_text:
            return q
    return None


async def fetch_discourse_governance_narratives(
    discourse_url: str,
    *,
    max_topics: int = 5,
) -> tuple[list[QuarantinedNarrative], dict[str, str]]:
    """Fetch Discourse `/latest.json` governance topics, returning Q1 narratives + deterministic topic metrics."""
    base = discourse_url.rstrip("/")
    host = (urlparse(base).hostname or "").lower()
    if host not in DISCOURSE_ALLOW_HOSTS:
        return [], {}
    url = f"{base}/latest.json"
    try:
        if is_sandbox_mode():
            q = await _fetch_quarantined_url(url, allow_hosts=DISCOURSE_ALLOW_HOSTS, source_id=f"discourse:{host}")
            return ([q] if q else []), {"discourse_host": host}
        resp = await safe_http_get(
            url,
            allow_hosts=DISCOURSE_ALLOW_HOSTS,
            headers={"Accept": "application/json", "User-Agent": "crux-researcher/0.2"},
            timeout_s=12.0,
        )
        if resp.status_code != 200:
            return [], {}
        data = resp.json()
        topics = ((data.get("topic_list") or {}).get("topics") or [])[:max_topics]
        narratives: list[QuarantinedNarrative] = []
        for t in topics:
            title = str(t.get("title") or "")
            excerpt = str(t.get("excerpt") or "")
            raw = f"Topic #{t.get('id')}: {title}. {excerpt}".strip()
            narratives.append(sanitize_untrusted_text(raw, source_id=f"discourse:{host}/t/{t.get('id')}", max_chars=1200))
        metrics = {
            "discourse_host": host,
            "discourse_recent_topics": str(len(topics)),
            "discourse_latest_topic_posts": str(topics[0].get("posts_count", 0)) if topics else "0",
        }
        return narratives, metrics
    except Exception:
        return [], {}


async def fetch_snapshot_proposal_narratives(snapshot_space: str, *, limit: int = 3) -> list[QuarantinedNarrative]:
    """Fetch latest Snapshot proposal titles/bodies and quarantine them via Q1."""
    if is_sandbox_mode():
        return []
    query = """
    query($space: String!, $first: Int!) {
      proposals(first: $first, where: {space: $space}, orderBy: "created", orderDirection: desc) {
        id
        title
        state
        body
      }
    }
    """
    try:
        resp = await safe_http_post(
            "https://hub.snapshot.org/graphql",
            allow_hosts={"hub.snapshot.org"},
            json_body={"query": query, "variables": {"space": snapshot_space, "first": limit}},
            timeout_s=12.0,
        )
        if resp.status_code != 200:
            return []
        proposals = (resp.json().get("data") or {}).get("proposals") or []
        out: list[QuarantinedNarrative] = []
        for p in proposals:
            raw = f"Proposal {p.get('id')} ({p.get('state')}): {p.get('title', '')}. {str(p.get('body', ''))[:1500]}"
            out.append(sanitize_untrusted_text(raw, source_id=f"snapshot:{snapshot_space}/{p.get('id')}", max_chars=1500))
        return out
    except Exception:
        return []


async def collect_quarantined_narratives(entry: ProtocolEntry) -> list[QuarantinedNarrative]:
    """Collect and sanitize all configured Q1 untrusted narrative sources for a protocol."""
    if not is_sandbox_mode():
        load_local_env()
        _ = os.getenv("NEYNAR_API_KEY", "")  # Reserved for optional Farcaster narrative lane
    results: list[QuarantinedNarrative] = []

    if entry.github_repo:
        gh_q = await fetch_github_readme_narrative(entry.github_repo)
        if gh_q is not None:
            results.append(gh_q)

    if entry.discourse_url:
        disc_qs, _ = await fetch_discourse_governance_narratives(entry.discourse_url, max_topics=3)
        results.extend(disc_qs)

    if entry.snapshot_space:
        snap_qs = await fetch_snapshot_proposal_narratives(entry.snapshot_space, limit=2)
        results.extend(snap_qs)

    return results
