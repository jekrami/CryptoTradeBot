# Crypto Trading Bot

**Created:** 2026-02-07  
**Writer:** J.Ekrami, **Co-writer:** Gemini AI  
**Version:** 1.0

An AI-powered cryptocurrency trading bot that combines technical and fundamental analysis to generate BUY/SELL/HOLD signals for the top 10 cryptocurrencies. Uses local AI models (Ollama) for intelligent decision-making.

---

## Features

✅ **Dual Analysis Approach**
- **Technical Analysis**: RSI, MACD, Moving Averages, Support/Resistance, Breakout Detection
- **Fundamental Analysis**: News sentiment analysis from multiple sources

🤖 **AI-Powered Decisions**
- Local AI models via Ollama (privacy-focused, no external API calls)
- Configurable model selection
- Fallback rule-based analysis when AI is unavailable

📊 **Top 10 Crypto Support**
- Dynamic selection (current top 10 by market cap)
- Static selection (predefined list)
- Configurable coin selection

⚙️ **Highly Configurable**
- All parameters in `.env` file
- Technical indicator settings (RSI periods, MACD, MA lengths)
- Analysis weights (technical vs fundamental)
- Execution modes (single run or continuous)

📝 **Comprehensive Logging**
- Module-specific log files
- JSON or text format
- Color-coded console output
- Complete audit trail

---

## Architecture

```
CryptoTradeBot/
├── config/               # Configuration management
│   ├── __init__.py
│   └── settings.py      # Pydantic-based config loader
├── data_collection/      # Data fetching layer
│   ├── __init__.py
│   ├── price_fetcher.py # CoinGecko API client
│   └── news_fetcher.py  # CryptoPanic news/RSS
├── analysis/             # Analysis modules
│   ├── __init__.py
│   ├── technical_analyzer.py   # Technical indicators + AI
│   └── fundamental_analyzer.py # News sentiment + AI
├── decision/             # Decision making
│   ├── __init__.py
│   └── decision_engine.py # Combines analyses with AI
├── utils/                # Utilities
│   ├── __init__.py
│   └── logger.py        # Logging infrastructure
├── logs/                 # Log files (generated)
├── output/               # Trading signals (generated)
├── .env                  # Configuration file
├── .env.example          # Example configuration
├── requirements.txt      # Python dependencies
├── main.py               # Entry point
└── README.md             # This file
```

---

## Installation

### Prerequisites

1. **Python 3.10+**
2. **Ollama** installed and running
   - Install from: https://ollama.ai
   - Pull a model: `ollama pull llama3`

### Setup

1. **Clone or navigate to project directory:**
   ```bash
   cd d:\MyProjects\CryptoTradeBot
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   - Copy `.env.example` to `.env` (already done)
   - Edit `.env` to customize settings:
     ```bash
     # Example: Change AI model
     OLLAMA_DECISION_MODEL=llama3
     
     # Example: Change to static coin list
     COIN_SELECTION_MODE=static
     
     # Example: Enable continuous mode
     EXECUTION_MODE=continuous
     CONTINUOUS_INTERVAL_MINUTES=15
     ```

4. **Verify Ollama is running:**
   ```bash
   ollama list
   ```

---

## Usage

### Single Run Mode

Analyze all coins once and generate signals:

```bash
python main.py
```

**Output:**
- Console: Colored summary of each coin's analysis
- File: `output/signals_YYYYMMDD_HHMMSS.json`
- Logs: `logs/crypto_bot_YYYYMMDD.log`

### Continuous Mode

Run analysis periodically (configured interval):

1. Edit `.env`:
   ```
   EXECUTION_MODE=continuous
   CONTINUOUS_INTERVAL_MINUTES=15
   ```

2. Run bot:
   ```bash
   python main.py
   ```

Press `Ctrl+C` to stop.

### Configuration Options

#### Top Coins Selection

**Dynamic** (default) - Top 10 by current market cap:
```env
COIN_SELECTION_MODE=dynamic
TOP_N_COINS=10
```

**Static** - Specific coins:
```env
COIN_SELECTION_MODE=static
STATIC_COIN_LIST=bitcoin,ethereum,binancecoin,ripple,cardano
```

#### AI Models

Configure which Ollama models to use:
```env
OLLAMA_SENTIMENT_MODEL=llama3      # For news sentiment
OLLAMA_TECHNICAL_MODEL=llama3      # For technical analysis
OLLAMA_DECISION_MODEL=llama3       # For final decision
```

#### Analysis Weights

Balance technical vs fundamental analysis:
```env
TECHNICAL_WEIGHT=0.6    # 60% weight to technical
FUNDAMENTAL_WEIGHT=0.4  # 40% weight to fundamental
```

#### Technical Indicators

Customize indicator parameters:
```env
RSI_PERIOD=14
RSI_OVERBOUGHT=70
RSI_OVERSOLD=30

