# Data, Tooling, MCP & Verifiable Alpha Primitives for an Autonomous Crypto Researcher (Late 2026)

**Date:** December 2026  
**Scope:** Production data infrastructure, live-verified APIs/CLIs/MCP servers, verifiable evidence & anti-hallucination architecture, and realistic operating cost tiers for an autonomous crypto researcher built to generate genuine analytical edge (not surface-level price summaries).  
**Verification Basis:** Live web research and direct endpoint/GitHub verification performed December 2, 2026. Any sales-gated or unconfirmed pricing/limit is explicitly marked `[UNVERIFIED]`.

---

## Executive Summary & Key 2025–2026 Structural Shifts

Building an autonomous crypto researcher in late 2026 looks materially different from 2024. Six structural shifts directly shape what stack generates real alpha vs. what blows up a budget:

1. **Legacy free SQL & social firehoses disappeared or restructured:**
   - **Dune Analytics** converted its permanent free tier to **view-only** (new accounts get a limited 7–14 day trial with 2,500 credits; ongoing programmatic SQL/API requires paid plans starting at ~$65–$75/mo). Dune also **sunsetted its Sim / Echo real-time API on August 1, 2026**, consolidating agentic access into its hosted MCP (`https://api.dune.com/mcp/v1`) and DuneSQL.
   - **Flipside Crypto** broke up in mid-2026: its blockchain data arm was sold to **SonarX** (May 2026) and its AI unit was acquired by **Deloitte** (July 2026, relaunched as Edisyl). Do **not** architect around Flipside's former free SQL API.
   - **X (Twitter) API** phased out fixed self-serve tiers ($200/mo Basic, $5,000/mo Pro) for new sign-ups in favor of **Pay-Per-Use** ($0.005/post read = $5.00 per 1,000 posts; $0.010/user lookup), which xAI's Grok `x_search` tool mirrors ($5.00/1k posts). Meanwhile, X's early-2026 crackdown on incentivized posting ("InfoFi") forced **Kaito** to sunset its open Yaps program and pivot to curated creator tooling (Kaito Studio).
2. **A genuine $0–$30/mo high-edge stack now exists by replacing SaaS SQL with local Rust extractors + free institutional-grade market APIs:**
   - Combining **Envio HyperSync** (free fair-use token) + **Paradigm `cryo`** + local **DuckDB/Parquet** eliminates 80%+ of Dune credit burn for bespoke historical log/trace queries.
   - **Hyperliquid** (keyless 1,200 weight/min + public S3 archives), **Polymarket** (keyless Gamma/CLOB/Data APIs), **Binance/Bybit/OKX/Deribit** (free public REST/WS), **Sourcify v2**, **Foundry `cast`**, **Snapshot**, **Discourse `.json`**, and **Neynar Farcaster** (10M free credits/mo) expose institutional-grade truth at $0.
3. **Agent-native x402 micropayment APIs eliminate fixed SaaS cliffs:**
   - In 2025–2026, **Allium** (`agents.allium.so`, ~$0.01–$0.03/query), **Birdeye** (~$0.003/req), **Arkham** (~$0.20/credit), and **Messari** (~$0.15/call) introduced pay-per-request agentic billing (x402 rails). An autonomous researcher can trigger surgical institutional lookups during deep dives without paying $300–$1,500/mo fixed subscriptions.
4. **Official vendor MCP servers matured — but CLIs + Python still win for verifiable math:**
   - CoinGecko, Dune, Blockscout, Alchemy, Helius, Nansen, DefiLlama, Token Terminal, LunarCrush, and GitHub all ship official MCP servers in 2026.
   - **Architectural rule:** Use MCP servers for interactive exploration and metadata discovery; use deterministic CLIs (`cast`, `cryo`, `gh`) and typed Python SDKs (`ccxt`, `hyperliquid-python-sdk`, `py-clob-client`) wrapped in a **content-addressed receipt layer + Python calculation sandbox** for any claim entering a published thesis.
5. **The DefiLlama API boundary is sharper than commonly assumed (live-probed Dec 2, 2026):**
   - `https://api.llama.fi/overview/fees`, `https://yields.llama.fi/pools`, and `https://coins.llama.fi/prices/current/...` returned **HTTP 200** keyless.
   - `https://api.llama.fi/emissions` returned **HTTP 402 Payment Required** (gated behind the $300/mo API Plan). Crucially, DefiLlama's **$49/mo Pro plan does NOT include programmatic API access** (web UI & spreadsheets only).
6. **Genuine alpha comes from cross-domain discrepancy detection, not summarization:**
   - Every major edge vector requires joining at least two orthogonal truth layers — e.g., **on-chain contract storage (`cast`) vs. governance/whitepaper claims**, **fee collector inflows vs. token emission overhang**, **Deribit IV skew + Hyperliquid whale positioning vs. Polymarket catalyst odds**, or **Bubblemaps/Nansen wallet clusters vs. CT KOL shilling**.

---

## 1. Concrete Crypto Data, API & Primitive Ecosystem (2025–2026)

### 1.1 On-Chain State, Smart-Contract Truth & Treasury Forensics

Surface-level research trusts dashboards; edge-generating research verifies raw state, bytecode, proxy slots, admin privileges, and multisig queues directly.

