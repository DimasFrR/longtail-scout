"""Solana Long-Tail Scout — CoinGecko Onchain API client (read-only).

Stdlib only (urllib), no third-party deps. Every function takes an
optional `fetcher` so tests can inject fixtures instead of the network.

Response shape is JSON:API: {"data": [...], "included": [...], ...}.
Pool attributes carry reserve_in_usd, volume_usd.h24,
price_change_percentage.h24, fdv_usd, market_cap_usd, pool_created_at.
Token-info attributes carry holders.count and
holders.distribution_percentage.top_10 (free endpoint).
Top-holders attributes carry holders[].{address, percentage} (Analyst+).

The API key is read from the environment at call time and is never
printed or logged. A missing key raises CoinGeckoError with a plain
message instead of a traceback full of URLs.
"""

import json
import os
import urllib.error
import urllib.request

from . import config


class CoinGeckoError(Exception):
    """Anything that stops a CoinGecko read: no key, HTTP error, bad JSON."""


def api_key():
    """The key from the environment, or None. Never logged."""
    key = os.environ.get(config.API_KEY_ENV, "").strip()
    return key or None


def _http_get(path, params=None, timeout=config.REQUEST_TIMEOUT_SECS):
    key = api_key()
    if not key:
        raise CoinGeckoError(
            f"{config.API_KEY_ENV} is not set. Get a key from the "
            "CoinGecko Developer Dashboard (Demo is free) and paste it "
            f"into the vault or export it as {config.API_KEY_ENV} and "
            "re-run. It is never stored here."
        )
    url = config.BASE_URL + path
    if params:
        from urllib.parse import urlencode

        url += "?" + urlencode(params)
    req = urllib.request.Request(url, headers={config.API_KEY_HEADER: key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise CoinGeckoError(
                "CoinGecko rejected the key (401). Check the key value and "
                "that COINGECKO_API_TYPE matches it (demo vs pro)."
            ) from e
        if e.code == 429:
            raise CoinGeckoError(
                "CoinGecko rate limit hit (429). Wait a minute and re-run; "
                "the Analyst plan allows 500 calls/min."
            ) from e
        raise CoinGeckoError(f"CoinGecko HTTP {e.code} on {path}") from e
    except urllib.error.URLError as e:
        raise CoinGeckoError(f"CoinGecko unreachable: {e.reason}") from e


def _data(payload):
    if not isinstance(payload, dict) or "data" not in payload:
        raise CoinGeckoError("Unexpected CoinGecko response shape (no 'data').")
    return payload["data"]


def trending_pools(limit=config.DEFAULT_LIMIT, duration=None, fetcher=None):
    """Trending Solana pools, newest-first by CoinGecko's ranking."""
    fetch = fetcher or _http_get
    payload = fetch(
        f"/networks/{config.NETWORK}/trending_pools",
        {"duration": duration or config.TRENDING_DURATION},
    )
    return _data(payload)[:limit]


def new_pools(limit=config.DEFAULT_LIMIT, fetcher=None):
    """Newest Solana pools."""
    fetch = fetcher or _http_get
    payload = fetch(f"/networks/{config.NETWORK}/new_pools", None)
    return _data(payload)[:limit]


def pool_detail(pool_address, fetcher=None):
    """One pool by address."""
    fetch = fetcher or _http_get
    return _data(fetch(f"/networks/{config.NETWORK}/pools/{pool_address}", None))


def token_info(token_address, fetcher=None):
    """Token metadata + holder distribution (free endpoint)."""
    fetch = fetcher or _http_get
    return _data(
        fetch(f"/networks/{config.NETWORK}/tokens/{token_address}/info", None)
    )


def top_holders(token_address, limit=10, fetcher=None):
    """Top holders (Analyst+; Beta). Returns the holders list, or []."""
    fetch = fetcher or _http_get
    try:
        payload = fetch(
            f"/networks/{config.NETWORK}/tokens/{token_address}/top_holders",
            {"holders": str(limit)},
        )
    except CoinGeckoError:
        return []
    data = _data(payload)
    if isinstance(data, dict):
        return data.get("attributes", {}).get("holders", []) or []
    return []


def pool_ohlcv(pool_address, timeframe="day", limit=7, fetcher=None):
    """OHLCV candles for a pool (timeframe: minute/hour/day)."""
    fetch = fetcher or _http_get
    payload = fetch(
        f"/networks/{config.NETWORK}/pools/{pool_address}/ohlcv/{timeframe}",
        {"limit": str(limit)},
    )
    return _data(payload)


# ------------------------------------------------------------ normalisation
def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def pool_summary(pool):
    """A raw pool object -> the flat numbers the policy consumes."""
    attrs = pool.get("attributes", {}) or {}
    rels = pool.get("relationships", {}) or {}
    base = (rels.get("base_token", {}) or {}).get("data", {}) or {}
    token_id = base.get("id", "")
    mint = token_id.split("_", 1)[1] if "_" in token_id else token_id or None
    volume = attrs.get("volume_usd", {}) or {}
    price_change = attrs.get("price_change_percentage", {}) or {}
    created = attrs.get("pool_created_at")
    return {
        "pool_address": attrs.get("address") or pool.get("id"),
        "pool_name": attrs.get("name"),
        "mint": mint,
        "liquidity_usd": _num(attrs.get("reserve_in_usd")),
        "volume_24h_usd": _num(volume.get("h24")),
        "price_change_24h_pct": _num(price_change.get("h24")),
        "fdv_usd": _num(attrs.get("fdv_usd")),
        "market_cap_usd": _num(attrs.get("market_cap_usd")),
        "pool_created_at": created,
    }


def token_summary(info):
    """A raw token-info object -> holder numbers (None when absent)."""
    attrs = (info or {}).get("attributes", {}) or {}
    holders = attrs.get("holders", {}) or {}
    dist = holders.get("distribution_percentage", {}) or {}
    return {
        "name": attrs.get("name"),
        "symbol": attrs.get("symbol"),
        "holder_count": holders.get("count"),
        "top10_pct": _num(dist.get("top_10")),
        "holders_last_updated": holders.get("last_updated"),
    }


def top_holder_summary(holders):
    """Top-holders list -> largest single-holder share (None when empty)."""
    if not holders:
        return {"top1_pct": None, "top_holders_n": 0}
    pcts = [_num(h.get("percentage")) for h in holders]
    pcts = [p for p in pcts if p is not None]
    return {
        "top1_pct": max(pcts) if pcts else None,
        "top_holders_n": len(holders),
    }
