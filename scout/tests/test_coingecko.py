"""Tests for the CoinGecko client parsing (mocked fetcher, no network).

Fixtures mirror the real JSON:API shapes from CoinGecko docs:
- trending pools: {"data": [{"id", "type", "attributes": {...},
  "relationships": {"base_token": {"data": {"id": "solana_<mint>"}}}}]}
- token info: {"data": {"attributes": {"holders": {"count",
  "distribution_percentage": {"top_10": "12.34"}}}}}
- top holders: {"data": {"attributes": {"holders": [{"percentage": "8.1"}]}}}
"""

import unittest

from scout import coingecko

POOL_FIXTURE = {
    "data": [
        {
            "id": "solana_9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
            "type": "pool",
            "attributes": {
                "name": "TEST / SOL",
                "address": "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
                "reserve_in_usd": "123456.78",
                "pool_created_at": "2026-12-07T10:00:00Z",
                "volume_usd": {"h24": "98765.43"},
                "price_change_percentage": {"h24": "24.5"},
                "fdv_usd": "1500000",
                "market_cap_usd": "1400000",
            },
            "relationships": {
                "base_token": {
                    "data": {"id": "solana_TestMint111111111111111111111111111111111", "type": "token"}
                }
            },
        }
    ]
}

TOKEN_INFO_FIXTURE = {
    "data": {
        "id": "solana_TestMint111111111111111111111111111111111",
        "type": "token_info",
        "attributes": {
            "name": "Test Token",
            "symbol": "TEST",
            "holders": {
                "count": 1234,
                "distribution_percentage": {"top_10": "18.5"},
                "last_updated": "2026-12-08T00:00:00Z",
            },
        },
    }
}

TOP_HOLDERS_FIXTURE = {
    "data": {
        "id": "solana_TestMint111111111111111111111111111111111",
        "type": "top_holders",
        "attributes": {
            "holders": [
                {"address": "AAA", "percentage": "9.2"},
                {"address": "BBB", "percentage": "4.1"},
            ],
            "last_updated_at": "2026-12-08T00:00:00Z",
        },
    }
}


def fixture_fetcher(path, params=None):
    if "trending_pools" in path:
        return POOL_FIXTURE
    if "top_holders" in path:
        return TOP_HOLDERS_FIXTURE
    if "/info" in path:
        return TOKEN_INFO_FIXTURE
    raise AssertionError(f"unexpected path {path}")


class ClientTest(unittest.TestCase):
    def test_trending_pools_parses(self):
        pools = coingecko.trending_pools(limit=10, fetcher=fixture_fetcher)
        self.assertEqual(len(pools), 1)
        self.assertEqual(
            pools[0]["attributes"]["address"],
            "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
        )

    def test_pool_summary_extracts_mint_and_numbers(self):
        s = coingecko.pool_summary(POOL_FIXTURE["data"][0])
        self.assertEqual(s["mint"], "TestMint111111111111111111111111111111111")
        self.assertAlmostEqual(s["liquidity_usd"], 123456.78)
        self.assertAlmostEqual(s["volume_24h_usd"], 98765.43)
        self.assertAlmostEqual(s["price_change_24h_pct"], 24.5)
        self.assertAlmostEqual(s["fdv_usd"], 1_500_000)

    def test_token_summary_extracts_holders(self):
        s = coingecko.token_summary(TOKEN_INFO_FIXTURE["data"])
        self.assertEqual(s["holder_count"], 1234)
        self.assertAlmostEqual(s["top10_pct"], 18.5)
        self.assertEqual(s["symbol"], "TEST")

    def test_top_holder_summary_takes_max(self):
        s = coingecko.top_holder_summary(
            TOP_HOLDERS_FIXTURE["data"]["attributes"]["holders"]
        )
        self.assertAlmostEqual(s["top1_pct"], 9.2)
        self.assertEqual(s["top_holders_n"], 2)

    def test_missing_key_raises_plain_error(self):
        import os

        os.environ.pop("COINGECKO_API_KEY", None)
        with self.assertRaises(coingecko.CoinGeckoError) as ctx:
            coingecko._http_get("/networks/solana/trending_pools")
        self.assertIn("COINGECKO_API_KEY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
