"""
Test News Fetcher
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
"""

from data_collection.news_fetcher import NewsFetcher
from utils.logger import setup_logging

setup_logging()

fetcher = NewsFetcher()

print("\n" + "="*80)
print("TESTING NEWS FETCHER WITH RSS FEEDS")
print("="*80 + "\n")

# Test Bitcoin news
news = fetcher.fetch_news(currencies=['BTC'], hours_back=72)

print(f"\nFetched {len(news)} news items for Bitcoin\n")

if news:
    print("Sample news:")
    for i, item in enumerate(news[:5], 1):
        print(f"{i}. [{item['source']}] {item['title'][:80]}")
        print(f"   Published: {item['published_at']}")
else:
    print("No news items found")

print("\n" + "="*80)
