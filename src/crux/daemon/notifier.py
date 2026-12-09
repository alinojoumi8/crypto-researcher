"""Telegram & Discord <=120-word Delta Brief Notifier (CRUX-13, Gate V6.4)."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

from ..llm import load_local_env
from ..security.ssrf import safe_http_post
from ..storage.bitemporal import BiTemporalStore


@dataclass(frozen=True)
class AlertDeliveryResult:
    alert_id: str
    channels_sent: list[str]
    dry_run: bool
    word_count: int
    brief_text: str


def _make_alert_id(protocol_slug: str, domain: str, brief_text: str) -> str:
    h = hashlib.sha256(f"{protocol_slug}:{domain}:{brief_text}".encode()).hexdigest()[:12]
    return f"ALT-{h}"


async def deliver_delta_brief(
    *,
    protocol_slug: str,
    domain: str,
    brief_text: str,
    receipt_ids: list[str],
    store: BiTemporalStore,
    dry_run: bool = False,
) -> AlertDeliveryResult:
    """Deliver a Gate-D2-verified <=120-word Delta Brief via Telegram/Discord and log in alert_log."""
    load_local_env()
    words = brief_text.split()
    if len(words) > 120:
        raise ValueError(f"Delta Brief exceeded 120-word cap ({len(words)} words)")

    alert_id = _make_alert_id(protocol_slug, domain, brief_text)
    sent: list[str] = []

    if not dry_run:
        tg_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        tg_chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if tg_token and tg_chat:
            resp = await safe_http_post(
                f"https://api.telegram.org/bot{tg_token}/sendMessage",
                allow_hosts={"api.telegram.org"},
                json_body={"chat_id": tg_chat, "text": brief_text, "disable_web_page_preview": True},
                timeout_s=15.0,
            )
            if resp.status_code == 200:
                sent.append("telegram")

        dc_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
        if dc_url:
            dc_host = (urlparse(dc_url).hostname or "").lower()
            if dc_host in {"discord.com", "discordapp.com"}:
                resp = await safe_http_post(
                    dc_url,
                    allow_hosts={"discord.com", "discordapp.com"},
                    json_body={"content": brief_text},
                    timeout_s=15.0,
                )
                if 200 <= resp.status_code < 300:
                    sent.append("discord")

    channel_label = ",".join(sent) if sent else ("dry_run" if dry_run else "console_only")
    store.record_alert(
        alert_id=alert_id,
        protocol_slug=protocol_slug,
        domain=domain,
        channel=channel_label,
        brief_text=brief_text,
        receipt_ids=receipt_ids,
        emitted_at_utc=datetime.now(timezone.utc),
    )
    return AlertDeliveryResult(
        alert_id=alert_id,
        channels_sent=sent,
        dry_run=dry_run or not sent,
        word_count=len(words),
        brief_text=brief_text,
    )
