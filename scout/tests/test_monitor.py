"""Tests for the monitor pipeline (mocked fetcher, no network)."""

import json
import os
import tempfile
import unittest

from scout import monitor
from scout.tests.test_coingecko import (
    TOKEN_INFO_FIXTURE,
    TOP_HOLDERS_FIXTURE,
    fixture_fetcher,
)


def diligence_fetcher(path, params=None):
    # Same fixtures as the client tests; top-holders/info keyed by path.
    return fixture_fetcher(path, params)


class MonitorTest(unittest.TestCase):
    def test_scan_returns_sorted_scored_report(self):
        report = monitor.scan(source="trending", limit=10, fetcher=diligence_fetcher)
        self.assertEqual(report["source"], "trending")
        self.assertEqual(len(report["results"]), 1)
        r = report["results"][0]
        self.assertEqual(r["mint"], "TestMint111111111111111111111111111111111")
        self.assertEqual(r["holder_count"], 1234)
        self.assertAlmostEqual(r["top10_pct"], 18.5)
        # Authorities unknown -> capped at ALERT even with a good score.
        self.assertEqual(r["verdict"]["tier"], "ALERT")
        self.assertEqual(report["counts"]["ALERT"], 1)

    def test_pool_age_hours_parses_iso(self):
        age = monitor.pool_age_hours("2026-12-07T10:00:00Z")
        self.assertIsNotNone(age)
        self.assertGreater(age, 1)
        self.assertLess(age, 72)
        self.assertIsNone(monitor.pool_age_hours("not-a-date"))
        self.assertIsNone(monitor.pool_age_hours(None))

    def test_format_report_is_readable(self):
        report = monitor.scan(source="trending", limit=10, fetcher=diligence_fetcher)
        text = monitor.format_report(report)
        self.assertIn("TEST / SOL", text)
        self.assertIn("ALERT", text)
        self.assertIn("CoinGecko", text)

    def test_write_report_round_trips(self):
        report = monitor.scan(source="trending", limit=10, fetcher=diligence_fetcher)
        with tempfile.TemporaryDirectory() as d:
            path = monitor.write_report(report, d)
            with open(path) as f:
                back = json.load(f)
            self.assertEqual(back["results"][0]["mint"], report["results"][0]["mint"])
            self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
