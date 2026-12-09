# Crux v2 — Verifiable Autonomous Crypto Forensic Researcher

**Crux v2** is a local-first, zero-hallucination autonomous crypto detective, living protocol notebook, and unconditionally calibrated forecasting OS.

- **Jira Board:** [CRUX — Crux Crypto Researcher](https://alinojoumi8.atlassian.net/browse/CRUX)
- **Confluence Hub:** [Crux — project hub](https://alinojoumi8.atlassian.net/wiki/spaces/CRUX/pages/11206835)
- **Primary Research Archive:** [`research/00-EXECUTIVE-RECOMMENDATION.md`](research/00-EXECUTIVE-RECOMMENDATION.md)

## Quick Start (Phase 1 MVP)

```powershell
# 1. Sync environment
uv sync --extra dev

# 2. List the 15 canonical protocols in crux-vault/registry.yaml
uv run crux list

# 3. Run a live deterministic forensic audit (Gate D2 enforced + Tradoor chart link)
uv run crux audit aave
uv run crux audit pyusd-solana

# 4. Verify SHA-256 hash-chained forecast ledger & inspect Brier calibration
uv run crux verify-ledger
uv run crux score

# 5. Phase 2 — 24/7 Watchdog & Blind Cross-Model Bull/Bear Court
uv run crux watch --once
uv run crux court aave

# 6. Phase 3 — Live Baselines, DuckDB Contagion Graph, Simulator & Shadow Ratchet
uv run crux baselines
uv run crux contagion --top
uv run crux simulate aave --monthly-unlock-usd 5000000
uv run crux ratchet-status

# 7. Launch the Dark-Glass Intelligence Cockpit Web Dashboard (http://127.0.0.1:8080)
uv run crux dashboard
```

## Running Verification Suites

```powershell
# Unit invariants (6/8/9/18 decimals, Gate D2 linter, 6 oracle templates, ledger tamper guard, SSRF)
uv run pytest tests/unit/ -v

# Mandatory Adversarial Prompt-Injection & Security Boundary CI (Gate V3.5)
uv run pytest tests/security/ -v

# Mandatory Live External Integration CI (Gate V7.2 — ZERO mocks)
uv run pytest tests/integration_live/ -v -m live
```

## Security & Architecture Highlights

- **Zero Hallucinated Numbers (Gate D2):** Non-LLM Citation & Decimal Linter blocks any prose metric missing a fresh SHA-256 `EvidenceReceipt` matching within `±0.5%`, and forces verbatim `[UNVERIFIED]` tags on failed/402/429 upstreams.
- **Physical Prompt-Injection Quarantine (Gate V3.2):** Untrusted narratives (`Q1`) are stripped of hidden HTML/Unicode/imperatives and physically severed from deterministic verifiers (`AU`).
- **Read-Only Data Proxy & Air-Gapped Sandbox (Gates V3.1, V3.3):** All API keys stay outside the sandbox; outbound proxy requests enforce HTTPS, host allow-lists, SSRF deny-lists, and `follow_redirects=False`; zero wallet-signing methods allowed.
- **Tradoor Interoperability (Gate A6):** Zero forks and zero Rust crate linking (`AGPL-3.0-only`). Every dossier includes a zero-coupling clickable Tradoor chart deep-link (`https://tradoorterminal.com/?market=...&tf=4h`).
