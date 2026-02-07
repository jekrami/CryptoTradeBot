"""
Email Notification Module
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Sends email notifications with trading decisions.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, List
from datetime import datetime
from utils.logger import get_logger
from config.settings import get_settings


class EmailNotifier:
    """Sends email notifications for trading decisions"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        
        if self.settings.enable_email_notifications:
            self.logger.info("Email notifications enabled")
        else:
            self.logger.info("Email notifications disabled")
    
    def send_decision_report(self, results: List[Dict[str, Any]]) -> bool:
        """
        Send email with trading decisions
        
        Args:
            results: List of analysis results for all coins
        
        Returns:
            True if email sent successfully, False otherwise
        """
        if not self.settings.enable_email_notifications:
            self.logger.debug("Email notifications disabled, skipping")
            return False
        
        # Choose method based on configuration
        if self.settings.email_method == 'system_mail':
            return self._send_via_system_mail(results)
        else:
            return self._send_via_smtp(results)
    
    def _send_via_system_mail(self, results: List[Dict[str, Any]]) -> bool:
        """
        Send email using Ubuntu 'mail' command
        
        Args:
            results: List of analysis results
        
        Returns:
            True if email sent successfully
        """
        import subprocess
        
        try:
            subject = f"{self.settings.email_subject} - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            body = self._format_decision_report(results)
            
            self.logger.info(f"Sending email via system mail command to {self.settings.email_to}")
            
            # Use 'mail' command (requires mailutils package)
            process = subprocess.Popen(
                ['mail', '-s', subject, self.settings.email_to],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(input=body)
            
            if process.returncode == 0:
                self.logger.info("Email sent successfully via system mail")
                return True
            else:
                self.logger.error(f"System mail failed: {stderr}")
                return False
        
        except Exception as e:
            self.logger.error(f"Failed to send via system mail: {e}")
            return False
    
    def _send_via_smtp(self, results: List[Dict[str, Any]]) -> bool:
        """
        Send email using SMTP
        
        Args:
            results: List of analysis results
        
        Returns:
            True if email sent successfully
        """
        try:
            # Create email content
            subject = f"{self.settings.email_subject} - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            body = self._format_decision_report(results)
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.settings.email_from
            msg['To'] = self.settings.email_to
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            self.logger.info(f"Sending email via SMTP to {self.settings.email_to}")
            
            with smtplib.SMTP(self.settings.smtp_server, self.settings.smtp_port) as server:
                if self.settings.smtp_use_tls:
                    server.starttls()
                
                server.login(self.settings.smtp_username, self.settings.smtp_password)
                server.send_message(msg)
            
            self.logger.info("Email sent successfully via SMTP")
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to send via SMTP: {e}")
            return False
    
    def _format_decision_report(self, results: List[Dict[str, Any]]) -> str:
        """
        Format analysis results as email body
        
        Args:
            results: List of analysis results
        
        Returns:
            Formatted email body
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        body = f"""Crypto Trading Bot - Hourly Decision Report
Generated: {timestamp}
{'='*80}

SUMMARY:
"""
        
        # Summary statistics
        buy_signals = sum(1 for r in results if r['decision']['action'] == 'BUY')
        sell_signals = sum(1 for r in results if r['decision']['action'] == 'SELL')
        hold_signals = sum(1 for r in results if r['decision']['action'] == 'HOLD')
        
        body += f"""  Total Coins: {len(results)} | BUY: {buy_signals} | SELL: {sell_signals} | HOLD: {hold_signals}

{'='*80}

TRADING SIGNALS:

"""
        
        # Table header
        body += f"{'COIN':<8} {'SIGNAL':<6} {'CONF':<5} {'TECH':<6} {'FUND':<6} {'REASONING':<40}\n"
        body += f"{'-'*80}\n"
        
        # Sort by confidence desc
        sorted_results = sorted(results, key=lambda x: x['decision']['confidence'], reverse=True)
        
        for result in sorted_results:
            coin = result['coin_symbol']
            decision = result['decision']
            technical = result['technical_analysis']
            fundamental = result['fundamental_analysis']
            
            # Truncate reasoning to fit
            reasoning = decision['reasoning'][:40]
            
            body += f"{coin:<8} {decision['action']:<6} {decision['confidence']:>3}%  "
            body += f"{technical['signal']:<6} {fundamental['signal']:<6} {reasoning}\n"
        
        body += f"\n{'-'*80}\n\n"
        
        # Add details for BUY/SELL signals only
        action_results = [r for r in sorted_results if r['decision']['action'] in ['BUY', 'SELL']]
        
        if action_results:
            body += "DETAILED ANALYSIS (BUY/SELL signals only):\n\n"
            
            for result in action_results:
                coin = result['coin_symbol']
                decision = result['decision']
                technical = result['technical_analysis']
                fundamental = result['fundamental_analysis']
                
                body += f"{coin}: {decision['action']} ({decision['confidence']}%)\n"
                body += f"  → {decision['reasoning']}\n"
                body += f"  Technical: {technical['signal']} ({technical['confidence']}%) | "
                body += f"RSI: {technical['indicators']['rsi']:.1f} | "
                body += f"MACD: {technical['indicators']['macd_trend']}\n"
                body += f"  Fundamental: {fundamental['signal']} ({fundamental['confidence']}%) | "
                body += f"Sentiment: {fundamental['sentiment_label']} ({fundamental['sentiment_score']}) | "
                body += f"News: {fundamental['news_count']} items\n\n"
        
        body += f"""{'='*80}

Bot Config: {self.settings.execution_mode} mode | Technical: {self.settings.technical_weight*100:.0f}% | Fundamental: {self.settings.fundamental_weight*100:.0f}%

This is an automated report. DO NOT REPLY.
"""
        
        return body


if __name__ == "__main__":
    # Test email notifier
    from utils.logger import setup_logging
    
    setup_logging()
    
    notifier = EmailNotifier()
    
    # Test with dummy data
    test_results = [{
        'coin_id': 'bitcoin',
        'coin_symbol': 'BTC',
        'decision': {
            'action': 'BUY',
            'confidence': 75,
            'reasoning': 'Strong technical indicators with positive news sentiment'
        },
        'technical_analysis': {
            'signal': 'BUY',
            'confidence': 80,
            'indicators': {
                'rsi': 45.5,
                'macd_trend': 'bullish',
                'ma_alignment': 'bullish'
            }
        },
        'fundamental_analysis': {
            'signal': 'BUY',
            'confidence': 70,
            'sentiment_label': 'bullish',
            'sentiment_score': 45,
            'news_count': 15
        }
    }]
    
    print("\n=== Test Email Report ===")
    print(notifier._format_decision_report(test_results))
