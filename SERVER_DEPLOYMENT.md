# Crypto Trading Bot - Server Deployment Guide

## Automated Hourly Execution

The bot is designed to run automatically every hour on a remote server, logging all decisions to a timestamped file and sending email reports.

---

## Quick Setup

### 1. Configure Email Notifications

Edit `.env` file:

```bash
# Enable email
ENABLE_EMAIL_NOTIFICATIONS=true

# Gmail SMTP (recommended)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true

# Your Gmail credentials
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password  # NOT your regular password!

# Recipient
EMAIL_TO=your-email@gmail.com
EMAIL_FROM=crypto-bot@yourdomain.com
```

**Important:** For Gmail, you need an **App Password**:
1. Go to Google Account settings
2. Security → 2-Step Verification → App passwords
3. Generate password for "Mail"
4. Use this 16-character password in `.env`

### 2. Set Up Automatic Execution

#### Linux/Mac (Cron):

```bash
python setup_cron.py
```

Or manually add to crontab (`crontab -e`):
```bash
# Run every hour
0 * * * * cd /path/to/CryptoTradeBot && python3 main.py >> logs/cron.log 2>&1
```

#### Windows (Task Scheduler):

Run as Administrator:
```powershell
python setup_windows_task.py
```

Or use GUI (taskschd.msc):
1. Create Basic Task
2. Trigger: Hourly
3. Action: Start program → `python.exe`
4. Arguments: `main.py`
5. Start in: `D:\MyProjects\CryptoTradeBot`

---

## Output Files

### Decision Log: `output/decisions_log.txt`
- Timestamped entries for each bot run
- Appends continuously (never overwrites)
- Contains all trading signals with reasoning

Example:
```
================================================================================
TRADING DECISIONS - 2026-02-07 14:00:00
================================================================================

BTC: BUY (Confidence: 75%)
  Reasoning: Strong technical indicators with positive sentiment
  Technical: BUY (80%)
  Fundamental: BUY (70%)

ETH: HOLD (Confidence: 55%)
  Reasoning: Mixed signals, neutral market
  Technical: HOLD (50%)
  Fundamental: HOLD (60%)
```

### Timestamped JSON: `output/signals_YYYYMMDD_HHMMSS.json`
- Full analysis details in JSON format
- One file per run
- Includes all indicators, news, sentiment

### Application Logs: `logs/crypto_bot_YYYYMMDD.log`
- Detailed execution logs
- One file per day
- Debug information for troubleshooting

---

## Email Reports

Each hourly run sends an email with:

✅ **Summary Statistics**
- Total coins analyzed
- BUY/SELL/HOLD signal counts

✅ **Detailed Decisions**
- Each coin's recommendation
- Confidence scores
- Technical & fundamental analysis
- Key indicators (RSI, MACD, sentiment)

✅ **Configuration Info**
- Bot settings
- Analysis weights
- Minimum confidence threshold

---

## Testing

### Test Email Configuration:
```bash
python -c "from utils.email_notifier import EmailNotifier; from utils.logger import setup_logging; setup_logging(); EmailNotifier().send_decision_report([{'coin_id':'bitcoin','coin_symbol':'BTC','decision':{'action':'BUY','confidence':75,'reasoning':'Test'},'technical_analysis':{'signal':'BUY','confidence':80,'indicators':{'rsi':45,'macd_trend':'bullish','ma_alignment':'bullish'}},'fundamental_analysis':{'signal':'BUY','confidence':70,'sentiment_label':'bullish','sentiment_score':50,'news_count':10}}])"
```

### Test Single Run:
```bash
python main.py
```

Check outputs:
- `output/decisions_log.txt` - Decision log file
- `logs/crypto_bot_*.log` - Application log
- Your email inbox - Email report

---

## Monitoring

### View Decision Log:
```bash
tail -f output/decisions_log.txt
```

### View Application Log:
```bash
tail -f logs/crypto_bot_*.log
```

### Check Cron Execution (Linux):
```bash
tail -f logs/cron.log
```

### View Task Status (Windows):
```powershell
schtasks /Query /TN CryptoTradingBot_Hourly /V
```

---

## Troubleshooting

### Email not sending?
1. Check `.env` credentials are correct
2. For Gmail, ensure App Password (not regular password)
3. Check firewall allows SMTP (port 587)
4. View logs: `grep -i email logs/crypto_bot_*.log`

### Bot not running on schedule?
**Linux:**
```bash
# Check cron is running
systemctl status cron

# View cron logs
grep CRON /var/log/syslog

# Test cron entry
cd /path/to/CryptoTradeBot && python3 main.py
```

**Windows:**
```powershell
# View task info
schtasks /Query /TN CryptoTradingBot_Hourly /V

# Run manually to test
schtasks /Run /TN CryptoTradingBot_Hourly

# Check Event Viewer: 
# Windows Logs → Task Scheduler
```

### Stale data?
- Check internet connection
- Verify CoinGecko API is accessible
- Check RSS feeds are working: `python test_news.py`

---

## Best Practices

✅ **Monitor for a few days** before relying on signals  
✅ **Keep decision log** for backtesting and analysis  
✅ **Review email reports** regularly  
✅ **Check logs** if emails stop arriving  
✅ **Update RSS feeds** if news sources change  
✅ **Backup** `.env` file (keep credentials secure!)  

---

## Security Notes

⚠️ **Never commit `.env` to git** (it's in .gitignore)  
⚠️ **Use app-specific passwords**, not account passwords  
⚠️ **Restrict file permissions** on server: `chmod 600 .env`  
⚠️ **Keep SMTP credentials secure**  
⚠️ **Regularly rotate passwords**

---

For questions or issues, check the logs first!
