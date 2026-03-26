"""
MT5 Bridge - Reads Reddit sentiment signals and provides trade context to MetaTrader 5.

Two modes of operation:
  1. Direct MT5 (Windows only) - Uses the MetaTrader5 Python package
  2. File-based bridge - Writes signal files that an MT5 EA can read

The file-based bridge works cross-platform: this scraper runs anywhere (Linux/Mac/Windows)
and drops signal files into a shared folder that your MT5 EA polls.
"""

import os
import csv
import json
import logging
from datetime import datetime, timezone

from config import MT5_SYMBOL, MT5_MAGIC_NUMBER, OUTPUT_DIR

log = logging.getLogger(__name__)

# Signal file that an MT5 EA can read
MT5_SIGNAL_FILE = os.path.join(OUTPUT_DIR, "mt5_signal.json")
MT5_SIGNAL_HISTORY = os.path.join(OUTPUT_DIR, "mt5_signal_history.csv")


def write_mt5_signal(sentiment_summary, signals):
    """
    Write a signal file for MT5 EA consumption.

    The EA should poll this file and read the JSON to decide trade actions.
    File format is kept simple for easy MQL5 parsing.
    """
    # Build top headlines for context
    top_headlines = []
    for s in signals[:10]:
        top_headlines.append({
            "bias": s["bias"],
            "relevance": s["relevance"],
            "headline": s["headline"],
            "subreddit": s["subreddit"],
        })

    signal_data = {
        "symbol": MT5_SYMBOL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "overall_bias": sentiment_summary.get("overall_bias", "NO_DATA"),
        "confidence": sentiment_summary.get("confidence", 0),
        "bull_pct": sentiment_summary.get("bull_pct", 0),
        "bear_pct": sentiment_summary.get("bear_pct", 0),
        "signal_count": sentiment_summary.get("signal_count", 0),
        "magic_number": MT5_MAGIC_NUMBER,
        "top_headlines": top_headlines,
        # Simple numeric signal for EA: +1 buy bias, -1 sell bias, 0 neutral
        "trade_signal": _compute_trade_signal(sentiment_summary),
    }

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(MT5_SIGNAL_FILE, "w", encoding="utf-8") as f:
        json.dump(signal_data, f, indent=2)

    log.info("MT5 signal written: %s (bias=%s, confidence=%.1f, signal=%d)",
             MT5_SIGNAL_FILE,
             signal_data["overall_bias"],
             signal_data["confidence"],
             signal_data["trade_signal"])

    _append_signal_history(signal_data)
    return signal_data


def _compute_trade_signal(summary):
    """
    Convert sentiment summary to a simple integer signal.
      +2 = strong buy bias
      +1 = lean buy bias
       0 = neutral / mixed / no data
      -1 = lean sell bias
      -2 = strong sell bias
    """
    bias = summary.get("overall_bias", "NO_DATA")
    mapping = {
        "STRONG_BULLISH": 2,
        "LEAN_BULLISH": 1,
        "MIXED": 0,
        "NEUTRAL": 0,
        "NO_DATA": 0,
        "LEAN_BEARISH": -1,
        "STRONG_BEARISH": -2,
    }
    return mapping.get(bias, 0)


def _append_signal_history(signal_data):
    """Keep a CSV log of all signals sent to MT5."""
    fieldnames = [
        "timestamp", "symbol", "overall_bias", "confidence",
        "bull_pct", "bear_pct", "signal_count", "trade_signal",
    ]
    write_header = not os.path.exists(MT5_SIGNAL_HISTORY)
    with open(MT5_SIGNAL_HISTORY, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        writer.writerow(signal_data)


# ---------------------------------------------------------------------------
# Direct MT5 integration (Windows only, optional)
# ---------------------------------------------------------------------------

def try_direct_mt5():
    """
    Attempt to connect to MT5 directly.
    Returns True if MetaTrader5 package is available and connected.
    """
    try:
        import MetaTrader5 as mt5
        if not mt5.initialize():
            log.warning("MT5 initialize() failed: %s", mt5.last_error())
            return False
        info = mt5.terminal_info()
        log.info("Connected to MT5: %s (build %d)", info.name, info.build)
        return True
    except ImportError:
        log.info("MetaTrader5 package not installed (expected on Linux/Mac). Using file-based bridge.")
        return False
    except Exception as exc:
        log.warning("MT5 connection error: %s", exc)
        return False


def get_mt5_price():
    """Get current XAUUSD price from MT5 (if connected)."""
    try:
        import MetaTrader5 as mt5
        tick = mt5.symbol_info_tick(MT5_SYMBOL)
        if tick:
            return {"bid": tick.bid, "ask": tick.ask, "time": tick.time}
    except Exception:
        pass
    return None
