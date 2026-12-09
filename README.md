# Solana Long-Tail Scout

**Long Tail Hackathon (CoinGecko API × Superteam) — AI Agents track.**
Build window: 8–15 Dec 2026. Submit by **15 Dec 2026, 23:59 UTC**
(16 Dec 2026, 06:59 WIB). Results 22 Dec 2026.

An alert-only agent that scouts new Solana pools, checks liquidity,
holder concentration and price action, then scores each token
**AMAN / ALERT / HINDARI**. It never trades, never signs, never moves
funds — a report, not a trader.

## What's new vs PerpGlance (hackathon disclosure)

This reuses the agent *shape* from PerpGlance (ETHGlobal Agentic
Markets, submitted 6 Dec 2026: `agent/monitor.py`, `policy.py`,
`run.py`, `config.py` — same module layout, same pure-policy engine
idea) but everything else is new work from 8 Dec 2026:

- **New data source:** CoinGecko Onchain API (PerpGlance used Hyperliquid
  perps data). No CMC API is used.
- **New market:** Solana long-tail pools/tokens (PerpGlance was perps on
  Hyperliquid).
- **New policy:** liquidity / holder-concentration / pool-age scoring
  with hard rules (thin liquidity, top-10 concentration) — PerpGlance's
  policy scored liquidation risk on perps.
- **New diligence inputs:** CoinGecko token info (holder count,
  top-10 distribution) and top holders (Analyst plan).

## How CoinGecko API is used

| Step | Endpoint | Plan |
| --- | --- | --- |
| Discover trending pools | `GET /onchain/networks/solana/trending_pools` | Demo / Analyst |
| Discover newest pools | `GET /onchain/networks/solana/new_pools` | Demo / Analyst |
| Pool detail | `GET /onchain/networks/solana/pools/{address}` | Demo / Analyst |
| Holder count + top-10 share | `GET /onchain/networks/solana/tokens/{address}/info` | Free |
| Largest holders | `GET /onchain/networks/solana/tokens/{address}/top_holders` | **Analyst+** |
| Price history (stretch) | `GET /onchain/networks/solana/pools/{address}/ohlcv/{timeframe}` | Demo / Analyst |

Attribution: **Data by CoinGecko API** (shown in every report).

## Setup

```bash
cp .env.example .env        # then fill in the key
export COINGECKO_API_KEY=...   # or put it in .env
python3 -m scout.run --mode check --limit 10
```

- The key is a **free CoinGecko Demo key** from the
  [Developer Dashboard](https://www.coingecko.com/en/developers/dashboard)
  (API Keys section, 1 key on the Demo plan). The default base is
  `https://api.coingecko.com/api/v3` with header `x-cg-demo-api-key`,
  i.e. `COINGECKO_API_TYPE=demo` (the default). A paid/Analyst key
  would use `COINGECKO_API_TYPE=pro`
  (`https://pro-api.coingecko.com/api/v3`, `x-cg-pro-api-key`).
- The key is read from the environment at runtime only. It is never
  printed, logged, or committed (`.gitignore` covers `.env` and
  `scout-state/`).
- Python 3.11+; **no third-party dependencies** (stdlib `urllib` only).
- Tests (mocked, no network, no key): `python3 -m unittest discover -s scout/tests`
  — 16 tests, all green as of 9 Dec 2026.

## What to click first (demo)

1. `python3 -m scout.run --mode check --limit 10` — one scan of the
   top-10 trending Solana pools, one verdict line each.
2. Open `scout-state/scout-state.json` — the full report with every
   number and the reason behind every deduction.
3. `--source new` instead of the default `trending` to scan the
   newest pools rather than the trending ones.

## How scoring works

Score starts at 100; deductions carry a reason string (shown in the
report). Hard rules no score can rescue:

- Liquidity < **$5,000** → HINDARI (no exit door).
- Top-10 holders > **60%** → HINDARI (one dump ends it).

Tiers: **AMAN ≥ 70**, **ALERT 45–69**, **HINDARI < 45**.

## Known limits (honest)

- **Mint/freeze authority is unverified on Day 1.** CoinGecko token
  info does not expose Solana mint/freeze authority, so those fields
  are `None` and the policy **caps the tier at ALERT** until a stretch
  check (Solana RPC) fills them in. A token can never score AMAN on
  unknown authority — by design, not by accident.
- **Live test passed 9 Dec 2026 (Demo key).** A full run
  (`--mode check --limit 10`, trending Solana pools) completed against
  the live CoinGecko API: **AMAN 0 · ALERT 10 · HINDARI 0**. Best:
  `baton` 85/100 (liquidity $275,219, top-10 19.7%, 20,425 holders).
  Worst: `Poppy` 45/100 (top-10 37.2%, down 70% in 24h). Every token
  was capped at ALERT because mint/freeze authority is unverifiable
  via CoinGecko — see below. The free Analyst key has not been issued
  yet — the claim is in progress (Superteam Earn profile:
  https://superteam.fun/earn/t/artdizy); the project runs on the
  Demo key.
- The Demo plan does **not** include the `top_holders` endpoint
  (Analyst plan and above), so the largest single-holder share stays
  unknown and holder-concentration scoring uses only the free token
  info top-10 share.
- Top-holders data is Beta and updates every 60s; holder distribution
  is a snapshot, not a guarantee.

## Live run — 9 Dec 2026 (Demo key, trending Solana pools)

| Token | Score | Tier | Liquidity | Top-10 | Holders |
| --- | --- | --- | --- | --- | --- |
| baton | 85 | ALERT | $275,219 | 19.7% | 20,425 |
| CLAUDIA | 80 | ALERT | $577,348 | 20.3% | 19,548 |
| mihao | 80 | ALERT | $205,390 | 25.6% | 48,834 |
| QI | 75 | ALERT | $81,403 | 27.1% | 9,814 |
| BITCAT | 70 | ALERT | $44,579 | 10.0% | 3,758 |
| LIANG | 65 | ALERT | $37,000 | 27.2% | 1,690 |
| RUMORS | 65 | ALERT | $16,350 | 33.9% | 2,259 |
| LAURA | 65 | ALERT | $48,650 | 32.0% | 1,128 |
| FUNNY | 65 | ALERT | $42,606 | 34.9% | 357 |
| Poppy | 45 | ALERT | $19,518 | 37.2% | 1,669 |

Counts: **AMAN 0 · ALERT 10 · HINDARI 0**. Full report with every
number and deduction reason is written to
`scout-state/scout-state.json` on each run (local only, never
committed). Data by CoinGecko API.

## Status (9 Dec 2026)

- [x] Day-1 core: client, policy, monitor, runner, 16 mocked tests green.
- [x] Live run with the Demo key (9 Dec 2026, see table above).
- [x] GitHub repo `DimasFrR/longtail-scout` (public).
- [x] Demo video rendered (2:16, 1280x720, English narration) — upload
  to YouTube pending; link to be added here on submit.
- [ ] Submit on Superteam Earn by 15 Dec 23:59 UTC (user's profile:
  https://superteam.fun/earn/t/artdizy — submit from his logged-in
  browser).
- [ ] Mint/freeze authority stretch check (Solana RPC).

## License

MIT. Data by CoinGecko API.
