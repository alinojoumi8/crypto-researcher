"""Headless Playwright End-to-End UI Suite across Desktop (1440), Laptop (1280), and Mobile (390)."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from crux.dashboard.app import create_dashboard_app
from crux.schemas.opportunity import (
    HorizonBucket,
    InvalidationRule,
    LinkageStatus,
    OpportunitySetup,
    OpportunitySubScores,
    SetupDirection,
    SignalEngine,
)
from crux.storage.bitemporal import BiTemporalStore


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture()
def live_dashboard_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[str, None, None]:
    # Prevent any outbound live Hyperliquid mark-price network calls during offline CI E2E runs
    async def _fake_marks(*, use_cache: bool = True) -> dict[str, Decimal]:
        _ = use_cache
        return {"HYPE": Decimal("58.40"), "BTC": Decimal("95000.00")}

    monkeypatch.setattr("crux.dashboard.app.fetch_live_hl_mark_prices", _fake_marks)
    port = _find_free_port()
    db_path = tmp_path / "crux.db"
    # Seed 1 representative locked Opportunity Setup so E2E exercises Mini-Charts, Unlock Badges & Trade Journal
    store = BiTemporalStore(db_path)
    now = datetime.now(timezone.utc)
    store.upsert_opportunity_setup(
        OpportunitySetup(
            setup_id="OPP-E2E-001",
            asset_symbol="HYPE",
            protocol_slug="hyperliquid",
            display_name="Hyperliquid",
            linkage_status=LinkageStatus.REGISTRY_VERIFIED,
            direction=SetupDirection.SHORT,
            primary_engine=SignalEngine.HL_WHALES,
            engines_fired=[SignalEngine.HL_WHALES, SignalEngine.CEX_FLOWS],
            score=Decimal("82.5"),
            sub_scores=OpportunitySubScores(
                whale_skew_pts=Decimal("52.0"),
                cex_flow_confirm_pts=Decimal("6.0"),
                unlock_penalty_pts=Decimal("2.0"),
            ),
            horizon=HorizonBucket.SQUEEZE_3D,
            reference_price_usd=Decimal("59.20"),
            btc_benchmark_price_usd=Decimal("95000.00"),
            day_volume_usd=Decimal("250000000"),
            depth_2pct_usd=Decimal("4200000"),
            why_now="Top-50 whales 78% net short with rising CEX sell pressure [E-0123456789ab].",
            invalidation=InvalidationRule(
                condition="Closes above $63.50 or whales flip net long",
                metric="price_usd",
                threshold_value="$63.50",
                horizon_days=3,
            ),
            bear_risk="High spot demand could squeeze shorts intraday [E-0123456789ab].",
            bear_gate_d2_passed=True,
            cex_flow_shadow_note="[SCORED +6.0 pts] 24h CEX net inflow sell pressure [E-0123456789ab]",
            unlock_warning="Upcoming unlock in 6d (2026-12-17): 1,200,000 tokens · ~$71.0M · 0.31% supply [E-0123456789ab]",
            unlock_days_away=6,
            unlock_pct_supply=Decimal("0.31"),
            receipt_ids=["E-0123456789ab"],
            venue_links={"hyperliquid": "https://app.hyperliquid.xyz/trade/HYPE"},
            locked_in_ledger=True,
            ledger_commit_hash="abcdef0123456789",
            created_at_utc=now,
            resolve_at_utc=now + timedelta(days=3),
        )
    )
    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=db_path,
        shadow_db_path=tmp_path / "shadow.db",
    )
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait up to 10s for uvicorn to bind cleanly
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "Ephemeral Crux dashboard failed to start for E2E test"

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)


@pytest.mark.e2e
def test_dashboard_e2e_navigation_drawer_portfolio_and_responsive_viewports(live_dashboard_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    bad_responses: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        # Stub external Google Fonts & chart/live-price endpoints in offline CI so E2E is 100% fast & deterministic
        page.route("https://fonts.googleapis.com/**", lambda route: route.fulfill(status=200, content_type="text/css", body=""))
        page.route("https://fonts.gstatic.com/**", lambda route: route.fulfill(status=200, content_type="font/woff2", body=b""))
        sample_candles = [
            {
                "t": 1797000000000 + i * 3600000,
                "iso": f"12-11 {i % 24:02d}:00",
                "o": f"{58.0 + (i % 5) * 0.4:.2f}",
                "h": f"{59.5 + (i % 4) * 0.5:.2f}",
                "l": f"{57.4 + (i % 3) * 0.3:.2f}",
                "c": f"{58.3 + ((i + 1) % 5) * 0.35:.2f}",
                "v": "12000",
            }
            for i in range(24)
        ]
        page.route(
            f"{live_dashboard_url}/api/charts/**",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=(
                    '{"symbol":"HYPE","source":"hyperliquid","interval":"1h","latest_price":"58.40",'
                    '"change_period_pct":"-1.35","change_since_ref_pct":"1.35","high_period":"61.00","low_period":"57.40","candles":'
                    + __import__("json").dumps(sample_candles)
                    + "}"
                ),
            ),
        )

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: bad_responses.append(f"{resp.status} {resp.url}")
            if resp.url.startswith(live_dashboard_url) and resp.status >= 400
            else None,
        )

        page.goto(live_dashboard_url, wait_until="networkidle")
        # Default landing tab MUST be Opportunities with rendered Setup Card, Mini-Chart SVG, and Unlock Cliff badge
        page.wait_for_selector("[data-testid='opportunities-view']", state="visible", timeout=10000)
        page.wait_for_selector("#opp-kpis .kpi-card", timeout=10000)
        page.wait_for_selector("[data-testid='opp-mini-chart'] svg rect", timeout=10000)
        page.wait_for_selector("[data-testid='unlock-cliff-badge']", timeout=10000)

        # Verify 1-click "+ I Took This" Trade Journal flow on the Setup Card
        page.locator("[data-testid='btn-take-trade']").first.click()
        page.locator("#jform-OPP-E2E-001-size").fill("2500")
        page.locator("#jform-OPP-E2E-001 button:has-text('Confirm')").click()
        page.wait_for_selector("[data-testid='btn-in-journal']", timeout=10000)

        # 1. Verify zero horizontal page overflow at 1280x800 on Opportunities landing tab
        overflow_1280 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow_1280 <= 1, f"Horizontal overflow detected at 1280px (Opportunities): {overflow_1280}px"

        # 2. Switch to Research tab, verify Aave loads, Proof Drawer opens & closes cleanly on Escape
        page.locator(".nav-tab[data-view='vault']").click()
        page.wait_for_selector("#p-name:not(:has-text('Loading'))", timeout=10000)
        page.locator("#btn-inspect-proof").click()
        page.wait_for_selector("#proof-drawer.open", timeout=5000)
        assert page.locator("#proof-drawer").get_attribute("aria-hidden") == "false"
        page.keyboard.press("Escape")
        page.wait_for_selector("#proof-drawer:not(.open)", timeout=5000)
        assert page.locator("#proof-drawer").get_attribute("aria-hidden") == "true"

        # 3. Verify Pin -> Portfolio -> Radar -> Morning Brief Preview
        page.locator("#btn-pin-portfolio").click()
        page.wait_for_selector("#btn-pin-portfolio.pinned", timeout=5000)
        page.locator(".nav-tab[data-view='radar']").click()
        page.wait_for_selector("#radar-kpis .kpi-card", timeout=10000)
        page.locator("#btn-preview-brief").click()
        page.wait_for_selector("#daily-brief-preview:has-text('CRUX Morning Brief')", timeout=10000)

        # 4. Verify Compare tab loads 3-token matrix with ★ Best badges
        page.locator(".nav-tab[data-view='compare']").click()
        page.wait_for_selector("#compare-matrix-wrap table .leader-tag", timeout=10000)

        # 5. Verify Track Record (Engine Attribution + My Trade Journal) & Domino Risk tabs render cleanly
        page.locator(".nav-tab[data-view='scoreboard']").click()
        page.wait_for_selector("#scoreboard-kpis .kpi-card", timeout=10000)
        page.wait_for_selector("[data-testid='engine-attribution-table'] tbody tr", timeout=10000)
        page.wait_for_selector("[data-testid='trade-journal-table'] tbody tr:has-text('HYPE')", timeout=10000)
        page.locator(".nav-tab[data-view='contagion']").click()
        page.wait_for_selector("#contagion-svg rect", timeout=10000)

        # 6. Verify 1440x900 and 390x844 mobile responsiveness (zero horizontal overflow)
        for width, height in ((1440, 900), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for tab_view in ("opportunities", "vault"):
                page.locator(f".nav-tab[data-view='{tab_view}']").click()
                page.wait_for_timeout(150)
                ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ov <= 2, f"Horizontal overflow detected at {width}x{height} ({tab_view}): {ov}px"

        browser.close()

    assert not console_errors, f"Browser console errors: {console_errors}"
    assert not page_errors, f"Uncaught page errors: {page_errors}"
    assert not bad_responses, f"Failed API responses: {bad_responses}"
