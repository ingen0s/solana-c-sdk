#!/usr/bin/env python3
"""
Reddit Gold Market Scraper - Main entry point.

Continuously scrapes Reddit for gold/XAUUSD/macro data,
categorizes sentiment, and outputs signals for MT5 trading.

Usage:
    python main.py              # Run continuous loop
    python main.py --once       # Run single scrape cycle
    python main.py --test       # Test with one subreddit
"""

import sys
import time
import signal
import logging
import argparse
from datetime import datetime, timezone

from config import SCRAPE_INTERVAL_MINUTES
from scraper import run_one_cycle, aggregate_sentiment
from mt5_bridge import write_mt5_signal, try_direct_mt5

log = logging.getLogger(__name__)

_running = True


def handle_shutdown(signum, frame):
    global _running
    log.info("Shutdown signal received. Finishing current cycle...")
    _running = False


def run_loop():
    """Main scrape loop - runs continuously until interrupted."""
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    # Check MT5 direct connection
    mt5_direct = try_direct_mt5()
    if mt5_direct:
        log.info("MT5 direct mode: ON")
    else:
        log.info("MT5 file-bridge mode: signals written to data/mt5_signal.json")

    cycle_count = 0
    while _running:
        cycle_count += 1
        log.info("--- Cycle %d | %s ---", cycle_count,
                 datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))

        try:
            signals = run_one_cycle()
            summary = aggregate_sentiment(signals)

            log.info("Aggregate sentiment: %s (confidence: %.1f%%)",
                     summary["overall_bias"], summary.get("confidence", 0))

            # Write signal file for MT5 EA
            write_mt5_signal(summary, signals)

            # Print readable summary
            print_summary(summary, signals)

        except Exception as exc:
            log.error("Cycle %d failed: %s", cycle_count, exc, exc_info=True)

        if not _running:
            break

        log.info("Next cycle in %d minutes. Press Ctrl+C to stop.",
                 SCRAPE_INTERVAL_MINUTES)
        # Sleep in small increments so we can catch shutdown signals
        for _ in range(SCRAPE_INTERVAL_MINUTES * 60):
            if not _running:
                break
            time.sleep(1)

    log.info("Scraper stopped after %d cycles.", cycle_count)


def run_once():
    """Run a single scrape cycle and exit."""
    signals = run_one_cycle()
    summary = aggregate_sentiment(signals)
    write_mt5_signal(summary, signals)
    print_summary(summary, signals)
    return summary


def run_test():
    """Quick test - fetch from one subreddit only."""
    from scraper import fetch_subreddit, categorize_post

    log.info("=== TEST MODE: Fetching r/Gold/new ===")
    posts = fetch_subreddit("Gold", sort="new", limit=10)
    log.info("Fetched %d posts from r/Gold", len(posts))

    for p in posts:
        cat = categorize_post(p)
        if cat["relevance"] > 0:
            log.info("  [%s] rel=%d | %s", cat["bias"], cat["relevance"], cat["title"][:80])
        else:
            log.info("  [--] %s", cat["title"][:80])

    log.info("=== Test complete ===")


def print_summary(summary, signals):
    """Print a human-readable summary to console."""
    print("\n" + "=" * 60)
    print(f"  GOLD SENTIMENT SUMMARY  |  {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)
    print(f"  Overall Bias:  {summary['overall_bias']}")
    print(f"  Confidence:    {summary.get('confidence', 0):.1f}%")
    print(f"  Bull/Bear:     {summary.get('bull_pct', 0):.1f}% / {summary.get('bear_pct', 0):.1f}%")
    print(f"  Signal Count:  {summary.get('signal_count', 0)}")
    print("-" * 60)

    if signals:
        bull = [s for s in signals if s["bias"] == "BULLISH"]
        bear = [s for s in signals if s["bias"] == "BEARISH"]
        macro = [s for s in signals if s["bias"] == "MACRO_EVENT"]

        if bull:
            print(f"\n  BULLISH signals ({len(bull)}):")
            for s in bull[:5]:
                print(f"    [{s['relevance']}] r/{s['subreddit']}: {s['headline'][:70]}")

        if bear:
            print(f"\n  BEARISH signals ({len(bear)}):")
            for s in bear[:5]:
                print(f"    [{s['relevance']}] r/{s['subreddit']}: {s['headline'][:70]}")

        if macro:
            print(f"\n  MACRO events ({len(macro)}):")
            for s in macro[:5]:
                print(f"    [{s['relevance']}] r/{s['subreddit']}: {s['headline'][:70]}")

    print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Reddit Gold Market Scraper for MT5")
    parser.add_argument("--once", action="store_true", help="Run single cycle and exit")
    parser.add_argument("--test", action="store_true", help="Test mode (one subreddit)")
    args = parser.parse_args()

    if args.test:
        run_test()
    elif args.once:
        run_once()
    else:
        run_loop()


if __name__ == "__main__":
    main()
