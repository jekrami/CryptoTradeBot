"""
Decision Engine
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Combines technical and fundamental analysis using AI to make final trading decisions.
"""

import json
import requests
from typing import Dict, Any
from datetime import datetime
from utils.logger import get_logger, log_with_context
from config.settings import get_settings
from analysis.technical_analyzer import TechnicalAnalyzer
from analysis.fundamental_analyzer import FundamentalAnalyzer


class DecisionEngine:
    """Makes final trading decisions by combining technical and fundamental analysis"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.technical_analyzer = TechnicalAnalyzer()
        self.fundamental_analyzer = FundamentalAnalyzer()
        
        self.logger.info("DecisionEngine initialized")
        self.logger.info(f"Technical weight: {self.settings.technical_weight}")
        self.logger.info(f"Fundamental weight: {self.settings.fundamental_weight}")
    
    def get_market_context(self) -> Dict[str, Any]:
        """
        Get current market context (time, day of week, etc.)
        
        Returns:
            Dictionary with temporal context
        """
        now = datetime.now()
        
        context = {
            'timestamp': now.isoformat(),
            'hour': now.hour,
            'day_of_week': now.strftime('%A'),
            'day_of_month': now.day,
            'month': now.strftime('%B'),
            'is_weekend': now.weekday() >= 5,
            'is_business_hours': 9 <= now.hour < 17,
            'quarter': (now.month - 1) // 3 + 1
        }
        
        self.logger.debug(f"Market context: {context['day_of_week']}, {context['hour']:02d}:00")
        
        return context
    
    def combine_signals_with_ai(
        self,
        technical_result: Dict[str, Any],
        fundamental_result: Dict[str, Any],
        market_context: Dict[str, Any],
        coin_id: str
    ) -> Dict[str, Any]:
        """
        Use AI to combine technical and fundamental signals
        
        Args:
            technical_result: Technical analysis results
            fundamental_result: Fundamental analysis results
            market_context: Market timing context
            coin_id: Coin identifier
        
        Returns:
            Combined decision with reasoning
        """
        self.logger.info(f"Combining signals for {coin_id} with AI...")
        
        # Prepare comprehensive prompt
        prompt = f"""You are a professional cryptocurrency trading advisor. Combine the following technical and fundamental analysis to make a final trading decision for {coin_id.upper()}.

TECHNICAL ANALYSIS:
- Signal: {technical_result['signal']}
- Confidence: {technical_result['confidence']}%
- Key Indicators:
  * RSI: {technical_result['indicators']['rsi']:.2f} ({technical_result['indicators']['rsi_signal']})
  * MACD: {technical_result['indicators']['macd_trend']}
  * MA Alignment: {technical_result['indicators']['ma_alignment']}
  * Breakout: {technical_result['breakout']['type'] or 'None'}
- Reasoning: {technical_result['reasoning']}

FUNDAMENTAL ANALYSIS:
- Signal: {fundamental_result['signal']}
- Confidence: {fundamental_result['confidence']}%
- Sentiment: {fundamental_result['sentiment_label']} (score: {fundamental_result['sentiment_score']}/100)
- News Count: {fundamental_result['news_count']}
- Reasoning: {fundamental_result['reasoning']}

MARKET CONTEXT:
- Day: {market_context['day_of_week']}
- Time: {market_context['hour']:02d}:00
- Weekend: {market_context['is_weekend']}
- Business Hours: {market_context['is_business_hours']}

WEIGHTING CONFIGURATION:
- Technical Weight: {self.settings.technical_weight * 100:.0f}%
- Fundamental Weight: {self.settings.fundamental_weight * 100:.0f}%

Consider:
1. Both technical and fundamental signals and their confidence levels
2. Whether signals agree or conflict
3. Market timing (weekends tend to be more volatile, certain hours have more volume)
4. The configured weighting between technical and fundamental analysis
5. Recent price action vs news sentiment

Provide a final decision with:
1. Action: BUY, SELL, or HOLD
2. Confidence: 0-100 (overall confidence in this decision)
3. Technical Weight Used: 0-100 (how much weight you gave to technical analysis)
4. Fundamental Weight Used: 0-100 (how much weight you gave to fundamental analysis)
5. Reasoning: 2-3 sentences explaining your decision

