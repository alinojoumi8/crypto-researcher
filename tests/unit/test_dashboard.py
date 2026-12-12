"""Tests for the Crux v2 Dark-Glass Intelligence Console Dashboard API & UI."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from crux.dashboard.app import create_dashboard_app


def test_dashboard_html_and_core_api_endpoints(tmp_path: Path) -> None:
    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    client = TestClient(app)

    # 1. Dark-glass UI renders cleanly with all operational controls
    r_html = client.get("/")
    assert r_html.status_code == 200
    assert "CRUX — Autonomous Crypto Forensic Console" in r_html.text
    assert "contagion-svg" in r_html.text
    assert "add-proto-drawer" in r_html.text
    assert "btn-watchdog-nav" in r_html.text
    assert "btn-propose-shadow" in r_html.text
    assert "btn-draft-postmortem" in r_html.text

    # 2. Overview returns 50 protocols & intact ledger
    r_ov = client.get("/api/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["protocols_total"] == 50
    assert ov["gate_d2_passed"] == 50
    assert ov["ledger"]["intact"] is True

    # 3. Protocols list returns all 50 with Tradoor deep-links
    r_prots = client.get("/api/protocols")
    assert r_prots.status_code == 200
    prots = r_prots.json()
    assert len(prots) == 50
    assert any(p["slug"] == "aave" and p["has_dossier"] is True for p in prots)

    # 4. Protocol detail returns dossier, plain-English investor_summary, receipts, Gate D2, and 4-regime simulation
    r_det = client.get("/api/protocols/aave")
    assert r_det.status_code == 200
    det = r_det.json()
    assert det["dossier_gate_d2_passed"] is True
    assert len(det["receipts"]) >= 1
    assert det["simulation"] is not None and len(det["simulation"]["scenarios"]) == 4
    inv = det["investor_summary"]
    assert inv["risk_level"] in {"low", "caution", "high"}
    assert inv["chain_label"] == "Ethereum"
    assert len(inv["checks"]) == 4
    assert {c["key"] for c in inv["checks"]} == {"safety", "economics", "liquidity", "governance"}
    assert isinstance(inv["headline"], str) and len(inv["headline"]) > 10

    # 5. DuckDB recursive contagion API runs < 2s
    r_cg = client.get("/api/contagion?origin=lido")
    assert r_cg.status_code == 200
    cg = r_cg.json()
    assert cg["elapsed_ms"] < 2000.0
    assert len(cg["hits"]) >= 4


def test_dashboard_add_protocol_ratchet_and_watchdog_controls(tmp_path: Path) -> None:
    # Work on an isolated copy of registry.yaml & playbooks so tests never mutate crux-vault
    vault_copy = tmp_path / "vault"
    (vault_copy / "playbooks").mkdir(parents=True)
    shutil.copy2(Path("crux-vault/registry.yaml"), vault_copy / "registry.yaml")
    shutil.copy2(Path("crux-vault/playbooks/forensic-base.md"), vault_copy / "playbooks/forensic-base.md")

    app = create_dashboard_app(
        vault_dir=vault_copy,
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    with TestClient(app) as client:
        # 1. Invalid EVM address rejected with 400
        bad_addr = client.post(
            "/api/protocols",
            json={
                "slug": "bad-token",
                "name": "Bad Token",
                "chain_id": "eip155:1",
                "token_address": "not-an-address",
            },
        )
        assert bad_addr.status_code == 400

        # 2. Valid lowercase EVM address auto-checksummed to EIP-55 & saved cleanly
        add_ok = client.post(
            "/api/protocols",
            json={
                "slug": "gnosis-test",
                "name": "Gnosis",
                "category": "infra",
                "tier": "custom",
                "chain_id": "eip155:1",
                "token_address": "0x6810e776880c02933d47db1b9fc05908e5386b96",
                "defillama_slug": "gnosis",
                "run_audit": False,
            },
        )
        assert add_ok.status_code == 200
        saved = add_ok.json()["protocol"]
        assert saved["slug"] == "gnosis-test"
        assert saved["token_address"] == "0x6810e776880C02933D47DB1b9fc05908e5386b96"

        # 3. Duplicate slug rejected with 409
        dup = client.post(
            "/api/protocols",
            json={
                "slug": "gnosis-test",
                "name": "Gnosis Dup",
                "chain_id": "eip155:1",
                "token_address": "0x6810e776880c02933d47db1b9fc05908e5386b96",
            },
        )
        assert dup.status_code == 409

        # 4. Propose forward-only shadow candidate & draft Meta-Postmortem PR
        r_prop = client.post("/api/actions/ratchet/propose", json={"note": "Tighten ELR slippage weight."})
        assert r_prop.status_code == 200
        prop = r_prop.json()
        assert prop["trial_number"] == 1
        assert Path(prop["candidate_path"]).exists()

        r_pm = client.post("/api/actions/ratchet/postmortem")
        assert r_pm.status_code == 200
        pm = r_pm.json()
        assert pm["trial_number"] == 2
        assert "Candidate Meta-Postmortem Patch" in pm["excerpt"]

        # 5. Forecast resolver endpoint runs cleanly on empty ledger
        r_res = client.post("/api/actions/resolve?dry_run=false")
        assert r_res.status_code == 200
        assert r_res.json()["checked"] == 0

        # 6. 24/7 Watchdog toggle starts and stops cleanly
        r_st0 = client.get("/api/watchdog/status")
        assert r_st0.status_code == 200
        assert r_st0.json()["running"] is False

        r_on = client.post(
            "/api/actions/watchdog/toggle",
            json={"enabled": True, "interval_sec": 3600, "scope": "selected", "selected_slug": "gnosis-test"},
        )
        assert r_on.status_code == 200
        assert r_on.json()["running"] is True
        assert r_on.json()["slugs"] == ["gnosis-test"]

        r_off = client.post("/api/actions/watchdog/toggle", json={"enabled": False})
        assert r_off.status_code == 200
        assert r_off.json()["running"] is False


def test_dashboard_portfolio_radar_compare_and_morning_brief(tmp_path: Path) -> None:
    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    client = TestClient(app)

    # 1. Pin 3 holdings to My Portfolio & verify shared Portfolio Domino Risk detection
    for slug in ("aave", "compound", "pendle"):
        r_pin = client.put(f"/api/portfolio/{slug}", json={"status": "holding", "notes": "core"})
        assert r_pin.status_code == 200
        assert r_pin.json()["item"]["protocol_slug"] == slug

    r_bad_pin = client.put("/api/portfolio/does-not-exist", json={"status": "holding"})
    assert r_bad_pin.status_code == 404

    r_pf = client.get("/api/portfolio")
    assert r_pf.status_code == 200
    pf = r_pf.json()
    assert pf["counts"]["total"] == 3
    assert pf["counts"]["holding"] == 3
    assert len(pf["shared_domino_risks"]) >= 1
    assert any(r["affected_count"] >= 2 for r in pf["shared_domino_risks"])

    # /api/protocols surfaces portfolio_status for starred Watchlist rendering
    prots = client.get("/api/protocols").json()
    aave_row = next(p for p in prots if p["slug"] == "aave")
    assert aave_row["portfolio_status"] == "holding"

    # 2. Preview Daily Morning Brief (<=120 words, deterministic, zero Telegram side effects or state mutation)
    r_br = client.post("/api/actions/daily-brief?send_telegram=false")
    assert r_br.status_code == 200
    br = r_br.json()
    assert br["sent_telegram"] is False
    assert br["gate_d2_passed"] is True
    assert br["word_count"] <= 120
    assert "CRUX Morning Brief" in br["brief_text"]
    assert "Portfolio (3 pinned)" in br["brief_text"]
    assert client.get("/api/portfolio").json()["last_daily_brief_day_utc"] is None

    # Unpin cleanly
    r_del = client.delete("/api/portfolio/pendle")
    assert r_del.status_code == 200 and r_del.json()["removed"] is True
    assert client.get("/api/portfolio").json()["counts"]["total"] == 2

    # 3. Live 50-Protocol Market Radar returns summary, anomaly signals, and fee leaders
    r_rad = client.get("/api/radar")
    assert r_rad.status_code == 200
    rad = r_rad.json()
    assert rad["summary"]["total_protocols"] == 50
    assert len(rad["signals"]) >= 5
    assert len(rad["fee_leaders"]) >= 5
    assert rad["fee_leaders"][0]["annualized_fees_display"].startswith("$")

    # 4. Side-by-Side Token Compare returns 3 protocols & exact expected leaders (and rejects <2 tokens)
    r_cmp_bad = client.get("/api/compare?slugs=aave")
    assert r_cmp_bad.status_code == 400

    r_cmp = client.get("/api/compare?slugs=compound,aave,morpho")
    assert r_cmp.status_code == 200
    cmp_data = r_cmp.json()
    assert cmp_data["slugs"] == ["compound", "aave", "morpho"]
    assert len(cmp_data["protocols"]) == 3
    # Aave sits 2nd in the request order yet leads both real TVL and annualized fees
    assert cmp_data["leaders"]["real_tvl"] == "aave"
    assert cmp_data["leaders"]["annualized_fees"] == "aave"

    # 5. Opportunities & Engine Attribution endpoints respond cleanly
    r_opp = client.get("/api/opportunities")
    assert r_opp.status_code == 200
    assert r_opp.json()["daily_alerts_cap"] == 3

    r_eng = client.get("/api/engine-performance")
    assert r_eng.status_code == 200
    assert r_eng.json()["ledger_intact"] is True
    assert len(r_eng.json()["engines"]) >= 4


def test_dashboard_public_readonly_middleware_blocks_mutations_with_403(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """Slice 5: CRUX_PUBLIC_READONLY=1 must allow GET reads and fail-closed HTTP 403 on mutations without token."""
    monkeypatch.setenv("CRUX_PUBLIC_READONLY", "1")
    monkeypatch.setenv("CRUX_ADMIN_TOKEN", "super-secret-admin-token")

    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    client = TestClient(app)

    # Read endpoints remain publicly shareable
    assert client.get("/").status_code == 200
    assert client.get("/api/opportunities").status_code == 200
    assert client.get("/api/engine-performance").status_code == 200

    # Mutating endpoints blocked with 403 without admin token
    r_blocked = client.put("/api/portfolio/aave", json={"status": "holding"})
    assert r_blocked.status_code == 403
    assert client.post("/api/actions/scan").status_code == 403
    assert client.post("/api/actions/watchdog/toggle", json={"enabled": True}).status_code == 403

    # Valid admin Bearer token is permitted cleanly
    r_allowed = client.put(
        "/api/portfolio/aave",
        json={"status": "holding", "notes": "admin"},
        headers={"Authorization": "Bearer super-secret-admin-token"},
    )
    assert r_allowed.status_code == 200


def test_dashboard_autostart_watchdog_on_boot(tmp_path: Path, monkeypatch) -> None:
    """VPS Reboot Resilience: CRUX_AUTOSTART_WATCHDOG=1 starts 24/7 Watchdog automatically inside lifespan."""
    import asyncio

    async def _idle_loop(self) -> None:
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            return

    monkeypatch.setattr("crux.dashboard.app.WatchdogLoopController._loop", _idle_loop)
    monkeypatch.setenv("CRUX_AUTOSTART_WATCHDOG", "1")
    monkeypatch.setenv("CRUX_WATCHDOG_SCOPE", "portfolio")
    monkeypatch.setenv("CRUX_WATCHDOG_INTERVAL_SEC", "600")
    monkeypatch.setenv("CRUX_WATCHDOG_NOTIFY", "0")

    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    with TestClient(app) as client:
        st = client.get("/api/watchdog/status").json()
        assert st["running"] is True
        assert st["scope"] == "portfolio"
        assert st["interval_sec"] == 600


def test_dashboard_cookie_session_auth_flow_and_healthz(tmp_path: Path, monkeypatch) -> None:
    """VPS Auth: CRUX_AUTH_ENABLED=1 serves /login HTML, issues HttpOnly session cookies, and keeps /healthz open."""
    from crux.dashboard.auth import hash_password_scrypt

    pw_hash = hash_password_scrypt("StrongTestPass!2026")
    monkeypatch.setenv("CRUX_AUTH_ENABLED", "1")
    monkeypatch.setenv("CRUX_LOGIN_USER", "ali")
    monkeypatch.setenv("CRUX_LOGIN_PASSWORD_HASH", pw_hash)
    monkeypatch.setenv("CRUX_SESSION_SECRET", "a" * 64)
    monkeypatch.setenv("CRUX_ADMIN_TOKEN", "b" * 64)

    app = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    client = TestClient(app)

    # 1. /healthz and /login remain accessible without session
    assert client.get("/healthz").status_code == 200
    assert client.get("/login").status_code == 200
    assert "CRUX INTELLIGENCE" in client.get("/login").text

    # 2. Unauthenticated browser redirects to /login; API returns 401
    r_redir = client.get("/", follow_redirects=False)
    assert r_redir.status_code == 303 and r_redir.headers["location"] == "/login"
    assert client.get("/api/opportunities").status_code == 401

    # 3. Bearer admin token works programmatically
    assert client.get("/api/opportunities", headers={"Authorization": f"Bearer {'b' * 64}"}).status_code == 200

    # 4. Wrong password rejected with 401
    assert client.post("/api/auth/login", json={"username": "ali", "password": "wrong"}).status_code == 401

    # 5. Valid credentials set HttpOnly cookie and grant full access
    r_ok = client.post("/api/auth/login", json={"username": "ali", "password": "StrongTestPass!2026"})
    assert r_ok.status_code == 200
    assert "crux_session" in r_ok.cookies
    assert client.get("/").status_code == 200
    assert client.get("/api/opportunities").status_code == 200

    # 6. Logout clears session cookie cleanly (also works when CRUX_PUBLIC_READONLY=1 is set)
    monkeypatch.setenv("CRUX_PUBLIC_READONLY", "1")
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/opportunities").status_code == 401
    assert client.post("/api/auth/login", json={"username": "ali", "password": "StrongTestPass!2026"}).status_code == 200
    assert client.post("/api/actions/scan").status_code == 403
    assert client.post("/api/auth/logout").status_code == 200
    monkeypatch.delenv("CRUX_PUBLIC_READONLY", raising=False)

    # 7. Rotating spoofed X-Forwarded-For headers cannot bypass account-level throttling
    for i in range(10):
        r_bad = client.post(
            "/api/auth/login",
            json={"username": "ali", "password": "wrong"},
            headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.{i}"},
        )
        assert r_bad.status_code == 401
    r_throttled = client.post(
        "/api/auth/login",
        json={"username": "ali", "password": "StrongTestPass!2026"},
        headers={"X-Forwarded-For": "198.51.100.99"},
    )
    assert r_throttled.status_code == 429
