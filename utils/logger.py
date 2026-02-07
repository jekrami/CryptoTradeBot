"""
Logging Infrastructure
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Provides comprehensive logging with rotation, formatting, and module-specific loggers.
"""

import logging
import json
from pathlib import Path
from typing import Any, Dict
from logging.handlers import RotatingFileHandler
from datetime import datetime
from config.settings import get_settings


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'extra'):
            log_data['extra'] = record.extra
        
        return json.dumps(log_data)


class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'
    }
    
    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # Format: [TIME] LEVEL - MODULE - MESSAGE
        formatted = f"{color}[{self.formatTime(record, '%H:%M:%S')}] {record.levelname:8s}{reset} - {record.name:20s} - {record.getMessage()}"
        
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"
        
        return formatted


def setup_logging() -> None:
    """Setup logging configuration based on settings"""
    settings = get_settings()
    
    # Create log directory
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler with colored output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, settings.log_level.upper()))
    
    if settings.log_format == 'json':
        console_handler.setFormatter(JSONFormatter())
    else:
        console_handler.setFormatter(ColoredFormatter())
    
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    log_file = log_dir / f"crypto_bot_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=settings.log_max_size_mb * 1024 * 1024,
        backupCount=settings.log_backup_count
    )
    file_handler.setLevel(logging.DEBUG)  # File gets everything
    
    if settings.log_format == 'json':
        file_handler.setFormatter(JSONFormatter())
    else:
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
    
    root_logger.addHandler(file_handler)
    
    logging.info("=" * 80)
    logging.info("Logging system initialized")
    logging.info(f"Log level: {settings.log_level}")
    logging.info(f"Log format: {settings.log_format}")
    logging.info(f"Log file: {log_file}")
    logging.info("=" * 80)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module
    
    Args:
        name: Name of the logger (usually __name__)
    
    Returns:
        Logger instance
    """
    settings = get_settings()
    
    logger = logging.getLogger(name)
    
    # If module logging is enabled, create separate log file for this module
    if settings.module_logging:
        log_dir = Path(settings.log_dir)
        module_log_file = log_dir / f"{name.replace('.', '_')}_{datetime.now().strftime('%Y%m%d')}.log"
        
        # Check if handler already exists for this file
        handler_exists = any(
            isinstance(h, RotatingFileHandler) and h.baseFilename == str(module_log_file)
            for h in logger.handlers
        )
        
        if not handler_exists:
            module_handler = RotatingFileHandler(
                module_log_file,
                maxBytes=settings.log_max_size_mb * 1024 * 1024,
                backupCount=settings.log_backup_count
            )
            module_handler.setLevel(logging.DEBUG)
            
            if settings.log_format == 'json':
                module_handler.setFormatter(JSONFormatter())
            else:
                module_formatter = logging.Formatter(
                    '%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
                module_handler.setFormatter(module_formatter)
            
            logger.addHandler(module_handler)
    
    return logger


def log_with_context(logger: logging.Logger, level: str, message: str, **context: Any) -> None:
    """
    Log a message with additional context
    
    Args:
        logger: Logger instance
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        message: Log message
        **context: Additional context to log
    """
    log_func = getattr(logger, level.lower())
    
    settings = get_settings()
    if settings.log_format == 'json':
        # For JSON format, pass context as extra
        log_func(message, extra={'extra': context})
    else:
        # For text format, append context to message
        if context:
            context_str = " | ".join(f"{k}={v}" for k, v in context.items())
            message = f"{message} | {context_str}"
        log_func(message)


if __name__ == "__main__":
    # Test logging
    setup_logging()
    
    logger = get_logger(__name__)
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    log_with_context(logger, "INFO", "Testing context logging", coin="BTC", price=50000, action="BUY")
