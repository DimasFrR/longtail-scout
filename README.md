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

- The key is the **CoinGecko Analyst key** emailed on 2 Dec 2026 when
  registering for the hackathon API access (valid until 31 Dec 2026).
  It is a paid-plan key, so the default base is
  `https://pro-api.coingecko.com/api/v3` with header `x-cg-pro-api-key`.
  Set `COINGECKO_API_TYPE=demo` only if the key email says Demo.
- The key is read from the environment at runtime only. It is never
  printed, logged, or committed (`.gitignore` covers `.env` and
  `scout-state/`).
- Python 3.11+; **no third-party dependencies** (stdlib `urllib` only).
- Tests (mocked, no network, no key): `python3 -m unittest discover -s scout/tests`
  — 16 tests, all green as of 8 Dec 2026.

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
- **Live test is pending the key.** Endpoints were verified against
  CoinGecko docs on 8 Dec 2026 and the client was verified against
  real-shaped fixtures; the keyless endpoint returns 401, confirming a
  key is required. The first live run needs the Analyst key from the
  user's email (it was never saved in the vault — two capture attempts
  failed on 2 Dec 2026).
- Top-holders data is Beta and updates every 60s; holder distribution
  is a snapshot, not a guarantee.

## Status (8 Dec 2026)

- [x] Day-1 core: client, policy, monitor, runner, 16 mocked tests green.
- [ ] Live run with the Analyst key (needs the key from email).
- [ ] Mint/freeze authority stretch check (Solana RPC).
- [ ] GitHub repo `DimasFrR/longtail-scout` (create empty repo first).
- [ ] Demo video (≤ 3 min) + final README polish, submit by 15 Dec 23:59 UTC.

## License

MIT. Data by CoinGecko API.
