"""Solana Long-Tail Scout — orchestrator (read-only by default).

Modes:
  check    Discover + diligence + score + report. No signing, no orders,
           no deposits. This is the default and the only mode for now.

The scout never trades. A token that scores HINDARI is a report line,
not an action. State is written to <out-dir>/scout-state.json
(local only, never committed).
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scout import coingecko, config, monitor  # noqa: E402


def main():
    ap = argparse.ArgumentParser(
        description="Solana Long-Tail Scout (CoinGecko Onchain API, alert-only)."
    )
    ap.add_argument("--mode", choices=["check"], default="check")
    ap.add_argument(
        "--source", choices=["trending", "new"], default="trending",
        help="Pool discovery source (default: trending).",
    )
    ap.add_argument("--limit", type=int, default=config.DEFAULT_LIMIT)
    ap.add_argument("--out-dir", default="scout-state")
    args = ap.parse_args()

    print(f"{config.AGENT_NAME} — mode {args.mode} — source {args.source}")
    try:
        report = monitor.scan(source=args.source, limit=args.limit)
    except coingecko.CoinGeckoError as e:
        print(f"STOPPED: {e}")
        return 1

    print(monitor.format_report(report))
    path = monitor.write_report(report, args.out_dir)
    print(f"\nReport written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
