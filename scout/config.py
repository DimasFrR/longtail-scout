"""Solana Long-Tail Scout — configuration.

Long Tail Hackathon (CoinGecko API x Superteam), AI Agents track.
Alert-only: the scout discovers, checks and scores. It never trades,
never signs, never moves funds.

No secrets live here. The CoinGecko API key comes from the environment
(COINGECKO_API_KEY) at runtime only and is never printed, logged or
committed. Key status 9 Dec 2026: the user holds a free Demo key from
the CoinGecko Developer Dashboard (created 9 Dec 2026). The free
hackathon Analyst key was never claimed (Tally form
https://tally.so/r/4arjxO until 12 Dec 23:59 UTC; the user's
Superteam Earn profile is https://superteam.fun/earn/t/artdizy,
claim in progress); if the key is issued later, switch the default
below back to "pro".

Endpoints verified against CoinGecko docs, 8 Dec 2026:
- GET /onchain/networks/solana/trending_pools  (discovery)
- GET /onchain/networks/solana/new_pools        (discovery)
- GET /onchain/networks/solana/pools/{address}  (pool detail)
- GET /onchain/networks/solana/tokens/{address}/info
      (free; holders.count + holders.distribution_percentage.top_10)
- GET /onchain/networks/solana/tokens/{address}/top_holders
      (Analyst plan and above — the hackathon key qualifies; Beta)
- GET /onchain/networks/solana/pools/{address}/ohlcv/{timeframe}
Key types: Demo key -> https://api.coingecko.com/api/v3, header
x-cg-demo-api-key. Paid/Analyst key -> https://pro-api.coingecko.com/api/v3,
header x-cg-pro-api-key. The default here is "demo" (the key on file
is a Demo key); set COINGECKO_API_TYPE=pro only for a paid/Analyst key.
"""

import os

AGENT_NAME = "Solana Long-Tail Scout"
NETWORK = "solana"

# ------------------------------------------------------------ CoinGecko API
API_TYPE = os.environ.get("COINGECKO_API_TYPE", "demo").strip().lower()
if API_TYPE == "demo":
    BASE_URL = "https://api.coingecko.com/api/v3/onchain"
    API_KEY_HEADER = "x-cg-demo-api-key"
else:
    BASE_URL = "https://pro-api.coingecko.com/api/v3/onchain"
    API_KEY_HEADER = "x-cg-pro-api-key"

# Key from the environment only. Never hardcode, never log.
API_KEY_ENV = "COINGECKO_API_KEY"
REQUEST_TIMEOUT_SECS = 20

# ------------------------------------------------------------- discovery
DEFAULT_LIMIT = 10            # pools checked per run
TRENDING_DURATION = "24h"     # trending window: 5m | 1h | 6h | 24h

# ------------------------------------------------------------- risk policy
# Score starts at 100; deductions below. Tiers in policy.py.
# Liquidity (USD) — the exit door. Below $5k the token is HINDARI outright.
LIQ_HINDARI_MAX_USD = 5_000
LIQ_LOW_USD = 10_000          # -30
LIQ_MED_USD = 50_000          # -15
LIQ_OK_USD = 150_000          # -5
# Top-10 holder share (%) — concentration risk.
TOP10_HINDARI_PCT = 60.0      # -> HINDARI outright
TOP10_HIGH_PCT = 50.0         # -25
TOP10_MED_PCT = 35.0          # -15
TOP10_LOW_PCT = 20.0          # -5
# Single largest holder (%).
TOP1_HIGH_PCT = 20.0          # -15
TOP1_MED_PCT = 10.0           # -8
# Holder count.
HOLDERS_LOW = 50              # -15
HOLDERS_MED = 200             # -8
# Pool age (hours).
AGE_VERY_NEW_HOURS = 1.0      # -10
AGE_NEW_HOURS = 6.0           # -5
# 24h volume (USD).
VOL_LOW_USD = 1_000           # -10
VOL_MED_USD = 10_000          # -5
# 24h price change (%).
PUMP_FROTH_PCT = 300.0        # +300% in 24h: -5 (froth, not strength)
DUMP_PCT = -50.0              # -50% in 24h: -10
# FDV vs liquidity: a huge FDV on a thin pool is a trap shape.
FDV_THIN_RATIO = 500.0        # fdv / liquidity above this: -10

# Tier cutoffs (score out of 100).
AMAN_MIN = 70
ALERT_MIN = 45
