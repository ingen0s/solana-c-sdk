# Reddit Gold Market Scraper for MT5

Scrapes Reddit for gold/XAUUSD/macro economic data, categorizes sentiment (bullish/bearish/macro event), and outputs trade signals for MetaTrader 5.

## How It Works

1. **Fetches** posts from 20+ subreddits and 13 search queries using Reddit's `.json` endpoint (no API key needed)
2. **Categorizes** each post against 100+ keywords for bullish/bearish gold sentiment and macro events
3. **Scores** posts by relevance (keyword matches + engagement)
4. **Aggregates** into an overall market bias with confidence percentage
5. **Outputs** a signal file (`data/mt5_signal.json`) that an MT5 EA reads

## Quick Start

```bash
cd reddit-gold-scraper
pip install -r requirements.txt

# Test with one subreddit
python main.py --test

# Run single scrape cycle
python main.py --once

# Run continuous loop (every 10 min)
python main.py
```

## Reddit Feeds (Ranked by Reliability)

| Tier | Subreddits | Why |
|------|-----------|-----|
| 1 | r/Gold, r/Silverbugs, r/WallStreetSilver, r/pmsforsale | Direct gold/precious metals communities |
| 2 | r/economics, r/economy, r/finance, r/wallstreetbets, r/stocks, r/investing | Macro economics & market sentiment |
| 3 | r/Forex, r/commodities, r/Daytrading | XAUUSD trading discussions |
| 4 | r/geopolitics, r/worldnews, r/news | Safe-haven event triggers |
| 5 | r/CryptoCurrency, r/RealEstate | Inflation/rate/DXY correlation signals |

## MT5 Integration

### Option A: File Bridge (Recommended, Cross-Platform)

1. Run the Python scraper on any machine
2. Sync `data/mt5_signal.json` to your MT5 `MQL5/Files/` directory (use symlink, shared folder, or file sync)
3. Attach `mt5_ea/RedditGoldSentiment.mq5` to your XAUUSD chart
4. The EA reads the signal file and displays sentiment on chart

### Option B: Direct MT5 (Windows Only)

If running on the same Windows machine as MT5:
```bash
pip install MetaTrader5
python main.py
```

## Output Files

| File | Description |
|------|-------------|
| `data/mt5_signal.json` | Current signal for MT5 EA (overwritten each cycle) |
| `data/mt5_signal_history.csv` | Historical log of all signals |
| `data/signals.csv` | Individual post signals above relevance threshold |
| `data/categorized.csv` | All categorized posts with keyword matches |
| `data/raw_posts.jsonl` | Raw Reddit post data (JSONL format) |

## Signal Format

`mt5_signal.json` contains:
```json
{
  "symbol": "XAUUSD",
  "overall_bias": "LEAN_BULLISH",
  "confidence": 23.5,
  "bull_pct": 61.8,
  "bear_pct": 38.2,
  "trade_signal": 1,
  "signal_count": 42,
  "top_headlines": [...]
}
```

`trade_signal` values: `+2` strong buy | `+1` lean buy | `0` neutral | `-1` lean sell | `-2` strong sell

## Configuration

Edit `config.py` to:
- Add/remove subreddits and search queries
- Adjust bullish/bearish/macro keywords
- Change scrape interval (default 10 min)
- Set MT5 symbol and magic number
- Adjust relevance score threshold

## Rate Limiting

The scraper uses `old.reddit.com` with a 2-second delay between requests. With ~33 feeds, one full cycle takes ~70 seconds. At 10-minute intervals, this stays well within Reddit's unofficial rate limits. Set a descriptive `USER_AGENT` in `config.py` with your Reddit username.
