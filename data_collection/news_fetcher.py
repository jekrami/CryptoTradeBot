"""
News Data Fetcher
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Fetches and processes cryptocurrency news from CryptoPanic RSS feed.
"""

import requests
import feedparser
from typing import List, Dict, Any
from datetime import datetime, timedelta
from urllib.parse import urlencode
from utils.logger import get_logger
from config.settings import get_settings


class NewsFetcher:
    """Fetches cryptocurrency news from CryptoPanic"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.base_url = "https://cryptopanic.com/api/v1/posts/"
        
        self.logger.info("NewsFetcher initialized")
    
    def fetch_news(
        self, 
        currencies: List[str] = None,
        hours_back: int = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch news from public RSS feeds (no API required)
        
        Args:
            currencies: List of currency symbols (e.g., ['BTC', 'ETH'])
            hours_back: How many hours back to fetch news
        
        Returns:
            List of news items with title, source, url, published_at, etc.
        """
        if hours_back is None:
            hours_back = self.settings.news_lookback_hours
        
        self.logger.info(f"Fetching news from RSS feeds (last {hours_back} hours)")
        if currencies:
            self.logger.info(f"Filtering for currencies: {currencies}")
        
        # Go directly to RSS feeds (faster, free, more reliable)
        return self._fetch_from_rss(currencies, hours_back)
    
    def _fetch_from_rss(
        self, 
        currencies: List[str] = None,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Fallback: Fetch news from public RSS feeds
        
        Args:
            currencies: List of currency symbols
            hours_back: How many hours back to fetch
        
        Returns:
            List of news items
        """
        self.logger.info("Fetching from public RSS feeds...")
        
        # Use RSS feeds from configuration
        rss_feeds = self.settings.get_rss_feeds_list()
        
        if not rss_feeds:
            self.logger.warning("No RSS feeds configured")
            return []
        
        self.logger.debug(f"Using {len(rss_feeds)} configured RSS feeds")
        
        all_news_items = []
        
        for rss_url in rss_feeds:
            try:
                self.logger.debug(f"Trying RSS feed: {rss_url}")
                
                # Parse RSS feed with timeout
                feed = feedparser.parse(rss_url)
                
                if not feed.entries:
                    self.logger.debug(f"No entries in feed: {rss_url}")
                    continue
                
                cutoff_time = datetime.now() - timedelta(hours=hours_back)
                
                for entry in feed.entries[:20]:  # Limit to 20 most recent per feed
                    # Parse published date
                    published_at = datetime.now()
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        try:
                            published_at = datetime(*entry.published_parsed[:6])
                        except:
                            pass
                    elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                        try:
                            published_at = datetime(*entry.updated_parsed[:6])
                        except:
                            pass
                    
                    # Filter by time
                    if published_at < cutoff_time:
                        continue
                    
                    # Filter by currency if specified
                    title_lower = entry.title.lower()
                    if currencies:
                        # Check if any of the currencies are mentioned in the title
                        matches_currency = any(
                            curr.lower() in title_lower or 
                            self._get_full_name(curr).lower() in title_lower
                            for curr in currencies
                        )
                        if not matches_currency:
                            continue
                    
                    # Extract source from feed title or link
                    source = feed.feed.get('title', 'Unknown')
                    if 'cointelegraph' in rss_url:
                        source = 'Cointelegraph'
                    elif 'coindesk' in rss_url:
                        source = 'CoinDesk'
                    elif 'cryptoslate' in rss_url:
                        source = 'CryptoSlate'
                    elif 'decrypt' in rss_url:
                        source = 'Decrypt'
                    elif 'theblock' in rss_url:
                        source = 'The Block'
                    
                    news_item = {
                        'title': entry.title,
                        'url': entry.link,
                        'source': source,
                        'published_at': published_at,
                        'domain': entry.link.split('/')[2] if 'http' in entry.link else 'Unknown',
                        'currencies': currencies if currencies else [],
                        'kind': 'news',
                        'votes': {}
                    }
                    
                    all_news_items.append(news_item)
                
                self.logger.debug(f"Got {len([n for n in all_news_items if n['source'] == source])} items from {source}")
            
            except Exception as e:
                self.logger.debug(f"Failed to fetch from {rss_url}: {e}")
                continue
        
        # Remove duplicates by URL
        seen_urls = set()
        unique_news = []
        for item in all_news_items:
            if item['url'] not in seen_urls:
                seen_urls.add(item['url'])
                unique_news.append(item)
        
        # Sort by published date (most recent first)
        unique_news.sort(key=lambda x: x['published_at'], reverse=True)
        
        self.logger.info(f"Fetched {len(unique_news)} news items from {len(rss_feeds)} RSS feeds")
        
        if not unique_news:
            self.logger.warning("No news items found from any RSS feed")
        
        return unique_news
    
    def _get_full_name(self, symbol: str) -> str:
        """Get full name for cryptocurrency symbol"""
        names = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'USDT': 'tether',
            'BNB': 'binance',
            'SOL': 'solana',
            'XRP': 'ripple',
            'ADA': 'cardano',
            'DOGE': 'dogecoin',
            'DOT': 'polkadot',
            'MATIC': 'polygon'
        }
        return names.get(symbol.upper(), symbol.lower())
    
    def filter_by_priority_sources(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter news by priority sources from config
        
        Args:
            news_items: List of news items
        
        Returns:
            Filtered list of news items
        """
        priority_sources = self.settings.get_priority_sources_list()
        
        if not priority_sources:
            return news_items
        
        filtered = [
            item for item in news_items
            if any(source.lower() in item['source'].lower() for source in priority_sources)
        ]
        
        self.logger.info(f"Filtered to {len(filtered)} items from priority sources")
        return filtered
    
    def get_news_for_coin(self, coin_symbol: str, hours_back: int = None) -> List[Dict[str, Any]]:
        """
        Get news specifically for a single coin
        
        Args:
            coin_symbol: Coin symbol (e.g., 'BTC')
            hours_back: Hours to look back
        
        Returns:
            List of news items for the coin
        """
        self.logger.info(f"Fetching news for {coin_symbol}")
        
        news = self.fetch_news(currencies=[coin_symbol], hours_back=hours_back)
        
        # Also check if coin symbol is mentioned in title for broader coverage
        all_news = self.fetch_news(hours_back=hours_back)
        for item in all_news:
            if coin_symbol.lower() in item['title'].lower() and item not in news:
                news.append(item)
        
        self.logger.info(f"Found {len(news)} news items for {coin_symbol}")
        return news


if __name__ == "__main__":
    # Test the news fetcher
    from utils.logger import setup_logging
    
    setup_logging()
    
    fetcher = NewsFetcher()
    
    # Test 1: Fetch general crypto news
    print("\n=== General Crypto News ===")
    news = fetcher.fetch_news(hours_back=24)
    print(f"Fetched {len(news)} news items")
    
    for i, item in enumerate(news[:5], 1):
        print(f"\n{i}. [{item['source']}] {item['title']}")
        print(f"   URL: {item['url']}")
        print(f"   Published: {item['published_at']}")
        print(f"   Currencies: {item['currencies']}")
    
    # Test 2: Fetch news for Bitcoin
    print("\n\n=== Bitcoin News ===")
    btc_news = fetcher.get_news_for_coin('BTC', hours_back=24)
    print(f"Fetched {len(btc_news)} Bitcoin news items")
    
    for i, item in enumerate(btc_news[:3], 1):
        print(f"\n{i}. [{item['source']}] {item['title']}")
    
    # Test 3: Filter by priority sources
    print("\n\n=== Priority Sources ===")
    priority_news = fetcher.filter_by_priority_sources(news)
    print(f"Filtered to {len(priority_news)} items from priority sources")
