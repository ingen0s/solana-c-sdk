"""
Reddit Gold Market Scraper
Fetches posts from gold/macro subreddits using the .json trick,
categorizes sentiment, and logs signals for MT5 trading.
"""

import os
import re
import csv
import json
import time
import logging
from datetime import datetime, timezone

import requests

from config import (
    USER_AGENT, SUBREDDIT_FEEDS, SEARCH_QUERIES,
    BULLISH_GOLD_KEYWORDS, BEARISH_GOLD_KEYWORDS, MACRO_EVENT_KEYWORDS,
    MIN_RELEVANCE_SCORE, POSTS_PER_FEED, REQUEST_DELAY_SECONDS,
    OUTPUT_DIR, SIGNAL_LOG, RAW_POSTS_LOG, CATEGORIZED_LOG,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": USER_AGENT})


# ---------------------------------------------------------------------------
# Reddit fetching
# ---------------------------------------------------------------------------

def fetch_reddit_json(url, params=None, retries=3):
    """Fetch a Reddit .json endpoint with retry + backoff."""
    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=15)
            if resp.status_code == 429:
                wait = 2 ** (attempt + 1)
                log.warning("Rate limited (429). Waiting %ds ...", wait)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            log.error("Request failed (%s): %s", url, exc)
            if attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
    return None


def fetch_subreddit(subreddit, sort="hot", time_filter=None, limit=25):
    """Fetch posts from a subreddit using old.reddit.com .json trick."""
    url = f"https://old.reddit.com/r/{subreddit}/{sort}.json"
    params = {"limit": limit, "raw_json": 1}
    if time_filter and sort in ("top", "controversial"):
        params["t"] = time_filter
    data = fetch_reddit_json(url, params)
    if not data:
        return []
    return _extract_posts(data, source=f"r/{subreddit}/{sort}")


def fetch_search(query, sort="relevance", time_filter="day", limit=25):
    """Search Reddit globally for a query."""
    url = "https://old.reddit.com/search.json"
    params = {
        "q": query,
        "sort": sort,
        "t": time_filter,
        "limit": limit,
        "raw_json": 1,
    }
    data = fetch_reddit_json(url, params)
    if not data:
        return []
    return _extract_posts(data, source=f"search:{query}")


def _extract_posts(json_data, source="unknown"):
    """Pull post data out of Reddit's Listing wrapper."""
    posts = []
    try:
        children = json_data["data"]["children"]
    except (KeyError, TypeError):
        log.warning("Unexpected JSON structure from %s", source)
        return posts

    for child in children:
        if child.get("kind") != "t3":
            continue
        d = child["data"]
        posts.append({
            "id": d.get("id", ""),
            "title": d.get("title", ""),
            "selftext": d.get("selftext", ""),
            "url": d.get("url", ""),
            "permalink": "https://reddit.com" + d.get("permalink", ""),
            "score": d.get("score", 0),
            "upvote_ratio": d.get("upvote_ratio", 0),
            "num_comments": d.get("num_comments", 0),
            "author": d.get("author", ""),
            "subreddit": d.get("subreddit", ""),
            "created_utc": d.get("created_utc", 0),
            "link_flair_text": d.get("link_flair_text", ""),
            "source_feed": source,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        })
    return posts


# ---------------------------------------------------------------------------
# Categorization & scoring
# ---------------------------------------------------------------------------

def categorize_post(post):
    """Score and categorize a single post for gold-trading relevance."""
    text = (post["title"] + " " + post["selftext"]).lower()

    bull_hits = [kw for kw in BULLISH_GOLD_KEYWORDS if kw in text]
    bear_hits = [kw for kw in BEARISH_GOLD_KEYWORDS if kw in text]
    macro_hits = [kw for kw in MACRO_EVENT_KEYWORDS if kw in text]

    bull_score = len(bull_hits)
    bear_score = len(bear_hits)
    macro_score = len(macro_hits)

    # Engagement bonus: high-score posts get extra weight
    engagement = post["score"]
    if engagement > 500:
        engagement_bonus = 3
    elif engagement > 100:
        engagement_bonus = 2
    elif engagement > 20:
        engagement_bonus = 1
    else:
        engagement_bonus = 0

    relevance = bull_score + bear_score + macro_score + engagement_bonus

    # Net sentiment: positive = bullish gold, negative = bearish gold
    net_sentiment = bull_score - bear_score

    if net_sentiment > 0:
        bias = "BULLISH"
    elif net_sentiment < 0:
        bias = "BEARISH"
    elif macro_score > 0:
        bias = "MACRO_EVENT"
    else:
        bias = "NEUTRAL"

    return {
        **post,
        "bull_score": bull_score,
        "bear_score": bear_score,
        "macro_score": macro_score,
        "engagement_bonus": engagement_bonus,
        "relevance": relevance,
        "net_sentiment": net_sentiment,
        "bias": bias,
        "bull_keywords": bull_hits,
        "bear_keywords": bear_hits,
        "macro_keywords": macro_hits,
    }


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

_seen_ids = set()


def deduplicate(posts):
    """Remove posts we've already processed (by Reddit post id)."""
    unique = []
    for p in posts:
        if p["id"] not in _seen_ids:
            _seen_ids.add(p["id"])
            unique.append(p)
    return unique


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def append_raw(posts):
    """Append raw post JSON to a JSONL file."""
    with open(RAW_POSTS_LOG, "a", encoding="utf-8") as f:
        for p in posts:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")


