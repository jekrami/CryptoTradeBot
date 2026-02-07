"""
Technical Analysis Module
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Calculates technical indicators and generates AI-powered trading signals.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
import pandas_ta as ta
import json
import requests
from utils.logger import get_logger
from config.settings import get_settings
from data_collection.price_fetcher import PriceFetcher


class TechnicalAnalyzer:
    """Analyzes cryptocurrency price data using technical indicators"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.price_fetcher = PriceFetcher()
        
        self.logger.info("TechnicalAnalyzer initialized")
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all technical indicators for a given price DataFrame
        
        Args:
            df: DataFrame with OHLCV data
        
        Returns:
            DataFrame with added indicator columns
        """
        self.logger.debug(f"Calculating indicators for {len(df)} candles")
        
        # Make a copy to avoid modifying original
        df = df.copy()
        
        # RSI (Relative Strength Index)
        df['rsi'] = ta.rsi(df['close'], length=self.settings.rsi_period)
        
        # MACD (Moving Average Convergence Divergence)
        macd = ta.macd(
            df['close'],
            fast=self.settings.macd_fast,
            slow=self.settings.macd_slow,
            signal=self.settings.macd_signal
        )
        df['macd'] = macd[f'MACD_{self.settings.macd_fast}_{self.settings.macd_slow}_{self.settings.macd_signal}']
        df['macd_signal'] = macd[f'MACDs_{self.settings.macd_fast}_{self.settings.macd_slow}_{self.settings.macd_signal}']
        df['macd_histogram'] = macd[f'MACDh_{self.settings.macd_fast}_{self.settings.macd_slow}_{self.settings.macd_signal}']
        
        # Moving Averages
        df['sma_short'] = ta.sma(df['close'], length=self.settings.ma_short_period)
        df['sma_long'] = ta.sma(df['close'], length=self.settings.ma_long_period)
        df['ema_short'] = ta.ema(df['close'], length=self.settings.ma_short_period)
        df['ema_long'] = ta.ema(df['close'], length=self.settings.ma_long_period)
        
        # Bollinger Bands
        bbands = ta.bbands(df['close'], length=20, std=2)
        if bbands is not None and not bbands.empty:
            # Handle different column name formats from pandas_ta
            bb_cols = bbands.columns.tolist()
            # Find upper, middle, lower bands
            upper_col = [c for c in bb_cols if 'BBU' in c or 'upper' in c.lower()][0] if any('BBU' in c or 'upper' in c.lower() for c in bb_cols) else bb_cols[0]
            middle_col = [c for c in bb_cols if 'BBM' in c or 'middle' in c.lower()][0] if any('BBM' in c or 'middle' in c.lower() for c in bb_cols) else bb_cols[1]
            lower_col = [c for c in bb_cols if 'BBL' in c or 'lower' in c.lower()][0] if any('BBL' in c or 'lower' in c.lower() for c in bb_cols) else bb_cols[2]
            
            df['bb_upper'] = bbands[upper_col]
            df['bb_middle'] = bbands[middle_col]
            df['bb_lower'] = bbands[lower_col]
        else:
            # Fallback: set to price if BB calculation fails
            df['bb_upper'] = df['close'] * 1.02
            df['bb_middle'] = df['close']
            df['bb_lower'] = df['close'] * 0.98
        
        # Volume indicators
        df['volume_sma'] = ta.sma(df.get('volume', pd.Series([1]*len(df))), length=20)
        
        # ATR (Average True Range) for volatility
        df['atr'] = ta.atr(df['high'], df['low'], df['close'], length=14)
        
        self.logger.debug("Indicators calculated successfully")
        
        return df
    
    def detect_support_resistance(self, df: pd.DataFrame) -> Dict[str, List[float]]:
        """
        Detect support and resistance levels
        
        Args:
            df: DataFrame with OHLCV data
        
        Returns:
            Dictionary with 'support' and 'resistance' lists
        """
        lookback = self.settings.sr_lookback_period
        tolerance = self.settings.sr_tolerance
        
        highs = df['high'].tail(lookback)
        lows = df['low'].tail(lookback)
        
        # Find local maxima (resistance) and minima (support)
        resistance_levels = []
        support_levels = []
        
        for i in range(2, len(highs) - 2):
            # Resistance: local maximum
            if (highs.iloc[i] > highs.iloc[i-1] and highs.iloc[i] > highs.iloc[i-2] and
                highs.iloc[i] > highs.iloc[i+1] and highs.iloc[i] > highs.iloc[i+2]):
                resistance_levels.append(highs.iloc[i])
            
            # Support: local minimum
            if (lows.iloc[i] < lows.iloc[i-1] and lows.iloc[i] < lows.iloc[i-2] and
                lows.iloc[i] < lows.iloc[i+1] and lows.iloc[i] < lows.iloc[i+2]):
                support_levels.append(lows.iloc[i])
        
        # Cluster similar levels
        def cluster_levels(levels, tolerance_pct):
            if not levels:
                return []
            
            levels = sorted(levels)
            clustered = []
            current_cluster = [levels[0]]
            
            for level in levels[1:]:
                if abs(level - current_cluster[-1]) / current_cluster[-1] <= tolerance_pct:
                    current_cluster.append(level)
                else:
                    clustered.append(np.mean(current_cluster))
                    current_cluster = [level]
            
            clustered.append(np.mean(current_cluster))
            return clustered
        
        support = cluster_levels(support_levels, tolerance)
        resistance = cluster_levels(resistance_levels, tolerance)
        
        self.logger.debug(f"Detected {len(support)} support and {len(resistance)} resistance levels")
        
        return {
            'support': support,
            'resistance': resistance
        }
    
    def detect_breakout(self, df: pd.DataFrame, sr_levels: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Detect price breakouts above resistance or below support
        
        Args:
            df: DataFrame with OHLCV and indicators
            sr_levels: Support and resistance levels
        
        Returns:
            Breakout information
        """
        current_price = df['close'].iloc[-1]
        prev_price = df['close'].iloc[-2]
        current_volume = df.get('volume', pd.Series([1]*len(df))).iloc[-1]
        avg_volume = df.get('volume', pd.Series([1]*len(df))).tail(20).mean()
        
        breakout_type = None
        breakout_level = None
        
        # Check for resistance breakout
        for resistance in sr_levels['resistance']:
            if prev_price < resistance and current_price > resistance:
                if current_volume > avg_volume * 1.5:  # Volume confirmation
                    breakout_type = 'bullish'
                    breakout_level = resistance
                    break
        
        # Check for support breakdown
        for support in sr_levels['support']:
            if prev_price > support and current_price < support:
                if current_volume > avg_volume * 1.5:  # Volume confirmation
                    breakout_type = 'bearish'
                    breakout_level = support
                    break
        
        return {
            'type': breakout_type,
            'level': breakout_level,
            'volume_ratio': current_volume / avg_volume if avg_volume > 0 else 1
        }
    
    def generate_signal_summary(self, df: pd.DataFrame, coin_id: str) -> Dict[str, Any]:
        """
        Generate a summary of technical signals for AI analysis
        
        Args:
            df: DataFrame with indicators
            coin_id: Coin identifier
        
        Returns:
            Dictionary with technical analysis summary
        """
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        # Support/Resistance
        sr_levels = self.detect_support_resistance(df)
        breakout = self.detect_breakout(df, sr_levels)
        
        # Price position relative to MAs
        price = latest['close']
        price_vs_sma_short = ((price - latest['sma_short']) / latest['sma_short'] * 100) if pd.notna(latest['sma_short']) else 0
        price_vs_sma_long = ((price - latest['sma_long']) / latest['sma_long'] * 100) if pd.notna(latest['sma_long']) else 0
        
        # Trend determination
        ma_cross_bullish = latest['sma_short'] > latest['sma_long'] if pd.notna(latest['sma_short']) and pd.notna(latest['sma_long']) else False
        ma_cross_bearish = latest['sma_short'] < latest['sma_long'] if pd.notna(latest['sma_short']) and pd.notna(latest['sma_long']) else False
        
        summary = {
            'coin_id': coin_id,
            'current_price': float(price),
            'indicators': {
                'rsi': float(latest['rsi']) if pd.notna(latest['rsi']) else 50,
                'rsi_signal': 'oversold' if latest['rsi'] < self.settings.rsi_oversold else ('overbought' if latest['rsi'] > self.settings.rsi_overbought else 'neutral'),
                'macd': float(latest['macd']) if pd.notna(latest['macd']) else 0,
                'macd_signal': float(latest['macd_signal']) if pd.notna(latest['macd_signal']) else 0,
                'macd_histogram': float(latest['macd_histogram']) if pd.notna(latest['macd_histogram']) else 0,
                'macd_trend': 'bullish' if latest['macd'] > latest['macd_signal'] else 'bearish',
                'sma_short': float(latest['sma_short']) if pd.notna(latest['sma_short']) else price,
                'sma_long': float(latest['sma_long']) if pd.notna(latest['sma_long']) else price,
                'price_vs_sma_short_pct': float(price_vs_sma_short),
                'price_vs_sma_long_pct': float(price_vs_sma_long),
                'ma_alignment': 'bullish' if ma_cross_bullish else 'bearish',
                'bb_position': 'upper' if price > latest['bb_upper'] else ('lower' if price < latest['bb_lower'] else 'middle'),
                'atr': float(latest['atr']) if pd.notna(latest['atr']) else 0
            },
            'support_resistance': {
                'support_levels': [float(s) for s in sr_levels['support'][-3:]],  # Last 3
                'resistance_levels': [float(r) for r in sr_levels['resistance'][-3:]],
                'nearest_support': float(max([s for s in sr_levels['support'] if s < price], default=0)),
                'nearest_resistance': float(min([r for r in sr_levels['resistance'] if r > price], default=price * 1.1))
            },
            'breakout': breakout,
            'momentum': {
                'rsi_change': float(latest['rsi'] - prev['rsi']) if pd.notna(latest['rsi']) and pd.notna(prev['rsi']) else 0,
                'macd_hist_change': float(latest['macd_histogram'] - prev['macd_histogram']) if pd.notna(latest['macd_histogram']) and pd.notna(prev['macd_histogram']) else 0
            }
        }
        
        return summary
    
    def analyze_with_ai(self, summary: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Ollama AI to analyze technical indicators and generate signal
        
        Args:
            summary: Technical analysis summary
        
        Returns:
            AI-generated signal with reasoning
        """
        self.logger.info(f"Analyzing {summary['coin_id']} with AI...")
        
        # Prepare prompt for AI
        prompt = f"""You are a professional cryptocurrency technical analyst. Analyze the following technical indicators for {summary['coin_id'].upper()} and provide a trading signal.

Current Price: ${summary['current_price']:,.2f}

Technical Indicators:
- RSI: {summary['indicators']['rsi']:.2f} ({summary['indicators']['rsi_signal']})
- MACD: {summary['indicators']['macd']:.4f} (Signal: {summary['indicators']['macd_signal']:.4f}, Histogram: {summary['indicators']['macd_histogram']:.4f})
- MACD Trend: {summary['indicators']['macd_trend']}
- Moving Averages: Price is {summary['indicators']['price_vs_sma_short_pct']:.2f}% vs SMA{self.settings.ma_short_period}, {summary['indicators']['price_vs_sma_long_pct']:.2f}% vs SMA{self.settings.ma_long_period}
- MA Alignment: {summary['indicators']['ma_alignment']}
- Bollinger Bands: Price at {summary['indicators']['bb_position']} band
- ATR (Volatility): {summary['indicators']['atr']:.2f}

Support/Resistance:
- Nearest Support: ${summary['support_resistance']['nearest_support']:,.2f}
- Nearest Resistance: ${summary['support_resistance']['nearest_resistance']:,.2f}
- Breakout: {summary['breakout']['type'] or 'None'}

Momentum:
- RSI Change: {summary['momentum']['rsi_change']:.2f}
- MACD Histogram Change: {summary['momentum']['macd_hist_change']:.4f}

Based on this analysis, provide:
1. Signal: BUY, SELL, or HOLD
2. Confidence: 0-100 (how confident are you in this signal)
3. Reasoning: Brief explanation (2-3 sentences)

Respond ONLY with a valid JSON object in this exact format:
{{"signal": "BUY/SELL/HOLD", "confidence": 75, "reasoning": "Your reasoning here"}}"""

        try:
            # Call Ollama API
            ollama_url = f"{self.settings.ollama_api_url}/api/generate"
            
            payload = {
                "model": self.settings.ollama_technical_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.settings.ollama_temperature
                }
            }
            
            self.logger.debug(f"Calling Ollama API: {ollama_url}")
            self.logger.debug(f"Using model: {self.settings.ollama_technical_model}")
            
            response = requests.post(ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            ai_response = result.get('response', '').strip()
            
            if not ai_response:
                raise ValueError("Empty response from Ollama API")
            
            self.logger.debug(f"AI raw response: {ai_response[:500]}...")
            
            # Parse JSON response
            # Remove markdown code blocks if present
            cleaned_response = ai_response
            if '```json' in cleaned_response:
                cleaned_response = cleaned_response.split('```json')[1].split('```')[0].strip()
            elif '```' in cleaned_response:
                cleaned_response = cleaned_response.split('```')[1].split('```')[0].strip()
            
            # Try to find JSON object in the response
            if not cleaned_response.startswith('{'):
                # Look for JSON object in the text
                import re
                json_match = re.search(r'\{[^}]+\}', cleaned_response)
                if json_match:
                    cleaned_response = json_match.group(0)
                else:
                    raise ValueError(f"No JSON object found in response: {ai_response[:200]}")
            
            self.logger.debug(f"Cleaned response for parsing: {cleaned_response}")
            
            signal_data = json.loads(cleaned_response)
            
            # Validate response
            if 'signal' not in signal_data or 'confidence' not in signal_data:
                raise ValueError(f"Invalid AI response format. Missing required fields. Got: {signal_data}")
            
            # Normalize signal
            signal_data['signal'] = signal_data['signal'].upper()
            if signal_data['signal'] not in ['BUY', 'SELL', 'HOLD']:
                self.logger.warning(f"Invalid signal '{signal_data['signal']}', defaulting to HOLD")
                signal_data['signal'] = 'HOLD'
            
            # Ensure confidence is in range
            signal_data['confidence'] = max(0, min(100, int(signal_data['confidence'])))
            
            self.logger.info(f"Technical signal for {summary['coin_id']}: {signal_data['signal']} (confidence: {signal_data['confidence']}%)")
            
            return signal_data
        
        except Exception as e:
            self.logger.error(f"AI analysis failed: {e}")
            self.logger.warning("Falling back to rule-based analysis")
            
            # Fallback: Simple rule-based signal
            return self._rule_based_signal(summary)
    
    def _rule_based_signal(self, summary: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fallback rule-based signal generation
        
        Args:
            summary: Technical analysis summary
        
        Returns:
            Signal dictionary
        """
        score = 0
        reasons = []
        
        # RSI signals
        if summary['indicators']['rsi'] < self.settings.rsi_oversold:
            score += 2
            reasons.append("RSI oversold")
        elif summary['indicators']['rsi'] > self.settings.rsi_overbought:
            score -= 2
            reasons.append("RSI overbought")
        
        # MACD signals
        if summary['indicators']['macd_trend'] == 'bullish':
            score += 1
            reasons.append("MACD bullish")
        else:
            score -= 1
            reasons.append("MACD bearish")
        
        # MA signals
        if summary['indicators']['ma_alignment'] == 'bullish':
            score += 1
            reasons.append("MA bullish alignment")
        else:
            score -= 1
            reasons.append("MA bearish alignment")
        
        # Breakout signals
        if summary['breakout']['type'] == 'bullish':
            score += 2
            reasons.append("Bullish breakout")
        elif summary['breakout']['type'] == 'bearish':
            score -= 2
            reasons.append("Bearish breakdown")
        
        # Determine signal
        if score >= 3:
            signal = "BUY"
            confidence = min(80, 50 + score * 10)
        elif score <= -3:
            signal = "SELL"
            confidence = min(80, 50 + abs(score) * 10)
        else:
            signal = "HOLD"
            confidence = 50
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reasoning": f"Rule-based analysis: {', '.join(reasons) if reasons else 'Mixed signals'}"
        }
    
    def analyze_coin(self, coin_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Complete technical analysis for a coin
        
        Args:
            coin_id: CoinGecko coin ID
            days: Days of historical data to analyze
        
        Returns:
            Complete analysis with signal
        """
        self.logger.info(f"=== Technical Analysis: {coin_id.upper()} ===")
        
        try:
            # Fetch price data
            df = self.price_fetcher.get_ohlcv_data(coin_id, days=days)
            
            # Calculate indicators
            df = self.calculate_indicators(df)
            
            # Generate summary
            summary = self.generate_signal_summary(df, coin_id)
            
            # Get AI signal
            signal = self.analyze_with_ai(summary)
            
            # Combine results
            result = {
                **summary,
                'signal': signal['signal'],
                'confidence': signal['confidence'],
                'reasoning': signal['reasoning'],
                'analysis_type': 'technical'
            }
            
            self.logger.info(f"Technical analysis complete for {coin_id}: {signal['signal']} ({signal['confidence']}%)")
            
            return result
        
        except Exception as e:
            self.logger.error(f"Technical analysis failed for {coin_id}: {e}")
            raise


if __name__ == "__main__":
    # Test the technical analyzer
    from utils.logger import setup_logging
    
    setup_logging()
    
    analyzer = TechnicalAnalyzer()
    
    # Analyze Bitcoin
    print("\n=== Bitcoin Technical Analysis ===")
    result = analyzer.analyze_coin('bitcoin', days=30)
    
    print(f"\nSignal: {result['signal']}")
    print(f"Confidence: {result['confidence']}%")
    print(f"Reasoning: {result['reasoning']}")
    print(f"\nRSI: {result['indicators']['rsi']:.2f}")
    print(f"MACD Trend: {result['indicators']['macd_trend']}")
    print(f"MA Alignment: {result['indicators']['ma_alignment']}")
