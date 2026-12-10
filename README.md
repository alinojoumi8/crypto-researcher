# Crux v2 — Verifiable Autonomous Crypto Forensic Researcher

[![Crux v2 CI](https://github.com/manyai-labs/crypto-researcher/actions/workflows/ci.yml/badge.svg)](https://github.com/manyai-labs/crypto-researcher/actions/workflows/ci.yml)

**Crux v2** is a local-first, zero-hallucination autonomous crypto forensic researcher, 24/7 watchlist watchdog, adversarial Bull/Bear court, and unconditionally calibrated forecasting OS.

- **Primary Research Archive:** [`research/00-EXECUTIVE-RECOMMENDATION.md`](research/00-EXECUTIVE-RECOMMENDATION.md)
- **Canonical Vault:** `50` live-verified protocols in [`crux-vault/registry.yaml`](crux-vault/registry.yaml) across Ethereum (`eip155:1`), Arbitrum (`eip155:42161`), Optimism (`eip155:10`), Base (`eip155:8453`), Solana (`solana:mainnet-beta` incl. Token-2022 + BPF Loader v3), and Hyperliquid (`hyperliquid:l1`).
- **Requirements:** Python `3.12+` ([`pyproject.toml`](pyproject.toml)) and [`uv`](https://docs.astral.sh/uv/).

## Quick Start

```powershell
# 1. Sync environment
uv sync --extra dev

# 2. List all 50 canonical protocols in crux-vault/registry.yaml
uv run crux list

# 3. Run live deterministic forensic audits (Gate D2 enforced + Tradoor deep-link + Q1 narratives)
uv run crux audit aave
uv run crux audit pyusd-solana

# Optional: include Venice AI forensic synthesis (requires VENICE_API_KEY in .env) or audit full vault
uv run crux audit aave --llm
uv run crux audit-all --no-llm

# 4. Verify citation & metric provenance across all 50 vault dossiers against saved receipts (Universal Gate D2)
uv run crux verify-vault

# 5. Verify SHA-256 hash-chained forecast ledger, inspect Murphy calibration & resolve all 6 oracle templates
uv run crux verify-ledger
uv run crux score
uv run crux resolve --dry-run

# 6. Phase 2 — 24/7 Watchdog (BTC macro-beta + rolling sigma + Gate D2 patch + Telegram/Discord) & Blind Court
uv run crux watch --once
uv run crux claims aave
uv run crux telemetry
# Requires VENICE_API_KEY in .env (Blind DeepSeek Blue/Red -> Gate D1 -> Stage 2 Quant -> GLM-5.3 Judge -> Gate D2):
uv run crux court aave

# 7. Phase 3 — Live Baselines, DuckDB Contagion Graph, 4-Regime Simulator & Prospective Shadow Ratchet
uv run crux baselines
uv run crux contagion --top
uv run crux simulate aave --monthly-unlock-usd 5000000
uv run crux ratchet-status
uv run crux ratchet-propose
uv run crux ratchet-evaluate

# 8. Supply-Chain Security & Optional Read-Only Tradoor Sidecar
uv run crux mcp-lock
uv run crux tradoor /api/catalog --slug hyperliquid

# 9. Launch the Dark-Glass Intelligence Cockpit Web Dashboard (http://127.0.0.1:8080)
uv run crux dashboard --host 127.0.0.1 --port 8080
```

## Dark-Glass Intelligence Cockpit (`http://127.0.0.1:8080`)

Implemented in [`src/crux/dashboard/app.py`](src/crux/dashboard/app.py) and [`src/crux/dashboard/static/index.html`](src/crux/dashboard/static/index.html):

- **Forensic Vault:** Browse all 50 canonical protocols, click any `[E-...]` chip to inspect its SHA-256 `EvidenceReceipt`, run live audits, simulate 4 stress regimes (`Base Case`, `Adverse Unlock Overhang`, `Liquidity Crunch -30%`, `Severe Reflexive -50%`), or register/audit custom canonical tokens via **`+ Add`** (EIP-55 auto-checksumming + `V1.2` uniqueness enforcement).
- **Blind Court:** Convene parallel isolated Bull/Bear benches + deterministic Stage 2 Quant Supplement adjudicated by a distinct-family cross-model Judge (`FinCom` Disagree-or-Commit) under Gates D1 & D2, emitting both `court_verdict.md` and a typed `CruxForecastContract`.
- **Contagion Graph:** Sub-10ms DuckDB recursive blast-radius maps across shared oracles, LST/LRT collateral loops, stablecoin/WBTC backing, L2 bridges, registry dependencies, and shared EVM/Solana control planes.
- **Scoreboard & Prospective Shadow Ratchet:** Live Brier/BSS/ECE + Murphy calibration-vs-discrimination decomposition, daily LLM budget meter, preview/commit oracle resolution across all 6 templates (incl. Kalshi & Polymarket), forward-only shadow candidates (`Gate V5.1`), Meta-Postmortem PR drafting, and one-click statistical gate evaluation (`Kish N_eff`, `BSS`, `ECE`, `DSR`).
- **24/7 Watchdog & Live Feed:** Toggle the background Tier-0 watchdog directly from the console; admitted deltas automatically run Gate D2 surgical wiki patching and fire Telegram/Discord Delta Briefs (optional via `.env`).

## Hardened Air-Gapped Docker Sandbox (Gates `V3.1`, `V3.3`)

Run the Read-Only Data Proxy ([`src/crux/proxy/app.py`](src/crux/proxy/app.py)) and `--network=internal` sandbox ([`docker/docker-compose.yml`](docker/docker-compose.yml), [`src/crux/verifiers/runner.py`](src/crux/verifiers/runner.py)) for both container self-testing AND full air-gapped protocol audits routing 100% through `data-proxy` with zero secrets inside the container:

```powershell
# 1. Create local .env from template only if missing (preserves existing keys; paid/push keys are optional)
if (-not (Test-Path .env)) { Copy-Item .env.example .env }   # macOS/Linux: [ -f .env ] || cp .env.example .env

# 2. Build & start the Read-Only Data Proxy in a dedicated Compose project
#    (uses -p crux-selftest so tearing down never stops an already-running litellm-gateway)
docker compose -p crux-selftest -f docker/docker-compose.yml build data-proxy sandbox
docker compose -p crux-selftest -f docker/docker-compose.yml up -d data-proxy

# 3. Verify isolation invariants (22 monitored secret/RPC env vars absent, ST_RDONLY/EROFS /vault & /app,
#    blocked direct internet egress, 403 write-RPC & SSRF blocks, live proxy VERIFIED SHA-256)
docker compose -p crux-selftest -f docker/docker-compose.yml --profile run run --rm sandbox --self-test

# 4. Run a live deterministic protocol audit physically INSIDE the air-gapped sandbox container -> /out/<slug>/
docker compose -p crux-selftest -f docker/docker-compose.yml --profile run run --rm sandbox --audit aave

# 5. Tear down dedicated project
docker compose -p crux-selftest -f docker/docker-compose.yml down
```

## Verification Suites & CI

```powershell
# Static lint
uv run ruff check src tests

# Unit invariants (6/8/9/18 decimals, Gate D2 linter, 6 oracle templates, Murphy decomposition, Phase 2/3, Dashboard)
uv run pytest tests/unit/ -v

# Mandatory Adversarial Prompt-Injection & Security Boundary CI (Gate V3.5)
uv run pytest tests/security/ -v

# Mandatory Live External Integration CI (Gate V7.2 — ZERO mocks)
uv run pytest tests/integration_live/ -v -m live
```

## Architecture & Source Map

- **CLI & Orchestration:** [`src/crux/cli.py`](src/crux/cli.py)
- **Deterministic Verifiers:**
  - EVM Proxy/Diamond/Timelock/Safe/Sourcify/Etherscan v2: [`src/crux/verifiers/evm_proxy_admin_audit.py`](src/crux/verifiers/evm_proxy_admin_audit.py)
  - Solana SPL / Token-2022 & BPF Loader v3 Upgrade Authority: [`src/crux/verifiers/solana_mint_authority_audit.py`](src/crux/verifiers/solana_mint_authority_audit.py)
  - Protocol Economics, Revenue Capture, On-Chain FDV & Deduplicated TVL: [`src/crux/verifiers/protocol_economics_audit.py`](src/crux/verifiers/protocol_economics_audit.py)
  - Multi-Venue Exit Liquidity (`ccxt`/HL/Binance), DEX Quotes (Jupiter/KyberSwap), Perp Funding/OI & Wash-Volume: [`src/crux/verifiers/exit_liquidity_audit.py`](src/crux/verifiers/exit_liquidity_audit.py)
  - GitHub Substantive Velocity, Snapshot Nakamoto Concentration, Discourse & Tally: [`src/crux/verifiers/github_governance_audit.py`](src/crux/verifiers/github_governance_audit.py)
  - Air-Gapped Sandbox Runner (`--self-test`, `--audit`): [`src/crux/verifiers/runner.py`](src/crux/verifiers/runner.py)
- **Proxy, Clients & Optional Sidecar:** [`src/crux/proxy/app.py`](src/crux/proxy/app.py), [`src/crux/proxy/x402_guard.py`](src/crux/proxy/x402_guard.py), [`src/crux/proxy/clients/`](src/crux/proxy/clients/__init__.py) (`transport.py`, `evm_rpc.py`, `solana_rpc.py`, `hypersync_duckdb.py`, `markets.py`, `fundamentals.py`, `narrative.py`, `tradoor_sidecar.py`)
- **Security & Gates:** [`src/crux/gates/citation_linter.py`](src/crux/gates/citation_linter.py), [`src/crux/security/quarantine.py`](src/crux/security/quarantine.py), [`src/crux/security/prior_masker.py`](src/crux/security/prior_masker.py), [`src/crux/security/ssrf.py`](src/crux/security/ssrf.py), [`src/crux/security/doom_loop.py`](src/crux/security/doom_loop.py), [`src/crux/security/mcp_pin.py`](src/crux/security/mcp_pin.py), [`mcp-lock.json`](mcp-lock.json), [`litellm_config.yaml`](litellm_config.yaml)
- **Agents & Watchdog:** [`src/crux/agents/forensic_auditor.py`](src/crux/agents/forensic_auditor.py), [`src/crux/agents/crux_court.py`](src/crux/agents/crux_court.py), [`src/crux/agents/wiki_patcher.py`](src/crux/agents/wiki_patcher.py), [`src/crux/daemon/watchers.py`](src/crux/daemon/watchers.py), [`src/crux/daemon/filter_pipeline.py`](src/crux/daemon/filter_pipeline.py), [`src/crux/daemon/notifier.py`](src/crux/daemon/notifier.py), [`src/crux/storage/bitemporal.py`](src/crux/storage/bitemporal.py)
- **Ledger & Phase 3 Ratchet:** [`src/crux/ledger/store.py`](src/crux/ledger/store.py), [`src/crux/ledger/forecast_builder.py`](src/crux/ledger/forecast_builder.py), [`src/crux/ledger/oracle_templates.py`](src/crux/ledger/oracle_templates.py), [`src/crux/ledger/resolver.py`](src/crux/ledger/resolver.py), [`src/crux/ledger/scoring.py`](src/crux/ledger/scoring.py), [`src/crux/ratchet/baselines.py`](src/crux/ratchet/baselines.py), [`src/crux/ratchet/contagion_graph.py`](src/crux/ratchet/contagion_graph.py), [`src/crux/ratchet/simulator.py`](src/crux/ratchet/simulator.py), [`src/crux/ratchet/shadow_runner.py`](src/crux/ratchet/shadow_runner.py), [`src/crux/ratchet/stats_gate.py`](src/crux/ratchet/stats_gate.py)
