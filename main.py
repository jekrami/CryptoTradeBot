"""
Crypto Trading Bot - Main Application
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Main entry point for the crypto trading bot. Orchestrates analysis and generates trading signals.
"""

import json
import time
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from colorama import init, Fore, Style
from tabulate import tabulate

from utils.logger import setup_logging, get_logger
from config.settings import get_settings
from data_collection.price_fetcher import PriceFetcher
from decision.decision_engine import DecisionEngine
from utils.email_notifier import EmailNotifier

# Initialize colorama for cross-platform colored output
init(autoreset=True)


class CryptoTradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.price_fetcher = PriceFetcher()
        self.decision_engine = DecisionEngine()
        self.email_notifier = EmailNotifier()
        
        self.logger.info("="*80)
        self.logger.info("CRYPTO TRADING BOT INITIALIZED")
        self.logger.info(f"Mode: {self.settings.execution_mode}")
        self.logger.info(f"Top {self.settings.top_n_coins} coins | Coin selection: {self.settings.coin_selection_mode}")
        self.logger.info("="*80)
    
    def get_coins_to_analyze(self) -> List[Dict[str, Any]]:
        """
        Get list of coins to analyze based on configuration
        
        Returns:
            List of coin data dictionaries
        """
        self.logger.info("Fetching coins to analyze...")
        
        coins = self.price_fetcher.get_coins_by_selection_mode()
        
        self.logger.info(f"Analyzing {len(coins)} coins")
        
        return coins
    
    def analyze_all_coins(self, coins: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze all coins and generate trading signals
        
        Args:
            coins: List of coin data
        
        Returns:
            List of analysis results with signals
        """
        results = []
        
        for i, coin in enumerate(coins, 1):
            self.logger.info(f"\n{'='*80}")
            self.logger.info(f"ANALYZING COIN {i}/{len(coins)}: {coin['symbol']} ({coin['name']})")
            self.logger.info(f"{'='*80}")
            
            try:
                # Make decision
                result = self.decision_engine.make_decision(coin['id'], coin['symbol'])
                results.append(result)
                
                # Print progress
                if self.settings.console_verbosity != 'minimal':
                    self._print_coin_summary(result)
                
            except Exception as e:
                self.logger.error(f"Failed to analyze {coin['symbol']}: {e}")
                
                # Add failed result
                results.append({
                    'coin_id': coin['id'],
                    'coin_symbol': coin['symbol'],
                    'timestamp': datetime.now().isoformat(),
                    'decision': {
                        'action': 'HOLD',
                        'confidence': 0,
                        'reasoning': f'Analysis failed: {str(e)}',
                        'weights': {'technical': 0, 'fundamental': 0}
                    },
                    'error': str(e)
                })
            
            # Small delay between coins to avoid rate limits
            if i < len(coins):
                time.sleep(2)
        
        # Save decisions to log file
        self.save_decisions_to_log(results)
        
        # Send email notification
        self.send_email_report(results)
        
        return results
    
    def save_decisions_to_log(self, results: List[Dict[str, Any]]) -> None:
        """
        Append decisions to timestamped log file
        
        Args:
            results: List of analysis results
        """
        log_file = Path(self.settings.decisions_log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"TRADING DECISIONS - {timestamp}\n")
                f.write(f"{'='*80}\n\n")
                
                for result in results:
                    coin = result['coin_symbol']
                    decision = result['decision']
                    
                    f.write(f"{coin}: {decision['action']} (Confidence: {decision['confidence']}%)\n")
                    f.write(f"  Reasoning: {decision['reasoning']}\n")
                    f.write(f"  Technical: {result['technical_analysis']['signal']} ({result['technical_analysis']['confidence']}%)\n")
                    f.write(f"  Fundamental: {result['fundamental_analysis']['signal']} ({result['fundamental_analysis']['confidence']}%)\n")
                    f.write(f"\n")
            
            self.logger.info(f"Decisions saved to log: {log_file}")
        
        except Exception as e:
            self.logger.error(f"Failed to save decisions to log: {e}")
    
    def send_email_report(self, results: List[Dict[str, Any]]) -> None:
        """
        Send email report with trading decisions
        
        Args:
            results: List of analysis results
        """
        try:
            if self.email_notifier.send_decision_report(results):
                self.logger.info("Email report sent successfully")
        except Exception as e:
            self.logger.error(f"Failed to send email report: {e}")
    
    def _print_coin_summary(self, result: Dict[str, Any]) -> None:
        """Print summary of a single coin analysis"""
        
        decision = result['decision']
        action = decision['action']
        
        # Color code based on action
        if action == 'BUY':
            color = Fore.GREEN
        elif action == 'SELL':
            color = Fore.RED
        else:
            color = Fore.YELLOW
        
        print(f"\n{color}{'='*80}{Style.RESET_ALL}")
        print(f"{color}{result['coin_symbol']} - DECISION: {action} (Confidence: {decision['confidence']}%){Style.RESET_ALL}")
        print(f"{color}{'='*80}{Style.RESET_ALL}")
        
        if self.settings.console_verbosity == 'verbose':
            print(f"\nReasoning: {decision['reasoning']}")
            print(f"\nTechnical: {result['technical_analysis']['signal']} ({result['technical_analysis']['confidence']}%)")
            print(f"Fundamental: {result['fundamental_analysis']['signal']} ({result['fundamental_analysis']['confidence']}%)")
    
    def save_results(self, results: List[Dict[str, Any]]) -> str:
        """
        Save results to JSON file
        
        Args:
            results: List of analysis results
        
        Returns:
            Path to saved file
        """
        if not self.settings.save_signals_json:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = Path(self.settings.output_dir) / f"signals_{timestamp}.json"
        
        with open(output_file, 'w') as f:
            json.dump(
                {
                    'timestamp': datetime.now().isoformat(),
                    'execution_mode': self.settings.execution_mode,
                    'coin_count': len(results),
                    'results': results
                },
                f,
                indent=2
            )
        
        self.logger.info(f"Results saved to: {output_file}")
        
        return str(output_file)
    
    def print_summary_table(self, results: List[Dict[str, Any]]) -> None:
        """Print summary table of all signals"""
        
        table_data = []
        
        for result in results:
            if 'error' in result:
                table_data.append([
                    result['coin_symbol'],
                    'ERROR',
                    '0%',
                    '-',
                    '-',
                    'Analysis failed'
                ])
            else:
                tech = result['technical_analysis']
                fund = result['fundamental_analysis']
                decision = result['decision']
                
                table_data.append([
                    result['coin_symbol'],
                    decision['action'],
                    f"{decision['confidence']}%",
                    f"{tech['signal']} ({tech['confidence']}%)",
                    f"{fund['signal']} ({fund['confidence']}%)",
                    decision['reasoning'][:60] + '...' if len(decision['reasoning']) > 60 else decision['reasoning']
                ])
        
        headers = ['Coin', 'Action', 'Confidence', 'Technical', 'Fundamental', 'Reasoning']
        
        print(f"\n\n{Fore.CYAN}{'='*120}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}TRADING SIGNALS SUMMARY{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*120}{Style.RESET_ALL}\n")
        
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
        
        # Statistics
        buy_count = sum(1 for r in results if r.get('decision', {}).get('action') == 'BUY')
        sell_count = sum(1 for r in results if r.get('decision', {}).get('action') == 'SELL')
        hold_count = sum(1 for r in results if r.get('decision', {}).get('action') == 'HOLD')
        
        print(f"\n{Fore.CYAN}Statistics:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}BUY: {buy_count}{Style.RESET_ALL}")
        print(f"  {Fore.RED}SELL: {sell_count}{Style.RESET_ALL}")
        print(f"  {Fore.YELLOW}HOLD: {hold_count}{Style.RESET_ALL}")
        print(f"  Total: {len(results)}")
    
    def run_once(self) -> List[Dict[str, Any]]:
        """
        Run analysis once and generate signals
        
        Returns:
            List of results
        """
        self.logger.info("Running single analysis cycle...")
        
        # Get coins
        coins = self.get_coins_to_analyze()
        
        # Analyze all coins
        results = self.analyze_all_coins(coins)
        
        # Save results
        output_file = self.save_results(results)
        
        # Print summary
        if self.settings.console_verbosity != 'minimal':
            self.print_summary_table(results)
        
        self.logger.info(f"\nAnalysis complete! Analyzed {len(results)} coins.")
        if output_file:
            self.logger.info(f"Results saved to: {output_file}")
        
        return results
    
    def run_continuous(self) -> None:
        """Run continuous analysis loop"""
        
        interval_seconds = self.settings.continuous_interval_minutes * 60
        
        self.logger.info(f"Starting continuous mode (interval: {self.settings.continuous_interval_minutes} minutes)")
        
        iteration = 0
        
        try:
            while True:
                iteration += 1
                self.logger.info(f"\n{'#'*80}")
                self.logger.info(f"ITERATION {iteration} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                self.logger.info(f"{'#'*80}\n")
                
                # Run analysis
                results = self.run_once()
                
                # Wait for next iteration
                self.logger.info(f"\nWaiting {self.settings.continuous_interval_minutes} minutes until next analysis...")
                time.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            self.logger.info("\nContinuous mode stopped by user")
    
    def run(self) -> None:
        """Main run method"""
        
        if self.settings.execution_mode == 'single':
            self.run_once()
        elif self.settings.execution_mode == 'continuous':
            self.run_continuous()
        else:
            self.logger.error(f"Unknown execution mode: {self.settings.execution_mode}")
            sys.exit(1)


def main():
    """Entry point"""
    
    # Setup logging
    setup_logging()
    
    # Create and run bot
    bot = CryptoTradingBot()
    bot.run()


if __name__ == "__main__":
    main()