def append_categorized(categorized):
    """Append categorized rows to CSV."""
    fieldnames = [
        "fetched_at", "bias", "relevance", "net_sentiment",
        "bull_score", "bear_score", "macro_score", "engagement_bonus",
        "title", "subreddit", "score", "num_comments", "permalink",
        "bull_keywords", "bear_keywords", "macro_keywords", "source_feed",
    ]
    write_header = not os.path.exists(CATEGORIZED_LOG)
    with open(CATEGORIZED_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        for row in categorized:
            row_copy = dict(row)
            # Flatten keyword lists for CSV
            for k in ("bull_keywords", "bear_keywords", "macro_keywords"):
                row_copy[k] = "; ".join(row_copy.get(k, []))
            writer.writerow(row_copy)


def append_signals(signals):
    """Append trade-relevant signals to CSV."""
    fieldnames = [
        "timestamp", "bias", "relevance", "net_sentiment",
        "headline", "subreddit", "permalink",
    ]
    write_header = not os.path.exists(SIGNAL_LOG)
    with open(SIGNAL_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        for s in signals:
            writer.writerow(s)


# ---------------------------------------------------------------------------
# Main scrape cycle
# ---------------------------------------------------------------------------

def run_one_cycle():
    """Execute one full scrape cycle across all feeds and searches."""
    log.info("=== Starting scrape cycle ===")
    all_posts = []

    # 1) Fetch subreddit feeds
    for sub, sort, time_filter, desc in SUBREDDIT_FEEDS:
        log.info("Fetching r/%s/%s  (%s)", sub, sort, desc)
        posts = fetch_subreddit(sub, sort=sort, time_filter=time_filter, limit=POSTS_PER_FEED)
        log.info("  -> %d posts", len(posts))
        all_posts.extend(posts)
        time.sleep(REQUEST_DELAY_SECONDS)

    # 2) Fetch search queries
    for query in SEARCH_QUERIES:
        log.info("Searching: %s", query)
        posts = fetch_search(query, sort="new", time_filter="day", limit=POSTS_PER_FEED)
        log.info("  -> %d posts", len(posts))
        all_posts.extend(posts)
        time.sleep(REQUEST_DELAY_SECONDS)

    # 3) Deduplicate
    unique_posts = deduplicate(all_posts)
    log.info("Total fetched: %d | After dedup: %d", len(all_posts), len(unique_posts))

    if not unique_posts:
        log.info("No new posts this cycle.")
        return []

    # 4) Categorize
    categorized = [categorize_post(p) for p in unique_posts]

    # 5) Filter by relevance
    relevant = [c for c in categorized if c["relevance"] >= MIN_RELEVANCE_SCORE]
    relevant.sort(key=lambda x: x["relevance"], reverse=True)
    log.info("Relevant posts (score >= %d): %d", MIN_RELEVANCE_SCORE, len(relevant))

    # 6) Persist
    ensure_output_dir()
    append_raw(unique_posts)
    append_categorized(relevant)

    # 7) Build signals
    signals = []
    for r in relevant:
        sig = {
            "timestamp": r["fetched_at"],
            "bias": r["bias"],
            "relevance": r["relevance"],
            "net_sentiment": r["net_sentiment"],
            "headline": r["title"][:200],
            "subreddit": r["subreddit"],
            "permalink": r["permalink"],
        }
        signals.append(sig)

    if signals:
        append_signals(signals)

    # 8) Summary
    bull_count = sum(1 for r in relevant if r["bias"] == "BULLISH")
    bear_count = sum(1 for r in relevant if r["bias"] == "BEARISH")
    macro_count = sum(1 for r in relevant if r["bias"] == "MACRO_EVENT")
    log.info("Signals: %d BULLISH | %d BEARISH | %d MACRO_EVENT",
             bull_count, bear_count, macro_count)

    if relevant:
        log.info("Top 5 posts by relevance:")
        for r in relevant[:5]:
            log.info("  [%s] (score=%d rel=%d) %s — r/%s",
                     r["bias"], r["score"], r["relevance"],
                     r["title"][:80], r["subreddit"])

    return signals


def aggregate_sentiment(signals):
    """Aggregate signals into an overall market bias summary."""
    if not signals:
        return {"overall_bias": "NO_DATA", "confidence": 0}

    total_bull = sum(s["net_sentiment"] for s in signals if s["net_sentiment"] > 0)
    total_bear = abs(sum(s["net_sentiment"] for s in signals if s["net_sentiment"] < 0))
    total = total_bull + total_bear

    if total == 0:
        return {"overall_bias": "NEUTRAL", "confidence": 0, "details": "Only macro events, no directional bias"}

    bull_pct = total_bull / total * 100
    bear_pct = total_bear / total * 100

    if bull_pct > 65:
        bias = "STRONG_BULLISH"
    elif bull_pct > 55:
        bias = "LEAN_BULLISH"
    elif bear_pct > 65:
        bias = "STRONG_BEARISH"
    elif bear_pct > 55:
        bias = "LEAN_BEARISH"
    else:
        bias = "MIXED"

    return {
        "overall_bias": bias,
        "bull_pct": round(bull_pct, 1),
        "bear_pct": round(bear_pct, 1),
        "signal_count": len(signals),
        "confidence": round(abs(bull_pct - bear_pct), 1),
    }
