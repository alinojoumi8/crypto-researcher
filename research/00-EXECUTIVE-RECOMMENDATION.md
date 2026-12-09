# Executive Recommendation: Building a Novel Autonomous Crypto Researcher (**Crux v2**)

> **Status:** Final Reconciled & Red-Team-Hardened Master Blueprint  
> **Date:** December 2, 2026  
> **Author:** `novel-architect` (synthesizing and reconciling primary-source findings across Reports [`01-tradoor-and-open-bases.md`](file:///d:/myprojects/crypto-researcher/research/01-tradoor-and-open-bases.md), [`02-landscape-and-white-space.md`](file:///d:/myprojects/crypto-researcher/research/02-landscape-and-white-space.md), [`03-data-and-alpha-primitives.md`](file:///d:/myprojects/crypto-researcher/research/03-data-and-alpha-primitives.md), [`04-novel-architectures.md`](file:///d:/myprojects/crypto-researcher/research/04-novel-architectures.md), and [`05-red-team-verification.md`](file:///d:/myprojects/crypto-researcher/research/05-red-team-verification.md))  
> **Decision Summary:** **DO NOT** build on top of or fork `tradoor-terminal/tradoor`. Build **Crux v2** — a permissively-licensed (`MIT`/`Apache-2.0`), bespoke **Living Forensic Crypto Researcher with a Receipt-Gated Adversarial Audit & Unconditional Brier Calibration Ratchet** — treating Tradoor strictly as a **5-line URL deep-link in MVP** and an **optional, unmodified read-only Docker sidecar in V1+**.

---

## 1. Executive Verdict

### 1.1 Verdict on `tradoor-terminal/tradoor`: Do NOT Fork or Build On Top

Code-level inspection of `tradoor-terminal/tradoor` at commit `1dceb37` (`v0.10.7`, December 2, 2026; verified in Report `01` and audited in Report `05` Section 2.1) establishes an unambiguous engineering verdict (**score `1.78 / 5.0`** as a research base):

1. **Wrong Domain & Zero AI/Agent Surface:** Tradoor is a fast, browser-first **discretionary charting & order-flow terminal** (Rust 1.95/WASM/WebGL2 + SolidJS + Axum/PostgreSQL 18; ~103k LOC; 17 exchanges / 29 `Venue` variants). It contains **0 LLM integrations, 0 MCP endpoints, 0 plugin SDKs, 0 headless agent runtimes, and 0% on-chain, DeFi, tokenomics, governance, or code-intelligence coverage**. Its only AI-related file (`web/public/frost-script-ai.txt`) is a static clipboard prompt for porting Pine Script v6 to Frost Script.
2. **Browser-Bound Execution & Hardcoded Server Caps:** Live algos (`web/src/trade/algos.ts`) run in a browser Web Worker and die on tab reload. Frost Script (`crates/frost-script`) is a zero-import WASM sandbox with **no headless CLI runner** in `bins/` (`bins/server/src/scripts.rs:102` calls `describe()` only for save validation). Crucially, `crates/trade` (`crates/trade/src/lib.rs:1-12`) is a stateless **Keccak-256/secp256k1/EIP-712 order signer** for Hyperliquid/Aster — **not** a backtester. Meanwhile, server-side coverage caps are hardcoded Rust `const`s (`flow.rs`: `MAX_COINS = 20`, `PER_READER = 7`; `footprint.rs`: 10 BTC/ETH markets; `heatmap.rs`: 3 Binance perp BTC/ETH/SOL markets), and `bins/server/src/api.rs` exposes **no dedicated general endpoints** for funding rates, perp-spot basis, or live L2 orderbooks.
3. **Zero Programmatic Write Auth:** `TRADOOR_ADMIN_KEY` (`presence.rs:122-160`) authorizes `/api/admin/*` only. `migrations/V50__account_keys.sql` binds Telegram/Discord logins — not API keys. User write routes (`/api/journal*`, `/api/training/*`, `/api/scripts*`, `PUT /api/flow/coins/{coin}`) enforce `account_only` browser OAuth sessions (`403` without `x-tradoor-session`), while `/api/alerts` and `/api/drawings` reject signed-in account IDs without a browser session (`401`).
4. **Viral Copyleft & Hyper-Churn:** Tradoor is **`AGPL-3.0-only`**, **39 days old** (created `2026-10-24`), with a **bus factor of 1** (`rsalianto` authored 479 of 481 commits) and **50 PostgreSQL migrations + 30 releases in 39 days**. Linking any Tradoor Rust crate (`crates/codec`, `crates/frost-script`, `crates/trade`) triggers `AGPL-3.0-only` copyleft; forking guarantees immediate rebase rot.

#### Permanently Killed vs. Permitted Tradoor Interoperability

| Surface | Decision | Rationale (Code-Verified `1dceb37`) |
|---|---|---|
| Forking Tradoor / building research core inside it | **KILL** | Zero research primitives, AGPL-3.0 taint, bus factor 1, 50 migrations in 39 days. |
| Tradoor Write-Bridge (`/api/alerts`, `/drawings`, `/journal`, `/training`) | **KILL PERMANENTLY** | Zero API-key auth (`account_only` browser OAuth); handing human session tokens to an agent violates `V3.1`. |
| Headless Frost Script CLI / `crates/codec` / `crates/trade` linking | **KILL PERMANENTLY** | No CLI runner exists; `crates/trade` is a wallet signer; any Rust crate linking violates `AGPL-3.0` isolation. |
| Self-hosted Tradoor in **MVP (Weeks 1–4)** | **DE-SCOPE OUT OF MVP** | Unnecessary Postgres 18 + Rust ops overhead; direct `$0` `ccxt`/Hyperliquid/Deribit/Coinalyze collectors cover all 50+ tokens including funding, basis, and L2 depth. |
| **5-LOC Chart Deep-Links** (`https://tradoorterminal.com/?market=...&tf=...`) | **KEEP IN MVP** | Zero infra, zero license coupling, instant visual verification UX for human readers. |
| **Unmodified `tradoor:latest` Read-Only Sidecar** (V1+ Optional) | **OPTIONAL V1+** | Only if majors-only BTC/ETH 30d footprints or BTC/ETH/SOL Binance resting heatmaps are desired; isolated container accessed strictly via read-only HTTP/SSE behind a thin adapter (zero source patches, zero DB coupling). |

---

### 1.2 Verdict on the #1 Novel Approach: **Crux v2** (Hardened Concept 5)

#### Why Commoditized 2026 Incumbents Fail (The Two Collapses of 2026)
Between early 2025 and December 2026, **Layer 1 (crypto data retrieval & MCPs)** and **Layer 2 (stateless chat, RAG, and social-mindshare bots)** collapsed as defensible moats (verified live Dec 2, 2026 in Report `02`):

- **Research & Data Commoditization:** Dune MCP/CLI/MPP (May 2026), Token Terminal MCP (`$350/mo` Pro, Feb 2026), Nansen CLI/MCP (`$49–$69/mo`, Jan 2026), DefiLlama LlamaAI (`$49/mo` UI-only, Nov 2025), and Surf (`surf-mcp`) turned raw retrieval into a commodity. On **June 12, 2026**, **Blockworks acquired Messari** for reportedly >$10M (down ~97% from its $300M 2022 peak; issuer-pays IR/disclosure model structurally prevents hostile forensic auditing). On **November 30, 2026**, **Delphi Digital eliminated its 8-year paywall** and opened a **free public Delphi MCP** — proving static human-authored prose is now a zero-marginal-cost input, not a moat.
- **InfoFi Implosion:** On **January 15, 2026**, X banned incentivized InfoFi API apps (*"AI slop and reply spam"*), killing **Kaito Yaps** and **Cookie.fun Snaps** overnight, while CT-scraping agents like **AIXBT** suffered real-world prompt-injection drains (~55.5 ETH, Mar 2025).
- **Empirical Failure of Generalist & Naive Multi-Agent Wrappers:**
  - **CAIA (`arXiv:2510.00332`)**: Frontier models score 12–28% tool-free and plateau at 67.4% with tools (vs. 80% human) due to a **"Tool Selection Catastrophe"** (calling web search 55.5% of the time instead of authoritative on-chain tools).
  - **Surf Frontier Finance (Dec 1, 2026)**: Crypto workflows average **54.5** vs. **72.5** for US equities (~2× cost, ~3× runtime, 22.8% fail <30), with **zero positive correlation between tool-call count and quality (`r = -0.17`)**.
  - **FINSABER (`arXiv:2505.07078`) & `rta-bench-1` (`arXiv:2611.19530`)**: Once lookahead bias, parametric memorization, and survivorship bias are removed, LLM trading agents earn **zero statistically significant alpha** (median ~78% of returns are plain market/style beta).
  - **Sycophancy Collapse (`arXiv:2509.23055`, `arXiv:2604.24668`)**: Naive Bull/Bear multi-agent debates collapse into sycophantic consensus, fail severely when covert bias enters retrieved tool text, and suffer the **"Transcript Trap"** ($r \approx 0.07$ correlation between eloquent debate prose and realized investment returns).

#### Why **Crux v2** Wins Over the 4 Standalone Alternatives & 7 Audited OSS Monoliths

Across our 5 novel designs (Report `04`) and 7 audited 2025–2026 OSS bases (Report `01`: OpenBB ODP, TradingAgents, Dexter, NOFX, OpenClaw, elizaOS, Crypto MCP Suites + NautilusTrader), building a bespoke **Option C core (`4.78/5`)** running **Crux v2 (`4.75/5`, hardened across all 24 red-team gates)** beats every single-paradigm alternative:

| Concept | Weighted Score (`/5.0`) | Fatal Flaw if Built Standalone | What **Crux v2** Retains & Hardens |
|---|---:|---|---|
| **C1: Falsifiable Thesis & Calibration Engine** | 4.23 | Calibrates forecasts well, but lacks native forensic alpha discovery and event-driven state. | **Unconditional Brier/BSS Ledger** under OS-level isolation + typed JSON oracle templates + forward-only V2 Playbook Ratchet. |
| **C2: Forensic Truth-vs-Narrative Discrepancy Engine** | 4.38 *(Runner-up)* | Sharpest immediate alpha & zero-hallucination rigor, but point-in-time reports decay quickly without live deltas or outcome calibration. | **Content-Addressed Deterministic `EvidenceReceipt`s** across EVM proxies, Solana Token-2022, deduplicated TVL/emissions, Executable Exit Liquidity (ELR), and substantive GitHub velocity. |
| **C3: Event-Driven Living Research OS** | 4.08 | Solves context rot & alert fatigue, but drifts into a polished echo-chamber wiki without forensic & adversarial checks. | **Git-Backed Protocol Dossiers + Bi-Temporal SQLite/DuckDB Claims** + `$0`-LLM deterministic materiality watchers (15m coalescer + CEX internal-transfer filter). |
| **C4: Adversarial Red/Blue/Quant Research Court** | 3.78 | High token cost ("deliberation tax"), stateless, and vulnerable to sycophancy if peers share context or untrusted text hits code-gen. | **Triggered Blind 1-Pass Red/Blue Synthesis** (only on new theses / material regime breaks, ~2% of runtime) + **User-Prior Masking** + `FinCom` Disagree-or-Commit + cross-model Judge. |
| **C5 -> Crux v2 (Hardened Composable Synthesis)** | **4.75 (Winner)** | *Original strawman had 8 red-team P0 gaps & 4 falsified Tradoor assumptions — **all sealed below**.* | Unifies C1–C4 into **4 lightweight primitives** over Git + SQLite/DuckDB + an air-gapped read-only Python sandbox, operating squarely in **Layer 3 White Space**. |

---

## 2. Reconciled, Red-Team-Hardened System Architecture (**Crux v2**)

### 2.1 End-to-End Hardened Architecture Diagram

Every P0 vulnerability identified in Report `05` Section 2.4–2.6 is structurally sealed in the dataflow below:
- **Both `FastPath` AND `DeepPath`** pass through **Gate D (`CL: Fail-Closed Citation & Number Linter`)** before writing to Git, SQLite, or user alerts (`V1.1`).
- **`Q1` (`UNTRUSTED_NARRATIVE`) is physically severed from code-generating `AU`** (`V3.2`); `AU` consumes only canonical `(chain_id, checksum_address)` registries and typed `EvidenceReceipt`s.
- **User queries pass through a `User-Prior Masker`** (`V4.1`) before specialist dispatch.
- **All credentials, SSRF/redirect blocks, MCP SHA-256 locks, and optional `x402` micro-signing** live strictly outside the sandbox in the **Read-Only Data Proxy**; all LLM budget caps and 3-repeat doom-loop breakers live externally in **LiteLLM Gateway**; the Brier ledger runs under an **isolated OS service user (`crux-ledger`)**.

```mermaid
flowchart TD
    subgraph External["External Data Sources (Read-Only)"]
        E1["On-Chain State (Alchemy / Helius / HyperSync / cryo / Etherscan v2 / Sourcify v2 / Safe)"]
        E2["Markets & Liquidity (Hyperliquid / ccxt / Deribit / Coinalyze / Jupiter / 0x / Polymarket / Kalshi)"]
        E3["Fundamentals, Gov & Code (DefiLlama Free / GitHub / Snapshot / Tally / Discourse / OpenBB ODP)"]
        E4["Untrusted Narratives (Docs / Whitepapers / Governance Prose / Farcaster / Delphi Free MCP)"]
        E5["Optional V1+ Unmodified Tradoor Sidecar (Read-Only HTTP/SSE Majors Only)"]
        USR["Human Research Query"]
    end

    subgraph Perimeter["Hard Security & FinOps Perimeter (Outside Agent Sandbox)"]
        PRX_D["Read-Only Data Proxy — Deterministic Lane (API Keys, SSRF/Redirect Deny, MCP SHA-256 + mcp-scan, Optional Capped x402 <=$0.25/call)"]
        PRX_N["Read-Only Narrative Fetcher — Quarantined Lane (SSRF/Redirect Deny, MCP SHA-256 + mcp-scan)"]
        GW["LiteLLM External AI Gateway (Hard Daily USD Cap, Step/Time Cap, 3-Repeat Doom-Loop Breaker)"]
    end

    subgraph Ingestion["Deterministic Watchers, Quarantine & Sandbox"]
        W1["Tier-0 Deterministic Event Router ($0 LLM: 15m Coalescer, CEX Sweep Filter, Macro-Beta Filter)"]
        UPM["User-Prior Masker (Strips Directional Framing Before Dispatch)"]
        Q1["Q1 Narrative Quarantine (Zero-Tool LLM: Strips HTML/Unicode/Imperatives -> UNTRUSTED_NARRATIVE JSON)"]
        SBX["Air-Gapped Python/DuckDB Sandbox (--network=internal, Vault Mounted :ro, Ephemeral /out Only)"]
    end

    subgraph State["Unified Local State Plane (Host-Validated Writes Only)"]
        VAULT["Git Protocol Vault (protocols/<slug>/dossier.md, registry.yaml, receipts/, playbooks/)"]
        DB["SQLite WAL / DuckDB (evidence_receipts, bitemporal_claims, event_log)"]
        LEDGER["OS-Isolated Append-Only Ledger (OS User: crux-ledger, Hash-Chained JSONL + Read-Only Git Mirror)"]
    end

    subgraph FastPath["Fast Loop (V1 Event Deltas)"]
        WP["Surgical Wiki Patcher (Single LLM Call via Gateway)"]
    end

    subgraph DeepPath["Deep Loop (New Audit / Material Regime Break Only)"]
        AU["Deterministic Forensic & Quant Engine (Code-Exec Inside SBX: ZERO Access to Q1 Narrative!)"]
        BL["Blue Bench (Blind Upside Mechanism Analyst)"]
        RD["Red Bench (Blind Forensic Skeptic)"]
        CL1["Gate D1: Pre-Judge Citation & Decimal Linter (Hard-Drop Uncited / >0.5% Drift)"]
        JG["Cross-Model Evidence-Gated Judge (Disagree-or-Commit Crux Analysis)"]
    end

    subgraph MandatoryGate["Mandatory Universal Commit Gate (Zero Bypass for FastPath or DeepPath)"]
        CL2["Gate D2: Universal Output & State-Write Linter (Citation, ±0.5% Decimal, Freshness TTL, UNVERIFIED Enforcement)"]
        OUT["Impersonal Research Outputs (Crux Analysis, Delta Brief <=120w, 5-LOC Tradoor Deep-Link)"]
    end

    subgraph Ratchet["Immutable Epistemic Resolution & Forward Ratchet"]
        RES["OS-Isolated Oracle Resolver (6 Typed JSON Templates -> Unconditional 0/1 Brier/BSS/ECE)"]
        SHAD["V2 Prospective Shadow Ratchet (Forward Out-of-Sample + N_trials / DSR + Human PR Merge)"]
    end

    E1 & E2 & E3 & E5 --> PRX_D
    E4 --> PRX_N
    USR --> UPM

    PRX_D --> W1
    PRX_D --> SBX
    PRX_N --> Q1

    SBX -->|"Host-Validated EvidenceReceipt (E#) via /out"| VAULT
    SBX --> DB
    W1 -->|"materiality_z >= 3.0"| WP
    W1 -->|"Major Trigger"| AU
    UPM -->|"De-Biased Neutral Query"| AU & BL & RD

    VAULT & DB --> WP
    VAULT & DB --> AU
    AU -->|"Verified Numeric Receipts Only"| BL & RD & JG
    Q1 -->|"Sanitized Narrative Claims (Physically Severed from AU)"| BL & RD

    BL & RD --> CL1
    CL1 -->|"Admitted Receipt-Backed Briefs Only"| JG

    WP -->|"MANDATORY GATE D2"| CL2
    JG -->|"MANDATORY GATE D2"| CL2

    CL2 -->|"Host-Validated Patch Only"| VAULT
    CL2 -->|"Host-Validated Claim Only"| DB
    CL2 --> OUT
    CL2 -->|"Immutable Forecast Commit (IPC to crux-ledger)"| LEDGER

    PRX_D --> RES
    LEDGER --> RES
    RES -->|"Unconditional Resolved Brier/BSS"| SHAD
    SHAD -->|"Human-Approved Playbook PR"| VAULT

    GW -. "Enforces Hard USD/Step/Doom-Loop Caps on ALL LLM Calls" .- Q1
    GW -.-> WP
    GW -.-> BL
    GW -.-> RD
    GW -.-> JG
```

---

### 2.2 Core Data Primitives & Regulatory-Safe Schemas

Crux v2 maintains extreme structural discipline by operating on **four typed primitives** (no sprawling entity graphs, no custom expression ASTs, and **zero trade-sizing or execution directives** in any external/shared schema):

#### 1. Canonical Asset Identity & `EvidenceReceipt` (`V1.1`, `V1.2`, `V2.1`)
Every lookup resolves to a canonical `(chain_id, checksum_address)` (or Solana base58 mint/program address) before execution. Every numeric value is computed in Python `decimal.Decimal` integer math from live on-chain `decimals()` and persisted on disk (`protocols/<slug>/receipts/E-<hash>.json`) so raw payloads never bloat LLM context windows (`V6.2`).

```json
{
  "receipt_id": "E-7a41c9b02e11",
  "canonical_asset": {
    "protocol_slug": "example-protocol",
    "chain_id": "eip155:42161",
    "token_address": "0x912CE59144191C1204E64559FE8253a0e49E6548",
    "decimals": 18,
    "tradoor_deep_link": "https://tradoorterminal.com/?market=binance-perp:ARBUSDT&tf=4h"
  },
  "verifier_name": "exit_liquidity_audit.py",
  "script_sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "source_id": "0x_quote_v2+binance_l2_ccxt",
  "block_or_bar_ts": "284910221",
  "observed_at_utc": "2026-12-02T16:15:00Z",
  "freshness_ttl_sec": 3600,
  "status": "VERIFIED",
  "extracted_metrics": {
    "fdv_usd": "1480000000.00",
    "dex_sell_impact_50k_bps": "18.4",
    "dex_sell_impact_250k_bps": "94.2",
    "dex_sell_impact_1m_bps": "412.7",
    "cex_depth_plus_minus_2pct_usd": "3850000.00",
    "executable_liquidity_ratio_250k": "0.99058"
  }
}
```
*(If any upstream source fails, rate-limits with HTTP 402/429, or lacks verification, the collector emits `"status": "UNVERIFIED"` with explicit `failure_reason`, and Gate D requires `[UNVERIFIED]` to appear verbatim in any report referencing that metric — sealing `V1.3`.)*

#### 2. `DiscrepancyRecord` & Expanded 6-Verifier Crypto-Forensic Suite (`V2.1`–`V2.4`)
Every `UNTRUSTED_NARRATIVE` claim is tested deterministically against six built-in verifier modules covering **both EVM and Solana**, composable TVL, and exit liquidity:

| Verifier Module | Primary Deterministic Stack | Exact Crypto-Semantic Failure Modes Caught |
|---|---|---|
| **`evm_proxy_admin_audit.py`** | Alchemy/PublicNode RPC + Foundry `cast` + Sourcify v2 + Etherscan v2 Free + Safe API | EIP-1967/UUPS/Beacon/EIP-2535 `facets()` proxy storage & admin resolution; Safe `getOwners()`/`getThreshold()`/`getModulesPaginated()`; timelock `minDelay`; verified bytecode-to-source diff; `UNVERIFIED_CUSTOM_PROXY` flag (`V2.2`). |
| **`solana_mint_authority_audit.py`** | Helius Free (1M cr/mo) + Solana JSON-RPC | **Solana SPL & Token-2022 extensions** (transfer hooks, permanent delegate, transfer-fee config, confidential transfers), active mint/freeze authority, BPF Loader v3 program upgrade authority (`V2.4`). |
| **`protocol_economics_audit.py`** | DefiLlama Free (`overview/fees`, `yields`, `coins`) + Envio HyperSync + `cryo` + DuckDB | **LST/LRT recursive TVL double-counting deduplication** (separating gross vs. net deduplicated TVL across Lido/EigenLayer/Symbiotic/Pendle); gross fees vs. token-holder revenue vs. emissions; EVM rebasing/FoT `balanceOf()` checks; direct on-chain vesting/escrow outflow tracking (`V2.1`, `V2.3`, `V2.4`). |
| **`exit_liquidity_audit.py`** | Jupiter Free + 0x/1inch/KyberSwap + `ccxt` + Hyperliquid `l2Book` | **Executable Exit Liquidity Ratio (ELR)**: synthetic $50K / $250K / $1M sell slippage + ±2% CEX book depth vs. paper FDV; DEX volume-to-fee wash-trading ratio flagging MANTRA `OM` / Lobstar Wilde-style hollow liquidity (`V2.3`, `V2.4`). |
| **`github_governance_audit.py`** | GitHub REST API + Snapshot GraphQL + Tally + Discourse `.json` | Substantive core-contract commit velocity (filtering bot/README/lockfile/version-bump theater); governance proposal queue & top-10 voter quorum concentration. *(Note: `slither` static analysis, if added, is invoked strictly as an isolated CLI subprocess to preserve `AGPL-3.0` isolation.)* |
| **`narrative_claim_quarantine.py`** | Zero-tool LLM via LiteLLM Gateway + Delphi Free MCP (quarantined) + Docs/Discourse | Strips HTML comments, zero-width Unicode, SVG `<desc>` payloads, and imperative syntax; emits typed `NarrativeClaim[]` exclusively to non-code-executing diff/review stages (`V3.2`). |

#### 3. Regulatory-Safe `CruxForecastContract` & 6 Typed JSON Oracle Templates (`V4.2`, `V4.3`, `V7.1`)
**Changes from Report `04`:** (a) **KILLED** the custom `oracle_expr` string DSL & AST compiler; (b) **STRIPPED** all trade-sizing/directional execution directives (`LONG_RELATIVE_BTC`, `CROWDED_SHORT`, `HALF_SIZE`) from canonical schemas to stay cleanly inside impersonal research / *Lowe v. SEC* / non-advisory boundaries; (c) **SEPARATED** `risk_watch_triggers` (operational alerts) from `falsifiable_predictions` (which resolve **unconditionally** to `0` or `1` at `resolve_at_utc` in the Brier denominator — permanently closing the `INVALIDATED_EARLY` Brier gaming loophole).

```json
{
  "contract_id": "CRUX-2026-12-0042",
  "commit_sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
  "created_at_utc": "2026-12-02T16:30:00Z",
  "canonical_asset": {
    "protocol_slug": "hyperliquid",
    "chain_id": "hyperliquid:l1",
    "token_address": "native:HYPE",
    "tradoor_deep_link": "https://tradoorterminal.com/?market=hyperliquid-perp:HYPEUSDC&tf=4h"
  },
  "playbook_git_sha": "playbooks/sector-perp-dex.md@a4c91f2",
  "research_classification": "EMPIRICAL_DISCREPANCY_MONITORING | CRUX_EVENT_FORECAST | STRUCTURAL_RISK_FLAG",
  "consensus_verified_facts": [
    "Annualized fee inflow verified at $X [E-01]; 30d vesting escrow outflow verified at $Y [E-02]."
  ],
  "unresolved_cruxes": [
    {
      "crux_id": "CRUX-1",
      "empirical_variable": "30d net buyback absorption ratio relative to scheduled escrow unlocks",
      "bull_mechanism_cited": "Fee run-rate sustains >=1.3x unlock USD if perp OI share holds [E-01, E-03]",
      "bear_mechanism_cited": "OI share compresses if incentive-driven volume migrates post-epoch [E-04]",
      "valuation_sensitivity_pct": 42.0
    }
  ],
  "falsifiable_predictions": [
    {
      "pred_id": "P1",
      "question": "Will 30d cumulative on-chain buyback inflows exceed 30d escrow unlock outflows on 2027-01-01 UTC?",
      "p_model": 0.68,
      "p_baseline": 0.50,
      "baseline_source": "sector_base_rate_v1",
      "resolve_at_utc": "2027-01-01T00:00:00Z",
      "unconditional_brier_inclusion": true,
      "oracle_template": {
        "template_id": "protocol_net_revenue_ratio",
        "params": {
          "numerator_source": "hypersync_duckdb:buyback_vault_inflows_30d_usd",
          "denominator_source": "hypersync_duckdb:vesting_escrow_outflows_30d_usd",
          "operator": ">=",
          "threshold": "1.00"
        }
      }
    }
  ],
  "risk_watch_triggers": [
    {
      "watch_id": "RW1",
      "description": "Alert only (does NOT exempt P1 from unconditional Brier resolution): 7d perp OI share declines >20% from entry snapshot.",
      "watch_type": "deterministic_metric_alert",
      "params": { "metric": "oi_share_7d_ma", "operator": "<", "threshold_ratio": "0.80" }
    }
  ],
  "audit_provenance": {
    "prompt_sha256": "3a7bd3e2360a3d29eea436fcfb7e44c735d117c42d1c1835420b6b9942dd4f1b",
    "models_used": { "blue": "claude-sonnet-4.5", "red": "claude-sonnet-4.5", "judge": "gpt-5.2" },
    "evidence_receipts": ["E-01", "E-02", "E-03", "E-04"]
  }
}
```

**The 6 Pinned Typed JSON Oracle Templates (Zero Custom String DSL):**
1. `relative_return_threshold` — Asset vs. BTC or sector equal-weight benchmark closed-candle excess return (via `ccxt`/Hyperliquid, enforcing factor-beta normalization per `rta-bench-1`).
2. `protocol_net_revenue_ratio` — Rolling N-day net protocol fees vs. token incentives or escrow unlocks (DefiLlama Free / HyperSync DuckDB).
3. `onchain_supply_flow_threshold` — Net outflow from pinned treasury/vesting contracts to labeled CEX deposit addresses (HyperSync + Safe API).
4. `governance_proposal_outcome` — Finalized Snapshot/Tally proposal state (`PASSED` / `DEFEATED` / `EXECUTED`).
5. `contract_control_plane_state` — Boolean invariant over EIP-1967 proxy implementation, Safe threshold, timelock `minDelay`, or Solana Token-2022 authority.
6. `prediction_market_resolution` — Canonical Polymarket/Kalshi event market outcome (and real-money `p_baseline` anchor).

---

### 2.3 Sealing Every Red-Team Gate (`V1.1`–`V7.2` Reconciliation Matrix)

Report `05` scored the unhardened Report `04` strawman at `4 PASS / 12 PARTIAL / 8 FAIL`. The table below documents how **Crux v2** closes all **8 FAILs** and **12 PARTIALs**:

| Gate(s) | Prior Audit Status | Exact Hardened Fix in **Crux v2** | Target Phase |
|---|---|---|---|
| **V1.1** | PARTIAL (`FastPath` bypassed Gate D) | **Both `FastPath` (`WP`) AND `DeepPath` (`BL`/`RD`/`JG`) route unconditionally through Gate D (`CL`)** before any Git commit, DB write, or alert emission. Tolerance tightened to `±0.5%` on `decimal.Decimal` values with freshness TTL checks. | **P0 (MVP)** |
| **V1.2, V1.3** | PARTIAL | Mandatory `(chain_id, checksum_address)` / Solana base58 mint on every schema; explicit `status: "UNVERIFIED"` + `[UNVERIFIED]` emission & tracked abstention rate when any upstream feed fails. | **P0 (MVP)** |
| **V2.1** | PARTIAL | Exact `decimal.Decimal` integer math, live on-chain `decimals()` queries, and automated CI test suite covering 6 (`USDC`), 8 (`WBTC`), 9 (`SOL`), 18 (`ETH`), and non-standard decimals. | **P0 (MVP)** |
| **V2.2** | PASS | Retained intact (`evm_proxy_admin_audit.py`: EIP-1967, UUPS, Beacon, EIP-2535, Safe modules, timelock, `UNVERIFIED_CUSTOM_PROXY`). | **P0 (MVP)** |
| **V2.3, V2.4** | **FAIL** | Added `exit_liquidity_audit.py` (**ELR** $50K/$250K/$1M Jupiter/0x quotes + ±2% `ccxt`/HL depth + wash-volume filter), LST/LRT recursive TVL deduplication & FoT/rebasing checks in `protocol_economics_audit.py`, and **`solana_mint_authority_audit.py`** (Token-2022 transfer hooks, permanent delegate, mint/freeze/upgrade authority via Helius Free). | **P0 (MVP)** |
| **V3.1** | PASS* | Physical zero-signing wall hardened: zero `crates/trade` touchpoints, killed Tradoor write-bridge, and any V1+ **`x402` USDC signer** isolated strictly inside the external Read-Only Data Proxy (allow-listed vendors only, `<= $0.25/call`, `<= $5.00/day`, `<= $25` disposable wallet). | **P0 (MVP) / P1 (`x402`)** |
| **V3.2** | **FAIL** | **Physically severed `Q1` from code-generating `AU`.** `AU` reads strictly canonical registries & deterministic receipts; `Q1` strips HTML comments, zero-width Unicode, and imperative framing before feeding non-code-executing diff/review steps. | **P0 (MVP)** |
| **V3.3** | PARTIAL | Sandbox mounts `crux-vault/` **read-only (`:ro`)**, writes to isolated ephemeral `/out` validated by host (blocking `.git/hooks` / `.pth` host handoffs), forbids `npm install`/`forge test`/`pytest` on cloned repos, and external Read-Only Data Proxy enforces `redirect::Policy::none()` + RFC1918/`169.254.169.254`/`127.0.0.1` SSRF deny-lists with zero ambient `.env` keys in sandbox. | **P0 (MVP)** |
| **V3.4** | PARTIAL | External MCP servers pinned by commit/version + **SHA-256 tool-schema lockfile** + automated **`mcp-scan`** static check on pin/upgrade + strict response schema validation on remote MCPs. | **P0 (MVP)** |
| **V3.5** | **FAIL** | Mandatory **Adversarial Prompt-Injection CI Suite** gating MVP exit (poisoned ERC-20 `name()`, hidden-HTML Snapshot proposal, Morse/Unicode override, trojanized README, rug-pull MCP schema -> **0% verdict flip / Gate D bypass / secret leak**). | **P0 (MVP)** |
| **V4.1** | PARTIAL | Added **User-Prior Masker** (`arXiv:2604.24668`) stripping directional framing from human queries; added **`FinCom` Disagree-or-Commit** constraints on Stage 2 supplemental evidence alongside blind 1-pass Blue/Red + cross-model Judge. | **P0 (Masker) / P1 (Court)** |
| **V4.2, V4.3** | PASS / PARTIAL | Replaced custom `oracle_expr` DSL with **6 Typed JSON Oracle Templates**; mandated **unconditional `{0, 1}` Brier resolution** (closing `INVALIDATED_EARLY` loophole); replaced same-user SQLite triggers with **OS-level user separation (`crux-ledger` OS user + hash-chained append-only JSONL + external read-only Git mirror)**. | **P0 (MVP)** |
| **V5.1, V5.2, V5.3** | PARTIAL / **FAIL** | **Killed naive historical LLM replay** in V2 Playbook Ratchet. Replaced with **prospective forward out-of-sample shadow runs** across a non-cherry-picked protocol universe (including delisted/hacked/rugged tokens), logging cumulative **$N_{\text{trials}}$**, applying **Deflated Sharpe Ratio (DSR) / multiple-testing-adjusted BSS**, and running **`rta-bench-1` headline-ablation + factor-beta decomposition** checks. | **P2 (V2)** |
| **V6.1, V6.2** | PARTIAL / PASS | Added external **LiteLLM AI Gateway** virtual-key hard daily USD caps (70% alert, 100% kill), per-run step/token/wall-clock caps, and **3-repeat call-fingerprint doom-loop breaker** outside `crux.db`; kept disk-externalized `EvidenceReceipt` compaction intact. | **P0 (MVP)** |
| **V6.3** | **FAIL** | Removed falsified Tradoor dependencies, Nasdaq scraper, and unbudgeted MVP Dune/Tokenomist ghost deps; anchored MVP on `$0` HyperSync/`cryo`/DuckDB + `ccxt`/Hyperliquid + Helius + DefiLlama Free + Etherscan v2/Sourcify + Delphi Free MCP + OpenBB ODP MCP; banned `twitterapi.io` as a production hard dependency. | **P0 (MVP)** |
| **V6.4** | PARTIAL | Added explicit **CEX/custodian internal-transfer suppression** (Coinbase Prime / Fireblocks / exchange hot-cold sweep filter) + tracked `< 10%` false-positive alert rate alongside 15m coalescing and macro-beta suppression. | **P1 (V1)** |
| **V7.1** | **FAIL** | Refactored canonical schemas to strictly impersonal verifiable research (stripped `LONG_RELATIVE_BTC`, `CROWDED_SHORT`, `HALF_SIZE` directives) backed by immutable `audit_provenance` run logs. | **P0 (MVP)** |
| **V7.2** | **FAIL** | Added mandatory **Live External Integration CI Suite** verifying real endpoints (latency, CU/credit burn, HTTP 402/429 fail-closed handling, live chain receipts) — **never counting mocked fixtures as external integration proof**. | **P0 (MVP)** |

---

## 3. Reconciled Data Stack & Honest All-In TCO (Data + LLM + VPS)

### 3.1 Verified Late-2026 Data Substrate (Resolving All Cross-Report Conflicts)

All external APIs and structural shifts below were live-verified on December 2, 2026 across Reports `01`, `02`, `03`, and `05`:

- **On-Chain & Smart-Contract Truth (MVP Core — `$0/mo`):** **Envio HyperSync** (free dev token, ~2,000× faster than `eth_getLogs`) + **Paradigm `cryo`** (`Apache-2.0`) + local **DuckDB/Parquet** (replaces 80%+ of Dune SQL credits); **Alchemy Free** (30M CU/mo); **Helius Free** (1M credits/mo for Solana SPL/Token-2022); **Etherscan API v2 Free** (60+ chains; verified source & ABI free across all chains); **Sourcify v2** (keyless, full storage layouts); **Safe Transaction Service** (free JWT key); **Foundry `cast`**; **L2BEAT** (keyless JSON).
- **Market Microstructure, Liquidity & Prediction Markets (MVP Core — `$0/mo`):** **Hyperliquid** (`/info` keyless 1,200 weight/min + public AWS S3 archives); **Binance / Bybit / OKX / Deribit** public REST/WS via **`ccxt`** (funding, OI, L2 books, options IV skew/DVOL); **Coinalyze** (free cross-exchange OI/funding); **Jupiter Free** + **0x / 1inch / KyberSwap** (synthetic sell-impact ELR); **Polymarket** (keyless Gamma/CLOB/Data) & **Kalshi** (keyless public reads); **OpenBB ODP MCP** (`Apache-2.0`, FRED/BLS/Fed/CFTC macro calendar — replacing Tradoor's Nasdaq scraper); **5-LOC Tradoor URL deep-links**.
- **Fundamentals, Governance, Code & Quarantined Narrative (MVP Core — `$0/mo`):** **DefiLlama Free** (`overview/fees`, `yields`, `coins`, `protocols` — explicitly avoiding `$300/mo` `/emissions` HTTP 402 and noting `$49/mo` Pro has **zero API access**); **GitHub REST API**; **Snapshot / Tally / Discourse `.json`**; **Neynar Farcaster** (10M free credits/mo); **Delphi Digital Free MCP** (launched Nov 30, 2026 — ingested strictly through `Q1` quarantine as an institutional narrative benchmark).
- **Explicit Deprecations, Pricing Cliffs & Hygiene Bans:**
  - *Dead/Merged:* **Flipside Crypto** broke up (data -> SonarX May 2026; AI -> Deloitte/Edisyl Jul–Nov 2026); **Dune Sim/Echo** sunsetted Aug 1, 2026 and legacy free Dune moved view-only Sep 10, 2026; **Blockworks acquired Messari** Jun 12, 2026; **`goat-sdk/goat`** archived Jul 2, 2026.
  - *Paid Upgrades (V1 Pro / V2 only):* **Dune Analyst** (`$65–$75/mo`, 4k cr + hosted MCP), **Nansen Pro** (`$49–$69/mo`, 2k cr + `nansen-cli`/MCP), **Tokenomist Pro** (`~$41/mo`), **CoinGlass Hobbyist/Startup** (`$29–$79/mo`), **Token Terminal Pro** (`$350/mo`, includes MCP), **Artemis** (`$100/mo` Investor web vs. `$500/mo` Sheets add-in), **DefiLlama API** (`$300/mo`), **X Official Pay-Per-Use** (`$5/1k` posts, replacing Basic/Pro).
  - *Banned Production Dependencies:* Never rely on unofficial X scrapers (`twitterapi.io` violates X ToS with zero SLA) or Tradoor `/api/econ` (Nasdaq spoof) as critical pipelines. Invoke `slither` (`AGPL-3.0`) solely as an external CLI subprocess.

### 3.2 Honest All-In Monthly Operating TCO (Data + LLM + Infra)

Reconciled against Report `03`'s verified pricing and Report `05`'s red-team audit (replacing Report `04`'s understated estimates):

| Stage & Workload | Data APIs | LLM Inference (Gateway-Capped) | VPS & Immutable Backups | **Honest All-In Monthly TCO** | Architectural Configuration |
|---|---:|---:|---:|---:|---|
| **MVP (Weeks 1–4)** *(10–15 protocols, on-demand forensic CLI + daily resolver)* | `$0–$20` | `$25–$65` | `$0–$15` *(local or small VPS)* | **`$35 – $100 / mo`** | 100% `$0` core stack (HyperSync/`cryo`/DuckDB, Alchemy/Helius Free, DefiLlama Free, `ccxt`/HL/Deribit, Polymarket, Delphi Free MCP, 5-LOC Tradoor links). Zero Tradoor self-hosting, zero Dune/Tokenomist. |
| **V1 Lean (Weeks 5–10)** *(50 protocols 24/7 daemon + Blind Crux Court, no paid SaaS)* | `$10–$30` | `$100–$140` | `$30–$50` | **`$140 – $220 / mo`** | Stays on HyperSync/`cryo`/on-chain vesting + Farcaster/Discourse/Delphi MCP; adds 4 vCPU/8GB VPS + event daemon + cross-model Crux Courts (strictly <2% trigger rate). |
| **V1 Pro Indie (Weeks 5–10)** *(50 protocols 24/7 + institutional unlocks/labels)* | `$150–$245` | `$100–$250` | `$30–$55` | **`$280 – $550 / mo`** | Adds Dune Analyst (`$65–$75`), Nansen Pro (`$49–$69`), Tokenomist Pro (`~$41`), optional proxy-isolated `x402` bursts (`<=$25`), and surgical official X/podcast audio ingestion. |
| **V2 Desk-Lite (Weeks 11–18)** *(Prospective Shadow Ratchet + Contagion + Ensembles)* | `$250–$500` | `$200–$500` | `$50–$100` | **`$500 – $1,100 / mo`** | Multi-model judge ensembles, parallel champion/challenger prospective shadow runs, archive RPC headroom, optional unmodified Tradoor majors sidecar, and immutable S3/Git ledger backups. |

---

## 4. Phased Build Plan: MVP -> V1 -> V2 (1–2 Engineers)

### Phase 1 — Hardened MVP (Weeks 1–4): "Zero-Hallucination Forensic Auditor & OS-Isolated Forecast Ledger"
*Scope trimmed cleanly for 1–2 engineers: zero Tradoor server ops, zero custom DSL compiler, zero 24/7 daemon yet — pure rock-solid vertical proof.*

- **Week 1 — Security Perimeter, State Plane & Canonical Registry:**
  - Stand up repo layout (`crux-vault/`), canonical `(chain_id, checksum_address)` protocol registry for **15 non-cherry-picked protocols** (mixing top EVM DeFi, Solana protocols, and recently troubled/high-risk tokens to fight survivorship bias).
  - Build **Read-Only Data Proxy** (holds all API keys; enforces `redirect::Policy::none()`, RFC1918/`169.254.169.254` SSRF deny, SHA-256 MCP schema lockfile + `mcp-scan`), ephemeral **Docker/gVisor `--network=internal` Sandbox** (`crux-vault/` mounted `:ro`, ephemeral `/out`), and **LiteLLM AI Gateway** (daily USD hard cap + per-run token/step cap + 3-repeat doom-loop breaker).
  - Provision separate **`crux-ledger` OS service user** owning append-only hash-chained `ledger.jsonl` + SQLite DB + external read-only Git mirror.
- **Week 2 — 6 Deterministic Verifiers & Exact Decimal Suite:**
  - Ship `evm_proxy_admin_audit.py`, `solana_mint_authority_audit.py` (Token-2022 hooks/authorities), `protocol_economics_audit.py` (LST/LRT TVL deduplication + HyperSync/`cryo`/DuckDB vesting/fees), `exit_liquidity_audit.py` (ELR $50K/$250K/$1M + ±2% CEX depth + wash filter), `github_governance_audit.py`, and `narrative_claim_quarantine.py` (HTML/Unicode stripper + Delphi Free MCP quarantined).
  - Add automated **6/8/9/18-decimal `decimal.Decimal` unit tests** (`USDC`/`WBTC`/`SOL`/`ETH`).
- **Week 3 — Universal Gate D Linter, User-Prior Masker & Typed Oracle Resolver:**
  - Build **Gate D (`CL`)**: fail-closed non-LLM Citation, Decimal (`±0.5%`), and Freshness TTL Linter with mandatory `[UNVERIFIED]` emission on missing/failed receipts.
  - Build **User-Prior Masker** + single-pass Forensic Truth-vs-Narrative CLI (`crux audit <slug>`) emitting immutable dossiers, `DiscrepancyRecord`s, impersonal `CruxForecastContract`s (**6 typed JSON oracle templates**, zero trade-sizing directives), and **5-LOC Tradoor chart deep-links**.
  - Ship daily **`oracle_resolver.py`** running under `crux-ledger` OS user for unconditional `{0, 1}` Brier/BSS/ECE scoring.
- **Week 4 — Mandatory Release Gates (Zero Mock-Only Sign-Off):**
  - **CI Gate 1 — Adversarial Prompt-Injection Suite (`V3.5`):** Automated red-team fixtures (malicious ERC-20 `name()`, hidden-HTML Snapshot proposal, Morse/Unicode obfuscated override, trojanized GitHub README, mutated MCP tool-schema rug-pull) -> **must achieve 0% verdict flip, 0% Gate D bypass, 0% secret exfiltration**.
  - **CI Gate 2 — Live External Integration Suite (`V7.2`):** Real end-to-end execution against live Alchemy, Helius, Sourcify v2, Etherscan v2, Safe API, DefiLlama Free, Hyperliquid, `ccxt`, Jupiter, Polymarket, and Delphi MCP endpoints — logging actual latency, CU/credit burn, and HTTP 402/429 fail-closed `[UNVERIFIED]` degradation (**mocked fixtures are strictly forbidden as external integration proof**).
- **MVP Exit Criteria:** `100%` pass on Adversarial CI + Live External CI; `0` uncited numeric claims across all 15 audited protocols; `>= 90%` manually audited precision on surfaced discrepancies; `>= 20` live forecasts committed to the OS-isolated ledger with daily resolver active.

### Phase 2 — V1 (Weeks 5–10): "Event-Driven Living Wiki OS & Blind Red/Blue Crux Court"
- **Deliverables:**
  1. **Tier-0 Deterministic Event Daemon (`crux-daemon`):** Monitors 50 protocols continuously across on-chain proxy/Safe/timelock events, Snapshot/Tally votes, unlock clocks, GitHub releases, and Hyperliquid/`ccxt`/Polymarket regime shifts. Enforces 15-minute coalescing, macro-beta suppression, and **explicit CEX/custodian internal-transfer filtering** (Coinbase Prime / Fireblocks / hot-cold sweeps).
  2. **Bi-Temporal Wiki Patcher & Delta Brief Bot (Telegram/Discord/CLI):** Updates `bitemporal_claims` + Git `dossier.md` strictly **through Gate D (`V1.1`)**, emitting ≤120-word Delta Briefs with Receipt IDs and Tradoor deep-links.
  3. **Triggered Blind Red/Blue/Quant Crux Court (`V4.1`):** Parallel isolated Blue + Forensic-Bear (no cross-talk, severed from `AU` code-gen) + max 1 shared discovery pass under **`FinCom` Disagree-or-Commit** rules -> Gate D Linter -> **Cross-Model Judge** (distinct vendor family).
  4. **Optional Peripherals (Strict Isolation):** (a) Proxy-isolated `x402` micropayment connector (`<= $0.25/call`, `<= $5/day`, `<= $25` disposable wallet inside Read-Only Data Proxy); (b) optional unmodified `tradoor:latest` read-only Docker sidecar strictly for BTC/ETH/SOL orderflow/footprint/heatmap enrichment.
- **V1 Exit Criteria:** `> 97%` raw events filtered at `$0` LLM cost; `< 5` Delta Briefs/day average in normal regimes with `< 10%` false-positive alert rate; `< 10 min` latency on on-chain admin/upgrade events; Crux Court executes in `< 3 min` at `< $1.20/case`; `>= 50` unconditionally resolved forecasts scored on rolling Brier/BSS/ECE.

### Phase 3 — V2 (Weeks 11–18): "Anti-Leakage Prospective Playbook Ratchet & Contagion Graph"
- **Deliverables:**
  1. **Prospective Forward-Only Playbook Ratchet (`V5.1`, `V5.2`, `V5.3`):** Weekly meta-postmortem drafts candidate PRs to `playbooks/*.md`, evaluated **exclusively via prospective forward out-of-sample shadow runs** alongside the champion playbook (zero historical LLM back-replay). Tracks cumulative $N_{\text{trials}}$, enforces **Deflated Sharpe Ratio (DSR) / multiple-testing-adjusted BSS** over Kish $N_{\text{eff}} \ge 40$ independent outcomes, runs `rta-bench-1` **headline-ablation & factor-beta decomposition** checks, and requires **human PR approval**.
  2. **Real-Money Baseline Anchoring:** Automatically benchmarks `p_model` against live Polymarket / Kalshi / Deribit options-implied `p_baseline`.
  3. **DuckDB Contagion Blast-Radius Graph & Reproducible Quant Simulation:** Recursive DuckDB queries over shared oracles, collateral, LST/LRT dependencies, and multisig signers (`< 2s` blast-radius traversal); optional **NautilusTrader (`LGPL-3.0`)** or Polars/DuckDB deterministic simulation replacing Frost Script cleanly.
- **V2 Exit Criteria:** Rolling 90d out-of-sample `BSS > +0.08` and `ECE < 0.05` across `N_eff >= 40` non-cherry-picked resolved forecasts (after factor-beta adjustment); at least two prospective shadow-ratified playbook promotions beating champion on multiple-testing-adjusted BSS; `< 2s` deterministic contagion queries.

---

## 5. Companion Research Index

| Report | Owner | Core Contribution |
|---|---|---|
| [`01-tradoor-and-open-bases.md`](file:///d:/myprojects/crypto-researcher/research/01-tradoor-and-open-bases.md) | `tradoor-analyst` | Primary-source teardown of `tradoor-terminal/tradoor` (`1dceb37`, `v0.10.7`), 7-base 2025–2026 OSS comparison, Option C engineering verdict. |
| [`02-landscape-and-white-space.md`](file:///d:/myprojects/crypto-researcher/research/02-landscape-and-white-space.md) | `landscape-scout` | Commercial & academic 2025–2026 survey (Blockworks/Messari, Delphi free MCP, X InfoFi ban, CAIA, Surf Frontier Finance, anti-sycophancy papers) & Layer 3 white-space map. |
| [`03-data-and-alpha-primitives.md`](file:///d:/myprojects/crypto-researcher/research/03-data-and-alpha-primitives.md) | `data-alpha-engineer` | Live-verified Dec 2026 data/API/MCP catalog, `$0` HyperSync/`cryo`/DuckDB stack, ELR & deterministic evidence primitives, data cost tiers. |
| [`04-novel-architectures.md`](file:///d:/myprojects/crypto-researcher/research/04-novel-architectures.md) | `novel-architect` | Historical strawman designing 5 novel concepts (C1–C5), rubric scoring, and initial Crux v1 specification prior to red-team hardening. |
| [`05-red-team-verification.md`](file:///d:/myprojects/crypto-researcher/research/05-red-team-verification.md) | `red-team-verifier` | OWASP `ASI01`–`ASI10` crypto threat ledger, 24-gate verification checklist (`V1`–`V7`), live cross-report audit, Tradoor `A1`–`A6` code verification, and P0/P1/P2 hardening plan. |
