"""
Fundamental Analysis Module
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Analyzes cryptocurrency news and sentiment using AI to generate trading signals.
"""

import json
import requests
from typing import Dict, Any, List
from datetime import datetime
from utils.logger import get_logger
from config.settings import get_settings
from data_collection.news_fetcher import NewsFetcher


class FundamentalAnalyzer:
    """Analyzes cryptocurrency news sentiment using AI"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.news_fetcher = NewsFetcher()
        
        self.logger.info("FundamentalAnalyzer initialized")
    
    def analyze_news_sentiment(self, news_items: List[Dict[str, Any]], coin_symbol: str) -> Dict[str, Any]:
        """
        Analyze sentiment of news articles using AI
        
        Args:
            news_items: List of news items
            coin_symbol: Coin symbol (e.g., 'BTC')
        
        Returns:
            Sentiment analysis results
        """
        if not news_items:
            self.logger.warning(f"No news items to analyze for {coin_symbol}")
            return {
                'sentiment_score': 0,
                'sentiment_label': 'neutral',
                'news_count': 0,
                'summary': 'No news available'
            }
        
        self.logger.info(f"Analyzing sentiment for {len(news_items)} news items about {coin_symbol}")
        
        # Prepare news summary for AI
        news_text = ""
        for i, item in enumerate(news_items[:10], 1):  # Limit to 10 most recent
            age_hours = (datetime.now() - item['published_at']).total_seconds() / 3600
            news_text += f"{i}. [{item['source']}] {item['title']} ({age_hours:.1f}h ago)\n"
        
        # Prepare prompt for AI
        prompt = f"""You are a cryptocurrency market analyst. Analyze the following recent news about {coin_symbol} and determine the overall market sentiment.

Recent News ({len(news_items)} items):
{news_text}

Analyze the sentiment and provide:
1. Sentiment Score: -100 (very bearish) to +100 (very bullish), 0 is neutral
2. Sentiment Label: "bullish", "bearish", or "neutral"
3. Summary: Brief 1-2 sentence explanation of the overall sentiment

Consider:
- Positive news: partnerships, adoption, upgrades, positive regulations, institutional interest
- Negative news: hacks, regulations, bans, technical issues, negative market conditions
- Recency: More recent news should have more weight

