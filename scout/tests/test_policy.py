"""Tests for the risk policy engine (pure functions, no network)."""

import unittest

from scout import policy


def good_token():
    return {
        "liquidity_usd": 250_000,
        "volume_24h_usd": 400_000,
        "price_change_24h_pct": 12.0,
        "pool_age_hours": 72.0,
        "holder_count": 3_400,
        "top10_pct": 18.0,
        "top1_pct": 4.0,
        "fdv_usd": 2_000_000,
        "mint_authority_revoked": True,
        "freeze_authority_revoked": True,
    }


class PolicyTest(unittest.TestCase):
    def test_good_token_is_aman(self):
        v = policy.evaluate(good_token())
        self.assertEqual(v["tier"], "AMAN")
        self.assertGreaterEqual(v["score"], 70)

    def test_thin_liquidity_is_hindari_by_hard_rule(self):
        d = good_token()
        d["liquidity_usd"] = 2_000
        v = policy.evaluate(d)
        self.assertEqual(v["tier"], "HINDARI")
        self.assertIsNotNone(v["hard_rule"])

    def test_concentrated_top10_is_hindari_by_hard_rule(self):
        d = good_token()
        d["top10_pct"] = 68.0
        v = policy.evaluate(d)
        self.assertEqual(v["tier"], "HINDARI")
        self.assertIsNotNone(v["hard_rule"])

    def test_unknown_authority_caps_at_alert(self):
        d = good_token()
        d["mint_authority_revoked"] = None
        d["freeze_authority_revoked"] = None
        v = policy.evaluate(d)
        self.assertEqual(v["tier"], "ALERT")
        self.assertGreaterEqual(v["score"], 70)  # score is fine, cap is the tier

    def test_active_mint_authority_is_penalised(self):
        d = good_token()
        d["mint_authority_revoked"] = False
        v = policy.evaluate(d)
        self.assertIn("mint authority", " ".join(v["reasons"]).lower())
        self.assertLess(v["score"], policy.evaluate(good_token())["score"])

    def test_missing_data_is_penalised_not_assumed_safe(self):
        d = {
            "liquidity_usd": None,
            "volume_24h_usd": None,
            "price_change_24h_pct": None,
            "pool_age_hours": None,
            "holder_count": None,
            "top10_pct": None,
            "top1_pct": None,
            "fdv_usd": None,
            "mint_authority_revoked": None,
            "freeze_authority_revoked": None,
        }
        v = policy.evaluate(d)
        self.assertNotEqual(v["tier"], "AMAN")
        self.assertLess(v["score"], 100)

    def test_mid_token_is_alert(self):
        d = good_token()
        d["top10_pct"] = 55.0  # -25
        d["holder_count"] = 120  # -8  -> score 67
        v = policy.evaluate(d)
        self.assertEqual(v["tier"], "ALERT")
        self.assertEqual(v["score"], 67)


if __name__ == "__main__":
    unittest.main()