MACD_FAST=12
MACD_SLOW=26
MACD_SIGNAL=9

MA_SHORT_PERIOD=20
MA_LONG_PERIOD=50
```

---

## Output Format

### Console Output

```
================================================================================
BTC - DECISION: BUY (Confidence: 75%)
================================================================================

Reasoning: Strong bullish technical indicators (RSI recovering from oversold, 
MACD golden cross) combined with positive news sentiment around institutional 
adoption.

Technical: BUY (80%)
Fundamental: BUY (70%)
```

### JSON Output

```json
{
  "timestamp": "2026-02-07T17:00:00",
  "execution_mode": "single",
  "coin_count": 10,
  "results": [
    {
      "coin_id": "bitcoin",
      "coin_symbol": "BTC",
      "timestamp": "2026-02-07T17:00:00",
      "decision": {
        "action": "BUY",
        "confidence": 75,
        "reasoning": "...",
        "weights": {
          "technical": 60,
          "fundamental": 40
        }
      },
      "technical_analysis": {
        "signal": "BUY",
        "confidence": 80,
        "indicators": { ... },
        "support_resistance": { ... }
      },
      "fundamental_analysis": {
        "signal": "BUY",
        "confidence": 70,
        "sentiment_score": 65,
        "news_count": 15,
        "news_sample": [ ... ]
      }
    }
  ]
}
```

---

## How It Works

### 1. Data Collection

- **Price Data**: Fetches OHLCV data from CoinGecko API (free tier, 30 calls/min)
- **News Data**: Fetches latest cryptocurrency news from CryptoPanic RSS feed

### 2. Technical Analysis

For each coin:
1. Calculate indicators: RSI, MACD, Moving Averages, Bollinger Bands, ATR
2. Detect support/resistance levels
3. Identify breakouts
4. AI analyzes all indicators and generates signal (BUY/SELL/HOLD)
5. Fallback to rule-based if AI fails

### 3. Fundamental Analysis

For each coin:
1. Fetch recent news (configurable timeframe)
2. AI analyzes news sentiment
3. Calculate sentiment score (-100 to +100)
4. Generate signal based on sentiment
5. Fallback to keyword-based if AI fails

### 4. Decision Engine

1. Combine technical and fundamental signals
2. Consider market context (time, day of week)
3. Apply configured weights
4. AI makes final decision
5. Apply confidence threshold
6. Generate comprehensive reasoning

---

## API/Data Sources

### CoinGecko (Price Data)
- **Free tier**: 10,000 calls/month, 30 calls/min
- **No API key required**
- Provides: Top coins, OHLCV data, current prices

### CryptoPanic (News Data)
- **Free tier**: RSS feed access
- **No API key required** (optional for more features)
- Provides: Cryptocurrency news aggregated from multiple sources

### Ollama (AI Models)
- **100% local** - No external API calls
- **Privacy-focused** - No data leaves your machine
- Supports: llama3, mistral, gemma, qwen, and more

---

## Logging

### Log Files

1. **Main log**: `logs/crypto_bot_YYYYMMDD.log`
   - All bot activity
   - API calls and responses
   - Decisions and reasoning

2. **Module logs** (if `MODULE_LOGGING=true`):
   - `logs/data_collection_price_fetcher_YYYYMMDD.log`
   - `logs/analysis_technical_analyzer_YYYYMMDD.log`
   - etc.

### Log Levels

- `DEBUG`: Detailed debugging information
- `INFO`: General information (default)
- `WARNING`: Warning messages
- `ERROR`: Error messages
- `CRITICAL`: Critical errors

Configure in `.env`:
```env
LOG_LEVEL=INFO
LOG_FORMAT=text  # or 'json'
```

---

## Troubleshooting

### "Connection refused" to Ollama

**Problem**: Bot can't connect to Ollama

**Solution**:
1. Verify Ollama is running: `ollama list`
2. Check Ollama API URL in `.env`: `OLLAMA_API_URL=http://localhost:11434`
3. Test manually: `curl http://localhost:11434/api/tags`

