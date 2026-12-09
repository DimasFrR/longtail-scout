"""Solana Long-Tail Scout — monitor (read-only, no signing, no trading).

One run: discover pools -> diligence per token -> score -> report.
Every number in the report is traceable to a CoinGecko field; nothing
is invented. Unknowns stay unknown (None) and cost score in policy.py
instead of being guessed.

Live shapes (CoinGecko Onchain API, JSON:API):
  trending/new pools -> {"data": [{"id": "solana_<pool>", "attributes": {
      "name", "address", "reserve_in_usd", "pool_created_at",
      "volume_usd": {"h24": ...}, "price_change_percentage": {"h24": ...},
      "fdv_usd", "market_cap_usd"},
    "relationships": {"base_token": {"data": {"id": "solana_<mint>"}}}}]}
  token info -> {"data": {"attributes": {"name", "symbol", "holders": {
      "count": N, "distribution_percentage": {"top_10": "12.34"},
      "last_updated": ...}}}}
  top holders -> {"data": {"attributes": {"holders": [
      {"address", "percentage", ...}]}}}
"""

import json
import os
import time
from datetime import datetime, timezone

from . import coingecko, config, policy


def pool_age_hours(pool_created_at):
    """ISO-8601 created_at -> age in hours, or None if unparsable."""
    if not pool_created_at:
        return None
    try:
        created = datetime.fromisoformat(
            str(pool_created_at).replace("Z", "+00:00")
        )
        return max(0.0, (datetime.now(timezone.utc) - created).total_seconds() / 3600)
    except ValueError:
        return None


def diligence_for_pool(pool, fetcher=None):
    """One pool -> full diligence dict + policy verdict."""
    summary = coingecko.pool_summary(pool)
    diligence = dict(summary)
    diligence["pool_age_hours"] = pool_age_hours(summary.get("pool_created_at"))
    # Mint/freeze authority: CoinGecko token info does not expose these for
    # Solana, so they stay None (unknown) until a stretch check fills them.
    # Policy caps the tier at ALERT while they are unknown — honest by design.
    diligence["mint_authority_revoked"] = None
    diligence["freeze_authority_revoked"] = None

    mint = summary.get("mint")
    if mint:
        try:
            info = coingecko.token_info(mint, fetcher=fetcher)
            diligence.update(coingecko.token_summary(info))
        except coingecko.CoinGeckoError:
            diligence["token_info_error"] = True
        try:
            holders = coingecko.top_holders(mint, fetcher=fetcher)
            diligence.update(coingecko.top_holder_summary(holders))
        except coingecko.CoinGeckoError:
            pass

    diligence["verdict"] = policy.evaluate(diligence)
    return diligence


def scan(source="trending", limit=config.DEFAULT_LIMIT, fetcher=None):
    """Full scan: discover -> diligence -> score. Returns a report dict."""
    fetch = fetcher
    if source == "new":
        pools = coingecko.new_pools(limit=limit, fetcher=fetch)
    else:
        pools = coingecko.trending_pools(limit=limit, fetcher=fetch)

    results = []
    for pool in pools:
        try:
            results.append(diligence_for_pool(pool, fetcher=fetch))
        except coingecko.CoinGeckoError as e:
            results.append(
                {
                    "pool_address": (pool.get("attributes", {}) or {}).get("address"),
                    "error": str(e),
                    "verdict": {"tier": "UNKNOWN", "score": 0, "reasons": [str(e)]},
                }
            )

    results.sort(
        key=lambda r: (r.get("verdict", {}) or {}).get("score", 0), reverse=True
    )
    tiers = {"AMAN": 0, "ALERT": 0, "HINDARI": 0, "UNKNOWN": 0}
    for r in results:
        tiers[(r.get("verdict", {}) or {}).get("tier", "UNKNOWN")] = (
            tiers.get((r.get("verdict", {}) or {}).get("tier", "UNKNOWN"), 0) + 1
        )

    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "agent": config.AGENT_NAME,
        "network": config.NETWORK,
        "source": source,
        "limit": limit,
        "data_source": "CoinGecko API",
        "attribution": "Data by CoinGecko API",
        "counts": tiers,
        "results": results,
    }


def format_report(report):
    """One readable verdict line per token, best score first."""
    lines = [
        f"{config.AGENT_NAME} — {report['source']} Solana pools "
        f"({report['generated_at']}) — {report['attribution']}",
        f"AMAN {report['counts'].get('AMAN', 0)} · "
        f"ALERT {report['counts'].get('ALERT', 0)} · "
        f"HINDARI {report['counts'].get('HINDARI', 0)}",
        "",
    ]
    for r in report["results"]:
        v = r.get("verdict", {}) or {}
        name = r.get("pool_name") or r.get("mint") or r.get("pool_address") or "?"
        liq = r.get("liquidity_usd")
        liq_s = f"${liq:,.0f}" if liq is not None else "?"
        top10 = r.get("top10_pct")
        top10_s = f"{top10:.1f}%" if top10 is not None else "?"
        holders = r.get("holder_count")
        holders_s = f"{holders:,}" if isinstance(holders, int) else "?"
        lines.append(
            f"[{v.get('tier', '?')}] {v.get('score', '?')}/100 {name} — "
            f"liq {liq_s} · top-10 {top10_s} · holders {holders_s}"
        )
        for reason in v.get("reasons", [])[:4]:
            lines.append(f"    {reason}")
    return "\n".join(lines)


def write_report(report, out_dir):
    """Write the report JSON to a local out dir (never committed)."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "scout-state.json")
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    return path
