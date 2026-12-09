# Crux v2 — Verifiable Autonomous Crypto Forensic Researcher

[![Crux v2 CI](https://github.com/manyai-labs/crypto-researcher/actions/workflows/ci.yml/badge.svg)](https://github.com/manyai-labs/crypto-researcher/actions/workflows/ci.yml)

**Crux v2** is a local-first, zero-hallucination autonomous crypto forensic researcher, 24/7 watchlist watchdog, adversarial Bull/Bear court, and unconditionally calibrated forecasting OS.

- **Primary Research Archive:** [`research/00-EXECUTIVE-RECOMMENDATION.md`](research/00-EXECUTIVE-RECOMMENDATION.md)
- **Canonical Vault:** `50` live-verified protocols across Ethereum (`eip155:1`), Arbitrum (`eip155:42161`), Optimism (`eip155:10`), Base (`eip155:8453`), Solana (`solana:mainnet-beta` incl. Token-2022), and Hyperliquid (`hyperliquid:l1`).

## Quick Start

```powershell
# 1. Sync environment
uv sync --extra dev

# 2. List all 50 canonical protocols in crux-vault/registry.yaml
uv run crux list

# 3. Run a keyless live deterministic forensic audit (Gate D2 enforced + Tradoor chart link)
uv run crux audit aave
uv run crux audit pyusd-solana

# Optional: include Venice AI forensic synthesis (requires VENICE_API_KEY in .env)
uv run crux audit aave --llm

# 4. Verify citation & metric provenance across all 50 vault dossiers against saved receipts (Universal Gate D2)
uv run crux verify-vault

# 5. Verify SHA-256 hash-chained forecast ledger & inspect Brier calibration
uv run crux verify-ledger
uv run crux score
uv run crux resolve --dry-run

# 6. Phase 2 — 24/7 Watchdog & Blind Cross-Model Bull/Bear Court
uv run crux watch --once
# Requires VENICE_API_KEY in .env (dispatches parallel DeepSeek benches + GLM-5.3 Judge):
uv run crux court aave

# 7. Phase 3 — Live Baselines, DuckDB Contagion Graph, Simulator & Shadow Ratchet
uv run crux baselines
uv run crux contagion --top
uv run crux simulate aave --monthly-unlock-usd 5000000
uv run crux ratchet-status

# 8. Launch the Dark-Glass Intelligence Cockpit Web Dashboard (http://127.0.0.1:8080)
uv run crux dashboard --host 127.0.0.1 --port 8080
```

## Dark-Glass Intelligence Cockpit (`http://127.0.0.1:8080`)

- **Forensic Vault:** Browse all 50 canonical protocols, click any `[E-...]` chip to inspect its SHA-256 `EvidenceReceipt`, run live audits, or register/audit custom canonical tokens via **`+ Add`** (EIP-55 auto-checksumming + `V1.2` uniqueness enforcement).
- **Blind Court:** Inspect or convene parallel isolated Bull/Bear benches adjudicated by a distinct-family cross-model Judge (`FinCom` Disagree-or-Commit) under Gates D1 & D2.
- **Contagion Graph:** Sub-10ms DuckDB recursive blast-radius maps across shared oracles, LST/LRT collateral loops, stablecoin/WBTC backing, and L2 settlement bridges.
- **Scoreboard & Prospective Shadow Ratchet:** Preview/commit live oracle resolutions, register forward-only shadow playbook candidates (`Gate V5.1`), and draft Meta-Postmortem PRs.
- **24/7 Watchdog & Live Feed:** Toggle the background Tier-0 watchdog directly from the console without requiring Telegram/Discord (optional push alerts can be enabled anytime via `.env`).

## Hardened Air-Gapped Docker Sandbox (Gates `V3.1`, `V3.3`)

Run the Read-Only Data Proxy and `--network=internal` sandbox self-test (checks monitored secret/RPC env vars are absent from the sandbox, kernel `ST_RDONLY`/`EROFS` read-only `/vault` and `/app`, failed direct egress probe to `api.llama.fi` on the internal bridge, `403` write-RPC & SSRF blocks, and a live proxy `VERIFIED` response carrying a 64-character `raw_payload_sha256`):

```powershell
# 1. Create local .env from template only if missing (preserves existing keys; paid/push keys are optional)
if (-not (Test-Path .env)) { Copy-Item .env.example .env }   # macOS/Linux: [ -f .env ] || cp .env.example .env

# 2. Build & run the Read-Only Data Proxy + isolated sandbox self-test in a dedicated Compose project
#    (uses -p crux-selftest so tearing down never stops an already-running litellm-gateway)
docker compose -p crux-selftest -f docker/docker-compose.yml build data-proxy sandbox
docker compose -p crux-selftest -f docker/docker-compose.yml up -d data-proxy
docker compose -p crux-selftest -f docker/docker-compose.yml --profile run run --rm sandbox --self-test
docker compose -p crux-selftest -f docker/docker-compose.yml down
```

## Verification Suites & CI

```powershell
# Static lint
uv run ruff check src tests

# Unit invariants (6/8/9/18 decimals, Gate D2 linter, 6 oracle templates, ledger tamper guard, Phase 2/3, Dashboard)
uv run pytest tests/unit/ -v

# Mandatory Adversarial Prompt-Injection & Security Boundary CI (Gate V3.5)
uv run pytest tests/security/ -v

# Mandatory Live External Integration CI (Gate V7.2 — ZERO mocks)
uv run pytest tests/integration_live/ -v -m live
```

## Security & Architecture Highlights

- **Zero Hallucinated Numbers (Gate D2):** Non-LLM Citation & Decimal Linter blocks any prose metric missing a fresh SHA-256 `EvidenceReceipt` matching within `±0.5%`, and forces verbatim `[UNVERIFIED]` tags on failed/402/429 upstreams.
- **Physical Prompt-Injection Quarantine (Gate V3.2):** Untrusted narratives (`Q1`) are stripped of hidden HTML/Unicode/imperatives and physically severed from deterministic verifiers (`AU`).
- **Read-Only Data Proxy & Air-Gapped Sandbox (Gates V3.1, V3.3):** All API keys stay outside the sandbox; outbound proxy requests enforce HTTPS, host allow-lists, SSRF deny-lists, and `follow_redirects=False` with zero wallet-signing methods allowed, while the EVM verifier (`src/crux/verifiers/evm_proxy_admin_audit.py`) additionally validates `eth_chainId` against the target chain before reading contract state.
- **Tradoor Interoperability (Gate A6):** Zero forks and zero Rust crate linking (`AGPL-3.0-only`). Every dossier includes a zero-coupling clickable Tradoor chart deep-link (`https://tradoorterminal.com/?market=...&tf=4h`).
