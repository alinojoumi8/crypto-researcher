# Tradoor Technical Teardown & Open-Source Foundations Analysis

**Date:** December 2, 2026  
**Author:** `tradoor-analyst`  
**Scope:** Primary-source technical teardown of [`tradoor-terminal/tradoor`](https://github.com/tradoor-terminal/tradoor), comparative audit of 7 leading 2025–2026 open-source foundations for crypto/financial research and autonomous agents, and an evidence-backed engineering decision matrix on whether to build on top of Tradoor, another OSS base, or a bespoke/hybrid architecture.

> **Verification Methodology:** Every claim below about `tradoor-terminal/tradoor` was verified directly against a shallow clone of `main` at commit `1dceb37` (`v0.10.7`, December 2, 2026) and live GitHub REST API responses on December 2, 2026. Competing repositories were verified via live GitHub REST API queries (metadata, `LICENSE` files, language bytes, directory trees, and `README.md`/`package.json` source) and live web searches on December 2, 2026. Items not directly observable in primary sources are explicitly tagged `[UNVERIFIED]`.

---

## Executive Verdict

**Do NOT fork or build our autonomous crypto researcher core directly on top of Tradoor.**

Tradoor is an impressively engineered, ultra-fast **browser-based discretionary charting, order-flow, and manual/browser-worker execution terminal** (Rust/WASM/WebGL2 + SolidJS + Axum/PostgreSQL 18). It is **not** a research platform, **not** a fundamental/on-chain data platform, and **not** an AI/agent runtime. Building an autonomous crypto researcher on top of Tradoor fails on five hard engineering and legal dimensions:

1. **Zero AI / Agent / MCP / Plugin Runtime:** The codebase has **0 MCP endpoints, 0 LLM integrations, 0 plugin SDKs, and 0 headless agent orchestration primitives**. Its only AI-adjacent file is a static clipboard prompt (`web/public/frost-script-ai.txt`) telling external chat models how to port Pine Script v6 to Frost Script.
2. **Domain Mismatch (Pure CEX/Perp-DEX Microstructure vs. Full-Stack Crypto Research):** Tradoor covers 17 CEX/perp-DEX exchanges (29 `Venue` enum variants), CoinGecko free market caps, delayed Cboe VIX, Yahoo Finance `^JKSE`, and a scraped US economic calendar. It has **zero** EVM/Solana/L2 RPCs, smart-contract/ABI/proxy inspection, DeFi TVL/fee/revenue/treasury data, token unlock schedules, governance feeds, GitHub/developer telemetry, or social/news ingestion.
3. **Browser-Bound Execution & Sandboxed Scripting:** Both Frost Script (`crates/frost-script`) and live algo/strategy execution (`web/src/trade/algos.ts`, `web/src/trade/strategy-live.ts`) are structurally hostile to autonomous research. Frost Script runs in a zero-import WASM sandbox that explicitly forbids network/storage/external I/O; live algos run inside a browser Web Worker and **terminate on tab reload or close**.
4. **Viral AGPL-3.0 Copyleft License (`AGPL-3.0-only`):** Any modified derivative of Tradoor exposed over a network (hosted web UI, multi-user API, or SaaS research platform) triggers AGPL-3.0 Section 13 source-disclosure obligations for the combined work.
5. **Bus Factor of 1 & Hyper-Churn:** Tradoor is **39 days old** (created `2026-10-24`), written **99.6% by one developer** (`rsalianto`: 479 of 481 commits), with **50 PostgreSQL migrations and 30 releases in 39 days** (>1.2 migrations/day). Any fork will suffer catastrophic rebase drift.

**Recommended Architecture (Option C — Bespoke Autonomous Research Core + Composable MCP/Sidecar Layer):**  
Build a **permissively-licensed, bespoke autonomous crypto research core** (thesis ledger, epistemic verification gates, sandboxed Python/SQL quant execution, event-driven continuous monitoring) that treats **data layers, execution terminals, and chat gateways as swappable MCP/HTTP peripherals**:
- **Data/Tool Backbone:** Official hosted crypto MCPs (**CoinGecko MCP**, **DefiLlama MCP**, **Dune MCP**) + **OpenBB ODP MCP** (`Apache-2.0`, macro/TradFi + Deribit + stateless dynamic tool discovery) + direct on-chain RPC/contract/GitHub/governance connectors.
- **Tradoor's Best Role (Optional Unmodified Sidecar + Visual Frontend):** Run an **unmodified** self-hosted Tradoor server strictly as a decoupled **market-microstructure sidecar** (reading its unauthenticated HTTP/SSE endpoints for multi-exchange OI, net taker flow, 24h liquidations, BTC/ETH footprints, BTC/ETH/SOL orderbook heatmaps, and compact `TDC1` candle archives via a thin read-only MCP adapter) and emit clickable **Tradoor chart deep links** (`?market=...&tf=...`) inside research reports—gaining Tradoor's best-in-class order-flow visibility with **zero AGPL taint and zero fork maintenance**.

---

## Part 1: Deep Primary-Source Technical Teardown of Tradoor

### 1.1 Identity, Purpose, and Target User

* **Repository:** `https://github.com/tradoor-terminal/tradoor` (Live site: `https://tradoorterminal.com`)
* **Snapshot Audited:** Commit `1dceb37` (`v0.10.7`), pushed `2026-12-02T15:59:49Z`
* **What it actually is:** A high-speed, open-source, **browser-based crypto trading and order-flow terminal** combining TradingView-style multi-chart layouts (up to 20 synchronized charts), Exocharts/MMT-style TPO Market Profile and Footprint charts, Bookmap-style order-book heatmaps, Depth of Market (DOM) + tape, aggregated liquidations and net taker flow, a Pine-inspired sandboxed indicator/strategy language (**Frost Script**), an in-browser backtester/optimizer, a trading journal, a Binance perpetuals paper-trading simulator, a built-in Three-Drive pattern screener, and browser-local live order execution on Hyperliquid and Lighter.
* **What it is NOT:** It is **not** a TUI (terminal user interface), **not** an AI research assistant, **not** an on-chain/fundamental analytics platform, and **not** a headless autonomous trading/research daemon.
* **Target User:** Discretionary active crypto futures/spot traders (desktop and mobile web) who rely on order flow, DOM/tape, footprints, and technical patterns without paying for TradingView/Exocharts/MMT subscriptions. Notably, the codebase contains strong optimizations for **Indonesian retail/active traders**: DNS-over-HTTPS ISP-block circumvention (`bins/server/src/dns.rs`, `bins/server/src/relay.rs` citing Indonesian carriers blocking Binance/Bybit), built-in Indonesian IDX Composite (`IHSG`) daily charts (`bins/server/src/ihsg.rs`, refreshed at 17:00/20:00 Jakarta time), and a Trakteer (`teer.id/rsalianto`) sponsorship link alongside GitHub Sponsors.

### 1.2 Architecture & Tech Stack

Tradoor uses a **client-heavy, server-light** architecture designed so the backend never proxies mainstream exchange market data unless a visitor's ISP blocks exchange domains:

| Layer | Technologies (Verified from `Cargo.toml`, `Dockerfile`, `web/package.json`) | Codebase Volume | Role |
|---|---|---|---|
| **Backend Services & CLI** | Rust 1.95 (edition 2024), Axum `0.8.9`, Tokio `1.53.1`, `tokio-postgres` `0.7.18`, `deadpool-postgres`, `reqwest` `0.13.5`, `tokio-tungstenite`, `clap` `4.6.6` | 126 `.rs` files (51,127 lines across `crates/` + `bins/`) | Serves `/api/*`, `/data/*` static candle partitions, optional SPA assets, DoH market-data relay, and fixed background recorders (OI, flow, liquidations, footprints, heatmaps, signals, alerts, paper-trading, indices). |
| **Browser Chart & Compute Engines** | 5 Rust→WASM crates (`wasm32-unknown-unknown`, `wasm-bindgen` `0.2.128`, `wasm-opt`) + 1 Go 1.27→WASM signer (`signers/lighter/main.go`, 191 lines) | Compiled into 6 `.wasm` bundles under strict `size-limit` CI budgets | Single Web Worker renders all charts via hand-written **WebGL2** on `OffscreenCanvas` (11 kB gzip renderer vs. 653 kB for `wgpu`, with 2D canvas fallback). Separate lazy WASM modules handle footprint folding, heatmap coloring, Frost Script execution, Hyperliquid EIP-712 signing, and Lighter tx signing. |
| **Frontend UI** | SolidJS `1.9.17`, TypeScript `7.0.2`, Vite `8.3.8`, Deno `2.9.8`, Biome `2.5.13` | 277 `.ts`/`.tsx` files (52,349 lines) | Dockable split/tab workspace (`web/src/workspace/`), 17 panel components (`web/src/panels/`), direct browser-to-exchange WebSocket/REST streams, IndexedDB per-browser footprint recorder (`lib/fp-store`), browser-local live trading worker (`web/src/trade/`). Initial app JS capped at `69 kB` (`web/package.json`). |
| **Storage** | Custom immutable columnar `.tdc.gz` partition files (`docs/format.md`) + **PostgreSQL 18** (`50` migrations `V1__init.sql`–`V50__account_keys.sql`) | ~16 bytes/1m bar (5 yrs BTCUSDT 1m = 42 MB) | Candles never enter PostgreSQL—stored on disk as delta/zigzag-varint columnar gzip files cached `max-age=31536000, immutable`. Postgres holds metadata, accounts/sessions, drawings, workspaces, alerts, journal, paper trades, 24h liquidations, 35d OI, 2d net taker flow, 30d BTC/ETH footprints, 7d/1y BTC/ETH/SOL heatmaps, and screener records. |
| **Deployment** | Single multi-stage `Dockerfile` (`debian:trixie-slim`), `deploy/compose.yml`, `deploy/systemd`, `deploy/nginx` | 1 Docker image + Postgres 18 | Designed for single-VPS self-hosting behind nginx + optional Cloudflare (`CF-Connecting-IP` / `X-Real-IP`). |

### 1.3 Repository Structure & Entry Points

```text
crates/
├── core/               # Candles, timeframes, indicators (10 modules), studies, backtest rules
├── codec/              # TDC1 columnar candle partition codec + heatmap block codec
├── venues/             # URLs & response parsers for 17 exchanges + Index (29 Venue variants, #![forbid(unsafe_code)])
├── store/              # Data directory layout & PostgreSQL 18 migration runner
├── ingest/             # Archive (data.binance.vision) + REST candle sync & rollup
├── render/             # Pure chart layout/frame/TPO/footprint/drawings model (headless-capable geometry)
├── wasm/               # Main browser chart/WebGL2 engine WASM (budget: 165 kB gz)
├── frost-script/       # Compiler, step-counted VM, strategy backtester, 24 built-in .frost sources
├── frost-script-wasm/  # Zero-import Frost Script WASM sandbox (budget: 93 kB gz)
├── footprint-wasm/     # High-speed opt-level=3 footprint folder WASM (budget: 13 kB gz)
├── heatmap-wasm/       # Orderbook heatmap coloring WASM (budget: 27 kB gz)
├── trade/              # Stateless Keccak-256 / secp256k1 / EIP-712 signer for Hyperliquid & Aster
└── trade-wasm/         # WASM wrapper for crates/trade (budget: 32 kB gz)

bins/
├── server/             # Entry point: `tradoor-server [serve | import-drawings | adopt | signal-research]`
├── backfill/           # Entry point: `tradoor-backfill <venue:SYMBOL> --from YYYY-MM-DD [--track]`
└── recorder/           # Entry point: `tradoor-recorder [--interval 600] [--once]`

signers/lighter/        # Go WASM wrapper around github.com/elliottech/lighter-go (budget: 2800 kB gz)
web/                    # SolidJS SPA, Web Workers (engine, heatmap, trade), IndexedDB store, 17 UI panels
migrations/             # 50 sequential PostgreSQL SQL migrations (V1..V50)
```

**CLI Entry Points Verified (`bins/*/src/main.rs`):**
1. `tradoor-server` (default `serve`): Launches Axum HTTP server (`TRADOOR_BIND`, default `127.0.0.1:8080`) plus ~13 hard-coded background Tokio tasks (catalog refresher, indices collector, econ calendar poller, alert watcher, flow collector, footprint collector + Binance aggTrades archive importer, heatmap + heatmap history collector, journal trade settler, Three-Drive signal scanner, paper-trading fill engine, liquidations collector, OI recorder, Telegram/Discord/Web Push dispatchers).
2. `tradoor-server signal-research <out.jsonl> [--coins 200] [--bars 3000]` (`bins/server/src/research.rs`): **The sole headless research CLI command.** Requires no database; fetches up to 3,000 4H bars (~500 days) from Binance/Bybit public klines, replays the hard-coded Three-Drive technical pattern (`drives.rs`), enriches each sighting with RSI/StochRSI/EMA/BTC context and 96 post-drive path bars, and dumps JSONL for offline parameter tuning.
3. `tradoor-server import-drawings` / `adopt`: Owner-ID migration utilities.
4. `tradoor-backfill` / `tradoor-recorder`: Historical candle archive downloader and periodic closed-day sync daemon (`--once` supported for cron).

### 1.4 Data Providers, Integrations & Market Coverage

Verified from `crates/venues/src/market.rs`, `bins/server/src/relay.rs`, `bins/server/src/indices.rs`, `bins/server/src/econ.rs`, `bins/server/src/ihsg.rs`, and `web/src/trade/venues/`:

* **Crypto Exchanges (17 exchanges, 28 spot/perp venues + `index` = 29 `Venue` variants, ~18,200 markets):**
  - *Note:* The README text still says "fifteen exchanges" (and lists 16), while `crates/venues/src/market.rs` includes **17** after Bitunix was added on `2026-12-02` (commit `4c2a5d4`): **Binance** (spot/perp), **Bybit** (spot/perp), **OKX** (spot/perp), **Bitget** (spot/perp, including Bitget stock tokens), **Hyperliquid** (perp, including HIP-3 `trade.xyz` SPX/NDX/commodities/FX perps), **Kraken** (spot/perp), **Lighter** (perp), **Gate** (spot/perp), **Aster** (spot/perp), **HTX** (spot/perp), **Bitfinex** (spot/perp), **Deribit** (perp), **Coinbase** (spot), **Bitstamp** (spot/perp), **BingX** (spot/perp), **BloFin** (perp), **Bitunix** (perp).
* **Derived / Non-Exchange Feeds:**
  - **Crypto Market Caps & Dominance (`bins/server/src/indices.rs`):** `TOTAL`, `TOTAL2`, `TOTAL3`, `TOTALES`, `OTHERS`, `BTC.D`, `ETH.D`, `USDT.D`, `OTHERS.D` computed server-side from **CoinGecko's free API** (`/global` + `/coins/markets` top 250, stored minute-by-minute in Postgres).
  - **TradFi Macro / Equity Indices:** Delayed **VIX** from Cboe CSV/quote (`indices.rs`); **IHSG** (`^JKSE`) daily candles from Yahoo Finance (`ihsg.rs`).
  - **US Economic Calendar (`bins/server/src/econ.rs`):** Scrapes unofficial `api.nasdaq.com/api/calendar/economicevents` (browser User-Agent spoofed) + parses HTML from `federalreserve.gov/monetarypolicy/fomccalendars.htm` for CPI, PPI, FOMC, NFP, PCE, GDP.
* **Notification Channels:** Telegram Bot (`TRADOOR_TELEGRAM_TOKEN`, long-polled), Discord OAuth/Bot (`TRADOOR_DISCORD_*`), Browser Web Push (`push.rs`).
* **Live Trade Execution (`web/src/trade/`):** Only **Hyperliquid** (`web/src/trade/venues/hl.ts`, EIP-712 via `crates/trade-wasm`) and **Lighter** (`web/src/trade/venues/lighter.ts`, via `signers/lighter` Go WASM). Keys are stored locally in the browser (`keystore.ts`) and signed inside `trade-worker.ts`.
* **CRITICAL GAPS FOR CRYPTO RESEARCH (100% Absent):**
  - No EVM/Solana/Cosmos/Bitcoin RPCs or archive node access.
  - No smart-contract source/ABI/proxy/upgrade/admin-key inspection.
  - No DeFi fundamentals (TVL, protocol fees, revenue, P/F, treasuries, stablecoin flows, DEX pools, yields).
  - No tokenomics (supply emissions, unlock cliffs, vesting contracts, holder concentration, CEX inflows/outflows).
  - No governance (Snapshot, Tally, Discourse forums, DAO proposals).
  - No developer/code intelligence (GitHub commits, PRs, releases, audits).
  - No news, social sentiment, Crypto Twitter, Telegram alpha channels, or unstructured document ingestion.

### 1.5 AI / Agent / MCP / Plugin Extensibility & Headless/Autonomous Support

| Capability | Present in Tradoor? | Primary-Source Evidence |
|---|---|---|
| **MCP Server or Client** | **No (0%)** | Full-repo grep for `mcp`, `modelcontextprotocol`, `jsonrpc` across all `.rs`/`.ts`/`.tsx` files returns **zero** hits. |
| **LLM / AI Agent Integration** | **No (0%)** | Zero LLM SDK dependencies in `Cargo.toml` or `web/package.json`. Only `web/public/frost-script-ai.txt` exists—a static user-copyable prompt to convert Pine Script v6 into Frost Script via external AI chats. |
| **Plugin / Extension System** | **No (0%)** | No dynamic plugin loader, no webhook sinks, no external data-provider plugin interface. Venues are compile-time enums (`crates/venues/src/market.rs`), panels are hard-coded SolidJS components (`web/src/panels/`). |
| **Scripting Sandbox (`Frost Script`)** | **Yes, but strictly non-agentic** | `crates/frost-script/README.md`: Runs in a zero-import WASM sandbox (40M step cap, 40k char limit, 1M lookback cap). Can **only** read chart OHLCV/CVD candles and emit draw/backtest orders. Cannot access network, external APIs, text/research data, or trigger webhooks. |
| **Autonomous / Scheduled / Headless Execution** | **Minimal & Hard-Coded** | Live algo orders (`web/src/trade/algos.ts`: Chase, TWAP, Scale, Swarm) and live strategy execution (`web/src/trade/strategy-live.ts`) run **only inside an open browser tab** (`"They run while tradoor is open; a reload ends them"`). Server-side background loops (`bins/server/src/main.rs`) are fixed Rust tasks (market-data recording, price alerts, 4H Three-Drive screener, paper-trading). No generalized job scheduler, workflow engine, or headless agent runner. |
| **Programmatic API Surface (`bins/server/src/api.rs`)** | **Partial (Read-only market structure)** | Unauthenticated HTTP/JSON + SSE endpoints exist (`/api/catalog`, `/api/markets`, `/api/liquidations/{ticker}`, `/api/liquidations/{ticker}/live`, `/api/open-interest`, `/api/flow`, `/api/flow/minutes`, `/api/footprint`, `/api/heatmap`, `/api/signals`, `/api/econ`, `/api/index/candles`, `/data/{venue}/{SYMBOL}/manifest.json`). Per-IP token buckets (`bins/server/src/limits.rs`: 1,200 req/min global, 120 req/min OI, 8 live SSE streams), bypassed on loopback without `X-Real-IP`/`CF-Connecting-IP`. No OpenAPI/Swagger spec. |

### 1.6 License, Governance & Maintenance Health (as of Dec 2, 2026)

* **License:** **`AGPL-3.0-only`** (`LICENSE`, `Cargo.toml` line 9, `web/package.json` line 4). README explicitly warns: *"If you run a modified version for others over a network, you must offer them its source."*
* **Repo Age & Traction (GitHub API, `2026-12-02`):**
  - Created: `2026-10-24T06:03:43Z` (**39 days old**)
  - Last push: `2026-12-02T15:59:49Z` (active today)
  - Stars: **449** | Forks: **89** | Watchers: **5** | Open Issues: **0**
  - Releases: **30 releases** in 39 days (`v0.1.0` on `2026-10-24` → `v0.10.7` on `2026-12-02`; 8 releases between `2026-11-30` and `2026-12-02` alone).
* **Contributors & Bus Factor:**
  - `rsalianto`: **479 commits (99.6%)**
  - `aimanmalib`: **2 commits (0.4%)** (PRs `#6` and `#7`, merged Nov 28, 2026)
  - Total historical issues: **1** (`#2`, "Feature: Algo trading support", closed Nov 18, 2026).
* **Maturity Assessment:** Remarkably high engineering craftsmanship for a 39-day codebase (zero `unsafe` in `venues`, deterministic parser unit tests, tight WASM/JS size budgets, clean `docs/architecture.md`), explicitly built with AI coding assistance (README line 341: *"the AI tools it's built with"*). However, **maturity as a stable downstream platform is very low**: 50 DB migrations in 39 days, a single author with full roadmap autonomy, zero semantic API stability guarantees, and README already drifting behind code (lists 15/16 exchanges vs. 17 in `market.rs`; omits heatmaps, second-bars, Discord auth, and live Hyperliquid/Lighter trading).

### 1.7 Coupling Risks & Bottlenecks by Integration Mode

| Integration Mode | Feasibility | Licensing Impact | Maintenance & Coupling Risk | Verdict |
|---|---|---|---|---|
| **1. Hard Fork / Build Directly Inside Tradoor** | Poor — requires grafting Python/TS LLM/MCP/on-chain stack onto a Rust/SolidJS/Deno/Go-WASM charting monolith. | **High risk:** Full **AGPL-3.0** copyleft applies to all modified/combined server + UI code served over a network. | **Extreme:** 50 migrations & 30 releases in 39 days by 1 author means permanent rebase pain or immediate fork abandonment. | **Reject** |
| **2. Plugin / Frost Script Extension** | **Impossible** — no plugin API exists; Frost Script is a zero-import sandbox that cannot call networks, LLMs, or external data. | N/A | N/A | **Reject** |
| **3. Unmodified Sidecar + Thin MCP/HTTP Bridge** | **High** — self-host stock `tradoor:latest` Docker image (loopback-only) and wrap its `/api/*` + `/data/*` endpoints in a ~300-line MCP adapter; link reports to Tradoor via `?market=&tf=` URLs. | **Clean separation:** Running an unmodified AGPL-3.0 service in a separate process accessed over standard HTTP/JSON APIs avoids creating a derivative work of Tradoor in our core codebase *(confirm exact deployment boundary with counsel if distributing bundles)*. | **Low:** Coupled only to a small set of JSON endpoints (`/api/catalog`, `/api/open-interest`, `/api/flow`, `/api/liquidations/{ticker}`, `/api/footprint`, `/api/heatmap`, `/api/econ`). Easily replaceable with direct exchange/CCXT adapters if Tradoor changes endpoints. | **Viable Optional Peripheral** |
| **4. Clean-Room Pattern Borrowing** | **High** — adopt architectural ideas without copying AGPL code. | **Zero** (clean-room re-implementation). | **Zero** upstream coupling. | **Adopt** |

**Specific Tradoor Engineering Patterns Worth Borrowing (Clean-Room):**
1. **Immutable Columnar Candle Partitions (`TDC1` pattern):** Delta/varint-compressed static time-series files (or Parquet/DuckDB equivalents) instead of bloating Postgres with raw 1m candles.
2. **Zero-Lookahead Offline Replay (`bins/server/src/research.rs`):** Dumping every detected event with exact point-in-time context (`features` as known at bar `now`) + forward path bars (`path`) into JSONL so filters and theses can be statistically evaluated without lookahead bias.
3. **Allow-Listed SSRF-Safe Relay & DoH Hardening (`bins/server/src/relay.rs`):** Strict host + exact-path allow-lists and disabled HTTP redirects (`redirect::Policy::none()`)—an essential security pattern for any crypto research agent fetching untrusted external endpoints.

---

## Part 2: Comparative Audit of 7 Strongest Open-Source Foundations (2025–2026)

All metrics, licenses, languages, and architectural details below were verified directly via live GitHub API and source inspection on **December 2, 2026**.

### 2.1 Comparison Table of Top Competing Foundations

| # | Project & Verified URL | Archetype | Stars / Forks (Dec 2026) | Last Push | Verified License | Primary Stack | Crypto / On-Chain Depth | Autonomous / Headless Support |
|---|---|---|---|---|---|---|---|---|
| **0** | **Tradoor** [`tradoor-terminal/tradoor`](https://github.com/tradoor-terminal/tradoor) *(baseline)* | Browser Order-Flow Trading Terminal | 449 / 89 | 2026-12-02 | **AGPL-3.0-only** | Rust, WASM/WebGL2, SolidJS, Go (WASM), PG 18 | High CEX/perp-DEX microstructure (17 venues); **0% on-chain/DeFi/fundamental** | Fixed recorders + 1 CLI replay; live algos browser-only |
| **1** | **OpenBB ODP** [`openbq-org/OpenBB`](https://github.com/openbq-org/OpenBB) *(prev. `OpenBB-finance/OpenBB`)* | Financial Data Platform + MCP Server | 75,999 / 7,944 | 2026-11-29 | **Apache-2.0** *(relicensed from AGPL-3.0; GitHub API shows `NOASSERTION` due to 2-line copyright header)* | Python (FastAPI, Pydantic, `openbb-mcp-server`) | **Macro/TradFi + Deribit** strong; `openbb_crypto` extension is **price-only** (no on-chain/DeFi) | Headless REST API + stateless MCP server with dynamic tool discovery |
| **2** | **TradingAgents** [`TauricResearch/TradingAgents`](https://github.com/TauricResearch/TradingAgents) | Multi-Agent Financial Research CLI/TUI | 124,425 / 23,787 | 2026-12-01 | **Apache-2.0** | TypeScript (`v1.0.1`, Vercel AI SDK `ai@7`, Ink `8` TUI, Node 22+) | **Weak:** Equities/macro + Polymarket + Yahoo + proprietary **Tauric API**; no crypto on-chain/DeFi | Interactive TUI + `src/headless/run.ts` one-off runs; Markdown agents/skills |
| **3** | **Dexter** [`virattt/dexter`](https://github.com/virattt/dexter) | Autonomous Financial Research Agent | 28,057 / 3,466 | 2026-09-23 | **MIT in README, NO `LICENSE` file in repo** *(legal hygiene defect)* | TypeScript / Bun, LangChain, `pi-tui`, SQLite, Playwright, `croner`, Baileys | **Minimal:** Only 2 tools (`get_crypto_price_snapshot`, `get_crypto_prices`) via paid Financial Datasets API | **Strong:** `cron`, `heartbeat`, `memory`, `skills`, `subagent`, WhatsApp gateway, JSONL scratchpad evals |
| **4** | **NOFX** [`NoFxAiOS/nofx`](https://github.com/NoFxAiOS/nofx) | AI Crypto Trading Terminal + Autopilot | 13,370 / 3,077 | 2026-11-04 | **AGPL-3.0** | Go (3.18 MB) + TypeScript web UI (1.91 MB) | **High CEX perps:** Binance, Hyperliquid (`xyz`), OKX, Bitget + TradFi; includes `mcp/` client + `Claw402` | **Yes:** "Frontier" human-approved AI trade planning + "Autopilot" continuous strategy loop |
| **5** | **OpenClaw** [`openclaw/openclaw`](https://github.com/openclaw/openclaw) | Self-Hosted Autonomous Agent OS / Gateway | 395,580 / 83,067 | 2026-12-02 | **MIT** *(OpenClaw Foundation, 501(c)(3))* | TypeScript monorepo + native macOS/iOS/Android/Win/Linux apps | **0% native** (relies entirely on community skills & external MCP servers) | **Best-in-class daemon/gateway:** 20+ messaging channels, cron/skills, policy-enforced untrusted execution |
| **6** | **elizaOS** [`elizaOS/eliza`](https://github.com/elizaOS/eliza) | Web3 Agentic OS *(v4 on Vibestack)* | 19,946 / 5,910 | 2026-12-02 | **MIT** | **Eliza v4 `main`:** Java, Dafny `4.11`, Quint, TypeScript, Swift, Kotlin (Node 26) | Historically Web3/DeFi plugin-rich (`v1`/`v2.0.5`), now undergoing massive formal-spec rewrite on `main` | Always-on agent host/kernel, but extreme churn and heavy formal-verification build chain |
| **7** | **Crypto MCP Suites + NautilusTrader** *(Composable Data & Quant Layer)* | Modular Data MCPs + Deterministic Backtester | `web3-research-mcp`: 172; `nautilus_trader`: 32,002 | `2026-11-28` to `2026-12-02` | **MIT** (`web3-research-mcp`), **Apache-2.0** (`coingecko-typescript`), **LGPL-3.0** (`nautilus_trader`), Hosted APIs (CoinGecko/DefiLlama/Dune) | TypeScript (MCPs) + Rust/Python (`nautilus_trader`) | **Highest fundamental + on-chain depth:** CoinGecko (15k+ tokens), DefiLlama (23 DeFi tools: TVL/fees/yields/hacks/treasuries), Dune (26+ DuneSQL/decoded contracts) | **Native MCP** (`mcp.api.coingecko.com/mcp`, `mcp.defillama.com/mcp`, `api.dune.com/mcp/v1`) + deterministic Rust/Python quant engine |

> **Notable Ecosystem Deletions / Caveats Verified in Late 2026:**
> * **`goat-sdk/goat`** (1,018 stars, MIT) is **officially `[Archived]`** as of `2026-07-02` ("Read-only historical snapshot. No issues, PRs, or updates")—do not build on it.
> * **`Tomortec/CryptoTradingAgents`** (288 stars, Apache-2.0) has been **stale since `2025-12-22`** (almost 1 year unmaintained) and reflects the obsolete 2025 Python architecture before `TauricResearch/TradingAgents` rewrote to TypeScript.
> * **`karpathy/autoresearch`** (100,951 stars, created `2026-03-06`, pushed `2026-03-26`) is a **design paradigm**, not a financial codebase (41 kB Python for single-GPU `nanochat` training), and carries **no `LICENSE` file** in the repository—borrow its `program.md` + immutable-evaluator keep/revert methodology clean-room only.
> * **`virattt/ai-hedge-fund`** (64,953 stars, MIT, Python, pushed `2026-11-09`) explicitly labels itself an educational equity-persona PoC; useful only as a lightweight multi-analyst prompt reference.
> * **`AI4Finance-Foundation/FinRobot`** (8,507 stars, Apache-2.0, Python, pushed `2026-12-02`) and **`microsoft/RD-Agent`** (15,581 stars, MIT, Python, pushed `2026-10-21`) remain strong academic/quant-factor Python references, though neither is crypto-native.

### 2.2 Deep Architectural Notes on Each Competing Foundation

#### 1. Open Data Platform by OpenBB (`openbq-org/OpenBB`)
* **2026 Evolution:** Transitioned from AGPL-3.0 to **Apache-2.0** (`LICENSE` header confirms `Copyright (c) 2021-2026 OpenBB Inc. / All files in this repository are licensed under the Apache License, Version 2.0`), rebranded around **"connect once, consume everywhere"** (Python SDK, FastAPI REST, OpenBB Workspace, Excel, and `openbb-mcp-server`).
* **Crown Jewel to Reuse:** `openbb_platform/extensions/mcp_server` implements **stateless dynamic tool discovery**—hiding hundreds of financial endpoints behind a tiny discovery meta-tool so LLM agents avoid context-window bloat while calling any installed provider on demand.
* **Why NOT use it as our sole base:** Core bundled providers (`openbb_platform/providers/`) are heavily TradFi/macro (`bls`, `cboe`, `cftc`, `deribit`, `ecb`, `eia`, `federal_reserve`, `finra`, `fred`, `imf`, `nasdaq`, `oecd`, `sec`, `tmx`). Its `openbb_crypto` extension exposes only `price` routes (`crypto_router.py`, `price/`). It provides **zero** autonomous research loop, thesis ledger, on-chain SQL, or adversarial verification.
* **Best Role:** **Plug-in MCP provider** for TradFi macro, rates/FRED, SEC/ETF flows, CFTC COT, and Deribit options/futures data.

#### 2. TradingAgents (`TauricResearch/TradingAgents`)
* **2026 Evolution:** Completely rewritten from its 2024–2025 Python/LangGraph academic demo into a polished **TypeScript v1.0.1 CLI/TUI agent** (`@tauric/tradingagents`, Vercel AI SDK `ai@7`, Ink `8` TUI, `pdfkit` report export, Biome, Node 22+). Features specialist subagents (`Equity Research`, `Macro Strategy`, `Quant Research`, `Risk Analysis`), user-authored Markdown agents/skills, mandatory inline citations, a headless runner (`src/headless/run.ts`), and `src/data/` connectors for `tauric`, `yahoo`, and `polymarket`.
* **Why NOT build directly on it:**
  1. **Proprietary Data Lock-In:** Core filings, statements, and news rely on a proprietary **Tauric API key** (`tauric.ai/signup`).
  2. **Equities/Macro Centric:** Apart from `polymarket`, it lacks crypto on-chain, DeFi, tokenomics, smart-contract, and exchange microstructure tools.
  3. **Request-Response Research Model:** Built primarily for interactive Q&A and one-off reports, not continuous event-driven monitoring or Brier-scored thesis tracking.
* **Best Role:** **Architectural reference** for Markdown-defined specialist agents/skills, mandatory numbered source citations, and `src/compute/` + `src/headless/` CLI ergonomics.

#### 3. Dexter (`virattt/dexter`)
* **2026 Evolution:** Grown well beyond a simple prompt loop into a full **TypeScript/Bun autonomous financial research harness** (`@mariozechner/pi-tui`, LangChain, `better-sqlite3`, Playwright browser automation, `croner` scheduler, WhatsApp gateway via `baileys`, and `src/tools/` spanning `bash`, `browser`, `cron`, `filesystem`, `finance`, `heartbeat`, `memory`, `search`, `skill.ts`, `subagent`) plus JSONL tool-result scratchpads and an `evals/` folder.
* **Why NOT build directly on it:**
  1. **License Hygiene Defect:** Although the README footer states *"licensed under the MIT License"*, **there is no `LICENSE` file in the repository** (GitHub `/license` API returns `404`), creating unnecessary legal ambiguity for commercial/team forks.
  2. **Equity-First Data Layer:** Verified in `src/tools/finance/crypto.ts`—crypto support consists strictly of two basic wrappers (`get_crypto_price_snapshot` and `get_crypto_prices`) backed by the paid `financialdatasets.ai` API. The other ~15 finance tools target US public equities (SEC filings, income/balance/cashflow statements, insider trades, institutional holdings).
  3. **Slower Recent Velocity:** Last push `2026-09-23` (~10 weeks dormant as of Dec 2, 2026), tied closely to LangChain abstractions.
* **Best Role:** **Strong blueprint** for a TypeScript autonomous financial researcher's local SQLite memory, `cron`/`heartbeat` daemon loops, and JSONL audit-trail scratchpads.

#### 4. NOFX (`NoFxAiOS/nofx`)
* **2026 Evolution:** At 13,370 stars, NOFX is the **closest existing open-source analog to "Tradoor + AI"**—a Go (`3.18 MB`) + TypeScript (`1.91 MB`) self-hosted AI trading terminal featuring **Frontier** (chart + AI conversation + explicit human trade approval across Binance USDT perps, Hyperliquid including `xyz`, OKX, and Bitget) and **Autopilot** (continuous strategy execution), with an internal `mcp/` client (`client.go`, `context_guard.go`, `payment/`, `registry.go`) and `Claw402`/`Vergex` data/AI routing.
* **Why NOT build directly on it:**
  1. **AGPL-3.0 Copyleft:** Same network-copyleft constraint as Tradoor.
  2. **Execution-First, Not Epistemic Research:** Optimized for turning indicator/price prompts into ladder/TWAP perp orders, not deep forensic on-chain/tokenomics/governance research or falsifiable thesis tracking.
  3. **Ecosystem Coupling:** Heavily wired around `Vergex` and `Claw402` infrastructure.

#### 5. OpenClaw (`openclaw/openclaw`)
* **2026 Evolution:** The breakout open-source autonomous agent runtime of 2026 (**395,580 stars**, MIT, 501(c)(3) OpenClaw Foundation). Provides a local-first Gateway connecting pluggable agent harnesses (Claude, Codex, local LLMs) to 20+ messaging channels (Telegram, Discord, WhatsApp, Slack, iMessage, etc.) and native desktop/mobile apps under a **"trusted gateway, untrusted execution, policy enforced by code"** security model.
* **Why NOT make it our core research engine (but DO consider it as a delivery surface):**
  - OpenClaw is a general-purpose assistant OS—it has **zero** built-in crypto/financial schemas, deterministic backtesting, epistemic verification gates, or structured market databases. Putting domain research logic inside ad-hoc OpenClaw skills risks turning the researcher into brittle prompt glue.
  - Conversely, exposing our **bespoke research core as an MCP server / CLI skill plugged into OpenClaw** (for users who already run OpenClaw) gives instant 20-channel chat delivery, cron scheduling, and mobile notifications for almost zero code.

#### 6. elizaOS (`elizaOS/eliza`)
* **2026 Evolution (Critical Primary-Source Warning):** Many developers still remember Eliza as the lightweight 2024–2025 TypeScript Web3 agent framework. **Live inspection of `main` on December 2, 2026 reveals a dramatic pivot to "Eliza v4 on Vibestack"**: a formal-specification workspace requiring **Node 26, `pnpm 10.24.0`, Dafny `4.11`, Quint**, and generating multi-language contracts across **Java (5.76 MB), Dafny (4.95 MB), TypeScript (4.43 MB), Swift (1.66 MB), and Kotlin (0.99 MB)** (while `v2.0.5` shipped Nov 11, 2026).
* **Why NOT build on it:** Extreme architectural churn, heavy formal-verification toolchain lock-in on `main`, and historical social-bot/memecoin-agent ergonomics that poorly fit rigorous quantitative/forensic crypto research.

#### 7. Composable Crypto MCP Suites + Deterministic Quant Engines
Instead of inheriting a monolithic framework's baggage, the 2026 crypto ecosystem has standardized data access around **official remote MCP servers** plus lightweight OSS local MCPs and institutional quant engines:
* **Official Hosted Crypto MCPs (Verified Dec 2026):**
  - **CoinGecko MCP:** `https://mcp.api.coingecko.com/mcp` (free/keyless) and `https://mcp.pro-api.coingecko.com/mcp` (Pro), companion SDK `coingecko/coingecko-typescript` (`Apache-2.0`, pushed `2026-12-01`). Covers 15,000+ coins, categories, market charts, global dominance.
  - **DefiLlama MCP:** `https://mcp.defillama.com/mcp` + [`DefiLlama/defillama-skills`](https://github.com/DefiLlama/defillama-skills) (23 structured DeFi tools covering TVL, protocol fees/revenues, yields, stablecoin flows, bridges, hacks, treasuries).
  - **Dune MCP:** `https://api.dune.com/mcp/v1` (26+ tools for table discovery, DuneSQL query authoring/execution across 100+ chains, decoded smart-contract tables, OAuth 2.0 / API key).
* **Open-Source Local Crypto MCPs:**
  - [`aaronjmars/web3-research-mcp`](https://github.com/aaronjmars/web3-research-mcp) (172 stars, **MIT**, TypeScript, pushed `2026-11-28`): Local MCP aggregating CoinGecko, CoinMarketCap, DeFiLlama, and web search with local research state storage; good quick-start or reference adapter.
  - [`nirholas/universal-crypto-mcp`](https://github.com/nirholas/universal-crypto-mcp) (44 stars, TypeScript, pushed `2026-12-01`, `NOASSERTION` license): EVM/DeFi/x402 tool pack *(note license ambiguity before embedding)*.
* **Deterministic Quant & Backtesting Layer (Optional Heavy Compute):**
  - [`nautechsystems/nautilus_trader`](https://github.com/nautechsystems/nautilus_trader) (32,002 stars, **LGPL-3.0**, Rust core + Python control plane, pushed `2026-12-02`): Far superior to Tradoor's browser-WASM backtester whenever an autonomous research agent needs reproducible, headless, multi-venue, event-driven quantitative simulation in Python.

---

## Part 3: Engineering Decision Matrix & Architecture Recommendation

### 3.1 Weighted Engineering Decision Matrix

Scoring scale: **1 (Severe Blocker / Unfit)** to **5 (Best-in-Class Fit)** for building a **novel, high-rigor autonomous crypto researcher** (combining on-chain/contract verification, DeFi/tokenomics fundamentals, market microstructure, continuous monitoring, and calibrated falsifiable theses).

| Evaluation Criterion | Weight | **Option A:** Fork / Build on Tradoor | **Option B1:** Build on OpenBB ODP | **Option B2:** Build on TradingAgents / Dexter | **Option B3:** Build on NOFX / elizaOS | **Option B4:** Build as OpenClaw Skills | **Option C (Recommended):** Bespoke Research Core + MCP / Tradoor Sidecar |
|---|---|---|---|---|---|---|---|
| **1. Crypto Fundamental & On-Chain Fit** *(RPCs, contracts, DeFi, unlocks, gov, SQL)* | 20% | **1.0** *(0% on-chain/DeFi)* | **2.0** *(Deribit + price only)* | **1.5** *(equities-first; 2 price tools in Dexter)* | **2.5** *(NOFX = CEX perps; elizaOS = v4 churn)* | **1.5** *(blank slate; depends on skills)* | **5.0** *(native Dune/DefiLlama/RPC/contract/gov MCPs)* |
| **2. Autonomous Loop & Epistemic Rigor** *(verification gates, thesis ledger, continuous daemons)* | 20% | **1.0** *(browser-bound; zero LLM/agent runtime)* | **1.5** *(data platform only, no agent loop)* | **3.5** *(Dexter has cron/evals; TA has citations/skills)* | **2.5** *(NOFX optimizes trade orders, not epistemic truth)* | **3.0** *(great daemon, weak domain verification)* | **5.0** *(purpose-built falsifiable thesis + code/SQL verification core)* |
| **3. Market Microstructure & Visual UX** *(charts, OI, flow, footprints, liquidations)* | 15% | **5.0** *(best-in-class Rust/WebGL2 terminal)* | **3.0** *(OpenBB Workspace, weak perps order flow)* | **2.0** *(CLI/TUI + PDF only)* | **3.5** *(NOFX Frontier charts, fewer venues)* | **1.5** *(chat-only)* | **4.5** *(consumes unmodified Tradoor sidecar API + chart deep-links)* |
| **4. License Freedom & Commercial Safety** | 15% | **1.5** *(AGPL-3.0 network copyleft)* | **5.0** *(Apache-2.0)* | **3.5** *(TA: Apache-2.0 + prop API; Dexter: missing `LICENSE` file)* | **2.5** *(NOFX: AGPL-3.0; elizaOS: MIT)* | **5.0** *(MIT, 501(c)(3))* | **5.0** *(100% MIT/Apache-2.0 core; AGPL sidecar strictly process-isolated)* |
| **5. Maintenance, Bus Factor & Upgrade Risk** | 15% | **1.0** *(39d old, 1 author, 50 migrations)* | **4.5** *(mature org, clean extension API)* | **3.0** *(TA rewritten 2026; Dexter quiet since Sep)* | **1.5** *(elizaOS v4 Dafny rewrite; NOFX coupled to Claw402)* | **4.0** *(massive community, fast churn)* | **4.5** *(we own core; thin adapters isolate upstream churn)* |
| **6. MVP Velocity (1–2 Engineers, 2–4 Weeks)** | 15% | **1.5** *(Rust+WASM+SolidJS+Go+PG18 build overhead)* | **3.5** *(clean Python, still must build agent core)* | **3.5** *(fast TS start, heavy equity refactoring)* | **2.0** *(heavy monoliths / Dafny toolchain)* | **4.0** *(fast chat prototype, brittle rigor)* | **4.5** *(focused Python/TS core + instant official MCPs)* |
| **Weighted Total (out of 5.00)** | **100%** | **1.78** | **3.08** | **2.80** | **2.43** | **3.15** | **4.78** |

### 3.2 Concrete Integration Blueprint for Option C (Bespoke Core + Peripheral Composition)

```text
┌────────────────────────────────────────────────────────────────────────────┐
│            BESPOKE AUTONOMOUS CRYPTO RESEARCH CORE (MIT / Apache-2.0)      │
│  • Epistemic Verification Engine (claim → SQL/Python/RPC proof → citation) │
│  • Persistent Protocol Knowledge Graph & Falsifiable Thesis Ledger         │
│  • Event-Driven Watcher & Scheduled Re-Evaluation Daemon                   │
│  • Sandboxed Code/SQL Compute (DuckDB / Python / optional NautilusTrader)  │
└──────────────┬──────────────────────────────────────────┬──────────────────┘
               │ MCP / Typed Tool Clients (Dynamic Discovery)
     ┌─────────┴──────────────────────────┐               │ Output / Control Surfaces
     ▼                                    ▼               ▼
┌─────────────────────────────┐  ┌───────────────────┐  ┌─────────────────────────────┐
│ Fundamental & On-Chain MCPs │  │ Market & Macro    │  │ Delivery & Visual Frontends │
│ • DefiLlama MCP (official)  │  │ • OpenBB ODP MCP  │  │ • CLI / Headless JSONL/MD   │
│ • Dune MCP (official SQL)   │  │   (Apache-2.0:    │  │ • OpenClaw Skill / MCP      │
│ • CoinGecko MCP (official)  │  │   FRED/SEC/Deribit│  │   (Telegram/Discord/Slack)  │
│ • Direct EVM/Solana RPCs    │  │ • [Optional]      │  │ • Deep-Links into Unmodified│
│   & Verified ABI/Proxy Diff │  │   Tradoor Sidecar │  │   Tradoor Charts            │
│ • GitHub / Governance APIs  │  │   (Stock Docker,  │  │   (?market=&tf= URLs)       │
└─────────────────────────────┘  │   read-only HTTP) │  └─────────────────────────────┘
                                 └───────────────────┘
```

#### Exact Specification of the Optional Tradoor Sidecar Bridge (Zero AGPL Coupling)
If the recommended research architecture incorporates CEX/perp-DEX microstructure (OI spikes, liquidation cascades, cross-exchange net taker flow divergence, orderbook liquidity walls, US macro event timing), we can expose a thin (~250–350 LOC) **read-only MCP adapter** pointing at a stock, unmodified self-hosted `tradoor:latest` container on loopback (`127.0.0.1:8080`, where per-IP rate limits are bypassed unless nginx forwards `X-Real-IP`):

| Read-Only Tradoor Endpoint (`bins/server/src/api.rs`) | Research Value Provided to Autonomous Agent | Caveat / Operational Limit |
|---|---|---|
| `GET /api/catalog` (or `/api/markets`) | Unified symbol discovery & 24h turnover across **17 exchanges / 29 venues (~18,200 markets)** | Refreshed every 30 min; prefer `/api/catalog` (200 KB brotli vs. 2.4 MB JSON). |
| `GET /api/open-interest?coin=&step=&from=&venues=` | Cross-exchange aggregated OI candles (35-day retention in Postgres) | First request for an untracked coin triggers recording (no backfill older than exchange limit). |
| `GET /api/liquidations/{ticker}` & `.../live` (SSE) | 1H/4H/12H/24H aggregated perpetual liquidations across exchanges + real-time SSE cascade trigger | Defaults to `BTCUSDT,ETHUSDT,SOLUSDT` unless configured via `TRADOOR_LIQUIDATIONS`. |
| `GET /api/flow?coin=` & `/api/flow/minutes?market=` | Per-minute spot vs. perpetual net taker delta across 11 core venues (2-day window) | BTC/ETH always recorded; up to 20 total coins tracked server-side. |
| `GET /api/footprint?market=&from=&to=` & `/api/heatmap` | Price-level bid/ask imbalance (BTC/ETH 30d) & Binance perp resting liquidity walls (BTC/ETH/SOL 7d fine / 1y minute) | Server-side coverage limited to majors (BTC/ETH for footprint; BTC/ETH/SOL for heatmap). |
| `GET /api/index/candles` & `GET /api/econ` | `TOTAL`/`TOTAL2`/`TOTAL3`/`BTC.D`/`USDT.D`/`VIX` + US CPI/PPI/FOMC calendar | Indices only exist from date your self-hosted Postgres began recording; `econ` relies on unofficial Nasdaq endpoint (brittle). |
| `/data/{venue}/{SYMBOL}/manifest.json` + `.tdc.gz` | Ultra-compact historical OHLCV archive populated by `tradoor-backfill`/`tradoor-recorder` | Requires running `tradoor-backfill --track` per market + decoding `TDC1` binary format (`docs/format.md`), or simply use CCXT/exchange archives/DuckDB directly if only OHLCV is needed. |
| **Deep-Link Output:** `https://<tradoor-host>/?market=<venue:SYMBOL>&tf=<interval>` | One-click human visual verification of any research alert/thesis on WebGL2 charts | Verified in `docs/architecture.md` line 403 (`web/src/lib/deeplink.ts`). |

**Key Trade-Off Note for Downstream Architecture Decisions:** Because Tradoor's server-side microstructure recording covers **all 17 venues for catalog/candles** but restricts deep server-side history to **majors** (BTC/ETH/SOL for liquidations/heatmaps, BTC/ETH for footprints, <=20 coins for net taker flow), **Tradoor should be an optional microstructure enrichment sidecar, NEVER a mandatory core dependency**. For long-tail altcoin/DeFi research (where the highest analytical alpha lives), our core must rely primarily on Dune, DefiLlama, CoinGecko, direct RPC/contract indexers, and direct exchange/CCXT APIs.

---

## Part 4: Primary-Source Verification Log

| Source / Artifact | Verified URL / Path | Snapshot Date | Key Facts Verified |
|---|---|---|---|
| Tradoor Repository & API | `https://github.com/tradoor-terminal/tradoor` (`1dceb37`, `v0.10.7`) | 2026-12-02 | Created `2026-10-24`, 449 stars, 89 forks, `AGPL-3.0-only`, 479/481 commits by `rsalianto`, 30 releases, 50 migrations, 126 `.rs` (51,127 LOC), 277 `.ts`/`.tsx` (52,349 LOC). |
| Tradoor Internals | `Cargo.toml`, `Dockerfile`, `docs/architecture.md`, `docs/format.md`, `crates/venues/src/market.rs`, `crates/frost-script/README.md`, `crates/trade/src/lib.rs`, `signers/lighter/main.go`, `bins/server/src/{main,api,limits,relay,econ,heatmap,research}.rs`, `web/package.json`, `web/src/trade/{algos,commands,strategy-live}.ts`, `web/public/frost-script-ai.txt` | 2026-12-02 | 17 exchanges / 29 `Venue` variants; 6 WASM bundles; zero MCP/LLM/plugin runtime; browser-only live algos (Hyperliquid/Lighter); `TDC1` columnar format; `signal-research` CLI; SSRF-hardened relay. |
| OpenBB ODP | `https://github.com/openbq-org/OpenBB` (redirected from `OpenBB-finance/OpenBB`) | 2026-12-02 | 75,999 stars, pushed `2026-11-29`, `LICENSE` = Apache-2.0 (`2021-2026 OpenBB Inc.`), `openbb_platform/extensions/mcp_server` (dynamic discovery), `openbb_crypto` (`price` only), core `deribit` + macro providers. |
| TradingAgents | `https://github.com/TauricResearch/TradingAgents` | 2026-12-02 | 124,425 stars, pushed `2026-12-01`, Apache-2.0, `v1.0.1` TypeScript rewrite (`ai@7`, `ink@8`), `src/headless/run.ts`, `src/data/{tauric,yahoo,polymarket}`, proprietary Tauric API key for filings/news. |
| Dexter | `https://github.com/virattt/dexter` | 2026-12-02 | 28,057 stars, pushed `2026-09-23`, no `LICENSE` file (API 404; README footer says MIT), TypeScript/Bun (`pi-tui`, `croner`, `better-sqlite3`, `baileys`, Playwright), `src/tools/finance/crypto.ts` (2 Financial Datasets price tools only). |
| NOFX | `https://github.com/NoFxAiOS/nofx` | 2026-12-02 | 13,370 stars, pushed `2026-11-04`, AGPL-3.0, Go + TypeScript, Frontier + Autopilot modes, `mcp/` client, Binance/Hyperliquid/OKX/Bitget perps + Vergex/Claw402. |
| OpenClaw | `https://github.com/openclaw/openclaw` | 2026-12-02 | 395,580 stars, pushed `2026-12-02`, MIT (OpenClaw Foundation 501(c)(3)), TypeScript + native apps, 20+ messaging channels, gateway/sandbox policy architecture. |
| elizaOS | `https://github.com/elizaOS/eliza` | 2026-12-02 | 19,946 stars, pushed `2026-12-02`, MIT, `v2.0.5` (`2026-11-11`), `main` pivoted to "Eliza v4 on Vibestack" (Java/Dafny 4.11/Quint/TS/Swift/Kotlin, Node 26). |
| Crypto MCPs & Quant Engines | `https://github.com/DefiLlama/defillama-skills`, `https://github.com/aaronjmars/web3-research-mcp`, `https://github.com/nirholas/universal-crypto-mcp`, `https://github.com/coingecko/coingecko-typescript`, `https://github.com/nautechsystems/nautilus_trader`, `https://github.com/karpathy/autoresearch`, `https://github.com/goat-sdk/goat` | 2026-12-02 | Hosted MCP endpoints (`mcp.api.coingecko.com/mcp`, `mcp.defillama.com/mcp`, `api.dune.com/mcp/v1`); `web3-research-mcp` (172 stars, MIT); `nautilus_trader` (32,002 stars, LGPL-3.0); `autoresearch` (100,951 stars, no `LICENSE`); `goat-sdk/goat` archived `2026-07-02`. |