### "Model not found"

**Problem**: Specified Ollama model doesn't exist

**Solution**:
1. Check available models: `ollama list`
2. Pull missing model: `ollama pull llama3`
3. Update `.env` with correct model name

### "Rate limit exceeded" (CoinGecko)

**Problem**: Too many API calls

**Solution**:
- Bot has built-in rate limiting (30 calls/min)
- Reduce number of coins analyzed
- Increase delay between analyses in continuous mode

### "No news available"

**Problem**: Can't fetch news from CryptoPanic

**Solution**:
- Check internet connection
- CryptoPanic might be temporarily unavailable
- Bot will use fallback sentiment analysis

### Low confidence signals

**Problem**: All signals have low confidence

**Solution**:
- This is normal in uncertain market conditions
- Adjust `MIN_CONFIDENCE_THRESHOLD` in `.env`
- Review individual technical/fundamental signals
- Consider adjusting `TECHNICAL_WEIGHT` / `FUNDAMENTAL_WEIGHT`

---

## Configuration Reference

See `.env.example` for all available configuration options with detailed comments.

**Key sections:**
- API Configuration
- Cryptocurrency Selection
- Technical Analysis Configuration
- Fundamental Analysis Configuration
- AI Model Configuration
- Decision Engine Configuration
- Execution Configuration
- Logging Configuration
- Output Configuration

---

## Limitations & Disclaimers

⚠️ **NOT FINANCIAL ADVICE** ⚠️

This bot is for **educational and research purposes only**. It does NOT:
- Execute actual trades
- Connect to exchanges
- Manage real funds

**Important considerations:**
1. **Cryptocurrency markets** are highly volatile and risky
2. **Past performance** does not guarantee future results
3. **AI predictions** are not infallible
4. **Always do your own research** before making investment decisions
5. **Never invest more** than you can afford to lose

**Free API limitations:**
- CoinGecko: 10,000 calls/month, limited historical data
- CryptoPanic: Limited to public RSS feed

---

## Future Enhancements

Potential improvements:
- [ ] Backtesting framework
- [ ] More technical indicators (Ichimoku, Fibonacci, etc.)
- [ ] Social media sentiment analysis (Twitter/X, Reddit)
- [ ] Multi-exchange price comparison
- [ ] Trading simulation (paper trading)
- [ ] Telegram/Discord notifications
- [ ] Web dashboard
- [ ] Machine learning model training

---

## License

This project is provided as-is for educational purposes.

---

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review configuration in `.env`
3. Enable verbose logging: `LOG_LEVEL=DEBUG`
4. Check Ollama status: `ollama list`

---

## Version History

### Version 1.0 (2026-02-07)
- Initial release
- Technical analysis (RSI, MACD, MA, S/R, Breakouts)
- Fundamental analysis (news sentiment)
- AI-powered decision engine
- Configurable via .env
- Comprehensive logging
- Single and continuous execution modes