Respond ONLY with a valid JSON object in this exact format:
{{"sentiment_score": 0, "sentiment_label": "neutral", "summary": "Your summary here"}}"""

        try:
            # Call Ollama API
            ollama_url = f"{self.settings.ollama_api_url}/api/generate"
            
            payload = {
                "model": self.settings.ollama_sentiment_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.settings.ollama_temperature
                }
            }
            
            self.logger.debug(f"Calling Ollama API for sentiment analysis...")
            self.logger.debug(f"Using model: {self.settings.ollama_sentiment_model}")
            
            response = requests.post(ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            ai_response = result.get('response', '').strip()
            
            if not ai_response:
                raise ValueError("Empty response from Ollama API")
            
            self.logger.debug(f"AI sentiment raw response: {ai_response[:500]}...")
            
            # Parse JSON response
            cleaned_response = ai_response
            if '```json' in cleaned_response:
                cleaned_response = cleaned_response.split('```json')[1].split('```')[0].strip()
            elif '```' in cleaned_response:
                cleaned_response = cleaned_response.split('```')[1].split('```')[0].strip()
            
            # Try to find JSON object in the response
            if not cleaned_response.startswith('{'):
                import re
                json_match = re.search(r'\{[^}]+\}', cleaned_response)
                if json_match:
                    cleaned_response = json_match.group(0)
                else:
                    raise ValueError(f"No JSON object found in response: {ai_response[:200]}")
            
            self.logger.debug(f"Cleaned response for parsing: {cleaned_response}")
            
            sentiment_data = json.loads(cleaned_response)
            
            # Validate and normalize
            sentiment_data['sentiment_score'] = max(-100, min(100, int(sentiment_data.get('sentiment_score', 0))))
            sentiment_data['sentiment_label'] = sentiment_data.get('sentiment_label', 'neutral').lower()
            sentiment_data['news_count'] = len(news_items)
            
            if sentiment_data['sentiment_label'] not in ['bullish', 'bearish', 'neutral']:
                self.logger.warning(f"Invalid sentiment label '{sentiment_data['sentiment_label']}', defaulting to neutral")
                sentiment_data['sentiment_label'] = 'neutral'
            
            self.logger.info(f"Sentiment for {coin_symbol}: {sentiment_data['sentiment_label']} (score: {sentiment_data['sentiment_score']})")
            
            return sentiment_data
        
        except Exception as e:
            self.logger.error(f"AI sentiment analysis failed: {e}")
            self.logger.warning("Falling back to keyword-based sentiment")
            
            return self._keyword_based_sentiment(news_items, coin_symbol)
    
    def _keyword_based_sentiment(self, news_items: List[Dict[str, Any]], coin_symbol: str) -> Dict[str, Any]:
        """
        Fallback keyword-based sentiment analysis
        
        Args:
            news_items: List of news items
            coin_symbol: Coin symbol
        
        Returns:
            Sentiment analysis results
        """
        positive_keywords = [
            'surge', 'rally', 'bullish', 'gain', 'rise', 'up', 'high', 'pump',
            'adoption', 'partnership', 'upgrade', 'buy', 'positive', 'breakthrough',
            'institutional', 'investment', 'support', 'milestone', 'launch'
        ]
        
        negative_keywords = [
            'crash', 'drop', 'fall', 'bearish', 'down', 'low', 'dump', 'sell',
            'hack', 'scam', 'regulation', 'ban', 'warning', 'risk', 'concern',
            'decline', 'loss', 'investigation', 'fraud', 'collapse'
        ]
        
        positive_count = 0
        negative_count = 0
        
        for item in news_items:
            title_lower = item['title'].lower()
            
            # Count positive keywords
            positive_count += sum(1 for kw in positive_keywords if kw in title_lower)
            
            # Count negative keywords
            negative_count += sum(1 for kw in negative_keywords if kw in title_lower)
        
        # Calculate sentiment score (-100 to +100)
        total = positive_count + negative_count
        if total > 0:
            sentiment_score = int(((positive_count - negative_count) / total) * 100)
        else:
            sentiment_score = 0
        
        # Determine label
        if sentiment_score > 20:
            sentiment_label = 'bullish'
        elif sentiment_score < -20:
            sentiment_label = 'bearish'
        else:
            sentiment_label = 'neutral'
        
        summary = f"Based on {len(news_items)} news items: {positive_count} positive indicators, {negative_count} negative indicators"
        
        return {
            'sentiment_score': sentiment_score,
            'sentiment_label': sentiment_label,
            'news_count': len(news_items),
            'summary': summary
        }
    
    def generate_fundamental_signal(self, sentiment_data: Dict[str, Any], coin_symbol: str) -> Dict[str, Any]:
        """
        Generate trading signal based on sentiment analysis
        
        Args:
            sentiment_data: Sentiment analysis results
            coin_symbol: Coin symbol
        
        Returns:
            Signal with confidence and reasoning
        """
        score = sentiment_data['sentiment_score']
        news_count = sentiment_data['news_count']
        
        # Adjust confidence based on news volume
        if news_count < self.settings.min_news_items:
            confidence_multiplier = news_count / self.settings.min_news_items
            self.logger.warning(f"Low news volume ({news_count} items), reducing confidence")
        else:
            confidence_multiplier = min(1.0, news_count / (self.settings.min_news_items * 2))
        
        # Generate signal
        if score >= 40:
            signal = "BUY"
            base_confidence = min(90, 50 + abs(score) / 2)
        elif score <= -40:
            signal = "SELL"
            base_confidence = min(90, 50 + abs(score) / 2)
        else:
            signal = "HOLD"
            base_confidence = max(30, 50 - abs(score) / 2)
        
        confidence = int(base_confidence * confidence_multiplier)
        
        reasoning = f"{sentiment_data['sentiment_label'].capitalize()} sentiment (score: {score}/100) based on {news_count} news items. {sentiment_data['summary']}"
        
        return {
            'signal': signal,
            'confidence': confidence,
            'reasoning': reasoning,
            'sentiment_score': score,
            'sentiment_label': sentiment_data['sentiment_label'],
            'news_count': news_count
        }
    
    def analyze_coin(self, coin_symbol: str, coin_id: str = None) -> Dict[str, Any]:
        """
        Complete fundamental analysis for a coin
        
        Args:
            coin_symbol: Coin symbol (e.g., 'BTC')
            coin_id: Optional CoinGecko ID
        
        Returns:
            Complete fundamental analysis with signal
        """
        self.logger.info(f"=== Fundamental Analysis: {coin_symbol} ===")
        
        try:
            # Fetch news
            news_items = self.news_fetcher.get_news_for_coin(
                coin_symbol,
                hours_back=self.settings.news_lookback_hours
            )
            
            # Analyze sentiment
            sentiment_data = self.analyze_news_sentiment(news_items, coin_symbol)
            
            # Generate signal
            signal_data = self.generate_fundamental_signal(sentiment_data, coin_symbol)
            
            # Combine results
            result = {
                'coin_symbol': coin_symbol,
                'coin_id': coin_id,
                'signal': signal_data['signal'],
                'confidence': signal_data['confidence'],
                'reasoning': signal_data['reasoning'],
                'sentiment_score': signal_data['sentiment_score'],
                'sentiment_label': signal_data['sentiment_label'],
                'news_count': signal_data['news_count'],
                'news_sample': [
                    {
                        'title': item['title'],
                        'source': item['source'],
                        'published_at': item['published_at'].isoformat()
                    }
                    for item in news_items[:5]  # Include top 5 news items
                ],
                'analysis_type': 'fundamental'
            }
            
            self.logger.info(f"Fundamental analysis complete for {coin_symbol}: {signal_data['signal']} ({signal_data['confidence']}%)")
            
            return result
        
        except Exception as e:
            self.logger.error(f"Fundamental analysis failed for {coin_symbol}: {e}")
            raise


if __name__ == "__main__":
    # Test the fundamental analyzer
    from utils.logger import setup_logging
    
    setup_logging()
    
    analyzer = FundamentalAnalyzer()
    
    # Analyze Bitcoin news
    print("\n=== Bitcoin Fundamental Analysis ===")
    result = analyzer.analyze_coin('BTC', 'bitcoin')
    
    print(f"\nSignal: {result['signal']}")
    print(f"Confidence: {result['confidence']}%")
    print(f"Sentiment: {result['sentiment_label']} (score: {result['sentiment_score']})")
    print(f"News Count: {result['news_count']}")
    print(f"Reasoning: {result['reasoning']}")
    
    print(f"\nSample News:")
    for i, news in enumerate(result['news_sample'], 1):
        print(f"{i}. [{news['source']}] {news['title']}")
