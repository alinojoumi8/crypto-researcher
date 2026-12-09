# Crux Forensic Dossier: PayPal USD (Solana Token-2022 Benchmark) (`pyusd-solana`)

- **Canonical Asset:** `solana:mainnet-beta` / `2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo`
- **Category / Tier:** `stablecoin_token2022` / `solana_token2022`
- **Generated (UTC):** 2026-12-02T23:52:31Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3AUSDCUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
- [UNVERIFIED] Automated LLM synthesis was blocked by Universal Gate D2 after 2 attempts (0 citation/numeric violations). Rely strictly on the verified receipts above ([E-39d3146b8b26], [E-25f451a0518c], [E-24ff4ddaea85]).

## Verified Deterministic Receipts

- [E-39d3146b8b26] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:476759707`):
  - `solana_slot`: `476759707` [E-39d3146b8b26]
  - `is_token_2022`: `true` [E-39d3146b8b26]
  - `mint_authority_active`: `true` [E-39d3146b8b26]
  - `freeze_authority_active`: `true` [E-39d3146b8b26]
  - `extension_count`: `8` [E-39d3146b8b26]
  - `live_decimals`: `6` [E-39d3146b8b26]
- [E-25f451a0518c] `protocol_economics_audit.py` (`defillama_free:protocol`): [UNVERIFIED] — DefiLlama /protocol returned HTTP 400
- [E-24ff4ddaea85] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-936045f4dda9] `exit_liquidity_audit.py` (`binance_depth:PYUSDUSDT`): [UNVERIFIED] — Binance depth returned HTTP 400 for PYUSDUSDT

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (CRITICAL)** `solana_mint`: Active Solana control surfaces at slot 476759707: is_token_2022=True, mintAuthority=DRXA1H9SjZPyPCEeuAWpfwk8GqVW6dZsKFAtdfpFwApX, freezeAuthority=2apBGMsS6ti9RyF5TwQTDswXBWskiJP2LD4cUEDqYJjk, extensions=['mintCloseAuthority', 'permanentDelegate', 'transferFeeConfig', 'confidentialTransferMint', 'confidentialTransferFeeConfig', 'transferHook', 'metadataPointer', 'tokenMetadata'] [E-39d3146b8b26].
