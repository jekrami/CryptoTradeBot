"""
Test Stablecoin Filtering
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
"""

from data_collection.price_fetcher import PriceFetcher
from utils.logger import setup_logging

setup_logging()

fetcher = PriceFetcher()

print("\n" + "="*80)
print("TESTING STABLECOIN FILTERING")
print("="*80 + "\n")

coins = fetcher.get_coins_by_selection_mode()

print(f"\nAnalyzing {len(coins)} coins (stablecoins excluded):\n")

for i, coin in enumerate(coins, 1):
    print(f"{i}. {coin['symbol']} - {coin['name']}")

print("\n" + "="*80)