| Provider / Primitive | Role & Edge Unlocked | Key Endpoints / Interfaces (Verified Dec 2026) | Free Tier & Rate Limits | Paid Tiers (2025–2026) | Primary Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Alchemy** | Primary EVM (+ Solana) JSON-RPC, archive state, trace/debug, webhooks | JSON-RPC (`eth_call`, `eth_getStorageAt`, `eth_getLogs`, `debug_trace*`) + Official MCP | **Permanent Free:** 30M Compute Units (CUs)/mo, ~15–25 req/s (up to 300 CU/s) | **Growth:** $49/mo + ~$0.52 / 1M overage CUs | [alchemy.com/pricing](https://www.alchemy.com/pricing) |
| **Helius** | Premier Solana RPC, parsed transactions, DAS API, webhooks, LaserStream gRPC | Solana JSON-RPC, Enhanced Tx API, DAS API, Official MCP (`helius-labs/core-ai`) | **Permanent Free:** 1M credits/mo, 10 RPS RPC, 2 RPS DAS/Enhanced | **Developer:** $49/mo (10M credits, 50 RPS); scales to Business/Enterprise | [helius.dev/pricing](https://www.helius.dev/pricing) |
| **QuickNode** | Broad 80+ chain production RPC & trace add-ons | Multichain JSON-RPC, Streams, x402 promos | **No permanent free tier:** 1-month trial (10M credits, 15 RPS) | **Core/Discover:** Starts at $49/mo (~80M credits) | [quicknode.com/pricing](https://www.quicknode.com/pricing) |
| **PublicNode / LlamaRPC / dRPC** | Keyless fallback RPCs & load-balanced archive routing | Public EVM/non-EVM JSON-RPC endpoints | Free keyless (variable rate limits; archive/trace restricted on public nodes) | dRPC pay-as-you-go for archive/trace workloads `[UNVERIFIED exact $/CU]` | [publicnode.com](https://www.publicnode.com/) · [llamarpc.com](https://llamarpc.com/) · [drpc.org](https://drpc.org/) |
| **Envio HyperSync & HyperRPC** | Ultra-fast Rust EVM log/block/tx/trace extraction (**up to ~2,000x faster** than `eth_getLogs`) | Python/Rust/TS SDKs (`hypersync-client`), HyperRPC read-only JSON-RPC | **Free Dev Tier:** Fair-use rate limit (API token required via dashboard; `/height` keyless) | **Production:** Starts at **$70/mo** (scaling by event volume & storage) | [docs.envio.dev/docs/HyperSync](https://docs.envio.dev/docs/HyperSync/overview) · [envio.dev/pricing](https://envio.dev/pricing) |
| **Paradigm `cryo`** | Local Rust CLI/Python extractor dumping blocks, logs, traces, state diffs to Parquet/DuckDB | CLI `cryo logs ... --rpc ...` -> local Parquet/CSV/Arrow | **100% Free OSS** (Apache-2.0; limited only by your RPC or HyperRPC backend) | $0 (local compute) | [github.com/paradigmxyz/cryo](https://github.com/paradigmxyz/cryo) |
| **Dune Analytics** | Decoded cross-chain SQL warehouse (100+ chains, Spellbook) | REST `api.dune.com`, Official Hosted MCP `https://api.dune.com/mcp/v1`, CLI, `dune-client` *(Sim/Echo API sunset Aug 1, 2026)* | **View-only permanent free tier** (no ongoing API/SQL). New accounts get 7–14d trial with 2,500 credits. | **Analyst:** ~$75/mo (~$65/mo annual, 4k credits, 40 RPM, 1 GB). **Plus:** ~$399/mo (~$349/mo annual, 25k credits, 200 RPM, 15 GB). Export: 2–10 credits/MB. | [dune.com/pricing](https://dune.com/pricing) · [docs.dune.com](https://docs.dune.com/) |
| **Flipside Crypto** | *(Historical warning)* Legacy community SQL analytics | **Divested:** Crypto data sold to **SonarX** (May 2026); AI arm sold to **Deloitte / Edisyl** (July 2026) | N/A — do not build on Flipside free SQL | Enterprise via SonarX / AWS Marketplace `[UNVERIFIED pricing]` | [sonarx.com](https://sonarx.com/) |
| **Allium** | Enterprise normalized DEX prices, wallet balances, SQL-to-API (20–100+ chains) | REST API, Data Warehouse shares, **x402 agentic gateway** (`agents.allium.so`) | Free Explorer signup credits (approx. 30 RPM / 1k req/day) `[UNVERIFIED exact cap]` | **x402 pay-per-call:** ~$0.01–$0.03/query. **Enterprise:** Custom sales-led. | [allium.so](https://www.allium.so/) · [docs.allium.so](https://docs.allium.so/) |
| **DefiLlama** | Canonical TVL, protocol fees/revenue, DEX volume, stablecoins, yields, hacks, raises, unlocks | **Keyless (live-verified HTTP 200):** `api.llama.fi/protocols`, `/overview/fees`, `coins.llama.fi`, `yields.llama.fi/pools`. **Paywalled (live-verified HTTP 402):** `api.llama.fi/emissions` -> `pro-api.llama.fi`. Hosted MCP: `https://mcp.defillama.com/mcp` | **Open ($0):** Keyless TVL, basic prices, core fees/DEX/yields | **Pro ($49/mo):** Web UI, spreadsheets, LlamaAI **ONLY (NO API)**. **API Plan ($300/mo or $3k/yr):** `pro-api.llama.fi`, 1k RPM, 1M calls/mo (+$0.60/1k), unlocks/emissions & advanced yields/fees. | [defillama.com/subscription](https://defillama.com/subscription) · [defillama.com/docs/api](https://defillama.com/docs/api) |
| **Token Terminal** | Standardized crypto financial statements (fees, revenue, token incentives, earnings, active users) | Web Studio, Sheets/Excel, BigQuery/Snowflake, Official MCP, REST API | **Free:** Basic web explorer + up to 3 custom charts | **Pro:** $350/user/mo (exports, sheets, MCP). **REST API / Datashare:** Custom institutional sales-led `[UNVERIFIED exact $]`. | [tokenterminal.com/pricing](https://tokenterminal.com/pricing) |
| **Artemis Analytics** | Institutional L1/L2 fundamentals, stablecoin flows, chain comparisons, equities/crypto comps | Web dashboards, `ART`/`ARTINFO` sheets formulas, REST API, Python SDK | **Free:** Basic web dashboards | **Investor:** $100/mo (web/sheets). **Managing Director / API / SDK:** $50,000+/yr custom institutional `[UNVERIFIED exact floor]`. | [artemisanalytics.com](https://www.artemisanalytics.com/) |
| **Nansen** | Labeled "Smart Money" entities, fund/VC/MM wallet tracking, token PnL, netflows | REST API, Official CLI (`nansen-ai/nansen-cli`), Hosted MCP (`https://mcp.nansen.ai`) | **Free:** 100 trial credits + daily top-up to 10 credits | **Pro:** $69/mo ($49/mo annual) w/ **2,000 API credits/mo** (1–5+ credits/call). Extra credits: **$10 per 10,000 credits**. | [nansen.ai/plans](https://www.nansen.ai/plans) · [docs.nansen.ai](https://docs.nansen.ai/) |
| **Arkham Intelligence** | Entity attribution, exchange wallets, fund treasury tracking, live alerts | Web explorer, Classic/Ultra API, **x402 pay-per-request** | Web explorer & labels free; no free programmatic API | **Classic API:** Starts ~$100/mo. **Enterprise/Ultra:** ~$1,500+/mo `[UNVERIFIED]`. **x402:** ~$0.20/credit. | [intel.arkm.com](https://intel.arkm.com/) · [docs.arkm.com](https://docs.arkm.com/) |
| **Bubblemaps** | Visual & programmatic token holder cluster analysis (detects bundled/insider/KOL wallets) | REST Data API, iFrame embeds | Free web lookups | **Data API:** ~$170/mo (~100k credits); custom enterprise | [bubblemaps.io](https://bubblemaps.io/) |
| **Etherscan API v2** | Unified multichain (60+ EVM chains) verified source, ABIs, contract creation, txs | `https://api.etherscan.io/v2/api?chainid={id}&...` (single API key) | **Free ($0):** 3 req/s, 100k calls/day, ~90% chain coverage, 1k records/page. **Verified source & ABI endpoints remain free across ALL chains.** | **Lite:** $49/mo (5 req/s, 100% chain coverage). **Standard:** $199/mo (10 req/s, 200k/day, Pro endpoints). **Advanced:** $299/mo (20 req/s, 500k/day). Overage: $3/100k calls. | [docs.etherscan.io/v2-migration](https://docs.etherscan.io/v2-migration) · [etherscan.io/apis](https://etherscan.io/apis) |
| **Sourcify v2** | Decentralized, open-source contract verification, **storage layouts**, source maps, exact bytecode match | **Live-verified HTTP 200:** `https://sourcify.dev/server/v2/contract/{chainId}/{address}` *(v1 sunsetted)* | **100% Free & Open Source** (keyless read API; async ticket `/v2/verify` for writes) | $0 | [docs.sourcify.dev](https://docs.sourcify.dev/) |
| **Blockscout** | Open-source explorer across 100+ EVM & niche L2/L3 chains + AI-optimized MCP | REST API v2 + Official MCP (`blockscout/mcp-server`) | Free public instances & shared MCP gateway (tight public rate limits) | Blockscout PRO API key for high-throughput multichain MCP `[UNVERIFIED exact tiers]` | [docs.blockscout.com](https://docs.blockscout.com/) · [github.com/blockscout/mcp-server](https://github.com/blockscout/mcp-server) |
| **Safe Transaction Service** | Protocol multisig treasury tracking: signers, thresholds, **pending/queued txs** before execution, ERC-20/NFT flows | `https://safe-transaction-{chain}.safe.global/api/v1/safes/{addr}/...` (JWT `Authorization: Bearer`) | Free developer API keys via Safe Developer Portal (authenticated gets dedicated quota vs. tight anonymous limits) | Custom enterprise/self-hostable OSS (`safe-global/safe-transaction-service`) | [docs.safe.global](https://docs.safe.global/) |
| **L2BEAT (ETHBEAT)** | Rollup stage ratings, sequencer centralization, upgradeability exit windows, TVS | **Live-verified HTTP 200:** `https://l2beat.com/api/scaling/summary` (`api.l2beat.com/v1/tvs`, `/v1/activity`) | **Free keyless** JSON endpoints (respect Cloudflare/DDoS backoff) | $0 | [l2beat.com](https://l2beat.com/) |

**Why this layer beats "price summary bots":** With just Alchemy Free + Sourcify v2 + Etherscan v2 Free + Safe API + Foundry `cast`, an agent can detect a protocol team queueing an unannounced proxy upgrade on a 3-of-5 Safe multisig with a 0-second timelock *before* it hits Crypto Twitter.

---

### 1.2 Market Microstructure, Derivatives & Prediction Markets

Price alone is lagging noise. Real market-structure edge comes from **positioning crowdedness** (funding, OI, basis), **options-implied tail risk** (Deribit IV skew & term structure), **executable liquidity depth** (not headline TVL), and **real-money catalyst odds** (Polymarket/Kalshi).

| Provider / Venue | Edge Unlocked | Key Endpoints / Access (Verified Dec 2026) | Free Tier & Rate Limits | Paid Tiers (2025–2026) | Primary Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hyperliquid** | Transparent perp/spot CLOB: **live whale/vault positions**, funding, OI, L2 orderbooks, liquidations | **Live-verified HTTP 200:** `POST https://api.hyperliquid.xyz/info` (`clearinghouseState`, `l2Book`, `allMids` = weight 2; `metaAndAssetCtxs`, `fundingHistory` = weight 20 + pagination weight); WS `wss://api.hyperliquid.xyz/ws`; **AWS S3 historical archives** | **100% Free Keyless:** 1,200 weight/min/IP; 10 WS conns, 1,000 active subscriptions/IP | $0 (third-party dedicated nodes/GoldRush if scaling past IP caps) | [hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api) |
| **Binance / Bybit / OKX Futures** | Global perp/futures funding, OI, mark/index basis, L2 books, liquidations, top-trader L/S ratios | Direct public REST/WS endpoints, unified cleanly via **`ccxt`** | **100% Free Public Data** (IP weight limits; e.g., Binance 2,400 weight/min; note regional geo-blocks for US IPs on Binance.com) | $0 for market data (self-host aggregator/DB for cross-exchange rollups) | [binance-docs.github.io](https://developers.binance.com/) · [bybit-exchange.github.io](https://bybit-exchange.github.io/docs/) · [okx.com/docs-v5](https://www.okx.com/docs-v5/en/) |
| **Deribit** | Canonical crypto **options market**: IV surfaces, 25-delta risk reversals (skew), term structure, DVOL, dealer gamma/open interest by strike | Public JSON-RPC / REST / WS (`public/get_book_summary_by_currency`, `public/get_ticker`, `public/get_volatility_index_data`) | **100% Free Public Data** | $0 for live market data; historical tick archives via Tardis.dev `[UNVERIFIED pricing]` | [docs.deribit.com](https://docs.deribit.com/) |
| **Coinalyze API** | Free cross-exchange aggregated OI, predicted funding, liquidations, L/S ratios | REST API with free API key | **Free:** ~40 RPM (attribution requested for public sites). **Constraint:** Intraday bars capped at ~1,500–2,000 points (~25–33h of 1m bars). | Free-only model | [api.coinalyze.net/v1/doc](https://api.coinalyze.net/v1/doc/) |
| **CoinGlass API v4** | Cross-exchange liquidation heatmaps, ETF netflows, options OI, L2/L3 depth across 30+ venues | `https://open-api-v4.coinglass.com` (`CG-API-KEY` header) | **No permanent free API tier** | **Hobbyist:** ~$29/mo (~80+ endpoints, 30 RPM). **Startup:** ~$79/mo (130+ endpoints). **Standard:** ~$299/mo (150+ endpoints). **Pro:** ~$699/mo (160+ endpoints, L2/L3 depth). | [coinglass.com/pricing](https://www.coinglass.com/pricing) · [docs.coinglass.com](https://docs.coinglass.com/) |
| **GeckoTerminal (CoinGecko)** | Broadest multichain DEX pool discovery & historical OHLCV (200+ networks) | **Live-verified HTTP 200:** `https://api.geckoterminal.com/api/v2/...` | **Free Keyless:** 30 RPM | Scales via CoinGecko API plans: **Basic** $35/mo (100k credits, 250 RPM), **Analyst** $129/mo (500k credits, 500 RPM), **Lite** $499/mo | [geckoterminal.com/dex-api](https://www.geckoterminal.com/dex-api) · [coingecko.com/en/api/pricing](https://www.coingecko.com/en/api/pricing) |
| **DexScreener** | Ultra-fast real-time DEX pair liquidity, tx counts, buy/sell imbalance | **Live-verified HTTP 200:** `https://api.dexscreener.com/latest/dex/...` | **Free Keyless:** 300 RPM (pairs/search), 60 RPM (boosts/profiles). **Constraint:** No native historical OHLC candles. | Public-only model | [docs.dexscreener.com](https://docs.dexscreener.com/) |
| **Jupiter API** | Solana executable slippage probing (quote $10k/$100k/$1M round-trip impact across Raydium/Orca/Meteora) | Quote/Swap v2 REST APIs | **Keyless:** 0.5 RPS (30 RPM). **Free Registered Key:** 1 RPS (60 RPM). Execution endpoints cost 0 credits. | **Developer:** $25/mo (10 RPS, 25M credits); **Launch/Pro:** $100–$500+/mo (up to 150 RPS) | [dev.jup.ag](https://dev.jup.ag/) |
| **Birdeye** | Deep Solana + EVM trader PnL, token holder metrics, historical DEX OHLCV | REST API + **x402 pay-per-request** | **Standard Free:** 30,000 CUs/mo at 1 RPS (restricted endpoints) | **Lite:** $39/mo (2.5M CUs); **Starter:** $99/mo (8M CUs); **x402:** ~$0.003/req | [docs.birdeye.so](https://docs.birdeye.so/) |
| **Polymarket** | Real-money event probabilities (ETF approvals, TGE FDVs, Fed decisions, hacks, regulatory rulings) + whale bet tracking | **Live-verified HTTP 200:** Gamma API (`gamma-api.polymarket.com`, 300 req/10s), CLOB API (`clob.polymarket.com`, 1,500 req/10s reads), Data API v1/v2 (800–1,000 req/10s), WebSocket | **100% Free Keyless Reads** (no subscription; Polygon wallet EIP-712 sig required only for trading) | $0 for data | [docs.polymarket.com](https://docs.polymarket.com/) |
| **Kalshi** | CFTC-regulated US macro & crypto-adjacent event contracts (CPI, Fed, SEC/legislation) | `https://external-api.kalshi.com/trade-api/v2` + WS `wss://external-api-ws.kalshi.com/trade-api/ws/v2` | **Free Keyless Public Reads**; Basic auth tier = 200 read tokens/s (~20 req/s) | $0 for data (higher tiers via volume) | [trading-api.readme.io](https://trading-api.readme.io/) |

**Microstructure Alpha Primitive — Executable Liquidity Ratio (ELR):** Rather than trusting self-reported "TVL" or CoinMarketCap volume, the researcher quotes a synthetic $100k and $500k sell order via **Jupiter** (Solana) or **0x / 1inch / KyberSwap** (EVM) and checks ±2% CEX book depth via **CCXT / Hyperliquid `l2Book`**. Tokens with >$50M reported daily volume and >5% slippage on a $100k exit are flagged immediately as wash-traded or liquidity-hollow.

---

### 1.3 Tokenomics, Unlocks, Governance & Code Velocity

Token unlocks, governance parameter changes (fee switches, collateral onboarding, emission cuts), and quiet GitHub commits routinely lead price by days to weeks.

| Provider / Primitive | Edge Unlocked | Key Endpoints / Access (Verified Dec 2026) | Free Tier & Rate Limits | Paid Tiers (2025–2026) | Primary Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Snapshot GraphQL** | Off-chain temperature checks, DAO sentiment, whale voting power & quorum tracking | **Live-verified HTTP 200:** `POST https://hub.snapshot.org/graphql` | **100% Free Keyless** (fair-use rate limiting) | $0 | [docs.snapshot.org](https://docs.snapshot.org/) |
| **Tally Governance API** | On-chain Governor Bravo / OpenZeppelin Governor proposals, delegate voting records, timelock queuing | `POST https://api.tally.xyz/query` (`Api-Key` header) | **Free API Key:** ~1 req/s conservative public rate limit | Custom higher limits via `support@tally.xyz` `[UNVERIFIED pricing]` | [docs.tally.xyz](https://docs.tally.xyz/) |
| **Discourse Governance Forums** | Earliest-stage signal: fee switches, tokenomics revamps, RFCs, delegate drama (Uniswap, Aave, Arbitrum, Optimism, Sky, Lido, Compound, EigenLayer) | **Live-verified HTTP 200:** Append `.json` to any forum URL (e.g., `https://gov.uniswap.org/latest.json`, `/t/{slug}/{id}.json`, `/categories.json`) | **100% Free Keyless Read** on public governance forums (respect polite polling/ETags) | $0 | [docs.discourse.org](https://docs.discourse.org/) |
| **Tokenomist (fka TokenUnlocks)** | Structured cliff & linear vesting schedules, insider/VC/team allocations, daily emissions across 1,500+ tokens | `https://api.tokenomist.ai` (legacy `api.unlocks.app`) | **Free Trial:** ~1,000 test requests | **Pro:** Starts ~$41.40/mo (limited -1/+1 yr window) up to **$249+/mo** (Standard/Elite/Enterprise: 50k–500k+ credits, 10+ yr history) | [tokenomist.ai](https://tokenomist.ai/) · [docs.tokenomist.ai](https://docs.tokenomist.ai/) |
| **On-Chain Vesting Direct Reads** | Zero-cost ground truth that catches *unreported* unlocks & OTC wallet transfers | Foundry `cast` + `cryo` reading Sablier, Hedgey, Magna, LinearVesting, and Team Multisig ERC-20 balances directly | **100% Free** (via Alchemy/Envio free tiers) | $0 | [book.getfoundry.sh/cast](https://book.getfoundry.sh/cast/) |
| **GitHub REST/GraphQL + `gh` CLI** | Real dev velocity (non-merge commits, PR reviews, release tags, **GitHub Security Advisories / GHSA**) | `api.github.com` / `gh api` / Official GitHub MCP (`github/github-mcp-server`) | **Free PAT:** 5,000 req/hr (60/hr unauth); **GitHub App:** up to 15,000 req/hr | $0 | [docs.github.com/en/rest](https://docs.github.com/en/rest) |
| **Electric Capital `open-dev-data`** | Canonical protocol-to-GitHub-repository mapping (avoids missing monorepos or counting forks) | CLI `uvx open-dev-data` / JSONL dataset exports (`electric-capital/open-dev-data`) | **100% Free Open Data** | $0 | [github.com/electric-capital/open-dev-data](https://github.com/electric-capital/open-dev-data) |
| **Solodit API (Cyfrin)** | Aggregated smart-contract audit findings across major auditors, C4, Sherlock, Spearbit | REST API (`solodit.cyfrin.io`, `CYFRIN_API_KEY`) | **Free API Key:** 20 req / 60s | Free / community-supported `[UNVERIFIED paid tiers]` | [solodit.cyfrin.io](https://solodit.cyfrin.io/) |
| **Immunefi / Code4rena / Sherlock / DeFiSafety** | Active bug bounty scopes, historical contest findings, post-mortems, process quality scores (PQRs) | Public web/GitHub archives (e.g., C4 GitHub org reports, Immunefi public scopes, DeFiSafety public PQR ratings); no open unified REST API for private Immunefi reports | Free public archives & GitHub repos | Partner/institutional feeds `[UNVERIFIED pricing]` | [immunefi.com](https://immunefi.com/) · [code4rena.com](https://code4rena.com/) · [sherlock.xyz](https://sherlock.xyz/) · [defisafety.com](https://www.defisafety.com/) |

---

### 1.4 Narrative, Social & Catalyst Intelligence (Plus Anti-Bot / Anti-Shill Filtering)

Raw social scraping is **negative-alpha** in 2026: engagement pods, LLM reply farms, and undisclosed KOL allocations flood X and Telegram with synthetic consensus.

| Source / Provider | Signal Value | Access & Pricing (Verified Dec 2026) | Caveats & Risks | Primary Source |
| :--- | :--- | :--- | :--- | :--- |
| **Official X API v2** | Ground-truth CT researcher threads, protocol announcements, founder debates | **Pay-Per-Use** (legacy $200 Basic / $5k Pro phased out for new sign-ups): **$0.005/post read ($5/1k posts)**, **$0.010/user read**, $0.001/owned read; capped at 3M posts/mo self-serve before custom Enterprise. Heavy spend earns 10–20% xAI credit kickback. | Polling keyword searches burns cash fast; **only poll curated account lists** (`from:` batched queries). | [developer.x.com](https://developer.x.com/) |
| **xAI Grok API (`x_search`)** | LLM-synthesized real-time X search + thread context without managing OAuth/pagination | **$5.00 / 1,000 posts returned**, **$10.00 / 1,000 profiles returned** (plus Grok model token costs: ~$1–$2/M input, $2–$6/M output; `web_search` = $5/1k calls) | Costs stack if an agent triggers broad `x_search` loops; enforce strict `max_results` & date/author filters. | [docs.x.ai](https://docs.x.ai/) |
| **Third-Party X Gateways (`twitterapi.io`, SocialData, Apify)** | ~33x cheaper X read ingestion for indie budgets | `twitterapi.io`: **~$0.15 / 1,000 tweets** pay-per-use (no fixed monthly minimum, 75+ endpoints + MCP) | **Platform/ToS Risk:** Unofficial infrastructure can face upstream breakage or rate changes; design behind a swappable `SocialProvider` interface. | [twitterapi.io/pricing](https://twitterapi.io/pricing) |
| **Farcaster via Neynar** | Highest builder/researcher signal-to-noise ratio in crypto (Vitalik, Base/Optimism/Solana builders, crypto VCs) | **Free Tier:** **10M credits/mo**, 10 webhooks, 600 RPM (10 RPS) over Snapchain/Hubs. **Scale:** $249/mo (60M credits, 1,200 RPM). *(Legacy $9/$49 plans retired.)* | Smaller retail/memecoin footprint than X — **a feature, not a bug**, for fundamental research. | [neynar.com/#pricing](https://neynar.com/#pricing) · [docs.neynar.com](https://docs.neynar.com/) |
| **Kaito AI** | Mindshare & cross-source Web3 search (X, governance, podcasts, research) | **Kaito Pro:** ~$833/mo (~$10k/yr annual). **API:** Custom institutional sales-led. *(Open Yaps program sunsetted after X's early-2026 InfoFi crackdown -> pivoted to Kaito Studio.)* | Steep paywall for indie builders; better replaced by curated X+Farcaster+Discourse+Podcast pipeline. | [kaito.ai](https://www.kaito.ai/) |
| **LunarCrush** | Cross-platform social volume, galaxy score, sentiment + official MCP | Free 1,000 test credits; **PAYG:** $1/1k reqs; **Light:** $90/mo ($72/mo annual); **Medium:** $300/mo; **Heavy:** $900/mo | Aggregated sentiment scores still lag curated builder graphs and can be gamed by raids. | [lunarcrush.com/developers/api](https://lunarcrush.com/developers/api) |
| **Cookie.fun (Cookie DAO)** | AI-agent & InfoFi mindshare leaderboards | Public web dashboards; deeper wallet/historical data & agent APIs token-gated via **$COOKIE** staking / partner tiers `[UNVERIFIED exact API $]` | Concentrated around InfoFi/agent tokens; vulnerable to campaign-driven attention spikes. | [cookie.fun](https://www.cookie.fun/) |
| **Telegram (Telethon / MTProto) & Discord** | Protocol announcement channels, dev chats, security alerts, governance bots | **Telethon** (`LonamiWebs/Telethon`, $0 OSS) for MTProto read-only channel streaming; Discord Bot API ($0) for authorized servers/webhooks | **ToS Warning:** Self-botting personal Discord accounts violates Discord ToS; use official bots/webhooks only. Telegram user-client automation risks account bans if aggressive — restrict to passive read-only public broadcast channels. | [docs.telethon.dev](https://docs.telethon.dev/) · [discord.com/developers](https://discord.com/developers/docs/intro) |
| **Podcasts, Spaces & Governance Calls** | Unfiltered founder interviews, roadmaps, and risk admissions (Bankless, Bell Curve, Empire, 0xResearch, Unchained, AllCoreDevs) | RSS feeds + **`yt-dlp`** ($0 OSS) -> **AssemblyAI** Universal-2 (**$0.15/hr**) / Universal-3.5 Pro (**$0.21/hr**, $50 free credit) or **Deepgram Nova-3** (**~$0.26/hr**, $200 free credit) | Extremely high ROI: 40 hours/month of top crypto podcasts costs **$6–$10/mo** to transcribe with speaker diarization! | [assemblyai.com/pricing](https://www.assemblyai.com/pricing) · [deepgram.com/pricing](https://deepgram.com/pricing) |

#### Concrete 5-Stage Anti-Bot, Anti-Sybil & Anti-Paid-Shill Filtering Architecture

Do **not** compute naive "tweet volume" or "bullish sentiment %". Implement a deterministic **Narrative Hygiene Pipeline** before any social text enters the researcher's context:

1. **Stage 1 — Seed-Anchored Trust Graph (Personalized PageRank / EigenTrust):**
   - Maintain a curated seed list (`N = 300–800`) of domain-verified accounts across explicit cohorts: *Core Protocol Engineers*, *Smart Contract Auditors*, *DeFi Risk Managers*, *Quant/Derivatives Traders*, *Governance Delegates*, and *Independent On-Chain Sleuths* (anchored via GitHub links, Farcaster verified addresses, ENS, and audit firm rosters).
   - Score every external account by its **Smart Follower Overlap** (how many seed accounts follow or non-sarcastically reply to it). Drop accounts below a minimum trust threshold before LLM ingestion — eliminating 95%+ of sybil reply farms at ingestion time while slashing X API read costs by 20x.
2. **Stage 2 — Coordinated Burst & Yap-Farm Detection:**
   - Compute rolling 15-minute buckets per ticker/protocol. Flag a **Synthetic Campaign Alert** if:
     - Lexical/embedding cosine similarity across ≥5 distinct accounts within a ±120-second window exceeds `0.85` (copy-paste raid / agency brief).
     - Reply-to-original post ratio > `8:1` combined with low author uniqueness or repetitive trigger keywords (residual InfoFi / quest farming).
     - Impression-to-bookmark ratio collapses abnormally while like/retweet velocity spikes linearly (bought engagement pods).
3. **Stage 3 — On-Chain KOL Attribution & Hypocrisy Check ("Talk vs. Flow"):**
   - Map known KOL wallets (public disclosures, ENS/Farcaster verified addresses, Nansen/Arkham labels) and run **Bubblemaps** / **Envio HyperSync** cluster checks linking token deployers -> side wallets -> promoter wallets.
   - Automatically cross-check bullish KOL posts against on-chain outflows within `[-72h, +48h]`. Any promoter selling into follower liquidity gets permanently downweighted in the Trust Graph and surfaced as a **Bearish / Distribution Signal**.
4. **Stage 4 — Paid-Promotion & Campaign Discounting:**
   - Tag accounts and tokens running active points programs, Galxe/Layer3/Kaito Studio creator campaigns, or referral-code links. Separate *organic mindshare delta* (unpaid builder/researcher mentions) from *incentivized mindshare* (campaign-correlated chatter).
5. **Stage 5 — Truth-Bridge Escalation:**
   - Treat every social post strictly as a **Lead / Hypothesis**, never as **Evidence**. Any factual claim extracted from X/Telegram/podcasts (e.g., *"Protocol X just crossed $10M annualized revenue"*, *"Team burned admin keys"*, *"Unlock delayed 6 months"*) is routed automatically to the Verifiable Evidence Layer (Section 3) for primary-source proof or refutation.

---

## 2. Open-Source Crypto MCP Servers, CLIs & Data SDKs Catalog (2025–2026)

Every repository below was **live-verified via GitHub API on December 2, 2026** (stars, license, and last push date exact as of audit date).

### 2.1 Official Vendor & Protocol MCP Servers (Compose Directly)

| Server / Tool | Repo / Hosted Endpoint | Verified Stats (Dec 2026) | Auth / Cost | Best Composability Role |
| :--- | :--- | :--- | :--- | :--- |
| **CoinGecko MCP** | Hosted: `https://mcp.api.coingecko.com/mcp` (free) / `https://mcp.pro-api.coingecko.com/mcp` (Pro)<br>Repo: [coingecko/coingecko-typescript](https://github.com/coingecko/coingecko-typescript) | 59★ · Apache-2.0 · pushed `2026-12-01` | Keyless free (shared limits) or CoinGecko API key | Fast token metadata, canonical contract mapping, market cap/FDV baselines |
| **Dune MCP & CLI** | Hosted: `https://api.dune.com/mcp/v1`<br>Repo: [duneanalytics/mcp](https://github.com/duneanalytics/mcp) · [duneanalytics/cli](https://github.com/duneanalytics/cli) · [duneanalytics/skills](https://github.com/duneanalytics/skills) | `mcp`: 2★ MIT (`2026-11-23`); `cli`: 12★ (`2026-11-30`); `skills`: 57★ (`2026-11-30`) | Paid Dune API key (Analyst ~$65–$75/mo+) | Schema discovery across Spellbook tables + executing parameterized DuneSQL |
| **DefiLlama MCP & Skills** | Hosted: `https://mcp.defillama.com/mcp`<br>Repo: [DefiLlama/defillama-skills](https://github.com/DefiLlama/defillama-skills) | 39★ · pushed `2026-03-26` | Free tier for core TVL/fees; Pro API key ($300/mo) for unlocks/pro | Protocol TVL, chain flows, fee/revenue comparisons |
| **Blockscout MCP** | Repo: [blockscout/mcp-server](https://github.com/blockscout/mcp-server) | 47★ · pushed `2026-09-08` | Free public gateway; Blockscout PRO key for scale | Multichain (100+ L2/L3) contract source, ABI, tx traces, address history |
| **Alchemy MCP** | Hosted: `mcp.alchemy.com`<br>Repo: [alchemyplatform/alchemy-mcp-server](https://github.com/alchemyplatform/alchemy-mcp-server) | 88★ · MIT · pushed `2026-09-24` | Alchemy free key (30M CU/mo) | EVM token balances, NFTs, tx receipts, live RPC inspection |
| **Helius Core AI MCP** | Repo: [helius-labs/core-ai](https://github.com/helius-labs/core-ai) | 33★ · MIT · pushed `2026-12-01` | Helius free key (1M credits/mo) | Solana parsed txs, account state, DAS asset lookup, holder analysis |
| **Nansen MCP & CLI** | Hosted: `https://mcp.nansen.ai`<br>Repo: [nansen-ai/nansen-cli](https://github.com/nansen-ai/nansen-cli) · [nansen-ai/nansen-mcp-registry](https://github.com/nansen-ai/nansen-mcp-registry) | `cli`: 153★ MIT (`2026-12-01`) | Free trial/daily credits; Pro $49–$69/mo | Smart Money netflows, labeled fund/whale profiling, token god-mode |
| **GitHub Official MCP** | Repo: [github/github-mcp-server](https://github.com/github/github-mcp-server) | 34,922★ · pushed `2026-12-02` | Free GitHub PAT (5k req/hr) | PRs, commits, releases, security advisories, code diff inspection |
| **Token Terminal MCP** | Official vendor integration via [tokenterminal.com](https://tokenterminal.com/) | Vendor-hosted `[UNVERIFIED OSS repo]` | Requires Token Terminal Pro ($350/mo) or API plan | Standardized P/F, P/S, earnings, active users |
| **LunarCrush MCP** | Official vendor integration via [lunarcrush.com](https://lunarcrush.com/developers/api) | Vendor-hosted `[UNVERIFIED OSS repo]` | Requires paid LunarCrush plan ($90/mo+) | Cross-platform social sentiment & creator rankings |

### 2.2 Top Community Open-Source Crypto MCP Servers

| Server | GitHub Repository | Verified Stats (Dec 2026) | License | Capabilities & Audit Note |
| :--- | :--- | :--- | :--- | :--- |
| **Polymarket MCP Server** | [caiovicentino/polymarket-mcp-server](https://github.com/caiovicentino/polymarket-mcp-server) *(alt: [berlinbra/polymarket-mcp](https://github.com/berlinbra/polymarket-mcp), [shaanmajid/prediction-mcp](https://github.com/shaanmajid/prediction-mcp))* | **764★** · pushed `2026-11-25` *(143★ / 11★)* | MIT | Market discovery, live CLOB odds, spreads, volume; **pin read-only mode** for research |
| **EVM MCP Server** | [mcpdotdirect/evm-mcp-server](https://github.com/mcpdotdirect/evm-mcp-server) | **381★** · pushed `2026-10-03` | MIT | 60+ EVM chains: read contract state, storage, ENS, balances, tx simulation |
| **OKX Agent Trade Kit** | [dex-original/okx-agent-trade-kit](https://github.com/dex-original/okx-agent-trade-kit) | **131★** · pushed `2026-06-01` | MIT | CEX/DEX market data & derivatives toolkit (isolate read-only market endpoints) |
| **CryptoPanic MCP** | [kukapay/cryptopanic-mcp-server](https://github.com/kukapay/cryptopanic-mcp-server) | **74★** · pushed `2025-12-09` | MIT | Aggregated crypto news headlines feed for catalyst triage |
| **DeFiLlama Community / x402 MCP** | [demcp/demcp-defillama-mcp](https://github.com/demcp/demcp-defillama-mcp) · [Himess/x402-defillama-mcp](https://github.com/Himess/x402-defillama-mcp) | 63★ (`2025-05-15`) · 4★ (`2026-07-12`) | OSS | Self-hosted wrapper & x402 pay-per-call bridge for DefiLlama endpoints |
| **Hyperliquid MCP** | [caiovicentino/hyperliquid-mcp-server](https://github.com/caiovicentino/hyperliquid-mcp-server) · [kukapay/hyperliquid-info-mcp](https://github.com/kukapay/hyperliquid-info-mcp) · [GigabrainGG/hyperliquid-mcp](https://github.com/GigabrainGG/hyperliquid-mcp) | 38★ (`2025-11-10`) · 30★ (`2025-05-31`) · 20★ (`2026-05-02`) | MIT | Live perp books, funding, OI, whale `clearinghouseState` |

### 2.3 Deterministic CLIs & Typed Data SDKs (Prefer for Heavy Pipelines & Receipts)

| Tool / SDK | GitHub Repository | Verified Stats (Dec 2026) | License | Why Use Instead of an LLM MCP Wrapper |
| :--- | :--- | :--- | :--- | :--- |
| **CCXT** | [ccxt/ccxt](https://github.com/ccxt/ccxt) | **45,069★** · pushed `2026-12-02` | MIT | Battle-tested unified Python/TS library for 100+ CEX spot/perp/options REST & WS APIs |
| **Foundry (`cast` / `forge`)** | [foundry-rs/foundry](https://github.com/foundry-rs/foundry) | **10,796★** · pushed `2026-12-02` | Apache-2.0 | Surgical EVM forensics: `cast storage`, `cast call`, `cast implementation`, `cast abi-decode`, `cast run` |
| **Slither** | [crytic/slither](https://github.com/crytic/slither) | **6,425★** · pushed `2026-11-18` | AGPL-3.0 | Static Solidity analyzer: privilege escalation, reentrancy, delegatecall, upgradeability checks |
| **Heimdall-rs** | [Jon-Becker/heimdall-rs](https://github.com/Jon-Becker/heimdall-rs) | **1,651★** · pushed `2026-11-29` | MIT | Rust EVM bytecode decompiler & ABI recovery for **unverified** contracts |
| **Paradigm `cryo`** | [paradigmxyz/cryo](https://github.com/paradigmxyz/cryo) | **1,597★** · pushed `2026-10-20` | Apache-2.0 | Dumps raw blocks, logs, traces, state diffs directly to Parquet for local DuckDB SQL |
| **Envio HyperSync Python** | [enviodev/hypersync-client-python](https://github.com/enviodev/hypersync-client-python) | 32★ · pushed `2026-10-30` | MPL-2.0 | Streams filtered EVM logs/traces into Arrow/Polars/DuckDB ~2,000x faster than RPC |
| **Hyperliquid Python SDK** | [hyperliquid-dex/hyperliquid-python-sdk](https://github.com/hyperliquid-dex/hyperliquid-python-sdk) | **1,910★** · pushed `2026-11-25` | MIT | Official typed client for `/info`, `/ws`, vaults, funding, and whale state |
| **Polymarket CLOB Client** | [Polymarket/py-clob-client](https://github.com/Polymarket/py-clob-client) | **1,225★** · pushed `2026-05-25` | MIT | Official Python client for Polymarket orderbook depth, midpoints, and price history |
| **Dune Client & Paradigm `spice`** | [duneanalytics/dune-client](https://github.com/duneanalytics/dune-client) · [paradigmxyz/spice](https://github.com/paradigmxyz/spice) | 140★ (`2026-12-01`) · 208★ (`2025-07-21`) | Apache-2.0 | Official Python Dune SDK + Paradigm Polars/DataFrame Dune client |
| **Electric Capital Open Dev Data** | [electric-capital/open-dev-data](https://github.com/electric-capital/open-dev-data) | **1,972★** · pushed `2026-10-27` | Open Data | Canonical protocol-to-GitHub-org/repo mapping for developer velocity audits |
| **Web3.py / Viem** | [ethereum/web3.py](https://github.com/ethereum/web3.py) · [wevm/viem](https://github.com/wevm/viem) | 5,544★ · 3,636★ (`2026-12-02`) | MIT | Typed multicall (`Multicall3`) batch contract state reads pinned to exact `blockNumber` |
| **Telethon & `yt-dlp`** | [LonamiWebs/Telethon](https://github.com/LonamiWebs/Telethon) · [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | 12,066★ · 212,417★ | MIT / Unlicense | Passive Telegram broadcast channel ingestion & headless podcast/Spaces audio capture |

### 2.4 On-Chain Agent Execution Toolkits (Security Boundary Note)

Frameworks like **GOAT SDK** ([goat-sdk/goat](https://github.com/goat-sdk/goat), 1,018★, MIT), **Coinbase AgentKit** ([coinbase/agentkit](https://github.com/coinbase/agentkit), 1,365★), and **Solana Agent Kit** ([sendaifun/solana-agent-kit](https://github.com/sendaifun/solana-agent-kit), 1,777★, Apache-2.0) bundle dozens of read + **write/signing** actions.
- **Architectural Rule:** **Never mount wallet-signing MCP servers or agent execution toolkits inside the autonomous researcher process.** Crypto research ingests untrusted adversarial text (ERC-20 token names, malicious governance proposals, poisoned GitHub READMEs). Strict privilege separation — **read-only research keys with zero signing authority** — is mandatory.

### 2.5 Recommended Composition Pattern: "Thin MCP Discovery + Fat Deterministic Collectors"

Do not treat MCP as the sole data bus. Many community MCP servers truncate JSON responses, hide block heights, or omit raw payloads needed for cryptographic receipts. Compose a **two-lane data plane**:
- **Lane 1 (Interactive Discovery via MCP):** Connect official vendor MCPs (`CoinGecko`, `Blockscout`, `Dune`, `Alchemy`, `Helius`, `Nansen`, `GitHub`) for ad-hoc schema discovery, entity resolution, and quick interactive follow-ups.
- **Lane 2 (Reproducible Research Primitives via Local Collector Daemon + CLIs):** Wrap `cast`, `cryo`, `hypersync-client`, `ccxt`, `hyperliquid-python-sdk`, `py-clob-client`, `Sourcify v2`, `Safe API`, `DefiLlama`, `Snapshot`, and `Discourse JSON` in thin local Python/CLI adapters (optionally exposed to the agent as your **own local Verifiable Research MCP**). Every call automatically captures the raw payload, hashes it, pins the block height/timestamp, and returns a compact summary + `receipt_id` to the LLM.

---

## 3. Verifiable Evidence & Anti-Hallucination Layer

Most AI crypto researchers fail for three reasons: (1) LLMs hallucinate stale TVL, wrong token decimals, or invented unlock dates; (2) LLMs perform mental arithmetic on multi-step financial ratios and silently get orders of magnitude wrong; and (3) LLMs uncritically echo protocol docs and CT narratives without checking live bytecode or on-chain flows.

### 3.1 System Architecture

```mermaid
flowchart TD
    A["External Truth Sources<br/>(RPC / Sourcify / Dune / HyperSync / Hyperliquid /<br/>DefiLlama / Polymarket / GitHub / Governance)"] --> B["Verifiable Collector Gateway<br/>(Read-Only Adapters + Vendor MCP Proxy)"]
    B --> C[("Content-Addressed Evidence Store<br/>SQLite + Parquet + Raw JSON Blobs<br/>Keyed by receipt_id & SHA-256")]
    C --> D["Deterministic Python Calculation Sandbox<br/>(No Network · Decimal Math · Assertions)<br/>Emits CalcReceipt"]
    C --> E["Automated Code/On-Chain vs.<br/>Narrative Discrepancy Engine"]
    D --> F["Research Synthesis Agent<br/>(Writes Claims Linked to receipt_id)"]
    E --> F
    F --> G{"Hard Claim-Evidence Linter<br/>(CI-Style Verification Gate)"}
    G -- "Uncited number / Value mismatch /<br/>Stale receipt / Failed check" --> F
    G -- "100% Provenance Pass" --> H["Published Research Artifact +<br/>Reproducible Audit Bundle"]
```

### 3.2 Immutable Reproducible Receipt Schema

Every factual read from the Collector Gateway writes an immutable JSON receipt to the local Content-Addressed Evidence Store (`evidence/<sha256>.json`) before the agent ever sees the value.

```json
{
  "receipt_id": "rcpt_20261202_9f3a1c",
  "source_type": "rpc_call",
  "captured_at_utc": "2026-12-02T21:15:04Z",
  "freshness_ttl_sec": 300,
  "provenance": {
    "chain_id": 1,
    "provider": "alchemy_eth_mainnet",
    "block_number": 21318492,
    "block_hash": "0x7c8e...41b2",
    "method": "eth_getStorageAt",
    "params": [
      "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
      "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc",
      "0x14548ec"
    ],
    "replay_command": "cast storage --block 21318492 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
  },
  "raw_payload_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "extracted_fields": {
    "eip1967_implementation": "0x43506849D7C04F9138D1A2050bbF3A0c054402dd"
  }
}
```

**Required provenance fields by source class:**
- **`rpc_call`:** `chain_id`, `block_number` (never `"latest"` in stored receipts — resolve `"latest"` to exact integer + `block_hash` first!), `method`, `params`, `replay_command` (`cast`), `raw_payload_sha256`.
- **`sql_query`:** `engine` (`dune` | `duckdb_cryo` | `hypersync`), `query_id`, `execution_id`, exact `sql_text`, `max_block_indexed`, `row_count`, `result_parquet_sha256`.
- **`http_api`:** canonical `url` (API keys redacted), `http_status`, `captured_at_utc`, `json_path`, `raw_payload_sha256`.
- **`contract_source`:** `chain_id`, `proxy_address`, `implementation_address`, `verifier` (`sourcify_v2` | `etherscan_v2`), `onchain_codehash` (`cast codehash`), `compiler_version`, `source_tree_sha256`.
- **`code_git`:** `repo_url`, exact 40-char `commit_sha`, `file_path`, `line_start..line_end`, `snippet_sha256`.

### 3.3 Deterministic Python Calculation Sandbox

**Core Invariant:** *The LLM is strictly prohibited from computing ratios, scaling ERC-20/SPL decimals, annualizing funding rates, calculating unlock overhang %, or estimating valuation multiples in natural language.*

- **Execution Model:** Whenever analysis requires derived metrics, the agent writes a small pure Python script targeting local `receipt_id` files inside an isolated, **network-disabled** sandbox (`docker --network=none` / microVM / restricted subprocess) with `decimal.Decimal`, `duckdb`, and `polars`.
- **Mandatory Guardrails inside Every Calc Script:**
  1. **Explicit Decimal Verification:** Token balances MUST fetch `decimals()` on-chain (e.g., USDC=6, WBTC=8, WETH=18, SOL=9) and divide via `Decimal(raw) / (Decimal(10) ** decimals)` — zero hardcoded `1e18` assumptions!
  2. **Unit & Bounds Assertions:** Every derived metric asserts sanity checks (e.g., `assert 0 < circulating_supply <= total_supply`, `assert abs(mc_usd - price * circ) / mc_usd < 0.02`, `assert timestamp_delta_sec < 3600` when joining price and supply).
  3. **`CalcReceipt` Output:** The sandbox persists `{calc_receipt_id, input_receipt_ids[], script_sha256, stdout_metrics_json, assertions_passed: true}`.

### 3.4 Automated Code & On-Chain vs. Narrative Verification Checks

These six deterministic check modules run automatically during any protocol deep dive and produce structured `PASS` / `WARN` / `CONTRADICTION` verdicts:

| # | Common Protocol / CT Narrative | Automated Deterministic Check (Exact Primitives) | Contradiction Trigger |
| :--- | :--- | :--- | :--- |
| **1. Admin & Upgradeability** | *"Immutable, trustless, governance-controlled"* | Resolve proxy slots via `cast storage`: EIP-1967 impl (`0x360894a1...bbc`), EIP-1967 admin (`0xb5312768...103`), Beacon (`0xa3f0ad74...050`), OZ `owner()`, `hasRole(DEFAULT_ADMIN_ROLE)`, `paused()`. If admin is a Safe, query Safe API for `owners`, `threshold`, and pending queue. If Timelock, call `getMinDelay()`. | EOA admin; multisig threshold `< 3` or `< 50%` independent signers; Timelock `< 48h` (172,800s); unannounced upgrade tx queued in Safe. |
| **2. Real Yield vs. Emissions** | *"Profitable protocol generating real yield"* | Pull 30d/90d protocol fees & revenue (`api.llama.fi/overview/fees` + on-chain fee-collector balance deltas via HyperSync/Cryo) vs. USD value of token incentives distributed (gauge/chef `Mint`/`Transfer` events or Tokenomist emissions). | `Net Economic Margin = Protocol Revenue - Token Incentives < 0`, OR >50% of "revenue" stays with LPs rather than token holders/treasury without an active fee switch. |
| **3. Source-to-Bytecode & Audit Drift** | *"Audited by Tier-1 firm X; open-source"* | Fetch verified source from Sourcify v2 / Etherscan v2; compute live `cast codehash <impl_addr>`; compare commit SHA referenced in audit report (Solodit/GitHub) against deployed implementation source AST/diff (`slither` / `diff`). | Deployed proxy points to an unverified implementation (trigger `heimdall-rs` decompile!), or post-audit commits modified critical vault/oracle functions without re-audit. |
| **4. Insider Alignment & Unlock Overhang** | *"Long-term aligned team; no near-term sell pressure"* | Pull Tokenomist schedule + read vesting contract balances (`cast`) + Bubblemaps cluster score + Nansen/Arkham CEX inflows for deployer/foundation/VC wallets. Compute `Overhang = 90d_unlock_usd / (30d_avg_daily_spot_vol_usd)` and `90d_unlock_tokens / circulating_supply`. | 90d unlock `> 15%` of circulating supply OR `> 5x` average daily spot volume, OR foundation/deployer cluster moved `> 1%` of circulating supply to CEX deposit addresses in last 30d. |
| **5. Organic Liquidity & Volume** | *"Deep liquidity and surging organic demand"* | Query ±2% CEX book depth (`ccxt` / Hyperliquid `l2Book`), executable DEX sell slippage for $50k / $250k / $1M (Jupiter / 0x / 1inch quote APIs), and `OI / 24h_Volume` ratio (Coinalyze / Hyperliquid). | $100k sell causes `> 3%` slippage despite `>$20M` reported 24h volume; or DEX volume-to-fees ratio contradicts pool fee tier (wash-trading signature). |
| **6. Dev Velocity & Governance Reality** | *"Shipping fast; community-governed DAO"* | GitHub API via `electric-capital/open-dev-data` repo map: filter out merge commits, bot authors (`dependabot`, `renovate`), docs/config-only commits; inspect unique active core authors over 90d. Pull Snapshot + Tally votes and compute top-3 voter concentration (Nakamoto coefficient). | >70% of "commits" are dependency/docs bumps or upstream forks; or <3 team/VC delegates control >51% of Snapshot/Tally voting power; or vote passed with <48h forum RFC window. |

### 3.5 Hard Publication Gate (Claim-Evidence Linter)

Before any report, thesis update, or alert is emitted to the user:
1. **Regex/AST Claim Extractor** parses every numerical metric, address, date, APR/APY, TVL, FDV, and contract security assertion in the draft markdown.
2. **Receipt Resolution Check:** Every extracted claim MUST carry an inline citation tag (e.g., `[rcpt_20261202_9f3a1c]` or `[calc_20261202_44b1]`) that resolves in the local Evidence Store.
3. **Value & Freshness Check:** The linter programmatically verifies that the number rendered in prose matches `receipt.extracted_fields` or `calc_receipt.stdout_metrics` within rounding tolerance (`±0.5%`) and has not exceeded `freshness_ttl_sec`.
4. **Fail-Closed Behavior:** Any uncited quantitative claim or unresolved contradiction blocks publication and forces a targeted agent revision loop — or downgrades the statement explicitly to `[UNVERIFIED]`.

---

## 4. Realistic Monthly Operating Cost Tiers & Painful Paywalls

*Note: All figures below cover **data, API, and indexing infrastructure only**. LLM inference costs for an autonomous researcher depend on cadence — budget roughly **$20–$80/mo** (Bootstrap/on-demand deep dives), **$100–$300/mo** (Pro Indie continuous monitoring + daily briefs), or **$500–$1,500+/mo** (Desk 24/7 multi-agent watchdogs) separately.*

### 4.1 Three Realistic Data Stack Tiers

| Component | Tier 1: Bootstrap (**$0–$30/mo**) | Tier 2: Pro Indie (**$50–$250/mo**) | Tier 3: Desk (**$500–$2,500+/mo**) |
| :--- | :--- | :--- | :--- |
| **EVM / Solana RPC & Indexing** | Alchemy Free (30M CU) + Helius Free (1M cr) + Envio HyperSync Free + Paradigm `cryo` + DuckDB (**$0**) | Alchemy Free/Growth ($0–$49) + Helius Free ($0) + Envio HyperSync Free ($0) | Alchemy Growth ($49) + Helius Dev ($49) + Envio Prod ($70+) = **$168+/mo** |
| **SQL & Protocol Fundamentals** | DefiLlama Free (`api.llama.fi`, `yields`, `coins`) + local `cryo`/HyperSync DuckDB SQL (**$0**) | **Dune Analyst** (~$65/mo annual / $75 mo) + DefiLlama Free (**$65–$75/mo**) | **DefiLlama API Plan** ($300) + **Dune Plus** ($349–$399) + **Token Terminal Pro** ($350) or **Messari Pro** ($375) = **$1,000+/mo** |
| **Smart Money & Wallet Attribution** | Etherscan v2 Free + Sourcify v2 + Blockscout + Safe API + Nansen Free daily credits (**$0**) | **Nansen Pro** ($49/mo annual / $69 mo, 2k API cr + CLI/MCP) + **x402 bursts** (Allium/Arkham/Birdeye: ~$15/mo) = **$64–$84/mo** | Nansen Pro + credit packs ($99+) + **Arkham Classic/Enterprise** ($100–$1,500) + **Bubblemaps API** ($170) = **$370–$1,770/mo** |
| **Contract & Security Forensics** | Etherscan v2 Free + Sourcify v2 + Foundry `cast` + `slither` + `heimdall-rs` + Solodit Free + L2BEAT (**$0**) | Same + optional **Etherscan Lite** ($49/mo only if needing 100% of 60+ chains) | Etherscan Standard ($199/mo) + Sourcify/Foundry/Slither |
| **Derivatives, DEX & Predictions** | Hyperliquid Free + CCXT (Binance/Bybit/OKX/Deribit) + Coinalyze Free + Polymarket + Kalshi + GeckoTerminal + DexScreener + Jupiter Free (**$0**) | Same + **CoinGlass Hobbyist** ($29/mo) or **Startup** ($79/mo) for ETF flows & aggregated liquidations (**$29–$79/mo**) | **CoinGlass Standard** ($299) or **Pro** ($699) + **CoinGecko Analyst** ($129) or **Lite** ($499) + **Jupiter Dev** ($25) = **$453–$1,223/mo** |
| **Unlocks, Governance & Code** | Snapshot + Tally + Discourse `.json` + GitHub API + Electric Capital `open-dev-data` + `cast` vesting reads (**$0**) | Same + **Tokenomist Pro** (~$41/mo) for structured 1,500-token vesting schedules (**~$41/mo**) | **Tokenomist Standard/Elite** ($249+/mo) + Governance/GitHub stack |
| **Narrative, Social & Podcasts** | Neynar Farcaster Free (10M cr) + Telethon/RSS + `yt-dlp` + **AssemblyAI** (~$5–$8/mo for 40h podcasts) + **`twitterapi.io`** (~$10–$15/mo for 75k–100k targeted posts) = **$15–$23/mo** | Same + higher X budget ($20–$30/mo via `twitterapi.io` or surgical official X API / Grok `x_search` for curated seed lists) = **$25–$40/mo** | Official X API Pay-Per-Use / Grok `x_search` ($100–$300/mo) + **Kaito Pro** ($833/mo) or **LunarCrush Medium** ($300/mo) + Neynar Scale ($249/mo) |
| **Realistic Monthly Data Total** | **$0 – $25 / mo** *(genuinely viable!)* | **$195 – $245 / mo** *(modular; pick 3–4 upgrades to stay under $250)* | **$1,200 – $4,000+ / mo** *(scales quickly with Arkham/Kaito/Artemis Enterprise)* |

**Key Takeaway on Tier 1 ($0–$30/mo):** Contrary to conventional wisdom, a Bootstrap autonomous crypto researcher is **not** crippled. On-chain contract truth (`cast` + Sourcify + Etherscan v2 + Safe), high-speed historical logs (Envio HyperSync + `cryo` + DuckDB), transparent perp positioning (Hyperliquid), options volatility surfaces (Deribit), real-money prediction odds (Polymarket/Kalshi), governance (Discourse/Snapshot/Tally), code velocity (GitHub + Electric Capital), and builder social (Neynar Farcaster) are **all $0**. Spending just **$15–$25/mo** on AssemblyAI podcast transcription + targeted X reads completes an unusually strong research stack.

### 4.2 Painful Paywalls & Practical Workarounds (2025–2026)

| Vendor / API | The Paywall Pain Point (Verified Dec 2026) | Best Low-Cost Substitute / Mitigation |
| :--- | :--- | :--- |
| **X (Twitter) API & Grok `x_search`** | Fixed $200 Basic / $5k Pro retired; Pay-Per-Use costs **$5.00 per 1,000 posts** and **$10.00 per 1,000 profiles** (and $0.20 per link-post write). Broad keyword polling burns hundreds of dollars per week. | Never stream the firehose. Query only your curated 300–800 seed-graph accounts via batched queries, use **Neynar Farcaster (10M free cr/mo)** + **Discourse `.json`** for builder/governance signal, and use **`twitterapi.io` (~$0.15/1k tweets)** behind a swappable adapter for Bootstrap/Indie tiers. |
| **DefiLlama Pro vs. API Plan** | **Classic trap:** The $49/mo Pro tier includes **zero API access**. Programmatic access to `/emissions` (HTTP 402 on free), granular historical yields, and pro financial endpoints jumps straight to **$300/mo**. | Use DefiLlama's free keyless endpoints (`api.llama.fi/protocols`, `/overview/fees`, `coins.llama.fi`, `yields.llama.fi/pools`), combine with **Tokenomist Pro (~$41/mo)** or direct `cast` vesting-contract reads for unlocks, and only upgrade at Desk scale. |
| **Dune Analytics** | Permanent free tier is **view-only** (no API/SQL after 7–14d trial). Analyst ($65–$75/mo) gives 4,000 credits, but unoptimized cross-chain SQL or large API exports (10 credits/MB on Analyst) burn credits fast. | Offload raw event/log/transfer queries to **Envio HyperSync + `cryo` + local DuckDB** ($0). Reserve Dune credits strictly for pre-decoded complex Spellbook joins (`dex.trades`, `eigenlayer`, etc.) with strict `WHERE block_time >= ...` partition filters. |
| **Nansen** | Much cheaper entry in 2026 ($49–$69/mo Pro w/ 2k credits + $10/10k extra), **but** autonomous agent loops polling 5-credit Smart Money endpoints every minute will quietly drain credits. | Cache wallet entity labels locally in SQLite (TTL 7–30 days); trigger Nansen API/CLI only on **event-driven anomalies** (e.g., >$500k transfer detected free via HyperSync/Alchemy). |
| **Arkham Intelligence** | Free web explorer has no free API; Classic starts ~$100/mo, while full institutional/Ultra access jumps to **~$1,500/mo** `[UNVERIFIED exact current floor]`. | Use **Arkham x402 (~$0.20/credit)** only for high-value surgical entity checks, paired with Nansen Pro ($49–$69/mo), Safe API, and open-source label lists (Etherscan/DeFiLlama/community labeled addresses). |
| **Kaito AI** | **~$833/mo ($10k/yr)** for Pro; API is custom enterprise only. Yaps sunsetted in 2026. | Build a domain-specific **Seed Trust Graph + Discourse + Podcast Transcript (`yt-dlp` + AssemblyAI) + Farcaster** pipeline for <$30/mo — higher transparency and zero black-box mindshare distortion. |
| **Token Terminal / Artemis / Messari / Glassnode** | Fundamental & institutional API cliffs: Token Terminal API (custom sales-led, Pro web $350/mo), Artemis API (**$50k+/yr**), Messari Pro (**$4,500/yr**), Glassnode full API (**$999+/mo**). | Compute P/F, P/S, net economic margin, and active-address cohorts directly in Python/DuckDB from **DefiLlama Free + Dune Analyst + Envio HyperSync + CoinGecko Demo**, supplemented by surgical **x402 calls** (Allium ~$0.01–$0.03, Messari ~$0.15) when institutional comps are needed. |
| **CoinGlass** | No free API; full L2/L3 orderbook & complete endpoint suite costs **$299–$699/mo**. | Use **Coinalyze API (Free)** + direct **Binance/Bybit/OKX/Deribit/Hyperliquid** via `ccxt` + local SQLite/DuckDB time-series recorder; upgrade to CoinGlass Hobbyist ($29/mo) or Startup ($79/mo) only when ETF flows or cross-exchange liquidation maps justify it. |

---

## 5. Summary of Actionable Engineering Recommendations

1. **Standardize on a Local Verifiable Collector + DuckDB Evidence Store:** Wrap free/cheap CLIs (`cast`, `cryo`, `hypersync-client`, `ccxt`, `gh`) and vendor MCPs behind a single read-only Collector Gateway that stamps every response with `{receipt_id, block_number/timestamp, raw_payload_sha256, replay_command}`.
2. **Enforce Zero-Mental-Math Synthesis:** Route all quantitative derivations (token decimals, annualized yields, unlock overhang %, funding carry, slippage curves) through a network-disabled Python Calculation Sandbox producing signed `CalcReceipt` outputs, validated by a fail-closed Claim-Evidence Linter before publication.
3. **Adopt Hybrid Subscription + x402 Burst Economics:** Launch on the **$0–$30/mo Bootstrap stack** (upgrading selectively to Dune Analyst + Nansen Pro + Tokenomist Pro + CoinGlass Hobbyist in the **$50–$250/mo Pro Indie tier**), using **x402 pay-per-call** gateways (Allium, Birdeye, Arkham) for sporadic institutional lookups rather than committing to $300–$1,500/mo fixed paywalls prematurely.
4. **Enforce Strict Read-Only Privilege Isolation:** Never attach signing wallets or execution SDKs (GOAT/AgentKit/Solana Agent Kit write tools) to the research runtime, given crypto's high prompt-injection surface across on-chain metadata, governance forums, and social feeds.