Respond ONLY with a valid JSON object in this exact format:
{{"action": "BUY/SELL/HOLD", "confidence": 75, "technical_weight": 60, "fundamental_weight": 40, "reasoning": "Your detailed reasoning here"}}"""

        try:
            # Call Ollama API
            ollama_url = f"{self.settings.ollama_api_url}/api/generate"
            
            payload = {
                "model": self.settings.ollama_decision_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.settings.ollama_temperature
                }
            }
            
            self.logger.debug("Calling Ollama API for final decision...")
            self.logger.debug(f"Using model: {self.settings.ollama_decision_model}")
            
            response = requests.post(ollama_url, json=payload, timeout=90)
            response.raise_for_status()
            
            result = response.json()
            ai_response = result.get('response', '').strip()
            
            if not ai_response:
                raise ValueError("Empty response from Ollama API")
            
            self.logger.debug(f"AI decision raw response: {ai_response[:500]}...")
            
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
            
            decision_data = json.loads(cleaned_response)
            
            # Validate and normalize
            decision_data['action'] = decision_data.get('action', 'HOLD').upper()
            if decision_data['action'] not in ['BUY', 'SELL', 'HOLD']:
                self.logger.warning(f"Invalid action '{decision_data['action']}', defaulting to HOLD")
                decision_data['action'] = 'HOLD'
            
            decision_data['confidence'] = max(0, min(100, int(decision_data.get('confidence', 50))))
            decision_data['technical_weight'] = max(0, min(100, int(decision_data.get('technical_weight', 50))))
            decision_data['fundamental_weight'] = max(0, min(100, int(decision_data.get('fundamental_weight', 50))))
            
            # Apply minimum confidence threshold
            if decision_data['confidence'] < self.settings.min_confidence_threshold:
                original_action = decision_data['action']
                decision_data['action'] = 'HOLD'
                decision_data['reasoning'] = f"Confidence ({decision_data['confidence']}%) below threshold ({self.settings.min_confidence_threshold}%). Original signal: {original_action}. {decision_data.get('reasoning', '')}"
            
            self.logger.info(f"Final decision for {coin_id}: {decision_data['action']} (confidence: {decision_data['confidence']}%)")
            
            return decision_data
        
        except Exception as e:
            self.logger.error(f"AI decision making failed: {e}")
            self.logger.warning("Falling back to weighted average method")
            
            return self._weighted_average_decision(technical_result, fundamental_result)
    
    def _weighted_average_decision(
        self,
        technical_result: Dict[str, Any],
        fundamental_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Fallback weighted average decision
        
        Args:
            technical_result: Technical analysis results
            fundamental_result: Fundamental analysis results
        
        Returns:
            Combined decision
        """
        # Convert signals to scores
        signal_scores = {'BUY': 100, 'HOLD': 50, 'SELL': 0}
        
        tech_score = signal_scores.get(technical_result['signal'], 50)
        fund_score = signal_scores.get(fundamental_result['signal'], 50)
        
        # Apply confidence weighting
        tech_weighted = tech_score * (technical_result['confidence'] / 100) * self.settings.technical_weight
        fund_weighted = fund_score * (fundamental_result['confidence'] / 100) * self.settings.fundamental_weight
        
        # Combined score
        total_weight = self.settings.technical_weight + self.settings.fundamental_weight
        combined_score = (tech_weighted + fund_weighted) / total_weight
        
        # Determine action
        if combined_score >= 65:
            action = 'BUY'
        elif combined_score <= 35:
            action = 'SELL'
        else:
            action = 'HOLD'
        
        # Calculate confidence
        agreement_bonus = 20 if technical_result['signal'] == fundamental_result['signal'] else 0
        base_confidence = abs(combined_score - 50) + agreement_bonus
        confidence = min(90, int(base_confidence))
        
        reasoning = f"Weighted average: Technical={technical_result['signal']}({technical_result['confidence']}%), Fundamental={fundamental_result['signal']}({fundamental_result['confidence']}%). Combined score: {combined_score:.1f}/100."
        
        return {
            'action': action,
            'confidence': confidence,
            'technical_weight': int(self.settings.technical_weight * 100),
            'fundamental_weight': int(self.settings.fundamental_weight * 100),
            'reasoning': reasoning
        }
    
    def make_decision(self, coin_id: str, coin_symbol: str) -> Dict[str, Any]:
        """
        Make complete trading decision for a coin
        
        Args:
            coin_id: CoinGecko coin ID
            coin_symbol: Coin symbol (e.g., 'BTC')
        
        Returns:
            Complete decision with all analysis
        """
        self.logger.info(f"\n{'='*80}")
        self.logger.info(f"MAKING DECISION FOR: {coin_symbol.upper()} ({coin_id})")
        self.logger.info(f"{'='*80}")
        
        try:
            # Run technical analysis
            self.logger.info("Running technical analysis...")
            technical_result = self.technical_analyzer.analyze_coin(coin_id)
            
            # Run fundamental analysis
            self.logger.info("Running fundamental analysis...")
            fundamental_result = self.fundamental_analyzer.analyze_coin(coin_symbol, coin_id)
            
            # Get market context
            market_context = self.get_market_context()
            
            # Combine with AI (if enabled)
            if self.settings.enable_temporal_analysis:
                decision = self.combine_signals_with_ai(
                    technical_result,
                    fundamental_result,
                    market_context,
                    coin_id
                )
            else:
                decision = self._weighted_average_decision(technical_result, fundamental_result)
            
            # Build complete result
            result = {
                'coin_id': coin_id,
                'coin_symbol': coin_symbol,
                'timestamp': datetime.now().isoformat(),
                'decision': {
                    'action': decision['action'],
                    'confidence': decision['confidence'],
                    'reasoning': decision['reasoning'],
                    'weights': {
                        'technical': decision['technical_weight'],
                        'fundamental': decision['fundamental_weight']
                    }
                },
                'technical_analysis': {
                    'signal': technical_result['signal'],
                    'confidence': technical_result['confidence'],
                    'reasoning': technical_result['reasoning'],
                    'indicators': technical_result['indicators'],
                    'support_resistance': technical_result['support_resistance']
                },
                'fundamental_analysis': {
                    'signal': fundamental_result['signal'],
                    'confidence': fundamental_result['confidence'],
                    'reasoning': fundamental_result['reasoning'],
                    'sentiment_score': fundamental_result['sentiment_score'],
                    'sentiment_label': fundamental_result['sentiment_label'],
                    'news_count': fundamental_result['news_count'],
                    'news_sample': fundamental_result['news_sample']
                },
                'market_context': market_context
            }
            
            # Log summary
            log_with_context(
                self.logger,
                'INFO',
                f"FINAL DECISION: {decision['action']} (confidence: {decision['confidence']}%)",
                coin=coin_symbol,
                action=decision['action'],
                confidence=decision['confidence'],
                technical=technical_result['signal'],
                fundamental=fundamental_result['signal']
            )
            
            self.logger.info(f"{'='*80}\n")
            
            return result
        
        except Exception as e:
            self.logger.error(f"Decision making failed for {coin_id}: {e}")
            raise


if __name__ == "__main__":
    # Test the decision engine
    from utils.logger import setup_logging
    
    setup_logging()
    
    engine = DecisionEngine()
    
    # Make decision for Bitcoin
    print("\n=== Bitcoin Trading Decision ===")
    result = engine.make_decision('bitcoin', 'BTC')
    
    print(f"\n" + "="*80)
    print(f"FINAL DECISION: {result['decision']['action']}")
    print(f"Confidence: {result['decision']['confidence']}%")
    print(f"Reasoning: {result['decision']['reasoning']}")
    print(f"\nTechnical: {result['technical_analysis']['signal']} ({result['technical_analysis']['confidence']}%)")
    print(f"Fundamental: {result['fundamental_analysis']['signal']} ({result['fundamental_analysis']['confidence']}%)")
    print(f"\nWeights: Technical={result['decision']['weights']['technical']}%, Fundamental={result['decision']['weights']['fundamental']}%")
    print("="*80)
