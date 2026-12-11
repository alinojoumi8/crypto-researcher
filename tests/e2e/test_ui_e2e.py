"""Headless Playwright End-to-End UI Suite across Desktop (1440), Laptop (1280), and Mobile (390)."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Generator
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from crux.dashboard.app import create_dashboard_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture()
def live_dashboard_url(tmp_path: Path) -> Generator[str, None, None]:
    port = _find_free_port()
    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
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

        # Stub external Google Fonts with empty 200 CSS in offline/CI environments so tests stay fast with 0 console errors
        page.route("https://fonts.googleapis.com/**", lambda route: route.fulfill(status=200, content_type="text/css", body=""))
        page.route("https://fonts.gstatic.com/**", lambda route: route.fulfill(status=200, content_type="font/woff2", body=b""))

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: bad_responses.append(f"{resp.status} {resp.url}")
            if resp.url.startswith(live_dashboard_url) and resp.status >= 400
            else None,
        )

        page.goto(live_dashboard_url, wait_until="networkidle")
        # Default landing tab MUST be Opportunities
        page.wait_for_selector("[data-testid='opportunities-view']", state="visible", timeout=10000)
        page.wait_for_selector("#opp-kpis .kpi-card", timeout=10000)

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

        # 5. Verify Track Record (including Engine Attribution table) & Domino Risk tabs render cleanly
        page.locator(".nav-tab[data-view='scoreboard']").click()
        page.wait_for_selector("#scoreboard-kpis .kpi-card", timeout=10000)
        page.wait_for_selector("[data-testid='engine-attribution-table'] tbody tr", timeout=10000)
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
