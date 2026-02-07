"""
Configuration Settings Loader
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Loads and validates configuration from .env file using Pydantic.
"""

from typing import List, Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from .env file"""
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )
    
    # API Configuration
    coingecko_api_url: str = "https://api.coingecko.com/api/v3"
    coingecko_rate_limit: int = 30
    cryptopanic_rss_url: str = "https://cryptopanic.com/api/posts/"
    cryptopanic_api_key: str = ""
    
    # Cryptocurrency Selection
    coin_selection_mode: Literal['dynamic', 'static'] = 'dynamic'
    static_coin_list: str = "bitcoin,ethereum,binancecoin,ripple,cardano,solana,dogecoin,polkadot,tron,matic-network"
    top_n_coins: int = 10
    exclude_stablecoins: bool = True
    
    # Technical Analysis Configuration
    timeframes: str = "15m,4h,1d"
    historical_limit: int = 100
    
    # RSI Configuration
    rsi_period: int = 14
    rsi_overbought: int = 70
    rsi_oversold: int = 30
    
    # MACD Configuration
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # Moving Average Configuration
    ma_short_period: int = 20
    ma_long_period: int = 50
    
    # Support/Resistance Configuration
    sr_lookback_period: int = 50
    sr_tolerance: float = 0.02
    
    # Fundamental Analysis Configuration
    news_lookback_hours: int = 24
    min_news_items: int = 3
    priority_news_sources: str = "cointelegraph,coindesk,cryptonews"
    news_rss_feeds: str = "https://cointelegraph.com/rss,https://www.coindesk.com/arc/outboundfeeds/rss/,https://cryptoslate.com/feed/,https://decrypt.co/feed,https://www.theblock.co/rss"
    
    # AI Model Configuration (Ollama)
    ollama_api_url: str = "http://localhost:11434"
    ollama_sentiment_model: str = "llama3"
    ollama_technical_model: str = "llama3"
    ollama_decision_model: str = "llama3"
    ollama_temperature: float = 0.3
    
    # Decision Engine Configuration
    technical_weight: float = 0.6
    fundamental_weight: float = 0.4
    min_confidence_threshold: int = 60
    enable_temporal_analysis: bool = True
    
    # Execution Configuration
    execution_mode: Literal['single', 'continuous'] = 'single'
    continuous_interval_minutes: int = 15
    paper_trading_mode: bool = True
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: Literal['text', 'json'] = 'text'
    log_dir: str = "logs"
    module_logging: bool = True
    log_max_size_mb: int = 10
    log_backup_count: int = 5
    
    # Output Configuration
    output_dir: str = "output"
    save_signals_json: bool = True
    save_analysis_reports: bool = True
    console_verbosity: Literal['minimal', 'normal', 'verbose'] = 'normal'
    decisions_log_file: str = "output/decisions_log.txt"
    
    # Email Notification Configuration
    enable_email_notifications: bool = False
    email_method: Literal['smtp', 'system_mail'] = 'system_mail'
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_username: str = ""
    smtp_password: str = ""
    email_to: str = ""
    email_from: str = "crypto-bot@yourdomain.com"
    email_subject: str = "Crypto Trading Bot - Hourly Decision Report"
    
    @field_validator('technical_weight', 'fundamental_weight')
    @classmethod
    def validate_weights(cls, v: float) -> float:
        """Ensure weights are between 0 and 1"""
        if not 0 <= v <= 1:
            raise ValueError(f"Weight must be between 0 and 1, got {v}")
        return v
    
    @field_validator('ollama_temperature')
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        """Ensure temperature is between 0 and 1"""
        if not 0 <= v <= 1:
            raise ValueError(f"Temperature must be between 0 and 1, got {v}")
        return v
    
    def get_timeframes_list(self) -> List[str]:
        """Get timeframes as a list"""
        return [tf.strip() for tf in self.timeframes.split(',')]
    
    def get_static_coins_list(self) -> List[str]:
        """Get static coin list as a list"""
        return [coin.strip() for coin in self.static_coin_list.split(',')]
    
    def get_priority_sources_list(self) -> List[str]:
        """Get priority news sources as a list"""
        return [source.strip() for source in self.priority_news_sources.split(',')]
    
    def get_rss_feeds_list(self) -> List[str]:
        """Get RSS feed URLs as a list"""
        return [url.strip() for url in self.news_rss_feeds.split(',') if url.strip()]
    
    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist"""
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)


# Singleton instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get application settings (singleton)"""
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.ensure_directories()
    return _settings


if __name__ == "__main__":
    # Test configuration loading
    settings = get_settings()
    print("Configuration loaded successfully!")
    print(f"Coin selection mode: {settings.coin_selection_mode}")
    print(f"Timeframes: {settings.get_timeframes_list()}")
    print(f"Ollama model: {settings.ollama_decision_model}")
    print(f"Technical weight: {settings.technical_weight}")
