"""
Quick Test Script
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Quick test to verify basic functionality without running full analysis.
"""

import sys
from utils.logger import setup_logging, get_logger
from config.settings import get_settings
from data_collection.price_fetcher import PriceFetcher
from data_collection.news_fetcher import NewsFetcher

def test_configuration():
    """Test configuration loading"""
    print("\n=== Testing Configuration ===")
    settings = get_settings()
    print(f"✓ Configuration loaded")
    print(f"  - Coin selection: {settings.coin_selection_mode}")
    print(f"  - Execution mode: {settings.execution_mode}")
    print(f"  - Ollama model: {settings.ollama_decision_model}")
    print(f"  - Timeframes: {settings.get_timeframes_list()}")
    return True

def test_price_fetcher():
    """Test price data fetching"""
    print("\n=== Testing Price Fetcher ===")
    try:
        fetcher = PriceFetcher()
        
        # Test current price
        print("Fetching Bitcoin price...")
        price_data = fetcher.get_current_price('bitcoin')
        print(f"✓ BTC price: ${price_data['price']:,.2f}")
        
        return True
    except Exception as e:
        print(f"✗ Price fetcher failed: {e}")
        return False

def test_news_fetcher():
    """Test news fetching"""
    print("\n=== Testing News Fetcher ===")
    try:
        fetcher = NewsFetcher()
        
        # Test news fetch
        print("Fetching crypto news...")
        news = fetcher.fetch_news(hours_back=24)
        print(f"✓ Fetched {len(news)} news items")
        
        if news:
            print(f"  Sample: [{news[0]['source']}] {news[0]['title'][:60]}...")
        
        return True
    except Exception as e:
        print(f"✗ News fetcher failed: {e}")
        return False

def test_ollama():
    """Test Ollama connection"""
    print("\n=== Testing Ollama Connection ===")
    try:
        import requests
        settings = get_settings()
        
        # Test API endpoint
        response = requests.get(f"{settings.ollama_api_url}/api/tags", timeout=5)
        response.raise_for_status()
        
        data = response.json()
        models = [m['name'] for m in data.get('models', [])]
        
        print(f"✓ Ollama is running")
        print(f"  Available models: {', '.join(models[:5])}")
        
        # Check if configured model exists
        if any(settings.ollama_decision_model in m for m in models):
            print(f"  ✓ Configured model '{settings.ollama_decision_model}' is available")
        else:
            print(f"  ⚠ Warning: Model '{settings.ollama_decision_model}' not found")
            print(f"    Run: ollama pull {settings.ollama_decision_model}")
        
        return True
    except Exception as e:
        print(f"✗ Ollama connection failed: {e}")
        print(f"  Make sure Ollama is running")
        return False

def main():
    """Run all tests"""
    print("="*80)
    print("CRYPTO TRADING BOT - QUICK TEST")
    print("="*80)
    
    # Setup logging
    setup_logging()
    
    results = []
    
    # Run tests
    results.append(('Configuration', test_configuration()))
    results.append(('Ollama Connection', test_ollama()))
    results.append(('Price Fetcher', test_price_fetcher()))
    results.append(('News Fetcher', test_news_fetcher()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8s} - {test_name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed! Bot is ready to run.")
        print("  Run: python main.py")
        return 0
    else:
        print("\n⚠ Some tests failed. Check errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
