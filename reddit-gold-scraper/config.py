"""
Configuration for Reddit Gold Market Scraper.
Edit these values to match your setup.
"""

# --- Reddit Settings ---
USER_AGENT = "gold-market-scraper/1.0 (by u/YOUR_USERNAME)"

# Subreddits ranked by reliability for XAUUSD / gold / macro data.
# Each entry: (subreddit, sort, time_filter, description)
SUBREDDIT_FEEDS = [
    # Tier 1 - Primary gold/precious metals communities
    ("Gold", "new", None, "Dedicated gold subreddit - prices, news, stacking"),
    ("Gold", "hot", None, "Gold hot posts - trending discussions"),
    ("Silverbugs", "new", None, "Precious metals community - gold & silver"),
    ("WallStreetSilver", "new", None, "Precious metals with macro focus"),
    ("pmsforsale", "new", None, "Physical metal sales - real-time price sentiment"),

    # Tier 2 - Macro economics & markets (affects gold price)
    ("economics", "hot", None, "Academic/serious macro economics"),
    ("economy", "new", None, "General economy news"),
    ("finance", "hot", None, "Finance discussions"),
    ("wallstreetbets", "new", None, "Retail sentiment - contrarian indicator"),
    ("stocks", "new", None, "Stock market news - risk-on/off signals"),
    ("investing", "hot", None, "Long-term investing discussions"),

    # Tier 3 - Forex & commodities trading
    ("Forex", "new", None, "Forex trading - XAUUSD direct discussion"),
    ("Forex", "hot", None, "Forex hot - trending pairs/analysis"),
    ("commodities", "new", None, "Commodities trading discussions"),
    ("Daytrading", "new", None, "Day trading - short-term signals"),

    # Tier 4 - Geopolitics & news (gold safe-haven triggers)
    ("geopolitics", "hot", None, "Geopolitical events - safe haven triggers"),
    ("worldnews", "hot", None, "World news - macro event triggers"),
    ("news", "hot", None, "US news - policy & economic events"),

    # Tier 5 - Central banking & monetary policy
    ("CryptoCurrency", "new", None, "Crypto - digital gold narrative, DXY correlation"),
    ("RealEstate", "hot", None, "Real estate - inflation/rate signals"),
]

# Search queries to run across Reddit for gold-specific content
SEARCH_QUERIES = [
    "XAUUSD",
    "gold price",
    "gold forecast",
    "fed interest rate gold",
    "inflation gold",
    "dollar index gold",
    "treasury yields gold",
    "central bank gold reserves",
    "gold technical analysis",
    "gold support resistance",
    "CPI gold",
    "NFP gold",
    "FOMC gold",
]

# --- Categorization Keywords ---
# Posts are scored and categorized based on keyword matches.

BULLISH_GOLD_KEYWORDS = [
    "gold rally", "gold bull", "gold breakout", "buy gold", "long gold",
    "inflation rising", "inflation hot", "cpi higher", "cpi hot",
    "dollar weak", "dxy falling", "dollar crash", "usd decline",
    "fed dovish", "rate cut", "fed pivot", "fed pause",
    "war", "conflict", "geopolitical risk", "sanctions", "tension",
    "recession", "economic slowdown", "soft landing failed",
    "debt ceiling", "fiscal deficit", "national debt",
    "central bank buying gold", "gold reserves", "de-dollarization",
    "safe haven", "flight to safety", "risk off",
    "gold all time high", "gold ath", "gold new high",
    "stagflation", "yield curve inversion",
    "bank failure", "banking crisis", "credit crisis",
    "supply shortage gold", "gold demand",
]

BEARISH_GOLD_KEYWORDS = [
    "gold crash", "gold bear", "sell gold", "short gold", "gold drop",
    "gold breakdown", "gold support broken",
    "inflation cooling", "cpi lower", "cpi miss", "deflation",
    "dollar strong", "dxy rising", "dollar rally", "usd surge",
    "fed hawkish", "rate hike", "rates higher longer",
    "risk on", "stocks rally", "equity bull", "market euphoria",
    "gold bubble", "gold overvalued", "gold overbought",
    "real yields rising", "treasury yields up",
    "crypto rally bitcoin", "bitcoin gold ratio",
    "profit taking gold", "gold liquidation",
    "strong jobs", "nfp beat", "unemployment low",
    "gold etf outflows",
]

MACRO_EVENT_KEYWORDS = [
    "fomc", "fed meeting", "federal reserve", "powell",
    "cpi report", "cpi data", "inflation report", "pce",
    "nfp", "non-farm payroll", "jobs report", "unemployment",
    "gdp", "gdp report", "economic growth",
    "pmi", "ism manufacturing", "ism services",
    "retail sales", "consumer spending",
    "treasury auction", "bond auction",
    "ecb", "boe", "boj", "pboc",
    "opec", "oil price",
    "trade war", "tariff",
    "debt ceiling", "government shutdown",
]

# --- Scoring ---
# Minimum score threshold for a post to be stored/alerted
MIN_RELEVANCE_SCORE = 2

# --- Scraper Timing ---
SCRAPE_INTERVAL_MINUTES = 10  # How often to scrape all feeds
POSTS_PER_FEED = 25           # Number of posts to fetch per feed (max 100)
REQUEST_DELAY_SECONDS = 2.0   # Delay between Reddit requests (respect rate limits)

# --- MT5 Settings ---
MT5_SYMBOL = "XAUUSD"
MT5_TIMEFRAME = "H1"  # For context when logging signals
MT5_MAGIC_NUMBER = 234000  # Unique ID for EA orders

# --- Output ---
OUTPUT_DIR = "data"
SIGNAL_LOG = "data/signals.csv"
RAW_POSTS_LOG = "data/raw_posts.jsonl"
CATEGORIZED_LOG = "data/categorized.csv"
