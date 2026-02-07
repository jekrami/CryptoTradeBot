"""
Price Data Fetcher
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Fetches cryptocurrency price data from CoinGecko API with rate limiting and caching.
"""

import time
import requests
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from utils.logger import get_logger
from config.settings import get_settings


class PriceFetcher:
    """Fetches cryptocurrency price data from CoinGecko API"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.base_url = self.settings.coingecko_api_url
        self.rate_limit = self.settings.coingecko_rate_limit
        self.last_request_time = 0
        self.min_request_interval = 60 / self.rate_limit  # seconds between requests
        
        self.logger.info(f"PriceFetcher initialized with base URL: {self.base_url}")
        self.logger.info(f"Rate limit: {self.rate_limit} requests/minute")
    
    def _rate_limited_request(self, url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make a rate-limited request to CoinGecko API
        
        Args:
            url: API endpoint URL
            params: Query parameters
        
        Returns:
            JSON response as dictionary
        """
        # Enforce rate limiting
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            sleep_time = self.min_request_interval - elapsed
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        try:
            self.logger.debug(f"Making request to: {url}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            self.last_request_time = time.time()
            
            self.logger.debug(f"Request successful: {response.status_code}")
            return response.json()
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            raise
    
    def get_top_n_coins(self, n: int = 10) -> List[Dict[str, Any]]:
        """
        Get top N cryptocurrencies by market cap
        
        Args:
            n: Number of top coins to fetch
        
        Returns:
            List of coin data dictionaries with id, symbol, name, market_cap, etc.
        """
        self.logger.info(f"Fetching top {n} coins by market cap...")
        
        url = f"{self.base_url}/coins/markets"
        params = {
            'vs_currency': 'usd',
            'order': 'market_cap_desc',
            'per_page': n,
            'page': 1,
            'sparkline': False
        }
        
        try:
            data = self._rate_limited_request(url, params)
            
            # List of known stablecoins to exclude
            stablecoins = {'usdt', 'usdc', 'busd', 'dai', 'tusd', 'usdp', 'usdd', 'frax', 'gusd', 'pax'}
            
            coins = []
            for coin in data:
                # Skip stablecoins if configured to exclude them
                if self.settings.exclude_stablecoins and coin['symbol'].lower() in stablecoins:
                    self.logger.debug(f"Skipping stablecoin: {coin['symbol']} ({coin['name']})")
                    continue
                
                coins.append({
                    'id': coin['id'],
                    'symbol': coin['symbol'].upper(),
                    'name': coin['name'],
                    'current_price': coin['current_price'],
                    'market_cap': coin['market_cap'],
                    'market_cap_rank': coin['market_cap_rank'],
                    'price_change_24h': coin.get('price_change_percentage_24h', 0)
                })
            
            self.logger.info(f"Successfully fetched {len(coins)} coins (stablecoins excluded: {self.settings.exclude_stablecoins})")
            for coin in coins:
                self.logger.debug(f"  {coin['market_cap_rank']}. {coin['symbol']} ({coin['name']}) - ${coin['current_price']:,.2f}")
            
            return coins
        
        except Exception as e:
            self.logger.error(f"Failed to fetch top coins: {e}")
            raise
    
    def get_ohlcv_data(
        self, 
        coin_id: str, 
        days: int = 30,
        interval: str = 'daily'
    ) -> pd.DataFrame:
        """
        Get OHLCV (Open, High, Low, Close, Volume) data for a coin
        
        Args:
            coin_id: CoinGecko coin ID (e.g., 'bitcoin')
            days: Number of days of historical data
            interval: Data interval ('daily' or 'hourly')
        
        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume
        """
        self.logger.info(f"Fetching OHLCV data for {coin_id} ({days} days, {interval})")
        
        url = f"{self.base_url}/coins/{coin_id}/ohlc"
        params = {
            'vs_currency': 'usd',
            'days': days
        }
        
        try:
            data = self._rate_limited_request(url, params)
            
            # CoinGecko returns: [timestamp_ms, open, high, low, close]
            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close'])
            
            # Convert timestamp from milliseconds to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # Set timestamp as index
            df.set_index('timestamp', inplace=True)
            
            # Sort by timestamp
            df.sort_index(inplace=True)
            
            self.logger.info(f"Fetched {len(df)} OHLC candles for {coin_id}")
            self.logger.debug(f"Date range: {df.index[0]} to {df.index[-1]}")
            
            return df
        
        except Exception as e:
            self.logger.error(f"Failed to fetch OHLCV data for {coin_id}: {e}")
            raise
    
    def get_current_price(self, coin_id: str) -> Dict[str, Any]:
        """
        Get current price and basic info for a coin
        
        Args:
            coin_id: CoinGecko coin ID
        
        Returns:
            Dictionary with current price, volume, market cap, etc.
        """
        self.logger.info(f"Fetching current price for {coin_id}")
        
        url = f"{self.base_url}/simple/price"
        params = {
            'ids': coin_id,
            'vs_currencies': 'usd',
            'include_market_cap': 'true',
            'include_24hr_vol': 'true',
            'include_24hr_change': 'true',
            'include_last_updated_at': 'true'
        }
        
        try:
            data = self._rate_limited_request(url, params)
            
            if coin_id not in data:
                raise ValueError(f"Coin {coin_id} not found in response")
            
            coin_data = data[coin_id]
            result = {
                'coin_id': coin_id,
                'price': coin_data['usd'],
                'market_cap': coin_data.get('usd_market_cap', 0),
                'volume_24h': coin_data.get('usd_24h_vol', 0),
                'price_change_24h': coin_data.get('usd_24h_change', 0),
                'last_updated': datetime.fromtimestamp(coin_data.get('last_updated_at', time.time()))
            }
            
            self.logger.info(f"{coin_id.upper()}: ${result['price']:,.2f} ({result['price_change_24h']:+.2f}%)")
            
            return result
        
        except Exception as e:
            self.logger.error(f"Failed to fetch current price for {coin_id}: {e}")
            raise
    
    def get_coins_by_selection_mode(self) -> List[Dict[str, Any]]:
        """
        Get coins based on configuration (dynamic or static)
        
        Returns:
            List of coin data dictionaries
        """
        if self.settings.coin_selection_mode == 'dynamic':
            # Fetch extra coins if excluding stablecoins to ensure we get enough non-stablecoins
            fetch_count = self.settings.top_n_coins + 5 if self.settings.exclude_stablecoins else self.settings.top_n_coins
            coins = self.get_top_n_coins(fetch_count)
            # Return only the requested number
            return coins[:self.settings.top_n_coins]
        else:
            # Static mode - fetch info for predefined coins
            static_coins = self.settings.get_static_coins_list()
            self.logger.info(f"Using static coin list: {static_coins}")
            
            coins = []
            for coin_id in static_coins:
                try:
                    price_data = self.get_current_price(coin_id)
                    coins.append({
                        'id': coin_id,
                        'symbol': coin_id.upper(),
                        'name': coin_id.capitalize(),
                        'current_price': price_data['price'],
                        'market_cap': price_data['market_cap'],
                        'price_change_24h': price_data['price_change_24h']
                    })
                except Exception as e:
                    self.logger.warning(f"Failed to fetch data for {coin_id}: {e}")
            
            return coins


if __name__ == "__main__":
    # Test the price fetcher
    from utils.logger import setup_logging
    
    setup_logging()
    
    fetcher = PriceFetcher()
    
    # Test 1: Get top 10 coins
    print("\n=== Top 10 Coins ===")
    top_coins = fetcher.get_top_n_coins(10)
    for coin in top_coins:
        print(f"{coin['market_cap_rank']}. {coin['symbol']} - ${coin['current_price']:,.2f}")
    
    # Test 2: Get OHLCV data
    print("\n=== OHLCV Data for Bitcoin ===")
    df = fetcher.get_ohlcv_data('bitcoin', days=7)
    print(df.head())
    print(f"\nTotal candles: {len(df)}")
    
    # Test 3: Get current price
    print("\n=== Current Price ===")
    price = fetcher.get_current_price('bitcoin')
    print(f"BTC: ${price['price']:,.2f} ({price['price_change_24h']:+.2f}%)")
